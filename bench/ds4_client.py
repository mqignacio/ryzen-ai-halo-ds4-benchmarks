#!/usr/bin/env python3
"""Everything the benchmark needs to talk to the local ds4 server.

Responsibilities:
  * start / stop one model profile through the repo's own scripts
  * wait for readiness on `/v1/models` (the port opens long before the model
    is loaded, so a listening port proves nothing)
  * read the load numbers back out of `podman logs`
  * read GPU memory from `amd-smi`
  * send a chat request and return text, reasoning, usage, TTFT and latency
  * append every request and response to raw.jsonl

Nothing here hardcodes a model id: ids come from `GET /v1/models` after the
server is up.
"""

import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.request

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = int(os.environ.get("PORT", "8000"))
BASE = f"http://127.0.0.1:{PORT}"
API = f"{BASE}/v1"
CONTAINER = os.environ.get("CONTAINER", "ds4-server")

# Load can take minutes on a cold page cache for a 90 GiB file.
READY_TIMEOUT_S = 1800


def _regime(profile):
    """resident | streaming | unknown, from the shared capability map.

    A streamed model reads Engram tables from the disk while it decodes, so its
    numbers are not the same measurement as a resident model's. Every row says
    which one it is, so the report cannot quietly mix them.
    """
    try:
        import capabilities
        return capabilities.regime(profile)
    except Exception:
        return "unknown"


# ---------------------------------------------------------------- raw logging

class RawLog:
    """Append-only JSONL log, one line per request/response.

    Rows are kept in memory and the file is rewritten atomically on every write
    and every `flush()`. That matters because a caller annotates the row *after*
    the request returns (verdict, achieved prompt_tokens, test results), and
    those annotations must reach the file. The rewrite is a few MB at most.
    """

    def __init__(self, path):
        self.path = path
        self.rows = []
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        self.rows.append(json.loads(line))

    def write(self, row):
        self.rows.append(row)
        self._rewrite()
        return row

    def flush(self):
        """Persist in-place edits made to rows already returned by `write`."""
        self._rewrite()

    def _rewrite(self):
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            for row in self.rows:
                f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.path)

    def read(self):
        return list(self.rows)

    def has(self, **match):
        """True when a row already exists with these field values (resume support)."""
        for row in self.rows:
            if all(row.get(k) == v for k, v in match.items()):
                return True
        return False


# ------------------------------------------------------------ server control

def _run(cmd, timeout=120, env=None):
    full_env = dict(os.environ)
    if env:
        full_env.update({k: str(v) for k, v in env.items()})
    return subprocess.run(cmd, cwd=REPO_DIR, env=full_env, timeout=timeout,
                          capture_output=True, text=True)


def stop_server():
    return _run(["scripts/stop-ds4.sh"], timeout=180)


def wait_ready(timeout_s=READY_TIMEOUT_S):
    """Poll /v1/models until it answers. Returns the parsed payload or None."""
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{API}/models", timeout=5) as r:
                payload = json.load(r)
            if payload.get("data"):
                return payload
        except Exception:
            pass
        if not container_alive():
            return None
        time.sleep(2)
    return None


def container_alive():
    res = _run(["podman", "container", "inspect", "--format", "{{.State.Running}}", CONTAINER],
               timeout=30)
    return res.returncode == 0 and res.stdout.strip() == "true"


def container_logs():
    res = _run(["podman", "logs", CONTAINER], timeout=120)
    return (res.stdout or "") + (res.stderr or "")


_IMAGE_CACHE = {}

# Set by the caller when every profile must run on one engine image.
ENGINE_OVERRIDE = None


def profile_image(profile):
    """The engine image this profile runs on when IMAGE is not forced.

    Asked of scripts/models.sh, so the value cannot drift from what
    start-ds4.sh actually runs.
    """
    if profile in _IMAGE_CACHE:
        return _IMAGE_CACHE[profile]
    res = _run(["bash", "-c", f'source scripts/models.sh && profile_image {profile}'],
               timeout=60)
    if res.returncode != 0:
        raise RuntimeError(f"cannot resolve the image for {profile}: {res.stderr[-300:]}")
    _IMAGE_CACHE[profile] = res.stdout.strip()
    return _IMAGE_CACHE[profile]


def engine_for(profile):
    """The engine image a row from this profile must record."""
    return ENGINE_OVERRIDE or profile_image(profile)


