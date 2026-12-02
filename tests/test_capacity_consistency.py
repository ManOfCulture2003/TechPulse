from datetime import datetime, timezone

import pytest

from app.storage import COLUMNS, HistoryStore


@pytest.mark.parametrize('used,total', [('memory_used_gb', 'memory_total_gb'), ('disk_free_gb', 'disk_total_gb')])
def test_impossible_capacity_cannot_replace_valid_reading(tmp_path, used, total):
    store = HistoryStore(tmp_path / 'history.db')
    sample = dict.fromkeys(COLUMNS[1:], 1.0)
    sample['timestamp'] = datetime.now(timezone.utc).isoformat(timespec='seconds')
    store.add(sample)
    bad = {**sample, used: 2.0, total: 1.0}
    original = bad.copy()
    with pytest.raises(ValueError, match=used):
        store.add(bad)
    assert store.latest() == sample
    assert bad == original


def test_equal_and_zero_capacities_remain_valid(tmp_path):
    store = HistoryStore(tmp_path / 'history.db')
    for capacity in (0.0, 16.0):
        sample = dict.fromkeys(COLUMNS[1:], 0.0)
        sample.update(timestamp=datetime.now(timezone.utc).isoformat(timespec='seconds'),
                      memory_used_gb=capacity, memory_total_gb=capacity,
                      disk_free_gb=capacity, disk_total_gb=capacity)
        store.add(sample)
        assert store.latest() == sample
