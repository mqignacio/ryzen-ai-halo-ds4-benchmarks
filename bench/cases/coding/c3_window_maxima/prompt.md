# Case 3 — off-by-one edge case

Write a function `window_maxima(values, k)` that returns a list holding the
maximum of every contiguous window of length `k`.

Return `[]` when `k <= 0`, when `k > len(values)`, or when `values` is empty.

The number of results is always `len(values) - k + 1` when a result is returned.

Examples:

```
window_maxima([1, 3, -1, -3, 5, 3, 6, 7], 3) -> [3, 3, 5, 5, 6, 7]
window_maxima([4, 2, 9], 1)                  -> [4, 2, 9]
window_maxima([4, 2, 9], 3)                  -> [9]
window_maxima([4, 2, 9], 4)                  -> []
```

Signature:

```python
def window_maxima(values, k):
    ...
```