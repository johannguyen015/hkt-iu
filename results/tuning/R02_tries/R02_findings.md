# R02 · Ảnh hưởng của `tries` ở bước góc 90° (`angle_step = 90`)

## 1. Executive summary

**Giữ `G25` (`tries = 3`, `angle_step = 90`) làm baseline.** Trên cohort sạch chỉ gồm 4 cấu hình 90° (`T1, T2, G25, T4`, không trộn cấu hình góc từ R01), `G25` dẫn đầu theo `total_n` trên cả hai family: **`19.734`** ở `concave` (`N = 1.200`) và **`9.546`** ở `max_polygon` (`N = 600`), đồng thời có `mean_packing_ratio`, `normalized_score`, `total_utilization_ratio` cao nhất và `total_WA` thấp nhất ([tries_90deg/common_cohort_summary.csv](49765297420/analysis_outputs/tries_90deg/tables/common_cohort_summary.csv)).

- **`T1` (`tries = 1`) sụp đổ nghiêm trọng:** mất **`-12.946`** bộ (**`-65,60%`**) trên `concave` và **`-8.777`** bộ (**`-91,94%`**) trên `max_polygon`, tạo ra `442` và `460` nghiệm `n = 0` ([paired_comparison.csv](49765297420/analysis_outputs/tries_90deg/tables/paired_comparison.csv), [tries_quality_summary.csv](49765297420/analysis_outputs/supplementary/tries_quality_summary.csv)).
- **`T2` (`tries = 2`) giảm mạnh do nhóm sụp đổ (collapse):** mất **`-2.842`** bộ (**`-14,40%`**) trên `concave` và **`-2.882`** bộ (**`-30,19%`**) trên `max_polygon`. Tuy nhiên phân rã theo nhóm cho thấy `179` bài collapse ở `concave` chiếm `-2.566` bộ mất mát, và `122` bài collapse ở `max_polygon` chiếm `-2.945` bộ mất mát — trong khi trên `478` bài `max_polygon` còn lại, `T2` thực tế nhỉnh hơn `G25` **`+63`** bộ ([collapse_cases.csv](49765297420/analysis_outputs/supplementary/collapse_cases.csv)).
- **`T4` (`tries = 4`) bám sát nhưng thua nhất quán `G25`:** mất **`-87`** bộ (**`-0,44%`**, `51 W / 1.011 T / 138 L`) trên `concave` và **`-190`** bộ (**`-1,99%`**, `24 W / 509 T / 67 L`) trên `max_polygon`. Trên `concave`, `T4` có `0` ca collapse (mất mát nhỏ rải đều, tối đa `-2`). Trên `max_polygon`, `-243` bộ mất mát tập trung ở `11` ca collapse (trong đó `7` ca `G25=3 | T4=1` mất `-183` bộ), còn `484` cặp đủ lượt (`G25=3 | T4=4`) chỉ lệch `-32` bộ ([collapse_cases.csv](49765297420/analysis_outputs/supplementary/collapse_cases.csv), [attempt_pattern_pairs.csv](49765297420/analysis_outputs/supplementary/attempt_pattern_pairs.csv)).
- **Cơ chế đã chứng minh từ mã nguồn (`nesting_core/strategies/strip.py`):** Hai yếu tố phối hợp gây sụp đổ ở `tries` thấp: (1) `start_ratio = 0.8` đặt lần thử 1 cao hơn `n` thực tế của `G25` trên **`80,33%`** (`964/1.200`) bài `concave` và **`70,50%`** (`423/600`) bài `max_polygon`; (2) `OVER_SAFETY = 0.6` ở lần thử cuối (`k == tries - 1`) để hở 40% phần chạy lố dự kiến của Sparrow, khiến lần thử cuối dễ bị `_packWithin` hủy ngang tại hạn cứng `pack_deadline - post_s` (được chứng minh trực tiếp trên `14` bài `max_polygon` có `n_area = 1`: `T2/G25/T4` giải `14/14` chỉ với 1 lần thử, còn `T1` chỉ giải được `1/14` và `13/14` fallback `n = 0` tại `median runtime = 94,94 s`).

[Xem đề xuất R03](R03_proposal.md) · [Đánh giá đầy đủ R02](49765297420/evaluation.md) · [Đánh giá riêng tries 90°](49765297420/analysis_outputs/tries_90deg/evaluation.md) · [13 bảng gốc](49765297420/analysis_outputs/tables/) · [10 biểu đồ gốc](49765297420/analysis_outputs/figures/) · [Bảng & biểu đồ bổ sung](49765297420/analysis_outputs/supplementary/)

---

## 2. Data integrity, provenance & tái sử dụng (không double-count)

