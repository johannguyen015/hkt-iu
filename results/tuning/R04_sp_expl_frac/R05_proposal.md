# R05 · Đề xuất kiểm chứng đa seed & Lộ trình sau giai đoạn quét tham số đơn `strip`

> [!NOTE]
> Tài liệu này chỉ đề xuất bước tiếp theo dựa trên bằng chứng tích lũy `R01–R04` ([R04_findings.md](R04_findings.md)). **Chưa tạo `configs/tuning/rounds/R05_*.json`, chưa sửa `configs/final_config.json` hoặc mã nguồn solver, và chưa dispatch workflow run R05.**

---

## 1. Đánh giá chiến lược sau 4 vòng (`27.102` lượt thực thi trên `15` cấu hình)

1. **Đã khảo sát xong toàn bộ 4 trục tham số chính của `strip` trên `seed = 0`:**
   - `angle_step` (R01): `90°` tối ưu toàn cục.
   - `tries` (R02): `3` là đỉnh rõ rệt với cấu trúc `OVER_SAFETY = 0.6` hiện tại.
   - `start_ratio` (R03): `0.70` (`S70`) cân bằng nhất để giảm overshoot lần 1.
   - `sp_expl_frac` (R04): `0.70` (`S70E70`) kết hợp `start_ratio = 0.70` tạo ra ứng viên **duy nhất** thắng `G25` đồng thời về `total_n`, `mean_packing_ratio` và `total_WA` trên cả `concave` (`+31`, `95% CI [+4, +58]`, `p = 0,0270`) lẫn `max_polygon` (`+137`, không đảo chiều khi cắt outlier `trim5 = +83` và dương trên `same_cpu_model +47/146`).
2. **Kết luận dứt khoát:** **Dừng quét tham số đơn lẻ mới ở `seed = 0`.** Chuyển thẳng sang **R05 — Kiểm chứng đa seed (`seed ∈ {1, 2}`)** để quyết định việc cập nhật `configs/final_config.json` từ `G25` sang **`S70E70`** (hoặc `S70E60`).

---

## 2. Thiết kế đề xuất cho `R05` (Kiểm chứng đa seed `seed ∈ {1, 2}`)

### Ràng buộc kỹ thuật & Hạ tầng
- **Ràng buộc đa seed (`tools/tune/limits_schema.py:438`):** Mỗi manifest chỉ nhận **1 giá trị `seed` duy nhất** và `seed` nằm trong `task_id`, nên không tái sử dụng chéo giữa `seed = 0`, `seed = 1` và `seed = 2`. Do đó, kiểm chứng `seed = 1` và `seed = 2` phải chạy thành **2 workflow run riêng biệt** (không truyền `import_run_id`).
- **Hạ tầng thực thi:** Dùng GitHub-hosted (`ubuntu-24.04`, `max_parallel = 40`, `shard_size = 50`, `seconds = 100`, `max_runner_hours = 250`) vì nhánh Azure pilot hiện đang ở trạng thái **`NO-GO`** ([azure_pilot/README.md](../azure_pilot/README.md)).
- **Giữ nguyên `solver_fingerprint`** (`4de2633de3dc6a489c30d23a8d530419d813d47c525e22eb4cfba299fdf0af30`) để cộng dồn hợp lệ với dữ liệu `seed = 0` của `R04` (`50005736808`).

### Các phương án cấu hình cho R05

| Phương án | Cấu hình mỗi run (`seed = 1` & `seed = 2`) | Tasks / seed (`C=1200, M=600, O=100` ở `G25`) | Shards (`50`/shard) | **Runner-hours / seed** (`100s`) | Waves (`mp=40`) | Ước lượng thực tế / seed | Tổng 2 seed (`tasks` / `runner-h`) |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| **V1 (Khuyến nghị — Chốt nhanh `final_config.json`)** | `G25`, **`S70E70`** | **3.700** | 74 | **102,78 h** | 2 | **~2,8–3,0 h** | `7.400` / `205,56 h` |
| **V2 (Kiểm tra thêm `S70E60` cho `concave` hoặc `S70` tách hiệu ứng)** | `G25`, `S70E70`, **`S70E60`** (hoặc `S70`) | 5.500 | 110 | 152,78 h | 3 | ~4,2–4,5 h | `11.000` / `305,56 h` |
| **V3 (Đầy đủ top-3 ứng viên R04)** | `G25`, `S70`, `S70E70`, `S70E60` | 7.300 | 146 | 202,78 h | 4 | ~5,5–6,0 h | `14.600` / `405,56 h` |

