# R01 · Ảnh hưởng của bước góc khi xếp bộ chi tiết

## 1. Executive summary

**Giữ 90° làm mốc và thử chia thời gian cho hai lần tìm kiếm thay vì ba.** G25 đứng đầu theo tổng số bộ trên cả concave (19.734) và max_polygon (9.546). Giảm xuống 15° mất lần lượt 590 và 555 bộ. Phần lớn đầu vào hòa. Thiệt hại tập trung ở bài có nhiều mảnh tại cận diện tích.

Ngoại lệ đáng theo dõi là concave dưới 160 mảnh tại cận. A15 thắng 38, hòa 253, thua 2. Trên max_polygon, 54 đầu vào đều trả về 0 ở cả bốn cấu hình. Cần phân biệt khả năng tìm được bộ đầu tiên với khả năng tăng số bộ sau đó.

[Xem đề xuất R02](R02_proposal.md) · [Đánh giá tự động](49613561629/evaluation.md) · [13 bảng](49613561629/analysis_outputs/tables/) · [10 biểu đồ](49613561629/analysis_outputs/figures/) · [Metadata](49613561629/analysis_outputs/analysis_metadata.json)

## 2. Data integrity và correctness

Chỉ dùng gói hoàn chỉnh của run 49613561629, attempt 2 tại HEAD d680a17. Theo raw_results.jsonl, 7.250 dòng giữ provenance shard attempt 1 và 50 dòng thuộc attempt 2. Không nhập riêng báo cáo thiếu của attempt 1. Toolkit 1.1.0 ở faac26c, tests e897432, tài liệu 3d5ce39, không đổi mã ở HEAD. Biên bản trong repo còn ghi QA-10 NOT VERIFIED. Kết quả nghiệm thu độc lập 61/61 theo thông tin bàn giao.

Python 3.12.16 và Matplotlib 3.11.2 trong venv riêng. Cả validate-only và phân tích với require-complete đều exit 0, baseline G25, parameter angle_step, provisional=false. SHA-256 trước và sau của 11 tệp khớp input_artifact_hashes. Fingerprint giữ nguyên (xem mục tái sử dụng trong đề xuất).

- coverage.json, data_quality.csv và metadata ghi nhận 7.300/7.300, thiếu, dư, xung đột, trùng, không tương thích, bị loại và lỗi metric đều 0. Integrity, provenance và coverage đạt. Sáu đối chiếu MATCHED gồm coverage, summary, diagnostic_results, paired_comparisons, oversize_report và profiling_summary.
- 7.300 nghiệm status=ok và valid=true, 0 invalid. Một crash vẫn có nghiệm hợp lệ. Timeout nội bộ và fallback có thể chồng lấp. Các cờ này không thay đổi tiêu chí tính chất lượng.
- oversize_validation.csv ghi G25 đúng 100/100, n=0, utilization=0, WA bằng diện tích vải 9.000.000 mm² mỗi bài. Đường kính 1.502 mm vượt khổ 1.500 mm theo limits-tuning.md. Không xếp hạng nhóm này.

## 3. Kết quả theo configuration

C = concave (1.200), M = max_polygon (600), O = oversize (100). common_cohort_summary.csv và configuration_summary.csv trùng tập hợp lệ. Mỗi hàng dùng toàn bộ giao bốn cấu hình trong family. Pack là trung bình n/n_area, chuẩn hóa là Σn/Σn_area, dùng vải là tổng diện tích đã dùng chia tổng diện tích vải. WA tính bằng mm², làm tròn đến đơn vị. Đạt và gap so với cận diện tích floor(fabric_area/set_area), chưa biết tối ưu hình học.

