# Các tổ hợp nhãn: 40 tổ hợp sparrow ban đầu + 4 tổ hợp NFP

Cập nhật: 2026-12-09 21:52 UTC. Nguồn: `configs/labels/configs.json`, tag `ld/*` trên repo (kết quả eval20).

- **hard9**: 9 file khó (`configs/hard9.txt`), điểm = tổng n / tổng n_max, chạy với `time_limit` của tổ hợp (cột *Giới hạn hard9*). c01–c40 được chọn vì đạt ≥ 0,8 trên hard9.
- **eval20**: 20 file đại diện (`configs/eval20.txt`, KS lớn nhất 0,098 so với 1000 file), **mọi tổ hợp chạy 3600 s/file, 4 lõi**. Tổng n_max = 446. Chỉ 26 tổ hợp được đưa vào eval20 (22 do nhóm chọn + c41–c44).
- c41–c44 là 4 tổ hợp engine NFP của mình tốt nhất ở bảng tổ hợp ngắn (100 s, 0,737–0,744); chưa chạy hard9.

## Chiến lược

| Chiến lược | Cách làm | Tổ hợp |
|---|---|---|
| `strip` | sparrow (spyrrow) xếp mọi mảnh của n bộ thành một dải ngắn nhất, tăng n tới khi không vừa | c01, c02, c03, c05, c08, c09, c10, c11, c12, c13, c14, c15, c16, c17, c18, c19, c24, c25, c26, c27, c28, c31, c32, c33, c34, c35, c36, c39 |
| `chain` | nhiều vòng sparrow CLI nối tiếp: vòng sau bắt đầu từ lời giải vòng trước, có "kick" xáo trộn | c20, c21, c22, c23, c38 |
| `split` | chia tấm vải thành nhiều phần, mỗi phần chạy chain riêng | c37, c40 |
| `tile` | sparrow xếp một cụm k bộ, rồi lặp cụm đó trên tấm vải; thử nhiều k | c04, c07 |
| `rows` | sparrow xếp mảnh lớn làm xương sống, engine NFP của mình nhét mảnh nhỏ vào khe | c06, c29, c30 |
| `best_of` | chạy song song 2 chiến lược engine NFP của mình (+ GA/SA), giữ kết quả nhiều bộ hơn | c41, c42, c43, c44 |

## Bảng tổ hợp

