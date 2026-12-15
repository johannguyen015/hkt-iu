"""Benchmark runner: supervised solver invocation, independent checking, process-tree cleanup, and JSONL output."""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .limits_schema import (
    CONTEST_LIMIT_S,
    SCHEMA_VERSION,
    collect_hardware_metadata,
    compute_solver_fingerprint,
    file_sha256,
)

DEFAULT_OUTER_TIMEOUT_PAD_S = 30.0
DEFAULT_CHECKER_TIMEOUT_S = 60.0
MAX_LOG_CHARS = 2000

_WORKER_SAVED_RE = re.compile(r"worker:\s+saved\s+n=(\d+)\s+\((\w+)\)")
_STRIP_ATTEMPT_RE = re.compile(r"^strip:\s+n=(\d+)\s+length=([0-9.]+)\s+\(limit\s+([0-9.]+)\)\s+in\s+(\d+)\s+s", re.MULTILINE)
_STRIP_ABANDONED_RE = re.compile(r"^strip:\s+n=(\d+)\s+abandoned at the hard time limit", re.MULTILINE)
_REPORT_N_RE = re.compile(r"^n=(\d+)/(\d+)\s+\([^)]+\)\s+valid=(True|False)\s+WA=([0-9.eE+-]+)\s+source=(\S+)", re.MULTILINE)
_REPORT_TIME_RE = re.compile(r"^time=([0-9.]+)\s+s\s+/\s+limit\s+([0-9.]+)\s+s\s+\(([^)]+)\)", re.MULTILINE)


def parse_solver_stderr(stderr_text: str) -> dict[str, Any]:
    """Extract available P1 diagnostic signals from nesting_core supervisor/worker stderr."""
    text = stderr_text or ""
    supervisor_timeout = "killed at the limit" in text
    solver_crashed_msg = "solver crashed" in text

    greedy_start_n: int | None = None
    sparrow_saved_ns: list[int] = []
    for m in _WORKER_SAVED_RE.finditer(text):
        n_val, src = int(m.group(1)), m.group(2)
        if src == "fallback" and greedy_start_n is None:
            greedy_start_n = n_val
        elif src == "strategy":
            sparrow_saved_ns.append(n_val)

    completed_attempts = len(_STRIP_ATTEMPT_RE.findall(text))
    abandoned_attempts = len(_STRIP_ABANDONED_RE.findall(text))
    actual_sparrow_attempts: int | None = (
        completed_attempts + abandoned_attempts if (completed_attempts or abandoned_attempts) else None
    )

    solver_source: str | None = None
    m_rep = _REPORT_N_RE.search(text)
    if m_rep:
        solver_source = m_rep.group(5)
    fallback_used = solver_source == "fallback" if solver_source is not None else False

    sparrow_result_n: int | None = None
    if sparrow_saved_ns:
        sparrow_result_n = max(sparrow_saved_ns)
    elif solver_source == "strategy" and m_rep:
        sparrow_result_n = int(m_rep.group(1))

    supervisor_elapsed_s: float | None = None
    m_time = _REPORT_TIME_RE.search(text)
    if m_time:
        supervisor_elapsed_s = float(m_time.group(1))

    return {
        "supervisor_timeout": supervisor_timeout,
        "solver_crashed_msg": solver_crashed_msg,
        "solver_source": solver_source,
        "fallback_used": fallback_used,
        "supervisor_elapsed_s": supervisor_elapsed_s,
        "greedy_start_n": greedy_start_n,
        "actual_sparrow_attempts": actual_sparrow_attempts,
        "sparrow_result_n": sparrow_result_n,
    }


