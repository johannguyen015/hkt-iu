# R03 · Ảnh hưởng của `start_ratio` & Phân tích tích lũy 3 vòng (`R01 + R02 + R03`)

## 1. Executive summary & Thứ tự ưu tiên metric Hackathon

Theo quy định đánh giá bài toán IT Hackathon 2026:
1. **Tính hợp lệ & tuân thủ ràng buộc (Điều kiện tiên quyết):** `valid == True` (không chồng lấn, khe cắt ≥ 1 mm, nằm trọn trong tấm vải `6000 × 1500 mm`) và hoàn tất trong giới hạn thời gian (`100 s` budget benchmark / `120 s` contest limit).
2. **Chất lượng nghiệm trên từng bài toán & trên tập dữ liệu:** Tối đa hóa số bộ chi tiết hoàn chỉnh `n` (tương đương tối thiểu hóa diện tích vải thừa `WA = fabric_area - n * set_area` trên từng bài). Khi tổng hợp theo từng family độc lập trên cùng tập giao hợp lệ (**common cohort**), cần xét đồng thời `total_n` / `normalized_score = Σn / Σn_area` (trọng số theo số bộ) và `total_WA` / `total_utilization_ratio` / `mean_packing_ratio` (trọng số theo diện tích), đặc biệt lưu ý khi hai cách trọng số này phân kỳ.
3. **Thời gian chạy (`solver_runtime_s`):** Chỉ đóng vai trò ràng buộc ngân sách và tiêu chí phụ khi điểm chất lượng hòa nhau.

**Kết luận chính sau R03 (`start_ratio ∈ {0.60, 0.65, 0.70, 0.75, 0.80}` ở `angle_step = 90`, `tries = 3`, `seed = 0`):**

- **Lần đầu tiên sau 3 vòng có ứng viên vượt điểm ước lượng (point estimate) của `G25` trên cả hai family, nhưng CHƯA đạt ý nghĩa thống kê 95% trên dữ liệu 1 seed (`seed = 0`):**
  - Trên `concave` (`N = 1.200`): `S65` (`start_ratio = 0.65`) đạt `total_n = 19.757` (`+23` bộ, `+0,12%`, `95% CI [-2, +48]`, `perm p = 0,090`, `ΔWA = -4,54M mm²`) và `S70` (`start_ratio = 0.70`) đạt `total_n = 19.756` (`+22` bộ, `+0,11%`, `95% CI [-9, +52]`, `perm p = 0,179`, `ΔWA = -7,09M mm²` — thấp nhất trong 5 cấu hình).
  - Trên `max_polygon` (`N = 600`): `S70` dẫn đầu `total_n = 9.628` (`+82` bộ, `+0,86%`, `95% CI [-85, +262]`, `perm p = 0,376`, `50 W / 514 T / 36 L`). Tuy nhiên, `total_WA` của `S70` lại nhỉnh hơn `G25` (`+3,98M mm²`) do mất `21` bộ ở 2 bin `n_area` nhỏ (diện tích mỗi bộ lớn) dù thắng `+103` bộ ở 2 bin `n_area` lớn, và khi loại 5 cặp `|Δn|` lớn nhất thì `ΔΣn` đảo chiều từ `+82` xuống `-23`.
- **Khuyến nghị trạng thái cấu hình:** **`S70` là ứng viên dẫn đầu cân bằng nhất hiện tại** (xếp thứ 2 sát nút `S65` trên `concave` chỉ kém `1` bộ nhưng `WA` tốt hơn `-2,55M mm²`, và dẫn đầu rõ nhất về `total_n` trên `max_polygon`), nhưng **chưa đủ bằng chứng thống kê để thay thế `G25` trong `configs/final_config.json`** nếu chưa kiểm chứng đa seed (`seed ∈ {1, 2}`). `G25` vẫn là **baseline ổn định đã kiểm chứng**.
- **Tính chất cơ chế:** Hạ `start_ratio` đẩy tỷ lệ bài đạt `n >= first_guess` từ `19,67%` (`G25`) lên `84,75%` (`S60`) trên `concave` và từ `30,73%` lên `92,84%` trên `max_polygon` ([first_guess_reach.csv](49896316119/analysis_outputs/supplementary/first_guess_reach.csv)), nhưng vì `G25` có `tries = 3` nên phần lớn các bài overshoot ở lần 1 vẫn tự điều chỉnh được ở lần 2–3. Đồng thời, nhiễu run-to-run tự nhiên trên các cặp cùng `first_guess` đạt `3,22%` (`concave`) và `6,95%` (`max_polygon`), giải thích vì sao biên độ cải thiện `~0,1%–0,9%` khó vượt ngưỡng nhiễu trên 1 seed.

[Xem đề xuất R04](R04_proposal.md) · [Đánh giá đầy đủ R03](49896316119/evaluation.md) · [13 bảng chuẩn](49896316119/analysis_outputs/tables/) · [10 biểu đồ chuẩn](49896316119/analysis_outputs/figures/) · [Bảng & biểu đồ bổ sung](49896316119/analysis_outputs/supplementary/) · [Báo cáo R01](../R01_angle_step/R01_findings.md) · [Báo cáo R02](../R02_tries/R02_findings.md)

---

## 2. Data integrity, provenance & tách bạch tái sử dụng (R01 + R02 + R03)

Kiểm tra `--validate-only --require-complete` và chạy phân tích chính thức trên [49896316119](49896316119/) đạt `EXIT = 0` (`provisional = False`, `13` bảng CSV, `10` biểu đồ PNG qua venv phân tích riêng Python `3.12.16` / Matplotlib `3.11.2`; `pyproject.toml` và `uv.lock` giữ nguyên hash, `solver_fingerprint = 4de2633de3dc6a489c30d23a8d530419d813d47c525e22eb4cfba299fdf0af30` không đổi) ([evaluation.md](49896316119/evaluation.md), [data_quality.csv](49896316119/analysis_outputs/tables/data_quality.csv)):

