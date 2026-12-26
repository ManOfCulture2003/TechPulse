import subprocess
from unittest.mock import patch
import pytest
import launch


def test_stalled_environment_creation_has_a_limit_and_no_success_stamp(tmp_path):
    (tmp_path / 'requirements.txt').write_text('fastapi\n')
    with patch.object(launch.subprocess, 'run', side_effect=subprocess.TimeoutExpired('venv', 120)) as run:
        with pytest.raises(launch.LaunchError, match='environment creation'):
            launch.prepare_environment(tmp_path, 'python')
        assert run.call_args.kwargs['timeout'] == 120
        assert run.call_count == 1
    assert not (tmp_path / '.venv' / '.techpulse-requirements.sha256').exists()


def test_successful_creation_still_installs_and_stamps(tmp_path):
    (tmp_path / 'requirements.txt').write_text('fastapi\n')
    python = launch.environment_python(tmp_path)
    def create_or_install(command, **kwargs):
        if command[1:3] == ['-m', 'venv']:
            assert kwargs['timeout'] == 120
            python.parent.mkdir(parents=True)
            python.touch()
    with patch.object(launch.subprocess, 'run', side_effect=create_or_install), patch.object(launch, 'dependencies_work', return_value=True):
        assert launch.prepare_environment(tmp_path, 'python') == python
    assert (tmp_path / '.venv' / '.techpulse-requirements.sha256').is_file()
