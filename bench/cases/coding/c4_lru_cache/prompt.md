# Case 4 — small data structure

Write a class `LRUCache` with a fixed capacity that evicts the least recently
used entry when it is full.

```python
class LRUCache:
    def __init__(self, capacity): ...
    def get(self, key): ...          # return the value, or -1 when absent
    def put(self, key, value): ...
```

Rules:

- `get(key)` counts as a use. `put` on an existing key updates the value and
  also counts as a use.
- When `put` adds a new key to a full cache, the least recently used key is
  removed first.
- Capacity is at least 1.

Example with capacity 2:

```
put(1, 1); put(2, 2)
get(1)      -> 1
put(3, 3)   # evicts key 2
get(2)      -> -1
get(3)      -> 3
```

`get` and `put` should each run in O(1) expected time.

Signature:

```python
class LRUCache:
    ...
```