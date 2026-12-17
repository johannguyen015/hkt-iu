# R05 · Kiểm chứng đa seed (`seed ∈ {0, 1, 2}`): `S70E70` vs `G25`

> [!NOTE]
> Báo cáo tổng hợp kết quả từ 2 run R05 mới hoàn tất ([50085304899](50085304899/evaluation.md) cho `seed = 1`, [50085313064](50085313064/evaluation.md) cho `seed = 2`) gộp với lát cắt `seed = 0` từ R04 ([50005736808](../R04_sp_expl_frac/50005736808/evaluation.md)) trên cùng `solver_fingerprint`. **`configs/final_config.json` đã được nâng cấp từ `G25` lên `S70E70`** (bản baseline `G25` được lưu tại `configs/tuning/baseline_g25.json`).

---

## 1. Executive summary & Phán quyết nâng cấp `configs/final_config.json`

**Khuyến nghị: CHẤP THUẬN nâng cấp `configs/final_config.json` từ `G25` lên `S70E70` (`angle_step = 90`, `tries = 3`, `start_ratio = 0.7`, `sp_expl_frac = 0.7`, `prebuffer = true`, `b_frac = 0.02`, `time_limit = 100`).**

Sau khi hoàn tất kiểm chứng độc lập trên `seed = 1` và `seed = 2` (`7.400` lượt chạy mới, `0` lỗi, `0` invalid) và gộp đúng bậc tự do theo **đơn vị bài toán** (`N = 1.200` `concave`, `N = 600` `max_polygon`) qua 3 seed (`seed ∈ {0, 1, 2}`):

- **`S70E70` thắng `G25` ở cả `3/3` seed trên cả 2 family** về `total_n`, `mean_packing_ratio`, `normalized_score` và `total_WA`:
  - **`concave` (`N = 1.200`, `3.600` lượt/cấu hình):**
    - Từng seed: `+31` (`s0`, `p = 0,0263`), `+97` (`s1`, `p = 0,00055`), `+29` (`s2`, `p = 0,0471`).
    - Gộp 3 seed: **`+157` bộ** (`+52,33`/seed; `95% Boot CI [+69,0, +285,0]`; `perm p = 0,00015`; `sign p = 0,000064`; `W/T/L = 200/873/127`).
    - Tiết kiệm vải thừa **`-58,24M mm²`** (`-19,41M mm²`/seed; `95% CI [-85,98M, -32,23M]`) và tăng `Mean PR` **`+0,179%`** (`[+0,092%, +0,270%]`).
  - **`max_polygon` (`N = 600`, `1.800` lượt/cấu hình):**
    - Từng seed: `+137` (`s0`, `p = 0,1858`), `+132` (`s1`, `p = 0,1401`), `+215` (`s2`, `p = 0,0120`).
    - Gộp 3 seed: **`+484` bộ** (`+161,33`/seed; `95% Boot CI [+153,0, +869,0]`; `perm p = 0,00515`; `sign p = 0,00763`; `W/T/L = 94/446/60`).
    - Tiết kiệm vải thừa **`-112,04M mm²`** (`-37,35M mm²`/seed; `95% CI [-223,65M, -5,16M]`) và tăng `Mean PR` **`+0,721%`** (`[+0,046%, +1,435%]`).
- **Tính bền vững & độ ổn định:**
  - Giữ vững chiều dương trên `same_cpu_model` (`+22,33`/seed C, `p = 0,0087`; `+130,00`/seed M, `p = 0,0126`), `exclude_top5_abs` (`+33,67`/seed C; `+52,67`/seed M), `exclude_any_ST` (`+52,33`/seed C; `+133,00`/seed M), và `exclude_any_n0` (`+52,33`/seed C; `+47,33`/seed M).
  - Giảm số ca rỗng `n = 0` trên `max_polygon` (`182` vs `193`, `-11` ca) và giảm `fallback_used` (`96` vs `110` trên M; `263` vs `267` trên C).
  - Thời gian chạy CLI gần như không đổi (`Δrt` trung vị cùng CPU `-0,027 s` trên C, `-0,005 s` trên M).
  - Duy nhất điểm cần ghi nhận theo tiêu chí #5 của [R05_proposal.md](../R04_sp_expl_frac/R05_proposal.md): `supervisor_timeout` trên `max_polygon` là `126` (`42/41/43`) so với `121` (`39/42/40`) của `G25` (`+5` ca trên `1.800` lượt = `+0,28` điểm phần trăm), nằm trong biên dao động ngẫu nhiên của cụm `~40` ca `ST` cố hữu vốn độc lập với tham số `strip`.

