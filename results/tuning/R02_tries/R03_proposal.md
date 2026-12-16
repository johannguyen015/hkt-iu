# R03 · Đề xuất giả thuyết và thiết kế benchmark tiếp theo (`R03_start_ratio`)

## 1. Mục tiêu và nguyên tắc chiến lược

Dựa trên bằng chứng thực nghiệm của [báo cáo R02](R02_findings.md) và [R01](../../R01_angle_step/R01_findings.md), `G25` (`strategy="strip"`, `angle_step=90`, `tries=3`, `prebuffer=true`, `b_frac=0.02`, `sp_expl_frac=0.9`, `start_ratio=0.8`) vẫn là cấu hình cố định tốt nhất (`19.734` trên `concave`, `9.546` trên `max_polygon`).

- **Giữ nguyên `solver_fingerprint` (`4de2633de3dc6a489c30d23a8d530419d813d47c525e22eb4cfba299fdf0af30`) trong R03:** Không chỉnh sửa mã nguồn solver (`nesting_core/`) hay `constants.toml` / `pyproject.toml` / `uv.lock` ở vòng R03 để có thể **tái sử dụng toàn bộ dữ liệu hợp lệ đã chạy ở R02 (`49765297420`)** và cô lập thuần túy tác động của tham số cấu hình.
- **Tách riêng nhánh sửa mã nguồn & instrumentation:** Các cải tiến cần sửa code `strip.py` / `limits_runner.py` (làm thay đổi `solver_fingerprint` và vô hiệu hóa cache tái sử dụng) được xếp vào nhánh kỹ thuật riêng sau khi chốt vòng cấu hình hoặc gom vào một đợt nâng `strategy_version` có chủ đích.

---

## 2. Các giả thuyết và tham số cần khảo sát (kèm căn cứ R02 & mức ưu tiên)

### Ưu tiên 1 (P1 · Trục chính R03): `start_ratio` (mặc định `0.8` → khảo sát `{0.65, 0.70, 0.75}`, tùy chọn `0.60`)
- **Căn cứ thực nghiệm từ R02:**
  - `start_ratio = 0.8` (`nesting_core/strategies/strip.py:123, 164`) đặt mục tiêu lần thử 1 (`floor(0.8 * n_area)`) **cao hơn** `n` thực tế của `G25` trên **`80,33%`** (`964/1.200`) bài `concave` và **`70,50%`** (`423/600`) bài `max_polygon`.
  - Phân phối `packing_ratio` của `G25` (trên các bài `n > 0`):
    - `concave` (`N = 1.200`): median `0,652`, `P75 = 0,694`, `77,8%` có `PR <= 0,70`, `92,5%` có `PR <= 0,75`.
    - `max_polygon` (`N = 538`): median `0,700`, `P75 = 0,733`, `52,2%` có `PR <= 0,70`, `89,2%` có `PR <= 0,75`.
  - Chính việc khởi đầu quá cao khiến lần thử 1 thường xuyên vượt chiều dài vải `L` (chịu phạt `truncate()`) và đẩy gánh nặng tìm nghiệm hợp lệ sang lần thử cuối — nơi `OVER_SAFETY = 0.6` dễ gây bỏ ngang.
- **Giả thuyết cơ chế:** Hạ `start_ratio` về `0.65–0.75` giúp lần thử 1 lọt khổ vải (`length <= L`) ở tỷ lệ bài lớn hơn nhiều, qua đó: (1) khóa sớm một nghiệm hợp lệ mạnh (giảm rủi ro mất trắng nếu lần 3 bị `_packWithin` bỏ ngang), (2) giảm số lượng mảnh `n * set_pieces` ở lần thử 1 (giảm `over_s` và chi phí chuẩn bị/đóng gói trên `max_polygon`), và (3) biến các lần thử 2–3 thành bước **leo thang đi lên** (`n_next = max(best_n + 1, floor(n * L / length))`) thay vì dò xuống trong hoảng loạn.
- **Rủi ro cần theo dõi:** Đặt `start_ratio` quá thấp (ví dụ `0.60`) có thể làm lãng phí lần thử 1 ở mức `n` quá an toàn và không leo kịp tới đỉnh trên nhóm ~`7,5%–10,8%` bài mật độ cao (`PR > 0,75`).
- **Nhánh tương tác tùy chọn (`S65T2`: `start_ratio=0.65, tries=2`):** R02 cho thấy trên `478` bài `max_polygon` không collapse, `T2` thực tế nhỉnh hơn `G25` **`+63`** bộ và có `80` bài `concave` / `50` bài `max_polygon` thắng `G25`. Nếu ngân sách cho phép, có thể thêm `S65T2` như một **nhánh kiểm chứng tương tác 2×2 riêng biệt** (phải tách khỏi phân tích đơn biến `start_ratio` để không gây `is_confounded = True`).