Kiểm tra `--validate-only --require-complete` trên [49765297420](49765297420/) đạt `EXIT=0` ([evaluation.md](49765297420/evaluation.md), [data_quality.csv](49765297420/analysis_outputs/tables/data_quality.csv)):
- **Coverage & Integrity:** `12.700 / 12.700` tasks hoàn thành (`coverage_complete = True`, `provenance_compatible = True`, `integrity_passed = True`), `0` missing, `0` unexpected, `0` duplicates collapsed, `0` conflicts, `0` incompatible, `0` excluded, `0` metric consistency errors, `0` `metadata_n_area_mismatch`, `0` `solver_crashed`, `0` `invalid`, `0` `outer_timeout`.
- **Cross-validation 6 artifact gốc:** `6/6 MATCHED` (`coverage.json`, `summary.csv`, `diagnostic_results.csv`, `paired_comparisons.json`, `oversize_report.json`, `profiling_summary.csv`).
- **Tách bạch tái sử dụng từ R01 (không double-count):** Theo [provenance_by_config.csv](49765297420/analysis_outputs/supplementary/provenance_by_config.csv) và [r01_reuse_check.csv](49765297420/analysis_outputs/supplementary/r01_reuse_check.csv):
  - **`7.299`** bản ghi được tái sử dụng (`reused = true`) từ R01 run `49613561629` (attempt 1/2, commit `d93cbc2`, `strategy_version=009`, `engine_version=003`, `spyrrow=0.10.0`): toàn bộ `G25` (`1.200` C + `600` M + `100` O = `1.900`), `A45` (`1.800`), `A30` (`1.800`) và `1.799/1.800` của `A15`. Đối chiếu 1-1 theo `(family, config_id, input_file, input_sha256)` xác nhận `0` sai khác về `n` và `task_id` so với R01.
  - **`5.401`** bản ghi mới được thực thi trong run `49765297420` (attempt 1, commit `0f1ed49`): `5.400` tasks cho `T1`, `T2`, `T4` (`1.800` mỗi cấu hình) và `1` lần chạy lại sạch cho `A15 / max_polygon` trên `test/a9833b630e6fa2e4f6f0.json` (ở R01 bản ghi này có `solver_crashed=true` dù `n=10, valid=true`; ở R02 chạy lại sạch với `n=10, valid=true, solver_crashed=false, actual_sparrow_attempts=3, solver_runtime_s=92,33 s`, đưa `valid_despite_crash_count` về `0`).
- **Oversize ([oversize_validation.csv](49765297420/analysis_outputs/tables/oversize_validation.csv)):** `G25` đạt `100/100` hợp lệ rỗng (`n = 0`, `utilization = 0`, `WA = 9.000.000 mm²` mỗi bài, median runtime `0,1004 s`), được tách hoàn toàn khỏi bảng xếp hạng chất lượng.
- **Cô lập biến nhiễu `angle_step`:** Do manifest R02 giữ cả `A45/A30/A15` cho mục tiêu lưu trữ lịch sử, báo cáo toàn phần [evaluation.md](49765297420/evaluation.md) tự động gắn cờ `is_confounded = True` (`confounding_parameters = ["angle_step"]`). Toàn bộ phân tích ảnh hưởng của `tries` dưới đây được chạy trên lát cắt sạch `tries_90deg` chỉ gồm `{T1, T2, G25, T4}` ở `angle_step = 90` (`is_confounded = False`, `single_parameter_controlled`) tại [tries_90deg/evaluation.md](49765297420/analysis_outputs/tries_90deg/evaluation.md).

---

## 3. Kết quả theo `tries` ở 90° (`T1, T2, G25, T4`)

Bảng tổng hợp trên common intersection (`100%` coverage ở cả hai family; `common_cohort_summary.csv` và `configuration_summary.csv` trùng tập hợp lệ) từ [tries_90deg/common_cohort_summary.csv](49765297420/analysis_outputs/tries_90deg/tables/common_cohort_summary.csv) và [tries_quality_summary.csv](49765297420/analysis_outputs/supplementary/tries_quality_summary.csv):

| Family | Config (`tries`) | Common N | Total `n` | Mean `n` | Median `n` | Mean PR | Normalized Score | Total Util | Total `WA` (mm²) | Đạt cận (`n=n_area`) | Total Gap | `n = 0` |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `concave` | `T1` (1) | 1.200 | 6.788 | 5,6567 | 2,0 | 28,13% | 22,15% | 26,33% | 7.956.273.153,5 | 10 (0,83%) | 23.857 | 442 |
| `concave` | `T2` (2) | 1.200 | 16.892 | 14,0767 | 8,0 | 55,47% | 55,12% | 52,61% | 5.117.826.873,5 | 10 (0,83%) | 13.753 | 14 |
| `concave` | **`G25` (3)** | 1.200 | **19.734** | **16,4450** | **12,0** | **64,10%** | **64,40%** | **61,02%** | **4.209.859.982,6** | **11 (0,92%)** | **10.911** | **0** |
| `concave` | `T4` (4) | 1.200 | 19.647 | 16,3725 | 12,0 | 63,91% | 64,11% | 60,84% | 4.229.165.293,9 | 10 (0,83%) | 10.998 | 0 |
| `max_polygon` | `T1` (1) | 600 | 769 | 1,2817 | 0,0 | 6,73% | 4,98% | 6,30% | 5.059.852.043,0 | 1 (0,17%) | 14.673 | 460 |
| `max_polygon` | `T2` (2) | 600 | 6.664 | 11,1067 | 5,0 | 49,92% | 43,16% | 46,29% | 2.900.326.610,2 | 18 (3,00%) | 8.778 | 87 |
| `max_polygon` | **`G25` (3)** | 600 | **9.546** | **15,9100** | **10,0** | **63,13%** | **61,82%** | **59,18%** | **2.204.165.584,9** | 23 (3,83%) | **5.896** | **62** |
| `max_polygon` | `T4` (4) | 600 | 9.356 | 15,5933 | 10,0 | 61,77% | 60,59% | 57,87% | 2.275.195.237,8 | **24 (4,00%)** | 6.086 | 68 |

*Ghi chú:* Tổng `n_area` trên `concave` là `30.645`; trên `max_polygon` là `15.442`.

