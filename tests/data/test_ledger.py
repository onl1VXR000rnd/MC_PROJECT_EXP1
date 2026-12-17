import numpy as np
import pandas as pd

from mclab.data.ledger import assemble_positions, bucket_pnl, overlap_diagnostics


def _deal(pid, t, entry, ptype, volume=0.1, profit=0.0, symbol="XAUUSD"):
    return dict(
        time=pd.Timestamp(t),
        type=ptype,
        entry=entry,
        magic=1,
        position_id=pid,
        volume=volume,
        price=2000.0,
        commission=0.0,
        swap=0.0,
        profit=profit,
        fee=0.0,
        symbol=symbol,
        comment="",
    )


def test_ac_07_1_position_pnl_equals_related_deal_pnl():
    deals = pd.DataFrame(
        [
            _deal(1, "2026-03-02 08:00", 0, 0),
            _deal(1, "2026-03-02 09:00", 1, 1, profit=10.0),
            _deal(2, "2026-03-03 08:00", 0, 1),
            _deal(2, "2026-03-03 09:00", 1, 0, profit=-4.0),
        ]
    )
    pos, counts = assemble_positions(deals)
    assert counts["positions_closed"] == 2
    assert abs(pos["net_pnl"].sum() - deals["profit"].sum()) < 1e-9


def test_ac_07_2_bucket_sum_equals_position_sum_including_weekend():
    deals = pd.DataFrame(
        [
            _deal(1, "2026-03-06 10:00", 0, 0),  # Jumat
            _deal(1, "2026-03-07 10:00", 1, 1, profit=15.0),  # Sabtu
            _deal(2, "2026-03-08 10:00", 0, 0),  # Minggu
            _deal(2, "2026-03-08 11:00", 1, 0, profit=-5.0),
            _deal(3, "2026-03-09 08:00", 0, 0),  # Senin
            _deal(3, "2026-03-09 09:00", 1, 1, profit=3.0),
        ]
    )
    pos, _ = assemble_positions(deals)
    b = bucket_pnl(pos)
    assert abs(b.sum() - pos["net_pnl"].sum()) < 1e-9
    assert pd.Timestamp("2026-03-07").dayofweek == 5
    assert all(idx.dayofweek < 5 for idx in b.index)


def test_ac_07_3_partial_close_is_one_position():
    deals = pd.DataFrame(
        [
            _deal(7, "2026-03-02 08:00", 0, 0, volume=0.3),
            _deal(7, "2026-03-02 09:00", 1, 1, volume=0.1, profit=2.0),
            _deal(7, "2026-03-02 10:00", 2, 0, volume=0.2, profit=-1.0),
        ]
    )
    pos, counts = assemble_positions(deals)
    assert len(pos) == 1
    assert counts["positions_closed"] == 1
    assert abs(pos["net_pnl"].iloc[0] - 1.0) < 1e-9
    assert pos["close_time"].iloc[0] == pd.Timestamp("2026-03-02 10:00")


def test_ac_07_4_overlap_and_hedge_detected():
    deals = pd.DataFrame(
        [
            _deal(1, "2026-03-02 08:00", 0, 0),
            _deal(1, "2026-03-02 12:00", 1, 1),
            _deal(2, "2026-03-02 09:00", 0, 1),
            _deal(2, "2026-03-02 11:00", 1, 0),
        ]
    )
    pos, _ = assemble_positions(deals)
    ov = overlap_diagnostics(pos)
    assert ov["avg_concurrent_positions"] > 1.0
    assert ov["pct_active_time_multi_position"] > 0.0
    assert ov["hedge_fraction_of_active_time"] > 0.0


def test_overlap_empty_positions():
    pos, counts = assemble_positions(pd.DataFrame([_deal(1, "2026-03-02 08:00", 0, 0)]))
    assert pos.empty
    assert counts["positions_still_open"] == 1
    assert overlap_diagnostics(pos) == {
        "avg_concurrent_positions": 0.0,
        "pct_active_time_multi_position": 0.0,
        "hedge_fraction_of_active_time": 0.0,
    }


def test_bucket_currency_matches_totals():
    rng = np.random.default_rng(3)
    rows = []
    for i in range(1, 30):
        t0 = pd.Timestamp("2026-03-02") + pd.Timedelta(days=i - 1)
        rows.append(_deal(i, t0, 0, 0))
        rows.append(_deal(i, t0 + pd.Timedelta(hours=2), 1, 1, profit=float(rng.normal(0, 5))))
    pos, _ = assemble_positions(pd.DataFrame(rows))
    assert abs(bucket_pnl(pos).sum() - pos["net_pnl"].sum()) < 1e-9