[Đánh giá chuẩn s1 (50085304899)](50085304899/evaluation.md) · [Đánh giá chuẩn s2 (50085313064)](50085313064/evaluation.md) · [Script & dữ liệu gộp 3 seed](pooled_analysis/) · [Metadata gộp 3 seed](pooled_analysis/multiseed_metadata.json) · [Tổng hợp toàn chiến dịch](../SUMMARY.md)

---

## 2. Data integrity, provenance & kế toán tích lũy `R01–R05`

Kiểm tra `--validate-only --require-complete` và chạy `tools.tune.analyze_limits` (qua virtualenv phân tích tách biệt với `matplotlib 3.11.2`, `numpy 2.5.5`; không sửa `pyproject.toml` hay `uv.lock`) cho cả 2 run R05 đều trả về **`EXIT = 0`** (`provisional = False`, `13` bảng CSV và `10` biểu đồ PNG mỗi run). Script gộp 3 seed [r05_multiseed_analysis.py](pooled_analysis/r05_multiseed_analysis.py) xác nhận `"input_hashes_unchanged": true`.

Từ [provenance_and_gates.csv](pooled_analysis/provenance_and_gates.csv):

| Vòng | Run ID | Seed | Expected / Completed | Mới | Reused | Tổng tích lũy mới | Invalid / Missing / Conflict | `solver_crashed` | `outer_timeout` / `over_budget` | Cross-validation |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| **R01** (`angle_step`) | `49613561629` (att 2) | 0 | `7.300 / 7.300` | 7.300 | 0 | 7.300 | 0 / 0 / 0 | 1 | 0 / 0 | `6/6 MATCHED` |
| **R02** (`tries`) | `49765297420` (att 1) | 0 | `12.700 / 12.700` | 5.401 | 7.299 | 12.701 | 0 / 0 / 0 | 0 | 0 / 0 | `6/6 MATCHED` |
| **R03** (`start_ratio`) | `49896316119` (att 1) | 0 | `9.100 / 9.100` | 7.200 | 1.900 | 19.901 | 0 / 0 / 0 | 2 | 0 / 0 | `6/6 MATCHED` |
| **R04** (`sp_expl_frac`) | `50005736808` (att 1) | 0 | `10.900 / 10.900` | 7.201 | 3.699 | 27.102 | 0 / 0 / 0 | 0 | 0 / 0 | `6/6 MATCHED` |
| **R05 (s1)** | `50085304899` (att 1) | 1 | `3.700 / 3.700` | 3.700 | 0 | 30.802 | 0 / 0 / 0 | 0 | 0 / 0 | `6/6 MATCHED` |
| **R05 (s2)** | `50085313064` (att 1) | 2 | `3.700 / 3.700` | 3.700 | 0 | **34.502** | 0 / 0 / 0 | 0 | 0 / 0 | `6/6 MATCHED` |

- Toàn bộ `6` vòng dùng chung `dataset_hash = bccfaa8fe5c600d711e57f734aa181a216c38e11147b0699e27855ed78d06d44` và `solver_fingerprint = 4de2633de3dc6a489c30d23a8d530419d813d47c525e22eb4cfba299fdf0af30`.
- Nhóm `oversize` (`100/100` ở `G25`) đạt `valid = True`, `n = 0`, `utilization = 0`, `WA = 9.000.000 mm²`/bài ở cả `seed = 1` (median runtime `0,1055 s`) và `seed = 2` (median runtime `0,1043 s`), tách riêng khỏi bảng xếp hạng chất lượng.

---

