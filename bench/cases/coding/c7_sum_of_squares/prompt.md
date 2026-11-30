# Case 7 — integer precision

Write a function `sum_of_squares(values)` that returns the exact sum of the
squares of the integers in `values`.

Rules:

- The result must be exact for integers of any size. Do not route the values
  through floating point.
- The result is an `int`, never a `float`.
- `values` may be empty; then return `0`.
- If any element is not an `int`, raise `TypeError`. A `bool` counts as not an
  `int` for this function.

Examples:

```
sum_of_squares([3, 4])        -> 25
sum_of_squares([10**10])      -> 10**20
sum_of_squares([2**70, 1])    -> 2**140 + 1
```

Signature:

```python
def sum_of_squares(values) -> int:
    ...
```