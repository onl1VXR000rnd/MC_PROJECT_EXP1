import os
import subprocess
import sys
from pathlib import Path

import numpy as np

from mclab.core.parallel import batch_means_ci, run_nested_parallel


def _args():
    rng = np.random.default_rng(1)
    x = rng.normal(-0.3, 5.0, 40)
    return x, 4, 30, 20, 3.0, 2.0, 123


def test_ac_15_1_workers_identical():
    x, B, M, horizon, mean_block, dd_thr, seed = _args()
    a = run_nested_parallel(x, B, M, horizon, mean_block, dd_thr, seed, workers=1)
    b = run_nested_parallel(x, B, M, horizon, mean_block, dd_thr, seed, workers=3)
    assert np.array_equal(a, b)


def test_ac_15_2_workers_two_identical():
    x, B, M, horizon, mean_block, dd_thr, seed = _args()
    a = run_nested_parallel(x, B, M, horizon, mean_block, dd_thr, seed, workers=1)
    b = run_nested_parallel(x, B, M, horizon, mean_block, dd_thr, seed, workers=2)
    assert np.array_equal(a, b)


def test_ac_15_3_spawn_start_method():
    root = Path(__file__).resolve().parents[2]
    code = (
        "import multiprocessing as mp;"
        "mp.set_start_method('spawn');"
        "import numpy as np;"
        "from mclab.core.parallel import run_nested_parallel;"
        "x=np.random.default_rng(1).normal(-0.3,5.0,40);"
        "a=run_nested_parallel(x,2,20,15,3.0,2.0,9,workers=2);"
        "print(a.tolist())"
    )
    env = dict(os.environ, PYTHONPATH=str(root / "src"))
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, check=True)
    assert r.stdout.strip().startswith("[") and "\n" not in r.stdout.strip()


def test_batch_means_ci():
    m, lo, hi = batch_means_ci([0.1, 0.2, 0.3, 0.4])
    assert lo < m < hi
