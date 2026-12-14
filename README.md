# hakathon-iu

Solver xếp sơ đồ cắt vải cho IT Hackathon 2026: xếp nhiều bộ mảnh rập (đa giác, hình tròn) nhất lên tấm vải 6000 × 1500 mm, khe cắt 1 mm giữa các mảnh, tối thiểu diện tích vải thừa (WA). Repo gồm checker nội bộ, engine xếp hình, chiến lược + tối ưu và app demo.

## Mục lục

- [Cài đặt](#cài-đặt)
- [Chạy nhanh](#chạy-nhanh)
- [Cấu trúc thư mục](#cấu-trúc-thư-mục)
- [Dữ liệu](#dữ-liệu)
- [Kiểm thử](#kiểm-thử)
- [Đóng góp](#đóng-góp)
- [Thành viên](#thành-viên)
- [Giấy phép](#giấy-phép)

## Cài đặt

Cần [uv](https://docs.astral.sh/uv/) và Python 3.12.

```bash
uv sync                          # solver + test
uv sync --group tools            # thêm optuna, pandas, pyarrow (tools/: sinh dữ liệu, dò Optuna)
uv sync --group app              # app Streamlit
```

## Chạy nhanh

```bash
# Giải một đề: JSON vào -> JSON nộp (luôn qua checker; lỗi thì lùi về tham lam B, rồi lời giải rỗng)
# Tổ hợp ý chạy = nhóm [switches] trong constants.toml (mọi tham số hằng cũng nằm trong file này)
uv run python -m nesting_core.solve data/raw/train/set_000000.json -o output.json

# Chạy một tổ hợp của bảng tổ hợp theo mã 9 chữ cái (docs/ma-to-hop.md)
uv run python -m nesting_core.solve data/raw/train/set_000000.json -o output.json --code NHmPrSbxT

# Benchmark một / nhiều tổ hợp (ghi results/combos/<mã>_e<engine>_s<chiến lược>.csv, chạy tiếp được khi bị ngắt)
uv run python -m nesting_core.bench data/raw/train --files configs/eval50.txt --code NHmPrSbxT --workers 4
# Chạy cả bảng tổ hợp trên nhiều máy (hàng đợi chung): xem docs/chay-to-hop.md

# Kiểm tra một lời giải bằng checker nội bộ
uv run python -m nesting_core.check data/raw/train/set_000000.json output.json

# Benchmark một chiến lược trên tập 50 file cố định
uv run python -m nesting_core.bench data/raw/train --strategy greedy_b --files configs/eval50.txt --time 100     --workers 4 --opt restarts=true --csv results/bench/greedy_b.csv

# App
uv run streamlit run app/streamlit_app.py

# CLI chung: chọn chiến lược, engine, tuỳ chọn
uv run python -m nesting_core list
uv run python -m nesting_core run data/raw/train/set_000000.json -o out.json --strategy strip --opt prebuffer=true
uv run python -m nesting_core optimize data/raw/train/set_000000.json --target order --optimizer sa --time 60
uv run python -m nesting_core gen --count 3000 --out data/gen --seed 0
```

Chiến lược (`nesting_core/strategies/`, mỗi file có `STRATEGY_NAME`, `STRATEGY_VERSION`):

| Tên | Ý tưởng | Tuỳ chọn chính |
|---|---|---|
| `greedy_b` | B – tham lam từng bộ bằng engine NFP | `scorer=hug`, `pairs`, `restarts`, `gap_fill` |
| `tiling_a` | A – lát gạch một cluster | `rot180`, `stagger`, `turn90`, `optimizer=sa\|ga` |
| `hybrid` | Lai: lát gạch rồi lấp đuôi và mép trên bằng B | như `tiling_a` + `backoff` |
| `portfolio` | Chạy song song B và một cluster tối ưu dùng chung cho A + lai, lấy n lớn nhất | `b_options`, `cluster_options`, `workers`, `weights` |

Cấu hình nộp: `configs/final_config.json`. Kết quả benchmark: `results/bench_results.csv` (mỗi lần chạy một dòng) và
CSV chi tiết trong `results/bench/` (tên có hậu tố `_e<engine>_s<chiến lược>`).

Benchmark trên GitHub Actions: workflow **Benchmark** (`bench.yml`, chọn chiến lược, tuỳ chọn, tập file) và
**Generate data** (`generate.yml`, dữ liệu train). Lấy kết quả về: `uv run python scripts/fetch_bench.py <run id>`.

## Cấu trúc thư mục

```
hakathon-iu/
├── nesting_core/          # Lõi solver (thư viện Python)
│   ├── engine/            # Đặt mảnh: nfp.py, blf.py, bitmap.py, sparrow.py
│   ├── strategies/        # strip, par_strip, chain, split, tile, rows, layered, greedy_b, tiling_a, hybrid, ...
│   ├── optimize/          # GA, SA; run.py = lệnh `optimize`
│   ├── registry.py        # Engine mỗi chiến lược hỗ trợ
│   └── __main__.py        # CLI: list, run, solve, bench, gen, optimize
├── app/                   # App demo (Streamlit): streamlit_app.py, render.py (SVG, DXF)
├── data/
│   ├── raw/               # Dữ liệu train của BTC (không commit)
│   ├── processed/         # Dữ liệu sinh ra, kết quả chạy (không commit)
│   └── best_solutions/    # Lời giải tốt nhất cho từng bộ
├── configs/               # final_config.json, danh sách file eval50 / val200 / gen_files
├── results/               # Kết quả benchmark (bench_results.csv + CSV chi tiết)
├── infra/                 # Hàng đợi nhãn (tag) và bảng tổ hợp: label_*, combo_queue, run_combos, ...
├── scripts/               # Script tiện ích: benchmark, race, báo cáo, ...
├── tools/                 # Sinh đề, sinh dữ liệu, chọn tập file, Optuna, gom kết quả từ tag; data/features.py
├── tests/                 # Test (pytest)
├── docs/
│   ├── convention/        # Quy ước đặt tên và quy trình làm việc
│   └── ket-qua-theo-tag.md  # Cú pháp tag kết quả, cách gom
├── .github/               # Template issue và PR
├── pyproject.toml         # Khai báo dự án, thư viện, cấu hình ruff và pytest
└── uv.lock                # Phiên bản cố định của thư viện (uv)
```

## Dữ liệu

<!-- TODO -->

## Kiểm thử

```bash
uv run pytest
uv run ruff check
```

## Đóng góp

- [Quy ước đặt tên: nhánh, commit, PR, code, file](docs/convention/naming.md)
- [Quy ước làm việc](docs/convention/workflow.md)

## Thành viên

<!-- TODO -->

## Giấy phép

<!-- TODO -->
