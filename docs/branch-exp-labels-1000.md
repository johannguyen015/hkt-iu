# Nhánh `exp/labels-1000`: chọn tổ hợp theo vòng loại rồi sinh nhãn trên 1000 file

## Lý do

Dò thông số quanh top 5 đã bão hoà (0,785–0,8439 trên hard9). Có 40 tổ hợp đạt ≥ 0,8 trên hard9
(`configs/labels/configs.json`). Chọn lọc theo vòng (successive halving), mỗi lần chạy 60 phút / file:

| Vòng | File | Tổ hợp | Đơn vị mới (tái dùng vòng trước) | Giữ lại |
|---|---|---|---|---|
| 1 | `configs/eval20.txt` | 40 | 800 | 20 tốt nhất |
| 2 | `configs/eval100.txt` | 20 | 20 × 80 = 1600 | 10 |
| 3 | `configs/eval500.txt` | 10 | 10 × 400 = 4000 | 5 |
| 4 | 1000 file | 5 | 5 × 500 = 2500 | nhãn |

Xếp hạng: Σn/Σn_max trên file của vòng, bằng nhau thì thời gian trung bình ngắn hơn, rồi thứ tự trong configs.json.

## Tập con đại diện (`scripts/pick_subsets.py`)

eval20 ⊂ eval100 ⊂ eval500, chọn tham lam để KS lớn nhất trên 13 đặc trưng bộ (`ml.features.setFeatures`) nhỏ nhất:
eval20 KS 0,098; eval100 KS 0,041; eval500 KS 0,011.

## Chặn chạy trùng (`scripts/label_queue.py`)

Hàng đợi chung trên tag của repo GitHub này. Máy muốn chạy (tổ hợp, file) phải **tạo được** tag `lq/<tổ hợp>/<file>/a0`;
GitHub API từ chối tạo tag đã có, nên chỉ đúng một máy nhận. Xong thì tạo `ld/<tổ hợp>/<file>/<n>-<n_max>-...`.
Đơn vị đã có `ld` (ở bất kỳ vòng nào) không bao giờ được nhận lại. Máy chết (claim quá time_limit + 1 h chưa có kết quả)
thì đơn vị được nhận lại bằng tag `a1` (cũng nguyên tử); nếu máy cũ vẫn sống và chạy xong, nó bỏ kết quả.
Vòng sau tự mở khi mọi đơn vị vòng trước có kết quả: mọi máy tự tính cùng một bảng xếp hạng từ tag.
Mỗi slot chạy NESTING_CPUS = 4 để kết quả không phụ thuộc máy; máy dưới 4 nhân không nhận việc.

Xem tiến độ: `uv run python scripts/label_queue.py status`. Gộp kết quả + bố cục: `scripts/label_collect.py`.

## Cách bật từng nơi (tên máy phải khác nhau)

Cần token `LABEL_TOKEN`: fine-grained token của tài khoản sở hữu repo, chỉ repo `back-to-name`, quyền Contents: read/write.

| Nơi | Cách |
|---|---|
| GitHub chính (20) | `gh workflow run bench.yml -R tuongvii2327/back-to-name --ref exp/labels-1000 -f group=gh_main -f machines=20` (tự nối vòng 5,4 h) |
| GitHub tk 2, 3 (5 mỗi tk) | fork, bật Actions, thêm secret `LABEL_TOKEN`, chạy như trên với `-R <tk>/back-to-name -f group=gh_b -f machines=5` (tk 3: `gh_c`) |
| Local 8 nhân | `$env:LABEL_TOKEN="<token>"; uv run python scripts/label_queue.py work --machine local_00 --data <ITHackathon>\train --slots 2` (không có sparrow CLI nên tự bỏ chain/split) |
| Colab | Secrets: `LABEL_TOKEN`; ô lệnh bên dưới, tên `colab_a_1`, `colab_a_2`, `colab_b_1`… (+ `_s2`, `_s3` mỗi phiên mới) |
| Kaggle | Add-ons → Secrets: `LABEL_TOKEN`; Internet on; tên `kaggle_a_1`…`kaggle_b_5` (+ `_s2`… mỗi phiên mới) |

Colab:

```
import os; from google.colab import userdata; os.environ["LABEL_TOKEN"] = userdata.get("LABEL_TOKEN")
from google.colab import drive; drive.mount("/content/drive")
!curl -sSLO https://raw.githubusercontent.com/tuongvii2327/back-to-name/exp/labels-1000/scripts/label_remote.sh
!bash label_remote.sh colab_a_1 /content/drive/MyDrive/labels 11.5
```

Kaggle:

```
import os; from kaggle_secrets import UserSecretsClient
os.environ["LABEL_TOKEN"] = UserSecretsClient().get_secret("LABEL_TOKEN")
!curl -sSLO https://raw.githubusercontent.com/tuongvii2327/back-to-name/exp/labels-1000/scripts/label_remote.sh
!bash label_remote.sh kaggle_a_1 /kaggle/working/labels 11.5
```

Kaggle: chạy bằng Save Version (nền 12 h), output giữ bố cục. Phiên mới không cần resume: hàng đợi biết việc đã xong.

## Vòng eval100 loại dần

`stages.json`: eval20 (26 tổ hợp) → eval40 (12 tổ hợp chốt tay) → eval60 (7 cao nhất) → eval80 (5) → eval100 (4). Tập lồng nhau do `scripts/nest_subsets.py` chia từ eval20 lên eval100 theo KS. Khi một mốc hết lượt trống, máy chạy code mới nhận trước lượt mốc sau của các tổ hợp đứng đầu tạm thời (`aheadUnits`). Chi tiết và kết quả: `docs/labels-configs.md`.

## Chạy phụ (`extra` trong `stages.json`)

Các tổ hợp trong `extra` (nếu có) chạy song song với vòng hiện tại, máy ưu tiên nhận trước. Hiện không dùng: c41–c44 (4 tổ hợp NFP tốt nhất ở lần chạy ngắn, 100 s, n/n_max 0,737–0,744: NhmprQbST, NhmprQYST, NhmPrGAST, NhmPrGYST) được đưa vào vòng eval20 như các tổ hợp khác (26 tổ hợp). `scripts/label_drain.py` ngắt máy local sau lượt đang chạy hoặc báo khi máy ở nơi khác xong lượt.

## Trạng thái

- 2026-12-09 11:38 UTC: vòng eval20 với 22 tổ hợp chọn tay (c01 c04 c06 c07 c11 c14 c16 c17 c18 c19 c20 c23 c24 c25 c27 c29 c31 c32 c33 c35 c36 c37), 440 đơn vị, 60′/file. Sau vòng này người dùng chọn 5–7 tổ hợp cho vòng sau.
- Đang chạy: GitHub chính (run 48293458689), local_00 (2 slot).

## Run

| Run id | Ghi chú |
|---|---|
| 48280309410, 48283762681, 48287138734 | plan tĩnh cũ, đã huỷ |
| 48289306114 | hàng đợi 40 tổ hợp, huỷ khi đổi sang 22 (claim đã gỡ) |
| 48293458689 | gh_main vòng 1, eval20 × 22 |

## Sơ đồ xếp đi cùng kết quả

Từ commit này, mỗi kết quả hợp lệ ghi luôn sơ đồ (poses, nén gzip + base64, khoảng 4–9 KB) vào nội dung tag `ld/...` (trường `poses_gz`).
Gom lại mọi sơ đồ, không cần máy đã chạy: `uv run python scripts/label_poses.py --out data/labels/poses [--configs c24]`.
Kết quả chạy trước thay đổi này chỉ có n; sơ đồ của chúng nằm ở `<out>/<máy>/solutions/` trên từng máy.
Máy đang chạy dùng code lúc khởi động, nên phải khởi động lại để có tính năng này.

## Stage 7 và stage 8 (13/12)

