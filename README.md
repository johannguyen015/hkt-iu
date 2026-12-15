# hkt-iu

Solver xếp sơ đồ cắt vải cho IT Hackathon 2026: xếp nhiều bộ mảnh rập (đa giác, hình tròn) nhất lên tấm vải 6000 × 1500 mm, khe cắt 1 mm giữa các mảnh, tối thiểu diện tích vải thừa (WA). Repo gồm checker nội bộ, engine xếp hình, các chiến lược, bộ tối ưu GA / SA, công cụ chạy thí nghiệm trên nhiều máy và app demo.

## Mục lục

- [Cài đặt](#cài-đặt)
- [Chạy nhanh](#chạy-nhanh)
- [Lệnh CLI](#lệnh-cli)
- [Chiến lược và engine](#chiến-lược-và-engine)
- [Cấu hình](#cấu-hình)
- [Công cụ (`tools/`)](#công-cụ-tools)
- [Chạy trên nhiều máy (`tools/jobqueue/`)](#chạy-trên-nhiều-máy-toolsjobqueue)
- [Cấu trúc thư mục](#cấu-trúc-thư-mục)
- [Dữ liệu](#dữ-liệu)
- [Kiểm thử](#kiểm-thử)
- [Tài liệu](#tài-liệu)

## Cài đặt

Cần [uv](https://docs.astral.sh/uv/) và Python 3.12.

```bash
uv sync                          # solver + test
uv sync --group tools            # thêm optuna, pandas (tools/: chọn tập file, dò tham số)
uv sync --group app              # app Streamlit
```

Chiến lược `chain` (và `split` với phần trong mặc định là `chain`) gọi chương trình dòng lệnh [sparrow](https://github.com/JeroenGar/sparrow) (MIT): build sparrow rồi đặt biến môi trường `SPARROW_BIN` trỏ tới file chạy. Cách build có trong [tools/jobqueue/label_remote.sh](tools/jobqueue/label_remote.sh). Các chiến lược khác không cần.

## Chạy nhanh

```bash
# Giải một đề theo cấu hình mặc định (configs/final_config.json: strip, 100 s)
uv run python -m nesting_core solve data/raw/set_000000.json -o output.json

# Chọn chiến lược, engine, tùy chọn
uv run python -m nesting_core run data/raw/set_000000.json -o output.json --strategy strip --opt prebuffer=true --time 100

# Kiểm tra lời giải bằng checker nội bộ
uv run python -m nesting_core.check data/raw/set_000000.json output.json

# App demo
uv run streamlit run app/streamlit_app.py
```

Lời giải xuất ra luôn đi qua checker; lỗi thì lùi về tham lam B, rồi lời giải rỗng.

## Lệnh CLI

`uv run python -m nesting_core <lệnh>`; thêm `--help` để xem mọi tham số.

`run` và `solve` chạy solver trong tiến trình con; hết `--time` thì kill cả cây tiến trình (Windows và Linux), nên thời gian chạy không vượt `--time`. Solver chạy greedy B nhanh trước (lời giải dự phòng), rồi mỗi khi có lời giải hợp lệ tốt hơn thì ghi đè file tạm; đáp án là bản hợp lệ tốt nhất lúc dừng, không có thì lời giải rỗng. Chiến lược crash cũng dùng bản này.

- Kiểm trước khi chạy: tên và kiểu `--opt` (gợi ý tên gần đúng), `--opt engine=` / `optimizer=` mâu thuẫn với `--engine` / `--optimizer`, `--time` dưới 5 s (lỗi) hoặc trên 120 s (cảnh báo), `chain` thiếu `SPARROW_BIN`, `--config` không đọc được, input hỏng (JSON, đỉnh không ngược chiều kim đồng hồ, mảnh không lọt vải; báo đúng mảnh).
- stdout chỉ có JSON đáp án (khi không có `-o`); file `-o` ghi qua file tạm rồi đổi tên. Mọi log ra stderr, gồm: chiến lược, engine, mã phiên bản; `n/n_max` và phần trăm; `valid`; `WA`; thời gian thực so với giới hạn.
- Mã thoát: 0 có đáp án, 2 sai lệnh, 3 sai đầu vào.

| Lệnh | Việc làm |
|---|---|
| `list` | Liệt kê chiến lược và engine mỗi chiến lược hỗ trợ |
| `run` | Giải một đề với `--strategy`, `--engine`, `--opt`, `--optimizer`, `--time` |
| `solve` | Giải một đề theo `configs/final_config.json` hoặc `--config` |
| `gen` | Sinh đề thử trong giới hạn của cuộc thi |
| `subset` | Chọn tập file đại diện theo đặc trưng, ghi danh sách file |
| `optimize` | Chạy riêng GA / SA trên thứ tự và góc xoay |

### `run`

```bash
uv run python -m nesting_core run input.json -o out.json --strategy greedy_b --engine blf --optimizer sa --time 60
```

- `--opt key=value` lặp lại được; giá trị đọc theo JSON nếu được (`true`, `0.4`, `[0,90]`), không thì là chuỗi.
- Chọn engine mà chiến lược không hỗ trợ thì báo lỗi và không chạy.
- `--optimizer none|sa|ga|ga_sa` chỉ có ở `greedy_b`, `tiling_a`, `hybrid`.
- Không có `--time` thì lấy `run.time_limit_s` trong `constants.toml` (100 s).

### `solve`

```bash
uv run python -m nesting_core solve data/raw/set_000000.json -o output.json                       # configs/final_config.json
uv run python -m nesting_core solve data/raw/set_000000.json -o output.json --config my.json --time 60
```

File cấu hình: `{"strategy", "options", "time_limit"}`. `--time` ghi đè `time_limit`.

### `optimize`

```bash
uv run python -m nesting_core optimize input.json --target order --optimizer sa --time 60 -o out.json
uv run python -m nesting_core optimize input.json --target cluster --optimizer ga_sa --engine blf
```

`--target order` tìm thứ tự mảnh và góc, chấm bằng tham lam B trên cả tấm; `--target cluster` chấm bằng cách dựng và lát một cluster (như `tiling_a` / `hybrid`).

### `subset`

```bash
uv run python -m nesting_core subset data/raw --sizes 20 100 500 --out results/subsets
```

Ghi `<out>/eval<size>.txt` (mỗi dòng một tên file, giống `configs/eval*.txt`; các tập lồng nhau) và in khoảng cách KS của từng đặc trưng. Dùng được trực tiếp làm `"files"` trong `configs/labels/stages.json` (đường dẫn tính từ gốc repo; muốn máy hàng đợi đọc được thì chép vào `configs/` và đẩy lên). Không ghi đè danh sách đã có.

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

- `constants.toml`: mọi tham số hằng. Đổi file khác bằng biến `NESTING_CONSTANTS`.
- `NESTING_CPUS=k`: ép solver coi máy có k lõi.
- `configs/final_config.json`: cấu hình mặc định của `solve` (strip, tùy chọn của config nhãn g25).
- `configs/*.txt`: danh sách file (`eval20`, `eval50`, `hard9`, `val200`, ...).
- `configs/labels/`: các cấu hình và stage của đợt chạy lấy nhãn.

## Công cụ (`tools/`)

```bash
# Sinh đề thử (cũng là lệnh gen của CLI)
uv run python tools/gen/gen_instances.py --count 3000 --out data/gen --seed 0

# Chọn tập file đại diện theo đặc trưng
uv run python -m nesting_core subset data/raw --sizes 20 100 500 --out results/subsets
uv run --group tools python tools/subsets/nest_subsets.py data/raw --small configs/eval20.txt --big configs/eval100.txt --sizes 40 60 80

# Dò tham số bằng Optuna
uv run --group tools python -m tools.tune.tune data/raw --files configs/eval50.txt --limit 10 --trials 30 --time 40 --target hybrid

# Gom kết quả đợt chạy lấy nhãn từ git tag ra JSON
git fetch --tags
uv run python tools/jobqueue/collect_tag_results.py --repo . --out ../results_all
```

## Chạy trên nhiều máy (`tools/jobqueue/`)

Hàng đợi nhãn dùng git tag làm khóa, nên không đơn vị (cấu hình, file) nào bị chạy hai lần:

```bash
uv run python tools/jobqueue/label_queue.py work --machine <tên máy duy nhất> --data data/raw --out results/labels
uv run python tools/jobqueue/label_queue.py status
```

Máy Linux / Colab / Kaggle: `LABEL_TOKEN=... bash tools/jobqueue/label_remote.sh <tên máy> <thư mục ra>`. Script mặc định đọc cấu hình từ nhánh `main` (đổi bằng `LABEL_BRANCH`). Token cần quyền ghi contents trên repo; không ghi token vào file. `label_drain.py` dừng máy sau khi xong việc đang chạy; `label_poses.py` dựng lại bố cục từ tag.

GitHub Actions (`.github/workflows/`):

| File | Tên workflow | Việc làm |
|---|---|---|
| `bench.yml` | Benchmark | Đợt chạy lấy nhãn: mỗi job là một máy của hàng đợi |

## Cấu trúc thư mục

```
hkt-iu/
├── nesting_core/          # Lõi solver
│   ├── engine/            # nfp.py, blf.py, bitmap.py, sparrow.py, layout.py, scoring.py, shapes.py
│   ├── strategies/        # Mỗi file một chiến lược
│   ├── optimize/          # ga.py, sa.py, run.py (lệnh optimize)
│   ├── registry.py        # Engine mỗi chiến lược hỗ trợ
│   └── __main__.py        # CLI
├── app/                   # App Streamlit và xuất SVG / DXF
├── tools/                 # gen/ (sinh đề), subsets/ (chọn tập file), tune/ (Optuna), jobqueue/ (hàng đợi tag, gom kết quả)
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
| `data/raw/` | 1000 file train của cuộc thi (`set_000000.json` → `set_000999.json`), lấy từ [miqua2308/ITHackathon](https://github.com/miqua2308/ITHackathon) |
| `data/gen/` | 3000 đề tự sinh (`gen --count 3000 --seed 0`) và `index.csv` ghi họ đề, số mảnh |
| `results/` | Sinh ra khi chạy, không commit |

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
