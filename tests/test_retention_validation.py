from unittest.mock import patch

import pytest

from app.storage import HistoryStore


@pytest.mark.parametrize('days', [0, -1, True, False, 1.5, '7', None])
def test_invalid_retention_cannot_open_a_deletion_transaction(tmp_path, days):
    store = HistoryStore(tmp_path / 'history.db')
    with patch.object(store, 'connection') as connection:
        with pytest.raises(ValueError, match='positive integer'):
            store.prune(days)
        connection.assert_not_called()


def test_one_day_retention_keeps_recent_rows(tmp_path):
    from datetime import datetime, timedelta, timezone
    from app.storage import COLUMNS

    store = HistoryStore(tmp_path / 'history.db')
    now = datetime.now(timezone.utc)
    for age in (2, 0):
        sample = dict.fromkeys(COLUMNS[1:], 1.0)
        sample['timestamp'] = (now - timedelta(days=age)).isoformat()
        store.add(sample)
    store.prune(1)
    assert len(store.recent(minutes=4320)) == 1
    assert store.latest()['timestamp'] == now.isoformat(timespec='seconds')