| Nhóm | Σn | TB n | Pack | Chuẩn hóa | Dùng vải | ΣWA | Đạt | Σgap | TB gap |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C G25 | 19734 | 16.445 | 64.10% | 64.40% | 61.02% | 4209859983 | 0.92% | 10911 | 9.092 |
| C A45 | 19399 | 16.166 | 63.81% | 63.30% | 60.71% | 4243682275 | 1.00% | 11246 | 9.372 |
| C A30 | 19268 | 16.057 | 63.78% | 62.87% | 60.65% | 4249578496 | 1.08% | 11377 | 9.481 |
| C A15 | 19144 | 15.953 | 63.81% | 62.47% | 60.67% | 4248053626 | 1.25% | 11501 | 9.584 |
| M G25 | 9546 | 15.91 | 63.13% | 61.82% | 59.18% | 2204165585 | 3.83% | 5896 | 9.827 |
| M A45 | 9310 | 15.517 | 62.46% | 60.29% | 58.47% | 2242529514 | 4.00% | 6132 | 10.22 |
| M A30 | 9079 | 15.132 | 61.37% | 58.79% | 57.44% | 2298066775 | 4.00% | 6363 | 10.605 |
| M A15 | 8991 | 14.985 | 61.11% | 58.22% | 57.17% | 2312907493 | 4.17% | 6451 | 10.752 |

## 4. Kết quả riêng từng family

**Concave.** G25 cho WA thấp nhất. A15 đạt cận thường hơn G25 dù tổng n thấp hơn. Từ A30 sang A15, pack trung bình và sử dụng vải nhích lên trong khi tổng n giảm. Một bộ bổ sung trên bài có set_area lớn làm giảm WA nhiều hơn một bộ trên bài có set_area nhỏ.

**Max_polygon.** G25 dẫn cả pack, chuẩn hóa và sử dụng vải. A15 mất 5,814% so với G25, lớn hơn mức 2,9898% của concave. Kiểm tra phụ trên 516 bài cả bốn đều có n dương vẫn cho thứ tự 9.219 > 9.055 > 8.937 > 8.817 (raw_results.jsonl). Loại nghiệm rỗng không đảo thứ tự, nhưng sẽ bỏ qua rủi ro thực tế nên chỉ dùng để kiểm tra độ nhạy.

## 5. Angle-step sensitivity

parameter_sensitivity.csv xác nhận chỉ angle_step biến thiên, không có tham số gây nhiễu trong cấu hình. Theo thứ tự 90° → 45° → 30° → 15°, ΔΣn lần lượt là −335, −131, −124 ở C và −236, −231, −88 ở M. Tổng giảm đơn điệu. Đếm trực tiếp theo khóa input cho thấy chỉ 967/1.200 và 543/600 có chuỗi không tăng kể cả hòa. Điểm tốt nhất nằm ở biên 90°.

Mức mất tuyệt đối thu hẹp, nhưng bước đầu rộng 45°, hai bước sau rộng 15°. Chưa quan sát lợi ích toàn family để kết luận lợi ích biên giảm dần. Lưới 45° và 30° cũng không bao hàm nhau. Chi phí xét thêm hướng có thể lấn thời gian cải thiện nghiệm ở ngân sách cố định. Dữ liệu không đo trực tiếp cơ chế đó.

## 6. Paired comparisons

paired_comparison.csv và delta_n_distribution.csv, common_intersection. Ghép theo (family, input_file, input_sha256), trùng giao từng cặp. Δ = cấu hình sau trừ trước, % = 100 × ΔΣn / Σn trước. W/T/L là thắng/hòa/thua của cấu hình sau. Mẫu mỗi dòng C 1.200 hoặc M 600. Các cột đuôi đếm số cặp.

| Cặp | W/T/L | W/T/L (%) | ΔΣn | % | TB Δ | P50 | ≤−2 | −1 | +1 | ≥+2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C G25→A45 | 67/822/311 | 5.58/68.50/25.92 | -335 | -1.6976 | -0.279167 | 0.0 | 81 | 230 | 57 | 10 |
| C G25→A30 | 75/755/370 | 6.25/62.92/30.83 | -466 | -2.3614 | -0.388333 | 0.0 | 118 | 252 | 68 | 7 |
| C G25→A15 | 82/713/405 | 6.83/59.42/33.75 | -590 | -2.9898 | -0.491667 | 0.0 | 172 | 233 | 76 | 6 |
| C A45→A30 | 94/906/200 | 7.83/75.50/16.67 | -131 | -0.6753 | -0.109167 | 0.0 | 26 | 174 | 89 | 5 |
| C A45→A15 | 82/840/278 | 6.83/70.00/23.17 | -255 | -1.3145 | -0.2125 | 0.0 | 53 | 225 | 76 | 6 |
| C A30→A15 | 87/926/187 | 7.25/77.17/15.58 | -124 | -0.6436 | -0.103333 | 0.0 | 25 | 162 | 81 | 6 |
| M G25→A45 | 21/419/160 | 3.50/69.83/26.67 | -236 | -2.4722 | -0.393333 | 0.0 | 47 | 113 | 13 | 8 |
| M G25→A30 | 18/385/197 | 3.00/64.17/32.83 | -467 | -4.8921 | -0.778333 | 0.0 | 96 | 101 | 13 | 5 |
| M G25→A15 | 17/351/232 | 2.83/58.50/38.67 | -555 | -5.814 | -0.925 | 0.0 | 119 | 113 | 12 | 5 |
| M A45→A30 | 20/455/125 | 3.33/75.83/20.83 | -231 | -2.4812 | -0.385 | 0.0 | 19 | 106 | 15 | 5 |
| M A45→A15 | 18/394/188 | 3.00/65.67/31.33 | -319 | -3.4264 | -0.531667 | 0.0 | 46 | 142 | 11 | 7 |
| M A30→A15 | 18/465/117 | 3.00/77.50/19.50 | -88 | -0.9693 | -0.146667 | 0.0 | 7 | 110 | 10 | 8 |

