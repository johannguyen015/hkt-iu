"""Kaggle / Colab runner for the combination race (scripts/race.py): one cell, one call, rows pushed to
the runner's own branch race-runs/<runner>.

Notebook cell (Kaggle: Add-ons > Secrets "RESULTS_TOKEN", Internet on; Colab: Secrets "RESULTS_TOKEN"):

    import os, subprocess
    try:
        from kaggle_secrets import UserSecretsClient
        os.environ["RESULTS_TOKEN"] = UserSecretsClient().get_secret("RESULTS_TOKEN")
    except ImportError:
        from google.colab import userdata
        os.environ["RESULTS_TOKEN"] = userdata.get("RESULTS_TOKEN")
    os.environ["RESULTS_REPO"] = "OWNER/REPO"
    subprocess.run(["git", "clone", "--depth", "1", f"https://github.com/{os.environ['RESULTS_REPO']}.git", "repo"])
    subprocess.run(["git", "-C", "repo", "pull"])
    !python repo/scripts/notebook_runner.py --runner kaggle-an --hours 11.5

--runner must be unique per notebook (e.g. kaggle-<name>, colab-<name>-1). Run the same cell again
after a session ends: the runner takes units from the race again (unfinished ones continue).
Only CPU matters: a GPU / TPU runtime does not make the solver faster.
Uses only the standard library until the uv environment exists.
"""

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET = "https://github.com/miqua2308/ITHackathon.git"


def run(cmd, **kw):
    print("+", " ".join(cmd), flush=True)
    return subprocess.run(cmd, check=True, **kw)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--runner", required=True, help="unique name, e.g. kaggle-an or colab-binh-1")
    parser.add_argument("--hours", type=float, default=11.0, help="stop starting new files after this (session limit)")
    parser.add_argument("--slots", type=int, default=os.cpu_count() or 1)
    args = parser.parse_args(argv)
    if shutil.which("uv") is None:
        run([sys.executable, "-m", "pip", "install", "-q", "uv"])
    uv = shutil.which("uv") or "uv"
    run([uv, "sync", "--frozen"], cwd=ROOT)
    train = ROOT / "data" / "raw"
    if not train.exists():
        tmp = ROOT.parent / "dataset_tmp"
        if not tmp.exists():
            run(["git", "clone", "--depth", "1", DATASET, str(tmp)])
        train.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(tmp / "train", train)
    env = dict(os.environ, BENCH_HOST=args.runner)
    deadline = time.time() + args.hours * 3600
    # restart the runner if it stops early (crash); exit code 0 = time over or no work left
    while deadline - time.time() > 600:
        cmd = [uv, "run", "python", "scripts/race.py", "run", "data/raw", "--runner", args.runner]
        cmd += ["--slots", str(args.slots), "--stop-after", str(int(deadline - time.time()))]
        print("+", " ".join(cmd), flush=True)
        if subprocess.run(cmd, cwd=ROOT, env=env).returncode == 0:
            break
        print("runner stopped early, restarting in 30 s", flush=True)
        time.sleep(30)


if __name__ == "__main__":
    main()
