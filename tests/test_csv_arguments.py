import csv
import io
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest
from app.storage import COLUMNS, HistoryStore


@pytest.mark.parametrize('clock', [False, 0, '2026-12-10', [], datetime(2026, 12, 10)])
def test_csv_rejects_invalid_clock_before_database_access(tmp_path, clock):
    store = HistoryStore(tmp_path / 'data.db')
    with patch.object(store, 'connection') as connection:
        with pytest.raises(ValueError, match='now'):
            store.csv_stream(now=clock)
        connection.assert_not_called()


def test_csv_custom_cap_message_and_offset_clock(tmp_path):
    store = HistoryStore(tmp_path / 'data.db')
    now = datetime(2026, 12, 10, 12, tzinfo=timezone.utc)
    for age in (0, 60):
        store.add({**dict.fromkeys(COLUMNS[1:], 1), 'timestamp': (now-timedelta(seconds=age)).isoformat()})
    with pytest.raises(ValueError, match='1-row'):
        store.csv_stream(now=now, max_rows=1)
    utc = ''.join(store.csv_stream(now=now, max_rows=2))
    offset = ''.join(store.csv_stream(now=now.astimezone(timezone(timedelta(hours=-5))), max_rows=2))
    assert utc == offset
    assert len(list(csv.DictReader(io.StringIO(utc)))) == 2
