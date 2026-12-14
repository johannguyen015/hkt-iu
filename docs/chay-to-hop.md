# Đua tổ hợp trên nhiều máy (race, không làm trùng việc)

Mục tiêu: tìm **5 tổ hợp cho n lớn nhất** của bảng chính 154 mã (`configs/combos154.txt`) trên 370 file của
`configs/eval370.txt`, để làm **nhãn train AI**: điểm mặc định = **Σn / Σn_max**, thời gian không tính (lời giải lỗi
vẫn = 0). Muốn chấm như đề nộp: `init --metric wa --timeout 120`. Muốn đua bản chạy lâu (600 s/file): `init --long`.
Thêm bao nhiêu máy cũng được, lúc nào cũng được; không máy nào nhận hay chạy lại file máy khác đã nhận.

## Cách đua (successive halving)

| Vòng | Mã còn lại | File (cộng dồn) | Giữ lại |
|---|---|---|---|
| 1 | 154 | 37 | 40 tốt nhất |
| 2 | 40 | 111 | 15 tốt nhất |
| 3 | 15 | 370 | **top 5** |

- Thứ tự file = phần 0, 1, …, 9 của hàng đợi cũ (`files[k::10]`), nên vòng 1 dùng lại phần 0 đã chạy xong.
- Điểm một mã = Σn / Σn_max trên các file của vòng (`--metric wa`: Σ n × A_bộ, tức tổng WA); bằng điểm thì mã chạy
  nhanh hơn đứng trên. Mã bằng điểm với mã cuối cùng được giữ thì cũng được giữ.
- File mới của một vòng chia thành **khối ~12 file**; một phần việc = (vòng, mã, khối).
- Hết vòng thì máy đầu tiên thấy đủ dòng tự xếp hạng, ghi danh sách vòng sau; mọi máy dùng danh sách đó.

## Vì sao không trùng việc

- Trạng thái chung (nhánh **`race`**, 1 file `state.json`) chỉ đổi bằng **giao dịch**: đọc → sửa → commit đè lên đúng
  bản vừa đọc → push. Nếu ai đó đổi trước, git từ chối push (không fast-forward), máy đọc lại và thấy phần việc đã có chủ.
  Vì vậy **một phần việc chỉ có một chủ còn sống**, bất kể bao nhiêu máy.
- Nhánh `race` chỉ đổi khi nhận / xong / trả việc (vài lần mỗi máy-giờ); kết quả và nhịp tim đi vào **nhánh riêng
  của từng máy** `race-runs/<máy>` (push đè, không ai khác ghi) → hết cảnh tranh push như hàng đợi cũ.
- Máy chỉ chạy những file của phần việc **chưa có dòng nào** (gộp dòng của mọi máy + nhánh `results` cũ).
- Máy mất mạng / bị tắt: nhịp tim ngừng, sau **25 phút** phần việc về lại hàng đợi, máy sau chạy tiếp từ file chưa có dòng.
  Máy cũ sống lại thấy mất phần việc thì tự dừng nó (kiểm tra mỗi 3 phút). Trùng tối đa là file đang dở lúc đó;
  dòng trùng không làm sai kết quả (mỗi (mã, file) lấy đúng một dòng, cùng một quy tắc ở mọi máy).
- Tên máy (`--runner`) trùng với một máy đang sống thì runner từ chối chạy.
- Một file làm solver văng lỗi được ghi thành dòng n = 0 (như bài nộp bị lỗi), không bao giờ bị nhận lại mãi.

## Chạy công bằng (thời gian so được giữa các máy)

- Mọi mã chạy như trên **một máy 4 nhân** (`NESTING_CPUS=4`): portfolio dùng 4 tiến trình, best_of một tiến trình mỗi
  thành viên. Mã chiếm đúng số nhân nó dùng (tối đa 4): B / A / lai = 1, cặp không có song song = 2, có song song = 4.
  Máy không đủ nhân trống thì không nhận mã đó (Colab 2 nhân chỉ nhận mã 1–2 nhân).
- Tiến trình con đặt `OMP_NUM_THREADS=1` (và các biến tương tự) để numpy không tự mở thêm luồng.
- Dòng cũ của nhánh `results` chỉ được dùng nếu cùng mã phiên bản engine / chiến lược, từ máy `gh-*` hoặc `kaggle-*`,
  và **không** phải mã có song song (hàng đợi cũ chạy chúng với nhiều tiến trình hơn số nhân).