- Stage 7 (g24 / g24t × `configs/all4000.txt`): g24 train 18262 bộ (0,8114), sinh 97986 (0,7190), 0 lỗi; g24t 18178 / 98057, 1 lỗi → không bật tile-start.
- Stage 8 = dò thông số g24 trên `configs/tune600.txt` (val200 + 50 file đầu mỗi họ sinh). Mỗi cấu hình h01–h08 đổi đúng một tuỳ chọn của g24: tries 2 / tries 5 / b_frac 0,02 / start_ratio 0,9 / sp_expl_frac 0,6 / sp_expl_frac 0,9 / không prebuffer / góc 45° cho mảnh nhỏ. g24 lấy lại kết quả stage 7 trên cùng file.
- Stage 9 = p01 (`par_strip` s001) trên `tune600`: chạy song song backup greedy_b (1 luồng, engine NFP/BLF) và strip g24 trên các luồng còn lại; luật chia luồng: < 4 luồng chạy strip thường; 4–7: backup + cấu hình 1; 8–11: + cấu hình 2; ≥ 12: + cấu hình 3 (8 → 1+4+3, 12 → 1+4+4+3). Slot hàng đợi có 4 luồng nên stage 9 đo chế độ 1 + 3 so với g24 dùng cả 4 luồng.
- Stage 9 thêm m01 = g24 + `start_model`: model n (`ml/start_n.py`, file `ml/models/start_n.joblib`, HistGradientBoosting trên 13 đặc trưng bộ) đoán n đầu tiên thay cho 0,8 × n_max. Nhãn = kết quả g24 stage 7 trên 3369 file (bỏ 600 file tune600). Kiểm chéo 5 phần: sai số 2,61 bộ so với 4,63 bộ của 0,8 × n_max; đúng 65%, đoán quá 18,5%.

## Stage 8–9 kết quả và stage 10 (13/12)
- So với g24 trên tune600 (tổng chênh số bộ): h06 (sp_expl_frac 0,9) +39, h03 (b_frac 0,02) +25, h05 +19; h08 −13, h04 −27, h07 −111, h01 −338. h02, m01, p01 sụp ở gen_pants_00024 (n_max 2461: lần xếp sparrow đầu bị bỏ vì quá giờ, chỉ còn lời giải greedy khởi đầu). Bỏ file đó: m01 +39, p01 +290.
- p01 (s001) lố giờ ở 44 lượt (tối đa 166 s): cha đợi con tới hết hạn rồi mới kiểm tra lại, và `with` chờ tiến trình con dừng.
- Sửa: strip s009: file có n_max × số mảnh > 6000 cho greedy khởi đầu ≥ 25% thời gian (pants_00024: 44 → 373 bộ). par_strip s002: thu kết quả trước hạn trừ giờ checker (tối đa 15% thời gian), giết tiến trình con khi xong, dùng tuỳ chọn g25 (concave_00090: 109 s; pants_00024: 94 s, 652 bộ).
- Stage 10 trên tune600: g25, g25m (g25 + model n), p02.

## Stage 10 kết quả và stage 11 (13/12)
- So g24 trên tune600: g25 +200 (64/10), g25m −84 (bỏ gen_pants_00024: +200), p02 −737 (bỏ pants_00024: +308). 0 lỗi checker, tối đa 108 s.
- Chốt **g25** làm cấu hình chính. Bỏ model n (không thêm gì so với g25).
- par_strip s003: file có n_max × mảnh > 6000 chạy strip g25 thường trên mọi luồng (không tách backup). Stage 11 = p03 trên tune600.
- Stage 12 (họ yếu): `configs/weak150.txt` = 150 file circles/concave/huge của tune600 (đã có g25 từ stage 10 làm mốc). Biến thể g25: w01 góc 45°, w02 ghép cặp (`pairs`), w03 góc 30°, w04 tile làm điểm xuất phát, w05 góc 45° + tries 2, w06 bỏ prebuffer. Mục tiêu: luật theo đặc trưng (có hình tròn / độ lõm cao / mảnh to) chọn tuỳ chọn cho từng họ.

## Stage 11–12 kết quả và stage 13 (14/12)
- p03 so g25 (tune600): +98 bộ nhưng hơn 21 / kém 45 file (tiny +116 nhờ vài file lớn, train −20) → chưa đủ tin để thay g25.
- Stage 12 (weak150, so g25): w01 −1, w02 −14, w03 +2, w04 0, w05 −21, w06 −2 → không tuỳ chọn nào giúp họ yếu. Tỷ lệ g25: circles 0,771, concave 0,521, huge 0,690.
- Stage 13: L01 = g25 chạy 550 s trên weak150, đo xem thêm 5 lần thời gian được thêm bao nhiêu bộ (khoảng trống còn lại).
