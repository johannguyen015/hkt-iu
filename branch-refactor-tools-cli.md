# Nhánh refactor/tools-cli

Tách từ `main` (48ece24) ngày 15/12/2026, làm trong worktree `wt_tools-cli/`. Chỉ commit local; push sau khi người dùng test và đồng ý.

## Mục tiêu

1. Gom công cụ vào `tools/` (gen, subsets, tune, queue); bỏ công cụ đời ghi CSV.
2. CLI: ngắt đúng `--time`, chặn lỗi trước khi chạy, output đúng đề, in n/n_max và thời gian.
3. Lệnh `subset`.

## Đã làm / đã kiểm

- Phase 1 (15/12): khảo sát phụ thuộc, lập danh sách dưới đây.
- Phase 2 (15/12): làm theo danh sách đã duyệt. Thư mục hàng đợi đặt tên `tools/jobqueue/` (không phải `tools/queue/`, tránh trùng module `queue` của Python, theo người dùng).
  - Chuyển: `tools/gen/`, `tools/subsets/` (kèm `features.py`), `tools/tune/`, `tools/jobqueue/` (label_queue, label_drain, label_poses, label_remote.sh, collect_tag_results, `runner.py` = phần của `bench.py` mà hàng đợi gọi).
  - Xóa: `scripts/`, `infra/`, `bench.py`, `combo.py`, `generate_data.py`, `build_features.py`, workflow `combos.yml`, `generate.yml`, `docs/chay-to-hop.md`, `configs/combos154.txt`, `configs/long_config.json`, `test_race.py`, `test_combo.py`, `data/processed`, `data/best_solutions`, `data/label_results`.
  - `solve`: mặc định `configs/final_config.json` = strip g25, 100 s; bỏ `--code`, `--long`. `constants.toml`: bỏ `[switches]`, `[data]`, `long_time_limit_s`. Bỏ `pyarrow`.
  - Thêm `tests/test_demo_cases.py` (checker trên 12 case).
  - Hai CSV `data/label_results`: đối chiếu chặt, 877/877 dòng eval và 632/632 dòng hard9 đã có trong `results_all`, không bổ sung dòng nào; đã xóa.
  - Kiểm: `uv run pytest` 102 đạt (89 cũ còn lại + 13 mới), `uv run ruff check` sạch.
- Phase 3 (15/12): CLI `run` / `solve`.
  - `nesting_core/supervise.py`: chạy `nesting_core/worker.py` trong tiến trình con (nhóm tiến trình riêng), kill cả cây khi hết giờ (`taskkill /T /F` trên Windows, `killpg` trên Linux); thời gian tính từ lúc lệnh bắt đầu.
  - `worker.py`: greedy B dự phòng trước (1–2 s), rồi chiến lược; mọi bản hợp lệ tốt hơn ghi vào `best.json` (file tạm + đổi tên) kèm kết quả checker của đúng bản đó. `strip` báo từng bản hợp lệ qua `nesting_core/progress.py` (không đổi kết quả xếp, không tăng mã).
  - `validate.py`: kiểm `--opt` theo chữ ký `solve()` của chiến lược (sp_* của strip, i_* của split), `--time`, `SPARROW_BIN`, input. `registry.buildConfig`: báo mâu thuẫn `--opt engine/optimizer`.
  - `solveJson` bắt exception của chiến lược. Hằng số mới trong `[run]`: `min_time_s`, `exit_margin_s`, `soft_margin_s`, `fallback_min_s`, `fallback_max_s`, `fallback_share`.
  - Lưu ý: chiến lược nhận ít thời gian hơn trước khoảng 1–2 s (dự phòng) + 1 s (lề) + thời gian khởi động tiến trình con, nên kết quả ở cùng `--time` có thể khác bản cũ một chút; code chiến lược không đổi.
  - Test `tests/test_cli.py` (29 test, gồm ngắt cứng có tiến trình cháu, crash). Kiểm: pytest 131 đạt, ruff sạch.
