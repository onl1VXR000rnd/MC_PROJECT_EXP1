"""pytest configuration for tests/golden/.

S0 (kerangka): every golden file is still ignored. Each slice removes its own
entry when it opens the golden (FR-M1-02, AC-02.1). At the end of M1 this list
must contain only test_webui.py (M2) and the three test_addendum*.py (M6).
"""

collect_ignore = [
    # Later milestones (stay ignored through M1):
    "test_webui.py",       # M2 (WebUI)
    "test_addendum.py",        # M6 (Mode F)
    "test_addendum_params.py", # M6 (Mode F)
    "test_addendum_power.py",  # M6 (Mode F)
]


import os

import pytest


_ORIG_CWD = os.getcwd()
_GOLDEN_DIR = os.path.dirname(os.path.abspath(__file__))

_GOLDEN_SCRATCH = ("_cfg.json", "_deals.csv", "_bars.csv", "_report.json")


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config):
    # Kit scripts assume CWD = tests/golden (relative opens of param_schema.json,
    # _cfg.json, _report.json) and run at import time, i.e. during collection.
    os.chdir(_GOLDEN_DIR)


def pytest_collection_finish(session):
    # Restore the repo root for the call phase (other tests use root-relative
    # paths) and remove the kit's scratch files so the tree stays clean.
    os.chdir(_ORIG_CWD)
    for name in _GOLDEN_SCRATCH:
        try:
            os.unlink(os.path.join(_GOLDEN_DIR, name))
        except FileNotFoundError:
            pass
