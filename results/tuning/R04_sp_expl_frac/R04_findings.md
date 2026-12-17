# R04 · Ảnh hưởng của `sp_expl_frac`, Tương tác `S70T2` & Phân tích tích lũy 4 vòng (`R01–R04`)

## 1. Executive summary & Thứ tự ưu tiên metric Hackathon

Theo quy định đánh giá bài toán IT Hackathon 2026:
1. **Tính hợp lệ & tuân thủ ràng buộc (Điều kiện tiên quyết):** `valid == True` (không chồng lấn, khe cắt ≥ 1 mm, nằm trọn trong tấm vải `6000 × 1500 mm`) và hoàn tất trong giới hạn thời gian (`100 s` budget benchmark / `120 s` contest limit).
2. **Chất lượng nghiệm trên từng bài toán & trên tập dữ liệu:** Tối đa hóa số bộ chi tiết hoàn chỉnh `n` (tương đương tối thiểu hóa diện tích vải thừa `WA = fabric_area - n * set_area` trên từng bài). Khi tổng hợp theo từng family độc lập trên cùng tập giao hợp lệ (**common cohort**), xét đồng thời `total_n` / `normalized_score = Σn / Σn_area` (trọng số theo số bộ) và `total_WA` / `total_utilization_ratio` / `mean_packing_ratio` (trọng số theo diện tích).
3. **Thời gian chạy (`solver_runtime_s`):** Đóng vai trò ràng buộc ngân sách và tiêu chí phụ khi chất lượng hòa nhau.

**Kết luận chính sau R04 (`sp_expl_frac ∈ {0.6, 0.7, 0.8, 0.9}` trên nền `S70` + nhánh tương tác `S70T2`, `seed = 0`, `time_budget = 100 s`):**

- **Lần đầu tiên sau 4 vòng có cấu hình vượt `G25` đồng thời trên cả `total_n`, `mean_packing_ratio` và `total_WA` ở CẢ HAI family, và lần đầu có 95% Boot CI hoàn toàn dương trên `concave`:**
  - Trên `concave` (`N = 1.200`, lát cắt đơn biến sạch `sp_expl_frac` với `is_confounded = False`): Giảm `sp_expl_frac` (tăng thời gian pha compression từ `10%` lên `20%–40%`) **giảm đơn điệu `Total WA`** (`4.202,77M → 4.199,06M → 4.192,79M → 4.189,99M mm²`) và **tăng đơn điệu `Mean PR`** (`64,16% → 64,20% → 64,26% → 64,29%`). Cả 3 nhánh `S70E*` đều thắng `G25` có `95% CI > 0`: **`S70E60`** dẫn đầu (`19.781`, `+47` bộ, `+0,24%`, `95% CI [+20, +74]`, `perm p = 0,0011`, `ΔWA = -19,87M mm²`), theo sau là `S70E80` (`+36`, `[+10, +62]`, `perm p = 0,0086`) và `S70E70` (`+31`, `[+4, +58]`, `perm p = 0,0270`).
  - Trên `max_polygon` (`N = 600`): **`S70E70`** (`start_ratio = 0.70, sp_expl_frac = 0.70`) đạt đỉnh toàn bảng `R01–R04` (`9.683` bộ, `+137` vs `G25` / `+1,44%`, `ΔWA = -25,88M mm²`; `+55` vs `S70`, `ΔWA = -29,86M mm²`), đồng thời có `n = 0` (`60`) và `fallback_used` (`31/600 = 5,17%`) thấp nhất vòng. Khác với `S70` (đảo chiều từ `+82` xuống `-23` khi bỏ 5 cặp cực trị), **`S70E70 vs G25` giữ nguyên chiều dương mạnh khi cắt outlier** (`trim5 = +83`), trên tập không timeout (`exclude_any_ST = +164`, `perm p = 0,0859`), trên `same_cpu_model` (`+47/146`, `perm p = 0,0971`), và dương ở cả `train` (`+83`) lẫn `test` (`+69`). Tuy nhiên `95% CI` tổng thể trên `1` seed vẫn cắt `0` (`[-56, +344]`, `perm p = 0,1938`).