- **Coverage & Integrity R03:** `9.100 / 9.100` tasks hoàn tất (`coverage_complete = True`, `provenance_compatible = True`, `integrity_passed = True`), `0` missing, `0` unexpected, `0` duplicates collapsed, `0` conflicts, `0` incompatible, `0` excluded, `0` metric consistency errors, `0` `metadata_n_area_mismatch`, `0` invalid, `0` `outer_timeout`, `0` `over_budget`.
- **Cross-validation 6 artifact gốc:** `6/6 MATCHED` (`coverage.json`, `summary.csv`, `diagnostic_results.csv`, `paired_comparisons.json`, `oversize_report.json`, `profiling_summary.csv`).
- **Kiểm soát biến thiên tham số (`parameter_sensitivity`):** Cả `concave` và `max_polygon` đều đạt `is_confounded = False` (`single_parameter_controlled`, chỉ `start_ratio` thay đổi).
- **Nhóm `oversize` ([oversize_validation.csv](49896316119/analysis_outputs/tables/oversize_validation.csv)):** `G25` đạt `100/100` hợp lệ rỗng (`n = 0`, `utilization = 0`, `WA = 9.000.000 mm²`/bài, median CLI runtime `0,1004 s`), tách hoàn toàn khỏi bảng xếp hạng chất lượng.
- **Kế toán tích lũy không double-count across R01 + R02 + R03 ([provenance_by_config.csv](49896316119/analysis_outputs/supplementary/provenance_by_config.csv), [reuse_consistency.csv](49896316119/analysis_outputs/supplementary/reuse_consistency.csv)):**
  - Tổng cộng qua 3 vòng có **`19.901`** lần thực thi mới độc lập trên **11 cấu hình** (không cộng trùng bản ghi reuse):
    - **R01 (`49613561629`, attempt 1/2):** `7.300` tasks (`G25`: `1.900`, `A45`: `1.800`, `A30`: `1.800`, `A15`: `1.800`).
    - **R02 (`49765297420`, attempt 1):** `5.401` tasks mới (`T1`: `1.800`, `T2`: `1.800`, `T4`: `1.800`, cộng `1` lần chạy lại sạch `A15` thay cho ca crash ở R01) + `7.299` reused từ R01 = `12.700`.
    - **R03 (`49896316119`, attempt 1):** `7.200` tasks mới (`S60`: `1.800`, `S65`: `1.800`, `S70`: `1.800`, `S75`: `1.800`) + `1.900` `G25` reused từ R01 = `9.100`.
  - Đối chiếu 1-1 theo `(family, input_file, input_sha256)` xác nhận `0` sai khác về `n` và `task_id` giữa các bản ghi reused trên `G25` (R03 vs R02, R02 vs R01) và `A45/A30/A15` (R02 vs R01).

---

## 3. Ảnh hưởng của `start_ratio` trên từng nhóm dataset & So sánh `S60, S65, S70, S75` với `G25`

### 3.1. Bảng chất lượng trên Common Cohort (`100%` coverage ở cả hai family)

Từ [common_cohort_summary.csv](49896316119/analysis_outputs/tables/common_cohort_summary.csv) và [configuration_summary.csv](49896316119/analysis_outputs/tables/configuration_summary.csv) (`concave`: `N = 1.200`, `Σn_area = 30.645`; `max_polygon`: `N = 600`, `Σn_area = 15.442`):

| Family | Config (`start_ratio`) | Common N | Total `n` | `ΔΣn` vs `G25` | Mean `n` | Median `n` | Mean PR | Normalized Score | Total Util | Total `WA` (mm²) | `ΔWA` vs `G25` (mm²) | Đạt cận (`n=n_area`) | `n = 0` |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `concave` | `S60` (0.60) | 1.200 | 19.728 | -6 | 16,4400 | 12,0 | 64,11% | 64,38% | 61,03% | 4.208.886.232,3 | -973.750,3 | 11 (0,92%) | 0 |
| `concave` | **`S65` (0.65)** | 1.200 | **19.757** | **+23** | **16,4642** | 12,0 | 64,13% | **64,47%** | 61,06% | 4.205.324.605,5 | -4.535.377,1 | 10 (0,83%) | 0 |
| `concave` | **`S70` (0.70)** | 1.200 | 19.756 | +22 | 16,4633 | 12,0 | **64,16%** | **64,47%** | **61,09%** | **4.202.773.898,3** | **-7.086.084,3** | 10 (0,83%) | 0 |
| `concave` | `S75` (0.75) | 1.200 | 19.734 | 0 | 16,4450 | 12,0 | 64,10% | 64,40% | 61,03% | 4.208.999.683,3 | -860.299,3 | 10 (0,83%) | 0 |
| `concave` | `G25` (0.80) | 1.200 | 19.734 | 0 | 16,4450 | 12,0 | 64,10% | 64,40% | 61,02% | 4.209.859.982,6 | 0,0 | 11 (0,92%) | 0 |
| `max_polygon` | `S60` (0.60) | 600 | 9.560 | +14 | 15,9333 | 10,5 | 62,53% | 61,91% | 58,68% | 2.231.395.139,9 | +27.229.555,0 | 23 (3,83%) | 67 |
| `max_polygon` | `S65` (0.65) | 600 | 9.504 | -42 | 15,8400 | 10,0 | 62,58% | 61,55% | 58,64% | 2.233.375.968,7 | +29.210.383,8 | **25 (4,17%)** | 69 |
| `max_polygon` | **`S70` (0.70)** | 600 | **9.628** | **+82** | **16,0467** | **11,0** | 63,03% | **62,35%** | 59,11% | 2.208.142.350,9 | +3.976.766,0 | 23 (3,83%) | 64 |
| `max_polygon` | `S75` (0.75) | 600 | 9.529 | -17 | 15,8817 | 10,0 | **63,24%** | 61,71% | **59,26%** | **2.200.059.607,8** | **-4.105.977,1** | 24 (4,00%) | **60** |
| `max_polygon` | `G25` (0.80) | 600 | 9.546 | 0 | 15,9100 | 10,0 | 63,13% | 61,82% | 59,18% | 2.204.165.584,9 | 0,0 | 23 (3,83%) | 62 |

