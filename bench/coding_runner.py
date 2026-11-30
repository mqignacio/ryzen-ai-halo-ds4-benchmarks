#!/usr/bin/env python3
"""Run one hidden test suite against one solution file.

Usage:
    python3 bench/coding_runner.py <case_dir> <solution.py>

Prints one JSON object: {"import_ok": bool, "tests": [{"test","pass","error"}],
"passed": n, "total": n}

Each test runs under its own SIGALRM limit so a hanging solution fails that test
instead of hanging the benchmark.
"""

import importlib.util
import json
import os
import signal
import sys
import traceback

PER_TEST_TIMEOUT_S = 20


class _Timeout(Exception):
    pass


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _handler(signum, frame):
    raise _Timeout(f"test exceeded {PER_TEST_TIMEOUT_S}s")


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    case_dir, solution = sys.argv[1], sys.argv[2]

    result = {"import_ok": False, "tests": [], "passed": 0, "total": 0}

    try:
        solution_mod = _load(solution, "solution")
    except Exception:
        result["error"] = "solution did not import: " + traceback.format_exc(limit=3)[-1200:]
        print(json.dumps(result))
        return

    result["import_ok"] = True

    try:
        tests_mod = _load(os.path.join(case_dir, "tests.py"), "hidden_tests")
        cases = list(tests_mod.CASES)
    except Exception:
        result["error"] = "tests did not load: " + traceback.format_exc(limit=3)[-1200:]
        print(json.dumps(result))
        return

    signal.signal(signal.SIGALRM, _handler)
    for name, fn in cases:
        signal.setitimer(signal.ITIMER_REAL, PER_TEST_TIMEOUT_S)
        try:
            fn(solution_mod)
            result["tests"].append({"test": name, "pass": True, "error": None})
        except Exception as exc:
            detail = f"{type(exc).__name__}: {exc}"
            if not isinstance(exc, (AssertionError, _Timeout)):
                detail = traceback.format_exc(limit=2)[-400:]
            result["tests"].append({"test": name, "pass": False, "error": detail})
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)

    result["passed"] = sum(1 for t in result["tests"] if t["pass"])
    result["total"] = len(result["tests"])
    print(json.dumps(result))


if __name__ == "__main__":
    main()