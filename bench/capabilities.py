#!/usr/bin/env python3
"""One place that says what each benchmark profile can do.

Two facts per profile, and they are different kinds of fact:

  vision      whether this checkpoint has a working image path on ROCm here.
              A vision encoder file on disk is not the same thing as a working
              path. `ds41f-q2` was recorded as no-vision from the upstream docs
              on 2026-12-02, and measured working on 2026-12-07 with the kyuz0
              1017 encoder, so it is True and the cell is a measurement.
  streaming   whether the server runs the model from disk with
              `--ssd-streaming` instead of holding it resident.

The streaming flag is not a detail. A streamed decode reads Engram tables from
the disk while it generates, so its tokens per second and a resident model's
tokens per second are not the same measurement. Every report row carries the
regime for that reason.

`regime` must agree with `MODEL_SSD` in `scripts/models.sh`, which is what the
server actually does. `bench/selftest_five_models.py` checks that they agree.
"""

PROFILES = ["v4flash-vision", "glm53-q2", "qwen38-q2", "ds41f-q2", "qwen4-q4k"]

CAPS = {
    "v4flash-vision": {"vision": True,  "streaming": False},
    "glm53-q2":       {"vision": True,  "streaming": False},
    "qwen38-q2":      {"vision": True,  "streaming": False},
    "ds41f-q2":       {"vision": True,  "streaming": True},
    # Qwen4 carries its image encoder inside the GGUF; measured working on
    # 2026-12-19 (two cases, references matched, control did not invent a case).
    "qwen4-q4k":      {"vision": True,  "streaming": False},
}

# The n/a wording is kept for a profile that has no working image path. No
# profile in this benchmark is in that state now: V4.1 was measured working with
# the kyuz0 1017 encoder on 2026-12-07, so the cell is a measurement.
VISION_NA = "n/a (no ROCm encoder for this checkpoint)"

# Long form, for the note under the table.
VISION_NA_LONG = (
    "n/a: upstream `docs/MODELS.md` says V4.1 Flash vision is currently Metal-only "
    "and `docs/STRIX_HALO.md` says it is not supported on ROCm. The 1017 vision "
    "encoder is on disk, but no ROCm path loads it, so this cell is not measured. "
    "It is not zero passes."
)

# Context ladder budget, in minutes per model. A streamed model needs its own
# number: prefill reads from the disk, so a rung costs far more wall time than
# the same rung on a resident model.
CONTEXT_BUDGET_MIN = {"default": 330, "ds41f-q2": 240}


def caps(profile):
    """The capability record for a profile, or None when it is not known."""
    return CAPS.get(profile)


def has_vision(profile):
    record = caps(profile)
    return bool(record and record["vision"])


def regime(profile):
    """'resident', 'streaming', or 'unknown' for a profile the map does not hold."""
    record = caps(profile)
    if record is None:
        return "unknown"
    return "streaming" if record["streaming"] else "resident"


def context_budget(profile, resident_min, streaming_min=None):
    """Minutes for this profile's context ladder.

    A resident model gets `resident_min`. A streamed model gets `streaming_min`
    when the caller passes one, otherwise the override in CONTEXT_BUDGET_MIN,
    otherwise `resident_min`.
    """
    record = caps(profile)
    if record is not None and record["streaming"]:
        if streaming_min is not None:
            return streaming_min
        return CONTEXT_BUDGET_MIN.get(profile, resident_min)
    return resident_min