| Mã | Tag | Chiến lược | Tham số | Giới hạn hard9 (s) | hard9 n/n_max | eval20 | eval20 n/n_max | TB giây/file |
|---|---|---|---|---|---|---|---|---|
| c01 | top1_s90_3600 | strip | angle_step=90, tries=3 | 3600 | 0.8439 | 20/20 | 374/446 = 0.8386 | 3600 |
| c02 | seed200_3600 | strip | angle_step=90, tries=3, seed=200 | 3600 | 0.8439 | không chạy | — | — |
| c03 | t10_7200 | strip | angle_step=90, tries=2 | 7200 | 0.8439 | không chạy | — | — |
| c04 | tileB | tile | ks=4;6;8 | 3600 | 0.8439 | 20/20 | 372/446 = 0.8341 | 3571 |
| c05 | top3_s90_1200 | strip | angle_step=90, tries=3 | 1200 | 0.8390 | không chạy | — | — |
| c06 | rowsB | rows | big_frac=0.25, big_step=90 | 1200 | 0.8390 | 20/20 | 367/446 = 0.8229 | 2664 |
| c07 | tileA | tile | ks=2;3;4 | 3600 | 0.8390 | 20/20 | 372/446 = 0.8341 | 3255 |
| c08 | ens11 | strip | angle_step=90, tries=3, seed=11 | 1200 | 0.8390 | không chạy | — | — |
| c09 | ens12 | strip | angle_step=90, tries=3, seed=12 | 1200 | 0.8390 | không chạy | — | — |
| c10 | ens13 | strip | angle_step=90, tries=3, seed=13 | 1200 | 0.8390 | không chạy | — | — |
| c11 | ens14 | strip | angle_step=90, tries=3, seed=14 | 1200 | 0.8390 | 20/20 | 376/446 = 0.8430 | 3600 |
| c12 | ens15 | strip | angle_step=90, tries=3, seed=15 | 1200 | 0.8390 | không chạy | — | — |
| c13 | ens16 | strip | angle_step=90, tries=3, seed=16 | 1200 | 0.8390 | không chạy | — | — |
| c14 | t7_expl95 | strip | angle_step=90, tries=3, sp_expl_frac=0.95 | 1200 | 0.8390 | 20/20 | 375/446 = 0.8408 | 3599 |
| c15 | t6_simpl5 | strip | angle_step=90, tries=3, sp_poly_simpl_tolerance=0.005 | 1200 | 0.8390 | không chạy | — | — |
| c16 | t5_simpl0 | strip | angle_step=90, tries=3, sp_poly_simpl_tolerance=0 | 1200 | 0.8390 | 20/20 | 372/446 = 0.8341 | 3601 |
| c17 | t4_concav | strip | angle_step=90, tries=3, sp_nc_area=0.01, sp_nc_dist=0.01 | 1200 | 0.8390 | 20/20 | 376/446 = 0.8430 | 3600 |
| c18 | t3_samples | strip | angle_step=90, tries=3, sp_n_container_samples=200, sp_n_focussed_samples=100 | 1200 | 0.8390 | 20/20 | 376/446 = 0.8430 | 3600 |
| c19 | t1_iter500 | strip | angle_step=90, tries=3, sp_iter_no_imprv_limit=500 | 1200 | 0.8390 | 20/20 | 372/446 = 0.8341 | 3607 |
| c20 | chain_kick10 | chain | first_frac=0.2, kick_frac=0.1, step_s=180 | 3600 | 0.8390 | 20/20 | 368/446 = 0.8251 | 3596 |
| c21 | chain_kick20 | chain | first_frac=0.2, kick_frac=0.2, step_s=180 | 3600 | 0.8390 | không chạy | — | — |
| c22 | chain3600 | chain | first_frac=0.15, step_s=300 | 3600 | 0.8390 | không chạy | — | — |
| c23 | chain1200 | chain | first_frac=0.25, step_s=180 | 1200 | 0.8390 | 20/20 | 373/446 = 0.8363 | 3597 |
| c24 | prebuf1200 | strip | angle_step=90, tries=3, prebuffer=True | 1200 | 0.8390 | 20/20 | 377/446 = 0.8453 | 3599 |
| c25 | fill1200 | strip | angle_step=90, tries=3, fill_frac=0.25 | 1200 | 0.8390 | 20/20 | 374/446 = 0.8386 | 2726 |
| c26 | seed100_3600 | strip | angle_step=90, tries=3, seed=100 | 3600 | 0.8390 | không chạy | — | — |
| c27 | s45_3600 | strip | angle_step=45, tries=3 | 3600 | 0.8390 | 20/20 | 367/446 = 0.8229 | 3601 |
| c28 | s90_1200_t4 | strip | angle_step=90 | 1200 | 0.8390 | không chạy | — | — |
| c29 | rowsHug | rows | big_frac=0.25, big_step=90, scorer=hug | 1200 | 0.8341 | 20/20 | 372/446 = 0.8341 | 2692 |
| c30 | rowsA | rows | big_frac=0.4, big_step=180 | 1200 | 0.8341 | không chạy | — | — |
| c31 | t2_strike10 | strip | angle_step=90, tries=3, sp_strike_limit=10 | 1200 | 0.8341 | 20/20 | 375/446 = 0.8408 | 3600 |
| c32 | pairs1200 | strip | angle_step=90, tries=3, pairs=True | 1200 | 0.8341 | 20/20 | 366/446 = 0.8206 | 3599 |
| c33 | tr1200 | strip | transpose=True | 1200 | 0.8341 | 20/20 | 375/446 = 0.8408 | 3602 |
| c34 | s180_1200 | strip | angle_step=180 | 1200 | 0.8341 | không chạy | — | — |
| c35 | t12_small15 | strip | angle_step=90, tries=3, sp_small_frac=0.3, sp_small_step=15 | 1200 | 0.8293 | 20/20 | 372/446 = 0.8341 | 3601 |
| c36 | free1200 | strip | (mặc định) | 1200 | 0.8244 | 20/20 | 368/446 = 0.8251 | 3601 |
| c37 | split2 | split | inner=chain, parts=2, i_first_frac=0.25, i_kick_frac=0.1, i_step_s=180 | 3600 | 0.8098 | 20/20 | 362/446 = 0.8117 | 3597 |
| c38 | chain300 | chain | first_frac=0.3, step_s=60 | 300 | 0.8098 | không chạy | — | — |
| c39 | t8_a60 | strip | angle_step=60, tries=3 | 1200 | 0.8049 | không chạy | — | — |
| c40 | split3 | split | inner=chain, parts=3, i_first_frac=0.25, i_kick_frac=0.1, i_step_s=180 | 3600 | 0.8049 | không chạy | — | — |
| c41 | NhmprQbST_3600 | best_of | greedy_b (engine=nfp, optimizer=ga_sa, scorer=bottom_left) + portfolio | — | — | 16/20 (đang chạy) | 289/369 = 0.7832 | 2525 |
| c42 | NhmprQYST_3600 | best_of | hybrid (engine=nfp, optimizer=ga_sa, rot180=True, scorer=bottom_left, stagger=True) + portfolio | — | — | 14/20 (đang chạy) | 243/313 = 0.7764 | 2524 |
| c43 | NhmPrGAST_3600 | best_of | tiling_a (engine=nfp, optimizer=ga, pairs=True, rot180=True, stagger=True) + portfolio | — | — | 10/20 (đang chạy) | 159/204 = 0.7794 | 3063 |
| c44 | NhmPrGYST_3600 | best_of | hybrid (engine=nfp, optimizer=ga, pairs=True, rot180=True, scorer=bottom_left, stagger=True) + portfolio | — | — | 15/20 (đang chạy) | 266/343 = 0.7755 | 2524 |

