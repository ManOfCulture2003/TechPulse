"""Regression checks for network counters and sample timing."""
from types import SimpleNamespace
from unittest.mock import patch

from app.monitor import Monitor


def _sample(previous, current, before=10.0, after=12.0):
    monitor = Monitor(previous_network=SimpleNamespace(bytes_sent=previous[0], bytes_recv=previous[1]), previous_tick=before)
    memory = SimpleNamespace(percent=40, used=100, total=200)
    disk = SimpleNamespace(percent=30, free=100, total=200)
    with (
        patch("app.monitor.psutil.cpu_percent", return_value=12),
        patch("app.monitor.psutil.virtual_memory", return_value=memory),
        patch("app.monitor.psutil.disk_usage", return_value=disk),
        patch("app.monitor.psutil.net_io_counters", return_value=SimpleNamespace(bytes_sent=current[0], bytes_recv=current[1])),
        patch("app.monitor.psutil.sensors_battery", return_value=None),
        patch("app.monitor.psutil.boot_time", return_value=0),
        patch("app.monitor.time.monotonic", return_value=after),
    ):
        return monitor.sample()


def test_valid_network_rates_use_elapsed_time():
    sample = _sample((100, 200), (300, 500))
    assert sample["network_up_bps"] == 100
    assert sample["network_down_bps"] == 150


def test_counter_reset_does_not_masquerade_as_zero_traffic():
    sample = _sample((500, 500), (20, 800))
    assert sample["network_up_bps"] is None
    assert sample["network_down_bps"] is None


def test_nonforward_monotonic_clock_reports_unavailable():
    sample = _sample((100, 200), (300, 500), before=10, after=10)
    assert sample["network_up_bps"] is None
    assert sample["network_down_bps"] is None


def test_first_network_sample_is_unavailable():
    monitor = Monitor()
    with (
        patch("app.monitor.psutil.cpu_percent", return_value=12),
        patch("app.monitor.psutil.virtual_memory", return_value=SimpleNamespace(percent=40, used=100, total=200)),
        patch("app.monitor.psutil.disk_usage", return_value=SimpleNamespace(percent=30, free=100, total=200)),
        patch("app.monitor.psutil.net_io_counters", return_value=SimpleNamespace(bytes_sent=300, bytes_recv=500)),
        patch("app.monitor.psutil.sensors_battery", return_value=None),
        patch("app.monitor.psutil.boot_time", return_value=0),
    ):
        sample = monitor.sample()
    assert sample["network_up_bps"] is None
    assert sample["network_down_bps"] is None