- **Đường cong chữ U ngược rõ rệt với đỉnh tại `tries = 3` (`G25`):** Từ `T1 → T2 → G25`, `total_n` tăng vọt (`+10.104` rồi `+2.842` ở `concave`; `+5.895` rồi `+2.882` ở `max_polygon`). Từ `G25 → T4`, `total_n` giảm nhẹ (`-87` ở `concave`; `-190` ở `max_polygon`).
- **Tính đơn điệu theo từng input ([oracle_subsets_tries.csv](49765297420/analysis_outputs/supplementary/oracle_subsets_tries.csv)):** `n(T1) <= n(T2) <= n(G25)` đúng trên **`1.045/1.200` (87,1%)** bài `concave` và **`511/600` (85,2%)** bài `max_polygon`; chuỗi `n(T1) <= n(T2) <= n(G25) <= n(T4)` đúng trên `925/1.200` (`concave`) và `454/600` (`max_polygon`).
- **Mọi metric chất lượng đồng thuận (trừ `area_bound_attainment` ở `max_polygon`):** `G25` đứng đầu cả `total_n`, `mean_packing_ratio`, `normalized_score`, `total_utilization_ratio` và `total_WA`. Riêng `T4` ở `max_polygon` đạt `n == n_area` nhiều hơn 1 bài (`24` so với `23`), không đủ bù mức mất `-190` bộ.

---

## 4. Paired comparisons, Win/Tie/Loss, phân phối `delta_n` & mức độ tập trung

Dữ liệu ghép cặp theo `(family, input_file, input_sha256)` từ [tries_90deg/paired_comparison.csv](49765297420/analysis_outputs/tries_90deg/tables/paired_comparison.csv), [paired_concentration.csv](49765297420/analysis_outputs/supplementary/paired_concentration.csv), [paired_uncertainty.csv](49765297420/analysis_outputs/supplementary/paired_uncertainty.csv) và [collapse_cases.csv](49765297420/analysis_outputs/supplementary/collapse_cases.csv):

| Cặp (`Cand vs Base`) | W / T / L | `ΔΣn` | % | Mean `Δ` | P05 / P50 / P95 | Tổng tăng / Tổng mất | Top-10 loss share | Top-10 gain share | 95% Bootstrap CI (`ΔΣn`) | Sign-test `p` |
| --- | --- | ---: | ---: | ---: | --- | --- | ---: | ---: | --- | ---: |
| `C T1 vs G25` | 38 / 256 / 906 | -12.946 | -65,60% | -10,7883 | -39,0 / -5,0 / 0,0 | +44 / -12.990 | 3,96% | 36,36% | [-13.848, -12.081] | 1,41e-216 |
| `C T2 vs G25` | 80 / 782 / 338 | -2.842 | -14,40% | -2,3683 | -16,05 / 0,0 / +1,0 | +83 / -2.925 | 13,85% | 15,66% | [-3.294, -2.425] | 8,17e-39 |
| `C T4 vs G25` | 51 / 1.011 / 138 | -87 | -0,44% | -0,0725 | -1,0 / 0,0 / 0,0 | +54 / -141 | 9,22% | 24,07% | [-115, -58] | 1,90e-10 |
| `C T2 vs T1` | 813 / 310 / 77 | +10.104 | +148,85% | +8,4200 | -1,0 / +2,5 / +38,0 | +10.258 / -154 | 35,71% | 5,00% | — | — |
| `M T1 vs G25` | 11 / 80 / 509 | -8.777 | -91,94% | -14,6283 | -47,0 / -9,0 / 0,0 | +29 / -8.806 | 6,10% | 96,55% | [-9.516, -8.054] | 1,01e-134 |
| `M T2 vs G25` | 50 / 365 / 185 | -2.882 | -30,19% | -4,8033 | -36,05 / 0,0 / +1,0 | +212 / -3.094 | 15,55% | 81,13% | [-3.451, -2.288] | 2,10e-19 |
| `M T4 vs G25` | 24 / 509 / 67 | -190 | -1,99% | -0,3167 | -1,0 / 0,0 / 0,0 | +114 / -304 | **77,96%** | **87,72%** | [-399, -14] | 7,35e-06 |
| `M T2 vs T1` | 451 / 109 / 40 | +5.895 | +766,58% | +9,8250 | -1,0 / +4,0 / +44,05 | +6.020 / -125 | 62,40% | 8,80% | — | — |

*Lưu ý thống kê:* Bootstrap CI và sign-test chỉ phản ánh biến thiên chọn mẫu trên tập input ở **1 seed (`0`) và 1 lần chạy/cấu hình**, không đại diện cho phương sai ngẫu nhiên giữa các lần chạy lại (run-to-run variance).

### Phân rã các ca sụp đổ (collapse: `n_G25 >= 4` và `n_cand <= 0,5 * n_G25`)
Từ [collapse_cases.csv](49765297420/analysis_outputs/supplementary/collapse_cases.csv) và [top_contributors.csv](49765297420/analysis_outputs/supplementary/top_contributors.csv):
- **`T1` sụp đổ diện rộng:** `618` bài `concave` (`-12.071` / `-12.946` bộ mất) và `404` bài `max_polygon` (`-8.554` / `-8.777` bộ mất).
- **`T2` sụp đổ cục bộ nhưng cực nặng:**
  - `concave`: `179` bài collapse làm mất **`-2.566`** bộ (tối đa `-49` trên `test/d3f426ff3dbbec79eba6.json`: `52 → 3`), trong khi `1.021` bài còn lại chỉ lệch `-276`. Đáng chú ý, trong `179` bài collapse này chỉ có `10` ca dùng `fallback`, còn lại `169` ca ghi nhận `sparrow_result_n` nhỏ (median `n = 3`) dù đã báo `actual_sparrow_attempts = 2`.
  - `max_polygon`: `122` bài collapse làm mất **`-2.945`** bộ (tối đa `-51` trên `val/91348c8005c19a3334f4.json`: `53 → 2`), trong khi trên **`478` bài còn lại `T2` thực tế dẫn `G25` `+63` bộ**!