def _collect_posix_descendants(root_pid: int) -> tuple[set[int], set[int]]:
    """Collect descendant PIDs and their PGIDs via /proc before killing the parent."""
    ppid_map: dict[int, list[int]] = {}
    pgid_map: dict[int, int] = {}
    proc_root = Path("/proc")
    if not proc_root.is_dir():
        return set(), set()

    for entry in proc_root.iterdir():
        if not entry.name.isdigit():
            continue
        pid = int(entry.name)
        try:
            stat_text = (entry / "stat").read_text(encoding="utf-8", errors="replace")
            rparen = stat_text.rfind(")")
            if rparen == -1:
                continue
            fields = stat_text[rparen + 2 :].split()
            if len(fields) >= 3:
                ppid = int(fields[1])
                pgid = int(fields[2])
                ppid_map.setdefault(ppid, []).append(pid)
                pgid_map[pid] = pgid
        except OSError:
            continue

    # Also inspect /proc/<pid>/task/*/children when available.
    descendants: set[int] = set()
    stack = [root_pid]
    while stack:
        cur = stack.pop()
        children = set(ppid_map.get(cur, []))
        task_dir = proc_root / str(cur) / "task"
        if task_dir.is_dir():
            try:
                for tid_dir in task_dir.iterdir():
                    cfile = tid_dir / "children"
                    if cfile.is_file():
                        for tok in cfile.read_text(encoding="utf-8", errors="replace").split():
                            if tok.isdigit():
                                children.add(int(tok))
            except OSError:
                pass
        for ch in children:
            if ch not in descendants and ch != root_pid:
                descendants.add(ch)
                stack.append(ch)

    pgids = {pgid_map[p] for p in descendants if p in pgid_map}
    if root_pid in pgid_map:
        pgids.add(pgid_map[root_pid])
    return descendants, pgids


