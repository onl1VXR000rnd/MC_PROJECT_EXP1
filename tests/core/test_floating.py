import numpy as np
import pandas as pd

from mclab.core.floating import floating_series, mtm_bucket, simulate_cum_mtm


def test_ac_16_3_weekend_pnl_preserved_in_mtm_bucket():
    idx = pd.date_range("2026-03-06 00:00", "2026-03-09 23:45", freq="30min")
    rng = np.random.default_rng(4)
    eq = np.cumsum(rng.normal(0, 2, len(idx)))
    fs = pd.DataFrame({"equity_close": eq, "equity_worst": eq - 1.0}, index=idx)
    mb = mtm_bucket(fs)
    assert (mb.index.dayofweek < 5).all()
    assert abs(mb["delta"].sum() - eq[-1]) < 1e-9


def test_ac_16_4_mtm_dof_ge_plain_and_exposure_limit_not_higher():
    from mclab.core.drawdown import max_drawdown_pct
    from mclab.core.exposure import solve_exposure_limit

    rng = np.random.default_rng(12)
    dl = rng.normal(0.5, 20, 120)
    tr = np.minimum(-np.abs(rng.normal(8, 5, 120)) + np.minimum(dl, 0), np.minimum(dl, 0))
    cm = simulate_cum_mtm(dl, tr, 2000, 40, 3.0, np.random.default_rng(2))
    plain = np.concatenate(
        [
            np.zeros((2000, 1)),
            np.cumsum(
                __import__("mclab.core.bootstrap", fromlist=["stationary_bootstrap_paths"]).stationary_bootstrap_paths(
                    dl, 2000, 40, 3.0, np.random.default_rng(2)
                ),
                axis=1,
            ),
        ],
        axis=1,
    )
    assert (max_drawdown_pct(10_000 + cm) >= max_drawdown_pct(10_000 + plain) - 1e-12).all()
    k_mtm = solve_exposure_limit(cm, 10_000.0, 8.0, 0.05)
    k_plain = solve_exposure_limit(plain, 10_000.0, 8.0, 0.05)
    assert k_mtm["k_star"] <= k_plain["k_star"] + 1e-6


def test_floating_empty_positions():
    bars = pd.DataFrame(
        {
            "time": pd.date_range("2026-03-02", periods=4, freq="15min"),
            "high": [2.0] * 4,
            "low": [1.0] * 4,
            "close": [1.5] * 4,
        }
    )
    pos = pd.DataFrame(columns=["open_time", "close_time", "side", "volume", "open_price", "net_pnl"])
    fs = floating_series(pos, bars, 100.0)
    assert (fs["equity_close"] == 0).all()
    assert (fs["equity_worst"] == 0).all()
