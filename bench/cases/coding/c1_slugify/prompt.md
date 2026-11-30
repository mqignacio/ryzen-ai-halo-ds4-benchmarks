# Case 1 — string handling

Write a function `slugify(title)`.

Rules, in order:

1. Lowercase the whole string.
2. Replace every run of one or more characters that are not `a`-`z` or `0`-`9`
   with a single hyphen. This includes spaces, punctuation and accented letters.
3. Strip hyphens from the start and the end.

Return the empty string when the result would be empty.

Examples:

```
slugify("Hello, World!")   -> "hello-world"
slugify("  A   B  ")       -> "a-b"
slugify("Version 2.0")     -> "version-2-0"
```

Signature:

```python
def slugify(title: str) -> str:
    ...
```