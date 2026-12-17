# Báo cáo Tổng hợp Chiến dịch Tuning Benchmark (`R01–R05`)

*Cập nhật: 2026-12-18 (UTC+7)*

---

## 1. Tổng quan chiến dịch & Thiết lập thực nghiệm

Toàn bộ 5 vòng tuning (`6` workflow runs) đều chạy trên cùng bộ dữ liệu, giới hạn ngân sách và mã nguồn solver bất biến để đảm bảo so sánh công bằng và cộng dồn hợp lệ:

- **Bộ dữ liệu:** `HKT-Limits-10000-v1` (`1.200` `concave` + `600` `max_polygon` + `100` `oversize` = `1.900` bài toán/cấu hình đầy đủ; `dataset_hash = bccfaa8fe5c600d711e57f734aa181a216c38e11147b0699e27855ed78d06d44`).
- **Môi trường & Ngân sách:** `time_budget = 100 s` (giới hạn cuộc thi `120 s`), `cpu_budget = 4`, `runner_profile = linux:4cpu` (GitHub-hosted `ubuntu-24.04`), `solver_fingerprint = 4de2633de3dc6a489c30d23a8d530419d813d47c525e22eb4cfba299fdf0af30`.
- **Tổng khối lượng thực nghiệm:** **`34.502`** lượt chạy độc lập (không double-count) trên **`15`** cấu hình (`R01–R04` tại `seed = 0`, `R05` kiểm chứng đa seed tại `seed ∈ {1, 2}`).
- **Toàn vẹn dữ liệu:** `100%` coverage ở cả `6/6` run, `0` invalid, `0` missing, `0` conflict, `0` incompatible, `0` outer timeout, `0` over-budget (`> 100 s`), `6/6 MATCHED` cross-validation ở mọi vòng. Nhóm `oversize` (`100/100`) đạt chuẩn hợp lệ rỗng (`n = 0`, `WA = 9.000.000 mm²`/bài, median runtime `~0,10 s`) ở tất cả các vòng và các seed.

### Lịch sử các lần benchmark (`R01–R05`)

| Vòng | Run ID | Seed | Trạng thái | Trục tham số khảo sát | Tasks mới / Reused / Tổng | Cấu hình dẫn đầu | Kết luận trọng tâm của vòng |
| --- | --- | ---: | --- | --- | ---: | --- | --- |
| **R01** | [`49613561629`](R01_angle_step/49613561629/evaluation.md) (att 2) | 0 | Hoàn tất (`100%`) | `angle_step ∈ {90, 45, 30, 15}` | `7.300 / 0 / 7.300` | **`G25`** (C & M) | Giảm góc dưới `90°` làm giảm đơn điệu `total_n` (`-1,70% → -2,99%` C; `-2,47% → -5,81%` M). |
| **R02** | [`49765297420`](R02_tries/49765297420/evaluation.md) (att 1) | 0 | Hoàn tất (`100%`) | `tries ∈ {1, 2, 3, 4}` @ `90°` | `5.401 / 7.299 / 12.700` | **`G25`** (C & M) | `T1, T2` sụp đổ nặng do `start_ratio = 0.8` overshoot lần 1 + `OVER_SAFETY = 0.6` ở lần cuối; `T4` giảm nhẹ. |
| **R03** | [`49896316119`](R03_start_ratio/49896316119/evaluation.md) (att 1) | 0 | Hoàn tất (`100%`) | `start_ratio ∈ {0.60, 0.65, 0.70, 0.75, 0.80}` | `7.200 / 1.900 / 9.100` | **`S65`** (C) / **`S70`** (M) | Lần đầu vượt `G25` ở điểm ước lượng, nhưng `95% CI` vẫn cắt `0` trên 1 seed; `S70` cân bằng nhất. |
| **R04** | [`50005736808`](R04_sp_expl_frac/50005736808/evaluation.md) (att 1) | 0 | Hoàn tất (`100%`) | `sp_expl_frac ∈ {0.6, 0.7, 0.8}` @ `S70` + `S70T2` | `7.201 / 3.699 / 10.900` | **`S70E60`** (C) / **`S70E70`** (M) | Lần đầu 3 nhánh `S70E*` vượt `G25` có `95% CI > 0` trên C; **`S70E70`** là cấu hình duy nhất thắng `G25` trên cả C & M (`+31` C, `+137` M). `S70T2` vẫn sụp đổ. |
| **R05 (s1)** | [`50085304899`](R05_multiseed/50085304899/evaluation.md) (att 1) | 1 | Hoàn tất (`100%`) | Kiểm chứng đa seed **V1** (`G25` vs `S70E70`) | `3.700 / 0 / 3.700` | **`S70E70`** (C & M) | `S70E70` thắng cả 2 family (`+97` C, `p = 0,00055`; `+132` M, `p = 0,1401`; `ΔWA < 0`). |
| **R05 (s2)** | [`50085313064`](R05_multiseed/50085313064/evaluation.md) (att 1) | 2 | Hoàn tất (`100%`) | Kiểm chứng đa seed **V1** (`G25` vs `S70E70`) | `3.700 / 0 / 3.700` | **`S70E70`** (C & M) | `S70E70` tiếp tục thắng cả 2 family (`+29` C, `p = 0,0471`; `+215` M, `p = 0,0120`; `ΔWA < 0`). |

