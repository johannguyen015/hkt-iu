# R04 · Đề xuất vòng tiếp theo & Đánh giá chuyển sang kiểm chứng bộ tham số tối ưu

> [!NOTE]
> Tài liệu này chỉ đề xuất thiết kế thực nghiệm dựa trên bằng chứng tích lũy R01–R03 ([R03_findings.md](R03_findings.md)). **Chưa tạo `configs/tuning/rounds/R04_*.json`, chưa sửa `configs/final_config.json` hoặc mã nguồn solver, và chưa dispatch workflow run R04.**

---

## 1. Đánh giá chiến lược trọng tâm: Tiếp tục quét tham số hay chuyển sang kiểm chứng?

Sau 3 vòng (`19.901` lượt thực thi trên `11` cấu hình tại `seed = 0`), kết quả tích lũy đặt ra hai sự thật rõ ràng:
1. **Quét đơn biến quanh `G25` trên 3 trục `(angle_step, tries, start_ratio)` đã hội tụ:** Biên độ cải thiện tối đa tìm được chỉ đạt `+0,12%` (`concave`) và `+0,86%` (`max_polygon`) — nhỏ hơn hoặc ngang bằng sàn nhiễu run-to-run (`3,22%` và `6,95%` cặp cùng `first_guess` khác `n`). Việc vi chỉnh nhỏ hơn trên 3 trục này không còn hiệu quả chi phí.
2. **Chưa thể chốt ngay `S70` vào `configs/final_config.json` mà không kiểm chứng đa seed:** Trên dữ liệu `seed = 0`, toàn bộ các 95% CI của `S70 vs G25` đều cắt qua `0` (`perm p = 0,179` trên C; `perm p = 0,376` trên M) và trên `max_polygon` độ lệch `+82` đảo chiều thành `-23` khi loại 5 cặp cực trị.

Vì vậy, **câu trả lời chiến lược phụ thuộc vào quỹ thời gian & runner-hours còn lại cho giai đoạn tuning:**

- **Lộ trình khuyến nghị (Nếu còn ngân sách cho 1 vòng tối ưu cuối + 1 đợt kiểm chứng đa seed):**
  - Chạy **R04 theo Phương án A2** (quét `sp_expl_frac` trên nền `S70` — trục tham số chính cuối cùng chưa từng đo trên `HKT-Limits-10000-v1` — kèm đúng 1 nhánh tương tác `S70T2`), rồi dùng **R05** để kiểm chứng đa seed (`seed ∈ {1, 2}`) giữa `G25` và ứng viên thắng cuộc (`S70` hoặc `S70E*`/`S70T2`).
- **Lộ trình chuyển thẳng sang kiểm chứng (Nếu ưu tiên chốt sớm `configs/final_config.json` hoặc tiết kiệm quota):**
  - **Không quét thêm tham số mới**, chuyển thẳng sang **Phương án B1** (kiểm chứng đa seed trực tiếp `G25 vs S70` ở `seed = 1` và `seed = 2`). Nếu `S70` thắng/hòa ổn định qua `seed ∈ {0, 1, 2}`, cập nhật `configs/final_config.json` và khép lại giai đoạn quét tham số đơn `strip`.

---

## 2. Tham số và tổ hợp tham số cần khảo sát (nếu chạy Phương án A)

Mọi cấu hình đề xuất dưới đây đều **giữ nguyên `solver_fingerprint`** (`4de2633de3dc6a489c30d23a8d530419d813d47c525e22eb4cfba299fdf0af30`) để tái sử dụng dữ liệu `G25` và `S70` từ R03 (`49896316119`).