## 0. Chuẩn bị một lần

1. Repo chính **public**; token như cũ (`RESULTS_TOKEN`, quyền *Contents: Read and write*).
2. Một người tạo cuộc đua (một lần):

```bash
uv run python scripts/race.py init
```

Đổi cấu hình: `--sizes 37,111,370 --keep 40,15,5 --block 12 --metric ratio --timeout 0 --cpus 4 --long`. Làm lại từ đầu: `--reset`
(mất claim và vòng; dòng kết quả vẫn còn và được dùng lại).

## 1. GitHub Actions (mỗi tài khoản 20 job × 4 vCPU)

Như cũ: biến `COMBO_ACCOUNT`, fork thêm `RESULTS_REPO` + secret `RESULTS_TOKEN`; bấm **Run workflow** của
*Combination runs* một lần, lịch 6 giờ tự mở vòng mới. Fork mới có thể chỉ chạy 5 job cùng lúc, 15 job còn lại xếp hàng.

## 2. Kaggle / Colab

Ô notebook như cũ (mẫu ở đầu `scripts/notebook_runner.py`), chỉ đổi `--runner`. Solver chỉ dùng CPU: **GPU / TPU
không làm nhanh hơn**; Colab thường cho 2 nhân nên chỉ nhận mã 1–2 nhân.

## 3. Máy local

```bash
uv run python scripts/race.py run data/raw --runner local-vi --slots 8
```

Dừng bằng Ctrl+C lúc nào cũng được (đẩy dòng đã có, trả phần việc dở). Log: `results/race_logs/<máy>/`,
dòng: `results/race_staging/<máy>/rows/`. Chạy lại trên máy khác cùng tên: dòng cũ được tải về và gộp.

## 4. Xem tiến độ và xếp hạng

```bash
uv run python scripts/race.py status                 # vòng hiện tại, máy đang sống, top 20 tạm
uv run python scripts/race.py status --csv results/race_ranking.csv
```

Khi xong, `status` in bảng **final** của vòng cuối: 5 dòng đầu là top 5.

## Hàng đợi cũ (`run_combos.py --queue`, nhánh `results`)

Không dùng nữa cho bảng chính: lỗi văng ở `pairing.py` (file `set_000046.json`) làm máy nhận lại cùng phần việc mỗi
~30 s, nhánh `results` nhận ~1.500 commit/giờ và máy đẩy chậm (local, Colab) không bao giờ đẩy được. Dòng đã có trên
nhánh `results` vẫn được race dùng lại (theo điều kiện ở trên). `run_combos.py --codes` (danh sách cố định, không đồng bộ)
vẫn dùng được.

## Bảng chính 154 mã

NFP; bitmap và đa phân giải tắt; ôm sát bật/tắt × ghép cặp bật/tắt × 4 kiểu tối ưu × 10 tập chiến lược
(B, A, lai, song song: 4 đơn + 6 cặp; A / lai / song song luôn bật xoay 180° và lệch hàng, viết chữ hoa A / Y / S).
160 tổ hợp, bỏ 6 trùng do logic (B đơn có tối ưu không dùng ghép cặp) → 154. BLF, bitmap, đa phân giải, xoay 180°,
lệch hàng được đo sau bằng ablation trên các mã đứng đầu (plan mục 8).

## Tập 370 file (`configs/eval370.txt`)

Lấy mẫu phân tầng từ 1000 file: 11 đặc trưng bộ (số loại, số mảnh, A_bộ, n_max, diện tích mảnh lớn / nhỏ nhất,
độ lõm, tỉ lệ hộp bao, tỉ trọng mảnh lớn nhất, kích thước hộp bao lớn nhất) chuẩn hoá, chia ~92 cụm k-means,
mỗi cụm lấy 37 % số file, rải đều dọc trục chính của cụm. Thử mọi cỡ 200–400 (bước 10), mỗi cỡ 40 cách chia cụm;
cỡ 370 có phân bố khớp 1000 file nhất.

Kiểm chứng:
- Phân bố 11 đặc trưng: KS D lớn nhất 0,027 (mẫu ngẫu nhiên cùng cỡ trung bình 0,052).
- Chạy thật 2 tổ hợp (A, lai) trên đủ 1000 file (không dùng để chọn file): n/n_max trung bình 0,6329 / 0,6318 (A),
  0,6966 / 0,6965 (lai); chênh lệch lai − A mỗi file 1,641 / 1,642 bộ.
