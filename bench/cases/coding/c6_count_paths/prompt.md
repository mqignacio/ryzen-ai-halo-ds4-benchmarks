# Case 6 — counting paths

Write a function `count_paths(grid)` that counts the number of paths from the
top-left cell to the bottom-right cell.

- `grid` is a list of equal-length strings. `.` is open, `#` is blocked.
- From a cell you may move only right or down.
- If the start or the end cell is blocked, return `0`.
- If `grid` is empty or has no columns, return `0`.
- The start and the end may be the same cell; then there is one path.
- The function must work for grids up to 100 rows by 100 columns.

Examples:

```
count_paths(["...",
             "..."])          -> 3
count_paths(["..",
             ".."])           -> 2
count_paths(["..#.",
             "##.#"])         -> 0
count_paths(["."])            -> 1
```

Signature:

```python
def count_paths(grid) -> int:
    ...
```