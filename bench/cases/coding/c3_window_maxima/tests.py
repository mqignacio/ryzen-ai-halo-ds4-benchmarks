def _t_classic(mod):
    assert mod.window_maxima([1, 3, -1, -3, 5, 3, 6, 7], 3) == [3, 3, 5, 5, 6, 7]


def _t_k_one(mod):
    assert mod.window_maxima([4, 2, 9], 1) == [4, 2, 9]


def _t_k_equals_len(mod):
    assert mod.window_maxima([4, 2, 9], 3) == [9]


def _t_k_greater_than_len(mod):
    assert mod.window_maxima([4, 2, 9], 4) == []


def _t_k_zero(mod):
    assert mod.window_maxima([4, 2, 9], 0) == []


def _t_empty(mod):
    assert mod.window_maxima([], 1) == []


def _t_length(mod):
    values = [5, 1, 7, 2, 8, 3]
    for k in range(1, len(values) + 1):
        assert len(mod.window_maxima(values, k)) == len(values) - k + 1


def _t_single_element(mod):
    assert mod.window_maxima([7], 1) == [7]


CASES = [
    ("classic", _t_classic),
    ("k_one", _t_k_one),
    ("k_equals_len", _t_k_equals_len),
    ("k_greater_than_len", _t_k_greater_than_len),
    ("k_zero", _t_k_zero),
    ("empty", _t_empty),
    ("length", _t_length),
    ("single_element", _t_single_element),
]