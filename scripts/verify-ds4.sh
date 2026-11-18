#!/usr/bin/env bash
# Prove the ds4 server answers on its OpenAI-compatible endpoint, and measure it.
#
# Checks: port is listening, /v1/models lists the model, a real chat completion
# returns a complete answer, and a streaming call gives time-to-first-token and
# decode throughput.
#
# Usage: scripts/verify-ds4.sh

set -euo pipefail

PORT="${PORT:-8000}"
BASE="http://127.0.0.1:${PORT}"
MODEL_ID="${MODEL_ID:-deepseek-v4-flash}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "==> Port $PORT"
if ss -tln 2>/dev/null | awk '{print $4}' | grep -qE "[:.]${PORT}$"; then
  echo "listening"
else
  echo "FAIL: nothing listens on port $PORT. Check: podman logs ds4-server" >&2
  exit 1
fi

echo
echo "==> GET /v1/models"
curl -sS --max-time 20 "$BASE/v1/models" -o "$TMP/models.json"
python3 - "$TMP/models.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
ids = [m.get("id") for m in d.get("data", [])]
print("models:", ids)
if not ids:
    sys.exit("FAIL: no models returned")
PY

echo
echo "==> POST /v1/chat/completions (complete answer, not truncated)"
cat > "$TMP/request.json" <<JSON
{"model": "${MODEL_ID}",
 "messages": [{"role": "user", "content": "Reply with exactly this and nothing else: server ok"}],
 "stream": false,
 "max_tokens": 1024}
JSON

START=$(date +%s.%N)
curl -sS --max-time 300 "$BASE/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  --data-binary "@$TMP/request.json" \
  -o "$TMP/reply.json"
END=$(date +%s.%N)

python3 - "$TMP/reply.json" "$START" "$END" <<'PY'
import json, sys
path, start, end = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
try:
    d = json.load(open(path, encoding="utf-8"))
except Exception as exc:
    print("FAIL: response is not JSON:", exc)
    print(open(path, encoding="utf-8", errors="replace").read()[:400])
    sys.exit(1)
if "error" in d:
    print("FAIL: server returned an error:", d["error"])
    sys.exit(1)
choice = d["choices"][0]
msg = choice["message"]
reasoning = msg.get("reasoning_content") or ""
print("content       :", repr((msg.get("content") or "").strip()))
print("finish_reason :", choice.get("finish_reason"))
print("reasoning     :", f"{len(reasoning)} chars")
print("usage         :", d.get("usage"))
print(f"wall          : {end - start:.2f} s")
if choice.get("finish_reason") == "length":
    print("WARN: answer hit max_tokens; it is truncated.")
PY

echo
echo "==> Streaming: time to first token and decode speed"
python3 - "$BASE" "$MODEL_ID" <<'PY'
import json, sys, time, urllib.request

base, model = sys.argv[1], sys.argv[2]
body = json.dumps({
    "model": model,
    "messages": [{"role": "user", "content": "Write one short sentence about the ocean."}],
    "stream": True,
    "max_tokens": 1200,
}).encode()

req = urllib.request.Request(
    f"{base}/v1/chat/completions",
    data=body,
    headers={"Content-Type": "application/json"},
)

t0 = time.time()
first_any = None
first_content = None
pieces = []
with urllib.request.urlopen(req, timeout=300) as resp:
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
        delta = (d.get("choices") or [{}])[0].get("delta") or {}
        if delta.get("reasoning_content"):
            if first_any is None:
                first_any = time.time()
        piece = delta.get("content") or ""
        if piece:
            if first_any is None:
                first_any = time.time()
            if first_content is None:
                first_content = time.time()
            pieces.append(piece)
t_end = time.time()

answer = "".join(pieces).strip()
if first_any is None:
    sys.exit("FAIL: stream produced no tokens")
if first_content is None:
    sys.exit("FAIL: stream produced reasoning but no answer text")

print("answer    :", answer[:200])
print(f"ttft      : {first_any - t0:.2f} s  (first token, reasoning counts)")
print(f"answer at : {first_content - t0:.2f} s  (first visible answer token)")
decode = t_end - first_content
chars = len(answer)
print(f"decode    : {decode:.2f} s for {chars} chars")
if decode > 0:
    print(f"speed     : {chars / decode:.1f} chars/s")
PY

echo
echo "OK: ds4 server answers on $BASE/v1"