# Nhánh `reorg/cli`

- Tạo: 14/12/2026 từ `origin/exp/labels-1000` (`24d3abe6f7`). Chỉ ở local, **chưa push**.
- Worktree: `HakathonIU/wt_reorg-cli/`.
- Mục đích: chuẩn bị `main` mới, gọn theo CLI, **giữ nguyên logic** solver. `ENGINE_VERSION` (003) và mọi `STRATEGY_VERSION` không đổi.

## Đã làm (Phase 1)

1. **Gỡ AI (một phần):** xóa chiến lược `nesting_core/strategies/ai_select.py` (chỉ nó gọi `ml.predict`), bỏ khỏi `STRATEGY_MODULES` và khỏi chế độ "Có AI gợi ý" của app Streamlit. Không config nhãn nào dùng `ai_select`.
   - **Chưa xóa** `ml/start_n.py`, `ml/models/start_n.joblib`: `par_strip` mặc định dùng `start_model=True` → xóa sẽ đổi hành vi. Chờ quyết định (`docs/split-notes.md` Q1).
2. **`nesting_core/registry.py`:** mỗi chiến lược khai báo engine hỗ trợ (`nfp`, `blf`, `sparrow`, `auto`); `buildConfig` báo lỗi với tổ hợp không hợp lệ. Engine mặc định = engine cũ của chiến lược, và khi dùng mặc định thì không ghi thêm option → config giống hệt trước.
3. **CLI `python -m nesting_core`:** `list`, `run --strategy --engine --opt k=v --optimizer --time`, và chuyển tiếp nguyên tham số cho `solve`, `bench`, `gen` (generator `scripts/gen_instances.py`).

## Đã kiểm tra (tĩnh, không chạy pytest)

- So AST từng hàm và phần cấp module với nền: 698 mục nền, **693 giống hệt**; khác: `strategies/__init__.py` (bỏ 1 dòng `ai_select`), `app/streamlit_app.py` (bỏ 1 dòng chế độ AI), 3 mục của `ai_select.py` bị xóa. Thêm mới: `__main__.py`, `registry.py`.
- Kiểm tra import tĩnh (`nesting_core`, `app`, `scripts`, `tests`, `ml`): 0 lỗi.
- Khóa `STRATEGY_ENGINES` trùng `STRATEGY_MODULES`; `greedy_b`, `tiling_a`, `hybrid` có tham số `engine` (mặc định `nfp`) và `optimizer`.
- `uv run ruff check` các file đổi: sạch.

## Đợt 2 (14/12, theo quyết định người dùng)

- Gỡ `start_n` (xóa file + tham số `start_model` của `strip`); `par_strip` đổi config mặc định thứ 3 → `STRATEGY_VERSION` 003 → **004**. `strip` giữ 009 (mặc định cũ không dùng model).
- Xóa chữ AI trong app và README.
- So AST: 683 mục giống nền; khác thêm `strip.solve` (bỏ đúng nhánh `if start_model`), khối module của `strip`, `par_strip`.

## Đợt 3 (14/12)

- `tools/`: generator `gen_instances.py`, `generate_data.py`, `build_features.py`, `pick_subsets.py`, `nest_subsets.py`, `optuna/`, `data/features.py`. Xóa phần còn lại của `ml/`.
- `nesting_core/engine/sparrow.py`: hàm sparrow chuyển nguyên văn từ `strip`, `chain`.
- `nesting_core/optimize/run.py` + `python -m nesting_core optimize`: GA/SA chạy riêng.
- So AST (theo hàm, kể cả hàm đã chuyển chỗ): 603 hàm nền → 504 giữ chỗ cũ, 49 chuyển chỗ giống hệt; khác chỉ `strip.solve` (bỏ `start_model`, đợt 2) và `label_queue.ensureGenerated` (đường dẫn generator); còn lại là hàm AI đã xóa. Import tĩnh 0 lỗi, ruff sạch.

## Chờ quyết định

Q1–Q6 đã chốt (`docs/split-notes.md`). Trạng thái hiện tại: xem "Đợt 5" ở cuối file.

## Đợt 4 (14/12): gỡ phụ thuộc AI

- `pyproject.toml`: bỏ `joblib`, `scikit-learn`; nhóm `ml` → `tools` (optuna, pandas, pyarrow); xóa nhóm `rl`. `uv lock` cập nhật `uv.lock` (bỏ scikit-learn, scipy, torch, stable-baselines3, gymnasium…).
- `--group ml` → `--group tools` trong `bench.yml`, `generate.yml`, `scripts/label_remote.sh`, docstring `tune.py`; README, docstring app.
- `constants.toml`: xóa `[ml.rl]` và các khóa model (`angle_bin_deg`, `learned_weight`, `learned_top_k`); giữ `[ml] time_penalty` (`tune.py` đọc).
- Không file code nào import thư viện đã gỡ; ruff sạch.

## Phase 2 (14/12)

- `infra/`: `label_queue`, `label_collect`, `label_drain`, `label_poses`, `label_remote.sh`, `combo_queue`, `run_combos`, `list_combos`, `summarize_combos` (chuyển từ `scripts/`). Chỉ sửa import / đường dẫn (`bench.yml`, `sys.path`, docstring, `docs/ma-to-hop.md`); thêm `infra` vào danh sách `git status` của `bench.py`, `engine_smoke.py` để cờ `+dirty` vẫn tính các file đã chuyển.
- Kiểm tra: import tĩnh 0 lỗi; `--help` của 11 script chạy được; ruff sạch. Không chạy pytest. `bench.yml` chưa chạy thử trên GitHub.
- `docs/ket-qua-theo-tag.md`, `tools/collect_tag_results.py`, README cây thư mục mới.

## Đợt 5 (14/12): kiểm thử, dữ liệu, README

- `uv run pytest` 121/121 đạt, `ruff` sạch.
- Hàng đợi nhãn (`infra/label_queue.py`, `infra/label_remote.sh`, ghi chú `bench.yml`) mặc định nhánh `main`.
- Commit `data/raw/train/` (1000 file của cuộc thi) và `data/gen/` (3000 đề sinh, seed 0 + `index.csv`), bỏ hai mục này khỏi `.gitignore`; `combos.yml`, `generate.yml` chép dataset vào thư mục đã có sẵn.
- Viết lại `README.md`.

Còn chờ: đưa vào `main` và push; xóa hai nhánh remote `exp/engine-compare`, `exp/labels-1000`. Mục "Chưa xóa start_n" và "Không chạy pytest" ở các đợt trước là trạng thái lúc đó, nay đã xong.