- **Khuyến nghị chọn V1** nếu mục tiêu chính là chốt sớm và chắc chắn `configs/final_config.json` với chi phí tối ưu (`~205,56` runner-hours tổng cho 2 seed). Chọn **V2 (`G25, S70E70, S70E60`)** nếu muốn xác minh thêm xem `S70E60` có thực sự vượt `S70E70` trên `concave` qua đa seed để cân nhắc chiến lược riêng theo family.

---

## 3. Các hướng LOẠI BỎ không khảo sát tiếp ở `R05`

| Hướng loại bỏ | Bằng chứng từ `R01–R04` |
| --- | --- |
| `A45, A30, A15` (`angle_step < 90°` toàn cục) | R01: giảm đơn điệu nghiêm trọng trên cả C và M. |
| `T1, T2, T4` và **`S70T2`** (với `OVER_SAFETY = 0.6`) | R02 & R04: `T1, T2, S70T2` sụp đổ nặng (`S70T2` mất `-1.277` C, `-452` M); `T4` thua ở cả 2 family. |
| `S60, S65, S75` và vi chỉnh `start_ratio` | R03: nằm dưới sàn nhiễu hoặc tăng `WA` mạnh trên M. |
| `S70E80` và vi chỉnh mịn `sp_expl_frac` (`0.65, 0.75`) ở `seed = 0` | R04: `S70E80` kém `S70E70` trên M (`-10` vs `+137`) và kém `S70E60` trên C (`+36` vs `+47`); vi chỉnh `0,05` trên 1 seed không vượt được nhiễu. |

---

## 4. Quy tắc thống kê đa seed & Tiêu chí chốt `configs/final_config.json`

1. **Gate toàn vẹn bắt buộc ở cả 2 run `seed = 1` và `seed = 2`:** `coverage_complete = True`, `integrity_passed = True`, `6/6 MATCHED`, `oversize = 100/100` valid empty, `0` invalid trên `--require-complete`.
2. **Thống kê gộp 3 seed (`seed ∈ {0, 1, 2}`) đúng bậc tự do:**
   - Với mỗi bài toán `i`, tính hiệu số trung bình qua 3 seed: `Δ̄n_i = mean_{s ∈ {0,1,2}}(n_{cand,i,s} - n_{G25,i,s})` và `Δ̄WA_i` tương ứng.
   - Thực hiện paired bootstrap (`10.000` lần lặp) và sign-flip permutation test trên vectơ `{Δ̄n_i}` theo đơn vị bài toán (`N = 1.200` C, `N = 600` M) — **tuyệt đối không** gộp 3 seed thành `3.600` / `1.800` mẫu độc lập để tránh thổi phồng ý nghĩa thống kê.
3. **Tiêu chí nâng cấp `configs/final_config.json` sang `S70E70`:**
   - Tổng `ΔΣn` cộng dồn qua `seed ∈ {0, 1, 2}` dương trên **cả `concave` và `max_polygon`**, đồng thời `ΔΣWA < 0` ở cả hai family.
   - Chiều thắng giữ vững ở ít nhất `2/3` seed trên mỗi family, không làm tăng `n = 0` hay `supervisor_timeout`, và giữ vững trên `same_cpu_model` + `exclude_top5_abs`.

---

## 5. Lộ trình giai đoạn sau `R05` (Nhánh kỹ thuật sửa mã nguồn — làm đổi `solver_fingerprint`)

Chỉ mở nhánh kỹ thuật **SAU KHI** chốt xong bộ tham số tĩnh từ `R05`, vì sửa mã nguồn làm thay đổi `solver_fingerprint` và không thể reuse kết quả cũ:

1. **Nâng `OVER_SAFETY` trên lần thử cuối (`nesting_core/strategy/strip.py:95, 176`):** Mở khóa lại phương án `tries = 2` (~`47 s/lượt`) vốn thắng `G25` trên tập không collapse (`S70T2`: `+51` C, `+112` M, dẫn đầu `unique_best` `59` C / `24` M).
2. **Loại bỏ `greedy_b` trùng lặp (`worker.py:93` vs `strip.py:148`) & chẩn đoán nút thắt `max_polygon`:** Gắn instrumentation `8` trường thời gian pha nội bộ và logging `worker_returncode`/traceback để giải quyết cụm `~40` ca `ST` và `14–21` ca `clean_fb_attNone`.
3. **Đánh giá chiến lược thích nghi theo đặc trưng bài toán (sau khi ổn định code):** Thử nghiệm tách cấu hình giữa `concave` (`S70E60`) và `max_polygon` (`S70E70`), hoặc áp dụng `angle_step = 15` cho nhóm `concave` nhỏ `[6, 160)` (R01 ghi nhận `+37` bộ ở phân khúc này), và kiểm tra trên `time_limit = 120 s` (giới hạn thực tế cuộc thi).
