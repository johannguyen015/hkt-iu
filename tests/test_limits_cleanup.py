"""Exercise the benchmark watchdog on a real process tree without invoking the solver."""

import os
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import Mock

import pytest

from tools.tune.limits_runner import kill_process_tree


@pytest.mark.skipif(os.name != "nt" and not Path("/proc/self/stat").exists(), reason="requires Windows or Linux /proc")
def test_cleanup_separate_worker_session_and_grandchild(tmp_path: Path) -> None:
    # Like the CLI and supervisor, the root and its worker start independent groups.
    # All three processes keep the same stdout pipe open throughout their sleeps.
    script = tmp_path / "sleeper.py"
    script.write_text(
        """
import os, subprocess, sys, time
from pathlib import Path

depth = int(sys.argv[1])
print(os.getpid(), flush=True)
if depth < 2:
    group = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    child = subprocess.Popen([sys.executable, __file__, str(depth + 1)], **(group if depth == 0 else {}))
else:
    Path("ready").touch()
for _ in range(600):
    if Path("stop").exists():
        break
    time.sleep(0.05)
""",
        encoding="utf-8",
    )
    group = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    # Windows venv launchers insert a wrapper PID before the first Python process.
    root = subprocess.Popen(
        [sys._base_executable, str(script), "0"], cwd=tmp_path, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, **group
    )
    try:
        deadline = time.monotonic() + 10
        while not (tmp_path / "ready").exists():
            assert root.poll() is None and time.monotonic() < deadline, "grandchild failed to start"
            time.sleep(0.02)
        ok, detail = kill_process_tree(root)
        if os.name == "nt" and not ok and detail.startswith("taskkill unavailable:"):
            pytest.skip(detail)
        assert ok, detail
        assert root.poll() is not None
        # EOF cannot arrive while a surviving child or grandchild holds the pipe.
        stdout, _ = root.communicate(timeout=3)
        pids = [int(pid) for pid in stdout.splitlines()]
        assert len(set(pids)) == 3 and pids[0] == root.pid
    finally:
        (tmp_path / "stop").touch()
        if root.poll() is None:
            kill_process_tree(root)
        root.stdout.close()


@pytest.mark.skipif(os.name != "nt", reason="Windows taskkill fallback")
def test_failed_taskkill_cannot_verify_descendants(monkeypatch: pytest.MonkeyPatch) -> None:
    root = Mock(pid=42)
    root.poll.return_value = None
    monkeypatch.setattr(subprocess, "run", Mock(return_value=subprocess.CompletedProcess([], 1, stderr="denied")))
    ok, detail = kill_process_tree(root)
    root.kill.assert_called_once()
    root.wait.assert_called_once()
    assert not ok and "descendant cleanup unverified" in detail
