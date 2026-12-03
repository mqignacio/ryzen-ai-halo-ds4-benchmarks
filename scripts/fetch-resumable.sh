#!/usr/bin/env bash
# Download one large file from the Hugging Face Hub with resumable range requests.
#
# Why this exists, and why `hf download` is not used for the big file:
#
#   * `hf download` uses the Xet chunk store for a file this size. On 2026-12-02
#     it failed at about 80% of 340.60 GiB with "CAS Client Error: Request
#     middleware error" against us.aws.cdn.hf.co, and it deleted the partial file
#     on the way out. Eight hours of transfer were lost.
#   * The plain `hf` HTTP path refuses this file: "The file is too large to be
#     downloaded using the regular download method."
#   * The signed CDN URL does serve HTTP range requests. `curl -r` returns
#     `206` with `content-range: bytes a-b/TOTAL`, so any number of byte ranges
#     can be fetched in parallel and each one resumes from the bytes already on
#     disk.
#
# So: split the file into contiguous parts, fetch the incomplete parts with a
# fresh signed URL each pass, concatenate, then verify the exact byte count and
# the SHA-256 from the Hub. A killed run, a dropped link, or an expired URL costs
# at most the last 15 minutes of transfer.
#
# Usage:
#   scripts/fetch-resumable.sh <repo> <file> <bytes> <sha256> [parts]
#
# Example:
#   scripts/fetch-resumable.sh antirez/deepseek-v4.1-flash-gguf \
#     DeepSeek-V4.1-Flash-1017-IQ2_XXS-Q2_K-imatrix.gguf \
#     365713686528 5296e85ff64b42ecb62c8d0c0c54e1caa07e3df8e93112f2365ebbaed62ce93a 4
#
# Safe to re-run. Progress is the sum of the part sizes.

set -euo pipefail

REPO="${1:?repo, e.g. antirez/deepseek-v4.1-flash-gguf}"
FILE="${2:?file name in the repo}"
BYTES="${3:?exact byte count}"
SHA256="${4:?expected sha256 of the whole file}"
PARTS="${5:-4}"

MODELS_DIR="${MODELS_DIR:-$HOME/ds4}"
WORK_DIR="$MODELS_DIR/.parts/$FILE"
TARGET="$MODELS_DIR/$FILE"
ATTEMPT_MAX_S="${ATTEMPT_MAX_S:-300}"       # one curl attempt, then refresh the URL
DEADLINE_S="${DEADLINE_S:-86400}"          # give up after a day
RESOLVE="https://huggingface.co/$REPO/resolve/main/$FILE"

mkdir -p "$WORK_DIR"

# Record the process group so a stop kills the part downloads too, not just this
# script. The part fetchers run in subshells, and a bare `kill <pid>` leaves them
# writing into the part files. Stop with:
#   kill -TERM -$(cat "$WORK_DIR/pgid")
echo "$$" > "$WORK_DIR/pgid"

log() { echo "[$(date +%H:%M:%S)] $*"; }

# A fresh signed URL. They expire in about an hour, so every pass asks again.
signed_url() {
  curl -sSI --max-time 60 "$RESOLVE" \
    | awk 'tolower($1) == "location:" {sub(/^[^:]*: /, ""); sub(/\r$/, ""); print; exit}'
}

# Bytes already on disk across all parts.
have_bytes() {
  local total=0 f
  for ((i = 0; i < PARTS; i++)); do
    f=$(printf '%s/part%02d' "$WORK_DIR" "$i")
    [[ -f "$f" ]] && total=$(( total + $(stat -c %s "$f") ))
  done
  echo "$total"
}

if [[ -f "$TARGET" && "$(stat -c %s "$TARGET")" -eq "$BYTES" ]]; then
  log "already downloaded: $TARGET is $BYTES bytes"
  exit 0
fi

# Part geometry: contiguous, exact, last part takes the remainder.
PER=$(( BYTES / PARTS ))
log "target  : $TARGET"
log "size    : $BYTES bytes in $PARTS parts of about $(( PER / 1024 / 1024 )) MiB"
log "work dir: $WORK_DIR"

