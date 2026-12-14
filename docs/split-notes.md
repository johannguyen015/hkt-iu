# Ghi chú tách kiến trúc (nhánh `reorg/cli`, 14/12/2026)

Các điểm **chưa làm vì sẽ đổi logic**, hoặc cần người dùng quyết. Chưa điểm nào được tự quyết.

## Q1. Gỡ `ml/start_n.py` và `ml/models/start_n.joblib` — ĐÃ CHỐT 14/12: cách B (đã làm)

Người dùng đã xác nhận xóa hai file này, nhưng xóa thì đổi hành vi code đang dùng:

- `nesting_core/strategies/strip.py`: tham số `start_model` (mặc định `False`) gọi `ml.start_n.predictStartN`.
- `nesting_core/strategies/par_strip.py`: `DEFAULT_CONFIGS` có config thứ 3 là `{**G25, "seed": 2000, "start_model": True}`. Nghĩa là **`par_strip` mặc định (p02, p03) đang dùng model AI** trên luồng thứ 3. Xóa file thì luồng này lỗi import.
- `configs/labels/configs.json`: config `m01` và `g25m` bật `start_model`.

Các cách:

| Cách | Hệ quả |
|---|---|
| A. Giữ `start_n` (chỉ gỡ `ai_select`) | Không đổi logic nào. AI vẫn còn trong `par_strip`. |
| B. Gỡ `start_n` + tham số `start_model`; config thứ 3 của `par_strip` bỏ `start_model` | `par_strip` đổi hành vi → bump `STRATEGY_VERSION` của `par_strip` (s003 → s004). Bỏ kết quả `m01`, `g25m`; kết quả p02/p03 không còn khớp code. |
| C. Gỡ `start_n`, giữ tham số nhưng `start_model=True` thành lỗi rõ ràng | Như B nhưng `par_strip` mặc định sẽ báo lỗi, phải sửa config. Không khuyến nghị. |

## Q2. Phần còn lại của `ml/` (CHỜ QUYẾT ĐỊNH)

`ml/features.py`, `ml/predict.py`, `ml/model1_order_angle/`, `ml/model2_strategy/`, `ml/model_pairs/`, `ml/model_position/`, `ml/rl/`, `ml/optuna/`, `ml/split.py`, `tests/test_ml.py`, phụ thuộc `joblib` trong `pyproject.toml`.

- Sau khi gỡ `ai_select`, **không còn chiến lược nào gọi `ml.predict`**.
- Nhưng `ml.features` vẫn được dùng bởi `scripts/generate_data.py`, `scripts/pick_subsets.py`, `scripts/build_features.py` (chọn tập file, sinh dữ liệu train). `ml/optuna/tune.py` là tinh chỉnh tham số, không phải model.
- Xóa toàn bộ `ml/` thì các script trên hỏng. Cần quyết: giữ nguyên / xóa phần model + rl, giữ `features` và `optuna` / xóa hết kèm các script.

## Q3. Bố cục thư mục: giữ nguyên, không di chuyển file

Nền `exp/labels-1000` đã tách sẵn: `nesting_core/engine/` (nfp, blf, bitmap, layout, scoring, shapes), `nesting_core/strategies/` (mỗi chiến lược một file), `nesting_core/optimize/` (ga, sa). Nhánh này **không di chuyển hàm nào**, chỉ thêm `registry.py` (engine hỗ trợ) và `__main__.py` (CLI). Nhờ vậy 693/698 hàm và khối module giống hệt nền (so AST).

Cần quyết nếu muốn đổi tên/chuyển thêm (mỗi lần chuyển sẽ phải sửa import trong code, test, workflow và script hàng đợi):

- Đưa `scripts/gen_instances.py` (generator) vào package, ví dụ `nesting_core/gen/`. Hiện gọi được qua `python -m nesting_core gen ...`.
- `sparrow` không phải module engine riêng: nó là thư viện `spyrrow` được gọi trực tiếp trong `strip`, `chain`, `rows`, `tile`, `par_strip`. Tách thành `engine/sparrow.py` phải gom các hàm `_run`/`packSets` của nhiều chiến lược → đổi thân hàm. Chưa làm.
- `bitmap` và `multires` là tùy chọn của `Layout` (engine nfp/blf), không phải engine riêng. Dùng qua `--opt bitmap=true`.

## Q4. GA/SA qua CLI

GA/SA (`nesting_core/optimize/`) cần một `ClusterProblem` / `OrderProblem` do chiến lược dựng, nên không có lệnh chạy độc lập có nghĩa. CLI cho chọn qua `--optimizer none|sa|ga|ga_sa` với `greedy_b`, `tiling_a`, `hybrid`; chiến lược khác báo lỗi. Nếu muốn lệnh `optimize` riêng (chạy GA/SA trên một file, in fitness) thì cần viết hàm mới — xin xác nhận.