- **Tương tác 2 chiều `S70T2` (`start_ratio = 0.70, tries = 2`):** Giảm hơn một nửa thiệt hại so với `T2` (`-1.277` vs `-2.842` trên `concave`; `-452` vs `-2.882` trên `max_polygon`), nhưng **vẫn sụp đổ nặng** do `106` ca collapse trên `concave` (`-1.315` vs `S70`) và `36` ca collapse trên `max_polygon` (`-508` vs `S70`). Loại `S70T2` khỏi ứng viên đơn cấu hình toàn cục.
- **Khuyến nghị trạng thái cấu hình:** **`S70E70`** là ứng viên toàn cục mạnh nhất sau `4` vòng (`27.102` lượt thực thi), nhưng **chưa sửa `configs/final_config.json`** (`G25`) cho tới khi vòng `R05` kiểm chứng đa seed (`seed ∈ {1, 2}`) xác nhận thắng lợi bền vững trước nhiễu run-to-run.

[Xem đề xuất R05](R05_proposal.md) · [Đánh giá chuẩn R04](50005736808/evaluation.md) · [13 bảng chuẩn](50005736808/analysis_outputs/tables/) · [10 biểu đồ chuẩn](50005736808/analysis_outputs/figures/) · [Bảng & biểu đồ bổ sung](50005736808/analysis_outputs/supplementary/) · [Báo cáo R03](../R03_start_ratio/R03_findings.md)

---

## 2. Data integrity, provenance & kế toán tích lũy không double-count (`R01–R04`)

Kiểm tra `--validate-only --require-complete` và chạy phân tích chính thức trên [50005736808](50005736808/) đạt `EXIT = 0` (`provisional = False`, `13` bảng CSV, `10` biểu đồ PNG qua venv phân tích riêng; `pyproject.toml`, `uv.lock`, `configs/final_config.json` giữ nguyên hoàn toàn, `solver_fingerprint = 4de2633de3dc6a489c30d23a8d530419d813d47c525e22eb4cfba299fdf0af30` không đổi) ([evaluation.md](50005736808/evaluation.md), [data_quality.csv](50005736808/analysis_outputs/tables/data_quality.csv)):

