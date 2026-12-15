# Dữ liệu 4 nhóm cho tinh chỉnh g25

Copy từ bộ HKT Limits 10K v1 (nhánh `tien` của `back-to-name`, tạo 15/12/2026), chỉ giữ 4 nhóm sinh:

| Nhóm | train | val | test |
|---|---:|---:|---:|
| mixed | 1260 | 270 | 270 |
| irregular | 630 | 135 | 135 |
| max_mixed | 420 | 90 | 90 |
| tangent | 70 | 15 | 15 |

Mỗi nhóm: `<nhóm>/{train,val,test}/*.json` và `<nhóm>/index_<nhóm>.csv` (cột như `index.csv` gốc; `file` là đường dẫn tương đối trong thư mục nhóm, `n_area` = n_max).
Dùng bởi `tools/groups/`. Không dùng tên file, nhóm, tập làm đặc trưng dự đoán.
