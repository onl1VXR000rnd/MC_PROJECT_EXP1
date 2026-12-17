"""pytest configuration for tests/golden/.

S0 (kerangka): every golden file is still ignored. Each slice removes its own
entry when it opens the golden (FR-M1-02, AC-02.1). At the end of M1 this list
must contain only test_webui.py (M2) and the three test_addendum*.py (M6).
"""

collect_ignore = [
    # M1 golden — opened slice by slice:
    "test_final.py",       # S1-S2
    "test_schema.py",      # S6
    "test_gate_v03.py",    # S8
    "test_pipeline.py",    # S7 (end-to-end, needs GX-01/GX-02)
    "test_gate_v04.py",    # S8
    # Later milestones (stay ignored through M1):
    "test_webui.py",       # M2 (WebUI)
    "test_addendum.py",        # M6 (Mode F)
    "test_addendum_params.py", # M6 (Mode F)
    "test_addendum_power.py",  # M6 (Mode F)
]
