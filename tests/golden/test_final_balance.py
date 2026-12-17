import pandas as pd

from mclab.data.balance import balance_operations, suggest_reference_capital


def test_final_balance_ops_and_reference_capital():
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
