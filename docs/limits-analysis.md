# HKT-Limits Sparrow Benchmark — Analysis Toolkit Guide

## 1. Kiến trúc script (`tools/tune/analyze_limits.py` & `tools/tune/analysis/`)

Bộ công cụ phân tích được tách biệt rõ ràng giữa **nạp dữ liệu**, **kiểm tra tính toàn vẹn**, **tính toán các module phân tích** và **xuất báo cáo**:

- `tools/tune/analyze_limits.py`: CLI entrypoint (`--validate-only`, `--require-complete`, `--allow-incomplete`, `--overwrite`, `--skip-figures`).
- `tools/tune/analysis/data.py`: Nạp `manifest.json`, stream `raw_results.jsonl` và 6 file đối chiếu (`coverage.json`, `summary.csv`, `diagnostic_results.csv`, `paired_comparisons.json`, `oversize_report.json`, `profiling_summary.csv`) cùng `excluded_results.jsonl`, tính SHA-256 cho từng artifact, định nghĩa khóa ghép input `make_input_key(family, input_file, input_sha256)`.
- `tools/tune/analysis/validation.py`: Kiểm tra chặt schema và các trường bắt buộc của `manifest.json` / `logical_tasks`; xác minh lại `effective_config_hash`, `strategy`, `time_limit` và `task_id` bằng `canonical_sha256` / `compute_task_id`; left-join từ `manifest["logical_tasks"]` theo `task_id`; reconcile `superseded`, `conflict`, `incompatible` trong `excluded_results.jsonl` theo `_resolve_task_records`; kiểm tra toàn bộ contract 17 trường của `coverage.json` (bao gồm nguồn lịch sử `duplicate_collapsed_count` từ aggregator không double counting và giới hạn truncation của các sample lists), metric consistency và cross-validate toàn bộ 6 artifact gốc.
- `tools/tune/analysis/quality.py`: Module 1 (coverage & oversize validation), Module 2 (solution quality), Module 3 (paired comparison: pairwise & common intersection), Module 4 (family-specific isolation), Module 9 (oracle upper bound).
- `tools/tune/analysis/complexity.py`: Module 5 (raw & proxy complexity features, quantile/fixed binning trên tập input duy nhất, Spearman rank correlation thuần stdlib).
- `tools/tune/analysis/performance.py`: Module 6 (runtime & CPU heterogeneity), Module 7 (reliability & profiling coverage), Module 8 (parameter sensitivity đọc từ `effective_config.options`).
- `tools/tune/analysis/reporting.py`: Sinh 13 bảng CSV, tối đa 10 biểu đồ PNG (backend `Agg` khi có `matplotlib`), `evaluation.md` (14 mục), và `analysis_metadata.json`.
- `tools/tune/analysis/requirements.txt`: Khai báo `matplotlib>=3.9` cho môi trường vẽ biểu đồ tách biệt.

---

## 2. Quy trình phân tích từng bước

1. **Nạp artifact**: Đọc `manifest.json` và `raw_results.jsonl` từ `--report-dir`.
2. **Kiểm tra integrity & provenance**: Left-join từ `logical_tasks` sang kết quả hợp lệ theo `task_id`; kiểm tra duplicate, retry (`workflow_run_attempt`), conflict, incompatible, unexpected tasks, `excluded_results.jsonl` (phân biệt `superseded` với `conflict`/`incompatible`), metric consistency và đối chiếu đầy đủ 6 file artifact gốc (`coverage.json`, `summary.csv`, `diagnostic_results.csv`, `paired_comparisons.json`, `oversize_report.json`, `profiling_summary.csv`).
3. **Gate kiểm soát (fail-closed)**:
   - Từ chối phân tích nếu có lỗi manifest, lỗi đọc artifact, provenance không tương thích, lỗi metric consistency hoặc cross-validation mismatch.
   - Mặc định (`--require-complete` hoặc không truyền flag) từ chối nếu `coverage_complete=false`.
   - Nếu truyền `--allow-incomplete`, chỉ cho phép thiếu kết quả (`missing_count > 0`) và gắn banner `PROVISIONAL REPORT` trong `evaluation.md` (`provisional=true`); **không** bao giờ bỏ qua lỗi integrity.
