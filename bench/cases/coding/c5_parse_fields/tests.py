def _t_simple(mod):
    assert mod.parse_fields("user=ann action=login") == {"user": "ann", "action": "login"}


def _t_quoted_with_space(mod):
    assert mod.parse_fields('msg="hello world" id=7') == {"msg": "hello world", "id": "7"}


def _t_split_on_first_equals(mod):
    assert mod.parse_fields("a=b=c") == {"a": "b=c"}


def _t_quoted_with_equals(mod):
    assert mod.parse_fields('x="a=b c"') == {"x": "a=b c"}


def _t_malformed_raises(mod):
    try:
        mod.parse_fields("broken")
    except ValueError:
        return
    raise AssertionError("expected ValueError for a segment with no '='")


def _t_unclosed_quote_raises(mod):
    try:
        mod.parse_fields('a="b c')
    except ValueError:
        return
    raise AssertionError("expected ValueError for an unclosed double quote")


def _t_empty_line(mod):
    assert mod.parse_fields("") == {}


def _t_single_pair(mod):
    assert mod.parse_fields("only=one") == {"only": "one"}


CASES = [
    ("simple", _t_simple),
    ("quoted_with_space", _t_quoted_with_space),
    ("split_on_first_equals", _t_split_on_first_equals),
    ("quoted_with_equals", _t_quoted_with_equals),
    ("malformed_raises", _t_malformed_raises),
    ("unclosed_quote_raises", _t_unclosed_quote_raises),
    ("empty_line", _t_empty_line),
    ("single_pair", _t_single_pair),
]