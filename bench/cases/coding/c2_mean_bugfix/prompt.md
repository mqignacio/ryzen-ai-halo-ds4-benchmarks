# Case 2 — bug fix

The code below is meant to return the arithmetic mean of a list of numbers.
It is wrong.

```python
def mean(values):
    total = 0
    for v in values:
        total += v
    return total / (len(values) - 1)
```

Required behaviour:

- `mean([])` returns `None` (do not raise).
- Otherwise return the arithmetic mean as a float.

Fix the function and return the corrected version. Keep the name `mean`.

Signature:

```python
def mean(values):
    ...
```