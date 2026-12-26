"""Versioned, bounded, offline procedural-world description (no Blender dependency)."""
import hashlib
import json
import math
from pathlib import Path
import random
import re

MAX_BYTES = 4096
FIELDS = {"schema_version", "world_id", "seed", "rows", "columns", "spacing", "min_height", "max_height"}


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate manifest key: {key}")
        result[key] = value
    return result


def validate_world(spec):
    if not isinstance(spec, dict) or set(spec) != FIELDS:
        raise ValueError("Expected exactly the version 1 world fields")
    if type(spec["schema_version"]) is not int or spec["schema_version"] != 1:
        raise ValueError("Unsupported world schema version")
    name = spec["world_id"]
    if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,47}", name):
        raise ValueError("Invalid world_id")
    for key, low, high in (("seed", 0, 2**32-1), ("rows", 2, 4), ("columns", 2, 4)):
        value = spec[key]
        if type(value) is not int or not low <= value <= high:
            raise ValueError(f"Invalid {key}: expected integer {low}..{high}")
    for key, low, high in (("spacing", 3, 5), ("min_height", 1, 4), ("max_height", 1, 6)):
        value = spec[key]
        if type(value) not in (int, float) or not low <= value <= high or not math.isfinite(value):
            raise ValueError(f"Invalid {key}: expected finite number {low}..{high}")
    if spec["max_height"] < spec["min_height"]:
        raise ValueError("max_height must be at least min_height")
    # Canonicalize numeric fields so 3 and 3.0 identify the same world.
    return {**spec, **{key: float(spec[key]) for key in ("spacing", "min_height", "max_height")}}


def read_world(path):
    with Path(path).open("rb") as source:
        data = source.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Manifest exceeds 4096 bytes")
    return validate_world(json.loads(data.decode("utf-8"), object_pairs_hook=_unique_pairs))


def world_digest(spec):
    canonical = json.dumps(validate_world(spec), sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def building_layout(spec):
    """Stable object IDs and positions, deterministic heights from the seed."""
    spec = validate_world(spec)
    rng = random.Random(spec["seed"])
    buildings = []
    for row in range(spec["rows"]):
        for column in range(spec["columns"]):
            buildings.append({
                "id": f"habitat-{row:02d}-{column:02d}",
                "x": (column - (spec["columns"] - 1) / 2) * spec["spacing"],
                "y": (row - (spec["rows"] - 1) / 2) * spec["spacing"],
                "height": round(spec["min_height"] + rng.random() * (spec["max_height"] - spec["min_height"]), 3),
            })
    return buildings
