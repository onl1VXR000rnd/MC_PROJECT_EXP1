import numpy as np

from mclab.core.sizing import sizing_diagnostics, sizing_mismatch
from mclab.data.ledger import assemble_positions
from test_final_ledger import mock_deals


def test_final_sizing():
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