---

## 2. Danh mục 15 cấu hình đã kiểm thử

Mọi cấu hình đều sử dụng chiến lược `strategy = "strip"`, `prebuffer = true`, `b_frac = 0.02`, `time_limit = 100`. Cấu hình gốc (**baseline `G25`**) có: `angle_step = 90`, `tries = 3`, `start_ratio = 0.80` (mặc định trong `strip.py`), `sp_expl_frac = 0.90`.

| Config ID | Vòng gốc | `angle_step` | `tries` | `start_ratio` | `sp_expl_frac` | Vai trò & Trạng thái cuối |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| **`G25`** | R01 (mọi vòng) | `90` | `3` | `0.80` | `0.90` | Baseline chuẩn gốc (lưu tại `configs/tuning/baseline_g25.json`) |
| `A45` | R01 | `45` | `3` | `0.80` | `0.90` | Loại — thua đơn điệu trên cả C và M |
| `A30` | R01 | `30` | `3` | `0.80` | `0.90` | Loại — thua đơn điệu trên cả C và M |
| `A15` | R01 | `15` | `3` | `0.80` | `0.90` | Loại toàn cục (chỉ thắng cục bộ ở `concave` nhỏ `[6, 160)`) |
| `T1` | R02 | `90` | `1` | `0.80` | `0.90` | Loại — sụp đổ nặng do `OVER_SAFETY = 0.6` |
| `T2` | R02 | `90` | `2` | `0.80` | `0.90` | Loại — sụp đổ nặng (`244` ca C, `151` ca M) |
| `T4` | R02 | `90` | `4` | `0.80` | `0.90` | Loại — chia nhỏ ngân sách/lượt làm giảm chất lượng cả C & M |
| `S60` | R03 | `90` | `3` | `0.60` | `0.90` | Loại — bắt đầu quá thấp, tăng `WA` trên M |
| `S65` | R03 | `90` | `3` | `0.65` | `0.90` | Loại — dương nhẹ trên C (`+23`) nhưng âm trên M (`-42`) |
| `S70` | R03 | `90` | `3` | `0.70` | `0.90` | Nền tảng tối ưu cho trục `start_ratio` (`+22` C, `+82` M ở R03) |
| `S75` | R03 | `90` | `3` | `0.75` | `0.90` | Loại — ngang `G25` trên C, âm nhẹ trên M |
| `S70E80` | R04 | `90` | `3` | `0.70` | `0.80` | Loại — tốt trên C (`+36`) nhưng hòa/âm trên M (`-10`) |
| **`S70E70`** | **R04 → R05** | **`90`** | **`3`** | **`0.70`** | **`0.70`** | **ĐÃ CHỐT (`configs/final_config.json`) — thắng `G25` trên cả C & M ở `3/3` seed** |
| **`S70E60`** | R04 | `90` | `3` | `0.70` | `0.60` | Dẫn đầu riêng `concave` tại `seed = 0` (`+47`), nhưng hòa/âm trên M (`-6`) |
| `S70T2` | R04 | `90` | `2` | `0.70` | `0.90` | Loại toàn cục — giảm >50% thiệt hại so với `T2` nhưng vẫn còn `106` ca collapse C / `36` ca M |