## Q5. Văn bản về AI còn lại — ĐÃ CHỐT 14/12: xóa hết chữ AI trong app và README (đã làm)

- `app/streamlit_app.py`: đã bỏ chế độ "Có AI gợi ý"; dòng `st.info` vẫn nói "mô hình AI tạo ra". Sửa câu chữ khi Q1/Q2 chốt.
- `README.md` còn dòng `ai_select` trong bảng chiến lược: để Phase 2 (cập nhật README).
- `constants.toml` mục `[ml.rl]`: theo Q2.

## Không phát hiện

- Không có file copy riêng cho `prebuffer`: nó đã là tham số của `strip` (`prebuffer=False`).
- Không có hai phiên bản khác nhau của cùng đoạn code core trong nền.

## Đã làm theo quyết định 14/12

- Q1: xóa `ml/start_n.py`, `ml/models/start_n.joblib`; bỏ tham số `start_model` khỏi `strip.solve` (mặc định cũ là `False` nên hành vi `strip` không đổi, giữ s009); config thứ 3 của `par_strip` thành `{**G25, "seed": 2000}` → `par_strip` **s004**. Kết quả `m01`, `g25m` (và p02/p03 so với code mới) bị bỏ. `configs/labels/configs.json` vẫn còn `m01`, `g25m` (lịch sử hàng đợi; chạy lại sẽ lỗi).
- Q5: `app/streamlit_app.py` bỏ chữ "mô hình AI"; `README.md` bỏ dòng `ai_select`, câu "phần AI hỗ trợ", mô tả model trong cây thư mục.

## Đã làm theo quyết định 14/12 (đợt 3)

- Q2: chuyển `scripts/generate_data.py`, `build_features.py`, `pick_subsets.py`, `gen_instances.py`, `nest_subsets.py` (đi kèm `pick_subsets`, import trực tiếp nó) → `tools/`; `ml/optuna/` → `tools/optuna/`; `ml/features.py` → `tools/data/features.py`. Xóa phần còn lại của `ml/` (model1, model2, model_pairs, model_position, predict, rl, split) và `tests/test_ml.py`; test đặc trưng giữ lại ở `tests/test_features.py`. Chỉ đổi import và đường dẫn: `scripts/label_queue.py::ensureGenerated` (đường dẫn `tools/gen_instances.py`), `.github/workflows/generate.yml`, dòng hướng dẫn trong docstring, chú thích `constants.toml`.
- Q3: `nesting_core/engine/sparrow.py` nhận nguyên văn `_shape`, `makeUnits`, `packSets`, `HALF_GAP_MM`, `SEPARATION_MM`, `CIRCLE_SIDES` (từ `strip.py`) và `_instance`, `_bounds`, `_width`, `_run`, `WIDTH_PAD_MM` (từ `chain.py`); `strip`, `chain` import lại. Không sửa thân hàm (AST giống hệt).
- Q4: lệnh mới `python -m nesting_core optimize` (`nesting_core/optimize/run.py`), target `order` (OrderProblem như greedy_b) hoặc `cluster` (ClusterProblem như tiling_a). GA/SA/fitness không đổi; lệnh không làm các bước sau tối ưu của chiến lược.
- Còn lại: phụ thuộc `joblib`, `scikit-learn`, nhóm `ml`/`rl` trong `pyproject.toml` và mục `[ml.rl]` của `constants.toml` không còn code dùng; chưa gỡ (đổi `uv.lock`) — chờ xác nhận.

## Q6. `exp/engine-compare` có code core mới hơn nền (CHỜ QUYẾT ĐỊNH, phát hiện ở Phase 2)

Nhánh `origin/exp/engine-compare` (`9914175b8a`, 14/12) tách từ `exp/labels-1000` và khác nền ở code core:

- thêm chiến lược `nesting_core/strategies/engine_strip.py` (và test);
- `split.py`: s001 → **s002** (đường lùi dùng cùng engine với `inner`) → **hai phiên bản của cùng đoạn code**;
- `scripts/label_queue.py`, `label_remote.sh`, `pick_subsets.py`, `bench.yml` sửa thêm (các file này ở nhánh reorg đã chuyển sang `infra/`, `tools/`);
- thêm stage 14–17, config `b*`, `n*`, `s*`, file `configs/cmp*.txt`.

Nhánh reorg **chưa lấy code nào** của nhánh này (chỉ đọc `configs/` để suy stage của tag). Cần quyết: gộp vào `reorg/cli` hay không.