- **`T4` khác hẳn giữa hai family:**
  - `concave`: **`0` ca collapse**. Mất mát `-87` trải đều quanh `[-2, +2]` (`138` thua vs `51` thắng, `1.011` hòa; cực trị âm `-2`, cực trị dương `+2`).
  - `max_polygon`: **`11` ca collapse** chiếm **`-243`** bộ mất mát (gồm `7` ca `G25=3 | T4=1` mất `-183` bộ như `train/db48bd3eff280ffbc30d.json` `40→1`, `test/eca79a0adbc3fe48acd2.json` `38→1`, `train/fdb60ff0d9c138592ce7.json` `39→2`; và `3` ca `T4` bị `supervisor_timeout` mất `-39` như `train/3b224fcbe363a1880854.json` `28→0`). Trên `589` bài không collapse, `T4` nhỉnh hơn `+53` (trong đó có `train/0efef5f1496a0a3960dd.json` `+41` khi `G25` bị supervisor timeout `0→41`). Chính vì vài ca ngoại lệ này mà Top-10 chiếm tới `77,96%` tổng mất và `87,72%` tổng thắng ở `M T4 vs G25`.

---

## 5. Chuyển đổi giữa `n = 0` và `n > 0`

Từ [zero_transitions.csv](49765297420/analysis_outputs/supplementary/zero_transitions.csv):

| Cặp (`Cand vs G25`) | `both_pos` (`N`, `Δn`) | `both_zero` (`N`) | `0 → pos` (`N`, `Δn`) | `pos → 0` (`N`, `Δn`) |
| --- | --- | ---: | --- | --- |
| `C T1 vs G25` | 758 (`-6.631`) | 0 | 0 (0) | **442 (`-6.315`)** |
| `C T2 vs G25` | 1.186 (`-2.721`) | 0 | 0 (0) | 14 (`-121`) |
| `C T4 vs G25` | 1.200 (`-87`) | 0 | 0 (0) | 0 (0) |
| `M T1 vs G25` | 137 (`-2.733`) | 59 | 3 (`+18`) | **401 (`-6.062`)** |
| `M T2 vs G25` | 505 (`-2.112`) | 54 | 8 (`+103`) | 33 (`-873`) |
| `M T4 vs G25` | 528 (`-131`) | 58 | 4 (`+66`) | 10 (`-125`) |

- **`concave`:** `G25` và `T4` không có bài nào `n = 0`. Ngược lại, `T1` biến `442` bài dương của `G25` thành `0` (`48,8%` tổng mất mát), và `T2` biến `14` bài thành `0`.
- **`max_polygon`:** `52` bài cho `n = 0` ở cả 4 cấu hình `{T1, T2, G25, T4}` (`50` bài ở cả 7 cấu hình R02). `pos → 0` chiếm **`69,1%`** (`-6.062 / -8.777`) tổn thất của `T1` và **`30,3%`** (`-873 / -2.882`) tổn thất của `T2`. Ở chiều ngược lại, một phần lớn các ca `0 → pos` xảy ra khi `G25` dính `supervisor_timeout` (`4` trong `4` ca thắng `0→pos` của `T4` và các ca lớn của `T2` như `train/0efef5f1496a0a3960dd.json` `+41`), phản ánh tính nhạy cảm ở biên timeout hơn là ưu thế bền vững của `tries = 2` hoặc `4`.

---

## 6. Input complexity và nhóm input thắng baseline

Theo [tries_90deg/complexity_summary.csv](49765297420/analysis_outputs/tries_90deg/tables/complexity_summary.csv) (nhóm quartile theo `total_pieces_at_area_bound`, cùng biên cho mọi cấu hình trong mỗi family, `small_sample_warning = False` ở mọi dòng):

| Family | Bin (`total_pieces_at_area_bound`) | `N` | `G25 Σn` | `ΔT1` | `ΔT2` | `ΔT4` | `T4` W/T/L | `PR G25` | `PR T4` |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| `concave` | `[6, 160)` | 293 | 1.018 | -341 | -54 | -2 | 3/285/5 | 61,60% | 61,48% |
| `concave` | `[160, 427)` | 307 | 3.010 | -1.337 | -458 | **+2** | 10/288/9 | 65,88% | 65,94% |
| `concave` | `[427, 961)` | 299 | 5.385 | -3.566 | -1.132 | -28 | 17/236/46 | 65,12% | 64,80% |
| `concave` | `[961, 3160]` | 301 | 10.321 | -7.702 | -1.198 | -59 | 21/202/78 | 63,70% | 63,33% |
| `max_polygon` | `[40, 320)` | 146 | 355 | -321 | -15 | -10 | 1/139/6 | 66,12% | 64,62% |
| `max_polygon` | `[320, 760)` | 147 | 1.109 | -967 | -184 | -31 | 2/131/14 | 63,53% | 61,50% |
| `max_polygon` | `[760, 1560)` | 155 | 2.594 | -2.230 | -814 | **+19** | 10/125/20 | 61,69% | 61,96% |
| `max_polygon` | `[1560, 3200]` | 152 | 5.488 | -5.259 | -1.869 | -168 | 11/114/27 | 61,33% | 59,09% |

