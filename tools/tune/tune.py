"""Optuna parameter search (brief 07, section 4).

    uv run --group tools python -m tools.tune.tune data/raw --files configs/eval50.txt --limit 10 \
        --trials 30 --time 40 --target hybrid

Each trial runs the target strategy on the files with sampled options and scores the mean n
(minus a small time penalty). Results go to an SQLite study (re-runnable) and the best options
are printed as JSON, ready for configs/final_config.json.
"""

import argparse
import json
import statistics
import time
from pathlib import Path

from nesting_core.checker import check
from nesting_core.constants import section
from nesting_core.output import _formatNumbers
from nesting_core.preprocess import loadProblem
from nesting_core.strategies import getStrategy

TIME_PENALTY = section("ml")["time_penalty"]  # n per second, only breaks ties


def listFiles(path, limit, shard="0/1", files_list=None):
    """Input files: the names of files_list (inside path), else every set_*.json of path; first `limit`, one shard."""
    if files_list:
        names = [n.strip() for n in Path(files_list).read_text(encoding="utf-8").split() if n.strip()]
        files = [path / n for n in names]
    else:
        files = [path] if path.is_file() else sorted(path.glob("set_*.json"))
    files = files[:limit] if limit else files
    shard_i, shard_n = (int(v) for v in shard.split("/"))
    return files[shard_i::shard_n]


def sampleOptions(trial, target):
    if target == "greedy_b":
        return {
            "scorer": trial.suggest_categorical("scorer", ["bottom_left", "hug"]),
            "restarts": trial.suggest_categorical("restarts", [True, False]),
            "gap_fill": trial.suggest_categorical("gap_fill", [True, False]),
        }
    opts = {
        "optimizer": trial.suggest_categorical("optimizer", ["sa", "ga"]),
        "rot180": trial.suggest_categorical("rot180", [True, False]),
        "stagger": trial.suggest_categorical("stagger", [True, False]),
        "turn90": True,
        "opt_frac": trial.suggest_float("opt_frac", 0.3, 0.9),
    }
    if target == "hybrid":
        opts["backoff"] = trial.suggest_float("backoff", 0.5, 2.0)
    return opts


def evaluate(files, target, options, seconds):
    ns, times = [], []
    for path in files:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        problem = loadProblem(raw)
        t0 = time.perf_counter()
        layout = getStrategy(target).solve(problem, t0 + seconds, **options)
        times.append(time.perf_counter() - t0)
        report = check(raw, {"placements": _formatNumbers(layout.toPlacements())})
        ns.append(report["n"] if report["valid"] else 0)
    return statistics.mean(ns), statistics.mean(times)


def main(argv=None):
    import optuna

    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("--files", default=None)
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--trials", type=int, default=30)
    parser.add_argument("--time", type=float, default=40.0)
    parser.add_argument("--target", default="hybrid", choices=["greedy_b", "hybrid", "tiling_a"])
    parser.add_argument("--storage", default="sqlite:///optuna.db")
    args = parser.parse_args(argv)
    files = listFiles(args.path, args.limit, "0/1", args.files)

    def objective(trial):
        options = sampleOptions(trial, args.target)
        n_mean, t_mean = evaluate(files, args.target, options, args.time)
        trial.set_user_attr("n_mean", n_mean)
        trial.set_user_attr("t_mean", t_mean)
        return n_mean - TIME_PENALTY * t_mean

    study = optuna.create_study(
        study_name=f"tune_{args.target}",
        storage=args.storage,
        load_if_exists=True,
        direction="maximize",
        sampler=optuna.samplers.TPESampler(seed=0),
    )
    study.optimize(objective, n_trials=args.trials)
    best = study.best_trial
    print("best value", best.value, "n_mean", best.user_attrs.get("n_mean"))
    print(json.dumps({"strategy": args.target, "options": sampleOptions(optuna.trial.FixedTrial(best.params), args.target)}))


if __name__ == "__main__":
    main()
