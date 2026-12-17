import numpy as np
import pandas as pd

from mclab.core.bootstrap import stationary_bootstrap_paths
from mclab.core.drawdown import max_drawdown_pct
from mclab.core.edge import apply_edge_policy, edge_stats
from mclab.core.exposure import solve_exposure_limit
from mclab.core.floating import floating_series, mtm_bucket, simulate_cum_mtm


def simulate_cum_pnl(bucket_values, n_paths, horizon, mean_block, rng):
    sims = stationary_bootstrap_paths(np.asarray(bucket_values, float), n_paths, horizon, mean_block, rng)
    return np.concatenate([np.zeros((n_paths, 1)), np.cumsum(sims, axis=1)], axis=1)


def test_final_floating():
    rng = np.random.default_rng(7)
    # ---------------- 7. floating dengan angka pasti ----------------
    T = pd.date_range("2026-03-02 08:00", periods=8, freq="15min")      # 08:00 ... 09:45
    bars = pd.DataFrame({
        "time": T,
        "high":  np.array([2002, 2004, 2005, 2000, 2006, 2003, 2002, 2001], float),
        "low":   np.array([1999, 2002, 1996, 1994, 1999, 2000, 1999, 1998], float),
        "close": np.array([2001, 2003, 1998, 1996, 2005, 2001, 2000, 2000], float),
    })
    # A: BUY 0.1 lot @2000, buka 08:20 (bar 1), tutup 09:05 (bar 4), net +25
    # B: SELL 0.2 lot @2004, buka 08:35 (bar 2), tutup 09:20 (bar 5), net -10
    pos = pd.DataFrame({
        "open_time":  pd.to_datetime(["2026-03-02 08:20", "2026-03-02 08:35"]),
        "close_time": pd.to_datetime(["2026-03-02 09:05", "2026-03-02 09:20"]),
        "side": [0, 1], "volume": [0.1, 0.2], "open_price": [2000.0, 2004.0], "net_pnl": [25.0, -10.0]})
    fs = floating_series(pos, bars, contract_size=100.0)
    # tangan: A mult=+10, B mult=-20
    exp_close = [0, 30, (1998 - 2000) * 10 + (2004 - 1998) * 20, (1996 - 2000) * 10 + (2004 - 1996) * 20,
                 (2004 - 2005) * 20, 0, 0, 0]
    exp_close = np.array([0, 30, -20 + 120, -40 + 160, -20, 0, 0, 0], float)
    exp_worst = np.array([
        0,
        (2002 - 2000) * 10,                                              # A bar1 (low 2002)
        (1996 - 2000) * 10 + (2004 - 2005) * 20,                         # A low 1996; B high 2005
        (1994 - 2000) * 10 + (2004 - 2000) * 20,                         # A low 1994; B high 2000 (floating B positif)
        (1999 - 2000) * 10 + (2004 - 2006) * 20,                         # A bar4 (tutup) low 1999; B high 2006
        (2004 - 2003) * 20,                                              # B bar5 (tutup) high 2003
        0, 0], float)
    assert np.allclose(fs["floating_close"], exp_close), fs["floating_close"].tolist()
    assert np.allclose(fs["floating_worst"], exp_worst), fs["floating_worst"].tolist()
    exp_real = np.array([0, 0, 0, 0, 25, 15, 15, 15], float)
    assert np.allclose(fs["realized_cum"], exp_real)
    assert np.allclose(fs["equity_close"], exp_real + exp_close)
    prev = np.concatenate([[0.0], exp_real[:-1]])
    assert np.allclose(fs["equity_worst"], prev + exp_worst)
    assert abs(fs["equity_close"].iloc[-1] - pos["net_pnl"].sum()) < 1e-9       # tak ada P&L hilang / ganda
    print("floating_series angka tangan: OK; ekuitas akhir =", fs["equity_close"].iloc[-1])

    # brute force referensi pada ledger acak (konvensi sama, implementasi lambat)
    rng2 = np.random.default_rng(5)
    Tb = pd.date_range("2026-03-02 00:00", periods=600, freq="15min")
    cl = 2000 + np.cumsum(rng2.normal(0, 1.0, 600))
    bars2 = pd.DataFrame({"time": Tb, "close": cl, "high": cl + rng2.uniform(0, 1.5, 600), "low": cl - rng2.uniform(0, 1.5, 600)})
    n_p = 60
    o = rng2.integers(0, 560, n_p)
    c = o + rng2.integers(0, 30, n_p)
    pos2 = pd.DataFrame({
        "open_time": Tb[o] + pd.Timedelta(minutes=3), "close_time": Tb[c] + pd.Timedelta(minutes=5),
        "side": rng2.integers(0, 2, n_p), "volume": rng2.choice([0.1, 0.2], n_p),
        "open_price": cl[o], "net_pnl": rng2.normal(0, 30, n_p)})
    fs2 = floating_series(pos2, bars2, 100.0)
    for b in range(600):
        fc = fw = 0.0
        rc = rcp = 0.0
        for i in range(n_p):
            a, z = o[i], c[i]
            sg = 1.0 if pos2["side"].iloc[i] == 0 else -1.0
            m = sg * pos2["volume"].iloc[i] * 100.0
            px = pos2["open_price"].iloc[i]
            if a <= b < z:
                fc += m * (cl[b] - px)
            if a <= b <= z:
                w = bars2["low"].iloc[b] if sg > 0 else bars2["high"].iloc[b]
                fw += m * (w - px)
            if z <= b:
                rc += pos2["net_pnl"].iloc[i]
            if z <= b - 1:
                rcp += pos2["net_pnl"].iloc[i]
        assert abs(fs2["equity_close"].iloc[b] - (rc + fc)) < 1e-8 and abs(fs2["equity_worst"].iloc[b] - (rcp + fw)) < 1e-8, b
    print("floating_series == brute force (600 bar x 60 posisi): OK")

    # ---------------- 8. mtm_bucket + simulate_cum_mtm ----------------
    idx = pd.date_range("2026-03-06 00:00", "2026-03-10 23:45", freq="15min")   # Jum .. Sel, termasuk Sabtu-Minggu
    rr = np.random.default_rng(8)
    eq = np.cumsum(rr.normal(0, 3, len(idx)))
    fs3 = pd.DataFrame({"equity_close": eq, "equity_worst": eq - rr.uniform(0, 4, len(idx))}, index=idx)
    mb = mtm_bucket(fs3)
    assert (mb.index.dayofweek < 5).all()
    assert abs(mb["delta"].sum() - eq[-1]) < 1e-9, "sum(delta) != equity akhir"
    assert (mb["trough"] <= np.minimum(mb["delta"], 0) + 1e-12).all()
    print("mtm_bucket OK:", len(mb), "hari kerja; sum delta =", round(mb["delta"].sum(), 4))
    dl, tr = rng.normal(2, 25, 250), None
    tr = -np.abs(rng.normal(10, 6, 250)) + np.minimum(dl, 0)
    tr = np.minimum(tr, np.minimum(dl, 0))
    cm = simulate_cum_mtm(dl, tr, 5000, 60, 3.0, np.random.default_rng(1))
    assert cm.shape == (5000, 121) and (cm[:, 0] == 0).all()
    plain = simulate_cum_pnl(dl, 5000, 60, 3.0, np.random.default_rng(1))
    assert np.allclose(cm[:, 2::2], plain[:, 1:]), "titik akhir blok harus sama dengan simulate_cum_pnl pada seed sama"
    assert (cm[:, 1::2] <= cm[:, 0:-1:2] + 1e-12).all(), "dip harus <= awal blok"
    dd_mtm = max_drawdown_pct(10_000 + cm)
    dd_plain = max_drawdown_pct(10_000 + plain)
    assert (dd_mtm >= dd_plain - 1e-12).all(), "DD dengan dip tidak boleh lebih kecil"
    stm = edge_stats(dl, 3.0, np.random.default_rng(2))
    kz = solve_exposure_limit(apply_edge_policy(cm, stm, "zero", points_per_bucket=2), 10_000.0, 10.0, 0.05)
    kr = solve_exposure_limit(cm, 10_000.0, 10.0, 0.05)
    print("MTM k*: retain =", round(kr["k_star"], 4), "zero =", round(kz["k_star"], 4))
    assert kz["k_star"] <= kr["k_star"] * (1 + 1e-6)
    print("ALL OK FINAL")
