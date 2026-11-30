#!/usr/bin/env python3
"""Read the architectural context limit straight out of a GGUF header.

The server does not print the model's architectural maximum, and `/v1/models`
reports the *running* `--ctx` instead. So the only honest source for
"architectural max" is the file itself.

Only the metadata block is read (the first few KB), never the tensor data, so
this is fast even on a 137 GiB file.

Usage:
    python3 bench/gguf_meta.py ~/ds4/Some-Model.gguf
"""

import json
import os
import struct
import sys

# GGUF value type ids -> (struct format char, byte size)
_SCALAR = {0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i", 6: "f", 7: "?", 10: "Q", 11: "q", 12: "d"}
_ARRAY = 9
_STRING = 8


def _read(f, fmt):
    size = struct.calcsize(fmt)
    buf = f.read(size)
    if len(buf) != size:
        raise EOFError("truncated GGUF header")
    return struct.unpack(fmt, buf)[0]


def _read_str(f):
    n = _read(f, "<Q")
    return f.read(n).decode("utf-8", "replace")


def _read_value(f, vtype):
    if vtype in _SCALAR:
        return _read(f, "<" + _SCALAR[vtype])
    if vtype == _STRING:
        return _read_str(f)
    if vtype == _ARRAY:
        item_type = _read(f, "<I")
        count = _read(f, "<Q")
        return [_read_value(f, item_type) for _ in range(count)]
    raise ValueError(f"unknown GGUF value type {vtype}")


def read_metadata(path):
    """Return the GGUF metadata dict (keys are dotted strings)."""
    with open(path, "rb") as f:
        magic = f.read(4)
        if magic != b"GGUF":
            raise ValueError(f"{path} is not a GGUF file (magic {magic!r})")
        _read(f, "<I")          # version
        _read(f, "<Q")          # tensor count
        n_kv = _read(f, "<Q")   # metadata pair count
        meta = {}
        for _ in range(n_kv):
            key = _read_str(f)
            meta[key] = _read_value(f, _read(f, "<I"))
    return meta


def architectural_context(path):
    """Return (architecture, architectural_max_ctx) for a GGUF file."""
    meta = read_metadata(path)
    arch = meta.get("general.architecture", "")
    value = meta.get(f"{arch}.context_length")
    if value is None:
        raise KeyError(f"{os.path.basename(path)}: no '{arch}.context_length' in GGUF metadata")
    return arch, int(value)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    arch, ctx = architectural_context(sys.argv[1])
    print(json.dumps({"file": os.path.basename(sys.argv[1]), "architecture": arch,
                      "architectural_max_ctx": ctx}, indent=2))