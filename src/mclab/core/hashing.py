"""RNG, seed spawning, config hashing, and JSON-safe serialization (FINAL 17.1, 17.14, 17.19)."""

from __future__ import annotations

import hashlib
import json

import numpy as np
import pandas as pd


def make_rng(seed: int | np.random.SeedSequence) -> np.random.Generator:
    """Deterministic Generator from an integer seed or a SeedSequence."""
    return np.random.default_rng(seed)


def spawn_seeds(seed: int, n: int) -> list[np.random.SeedSequence]:
    """n independent child SeedSequences via SeedSequence.spawn (never hash() or time)."""
    if n < 0:
        raise ValueError("spawn_seeds: n must be >= 0")
    return list(np.random.SeedSequence(seed).spawn(n))


def config_hash(cfg: dict) -> str:
    """SHA-256 of the config as sorted-key compact JSON (audit trail of every setting)."""
    blob = json.dumps(cfg, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def to_jsonable(o):
    """Convert numpy/pandas values to JSON types; NaN/Inf become None (FINAL 14.1)."""
    if isinstance(o, dict):
        return {str(k): to_jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [to_jsonable(v) for v in o]
    if isinstance(o, np.ndarray):
        return to_jsonable(o.tolist())
    if isinstance(o, np.generic):
        o = o.item()
    if isinstance(o, float) and not np.isfinite(o):
        return None
    if isinstance(o, pd.Timestamp):
        return o.strftime("%Y-%m-%dT%H:%M:%SZ")
    return o