- **Không có phân khúc nào ứng viên thắng thuyết phục `G25`:** Khác với R01 (nơi `A15` thắng rõ `38/253/2`, `+37` ở `C [6, 160)`), trong R02 không có bin complexity nào mà `T1`, `T2` hoặc `T4` thắng áp đảo `G25`. Hai ô dương của `T4` là `C [160, 427)` (`+2`, `10 W vs 9 L`) và `M [760, 1560)` (`+19`, nhưng thực chất thua nhiều hơn thắng `10 W vs 20 L`, dương tổng chỉ nhờ ca ngoại lệ `0→41` khi `G25` timeout).
- **Tương quan Spearman (mô tả phi nhân quả, từ [tries_90deg/analysis_metadata.json](49765297420/analysis_outputs/tries_90deg/analysis_metadata.json)):**
  - `T1 vs G25`: `delta_n` tương quan âm mạnh với `n_area` / `total_pieces_at_area_bound` (`ρ = -0,703` trên C, `-0,744` trên M), chủ yếu vì quy mô cận `n_area` giới hạn biên độ mất tuyệt đối.
  - `T2 vs G25`: `ρ(total_pieces_at_area_bound) = -0,104` trên C và `-0,208` trên M; riêng trên `concave` có `ρ(max_vertices) = -0,266` và `ρ(total_vertices_at_area_bound) = -0,190`.
  - `T4 vs G25`: `ρ(total_pieces_at_area_bound) = -0,200` trên C (`-0,033` trên M).
- **Đặc điểm nhóm input thắng baseline ([winner_profiles.csv](49765297420/analysis_outputs/supplementary/winner_profiles.csv)):**
  - `38` bài `concave` mà `T1 > G25` có median `n_area = 30,5`, median `G25 PR = 0,7333` (tức gần ngưỡng `start_ratio = 0,8`), và **`20/38` (`52,6%`) chỉ có `piece_types = 1`** (hình đồng nhất, `truncate()` ít bị nghẽn bởi một loại mảnh lẻ).
  - Các bài `T2 > G25` (`80` C, `50` M) và `T4 > G25` (`51` C, `24` M) có median `n_area` cao (`28,5–36,5`); trên `max_polygon`, `8/50` (`16,0%`) thắng của `T2` và `4/24` (`16,7%`) thắng của `T4` đến từ các bài `G25 = 0`.
- **Tính nhất quán theo split & `BIG_ITEMS` ([complexity_slices_tries.csv](49765297420/analysis_outputs/supplementary/complexity_slices_tries.csv)):** `G25` dẫn cả `T1`, `T2`, `T4` trên mọi split (`train`, `val`, `test`) của cả hai family. Ngưỡng `BIG_ITEMS = 6000` trong `strip.py:47` không bao giờ kích hoạt trên tập dữ liệu này (tối đa `3.160` ở C và `3.200` ở M).

---

## 7. Runtime và phân bố CPU

Từ [tries_90deg/runtime_summary.csv](49765297420/analysis_outputs/tries_90deg/tables/runtime_summary.csv), [cpu_by_config_tries.csv](49765297420/analysis_outputs/supplementary/cpu_by_config_tries.csv) và [cpu_matched_pairs.csv](49765297420/analysis_outputs/supplementary/cpu_matched_pairs.csv):

| Family | Config | CLI Mean (s) | CLI P50 (s) | CLI P95 (s) | CLI Max (s) | Checker Mean / P50 (s) | Over Budget |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: |
| `concave` | `T1` | 92,3356 | 93,5475 | 95,0941 | 95,1805 | 0,1069 / 0,1001 | 0 |
| `concave` | `T2` | 92,3274 | 93,5238 | 95,0273 | 95,1690 | 0,1199 / 0,1111 | 0 |
| `concave` | `G25` | 91,8319 | 93,2443 | 95,0495 | 95,1638 | 0,1214 / 0,1141 | 0 |
| `concave` | `T4` | 91,7475 | 93,1082 | 94,8373 | 95,1687 | 0,1239 / 0,1177 | 0 |
| `max_polygon` | `T1` | 91,5047 | 92,7218 | 99,5854 | 99,6208 | 0,1034 / 0,0968 | 0 |
| `max_polygon` | `T2` | 90,7930 | 92,1282 | 99,5838 | 99,6450 | 0,1382 / 0,1204 | 0 |
| `max_polygon` | `G25` | 89,9442 | 91,5260 | 99,5830 | 99,6177 | 0,1544 / 0,1332 | 0 |
| `max_polygon` | `T4` | 89,6194 | 91,4574 | 99,5845 | 99,7016 | 0,1548 / 0,1356 | 0 |

- **Nghịch lý thời gian chạy:** `T1` và `T2` chạy **lâu hơn** `G25` và `T4` ở cả mean lẫn median (`92,34 s` vs `91,75 s` ở C; `91,50 s` vs `89,62 s` ở M) dù ít lượt hơn. Nguyên nhân phù hợp với mã nguồn: khi lần thử cuối bị `_packWithin` giữ đến sát `pack_deadline - post_s`, tiến trình dùng hết ngưỡng trần; trong khi `G25/T4` dễ vượt cận hoặc kết thúc sớm hơn ở các bài nhỏ (ví dụ nhóm `n_area = 1`).
- **Tính không đồng nhất CPU:** Tổng cộng 7 CPU model xuất hiện; `Intel(R) Xeon(R) 6975P-C` chiếm ~45–50% mỗi cấu hình, tiếp theo là `AMD EPYC 9V74` (15–19%), `AMD EPYC 7763` (13–17%), `INTEL(R) XEON(R) PLATINUM 8573C` (7–12%), `AMD EPYC 9V45` (5–11%), `Xeon 6973P-C` và `Xeon 8370C` (tỷ trọng `Xeon 8370C` ở R02 run `49765297420` là `3,1%–4,3%`, cao hơn mức `0,4%–1,2%` ở R01).
- **Kiểm soát trên cặp cùng CPU ([cpu_matched_pairs.csv](49765297420/analysis_outputs/supplementary/cpu_matched_pairs.csv)):** Khi chỉ xét các cặp chạy trên **cùng một CPU model** (`328–350` cặp ở C, `174–183` cặp ở M), mọi ứng viên vẫn thua `G25` với cùng chiều và cường độ:
  - `concave` (`same_cpu_model`): `T1` `-3.774` (`10/78/259`), `T2` `-840` (`25/229/96`), `T4` `-20` (`9/289/30`, sign-test `p = 0,0011`).
  - `max_polygon` (`same_cpu_model`): `T1` `-2.641` (`4/25/154`), `T2` `-790` (`18/108/52`), `T4` `-92` (`6/152/16`, bootstrap 95% CI `[-210, -8]`).
  - Vì vậy, chênh lệch phân bố CPU giữa hai lần chạy **không** giải thích được ưu thế của `G25` trước `T1/T2/T4` (dù tốc độ CPU vẫn có thể làm dịch chuyển các bài `max_polygon` nằm sát ngưỡng timeout).

