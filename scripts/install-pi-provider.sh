#!/usr/bin/env bash
# Merge the ds4 provider from pi/models.ds4.json into ~/.pi/agent/models.json.
#
# Backs up the live file first, keeps every other provider untouched, and
# re-validates the JSON before writing. Safe to re-run.
#
# Note: every contextWindow here equals the largest ctx that the benchmark ladder
# proved on this box, and scripts/models.sh starts each profile at the same value.
# The two must agree: if pi believes it has more room than the server, it
# overflows. The AMD playbook says 131072 for V4 Flash, which is smaller than what
# the ladder proved here.
#
# Usage: scripts/install-pi-provider.sh

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FRAGMENT="$REPO_DIR/pi/models.ds4.json"
TARGET="$HOME/.pi/agent/models.json"

if [[ ! -f "$FRAGMENT" ]]; then
  echo "ERROR: fragment not found: $FRAGMENT" >&2
  exit 1
fi
mkdir -p "$(dirname "$TARGET")"

if [[ -f "$TARGET" ]]; then
  BACKUP="$TARGET.bak-$(date +%Y%m%d-%H%M%S)"
  cp -p "$TARGET" "$BACKUP"
  echo "==> Backed up $TARGET -> $BACKUP"
else
  echo "==> No existing $TARGET, creating it"
  echo '{"providers":{}}' > "$TARGET"
fi

python3 - "$TARGET" "$FRAGMENT" <<'PY'
import json, sys

target, fragment = sys.argv[1], sys.argv[2]
with open(target, encoding="utf-8") as f:
    live = json.load(f)
with open(fragment, encoding="utf-8") as f:
    add = json.load(f)

if not isinstance(live.get("providers"), dict):
    live["providers"] = {}

before = sorted(live["providers"])
live["providers"].update(add["providers"])

text = json.dumps(live, indent=2, ensure_ascii=False) + "\n"
json.loads(text)  # re-validate before writing

with open(target, "w", encoding="utf-8") as f:
    f.write(text)

after = sorted(live["providers"])
print("providers before:", before)
print("providers after :", after)
print("ds4 model ids   :", [m["id"] for m in live["providers"]["ds4"]["models"]])
PY

echo
echo "OK: ds4 provider installed in $TARGET"
echo "Select it in pi with: /model  ->  ds4/deepseek-v4-flash"