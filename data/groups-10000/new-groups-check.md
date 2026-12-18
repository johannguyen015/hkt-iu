# Kiểm crescent và notch so với raw

Bộ sinh: `tools/groups/newgroups.py` (seed `hkt-new-v1-20261218`), dựa trên bộ sinh garment của HKT Limits 10K. Tham chiếu không được trùng: 11 nhóm của 10K (10000 file, theo sha256 + 2 dấu hiệu hình học trong index) và 4000 file raw + gen (tính lại từ file).

## crescent: 1000 file (700 / 150 / 150)

Mảnh đặc biệt: 564 mảnh lấy nguyên từ raw (thư viện 381 mảnh, chỉ 2 hình) và 607 mảnh hình mới tự sinh cùng quy tắc (số đỉnh, độ lồi, diện tích như raw). Raw: 312 file có lưỡi liềm.

| Đặc trưng theo file | Raw: min / thập phân vị / max | Sinh: min / thập phân vị / max |
|---|---|---|
| types | 6 / [8.0, 9.0, 11.0, 12.0, 13.0, 14.0, 15.0, 15.0, 16.0] / 16 | 6 / [7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0] / 16 |
| pieces | 11 / [17.0, 19.6, 22.0, 25.0, 27.0, 29.0, 30.0, 33.0, 36.0] / 40 | 10 / [15.0, 17.0, 20.0, 21.4, 24.0, 26.0, 29.0, 32.0, 34.0] / 40 |
| max_vertices | 89 / [89.0, 89.0, 89.0, 89.0, 89.0, 96.0, 96.0, 96.0, 96.0] / 96 | 89 / [89.0, 89.0, 89.0, 92.0, 96.0, 96.0, 96.0, 96.0, 96.0] / 96 |
| n_area | 8 / [12.0, 15.0, 17.0, 19.0, 21.5, 24.0, 28.0, 32.0, 36.7] / 44 | 8 / [13.0, 15.0, 17.0, 20.0, 22.0, 25.0, 28.0, 32.0, 37.0] / 44 |
| max_copies | 2 / [3.0, 4.0, 4.0, 4.0, 4.0, 4.0, 4.0, 4.0, 4.0] / 4 | 2 / [3.0, 3.0, 4.0, 4.0, 4.0, 4.0, 4.0, 4.0, 4.0] / 4 |

Số loại là mảnh đặc biệt (crescent_types) mỗi file: raw {1: 253, 2: 51, 3: 6, 4: 2}; sinh {1: 829, 2: 171}.
Mọi file đều là đa giác (không có hình tròn), bản sao tối đa 4, đỉnh tối đa theo file 89-96.

Kết quả kiểm: **đạt**

## notch: 600 file (420 / 90 / 90)

Mảnh đặc biệt: 379 mảnh lấy nguyên từ raw (thư viện 709 mảnh, chỉ 7 hình) và 387 mảnh hình mới tự sinh cùng quy tắc (số đỉnh, độ lồi, diện tích như raw). Raw: 361 file có mảnh khuyết, không có lưỡi liềm.

| Đặc trưng theo file | Raw: min / thập phân vị / max | Sinh: min / thập phân vị / max |
|---|---|---|
| types | 6 / [8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0] / 16 | 6 / [7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0] / 16 |
| pieces | 11 / [15.0, 18.0, 21.0, 23.0, 26.0, 28.0, 29.0, 31.0, 34.8] / 40 | 10 / [15.0, 17.0, 19.0, 21.0, 23.0, 26.0, 29.0, 32.0, 35.0] / 40 |
| max_vertices | 52 / [75.0, 75.0, 76.0, 81.0, 81.0, 89.0, 89.0, 89.0, 89.0] / 89 | 51 / [67.1, 75.0, 76.0, 80.0, 84.0, 88.0, 91.0, 93.0, 95.0] / 96 |
| n_area | 6 / [11.0, 13.0, 15.0, 17.0, 19.0, 21.0, 24.0, 28.0, 33.0] / 43 | 6 / [11.0, 13.0, 14.0, 16.0, 18.0, 20.0, 23.0, 25.8, 31.0] / 43 |
| max_copies | 2 / [3.0, 4.0, 4.0, 4.0, 4.0, 4.0, 4.0, 4.0, 4.0] / 4 | 2 / [3.0, 3.0, 4.0, 4.0, 4.0, 4.0, 4.0, 4.0, 4.0] / 4 |

Số loại là mảnh đặc biệt (notch_types) mỗi file: raw {1: 248, 2: 98, 3: 13, 4: 1, 5: 1}; sinh {1: 452, 2: 130, 3: 18}.
Mọi file đều là đa giác (không có hình tròn), bản sao tối đa 4, đỉnh tối đa theo file 51-96.

Mọi file notch đều có ≥ 1 mảnh khuyết (600/600). Bộ sinh panel thường không tự tạo được loại mảnh này: trong 3000 panel mẫu độ lồi thấp nhất là 0.868 (> 0,86), có 0 panel trong khoảng 0,6-0,86 với 50-79 đỉnh; nên mảnh khuyết là mảnh raw hoặc panel có vết lõm sâu (`newNotch`).

Kết quả kiểm: **đạt**

