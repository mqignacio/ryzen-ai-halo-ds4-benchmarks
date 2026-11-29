#!/usr/bin/env bash
# Measure decode speed for the model currently loaded on the ds4 server.
#
# Uses one fixed prompt and a fixed output shape, so numbers from different
# models can be compared. Reports time to first token and completion tokens per
# second, taken from the server's own usage block rather than estimated from
# character counts.
#
# Usage: scripts/bench-ds4.sh [model-id]
#        scripts/bench-ds4.sh            uses the first id from /v1/models
#        scripts/bench-ds4.sh --list     shows the ids the server offers

set -euo pipefail

PORT="${PORT:-8000}"
BASE="http://127.0.0.1:${PORT}/v1"

if [[ "${1:-}" == "--list" ]]; then
  curl -sS --max-time 20 "$BASE/v1/models" | python3 -c '
import json, sys
for m in json.load(sys.stdin)["data"]:
    print(m["id"])
'
  exit 0
fi

MODEL_ID="${1:-}"
if [[ -z "$MODEL_ID" ]]; then
  MODEL_ID=$(curl -sS --max-time 20 "$BASE/v1/models" | python3 -c '
import json, sys
print(json.load(sys.stdin)["data"][0]["id"])
')
fi

echo "model: $MODEL_ID"
echo

python3 - "$BASE" "$MODEL_ID" <<'PY'
import json, sys, time, urllib.request

base, model = sys.argv[1], sys.argv[2]
prompt = "Count from 1 to 60 in words, separated by commas. Nothing else."
body = json.dumps({
    "model": model,
    "messages": [{"role": "user", "content": prompt}],
    "stream": True,
    "stream_options": {"include_usage": True},
    "max_tokens": 1200,
}).encode()

req = urllib.request.Request(f"{base}/chat/completions", data=body,
                            headers={"Content-Type": "application/json"})
t0 = time.time()
first_any = None
first_content = None
chars = 0
usage = None
with urllib.request.urlopen(req, timeout=900) as resp:
    for raw in resp:
        line = raw.decode("utf-8", "replace").strip()
        if not line.startswith("data:"):
            continue
        payload = line[5:].strip()
        if payload == "[DONE]":
            break
        d = json.loads(payload)
        if d.get("usage"):
            usage = d["usage"]
        delta = (d.get("choices") or [{}])[0].get("delta") or {}
        if delta.get("reasoning_content") and first_any is None:
            first_any = time.time()
        piece = delta.get("content") or ""
        if piece:
            if first_any is None:
                first_any = time.time()
            if first_content is None:
                first_content = time.time()
            chars += len(piece)
t_end = time.time()

if first_any is None:
    sys.exit("FAIL: no tokens arrived")
if not usage:
    sys.exit("FAIL: server sent no usage block; cannot count tokens")

out_tokens = usage.get("completion_tokens", 0)
# Decode speed is measured from the first token of any kind, because
# completion_tokens counts reasoning tokens too. Starting the clock at the
# first answer token instead would divide all tokens by part of the time.
decode_s = t_end - first_any
print(f"prompt tokens  : {usage.get('prompt_tokens')}")
print(f"output tokens  : {out_tokens}")
print(f"time to first  : {first_any - t0:.2f} s  (first token, reasoning counts)")
if first_content is not None:
    print(f"first answer   : {first_content - t0:.2f} s")
print(f"decode window  : {decode_s:.2f} s")
print(f"decode speed   : {out_tokens / decode_s:.1f} tok/s")
print(f"answer chars   : {chars}")
PY