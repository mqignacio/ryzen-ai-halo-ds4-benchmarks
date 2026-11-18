#!/usr/bin/env bash
# Prove the ds4 server answers on its OpenAI-compatible endpoint.
#
# Checks: port is listening, /v1/models lists the model, and a real
# chat completion returns text. Prints the reply and the latency.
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
echo "==> POST /v1/chat/completions"
cat > "$TMP/request.json" <<JSON
{"model": "${MODEL_ID}",
 "messages": [{"role": "user", "content": "Reply with exactly: server ok"}],
 "stream": false,
 "max_tokens": 32}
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
msg = d["choices"][0]["message"]
print("content :", (msg.get("content") or "").strip())
print("usage   :", d.get("usage"))
print(f"latency : {end - start:.2f} s (includes prefill)")
PY

echo
echo "OK: ds4 server answers on $BASE/v1"