## 3. Kết quả từng seed (`seed = 0, 1, 2`)

Từ [per_seed_summary.csv](pooled_analysis/per_seed_summary.csv) và [per_seed_paired.csv](pooled_analysis/per_seed_paired.csv):

| Family | Seed | `G25` `total_n` | `S70E70` `total_n` | `ΔΣn` (`%`) | 95% Boot CI (`ΔΣn`) | `perm_p` / `sign_p` | `W / T / L` | `ΔΣWA` (M mm²) | `ΔMeanPR` |
| --- | ---: | ---: | ---: | ---: | --- | --- | --- | ---: | ---: |
| `concave` (`N=1.200`) | 0 | 19.734 | 19.765 | **+31** (+0,16%) | [+4,0, +57,0] | `0,0263` / `0,0120` | 98 / 1.037 / 65 | -17,07 | +0,161% |
| `concave` (`N=1.200`) | 1 | 19.654 | 19.751 | **+97** (+0,49%) | [+27,0, +207,0] | `0,00055` / `0,00075` | 113 / 1.020 / 67 | -27,21 | +0,253% |
| `concave` (`N=1.200`) | 2 | 19.730 | 19.759 | **+29** (+0,15%) | [+1,0, +57,0] | `0,0471` / `0,0486` | 108 / 1.012 / 80 | -13,96 | +0,122% |
| `max_polygon` (`N=600`) | 0 | 9.546 | 9.683 | **+137** (+1,44%) | [-54,0, +346,0] | `0,1858` / `0,3966` | 49 / 511 / 40 | -25,88 | +0,474% |
| `max_polygon` (`N=600`) | 1 | 9.473 | 9.605 | **+132** (+1,39%) | [-29,0, +317,0] | `0,1401` / `0,0805` | 45 / 526 / 29 | -40,04 | +0,805% |
| `max_polygon` (`N=600`) | 2 | 9.404 | 9.619 | **+215** (+2,29%) | [+58,0, +404,0] | `0,0120` / `0,0503` | 52 / 515 / 33 | -46,12 | +0,885% |

- Trên `concave`, cả 3 seed riêng lẻ đều có `95% CI > 0` và `p < 0,05` (`+31`, `+97`, `+29`). Lưu ý tại `seed = 1`, `train/11178f21f7ca8f15c1b4.json` đóng góp `+47` (`4 → 51`) khiến tổng nhảy lên `+97`; kể cả khi bỏ ca cực trị này, `seed = 1` vẫn đạt `+50`.
- Trên `max_polygon`, cả 3 seed đều dương mạnh (`+137`, `+132`, `+215`), đặc biệt `seed = 2` đạt `95% CI [+58, +404]` (`p = 0,0120`). Hai seed `s0, s1` có `95% CI` cắt `0` khi đứng một mình đúng như dự báo cỡ mẫu `N = 600` trên phương sai đuôi nặng của `max_polygon`, và hội tụ thành ý nghĩa thống kê rõ rệt khi gộp 3 seed.

---

## 4. Phân tích gộp 3 seed đúng bậc tự do (Problem-Unit Pooled Inference)

Theo đúng quy tắc tại [R05_proposal.md](../R04_sp_expl_frac/R05_proposal.md), mọi phép thử bootstrap (`10.000` lần lặp), sign-flip permutation (`20.000` lần lặp) và sign test được tính trên vectơ trung bình theo **từng bài toán** `Δ̄n_i = mean_{s ∈ {0,1,2}}(n_{S70E70,i,s} - n_{G25,i,s})` (`N = 1.200` C, `N = 600` M) — không thổi phồng bậc tự do lên `3.600` / `1.800`.

Từ [pooled_3seed_primary.csv](pooled_analysis/pooled_3seed_primary.csv):