- **Trên `concave`:** Đường cong `start_ratio` rất phẳng nhưng có đỉnh nhẹ ở vùng `0,65–0,70`: `S65` (`+23`) và `S70` (`+22`) cùng dẫn `normalized_score` (`64,47%`), trong đó `S70` đạt `mean_PR` (`64,16%`), `total_util` (`61,09%`) và `total_WA` (`4.202,77M mm²`) tốt nhất. `S75` hòa đúng `0` về `total_n`, còn `S60` bắt đầu giảm nhẹ (`-6`).
- **Trên `max_polygon`:** `S70` là cấu hình duy nhất cải thiện rõ `total_n` (`+82`, đẩy `median_n` từ `10,0` lên `11,0`). `S60` và `S65` bị mất điểm mạnh ở `mean_PR` (`-0,59%` và `-0,55%`) và tăng `total_WA` (`+27,2M` và `+29,2M mm²`) do khởi đầu quá thấp trên các bài `n_area` nhỏ/trung bình có `set_area` lớn. `S75` đạt `total_WA` thấp nhất (`-4,11M mm²`) và `n = 0` ít nhất (`60`) nhưng `total_n` vẫn kém `G25` `-17` bộ.

### 3.2. So sánh ghép cặp (`Paired Comparisons`) với `G25` và đối đầu `S70 vs S65`

Từ [paired_comparison.csv](49896316119/analysis_outputs/tables/paired_comparison.csv) và [cumulative_paired_vs_G25.csv](49896316119/analysis_outputs/supplementary/cumulative_paired_vs_G25.csv):

| Cặp | W / T / L | `ΔΣn` | % | 95% Boot CI (`ΔΣn`) | Sign-test `p` | Perm `p` | `ΔWA` (M mm²) | Top-10 gain / loss share | Max gain / loss |
| --- | --- | ---: | ---: | --- | ---: | ---: | ---: | --- | --- |
| `C S60 vs G25` | 67 / 1.056 / 77 | -6 | -0,03% | [-32, +20] | 0,453 | 0,708 | -0,97 | 22,97% / 16,25% | +3 / -2 |
| `C S65 vs G25` | 85 / 1.049 / 66 | +23 | +0,12% | [-2, +48] | 0,143 | 0,090 | -4,54 | 16,67% / 16,42% | +2 / -2 |
| `C S70 vs G25` | 94 / 1.037 / 69 | +22 | +0,11% | [-9, +52] | 0,060 | 0,179 | -7,09 | 17,65% / 26,25% | +2 / -5 |
| `C S75 vs G25` | 74 / 1.050 / 76 | 0 | 0,00% | [-26, +26] | 0,935 | 1,000 | -0,86 | 18,99% / 16,46% | +2 / -3 |
| `C S70 vs S65` | 83 / 1.041 / 76 | -1 | -0,01% | [-30, +28] | — | 1,000 | -2,55 | — | — |
| `M S60 vs G25` | 45 / 495 / 60 | +14 | +0,15% | [-165, +205] | 0,172 | 0,892 | +27,23 | 83,71% / 63,29% | +50 / -33 |
| `M S65 vs G25` | 37 / 515 / 48 | -42 | -0,44% | [-261, +173] | 0,278 | 0,713 | +29,21 | 87,72% / 80,74% | +47 / -39 |
| `M S70 vs G25` | 50 / 514 / 36 | +82 | +0,86% | [-85, +262] | 0,161 | 0,376 | +3,98 | 83,05% / 82,47% | +46 / -28 |
| `M S75 vs G25` | 48 / 512 / 40 | -17 | -0,18% | [-189, +144] | 0,456 | 0,851 | -4,11 | 76,50% / 83,00% | +33 / -35 |
| `M S70 vs S65` | 53 / 518 / 29 | +124 | +1,30% | [-49, +315] | — | 0,190 | -25,23 | — | — |

- **Mọi khoảng tin cậy 95% của `ΔΣn` và `ΔWA` đều cắt qua `0`:** Trên dữ liệu 1 seed, chưa cấu hình `S*` nào chứng minh được sự vượt trội có ý nghĩa thống kê trước `G25` (sát ngưỡng nhất là `C S65` với `perm p = 0,090` và `C S70` với `sign-test p = 0,060`).
- **Lý giải phân kỳ `total_n` (`+82`) và `total_WA` (`+3,98M mm²`) của `S70` trên `max_polygon`:** Phân rã theo 4 bin `total_pieces_at_area_bound` cho thấy `S70` thua nhẹ ở các bài ít mảnh tại cận (`set_area` rất lớn, mỗi bộ mất làm tăng mạnh `WA`), nhưng thắng lớn ở các bài nhiều mảnh tại cận (`set_area` nhỏ hơn):
  - `[40, 320)` (`N = 146`): `Δn = -6`, `ΔWA = +8,07M mm²`
  - `[320, 760)` (`N = 147`): `Δn = -15`, `ΔWA = +14,73M mm²`
  - `[760, 1560)` (`N = 155`): `Δn = +33`, `ΔWA = -8,46M mm²`
  - `[1560, 3200]` (`N = 152`): `Δn = +70`, `ΔWA = -10,36M mm²`

### 3.3. Phân tầng theo độ phức tạp, `achievable PR`, split & độ nhạy ngoại lệ

Từ [complexity_summary.csv](49896316119/analysis_outputs/tables/complexity_summary.csv), [start_ratio_by_achievable_pr.csv](49896316119/analysis_outputs/supplementary/start_ratio_by_achievable_pr.csv), [collapse_start_ratio.csv](49896316119/analysis_outputs/supplementary/collapse_start_ratio.csv) và [robustness_start_ratio.csv](49896316119/analysis_outputs/supplementary/robustness_start_ratio.csv):

