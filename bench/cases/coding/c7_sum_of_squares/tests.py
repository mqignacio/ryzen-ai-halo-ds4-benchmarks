def _t_small(mod):
    assert mod.sum_of_squares([3, 4]) == 25


def _t_empty(mod):
    assert mod.sum_of_squares([]) == 0


def _t_big_exact(mod):
    assert mod.sum_of_squares([10 ** 10]) == 10 ** 20


def _t_huge_exact(mod):
    assert mod.sum_of_squares([2 ** 70, 1]) == 2 ** 140 + 1


def _t_returns_int_not_float(mod):
    result = mod.sum_of_squares([10 ** 12])
    assert isinstance(result, int) and not isinstance(result, bool), \
        f"expected int, got {type(result).__name__}"


def _t_no_float_rounding(mod):
    # 2**53 + 1 cannot be represented in a float; a float-based sum loses it
    value = 2 ** 53 + 1
    assert mod.sum_of_squares([value]) == value * value


def _t_rejects_non_int(mod):
    for bad in ([1.5], ["2"], [None], [True]):
        try:
            mod.sum_of_squares(bad)
        except TypeError:
            continue
        raise AssertionError(f"expected TypeError for {bad!r}")


CASES = [
    ("small", _t_small),
    ("empty", _t_empty),
    ("big_exact", _t_big_exact),
    ("huge_exact", _t_huge_exact),
    ("returns_int_not_float", _t_returns_int_not_float),
    ("no_float_rounding", _t_no_float_rounding),
    ("rejects_non_int", _t_rejects_non_int),
]