---

## 3. So sánh toàn bộ 15 cấu hình trên Common Cohort (`seed = 0`, `R01–R04`)

Nguồn: [cumulative_config_summary.csv](R04_sp_expl_frac/50005736808/analysis_outputs/supplementary/cumulative_config_summary.csv), [cumulative_paired_vs_G25.csv](R04_sp_expl_frac/50005736808/analysis_outputs/supplementary/cumulative_paired_vs_G25.csv).

### 3.1. Nhóm `concave` (`N = 1.200`, `Σn_area = 30.645`)

| Hạng | Config (Vòng) | Thay đổi so với `G25` | Total `n` | `ΔΣn` vs `G25` | 95% Boot CI | Mean PR | Norm Score | Total `WA` (M mm²) | `n = 0` |
| ---: | --- | --- | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 1 | **`S70E60`** (R04) | `sr = 0.70, sp_expl_frac = 0.60` | **19.781** | **+47** | **[+20, +74]** | **64,29%** | **64,55%** | **4.189,99** | 0 |
| 2 | `S70E80` (R04) | `sr = 0.70, sp_expl_frac = 0.80` | 19.770 | +36 | [+10, +62] | 64,20% | 64,51% | 4.199,06 | 0 |
| 3 | **`S70E70`** (R04) | `sr = 0.70, sp_expl_frac = 0.70` | 19.765 | +31 | [+4, +58] | 64,26% | 64,50% | 4.192,79 | 0 |
| 4 | `S65` (R03) | `start_ratio = 0.65` | 19.757 | +23 | [-2, +48] | 64,13% | 64,47% | 4.205,32 | 0 |
| 5 | `S70` (R03) | `start_ratio = 0.70` | 19.756 | +22 | [-9, +52] | 64,16% | 64,47% | 4.202,77 | 0 |
| 6 | `G25` (R01) | *baseline* (`90°, tries=3, sr=0.80, expl=0.90`) | 19.734 | 0 | — | 64,10% | 64,40% | 4.209,86 | 0 |
| 7 | `S75` (R03) | `start_ratio = 0.75` | 19.734 | 0 | [-26, +26] | 64,10% | 64,40% | 4.209,00 | 0 |
| 8 | `S60` (R03) | `start_ratio = 0.60` | 19.728 | -6 | [-32, +20] | 64,11% | 64,38% | 4.208,89 | 0 |
| 9 | `T4` (R02) | `tries = 4` | 19.647 | -87 | [-114, -59] | 63,91% | 64,11% | 4.229,17 | 0 |
| 10 | `A45` (R01) | `angle_step = 45` | 19.399 | -335 | [-386, -284] | 63,81% | 63,30% | 4.243,68 | 0 |
| 11 | `A30` (R01) | `angle_step = 30` | 19.268 | -466 | [-527, -404] | 63,78% | 62,87% | 4.249,58 | 0 |
| 12 | `A15` (R01) | `angle_step = 15` | 19.144 | -590 | [-662, -518] | 63,81% | 62,47% | 4.248,05 | 0 |
| 13 | `S70T2` (R04) | `sr = 0.70, tries = 2` | 18.457 | -1.277 | [-1.613, -971] | 61,01% | 60,23% | 4.534,26 | 6 |
| 14 | `T2` (R02) | `tries = 2` | 16.892 | -2.842 | [-3.291, -2.421] | 55,47% | 55,12% | 5.117,83 | 14 |
| 15 | `T1` (R02) | `tries = 1` | 6.788 | -12.946 | [-13.826, -12.068] | 28,13% | 22,15% | 7.956,27 | 442 |

### 3.2. Nhóm `max_polygon` (`N = 600`, `Σn_area = 15.442`)

