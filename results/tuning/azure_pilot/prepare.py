"""Build standalone pilot manifests using the existing Limits planner."""

import csv
import hashlib
import json
import random
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.tune.limits_planner import build_plan
from tools.tune.limits_schema import DEFAULT_BASELINE_PATH, DEFAULT_DATASET_ROOT, file_sha256

PROFILE = "azure:malaysiawest:Standard_D4s_v4:4cpu"
COMMIT = "e759fdda8b40550e28b2d1c938e0d845638e63d5"
BASELINE_HASH = "b15b600a5226b674dd03951e224e0992d2ccce4e9755c88cfd94ca60568966bc"
CONFIGS = ("G25", "S70")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def restrict(manifest, tasks, round_id, shard_size):
    ordered = sorted(tasks, key=lambda task: task["task_id"])
    random.Random(round_id).shuffle(ordered)
    shards = []
    for index in range(0, len(ordered), shard_size):
        ids = [task["task_id"] for task in ordered[index:index + shard_size]]
        shards.append({"shard_id": f"s{len(shards):04d}", "task_count": len(ids), "task_ids": ids})
    seconds = 100 * len(tasks)
    return {
        **manifest,
        "round_id": round_id,
        "logical_tasks": ordered,
        "shards": shards,
        "matrix": [shard["shard_id"] for shard in shards],
        "resource_budget": {
            "logical_tasks": len(tasks), "pending_tasks": len(tasks), "reused_tasks": 0,
            "expected_shards": len(shards), "shard_size": shard_size, "max_parallel": 1,
            "solver_budget_seconds": seconds, "solver_budget_runner_hours": round(seconds / 3600, 4),
            "ideal_parallel_wall_clock_hours": round(seconds / 3600, 4),
            "wave_count": len(shards),
            "wave_wall_clock_hours_upper_bound": round(len(shards) * shard_size * 100 / 3600, 4),
        },
    }


def main(baseline, output):
    require(file_sha256(baseline) == BASELINE_HASH, "Hosted calibration CSV digest mismatch")
    with baseline.open(encoding="utf-8", newline="") as handle:
        rows = {row["input_file"]: row for row in csv.DictReader(handle)}
    require(Counter(row["family"] for row in rows.values()) == {"concave": 25, "max_polygon": 25},
            "Unexpected calibration cohort")
    repo = Path.cwd()
    source = json.loads(Path("configs/tuning/rounds/R03_start_ratio.json").read_text(encoding="utf-8"))
    source["configs"] = [config for config in source["configs"] if config["id"] in CONFIGS]
    with TemporaryDirectory() as directory:
        config = Path(directory) / "round.json"
        config.write_text(json.dumps(source), encoding="utf-8")
        manifest = build_plan(
            round_config_path=config, dataset_root=DEFAULT_DATASET_ROOT,
            baseline_path=DEFAULT_BASELINE_PATH, repo_root=repo, time_budget_s=100,
            cpu_budget=4, shard_size=50, max_parallel=1, runner_profile=PROFILE,
        )
    require(manifest["commit_sha"] == COMMIT, "Unexpected benchmark commit")
    require(not manifest["reused_results"], "Hosted records may not be reused on Azure")
    tasks = [task for task in manifest["logical_tasks"] if task["input_file"] in rows]
    require(len(tasks) == 100 and len({task["task_id"] for task in tasks}) == 100,
            "Expected exactly 100 distinct calibration tasks")
    require(Counter(task["config_id"] for task in tasks) == {"G25": 50, "S70": 50},
            "Expected 50 tasks per configuration")
    dataset = repo / DEFAULT_DATASET_ROOT
    for task in tasks:
        row = rows[task["input_file"]]
        prefix = task["config_id"].lower()
        checks = {
            "task_id": task["task_id"], "effective_config_hash": task["effective_config_hash"],
            "input_sha256": file_sha256(dataset / task["input_file"]),
            "dataset_hash": manifest["dataset_hash"], "solver_fingerprint": manifest["solver_fingerprint"],
        }
        for key, expected in checks.items():
            csv_key = f"{prefix}_{key}" if key in ("task_id", "effective_config_hash") else key
            require(row[csv_key] == expected, f"{key} mismatch for {task['input_file']}")
    smoke_inputs = {
        next(path for path, row in rows.items() if row["family"] == family and row["selection"] == "easy")
        for family in ("concave", "max_polygon")
    }
    smoke = [task for task in tasks if task["input_file"] in smoke_inputs]
    require(len(smoke) == 4, "Expected two configurations per smoke input")
    output.mkdir(parents=True, exist_ok=True)
    for name, subset, size in (("smoke", smoke, 4), ("calibration", tasks, 10)):
        plan = restrict(manifest, subset, f"azure_pilot_{name}", size)
        plan["dataset_root"] = DEFAULT_DATASET_ROOT.as_posix()
        destination = output / f"{name}_manifest.json"
        payload = (json.dumps(plan, sort_keys=True, indent=2) + "\n").encode()
        destination.write_bytes(payload)
        print(f"{name}: {len(subset)} tasks, {len(plan['matrix'])} shards, sha256={hashlib.sha256(payload).hexdigest()}")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