Mỗi cực trị lấy một đại diện từ top_improved_json và top_regressed_json. Có thể đồng hạng.

| Cặp | Tăng mạnh nhất | Giảm mạnh nhất |
| --- | --- | --- |
| C G25→A45 | test/91794440efaf5fc27114.json (56→59, +3) | train/6ee50ff8cdae16aeb9b8.json (50→45, -5) |
| C G25→A30 | test/36ef604d75f09391a96e.json (24→27, +3) | train/6ee50ff8cdae16aeb9b8.json (50→43, -7) |
| C G25→A15 | test/39679cd1b2e6db414f78.json (5→7, +2) | train/6ee50ff8cdae16aeb9b8.json (50→42, -8) |
| C A45→A30 | test/36ef604d75f09391a96e.json (23→27, +4) | test/91794440efaf5fc27114.json (59→54, -5) |
| C A45→A15 | train/3a6dbc0b8cb5804d273b.json (19→22, +3) | test/91794440efaf5fc27114.json (59→55, -4) |
| C A30→A15 | train/8f8ffb0c2c4b72aaddf5.json (47→50, +3) | train/8711009b4115b6d44732.json (69→65, -4) |
| M G25→A45 | train/0efef5f1496a0a3960dd.json (0→39, +39) | test/eca79a0adbc3fe48acd2.json (38→0, -38) |
| M G25→A30 | train/be6f4361edf1f397f2ad.json (1→24, +23) | train/ae79c6fdce782fb5230d.json (46→0, -46) |
| M G25→A15 | test/d4f59e2dca6ca11d2ee1.json (0→25, +25) | train/fdb60ff0d9c138592ce7.json (39→0, -39) |
| M A45→A30 | train/617f6dfae8eeeef75735.json (0→27, +27) | train/ae79c6fdce782fb5230d.json (44→0, -44) |
| M A45→A15 | train/617f6dfae8eeeef75735.json (0→26, +26) | train/0efef5f1496a0a3960dd.json (39→0, -39) |
| M A30→A15 | train/ae79c6fdce782fb5230d.json (0→44, +44) | train/fdb60ff0d9c138592ce7.json (38→0, -38) |

So với G25, mọi ứng viên đều hòa quá nửa và thua nhiều hơn thắng. Chênh lệch tổng có cả thành phần phổ biến lẫn ngoại lệ. Ví dụ M trên train/0efef5f1496a0a3960dd.json có n_area=58, A45 được 39 trong khi ba cấu hình khác đều timeout supervisor và trả 0. Không thể quy riêng +39 cho góc.

## 7. Input complexity

complexity_summary.csv dùng cùng biên trên input duy nhất trong mỗi family. Bảng chính dùng total_pieces_at_area_bound, số mảnh mỗi bộ nhân n_area. Δ tính so với G25. Số cặp cũng là số common-valid. Không dòng nào trong 276 dòng bị cảnh báo dưới 15 mẫu. Số ca thắng hiếm vẫn cần thận trọng.

