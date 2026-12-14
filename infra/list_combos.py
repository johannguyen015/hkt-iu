"""List the combination table (docs/ma-to-hop.md) and split the distinct runs into job files.

    uv run python infra/list_combos.py                                  # rewrite docs/ma-to-hop.md
    uv run python infra/list_combos.py --jobs jobs/kaggle --groups 30 --engines N
    uv run python infra/list_combos.py --jobs jobs/gh --groups 20 --skip-file jobs/kaggle/all.txt

Job files hold one code per line (for `infra/run_combos.py --codes`). Codes are spread so every group
gets about the same estimated CPU time (longest first, always into the lightest group).
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from nesting_core.combo import (  # noqa: E402
    ENGINES,
    FLAGS,
    NO_SECOND,
    OPTIMIZERS,
    STRATEGY_LETTERS,
    allCodes,
    configFromSwitches,
    mainCodes,
    switchesFromCode,
    uniqueCodes,
)

DOC = ROOT / "docs" / "ma-to-hop.md"
STRATEGY_NAMES = {"b": "B", "a": "A", "x": "Xoay 180°", "l": "Lệch hàng", "y": "Lai A+B", "s": "Song song"}
OPT_NAMES = {"X": "Không", "G": "GA", "S": "SA", "Q": "GA→SA"}
# rough seconds per file at a 100 s limit, used only to balance job files
QUICK_S = {"greedy_b": 25.0, "tiling_a": 10.0, "hybrid": 20.0}


def estimateSeconds(code, time_limit=100.0):
    name, options, _ = configFromSwitches(switchesFromCode(code))
    members = options["members"] if name == "best_of" else [[name, options]]
    cost = 0.0
    for member, opts in members:
        optimized = opts.get("optimizer", "none") != "none"
        cost = max(cost, time_limit if optimized or member == "portfolio" else QUICK_S[member])
    return cost


def strategyText(code):
    return " + ".join(STRATEGY_NAMES[c] for c in code[6:8] if c != NO_SECOND)


def writeDoc(codes, same):
    lines = [
        "# Mã tổ hợp (bảng tổ hợp brute force)",
        "",
        "Mỗi tổ hợp trong bảng tổ hợp (engine × tối ưu × chiến lược, không AI, không lấp khe cuối) có một mã",
        "**9 chữ cái tiếng Anh, phân biệt hoa / thường**. Mã đổi được qua lại với nhóm `[switches]` của",
        "`constants.toml` (`nesting_core/combo.py`). File này sinh bằng `uv run python infra/list_combos.py`.",
        "",
        "## Quy tắc mã",
        "",
        "| Vị trí | Ý | Chữ cái |",
        "|---|---|---|",
        "| 1 | Engine gốc | " + ", ".join(f"`{k}` = {v.upper()}" for k, v in ENGINES.items()) + " |",
    ]
    names = {
        "hug": "💡 Hàm chấm ôm sát",
        "bitmap": "💡 Lọc nhanh bitmap",
        "pairs": "💡 Tiền ghép cặp",
        "multires": "💡 Đa phân giải",
    }
    for k, (name, upper) in enumerate(FLAGS, start=2):
        lines.append(f"| {k} | {names[name]} | `{upper}` bật, `{upper.lower()}` tắt |")
    lines += [
        "| 6 | Tối ưu | " + ", ".join(f"`{k}` = {OPT_NAMES[k]}" for k in OPTIMIZERS) + " |",
        "| 7–8 | Chiến lược (1 hoặc 2 mục, theo thứ tự "
        + " ".join(c for c, _ in STRATEGY_LETTERS)
        + f"; 1 mục thì chữ thứ 2 là `{NO_SECOND}`) | "
        + ", ".join(f"`{c}` = {STRATEGY_NAMES[c]}" for c, _ in STRATEGY_LETTERS)
        + " |",
        "| 9 | Thời gian | `T` chuẩn (`run.time_limit_s`), `L` chạy lâu (`run.long_time_limit_s`) |",
        "",
        "Chữ hoa `A` / `Y` / `S` ở vị trí 7–8 (thứ tự b A Y S) = A / lai / song song **luôn bật xoay 180° và lệch hàng**;",
        "không trộn với a x l y s. Dùng cho bảng chính 154 mã (cuối file).",
        "",
        "Ví dụ: `NHmPrSbxT` = NFP, ôm sát bật, bitmap tắt, ghép cặp bật, đa phân giải tắt, SA, B + xoay 180°, thời gian chuẩn.",
        "",
        "Chạy: `uv run python -m nesting_core.solve in.json -o out.json --code NHmPrSbxT`,",
        "`uv run python -m nesting_core.bench data/raw/train --code NHmPrSbxT --workers 4`.",
        "",
        "## Cách dựng lời giải từ mã",
        "",
        "- Xoay 180° và lệch hàng là tuỳ chọn của các chiến lược lát gạch (A, lai, song song). Bật riêng (không có",
        "  A / lai / song song) thì ngầm là **A** với ý đó. Vì vậy `xo` ≡ `ax`, `lo` ≡ `al`.",
        "- Hai chiến lược chạy được (B, A, lai, song song) cùng bật → `best_of`: chạy cả hai cùng lúc, lấy n lớn hơn.",
        "- Ôm sát: B / lai dùng scorer `hug`, A dựng cluster với ôm sát. Tiền ghép cặp: B ghép khi đặt, A / lai dựng",
        "  cluster từ cặp. B có tối ưu (GA / SA) tìm thứ tự + góc **không** dùng ghép cặp, nên với B đơn có tối ưu thì",
        "  ghép cặp bật ≡ tắt.",
        "- Bitmap, đa phân giải, engine gốc áp cho mọi `Layout` của tổ hợp.",
        "",
        f"## Thống kê: {len(codes)} mã, {len(codes) - len(same)} lần chạy khác nhau, {len(same)} mã trùng",
        "",
        "Mã trùng cho kết quả giống hệt mã ở cột *Trùng với*; không cần chạy lại (`--jobs` tự bỏ).",
        "",
        "## Toàn bộ mã",
        "",
        "| STT | Mã | Engine | Ôm sát | Bitmap | Ghép cặp | Đa phân giải | Tối ưu | Chiến lược | Trùng với |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for k, code in enumerate(codes, start=1):
        flags = ["✓" if ch.isupper() else "–" for ch in code[1:5]]
        row = [str(k), f"`{code}`", ENGINES[code[0]].upper(), *flags, OPT_NAMES[code[5]], strategyText(code)]
        row.append(f"`{same[code]}`" if code in same else "")
        lines.append("| " + " | ".join(row) + " |")
    main = mainCodes()
    lines += [
        "",
        f"## Bảng chính: {len(main)} mã (chạy trên `configs/eval370.txt`)",
        "",
        "NFP; bitmap, đa phân giải tắt; ôm sát × ghép cặp × 4 tối ưu × 10 tập chiến lược (B, A, lai, song song;",
        "4 đơn + 6 cặp). 160 tổ hợp, bỏ 6 trùng do logic (B đơn có tối ưu không dùng ghép cặp). Danh sách:",
        "`configs/combos154.txt`.",
        "",
        "| STT | Mã | Ôm sát | Ghép cặp | Tối ưu | Chiến lược |",
        "|---|---|---|---|---|---|",
    ]
    names = {"b": "B", "A": "A", "Y": "Lai A+B", "S": "Song song"}
    for k, code in enumerate(main, start=1):
        strat = " + ".join(names[c] for c in code[6:8] if c != NO_SECOND)
        hug = "✓" if code[1] == "H" else "–"
        pairs = "✓" if code[3] == "P" else "–"
        lines.append(f"| {k} | `{code}` | {hug} | {pairs} | {OPT_NAMES[code[5]]} | {strat} |")
    DOC.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", DOC)


def writeJobs(codes, folder, groups):
    """Greedy balance on core-seconds: heaviest codes first, each into the group with the least load."""
    sys.path.insert(0, str(ROOT / "infra"))
    from run_combos import slotsFor

    def cost(code):  # core-seconds per file
        return estimateSeconds(code) * slotsFor(code)

    folder.mkdir(parents=True, exist_ok=True)
    loads = [[0.0, []] for _ in range(groups)]
    for code in sorted(codes, key=lambda c: -cost(c)):
        target = min(loads, key=lambda g: g[0])
        target[0] += cost(code)
        target[1].append(code)
    for k, (load, items) in enumerate(loads, start=1):
        (folder / f"job_{k:02d}.txt").write_text("\n".join(items) + "\n", encoding="utf-8")
        print(f"job_{k:02d}: {len(items)} codes, ~{load * 1000 / 3600:.0f} core-hours for 1000 files")
    (folder / "all.txt").write_text("\n".join(codes) + "\n", encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--engines", default="NB", help="engine letters to include (N, B or NB)")
    parser.add_argument("--jobs", type=Path, default=None, help="folder for job files (distinct codes only)")
    parser.add_argument("--groups", type=int, default=20)
    parser.add_argument("--skip-file", type=Path, default=None, help="codes already given to another place")
    parser.add_argument("--no-doc", action="store_true")
    args = parser.parse_args(argv)
    every = allCodes()
    same = uniqueCodes(every)
    if not args.no_doc:
        writeDoc(every, same)
    if args.jobs:
        skip = set(args.skip_file.read_text(encoding="utf-8").split()) if args.skip_file else set()
        todo = [c for c in every if c not in same and c[0] in args.engines and c not in skip]
        writeJobs(todo, args.jobs, args.groups)


if __name__ == "__main__":
    main()