- Phase 4 (15/12): lệnh `python -m nesting_core subset <thư mục dữ liệu> --sizes ... --out <thư mục>` bọc `tools/subsets/pick_subsets.py`; ghi `<out>/eval<size>.txt` (định dạng `configs/eval*.txt`, dùng làm `"files"` trong `stages.json`), không ghi đè danh sách đã có (mã 2), thư mục / kích thước sai (mã 3); đọc mọi `*.json` của thư mục (để dùng được cả `data/gen`). Chạy lại trên `data/raw` với seed 0: ra đúng `configs/eval20/100/500.txt` hiện có (0 dòng khác, 429 s). Test `tests/test_subset.py` (4 test).

## Kế hoạch phase 2 (chờ duyệt)

### A. Chuyển (đời sau còn dùng)

| Hiện tại | Đích | Bằng chứng / việc đi kèm |
|---|---|---|
| `infra/label_queue.py` | `tools/queue/` | gọi bởi `.github/workflows/bench.yml`, `infra/label_remote.sh`, `label_drain.py`, `label_poses.py`, `tests/test_label_queue.py`, `scripts/gen_report.py` |
| `infra/label_drain.py`, `label_poses.py`, `label_remote.sh` | `tools/queue/` | vận hành hàng đợi; `label_poses` dựng lại bố cục từ tag |
| `tools/collect_tag_results.py` | `tools/queue/` | gom kết quả từ tag |
| `nesting_core/bench.py`: `hostInfo`, `gitCommit`, `runOne`, `safeRunOne`, `_appendRow` | `tools/queue/runner.py` | `label_queue.py:350`. Giữ biến `BENCH_SAVE_DIR`, `BENCH_FILE` (chain `warm_dir` đọc `BENCH_FILE`), `BENCH_HOST`. `gitCommit` đổi danh sách thư mục kiểm "dirty": `nesting_core`, `tools`, `pyproject.toml` |
| `nesting_core/bench.py`: `listFiles` | `tools/tune/tune.py` | `tools/optuna/tune.py:17` |
| `tools/optuna/tune.py` | `tools/tune/tune.py` | giữ chức năng |
| `tools/gen_instances.py` | `tools/gen/` | `__main__.py` (`gen`), `label_queue.ensureGenerated`; sửa `ROOT` (thêm 1 cấp) |
| `tools/pick_subsets.py`, `nest_subsets.py` | `tools/subsets/` | `nest_subsets` import `pick_subsets` |
| `tools/data/features.py` | `tools/subsets/features.py` | `pick_subsets.py:18`, `tests/test_features.py` |

Lưu ý: `tools/queue` trùng tên module chuẩn `queue`. Không script nào được thêm thư mục `tools/` vào `sys.path` (chỉ thêm gốc repo hoặc đúng thư mục con).

### B. Xóa

| File | Vì sao bỏ được |
|---|---|
| `nesting_core/bench.py` (sau khi chuyển phần A) và lệnh `bench` | ghi CSV đời đầu; `run_combos`, `race`, `summarize_combos` là người dùng còn lại, đều bị xóa |
| `nesting_core/combo.py` | chỉ `solve.py`, `bench.py`, `scripts/race.py`, `infra/{combo_queue,list_combos,run_combos,migrate}` và `test_combo` dùng |
| `scripts/` toàn bộ: `race`, `race_rank`, `race_store`, `notebook_runner`, `collect_results`, `sync_results`, `migrate_results_paths`, `fetch_bench`, `merge_bench`, `hard9_summary`, `gen_report`, `engine_smoke`, `make_demo_cases` | chỉ gọi nhau, gọi combo/bench, hoặc script một lần |
| `infra/run_combos`, `combo_queue`, `list_combos`, `summarize_combos` | bảng tổ hợp CSV |
| `infra/label_collect.py` | gộp CSV của các máy; `collect_tag_results` thay thế; không file nào import |
| `tools/generate_data.py`, `tools/build_features.py`, `.github/workflows/generate.yml` | sinh dữ liệu train |
| `.github/workflows/combos.yml`, `docs/chay-to-hop.md`, `configs/combos154.txt` | đua tổ hợp |
| `tests/test_race.py`, `tests/test_combo.py`, `test_parse_options` trong `test_strategies.py` | test cho code bị xóa |
| `configs/long_config.json`, `solve --long`, `solve --code` (cần duyệt) | `--code` cần combo; long mode 600 s chỉ `generate_data` dùng |