- **Theo độ phức tạp (`total_pieces_at_area_bound`):**
  - `concave`: `G25` giữ ưu thế ở nhóm nhỏ `[6, 160)` (`S70` `-5`), nhưng từ `160` trở lên `S65` và `S70` đảo chiều dẫn nhẹ (`S65`: `+6`, `+4`, `+15`; `S70`: `+5`, `+9`, `+13`). Tương quan Spearman trên `delta_n` rất yếu (`ρ = +0,070` cho `S70`, `+0,053` cho `S65`).
  - `max_polygon`: Ở nhóm vừa `[760, 1560)` cả 4 mức `S60–S75` đều thắng `G25` (`+58 / +33 / +33 / +30`), nhưng ở nhóm lớn nhất `[1560, 3200]` chỉ riêng `S70` giữ được mức tăng mạnh (`+70`, `PR 62,09%` vs `61,33%`), trong khi `S60` (`-12`), `S65` (`-41`) và `S75` (`-53`) đều giảm.
- **Theo tầng `mean_PR` đối xứng (`start_ratio_by_achievable_pr.csv`):** Đúng như dự đoán cơ chế từ R02, nhóm bài mật độ trung bình-thấp (`mean_PR ∈ [0,55, 0,65)`) là nơi hạ `start_ratio` phát huy hiệu quả rõ nhất (`concave`: `S60 +19`, `S65 +17`, `S70 +8`; `max_polygon`: `S60 +49`, `S75 +40`, `S70 +18`). Ngược lại, ở nhóm mật độ cao (`>= 0,75`), `S60–S70` thua nhẹ trên `concave` (`-3` đến `-4`).
- **Độ nhạy với ca ngoại lệ & lát cắt bền vững (`robustness_start_ratio.csv`):**
  - Trên `concave`, không có `ST`, không có `n = 0`, không có `collapse` (`0` ca ở mọi cấu hình). Khi loại 5 cặp `|Δn|` lớn nhất (`exclude_top5_abs`), `S70` đạt `Δn = +31` (`95% CI [+6, +57]`, `perm p = 0,024`).
  - Trên `max_polygon`, Top-10 cặp chiếm `76%–88%` tổng thắng/thua (`top_contributors_start_ratio.csv`). Ví dụ `train/a44179f0bb03274d0528.json` (`n_area = 76`, `G25` dừng ở `1` lượt với `n = 2`) tăng vọt lên `52` (`S60`), `49` (`S65`), `48` (`S70`); ngược lại `train/3b224fcbe363a1880854.json` (`G25 = 28`) rơi về `0` do `ST` ở cả 4 cấu hình `S*`. Do đó, nếu loại `exclude_top5_abs`, `S70` trên `max_polygon` đảo từ `+82` xuống `-23` (`perm p = 0,664`); ngược lại, khi loại các ca dính supervisor timeout (`exclude_any_ST`, `N = 550`), `S70` tăng lên `+141` (`95% CI [-3, +307]`, `perm p = 0,089`), và trên cặp cùng CPU (`same_cpu_model`, `N = 127`) `S70` đạt `+72` (`95% CI [+3, +187]`, `perm p = 0,030`).
- **Theo split (`train / val / test`):** `S70` dương trên `test` của cả hai family (`+10` C, `+30` M) và `train` (`-1` C, `+74` M), nhưng âm trên `max_polygon val` (`-22`). Không có cấu hình `S*` nào thắng đồng thời cả 3 split trên `max_polygon`.

### 3.4. Kiểm chứng cơ chế `first_guess` và Sàn nhiễu giả-lặp (`Pseudo-Replicate Noise Floor`)

Từ [first_guess_reach.csv](49896316119/analysis_outputs/supplementary/first_guess_reach.csv), [noise_floor_pseudo_replicates.csv](49896316119/analysis_outputs/supplementary/noise_floor_pseudo_replicates.csv) và [start_ratio_split_by_first_guess.csv](49896316119/analysis_outputs/supplementary/start_ratio_split_by_first_guess.csv):

- **Tỷ lệ đạt `n >= first_guess` tăng đúng kỳ vọng:**
  - `concave`: `19,67%` (`G25`) → `30,42%` (`S75`) → `51,92%` (`S70`) → `73,08%` (`S65`) → `84,75%` (`S60`).
  - `max_polygon`: `30,73%` (`G25`) → `49,74%` (`S75`) → `80,07%` (`S70`) → `91,15%` (`S65`) → `92,84%` (`S60`).
  - Tuy nhiên, số bài chạy đủ `3` lượt (`attempts = 3`) ở `concave` giữ nguyên `1.188–1.190/1.200` và ở `max_polygon` giữ nguyên `497–504/600` (`attempts_1` chỉ `25–29` bài). Nghĩa là dù `G25` overshoot ở lần 1, cơ chế `n_next = floor(n * L / length)` vẫn đưa phần lớn các bài về vùng tối ưu trong lượt 2–3, khiến lợi thế của `start_ratio` nhỏ hơn nhiều so với kỳ vọng ban đầu.
- **Đo sàn nhiễu run-to-run qua các cặp cùng `first_guess`:** Trong `strip.py:164-165`, `start_ratio` chỉ tác động duy nhất lên `first_guess = max(greedy_start_n + 1, floor(start_ratio * n_area))`. Khi hai cấu hình `S*` tạo ra **cùng một `first_guess`** trên cùng một bài (`seed = 0` giống hệt nhau), mọi sai khác `Δn` chỉ đến từ biến thiên thời gian thực thi (time-bounded Sparrow + CPU khác nhau):
  - `concave` (`3.165` cặp cùng `first_guess`): tỷ lệ khác `n` là **`3,22%`** chung (`sd = 0,18`), nhưng tăng lên **`16,67%–18,00%`** ở nhóm `n_area >= 31`.
  - `max_polygon` (`1.021` cặp cùng `first_guess`): tỷ lệ khác `n` là **`6,95%`** (`sd = 0,76`, `max |Δn| = 9`).
  - Riêng khi so `S70 vs G25`, trên nhóm có `first_guess` giống nhau (`238` C, `77` M), `ΔΣn` gần `0` (`0` trên C, `-2` trên M); toàn bộ phần chênh `+22` (C) và `+135` (M, trên tập `greedy_known`) nằm ở nhóm có `first_guess` khác nhau, nhưng vẫn chưa đạt `p < 0,05` (`perm p = 0,178` C, `0,103` M).