start_ts=$(date +%s)
while :; do
  done_bytes=$(have_bytes)
  if [[ "$done_bytes" -ge "$BYTES" ]]; then break; fi

  elapsed=$(( $(date +%s) - start_ts ))
  if [[ "$elapsed" -gt "$DEADLINE_S" ]]; then
    log "ERROR: gave up after ${elapsed}s with $done_bytes of $BYTES bytes"
    exit 1
  fi

  URL=$(signed_url)
  if [[ -z "$URL" ]]; then
    log "no signed URL returned; retrying in 30s"
    sleep 30
    continue
  fi

  # Prove the URL honours a byte range before trusting it with an append.
  range_code=$(curl -sS -L --max-time 60 -r 0-0 -o /dev/null -w '%{http_code}' "$URL" || true)
  if [[ "$range_code" != "206" ]]; then
    log "the CDN answered $range_code to a range request, not 206; retrying in 30s"
    sleep 30
    continue
  fi

  log "pass: $done_bytes / $BYTES bytes ($(python3 -c "print(f'{$done_bytes/$BYTES*100:.2f}%')"))"

  pids=()
  for ((i = 0; i < PARTS; i++)); do
    base=$(( i * PER ))
    end=$(( i == PARTS - 1 ? BYTES - 1 : base + PER - 1 ))
    part=$(printf '%s/part%02d' "$WORK_DIR" "$i")
    want=$(( end - base + 1 ))

    (
      # Each pass gives a part up to 20 attempts, so a stalled link costs the
      # pass, not the part.
      for attempt in $(seq 1 20); do
        got=0
        [[ -f "$part" ]] && got=$(stat -c %s "$part")
        [[ "$got" -ge "$want" ]] && exit 0

        from=$(( base + got ))
        need=$(( want - got ))
        cur="$part.cur"
        # Fetch into a scratch file, then append at most the bytes this part still
        # needs. Appending curl's output directly let a repeated range land in the
        # part twice and corrupt it: on 2026-12-03 four parts grew past their
        # range, were truncated, and the assembled file had the right size and the
        # wrong SHA-256. The cap makes a duplicate harmless. The cost is that a
        # kill loses the current attempt's scratch file, which is at most
        # ATTEMPT_MAX_S of transfer.
        rm -f "$cur"
        curl -sS -L --fail --max-time "$ATTEMPT_MAX_S" \
             -r "$from-$end" -o "$cur" "$URL" 2>/dev/null || true
        if [[ -f "$cur" ]]; then
          head -c "$need" "$cur" >> "$part"
          rm -f "$cur"
        fi
      done
      exit 0
    ) &
    pids+=($!)
  done
  for pid in "${pids[@]}"; do wait "$pid" || true; done

  # Check several windows of every part that just reached its full size, against
  # the CDN. A tail check alone is not enough: on 2026-12-03 a duplicated chunk
  # landed in the middle of a part and every byte after it still lined up, so the
  # tail matched while the part was wrong. Eight windows per part cost 4 MiB per
  # pass. A part that fails is deleted and fetched again, which costs one part
  # rather than the whole file.
  PROBE_CH=65536
  PROBE_N=8
  for ((i = 0; i < PARTS; i++)); do
    base=$(( i * PER ))
    end=$(( i == PARTS - 1 ? BYTES - 1 : base + PER - 1 ))
    part=$(printf '%s/part%02d' "$WORK_DIR" "$i")
    want=$(( end - base + 1 ))
    [[ -f "$part" ]] || continue
    [[ "$(stat -c %s "$part")" -eq "$want" ]] || continue

    part_bad=0
    for ((k = 1; k <= PROBE_N; k++)); do
      off=$(( base + want * k / PROBE_N - PROBE_CH ))
      [[ "$off" -lt "$base" ]] && off=$base
      last=$(( off + PROBE_CH - 1 ))
      curl -sS -L --fail --max-time 120 -r "$off-$last" -o "$part.probe" "$URL" 2>/dev/null || continue
      if ! cmp -s <(dd if="$part" bs=1 skip=$(( off - base )) count=$PROBE_CH 2>/dev/null) "$part.probe"; then
        part_bad=1
      fi
    done
    rm -f "$part.probe"
    if [[ "$part_bad" == "1" ]]; then
      log "part $i does not match the CDN; deleting it and fetching it again"
      rm -f "$part"
    fi
  done
done

log "all parts complete: $(have_bytes) bytes"

# Assemble, then prove the result instead of trusting it.
log "concatenating"
: > "$TARGET.tmp"
for ((i = 0; i < PARTS; i++)); do
  cat "$(printf '%s/part%02d' "$WORK_DIR" "$i")" >> "$TARGET.tmp"
done

actual=$(stat -c %s "$TARGET.tmp")
if [[ "$actual" -ne "$BYTES" ]]; then
  log "ERROR: assembled file is $actual bytes, expected $BYTES. Keeping $TARGET.tmp"
  exit 1
fi

log "size ok: $actual bytes. Verifying sha256 (this reads 340 GiB, expect a few minutes)"
digest=$(sha256sum "$TARGET.tmp" | awk '{print $1}')
if [[ "$digest" != "$SHA256" ]]; then
  log "ERROR: sha256 is $digest, expected $SHA256. Keeping $TARGET.tmp"
  exit 1
fi

mv "$TARGET.tmp" "$TARGET"
rm -rf "$WORK_DIR"
log "OK: $TARGET is $BYTES bytes, sha256 $digest"
log "removed the part files"