def parse_load_numbers(logs):
    """Pull the load-time numbers out of the server log.

    The lines we care about, seen live on this box:
      ds4: ROCm startup model preparation covered 80.76 GiB of tensor spans in 13.952s
      ds4: memory: KV 0.46 GiB (...) + buffers 0.06 GiB + resident model 80.76 GiB = 81.29 GiB planned
      ds4: memory detail: ctx=8192 prefill_cap=4096 ...
    """
    out = {}
    m = re.search(r"covered ([\d.]+) GiB of tensor spans in ([\d.]+)s", logs)
    if m:
        out["tensor_spans_gib"] = float(m.group(1))
        out["tensor_prep_s"] = float(m.group(2))
    m = re.search(r"=\s*([\d.]+) GiB planned", logs)
    if m:
        out["planned_gib"] = float(m.group(1))
    m = re.search(r"KV ([\d.]+) GiB.*?buffers ([\d.]+) GiB.*?resident model ([\d.]+) GiB", logs)
    if m:
        out["kv_gib"] = float(m.group(1))
        out["buffers_gib"] = float(m.group(2))
        out["resident_gib"] = float(m.group(3))
    m = re.search(r"memory detail: ctx=(\d+) prefill_cap=(\d+)", logs)
    if m:
        out["log_ctx"] = int(m.group(1))
        out["prefill_cap"] = int(m.group(2))
    m = re.search(r"auxiliary (?:vision )?model", logs)
    if m:
        out["vision_encoder_loaded"] = True
    out["oom"] = bool(re.search(r"out of memory|OOM|failed to allocate|hipErrorOutOfMemory", logs, re.I))
    return out


def gpu_mem():
    """USED_GTT / FREE_GTT in MB from amd-smi."""
    res = _run(["amd-smi", "metric", "--mem-usage"], timeout=60)
    text = res.stdout or ""
    def grab(name):
        m = re.search(rf"{name}:\s*(\d+)\s*MB", text)
        return int(m.group(1)) if m else None
    return {"used_gtt_mb": grab("USED_GTT"), "free_gtt_mb": grab("FREE_GTT"),
            "total_gtt_mb": grab("TOTAL_GTT")}


def start_server(profile, ctx=None, vision=True, extra_env=None, stop_first=True,
                 image=None):
    """Start one profile and block until /v1/models answers.

    Returns a dict with the load facts the report needs. Raises RuntimeError
    when the server never becomes ready (that is a result, and the caller logs
    it as one).

    `image` forces a specific engine image. Left as None, start-ds4.sh picks the
    profile's own image (`MODEL_IMAGE`, else the shipped toolbox).
    """
    if stop_first:
        stop_server()
        # Give the GPU pool a moment to drain before the next load.
        time.sleep(3)

    env = {"VISION": "1" if vision else "0"}
    if image:
        env["IMAGE"] = image
    if ctx is not None:
        env["CTX"] = str(ctx)
    if extra_env:
        env.update({k: str(v) for k, v in extra_env.items()})

    t0 = time.time()
    res = _run(["scripts/start-ds4.sh", profile], timeout=300, env=env)
    if res.returncode != 0:
        return {"ready": False, "failure": "start_script_failed",
                "stderr": (res.stderr or "")[-2000:], "load_s": None,
                "requested_ctx": ctx, "env": env}

    payload = wait_ready()
    load_s = time.time() - t0
    if payload is None:
        logs = container_logs()
        info = {"ready": False, "failure": "never_ready", "load_s": load_s,
                "requested_ctx": ctx, "env": env, "log_tail": logs[-4000:]}
        info.update(parse_load_numbers(logs))
        return info

    logs = container_logs()
    first = payload["data"][0]
    info = {
        "ready": True,
        "failure": None,
        "load_s": round(load_s, 2),
        "requested_ctx": ctx,
        "env": env,
        "model_ids": [m.get("id") for m in payload["data"]],
        "advertised_ctx": first.get("context_length"),
        "model_name": first.get("name"),
        "input_modalities": (first.get("architecture") or {}).get("input_modalities"),
    }
    info.update(parse_load_numbers(logs))
    info.update(gpu_mem())
    return info


def model_ids():
    with urllib.request.urlopen(f"{API}/models", timeout=20) as r:
        return [m["id"] for m in json.load(r)["data"]]


# ------------------------------------------------------------- chat requests

def _request_body(model, messages, max_tokens, thinking, temperature, seed):
    body = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "stream": True,
        "stream_options": {"include_usage": True},
        "temperature": temperature,
        "seed": seed,
    }
    if not thinking:
        # The server docs: thinking={type:disabled}, think=false, or a -chat model
        # selects non-thinking mode. Verified live: 0 reasoning chars.
        body["thinking"] = {"type": "disabled"}
    return body


