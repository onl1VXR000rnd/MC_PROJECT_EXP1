"""Nested loop paralel dan CI batch means level outer draw (FINAL 12.4, 17.17)."""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import numpy as np

from mclab.core.bootstrap import stationary_bootstrap_paths
from mclab.core.drawdown import max_drawdown_abs


def draw_task(args):
    """Satu outer draw (Mode L): replikasi dataset (ketidakpastian 'parameter' = distribusi empirisnya
    sendiri), lalu inner paths dari replikasi itu."""
    seed_seq, x, M, horizon, mean_block, dd_thr = args
    rng = np.random.default_rng(seed_seq)
    replicate = stationary_bootstrap_paths(x, 1, len(x), mean_block, rng)[0]
    paths = stationary_bootstrap_paths(replicate, M, horizon, mean_block, rng)
    eq = np.concatenate([np.zeros((M, 1)), np.cumsum(paths, axis=1)], axis=1)
    return float((max_drawdown_abs(eq) > dd_thr).mean())


def run_nested_parallel(x, B, M, horizon, mean_block, dd_thr, root_seed, workers=3):
    """Wajib dipanggil dari dalam `if __name__ == "__main__":` (Windows memakai spawn)."""
    seeds = np.random.SeedSequence(root_seed).spawn(B)
    tasks = [(s, x, M, horizon, mean_block, dd_thr) for s in seeds]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        return np.array(list(ex.map(draw_task, tasks, chunksize=1)))


def batch_means_ci(per_draw, z=1.96):
    """CI di level outer draw (path dalam satu draw berkorelasi, jadi jangan dianggap independen)."""
    per_draw = np.asarray(per_draw, float)
    m = per_draw.mean()
    se = per_draw.std(ddof=1) / np.sqrt(len(per_draw))
    return float(m), float(m - z * se), float(m + z * se)