| Hạng | Config (Vòng) | Thay đổi so với `G25` | Total `n` | `ΔΣn` vs `G25` | 95% Boot CI | Mean PR | Norm Score | Total `WA` (M mm²) | `n = 0` | `ST` |
| ---: | --- | --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | **`S70E70`** (R04) | `sr = 0.70, sp_expl_frac = 0.70` | **9.683** | **+137** | [-56, +344] | **63,60%** | **62,71%** | **2.178,28** | **60** | 42 |
| 2 | `S70` (R03) | `start_ratio = 0.70` | 9.628 | +82 | [-85, +263] | 63,03% | 62,35% | 2.208,14 | 64 | 41 |
| 3 | `S60` (R03) | `start_ratio = 0.60` | 9.560 | +14 | [-161, +201] | 62,53% | 61,91% | 2.231,40 | 67 | 40 |
| 4 | `G25` (R01) | *baseline* (`90°, tries=3, sr=0.80, expl=0.90`) | 9.546 | 0 | — | 63,13% | 61,82% | 2.204,17 | 62 | 39 |
| 5 | `S70E60` (R04) | `sr = 0.70, sp_expl_frac = 0.60` | 9.540 | -6 | [-172, +148] | 62,76% | 61,78% | 2.218,83 | 69 | 42 |
| 6 | `S70E80` (R04) | `sr = 0.70, sp_expl_frac = 0.80` | 9.536 | -10 | [-214, +196] | 63,00% | 61,75% | 2.209,32 | 65 | 47 |
| 7 | `S75` (R03) | `start_ratio = 0.75` | 9.529 | -17 | [-186, +146] | 63,24% | 61,71% | 2.200,06 | **60** | 41 |
| 8 | `S65` (R03) | `start_ratio = 0.65` | 9.504 | -42 | [-259, +172] | 62,58% | 61,55% | 2.233,38 | 69 | 42 |
| 9 | `T4` (R02) | `tries = 4` | 9.356 | -190 | [-390, 0] | 61,77% | 60,59% | 2.275,20 | 68 | 43 |
| 10 | `A45` (R01) | `angle_step = 45` | 9.310 | -236 | [-405, -70] | 62,46% | 60,29% | 2.242,53 | 63 | 45 |
| 11 | `S70T2` (R04) | `sr = 0.70, tries = 2` | 9.094 | -452 | [-752, -158] | 59,15% | 58,89% | 2.395,91 | 72 | 43 |
| 12 | `A30` (R01) | `angle_step = 30` | 9.079 | -467 | [-657, -303] | 61,37% | 58,79% | 2.298,07 | 72 | 43 |
| 13 | `A15` (R01) | `angle_step = 15` | 8.991 | -555 | [-737, -394] | 61,11% | 58,22% | 2.312,91 | 71 | 45 |
| 14 | `T2` (R02) | `tries = 2` | 6.664 | -2.882 | [-3.457, -2.315] | 49,92% | 43,16% | 2.900,33 | 87 | 38 |
| 15 | `T1` (R02) | `tries = 1` | 769 | -8.777 | [-9.528, -8.052] | 6,73% | 4,98% | 5.059,85 | 460 | 41 |

### 3.3. Quy luật thực nghiệm rút ra từ `R01–R04`
- **`angle_step` (R01):** `90°` là tối ưu toàn cục. Giảm bước góc làm tăng chi phí tìm kiếm và giảm mạnh chất lượng trên các bài nhiều mảnh.
- **`tries` (R02) & tương tác `S70T2` (R04):** `tries = 3` là điểm đỉnh rõ rệt với hằng số `OVER_SAFETY = 0.6` hiện tại trong `strip.py`. Dù giảm `start_ratio` về `0.70` (`S70T2`) cắt hơn một nửa thiệt hại so với `T2`, vẫn còn `106` ca collapse trên `concave` và `36` ca trên `max_polygon`.
- **`start_ratio` (R03):** Hạ từ `0.80` xuống `0.70` (`S70`) giảm overshoot lần 1, tạo nền tốt nhất để phối hợp với `sp_expl_frac`.
- **`sp_expl_frac` (R04):** Tăng tỷ trọng pha nén (compression) từ `10%` (`0.90`) lên `30%` (`0.70`) giúp nén thêm bộ ở bài trung bình–lớn mà vẫn giữ đủ thời gian exploration cho đa giác phức tạp nhiều đỉnh — đưa **`S70E70`** trở thành ứng viên toàn cục duy nhất vượt `G25` trên cả hai family.

