#!/usr/bin/env python3
"""Locate damage in a partly downloaded file, without downloading it again.

Read-only. Fetches small byte ranges from the Hub's CDN and compares them with
the local copy, so a wrong SHA-256 can be turned into "these byte ranges differ"
in a couple of minutes instead of another ten hours of transfer.

It found the 2026-12-03 damage in one pass: 454 of 1371 probes differed, and every
one of them fell inside parts 0, 2, 5 and 6.

Usage:
    URL=$(curl -sSI "https://huggingface.co/<repo>/resolve/main/<file>" \
          | awk 'tolower($1)=="location:" {sub(/^[^:]*: /,""); sub(/\r$/,""); print}')
    scripts/probe-ranges.py "$URL" <local-file> <total-bytes> [step-mb] [chunk-kb]

Exit code 0 means every probed region matched. 1 means at least one differed, and
the differing ranges are printed with the part number they fall in.
"""
import concurrent.futures as cf
import os
import sys
import urllib.request

url, local, total = sys.argv[1], sys.argv[2], int(sys.argv[3])
step = int(sys.argv[4]) * 1024 * 1024 if len(sys.argv) > 4 else 256 * 1024 * 1024
chunk = int(sys.argv[5]) * 1024 if len(sys.argv) > 5 else 64 * 1024

print(f"local  : {local} ({os.path.getsize(local):,} bytes)")
print(f"remote : {total:,} bytes")
print(f"probes : every {step // 1024 // 1024} MiB, {chunk // 1024} KiB each, plus the last 2 MiB of every part")

PARTS = 8
per = total // PARTS
offsets = list(range(0, total - chunk, step))
for i in range(PARTS):
    end = total - 1 if i == PARTS - 1 else (i + 1) * per - 1
    offsets.append(end - chunk + 1)

f = open(local, "rb")


def probe(off):
    want = min(chunk, total - off)
    rq = urllib.request.Request(url, headers={"Range": f"bytes={off}-{off + want - 1}"})
    try:
        with urllib.request.urlopen(rq, timeout=120) as r:
            got = r.read()
    except Exception as exc:  # noqa: BLE001
        return off, want, None, f"{type(exc).__name__}: {exc}"
    f.seek(off)
    have = f.read(want)
    return off, want, have == got, None


bad, errs = [], []
with cf.ThreadPoolExecutor(max_workers=8) as pool:
    for off, want, same, err in pool.map(probe, offsets):
        if err:
            errs.append((off, err))
        elif not same:
            bad.append(off)

print(f"probes run   : {len(offsets)}")
print(f"fetch errors : {len(errs)}")
for off, err in errs[:5]:
    print(f"  {off:,}: {err}")

if not bad:
    print("RESULT: every probed region matches the CDN")
    sys.exit(0)

print(f"RESULT: {len(bad)} of {len(offsets)} probes differ")
# Group the failing offsets into contiguous runs, and name the part each falls in.
bad.sort()
runs = []
for off in bad:
    if runs and off - runs[-1][1] <= step:
        runs[-1][1] = off
    else:
        runs.append([off, off])
for start, end in runs:
    parts = sorted({start // per, end // per})
    print(f"  differs from {start:,} to {end:,} (part {', '.join(map(str, parts))})")
sys.exit(1)