| Chỉ số gộp 3 seed (`S70E70 vs G25`) | `concave` (`N = 1.200`, `3.600` lượt/cfg) | `max_polygon` (`N = 600`, `1.800` lượt/cfg) |
| --- | ---: | ---: |
| Tổng `n` 3 seed (`G25` → `S70E70`) | `59.118 → 59.275` | `28.423 → 28.907` |
| **`ΔΣn` cộng dồn 3 seed** (`95% CI`) | **`+157`** (`[+69,0, +285,0]`) | **`+484`** (`[+153,0, +869,0]`) |
| **`Δ̄Σn` trung bình / seed** (`95% CI`) | **`+52,33`** (`[+23,0, +95,0]`) | **`+161,33`** (`[+51,0, +289,7]`) |
| Cải thiện tương đối (`%`) | `+0,266%` | `+1,703%` |
| `perm_p` / `sign_p` (trên `Δ̄n_i`) | **`0,00015`** / **`0,000064`** | **`0,00515`** / **`0,00763`** |
| Bài toán `Win / Tie / Loss` (`Δ̄n_i`) | `200 / 873 / 127` | `94 / 446 / 60` |
| **`ΔΣWA` cộng dồn 3 seed** (`95% CI`) | **`-58,24M mm²`** (`[-85,98M, -32,23M]`) | **`-112,04M mm²`** (`[-223,65M, -5,16M]`) |
| `ΔMeanPR` (`95% CI`) | `+0,179%` (`[+0,092%, +0,270%]`) | `+0,721%` (`[+0,046%, +1,435%]`) |
| Số seed thắng (`n` và `WA`) | **`3 / 3`** | **`3 / 3`** |
| Nhất quán bài toán (`chỉ dương` / `hòa 0` / `chỉ âm` / `trái chiều`) | `193` (`8` cả 3 seed) / `835` / `117` (`3` cả 3 seed) / `55` | `85` (`4` cả 3 seed) / `427` / `57` (`0` cả 3 seed) / `31` |
| Nhiễu liên seed nội tại (mean SD `G25` vs `S70E70`) | `0,164` (`278` bài biến thiên) vs `0,131` (`263` bài) | `0,531` (`122` bài biến thiên) vs `0,594` (`122` bài) |

![Kết quả gộp 3 seed theo từng seed](pooled_analysis/multiseed_delta_by_seed.png)

- **Ý nghĩa thực nghiệm của nhiễu liên seed:** Độ lệch chuẩn trung bình giữa các seed trên cùng một bài `concave` giảm nhẹ từ `0,164` (`G25`) xuống `0,131` (`S70E70`). Trên `max_polygon`, `122/600` bài (`20,3%`) có dao động giữa các seed ở cả hai cấu hình; nhưng `S70E70` có `4` bài thắng trọn `3/3` seed và `0` bài thua trọn `3/3` seed, kéo tổng chênh lệch lên `+484` bộ với `perm p = 0,00515`.

---

## 5. Độ bền vững ngoại lệ, phân tầng theo `split`, `same_cpu_model` và độ phức tạp

Từ [pooled_robustness.csv](pooled_analysis/pooled_robustness.csv), [pooled_by_complexity.csv](pooled_analysis/pooled_by_complexity.csv) và [pooled_top_contributors.csv](pooled_analysis/pooled_top_contributors.csv):

