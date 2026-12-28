"""Invalid readings must not create false alerts or crash the dashboard."""
import pytest
from app.monitor import compute_alerts


@pytest.mark.parametrize("value", [None, True, False, "95", "", [], {}, float("nan"), float("inf"), -float("inf"), -1, 101, 10**1000, -(10**1000)], ids=lambda v: 'oversized-int' if isinstance(v, int) and abs(v) > 1000 else None)
def test_invalid_cpu_values_are_ignored(value):
    assert compute_alerts({"cpu_percent": value}) == []


@pytest.mark.parametrize("field,threshold", [("cpu_percent", 90), ("memory_percent", 85), ("disk_percent", 90)])
def test_threshold_boundary(field, threshold):
    assert compute_alerts({field: threshold - 0.1}) == []
    alerts = compute_alerts({field: threshold})
    assert len(alerts) == 1
    assert alerts[0]["code"] == field


def test_bad_value_does_not_suppress_other_valid_alerts():
    assert [a["code"] for a in compute_alerts({"cpu_percent": "bad", "memory_percent": 92})] == ["memory_percent"]
