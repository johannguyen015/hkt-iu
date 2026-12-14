"""Get every runner's results (the `results` branch) and build the totals table in one call.

    uv run python scripts/collect_results.py            # -> results_repo/ + results/combos_summary.csv

Same as: sync_results.py clone results_repo, then summarize_combos.py --dir results_repo --expect 370.
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "infra"))

import summarize_combos  # noqa: E402
import sync_results  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", type=Path, default=ROOT / "results_repo")
    parser.add_argument("--expect", type=int, default=370, help="files every code should have")
    args = parser.parse_args(argv)
    sync_results.clone(args.dir)
    summarize_combos.main(["--dir", str(args.dir), "--expect", str(args.expect)])


if __name__ == "__main__":
    main()