---

## 4. Kết quả kiểm chứng đa seed cuối cùng (`R05`: `S70E70` vs `G25`, `seed ∈ {0, 1, 2}`)

Để loại trừ nhiễu ngẫu nhiên trên 1 seed (đặc biệt trên `max_polygon` nơi `95% CI` của `seed = 0` còn cắt `0`), vòng **R05** đã chạy độc lập `G25` và `S70E70` trên `seed = 1` (`50085304899`) và `seed = 2` (`50085313064`), sau đó gộp 3 seed (`seed ∈ {0, 1, 2}`) và kiểm định thống kê trên **đơn vị bài toán** (`N = 1.200` C, `N = 600` M; `10.000` paired bootstrap, `20.000` sign-flip permutation — không thổi phồng bậc tự do lên `3 × N`).

Nguồn: [R05_findings.md](R05_multiseed/R05_findings.md), [per_seed_paired.csv](R05_multiseed/pooled_analysis/per_seed_paired.csv), [pooled_3seed_primary.csv](R05_multiseed/pooled_analysis/pooled_3seed_primary.csv).

### 4.1. Kết quả chi tiết từng seed (`S70E70` vs `G25`)

| Family | Seed | `G25` `total_n` | `S70E70` `total_n` | `ΔΣn` (`%`) | 95% Boot CI (`ΔΣn`) | `perm_p` / `sign_p` | `W / T / L` | `ΔΣWA` (M mm²) | `ΔMeanPR` |
| --- | ---: | ---: | ---: | ---: | --- | --- | --- | ---: | ---: |
| `concave` (`N=1.200`) | 0 | 19.734 | 19.765 | **+31** (+0,16%) | [+4,0, +57,0] | `0,0263` / `0,0120` | 98 / 1.037 / 65 | -17,07 | +0,161% |
| `concave` (`N=1.200`) | 1 | 19.654 | 19.751 | **+97** (+0,49%) | [+27,0, +207,0] | `0,00055` / `0,00075` | 113 / 1.020 / 67 | -27,21 | +0,253% |
| `concave` (`N=1.200`) | 2 | 19.730 | 19.759 | **+29** (+0,15%) | [+1,0, +57,0] | `0,0471` / `0,0486` | 108 / 1.012 / 80 | -13,96 | +0,122% |
| `max_polygon` (`N=600`) | 0 | 9.546 | 9.683 | **+137** (+1,44%) | [-54,0, +346,0] | `0,1858` / `0,3966` | 49 / 511 / 40 | -25,88 | +0,474% |
| `max_polygon` (`N=600`) | 1 | 9.473 | 9.605 | **+132** (+1,39%) | [-29,0, +317,0] | `0,1401` / `0,0805` | 45 / 526 / 29 | -40,04 | +0,805% |
| `max_polygon` (`N=600`) | 2 | 9.404 | 9.619 | **+215** (+2,29%) | [+58,0, +404,0] | `0,0120` / `0,0503` | 52 / 515 / 33 | -46,12 | +0,885% |

### 4.2. Tổng hợp gộp 3 seed (Đơn vị bài toán)

| Family (`N` bài / `3N` lượt mỗi cfg) | Tổng `n` 3 seed (`G25 → S70E70`) | **`ΔΣn` 3 seed** (`95% CI`) | **`Δ̄Σn` / seed** (`95% CI`) | `perm_p` / `sign_p` | `W / T / L` (bài toán) | **`ΔΣWA` 3 seed** (`95% CI`) | `ΔMeanPR` | Seed thắng |
| --- | ---: | --- | --- | --- | --- | --- | ---: | ---: |
| **`concave`** (`1.200` / `3.600`) | `59.118 → 59.275` | **`+157`** (`[+69,0, +285,0]`) | **`+52,33`** (`[+23,0, +95,0]`) | **`0,00015`** / **`0,000064`** | `200 / 873 / 127` | **`-58,24M mm²`** (`[-85,98M, -32,23M]`) | `+0,179%` | **`3 / 3`** |
| **`max_polygon`** (`600` / `1.800`) | `28.423 → 28.907` | **`+484`** (`[+153,0, +869,0]`) | **`+161,33`** (`[+51,0, +289,7]`) | **`0,00515`** / **`0,00763`** | `94 / 446 / 60` | **`-112,04M mm²`** (`[-223,65M, -5,16M]`) | `+0,721%` | **`3 / 3`** |