## Xếp hạng eval20 (tổ hợp đã đủ 20 file)

| # | Mã | Chiến lược | n/n_max | TB giây/file |
|---|---|---|---|---|
| 1 | c24 | strip | 377/446 = 0.8453 | 3599 |
| 2 | c11 | strip | 376/446 = 0.8430 | 3600 |
| 3 | c17 | strip | 376/446 = 0.8430 | 3600 |
| 4 | c18 | strip | 376/446 = 0.8430 | 3600 |
| 5 | c14 | strip | 375/446 = 0.8408 | 3599 |
| 6 | c31 | strip | 375/446 = 0.8408 | 3600 |
| 7 | c33 | strip | 375/446 = 0.8408 | 3602 |
| 8 | c25 | strip | 374/446 = 0.8386 | 2726 |
| 9 | c01 | strip | 374/446 = 0.8386 | 3600 |
| 10 | c23 | chain | 373/446 = 0.8363 | 3597 |
| 11 | c29 | rows | 372/446 = 0.8341 | 2692 |
| 12 | c07 | tile | 372/446 = 0.8341 | 3255 |
| 13 | c04 | tile | 372/446 = 0.8341 | 3571 |
| 14 | c16 | strip | 372/446 = 0.8341 | 3601 |
| 15 | c35 | strip | 372/446 = 0.8341 | 3601 |
| 16 | c19 | strip | 372/446 = 0.8341 | 3607 |
| 17 | c20 | chain | 368/446 = 0.8251 | 3596 |
| 18 | c36 | strip | 368/446 = 0.8251 | 3601 |
| 19 | c06 | rows | 367/446 = 0.8229 | 2664 |
| 20 | c27 | strip | 367/446 = 0.8229 | 3601 |
| 21 | c32 | strip | 366/446 = 0.8206 | 3599 |
| 22 | c37 | split | 362/446 = 0.8117 | 3597 |

## Ý nghĩa tham số

| Tham số | Ý nghĩa |
|---|---|
| `angle_step` | bước góc xoay (độ) |
| `tries` | số lần thử sparrow mỗi n |
| `seed` | hạt giống ngẫu nhiên |
| `prebuffer` | nới biên mảnh nửa khe rồi cho sparrow xếp sát |
| `fill_frac` | phần thời gian dành lấp bộ lẻ |
| `pairs` | ghép cặp mảnh trước |
| `transpose` | xoay bài toán 90° (dải theo chiều kia) |
| `sp_expl_frac` | tỉ lệ thời gian pha khám phá |
| `sp_poly_simpl_tolerance` | dung sai đơn giản hóa đa giác |
| `sp_nc_area` | ngưỡng diện tích va chạm |
| `sp_nc_dist` | ngưỡng khoảng cách va chạm |
| `sp_n_container_samples` | số mẫu vị trí trên tấm |
| `sp_n_focussed_samples` | số mẫu tập trung |
| `sp_iter_no_imprv_limit` | số vòng không cải thiện thì dừng |
| `sp_strike_limit` | số lần thất bại liên tiếp cho phép |
| `sp_small_frac` | tỉ lệ mảnh nhỏ |
| `sp_small_step` | bước góc cho mảnh nhỏ |
| `first_frac` | phần thời gian vòng đầu |
| `kick_frac` | mức xáo trộn giữa các vòng |
| `step_s` | thời lượng mỗi vòng (giây) |
| `ks` | các số bộ trong một cụm |
| `big_frac` | tỉ lệ mảnh coi là lớn |
| `big_step` | bước góc mảnh lớn |
| `scorer` | hàm chấm vị trí (hug = ôm sát) |
| `inner` | chiến lược trong mỗi phần |
| `parts` | số phần |
| `optimizer` (NFP) | ga, sa hoặc ga_sa (GA rồi SA) tìm thứ tự/góc mảnh |
| `engine` (NFP) | nfp hoặc blf |

