"""Regression tests for impossible memory and disk capacity combinations."""
from datetime import datetime, timezone

import pytest

from app.storage import COLUMNS, HistoryStore


def reading(**changes):
    sample = dict.fromkeys(COLUMNS[1:], 1.0)
    sample["timestamp"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    sample.update(changes)
    return sample


@pytest.mark.parametrize("amount,total", [
    ("memory_used_gb", "memory_total_gb"),
    ("disk_free_gb", "disk_total_gb"),
])
def test_impossible_capacity_does_not_replace_history(tmp_path, amount, total):
    store = HistoryStore(tmp_path / "history.db")
    good = reading()
    store.add(good)
    invalid = reading(**{amount: 2.0, total: 1.0})
    unchanged = invalid.copy()
    with pytest.raises(ValueError, match=amount):
        store.add(invalid)
    assert invalid == unchanged
    assert store.latest() == good


@pytest.mark.parametrize("capacity", [0.0, 16.0])
def test_equal_and_zero_capacities_are_allowed(tmp_path, capacity):
    store = HistoryStore(tmp_path / "history.db")
    sample = reading(memory_used_gb=capacity, memory_total_gb=capacity,
                     disk_free_gb=capacity, disk_total_gb=capacity)
    store.add(sample)
    assert store.latest() == sample
