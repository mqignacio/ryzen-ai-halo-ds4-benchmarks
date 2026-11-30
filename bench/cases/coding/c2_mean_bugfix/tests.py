def _t_empty(mod):
    assert mod.mean([]) is None


def _t_single(mod):
    assert mod.mean([5]) == 5.0


def _t_four(mod):
    assert mod.mean([1, 2, 3, 4]) == 2.5


def _t_floats(mod):
    assert mod.mean([2.5, 3.5]) == 3.0


def _t_negative(mod):
    assert mod.mean([-2, 0, 2]) == 0.0


def _t_not_off_by_one(mod):
    # the original bug divided by len-1, which gives 2.0 here instead of 1.5
    assert mod.mean([1, 2]) == 1.5


CASES = [
    ("empty", _t_empty),
    ("single", _t_single),
    ("four", _t_four),
    ("floats", _t_floats),
    ("negative", _t_negative),
    ("not_off_by_one", _t_not_off_by_one),
]