- **Coverage & Integrity R04:** `10.900 / 10.900` tasks hoàn tất (`coverage_complete = True`, `provenance_compatible = True`, `integrity_passed = True`), `0` missing, `0` unexpected, `0` duplicates collapsed, `0` conflicts, `0` incompatible, `0` excluded, `0` metric consistency errors, `0` `metadata_n_area_mismatch`, `0` invalid, `0` `outer_timeout`, `0` `over_budget`, **`0` `solver_crashed`** (`valid_despite_crash = 0`).
- **Cross-validation 6 artifact gốc:** `6/6 MATCHED` (`coverage.json`, `summary.csv`, `diagnostic_results.csv`, `paired_comparisons.json`, `oversize_report.json`, `profiling_summary.csv`).
- **Kiểm soát confounding trong phân tích chuẩn vs phân tích bổ sung:** Vì `R04` chứa cả `G25` (khác `start_ratio = 0.8`) và `S70T2` (khác `tries = 2`), bảng `parameter_sensitivity.csv` của `analyze_limits` trên toàn bộ 6 cấu hình tự động gắn cờ `is_confounded = True`. Để giữ nguyên chuẩn khoa học, báo cáo này tách riêng **Lát cắt 1** (`{S70, S70E80, S70E70, S70E60}`, `is_confounded = False`) và **Lát cắt 2** (`S70T2`) trong [sp_expl_frac_clean_slice.csv](50005736808/analysis_outputs/supplementary/sp_expl_frac_clean_slice.csv) và [s70t2_interaction_analysis.csv](50005736808/analysis_outputs/supplementary/s70t2_interaction_analysis.csv).
- **Nhóm `oversize` ([oversize_validation.csv](50005736808/analysis_outputs/tables/oversize_validation.csv)):** `G25` đạt `100/100` hợp lệ rỗng (`n = 0`, `utilization = 0`, `WA = 9.000.000 mm²`/bài, median CLI runtime `0,1004 s`), tách riêng khỏi bảng xếp hạng.
- **Kế toán tích lũy không double-count across R01–R04 ([provenance_by_config.csv](50005736808/analysis_outputs/supplementary/provenance_by_config.csv), [reuse_consistency.csv](50005736808/analysis_outputs/supplementary/reuse_consistency.csv)):**
  - Tổng cộng qua 4 vòng có **`27.102`** lần thực thi mới độc lập trên **15 cấu hình**:
    - **R01 (`49613561629`, attempt 1/2):** `7.300` tasks (`G25`: `1.900`, `A45`: `1.800`, `A30`: `1.800`, `A15`: `1.800`).
    - **R02 (`49765297420`, attempt 1):** `5.401` tasks mới (`T1`: `1.800`, `T2`: `1.800`, `T4`: `1.800`, cộng `1` rerun sạch `A15`) + `7.299` reused = `12.700`.
    - **R03 (`49896316119`, attempt 1):** `7.200` tasks mới (`S60`: `1.800`, `S65`: `1.800`, `S70`: `1.800`, `S75`: `1.800`) + `1.900` reused = `9.100`.
    - **R04 (`50005736808`, attempt 1):** `7.201` tasks mới (`S70E80`: `1.800`, `S70E70`: `1.800`, `S70E60`: `1.800`, `S70T2`: `1.800`, cộng `1` rerun sạch `S70 | test/f64bae3391aa2cf7c616.json`) + `3.699` reused (`1.900` `G25` + `1.799` `S70`) = `10.900`.
  - Kiểm tra 1-1 trên [reuse_consistency.csv](50005736808/analysis_outputs/supplementary/reuse_consistency.csv) xác nhận `0` sai khác về `n` và `task_id` giữa R04 và R03; riêng ca rerun `S70 | test/f64bae3391aa2cf7c616.json` đổi cờ `solver_crashed: True → False` và giữ nguyên `n = 6`. Script phân tích bổ sung xác nhận `"input_hashes_unchanged": true`.

---

## 3. Lát cắt 1 — Ảnh hưởng đơn biến sạch của `sp_expl_frac` trên nền `S70` (`is_confounded = False`)

### 3.1. Bảng chất lượng Common Cohort & Paired Comparisons (`{S70, S70E80, S70E70, S70E60}`)

Từ [sp_expl_frac_clean_slice.csv](50005736808/analysis_outputs/supplementary/sp_expl_frac_clean_slice.csv) và [cumulative_paired_vs_G25.csv](50005736808/analysis_outputs/supplementary/cumulative_paired_vs_G25.csv):

| Family | Config (`sp_expl_frac`) | Total `n` | Norm Score | Mean PR | Total `WA` (M mm²) | `ΔΣn` vs `S70` (95% CI, `perm p`) | `ΔWA` vs `S70` | `ΔΣn` vs `G25` (95% CI, `perm p`) | `ΔWA` vs `G25` |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | --- | ---: |
| `concave` | **`S70E60` (0.6)** | **19.781** | **64,55%** | **64,29%** | **4.189,99** | **+25** ([-4, +55], `0,110`) | **-12,79M** | **+47** ([+20, +74], **`0,0011`**) | **-19,87M** |
| `concave` | `S70E70` (0.7) | 19.765 | 64,50% | 64,26% | 4.192,79 | +9 ([-21, +40], `0,605`) | -9,98M | +31 ([+4, +58], `0,0270`) | -17,07M |
| `concave` | `S70E80` (0.8) | 19.770 | 64,51% | 64,20% | 4.199,06 | +14 ([-14, +43], `0,373`) | -3,72M | +36 ([+10, +62], `0,0086`) | -10,80M |
| `concave` | `S70` (0.9) | 19.756 | 64,47% | 64,16% | 4.202,77 | 0 (ref) | 0 | +22 ([-9, +52], `0,1792`) | -7,09M |
| `max_polygon` | `S70E60` (0.6) | 9.540 | 61,78% | 62,76% | 2.218,83 | -88 ([-269, +67], `0,321`) | +10,69M | -6 ([-172, +148], `0,9504`) | +14,67M |
| `max_polygon` | **`S70E70` (0.7)** | **9.683** | **62,71%** | **63,60%** | **2.178,28** | **+55** ([-106, +210], `0,517`) | **-29,86M** | **+137** ([-56, +344], `0,1938`) | **-25,88M** |
| `max_polygon` | `S70E80` (0.8) | 9.536 | 61,75% | 63,00% | 2.209,32 | -92 ([-245, +40], `0,220`) | +1,18M | -10 ([-214, +196], `0,9328`) | +5,16M |
| `max_polygon` | `S70` (0.9) | 9.628 | 62,35% | 63,03% | 2.208,14 | 0 (ref) | 0 | +82 ([-85, +263], `0,3731`) | +3,98M |

