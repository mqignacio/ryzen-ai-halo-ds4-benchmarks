def _t_three_paths(mod):
    assert mod.count_paths(["...", "..."]) == 3


def _t_two_paths(mod):
    assert mod.count_paths(["..", ".."]) == 2


def _t_no_route(mod):
    # start and end are both open, but every route is blocked
    # (row 0 is cut at column 2, and both descend columns are blocked in row 1)
    assert mod.count_paths(["..#.", "##.#"]) == 0


def _t_single_cell(mod):
    assert mod.count_paths(["."]) == 1


def _t_single_blocked_cell(mod):
    assert mod.count_paths(["#"]) == 0


def _t_empty(mod):
    assert mod.count_paths([]) == 0
    assert mod.count_paths([""]) == 0


def _t_start_blocked(mod):
    assert mod.count_paths(["#..", "...", "..."]) == 0


def _t_end_blocked(mod):
    assert mod.count_paths(["...", "...", "..#"]) == 0


def _t_larger_grid(mod):
    # 10x10 open grid: C(18, 9) = 48620
    assert mod.count_paths(["." * 10] * 10) == 48620


CASES = [
    ("three_paths", _t_three_paths),
    ("two_paths", _t_two_paths),
    ("no_route", _t_no_route),
    ("single_cell", _t_single_cell),
    ("single_blocked_cell", _t_single_blocked_cell),
    ("empty", _t_empty),
    ("start_blocked", _t_start_blocked),
    ("end_blocked", _t_end_blocked),
    ("larger_grid", _t_larger_grid),
]