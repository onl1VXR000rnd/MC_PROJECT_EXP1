import numpy as np

from mclab.core.bootstrap import auto_block_length
from mclab.core.drawdown import max_drawdown_pct
from mclab.core.edge import edge_dependence, edge_stats, edge_target_mean
from mclab.core.exposure import exposure_limits_by_policy
from mclab.core.parallel import run_nested_parallel
from mclab.data.ledger import assemble_positions
from test_final_ledger import mock_deals


def simulate_cum_pnl(bucket_values, n_paths, horizon, mean_block, rng):
    from mclab.core.bootstrap import stationary_bootstrap_paths

    sims = stationary_bootstrap_paths(np.asarray(bucket_values, float), n_paths, horizon, mean_block, rng)
    return np.concatenate([np.zeros((n_paths, 1)), np.cumsum(sims, axis=1)], axis=1)


def test_final_edge_policy():
    rng = np.random.default_rng(7)
    # Same seed stream as reference/test_final.py sections 1-2 (kept intact in split).
    for kind in ("fix", "random", "martingale"):
        mock_deals.streak = 0
        assemble_positions(mock_deals(rng, 400, kind))
    mock_deals.streak = 0
    assemble_positions(mock_deals(rng, 300, "random"))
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
    ks_sh = ks["shrink"]["k_star"]  # varian dengan draw posterior: TIDAK dijamin terurut ketat; hanya dilaporkan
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