| Mảnh tại cận | Cặp | G25 Σn | Δ45 | Δ30 | Δ15 | Dẫn đầu | A15 W/T/L | Pack A15 | Pack G25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C [6, 160) | 293 | 1018 | 9 | 24 | 37 | A15 | 38/253/2 | 64.31% | 61.60% |
| C [160, 427) | 307 | 3010 | 10 | 6 | 0 | A45 | 36/239/32 | 66.44% | 65.88% |
| C [427, 961) | 299 | 5385 | -63 | -96 | -132 | G25 | 6/175/118 | 63.67% | 65.12% |
| C [961, 3160] | 301 | 10321 | -291 | -400 | -495 | G25 | 2/46/253 | 60.80% | 63.70% |
| M [40, 320) | 146 | 355 | -2 | -2 | 5 | A15 | 7/137/2 | 66.90% | 66.12% |
| M [320, 760) | 147 | 1109 | -7 | -18 | -19 | G25 | 5/130/12 | 62.35% | 63.53% |
| M [760, 1560) | 155 | 2594 | 26 | -39 | -98 | A45 | 4/69/82 | 59.25% | 61.69% |
| M [1560, 3200] | 152 | 5488 | -253 | -408 | -443 | G25 | 1/15/136 | 56.24% | 61.33% |

Đối chiếu A15 với G25 ở các đặc trưng còn lại. Mỗi ô theo thứ tự bin thấp đến cao, ghi số cặp/ΔΣn. ρ Spearman giữa đặc trưng và Δn lấy từ analysis_metadata.json trên toàn family. Dấu — là biến hằng.

| Đặc trưng | C | ρ C | M | ρ M |
| --- | --- | --- | --- | --- |
| piece_types | 280/-141 · 308/-165 · 307/-154 · 305/-130 | 0.007 | 600/-555 | — |
| pieces_per_set | 274/-73 · 312/-146 · 279/-175 · 335/-196 | -0.12 | 600/-555 | — |
| max_vertices | 299/-159 · 242/-139 · 279/-141 · 380/-151 | 0.016 | 600/-555 | — |
| total_polygon_vertices | 299/-115 · 297/-163 · 302/-156 · 302/-156 | -0.082 | 149/-85 · 150/-183 · 151/-86 · 150/-201 | 0.011 |
| circle_count | 1200/-590 | — | 600/-555 | — |
| n_area | 300/31 · 293/14 · 307/-126 · 300/-509 | -0.683 | 146/5 · 147/-19 · 155/-98 · 152/-443 | -0.723 |
| set_to_fabric_area_ratio | 300/-509 · 300/-122 · 300/10 · 300/31 | 0.683 | 150/-467 · 150/-72 · 150/-21 · 150/5 | 0.721 |
| total_pieces_at_area_bound | 293/37 · 307/0 · 299/-132 · 301/-495 | -0.684 | 146/5 · 147/-19 · 155/-98 · 152/-443 | -0.723 |
| total_vertices_at_area_bound | 300/39 · 300/-12 · 300/-151 · 300/-466 | -0.654 | 150/4 · 150/-23 · 150/-86 · 150/-450 | -0.704 |

Ở C, ít mảnh tại cận và set_area chiếm tỷ lệ lớn là hai dấu hiệu đáng theo dõi cho góc nhỏ. Số mảnh mỗi bộ riêng lẻ liên hệ yếu hơn. Số loại, đỉnh lớn nhất hay tổng đỉnh mỗi bộ không cho xu hướng rõ. Ở M, 30 loại, 40 mảnh và max_vertices=256 cố định, nên xếp hạng theo số mảnh tại cận trùng n_area. Cả hai family không có hình tròn. Không thể tách tác động các biến hằng hay quy quan hệ giữa các proxy phụ thuộc nhau thành nhân quả.

M ở [760,1560) có A45 tăng 26 bộ nhưng chỉ 9 thắng, 114 hòa và 32 thua. Tín hiệu này kém thuyết phục hơn nhóm C dưới 160. Không ngoại suy lợi ích sang góc dưới 15°.

## 8. Runtime và reliability

runtime_summary.csv, group_by=family_config, giây trên toàn bộ execution. CLI gồm khởi động và I/O. Checker độc lập đo riêng. Tất cả nhóm có tỷ lệ CLI >100 s và >120 s bằng 0%. Supervisor vẫn có thể hết thời gian bên trong CLI.

