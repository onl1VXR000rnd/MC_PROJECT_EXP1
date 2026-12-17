"""Configuration schema loading and validation."""

from __future__ import annotations

import json
from pathlib import Path

SCHEMA_PATH = Path(__file__).resolve().parents[3] / "schemas" / "param_schema.json"


def load_schema(path: str | Path | None = None) -> dict:
    with open(path or SCHEMA_PATH, encoding="utf-8") as fh:
        return json.load(fh)


from mclab.config.validator import validate_config  # noqa: E402

__all__ = ["SCHEMA_PATH", "load_schema", "validate_config"]
