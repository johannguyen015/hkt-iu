# R02_tries · Kế hoạch benchmark đã chốt

**Mục tiêu** là đo ảnh hưởng của `tries ∈ {1, 2, 3, 4}` ở `angle_step=90` theo **total n trên từng family**. G25 là baseline. Đã xác minh schema và chạy planner dry-run tại d680a17 với [cấu hình R02 cục bộ](../../../configs/tuning/rounds/R02_tries.json). Chưa chạy solver hay dispatch workflow. Quyết định này thay thế phương án T2 đơn lẻ trong [báo cáo R01](R01_findings.md).

## Thiết kế

Giữ nguyên HKT-Limits-10000-v1, toàn bộ split, seed 0, 100 giây/task, 4 CPU, `linux:4cpu`. Mỗi ứng viên chỉ override `tries` trên G25. Mọi tùy chọn khác kế thừa G25, gồm strip, prebuffer=true, b_frac=0.02 và sp_expl_frac=0.9. Số lần thực hiện có thể khác giá trị tries do thời gian còn lại và điều kiện dừng.

| ID | Góc | tries | Concave | Max_polygon | Oversize | Tái sử dụng | Cần chạy | Vai trò |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| T1 | 90° | 1 | 1.200 | 600 | 0 | 0 | 1.800 | Dành ngân sách còn lại cho một lần tìm kiếm, ít cơ hội chỉnh mục tiêu n |
| T2 | 90° | 2 | 1.200 | 600 | 0 | 0 | 1.800 | Cân bằng thời gian mỗi lần và khả năng điều chỉnh |
| G25 | 90° | 3 | 1.200 | 600 | 100 | 1.900 | 0 | Đối chứng R01, oversize kiểm tra riêng |
| T4 | 90° | 4 | 1.200 | 600 | 0 | 0 | 1.800 | Thử thêm cơ hội chỉnh n với ít thời gian hơn mỗi lần |
| A45 | 45° | 3 | 1.200 | 600 | 0 | 1.800 | 0 | Lịch sử R01 |
| A30 | 30° | 3 | 1.200 | 600 | 0 | 1.800 | 0 | Lịch sử R01 |
| A15 | 15° | 3 | 1.200 | 600 | 0 | 1.799 | 1 | Lịch sử R01, chạy lại ca crash |

**Căn cứ R01.** [common_cohort_summary.csv](49613561629/analysis_outputs/tables/common_cohort_summary.csv) ghi nhận G25 dẫn đầu với 19.734 bộ trên concave và 9.546 trên max_polygon. A15 giảm lần lượt 590 và 555 bộ. Tạm dừng khảo sát góc. [raw_results.jsonl](49613561629/raw_results.jsonl) ghi nhận G25 thực hiện ba lần ở 1.188/1.200 và 504/600 bài. Chưa biết tăng thời gian mỗi lần hay tăng cơ hội điều chỉnh sẽ có lợi hơn. Theo dõi riêng nhóm nhiều mảnh tại cận (≥961 và ≥1.560 theo [complexity_summary.csv](49613561629/analysis_outputs/tables/complexity_summary.csv)) và 62 nghiệm G25 bằng 0 trên max_polygon, gồm 39 supervisor timeout.

## Kiểm chứng nguồn import

