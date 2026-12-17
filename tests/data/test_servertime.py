import pandas as pd

from mclab.data.servertime import (
    detect_server_offset_hours,
    server_to_utc,
    unconverted_count,
)


def test_ac_10_1_dst_us_vs_eu():
    s = pd.Series(pd.to_datetime(["2026-03-15 12:00"]))
    ny = server_to_utc(s, {"type": "ny_close_plus7"})
    at = server_to_utc(s, {"type": "zone", "name": "Europe/Athens"})
    assert ny.iloc[0] == pd.Timestamp("2026-03-15 09:00")
    assert at.iloc[0] == pd.Timestamp("2026-03-15 10:00")


def test_ac_10_2_offset_rounds_to_half_hour():
    t = 1_767_000_000
    assert detect_server_offset_hours(t + 7200 + 60, t) == 2.0
    assert detect_server_offset_hours(t + 7200 + 60, t) != 2.1


def test_invalid_rule_raises():
    s = pd.Series(pd.to_datetime(["2026-01-15 12:00"]))
    try:
        server_to_utc(s, {"type": "unknown"})
    except ValueError as exc:
        assert "unknown" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_dst_gap_and_ambiguity_become_nat_and_counted():
    # Eropa/Athens: 29 Mar 2026 03:30 tidak ada (gap), 25 Oct 2026 03:30 ambigu.
    s = pd.Series(pd.to_datetime(["2026-03-29 03:30", "2026-10-25 03:30", "2026-01-15 12:00"]))
    u = server_to_utc(s, {"type": "zone", "name": "Europe/Athens"})
    assert pd.isna(u.iloc[0]) and pd.isna(u.iloc[1])
    assert u.iloc[2] == pd.Timestamp("2026-01-15 10:00")
    assert unconverted_count(u) == 2
