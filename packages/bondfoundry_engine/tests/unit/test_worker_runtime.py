"""The fastworker entry points must launch fastworker's CLI."""

from __future__ import annotations

import subprocess

from bondfoundry.workers.runtime import FASTWORKER_CLI


def test_fastworker_cli_command_runs() -> None:
    for sub in ("control-plane", "worker"):
        proc = subprocess.run(
            [*FASTWORKER_CLI, sub, "--help"], capture_output=True, text=True, check=False
        )
        assert proc.returncode == 0, proc.stderr
        assert "--task-modules" in proc.stdout
