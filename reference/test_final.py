import numpy as np
import pandas as pd

from snip_final import *


def mock_deals(rng, n=240, lots="fix", base="2026-03-02 08:00"):
    rows, pid = [], 1000
    base = pd.Timestamp(base)
    t_cursor = base
    prev_pnl, lot = 0.0, 0.1
    for i in range(n):
        pid += 1
        magic = 1001
        side = int(rng.integers(0, 2))
        t_in = t_cursor + pd.Timedelta(minutes=int(rng.integers(5, 60)))
        t_out = t_in + pd.Timedelta(minutes=int(rng.integers(10, 300)))
        t_cursor = t_out                     # berurutan: posisi berikutnya dibuka setelah yang ini tutup
        if lots == "fix":
            lot = 0.1
        elif lots == "martingale":
            lot = round(min(0.1 * 2 ** min(int(getattr(mock_deals, "streak", 0)), 4), 1.6), 2)
        elif lots == "random":
            lot = float(rng.choice([0.1, 0.2, 0.3]))
        pnl = float(rng.normal(1.0, 20)) * lot / 0.1
        if lots == "martingale":
            mock_deals.streak = (getattr(mock_deals, "streak", 0) + 1) if pnl < 0 else 0
        rows.append(dict(time=t_in, type=side, entry=0, magic=magic, position_id=pid, volume=lot, price=2000.0,
                         commission=-0.7 * lot / 0.1, swap=0.0, profit=0.0, fee=0.0, symbol="XAUUSD", comment="e"))
        rows.append(dict(time=t_out, type=1 - side, entry=1, magic=magic, position_id=pid, volume=lot, price=2001.0,
                         commission=-0.7 * lot / 0.1, swap=-0.1, profit=pnl, fee=0.0, symbol="XAUUSD", comment="x"))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    rng = np.random.default_rng(7)

    # ---------------- 1. sizing ----------------
    for kind in ("fix", "random", "martingale"):
        mock_deals.streak = 0
        d = mock_deals(rng, 400, kind)
        pos, _ = assemble_positions(d)
        sd = sizing_diagnostics(pos)[1001]
        c = sd["classification"]
        print(kind, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in sd.items() if k != "classification"}, c)
        if kind == "fix":
            assert sd["distinct_lots"] == 1 and c == {"detected_mode": "FIX_LOT", "state_dependent": False, "direction": None}
        if kind == "random":
            assert c["detected_mode"] == "DYNAMIC_LOT" and c["state_dependent"] is False
        if kind == "martingale":
            assert c["detected_mode"] == "DYNAMIC_LOT" and c["state_dependent"] is True and c["direction"] == "up_after_loss"
            assert sd["spearman_lot_vs_prev_result"] < 0 and sd["after_loss_vs_after_win_lot_ratio"] > 1.25
    assert sizing_mismatch("FIX_LOT", "DYNAMIC_LOT", True) == [
        "declared_fix_lot_but_data_shows_dynamic_lot", "declared_fix_lot_but_lot_depends_on_previous_result"]
    assert sizing_mismatch("DYNAMIC_LOT", "FIX_LOT", False) == ["declared_dynamic_lot_but_data_shows_fix_lot"]
    assert sizing_mismatch("FIX_LOT", "FIX_LOT", False) == []
    # posisi sedikit -> tak dapat ditentukan, bukan tebakan
    few = pos.head(10)
    assert sizing_diagnostics(few)[1001]["classification"]["state_dependent"] is None
    print("sizing OK")

    # ---------------- 2. per-lot bucket + total ----------------
    mock_deals.streak = 0
    d = mock_deals(rng, 300, "random")
    pos, counts = assemble_positions(d)
    assert "open_price" in pos.columns and (pos["open_price"] == 2000.0).all()
    b_cur = bucket_pnl(pos)
    b_lot = bucket_pnl(pos, value_col="pnl_per_lot")
    assert abs(b_cur.sum() - pos["net_pnl"].sum()) < 1e-9
    assert abs(b_lot.sum() - pos["pnl_per_lot"].sum()) < 1e-9
    print("bucket per-lot OK")

    # ---------------- 3. edge policy ----------------
    # drift positif + serial correlation ringan
    x = rng.normal(0.8, 10.0, 250)
    for i in range(1, 250):
        x[i] += 0.25 * x[i - 1]
    bl = auto_block_length(x)
    st = edge_stats(x, bl, np.random.default_rng(1))
    print("edge_stats:", {k: round(v, 4) for k, v in st.items()})
    assert 0 <= st["lambda"] <= 1 and st["mu_shrunk"] <= st["mu_hat"]
    cum = simulate_cum_pnl(x, 40_000, 120, bl, np.random.default_rng(3))
    # monotonisitas pathwise terhadap drift: drift lebih rendah => DD tidak lebih kecil di SETIAP path
    t = np.arange(cum.shape[1])
    for d_hi, d_lo in [(0.0, -0.3), (-0.3, -1.0), (0.5, -0.5)]:
        dd_hi = max_drawdown_pct(10_000 + 2.0 * (cum + d_hi * t))
        dd_lo = max_drawdown_pct(10_000 + 2.0 * (cum + d_lo * t))
        assert (dd_lo >= dd_hi - 1e-12).all(), "drift lebih rendah menurunkan DD pada suatu path"
    print("monoton pathwise terhadap drift: OK")
    ks = exposure_limits_by_policy(cum, 10_000.0, 8.0, 0.05, st, seed=99)
    print("k* per kebijakan:", {k: (round(v["k_star"], 4), v["status"]) for k, v in ks.items()})
    kz, kp, kr = ks["zero"]["k_star"], ks["shrink_point"]["k_star"], ks["retain"]["k_star"]
    assert st["mu_hat"] > 0
    assert kz <= kp * (1 + 1e-6) and kp <= kr * (1 + 1e-6), "urutan k*_zero <= k*_shrink_point <= k*_retain dilanggar"
    ks_sh = ks["shrink"]["k_star"]       # varian dengan draw posterior: TIDAK dijamin terurut ketat; hanya dilaporkan
    print("   shrink(draw) =", round(ks_sh, 4), "| zero =", round(kz, 4), "| retain =", round(kr, 4))
    # mean negatif: tidak ada koreksi yang menaikkan (semua varian titik identik)
    xn = x - x.mean() - 0.6
    stn = edge_stats(xn, bl, np.random.default_rng(2))
    assert stn["mu_hat"] < 0 and stn["mu_shrunk"] == stn["mu_hat"]
    cumn = simulate_cum_pnl(xn, 20_000, 120, bl, np.random.default_rng(4))
    ksn = exposure_limits_by_policy(cumn, 10_000.0, 8.0, 0.05, stn, seed=5, policies=("retain", "shrink_point", "zero"))
    vals = [ksn[p]["k_star"] for p in ("retain", "shrink_point", "zero")]
    assert max(vals) - min(vals) < 1e-9, vals
    print("mean negatif: semua varian titik sama (satu arah) OK", [round(v, 4) for v in vals])
    # custom
    assert edge_target_mean(st, "custom", custom_mu=-0.2) == -0.2
    # edge_dependence
    kk = {"zero": 1.0, "shrink_point": 1.5, "retain": 2.0}
    assert [edge_dependence(v, kk) for v in (0.9, 1.2, 1.9, 2.5)] == ["NONE", "PARTIAL", "RETAIN_ONLY", "EXCEEDS_ALL"]
    print("edge policy OK")

    # ---------------- 4. lot ----------------
    assert floor_to_step(1.439, 0.01) == 1.43 and floor_to_step(0.07, 0.01) == 0.07 and floor_to_step(0.29, 0.01) == 0.29
    assert k_to_lot(1.43, 1.0) == 1.43 and k_to_lot(1.43, 0.1) == 0.14 and k_to_lot(0.004, 1.0) == 0.0
    assert lot_to_k(0.5, 0.1) == 5.0
    v = validate_lot(100)
    assert v["ok"] and v["warnings"] == ["large_lot"], v
    assert validate_lot(1_000_000)["ok"], "tidak boleh ada batas atas"
    assert validate_lot(0.01) == {"ok": True, "lot": 0.01, "errors": [], "warnings": []}
    assert validate_lot(0.07)["warnings"] == []
    assert validate_lot(0.009)["errors"] == ["lot_below_minimum_0.01"] and not validate_lot(0.009)["ok"]
    assert validate_lot(float("nan"))["errors"] == ["lot_not_finite"]
    assert validate_lot("abc")["errors"] == ["lot_not_a_number"]
    spec = {"volume_min": 0.01, "volume_step": 0.01, "volume_max": 50.0, "margin_per_lot": 1000.0, "free_margin": 20_000.0}
    w = validate_lot(250.0, spec)["warnings"]
    assert set(w) == {"large_lot", "above_broker_volume_max", "margin_insufficient_for_lot"}, w
    assert "lot_not_multiple_of_step" in validate_lot(0.015, spec)["warnings"]
    print("lot OK")

    # ---------------- 5. balance ops + modal referensi ----------------
    dd = pd.DataFrame([
        dict(time=pd.Timestamp("2026-03-01"), type=2, profit=5000.0, commission=0.0, swap=0.0, fee=0.0, symbol=""),
        dict(time=pd.Timestamp("2026-04-01"), type=2, profit=-300.0, commission=0.0, swap=0.0, fee=0.0, symbol=""),
        dict(time=pd.Timestamp("2026-05-01"), type=2, profit=-200.0, commission=0.0, swap=0.0, fee=0.0, symbol=""),
        dict(time=pd.Timestamp("2026-05-02"), type=0, profit=120.0, commission=-2.0, swap=-1.0, fee=0.0, symbol="XAUUSD"),
    ])
    bo = balance_operations(dd)
    assert bo == {"n_deposits": 1, "total_deposits": 5000.0, "n_withdrawals": 2, "total_withdrawals": 500.0,
                  "excluded_from_pnl": True}
    r = suggest_reference_capital(4617.0, dd)           # 4617 - (5000-300-200+120-2-1) = 0 -> memuat pendanaan awal
    assert r["value"] is None
    r = suggest_reference_capital(9617.0, dd)
    assert abs(r["value"] - 5000.0) < 1e-9
    print("balance OK")

    # ---------------- 6. waktu server ----------------
    assert detect_server_offset_hours(1_767_000_000 + 7200, 1_767_000_000) == 2.0
    assert detect_server_offset_hours(1_767_000_000 + 10800 + 40, 1_767_000_000) == 3.0
    assert detect_server_offset_hours(1_767_000_000 + 5400, 1_767_000_000) == 1.5
    s = pd.Series(pd.to_datetime(["2026-01-15 12:00", "2026-07-15 12:00", "2026-03-15 12:00"]))
    u = server_to_utc(s, {"type": "ny_close_plus7"})
    assert list(u) == list(pd.to_datetime(["2026-01-15 10:00", "2026-07-15 09:00", "2026-03-15 09:00"])), list(u)
    z = server_to_utc(s, {"type": "zone", "name": "Europe/Athens"})
    assert list(z) == list(pd.to_datetime(["2026-01-15 10:00", "2026-07-15 09:00", "2026-03-15 10:00"])), list(z)
    f = server_to_utc(s, {"type": "fixed", "hours": 2})
    assert list(f) == list(pd.to_datetime(["2026-01-15 10:00", "2026-07-15 10:00", "2026-03-15 10:00"]))
    print("waktu server OK (15 Mar 2026: DST AS sudah mulai, EU belum -> dua aturan memang beda)")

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
