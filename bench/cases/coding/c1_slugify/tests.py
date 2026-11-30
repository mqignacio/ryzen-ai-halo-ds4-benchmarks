def _t_basic(mod):
    assert mod.slugify("Hello, World!") == "hello-world"


def _t_runs_collapse(mod):
    assert mod.slugify("  A   B  ") == "a-b"


def _t_accents_drop(mod):
    assert mod.slugify("Caf\u00e9 D\u00e9j\u00e0 Vu") == "caf-d-j-vu"


def _t_digits_kept(mod):
    assert mod.slugify("Version 2.0 Release") == "version-2-0-release"


def _t_all_punctuation(mod):
    assert mod.slugify("---") == ""


def _t_empty(mod):
    assert mod.slugify("") == ""


def _t_leading_trailing(mod):
    assert mod.slugify("!!alpha beta??") == "alpha-beta"


CASES = [
    ("basic", _t_basic),
    ("runs_collapse", _t_runs_collapse),
    ("accents_drop", _t_accents_drop),
    ("digits_kept", _t_digits_kept),
    ("all_punctuation", _t_all_punctuation),
    ("empty", _t_empty),
    ("leading_trailing", _t_leading_trailing),
]