### C. Sửa

- `nesting_core/solve.py`: bỏ combo / switches; cấu hình mặc định đọc `configs/final_config.json` (đề xuất dưới).
- `nesting_core/__main__.py`: bỏ `bench`, đường dẫn `gen`.
- `constants.toml`: bỏ `[switches]`, `[data]`, `run.long_time_limit_s`; sửa ghi chú đường dẫn. Giữ `[ml]` (tune dùng).
- `bench.yml`, `label_remote.sh`: đường dẫn `tools/queue/`.
- `README.md`, `docs/ket-qua-theo-tag.md`, `docs/labels-configs.md`, `docs/ma-to-hop.md` (ghi chú đầu file: tài liệu để đọc kết quả cũ, code sinh ra đã xóa).
- `tests/`: sửa import của `test_label_queue`, `test_features`; thêm test đọc 12 case `tests/demo_cases/`.
- Data: xóa `data/processed`, `data/best_solutions`; xử lý hai CSV trong `data/label_results`.
- `pyproject.toml`: `pyarrow` chỉ `generate_data` dùng (đề xuất bỏ, cần duyệt).

### D. Giữ nguyên

`engine/`, mọi file trong `strategies/`, `optimize/` (lệnh `optimize`), `checker.py`, `check.py`, `preprocess.py`, `pairing.py`, `output.py`, `registry.py`, `app/`, `docs/ma-to-hop.md`, các ghi chú `docs/branch-exp-*`, `handoff-kick-split.md`, `split-notes.md`, mọi `configs/*.txt` còn lại, `configs/labels/`, `configs/top5_strip.json`.

## Cấu hình mặc định đề xuất cho `solve` (cần duyệt)

`strip` với `{"angle_step": 90, "tries": 3, "prebuffer": true, "b_frac": 0.02, "sp_expl_frac": 0.9}` (config g25, engine e003, strategy s009 = mã hiện tại), `time_limit` 100 s.

So trên cùng 600 file tune600, 4 vCPU, chạy 110 s, kết quả có vị trí mảnh trong `results_all` (WA tổng càng nhỏ càng tốt):

| Config | WA tổng (triệu mm²) | n/n_max TB | Số file hơn / kém g25 |
|---|---:|---:|---|
| g25 (strip) | 1600,15 | 0,7673 | – |
| p03 (par_strip) | 1600,92 | 0,7672 | 21 / 45 |
| h06 (strip) | 1605,79 | 0,7662 | 15 / 36 |
| g24 (strip) | 1622,71 | 0,7628 | 10 / 64 |

Chưa có số đo có vị trí mảnh trên máy nhiều hơn 4 vCPU.

## Quyết định của người dùng (15/12 11:19)

1. `solve` mặc định = strip g25, `time_limit` 100 s: đồng ý.
2. Bỏ `solve --code`, `solve --long`, `configs/long_config.json`: đồng ý. `--time` không có trần: người chạy đặt bao lâu cũng được, nhưng thời gian chạy thực bắt buộc ≤ `--time` (dùng để đo hiệu năng ở một mức thời gian cố định).
3. Xóa `infra/label_collect.py`: đồng ý.
4. Bỏ `pyarrow`: đồng ý.

## Phase 5: rà soát (15/12)

