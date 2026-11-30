#!/usr/bin/env python3
"""Prove every hidden test suite can pass and can fail.

A test suite that has never gone red is not a test suite. For each coding case
this runs the hidden tests twice:

  * against a correct reference implementation -> every test must pass
  * against a deliberately wrong implementation -> at least one test must fail

Usage:
    python3 bench/selfcheck_cases.py
"""

import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CASES_DIR = os.path.join(HERE, "cases", "coding")
RUNNER = os.path.join(HERE, "coding_runner.py")

GOOD = {
    "c1_slugify": '''
import re
def slugify(title):
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
''',
    "c2_mean_bugfix": '''
def mean(values):
    if not values:
        return None
    return sum(values) / len(values)
''',
    "c3_window_maxima": '''
from collections import deque
def window_maxima(values, k):
    if not values or k <= 0 or k > len(values):
        return []
    out, dq = [], deque()
    for i, v in enumerate(values):
        while dq and values[dq[-1]] <= v:
            dq.pop()
        dq.append(i)
        if dq[0] <= i - k:
            dq.popleft()
        if i >= k - 1:
            out.append(values[dq[0]])
    return out
''',
    "c4_lru_cache": '''
from collections import OrderedDict
class LRUCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.data = OrderedDict()
    def get(self, key):
        if key not in self.data:
            return -1
        self.data.move_to_end(key)
        return self.data[key]
    def put(self, key, value):
        if key in self.data:
            self.data.move_to_end(key)
        self.data[key] = value
        if len(self.data) > self.capacity:
            self.data.popitem(last=False)
''',
    "c5_parse_fields": '''
import shlex
def parse_fields(line):
    if not line.strip():
        return {}
    out = {}
    for segment in shlex.split(line):
        if "=" not in segment:
            raise ValueError(f"no '=' in {segment!r}")
        key, value = segment.split("=", 1)
        out[key] = value
    return out
''',
    "c6_count_paths": '''
def count_paths(grid):
    if not grid or not grid[0]:
        return 0
    rows, cols = len(grid), len(grid[0])
    if grid[0][0] == "#" or grid[-1][-1] == "#":
        return 0
    dp = [[0] * cols for _ in range(rows)]
    dp[0][0] = 1
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == "#":
                dp[r][c] = 0
                continue
            if r == 0 and c == 0:
                continue
            dp[r][c] = (dp[r-1][c] if r else 0) + (dp[r][c-1] if c else 0)
    return dp[-1][-1]
''',
    "c7_sum_of_squares": '''
def sum_of_squares(values):
    total = 0
    for v in values:
        if isinstance(v, bool) or not isinstance(v, int):
            raise TypeError(f"expected int, got {type(v).__name__}")
        total += v * v
    return total
''',
    "c8_count_pairs": '''
from collections import Counter
def count_pairs(values, target):
    seen = Counter()
    total = 0
    for v in values:
        total += seen[target - v]
        seen[v] += 1
    return total
''',
}

BAD = {
    "c1_slugify": "def slugify(title):\n    return title.lower().replace(' ', '-')\n",
    "c2_mean_bugfix": "def mean(values):\n    return sum(values) / (len(values) - 1)\n",
    "c3_window_maxima": '''
def window_maxima(values, k):
    return [max(values[i:i+k]) for i in range(len(values) - k + 1)]
''',
    "c4_lru_cache": '''
class LRUCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.data = {}
    def get(self, key):
        return self.data.get(key, -1)
    def put(self, key, value):
        self.data[key] = value
''',
    "c5_parse_fields": '''
def parse_fields(line):
    out = {}
    for segment in line.split(" "):
        key, value = segment.split("=")
        out[key] = value
    return out
''',
    "c6_count_paths": '''
def count_paths(grid):
    rows, cols = len(grid), len(grid[0])
    dp = [[0] * cols for _ in range(rows)]
    dp[0][0] = 1
    for r in range(rows):
        for c in range(cols):
            if r == 0 and c == 0:
                continue
            dp[r][c] = (dp[r-1][c] if r else 0) + (dp[r][c-1] if c else 0)
    return dp[-1][-1]
''',
    "c7_sum_of_squares": "def sum_of_squares(values):\n    return float(sum(v * v for v in values))\n",
    "c8_count_pairs": '''
def count_pairs(values, target):
    n = 0
    for i in range(len(values)):
        for j in range(i + 1, len(values)):
            if values[i] + values[j] == target:
                n += 1
    return n
''',
}


def run(case, source):
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "solution.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write(source)
        res = subprocess.run([sys.executable, RUNNER, os.path.join(CASES_DIR, case), path],
                             capture_output=True, text=True, timeout=300)
    if res.returncode != 0:
        return {"import_ok": False, "passed": 0, "total": 0,
                "error": (res.stderr or "")[-500:]}
    return json.loads(res.stdout)


def main():
    failures = []
    print(f"{'case':<22} {'good':>10} {'bad':>10}  verdict")
    for case in sorted(GOOD):
        good = run(case, GOOD[case])
        bad = run(case, BAD[case])
        good_ok = good["import_ok"] and good["passed"] == good["total"] and good["total"] > 0
        bad_ok = (not bad["import_ok"]) or bad["passed"] < bad["total"]
        verdict = "ok" if (good_ok and bad_ok) else "PROBLEM"
        if verdict != "ok":
            failures.append(case)
        print(f"{case:<22} {good['passed']}/{good['total']:<8} {bad['passed']}/{bad['total']:<8}  {verdict}")
        if not good_ok:
            print("   good impl failed:", json.dumps(good)[:600])
        if not bad_ok:
            print("   bad impl passed every test:", json.dumps(bad)[:600])

    print()
    if failures:
        print("FAILED cases:", failures)
        sys.exit(1)
    print("OK: every hidden suite passes a correct solution and fails a wrong one.")


if __name__ == "__main__":
    main()