4. **Tính toán 9 modules**: Độc lập theo từng tuning family (`concave`, `max_polygon`), tách riêng `oversize` khỏi bảng xếp hạng chất lượng. Trong complexity bins và parameter sensitivity, quality metrics dùng `common_valid` cohort còn reliability/runtime dùng toàn bộ execution cohort (`all_completed_in_slice`).
5. **Xuất output nguyên tử (atomic staging)**: Ghi 13 bảng CSV vào `analysis_outputs/tables/`, biểu đồ PNG vào `analysis_outputs/figures/`, `evaluation.md` và `analysis_outputs/analysis_metadata.json` vào thư mục tạm trước, sau đó mới thay thế `analysis_outputs/` và `evaluation.md` (không để lại stale files khi `--overwrite --skip-figures` và không tạo báo cáo dở dang nếu gặp lỗi).

---

## 3. Schema và nguồn dữ liệu

| File nguồn | Vai trò |
|---|---|
| `manifest.json` | Danh sách `logical_tasks` dự kiến, `configs` (`effective_config.options`), `dataset_hash`, `solver_fingerprint`, `seed`, `time_budget_s`, `cpu_budget` |
| `raw_results.jsonl` | Nguồn dữ liệu chính cho toàn bộ thống kê thực nghiệm |
| `coverage.json` | Đối chiếu `expected_tasks`, `completed_tasks`, `missing_count`, `conflicting_count`, `incompatible_count`, `coverage_complete` |
| `summary.csv` | Đối chiếu tổng hợp theo `(family, config_id)` |
| `paired_comparisons.json` | Đối chiếu paired comparison với baseline |
| `diagnostic_results.csv` | Đối chiếu thống kê chẩn đoán trên các tuning family |
| `profiling_summary.csv` | Đối chiếu các trường profiling |
| `oversize_report.json` | Đối chiếu correctness của `oversize` |
| `excluded_results.jsonl` | Kiểm tra bản ghi bị loại (incompatible, conflict, superseded) |

**Quy tắc ghép dữ liệu**:
- Ghép expected task với kết quả thực tế bằng `task_id` (left join từ `manifest.logical_tasks`).
- Ghép hai configuration trên cùng một bài toán bằng `(family, input_file, input_sha256)`, tuyệt đối **không** dùng `task_id` hoặc thứ tự dòng.
- Bản ghi `reused=true` hợp lệ theo `result_error` được giữ lại dù khác `commit_sha` hoặc `workflow_run_attempt`.
- Bản ghi có `status="ok"`, `valid=true`, `solver_crashed=true` vẫn được tính vào thống kê chất lượng và được đếm riêng trong `solver_crash_count` / `valid_despite_crash_count`.

---

## 4. Định nghĩa metrics

Chỉ các bản ghi `status == "ok"` và `valid is True` mới tham gia thống kê chất lượng (missing/invalid/error **không** được coi là `n=0`).

- `n`: Số lượng bộ chi tiết hoàn chỉnh hợp lệ xếp được.
- `n_area`: Cận trên theo diện tích (`floor(fabric_area / set_area)`), **không** phải nghiệm tối ưu hình học thực tế.
- `utilization`: `n * set_area / fabric_area` cho từng input.
- `total_utilization_ratio`: `sum(n * set_area) / sum(fabric_area)`.
- `packing_ratio`: `n / n_area` (khi `n_area > 0`, ngược lại `null`).
- `mean_packing_ratio`: Trung bình cộng của `packing_ratio` từng input.
- `normalized_score`: `sum(n) / sum(n_area)` trên các mẫu có `n_area > 0`.
- `WA`: `fabric_area - n * set_area` (mm²).
- `area_bound_attainment_rate`: Tỷ lệ nghiệm hợp lệ đạt `n == n_area`.
- `gap_to_area_bound`: `n_area - n`.
- `improvement_percent`: `100 * sum(n_candidate - n_baseline) / sum(n_baseline)` (trả về `null` nếu mẫu số bằng `0`).

---

## 5. Phương pháp paired comparison