![Đường cong đơn biến sp_expl_frac](50005736808/analysis_outputs/supplementary/sp_expl_frac_curve.png)

### 3.2. Phân tầng theo độ phức tạp, `mean_PR`, `split` và độ bền vững ngoại lệ

Từ [sp_expl_frac_by_complexity_and_split.csv](50005736808/analysis_outputs/supplementary/sp_expl_frac_by_complexity_and_split.csv), [robustness_r04.csv](50005736808/analysis_outputs/supplementary/robustness_r04.csv) và [top_contributors_r04.csv](50005736808/analysis_outputs/supplementary/top_contributors_r04.csv):

- **Trên `concave`:**
  - Kéo dài pha compression giúp nén thêm các bố cục có lượng chi tiết trung bình–lớn: ở bin `[427, 961)` (`N = 299`), `S70E60` thắng `G25` tới `+35` (`ΔWA = -11,71M`), `S70E70` thắng `+24` (`-6,82M`), `S70E80` thắng `+21`, trong khi `S70` chỉ `+9`. Ở bin nhỏ nhất `[6, 160)`, `S70E70` hòa `0` (`ΔWA = -1,80M`) còn `S70` bị `-5`.
  - Theo tầng mật độ `mean_PR`, cả `S70E70` và `S70E60` thắng rõ nhất ở vùng `[0,55, 0,65)` (`+17` và `+20`) và `[0,65, 0,75)` (`+10` và `+22`), không thua ở vùng `>= 0,75` (`S70E60 = 0`, `S70E70 = -4`).
  - **Độ bền vững (`S70E70 vs G25`):** Dương ở cả 3 split (`train +14`, `val +3`, `test +14` `p = 0,0123`), giữ vững khi loại top-5 cực trị (`trim5 = +32`, `95% CI [+8, +57]`, `perm p = 0,0129`) và trên `same_cpu_model` (`+8/251`). `S70E60 vs G25` cũng bền vững (`trim5 = +41`, `perm p = 0,0026`; dương cả 3 split: `+28 / +6 / +13`).
- **Trên `max_polygon`:**
  - Tại sao `S70E70` (`0.7`) tạo đỉnh rõ rệt trong khi `S70E60` (`0.6`) và `S70E80` (`0.8`) sụt lại ngang `G25`? Phân rã complexity cho thấy ở 2 bin nhiều mảnh nhất `[760, 1560)` (`N = 155`) và `[1560, 3200]` (`N = 152`), `S70E70` đạt **`+101`** (`ΔWA = -32,77M`) và **`+62`** (`ΔWA = -8,30M`) — cộng gộp `+163` bộ; ngược lại `S70E60` mất `-43` ở bin `[1560, 3200]` vì `60%` exploration không đủ thời gian tìm cấu trúc đặt cho đa giác lớn nhiều đỉnh, còn `S70E80` mất `-44` ở `[1560, 3200]`.
  - **Độ bền vững (`S70E70 vs G25`):** Không bị phụ thuộc vào 1–5 ca ngoại lệ như `S70` (`S70` tụt từ `+82` xuống `-23` khi bỏ top-5). Cụ thể: `exclude_top1_abs = +87`, `exclude_top3_abs = +88`, `exclude_top5_abs = +83` (`ΔWA = -19,72M`); `exclude_any_ST = +164` (`95% CI [-16, +355]`, `perm p = 0,0859`, `ΔWA = -38,14M`); `exclude_any_n0 = +108`; `same_cpu_model = +47/146` (`95% CI [+3, +112]`, `perm p = 0,0971`); dương mạnh trên `train` (`+83`) và `test` (`+69`, `95% CI [+1, +172]`, `perm p = 0,0995`), chỉ âm nhẹ ở `val` (`-15`). Khi so trực tiếp với `S70`, `S70E70` thắng trên cả 3 split (`train +9`, `val +7`, `test +39`) và `trim5 = +45`.