def _pid_alive_posix(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def kill_process_tree(proc: subprocess.Popen[Any]) -> tuple[bool, str]:
    """Terminate a subprocess and its entire process tree; return (cleanup_verified, detail)."""
    if proc.poll() is not None and os.name == "nt":
        return True, "already exited"

    if os.name == "nt":
        try:
            killed = subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            if killed.returncode == 0:
                proc.wait(timeout=5)
                return True, "terminated via taskkill"
            error = killed.stderr.strip()
            denied = any(s in error.lower() for s in ("access is denied", "user name or password is incorrect"))
            detail = f"taskkill unavailable: {error}" if denied else f"taskkill failed ({killed.returncode}): {error}"
        except (FileNotFoundError, PermissionError) as exc:
            detail = f"taskkill unavailable: {exc}"
        except (OSError, subprocess.TimeoutExpired) as exc:
            detail = f"taskkill failed: {exc}"

        # Killing only the root cannot verify that its descendants stopped.
        try:
            proc.kill()
            proc.wait(timeout=3)
        except (OSError, subprocess.TimeoutExpired):
            return False, f"pid {proc.pid} still alive after taskkill"
        return False, f"{detail}; descendant cleanup unverified"

    own_pgid = os.getpgrp()
    descendants, pgids = _collect_posix_descendants(proc.pid)
    pgids.discard(own_pgid)

    for pgid in sorted(pgids):
        try:
            os.killpg(pgid, signal.SIGTERM)
        except OSError:
            pass
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except OSError:
        pass

    try:
        proc.wait(timeout=2.0)
    except subprocess.TimeoutExpired:
        pass

    for pgid in sorted(pgids):
        try:
            os.killpg(pgid, signal.SIGKILL)
        except OSError:
            pass
    for pid in sorted(descendants):
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except OSError:
        try:
            proc.kill()
        except OSError:
            pass

    try:
        proc.wait(timeout=3.0)
    except subprocess.TimeoutExpired:
        return False, f"root pid {proc.pid} did not exit after SIGKILL"

    # Brief grace period for kernel to reap killed descendants.
    deadline = time.monotonic() + 1.0
    survivors = [p for p in descendants if _pid_alive_posix(p)]
    while survivors and time.monotonic() < deadline:
        time.sleep(0.05)
        survivors = [p for p in descendants if _pid_alive_posix(p)]

    if survivors:
        return False, f"descendant PIDs still alive after SIGKILL: {sorted(survivors)}"
    return True, "process tree terminated"


def default_solver_runner(
    *,
    input_path: Path,
    output_path: Path,
    config_path: Path,
    time_budget_s: float,
    cpu_budget: int,
    outer_timeout_s: float,
    repo_root: Path,
) -> dict[str, Any]:
    """Invoke supervised nesting_core solve CLI as an isolated subprocess."""
    cmd = [
        sys.executable,
        "-m",
        "nesting_core",
        "solve",
        str(input_path),
        "-o",
        str(output_path),
        "--config",
        str(config_path),
        "--time",
        str(time_budget_s),
    ]
    env = dict(os.environ)
    env["NESTING_CPUS"] = str(cpu_budget)
    env["OMP_NUM_THREADS"] = "1"
    env["OPENBLAS_NUM_THREADS"] = "1"
    env["MKL_NUM_THREADS"] = "1"

    extra: dict[str, Any] = (
        {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
        if os.name == "nt"
        else {"start_new_session": True}
    )

    t0 = time.perf_counter()
    proc = subprocess.Popen(
        cmd,
        cwd=repo_root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
        **extra,
    )
    outer_timeout = False
    cleanup_ok = True
    cleanup_detail = ""
    try:
        stdout_text, stderr_text = proc.communicate(timeout=outer_timeout_s)
    except subprocess.TimeoutExpired as exc:
        outer_timeout = True
        cleanup_ok, cleanup_detail = kill_process_tree(proc)
        raw_out = exc.stdout or ""
        raw_err = exc.stderr or ""
        stdout_text = raw_out.decode("utf-8", errors="replace") if isinstance(raw_out, bytes) else raw_out
        stderr_text = raw_err.decode("utf-8", errors="replace") if isinstance(raw_err, bytes) else raw_err
        if cleanup_ok:
            # Drain any remaining buffered pipe output safely.
            try:
                rem_out, rem_err = proc.communicate(timeout=1.0)
                stdout_text = stdout_text or rem_out
                stderr_text = stderr_text or rem_err
            except (subprocess.TimeoutExpired, OSError, ValueError):
                pass
    runtime_s = time.perf_counter() - t0
    return {
        "exit_code": proc.returncode,
        "stdout": stdout_text or "",
        "stderr": stderr_text or "",
        "solver_runtime_s": runtime_s,
        "outer_timeout": outer_timeout,
        "cleanup_ok": cleanup_ok,
        "cleanup_detail": cleanup_detail,
    }


def default_checker_runner(
    *,
    input_path: Path,
    output_path: Path,
    timeout_s: float,
    repo_root: Path,
) -> dict[str, Any]:
    """Invoke nesting_core.checker.check in an isolated subprocess."""
    cmd = [
        sys.executable,
        "-m",
        "tools.tune.limits_bench",
        "_check",
        str(input_path),
        str(output_path),
    ]
    extra: dict[str, Any] = (
        {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
        if os.name == "nt"
        else {"start_new_session": True}
    )
    t0 = time.perf_counter()
    proc = subprocess.Popen(
        cmd,
        cwd=repo_root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        **extra,
    )
    try:
        stdout_text, stderr_text = proc.communicate(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        kill_process_tree(proc)
        return {
            "ok": False,
            "checker_time_s": time.perf_counter() - t0,
            "report": None,
            "error": f"independent checker timed out after {timeout_s:g} s",
        }
    checker_time_s = time.perf_counter() - t0
    if proc.returncode != 0:
        return {
            "ok": False,
            "checker_time_s": checker_time_s,
            "report": None,
            "error": f"checker exited {proc.returncode}: {(stderr_text or '')[-MAX_LOG_CHARS:]}",
        }
    try:
        report = json.loads(stdout_text)
    except json.JSONDecodeError as exc:
        return {
            "ok": False,
            "checker_time_s": checker_time_s,
            "report": None,
            "error": f"checker produced invalid JSON: {exc}",
        }
    return {
        "ok": True,
        "checker_time_s": checker_time_s,
        "report": report,
        "error": None,
    }


def _truncate(text: str | None, limit: int = MAX_LOG_CHARS) -> str | None:
    if not text:
        return None
    if len(text) <= limit:
        return text
    return text[-limit:]


def run_task(
    task: dict[str, Any],
    manifest: dict[str, Any],
    *,
    dataset_root: Path,
    repo_root: Path,
    out_dir: Path,
    hardware: dict[str, Any],
    outer_timeout_pad_s: float = DEFAULT_OUTER_TIMEOUT_PAD_S,
    checker_timeout_s: float = DEFAULT_CHECKER_TIMEOUT_S,
    save_error_samples: int | None = None,
    error_samples_saved: list[int] | None = None,
    solver_runner: Callable[..., dict[str, Any]] = default_solver_runner,
    checker_runner: Callable[..., dict[str, Any]] = default_checker_runner,
) -> dict[str, Any]:
    """Execute one logical task and return its complete raw result record."""
    cfg_entry = manifest["configs"][task["config_id"]]
    effective_cfg = cfg_entry["effective_config"]
    time_budget_s = float(manifest["time_budget_s"])
    cpu_budget = int(manifest["cpu_budget"])
    input_path = (dataset_root / task["input_file"]).resolve()

    base_record: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "round_id": manifest["round_id"],
        "mode": manifest["mode"],
        "task_id": task["task_id"],
        "config_id": task["config_id"],
        "effective_config_hash": task["effective_config_hash"],
        "effective_configuration": effective_cfg,
        "family": task["family"],
        "split": task["split"],
        "input_file": task["input_file"],
        "input_sha256": task["input_sha256"],
        "dataset_hash": manifest["dataset_hash"],
        "seed": manifest["seed"],
        "time_budget_s": time_budget_s,
        "cpu_budget": cpu_budget,
        "commit_sha": manifest["commit_sha"],
        "solver_fingerprint": manifest["solver_fingerprint"],
        "dependency_lock_hash": manifest["dependency_lock_hash"],
        "strategy_version": manifest["strategy_version"],
        "engine_version": manifest["engine_version"],
        "spyrrow_version": manifest["spyrrow_version"],
        "reused": False,
        # Quality metrics (populated only when independent checker confirms valid=True)
        "valid": None,
        "n": None,
        "n_area": task["n_area"],
        "packing_ratio": None,
        "utilization": None,
        "WA": None,
        "set_area": task["set_area"],
        "fabric_area": task["fabric_area"],
        "metadata_n_area_mismatch": False,
        # Runtime & profiling
        "solver_runtime_s": None,
        "independent_checker_time_s": None,
        "input_validation_time_s": None,
        "preprocessing_time_s": None,
        "greedy_time_s": None,
        "sparrow_preparation_time_s": None,
        "sparrow_optimization_time_s": None,
        "internal_checker_time_s": None,
        "output_serialization_time_s": None,
        "unattributed_time_s": None,
        # Input & search characteristics
        "piece_types": task["piece_types"],
        "pieces_per_set": task["pieces_per_set"],
        "max_vertices": task["max_vertices"],
        "total_polygon_vertices": task["total_polygon_vertices"],
        "circle_count": task["circle_count"],
        "actual_sparrow_attempts": None,
        "greedy_start_n": None,
        "sparrow_result_n": None,
        # Execution status & flags
        "status": "infrastructure_error",
        "exit_code": None,
        "over_budget": False,
        "over_contest_limit": False,
        "supervisor_timeout": False,
        "outer_timeout": False,
        "solver_crashed": False,
        "fallback_used": False,
        "error": None,
        "checker_errors": None,
        # Hardware & CI provenance
        "cpu_model": hardware.get("cpu_model"),
        "cpu_count": hardware.get("cpu_count"),
        "nesting_cpus": hardware.get("nesting_cpus"),
        "runner_os": hardware.get("runner_os"),
        "runner_image": hardware.get("runner_image"),
        "workflow_run_id": hardware.get("workflow_run_id"),
        "workflow_run_attempt": hardware.get("workflow_run_attempt"),
        "runner_profile": manifest["runner_profile"],
    }

    if not input_path.is_file():
        base_record["error"] = f"missing input file: {input_path}"
        return base_record
    actual_sha = file_sha256(input_path)
    if actual_sha != task["input_sha256"]:
        base_record["error"] = f"input SHA-256 mismatch: {actual_sha} != {task['input_sha256']}"
        return base_record

    work_dir = Path(tempfile.mkdtemp(prefix="limits_task_"))
    try:
        config_path = work_dir / "config.json"
        output_path = work_dir / "output.json"
        config_path.write_text(json.dumps(effective_cfg), encoding="utf-8")

        outer_timeout_s = time_budget_s + outer_timeout_pad_s
        run_res = solver_runner(
            input_path=input_path,
            output_path=output_path,
            config_path=config_path,
            time_budget_s=time_budget_s,
            cpu_budget=cpu_budget,
            outer_timeout_s=outer_timeout_s,
            repo_root=repo_root,
        )
        runtime_s = float(run_res["solver_runtime_s"])
        exit_code = run_res["exit_code"]
        stderr_text = run_res.get("stderr") or ""
        diag = parse_solver_stderr(stderr_text)

        base_record["solver_runtime_s"] = runtime_s
        base_record["exit_code"] = exit_code
        base_record["over_budget"] = runtime_s > time_budget_s
        base_record["over_contest_limit"] = runtime_s > CONTEST_LIMIT_S
        base_record["supervisor_timeout"] = diag["supervisor_timeout"]
        base_record["outer_timeout"] = bool(run_res.get("outer_timeout"))
        base_record["fallback_used"] = diag["fallback_used"]
        base_record["actual_sparrow_attempts"] = diag["actual_sparrow_attempts"]
        base_record["greedy_start_n"] = diag["greedy_start_n"]
        base_record["sparrow_result_n"] = diag["sparrow_result_n"]
        base_record["solver_crashed"] = bool(
            diag["solver_crashed_msg"] or (exit_code not in (0, 2, 3, None) and not run_res.get("outer_timeout"))
        )

        if run_res.get("outer_timeout") and not run_res.get("cleanup_ok", True):
            base_record["status"] = "infrastructure_error"
            base_record["error"] = (
                f"outer timeout cleanup failed: {run_res.get('cleanup_detail')}; "
                f"stderr={_truncate(stderr_text, 600)}"
            )
            return base_record

        if run_res.get("outer_timeout"):
            base_record["status"] = "outer_timeout"
            base_record["error"] = _truncate(stderr_text) or f"outer watchdog timeout at {outer_timeout_s:g} s"
            return base_record

        if exit_code == 3:
            base_record["status"] = "input_rejected"
            base_record["error"] = _truncate(stderr_text) or "input rejected by nesting_core.validate (exit 3)"
            return base_record

        if exit_code != 0:
            base_record["status"] = "solver_error"
            base_record["error"] = _truncate(stderr_text) or f"solver exited with code {exit_code}"
            return base_record

        if not output_path.is_file():
            base_record["status"] = "missing_output"
            base_record["error"] = _truncate(stderr_text) or "solver exited 0 without creating output file"
            return base_record

        chk = checker_runner(
            input_path=input_path,
            output_path=output_path,
            timeout_s=checker_timeout_s,
            repo_root=repo_root,
        )
        base_record["independent_checker_time_s"] = chk.get("checker_time_s")
        if not chk.get("ok"):
            base_record["status"] = "checker_error"
            base_record["error"] = chk.get("error")
            return base_record

        report = chk["report"]
        valid = bool(report.get("valid"))
        base_record["valid"] = valid
        base_record["checker_errors"] = report.get("errors") or []

        if not valid:
            base_record["status"] = "invalid"
            base_record["error"] = f"independent checker rejected output ({len(base_record['checker_errors'])} error(s))"
            if save_error_samples is None or (error_samples_saved is not None and error_samples_saved[0] < save_error_samples):
                samples_dir = out_dir / "error_samples"
                samples_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(output_path, samples_dir / f"{task['task_id']}.json")
                if error_samples_saved is not None:
                    error_samples_saved[0] += 1
            return base_record

        n_val = int(report["n"])
        set_area = float(report["set_area"])
        wa_val = float(report["WA"])
        util_val = float(report["utilization"])
        fabric_area = float(task["fabric_area"]) if task["fabric_area"] is not None else None
        calc_n_area = int(fabric_area // set_area) if (fabric_area and set_area > 0) else None
        if calc_n_area is not None and task["n_area"] is not None and calc_n_area != int(task["n_area"]):
            base_record["metadata_n_area_mismatch"] = True

        n_area = task["n_area"]
        packing_ratio = (n_val / float(n_area)) if (isinstance(n_area, int) and n_area > 0) else None

        base_record["status"] = "ok"
        base_record["n"] = n_val
        base_record["WA"] = wa_val
        base_record["utilization"] = util_val
        base_record["set_area"] = set_area
        base_record["packing_ratio"] = packing_ratio if (packing_ratio is not None and math.isfinite(packing_ratio)) else None
        return base_record
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


def run_shard(
    *,
    manifest_path: Path,
    shard_id: str,
    dataset_root: Path,
    repo_root: Path,
    out_dir: Path,
    outer_timeout_pad_s: float = DEFAULT_OUTER_TIMEOUT_PAD_S,
    checker_timeout_s: float = DEFAULT_CHECKER_TIMEOUT_S,
    save_error_samples: int | None = None,
    verify_solver_fingerprint: bool = True,
    solver_runner: Callable[..., dict[str, Any]] = default_solver_runner,
    checker_runner: Callable[..., dict[str, Any]] = default_checker_runner,
) -> dict[str, Any]:
    """Execute all tasks in one manifest shard sequentially and stream results to JSONL."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if verify_solver_fingerprint:
        current_fp = compute_solver_fingerprint(repo_root, manifest["strategy"])["solver_fingerprint"]
        if current_fp != manifest["solver_fingerprint"]:
            raise ValueError(
                f"Solver fingerprint mismatch: manifest={manifest['solver_fingerprint']} vs repo={current_fp}"
            )

    shards_by_id = {s["shard_id"]: s for s in manifest["shards"]}
    if shard_id not in shards_by_id:
        raise ValueError(f"Unknown shard_id {shard_id!r} in {manifest_path}")

    tasks_by_id = {t["task_id"]: t for t in manifest["logical_tasks"]}
    shard_task_ids = shards_by_id[shard_id]["task_ids"]
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / f"results_{shard_id}.jsonl"
    hardware = collect_hardware_metadata(int(manifest["cpu_budget"]), manifest.get("runner_profile"))

    samples_counter = [0]
    completed = 0
    infra_error = False

    with jsonl_path.open("w", encoding="utf-8") as handle:
        for tid in shard_task_ids:
            rec = run_task(
                tasks_by_id[tid],
                manifest,
                dataset_root=dataset_root,
                repo_root=repo_root,
                out_dir=out_dir,
                hardware=hardware,
                outer_timeout_pad_s=outer_timeout_pad_s,
                checker_timeout_s=checker_timeout_s,
                save_error_samples=save_error_samples,
                error_samples_saved=samples_counter,
                solver_runner=solver_runner,
                checker_runner=checker_runner,
            )
            handle.write(json.dumps(rec, ensure_ascii=False) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
            completed += 1
            if rec["status"] == "infrastructure_error":
                infra_error = True
                break

    return {
        "shard_id": shard_id,
        "expected_tasks": len(shard_task_ids),
        "completed_tasks": completed,
        "infrastructure_error": infra_error,
        "jsonl_path": str(jsonl_path),
    }