- Diff `main..HEAD`: không đổi `engine/`, `optimize/`, `checker.py`, `preprocess.py`, `pairing.py`, `output.py`, `geometry.py` (0 dòng). Trong `strategies/` chỉ đổi docstring `best_of.py` và thêm một dòng báo tiến độ trong `strip.py` (không đổi kết quả).
- Kết quả trước/sau: `greedy_b` (cùng cấu hình mặc định, 6 s) trên `set_000000` và `set_000130`: n và WA trùng từng chữ số (15 / 5236075.337; 3 / 8370380.2163), hợp lệ. Chiến lược `strip` phụ thuộc thời gian (sparrow), nên không so từng số được; cần so theo bộ file có lặp lại nhiều lần (chưa làm).
- Tham chiếu còn sót, đã sửa: link `docs/chay-to-hop.md` trong README. Còn lại chỉ ở file lưu trữ (`docs/ma-to-hop.md` ghi chú lưu trữ, `branch-refactor-tools-cli.md` lịch sử phase 1) và `configs/labels/stages.json` (ghi chú cũ về combo, không phải đường dẫn chạy).
- Vượt giờ trên Windows: `strip` 15,45 s / `par_strip` 16,55 s / `portfolio` bị kill ở 19,73 s với `--time 20`: không vượt giờ.
- Lỗi lệnh sai: xem `tests/test_cli.py` (mã 2, 3, thông báo có gợi ý tên).

## Phát hiện khi rà lại (15/12 12:20) – chưa sửa, chờ quyết định

- **Vượt `--time` khi tính cả lệnh** (đính chính kết luận phase 5, vốn chỉ đọc dòng `time=`): `portfolio --time 20` mất 20,64 s, `--time 8` mất 8,50 s (đo từ ngoài lệnh `uv run ...`). Thời gian trước `T0` (khởi động `uv`, Python, `nesting_core/__init__` nạp checker) không được tính.
- **`--time` ngắn làm kết quả `strip` kém đi:** `set_000000`, 20 s: `main` cũ n=28, nhánh n=23 (mỗi bên đo 1 lần); 10 s: `main` cũ n=0, nhánh n=1 (chỉ bản dự phòng, strip kết thúc sớm ở 2,8 s).

## Quyết định và kiểm thêm (15/12 12:28)

- `--time` ngắn làm `strip` kém: không sửa (chỉ là CLI chạy trên máy).
- Repo mặc định của hàng đợi: máy có khóa của repo nào thì tạo tag trên repo đó. Chưa sửa code (hiện mặc định `tuongvii2327/hkt-iu`, ghi đè bằng `LABEL_REPO`).
- File này: xóa bằng một commit trước khi gộp vào `main`.
- Hàng đợi sau khi chuyển: chạy `label_queue.py work / status / machines` với GitHub giả (file JSON cục bộ, không tạo tag thật), config g25, 2 file: tạo 2 claim và 2 tag kết quả có bố cục, ghi CSV và lời giải, "all stages are done". `collect_tag_results.py` trên `results_all/_tags.git` ra 34 344 JSON, số file từng stage trùng `results_all/`.
- Nguyên nhân chạy quá `--time` (chưa sửa): giờ được tính từ `T0` trong `__main__.py`, nhưng trước đó Python đã khởi động và nạp `nesting_core/__init__` (checker, numpy, shapely), tổng khoảng 0,8 s; lề `exit_margin_s` chỉ 0,5 s.

## Repo của hàng đợi (15/12 12:33)

- Tag tạo trên repo mà bản code được clone về (`origin`); `LABEL_REPO` ghi đè. Sửa `label_queue.py` (`originRepo`, `repo`), `label_drain.py`, `label_poses.py`, `label_remote.sh`, `bench.yml` (nhận biến `LABEL_REPO`; không bật lại Actions).
- Hệ quả: `label_remote.sh` tải lẻ (Kaggle, Colab) phải đặt `LABEL_REPO`; fork muốn góp vào hàng đợi chính phải đặt biến repo `LABEL_REPO`.
- Vượt `--time` và `strip` ở giới hạn ngắn: không sửa.
- pytest 136 đạt, ruff sạch.
