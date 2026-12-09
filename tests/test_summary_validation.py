"""Direct callers must not bypass the diagnostic summary input contract."""
from datetime import datetime, timezone
from unittest.mock import patch

import pytest

from app.storage import HistoryStore


@pytest.mark.parametrize("minutes", [None, True, False, 9, 1441, 10.0, "60", float("nan")])
def test_summary_rejects_invalid_window_before_query(tmp_path, minutes):
    store = HistoryStore(tmp_path / "metrics.db")
    with patch.object(store, "connection") as connection:
        with pytest.raises(ValueError, match="minutes"):
            store.summary(minutes=minutes)
        connection.assert_not_called()


@pytest.mark.parametrize("interval", [None, True, False, 0, 3601, 15.0, "15", float("inf")])
def test_summary_rejects_invalid_interval_before_query(tmp_path, interval):
    store = HistoryStore(tmp_path / "metrics.db")
    with patch.object(store, "connection") as connection:
        with pytest.raises(ValueError, match="interval_seconds"):
            store.summary(interval_seconds=interval)
        connection.assert_not_called()


@pytest.mark.parametrize("clock", [False, "2026-12-06", 123, datetime(2026, 12, 6)])
def test_summary_rejects_invalid_clock_before_query(tmp_path, clock):
    store = HistoryStore(tmp_path / "metrics.db")
    with patch.object(store, "connection") as connection:
        with pytest.raises(ValueError, match="now"):
            store.summary(now=clock)
        connection.assert_not_called()


def test_summary_accepts_valid_boundary_values(tmp_path):
    store = HistoryStore(tmp_path / "metrics.db")
    for minutes, interval in ((10, 1), (1440, 3600)):
        result = store.summary(minutes=minutes, interval_seconds=interval,
                               now=datetime(2026, 12, 6, tzinfo=timezone.utc))
        assert result["window_minutes"] == minutes
        assert result["sample_count"] == 0