---

## 4. Lát cắt 2 — Kiểm chứng tương tác 2 chiều `S70T2` (`start_ratio = 0.70, tries = 2`)

Từ [s70t2_interaction_analysis.csv](50005736808/analysis_outputs/supplementary/s70t2_interaction_analysis.csv):

| Family | Cấu hình | `start_ratio` | `tries` | Total `n` | `ΔΣn` vs `G25` | `n = 0` | Ca collapse (vs `tries=3` cùng `sr`) | Tổng mất nhóm collapse | `ΔΣn` nhóm non-collapse (vs `tries=3`) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `concave` | `G25` | 0.80 | 3 | 19.734 | 0 | 0 | — | — | — |
| `concave` | `T2` (R02) | 0.80 | 2 | 16.892 | -2.842 | 14 | 244 | -2.814 | -28 |
| `concave` | `S70` | 0.70 | 3 | 19.756 | +22 | 0 | — | — | — |
| `concave` | `S70T2` (R04) | 0.70 | 2 | 18.457 | -1.277 | 6 | **106** | **-1.315** | **+16** (`+51` vs `G25`) |
| `max_polygon` | `G25` | 0.80 | 3 | 9.546 | 0 | 62 | — | — | — |
| `max_polygon` | `T2` (R02) | 0.80 | 2 | 6.664 | -2.882 | 87 | 151 | -3.042 | +160 |
| `max_polygon` | `S70` | 0.70 | 3 | 9.628 | +82 | 64 | — | — | — |
| `max_polygon` | `S70T2` (R04) | 0.70 | 2 | 9.094 | -452 | 72 | **36** | **-508** | -26 (`+112` vs `G25`) |

![Tương tác 2x2 start_ratio x tries](50005736808/analysis_outputs/supplementary/s70t2_2x2_interaction.png)

- **Kết luận cơ chế:** Giảm `start_ratio` từ `0.80` xuống `0.70` đã cắt giảm hơn một nửa số ca collapse (`244 → 106` trên `concave`, `151 → 36` trên `max_polygon`) và thiệt hại tổng (`-2.842 → -1.277` C; `-2.882 → -452` M). Tuy nhiên `start_ratio = 0.70` **không triệt tiêu được hoàn toàn overshoot ở lần thử 1** trên các bài có packing ratio khả thi thực tế `< 0.70` (`~42%` bài `concave` và `~20%` bài `max_polygon` vẫn chưa đạt `first_guess`). Khi lần 1 lố nhẹ mà chỉ còn `1` lượt cuối áp dụng `OVER_SAFETY = 0.6` (`strip.py:95, 176`), nghiệm rơi thẳng xuống `0,6 × n_1` gây sụp đổ nặng.
- **Giá trị tham khảo:** Trên nhóm không collapse, `S70T2` thắng `G25` (`+51` C, `+112` M) và dẫn đầu số bài `unique_best` trong R04 (`59` C, `24` M). Điều này chứng minh `tries = 2` (~47 s/lượt) có tiềm năng **nhưng chỉ khả thi sau khi sửa code nâng `OVER_SAFETY` trên lần thử cuối**, không thể dùng trực tiếp ở cấu hình hiện tại.

---

## 5. Độ ổn định (Reliability), `n = 0` transitions, Profiling và Runtime + CPU Heterogeneity

Từ [reliability_st_overlap_r04.csv](50005736808/analysis_outputs/supplementary/reliability_st_overlap_r04.csv), [zero_transitions_r04.csv](50005736808/analysis_outputs/supplementary/zero_transitions_r04.csv), [runtime_delta_r04.csv](50005736808/analysis_outputs/supplementary/runtime_delta_r04.csv) và [evaluation.md](50005736808/evaluation.md):

