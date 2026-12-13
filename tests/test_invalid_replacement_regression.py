"""Regression checks: malformed replacement readings must not corrupt valid history."""
from datetime import datetime, timezone

import pytest

from app.storage import HistoryStore


def sample(**overrides):
    reading = {
        "timestamp": datetime(2026, 12, 12, 12, tzinfo=timezone.utc).isoformat(),
        "cpu_percent": 20, "memory_percent": 40, "disk_percent": 30,
        "memory_used_gb": 8, "memory_total_gb": 16,
        "disk_free_gb": 100, "disk_total_gb": 200,
        "network_up_bps": 100, "network_down_bps": 200,
    }
    reading.update(overrides)
    return reading


@pytest.mark.parametrize("invalid", [
    {"cpu_percent": float("nan")},
    {"memory_percent": 101},
    {"network_up_bps": -1},
    {"disk_total_gb": "200"},
    {"timestamp": "not-a-date"},
])
def test_invalid_replacement_keeps_previous_record(tmp_path, invalid):
    store = HistoryStore(tmp_path / "history.db")
    original = sample()
    store.add(original)
    with pytest.raises(ValueError):
        store.add(sample(**invalid))
    assert store.latest()["cpu_percent"] == 20
    with store.connection() as conn:
        assert conn.execute("SELECT COUNT(*) FROM samples").fetchone()[0] == 1


def test_rejected_reading_does_not_mutate_caller(tmp_path):
    store = HistoryStore(tmp_path / "history.db")
    reading = sample(cpu_percent=float("nan"))
    before = dict(reading)
    with pytest.raises(ValueError):
        store.add(reading)
    assert reading.keys() == before.keys()
    assert reading["timestamp"] == before["timestamp"]
    assert reading["memory_used_gb"] == before["memory_used_gb"]
    with store.connection() as conn:
        assert conn.execute("SELECT COUNT(*) FROM samples").fetchone()[0] == 0