| Nhóm | Đo | N | TB | P50 | P90 | P95 | P99 | Max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C A15 | CLI | 1200 | 91.7447 | 93.1806 | 94.7999 | 95.0852 | 95.1329 | 95.1545 |
| C A15 | Checker | 1200 | 0.1193 | 0.1132 | 0.1555 | 0.1692 | 0.2092 | 0.268 |
| C A30 | CLI | 1200 | 91.7044 | 93.1943 | 94.7523 | 95.0636 | 95.1323 | 95.1677 |
| C A30 | Checker | 1200 | 0.1191 | 0.113 | 0.1562 | 0.1707 | 0.2047 | 0.2602 |
| C A45 | CLI | 1200 | 91.8363 | 93.2582 | 94.6401 | 94.9684 | 95.1333 | 95.1552 |
| C A45 | Checker | 1200 | 0.1206 | 0.1141 | 0.1601 | 0.1795 | 0.2187 | 0.2729 |
| C G25 | CLI | 1200 | 91.8319 | 93.2443 | 94.7647 | 95.0495 | 95.1362 | 95.1638 |
| C G25 | Checker | 1200 | 0.1214 | 0.1141 | 0.1642 | 0.1793 | 0.2219 | 0.2607 |
| M A15 | CLI | 600 | 90.1363 | 91.6002 | 94.5503 | 99.5848 | 99.6117 | 99.6184 |
| M A15 | Checker | 600 | 0.1502 | 0.1311 | 0.2372 | 0.2693 | 0.3436 | 0.389 |
| M A30 | CLI | 600 | 90.1331 | 91.5585 | 94.5611 | 99.5844 | 99.6037 | 99.6197 |
| M A30 | Checker | 600 | 0.1487 | 0.1322 | 0.2285 | 0.2584 | 0.3223 | 0.3924 |
| M A45 | CLI | 600 | 89.9266 | 91.6905 | 94.5569 | 99.5847 | 99.6117 | 99.6193 |
| M A45 | Checker | 600 | 0.1533 | 0.1352 | 0.2398 | 0.2851 | 0.3421 | 0.3916 |
| M G25 | CLI | 600 | 89.9442 | 91.526 | 94.5551 | 99.583 | 99.611 | 99.6177 |
| M G25 | Checker | 600 | 0.1544 | 0.1332 | 0.2487 | 0.2711 | 0.3516 | 0.4204 |
| O G25 | CLI | 100 | 0.1079 | 0.1004 | 0.1343 | 0.1354 | 0.1386 | 0.1472 |
| O G25 | Checker | 100 | 0.096 | 0.0885 | 0.1213 | 0.1223 | 0.124 | 0.1273 |

hardware_summary.csv và coverage.json, số task theo CPU. Mỗi cột trong C và M theo thứ tự G25/A45/A30/A15.

| CPU | Tổng | C | M | O |
| --- | --- | --- | --- | --- |
| Intel(R) Xeon(R) 6975P-C | 3450 | 562/575/576/566 | 268/280/280/291 | 52 |
| AMD EPYC 7763 64-Core Processor | 1100 | 175/191/163/172 | 96/108/83/92 | 20 |
| AMD EPYC 9V74 80-Core Processor | 1100 | 178/189/184/201 | 95/71/82/88 | 12 |
| AMD EPYC 9V45 96-Core Processor | 700 | 111/97/110/113 | 67/72/68/54 | 8 |
| INTEL(R) XEON(R) PLATINUM 8573C | 600 | 120/96/105/84 | 42/48/58/45 | 2 |
| Intel(R) Xeon(R) 6973P-C | 300 | 44/47/55/56 | 25/17/25/25 | 6 |
| Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 50 | 10/5/7/8 | 7/4/4/5 | 0 |

Không thấy đánh đổi nhất quán giữa thời gian CLI và chất lượng. Ví dụ A15 trên M mất nhiều bộ hơn dù TB CLI cao hơn G25. Phân bố CPU khác nhau, không quy đổi tốc độ. Thời gian sát trần không cho biết một lần tìm kiếm đã làm được bao nhiêu việc.

reliability_summary.csv và raw_results.jsonl, tỷ lệ trên toàn bộ task của hàng. ST là supervisor timeout, giao là ST đồng thời dùng fallback. Outer timeout và invalid đều 0% mọi nhóm.