| Family | Config | `fallback_used` (`%`) | `ST` | `ST ∩ fb` | `clean_fb_attNone` | `solver_crashed` | `n = 0` | CLI Mean / P50 / P95 (s) | Same-CPU Mean / Med `Δrt` vs `G25` (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `concave` | `G25` | 85 (7,08%) | 0 | 0 | 4 | 0 | 0 | 91,83 / 93,24 / 95,05 | — |
| `concave` | `S70` | 94 (7,83%) | 0 | 0 | 3 | 0 | 0 | 91,89 / 93,19 / 95,00 | +0,0545 / -0,0365 |
| `concave` | `S70E80` | 88 (7,33%) | 0 | 0 | 4 | 0 | 0 | 91,76 / 93,18 / 94,97 | +0,0005 / -0,0125 |
| `concave` | `S70E70` | 86 (7,17%) | 0 | 0 | 4 | 0 | 0 | 91,74 / 93,09 / 94,95 | -0,0162 / -0,0155 |
| `concave` | `S70E60` | **84 (7,00%)** | 0 | 0 | 4 | 0 | 0 | **91,68 / 92,98 / 94,90** | -0,1926 / -0,1909 |
| `concave` | `S70T2` | 90 (7,50%) | 0 | 0 | 4 | 0 | 6 | 92,10 / 93,34 / 95,08 | +0,3402 / +0,0805 |
| `max_polygon` | `G25` | 38 (6,33%) | 39 | 15 | 16 | 0 | 62 | 89,94 / 91,53 / 99,58 | — |
| `max_polygon` | `S70` | 36 (6,00%) | 41 | 13 | 18 | 0 | 64 | 89,94 / 91,61 / 99,58 | -0,0048 / +0,0001 |
| `max_polygon` | `S70E80` | 35 (5,83%) | 47 | 17 | 14 | 0 | 65 | 90,07 / 91,66 / 99,58 | +0,1448 / -0,0028 |
| `max_polygon` | `S70E70` | **31 (5,17%)** | 42 | 13 | 15 | 0 | **60** | 89,92 / 91,57 / 99,59 | +0,0410 / +0,0001 |
| `max_polygon` | `S70E60` | 41 (6,83%) | 42 | 14 | 21 | 0 | 69 | 89,87 / 91,55 / 99,58 | -0,0746 / -0,0058 |
| `max_polygon` | `S70T2` | 44 (7,33%) | 43 | 15 | 17 | 0 | 72 | 90,84 / 92,06 / 99,58 | +0,9706 / +0,3087 |

- **Độ ổn định & dịch chuyển `0 ↔ >0` (`zero_transitions_r04.csv`):** `S70E70` có tỷ lệ `fallback_used` thấp nhất trên `max_polygon` (`31/600 = 5,17%`) và cải thiện cân bằng cả ở nhóm `both_pos` (`+108` vs `G25`, `+37` vs `S70`) lẫn dịch chuyển ranh giới `0 ↔ >0` (`ref_0_to_pos`: `9` ca `+131` vs `pos_to_0`: `7` ca `-102` khi so `G25`; `11` ca `+133` vs `7` ca `-115` khi so `S70`).
- **Nút thắt cố hữu trên `max_polygon`:** Cụm `39–47` ca `supervisor_timeout` và `14–21` ca `clean_fb_attNone` vẫn giữ nguyên qua cả 4 vòng, xác nhận độc lập với `sp_expl_frac` và `start_ratio`.
- **Runtime & CPU:** Thời gian chạy gần như bất biến (`Δrt` trung vị cùng CPU `< 0,2 s`); sự khác biệt phân bố CPU giữa `G25` (`~45%–47%` trên `Xeon 6975P-C`) và các cấu hình R04 (`~29%–32%` trên `Xeon 6975P-C`) đã được kiểm soát bằng phép đối chiếu `same_cpu_model` và không làm đảo chiều kết quả của `S70E70` hay `S70E60`.
- **Profiling fields còn thiếu:** 8 trường thời gian pha nội bộ vẫn là `0/10.900` (`null`).

---

## 6. Phân tích tích lũy `R01–R04` (`15` cấu hình) & Mức độ hội tụ

Từ [cumulative_config_summary.csv](50005736808/analysis_outputs/supplementary/cumulative_config_summary.csv), [convergence_by_round.csv](50005736808/analysis_outputs/supplementary/convergence_by_round.csv) và [cumulative_oracle.csv](50005736808/analysis_outputs/supplementary/cumulative_oracle.csv):

| Vòng (Tham số) | Tasks mới | `concave` (Ứng viên tốt nhất vs `G25`) | `max_polygon` (Ứng viên tốt nhất vs `G25`) | Cấu hình dẫn đầu |
| --- | ---: | --- | --- | --- |
| **R01 (`angle_step`)** | 7.300 | `A45`: `-335` (`-1,70%`, `p = 5e-5`) | `A45`: `-236` (`-2,47%`, `p = 0,0034`) | `G25` (C & M) |
| **R02 (`tries` @ 90°)** | 5.401 | `T4`: `-87` (`-0,44%`, `p = 5e-5`) | `T4`: `-190` (`-1,99%`, `p = 0,0546`) | `G25` (C & M) |
| **R03 (`start_ratio`)** | 7.200 | `S65`: `+23` (`+0,12%`, `p = 0,0897`) · `S70`: `+22` | `S70`: `+82` (`+0,86%`, `p = 0,3731`) | `S65` (C) / `S70` (M) |
| **R04 (`sp_expl_frac` @ `S70`)** | 7.201 | **`S70E60`**: `+47` (`+0,24%`, `p = 0,0011`) · `S70E70`: `+31` (`p = 0,0270`) | **`S70E70`**: `+137` (`+1,44%`, `p = 0,1938`) | **`S70E60`** (C) / **`S70E70`** (M) |

![Tổng hợp delta_total_n qua 4 vòng](50005736808/analysis_outputs/supplementary/cumulative_delta_vs_G25.png)

- **Oracle tích lũy 15 cấu hình (cận trên hồi cứu, KHÔNG phải selector triển khai được):**
  - `concave`: `20.108` (`+327` / `+1,65%` so với `S70E60`; `top6_gain_share = 4,59%`), phản ánh độ phân tán nhỏ giữa các lần chạy.
  - `max_polygon`: `10.063` (`+380` / `+3,92%` so với `S70E70`; `top6_gain_share = 47,63%`), gần một nửa mức tăng tập trung vào 6 ca dao động `0 ↔ >0`.

---

## 7. Bộ tham số tốt nhất hiện tại cho từng nhóm dataset

| Nhóm dataset | Cấu hình dẫn đầu (Point Estimate) | Cấu hình ổn định đã kiểm chứng | Nhận xét quyết định |
| --- | --- | --- | --- |
| **`concave` (1.200)** | **`S70E60`** (`19.781`, `+47`, `WA = 4.189,99M`) | `S70E60` / `S70E70` (`95% CI > 0` vs `G25` ở `seed=0`) | `S70E60` tối ưu riêng cho `concave`; `S70E70` (`19.765`, `+31`, `WA = 4.192,79M`) bám rất sát. |
| **`max_polygon` (600)** | **`S70E70`** (`9.683`, `+137`, `WA = 2.178,28M`) | `G25` (`9.546`, chờ kiểm chứng đa seed cho `S70E70`) | `S70E70` vượt trội rõ rệt nhất trên `max_polygon`, không đảo chiều khi cắt outlier. |
| **`oversize` (100)** | **`G25` / mọi cấu hình `strip`** (`100/100` `n = 0`) | `G25` | Xử lý ở tầng giám sát `supervise.py:79-91`. |
| **Cấu hình đơn nhất toàn cục** | **`S70E70`** (`angle_step=90, tries=3, start_ratio=0.70, sp_expl_frac=0.70, prebuffer=True, b_frac=0.02`) | **`G25`** (hiện trong `configs/final_config.json`) | **`S70E70` là ứng viên số 1 để đưa vào kiểm chứng đa seed R05 trước khi cập nhật `final_config.json`.** |

---

## 8. Tương tác tham số đã kiểm chứng vs chưa kiểm chứng

| Trục / Tổ hợp tham số | Trạng thái | Bằng chứng thực nghiệm |
| --- | --- | --- |
| `angle_step ∈ {90, 45, 30, 15}` @ `G25` | **Đã đo (R01)** | `90°` tối ưu toàn cục (`-1,70% → -2,99%` C; `-2,47% → -5,81%` M). |
| `tries ∈ {1, 2, 3, 4}` @ `G25` | **Đã đo (R02)** | Đỉnh tại `tries = 3`; `T1, T2` sụp đổ, `T4` giảm nhẹ. |
| `start_ratio ∈ {0.60, 0.65, 0.70, 0.75, 0.80}` @ `G25` | **Đã đo (R03)** | Đỉnh cân bằng tại `0.70` (`S70`: `+22` C, `+82` M), làm giảm overshoot lần 1. |
| `sp_expl_frac ∈ {0.60, 0.70, 0.80, 0.90}` @ `S70` | **Đã đo (R04)** | Trên `concave`, giảm `sp_expl_frac` tăng đều chất lượng (`S70E60 +47`); trên `max_polygon`, đỉnh rõ tại `0.70` (`S70E70 +137`). |
| `start_ratio × tries` (`S70T2`: `0.70, 2`) | **Đã đo (R04)** | Giảm >50% thiệt hại so với `T2`, nhưng vẫn sụp đổ (`106` C / `36` M) do `OVER_SAFETY = 0.6`. |
| **Đa seed (`seed ∈ {1, 2}`) cho `S70E70` vs `G25`** | **CHƯA kiểm chứng** | Toàn bộ R01–R04 mới chạy trên `seed = 0` (`100 s`). |
| `b_frac = 0.0` (chỉ `M`), `sp_poly_simpl_tolerance`, `sp_nc_*`, `time_budget != 100 s` | **CHƯA kiểm chứng** | Nằm ngoài 4 vòng đã chạy; biến đổi hình học cần qua `--smoke` trước. |

---

## 9. Kết luận đủ bằng chứng vs Chưa đủ bằng chứng thực nghiệm

### A. Kết luận CÓ ĐỦ bằng chứng thực nghiệm
1. Toàn bộ 4 trục tham số chính của `strip` (`angle_step`, `tries`, `start_ratio`, `sp_expl_frac`) đã được khảo sát có kiểm soát trên `HKT-Limits-10000-v1` (`seed = 0, 100 s`).
2. Tổ hợp **`S70E70`** (`start_ratio = 0.70, sp_expl_frac = 0.70`) thắng `G25` đồng thời về `total_n`, `mean_packing_ratio`, và `total_WA` trên cả `concave` (`+31`, `95% CI [+4, +58]`, `p = 0,0270`) lẫn `max_polygon` (`+137`, không đảo chiều khi cắt outlier hoặc kiểm soát `same_cpu_model`), và không làm tăng `runtime`, `n = 0`, hay `fallback`.
3. `S70T2` vẫn sụp đổ với cấu trúc `OVER_SAFETY = 0.6` hiện tại và bị loại khỏi ứng viên đơn cấu hình toàn cục.
4. `sp_expl_frac` và `start_ratio` không giải quyết được cụm `~40` ca `ST` và `14–21` ca `clean_fb_attNone` trên `max_polygon`.

### B. Kết luận CHƯA ĐỦ bằng chứng thực nghiệm (không được suy diễn)
1. **Chưa chứng minh được `S70E70` thắng `G25` ổn định qua nhiều seed:** `max_polygon` trên `seed = 0` vẫn có `95% CI [-56, +344]` cắt `0`. Cần kiểm chứng trực tiếp trên `seed = 1` và `seed = 2`.
2. **Chưa xác định được nguyên nhân gốc rễ tầng C++/Python** của `~40` ca `ST` và `14–21` ca `clean_fb_attNone` trên `max_polygon` do `8` trường thời gian pha nội bộ đang là `null`.
3. **Chưa kiểm chứng tương tác chéo `S70E70` trên ngân sách khác `100 s`** (vd. `120 s` contest limit).