### Ưu tiên 2 (P2 · Vòng R04 tiếp theo): `sp_expl_frac` (mặc định `0.9` → khảo sát `{0.6, 0.7, 0.8}`)
- **Căn cứ thực nghiệm & mã nguồn:** `G25` hiện chia `90%` thời gian mỗi lần thử cho exploration và chỉ `10%` (~`3 s` trong lượt `30 s`) cho compression (`nesting_core/engine/sparrow.py:112-117`), trong khi `par_strip.py:33` đã sử dụng `sp_expl_frac = 0.6` như một cấu hình bổ trợ.
- **Giả thuyết:** Khi `start_ratio` đã ổn định được mục tiêu `n` gần ngưỡng khả thi, tăng thời gian pha compression (`sp_expl_frac` giảm xuống `0.6–0.8`) giúp nén chặt các nghiệm sát biên `length ≈ L` để lọt dưới `L` thay vì bị `truncate()` cắt bớt.
- **Vì sao xếp P2 sau `start_ratio`:** Ở R02, lỗi dự đoán `n` ban đầu (`70–80%` overshoot) là nút thắt bậc 1; tinh chỉnh tỷ lệ exploration/compression nên thực hiện trên nền `start_ratio` tối ưu ở R04.

### Ưu tiên 3 (P3 · Chẩn đoán mục tiêu): `b_frac = 0.0` (so với mặc định `0.02`)
- **Căn cứ thực nghiệm & mã nguồn:** Trên `max_polygon`, `greedy_start_n = 0` ở **`576/576` (`100%`)** ca quan sát của `G25` ([reliability_tries.csv](49765297420/analysis_outputs/supplementary/reliability_tries.csv)), nhưng `worker.py:93` và `strip.py:148` vẫn chạy `greedy_b` 2 lần liên tiếp. Ngoài ra có `15` ca `ST ∩ fallback` và `16` ca `(ST=False, fallback=True, attempts=None)` thoát sau ~`92 s` mà không ghi nhận được lượt Sparrow nào.
- **Cảnh báo quan trọng từ mã nguồn (`strip.py:158-161`):** Nếu `b_frac = 0.0` trên `concave`, `best.placed` rỗng nên solver bỏ qua bước tự hiệu chỉnh `check_rate`, giữ nguyên hằng số bảo thủ `CHECK_S_PER_PIECE = 0.004` làm tăng `post_s` và rút ngắn thời gian Sparrow — có nguy cơ làm giảm `concave`! Vì vậy chỉ nên thử `b_frac = 0.0` như một nhánh chẩn đoán (hoặc ưu tiên áp dụng riêng cho `max_polygon` nếu sau này tách cấu hình theo đặc trưng input).

### Ưu tiên 4 (P4 · Thử nghiệm có cổng `--smoke` cho `max_polygon`): `sp_poly_simpl_tolerance` / `sp_nc_dist` + `sp_nc_area`
- **Căn cứ thực nghiệm:** `max_polygon` (30 loại × 40 mảnh × tối đa 256 đỉnh) chịu mức chạy lố Sparrow `11–17 s` ngay cả ở `n = 1` và có `39` `supervisor_timeout` / `62` nghiệm `n = 0` ở `G25`.
- **Cổng bắt buộc:** Mọi cấu hình đơn giản hóa đa giác (`sp_poly_simpl_tolerance`) hoặc đóng hốc hẹp (`sp_nc_dist`, `sp_nc_area`) **bắt buộc phải vượt qua chạy thử `--smoke` với `0` lỗi invalid trên independent checker** trước khi chạy `full`, vì biến đổi hình học có nguy cơ gây chồng lấn biên thực nếu không bảo toàn bao ngoài.

### Nhánh kỹ thuật sửa mã nguồn & Instrumentation (Tách riêng sau vòng cấu hình — đổi `solver_fingerprint`)
1. **Sửa lỗi bỏ ngang lần thử cuối (`strip.py:95, 176`):** Tăng `OVER_SAFETY` lên `1.0` ở lần thử cuối (`k == tries - 1`) hoặc dự phòng phần chạy lố tỷ lệ với số đỉnh/mảnh, đồng thời khởi tạo `over_rate` thực tế hơn cho bài đa giác lớn.
2. **Loại bỏ gọi `greedy_b` trùng lặp (`worker.py:93` vs `strip.py:148`):** Tái sử dụng layout khởi tạo hoặc bỏ lần chạy `greedy_b` thứ hai khi `b_frac` trùng mục tiêu fallback.
3. **Bổ sung instrumentation trong `limits_runner.py` và `worker.py`:** Ghi tách biệt `completed_attempts` và `abandoned_attempts` (thay vì cộng gộp trong `actual_sparrow_attempts`), và đo các trường thời gian pha nội bộ hiện đang `null` (`preprocessing_time_s`, `greedy_time_s`, `sparrow_preparation_time_s`, `sparrow_optimization_time_s`, `internal_checker_time_s`).
4. **Kiểm định đa seed (`seed ∈ {0, 1, 2}`):** Chạy kiểm chứng chéo nhiều seed trên 2–3 ứng viên dẫn đầu trước khi chốt `configs/final_config.json`.

