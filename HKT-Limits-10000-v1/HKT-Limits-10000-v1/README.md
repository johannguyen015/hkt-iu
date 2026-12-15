# HKT Limits 10K v1

Bộ 10.000 đề JSON độc lập theo đề thi IT Hackathon 2026, tạo ngày 15/12/2026. Mỗi đề dùng khổ vải 6.000 × 1.500 mm. Một bộ có 1–30 loại, 1–40 mảnh tính cả số bản sao. Mỗi đa giác đơn có 3–256 đỉnh ngược chiều kim đồng hồ và tối đa 6 chữ số thập phân. Bán kính tròn là số nguyên dương. Khi xếp có thể xoay và tịnh tiến, cấm lật. Khoảng cách giữa hai mảnh tối thiểu 1 mm, được chạm mép vải.

## Phân chia cố định

| Thư mục | Đề | 30 loại và 40 mảnh | Trộn tròn và đa giác | Có đa giác 256 đỉnh | Chắc chắn 0 bộ |
|---|---:|---:|---:|---:|---:|
| train | 7.000 | 1.054 | 1.820 | 491 | 70 |
| val | 1.500 | 226 | 390 | 107 | 15 |
| test | 1.500 | 226 | 390 | 107 | 15 |
| Tổng | 10.000 | 1.506 | 2.600 | 705 | 100 |

Các cột đặc điểm có thể giao nhau. Từng tập có đủ 765 cặp (số loại, số mảnh) khả thi về số lượng và 254 mức số đỉnh từ 3 đến 256. Có đề 40 bản sao cùng loại. Mỗi tập đều có bán kính 1, 750 và 751 mm. Chưa bao phủ mọi tổ hợp kích thước và hình dạng.

## Phân bố theo nguồn sinh

Tất cả đều tự sinh hình học mới, không tái sử dụng đường viền từ các tập cũ. Tỉ lệ từng nhóm như nhau giữa train, val và test.

| Mã nhóm | Số đề | Đặc điểm |
|---|---:|---|
| garment | 3.400 | Mô phỏng rập, 6–16 loại, 4–96 đỉnh, tối đa 4 bản sao mỗi loại |
| mixed | 1.800 | Đa giác và đĩa tròn trong cùng bộ |
| concave | 1.200 | L, T, U và đa giác sao lõm |
| irregular | 900 | Có ít nhất một đa giác 97–256 đỉnh |
| circles | 600 | Nhiều loại đĩa tròn |
| long | 600 | Dải dài trên 1.500 mm |
| max_mixed | 600 | 30 loại, 40 mảnh, có đĩa bán kính 1 mm |
| max_polygon | 600 | 30 loại, 40 mảnh, có tam giác, đỉnh thẳng hàng và 256 đỉnh |
| max_vertices | 100 | 30 đa giác đều có 256 đỉnh, tổng 40 mảnh |
| tangent | 100 | Bán kính 750 mm vừa sát khổ vải |
| oversize | 100 | Bán kính 751 mm, đường kính 1.502 mm vượt khổ vải |

Bộ kiểm tra nội bộ đã xác nhận cách đặt đủ một bộ cho 9.900 đề khi sinh. 100 đề oversize có đầu vào hợp lệ và không thể đặt đủ một bộ. Không lưu cách đặt vào đầu vào. Dữ liệu chưa có nhãn tối ưu cho toàn tập và chưa qua bộ kiểm tra chính thức.

## Dùng cho học máy

- Đọc các tệp trong đúng thư mục đã chia. Chỉ dùng train để học trọng số, chuẩn hóa, chọn đặc trưng thống kê và tạo biến thể. Các biến thể phải giữ cùng tập với đề gốc.
- Chọn tham số và thời điểm dừng bằng val. Chốt cấu hình trước khi đo test. Chưa chạy G25 hay huấn luyện trên bộ này.
- Tệp index.csv dùng cho quản lý dữ liệu. Cột file là đường dẫn tương đối, family là nhóm sinh, types là số loại, pieces là tổng số mảnh, circles là số loại tròn, area_mm2 là diện tích một bộ. n_area là phần nguyên của 9.000.000 chia cho diện tích bộ. Đây là cận trên, có thể không đạt được. Không dùng tên tệp, nhóm sinh, thông tin chia tập hoặc kết quả giải làm đặc trưng dự đoán.
- Mỗi đề dùng nguồn số ngẫu nhiên riêng theo tập và chỉ số. Tên tệp được băm và thứ tự mảnh được trộn. So sánh SHA-256 và hai dấu hiệu hình học cấp đề giữa các tập và với 14.000 đề cũ (count10k, data/raw, data/gen). Dấu hiệu dùng diện tích tương đối và độ dài cạnh chuẩn hóa. Dấu hiệu thứ hai bỏ qua số bản sao và dùng thêm độ tròn. Bộ lọc đã loại 121 lượt sinh. Kiểm tra lại từ đĩa không phát hiện trùng theo ba tiêu chí. Làm tròn có thể bỏ sót mẫu gần giống. Các đề vẫn dùng chung họ hình.
- Phân bố chủ động tăng ca biên và giới hạn cận diện tích khi sinh ở 1–100 để giảm ảnh hưởng của đề mảnh rất nhỏ. Cận quan sát là 1–84, trung vị 16. Phân bố đề ẩn chưa biết. Nên báo cáo tổng số bộ, mức tăng theo từng nhóm và tỷ lệ sử dụng vải trung bình. Tránh để nhóm dễ hoặc nhiều bộ chi phối duy nhất việc chọn mô hình.
- audit.json ghi thống kê từng tập và SHA-256 của index.csv. Trong dự án, chạy từ research bằng `.venv/bin/python verify_limits10k.py` để kiểm tra lại, hoặc `.venv/bin/python limits10k.py --dest thu_muc_moi` để tái tạo. Cần giữ các tập tham chiếu và mã kiểm tra của hkt-iu.
