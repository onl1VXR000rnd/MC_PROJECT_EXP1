"""Tests for FR-M1-05 RNG, seeds, config hash, serialization (AC-05.1..AC-05.4)."""

import json

import numpy as np
import pandas as pd
import pytest

from mclab.core.hashing import config_hash, make_rng, spawn_seeds, to_jsonable


def test_ac_05_1_config_hash_key_order_independent_and_value_sensitive():
    a = {"b": 2, "a": 1, "nested": {"y": [1, 2], "x": "z"}}
    b = {"nested": {"x": "z", "y": [1, 2]}, "a": 1, "b": 2}
    c = {"b": 3, "a": 1, "nested": {"y": [1, 2], "x": "z"}}
    assert config_hash(a) == config_hash(b)
    assert config_hash(a) != config_hash(c)
    assert len(config_hash(a)) == 64


def test_ac_05_2_to_jsonable_roundtrips_numpy_and_pandas_types():
    values = {
        "np_float": np.float64(1.5),
        "np_int": np.int64(7),
        "arr": np.array([[1.0, 2.0], [3.0, 4.0]]),
        "ts": pd.Timestamp("2026-03-02 08:15:00"),
    }
    text = json.dumps(to_jsonable(values), allow_nan=False)
    back = json.loads(text)
    assert back == {
        "np_float": 1.5,
        "np_int": 7,
        "arr": [[1.0, 2.0], [3.0, 4.0]],
        "ts": "2026-03-02T08:15:00Z",
    }


def test_ac_05_3_nan_and_inf_become_null():
    out = to_jsonable({"a": float("nan"), "b": np.float64("inf"), "c": np.float64("-inf")})
    assert out == {"a": None, "b": None, "c": None}
    text = json.dumps(out, allow_nan=False)
    assert "NaN" not in text and "Infinity" not in text


def test_to_jsonable_stringifies_dict_keys_and_passes_tuples():
    out = to_jsonable({1: (np.int64(2), "x")})
    assert out == {"1": [2, "x"]}


def test_ac_05_4_spawn_seeds_is_deterministic():
    def draw(seed):
        return [make_rng(s).random(10) for s in spawn_seeds(seed, 5)]

    first, second = draw(1), draw(1)
    for a, b in zip(first, second, strict=True):
        np.testing.assert_array_equal(a, b)
    # distinct children
    assert not np.array_equal(first[0], first[1])
    assert len(spawn_seeds(1, 0)) == 0
    with pytest.raises(ValueError):
        spawn_seeds(1, -1)