---

## 3. Thiết kế đề xuất cụ thể cho R03 (`R03_start_ratio`)

Giữ nguyên dataset `HKT-Limits-10000-v1`, toàn bộ split, `seed = 0`, `time_budget = 100 s`, `cpu_budget = 4`, `linux:4cpu`. Mọi cấu hình mới chỉ override `start_ratio` trên nền `G25` (`angle_step = 90`, `tries = 3`, `prebuffer = true`, `b_frac = 0.02`, `sp_expl_frac = 0.9`).

| Phương án | Cấu hình mới cần chạy | Số task mới (`C=1.200, M=600`) | Reused (từ R02 `49765297420`) | Tổng shard (`50`/shard) | Ngân sách runner-giờ | Thời gian lý tưởng (20 runner) | Ghi chú thiết kế |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| **Phương án A (Khuyến nghị · Gọn, bằng chi phí R02)** | `S65` (`0.65`), `S70` (`0.70`), `S75` (`0.75`) | **5.400** | 1.900 (`G25`) hoặc 12.700 (tích lũy) | 108 | **150,00 h** | **7,50 h** | Khảo sát đơn biến sạch `start_ratio ∈ {0.65, 0.70, 0.75, 0.80}`, chi phí tương đương R02 (`5.401` task). |
| **Phương án B (Mở rộng biên dưới)** | `S60` (`0.60`), `S65`, `S70`, `S75` | 7.200 | 1.900 hoặc 12.700 | 144 | 200,00 h | 10,00 h | Bao phủ thêm biên dưới `0.60` cho nhóm `concave` có median `PR = 0.652`. |
| **Phương án C (Mở rộng + kiểm chứng tương tác)** | `S60, S65, S70, S75` + `S65T2` (`0.65, tries=2`) | 9.000 | 1.900 hoặc 12.700 | 180 | 250,00 h | 12,50 h | Kiểm tra thêm giả thuyết `T2` thắng khi bỏ overshoot lần 1 (tách `S65T2` khi chạy `analyze_limits`). |

*Lưu ý quản lý manifest & confounding:* Nếu chọn chỉ đưa `{G25, S65, S70, S75}` vào `configs/tuning/rounds/R03_start_ratio.json` (tái sử dụng `1.900` bản ghi `G25` từ `import_run_id = 49765297420`), `analyze_limits` sẽ đánh dấu ngay `is_confounded = False` (`single_parameter_controlled`) mà không cần lọc thủ công. Nếu giữ tích lũy lịch sử R01+R02 (`12.700` bản ghi), cần chạy thêm lát cắt cô lập `{S65, S70, S75, G25}` giống `tries_90deg` trong R02. Trước khi dispatch, cần xác minh artifact run `49765297420` còn hạn và chạy `limits_planner.py` dry-run để chốt chính xác `max_runner_hours`.

---

## 4. Quy tắc phân tích và tiêu chí quyết định cho R03

1. **Gate toàn vẹn:** Chạy `python -m tools.tune.analyze_limits --baseline G25 --parameter start_ratio --require-complete`. Chỉ kết luận khi `coverage_complete = True`, `integrity_passed = True`, `6/6 MATCHED`, `oversize = 100/100` valid empty.
2. **Đánh giá trên cohort sạch đơn biến:** Chỉ so sánh `{S65, S70, S75, G25}` (và `S60` nếu chọn Phương án B) trên **common intersection** từng family (`concave` `N = 1.200`, `max_polygon` `N = 600`). Tách riêng mọi cấu hình đổi `tries` (như `S65T2`).
3. **Metric quyết định chính:** `total_n` trên common cohort từng family (`concave` và `max_polygon` độc lập).
4. **Cơ chế kiểm chứng giả thuyết:** Bắt buộc đối chiếu:
   - Tỷ lệ bài đạt `n >= first_guess` và phân bố `actual_sparrow_attempts` (xác minh lần thử 1 có lọt khổ vải nhiều hơn không).
   - Biến động `fallback_rate`, `supervisor_timeout`, `n = 0 ↔ n > 0` và nhóm `collapse`.
   - Kiểm tra cặp cùng CPU (`same_cpu_model`) để loại trừ lệch phần cứng.
5. **Tiêu chí thăng hạng (Promote) sang R04:** Chọn cấu hình `S*` có `total_n` vượt `G25` rõ rệt trên cả hai family (hoặc vượt ở một family mà không làm suy giảm đáng kể family còn lại) và không làm tăng `supervisor_timeout` / `n = 0`, để làm baseline mới cho vòng R04 khảo sát `sp_expl_frac` (hoặc kiểm chứng đa seed). Nếu không cấu hình `start_ratio` nào vượt `G25`, giữ `G25` và ưu tiên chuyển sang nhánh kỹ thuật sửa `OVER_SAFETY` + instrumentation trước khi mở rộng tham số.