---

## 4. Độ ổn định (Reliability), Profiling và Runtime + CPU Heterogeneity

Từ [reliability_summary.csv](49896316119/analysis_outputs/tables/reliability_summary.csv), [runtime_summary.csv](49896316119/analysis_outputs/tables/runtime_summary.csv), [hardware_summary.csv](49896316119/analysis_outputs/tables/hardware_summary.csv) và [runtime_delta_start_ratio.csv](49896316119/analysis_outputs/supplementary/runtime_delta_start_ratio.csv):

| Family | Config | `fallback` (`%`) | `ST` | `ST ∩ fb` | `clean_fb_attNone` | `solver_crashed` | `n = 0` | CLI Mean / P50 / P95 (s) | Same-CPU Mean / Med `Δrt` (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `concave` | `G25` | 85 (7,08%) | 0 | 0 | 0 | 0 | 0 | 91,83 / 93,24 / 95,05 | — |
| `concave` | `S60` | 87 (7,25%) | 0 | 0 | 0 | 0 | 0 | 91,80 / 93,34 / 95,06 | +0,1685 / +0,0400 |
| `concave` | `S65` | 96 (8,00%) | 0 | 0 | 0 | 0 | 0 | 91,82 / 93,24 / 95,08 | +0,0514 / +0,0304 |
| `concave` | `S70` | 94 (7,83%) | 0 | 0 | 0 | 0 | 0 | 91,89 / 93,19 / 95,00 | +0,0545 / -0,0365 |
| `concave` | `S75` | 89 (7,42%) | 0 | 0 | 0 | 0 | 0 | 91,87 / 93,21 / 95,10 | +0,3196 / +0,0152 |
| `max_polygon` | `G25` | 38 (6,33%) | 39 | 15 | 16 | 0 | 62 | 89,94 / 91,53 / 99,58 | — |
| `max_polygon` | `S60` | 40 (6,67%) | 40 | 13 | 19 | 0 | 67 | 89,94 / 91,55 / 99,58 | +0,0215 / +0,0007 |
| `max_polygon` | `S65` | 45 (7,50%) | 42 | 18 | 16 | 0 | 69 | 89,92 / 91,55 / 99,58 | +0,0144 / +0,0018 |
| `max_polygon` | `S70` | 36 (6,00%) | 41 | 13 | 18 | **1** | 64 | 89,94 / 91,61 / 99,58 | -0,0048 / +0,0001 |
| `max_polygon` | `S75` | **33 (5,50%)** | 41 | 14 | 13 | **1** | **60** | 89,84 / 91,48 / 99,58 | -0,0283 / +0,0034 |

- **Hạ `start_ratio` KHÔNG giải quyết được nút thắt `ST` / `n = 0` trên `max_polygon`:** Số ca `supervisor_timeout` giữ nguyên quanh `39–42` (`hợp = 61`, `giao = 20`, `all_zero = 48`), và cụm `13–19` ca thoát sạch (`ST = False`) với `fallback = True, attempts = None` vẫn xuất hiện ở mọi mức `start_ratio`. Điều này củng cố nhận định từ R02 rằng nguyên nhân nằm trước hoặc trong lần chạy `greedy_b` / khởi tạo `packSets`, không phụ thuộc `start_ratio`.
- **Runtime không đổi:** Chênh lệch trung vị thời gian trên cặp cùng CPU chỉ `< 0,04 s` trên `concave` và `< 0,004 s` trên `max_polygon` (vì Sparrow luôn dùng hết `time_budget`).
- **Phân bố CPU không đồng nhất giữa R01 (`G25`) và R03 (`S60–S75`):** `G25` (chạy ở R01) có `46,8%` (`concave`) và `44,7%` (`max_polygon`) chạy trên `Intel Xeon 6975P-C`; trong khi ở R03, `Intel Xeon 6975P-C` giảm còn `26%–30%` và `AMD EPYC 9V74`/`9V45` tăng lên `39%–46%`. Đây là lý do bắt buộc phải đối chiếu trên tập `same_cpu_model` trước khi kết luận.
- **Profiling fields còn thiếu:** 8 trường thời gian pha nội bộ (`input_validation_time_s`, `preprocessing_time_s`, `greedy_time_s`, `sparrow_preparation_time_s`, `sparrow_optimization_time_s`, `internal_checker_time_s`, `output_serialization_time_s`, `unattributed_time_s`) vẫn là `0/9.100` (`null`).

---

## 5. Phân tích 2 trường hợp `valid_despite_crash`

Trong R03 ghi nhận **2 trường hợp** `solver_crashed = True` nhưng `status = "ok"`, `valid = True`, `exit_code = 0` (`2/7.200 = 0,028%` số lượt mới R03; tính chung 3 vòng là `3/19.901 = 0,015%` gồm cả ca `A15` trong R01 đã chạy lại sạch ở R02). Dữ liệu chi tiết từ [valid_despite_crash_cases.csv](49896316119/analysis_outputs/supplementary/valid_despite_crash_cases.csv) và [valid_despite_crash_records.json](49896316119/analysis_outputs/supplementary/valid_despite_crash_records.json):

| Trường hợp | Config / Round | Input (`max_polygon`) | `n / n_area` | `fallback` | `ST` | `att` / `gr` / `sp` | Runtime (s) | CPU | Kết quả trên 10 config còn lại |
| --- | --- | --- | --- | --- | --- | --- | ---: | --- | --- |
| **Ca 1 (R03)** | `S70` (R03) | `test/f64bae3391aa2cf7c616.json` | `6 / 8` | `False` | `False` | `3 / 0 / 6` | 94,30 | `AMD EPYC 9V74` | `6` ở cả 9 config (`A*, G25, T2, T4, S60, S65, S75`); `T1 = 0` |
| **Ca 2 (R03)** | `S75` (R03) | `test/152f09db3dbf14b3259f.json` | `0 / 5` | `True` | `False` | `1 / 0 / None` | 95,85 | `AMD EPYC 9V45` | `0` ở toàn bộ 11/11 config (nhiều config bị `ST`) |
| *Đối chiếu R01* | *`A15` (R01, đã rerun sạch ở R02)* | *`test/a9833b630e6fa2e4f6f0.json`* | *`10 / 15`* | *`False`* | *`False`* | *`3 / 0 / 10`* | *93,61* | *`Xeon 6975P-C`* | *R02 chạy lại sạch: `n = 10, crash = False, 92,33 s`* |

- **Cơ chế đã xác minh từ mã nguồn (`nesting_core/supervise.py:113-134`, `nesting_core/worker.py:48-63, 103-115`, `tools/tune/limits_runner.py:42, 527`, `tools/tune/limits_planner.py:63`):**
  1. Trong quá trình chạy, `BestSaver.offer()` lưu nguyên tử (`best.tmp` → `os.replace`) mọi nghiệm đã qua checker (`n = 6` của `S70` từ `source="strategy"`, và `n = 0` của `S75` từ `source="fallback"`).
  2. Khi worker thoát với mã khác `0` trước `hard_end` (`killed = False, proc.returncode != 0`), `supervise.py` đọc lại `best.json`, ghi log `"solver crashed, saved layout used"` và trả `EXIT_OK (0)`.
  3. `limits_runner.py` phát hiện chuỗi `"solver crashed"` trong stderr và đánh dấu `solver_crashed = True` dù `valid = True`.
  4. `limits_planner.py:63` tự động **loại** các bản ghi `solver_crashed = True` khỏi pool tái sử dụng (`load_reusable_results`), nên nếu R04 import R03 và giữ `S70`, đúng `1` task `S70 | test/f64bae3391aa2cf7c616.json` sẽ được tự động chạy lại sạch.
- **Tác động lên chất lượng R03:** Bằng `0` (cả `n = 6` và `n = 0` đều trùng khớp 100% với các cấu hình không crash trên cùng input).
- **Giới hạn chưa xác minh:** Cả 3 ca crash qua 3 vòng đều rơi vào `max_polygon` tại `93,61–95,85 s` (phù hợp với giả thuyết sự cố khi dọn dẹp daemon thread `_packWithin` lúc worker thoát), nhưng `raw_results.jsonl` không lưu `worker_returncode` hay traceback stderr nên chưa thể quy kết lỗi chính xác nếu không bổ sung logging.

---

## 6. Phân tích tích lũy R01 + R02 + R03 & Mức độ hội tụ sau 3 vòng

### 6.1. Bảng tổng hợp 11 cấu hình trên Common Cohort (`100%` hợp lệ ở cả 11 cấu hình)

Từ [cumulative_config_summary.csv](49896316119/analysis_outputs/supplementary/cumulative_config_summary.csv) và [cumulative_paired_vs_G25.csv](49896316119/analysis_outputs/supplementary/cumulative_paired_vs_G25.csv):

| Family | Config (Vòng) | Thay đổi so với `G25` | Total `n` | `ΔΣn` vs `G25` | 95% Boot CI | Mean PR | Norm Score | Total `WA` (M mm²) | `n = 0` | `ST` |
| --- | --- | --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| `concave` | `T1` (R02) | `tries=1` | 6.788 | -12.946 | [-13.826, -12.068] | 28,13% | 22,15% | 7.956,27 | 442 | 0 |
| `concave` | `T2` (R02) | `tries=2` | 16.892 | -2.842 | [-3.291, -2.421] | 55,47% | 55,12% | 5.117,83 | 14 | 0 |
| `concave` | `A15` (R01) | `angle_step=15` | 19.144 | -590 | [-662, -518] | 63,81% | 62,47% | 4.248,05 | 0 | 0 |
| `concave` | `A30` (R01) | `angle_step=30` | 19.268 | -466 | [-527, -404] | 63,78% | 62,87% | 4.249,58 | 0 | 0 |
| `concave` | `A45` (R01) | `angle_step=45` | 19.399 | -335 | [-386, -284] | 63,81% | 63,30% | 4.243,68 | 0 | 0 |
| `concave` | `T4` (R02) | `tries=4` | 19.647 | -87 | [-114, -59] | 63,91% | 64,11% | 4.229,17 | 0 | 0 |
| `concave` | `S60` (R03) | `start_ratio=0.60` | 19.728 | -6 | [-32, +20] | 64,11% | 64,38% | 4.208,89 | 0 | 0 |
| `concave` | `G25` (R01) | *baseline* | 19.734 | 0 | — | 64,10% | 64,40% | 4.209,86 | 0 | 0 |
| `concave` | `S75` (R03) | `start_ratio=0.75` | 19.734 | 0 | [-26, +26] | 64,10% | 64,40% | 4.209,00 | 0 | 0 |
| `concave` | `S70` (R03) | `start_ratio=0.70` | 19.756 | +22 | [-9, +52] | **64,16%** | **64,47%** | **4.202,77** | 0 | 0 |
| `concave` | **`S65` (R03)** | `start_ratio=0.65` | **19.757** | **+23** | [-2, +48] | 64,13% | **64,47%** | 4.205,32 | 0 | 0 |
| `max_polygon` | `T1` (R02) | `tries=1` | 769 | -8.777 | [-9.516, -8.054] | 6,73% | 4,98% | 5.059,85 | 460 | 41 |
| `max_polygon` | `T2` (R02) | `tries=2` | 6.664 | -2.882 | [-3.481, -2.321] | 49,92% | 43,16% | 2.900,33 | 87 | 38 |
| `max_polygon` | `A15` (R01) | `angle_step=15` | 8.991 | -555 | [-744, -389] | 61,11% | 58,22% | 2.312,91 | 71 | 45 |
| `max_polygon` | `A30` (R01) | `angle_step=30` | 9.079 | -467 | [-658, -302] | 61,37% | 58,79% | 2.298,07 | 72 | 43 |
| `max_polygon` | `A45` (R01) | `angle_step=45` | 9.310 | -236 | [-404, -70] | 62,46% | 60,29% | 2.242,53 | 63 | 45 |
| `max_polygon` | `T4` (R02) | `tries=4` | 9.356 | -190 | [-396, -2] | 61,77% | 60,59% | 2.275,20 | 68 | 43 |
| `max_polygon` | `S65` (R03) | `start_ratio=0.65` | 9.504 | -42 | [-261, +173] | 62,58% | 61,55% | 2.233,38 | 69 | 42 |
| `max_polygon` | `S75` (R03) | `start_ratio=0.75` | 9.529 | -17 | [-189, +144] | **63,24%** | 61,71% | **2.200,06** | **60** | 41 |
| `max_polygon` | `G25` (R01) | *baseline* | 9.546 | 0 | — | 63,13% | 61,82% | 2.204,17 | 62 | 39 |
| `max_polygon` | `S60` (R03) | `start_ratio=0.60` | 9.560 | +14 | [-165, +205] | 62,53% | 61,91% | 2.231,40 | 67 | 40 |
| `max_polygon` | **`S70` (R03)** | `start_ratio=0.70` | **9.628** | **+82** | [-85, +262] | 63,03% | **62,35%** | 2.208,14 | 64 | 41 |

### 6.2. Mức độ hội tụ sau 3 vòng & Oracle tích lũy

Từ [convergence_by_round.csv](49896316119/analysis_outputs/supplementary/convergence_by_round.csv) và [cumulative_oracle.csv](49896316119/analysis_outputs/supplementary/cumulative_oracle.csv):

| Vòng (Tham số) | Tasks mới | `concave` (Ứng viên tốt nhất vs `G25`) | `max_polygon` (Ứng viên tốt nhất vs `G25`) | Cấu hình dẫn đầu vòng |
| --- | ---: | --- | --- | --- |
| **R01 (`angle_step`)** | 7.300 | `A45`: `-335` (`-1,70%`, `p = 5e-5`) | `A45`: `-236` (`-2,47%`, `p = 0,004`) | `G25` (C & M) |
| **R02 (`tries` @ 90°)** | 5.401 | `T4`: `-87` (`-0,44%`, `p = 5e-5`) | `T4`: `-190` (`-1,99%`, `p = 0,059`) | `G25` (C & M) |
| **R03 (`start_ratio`)** | 7.200 | `S65`: `+23` (`+0,12%`, `p = 0,090`) · `S70`: `+22` | `S70`: `+82` (`+0,86%`, `p = 0,376`) | `S65` (C) / `S70` (M) |

- **Đánh giá hội tụ:** Việc quét đơn biến quanh `G25` trên 3 trục `(angle_step, tries, start_ratio)` **đã chạm vùng tiệm cận (plateau)** quanh `G25` / `S70`. Mức tăng cực đại tìm được qua `19.901` lượt chạy chỉ là `+0,12%` (`concave`) và `+0,86%` (`max_polygon`) — nhỏ hơn hoặc tương đương biên độ nhiễu đơn seed. Tiếp tục vi chỉnh `start_ratio` (như `0,68` hay `0,72`) hoặc mở rộng `angle_step` / `tries` đơn lẻ gần như chắc chắn không tạo thêm bước nhảy có ý nghĩa.
- **Oracle tích lũy (cận trên hồi cứu, KHÔNG phải selector triển khai được):**
  - `concave` (11 cấu hình): `20.032` (`+275` / `+1,39%` so với `S65`), rải rất đều (`top6 = 5,1%`), phản ánh một phần hiệu ứng lấy `max` qua 11 lần chạy có nhiễu (`pair` tốt nhất là `A15+S70 = 19.848`).
  - `max_polygon` (11 cấu hình): `9.961` (`+333` / `+3,46%` so với `S70`), nhưng **`45,05%` mức tăng tập trung vào đúng 6 bài** có biến động hai trạng thái `0 ↔ >0` (`pair` tốt nhất là `G25+S70 = 9.782`).

---

## 7. Bộ tham số tốt nhất hiện tại cho từng nhóm dataset

| Nhóm dataset | Cấu hình dẫn đầu (Point Estimate) | Cấu hình ổn định đã kiểm chứng (95% CI) | Chênh lệch & Nhận xét quyết định |
| --- | --- | --- | --- |
| **`concave` (1.200)** | **`S65`** (`total_n = 19.757`, `WA = 4.205,3M`) hoặc **`S70`** (`19.756`, `WA = 4.202,8M` thấp nhất) | `G25` (`19.734`) | `S65` và `S70` gần như đồng hạng (`Δn = 1`); `S70` lợi hơn về `mean_PR` và `WA`. |
| **`max_polygon` (600)** | **`S70`** (`total_n = 9.628`, `+82` vs `G25`) | `G25` (`9.546`) | `S70` dẫn rõ nhất về `total_n`, nhưng `95% CI [-85, +262]` cắt `0` và phụ thuộc nhiều vào ca cực trị. |
| **`oversize` (100)** | **`G25` / mọi cấu hình `strip`** (`100/100` rỗng `n = 0`, `0,10 s`) | `G25` | `supervise.py:79-91` xử lý ngay ở tầng giám sát độc lập với tham số `strip`. |
| **Cấu hình đơn nhất toàn cục** | **`S70`** (`angle_step=90, tries=3, start_ratio=0.70, prebuffer=True, b_frac=0.02, sp_expl_frac=0.9`) | **`G25`** (Baseline trong `configs/final_config.json`) | **Chưa cập nhật `configs/final_config.json` sang `S70`** cho tới khi kiểm chứng đa seed xác nhận lợi thế trước nhiễu run-to-run. |

---

## 8. Tương tác tham số đã kiểm chứng vs chưa kiểm chứng

| Nhóm | Trục / Tổ hợp tham số | Trạng thái | Bằng chứng thực nghiệm |
| --- | --- | --- | --- |
| **Đã kiểm chứng (đơn biến quanh `G25`)** | `angle_step ∈ {90, 45, 30, 15}` (`tries=3, start_ratio=0.80`) | Đã đo (R01) | `90°` tối ưu toàn cục; giảm góc làm mất `-1,70% → -2,99%` (C) và `-2,47% → -5,81%` (M); ngoại lệ duy nhất `C [6, 160)` (`A15 +37`). |
| **Đã kiểm chứng (đơn biến quanh `G25`)** | `tries ∈ {1, 2, 3, 4}` (`angle_step=90, start_ratio=0.80`) | Đã đo (R02) | Đỉnh rõ rệt tại `tries = 3`; `T1` và `T2` sụp đổ nặng do overshoot lần 1 + `OVER_SAFETY = 0,6`; `T4` giảm nhẹ (`-0,44%` C, `-1,99%` M). |
| **Đã kiểm chứng (đơn biến quanh `G25`)** | `start_ratio ∈ {0.60, 0.65, 0.70, 0.75, 0.80}` (`angle_step=90, tries=3`) | Đã đo (R03) | Tác động phẳng trên `concave` (đỉnh nhẹ `0,65–0,70`: `+23`/`+22`), đỉnh điểm ước lượng tại `0,70` trên `max_polygon` (`+82`), nhưng chưa qua ngưỡng ý nghĩa 95% trên 1 seed. |
| **CHƯA kiểm chứng** | **`start_ratio × tries`** (vd. `start_ratio=0.70, tries=2`) | Chưa chạy | R02 chỉ ra `T2` thắng `G25 +63` trên `478` bài `M` không collapse; R03 chứng minh `S70` tăng reachability lên `80,1%` trên `M`. Nhưng chưa chạy trực tiếp `S70T2` nên **không được suy diễn**. |
| **CHƯA kiểm chứng** | **`sp_expl_frac` & `start_ratio × sp_expl_frac`** | Chưa chạy trên `HKT-Limits-10000-v1` | Hiện cố định `0,9` (chỉ `10% ≈ 3 s` cho compression). Chưa biết nén sâu hơn (`0,6–0,8`) có giúp thêm trên nền `S70` hay không. |
| **CHƯA kiểm chứng** | `angle_step × tries`, `angle_step × start_ratio` | Chưa chạy | Không thể ngoại suy từ R01 + R02/R03. |
| **CHƯA kiểm chứng** | `b_frac = 0.0` (đặc biệt trên `max_polygon`), `sp_poly_simpl_tolerance`, `sp_nc_*`, `seed != 0`, `time_budget != 100 s` | Chưa chạy | Đều nằm ngoài phạm vi 3 vòng đã chạy. |

---

## 9. Kết luận đủ bằng chứng vs Chưa đủ bằng chứng thực nghiệm

### A. Kết luận CÓ ĐỦ bằng chứng thực nghiệm
1. Trên `G25`, **không có cấu hình nào trong 6 ứng viên góc/lượt của R01–R02** (`A45, A30, A15, T1, T2, T4`) vượt được `G25` ở cấp độ family.
2. Hạ `start_ratio` về `0,65–0,70` làm tăng vọt tỷ lệ bài đạt `n >= first_guess` (`19,7% → 73,1%/51,9%` trên `concave`; `30,7% → 91,2%/80,1%` trên `max_polygon`) mà **không** làm tăng `solver_runtime_s` và **không** phát sinh `outer_timeout` hay nghiệm `invalid`.
3. `start_ratio` **không** giải quyết được nhóm `~40` ca `supervisor_timeout` và `~48–69` ca `n = 0` trên `max_polygon`.
4. `oversize` (`100/100`) đạt độ chính xác tuyệt đối ở cả R01–R03; cơ chế phục hồi `BestSaver` xử lý an toàn `2/7.200` ca `valid_despite_crash` trong R03 mà không làm sai lệch bảng xếp hạng chất lượng.
5. Sai khác do nhiễu run-to-run (cùng `first_guess`, cùng `seed = 0`, khác CPU/dao động thời gian) có biên độ thực tế đáng kể (`3,22%` cặp khác `n` trên `concave`, `6,95%` trên `max_polygon`, `sd = 0,76`).

### B. Kết luận CHƯA ĐỦ bằng chứng thực nghiệm (không được suy diễn)
1. **Chưa chứng minh được `S70` hay `S65` thắng `G25` bền vững qua nhiều seed:** Toàn bộ R01–R03 mới chạy **1 seed (`0`)** và **1 ngân sách (`100 s`)**; mọi 95% CI của `R03` đều chứa `0`.
2. **Chưa chứng minh được hiệu quả của `tries = 2` khi kết hợp `start_ratio = 0.70` (`S70T2`)**, cũng như tác động của `sp_expl_frac < 0.9` trên `HKT-Limits-10000-v1`.
3. **Chưa xác định được nguyên nhân gốc rễ** của 2 ca `valid_despite_crash` ở R03 (và 1 ca ở R01) cũng như `13–19` ca `(ST=False, fallback=True, attempts=None)` trên `max_polygon`, do `8` trường thời gian pha nội bộ đang là `null` và `raw_results.jsonl` chưa lưu worker `returncode`/traceback.
4. **Chưa kiểm soát hoàn toàn chênh lệch tốc độ giữa 7 CPU model** (dù kiểm tra `same_cpu_model` giữ nguyên xu hướng dẫn đầu của `S70`).
