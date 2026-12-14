from datetime import datetime, timedelta, timezone
from unittest.mock import patch
import csv
import io

from fastapi.testclient import TestClient
from app.main import create_app
from app.storage import HistoryStore, COLUMNS


def test_startup_prunes_old_rows_before_read_only_endpoints(tmp_path):
    path = tmp_path / 'history.db'
    store = HistoryStore(path)
    now = datetime.now(timezone.utc)
    for days in (10, 1):
        sample = dict.fromkeys(COLUMNS[1:], 1.0)
        sample['timestamp'] = (now - timedelta(days=days)).isoformat(timespec='seconds')
        store.add(sample)
    app = create_app(path, collect=False)
    with patch('app.main.Monitor.sample') as sample, TestClient(app, base_url='http://127.0.0.1') as client:
        assert client.get('/api/health').status_code == 200
        rows = list(csv.DictReader(io.StringIO(client.get('/api/export.csv').text)))
        assert len(rows) == 1
        sample.assert_not_called()
        # Check storage too: export filtering alone cannot enforce retention.
        with store.connection() as connection:
            assert connection.execute('SELECT COUNT(*) FROM samples').fetchone()[0] == 1
    with TestClient(app, base_url='http://127.0.0.1'):
        assert store.latest()['timestamp'] == rows[0]['timestamp']
