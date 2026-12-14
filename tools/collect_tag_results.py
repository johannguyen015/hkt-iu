"""Collect the label-run results stored in git tags into JSON files, one folder per stage and config.

    git fetch --tags                                  # once, so the local repo holds every ld/* and lq/* tag
    uv run python tools/collect_tag_results.py [--repo <git dir with the tags>] [--out <folder>]
        [--config-ref origin/exp/engine-compare]      # read configs, stages and file lists from that git ref

Reads tags with `git for-each-ref` only (no GitHub API call). Tag syntax: docs/ket-qua-theo-tag.md.
Writes <out>/<stage>/<config>/<file>.json (one per ld tag) and <out>/<stage>/README.md.
The stage is not stored in a tag: it is inferred from configs/labels/stages.json and the config id
(first stage that lists the config and whose file list holds the file). Nothing is ever deleted.
"""

import argparse
import json
import re
import statistics
import subprocess
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# eval60 was taken out of stages.json when the label run began (commit e036387ba0); its tags remain.
REMOVED_STAGE = {"after": 2, "name": "stage02b_eval60_removed", "files": "configs/eval60.txt",
                 "only": ["c24", "c18", "c17", "c11", "c33", "c31", "c14"]}
UNKNOWN_STAGE = "stage_unknown"
# c41-c44 were added to eval20 in commit 2da794e6be and dropped in 99318ea79d; their tags remain.
DROPPED_CONFIGS = {1: ["c41", "c42", "c43", "c44"]}
SPARROW_STRATEGIES = ("strip", "par_strip", "chain", "tile", "rows")


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def readTags(repo, prefix):
    """[(tag name, message)] of refs/tags/<prefix>/*, sorted by name."""
    out = git(repo, "for-each-ref", f"refs/tags/{prefix}", "--format=%(refname:strip=2)%09%(contents:subject)")
    return [tuple(line.split("\t", 1)) for line in out.splitlines() if "\t" in line]


def readText(ref, rel):
    """A config file from a git ref of this repo, or from the working tree when ref is None."""
    if ref:
        return git(ROOT, "show", f"{ref}:{rel}")
    return (ROOT / rel).read_text(encoding="utf-8")


def loadStages(ref):
    data = json.loads(readText(ref, "configs/labels/stages.json"))
    stages = []
    for k, s in enumerate(data["stages"], 1):
        # a best_of_groups stage runs the winner of each group, with the suffix (s01 -> s01L)
        only = s.get("only") or [c + s.get("suffix", "") for group in s.get("best_of_groups", []) for c in group]
        stages.append({"name": f"stage{k:02d}_{Path(s['files']).stem}", "files": s["files"],
                       "only": only + DROPPED_CONFIGS.get(k, [])})
    stages.insert(REMOVED_STAGE["after"], dict(REMOVED_STAGE))
    for s in stages:
        s["stems"] = [Path(n).stem for n in readText(ref, s["files"]).split()]
        s["stem_set"] = set(s["stems"])
    return stages, data["time_limit"]


def engineOf(strategy, options):
    inner = options.get("inner", "chain") if strategy == "split" else strategy
    if inner in ("strip", "par_strip"):
        return "sparrow (khởi đầu greedy_b)"
    if inner in SPARROW_STRATEGIES:
        return "sparrow"
    for source in (options, options.get("b_options", {})):
        if source.get("engine") or source.get("i_engine"):
            return source.get("engine") or source.get("i_engine")
    return "nfp"


def findStage(stages, config, stem):
    for s in stages:
        if config in s["only"] and stem in s["stem_set"]:
            return s["name"]
    return UNKNOWN_STAGE


class Versions:
    """ENGINE_VERSION and STRATEGY_VERSION at a git commit, read from the source of that commit."""

    def __init__(self, repo):
        self.repo = repo
        self.cache = {}

    def get(self, commit, path, name):
        commit = (commit or "").split("+")[0].split("-")[0]
        key = (commit, path)
        if key not in self.cache:
            done = subprocess.run(["git", "-C", str(self.repo), "show", f"{commit}:{path}"], capture_output=True,
                                  text=True, encoding="utf-8")
            self.cache[key] = done.stdout if commit and done.returncode == 0 else ""
        found = re.search(rf'^{name} = "(\d+)"', self.cache[key], re.M)
        return found.group(1) if found else None


