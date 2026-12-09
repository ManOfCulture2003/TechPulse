import csv
import io
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from app.main import create_app
from app.storage import COLUMNS, HistoryStore


@pytest.mark.parametrize('amount,total', [('memory_used_gb','memory_total_gb'), ('disk_free_gb','disk_total_gb')])
def test_invalid_capacity_preserves_api_history_after_retention(tmp_path, amount, total):
    path = tmp_path / 'readings.db'
    store = HistoryStore(path)
    now = datetime.now(timezone.utc)
    good = dict.fromkeys(COLUMNS[1:], 1.0)
    good['timestamp'] = (now - timedelta(seconds=5)).isoformat(timespec='seconds')
    store.add({**good, 'timestamp': (now - timedelta(days=10)).isoformat(timespec='seconds')})
    store.add(good)
    with TestClient(create_app(path, collect=False), base_url='http://127.0.0.1') as client:
        with pytest.raises(ValueError, match=amount):
            store.add({**good, amount: 2.0, total: 1.0})
        # Summary validation from main must coexist with capacity checks and retention.
        for arguments in ({'minutes': True}, {'interval_seconds': 1.5}, {'now': False}):
            with pytest.raises(ValueError):
                store.summary(**arguments)
        summary = store.summary(minutes=10, now=now)
        assert summary['sample_count'] == 1
        overview = client.get('/api/overview').json()['sample']
        for key, value in good.items():
            assert overview[key] == value
        assert client.get('/api/history').json()['points'] == [good]
        rows = list(csv.DictReader(io.StringIO(client.get('/api/export.csv').text)))
        assert len(rows) == 1 and float(rows[0][amount]) == 1
        with store.connection() as connection:
            assert connection.execute('SELECT COUNT(*) FROM samples').fetchone()[0] == 1
