def _t_example_sequence(mod):
    c = mod.LRUCache(2)
    c.put(1, 1)
    c.put(2, 2)
    assert c.get(1) == 1
    c.put(3, 3)
    assert c.get(2) == -1
    assert c.get(3) == 3


def _t_update_refreshes_recency(mod):
    c = mod.LRUCache(2)
    c.put(1, 1)
    c.put(2, 2)
    c.put(1, 10)          # key 1 is now most recent, key 2 least recent
    c.put(3, 3)           # evicts key 2
    assert c.get(2) == -1
    assert c.get(1) == 10
    assert c.get(3) == 3


def _t_get_refreshes_recency(mod):
    c = mod.LRUCache(2)
    c.put(1, 1)
    c.put(2, 2)
    assert c.get(1) == 1  # key 1 most recent now
    c.put(3, 3)           # evicts key 2
    assert c.get(2) == -1
    assert c.get(1) == 1


def _t_capacity_one(mod):
    c = mod.LRUCache(1)
    c.put(1, 1)
    c.put(2, 2)
    assert c.get(1) == -1
    assert c.get(2) == 2


def _t_missing_key(mod):
    c = mod.LRUCache(3)
    assert c.get(99) == -1


def _t_value_can_be_anything(mod):
    c = mod.LRUCache(2)
    c.put("k", [1, 2])
    assert c.get("k") == [1, 2]


CASES = [
    ("example_sequence", _t_example_sequence),
    ("update_refreshes_recency", _t_update_refreshes_recency),
    ("get_refreshes_recency", _t_get_refreshes_recency),
    ("capacity_one", _t_capacity_one),
    ("missing_key", _t_missing_key),
    ("value_can_be_anything", _t_value_can_be_anything),
]