---

## 8. Reliability, fallback, timeout và actual attempts

Từ [reliability_tries.csv](49765297420/analysis_outputs/supplementary/reliability_tries.csv), [attempts_distribution.csv](49765297420/analysis_outputs/supplementary/attempts_distribution.csv) và [tries_90deg/profiling_analysis.csv](49765297420/analysis_outputs/tries_90deg/tables/profiling_analysis.csv):

| Family | Config | `fallback` (`n=0`) | `ST` (`ST ∩ fb`) | `att < tries` | `att = None` | `greedy_sum` (`obs`) | `sparrow_sum` (`obs`) | `final_sum` |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `concave` | `T1` | 657 (442) | 0 (0) | 0 | 4 | 4.067 (1.200) | 4.540 (543) | 6.788 |
| `concave` | `T2` | 105 (14) | 0 (0) | 5 | 4 | 4.114 (1.200) | 16.087 (1.095) | 16.892 |
| `concave` | `G25` | 85 (0) | 0 (0) | 8 | 4 | 4.092 (1.200) | 18.978 (1.115) | 19.734 |
| `concave` | `T4` | 94 (0) | 0 (0) | 7 | 4 | 4.092 (1.200) | 18.652 (1.106) | 19.647 |
| `max_polygon` | `T1` | 434 (434) | 41 (15) | 0 | 57 | 0 (574) | 769 (140) | 769 |
| `max_polygon` | `T2` | 62 (62) | 38 (13) | 21 | 54 | 0 (575) | 6.664 (513) | 6.664 |
| `max_polygon` | `G25` | 38 (38) | 39 (15) | 41 | 55 | 0 (576) | 9.546 (538) | 9.546 |
| `max_polygon` | `T4` | 41 (41) | 43 (16) | 54 | 58 | 0 (573) | 9.356 (532) | 9.356 |

- **`fallback_used` tăng vọt ở `T1`:** `54,75%` (`657/1.200`) trên `concave` và `72,33%` (`434/600`) trên `max_polygon`, giảm sâu ở `T2` (`105` và `62`), chạm đáy ở `G25` (`85` và `38`), nhích nhẹ ở `T4` (`94` và `41`). Mọi ca `fallback` có `greedy_start_n` đều trả về đúng `n == greedy_start_n`.
- **Supervisor timeout (`ST`) trên `max_polygon`:** Xuất hiện ở `41 / 38 / 39 / 43` bài (`T1/T2/G25/T4`; hợp của 4 cấu hình là `52` bài, giao của cả 4 là `27` bài). `100%` ca `ST` có `n = 0` và `actual_sparrow_attempts = None`. Cần báo riêng phần giao `ST ∩ fallback` (`15/13/15/16`) để không cộng trùng. Ngoài ra còn có `15–16` bài `max_polygon` mỗi cấu hình thoát sạch (`ST = False`) nhưng `fallback = True, attempts = None, n = 0` với thời gian `83,47–99,61 s`.
- **`actual_sparrow_attempts`:**
  - Trên `concave`, `4` bài có `attempts = None` ở cả 4 cấu hình đều là bài `n_area = 1, greedy_start_n = 1` (vòng lặp Sparrow bỏ qua ngay trong `0,40–5,72 s`). Trên `99%` số bài thực hiện đủ đúng `tries` lượt.
  - Trên `max_polygon`, số bài không chạy hết lượt (`attempts < tries`) tăng đơn điệu theo `tries`: `0 (T1) → 21 (T2) → 41 (G25) → 54 (T4)`. Trong các cặp bất đối xứng, `G25=3 | T4=1` (`7` bài) chiếm `-183` bộ mất mát của `T4`.
- **Profiling fields còn thiếu:** 8 trường thời gian pha nội bộ (`input_validation_time_s`, `preprocessing_time_s`, `greedy_time_s`, `sparrow_preparation_time_s`, `sparrow_optimization_time_s`, `internal_checker_time_s`, `output_serialization_time_s`, `unattributed_time_s`) là `0/12.700` (`null`) — không suy diễn hay thay bằng `0`.

---

## 9. Oracle improvement potential

Từ [tries_90deg/oracle_summary.csv](49765297420/analysis_outputs/tries_90deg/tables/oracle_summary.csv) và [oracle_subsets_tries.csv](49765297420/analysis_outputs/supplementary/oracle_subsets_tries.csv):