| Nhóm | N | Crash | Fallback | ST | Giao | n=0 |
| --- | --- | --- | --- | --- | --- | --- |
| C A15 | 1200 | 0 (0.00%) | 106 (8.83%) | 0 (0.00%) | 0 | 0 |
| C A30 | 1200 | 0 (0.00%) | 99 (8.25%) | 0 (0.00%) | 0 | 0 |
| C A45 | 1200 | 0 (0.00%) | 94 (7.83%) | 0 (0.00%) | 0 | 0 |
| C G25 | 1200 | 0 (0.00%) | 85 (7.08%) | 0 (0.00%) | 0 | 0 |
| M A15 | 600 | 1 (0.17%) | 40 (6.67%) | 45 (7.50%) | 14 | 71 |
| M A30 | 600 | 0 (0.00%) | 42 (7.00%) | 43 (7.17%) | 13 | 72 |
| M A45 | 600 | 0 (0.00%) | 34 (5.67%) | 45 (7.50%) | 16 | 63 |
| M G25 | 600 | 0 (0.00%) | 38 (6.33%) | 39 (6.50%) | 15 | 62 |
| O G25 | 100 | 0 (0.00%) | 0 (0.00%) | 0 (0.00%) | 0 | 100 |

M/A15 trên test/a9833b630e6fa2e4f6f0.json có solver_crashed=true, exit_code=0, status=ok, valid=true, greedy 0, Sparrow và final 10, không fallback hay timeout. Giữ trong chất lượng R01, loại khỏi import. Chưa xác định nguyên nhân crash.

Trên M, mọi ST đều có n=0 và thiếu số lần thử. Có 61 input gặp ST ở ít nhất một cấu hình. Không cộng ST và fallback để đếm lỗi. Ở C, fallback tăng đều khi giảm bước góc. Ở M, fallback và ST dao động, chưa thấy quy luật đơn điệu.

## 9. Profiling

profiling_analysis.csv, reliability_summary.csv và raw_results.jsonl. Cột lần thử ghi số task theo 1/2/3/thiếu. Các cột TB kèm số quan sát, riêng final dùng toàn hàng. Δ dùng đúng các cặp có greedy. Oversize không ghi nhận các trường tìm kiếm.

| Nhóm | Lần thử | TB lần | TB greedy (N) | TB Sparrow (N) | TB final | TB Δ final−greedy |
| --- | --- | --- | --- | --- | --- | --- |
| C A15 | 8/5/1184/3 | 2.9825 | 3.4517 (1200) | 16.0439 (1094) | 15.9533 | 12.5017 |
| C A30 | 7/3/1186/4 | 2.9858 | 3.4458 (1200) | 16.1599 (1101) | 16.0567 | 12.6108 |
| C A45 | 6/2/1188/4 | 2.9883 | 3.435 (1200) | 16.5181 (1106) | 16.1658 | 12.7308 |
| C G25 | 6/2/1188/4 | 2.9883 | 3.41 (1200) | 17.0206 (1115) | 16.445 | 13.035 |
| M A15 | 27/15/497/61 | 2.872 | 0.0 (569) | 16.9962 (529) | 14.985 | 15.8014 |
| M A30 | 24/14/498/64 | 2.8843 | 0.0 (570) | 17.1951 (528) | 15.1317 | 15.9281 |
| M A45 | 27/15/502/56 | 2.8732 | 0.0 (571) | 17.3371 (537) | 15.5167 | 16.3047 |
| M G25 | 25/16/504/55 | 2.8789 | 0.0 (576) | 17.7435 (538) | 15.91 | 16.5729 |

Mọi Sparrow result quan sát được đều vượt greedy và bằng final. Phân tích này chịu thiên lệch vì runner ghi nhận kết quả lưu được. Mọi fallback có greedy đều giữ nguyên n ban đầu. Giá trị null không đại diện cho 0 hay một lần thử thất bại.

