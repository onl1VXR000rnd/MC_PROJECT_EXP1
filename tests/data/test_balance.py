import pandas as pd

from mclab.data.balance import balance_operations, suggest_reference_capital


def _rows(balance_ops=True):
    rows = [
        dict(time=pd.Timestamp("2026-03-01"), type=2, profit=1000.0, commission=0.0, swap=0.0, fee=0.0),
        dict(time=pd.Timestamp("2026-03-02"), type=2, profit=-200.0, commission=0.0, swap=0.0, fee=0.0),
        dict(time=pd.Timestamp("2026-03-03"), type=1, profit=50.0, commission=-1.0, swap=-0.5, fee=0.0),
    ]
    if balance_ops:
        return pd.DataFrame(rows)
    return pd.DataFrame([rows[-1]])


def test_ac_09_1_balance_ops_do_not_change_trading_pnl():
    dd = _rows()
    bo = balance_operations(dd)
    trading = dd[dd["type"] != 2][["profit", "commission", "swap", "fee"]].sum().sum()
    ops_sum = bo["total_deposits"] - bo["total_withdrawals"]
    assert abs(trading - (dd[["profit", "commission", "swap", "fee"]].sum().sum() - ops_sum)) < 1e-9
    assert bo["excluded_from_pnl"] is True


def test_ac_09_2_window_with_initial_funding_has_no_suggestion():
    r = suggest_reference_capital(800.0, _rows())
    assert r["value"] is None
    assert r["reason"] == "window_includes_account_funding_set_manually"


def test_ac_09_3_source_reason_recorded_and_normal_suggestion():
    r = suggest_reference_capital(1000.0, _rows(balance_ops=False))
    assert r["reason"] == "balance_now_minus_movements_in_window"
    assert abs(r["value"] - (1000.0 - (50.0 - 1.0 - 0.5))) < 1e-9
