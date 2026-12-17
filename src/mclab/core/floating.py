"""Estimasi drawdown mengambang (MTM) dari bar OHLC (FINAL 7.15, 10.6, 17.25)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from mclab.core.bootstrap import stationary_bootstrap_paths


def floating_series(
    pos: pd.DataFrame, bars: pd.DataFrame, contract_size: float, fx_to_account: float = 1.0
) -> pd.DataFrame:
    """ESTIMASI ekuitas intraposisi (P&L relatif terhadap awal jendela) dari bar OHLC.

    Konvensi: bar b memuat waktu t bila waktu_bar[b] <= t < waktu_bar[b+1] (searchsorted 'right' - 1).
    Posisi dibuka di bar i0 dan ditutup di bar i1:
      floating_close[b] = posisi terbuka pada PENUTUPAN bar b   -> b in [i0, i1-1]
      floating_worst[b] = harga terburuk di dalam bar b         -> b in [i0, i1]   (konservatif di bar buka/tutup)
      realized      masuk di bar i1 (tepat sekali, tanpa hitung ganda dengan floating)
    equity_close[b] = realized_cum[b]   + floating_close[b]
    equity_worst[b] = realized_cum[b-1] + floating_worst[b]
    Asumsi: kurs profit->akun = fx_to_account (konstan); komisi/swap hanya masuk saat close (via net_pnl).
    """
    tb = bars["time"].to_numpy(dtype="datetime64[ns]")
    hi, lo, cl = (bars[c].to_numpy(float) for c in ("high", "low", "close"))
    n = len(tb)
    i0 = np.searchsorted(tb, pos["open_time"].to_numpy(dtype="datetime64[ns]"), side="right") - 1
    i1 = np.searchsorted(tb, pos["close_time"].to_numpy(dtype="datetime64[ns]"), side="right") - 1
    fl_close, fl_worst, real_at = np.zeros(n), np.zeros(n), np.zeros(n)
    for a, b, side, vol, px, pnl in zip(
        i0,
        i1,
        pos["side"].to_numpy(),
        pos["volume"].to_numpy(float),
        pos["open_price"].to_numpy(float),
        pos["net_pnl"].to_numpy(float),
        strict=False,
    ):
        if b < 0:
            continue  # ditutup sebelum data bar dimulai
        a = max(int(a), 0)
        b = min(int(b), n - 1)
        sign = 1.0 if side == 0 else -1.0  # 0 = buy, 1 = sell
        mult = sign * vol * contract_size * fx_to_account
        worst = lo if side == 0 else hi
        if b > a:
            fl_close[a:b] += mult * (cl[a:b] - px)
        fl_worst[a : b + 1] += mult * (worst[a : b + 1] - px)
        real_at[b] += pnl
    real_cum = np.cumsum(real_at)
    prev_cum = np.concatenate([[0.0], real_cum[:-1]])
    return pd.DataFrame(
        {
            "realized_cum": real_cum,
            "floating_close": fl_close,
            "floating_worst": fl_worst,
            "equity_close": real_cum + fl_close,
            "equity_worst": prev_cum + fl_worst,
        },
        index=pd.DatetimeIndex(bars["time"]),
    )


def mtm_bucket(fs: pd.DataFrame) -> pd.DataFrame:
    """Blok harian dari estimasi ekuitas: delta = perubahan equity_close akhir blok; trough = titik terendah
    intrablok relatif terhadap akhir blok sebelumnya (selalu <= min(delta, 0)). Bar Sabtu/Minggu digeser ke Senin
    (sama seperti bucket_pnl) sehingga sum(delta) = equity_close terakhir."""
    t = fs.index.to_series()
    shift = np.where(t.dt.dayofweek == 5, 2, np.where(t.dt.dayofweek == 6, 1, 0))
    key = (t + pd.to_timedelta(shift, unit="D")).dt.normalize()
    g = fs.groupby(key.to_numpy())
    end, low = g["equity_close"].last(), g["equity_worst"].min()
    days = pd.bdate_range(end.index.min(), end.index.max())
    end = end.reindex(days).ffill()
    low = low.reindex(days)
    prev_end = end.shift(1).fillna(0.0)
    delta = end - prev_end
    low = low.fillna(end)
    trough = np.minimum(np.minimum(low - prev_end, delta), 0.0)
    return pd.DataFrame({"delta": delta, "trough": trough})


def simulate_cum_mtm(delta, trough, n_paths, horizon, mean_block, rng):
    """Block bootstrap atas PASANGAN (delta, trough) per blok. Kembalikan kumulatif 'berselang-seling':
    [0, dip_1, akhir_1, dip_2, akhir_2, ...] berbentuk (n_paths, 2*horizon+1) sehingga drawdown
    intrablok ikut terhitung. Pakai dengan exposure_curve / solve_exposure_limit seperti biasa;
    untuk kebijakan edge beri points_per_bucket=2."""
    pair = np.column_stack([np.asarray(delta, float), np.asarray(trough, float)])
    sims = stationary_bootstrap_paths(pair, n_paths, horizon, mean_block, rng)
    d, tr = sims[..., 0], sims[..., 1]
    cum = np.concatenate([np.zeros((n_paths, 1)), np.cumsum(d, axis=1)], axis=1)
    out = np.empty((n_paths, 2 * horizon + 1))
    out[:, 0] = 0.0
    out[:, 1::2] = cum[:, :-1] + tr
    out[:, 2::2] = cum[:, 1:]
    return out