Đã tải từ [run 49613561629](https://github.com/johannguyen015/hkt-iu/actions/runs/49613561629) cả `limits-report` (16968420928, tên workflow dùng) và `limits-report-a2` (16968535336). SHA-256 của 11/11 tệp sau giải nén khớp nhau và khớp [metadata R01](49613561629/analysis_outputs/analysis_metadata.json). GitHub ghi hạn lưu đến 2027-03-16 04:45:43 UTC. Tệp raw_results.jsonl có SHA-256 `b223ab77ffb10ae7b861f480fcfa9049864b957925495a0a32b73c57925a5942`.

Chạy lại validate-only với require-complete trên limits-report đạt 7.300/7.300, thiếu, xung đột, không tương thích và lỗi metric đều 0, integrity và coverage đạt, 6/6 MATCHED. Chỉ import một bản hoàn chỉnh. Không ghép thêm artifact attempt 1.

[Planner](../../../tools/tune/limits_planner.py) xác minh dữ liệu và JSON, giữ nguyên cả 7.300 logical task R01 gồm task_id, đường dẫn và hash từng input. Giữ đủ ba family để bảo toàn dataset_hash. Planner đọc 7.300 dòng, không xung đột, bỏ đúng một dòng A15/max_polygon `test/a9833b630e6fa2e4f6f0.json` do solver_crashed=true dù valid=true, n=10. Record này được lên lịch chạy lại. Không chọn max giữa hai kết quả.

| Trường đã kiểm tra | SHA-256 |
|---|---|
| dataset_hash | `bccfaa8fe5c600d711e57f734aa181a216c38e11147b0699e27855ed78d06d44` |
| solver_fingerprint | `4de2633de3dc6a489c30d23a8d530419d813d47c525e22eb4cfba299fdf0af30` |
| dependency_lock_hash | `64bd0f0a6f207d5995cd1c5c348d33b70200e43738093306c0262b52161f7485` |
| G25 | `144b24b31826e51a84780bf08a7c19438ca824179fdebabbbe6d0f49c9463682` |
| A45 | `f2a24588fc6bd276c35185ed2803827ab4fb5fe1363b5e6bde798cac67889f21` |
| A30 | `5c2f01d51d4b481adaf31b9ea49cedfe04a748533af317e634e11f153218887c` |
| A15 | `706f61e804267d97cb2650091e92457bc9033fd53f95e43110cdc6643611e5b6` |
| T1 | `99030a7c4a4b406ecefe2b2d11a5c3484365fad6412a5d7d697ddcbf98bfaa63` |
| T2 | `16e54b1dd6e27333ae0ff6a5074c7781333819eb07a546b93bf2bf5802a90765` |
| T4 | `5120f0f75e1ae5d6c21cadd7b68db88affb089f041f1d00186ed3fd94b1c4473` |

Bốn effective configuration cũ khớp toàn bộ manifest R01. Ba hash mới khác nhau theo tries. Strategy 009, engine 003, spyrrow 0.10.0 và lockfile khớp R01. Không có thay đổi pyproject.toml hoặc uv.lock từ commit nguồn d93cbc2.

## Planner dry-run và GitHub Actions

**12.700 logical = 7.299 reused + 5.401 pending**. Có 5.400 task ứng viên và một lần chạy lại. 109 shard, 540.100 giây ngân sách solver, 150,0278 runner-giờ, 7,5014 giờ lý tưởng với 20 runner. Planner ước lượng 6 đợt, 8,3333 giờ nếu mỗi đợt tính theo shard đầy. Chưa tính checkout, cài đặt, checker, truyền artifact, hàng đợi hay retry. Dry-run ghi nhận 0 solver executions.

[Benchmark Limits Dataset](../../../.github/workflows/tune_limits.yml) cần ref đã có tệp R02. Bản cục bộ chưa được commit hoặc push. Nhập đường dẫn riêng bên dưới vì mặc định workflow trỏ đến limits_round.json.

| Input | Giá trị |
|---|---|
| smoke | `false` |
| seconds | `100` |
| max_parallel | `20` |
| round_config | `configs/tuning/rounds/R02_tries.json` |
| shard_size | `50` |
| max_runner_hours | `150.03` |
| import_run_id | `49613561629` |

Đề xuất guard 150.03 như dry-run. Planner dùng ngân sách solver trước làm tròn, nên thêm một task 100 giây nữa sẽ vượt ngưỡng. Nếu nguồn import hết hạn hoặc số task khác dự kiến, kiểm tra lại trước khi tăng guard. CPU 4 và runner profile do workflow đặt, seed lấy từ JSON.

## Quy tắc phân tích R02

1. Kiểm tra toàn bộ manifest bằng require-complete, đối chiếu provenance, tính hợp lệ và oversize. Dùng baseline G25 và parameter tries. Giữ cảnh báo confounded nếu toolkit phát hiện góc khác nhau trong manifest tích lũy.
2. **Chỉ dùng T1, T2, G25, T4 ở 90°** để suy luận ảnh hưởng của tries. Loại A45/A30/A15 và oversize trước khi lập giao hợp lệ phục vụ so sánh. Không dùng trực tiếp giao bảy cấu hình hay oracle toàn vòng cho kết luận về tries. Ghép theo family, input_file, input_sha256 và công bố số cặp thực tế.
3. **Total n là metric chính** trên cùng giao bốn cấu hình từng family. So Δ tổng và % so với G25, báo đồng hạng nếu bằng nhau. Win/Tie/Loss chỉ chẩn đoán độ phân tán. Không loại cấu hình vì số thắng ít hơn số thua. Kiểm tra các ca đóng góp lớn, chuyển đổi giữa 0 và dương, WA, packing ratio và nhóm complexity.
4. Trên toàn bộ execution của từng cấu hình 90°, báo crash, fallback, supervisor/outer timeout, invalid, số lần thử thực tế, greedy và final, phân bố CPU, CLI và checker riêng. Không thay giá trị thiếu bằng 0. Diễn giải đánh đổi riêng và tránh khẳng định khả năng tổng quát hóa từ một seed.
