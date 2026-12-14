# back-to-name

Solver xếp sơ đồ cắt vải cho IT Hackathon 2026: xếp nhiều bộ mảnh rập (đa giác, hình tròn) nhất lên tấm vải 6000 × 1500 mm, khe cắt 1 mm giữa các mảnh, tối thiểu diện tích vải thừa (WA). Repo gồm checker nội bộ, engine xếp hình, các chiến lược, bộ tối ưu GA / SA, công cụ chạy thí nghiệm trên nhiều máy và app demo.

## Mục lục

- [Cài đặt](#cài-đặt)
- [Chạy nhanh](#chạy-nhanh)
- [Lệnh CLI](#lệnh-cli)
- [Chiến lược và engine](#chiến-lược-và-engine)
- [Cấu hình](#cấu-hình)
- [Công cụ (tools, scripts)](#công-cụ-tools-scripts)
- [Chạy trên nhiều máy (infra)](#chạy-trên-nhiều-máy-infra)
- [Cấu trúc thư mục](#cấu-trúc-thư-mục)
- [Dữ liệu](#dữ-liệu)
- [Kiểm thử](#kiểm-thử)
- [Tài liệu](#tài-liệu)

## Cài đặt

Cần [uv](https://docs.astral.sh/uv/) và Python 3.12.

```bash
uv sync                          # solver + test
uv sync --group tools            # thêm optuna, pandas, pyarrow (tools/: dữ liệu, dò tham số)
uv sync --group app              # app Streamlit
```

Chiến lược `chain` (và `split` với phần trong mặc định là `chain`) gọi chương trình dòng lệnh [sparrow](https://github.com/JeroenGar/sparrow) (MIT): build sparrow rồi đặt biến môi trường `SPARROW_BIN` trỏ tới file chạy. Cách build có trong [infra/label_remote.sh](infra/label_remote.sh). Các chiến lược khác không cần.

## Chạy nhanh

```bash
# Giải một đề theo cấu hình mặc định (nhóm [switches] trong constants.toml)
uv run python -m nesting_core solve data/raw/train/set_000000.json -o output.json

# Chọn chiến lược, engine, tùy chọn
uv run python -m nesting_core run data/raw/train/set_000000.json -o output.json --strategy strip --opt prebuffer=true --time 100

# Kiểm tra lời giải bằng checker nội bộ
uv run python -m nesting_core.check data/raw/train/set_000000.json output.json

# App demo
uv run streamlit run app/streamlit_app.py
```

Lời giải xuất ra luôn đi qua checker; lỗi thì lùi về tham lam B, rồi lời giải rỗng.

## Lệnh CLI

`uv run python -m nesting_core <lệnh>`; thêm `--help` để xem mọi tham số.

| Lệnh | Việc làm |
|---|---|
| `list` | Liệt kê chiến lược và engine mỗi chiến lược hỗ trợ |
| `run` | Giải một đề với `--strategy`, `--engine`, `--opt`, `--optimizer`, `--time` |
| `solve` | Giải một đề theo `constants.toml` hoặc theo mã tổ hợp `--code` |
| `bench` | Chạy một chiến lược / tổ hợp trên nhiều file, ghi CSV |
| `gen` | Sinh đề thử trong giới hạn của cuộc thi |
| `optimize` | Chạy riêng GA / SA trên thứ tự và góc xoay |

### `run`

```bash
uv run python -m nesting_core run input.json -o out.json --strategy greedy_b --engine blf --optimizer sa --time 60
```

- `--opt key=value` lặp lại được; giá trị đọc theo JSON nếu được (`true`, `0.4`, `[0,90]`), không thì là chuỗi.
- Chọn engine mà chiến lược không hỗ trợ thì báo lỗi và không chạy.
- `--optimizer none|sa|ga|ga_sa` chỉ có ở `greedy_b`, `tiling_a`, `hybrid`.
- Không có `--time` thì lấy `run.time_limit_s` trong `constants.toml` (100 s).

### `solve` và `bench`

```bash
# Một tổ hợp của bảng tổ hợp theo mã 9 chữ cái (docs/ma-to-hop.md)
uv run python -m nesting_core solve data/raw/train/set_000000.json -o output.json --code NHmPrSbxT

# Nhiều file theo mã tổ hợp: ghi results/combos/<mã>_e<engine>_s<chiến lược>.csv, bị ngắt thì chạy tiếp được
uv run python -m nesting_core bench data/raw/train --files configs/eval50.txt --code NHmPrSbxT --workers 4

# Nhiều file theo một chiến lược
uv run python -m nesting_core bench data/raw/train --strategy greedy_b --files configs/eval50.txt --time 100 --workers 4 --opt restarts=true --csv results/bench/greedy_b.csv
```

### `optimize`

```bash
uv run python -m nesting_core optimize input.json --target order --optimizer sa --time 60 -o out.json
uv run python -m nesting_core optimize input.json --target cluster --optimizer ga_sa --engine blf
```

`--target order` tìm thứ tự mảnh và góc, chấm bằng tham lam B trên cả tấm; `--target cluster` chấm bằng cách dựng và lát một cluster (như `tiling_a` / `hybrid`).

### `gen`

```bash
uv run python -m nesting_core gen --count 3000 --out data/gen --seed 0
```

Cùng `--seed` và cùng dữ liệu train thì sinh ra đúng bộ file đã commit trong `data/gen/`.

## Chiến lược và engine

Engine:

| Tên | Mô tả |
|---|---|
| `nfp` | Engine No-Fit Polygon của nhóm (mặc định) |
| `blf` | Engine Bottom-Left Fill của nhóm |
| `sparrow` | Xếp dải bằng sparrow (gói `spyrrow` hoặc CLI) |
| `auto` | Chiến lược ghép: engine theo cấu hình của các thành phần |

Chiến lược (`nesting_core/strategies/`):

| Tên | Engine | Ý tưởng | Tùy chọn chính (`--opt`) | Version |
|---|---|---|---|---|
| `greedy_b` | nfp, blf | Tham lam từng bộ | `scorer=hug`, `pairs`, `restarts`, `gap_fill`, `bitmap`, `multires` | 005 |
| `tiling_a` | nfp, blf | Lát gạch một cluster | `rot180`, `stagger`, `turn90`, `pairs`, `hug` | 003 |
| `hybrid` | nfp, blf | Lát gạch, rồi lấp đuôi và mép trên bằng B | như `tiling_a`, thêm `backoff` | 003 |
| `layered` | nfp | Đặt theo lớp kích thước, mảnh to trước | `d_min`, `d_max`, `scorer`, `dense` | 001 |
| `strip` | sparrow | Xếp mọi mảnh của n bộ thành dải ngắn nhất, tăng n | `angle_step`, `tries`, `start_ratio`, `prebuffer`, `early_stop`, `tile_frac`, `seed` | 009 |
| `par_strip` | sparrow | Chạy song song nhiều cấu hình `strip` và một bản dự phòng, chia theo số luồng | `configs`, `threads` | 004 |
| `chain` | sparrow | Nối tiếp: thêm từng bộ vào lời giải đang chặt (cần `SPARROW_BIN`) | `step_s`, `first_frac`, `angle_step`, `kick_frac` | 003 |
| `tile` | sparrow | Xếp cụm k bộ, lặp dọc tấm, lấp đuôi | `ks`, `block_frac`, `angle_step` | 001 |
| `rows` | sparrow | Sparrow xếp mảnh lớn, engine NFP nhét mảnh nhỏ | `big_frac`, `big_step`, `scorer` | 001 |
| `split` | auto | Cắt tấm thành nhiều phần dọc, giải một phần rồi lặp | `parts`, `inner`, `inner_opts` | 001 |
| `best_of` | auto | Chạy 2 chiến lược trở lên, giữ kết quả nhiều bộ nhất | `members` | 001 |
| `portfolio` | auto | Song song B và một cluster tối ưu dùng chung cho A + hybrid | `b_options`, `cluster_options`, `workers`, `weights` | 004 |

Engine version hiện tại: `003`. Đổi hành vi xếp thì tăng version tương ứng (`ENGINE_VERSION` hoặc `STRATEGY_VERSION`).

## Cấu hình

- `constants.toml`: mọi tham số hằng; nhóm `[switches]` chọn tổ hợp mặc định của `solve`. Đổi file khác bằng biến `NESTING_CONSTANTS`.
- `NESTING_CPUS=k`: ép solver coi máy có k lõi.
- `configs/final_config.json`: cấu hình nộp.
- `configs/*.txt`: danh sách file (`eval20`, `eval50`, `hard9`, `val200`, ...).
- `configs/labels/`: các cấu hình và stage của đợt chạy lấy nhãn.

## Công cụ (tools, scripts)

```bash
# Sinh dữ liệu: chạy nhiều "arm" cho mỗi file
uv run --group tools python tools/generate_data.py data/raw/train --files configs/gen_files.txt --arm-time 30 --out data/processed/gen --workers 4

# Bảng đặc trưng mảnh, chọn tập file đại diện
uv run --group tools python tools/build_features.py
uv run --group tools python tools/pick_subsets.py data/raw/train --sizes 20 100 500

# Dò tham số bằng Optuna
uv run --group tools python -m tools.optuna.tune data/raw/train --files configs/eval50.txt --limit 10 --trials 30 --time 40 --target hybrid

# Gom kết quả đợt chạy lấy nhãn từ git tag ra JSON
git fetch --tags
uv run python tools/collect_tag_results.py --repo . --out ../results_all
```

`scripts/` chứa script phụ: đua tổ hợp (`race.py`, `notebook_runner.py`, xem [docs/chay-to-hop.md](docs/chay-to-hop.md)), tải và gộp kết quả benchmark (`fetch_bench.py`, `merge_bench.py`, `collect_results.py`), báo cáo (`gen_report.py`, `hard9_summary.py`), kiểm engine (`engine_smoke.py`).

## Chạy trên nhiều máy (infra)

Hàng đợi nhãn dùng git tag làm khóa, nên không đơn vị (cấu hình, file) nào bị chạy hai lần:

```bash
uv run python infra/label_queue.py work --machine <tên máy duy nhất> --data data/raw/train --out results/labels
uv run python infra/label_queue.py status
```

Máy Linux / Colab / Kaggle: `LABEL_TOKEN=... bash infra/label_remote.sh <tên máy> <thư mục ra>`. Script mặc định đọc cấu hình từ nhánh `main` (đổi bằng `LABEL_BRANCH`). Token cần quyền ghi contents trên repo; không ghi token vào file.

GitHub Actions (`.github/workflows/`):

| File | Tên workflow | Việc làm |
|---|---|---|
| `bench.yml` | Benchmark | Đợt chạy lấy nhãn: mỗi job là một máy của hàng đợi |
| `combos.yml` | Combination runs | Đua tổ hợp theo lịch |
| `generate.yml` | Generate data | Sinh dữ liệu trên dữ liệu train |

## Cấu trúc thư mục

```
back-to-name/
├── nesting_core/          # Lõi solver
│   ├── engine/            # nfp.py, blf.py, bitmap.py, sparrow.py, layout.py, scoring.py, shapes.py
│   ├── strategies/        # Mỗi file một chiến lược
│   ├── optimize/          # ga.py, sa.py, run.py (lệnh optimize)
│   ├── registry.py        # Engine mỗi chiến lược hỗ trợ
│   └── __main__.py        # CLI
├── app/                   # App Streamlit và xuất SVG / DXF
├── tools/                 # Sinh đề, sinh dữ liệu, chọn tập file, Optuna, gom kết quả từ tag
├── scripts/               # Đua tổ hợp, gộp kết quả, báo cáo
├── infra/                 # Hàng đợi nhãn và bảng tổ hợp
├── configs/               # Cấu hình và danh sách file
├── data/                  # Xem mục Dữ liệu
├── tests/                 # pytest
├── docs/                  # Tài liệu, ghi chú từng nhánh thí nghiệm
├── constants.toml         # Tham số hằng
└── pyproject.toml, uv.lock
```

## Dữ liệu

| Đường dẫn | Nội dung |
|---|---|
| `data/raw/train/` | 1000 file train của cuộc thi (`set_000000.json` → `set_000999.json`), lấy từ [miqua2308/ITHackathon](https://github.com/miqua2308/ITHackathon) |
| `data/gen/` | 3000 đề tự sinh (`gen --count 3000 --seed 0`) và `index.csv` ghi họ đề, số mảnh |
| `data/label_results/` | Bảng kết quả eval và hard9 |
| `data/processed/`, `results/` | Sinh ra khi chạy, không commit |

Không được tối ưu riêng cho 1000 file train: bộ chấm dùng đường viền hoặc khoảng giá trị khác.

## Kiểm thử

```bash
uv run pytest
uv run ruff check
```

## Tài liệu

- [Mã tổ hợp](docs/ma-to-hop.md), [đua tổ hợp](docs/chay-to-hop.md)
- [Các cấu hình lấy nhãn](docs/labels-configs.md), [kết quả theo tag](docs/ket-qua-theo-tag.md)
- `docs/branch-exp-*.md`: ghi chú và kết quả của từng nhánh thí nghiệm
- [Ghi chú tổ chức lại theo CLI](docs/split-notes.md)
- [Quy ước đặt tên](docs/convention/naming.md), [quy ước làm việc](docs/convention/workflow.md)