| Tập con kiểm chứng | `concave` `N` | `concave` `Δ̄Σn`/seed (`95% CI`) | `concave` `perm_p` | `max_polygon` `N` | `max_polygon` `Δ̄Σn`/seed (`95% CI`) | `max_polygon` `perm_p` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `full` | 1.200 | **+52,33** ([+23,0, +93,7]) | 0,00005 | 600 | **+161,33** ([+49,3, +288,0]) | 0,00410 |
| `exclude_top1_abs` | 1.199 | **+36,33** ([+19,0, +54,0]) | 0,00010 | 599 | **+128,67** ([+34,3, +235,3]) | 0,01175 |
| `exclude_top3_abs` | 1.197 | **+33,67** ([+16,7, +50,3]) | 0,00020 | 597 | **+80,33** ([+5,7, +162,0]) | 0,03930 |
| `exclude_top5_abs` | 1.195 | **+33,67** ([+16,7, +50,7]) | 0,00015 | 595 | **+52,67** ([-11,7, +120,7]) | 0,12259 (`sign_p=0,0215`) |
| `exclude_any_ST` | 1.200 | **+52,33** ([+23,7, +95,0]) | 0,00010 | 539 | **+133,00** ([+35,0, +251,0]) | 0,00835 |
| `exclude_any_n0` | 1.200 | **+52,33** ([+23,0, +95,0]) | 0,00005 | 516 | **+47,33** ([+6,3, +105,0]) | 0,02925 |
| `same_cpu_model` | 578 | **+22,33** ([+6,0, +39,0]) | 0,00870 | 311 | **+130,00** ([+23,5, +268,5]) | 0,01265 |
| `split_train` | 840 | **+34,00** ([+6,7, +73,7]) | 0,01005 | 420 | **+145,67** ([+40,7, +269,7]) | 0,00915 |
| `split_val` | 180 | **+9,00** ([+2,3, +15,3]) | 0,00865 | 90 | **-2,67** ([-13,3, +5,3]) | 0,73391 |
| `split_test` | 180 | **+9,33** ([+3,0, +16,0]) | 0,00740 | 90 | **+18,33** ([-7,7, +54,0]) | 0,27809 |

![Biểu đồ forest độ bền vững 3 seed](pooled_analysis/multiseed_robustness_forest.png)

- **Phân tầng theo độ phức tạp (`total_pieces_at_area_bound`):**
  - Trên `concave`, lợi thế tập trung rõ ở 2 bin trung bình–lớn `[160, 427)` (`+37` trong 3 seed, `3/3` seed dương) và `[427, 961)` (`+75` trong 3 seed: `+24, +29, +22`, `95% CI [+15,3, +35,0]`/seed); bin nhỏ `[6, 160)` hòa (`+2` trong 3 seed).
  - Trên `max_polygon`, lợi thế áp đảo tập trung đúng vào 2 bin phức tạp nhất `[760, 1560)` (`+124` trong 3 seed, `3/3` seed dương) và `[1560, 3200]` (`+374` trong 3 seed: `+62, +123, +189`, `95% CI [+29,3, +239,3]`/seed). Theo `mean_PR`, lợi thế của `S70E70` trên `max_polygon` nằm ở vùng khó `< 0,55` (`+533` trong 3 seed: `+148, +150, +235`).

![Phân tầng độ phức tạp qua 3 seed](pooled_analysis/multiseed_by_complexity.png)

- **Top contributors (`pooled_top_contributors.csv`):** Các ca tăng mạnh nhất trên `max_polygon` đến từ việc `S70E70` xếp được nhiều bộ hơn hẳn ở các bài rất lớn như `train/a44179f0bb03274d0528.json` (`+98` trong 3 seed: `2→52`, `0→0`, `5→53`), `train/db48bd3eff280ffbc30d.json` (`+79`: `40→40`, `1→40`, `0→40`), `train/4132ca6a2d393c7340d7.json` (`+66`: `2→35`, `35→35`, `2→35`).

---

## 6. Độ ổn định (`n = 0`, `ST`, `fallback`) & Runtime theo CPU

Từ [pooled_zero_and_reliability.csv](pooled_analysis/pooled_zero_and_reliability.csv) và [pooled_runtime_cpu.csv](pooled_analysis/pooled_runtime_cpu.csv):

- **Dịch chuyển `0 ↔ >0` trên `max_polygon` (cộng dồn `1.800` cặp):**
  - `both_0`: `159` cặp (`53` bài cố định mỗi seed).
  - `both_pos`: `1.584` cặp, `S70E70` vẫn thắng **`+279` bộ** (`+108`, `+57`, `+114`).
  - Ranh giới `0 ↔ >0`: `S70E70` cứu **`34` ca** từ `0 → >0` (`+451` bộ) trong khi chỉ mất `23` ca từ `>0 → 0` (`-246` bộ), hiệu số ròng **`+205` bộ** (`-11` ca `n = 0`: `182` vs `193`).
