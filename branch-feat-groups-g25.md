# Nhánh `feat/groups-g25`

Tinh chỉnh tham số g25 (chiến lược `strip`) riêng cho 4 nhóm dữ liệu của bộ HKT Limits 10K: mixed, irregular, max_mixed, tangent. Không sửa solver: chỉ thêm dữ liệu, công cụ chạy và workflow.

## Có gì

| Đường dẫn | Vai trò |
|---|---|
| `data/groups/<nhóm>/` | 3400 file của 4 nhóm (train / val / test) + `index_<nhóm>.csv` |
| `configs/groups/<nhóm>/files_<cấp>.txt` | danh sách file từng cấp: t0 (20, nằm trong t1), t1 (60; tangent 35), t2 (200, không trùng t1), t3 (toàn train), val, test. Chọn bằng seed cố định, phân tầng theo số mảnh |
| `configs/groups/<nhóm>/configs_<cấp>.json` | cấu hình từng cấp: t0 = g25 + g25 chạy lại (seed 1, đo nhiễu); t1 = g25 + đổi từng tham số (`s..`) + dò chung nhiều tham số (`j..`, Halton có xáo chữ số) |
| `tools/groups/configs.py` | không gian tham số, g25, sinh cấu hình đơn lẻ / dò chung / lân cận |
| `tools/groups/{mixed,irregular,max_mixed,tangent}.py` | không gian riêng, cấu hình đơn lẻ, cỡ mẫu từng nhóm |
| `tools/groups/common.py` | chọn mẫu, chạy 1 test (tiến trình con, giới hạn cứng 110 s, 2 luồng qua `NESTING_CPUS`, checker), ghi CSV |
| `tools/groups/run_group.py` | `plan`, `run`, `neighbours`, `pick`, `status` |
| `tools/groups/merge_group.py` | gộp CSV mọi máy: bảng so với g25 (cùng file) + 5 chỉ số × mean / min / max / median / q1 / q3 |
| `tools/groups/supervise.sh`, `supervise.ps1` | chạy liên tục tới khi xong (GCP, Codespaces, local), tự chạy lại khi chết |
| `.github/workflows/group.yml` | chạy trên Actions, kết quả là artifact, tự chạy lượt sau khi còn việc (tối đa 10 lượt) |
| `tests/test_groups.py` | chọn mẫu, sinh cấu hình, gộp thống kê |

## Cách dùng nhanh

```bash
uv run python -m tools.groups.run_group run --group mixed --tier t1 --shard 0/1 --slots 6 --out results_g25
uv run python -m tools.groups.run_group status --group mixed --tier t1 --out results_g25
uv run python -m tools.groups.merge_group --group mixed --tier t1 --dir results_g25
uv run python -m tools.groups.run_group neighbours --group mixed --tier t2 --from mixed-t1-j07 mixed-t1-s03
uv run python -m tools.groups.run_group pick --group mixed --tier t3 --ids mixed-t2-t1-j07-n03
```

CSV: một dòng mỗi test, cột `group, tier, config_id, file, n, n_max, area_ratio, WA, valid, time_s, threads, host, git_commit, strategy, strategy_version, engine_version`; tên file kết thúc `_e<engine>_s<strategy>`. Chạy lại bỏ qua mọi (cấu hình, file) đã có trong thư mục `--out`.

## Đã kiểm (15/12/2026)

- `uv run pytest`: 144 test đạt; `ruff check` sạch.
- Chạy thử mixed t0, 3 file × 2 cấu hình, 30 s, 3 slot: CSV đủ cột, checker hợp lệ; chạy lại bỏ qua đúng 3 đơn vị đã xong; `merge_group` in đủ bảng.
- **Tangent: g25 ra n = 0** (3/3 file thử). Engine sparrow vẽ hình tròn bằng đa giác ngoại tiếp (`engine/sparrow.py`, `r / cos(π / CIRCLE_SIDES)`), nên đĩa r = 750 rộng hơn 1500 mm và sparrow báo "could not construct an initial placement"; greedy B dự phòng cũng ra 0. Tắt `prebuffer` không đỡ. Cần sửa engine (đổi mã engine) trước khi dò tham số cho tangent.

## Chưa làm

- Workflow `group.yml` chưa chạy thật: GitHub chỉ cho chạy tay workflow có file trên `main`, nên cần gộp nhánh (hoặc ít nhất file workflow) vào `main` trước.
- Notebook Kaggle và hướng dẫn chạy từng nơi (phase P3).
