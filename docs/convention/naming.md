# Quy ước đặt tên

Áp dụng cho nhánh, commit, PR, code và file. Tên kỹ thuật (nhánh, commit, PR title, định danh trong code, tên file) viết bằng **tiếng Anh**; nội dung mô tả trong PR/issue và tài liệu viết tiếng Việt.

## Nhánh

Mẫu: `<loại>/<mô-tả-ngắn>` — chữ thường, nối bằng `-`, không dấu.

| Loại | Dùng khi | Ví dụ |
|---|---|---|
| `feat` | Thêm tính năng | `feat/blf-engine` |
| `fix` | Sửa lỗi | `fix/checker-circle-gap` |
| `refactor` | Đổi cấu trúc, không đổi hành vi | `refactor/geometry-utils` |
| `perf` | Tăng tốc | `perf/strtree-broad-phase` |
| `exp` | Thử nghiệm, có thể bỏ | `exp/ga-crossover-ox` |
| `docs` | Tài liệu | `docs/readme-setup` |
| `chore` | Cấu hình, công cụ, dependency | `chore/add-optuna` |

## Commit

Theo [Conventional Commits](https://www.conventionalcommits.org/): `<loại>(<phạm vi>): <mô tả>`

- Tiếng Anh, thể mệnh lệnh, chữ thường, không dấu chấm cuối, tối đa ~72 ký tự.
- Loại: `feat`, `fix`, `refactor`, `perf`, `test`, `docs`, `chore`, `ci`.
- Phạm vi: `checker`, `preprocess`, `engine`, `strategy`, `optimize`, `ml`, `tools`, `app`, `data`.
- Thay đổi phá vỡ giao diện: thêm `!` sau loại, ví dụ `feat(engine)!: return placements as dataclass`.

Ví dụ:

```
feat(checker): check cut gap against true circles
fix(engine): keep 1 mm gap inside concave notches
perf(optimize): cache nfp per angle pair
test(checker): add edge cases from organizer demo
```

## Pull request

- **Tiêu đề:** cùng mẫu với commit, ví dụ `feat(engine): bottom-left fill with nfp`.
- **Mô tả:** tiếng Việt, theo `.github/pull_request_template.md`; ghi `Closes #<số>` nếu có issue.
- Khi merge dùng **merge commit** (giữ nguyên lịch sử commit của nhánh); message mặc định `Merge pull request #<số> ...`, không cần sửa.

## Issue

- Tiêu đề: `[Bug] ...` hoặc `[Feat] ...` (template tự điền), mô tả ngắn tiếng Việt.
- Nhãn: `bug`, `enhancement`, cộng nhãn phạm vi nếu cần.

## Code (Python)

| Định danh | Kiểu | Ví dụ |
|---|---|---|
| Biến, tham số | `snake_case` | `piece_count` |
| Hàm, phương thức | `camelCase` | `placePolygon` |
| Class, Enum | `PascalCase` | `NestingEngine` |
| Hằng | `UPPER_SNAKE_CASE` | `GAP_MM` |
| Hàm/biến nội bộ module | thêm `_` đầu | `_edgeList` |

- Comment và docstring bằng tiếng Anh, từ ngữ đơn giản, giải thích *vì sao*.
- Đơn vị đo là mm; tên biến góc ghi rõ đơn vị (`theta_rad`, `angle_deg`).

## File và thư mục

- Python, YAML, script, dữ liệu: `snake_case`, ví dụ `greedy_b.py`, `final_config.yaml`.
- Test: `tests/test_<module>.py`, hàm `test_<hành_vi>`.
- Tài liệu Markdown trong `docs/`: `kebab-case`, ví dụ `docs/convention/naming.md`.
- Frontend (nếu có): theo quy ước của framework, ghi rõ trong `app/frontend/README.md`.
