# Tra cứu kết quả theo tag

Kết quả chạy hàng đợi nhãn nằm trong **git tag** của repo `tuongvii2327/back-to-name` (tạo bởi `infra/label_queue.py`). Tag có tên duy nhất nên dùng làm khóa.

## Lấy tag về

```bash
git fetch --tags
```

Đọc tag không cần token. Không gọi GitHub API cho từng tag (hơn 80 000 tag).

## `lq/*` – claim (máy nhận việc)

```text
lq/<config>/<file>/a<k>        message: "<máy> slot <j>"  (hoặc "... retakes a<k-1>")
```

- `<config>`: id trong `configs/labels/configs.json` (ví dụ `g24`).
- `<file>`: tên file không đuôi: `set_NNNNNN` (dữ liệu BTC) hoặc `gen_<họ>_NNNNN` (dữ liệu sinh).
- `a<k>`: lần thử. `a0` là lần đầu; claim quá hạn mà không có kết quả thì máy khác tạo `a<k+1>`.

## `ld/*` – kết quả

```text
ld/<config>/<file>/<n>-<n_max>-<valid>-<giây>-<máy>
```

- `n`: số bộ xếp được; `n_max`: số bộ tối đa theo diện tích.
- `valid`: 1 = qua checker, 0 = không.
- `<giây>`: thời gian chạy, làm tròn xuống.
- `<máy>`: tên máy (`gh_main_r2_12`, `kag_…`, `gcp_01b`, `local_…`).

## Đọc message JSON

```bash
git for-each-ref refs/tags/ld/g24 --format='%(refname:strip=2)%09%(contents:subject)'
```

Message là một dòng JSON:

| Khóa | Ý nghĩa |
|---|---|
| `n`, `n_max`, `valid`, `time_s` | như trong tên tag |
| `WA` | diện tích vải thừa |
| `host`, `cpu_count` | máy chạy |
| `git_commit` | commit đã chạy (dùng để tra mã engine / chiến lược) |
| `poses_gz` | bố cục: gzip + base64 của JSON `[[type, set, angle, [x, y]], …]`; chỉ có khi hợp lệ (tag cũ có thể không có) |

Giải nén bố cục: `json.loads(gzip.decompress(base64.b64decode(poses_gz)))`.

Một đơn vị (config, file) có thể có hơn một tag `ld/*` (máy bị coi là chết vẫn gửi kết quả). `label_queue.py` lấy tag đầu tiên theo thứ tự tên.

## Suy stage

Tag **không ghi stage**. Suy từ `configs/labels/stages.json` và config id:

1. Stage là phần tử thứ k trong `stages` (k bắt đầu từ 1), gồm tập file `files` và danh sách config `only`.
2. Kết quả `(config, file)` thuộc stage đầu tiên có config đó trong `only` và có file đó trong tập file (một đơn vị đã xong không chạy lại).
3. Stage `best_of_groups` không có `only`: các config là mỗi phần tử của nhóm cộng `suffix` (ví dụ `s01L`).
4. Ngoại lệ lấy từ lịch sử git: stage `eval60` đã bỏ khỏi `stages.json` (commit `e036387ba0`); `c41`–`c44` từng nằm trong stage 1 (thêm ở `2da794e6be`, bỏ ở `99318ea79d`).

`stages.json` mới nhất (có stage 14–17, config `b*`, `n*`, `s*`) hiện nằm ở nhánh `exp/engine-compare`.

## Gom toàn bộ kết quả ra JSON

```bash
uv run python tools/collect_tag_results.py --repo . --config-ref origin/exp/engine-compare --out ../results_all
```

Kết quả: `results_all/<stage>/<config>/<file>.json` (một file cho mỗi tag `ld/*`; bản trùng đơn vị có đuôi `__2`) và `results_all/<stage>/README.md`. Script không xóa file cũ.
