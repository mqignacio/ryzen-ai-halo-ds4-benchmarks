# Case 5 — parsing

Write a function `parse_fields(line)` that parses a log line of
`key=value` pairs separated by single spaces.

Rules:

- Split each pair on the **first** `=` only, so `a=b=c` gives `{"a": "b=c"}`.
- A value may be wrapped in double quotes. A quoted value may contain spaces
  and `=` signs. The quotes are removed from the result.
- A segment with no `=` at all is malformed: raise `ValueError`.
- A segment that opens a double quote and never closes it is also malformed:
  raise `ValueError`.
- An empty line returns `{}`.
- Keys and values are returned as strings, unchanged apart from the quotes.

Examples:

```
parse_fields('user=ann action=login')      -> {'user': 'ann', 'action': 'login'}
parse_fields('msg="hello world" id=7')     -> {'msg': 'hello world', 'id': '7'}
parse_fields('x="a=b c"')                  -> {'x': 'a=b c'}
```

Signature:

```python
def parse_fields(line: str) -> dict:
    ...
```