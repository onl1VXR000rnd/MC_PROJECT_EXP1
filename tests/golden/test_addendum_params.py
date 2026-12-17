import json, copy
from snip_final import validate_config
base = json.load(open("param_schema.json", encoding="utf-8"))
add = json.load(open("param_schema_addendum.json", encoding="utf-8"))
keys0 = {p["key"] for p in base["params"]}
assert not (keys0 & {p["key"] for p in add["params"]}), "tabrakan kunci dengan mc-params/0.3.0"
assert len({p["key"] for p in add["params"]}) == len(add["params"])
merged = copy.deepcopy(base)
merged["params"] += add["params"]
merged["rules"] += add["rules"]
merged["schema_version"] = "mc-params/0.4.0"
ids = [r["id"] for r in merged["rules"]]
assert len(ids) == len(set(ids))
for p in add["params"]:
    assert {"key", "level", "type", "default", "label"} <= set(p) and p["level"] in ("basic", "advanced", "expert")
cfg0 = json.load(open("config_sample.json", encoding="utf-8"))
v = validate_config(cfg0, merged)
assert v["ok"], v["errors"]                                    # config lama tetap valid (kompatibel mundur)
assert not any(k.startswith("forecast.") for k in v["changed_from_default"])
c1 = copy.deepcopy(cfg0); c1["forecast"] = {"enabled": True}
v1 = validate_config(c1, merged); assert v1["ok"], v1["errors"]
c2 = copy.deepcopy(cfg0); c2["forecast"] = {"enabled": True, "ea_audit": {"horizon_mode": "fixed"}}
v2 = validate_config(c2, merged); assert not v2["ok"] and v2["errors"][0]["code"] == "forecast_horizon_fixed_requires_bars"
c3 = copy.deepcopy(cfg0); c3["forecast"] = {"enabled": True, "ea_audit": {"horizon_mode": "fixed", "horizon_fixed_bars": 96}, "drift_source": "scenario",
                                              "costs": {"slippage_price": 0.0}, "walk_forward": {"embargo_days": 0}, "skill": {"n_eff_min": 300}}
v3 = validate_config(c3, merged); assert v3["ok"], v3["errors"]
assert len(v3["warnings"]) >= 4, v3["warnings"]
c4 = copy.deepcopy(cfg0); c4["forecast"] = {"enabled": True, "primary_horizon_days": 2}
assert not validate_config(c4, merged)["ok"]                    # enum {1,3,5}
c5 = copy.deepcopy(cfg0); c5["forecast"] = {"enabled": False, "skill": {"n_eff_min": 10}}
v5 = validate_config(c5, merged); assert v5["ok"] and "forecast.skill.n_eff_min" in v5["ignored_inactive"]
print("params addendum OK:", len(add["params"]), "param;", len(add["rules"]), "aturan; total", len(merged["params"]))
