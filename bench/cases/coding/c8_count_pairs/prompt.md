# Case 8 — make it faster

Write a function `count_pairs(values, target)` that returns the number of index
pairs `(i, j)` with `i < j` and `values[i] + values[j] == target`.

The obvious double loop is O(n^2) and is too slow here. `values` can hold up to
200,000 integers and the function must finish in a couple of seconds, so aim for
O(n) expected time.

Duplicate values count as separate indices. For example `[2, 2, 2]` with target
`4` has three pairs.

Examples:

```
count_pairs([1, 2, 3, 4], 5)   -> 2
count_pairs([1, 1, 1], 2)      -> 3
count_pairs([], 5)             -> 0
```

Signature:

```python
def count_pairs(values, target) -> int:
    ...
```