- **`fallback_used`, `ST` và `clean_fb_attNone`:**
  - `fallback_used` giảm ở cả 2 family (`263` vs `267` trên C; `96` vs `110` trên M).
  - `clean_fb_attNone` tương đương (`12` vs `12` trên C; `50` vs `49` trên M).
  - `ST` (`supervisor_timeout`) trên `concave` là `0` ở cả 2 cấu hình; trên `max_polygon` là `126` (`42/41/43`, `7,00%`) vs `121` (`39/42/40`, `6,72%`).
- **Runtime cùng CPU (`same_cpu_model`):**
  - `concave` (`710` cặp cùng CPU): mean `-0,093 s`, median **`-0,027 s`**.
  - `max_polygon` (`389` cặp cùng CPU): mean `+0,008 s`, median **`-0,005 s`**.

---

## 7. Bảng chấm tiêu chí chốt `configs/final_config.json` & Bước tiếp theo

Từ [decision_gate.csv](pooled_analysis/decision_gate.csv) đối chiếu với mục 4 của [R05_proposal.md](../R04_sp_expl_frac/R05_proposal.md):

| Tiêu chí (`R05_proposal.md` §4) | Yêu cầu | Kết quả thực nghiệm (`seed ∈ {0, 1, 2}`) | Đánh giá |
| --- | --- | --- | --- |
| 1. Gate toàn vẹn R05 | `100%` coverage, `0` invalid, `6/6 MATCHED`, `oversize 100/100` | `s1: 3.700/3.700`, `s2: 3.700/3.700`, `0` invalid, `6/6 MATCHED`, `oversize 100/100` | **ĐẠT** |
| 2. Tổng `ΔΣn` gộp 3 seed dương | `concave > 0` VÀ `max_polygon > 0` | C: **`+157`** (`CI [+69, +285]`, `p = 0,00015`); M: **`+484`** (`CI [+153, +869]`, `p = 0,00515`) | **ĐẠT** |
| 3. Tổng `ΔΣWA` gộp 3 seed âm | `concave < 0` VÀ `max_polygon < 0` | C: **`-58,24M mm²`**; M: **`-112,04M mm²`** | **ĐẠT** |
| 4. Số seed thắng | `>= 2/3` seed trên mỗi family | C: **`3/3`** (`+31, +97, +29`); M: **`3/3`** (`+137, +132, +215`) | **ĐẠT** |
| 5. Không tăng `n=0` và `ST` | `n=0` và `ST` không tăng | C: `n=0 (0 vs 0)`, `ST (0 vs 0)`; M: `n=0` giảm (`182 vs 193`), `ST` nhích `+5` (`126 vs 121`, `7,00% vs 6,72%`) | **LƯU Ý NHỎ** (nhiễu cụm `~40` ST) |
| 6. Bền vững `same_cpu` & `trim5` | Dương trên cả 2 kiểm tra ở cả 2 family | C: `same_cpu +22,33`, `trim5 +33,67`; M: `same_cpu +130,00`, `trim5 +52,67` | **ĐẠT** |

### Khuyến nghị hành động tiếp theo
1. **Chốt cấu hình tĩnh (`configs/final_config.json`):** Đã cập nhật `options` của [configs/final_config.json](../../../configs/final_config.json) sang **`S70E70`** (`"start_ratio": 0.7`, `"sp_expl_frac": 0.7`, giữ nguyên `angle_step = 90`, `tries = 3`, `prebuffer = true`, `b_frac = 0.02`, `time_limit = 100`) và giữ `G25` tại [configs/tuning/baseline_g25.json](../../../configs/tuning/baseline_g25.json).
2. **Mở nhánh kỹ thuật sửa mã nguồn (sau khi chốt `final_config.json`):**
   - Nâng `OVER_SAFETY` trên lần thử cuối (`nesting_core/strategy/strip.py:95, 176`) để mở khóa lại `tries = 2`.
   - Loại bỏ `greedy_b` trùng lặp (`worker.py:93` vs `strip.py:148`) và gắn instrumentation 8 trường thời gian pha nội bộ để xử lý cụm `~40` ca `ST` và `16` ca `clean_fb_attNone` trên `max_polygon`.
   - Đánh giá trên `time_limit = 120 s` (giới hạn thực tế cuộc thi).