| Tập cấu hình | Family | `N` | `G25` cố định | Oracle `n` | Tăng (`+`) | % | Unique-best | Hòa đỉnh | Top-6 đóng góp |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| Tries 90° (`T1,T2,G25,T4`) | `concave` | 1.200 | 19.734 | 19.874 | +140 | +0,7094% | G25:65 / T2:46 / T4:27 / T1:25 | 1.037 (86,4%) | 12 / 140 (8,6%) |
| Tries 90° (`T1,T2,G25,T4`) | `max_polygon` | 600 | 9.546 | 9.794 | +248 | +2,5979% | T2:37 / G25:32 / T4:11 / T1:6 | 514 (85,7%) | **154 / 248 (62,1%)** |
| Toàn bộ R02 (7 cấu hình) | `concave` | 1.200 | 19.734 | 19.966 | +232 | +1,1756% | — | 1.040 (86,7%) | — |
| Toàn bộ R02 (7 cấu hình) | `max_polygon` | 600 | 9.546 | 9.809 | +263 | +2,7551% | — | 527 (87,8%) | — |

- Trong tập tries 90°, cặp 2 cấu hình có oracle cao nhất là **`G25 + T2`** (`19.817` / `+83` ở C; `9.758` / **`+212`** ở M, chiếm `85,5%` mức tăng của cả 4 cấu hình), vượt xa `G25 + T4` (`+54` ở C, `+114` ở M). Tuy nhiên, `62,1%` mức tăng oracle trên `max_polygon` tập trung ở đúng 6 bài (chủ yếu là các ca `G25=0` do timeout/collapse). Oracle chỉ là cận trên thực nghiệm hồi cứu, không phải hiệu năng của bộ chọn triển khai được.

---

## 10. Giải thích cơ chế từ mã nguồn solver: Chứng minh vs Giả thuyết

### A. Kết luận đã được chứng minh (từ mã nguồn + dữ liệu thực nghiệm)

1. **`start_ratio = 0.8` khởi đầu cao hơn năng lực thực tế trên phần lớn đầu vào:** `nesting_core/strategies/strip.py:164` đặt lần thử đầu `n = max(best_n + 1, floor(0.8 * n_max))`. Đối chiếu với `G25` thực tế: **`964/1.200` (`80,33%`)** bài `concave` và **`423/600` (`70,50%`)** bài `max_polygon` có `n_G25 < first_guess` (median `PR` của `G25` khi `n > 0` là `0,652` trên C và `0,700` trên M; `92,5%` C và `89,2%` M có `PR <= 0,75`). Vì vậy, ở đa số bài toán, lần thử 1 của Sparrow chắc chắn vượt chiều dài vải (`length > L`).
2. **Cơ chế bỏ ngang lần thử cuối (`OVER_SAFETY = 0.6`) giải thích sự sụp đổ của `T1` và một phần của `T2`:**
   - Trong `strip.py:94-96, 174-196`, mỗi lần thử xin `seconds = share - 0.6 * (1.0 + over_rate * items)` rồi chạy `packSets` dưới hạn cứng `_packWithin(..., hard_end = pack_deadline - post_s)`. Trên lần thử cuối (`k == tries - 1`), `share = left`, nên `seconds` chỉ chừa lại `60%` phần chạy lố dự kiến (`OVER_SAFETY = 0.6`), còn `40%` phụ thuộc vào `post_s` trước `hard_end`. Với `T1` (`k = 0`), `over_rate` lại khởi tạo cố định ở `0,0025 s/mảnh` (chưa được hiệu chỉnh theo thực tế).
   - **Bằng chứng trực tiếp trên `14` bài `max_polygon` có `n_area = 1`:** Ở `n_area = 1`, lần thử 1 có `n = 1` trên tất cả 4 cấu hình (`actual_sparrow_attempts = 1`). Kết quả: `T2`, `G25`, `T4` (chỉ xin ~`1/2`, `1/3`, `1/4` ngân sách cho lần 1 nên còn dư nhiều thời gian trước `hard_end`) đều giải xong **`14/14` (`n = 1`, `0` fallback)** với median runtime lần lượt **`58,33 s`**, **`46,58 s`** và **`40,64 s`** (cho thấy Spyrrow thực tế chạy lố ~`11–17 s` trên bộ 40 mảnh × 256 đỉnh!). Ngược lại, `T1` xin toàn bộ ngân sách cho lần 1 chỉ giải được **`1/14`**, còn **`13/14` bị `_packWithin` bỏ ngang và fallback `n = 0`** tại median runtime **`94,94 s`** (khớp chính xác `100 - 0,5 - 0,5 - 2,0 - post_s ≈ 94,8 s`).
   - Lưu ý từ `tools/tune/limits_runner.py:53-57`: `actual_sparrow_attempts = completed_attempts + abandoned_attempts`, nên một ca bị bỏ ngang ở lần cuối vẫn được ghi nhận là `1`, `2`, `3` hoặc `4` attempts.
3. **`truncate()` phạt nặng khi vượt `L` trên bài nhiều loại mảnh:** `strip.py:51-65` gom mảnh nằm trong vải và lấy `min_t(len(inside[t]) // q.quantity)`. Chỉ cần một loại mảnh nằm lố ra ngoài mép phải `L`, số bộ nguyên vẹn giữ được tụt mạnh — giải thích vì sao `T1` thỉnh thoảng thắng ở `concave` có `piece_types = 1` (`20/38` ca thắng của `T1`), còn trên `max_polygon` (`30` loại mảnh cố định) hầu như sụp đổ hoàn toàn khi `length > L`.
4. **Sự khác biệt thực tế của `greedy_b` giữa hai family & `BIG_ITEMS = 6000`:** `greedy_b` (`b_frac = 0.02`) đặt được `4.092` bộ trên `423/1.200` bài `concave` (và kích hoạt đo `check_rate` tại `strip.py:158-161`), nhưng trả về **`greedy_start_n = 0` trên `100%` (`576/576` quan sát ở `G25`)** bài `max_polygon`. Ngoài ra, nhánh `BIG_ITEMS = 6000` (`strip.py:47`) chưa từng được kích hoạt trên tập dữ liệu này.
5. **Hai lần gọi `greedy_b` liên tiếp trước khi Sparrow chạy:** `nesting_core/worker.py:93` chạy `greedy_b` để lưu fallback (`1–2 s`), sau đó `strip.py:148` gọi lại `greedy_b` một lần nữa (`2%` thời gian còn lại). Trên `max_polygon`, mỗi cấu hình ghi nhận `24–27` ca `supervisor_timeout` chết trước khi `worker.py` lưu xong fallback (`greedy_start_n = None`), `13–16` ca `ST` sau khi đã lưu fallback `0`, và `15–16` ca thoát sạch với `attempts = None` sau ~`92 s`.

