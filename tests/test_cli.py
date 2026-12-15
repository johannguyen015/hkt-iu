"""Command line `python -m nesting_core run / solve`: hard time limit, fallback, checks before the run, output, report."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from nesting_core.checker import check
from nesting_core.validate import checkInput, checkOptions, checkTime

ROOT = Path(__file__).resolve().parents[1]
SMALL = {
    "L": 400,
    "W": 150,
    "pieces": [
        {"id": "L", "quantity": 2, "vertices": [[0, 0], [60, 0], [60, 20], [20, 20], [20, 60], [0, 60]]},
        {"id": "sq", "quantity": 1, "vertices": [[0, 0], [30, 0], [30, 30], [0, 30]]},
        {"id": "c", "quantity": 1, "radius": 12},
    ],
}


def runCli(args, tmp_path, data=SMALL, env=None):
    src = tmp_path / "in.json"
    if not src.exists():
        src.write_text(json.dumps(data) if isinstance(data, dict) else data, encoding="utf-8")
    full_env = dict(os.environ, **(env or {}))
    t0 = time.perf_counter()
    done = subprocess.run([sys.executable, "-m", "nesting_core", *[str(a).replace("IN", str(src)) for a in args]],
                          cwd=ROOT, capture_output=True, text=True, env=full_env, timeout=120)
    return done, time.perf_counter() - t0


def _alive(pid):
    if os.name == "nt":
        out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True).stdout
        return str(pid) in out
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


# a) hard time limit and fallback

def test_hang_is_killed_on_time_with_fallback(tmp_path, monkeypatch):
    monkeypatch.setenv("TMP", str(tmp_path))
    monkeypatch.setenv("TEMP", str(tmp_path))
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    done, wall = runCli(["run", "IN", "--strategy", "greedy_b", "--time", "6"], tmp_path,
                        env={"NESTING_WORKER_FAULT": "hang"})
    assert done.returncode == 0, done.stderr
    assert wall < 6.0 + 1.0  # interpreter start-up of the CLI itself is outside the measured time
    assert "killed at the limit" in done.stderr
    solution = json.loads(done.stdout)
    report = check(SMALL, solution)
    assert report["valid"] and report["n"] >= 1  # the greedy fallback saved before the hang
    assert not list(tmp_path.glob("nesting_run_*"))  # temp folder removed


def test_grandchild_killed(tmp_path):
    """The worker starts a child that sleeps 600 s: the whole tree must be gone after the run."""
    folder = tmp_path / "tmp"
    folder.mkdir()
    env = {"NESTING_WORKER_FAULT": "hang", "TMP": str(folder), "TEMP": str(folder), "TMPDIR": str(folder)}
    marker = tmp_path / "pids.txt"
    probe = (
        "import glob, os, sys, time, threading\n"
        "from nesting_core.__main__ import main\n"
        "def watch():\n"
        "    while True:\n"
        f"        for p in glob.glob(os.path.join(r'{folder}', 'nesting_run_*', 'grandchild.pid')):\n"
        f"            open(r'{marker}', 'w').write(open(p).read()); return\n"
        "        time.sleep(0.05)\n"
        "threading.Thread(target=watch, daemon=True).start()\n"
        f"sys.exit(main(['run', r'{tmp_path / 'in.json'}', '--strategy', 'greedy_b', '--time', '6']))\n"
    )
    (tmp_path / "in.json").write_text(json.dumps(SMALL), encoding="utf-8")
    done = subprocess.run([sys.executable, "-c", probe], cwd=ROOT, capture_output=True, text=True,
                          env=dict(os.environ, **env), timeout=60)
    assert done.returncode == 0, done.stderr
    pid = int(marker.read_text())
    time.sleep(0.5)
    assert not _alive(pid)


def test_crash_uses_fallback(tmp_path):
    done, _ = runCli(["run", "IN", "--strategy", "greedy_b", "--time", "6"], tmp_path, env={"NESTING_WORKER_FAULT": "crash"})
    assert done.returncode == 0, done.stderr
    assert "solver crashed" in done.stderr and "source=fallback" in done.stderr
    report = check(SMALL, json.loads(done.stdout))
    assert report["valid"] and report["n"] >= 1


def test_time_is_kept_by_strip(tmp_path):
    done, wall = runCli(["run", "IN", "--strategy", "strip", "--time", "8", "-o", tmp_path / "out.json"], tmp_path)
    assert done.returncode == 0, done.stderr
    assert wall < 8.0 + 1.0
    line = next(x for x in done.stderr.splitlines() if x.startswith("time="))
    assert float(line.split("=")[1].split()[0]) <= 8.0


# b) checks before the run

@pytest.mark.parametrize(
    "args, needle",
    [
        (["--strategy", "strip", "--opt", "prebufer=true"], "did you mean prebuffer"),
        (["--strategy", "greedy_b", "--opt", "restarts=1", "--opt", "scorer=5"], "'scorer' must be a text"),
        (["--strategy", "strip", "--opt", "tries=two"], "'tries' must be an integer"),
        (["--strategy", "strip", "--opt", "sp_bogus=1"], "unknown option 'sp_bogus'"),
        (["--strategy", "greedy_b", "--engine", "nfp", "--opt", "engine=blf"], "contradicts --engine"),
        (["--strategy", "greedy_b", "--optimizer", "sa", "--opt", "optimizer=ga"], "contradicts --optimizer"),
        (["--strategy", "strip", "--engine", "nfp"], "does not support engine"),
        (["--strategy", "greedy_b", "--time", "3"], "too small"),
        (["--strategy", "nope"], "unknown strategy"),
    ],
)
def test_bad_command_exit_2(tmp_path, args, needle):
    done, wall = runCli(["run", "IN", *args], tmp_path)
    assert done.returncode == 2, done.stderr
    assert needle in done.stderr
    assert done.stdout == ""


def test_time_over_120_warns():
    errors, warnings = checkTime(130)
    assert not errors and "above the contest limit" in warnings[0]


def test_chain_needs_sparrow_bin(tmp_path):
    env = {k: v for k, v in os.environ.items() if k != "SPARROW_BIN"}
    src = tmp_path / "in.json"
    src.write_text(json.dumps(SMALL), encoding="utf-8")
    done = subprocess.run([sys.executable, "-m", "nesting_core", "run", str(src), "--strategy", "chain", "--time", "6"],
                          cwd=ROOT, capture_output=True, text=True, env=env, timeout=60)
    assert done.returncode == 2 and "SPARROW_BIN" in done.stderr


def test_solve_missing_config_exit_2(tmp_path):
    done, _ = runCli(["solve", "IN", "--config", tmp_path / "missing.json"], tmp_path)
    assert done.returncode == 2 and "cannot read config" in done.stderr


@pytest.mark.parametrize(
    "data, needle",
    [
        ("{not json", "not valid JSON"),
        ({**SMALL, "pieces": [{"id": "cw", "quantity": 1, "vertices": [[0, 0], [0, 10], [10, 10], [10, 0]]}]},
         "'cw'): vertices are not counter-clockwise"),
        ({**SMALL, "pieces": [{"id": "zero", "quantity": 1, "radius": 0}]},
         "'zero'): radius must be a positive number"),
        ({"L": 400, "pieces": []}, "W must be a positive number"),
    ],
)
def test_bad_input_exit_3(tmp_path, data, needle):
    done, _ = runCli(["run", "IN", "--strategy", "greedy_b", "--time", "6"], tmp_path, data=data)
    assert done.returncode == 3, done.stderr
    assert needle in done.stderr


def test_rotated_piece_fits():
    """A long thin piece that only fits diagonally-free rotations is accepted (it fits turned by 90 degrees)."""
    data = {"L": 6000, "W": 1500, "pieces": [{"id": "pole", "quantity": 1, "vertices": [[0, 0], [10, 0], [10, 3000], [0, 3000]]}]}
    assert checkInput(data) == []


def test_oversize_circle_returns_empty_exit_0(tmp_path):
    """Oversize circle is a valid input that returns empty placements with exit code 0."""
    data = {**SMALL, "pieces": [{"id": "ball", "quantity": 1, "radius": 80}]}
    out = tmp_path / "out.json"
    done, _ = runCli(["run", "IN", "--strategy", "greedy_b", "--time", "6", "-o", out], tmp_path, data=data)
    assert done.returncode == 0, done.stderr
    solution = json.loads(out.read_text(encoding="utf-8"))
    assert solution == {"placements": []}
    report = check(data, solution)
    assert report["valid"] and report["n"] == 0 and report["WA"] == 400 * 150


def test_check_options_split_inner():
    assert checkOptions("split", {"inner": "strip", "i_tries": 2}) == []
    assert "i_trie" in checkOptions("split", {"inner": "strip", "i_trie": 2})[0]


# c) bugs seen before

def test_strip_without_output_keeps_stdout_clean(tmp_path):
    done, _ = runCli(["run", "IN", "--strategy", "strip", "--time", "8"], tmp_path)
    assert done.returncode == 0, done.stderr
    report = check(SMALL, json.loads(done.stdout))  # stdout is exactly the JSON answer
    assert report["valid"]
    assert "strip:" not in done.stdout


def test_greedy_b_unknown_option_no_type_error(tmp_path):
    done, _ = runCli(["run", "IN", "--strategy", "greedy_b", "--opt", "prebuffer=true", "--time", "6"], tmp_path)
    assert done.returncode == 2 and "TypeError" not in done.stderr


def test_solvejson_catches_strategy_crash(monkeypatch):
    from nesting_core import solve
    from nesting_core.strategies import strip

    def boom(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(strip, "solve", boom)
    solution, report = solve.solveJson(SMALL, {"strategy": "strip", "options": {}}, 6)
    assert report["valid"] and report["n"] >= 1  # greedy B fallback


# d) output

def test_output_file_matches_problem_format(tmp_path):
    out = tmp_path / "out.json"
    done, _ = runCli(["run", "IN", "--strategy", "greedy_b", "--time", "6", "-o", out], tmp_path)
    assert done.returncode == 0 and done.stdout == ""
    solution = json.loads(out.read_text(encoding="utf-8"))
    assert list(solution) == ["placements"]
    by_id = {p["id"]: p for p in SMALL["pieces"]}
    for p in solution["placements"]:
        assert set(p) in ({"set_id", "piece_id", "vertices"}, {"set_id", "piece_id", "center"})
        if "vertices" in p:
            assert len(p["vertices"]) == len(by_id[p["piece_id"]]["vertices"])
    assert check(SMALL, solution)["valid"]
    assert not list(tmp_path.glob("*.tmp"))


def test_solve_default_config(tmp_path):
    out = tmp_path / "out.json"
    done, _ = runCli(["solve", "IN", "--time", "8", "-o", out], tmp_path)
    assert done.returncode == 0, done.stderr
    assert "strategy=strip" in done.stderr
    assert check(SMALL, json.loads(out.read_text(encoding="utf-8")))["valid"]


# e) report on stderr

def test_report_lines(tmp_path):
    done, _ = runCli(["run", "IN", "--strategy", "greedy_b", "--time", "6", "-o", tmp_path / "o.json"], tmp_path)
    err = done.stderr
    assert "strategy=greedy_b engine=nfp engine_version=" in err and "strategy_version=" in err
    line = next(x for x in err.splitlines() if x.startswith("n="))
    assert "/" in line and "%" in line and "valid=True" in line and "WA=" in line
    assert "limit 6 s" in err
