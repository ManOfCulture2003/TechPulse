"""Direct history query validation, including callers that bypass FastAPI."""
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest

from app.storage import COLUMNS, HistoryStore


@pytest.mark.parametrize("minutes", [True, False, 0, -1, 9, 10081, 1.5, "120", None, [], {}])
def test_invalid_history_window_never_opens_database(tmp_path, minutes):
    store = HistoryStore(tmp_path / "history.db")
    with patch.object(store, "connection") as connection:
        with pytest.raises(ValueError, match="minutes"):
            store.recent(minutes=minutes)
        connection.assert_not_called()


@pytest.mark.parametrize("minutes", [10, 120, 10080])
def test_valid_history_windows_preserve_latest_sample(tmp_path, minutes):
    store = HistoryStore(tmp_path / "history.db")
    now = datetime.now(timezone.utc)
    sample = dict.fromkeys(COLUMNS[1:], 1.0)
    sample["timestamp"] = (now - timedelta(seconds=5)).isoformat(timespec="seconds")
    store.add(sample)
    assert store.recent(minutes=minutes, limit=1) == [store.latest()]


def test_invalid_window_does_not_modify_existing_history(tmp_path):
    store = HistoryStore(tmp_path / "history.db")
    sample = dict.fromkeys(COLUMNS[1:], 1.0)
    sample["timestamp"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    store.add(sample)
    with pytest.raises(ValueError, match="minutes"):
        store.recent(minutes=10081)
    assert store.latest() == sample