## Nhận xét

- Ở eval20, từ hạng 1 (c24, 0,8453) đến hạng 16 chỉ chênh 5 bộ trên 446: các tổ hợp sparrow gần như ngang nhau.
- c25 (fill_frac 0,25) và c29 (rows + hug) cùng nhóm điểm giữa nhưng nhanh hơn khoảng 15 phút/file.
- Trên cùng các file đã xong, 4 tổ hợp NFP (c41–c44) đạt khoảng 0,78, thấp hơn c24 khoảng 6–7 điểm phần trăm dù cũng chạy 60 phút.

## Vòng eval100 loại dần

c41–c44 bị bỏ khỏi eval20 trước khi chạy xong (25 lượt mất vì máy chết do hết lượt gọi API); số liệu trong bảng trên là trên các file đã xong.

12 tổ hợp vào vòng. Các tập lồng nhau: eval20 ⊂ eval40 ⊂ eval60 ⊂ eval80 ⊂ eval100 (`tools/subsets/nest_subsets.py`, KS lớn nhất 0,076 / 0,059 / 0,045 / 0,041), nên mỗi mốc chỉ chạy 20 file mới.

| Mốc | Tổ hợp chạy | Cách chọn | Lượt mới |
|---|---|---|---|
| eval40 | 12 | Nhóm chốt tay | 240 |
| eval60 | 6 | 6 cao nhất ở eval40 | 120 |
| eval80 | 4 | 4 cao nhất ở eval60 | 80 |
| eval100 | — | Không chạy (eval80 có KS 0,045, gần eval100) | 0 |

Xếp hạng: tổng n / tổng n_max trên mọi file của mốc, bằng điểm thì thời gian trung bình ngắn hơn, rồi thứ tự trong `configs.json`. Tổng 440 lượt, khoảng 8 giờ với 57 luồng (40 GitHub Actions, 4 Codespace, 10 Kaggle, 3 local). Khi một mốc hết lượt trống, máy rảnh nhận trước lượt của mốc sau cho các tổ hợp đang đứng đầu tạm thời; lượt đó vẫn được tính nếu tổ hợp trụ lại, còn nếu bị loại thì kết quả giữ làm nhãn.

| Mã | Nhóm | eval20 | Thắng/thua/hòa với c24 (eval20) | Dự đoán | eval40 | eval60 | eval80 | eval100 |
|---|---|---|---|---|---|---|---|---|
| c24 | C prebuffer | 377/446 = 0,8453 | — | Tới eval100 | | | | |
| c18 | B lấy mẫu 200/100 | 376 = 0,8430 | 0/1/19 | Tới eval100 | | | | |
| c17 | B ngưỡng va chạm | 376 = 0,8430 | 0/1/19 | Tới eval100 | | | | |
| c11 | A seed 14 | 376 = 0,8430 | 1/2/17 | Tới eval100 | | | | |
| c33 | C transpose | 375 = 0,8408 | 2/4/14 | Dừng ở eval80 | | | | |
| c31 | B strike_limit 10 | 375 = 0,8408 | 0/2/18 | Dừng ở eval60 | | | | |
| c14 | B tỉ lệ khám phá 0,95 | 375 = 0,8408 | 0/2/18 | Dừng ở eval60 | | | | |
| c25 | C fill_frac 0,25 | 374 = 0,8386 | 0/3/17 | Dừng ở eval40 (nhanh, có thể trụ) | | | | |
| c23 | E chain | 373 = 0,8363 | 0/4/16 | Dừng ở eval40 | | | | |
| c04 | G tile 4;6;8 | 372 = 0,8341 | 0/5/15 | Dừng ở eval40 | | | | |
| c07 | G tile 2;3;4 | 372 = 0,8341 | 0/5/15 | Dừng ở eval40 | | | | |
| c29 | H rows + hug | 372 = 0,8341 | 1/6/13 | Dừng ở eval40 | | | | |

Dự đoán chỉ dựa trên eval20, chênh lệch giữa các tổ hợp đầu bảng (1–5 bộ / 446) nằm trong mức dao động ngẫu nhiên nên thứ tự có thể đổi.