### 4.3. Độ bền vững, Độ tin cậy & Runtime
- **Không phụ thuộc ngoại lệ hay lệch phần cứng CPU** ([pooled_robustness.csv](R05_multiseed/pooled_analysis/pooled_robustness.csv)):
  - `same_cpu_model`: **`+22,33`/seed** trên `concave` (`N = 578`, `p = 0,0087`) và **`+130,00`/seed** trên `max_polygon` (`N = 311`, `p = 0,0126`).
  - `exclude_top5_abs`: **`+33,67`/seed** (`p = 0,00015`) trên `concave`; **`+52,67`/seed** (`sign_p = 0,0215`) trên `max_polygon`.
  - `exclude_any_ST`: **`+52,33`/seed** trên `concave`; **`+133,00`/seed** (`p = 0,00835`) trên `max_polygon`.
  - `exclude_any_n0`: **`+52,33`/seed** trên `concave`; **`+47,33`/seed** (`p = 0,02925`) trên `max_polygon`.
- **Phân tầng độ phức tạp** ([pooled_by_complexity.csv](R05_multiseed/pooled_analysis/pooled_by_complexity.csv)): Lợi thế của `S70E70` tập trung đúng ở các bài trung bình–khó: `[160, 427)` (`+37`) & `[427, 961)` (`+75`) trên `concave`, và `[760, 1560)` (`+124`) & `[1560, 3200]` (`+374`) trên `max_polygon`.
- **Độ ổn định & Thời gian chạy:** Giảm `n = 0` trên `max_polygon` (`182` vs `193`, cứu `34` ca `0 → >0` so với `23` ca `>0 → 0`), giảm `fallback_used` (`96` vs `110` trên M; `263` vs `267` trên C), và giữ nguyên thời gian chạy (`Δrt` trung vị cùng CPU `-0,027 s` trên C, `-0,005 s` trên M). `ST` trên `max_polygon` là `126` (`7,00%`) vs `121` (`6,72%`), nằm trong biên dao động ngẫu nhiên của cụm `~40` ca `ST` cố hữu.

---

## 5. Kết luận cuối cùng & Cấu hình đề xuất

### 5.1. Đánh giá theo bộ tiêu chí chốt cấu hình ([decision_gate.csv](R05_multiseed/pooled_analysis/decision_gate.csv))

| Tiêu chí (`R05_proposal.md` §4) | Kết quả thực nghiệm (`seed ∈ {0, 1, 2}`) | Trạng thái |
| --- | --- | --- |
| 1. Toàn vẹn R05 (`100%` coverage, `0` invalid, `6/6 MATCHED`, `oversize 100/100`) | Cả `50085304899` và `50085313064` đạt tuyệt đối `3.700/3.700`, `0` lỗi | **ĐẠT** |
| 2. Tổng `ΔΣn` 3 seed dương trên cả 2 family | C: **`+157`** (`p = 0,00015`); M: **`+484`** (`p = 0,00515`) | **ĐẠT** |
| 3. Tổng `ΔΣWA` 3 seed âm trên cả 2 family | C: **`-58,24M mm²`**; M: **`-112,04M mm²`** | **ĐẠT** |
| 4. Thắng ít nhất `2/3` seed trên mỗi family | C: **`3/3`**; M: **`3/3`** | **ĐẠT** |
| 5. Không tăng `n = 0` và `ST` | `n = 0` giảm (`182 vs 193` M, `0 vs 0` C); `ST` nhích `+5/1.800` (`126 vs 121` M) trong nhiễu cụm `~40` | **LƯU Ý NHỎ** |
| 6. Bền vững trên `same_cpu_model` và `exclude_top5_abs` | Dương trên cả 2 phép kiểm ở cả 2 family | **ĐẠT** |