- **Pairwise intersection**: Với mỗi cặp `(candidate, reference)`, lấy giao các input hợp lệ ở cả hai configuration. Phù hợp để tận dụng tối đa mẫu cho từng cặp.
- **Common intersection**: Lấy giao các input hợp lệ đồng thời ở **tất cả** configuration đang xét trong family. Bắt buộc dùng khi so sánh trực tiếp nhiều configuration hoặc tính `total_n` / `oracle_n` công bằng.

---

## 6. Phân nhóm complexity và tương quan

- **Raw features**: `piece_types`, `pieces_per_set`, `max_vertices`, `total_polygon_vertices`, `circle_count`, `n_area`, `set_area`, `fabric_area`.
- **Proxy features (`is_proxy=True`)**: `set_to_fabric_area_ratio`, `total_pieces_at_area_bound`, `total_vertices_at_area_bound`, `circle_fraction`. Đây chỉ là proxy thực nghiệm, không phải độ phức tạp thuật toán lý thuyết.
- **Binning**: Tính biên nhóm **một lần** trên tập input duy nhất của từng family để mọi configuration dùng chung biên nhất quán. Hỗ trợ `--bins=1` (`single_bin`), fixed-bin underflow (`(-inf, low)`) / overflow (`(high, +inf)`), hằng số (`constant=...`), toàn bộ null (`skipped_all_null`), và phân bố lệch 0 (`circle_count`). Mỗi bin báo cáo cả `common_mean_packing_ratio` (trên common-valid cohort) và `mean_packing_ratio` (trên per-config valid). Nhóm có ít hơn `--min-bin-samples` (mặc định 15) ở unique/valid/common-valid/paired-valid được gắn cờ `small_sample_warning=True`.
- **Confounding trong parameter sensitivity**: Tự động kiểm tra toàn bộ `effective_config.options`, `strategy` và `time_limit` giữa các configuration trong cùng family. Nếu có tham số khác ngoài `--parameter` cùng thay đổi, đánh dấu `is_confounded=True` và liệt kê `confounding_parameters` trong `parameter_sensitivity.csv`, `evaluation.md` và `analysis_metadata.json`.
- **Spearman correlation**: Tính hệ số tương quan hạng Spearman giữa đặc trưng input và `delta_n` (candidate - baseline). Chỉ mang tính mô tả phi nhân quả.

---

## 7. Cách đọc 10 biểu đồ (`analysis_outputs/figures/`)

1. `quality_by_configuration.png`: So sánh `total_n` trên common intersection theo từng tuning family và configuration (`common_cohort_summary.csv`).
2. `win_tie_loss.png`: Tỷ lệ Win / Tie / Loss (%) so với baseline trên pairwise intersection (`paired_comparison.csv`).
3. `delta_n_distribution.png`: Phân phối `delta_n = n_candidate - n_baseline` trên pairwise intersection (`delta_n_distribution.csv`).
4. `packing_ratio_distribution.png`: Boxplot phân phối `packing_ratio` (`n / n_area`) trên toàn bộ nghiệm hợp lệ theo family và configuration.
5. `quality_by_complexity.png`: `common_mean_packing_ratio` (trên **common-valid cohort** trong từng bin) theo các nhóm proxy độ phức tạp `total_pieces_at_area_bound` (`complexity_summary.csv`).
6. `runtime_distribution.png`: Boxplot `solver_runtime_s` (thời gian CLI toàn phần trên mọi execution đo được) theo family và configuration.
7. `runtime_by_cpu.png`: Trung bình cộng của các `median_runtime_s` theo nhóm `(family, config_id)` cho từng CPU model trên các tuning family (`hardware_summary.csv`; không phải pooled median runtime và không chuẩn hóa tốc độ).
8. `reliability_comparison.png`: Tỷ lệ fallback, supervisor timeout và invalid solution (% trên `completed_tasks`, `reliability_summary.csv`; giá trị `null` không bị vẽ thành `0`).
9. `parameter_sensitivity.png`: Quan hệ giữa giá trị tham số hiệu lực và `total_n` trên common cohort (`parameter_sensitivity.csv`); tự động chú thích `(CONFOUNDED: ...)` trên tiêu đề nếu có tham số khác cùng thay đổi.
10. `oracle_comparison.png`: So sánh baseline, configuration cố định tốt nhất và cận trên oracle trên common cohort (`oracle_summary.csv`); trường hợp baseline `null` được ghi chú `N/A` (không thay bằng `0`), còn baseline có `total_n = 0` thực sự vẫn được vẽ cột tại `0`.

