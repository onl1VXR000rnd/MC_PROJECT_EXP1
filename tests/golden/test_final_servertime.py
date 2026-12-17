import pandas as pd

from mclab.data.servertime import detect_server_offset_hours, server_to_utc


def test_final_server_time():
    # ---------------- 6. waktu server ----------------
    assert detect_server_offset_hours(1_767_000_000 + 7200, 1_767_000_000) == 2.0
    assert detect_server_offset_hours(1_767_000_000 + 10800 + 40, 1_767_000_000) == 3.0
    assert detect_server_offset_hours(1_767_000_000 + 5400, 1_767_000_000) == 1.5
    s = pd.Series(pd.to_datetime(["2026-01-15 12:00", "2026-07-15 12:00", "2026-03-15 12:00"]))
    u = server_to_utc(s, {"type": "ny_close_plus7"})
    assert list(u) == list(pd.to_datetime(["2026-01-15 10:00", "2026-07-15 09:00", "2026-03-15 09:00"])), list(u)
    z = server_to_utc(s, {"type": "zone", "name": "Europe/Athens"})
    assert list(z) == list(pd.to_datetime(["2026-01-15 10:00", "2026-07-15 09:00", "2026-03-15 10:00"])), list(z)
    f = server_to_utc(s, {"type": "fixed", "hours": 2})
    assert list(f) == list(pd.to_datetime(["2026-01-15 10:00", "2026-07-15 10:00", "2026-03-15 10:00"]))
