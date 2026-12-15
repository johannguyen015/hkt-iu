"""Rebuild the label layouts from the result tags (no API call, no machine needed).

    uv run python tools/jobqueue/label_poses.py [--out data/labels/poses] [--configs c24 c33]

Fetches the ld/* tags with git into results/.tag_cache, reads the poses_gz field of each tag message and writes
<out>/<config>/<file stem>_n<n>.json = {"file", "config", "n", "n_max", "poses": [[type, set, angle, [x, y]], ...]}.
Results made before the poses went into the tags have no poses_gz and are listed as missing.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import label_queue as q  # noqa: E402


def resultMessages():
    """{ld tag name: full message} of every result tag."""
    cache = q.ROOT / "results" / ".tag_cache"
    if not cache.exists():
        subprocess.run(["git", "init", "--bare", "-q", str(cache)], check=True)
    url = f"https://github.com/{q.repo()}.git"
    subprocess.run(
        ["git", "-C", str(cache), "fetch", "-q", "--prune", "--no-tags", url, "+refs/tags/ld/*:refs/tags/ld/*"],
        check=True,
        timeout=1800,
    )
    out = subprocess.run(
        ["git", "-C", str(cache), "for-each-ref", "refs/tags/ld", "--format=%(refname:strip=2)%00%(contents)%00"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    ).stdout
    parts = out.split("\0")
    return {parts[i].strip(): parts[i + 1] for i in range(0, len(parts) - 1, 2)}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="data/labels/poses")
    parser.add_argument("--configs", nargs="*", default=None)
    args = parser.parse_args(argv)
    written, missing = 0, 0
    for name, message in sorted(resultMessages().items()):
        _, cfg, stem, rest = name.split("/", 3)
        if args.configs and cfg not in args.configs:
            continue
        try:
            info = json.loads(message)
        except ValueError:
            continue
        if not info.get("valid"):
            continue
        if "poses_gz" not in info:
            missing += 1
            continue
        n, n_max = (int(v) for v in rest.split("-")[:2])
        out = Path(args.out) / cfg / f"{stem}_n{n}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        row = {"file": f"{stem}.json", "config": cfg, "n": n, "n_max": n_max, "poses": q.unpackPoses(info["poses_gz"])}
        out.write_text(json.dumps(row), encoding="utf-8")
        written += 1
    print(f"written {written} layouts to {args.out}; {missing} valid results have no poses (made before the change)")


if __name__ == "__main__":
    main()