### P1 (Trục chính R04): `sp_expl_frac` trên nền `S70` (`{0.6, 0.7, 0.8}` so với `0.9`)
- **Cơ sở thực nghiệm & mã nguồn:**
  - Hiện tại cả `G25` và `S70` đều dùng `sp_expl_frac = 0.9` ([sparrow.py:112-117](../../nesting_core/engine/sparrow.py#L112-L117)), nghĩa là Sparrow dành `90%` thời gian mỗi lượt cho exploration và chỉ `10%` (`~3 s` trong lượt `30 s`) cho compression. Trong khi đó `par_strip.py` đã dùng `0.6` như một cấu hình bổ trợ.
  - Ở R03, `S70` đã đưa `first_guess` vào vùng khả thi (`n >= first_guess` đạt `51,9%` trên `concave` và `80,1%` trên `max_polygon`). Khi `n` đã nằm sát ngưỡng đạt được, tăng thời gian compression (`sp_expl_frac ∈ {0.6, 0.7, 0.8}`, tức `20%–40%` thời gian nén) trực tiếp kiểm chứng xem có kéo thêm được các bố cục đang lố nhẹ (`length ≈ L`) vào trong tấm vải `6000 mm` để tránh bị `truncate()` cắt bớt hay không.
  - **Kiểm soát nhiễu (`is_confounded = False`):** Khi chạy `analyze_limits --baseline S70 --parameter sp_expl_frac` trên lát cắt `{S70, S70E80, S70E70, S70E60}`, chỉ duy nhất `sp_expl_frac` biến thiên. Vẫn giữ `G25` (reused) trong manifest để làm mốc đối chiếu lịch sử, nhưng tách khỏi lát cắt nhạy tham số.

### P2 (Nhánh tương tác đơn mục tiêu): `S70T2` (`start_ratio = 0.70, tries = 2`)
- **Cơ sở thực nghiệm (và giới hạn không suy diễn):**
  - Ở R02, `T2` (`tries = 2, start_ratio = 0.80`) thua nặng tổng thể vì `179` ca collapse trên `concave` và `122` ca collapse trên `max_polygon`, **nhưng trên `478` bài `max_polygon` không collapse, `T2` thắng `G25` `+63` bộ** và cặp `G25+T2` đạt oracle cao nhất R02.
  - Ở R03, `S70` (`start_ratio = 0.70`) chứng minh làm giảm mạnh tỷ lệ overshoot lần 1 (`n >= first_guess` trên `max_polygon` tăng từ `30,7%` lên `80,1%`).
  - Do `start_ratio × tries` là **tương tác 2 chiều chưa từng được kiểm chứng**, không thể suy ra kết quả của `S70T2` từ R02 và R03. Chạy duy nhất `S70T2` giải đáp trực tiếp câu hỏi: *khi lần 1 không còn overshoot diện rộng, dành `~47 s/lượt` cho `2` lượt có vượt `~30 s/lượt` cho `3` lượt hay không?*
  - **Quy tắc tách lát cắt:** Khi phân tích, `S70T2` **bắt buộc phải tách khỏi** lát cắt đơn biến `sp_expl_frac` để không gây `is_confounded = True`.

### P3 (Nhánh chẩn đoán tùy chọn riêng `max_polygon`): `S70B0` (`start_ratio = 0.70, b_frac = 0.0`)
- **Cơ sở thực nghiệm:** Trên `max_polygon`, `greedy_start_n = 0` ở **100%** các bài quan sát được qua cả R01, R02 và R03, nhưng `worker.py:93` và `strip.py:148` vẫn tốn thời gian chạy `greedy_b` 2 lần liên tiếp và ghi nhận `13–19` ca thoát sạch với `fallback = True, attempts = None`.
- **Chỉ chạy trên `max_polygon` (`600` tasks), KHÔNG chạy trên `concave`:** Theo `strip.py:158-161`, khi `b_frac = 0.0` làm `best.placed` rỗng, solver bỏ qua bước đo `check_rate` thực tế và dùng hằng số bảo thủ `CHECK_S_PER_PIECE = 0.004`, có nguy cơ rút ngắn thời gian Sparrow trên `concave`.

### P4 (Chỉ chạy `--smoke`, không đưa vào full R04) & Nhánh kỹ thuật sửa mã nguồn (sau R04)
- **Đóng gói sau `--smoke`:** Các tham số biến đổi hình học (`sp_poly_simpl_tolerance`, `sp_nc_dist`, `sp_nc_area`) chỉ được phép thử nghiệm qua cổng `--smoke` để kiểm tra `0` lỗi `invalid` trên independent checker trước khi cân nhắc chạy rộng.
- **Nhánh kỹ thuật sửa code (để sau khi chốt vòng cấu hình vì làm đổi `solver_fingerprint`):** (1) Nâng `OVER_SAFETY` trên lần thử cuối (`strip.py:95, 176`), (2) Tránh gọi `greedy_b` trùng lặp (`worker.py:93` vs `strip.py:148`), (3) Bổ sung logging `worker_returncode`/traceback và 8 trường thời gian pha nội bộ để chẩn đoán triệt để `valid_despite_crash` và cụm `~40` ca `ST` trên `max_polygon`.

---

## 3. Các cấu hình & trục tham số LOẠI BỎ không khảo sát tiếp

Dựa trên bằng chứng tích lũy R01–R03, loại bỏ dứt khoát các hướng sau để không lãng phí runner-hours:

| Cấu hình / Hướng loại bỏ | Bằng chứng loại bỏ |
| --- | --- |
| `A45`, `A30`, `A15` và các mức `angle_step < 90°` cho cấu hình toàn cục | R01: giảm đơn điệu nghiêm trọng trên cả 2 family (`-335 → -590` C; `-236 → -555` M). |
| `T1` (`tries = 1`) và `T2` tại `start_ratio = 0.80` | R02: sụp đổ thảm khốc (`T1`: `-65,6%` C / `-91,9%` M; `T2`: `-14,4%` C / `-30,2%` M). |
| `T4` (`tries = 4`) | R02: thua nhất quán `G25` ở cả 2 family (`-87` C `p = 5e-5`; `-190` M) mà không có phân khúc bù đắp. |
| `S60` (`start_ratio = 0.60`), `S65` (`0.65` cho `max_polygon`/toàn cục), `S75` (`0.75`) | R03: `S60` kém hơn `S70` ở cả 2 family và tăng `WA` mạnh trên M (`+27,2M`); `S65` kém `G25` trên M (`-42`, `WA +29,2M`); `S75` gần như trùng `G25` (`0` C, `-17` M). |
| Quét mịn `start_ratio` (vd. `0,68`, `0,72`) | Chênh lệch giữa `0,65` và `0,70` trên C chỉ là `1` bộ (`19.757` vs `19.756`), nằm hoàn toàn dưới sàn nhiễu `seed = 0`. |
| Các tham số tìm kiếm nội bộ Sparrow đã thử âm tính ở `hard9` | `docs/branch-exp-sparrow-tune.md`: `sp_iter_no_imprv_limit`, `sp_strike_limit`, `sp_n_container_samples`, `sp_n_focussed_samples` không cải thiện hoặc giảm nhẹ. |

---

## 4. Ước tính chi phí, tái sử dụng & thời gian với `max_parallel = 40`

Các ràng buộc kỹ thuật từ `.github/workflows/tune_limits.yml`, `tools/tune/limits_schema.py:438` và `tools/tune/limits_planner.py:63, 270-274`:
- **`shard_size = 50` tasks/shard**, `seconds = 100 s/task`, `max_parallel = 40`, giới hạn mặc định `max_runner_hours = 250`.
- **Tái sử dụng (`import_run_id = 49896316119`):** Mỗi lần dispatch chỉ import được 1 run trước. Khi import R03 (`49896316119`), planner tái sử dụng được **`1.900/1.900` `G25`** + **`1.799/1.800` `S70`** = **`3.699` tasks** (riêng `1` ca `S70 | test/f64bae3391aa2cf7c616.json` bị `solver_crashed = True` ở R03 sẽ được `limits_planner.py:63` tự động loại khỏi reuse và chạy lại sạch).
- **Ràng buộc đa seed (`limits_schema.py:438`):** Mỗi round manifest chỉ nhận **1 giá trị `seed` duy nhất** cho toàn bộ các config trong round, và `seed` nằm trong `task_id` nên **không tái sử dụng chéo giữa các seed khác nhau**. Do đó kiểm chứng `seed = 1` và `seed = 2` phải chạy thành 2 run riêng biệt.
- **Thời gian thực tế:** Ngoài `wave_wall_clock_hours_upper_bound = waves × 50 × 100 / 3600` (tính theo budget `100 s`/task), trung bình thực tế R03 là `~90,2 s`/task cộng ~`15–20 phút` overhead setup/checker/aggregate cho cả run.

| Phương án | Cấu hình trong run | Logical tasks | Reused (từ R03) | **Tasks mới** | Shards (`50`/shard) | **Runner-hours** (`100s`) | Waves (`mp=40`) | Ideal / Wave upper (`h`) | Ước lượng thực tế (`h`) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| **A1** (`sp_expl_frac` sạch trên `S70`) | `G25` (reuse), `S70` (reuse+1), `S70E80`, `S70E70`, `S70E60` (`0.8, 0.7, 0.6`) | 9.100 | 3.699 | **5.401** | 109 | **150,03 h** | 3 | 3,75 / 4,17 h | **~4,3–4,6 h** |
| **A2 (Khuyến nghị nếu tiếp tục tối ưu)** | A1 + **`S70T2`** (`start_ratio=0.70, tries=2`) | 10.900 | 3.699 | **7.201** | 145 | **200,03 h** | 4 | 5,00 / 5,56 h | **~5,5–6,0 h** |
| **A2+** (A2 + chẩn đoán `max_polygon`) | A2 + **`S70B0`** (`b_frac=0.0`, chỉ `M=600`) | 11.500 | 3.699 | **7.801** | 157 | **216,69 h** | 4 | 5,42 / 5,56 h | **~5,7–6,2 h** |
| **B1 (Chuyển thẳng đa seed, gọn)** | `G25`, `S70` × 2 run riêng (`seed=1` & `seed=2`) | 3.700 / seed | 0 | **3.700 / seed** (**7.400** tổng) | 74 / seed | **102,78 h / seed** (**205,56 h** tổng) | 2 / seed | 2,57 / 2,78 h / seed | **~2,8–3,0 h / seed** (~5,6–6,0 h tổng) |
| **B2 (Đa seed 3 ứng viên)** | `G25`, `S70`, `S65` × 2 run (`seed=1` & `seed=2`) | 5.500 / seed | 0 | **5.500 / seed** (**11.000** tổng) | 110 / seed | **152,78 h / seed** (**305,56 h** tổng) | 3 / seed | 3,82 / 4,17 h / seed | **~4,2–4,5 h / seed** (~8,5–9,0 h tổng) |

*Lưu ý ngân sách:* Cả **A1** (`150,03 h`), **A2** (`200,03 h`), **A2+** (`216,69 h`) và mỗi run của **B1** (`102,78 h`) / **B2** (`152,78 h`) đều nằm gọn dưới ngưỡng `max_runner_hours = 250` của workflow hiện tại.

---

## 5. Quy tắc kiểm định & Tiêu chí chốt cấu hình cho R04

1. **Gate toàn vẹn bắt buộc:** Mọi kết luận phải đạt `coverage_complete = True`, `integrity_passed = True`, `6/6 MATCHED`, `oversize = 100/100` valid empty, `0` invalid trên `--require-complete`.
2. **Tách lát cắt sạch khi phân tích (nếu chọn A2/A2+):**
   - Lát cắt 1 (đơn biến `sp_expl_frac`): chạy `analyze_limits --baseline S70 --parameter sp_expl_frac` chỉ trên `{S70, S70E80, S70E70, S70E60}` (`is_confounded = False`).
   - Lát cắt 2 (tương tác `S70T2` và chẩn đoán `S70B0`): so sánh ghép cặp riêng với `S70` và `G25` trên common cohort từng family (`concave N = 1.200`, `max_polygon N = 600`).
3. **Tiêu chí thăng hạng / cập nhật `configs/final_config.json`:**
   - Chỉ thăng hạng ứng viên thay thế `G25` khi: (a) tăng `total_n` và giảm `total_WA` nhất quán trên cả `concave` và `max_polygon` (hoặc tăng rõ ở một family mà không làm suy giảm family kia), (b) không làm tăng `n = 0` hay `supervisor_timeout`, (c) giữ được chiều thắng trên tập `same_cpu_model`, và (d) **được xác nhận qua kiểm chứng đa seed (`seed ∈ {0, 1, 2}`)** — tức tổng `ΔΣn` cộng dồn qua 3 seed dương rõ rệt và không bị đảo chiều bởi vài ca cực trị.
   - Nếu cả `sp_expl_frac` và `S70T2` không tạo được bước nhảy vượt ngưỡng nhiễu, chốt vòng quét tham số đơn `strip` bằng đợt kiểm chứng đa seed `G25 vs S70` và chuyển nguồn lực sang nhánh kỹ thuật (`OVER_SAFETY`, loại bỏ `greedy_b` trùng lặp, hoặc portfolio/đa cấu hình theo đặc trưng bài toán).
