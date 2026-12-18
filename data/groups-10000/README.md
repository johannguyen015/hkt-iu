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
| crescent (mới 18/12) | 700 | 150 | 150 |
| notch (mới 18/12) | 420 | 90 | 90 |

Mỗi nhóm: `<nhóm>/{train,val,test}/*.json` và `<nhóm>/index_<nhóm>.csv` (cột như `index.csv` gốc; `file` là đường dẫn tương đối trong thư mục nhóm, `n_area` = n_max).
Dùng bởi `tools/groups/`. Không dùng tên file, nhóm, tập làm đặc trưng dự đoán.

**crescent và notch (18/12/2026, không thuộc 10K):** 1000 + 600 file sinh bằng `tools/groups/newgroups.py` (seed `hkt-new-v1-20261218`), cùng định dạng và cột index. Là họ garment của bộ 10K (6-16 loại, bản sao ≤ 4, đa giác, 4-96 đỉnh, ≤ 40 mảnh, qua bộ kiểm tra với 1 bộ) có thêm mảnh lấy nguyên từ raw: crescent 1-2 loại là mảnh lưỡi liềm (89 hoặc 96 đỉnh, độ lồi 0,417 ± 0,005); notch 1-3 loại là mảnh khuyết nhẹ (độ lồi 0,6-0,86, 50-79 đỉnh), không có lưỡi liềm. `n_area` của file lấy mẫu từ n_max của các file raw cùng loại. Không trùng sha256, `geometry`, `pattern` với 10 000 file, raw và gen (không so với count10k cũ, không có trong repo). Kết quả kiểm so với raw: `new-groups-check.md`; chạy lại `uv run python -m tools.groups.newgroups check --report data/groups-10000/new-groups-check.md`.
