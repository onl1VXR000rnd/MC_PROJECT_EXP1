import numpy as np
import pandas as pd

from mclab.data.ledger import assemble_positions, bucket_pnl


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


def test_final_ledger_bucket_per_lot():
    rng = np.random.default_rng(7)
    # ---------------- 2. per-lot bucket + total ----------------
    mock_deals.streak = 0
    d = mock_deals(rng, 300, "random")
    pos, counts = assemble_positions(d)
    assert "open_price" in pos.columns and (pos["open_price"] == 2000.0).all()
    b_cur = bucket_pnl(pos)
    b_lot = bucket_pnl(pos, value_col="pnl_per_lot")
    assert abs(b_cur.sum() - pos["net_pnl"].sum()) < 1e-9
    assert abs(b_lot.sum() - pos["pnl_per_lot"].sum()) < 1e-9
