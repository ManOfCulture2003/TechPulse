import hashlib
import subprocess
from unittest.mock import patch

import pytest
import launch


@pytest.mark.parametrize('install_succeeds', [True, False])
def test_invalid_utf8_stamp_triggers_repair(tmp_path, install_succeeds):
    requirements = tmp_path / 'requirements.txt'
    requirements.write_text('fastapi\n', encoding='utf-8')
    python = launch.environment_python(tmp_path)
    python.parent.mkdir(parents=True)
    python.touch()
    stamp = tmp_path / '.venv' / '.techpulse-requirements.sha256'
    stamp.write_bytes(b'\xff')
    failure = None if install_succeeds else subprocess.CalledProcessError(1, 'pip')
    with patch.object(launch.subprocess, 'run', side_effect=failure) as install, patch.object(launch, 'dependencies_work', return_value=True):
        if install_succeeds:
            assert launch.prepare_environment(tmp_path, 'python') == python
        else:
            with pytest.raises(subprocess.CalledProcessError):
                launch.prepare_environment(tmp_path, 'python')
    install.assert_called_once()
    assert install.call_args.args[0][1:4] == ['-m', 'pip', 'install']
    if install_succeeds:
        assert stamp.read_text(encoding='utf-8').strip() == hashlib.sha256(requirements.read_bytes()).hexdigest()
    else:
        assert stamp.read_bytes() == b'\xff'