def chat(model, messages, max_tokens=256, thinking=True, temperature=0, seed=20261130,
         timeout=7200, profile=None, dimension=None, case_id=None, run=None, params=None,
         log=None):
    """Send one streaming chat request.

    Decode speed is measured from the first token of any kind, because
    `completion_tokens` counts reasoning tokens too. That is the same window
    `scripts/bench-ds4.sh` uses.
    """
    body = _request_body(model, messages, max_tokens, thinking, temperature, seed)
    req = urllib.request.Request(f"{API}/chat/completions", data=json.dumps(body).encode(),
                                headers={"Content-Type": "application/json"})
    row = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "model_profile": profile,
        "regime": _regime(profile),
        "engine": engine_for(profile),
        "model_id": model,
        "dimension": dimension,
        "case_id": case_id,
        "run": run,
        "params": {
            "temperature": temperature,
            "seed": seed,
            "max_tokens": max_tokens,
            "thinking": "on" if thinking else "off",
            "reasoning_effort": "default (server: high)" if thinking else "none",
            **(params or {}),
        },
    }

    t0 = time.time()
    first_any = None
    first_content = None
    text_parts, reasoning_parts = [], []
    usage = None
    finish_reason = None
    error = None
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            for raw in resp:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if payload == "[DONE]":
                    break
                try:
                    d = json.loads(payload)
                except Exception:
                    continue
                if d.get("usage"):
                    usage = d["usage"]
                choice = (d.get("choices") or [{}])[0]
                if choice.get("finish_reason"):
                    finish_reason = choice["finish_reason"]
                delta = choice.get("delta") or {}
                if delta.get("reasoning_content"):
                    if first_any is None:
                        first_any = time.time()
                    reasoning_parts.append(delta["reasoning_content"])
                piece = delta.get("content") or ""
                if piece:
                    if first_any is None:
                        first_any = time.time()
                    if first_content is None:
                        first_content = time.time()
                    text_parts.append(piece)
    except urllib.error.HTTPError as exc:
        error = f"HTTP {exc.code}: {exc.read()[:500].decode('utf-8', 'replace')}"
    except Exception as exc:
        error = f"{type(exc).__name__}: {str(exc)[:500]}"

    t_end = time.time()
    text = "".join(text_parts)
    reasoning = "".join(reasoning_parts)

    row.update({
        "response_text": text,
        "reasoning_chars": len(reasoning),
        "usage": usage,
        "latency_s": round(t_end - t0, 3),
        "finish_reason": finish_reason,
        "ttft_s": round(first_any - t0, 3) if first_any else None,
        "ttft_content_s": round(first_content - t0, 3) if first_content else None,
        "error": error,
        "verdict": "error" if error else None,
    })
    if first_any is not None and usage:
        window = t_end - first_any
        row["decode_s"] = round(window, 3)
        row["decode_tok_s"] = round(usage.get("completion_tokens", 0) / window, 2) if window > 0 else None
        row["cached_tokens"] = (usage.get("prompt_tokens_details") or {}).get("cached_tokens")
    if log is not None:
        log.write(row)
    return row


# --------------------------------------------------------------- prompt build

WORDS = ("alder birch cedar dock elm fern gorse hazel iris juniper kelp larch maple nettle oak "
         "pine quince reed spruce thyme umber vetch willow yarrow zinnia amber basalt chalk "
         "delta ember flint granite heron inlet jetty knoll lagoon mesa notch oxbow prairie "
         "quarry ridge silt tarn upland vale weir xenon yard zephyr").split()


def filler_words(n_words, seed):
    """Deterministic pseudo-random filler.

    Random word order matters: an identical prompt twice would hit the server's
    prefix cache and the second prefill would not measure prefill at all.
    `cached_tokens` in the response proves which happened.
    """
    import random
    rng = random.Random(seed)
    return " ".join(rng.choice(WORDS) for _ in range(n_words))


def needle_prompt(n_words, code, seed, depth=0.90):
    """Build a prompt of `n_words` filler words with `code` planted at `depth`.

    The caller sizes `n_words` from a measured tokens-per-word ratio, because the
    same filler tokenises to a different count on different tokenisers.
    """
    head_words = int(n_words * depth)
    tail_words = max(32, n_words - head_words)
    head = filler_words(head_words, seed)
    tail = filler_words(tail_words, seed + 1)
    return (f"{head}\n\nThe access code is {code}.\n\n{tail}\n\n"
            f"Question: What is the access code? Reply with the six digits only.")