def collect(repo, out, ref=None):
    configs = {c["id"]: c for c in json.loads(readText(ref, "configs/labels/configs.json"))["configs"]}
    stages, queue_limit = loadStages(ref)
    versions = Versions(ROOT)
    claims = {}
    for name, message in readTags(repo, "lq"):
        _, config, stem, attempt = name.split("/")
        claims.setdefault((config, stem), []).append({"attempt": int(attempt[1:]), "message": message})
    records = defaultdict(list)  # (stage, config) -> records
    seen = defaultdict(int)  # (stage, config, stem) -> records written
    total = 0
    for name, message in readTags(repo, "ld"):
        _, config, stem, rest = name.split("/")
        n, n_max, valid, secs, machine = rest.split("-", 4)
        info = json.loads(message) if message.startswith("{") else {}
        stage = findStage(stages, config, stem)
        strategy = configs.get(config, {}).get("strategy")
        record = {
            "tag_name": name,
            "stage": stage,
            "config": config,
            "file": stem,
            "n": int(n),
            "n_max": int(n_max),
            "valid": valid == "1",
            "time_s": int(secs),
            "machine": machine,
            "strategy": strategy,
            "engine_version": versions.get(info.get("git_commit"), "nesting_core/engine/__init__.py", "ENGINE_VERSION"),
            "strategy_version": versions.get(info.get("git_commit"), f"nesting_core/strategies/{strategy}.py",
                                             "STRATEGY_VERSION"),
            "claims": sorted(claims.get((config, stem), []), key=lambda c: c["attempt"]),
            **{k: v for k, v in info.items() if k not in ("n", "n_max", "valid", "time_s")},
        }
        copy = seen[(stage, config, stem)]
        seen[(stage, config, stem)] += 1
        folder = out / stage / config
        folder.mkdir(parents=True, exist_ok=True)
        file_name = f"{stem}.json" if copy == 0 else f"{stem}__{copy + 1}.json"
        (folder / file_name).write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        record.pop("poses_gz", None)  # the summary does not need the layouts in memory
        records[(stage, config)].append(record)
        total += 1
    done_units = {(c, r["file"]) for (_, c), rows in records.items() for r in rows}
    orphans = defaultdict(list)
    for (config, stem) in claims:
        if (config, stem) not in done_units:
            orphans[findStage(stages, config, stem)].append(f"{config}/{stem}")
    for s in [*stages, {"name": UNKNOWN_STAGE, "files": None, "only": [], "stems": []}]:
        writeReadme(out, s, records, configs, queue_limit, orphans.get(s["name"], []))
    print(f"ld tags: {total}; lq units: {len(claims)}; claimed without result: {sum(map(len, orphans.values()))}")


def span(values):
    return ", ".join(sorted({str(v) for v in values if v is not None})) or "?"


def writeReadme(out, stage, records, configs, queue_limit, orphans):
    name = stage["name"]
    ids = [c for (s, c) in records if s == name]
    if not ids and not orphans:
        return
    ids = [c for c in stage["only"] if c in ids] + sorted(c for c in ids if c not in stage["only"])
    lines = [f"# {name}", ""]
    if stage["files"]:
        lines.append(f"- Tập file: `{stage['files']}` ({len(stage['stems'])} file).")
    else:
        lines.append("- Kết quả không khớp stage nào trong `stages.json`.")
    lines += [
        "- Cách suy stage: tag không ghi stage. Lấy stage đầu tiên trong `configs/labels/stages.json` có config id đó "
        "trong `only` và có file đó trong tập file (một đơn vị đã xong không bao giờ chạy lại).",
    ]
    if name == REMOVED_STAGE["name"]:
        lines.append("- Stage này không còn trong `stages.json` (bỏ ở commit `e036387ba0`); định nghĩa lấy từ lịch sử git.")
    lines += ["", "## Thuật toán và tham số", "",
              "| Config | Chiến lược | Tham số | Tối ưu GA/SA | Engine | Mã engine | Mã chiến lược | Giới hạn (s) |",
              "|---|---|---|---|---|---|---|---:|"]
    for c in ids:
        cfg = configs.get(c, {})
        opts = cfg.get("options", {})
        strategy = cfg.get("strategy", "?")
        optimizer = opts.get("optimizer", "none")
        engine = engineOf(strategy, opts)
        rows = records[(name, c)]
        lines.append(
            f"| {c} | {strategy} | `{json.dumps(opts, sort_keys=True)}` | {'không' if optimizer == 'none' else optimizer} "
            f"| {engine} | {span(r['engine_version'] for r in rows)} | {span(r['strategy_version'] for r in rows)} "
            f"| {cfg.get('run_s', queue_limit)} |"
        )
    lines += ["", "## Kết quả", "",
              "Tỉ lệ = tổng n (chỉ tính kết quả hợp lệ) / tổng n_max, mỗi file lấy 1 kết quả (tag đầu theo tên, "
              "giống `label_queue.py`). Các config có số file khác nhau thì không so trực tiếp được.", "",
              "| Config | Số tag ld | Số file | Không hợp lệ | Tổng n | Tổng n_max | n / n_max "
              "| Thời gian TB (s) | Lớn nhất (s) |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for c in ids:
        rows = records[(name, c)]
        units = {}
        for r in rows:
            units.setdefault(r["file"], r)
        n = sum(r["n"] for r in units.values() if r["valid"])
        n_max = sum(r["n_max"] for r in units.values())
        times = [r["time_s"] for r in units.values()]
        lines.append(
            f"| {c} | {len(rows)} | {len(units)} | {sum(not r['valid'] for r in units.values())} | {n} | {n_max} "
            f"| {n / n_max if n_max else 0:.4f} | {statistics.mean(times):.0f} | {max(times)} |"
        )
    if orphans:
        lines += ["", f"## Claim không có kết quả ({len(orphans)})", "", ", ".join(f"`{o}`" for o in sorted(orphans))]
    (out / name).mkdir(parents=True, exist_ok=True)
    (out / name / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=ROOT, help="git dir that holds the tags")
    parser.add_argument("--out", type=Path, default=ROOT.parent / "results_all")
    parser.add_argument("--config-ref", default=None, help="git ref to read configs/ from")
    args = parser.parse_args(argv)
    collect(args.repo, args.out, args.config_ref)


if __name__ == "__main__":
    main()
