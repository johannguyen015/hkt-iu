# Dữ liệu 4 nhóm cho tinh chỉnh g25

Copy từ bộ HKT Limits 10K v1 (nhánh `tien` của `back-to-name`, tạo 15/12/2026), 4 nhóm đầu (16/12), thêm 7 nhóm còn lại ngày 17/12 (đủ 11 nhóm sinh):

| Nhóm | train | val | test |
|---|---:|---:|---:|
| mixed | 1260 | 270 | 270 |
| irregular | 630 | 135 | 135 |
| max_mixed | 420 | 90 | 90 |
| tangent | 70 | 15 | 15 |
| garment | 2380 | 510 | 510 |
| concave | 840 | 180 | 180 |
| circles | 420 | 90 | 90 |
| long | 420 | 90 | 90 |
| max_polygon | 420 | 90 | 90 |
| max_vertices | 70 | 15 | 15 |
| oversize | 70 | 15 | 15 |

Mỗi nhóm: `<nhóm>/{train,val,test}/*.json` và `<nhóm>/index_<nhóm>.csv` (cột như `index.csv` gốc; `file` là đường dẫn tương đối trong thư mục nhóm, `n_area` = n_max).
Dùng bởi `tools/groups/`. Không dùng tên file, nhóm, tập làm đặc trưng dự đoán.