---

## 8. Giới hạn của phân tích

- `solver_runtime_s` đo toàn bộ thời gian chạy CLI (`python -m nesting_core solve ...`), không phải thời gian tối ưu Sparrow thuần túy.
- Các trường thời gian nội bộ (`preprocessing_time_s`, `sparrow_optimization_time_s`, v.v.) hiện là `null` và không bao giờ được suy diễn hoặc thay bằng `0`.
- Runner GitHub Actions dùng nhiều CPU model khác nhau; không áp dụng hệ số quy đổi tốc độ giữa các CPU.
- `oracle_n` chỉ là cận trên thực nghiệm trên tập configuration đã thử, không phải hiệu năng của một bộ chọn triển khai được.

---

## 9. Cài đặt môi trường phân tích riêng (không làm đổi `pyproject.toml` / `uv.lock`)

> [!IMPORTANT]
> Không sửa `pyproject.toml` hoặc `uv.lock` của repo vì sẽ làm thay đổi `solver_fingerprint`.

Script phân tích cốt lõi (`--validate-only`, 13 bảng CSV, `evaluation.md`, `analysis_metadata.json`) chạy hoàn toàn bằng thư viện chuẩn Python trong `.venv` hiện có. Nếu muốn xuất thêm 10 biểu đồ PNG bằng `matplotlib`, tạo một virtualenv phân tích tách biệt bên ngoài repo:

**Windows PowerShell:**
```powershell
python -m venv $env:USERPROFILE\.venvs\hkt-analysis
& "$env:USERPROFILE\.venvs\hkt-analysis\Scripts\python.exe" -m pip install -r tools/tune/analysis/requirements.txt
```

**Linux / macOS:**
```bash
python3 -m venv ~/.venvs/hkt-analysis
~/.venvs/hkt-analysis/bin/python -m pip install -r tools/tune/analysis/requirements.txt
```

---

## 10. Cách chạy validation và phân tích chính thức

### Kiểm tra tính toàn vẹn (`--validate-only`, không ghi file)

```powershell
python -m tools.tune.analyze_limits `
    --report-dir results/tuning/R01_angle_step/49613561629 `
    --baseline G25 `
    --parameter angle_step `
    --validate-only
```

### Phân tích chính thức sau khi re-run hoàn chỉnh (`--require-complete`)

```powershell
python -m tools.tune.analyze_limits `
    --report-dir results/tuning/R01_angle_step/49613561629 `
    --baseline G25 `
    --parameter angle_step `
    --require-complete
```

### Phân tích tạm thời khi chưa đủ coverage (gắn nhãn `PROVISIONAL`)

```powershell
python -m tools.tune.analyze_limits `
    --report-dir results/tuning/R01_angle_step/49613561629 `
    --output-dir <temp_or_scratch_dir> `
    --baseline G25 `
    --parameter angle_step `
    --allow-incomplete
```

---

## 11. Tái sử dụng cho vòng R02 trở đi

Script tự động đọc danh sách configuration, family và giá trị tham số từ `manifest.json` (`configs.<id>.effective_config.options`). Với các vòng sau:

- Chỉ định `--parameter tries`, `--parameter sp_expl_frac`, `--parameter b_frac`, `--parameter start_ratio` (hoặc bỏ trống `--parameter` để tự phát hiện tham số biến thiên).
- Chỉ định `--baseline <config_id>` nếu baseline vòng mới khác `G25`.

---

## 12. Checklist trước khi đề xuất configuration mới

- [ ] `coverage_complete == True` và `provenance_compatible == True` (`--require-complete` pass).
- [ ] `metric_consistency_errors == 0` và `oversize` đạt 100% hợp lệ với `n=0`, `WA=fabric_area`.
- [ ] Đã kiểm tra **common intersection** (không so sánh `total_n` trên hai tập input khác nhau).
- [ ] Đã xem xét riêng từng family (`concave` vs `max_polygon`) và các nhóm complexity.
- [ ] Đã kiểm tra tác động phụ về `fallback_rate`, `supervisor_timeout_rate`, `outer_timeout_rate` và phân bố CPU model.
