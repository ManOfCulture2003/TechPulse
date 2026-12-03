import json
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from app.monitor import Monitor


@pytest.fixture(autouse=True)
def core_metrics(monkeypatch):
    monkeypatch.setattr('app.monitor.psutil.cpu_percent', lambda **kwargs: 12)
    monkeypatch.setattr('app.monitor.psutil.virtual_memory', lambda: SimpleNamespace(percent=25, used=2**30, total=4*2**30))
    monkeypatch.setattr('app.monitor.psutil.disk_usage', lambda path: SimpleNamespace(percent=50, free=2**30, total=2*2**30))
    monkeypatch.setattr('app.monitor.psutil.net_io_counters', lambda: None)
    monkeypatch.setattr('app.monitor.psutil.boot_time', lambda: 1700000000)


@pytest.mark.parametrize('battery', [None, float('nan'), float('inf'), -1, 101, True, 'unknown'])
def test_bad_optional_battery_does_not_invalidate_core_metrics(battery):
    reading = None if battery is None else SimpleNamespace(percent=battery, power_plugged=True)
    with patch('app.monitor.psutil.sensors_battery', return_value=reading):
        sample = Monitor().sample()
    assert sample['battery'] is None
    assert sample['cpu_percent'] == 12
    json.dumps(sample, allow_nan=False)


def test_unsupported_battery_sensor_does_not_abort_sampling():
    with patch('app.monitor.psutil.sensors_battery', side_effect=NotImplementedError):
        sample = Monitor().sample()
    assert sample['battery'] is None


@pytest.mark.parametrize('percent', [0, 52.34, 100])
def test_valid_battery_percent_is_preserved(percent):
    with patch('app.monitor.psutil.sensors_battery', return_value=SimpleNamespace(percent=percent, power_plugged=False)):
        sample = Monitor().sample()
    assert sample['battery'] == {'percent': round(percent, 1), 'plugged': False}
