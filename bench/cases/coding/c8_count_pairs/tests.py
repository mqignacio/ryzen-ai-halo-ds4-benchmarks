import signal


class _Timeout(Exception):
    pass


def _with_limit(seconds, fn):
    def handler(signum, frame):
        raise _Timeout(f"exceeded {seconds}s")
    old = signal.signal(signal.SIGALRM, handler)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)


def _t_basic(mod):
    assert mod.count_pairs([1, 2, 3, 4], 5) == 2


def _t_duplicates(mod):
    assert mod.count_pairs([1, 1, 1], 2) == 3


def _t_empty(mod):
    assert mod.count_pairs([], 5) == 0


def _t_single(mod):
    assert mod.count_pairs([5], 10) == 0


def _t_all_pairs_same(mod):
    assert mod.count_pairs([2, 2, 2, 2], 4) == 6


def _t_negatives(mod):
    # only (-3, 7) sums to 4
    assert mod.count_pairs([-3, 1, 4, 2, 7], 4) == 1


def _t_large_input_is_linear(mod):
    # 200,000 values, target 199,999: exactly 100,000 pairs.
    values = list(range(200000))

    def run():
        return mod.count_pairs(values, 199999)

    result = _with_limit(4, run)
    assert result == 100000, f"got {result}"


CASES = [
    ("basic", _t_basic),
    ("duplicates", _t_duplicates),
    ("empty", _t_empty),
    ("single", _t_single),
    ("all_pairs_same", _t_all_pairs_same),
    ("negatives", _t_negatives),
    ("large_input_is_linear", _t_large_input_is_linear),
]