### 5.2. Cấu hình tối ưu toàn cục đã áp dụng (`S70E70`)

**Đã cập nhật [configs/final_config.json](../../configs/final_config.json) từ `G25` lên `S70E70`** (bản baseline `G25` gốc được giữ tại [configs/tuning/baseline_g25.json](../../configs/tuning/baseline_g25.json) để bảo toàn tính tái lập cho pipeline benchmark `R01–R05`):

```json
{
  "strategy": "strip",
  "options": {
    "angle_step": 90,
    "tries": 3,
    "start_ratio": 0.7,
    "sp_expl_frac": 0.7,
    "prebuffer": true,
    "b_frac": 0.02
  },
  "time_limit": 100
}
```

### 5.3. Cấu hình tốt nhất theo từng nhóm bài toán & Lộ trình tiếp theo

| Nhóm dữ liệu | Cấu hình đề xuất | Ghi chú |
| --- | --- | --- |
| **Toàn cục (một cấu hình duy nhất)** | **`S70E70`** | Đã kiểm chứng đa seed (`3/3` seed thắng `G25` trên cả `concave` và `max_polygon`). |
| Riêng `concave` | `S70E60` (point est. `seed=0`) / **`S70E70`** (đã kiểm chứng đa seed) | `S70E60` nhỉnh hơn `S70E70` `+16` bộ ở `seed = 0`, chưa chạy đa seed. |
| Riêng `max_polygon` | **`S70E70`** | Vượt trội toàn bảng `R01–R04` và thắng `3/3` seed ở R05 (`+484` bộ / 3 seed). |
| Riêng `oversize` | Mọi cấu hình `strip` (`100/100` `n = 0`) | Xử lý tự động tại tầng giám sát `supervise.py`. |

**Hướng phát triển tiếp theo (nhánh cải tiến mã nguồn, sau khi chốt `configs/final_config.json`):**
1. Nâng `OVER_SAFETY` trên lần thử cuối (`nesting_core/strategy/strip.py:95, 176`) để loại bỏ collapse và mở khóa tiềm năng của `tries = 2`.
2. Loại bỏ `greedy_b` trùng lặp và gắn profiling 8 pha thời gian nội bộ để xử lý dứt điểm cụm `~40` ca `supervisor_timeout` và `~16` ca `clean_fb_attNone` trên `max_polygon`.
3. Kiểm chứng lại trên `time_limit = 120 s` (giới hạn thực tế cuộc thi).

---

## 6. Tài liệu & Dữ liệu tham chiếu

- **R01 (`angle_step`):** [R01_findings.md](R01_angle_step/R01_findings.md) · [R02_proposal.md](R01_angle_step/R02_proposal.md) · [evaluation.md](R01_angle_step/49613561629/evaluation.md)
- **R02 (`tries`):** [R02_findings.md](R02_tries/R02_findings.md) · [R03_proposal.md](R02_tries/R03_proposal.md) · [evaluation.md](R02_tries/49765297420/evaluation.md)
- **R03 (`start_ratio`):** [R03_findings.md](R03_start_ratio/R03_findings.md) · [R04_proposal.md](R03_start_ratio/R04_proposal.md) · [evaluation.md](R03_start_ratio/49896316119/evaluation.md)
- **R04 (`sp_expl_frac` & `S70T2`):** [R04_findings.md](R04_sp_expl_frac/R04_findings.md) · [R05_proposal.md](R04_sp_expl_frac/R05_proposal.md) · [evaluation.md](R04_sp_expl_frac/50005736808/evaluation.md)
- **R05 (Đa seed `seed ∈ {0, 1, 2}`):** [R05_findings.md](R05_multiseed/R05_findings.md) · [s1 evaluation.md](R05_multiseed/50085304899/evaluation.md) · [s2 evaluation.md](R05_multiseed/50085313064/evaluation.md) · [pooled_analysis/](R05_multiseed/pooled_analysis/)
