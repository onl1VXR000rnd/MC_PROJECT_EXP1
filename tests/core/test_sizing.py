import numpy as np
import pandas as pd

from mclab.core.sizing import classify_sizing, sizing_diagnostics, sizing_mismatch
from mclab.data.ledger import assemble_positions


def test_ac_11_1_fixed_and_few_positions():
    d = {
        "n_positions": 5,
        "distinct_lots": 1,
        "lot_cv": 0.0,
        "spearman_lot_vs_prev_result": None,
        "spearman_p_value": None,
        "after_loss_vs_after_win_lot_ratio": None,
    }
    assert classify_sizing(d) == {"detected_mode": "FIX_LOT", "state_dependent": False, "direction": None}
    d2 = dict(d, distinct_lots=2, lot_cv=0.2)
    assert classify_sizing(d2) == {"detected_mode": "DYNAMIC_LOT", "state_dependent": None, "direction": None}


def test_ac_11_2_martingale_state_dependent():
    rng = np.random.default_rng(2)
    rows, pid, streak = [], 1, 0
    for i in range(60):
        lot = round(0.1 * 2 ** min(streak, 3), 2)
        pnl = float(rng.normal(-2, 3))
        streak = streak + 1 if pnl < 0 else 0
        t = pd.Timestamp("2026-03-02") + pd.Timedelta(hours=i)
        rows.append(
            dict(
                time=t,
                type=0,
                entry=0,
                magic=1,
                position_id=pid,
                volume=lot,
                price=1.0,
                commission=0.0,
                swap=0.0,
                profit=0.0,
                fee=0.0,
                symbol="X",
                comment="",
            )
        )
        rows.append(
            dict(
                time=t + pd.Timedelta(minutes=30),
                type=1,
                entry=1,
                magic=1,
                position_id=pid,
                volume=lot,
                price=1.0,
                commission=0.0,
                swap=0.0,
                profit=pnl,
                fee=0.0,
                symbol="X",
                comment="",
            )
        )
        pid += 1
    pos, _ = assemble_positions(pd.DataFrame(rows))
    sd = sizing_diagnostics(pos)[1]
    assert sd["classification"]["state_dependent"] is True


def test_ac_11_3_mismatch():
    assert sizing_mismatch("FIX_LOT", "DYNAMIC_LOT", True) == [
        "declared_fix_lot_but_data_shows_dynamic_lot",
        "declared_fix_lot_but_lot_depends_on_previous_result",
    ]
