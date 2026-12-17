"""Single-schema configuration validator (FR-M1-17, FINAL 16.3-16.6)."""

from __future__ import annotations

import math
import re


def _get(cfg, key, default=None):
    cur = cfg
    for part in key.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return default
        cur = cur[part]
    return cur


def _set(cfg, key, value):
    cur = cfg
    parts = key.split(".")
    for part in parts[:-1]:
        cur = cur.setdefault(part, {})
    cur[parts[-1]] = value


def _leaves(cfg, prefix=""):
    for k, v in cfg.items():
        path = f"{prefix}{k}"
        if isinstance(v, dict):
            yield from _leaves(v, path + ".")
        else:
            yield path, v


def _test(op, a, b=None):
    if op == "eq":
        return a == b
    if op == "ne":
        return a != b
    if op == "in":
        return a in b
    if op == "isnull":
        return a is None
    if op == "notnull":
        return a is not None
    if a is None:
        return False
    return {"lt": a < b, "le": a <= b, "gt": a > b, "ge": a >= b}[op] if isinstance(a, (int, float)) else False


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _type_ok(p, v):
    t = p["type"]
    if t == "int":
        return isinstance(v, int) and not isinstance(v, bool)
    if t == "float":
        return _is_num(v)
    if t == "bool":
        return isinstance(v, bool)
    if t == "str":
        return isinstance(v, str)
    if t == "enum":
        return v in p["choices"]
    if t == "float_list":
        return isinstance(v, list) and all(_is_num(i) for i in v)
    if t == "int_list":
        return isinstance(v, list) and all(isinstance(i, int) and not isinstance(i, bool) for i in v)
    raise ValueError(t)


def validate_config(cfg: dict, schema: dict) -> dict:
    """Validate a config against the single schema.

    Only contract/range violations are errors; principle violations (e.g. block
    length = 1) are warnings. Returns ok, errors, warnings, effective,
    changed_from_default and ignored_inactive.
    """
    errors, warnings, ignored = [], [], []
    params = {p["key"]: p for p in schema["params"]}
    for path, _ in _leaves(cfg):
        if path not in params:
            errors.append({"key": path, "code": "unknown_parameter", "msg": "parameter tidak ada di skema"})
    eff = {}
    for key, p in params.items():
        req = p.get("requires")
        active = req is None or _test("in", _get(cfg, req["key"], params[req["key"]]["default"]), req["in"])
        given = _get(cfg, key, "__missing__")
        if not active:
            if given != "__missing__":
                ignored.append(key)
            _set(eff, key, p["default"])
            continue
        v = p["default"] if given == "__missing__" else given
        _set(eff, key, v)
        if v is None:
            if p.get("required"):
                errors.append({"key": key, "code": "required", "msg": "wajib diisi"})
            continue
        if not _type_ok(p, v):
            errors.append(
                {
                    "key": key,
                    "code": "invalid_type_or_choice",
                    "msg": f"harus bertipe {p['type']}"
                    + (f" dari {p['choices']}" if p["type"] == "enum" else ""),
                }
            )
            continue
        if p["type"] == "str" and p.get("pattern") and not re.fullmatch(p["pattern"], v):
            errors.append({"key": key, "code": "pattern", "msg": p.get("pattern_msg", "format tidak valid")})
            continue
        items = v if isinstance(v, list) else [v]
        if p["type"] in ("int", "float", "float_list", "int_list"):
            for it in items:
                if "min" in p and it < p["min"]:
                    errors.append({"key": key, "code": "below_min", "msg": f"minimum {p['min']}"})
                    break
                if "max" in p and it > p["max"]:
                    errors.append({"key": key, "code": "above_max", "msg": f"maksimum {p['max']}"})
                    break
                if p.get("exclusive_min") is not None and it <= p["exclusive_min"]:
                    errors.append(
                        {
                            "key": key,
                            "code": "not_above_exclusive_min",
                            "msg": f"harus > {p['exclusive_min']}",
                        }
                    )
                    break
        for w in p.get("warn", []):
            if _test(w["op"], v, w.get("value")):
                warnings.append({"key": key, "msg": w["msg"]})
    for r in schema.get("rules", []):
        c = r["if"]
        if not _test(c["op"], _get(eff, c["key"]), c.get("value")):
            continue
        th = r.get("then")
        if th is None or not _test(th["op"], _get(eff, th["key"]), th.get("value")):
            (errors if r["severity"] == "error" else warnings).append(
                {"key": r["id"], "code": r["id"], "msg": r["msg"]}
            )
    changed = [k for k in params if _get(eff, k) != params[k]["default"]]
    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "effective": eff,
        "changed_from_default": changed,
        "ignored_inactive": ignored,
    }