### B. Giả thuyết chưa được xác nhận trực tiếp (cần instrumentation hoặc thử nghiệm R03)

1. **Tỷ lệ chính xác giữa bỏ ngang lần 2 và `truncate()` thất bại trong nhóm collapse của `T2` (`179` C / `122` M):** `raw_results.jsonl` không lưu `completed_attempts` tách riêng khỏi `abandoned_attempts` và không lưu stderr từng lượt. Do đó chưa tách được bao nhiêu ca trong `169` ca `concave` có `sparrow_result_n` nhỏ là do lần 2 bị `_packWithin` bỏ ngang (chỉ giữ kết quả `truncate` của lần 1) so với lần 2 chạy xong nhưng vẫn overshoot.
2. **Nguyên nhân `7` ca `G25=3 | T4=1` (`-183` bộ) trên `max_polygon`:** Chưa xác minh được `T4` dừng ở 1 lượt là do `over_rate` bị thổi phồng sau lần 1 khiến lần 2 rơi dưới `MIN_TRY_S = 5 s` (`strip.py:181, 198`), hay do lần 1 chạy lố vượt hẳn `hard_end`, và mức độ nhạy với CPU/seed ra sao.
3. **Điểm nghẽn bên trong `15–16` ca `(ST=False, fallback=True, attempts=None)` trên `max_polygon`:** Vì 8 trường thời gian pha nội bộ đều `null`, chưa biết các ca này tốn ~`92 s` ở lần gọi `greedy_b` thứ hai (`strip.py:148`), ở `makeUnits(prebuffer=True)` (`sparrow.py:63-70`), hay ở khâu khởi tạo bên trong `packSets` trước khi in dòng `strip: n=...`.
4. **Hiệu quả của việc hạ `start_ratio` (từ `0.8` xuống `0.65–0.75`):** Suy luận rằng hạ `start_ratio` giúp lần thử 1 lọt khổ vải, tạo điểm tựa hợp lệ sớm và biến các lượt sau thành leo thang là giả thuyết cơ chế hợp lý nhất, nhưng cần benchmark R03 trực tiếp để kiểm chứng.
5. **Khả năng tổng quát hóa ngoài `seed = 0` và `time_budget_s = 100 s`.**

---

## 11. So sánh R01 và R02 (không double-count bản ghi tái sử dụng)

- **Phạm vi thực nghiệm độc lập:** R01 chạy `7.300` tasks (4 mức `angle_step` ở `tries = 3`). R02 tái sử dụng `7.299` bản ghi từ R01 và chỉ chạy mới **`5.401`** tasks (`T1, T2, T4` + 1 lần chạy lại `A15`) để tạo tập `12.700` tasks — không cộng gộp `7.300 + 12.700`.
- **Độ nhạy theo tham số trên cùng baseline `G25`:**
  - `angle_step` (R01: `90° → 45° → 30° → 15°` ở `tries=3`): suy giảm vừa phải (`-1,70% → -2,36% → -2,99%` trên C; `-2,47% → -4,89% → -5,81%` trên M), nhưng có ngách thắng rõ rệt ở `concave [6, 160)` (`A15` `+37`, `38/253/2`).
  - `tries` (R02: `1..4` ở `angle_step=90`): tụt dốc rất gắt khi giảm dưới `3` (`T1` `-65,60% / -91,94%`; `T2` `-14,40% / -30,19%`), giảm nhẹ ở `4` (`-0,44% / -1,99%`), và **không có ngách complexity nào** mà `T1/T2/T4` thắng thuyết phục `G25`.
- **Điểm hội tụ giữa hai vòng:** Cả R01 và R02 đều giữ `G25` làm cấu hình cố định tốt nhất (`19.734` C / `9.546` M), và cùng chỉ ra hai nút cổ chai cấu trúc cần giải quyết ở các vòng tiếp theo: (1) `start_ratio = 0.8` khởi đầu quá cao kết hợp rủi ro `OVER_SAFETY = 0.6` ở lần thử cuối trong `strip.py`, và (2) cụm `~50–62` bài `max_polygon` rơi vào `n = 0` / `supervisor_timeout`.

---

## 12. Limitations

- Toàn bộ dữ liệu chỉ dùng **1 seed (`0`)** và **1 ngân sách thời gian (`100 s`)**; bootstrap CI trên tập input không đo phương sai giữa các lần chạy lại.
- Runner GitHub Actions trải trên **7 CPU model** khác nhau và không chuẩn hóa tốc độ; dù kiểm tra cặp cùng CPU giữ nguyên kết luận xếp hạng, phần cứng vẫn ảnh hưởng tới các ca sát ngưỡng timeout.
- **8 trường thời gian pha nội bộ là `null`** (`0/12.700`), không thể phân bổ chính xác chi phí `greedy_b`, `prebuffer`, `sparrow` và `checker` nội bộ trên từng bài.
- Tập R02 chưa kiểm tra tương tác đa tham số (ví dụ hạ `start_ratio` đồng thời với thay đổi `tries` hoặc `sp_expl_frac`).