- C trên 1.200 cặp, Σgreedy theo G25/A45/A30/A15 là 4.092/4.122/4.135/4.142. Σ(final−greedy) là 15.642/15.277/15.133/15.002. G25 dẫn nhờ mức tăng sau khởi tạo dù tổng khởi tạo thấp hơn. Có 58 bài fallback ở cả bốn, ví dụ test/019f19b3b4d37f1143fa.json đều giữ 4.
- M trên 562 bài đủ cả bốn greedy, mọi greedy bằng 0. Tổng final là 9.448/9.226/9.035/8.940. Có 23 bài fallback cả bốn, ví dụ test/5c24ddc54e123df2e21e.json giữ 0. Tổng cộng 54 bài đều 0, chưa chứng minh bất khả thi.
- Trên các input ghi nhận đúng ba lần thử ở cả bốn cấu hình, G25 vẫn dẫn A15 ở C (19.679 so với 19.088, N=1.182) và M (9.111 so với 8.733, N=483). Số lần ghi nhận không giải thích hết chênh lệch. Đây là lát cắt sau thực thi, không thay cohort chính. Không suy ra thời gian preprocessing hay tối ưu từ các trường null.

## 10. Oracle potential

oracle_summary.csv, unique-best là thắng duy nhất, co-best bao gồm cả thắng duy nhất. Thứ tự G25/A45/A30/A15. Cột hòa đỉnh đếm input có nhiều cấu hình cùng dẫn.

| Family | G25 tốt nhất cố định | Oracle | Tăng | % | Unique-best | Co-best | Hòa đỉnh |
| --- | --- | --- | --- | --- | --- | --- | --- |
| concave | 19734 | 19877 | 143 | 0.7246 | 260/25/14/23 | 1074/829/779/751 | 878 |
| max_polygon | 9546 | 9704 | 158 | 1.6551 | 147/8/3/3 | 570/430/391/356 | 439 |

Chọn cấu hình cố định riêng mỗi family không tăng tổng vì cùng dẫn là G25. Nếu chỉ cộng mức tăng của cấu hình dẫn từng bin mảnh tại cận so với G25 trên chính dữ liệu này, C tăng 47, M tăng 31. Đây là ước lượng hồi cứu lạc quan. Sáu input có max(n)−n_G25 lớn nhất chiếm 130/158 bộ tăng ở M, so với 14/143 ở C (raw_results.jsonl). Oracle chỉ là trần thực nghiệm trong bốn cấu hình, chưa có selector.

## 11. Những kết luận đã có bằng chứng

- G25 dẫn theo tổng n và mức dùng vải trong cả hai family. Giảm góc làm mất nhiều bộ nhất ở nhóm có nhiều mảnh tại cận.
- M có rủi ro nghiệm rỗng hợp lệ, kể cả khi không có outer timeout. Một phần lợi ích oracle phụ thuộc vào vài ca biến động lớn.
- G25 ghi nhận ba lần thử ở 1.188/1.200 bài C và 504/600 bài M. Đây là cơ sở để thử cách chia thời gian khác.

## 12. Những giả thuyết cần benchmark thêm

Chia thời gian thành hai phần có thể giúp xử lý bài nhiều mảnh tốt hơn, nhưng giảm cơ hội chỉnh mục tiêu n. Những ca hết giờ trước khi ghi nhận lần thử có thể không hưởng lợi. Góc nhỏ trên C dưới 160 mảnh đáng kiểm tra lại nếu sau này ưu tiên nhóm đó.

## 13. Đề xuất R02

Ưu tiên T2 tại 90°, tries=2 cho cả hai family, so trực tiếp với G25. Giữ lịch sử R01, tách các cặp chỉ đổi tries khỏi phân tích góc. Không mở rộng lưới góc ở vòng này. Xem [thiết kế và tiêu chí quyết định](R02_proposal.md).

## 14. Chi phí và lợi ích kỳ vọng

9.100 task logic, 7.299 tái sử dụng có điều kiện, 1.801 cần chạy gồm một lần chạy lại A15. 37 shard, 50,0278 runner-giờ, lý tưởng 2,5014 giờ ở 20 runner. Giá trị kỳ vọng là kiểm tra ảnh hưởng của cách chia thời gian lên nhóm nhiều mảnh. R01 chưa đo tries khác 3 nên chưa dự báo được số bộ tăng.

## 15. Limitations

Một seed, một bộ tuning gộp các split và phần cứng khác nhau. Chưa có lặp độc lập, kiểm định ý nghĩa hay bằng chứng tổng quát hóa. Tỷ lệ đạt cận, WA và tổng n trả lời các câu hỏi khác nhau. Không gộp thành điểm hoặc tự chọn cấu hình thi đấu.
