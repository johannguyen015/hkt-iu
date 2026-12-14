# Quy ước làm việc

## Môi trường

- Dùng [uv](https://docs.astral.sh/uv/), Python 3.12 (ghim trong `.python-version`).
- Cài: `uv sync`. Chạy mọi lệnh qua `uv run ...`.
- Thêm thư viện: `uv add <gói>` (chỉ dùng khi phát triển: `uv add --dev <gói>`). Không dùng `pip install`. Commit cả `pyproject.toml` và `uv.lock`.

## Quy trình một đầu việc

1. Tạo hoặc nhận issue, tự gán mình.
2. Cập nhật `main`: `git switch main` → `git pull`.
3. Tạo nhánh theo [naming.md](naming.md): `git switch -c feat/<mô-tả>`.
4. Code + test. Commit nhỏ, thường xuyên.
5. Trước khi đẩy:
   - `uv run ruff format`
   - `uv run ruff check`
   - `uv run pytest`
6. `git push -u origin <nhánh>`, mở PR vào `main`, điền template.
7. Cần **ít nhất 1 người review**. Sửa theo góp ý bằng commit mới (không force-push khi đang review).
8. Merge bằng **merge commit**, xóa nhánh.

## Quy tắc chung

- **Không push thẳng `main`.**
- Vì merge giữ nguyên lịch sử, mỗi commit trong nhánh phải đúng quy ước commit.
- Một PR một mục đích, càng nhỏ càng dễ review (gợi ý < 400 dòng thay đổi).
- Nhánh sống lâu thì rebase hoặc merge `main` vào thường xuyên để tránh xung đột lớn.
- Thay đổi giao diện dùng chung (checker, engine API, format dữ liệu) phải báo nhóm trước khi merge.

## Ràng buộc kỹ thuật từ đề (bắt buộc)

- Mọi lời giải phải qua checker nội bộ trước khi coi là hợp lệ; một lỗi thì test đó n = 0.
- Tính đỉnh đầu ra từ đa giác gốc: Qᵢ = T + Rot(θ)·(Pᵢ − G); in ≥ 9 chữ số thập phân.
- Khe 1 mm giữa mọi cặp mảnh (kể cả cùng bộ); không áp dụng với mép vải. Hình tròn dùng hình tròn thật.
- Không nhận diện file test, không truy cập mạng khi chạy, mỗi test < 2 phút.

## Dữ liệu

- Dữ liệu train của BTC: chép thư mục `train/` của dataset vào `data/raw/` (đã commit trong repo này).
- Kết quả sinh ra lớn để ở `data/processed/` (không commit).
- Chỉ commit lời giải tốt nhất nhỏ gọn trong `data/best_solutions/`.
