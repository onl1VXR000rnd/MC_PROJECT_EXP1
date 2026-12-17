"""Perakitan ledger, tumpang tindih, bucket P&L, kecukupan, homogenitas (FINAL 17.13, 17.14)."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

from mclab.data.contracts import DEALS_COLUMNS, require_columns


def assemble_positions(deals: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """deals: DataFrame deal MT5 (kolom: time, type, entry, magic, position_id, volume, price,
    commission, swap, profit, fee, symbol, comment). Satu baris hasil = satu POSISI."""
    require_columns(deals, DEALS_COLUMNS, "deals")
    d = deals[(deals["symbol"] != "") & deals["entry"].isin([0, 1, 2, 3])].copy()
    d["net"] = d["profit"] + d["commission"] + d["swap"] + d["fee"]
    d = d.sort_values("time")
    g = d.groupby("position_id")
    entry = d[d["entry"] == 0].groupby("position_id").first()  # comment/magic dari deal MASUK
    closed = d[d["entry"].isin([1, 2, 3])].groupby("position_id")["time"].max()
    pos = pd.DataFrame(
        {
            "open_time": entry["time"],
            "side": entry["type"],
            "volume": entry["volume"],
            "open_price": entry["price"],
            "magic": entry["magic"],
            "symbol": entry["symbol"],
            "comment": entry["comment"],
        }
    )
    pos["close_time"] = closed
    pos["net_pnl"] = g["net"].sum()
    counts = {
        "positions_closed": int(pos["close_time"].notna().sum()),
        "positions_still_open": int(pos["close_time"].isna().sum()),
        "positions_dropped_no_entry_in_window": len(set(d["position_id"]) - set(entry.index)),
    }
    pos = pos.dropna(subset=["close_time"])
    pos["pnl_per_lot"] = pos["net_pnl"] / pos["volume"]
    return pos.reset_index(), counts


def overlap_diagnostics(pos: pd.DataFrame) -> dict[str, float]:
    """Seberapa sering posisi tumpang tindih / saling hedge (hedging account)."""
    buy, sell = (pos["side"] == 0).astype(int), (pos["side"] == 1).astype(int)
    ev = (
        pd.concat(
            [
                pd.DataFrame({"t": pos["open_time"], "dn": 1, "dl": buy, "ds": sell}),
                pd.DataFrame({"t": pos["close_time"], "dn": -1, "dl": -buy, "ds": -sell}),
            ]
        )
        .sort_values(["t", "dn"])
        .reset_index(drop=True)
    )
    for c in ("dn", "dl", "ds"):
        ev[c] = ev[c].cumsum()
    dur = ev["t"].shift(-1).sub(ev["t"]).dt.total_seconds().fillna(0.0)
    active = dur[ev["dn"] >= 1].sum()
    if active == 0:
        return {
            "avg_concurrent_positions": 0.0,
            "pct_active_time_multi_position": 0.0,
            "hedge_fraction_of_active_time": 0.0,
        }
    return {
        "avg_concurrent_positions": float((ev["dn"] * dur).sum() / active),
        "pct_active_time_multi_position": float(dur[ev["dn"] > 1].sum() / active),
        "hedge_fraction_of_active_time": float(dur[(ev["dl"] > 0) & (ev["ds"] > 0)].sum() / active),
    }


def bucket_pnl(pos: pd.DataFrame, freq: str = "1D", value_col: str = "net_pnl") -> pd.Series:
    """Agregasi P&L TERREALISASI per blok waktu (berdasarkan waktu close).
    value_col: "net_pnl" (mata uang akun, as-traded) atau "pnl_per_lot" (dinormalisasi per 1,0 lot).
    Close di Sabtu/Minggu digeser ke Senin supaya total P&L tidak hilang.
    Hari kerja tanpa aktivitas = bucket 0 (frekuensi trading adalah bagian dari prosesnya)."""
    t = pos["close_time"]
    shift_days = pd.Series(np.where(t.dt.dayofweek == 5, 2, np.where(t.dt.dayofweek == 6, 1, 0)), index=t.index)
    t = t + pd.to_timedelta(shift_days, unit="D")
    s = pd.Series(pos[value_col].to_numpy(), index=pd.DatetimeIndex(t)).sort_index().resample(freq).sum()
    return s[s.index.dayofweek < 5]


def sufficiency_tier(n_positions: int, n_buckets: int, thr: dict | None) -> str:
    """-> 'REJECT' | 'LOW_CONFIDENCE' | 'NORMAL' | 'UNCALIBRATED'.
    thr = {'reject_below': {'positions': .., 'buckets': ..}, 'normal_from': {...}} atau None.
    Ambang BELUM dikalibrasi (OI-19 / eksperimen E-10); angka apa pun di sini sementara."""
    if thr is None:
        return "UNCALIBRATED"
    if n_positions < thr["reject_below"]["positions"] or n_buckets < thr["reject_below"]["buckets"]:
        return "REJECT"
    if n_positions < thr["normal_from"]["positions"] or n_buckets < thr["normal_from"]["buckets"]:
        return "LOW_CONFIDENCE"
    return "NORMAL"


def homogeneity_diagnostics(groups: dict[str, np.ndarray], p_warn: float = 0.01) -> dict:
    """groups: {strategy_id: array P&L per lot}. Hanya PERINGATAN, bukan larangan pooling."""
    ids = list(groups)
    pairs = []
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            ks = ks_2samp(groups[ids[i]], groups[ids[j]])
            pairs.append(
                {
                    "a": ids[i],
                    "b": ids[j],
                    "ks_stat": float(ks.statistic),
                    "p_value": float(ks.pvalue),
                }
            )
    return {
        "pairs": pairs,
        "warning": any(p["p_value"] < p_warn for p in pairs),
        "p_warn": p_warn,
    }
