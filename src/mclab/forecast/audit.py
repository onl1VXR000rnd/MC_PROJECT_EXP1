"""Audit arah EA dari riwayat deal (F1, Addendum A01; port golden snip_addendum)."""

from __future__ import annotations

import numpy as np
import pandas as pd


def directional_audit(entry_times, sides, px, horizon_bars, n_perm=2000, rng=None):
    """Apakah arah entry EA memprediksi gerak harga lebih baik dari kebetulan (dua null)?."""
    rng = rng or np.random.default_rng(0)
    hb = int(horizon_bars)
    logp = np.log(px.to_numpy(float))
    m = len(logp) - hb
    R = logp[hb:] - logp[:m]
    j = px.index.searchsorted(pd.DatetimeIndex(entry_times), side="right") - 1
    s = np.asarray(sides, float)
    ok = (j >= 0) & (j < m)
    j, s = j[ok], s[ok]
    n = len(j)
    if n < 2 or m <= 2 * hb:
        return {
            "n": n,
            "n_eff": 0,
            "mean_signed_return": float("nan"),
            "hit_rate": float("nan"),
            "p_side_perm": float("nan"),
            "p_time_shift": float("nan"),
            "p_value": float("nan"),
        }
    r = R[j]
    stat = float(np.mean(s * r))
    S = rng.permuted(np.tile(s, (n_perm, 1)), axis=1)
    null1 = (S * r[None, :]).mean(axis=1)
    ks = rng.integers(hb, m - hb + 1, n_perm)
    null2 = (s[None, :] * R[(j[None, :] + ks[:, None]) % m]).mean(axis=1)
    p1 = (1 + int((null1 >= stat).sum())) / (1 + n_perm)
    p2 = (1 + int((null2 >= stat).sum())) / (1 + n_perm)
    nz = r != 0
    return {
        "n": n,
        "n_eff": len(np.unique(j // hb)),
        "mean_signed_return": stat,
        "hit_rate": float(np.mean(np.sign(r[nz]) == s[nz])),
        "p_side_perm": float(p1),
        "p_time_shift": float(p2),
        "p_value": float(max(p1, p2)),
    }
