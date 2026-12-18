"""Tes Mode F (W6 F1-F5): port golden + status + shadow + CLI."""

import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from mclab.cli import main
from mclab.forecast import (
    append_shadow,
    bh_fdr,
    brier,
    brier_skill,
    bss_ci,
    calibration_fit,
    cost_model,
    directional_audit,
    ea_skill_status,
    ev_setup,
    evaluate_shadow,
    forecast_fan,
    forecast_status,
    logistic_fit,
    logistic_predict,
    n_required,
    read_shadow,
    reliability_bins,
    simulate_logret_paths,
    skill_status,
    walk_forward_forecast,
)
from mclab.forecast.metrics import SKILL_THR

ROOT = Path(__file__).resolve().parents[2]


def _golden():
    spec = importlib.util.spec_from_file_location("golden_addendum", ROOT / "tests/golden/snip_addendum.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_metrics_match_golden_values():
    g = _golden()
    rng = np.random.default_rng(11)
    y = rng.integers(0, 2, 5000)
    assert abs(brier(np.full(5000, 0.5), y) - 0.25) < 1e-12
    assert brier_skill(np.full(5000, 0.5), y, np.full(5000, 0.5)) == 0.0
    assert brier_skill(y.astype(float), y, np.full(5000, 0.5)) == 1.0
    pt = rng.uniform(0.2, 0.8, 20000)
    yy = (rng.uniform(size=pt.size) < pt).astype(float)
    c0 = calibration_fit(pt, yy)
    assert 0.93 < c0["slope"] < 1.07 and abs(c0["intercept"]) < 0.06
    assert c0["slope"] == pytest.approx(g.calibration_fit(pt, yy)["slope"], rel=1e-12)
    assert all(abs(b["p_mean"] - b["freq"]) < 0.06 for b in reliability_bins(pt, yy) if b["n"] > 600)
    assert 590 <= n_required(0.55) <= 620 and 1650 <= n_required(0.53) <= 1800
    pv = [0.001, 0.008, 0.039, 0.041, 0.042, 0.06, 0.074, 0.205, 0.212, 0.216]
    f = bh_fdr(pv, 0.05)
    assert list(f["reject"]) == [True, True] + [False] * 8
    assert np.allclose(f["p_adj"], g.bh_fdr(pv, 0.05)["p_adj"])
    beta = logistic_fit(pt.reshape(-1, 1)[:500], yy[:500], l2=1.0)
    assert np.allclose(beta, g.logistic_fit(pt.reshape(-1, 1)[:500], yy[:500], l2=1.0))
    assert np.allclose(logistic_predict(beta, pt[:10, None]), g.logistic_predict(beta, pt[:10, None]))


def test_walkforward_and_ev_match_golden():
    g = _golden()
    rng = np.random.default_rng(3)
    r = rng.standard_normal(3000) * 0.01
    y = (np.concatenate([r[1:], [0]]) > 0).astype(float)
    X = np.column_stack([r, pd.Series(r).rolling(5, min_periods=1).mean().to_numpy()])
    p, pref = walk_forward_forecast(X, y, 1, train_min=500, step=25, embargo=1)
    gp, gpref = g.walk_forward_forecast(X, y, 1, train_min=500, step=25, embargo=1)
    assert np.allclose(p, gp, equal_nan=True) and np.allclose(pref, gpref, equal_nan=True)
    m = ~np.isnan(p)
    ci = bss_ci(p[m], y[m], pref[m], block=10, n_boot=100, rng=np.random.default_rng(1))
    gci = g.bss_ci(gp[m], y[m], gpref[m], block=10, n_boot=100, rng=np.random.default_rng(1))
    assert ci["bss"] == pytest.approx(gci["bss"], rel=1e-12)
    assert ci["ci"] == pytest.approx(gci["ci"], rel=1e-12)

    paths = simulate_logret_paths(50, 10, 0.01, rng=np.random.default_rng(4))
    ctrl = np.zeros_like(paths)
    ev = ev_setup(paths, 100.0, 1.0, 1.0, 1, cost=0.05, cum_ctrl=ctrl)
    gev = g.ev_setup(paths, 100.0, 1.0, 1.0, 1, cost=0.05, cum_ctrl=ctrl)
    for key in ("p_tp", "p_sl", "ev_gross", "ev_excess", "ev_net_r_stress", "break_even_cost"):
        assert ev[key] == pytest.approx(gev[key], rel=1e-12)
    assert ev["ev_net_stress"] == pytest.approx(ev["ev_excess"] - 0.05 * 1.5)


def test_skill_status_states():
    ok_ev = {
        "n_eff": 700,
        "bss_ci": [0.01, 0.05],
        "calibration": {"slope": 1.0},
        "p_adj": 0.01,
    }
    assert skill_status({"n_eff": 10})["status"] == "INSUFFICIENT_DATA"
    assert skill_status({**ok_ev, "bss_ci": [-0.1, 0.05]})["status"] == "NOT_DEMONSTRATED"
    assert skill_status({**ok_ev, "calibration": {"slope": 2.0}})["status"] == "NOT_DEMONSTRATED"
    assert skill_status({**ok_ev, "p_adj": 0.5})["status"] == "NOT_DEMONSTRATED"
    assert skill_status(ok_ev)["status"] == "HISTORICALLY_SUPPORTED"
    assert skill_status(ok_ev, forward={"n": 100, "bss": 0.02, "bss_ci": [-0.01, 0.04]})["status"] == "DEMONSTRATED"
    assert skill_status(ok_ev, forward={"n": 100, "bss": -0.1, "bss_ci": [-0.2, -0.01]})["status"] == "REVOKED"
    assert skill_status(ok_ev)["reasons"] == ["forward_not_enough_data"]
    # ambang default berasal dari berkas beku
    from mclab.thresholds import skill_thresholds

    assert skill_thresholds() == SKILL_THR

    ea_ev = {"n_eff": 300, "mean_signed_return": 0.001, "p_adj": 0.01}
    assert ea_skill_status(ea_ev)["status"] == "HISTORICALLY_SUPPORTED"
    assert ea_skill_status({**ea_ev, "n_eff": 10})["status"] == "INSUFFICIENT_DATA"
    assert ea_skill_status({**ea_ev, "mean_signed_return": -0.001})["status"] == "NOT_DEMONSTRATED"
    assert (
        ea_skill_status(ea_ev, forward={"n": 100, "mean_signed_return": 0.01, "se": 0.001})["status"] == "DEMONSTRATED"
    )


def test_directional_audit_detects_skill_and_null():
    rng = np.random.default_rng(21)
    n_bars = 6000
    lp = np.cumsum(rng.standard_normal(n_bars) * 0.0006)
    idx = pd.date_range("2024-01-01", periods=n_bars, freq="15min")
    px = pd.Series(100 * np.exp(lp), index=idx)
    hb = 16
    logp = np.log(px.to_numpy())
    Rf = logp[hb:] - logp[:-hb]
    g = np.random.default_rng(5)
    j = np.sort(g.choice(len(px) - hb - 1, 400, replace=False))
    sign_true = np.sign(Rf[j])
    sides = np.where(g.uniform(size=400) < 0.75, sign_true, -sign_true).astype(int)
    res = directional_audit(
        px.index[j] + pd.Timedelta(minutes=3), sides, px, hb, n_perm=300, rng=np.random.default_rng(1)
    )
    assert res["n"] == 400 and res["hit_rate"] > 0.6 and res["p_value"] < 0.05
    too_few = directional_audit(px.index[:1], [1], px, hb, n_perm=10)
    assert too_few["n"] == 1 and np.isnan(too_few["p_value"])


def test_fan_is_deterministic_and_honest():
    rng = np.random.default_rng(2)
    n = 1200
    lp = np.cumsum(rng.standard_normal(n) * 0.001)
    bars = pd.DataFrame({"time": pd.date_range("2025-01-01", periods=n, freq="15min"), "close": 100 * np.exp(lp)})
    a = forecast_fan(bars, horizons=(1, 4), n_boot=50, seed=7)
    b = forecast_fan(bars, horizons=(1, 4), n_boot=50, seed=7)
    assert a == b
    assert "bukan klaim" in a["note"]
    for row in a["horizons"]:
        assert row["status"] in ("INSUFFICIENT_DATA", "NOT_DEMONSTRATED", "HISTORICALLY_SUPPORTED")
        assert "p_adj" in row and "bss_ci" in row
    short = forecast_fan(bars.iloc[:40], horizons=(1,), n_boot=10)
    assert short["horizons"][0]["status"] == "INSUFFICIENT_DATA"


def test_cost_shadow_and_forecast_status(tmp_path):
    c = cost_model(20.0, 1.0, 7.0, 1.0, slippage_points=5.0)
    assert c["total"] == pytest.approx(32.0) and c["total_stress"] == pytest.approx(48.0)
    with pytest.raises(ValueError):
        cost_model(-1.0, 1.0, 0.0, 1.0)
    with pytest.raises(ValueError):
        cost_model(1.0, 1.0, 0.0, 0.0, stress=0.5)

    path = tmp_path / "shadow.jsonl"
    rec = {
        "id": "1",
        "as_of": "2026-12-18T00:00:00Z",
        "symbol": "XAUUSD",
        "horizon_bars": 1,
        "p_up": 0.55,
        "p_ref": 0.5,
    }
    append_shadow(path, rec)
    with pytest.raises(ValueError, match="duplikat"):
        append_shadow(path, rec)
    with pytest.raises(ValueError, match="probabilitas"):
        append_shadow(path, {**rec, "id": "2", "p_up": 1.5})
    assert evaluate_shadow(read_shadow(path))["status"] == "INSUFFICIENT_DATA"
    assert forecast_status()["status"] == "INSUFFICIENT_DATA"

    full = tmp_path / "full.jsonl"
    for i in range(110):
        y = 1 if (i % 10) < 8 else 0
        append_shadow(
            full,
            {
                "id": str(i),
                "as_of": "2026-12-18T00:00:00Z",
                "symbol": "XAUUSD",
                "horizon_bars": 1,
                "p_up": 0.8,
                "p_ref": 0.5,
                "y": y,
            },
        )
    ev = evaluate_shadow(read_shadow(full))
    assert ev["n"] == 110 and ev["status"] == "DEMONSTRATED"
    assert forecast_status(shadow=ev)["status"] == "DEMONSTRATED"


def test_cli_commands(tmp_path):
    out = tmp_path / "ea.json"
    rc = main(
        [
            "ea-audit",
            "--deals",
            str(ROOT / "data/deals.csv"),
            "--bars",
            str(ROOT / "data/bars.csv"),
            "--symbol",
            "XAUUSD",
            "--magic",
            "1001",
            "--n-perm",
            "50",
            "--out",
            str(out),
        ]
    )
    assert rc == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["forecast"]["directional_skill"]["status"] in ("INSUFFICIENT_DATA", "NOT_DEMONSTRATED")
    assert Path(str(out) + ".evidence.json").is_file()

    rec_path = tmp_path / "rec.json"
    shadow_path = tmp_path / "s.jsonl"
    rec_path.write_text(
        json.dumps(
            {
                "id": "a",
                "as_of": "2026-12-18T00:00:00Z",
                "symbol": "XAUUSD",
                "horizon_bars": 1,
                "p_up": 0.5,
                "p_ref": 0.5,
            }
        ),
        encoding="utf-8",
    )
    assert main(["shadow", "--path", str(shadow_path), "--append", str(rec_path)]) == 0
    assert main(["shadow", "--path", str(shadow_path), "--evaluate"]) == 0
    assert main(["forecast-status", "--shadow", str(shadow_path)]) == 0
