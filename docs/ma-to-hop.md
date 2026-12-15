# Mã tổ hợp (bảng tổ hợp brute force)

> **Lưu trữ (15/12/2026):** code của bảng tổ hợp (`nesting_core/combo.py`, `bench.py`, nhóm `[switches]`, `infra/list_combos.py`, `solve --code`) đã xóa. File này giữ lại để đọc kết quả cũ (`results_all/csv_*`). Các lệnh bên dưới không còn chạy được.

Mỗi tổ hợp trong bảng tổ hợp (engine × tối ưu × chiến lược, không AI, không lấp khe cuối) có một mã
**9 chữ cái tiếng Anh, phân biệt hoa / thường**. Mã đổi được qua lại với nhóm `[switches]` của
`constants.toml` (`nesting_core/combo.py`). File này sinh bằng `uv run python infra/list_combos.py`.

## Quy tắc mã

| Vị trí | Ý | Chữ cái |
|---|---|---|
| 1 | Engine gốc | `N` = NFP, `B` = BLF |
| 2 | 💡 Hàm chấm ôm sát | `H` bật, `h` tắt |
| 3 | 💡 Lọc nhanh bitmap | `M` bật, `m` tắt |
| 4 | 💡 Tiền ghép cặp | `P` bật, `p` tắt |
| 5 | 💡 Đa phân giải | `R` bật, `r` tắt |
| 6 | Tối ưu | `X` = Không, `G` = GA, `S` = SA, `Q` = GA→SA |
| 7–8 | Chiến lược (1 hoặc 2 mục, theo thứ tự b a x l y s; 1 mục thì chữ thứ 2 là `o`) | `b` = B, `a` = A, `x` = Xoay 180°, `l` = Lệch hàng, `y` = Lai A+B, `s` = Song song |
| 9 | Thời gian | `T` chuẩn (`run.time_limit_s`), `L` chạy lâu (`run.long_time_limit_s`) |

Chữ hoa `A` / `Y` / `S` ở vị trí 7–8 (thứ tự b A Y S) = A / lai / song song **luôn bật xoay 180° và lệch hàng**;
không trộn với a x l y s. Dùng cho bảng chính 154 mã (cuối file).

Ví dụ: `NHmPrSbxT` = NFP, ôm sát bật, bitmap tắt, ghép cặp bật, đa phân giải tắt, SA, B + xoay 180°, thời gian chuẩn.

Chạy: `uv run python -m nesting_core.solve in.json -o out.json --code NHmPrSbxT`,
`uv run python -m nesting_core.bench data/raw --code NHmPrSbxT --workers 4`.

## Cách dựng lời giải từ mã

- Xoay 180° và lệch hàng là tuỳ chọn của các chiến lược lát gạch (A, lai, song song). Bật riêng (không có
  A / lai / song song) thì ngầm là **A** với ý đó. Vì vậy `xo` ≡ `ax`, `lo` ≡ `al`.
- Hai chiến lược chạy được (B, A, lai, song song) cùng bật → `best_of`: chạy cả hai cùng lúc, lấy n lớn hơn.
- Ôm sát: B / lai dùng scorer `hug`, A dựng cluster với ôm sát. Tiền ghép cặp: B ghép khi đặt, A / lai dựng
  cluster từ cặp. B có tối ưu (GA / SA) tìm thứ tự + góc **không** dùng ghép cặp, nên với B đơn có tối ưu thì
  ghép cặp bật ≡ tắt.
- Bitmap, đa phân giải, engine gốc áp cho mọi `Layout` của tổ hợp.

## Thống kê: 2688 mã, 2384 lần chạy khác nhau, 304 mã trùng

Mã trùng cho kết quả giống hệt mã ở cột *Trùng với*; không cần chạy lại (`--jobs` tự bỏ).

## Toàn bộ mã

| STT | Mã | Engine | Ôm sát | Bitmap | Ghép cặp | Đa phân giải | Tối ưu | Chiến lược | Trùng với |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `NHMPRXboT` | NFP | ✓ | ✓ | ✓ | ✓ | Không | B |  |
| 2 | `NHMPRXaoT` | NFP | ✓ | ✓ | ✓ | ✓ | Không | A |  |
| 3 | `NHMPRXxoT` | NFP | ✓ | ✓ | ✓ | ✓ | Không | Xoay 180° |  |
| 4 | `NHMPRXloT` | NFP | ✓ | ✓ | ✓ | ✓ | Không | Lệch hàng |  |
| 5 | `NHMPRXyoT` | NFP | ✓ | ✓ | ✓ | ✓ | Không | Lai A+B |  |
| 6 | `NHMPRXsoT` | NFP | ✓ | ✓ | ✓ | ✓ | Không | Song song |  |
| 7 | `NHMPRXbaT` | NFP | ✓ | ✓ | ✓ | ✓ | Không | B + A |  |
| 8 | `NHMPRXbxT` | NFP | ✓ | ✓ | ✓ | ✓ | Không | B + Xoay 180° |  |
| 9 | `NHMPRXblT` | NFP | ✓ | ✓ | ✓ | ✓ | Không | B + Lệch hàng |  |
| 10 | `NHMPRXbyT` | NFP | ✓ | ✓ | ✓ | ✓ | Không | B + Lai A+B |  |
| 11 | `NHMPRXbsT` | NFP | ✓ | ✓ | ✓ | ✓ | Không | B + Song song |  |
| 12 | `NHMPRXaxT` | NFP | ✓ | ✓ | ✓ | ✓ | Không | A + Xoay 180° | `NHMPRXxoT` |
| 13 | `NHMPRXalT` | NFP | ✓ | ✓ | ✓ | ✓ | Không | A + Lệch hàng | `NHMPRXloT` |
| 14 | `NHMPRXayT` | NFP | ✓ | ✓ | ✓ | ✓ | Không | A + Lai A+B |  |
| 15 | `NHMPRXasT` | NFP | ✓ | ✓ | ✓ | ✓ | Không | A + Song song |  |
| 16 | `NHMPRXxlT` | NFP | ✓ | ✓ | ✓ | ✓ | Không | Xoay 180° + Lệch hàng |  |
| 17 | `NHMPRXxyT` | NFP | ✓ | ✓ | ✓ | ✓ | Không | Xoay 180° + Lai A+B |  |
| 18 | `NHMPRXxsT` | NFP | ✓ | ✓ | ✓ | ✓ | Không | Xoay 180° + Song song |  |
| 19 | `NHMPRXlyT` | NFP | ✓ | ✓ | ✓ | ✓ | Không | Lệch hàng + Lai A+B |  |
| 20 | `NHMPRXlsT` | NFP | ✓ | ✓ | ✓ | ✓ | Không | Lệch hàng + Song song |  |
| 21 | `NHMPRXysT` | NFP | ✓ | ✓ | ✓ | ✓ | Không | Lai A+B + Song song |  |
| 22 | `NHMPRGboT` | NFP | ✓ | ✓ | ✓ | ✓ | GA | B |  |
| 23 | `NHMPRGaoT` | NFP | ✓ | ✓ | ✓ | ✓ | GA | A |  |
| 24 | `NHMPRGxoT` | NFP | ✓ | ✓ | ✓ | ✓ | GA | Xoay 180° |  |
| 25 | `NHMPRGloT` | NFP | ✓ | ✓ | ✓ | ✓ | GA | Lệch hàng |  |
| 26 | `NHMPRGyoT` | NFP | ✓ | ✓ | ✓ | ✓ | GA | Lai A+B |  |
| 27 | `NHMPRGsoT` | NFP | ✓ | ✓ | ✓ | ✓ | GA | Song song |  |
| 28 | `NHMPRGbaT` | NFP | ✓ | ✓ | ✓ | ✓ | GA | B + A |  |
| 29 | `NHMPRGbxT` | NFP | ✓ | ✓ | ✓ | ✓ | GA | B + Xoay 180° |  |
| 30 | `NHMPRGblT` | NFP | ✓ | ✓ | ✓ | ✓ | GA | B + Lệch hàng |  |
| 31 | `NHMPRGbyT` | NFP | ✓ | ✓ | ✓ | ✓ | GA | B + Lai A+B |  |
| 32 | `NHMPRGbsT` | NFP | ✓ | ✓ | ✓ | ✓ | GA | B + Song song |  |
| 33 | `NHMPRGaxT` | NFP | ✓ | ✓ | ✓ | ✓ | GA | A + Xoay 180° | `NHMPRGxoT` |
| 34 | `NHMPRGalT` | NFP | ✓ | ✓ | ✓ | ✓ | GA | A + Lệch hàng | `NHMPRGloT` |
| 35 | `NHMPRGayT` | NFP | ✓ | ✓ | ✓ | ✓ | GA | A + Lai A+B |  |
| 36 | `NHMPRGasT` | NFP | ✓ | ✓ | ✓ | ✓ | GA | A + Song song |  |
| 37 | `NHMPRGxlT` | NFP | ✓ | ✓ | ✓ | ✓ | GA | Xoay 180° + Lệch hàng |  |
| 38 | `NHMPRGxyT` | NFP | ✓ | ✓ | ✓ | ✓ | GA | Xoay 180° + Lai A+B |  |
| 39 | `NHMPRGxsT` | NFP | ✓ | ✓ | ✓ | ✓ | GA | Xoay 180° + Song song |  |
| 40 | `NHMPRGlyT` | NFP | ✓ | ✓ | ✓ | ✓ | GA | Lệch hàng + Lai A+B |  |
| 41 | `NHMPRGlsT` | NFP | ✓ | ✓ | ✓ | ✓ | GA | Lệch hàng + Song song |  |
| 42 | `NHMPRGysT` | NFP | ✓ | ✓ | ✓ | ✓ | GA | Lai A+B + Song song |  |
| 43 | `NHMPRSboT` | NFP | ✓ | ✓ | ✓ | ✓ | SA | B |  |
| 44 | `NHMPRSaoT` | NFP | ✓ | ✓ | ✓ | ✓ | SA | A |  |
| 45 | `NHMPRSxoT` | NFP | ✓ | ✓ | ✓ | ✓ | SA | Xoay 180° |  |
| 46 | `NHMPRSloT` | NFP | ✓ | ✓ | ✓ | ✓ | SA | Lệch hàng |  |
| 47 | `NHMPRSyoT` | NFP | ✓ | ✓ | ✓ | ✓ | SA | Lai A+B |  |
| 48 | `NHMPRSsoT` | NFP | ✓ | ✓ | ✓ | ✓ | SA | Song song |  |
| 49 | `NHMPRSbaT` | NFP | ✓ | ✓ | ✓ | ✓ | SA | B + A |  |
| 50 | `NHMPRSbxT` | NFP | ✓ | ✓ | ✓ | ✓ | SA | B + Xoay 180° |  |
| 51 | `NHMPRSblT` | NFP | ✓ | ✓ | ✓ | ✓ | SA | B + Lệch hàng |  |
| 52 | `NHMPRSbyT` | NFP | ✓ | ✓ | ✓ | ✓ | SA | B + Lai A+B |  |
| 53 | `NHMPRSbsT` | NFP | ✓ | ✓ | ✓ | ✓ | SA | B + Song song |  |
| 54 | `NHMPRSaxT` | NFP | ✓ | ✓ | ✓ | ✓ | SA | A + Xoay 180° | `NHMPRSxoT` |
| 55 | `NHMPRSalT` | NFP | ✓ | ✓ | ✓ | ✓ | SA | A + Lệch hàng | `NHMPRSloT` |
| 56 | `NHMPRSayT` | NFP | ✓ | ✓ | ✓ | ✓ | SA | A + Lai A+B |  |
| 57 | `NHMPRSasT` | NFP | ✓ | ✓ | ✓ | ✓ | SA | A + Song song |  |
| 58 | `NHMPRSxlT` | NFP | ✓ | ✓ | ✓ | ✓ | SA | Xoay 180° + Lệch hàng |  |
| 59 | `NHMPRSxyT` | NFP | ✓ | ✓ | ✓ | ✓ | SA | Xoay 180° + Lai A+B |  |
| 60 | `NHMPRSxsT` | NFP | ✓ | ✓ | ✓ | ✓ | SA | Xoay 180° + Song song |  |
| 61 | `NHMPRSlyT` | NFP | ✓ | ✓ | ✓ | ✓ | SA | Lệch hàng + Lai A+B |  |
| 62 | `NHMPRSlsT` | NFP | ✓ | ✓ | ✓ | ✓ | SA | Lệch hàng + Song song |  |
| 63 | `NHMPRSysT` | NFP | ✓ | ✓ | ✓ | ✓ | SA | Lai A+B + Song song |  |
| 64 | `NHMPRQboT` | NFP | ✓ | ✓ | ✓ | ✓ | GA→SA | B |  |
| 65 | `NHMPRQaoT` | NFP | ✓ | ✓ | ✓ | ✓ | GA→SA | A |  |
| 66 | `NHMPRQxoT` | NFP | ✓ | ✓ | ✓ | ✓ | GA→SA | Xoay 180° |  |
| 67 | `NHMPRQloT` | NFP | ✓ | ✓ | ✓ | ✓ | GA→SA | Lệch hàng |  |
| 68 | `NHMPRQyoT` | NFP | ✓ | ✓ | ✓ | ✓ | GA→SA | Lai A+B |  |
| 69 | `NHMPRQsoT` | NFP | ✓ | ✓ | ✓ | ✓ | GA→SA | Song song |  |
| 70 | `NHMPRQbaT` | NFP | ✓ | ✓ | ✓ | ✓ | GA→SA | B + A |  |
| 71 | `NHMPRQbxT` | NFP | ✓ | ✓ | ✓ | ✓ | GA→SA | B + Xoay 180° |  |
| 72 | `NHMPRQblT` | NFP | ✓ | ✓ | ✓ | ✓ | GA→SA | B + Lệch hàng |  |
| 73 | `NHMPRQbyT` | NFP | ✓ | ✓ | ✓ | ✓ | GA→SA | B + Lai A+B |  |
| 74 | `NHMPRQbsT` | NFP | ✓ | ✓ | ✓ | ✓ | GA→SA | B + Song song |  |
| 75 | `NHMPRQaxT` | NFP | ✓ | ✓ | ✓ | ✓ | GA→SA | A + Xoay 180° | `NHMPRQxoT` |
| 76 | `NHMPRQalT` | NFP | ✓ | ✓ | ✓ | ✓ | GA→SA | A + Lệch hàng | `NHMPRQloT` |
| 77 | `NHMPRQayT` | NFP | ✓ | ✓ | ✓ | ✓ | GA→SA | A + Lai A+B |  |
| 78 | `NHMPRQasT` | NFP | ✓ | ✓ | ✓ | ✓ | GA→SA | A + Song song |  |
| 79 | `NHMPRQxlT` | NFP | ✓ | ✓ | ✓ | ✓ | GA→SA | Xoay 180° + Lệch hàng |  |
| 80 | `NHMPRQxyT` | NFP | ✓ | ✓ | ✓ | ✓ | GA→SA | Xoay 180° + Lai A+B |  |
| 81 | `NHMPRQxsT` | NFP | ✓ | ✓ | ✓ | ✓ | GA→SA | Xoay 180° + Song song |  |
| 82 | `NHMPRQlyT` | NFP | ✓ | ✓ | ✓ | ✓ | GA→SA | Lệch hàng + Lai A+B |  |
| 83 | `NHMPRQlsT` | NFP | ✓ | ✓ | ✓ | ✓ | GA→SA | Lệch hàng + Song song |  |
| 84 | `NHMPRQysT` | NFP | ✓ | ✓ | ✓ | ✓ | GA→SA | Lai A+B + Song song |  |
| 85 | `NHMPrXboT` | NFP | ✓ | ✓ | ✓ | – | Không | B |  |
| 86 | `NHMPrXaoT` | NFP | ✓ | ✓ | ✓ | – | Không | A |  |
| 87 | `NHMPrXxoT` | NFP | ✓ | ✓ | ✓ | – | Không | Xoay 180° |  |
| 88 | `NHMPrXloT` | NFP | ✓ | ✓ | ✓ | – | Không | Lệch hàng |  |
| 89 | `NHMPrXyoT` | NFP | ✓ | ✓ | ✓ | – | Không | Lai A+B |  |
| 90 | `NHMPrXsoT` | NFP | ✓ | ✓ | ✓ | – | Không | Song song |  |
| 91 | `NHMPrXbaT` | NFP | ✓ | ✓ | ✓ | – | Không | B + A |  |
| 92 | `NHMPrXbxT` | NFP | ✓ | ✓ | ✓ | – | Không | B + Xoay 180° |  |
| 93 | `NHMPrXblT` | NFP | ✓ | ✓ | ✓ | – | Không | B + Lệch hàng |  |
| 94 | `NHMPrXbyT` | NFP | ✓ | ✓ | ✓ | – | Không | B + Lai A+B |  |
| 95 | `NHMPrXbsT` | NFP | ✓ | ✓ | ✓ | – | Không | B + Song song |  |
| 96 | `NHMPrXaxT` | NFP | ✓ | ✓ | ✓ | – | Không | A + Xoay 180° | `NHMPrXxoT` |
| 97 | `NHMPrXalT` | NFP | ✓ | ✓ | ✓ | – | Không | A + Lệch hàng | `NHMPrXloT` |
| 98 | `NHMPrXayT` | NFP | ✓ | ✓ | ✓ | – | Không | A + Lai A+B |  |
| 99 | `NHMPrXasT` | NFP | ✓ | ✓ | ✓ | – | Không | A + Song song |  |
| 100 | `NHMPrXxlT` | NFP | ✓ | ✓ | ✓ | – | Không | Xoay 180° + Lệch hàng |  |
| 101 | `NHMPrXxyT` | NFP | ✓ | ✓ | ✓ | – | Không | Xoay 180° + Lai A+B |  |
| 102 | `NHMPrXxsT` | NFP | ✓ | ✓ | ✓ | – | Không | Xoay 180° + Song song |  |
| 103 | `NHMPrXlyT` | NFP | ✓ | ✓ | ✓ | – | Không | Lệch hàng + Lai A+B |  |
| 104 | `NHMPrXlsT` | NFP | ✓ | ✓ | ✓ | – | Không | Lệch hàng + Song song |  |
| 105 | `NHMPrXysT` | NFP | ✓ | ✓ | ✓ | – | Không | Lai A+B + Song song |  |
| 106 | `NHMPrGboT` | NFP | ✓ | ✓ | ✓ | – | GA | B |  |
| 107 | `NHMPrGaoT` | NFP | ✓ | ✓ | ✓ | – | GA | A |  |
| 108 | `NHMPrGxoT` | NFP | ✓ | ✓ | ✓ | – | GA | Xoay 180° |  |
| 109 | `NHMPrGloT` | NFP | ✓ | ✓ | ✓ | – | GA | Lệch hàng |  |
| 110 | `NHMPrGyoT` | NFP | ✓ | ✓ | ✓ | – | GA | Lai A+B |  |
| 111 | `NHMPrGsoT` | NFP | ✓ | ✓ | ✓ | – | GA | Song song |  |
| 112 | `NHMPrGbaT` | NFP | ✓ | ✓ | ✓ | – | GA | B + A |  |
| 113 | `NHMPrGbxT` | NFP | ✓ | ✓ | ✓ | – | GA | B + Xoay 180° |  |
| 114 | `NHMPrGblT` | NFP | ✓ | ✓ | ✓ | – | GA | B + Lệch hàng |  |
| 115 | `NHMPrGbyT` | NFP | ✓ | ✓ | ✓ | – | GA | B + Lai A+B |  |
| 116 | `NHMPrGbsT` | NFP | ✓ | ✓ | ✓ | – | GA | B + Song song |  |
| 117 | `NHMPrGaxT` | NFP | ✓ | ✓ | ✓ | – | GA | A + Xoay 180° | `NHMPrGxoT` |
| 118 | `NHMPrGalT` | NFP | ✓ | ✓ | ✓ | – | GA | A + Lệch hàng | `NHMPrGloT` |
| 119 | `NHMPrGayT` | NFP | ✓ | ✓ | ✓ | – | GA | A + Lai A+B |  |
| 120 | `NHMPrGasT` | NFP | ✓ | ✓ | ✓ | – | GA | A + Song song |  |
| 121 | `NHMPrGxlT` | NFP | ✓ | ✓ | ✓ | – | GA | Xoay 180° + Lệch hàng |  |
| 122 | `NHMPrGxyT` | NFP | ✓ | ✓ | ✓ | – | GA | Xoay 180° + Lai A+B |  |
| 123 | `NHMPrGxsT` | NFP | ✓ | ✓ | ✓ | – | GA | Xoay 180° + Song song |  |
| 124 | `NHMPrGlyT` | NFP | ✓ | ✓ | ✓ | – | GA | Lệch hàng + Lai A+B |  |
| 125 | `NHMPrGlsT` | NFP | ✓ | ✓ | ✓ | – | GA | Lệch hàng + Song song |  |
| 126 | `NHMPrGysT` | NFP | ✓ | ✓ | ✓ | – | GA | Lai A+B + Song song |  |
| 127 | `NHMPrSboT` | NFP | ✓ | ✓ | ✓ | – | SA | B |  |
| 128 | `NHMPrSaoT` | NFP | ✓ | ✓ | ✓ | – | SA | A |  |
| 129 | `NHMPrSxoT` | NFP | ✓ | ✓ | ✓ | – | SA | Xoay 180° |  |
| 130 | `NHMPrSloT` | NFP | ✓ | ✓ | ✓ | – | SA | Lệch hàng |  |
| 131 | `NHMPrSyoT` | NFP | ✓ | ✓ | ✓ | – | SA | Lai A+B |  |
| 132 | `NHMPrSsoT` | NFP | ✓ | ✓ | ✓ | – | SA | Song song |  |
| 133 | `NHMPrSbaT` | NFP | ✓ | ✓ | ✓ | – | SA | B + A |  |
| 134 | `NHMPrSbxT` | NFP | ✓ | ✓ | ✓ | – | SA | B + Xoay 180° |  |
| 135 | `NHMPrSblT` | NFP | ✓ | ✓ | ✓ | – | SA | B + Lệch hàng |  |
| 136 | `NHMPrSbyT` | NFP | ✓ | ✓ | ✓ | – | SA | B + Lai A+B |  |
| 137 | `NHMPrSbsT` | NFP | ✓ | ✓ | ✓ | – | SA | B + Song song |  |
| 138 | `NHMPrSaxT` | NFP | ✓ | ✓ | ✓ | – | SA | A + Xoay 180° | `NHMPrSxoT` |
| 139 | `NHMPrSalT` | NFP | ✓ | ✓ | ✓ | – | SA | A + Lệch hàng | `NHMPrSloT` |
| 140 | `NHMPrSayT` | NFP | ✓ | ✓ | ✓ | – | SA | A + Lai A+B |  |
| 141 | `NHMPrSasT` | NFP | ✓ | ✓ | ✓ | – | SA | A + Song song |  |
| 142 | `NHMPrSxlT` | NFP | ✓ | ✓ | ✓ | – | SA | Xoay 180° + Lệch hàng |  |
| 143 | `NHMPrSxyT` | NFP | ✓ | ✓ | ✓ | – | SA | Xoay 180° + Lai A+B |  |
| 144 | `NHMPrSxsT` | NFP | ✓ | ✓ | ✓ | – | SA | Xoay 180° + Song song |  |
| 145 | `NHMPrSlyT` | NFP | ✓ | ✓ | ✓ | – | SA | Lệch hàng + Lai A+B |  |
| 146 | `NHMPrSlsT` | NFP | ✓ | ✓ | ✓ | – | SA | Lệch hàng + Song song |  |
| 147 | `NHMPrSysT` | NFP | ✓ | ✓ | ✓ | – | SA | Lai A+B + Song song |  |
| 148 | `NHMPrQboT` | NFP | ✓ | ✓ | ✓ | – | GA→SA | B |  |
| 149 | `NHMPrQaoT` | NFP | ✓ | ✓ | ✓ | – | GA→SA | A |  |
| 150 | `NHMPrQxoT` | NFP | ✓ | ✓ | ✓ | – | GA→SA | Xoay 180° |  |
| 151 | `NHMPrQloT` | NFP | ✓ | ✓ | ✓ | – | GA→SA | Lệch hàng |  |
| 152 | `NHMPrQyoT` | NFP | ✓ | ✓ | ✓ | – | GA→SA | Lai A+B |  |
| 153 | `NHMPrQsoT` | NFP | ✓ | ✓ | ✓ | – | GA→SA | Song song |  |
| 154 | `NHMPrQbaT` | NFP | ✓ | ✓ | ✓ | – | GA→SA | B + A |  |
| 155 | `NHMPrQbxT` | NFP | ✓ | ✓ | ✓ | – | GA→SA | B + Xoay 180° |  |
| 156 | `NHMPrQblT` | NFP | ✓ | ✓ | ✓ | – | GA→SA | B + Lệch hàng |  |
| 157 | `NHMPrQbyT` | NFP | ✓ | ✓ | ✓ | – | GA→SA | B + Lai A+B |  |
| 158 | `NHMPrQbsT` | NFP | ✓ | ✓ | ✓ | – | GA→SA | B + Song song |  |
| 159 | `NHMPrQaxT` | NFP | ✓ | ✓ | ✓ | – | GA→SA | A + Xoay 180° | `NHMPrQxoT` |
| 160 | `NHMPrQalT` | NFP | ✓ | ✓ | ✓ | – | GA→SA | A + Lệch hàng | `NHMPrQloT` |
| 161 | `NHMPrQayT` | NFP | ✓ | ✓ | ✓ | – | GA→SA | A + Lai A+B |  |
| 162 | `NHMPrQasT` | NFP | ✓ | ✓ | ✓ | – | GA→SA | A + Song song |  |
| 163 | `NHMPrQxlT` | NFP | ✓ | ✓ | ✓ | – | GA→SA | Xoay 180° + Lệch hàng |  |
| 164 | `NHMPrQxyT` | NFP | ✓ | ✓ | ✓ | – | GA→SA | Xoay 180° + Lai A+B |  |
| 165 | `NHMPrQxsT` | NFP | ✓ | ✓ | ✓ | – | GA→SA | Xoay 180° + Song song |  |
| 166 | `NHMPrQlyT` | NFP | ✓ | ✓ | ✓ | – | GA→SA | Lệch hàng + Lai A+B |  |
| 167 | `NHMPrQlsT` | NFP | ✓ | ✓ | ✓ | – | GA→SA | Lệch hàng + Song song |  |
| 168 | `NHMPrQysT` | NFP | ✓ | ✓ | ✓ | – | GA→SA | Lai A+B + Song song |  |
| 169 | `NHMpRXboT` | NFP | ✓ | ✓ | – | ✓ | Không | B |  |
| 170 | `NHMpRXaoT` | NFP | ✓ | ✓ | – | ✓ | Không | A |  |
| 171 | `NHMpRXxoT` | NFP | ✓ | ✓ | – | ✓ | Không | Xoay 180° |  |
| 172 | `NHMpRXloT` | NFP | ✓ | ✓ | – | ✓ | Không | Lệch hàng |  |
| 173 | `NHMpRXyoT` | NFP | ✓ | ✓ | – | ✓ | Không | Lai A+B |  |
| 174 | `NHMpRXsoT` | NFP | ✓ | ✓ | – | ✓ | Không | Song song |  |
| 175 | `NHMpRXbaT` | NFP | ✓ | ✓ | – | ✓ | Không | B + A |  |
| 176 | `NHMpRXbxT` | NFP | ✓ | ✓ | – | ✓ | Không | B + Xoay 180° |  |
| 177 | `NHMpRXblT` | NFP | ✓ | ✓ | – | ✓ | Không | B + Lệch hàng |  |
| 178 | `NHMpRXbyT` | NFP | ✓ | ✓ | – | ✓ | Không | B + Lai A+B |  |
| 179 | `NHMpRXbsT` | NFP | ✓ | ✓ | – | ✓ | Không | B + Song song |  |
| 180 | `NHMpRXaxT` | NFP | ✓ | ✓ | – | ✓ | Không | A + Xoay 180° | `NHMpRXxoT` |
| 181 | `NHMpRXalT` | NFP | ✓ | ✓ | – | ✓ | Không | A + Lệch hàng | `NHMpRXloT` |
| 182 | `NHMpRXayT` | NFP | ✓ | ✓ | – | ✓ | Không | A + Lai A+B |  |
| 183 | `NHMpRXasT` | NFP | ✓ | ✓ | – | ✓ | Không | A + Song song |  |
| 184 | `NHMpRXxlT` | NFP | ✓ | ✓ | – | ✓ | Không | Xoay 180° + Lệch hàng |  |
| 185 | `NHMpRXxyT` | NFP | ✓ | ✓ | – | ✓ | Không | Xoay 180° + Lai A+B |  |
| 186 | `NHMpRXxsT` | NFP | ✓ | ✓ | – | ✓ | Không | Xoay 180° + Song song |  |
| 187 | `NHMpRXlyT` | NFP | ✓ | ✓ | – | ✓ | Không | Lệch hàng + Lai A+B |  |
| 188 | `NHMpRXlsT` | NFP | ✓ | ✓ | – | ✓ | Không | Lệch hàng + Song song |  |
| 189 | `NHMpRXysT` | NFP | ✓ | ✓ | – | ✓ | Không | Lai A+B + Song song |  |
| 190 | `NHMpRGboT` | NFP | ✓ | ✓ | – | ✓ | GA | B | `NHMPRGboT` |
| 191 | `NHMpRGaoT` | NFP | ✓ | ✓ | – | ✓ | GA | A |  |
| 192 | `NHMpRGxoT` | NFP | ✓ | ✓ | – | ✓ | GA | Xoay 180° |  |
| 193 | `NHMpRGloT` | NFP | ✓ | ✓ | – | ✓ | GA | Lệch hàng |  |
| 194 | `NHMpRGyoT` | NFP | ✓ | ✓ | – | ✓ | GA | Lai A+B |  |
| 195 | `NHMpRGsoT` | NFP | ✓ | ✓ | – | ✓ | GA | Song song |  |
| 196 | `NHMpRGbaT` | NFP | ✓ | ✓ | – | ✓ | GA | B + A |  |
| 197 | `NHMpRGbxT` | NFP | ✓ | ✓ | – | ✓ | GA | B + Xoay 180° |  |
| 198 | `NHMpRGblT` | NFP | ✓ | ✓ | – | ✓ | GA | B + Lệch hàng |  |
| 199 | `NHMpRGbyT` | NFP | ✓ | ✓ | – | ✓ | GA | B + Lai A+B |  |
| 200 | `NHMpRGbsT` | NFP | ✓ | ✓ | – | ✓ | GA | B + Song song |  |
| 201 | `NHMpRGaxT` | NFP | ✓ | ✓ | – | ✓ | GA | A + Xoay 180° | `NHMpRGxoT` |
| 202 | `NHMpRGalT` | NFP | ✓ | ✓ | – | ✓ | GA | A + Lệch hàng | `NHMpRGloT` |
| 203 | `NHMpRGayT` | NFP | ✓ | ✓ | – | ✓ | GA | A + Lai A+B |  |
| 204 | `NHMpRGasT` | NFP | ✓ | ✓ | – | ✓ | GA | A + Song song |  |
| 205 | `NHMpRGxlT` | NFP | ✓ | ✓ | – | ✓ | GA | Xoay 180° + Lệch hàng |  |
| 206 | `NHMpRGxyT` | NFP | ✓ | ✓ | – | ✓ | GA | Xoay 180° + Lai A+B |  |
| 207 | `NHMpRGxsT` | NFP | ✓ | ✓ | – | ✓ | GA | Xoay 180° + Song song |  |
| 208 | `NHMpRGlyT` | NFP | ✓ | ✓ | – | ✓ | GA | Lệch hàng + Lai A+B |  |
| 209 | `NHMpRGlsT` | NFP | ✓ | ✓ | – | ✓ | GA | Lệch hàng + Song song |  |
| 210 | `NHMpRGysT` | NFP | ✓ | ✓ | – | ✓ | GA | Lai A+B + Song song |  |
| 211 | `NHMpRSboT` | NFP | ✓ | ✓ | – | ✓ | SA | B | `NHMPRSboT` |
| 212 | `NHMpRSaoT` | NFP | ✓ | ✓ | – | ✓ | SA | A |  |
| 213 | `NHMpRSxoT` | NFP | ✓ | ✓ | – | ✓ | SA | Xoay 180° |  |
| 214 | `NHMpRSloT` | NFP | ✓ | ✓ | – | ✓ | SA | Lệch hàng |  |
| 215 | `NHMpRSyoT` | NFP | ✓ | ✓ | – | ✓ | SA | Lai A+B |  |
| 216 | `NHMpRSsoT` | NFP | ✓ | ✓ | – | ✓ | SA | Song song |  |
| 217 | `NHMpRSbaT` | NFP | ✓ | ✓ | – | ✓ | SA | B + A |  |
| 218 | `NHMpRSbxT` | NFP | ✓ | ✓ | – | ✓ | SA | B + Xoay 180° |  |
| 219 | `NHMpRSblT` | NFP | ✓ | ✓ | – | ✓ | SA | B + Lệch hàng |  |
| 220 | `NHMpRSbyT` | NFP | ✓ | ✓ | – | ✓ | SA | B + Lai A+B |  |
| 221 | `NHMpRSbsT` | NFP | ✓ | ✓ | – | ✓ | SA | B + Song song |  |
| 222 | `NHMpRSaxT` | NFP | ✓ | ✓ | – | ✓ | SA | A + Xoay 180° | `NHMpRSxoT` |
| 223 | `NHMpRSalT` | NFP | ✓ | ✓ | – | ✓ | SA | A + Lệch hàng | `NHMpRSloT` |
| 224 | `NHMpRSayT` | NFP | ✓ | ✓ | – | ✓ | SA | A + Lai A+B |  |
| 225 | `NHMpRSasT` | NFP | ✓ | ✓ | – | ✓ | SA | A + Song song |  |
| 226 | `NHMpRSxlT` | NFP | ✓ | ✓ | – | ✓ | SA | Xoay 180° + Lệch hàng |  |
| 227 | `NHMpRSxyT` | NFP | ✓ | ✓ | – | ✓ | SA | Xoay 180° + Lai A+B |  |
| 228 | `NHMpRSxsT` | NFP | ✓ | ✓ | – | ✓ | SA | Xoay 180° + Song song |  |
| 229 | `NHMpRSlyT` | NFP | ✓ | ✓ | – | ✓ | SA | Lệch hàng + Lai A+B |  |
| 230 | `NHMpRSlsT` | NFP | ✓ | ✓ | – | ✓ | SA | Lệch hàng + Song song |  |
| 231 | `NHMpRSysT` | NFP | ✓ | ✓ | – | ✓ | SA | Lai A+B + Song song |  |
| 232 | `NHMpRQboT` | NFP | ✓ | ✓ | – | ✓ | GA→SA | B | `NHMPRQboT` |
| 233 | `NHMpRQaoT` | NFP | ✓ | ✓ | – | ✓ | GA→SA | A |  |
| 234 | `NHMpRQxoT` | NFP | ✓ | ✓ | – | ✓ | GA→SA | Xoay 180° |  |
| 235 | `NHMpRQloT` | NFP | ✓ | ✓ | – | ✓ | GA→SA | Lệch hàng |  |
| 236 | `NHMpRQyoT` | NFP | ✓ | ✓ | – | ✓ | GA→SA | Lai A+B |  |
| 237 | `NHMpRQsoT` | NFP | ✓ | ✓ | – | ✓ | GA→SA | Song song |  |
| 238 | `NHMpRQbaT` | NFP | ✓ | ✓ | – | ✓ | GA→SA | B + A |  |
| 239 | `NHMpRQbxT` | NFP | ✓ | ✓ | – | ✓ | GA→SA | B + Xoay 180° |  |
| 240 | `NHMpRQblT` | NFP | ✓ | ✓ | – | ✓ | GA→SA | B + Lệch hàng |  |
| 241 | `NHMpRQbyT` | NFP | ✓ | ✓ | – | ✓ | GA→SA | B + Lai A+B |  |
| 242 | `NHMpRQbsT` | NFP | ✓ | ✓ | – | ✓ | GA→SA | B + Song song |  |
| 243 | `NHMpRQaxT` | NFP | ✓ | ✓ | – | ✓ | GA→SA | A + Xoay 180° | `NHMpRQxoT` |
| 244 | `NHMpRQalT` | NFP | ✓ | ✓ | – | ✓ | GA→SA | A + Lệch hàng | `NHMpRQloT` |
| 245 | `NHMpRQayT` | NFP | ✓ | ✓ | – | ✓ | GA→SA | A + Lai A+B |  |
| 246 | `NHMpRQasT` | NFP | ✓ | ✓ | – | ✓ | GA→SA | A + Song song |  |
| 247 | `NHMpRQxlT` | NFP | ✓ | ✓ | – | ✓ | GA→SA | Xoay 180° + Lệch hàng |  |
| 248 | `NHMpRQxyT` | NFP | ✓ | ✓ | – | ✓ | GA→SA | Xoay 180° + Lai A+B |  |
| 249 | `NHMpRQxsT` | NFP | ✓ | ✓ | – | ✓ | GA→SA | Xoay 180° + Song song |  |
| 250 | `NHMpRQlyT` | NFP | ✓ | ✓ | – | ✓ | GA→SA | Lệch hàng + Lai A+B |  |
| 251 | `NHMpRQlsT` | NFP | ✓ | ✓ | – | ✓ | GA→SA | Lệch hàng + Song song |  |
| 252 | `NHMpRQysT` | NFP | ✓ | ✓ | – | ✓ | GA→SA | Lai A+B + Song song |  |
| 253 | `NHMprXboT` | NFP | ✓ | ✓ | – | – | Không | B |  |
| 254 | `NHMprXaoT` | NFP | ✓ | ✓ | – | – | Không | A |  |
| 255 | `NHMprXxoT` | NFP | ✓ | ✓ | – | – | Không | Xoay 180° |  |
| 256 | `NHMprXloT` | NFP | ✓ | ✓ | – | – | Không | Lệch hàng |  |
| 257 | `NHMprXyoT` | NFP | ✓ | ✓ | – | – | Không | Lai A+B |  |
| 258 | `NHMprXsoT` | NFP | ✓ | ✓ | – | – | Không | Song song |  |
| 259 | `NHMprXbaT` | NFP | ✓ | ✓ | – | – | Không | B + A |  |
| 260 | `NHMprXbxT` | NFP | ✓ | ✓ | – | – | Không | B + Xoay 180° |  |
| 261 | `NHMprXblT` | NFP | ✓ | ✓ | – | – | Không | B + Lệch hàng |  |
| 262 | `NHMprXbyT` | NFP | ✓ | ✓ | – | – | Không | B + Lai A+B |  |
| 263 | `NHMprXbsT` | NFP | ✓ | ✓ | – | – | Không | B + Song song |  |
| 264 | `NHMprXaxT` | NFP | ✓ | ✓ | – | – | Không | A + Xoay 180° | `NHMprXxoT` |
| 265 | `NHMprXalT` | NFP | ✓ | ✓ | – | – | Không | A + Lệch hàng | `NHMprXloT` |
| 266 | `NHMprXayT` | NFP | ✓ | ✓ | – | – | Không | A + Lai A+B |  |
| 267 | `NHMprXasT` | NFP | ✓ | ✓ | – | – | Không | A + Song song |  |
| 268 | `NHMprXxlT` | NFP | ✓ | ✓ | – | – | Không | Xoay 180° + Lệch hàng |  |
| 269 | `NHMprXxyT` | NFP | ✓ | ✓ | – | – | Không | Xoay 180° + Lai A+B |  |
| 270 | `NHMprXxsT` | NFP | ✓ | ✓ | – | – | Không | Xoay 180° + Song song |  |
| 271 | `NHMprXlyT` | NFP | ✓ | ✓ | – | – | Không | Lệch hàng + Lai A+B |  |
| 272 | `NHMprXlsT` | NFP | ✓ | ✓ | – | – | Không | Lệch hàng + Song song |  |
| 273 | `NHMprXysT` | NFP | ✓ | ✓ | – | – | Không | Lai A+B + Song song |  |
| 274 | `NHMprGboT` | NFP | ✓ | ✓ | – | – | GA | B | `NHMPrGboT` |
| 275 | `NHMprGaoT` | NFP | ✓ | ✓ | – | – | GA | A |  |
| 276 | `NHMprGxoT` | NFP | ✓ | ✓ | – | – | GA | Xoay 180° |  |
| 277 | `NHMprGloT` | NFP | ✓ | ✓ | – | – | GA | Lệch hàng |  |
| 278 | `NHMprGyoT` | NFP | ✓ | ✓ | – | – | GA | Lai A+B |  |
| 279 | `NHMprGsoT` | NFP | ✓ | ✓ | – | – | GA | Song song |  |
| 280 | `NHMprGbaT` | NFP | ✓ | ✓ | – | – | GA | B + A |  |
| 281 | `NHMprGbxT` | NFP | ✓ | ✓ | – | – | GA | B + Xoay 180° |  |
| 282 | `NHMprGblT` | NFP | ✓ | ✓ | – | – | GA | B + Lệch hàng |  |
| 283 | `NHMprGbyT` | NFP | ✓ | ✓ | – | – | GA | B + Lai A+B |  |
| 284 | `NHMprGbsT` | NFP | ✓ | ✓ | – | – | GA | B + Song song |  |
| 285 | `NHMprGaxT` | NFP | ✓ | ✓ | – | – | GA | A + Xoay 180° | `NHMprGxoT` |
| 286 | `NHMprGalT` | NFP | ✓ | ✓ | – | – | GA | A + Lệch hàng | `NHMprGloT` |
| 287 | `NHMprGayT` | NFP | ✓ | ✓ | – | – | GA | A + Lai A+B |  |
| 288 | `NHMprGasT` | NFP | ✓ | ✓ | – | – | GA | A + Song song |  |
| 289 | `NHMprGxlT` | NFP | ✓ | ✓ | – | – | GA | Xoay 180° + Lệch hàng |  |
| 290 | `NHMprGxyT` | NFP | ✓ | ✓ | – | – | GA | Xoay 180° + Lai A+B |  |
| 291 | `NHMprGxsT` | NFP | ✓ | ✓ | – | – | GA | Xoay 180° + Song song |  |
| 292 | `NHMprGlyT` | NFP | ✓ | ✓ | – | – | GA | Lệch hàng + Lai A+B |  |
| 293 | `NHMprGlsT` | NFP | ✓ | ✓ | – | – | GA | Lệch hàng + Song song |  |
| 294 | `NHMprGysT` | NFP | ✓ | ✓ | – | – | GA | Lai A+B + Song song |  |
| 295 | `NHMprSboT` | NFP | ✓ | ✓ | – | – | SA | B | `NHMPrSboT` |
| 296 | `NHMprSaoT` | NFP | ✓ | ✓ | – | – | SA | A |  |
| 297 | `NHMprSxoT` | NFP | ✓ | ✓ | – | – | SA | Xoay 180° |  |
| 298 | `NHMprSloT` | NFP | ✓ | ✓ | – | – | SA | Lệch hàng |  |
| 299 | `NHMprSyoT` | NFP | ✓ | ✓ | – | – | SA | Lai A+B |  |
| 300 | `NHMprSsoT` | NFP | ✓ | ✓ | – | – | SA | Song song |  |
| 301 | `NHMprSbaT` | NFP | ✓ | ✓ | – | – | SA | B + A |  |
| 302 | `NHMprSbxT` | NFP | ✓ | ✓ | – | – | SA | B + Xoay 180° |  |
| 303 | `NHMprSblT` | NFP | ✓ | ✓ | – | – | SA | B + Lệch hàng |  |
| 304 | `NHMprSbyT` | NFP | ✓ | ✓ | – | – | SA | B + Lai A+B |  |
| 305 | `NHMprSbsT` | NFP | ✓ | ✓ | – | – | SA | B + Song song |  |
| 306 | `NHMprSaxT` | NFP | ✓ | ✓ | – | – | SA | A + Xoay 180° | `NHMprSxoT` |
| 307 | `NHMprSalT` | NFP | ✓ | ✓ | – | – | SA | A + Lệch hàng | `NHMprSloT` |
| 308 | `NHMprSayT` | NFP | ✓ | ✓ | – | – | SA | A + Lai A+B |  |
| 309 | `NHMprSasT` | NFP | ✓ | ✓ | – | – | SA | A + Song song |  |
| 310 | `NHMprSxlT` | NFP | ✓ | ✓ | – | – | SA | Xoay 180° + Lệch hàng |  |
| 311 | `NHMprSxyT` | NFP | ✓ | ✓ | – | – | SA | Xoay 180° + Lai A+B |  |
| 312 | `NHMprSxsT` | NFP | ✓ | ✓ | – | – | SA | Xoay 180° + Song song |  |
| 313 | `NHMprSlyT` | NFP | ✓ | ✓ | – | – | SA | Lệch hàng + Lai A+B |  |
| 314 | `NHMprSlsT` | NFP | ✓ | ✓ | – | – | SA | Lệch hàng + Song song |  |
| 315 | `NHMprSysT` | NFP | ✓ | ✓ | – | – | SA | Lai A+B + Song song |  |
| 316 | `NHMprQboT` | NFP | ✓ | ✓ | – | – | GA→SA | B | `NHMPrQboT` |
| 317 | `NHMprQaoT` | NFP | ✓ | ✓ | – | – | GA→SA | A |  |
| 318 | `NHMprQxoT` | NFP | ✓ | ✓ | – | – | GA→SA | Xoay 180° |  |
| 319 | `NHMprQloT` | NFP | ✓ | ✓ | – | – | GA→SA | Lệch hàng |  |
| 320 | `NHMprQyoT` | NFP | ✓ | ✓ | – | – | GA→SA | Lai A+B |  |
| 321 | `NHMprQsoT` | NFP | ✓ | ✓ | – | – | GA→SA | Song song |  |
| 322 | `NHMprQbaT` | NFP | ✓ | ✓ | – | – | GA→SA | B + A |  |
| 323 | `NHMprQbxT` | NFP | ✓ | ✓ | – | – | GA→SA | B + Xoay 180° |  |
| 324 | `NHMprQblT` | NFP | ✓ | ✓ | – | – | GA→SA | B + Lệch hàng |  |
| 325 | `NHMprQbyT` | NFP | ✓ | ✓ | – | – | GA→SA | B + Lai A+B |  |
| 326 | `NHMprQbsT` | NFP | ✓ | ✓ | – | – | GA→SA | B + Song song |  |
| 327 | `NHMprQaxT` | NFP | ✓ | ✓ | – | – | GA→SA | A + Xoay 180° | `NHMprQxoT` |
| 328 | `NHMprQalT` | NFP | ✓ | ✓ | – | – | GA→SA | A + Lệch hàng | `NHMprQloT` |
| 329 | `NHMprQayT` | NFP | ✓ | ✓ | – | – | GA→SA | A + Lai A+B |  |
| 330 | `NHMprQasT` | NFP | ✓ | ✓ | – | – | GA→SA | A + Song song |  |
| 331 | `NHMprQxlT` | NFP | ✓ | ✓ | – | – | GA→SA | Xoay 180° + Lệch hàng |  |
| 332 | `NHMprQxyT` | NFP | ✓ | ✓ | – | – | GA→SA | Xoay 180° + Lai A+B |  |
| 333 | `NHMprQxsT` | NFP | ✓ | ✓ | – | – | GA→SA | Xoay 180° + Song song |  |
| 334 | `NHMprQlyT` | NFP | ✓ | ✓ | – | – | GA→SA | Lệch hàng + Lai A+B |  |
| 335 | `NHMprQlsT` | NFP | ✓ | ✓ | – | – | GA→SA | Lệch hàng + Song song |  |
| 336 | `NHMprQysT` | NFP | ✓ | ✓ | – | – | GA→SA | Lai A+B + Song song |  |
| 337 | `NHmPRXboT` | NFP | ✓ | – | ✓ | ✓ | Không | B |  |
| 338 | `NHmPRXaoT` | NFP | ✓ | – | ✓ | ✓ | Không | A |  |
| 339 | `NHmPRXxoT` | NFP | ✓ | – | ✓ | ✓ | Không | Xoay 180° |  |
| 340 | `NHmPRXloT` | NFP | ✓ | – | ✓ | ✓ | Không | Lệch hàng |  |
| 341 | `NHmPRXyoT` | NFP | ✓ | – | ✓ | ✓ | Không | Lai A+B |  |
| 342 | `NHmPRXsoT` | NFP | ✓ | – | ✓ | ✓ | Không | Song song |  |
| 343 | `NHmPRXbaT` | NFP | ✓ | – | ✓ | ✓ | Không | B + A |  |
| 344 | `NHmPRXbxT` | NFP | ✓ | – | ✓ | ✓ | Không | B + Xoay 180° |  |
| 345 | `NHmPRXblT` | NFP | ✓ | – | ✓ | ✓ | Không | B + Lệch hàng |  |
| 346 | `NHmPRXbyT` | NFP | ✓ | – | ✓ | ✓ | Không | B + Lai A+B |  |
| 347 | `NHmPRXbsT` | NFP | ✓ | – | ✓ | ✓ | Không | B + Song song |  |
| 348 | `NHmPRXaxT` | NFP | ✓ | – | ✓ | ✓ | Không | A + Xoay 180° | `NHmPRXxoT` |
| 349 | `NHmPRXalT` | NFP | ✓ | – | ✓ | ✓ | Không | A + Lệch hàng | `NHmPRXloT` |
| 350 | `NHmPRXayT` | NFP | ✓ | – | ✓ | ✓ | Không | A + Lai A+B |  |
| 351 | `NHmPRXasT` | NFP | ✓ | – | ✓ | ✓ | Không | A + Song song |  |
| 352 | `NHmPRXxlT` | NFP | ✓ | – | ✓ | ✓ | Không | Xoay 180° + Lệch hàng |  |
| 353 | `NHmPRXxyT` | NFP | ✓ | – | ✓ | ✓ | Không | Xoay 180° + Lai A+B |  |
| 354 | `NHmPRXxsT` | NFP | ✓ | – | ✓ | ✓ | Không | Xoay 180° + Song song |  |
| 355 | `NHmPRXlyT` | NFP | ✓ | – | ✓ | ✓ | Không | Lệch hàng + Lai A+B |  |
| 356 | `NHmPRXlsT` | NFP | ✓ | – | ✓ | ✓ | Không | Lệch hàng + Song song |  |
| 357 | `NHmPRXysT` | NFP | ✓ | – | ✓ | ✓ | Không | Lai A+B + Song song |  |
| 358 | `NHmPRGboT` | NFP | ✓ | – | ✓ | ✓ | GA | B |  |
| 359 | `NHmPRGaoT` | NFP | ✓ | – | ✓ | ✓ | GA | A |  |
| 360 | `NHmPRGxoT` | NFP | ✓ | – | ✓ | ✓ | GA | Xoay 180° |  |
| 361 | `NHmPRGloT` | NFP | ✓ | – | ✓ | ✓ | GA | Lệch hàng |  |
| 362 | `NHmPRGyoT` | NFP | ✓ | – | ✓ | ✓ | GA | Lai A+B |  |
| 363 | `NHmPRGsoT` | NFP | ✓ | – | ✓ | ✓ | GA | Song song |  |
| 364 | `NHmPRGbaT` | NFP | ✓ | – | ✓ | ✓ | GA | B + A |  |
| 365 | `NHmPRGbxT` | NFP | ✓ | – | ✓ | ✓ | GA | B + Xoay 180° |  |
| 366 | `NHmPRGblT` | NFP | ✓ | – | ✓ | ✓ | GA | B + Lệch hàng |  |
| 367 | `NHmPRGbyT` | NFP | ✓ | – | ✓ | ✓ | GA | B + Lai A+B |  |
| 368 | `NHmPRGbsT` | NFP | ✓ | – | ✓ | ✓ | GA | B + Song song |  |
| 369 | `NHmPRGaxT` | NFP | ✓ | – | ✓ | ✓ | GA | A + Xoay 180° | `NHmPRGxoT` |
| 370 | `NHmPRGalT` | NFP | ✓ | – | ✓ | ✓ | GA | A + Lệch hàng | `NHmPRGloT` |
| 371 | `NHmPRGayT` | NFP | ✓ | – | ✓ | ✓ | GA | A + Lai A+B |  |
| 372 | `NHmPRGasT` | NFP | ✓ | – | ✓ | ✓ | GA | A + Song song |  |
| 373 | `NHmPRGxlT` | NFP | ✓ | – | ✓ | ✓ | GA | Xoay 180° + Lệch hàng |  |
| 374 | `NHmPRGxyT` | NFP | ✓ | – | ✓ | ✓ | GA | Xoay 180° + Lai A+B |  |
| 375 | `NHmPRGxsT` | NFP | ✓ | – | ✓ | ✓ | GA | Xoay 180° + Song song |  |
| 376 | `NHmPRGlyT` | NFP | ✓ | – | ✓ | ✓ | GA | Lệch hàng + Lai A+B |  |
| 377 | `NHmPRGlsT` | NFP | ✓ | – | ✓ | ✓ | GA | Lệch hàng + Song song |  |
| 378 | `NHmPRGysT` | NFP | ✓ | – | ✓ | ✓ | GA | Lai A+B + Song song |  |
| 379 | `NHmPRSboT` | NFP | ✓ | – | ✓ | ✓ | SA | B |  |
| 380 | `NHmPRSaoT` | NFP | ✓ | – | ✓ | ✓ | SA | A |  |
| 381 | `NHmPRSxoT` | NFP | ✓ | – | ✓ | ✓ | SA | Xoay 180° |  |
| 382 | `NHmPRSloT` | NFP | ✓ | – | ✓ | ✓ | SA | Lệch hàng |  |
| 383 | `NHmPRSyoT` | NFP | ✓ | – | ✓ | ✓ | SA | Lai A+B |  |
| 384 | `NHmPRSsoT` | NFP | ✓ | – | ✓ | ✓ | SA | Song song |  |
| 385 | `NHmPRSbaT` | NFP | ✓ | – | ✓ | ✓ | SA | B + A |  |
| 386 | `NHmPRSbxT` | NFP | ✓ | – | ✓ | ✓ | SA | B + Xoay 180° |  |
| 387 | `NHmPRSblT` | NFP | ✓ | – | ✓ | ✓ | SA | B + Lệch hàng |  |
| 388 | `NHmPRSbyT` | NFP | ✓ | – | ✓ | ✓ | SA | B + Lai A+B |  |
| 389 | `NHmPRSbsT` | NFP | ✓ | – | ✓ | ✓ | SA | B + Song song |  |
| 390 | `NHmPRSaxT` | NFP | ✓ | – | ✓ | ✓ | SA | A + Xoay 180° | `NHmPRSxoT` |
| 391 | `NHmPRSalT` | NFP | ✓ | – | ✓ | ✓ | SA | A + Lệch hàng | `NHmPRSloT` |
| 392 | `NHmPRSayT` | NFP | ✓ | – | ✓ | ✓ | SA | A + Lai A+B |  |
| 393 | `NHmPRSasT` | NFP | ✓ | – | ✓ | ✓ | SA | A + Song song |  |
| 394 | `NHmPRSxlT` | NFP | ✓ | – | ✓ | ✓ | SA | Xoay 180° + Lệch hàng |  |
| 395 | `NHmPRSxyT` | NFP | ✓ | – | ✓ | ✓ | SA | Xoay 180° + Lai A+B |  |
| 396 | `NHmPRSxsT` | NFP | ✓ | – | ✓ | ✓ | SA | Xoay 180° + Song song |  |
| 397 | `NHmPRSlyT` | NFP | ✓ | – | ✓ | ✓ | SA | Lệch hàng + Lai A+B |  |
| 398 | `NHmPRSlsT` | NFP | ✓ | – | ✓ | ✓ | SA | Lệch hàng + Song song |  |
| 399 | `NHmPRSysT` | NFP | ✓ | – | ✓ | ✓ | SA | Lai A+B + Song song |  |
| 400 | `NHmPRQboT` | NFP | ✓ | – | ✓ | ✓ | GA→SA | B |  |
| 401 | `NHmPRQaoT` | NFP | ✓ | – | ✓ | ✓ | GA→SA | A |  |
| 402 | `NHmPRQxoT` | NFP | ✓ | – | ✓ | ✓ | GA→SA | Xoay 180° |  |
| 403 | `NHmPRQloT` | NFP | ✓ | – | ✓ | ✓ | GA→SA | Lệch hàng |  |
| 404 | `NHmPRQyoT` | NFP | ✓ | – | ✓ | ✓ | GA→SA | Lai A+B |  |
| 405 | `NHmPRQsoT` | NFP | ✓ | – | ✓ | ✓ | GA→SA | Song song |  |
| 406 | `NHmPRQbaT` | NFP | ✓ | – | ✓ | ✓ | GA→SA | B + A |  |
| 407 | `NHmPRQbxT` | NFP | ✓ | – | ✓ | ✓ | GA→SA | B + Xoay 180° |  |
| 408 | `NHmPRQblT` | NFP | ✓ | – | ✓ | ✓ | GA→SA | B + Lệch hàng |  |
| 409 | `NHmPRQbyT` | NFP | ✓ | – | ✓ | ✓ | GA→SA | B + Lai A+B |  |
| 410 | `NHmPRQbsT` | NFP | ✓ | – | ✓ | ✓ | GA→SA | B + Song song |  |
| 411 | `NHmPRQaxT` | NFP | ✓ | – | ✓ | ✓ | GA→SA | A + Xoay 180° | `NHmPRQxoT` |
| 412 | `NHmPRQalT` | NFP | ✓ | – | ✓ | ✓ | GA→SA | A + Lệch hàng | `NHmPRQloT` |
| 413 | `NHmPRQayT` | NFP | ✓ | – | ✓ | ✓ | GA→SA | A + Lai A+B |  |
| 414 | `NHmPRQasT` | NFP | ✓ | – | ✓ | ✓ | GA→SA | A + Song song |  |
| 415 | `NHmPRQxlT` | NFP | ✓ | – | ✓ | ✓ | GA→SA | Xoay 180° + Lệch hàng |  |
| 416 | `NHmPRQxyT` | NFP | ✓ | – | ✓ | ✓ | GA→SA | Xoay 180° + Lai A+B |  |
| 417 | `NHmPRQxsT` | NFP | ✓ | – | ✓ | ✓ | GA→SA | Xoay 180° + Song song |  |
| 418 | `NHmPRQlyT` | NFP | ✓ | – | ✓ | ✓ | GA→SA | Lệch hàng + Lai A+B |  |
| 419 | `NHmPRQlsT` | NFP | ✓ | – | ✓ | ✓ | GA→SA | Lệch hàng + Song song |  |
| 420 | `NHmPRQysT` | NFP | ✓ | – | ✓ | ✓ | GA→SA | Lai A+B + Song song |  |
| 421 | `NHmPrXboT` | NFP | ✓ | – | ✓ | – | Không | B |  |
| 422 | `NHmPrXaoT` | NFP | ✓ | – | ✓ | – | Không | A |  |
| 423 | `NHmPrXxoT` | NFP | ✓ | – | ✓ | – | Không | Xoay 180° |  |
| 424 | `NHmPrXloT` | NFP | ✓ | – | ✓ | – | Không | Lệch hàng |  |
| 425 | `NHmPrXyoT` | NFP | ✓ | – | ✓ | – | Không | Lai A+B |  |
| 426 | `NHmPrXsoT` | NFP | ✓ | – | ✓ | – | Không | Song song |  |
| 427 | `NHmPrXbaT` | NFP | ✓ | – | ✓ | – | Không | B + A |  |
| 428 | `NHmPrXbxT` | NFP | ✓ | – | ✓ | – | Không | B + Xoay 180° |  |
| 429 | `NHmPrXblT` | NFP | ✓ | – | ✓ | – | Không | B + Lệch hàng |  |
| 430 | `NHmPrXbyT` | NFP | ✓ | – | ✓ | – | Không | B + Lai A+B |  |
| 431 | `NHmPrXbsT` | NFP | ✓ | – | ✓ | – | Không | B + Song song |  |
| 432 | `NHmPrXaxT` | NFP | ✓ | – | ✓ | – | Không | A + Xoay 180° | `NHmPrXxoT` |
| 433 | `NHmPrXalT` | NFP | ✓ | – | ✓ | – | Không | A + Lệch hàng | `NHmPrXloT` |
| 434 | `NHmPrXayT` | NFP | ✓ | – | ✓ | – | Không | A + Lai A+B |  |
| 435 | `NHmPrXasT` | NFP | ✓ | – | ✓ | – | Không | A + Song song |  |
| 436 | `NHmPrXxlT` | NFP | ✓ | – | ✓ | – | Không | Xoay 180° + Lệch hàng |  |
| 437 | `NHmPrXxyT` | NFP | ✓ | – | ✓ | – | Không | Xoay 180° + Lai A+B |  |
| 438 | `NHmPrXxsT` | NFP | ✓ | – | ✓ | – | Không | Xoay 180° + Song song |  |
| 439 | `NHmPrXlyT` | NFP | ✓ | – | ✓ | – | Không | Lệch hàng + Lai A+B |  |
| 440 | `NHmPrXlsT` | NFP | ✓ | – | ✓ | – | Không | Lệch hàng + Song song |  |
| 441 | `NHmPrXysT` | NFP | ✓ | – | ✓ | – | Không | Lai A+B + Song song |  |
| 442 | `NHmPrGboT` | NFP | ✓ | – | ✓ | – | GA | B |  |
| 443 | `NHmPrGaoT` | NFP | ✓ | – | ✓ | – | GA | A |  |
| 444 | `NHmPrGxoT` | NFP | ✓ | – | ✓ | – | GA | Xoay 180° |  |
| 445 | `NHmPrGloT` | NFP | ✓ | – | ✓ | – | GA | Lệch hàng |  |
| 446 | `NHmPrGyoT` | NFP | ✓ | – | ✓ | – | GA | Lai A+B |  |
| 447 | `NHmPrGsoT` | NFP | ✓ | – | ✓ | – | GA | Song song |  |
| 448 | `NHmPrGbaT` | NFP | ✓ | – | ✓ | – | GA | B + A |  |
| 449 | `NHmPrGbxT` | NFP | ✓ | – | ✓ | – | GA | B + Xoay 180° |  |
| 450 | `NHmPrGblT` | NFP | ✓ | – | ✓ | – | GA | B + Lệch hàng |  |
| 451 | `NHmPrGbyT` | NFP | ✓ | – | ✓ | – | GA | B + Lai A+B |  |
| 452 | `NHmPrGbsT` | NFP | ✓ | – | ✓ | – | GA | B + Song song |  |
| 453 | `NHmPrGaxT` | NFP | ✓ | – | ✓ | – | GA | A + Xoay 180° | `NHmPrGxoT` |
| 454 | `NHmPrGalT` | NFP | ✓ | – | ✓ | – | GA | A + Lệch hàng | `NHmPrGloT` |
| 455 | `NHmPrGayT` | NFP | ✓ | – | ✓ | – | GA | A + Lai A+B |  |
| 456 | `NHmPrGasT` | NFP | ✓ | – | ✓ | – | GA | A + Song song |  |
| 457 | `NHmPrGxlT` | NFP | ✓ | – | ✓ | – | GA | Xoay 180° + Lệch hàng |  |
| 458 | `NHmPrGxyT` | NFP | ✓ | – | ✓ | – | GA | Xoay 180° + Lai A+B |  |
| 459 | `NHmPrGxsT` | NFP | ✓ | – | ✓ | – | GA | Xoay 180° + Song song |  |
| 460 | `NHmPrGlyT` | NFP | ✓ | – | ✓ | – | GA | Lệch hàng + Lai A+B |  |
| 461 | `NHmPrGlsT` | NFP | ✓ | – | ✓ | – | GA | Lệch hàng + Song song |  |
| 462 | `NHmPrGysT` | NFP | ✓ | – | ✓ | – | GA | Lai A+B + Song song |  |
| 463 | `NHmPrSboT` | NFP | ✓ | – | ✓ | – | SA | B |  |
| 464 | `NHmPrSaoT` | NFP | ✓ | – | ✓ | – | SA | A |  |
| 465 | `NHmPrSxoT` | NFP | ✓ | – | ✓ | – | SA | Xoay 180° |  |
| 466 | `NHmPrSloT` | NFP | ✓ | – | ✓ | – | SA | Lệch hàng |  |
| 467 | `NHmPrSyoT` | NFP | ✓ | – | ✓ | – | SA | Lai A+B |  |
| 468 | `NHmPrSsoT` | NFP | ✓ | – | ✓ | – | SA | Song song |  |
| 469 | `NHmPrSbaT` | NFP | ✓ | – | ✓ | – | SA | B + A |  |
| 470 | `NHmPrSbxT` | NFP | ✓ | – | ✓ | – | SA | B + Xoay 180° |  |
| 471 | `NHmPrSblT` | NFP | ✓ | – | ✓ | – | SA | B + Lệch hàng |  |
| 472 | `NHmPrSbyT` | NFP | ✓ | – | ✓ | – | SA | B + Lai A+B |  |
| 473 | `NHmPrSbsT` | NFP | ✓ | – | ✓ | – | SA | B + Song song |  |
| 474 | `NHmPrSaxT` | NFP | ✓ | – | ✓ | – | SA | A + Xoay 180° | `NHmPrSxoT` |
| 475 | `NHmPrSalT` | NFP | ✓ | – | ✓ | – | SA | A + Lệch hàng | `NHmPrSloT` |
| 476 | `NHmPrSayT` | NFP | ✓ | – | ✓ | – | SA | A + Lai A+B |  |
| 477 | `NHmPrSasT` | NFP | ✓ | – | ✓ | – | SA | A + Song song |  |
| 478 | `NHmPrSxlT` | NFP | ✓ | – | ✓ | – | SA | Xoay 180° + Lệch hàng |  |
| 479 | `NHmPrSxyT` | NFP | ✓ | – | ✓ | – | SA | Xoay 180° + Lai A+B |  |
| 480 | `NHmPrSxsT` | NFP | ✓ | – | ✓ | – | SA | Xoay 180° + Song song |  |
| 481 | `NHmPrSlyT` | NFP | ✓ | – | ✓ | – | SA | Lệch hàng + Lai A+B |  |
| 482 | `NHmPrSlsT` | NFP | ✓ | – | ✓ | – | SA | Lệch hàng + Song song |  |
| 483 | `NHmPrSysT` | NFP | ✓ | – | ✓ | – | SA | Lai A+B + Song song |  |
| 484 | `NHmPrQboT` | NFP | ✓ | – | ✓ | – | GA→SA | B |  |
| 485 | `NHmPrQaoT` | NFP | ✓ | – | ✓ | – | GA→SA | A |  |
| 486 | `NHmPrQxoT` | NFP | ✓ | – | ✓ | – | GA→SA | Xoay 180° |  |
| 487 | `NHmPrQloT` | NFP | ✓ | – | ✓ | – | GA→SA | Lệch hàng |  |
| 488 | `NHmPrQyoT` | NFP | ✓ | – | ✓ | – | GA→SA | Lai A+B |  |
| 489 | `NHmPrQsoT` | NFP | ✓ | – | ✓ | – | GA→SA | Song song |  |
| 490 | `NHmPrQbaT` | NFP | ✓ | – | ✓ | – | GA→SA | B + A |  |
| 491 | `NHmPrQbxT` | NFP | ✓ | – | ✓ | – | GA→SA | B + Xoay 180° |  |
| 492 | `NHmPrQblT` | NFP | ✓ | – | ✓ | – | GA→SA | B + Lệch hàng |  |
| 493 | `NHmPrQbyT` | NFP | ✓ | – | ✓ | – | GA→SA | B + Lai A+B |  |
| 494 | `NHmPrQbsT` | NFP | ✓ | – | ✓ | – | GA→SA | B + Song song |  |
| 495 | `NHmPrQaxT` | NFP | ✓ | – | ✓ | – | GA→SA | A + Xoay 180° | `NHmPrQxoT` |
| 496 | `NHmPrQalT` | NFP | ✓ | – | ✓ | – | GA→SA | A + Lệch hàng | `NHmPrQloT` |
| 497 | `NHmPrQayT` | NFP | ✓ | – | ✓ | – | GA→SA | A + Lai A+B |  |
| 498 | `NHmPrQasT` | NFP | ✓ | – | ✓ | – | GA→SA | A + Song song |  |
| 499 | `NHmPrQxlT` | NFP | ✓ | – | ✓ | – | GA→SA | Xoay 180° + Lệch hàng |  |
| 500 | `NHmPrQxyT` | NFP | ✓ | – | ✓ | – | GA→SA | Xoay 180° + Lai A+B |  |
| 501 | `NHmPrQxsT` | NFP | ✓ | – | ✓ | – | GA→SA | Xoay 180° + Song song |  |
| 502 | `NHmPrQlyT` | NFP | ✓ | – | ✓ | – | GA→SA | Lệch hàng + Lai A+B |  |
| 503 | `NHmPrQlsT` | NFP | ✓ | – | ✓ | – | GA→SA | Lệch hàng + Song song |  |
| 504 | `NHmPrQysT` | NFP | ✓ | – | ✓ | – | GA→SA | Lai A+B + Song song |  |
| 505 | `NHmpRXboT` | NFP | ✓ | – | – | ✓ | Không | B |  |
| 506 | `NHmpRXaoT` | NFP | ✓ | – | – | ✓ | Không | A |  |
| 507 | `NHmpRXxoT` | NFP | ✓ | – | – | ✓ | Không | Xoay 180° |  |
| 508 | `NHmpRXloT` | NFP | ✓ | – | – | ✓ | Không | Lệch hàng |  |
| 509 | `NHmpRXyoT` | NFP | ✓ | – | – | ✓ | Không | Lai A+B |  |
| 510 | `NHmpRXsoT` | NFP | ✓ | – | – | ✓ | Không | Song song |  |
| 511 | `NHmpRXbaT` | NFP | ✓ | – | – | ✓ | Không | B + A |  |
| 512 | `NHmpRXbxT` | NFP | ✓ | – | – | ✓ | Không | B + Xoay 180° |  |
| 513 | `NHmpRXblT` | NFP | ✓ | – | – | ✓ | Không | B + Lệch hàng |  |
| 514 | `NHmpRXbyT` | NFP | ✓ | – | – | ✓ | Không | B + Lai A+B |  |
| 515 | `NHmpRXbsT` | NFP | ✓ | – | – | ✓ | Không | B + Song song |  |
| 516 | `NHmpRXaxT` | NFP | ✓ | – | – | ✓ | Không | A + Xoay 180° | `NHmpRXxoT` |
| 517 | `NHmpRXalT` | NFP | ✓ | – | – | ✓ | Không | A + Lệch hàng | `NHmpRXloT` |
| 518 | `NHmpRXayT` | NFP | ✓ | – | – | ✓ | Không | A + Lai A+B |  |
| 519 | `NHmpRXasT` | NFP | ✓ | – | – | ✓ | Không | A + Song song |  |
| 520 | `NHmpRXxlT` | NFP | ✓ | – | – | ✓ | Không | Xoay 180° + Lệch hàng |  |
| 521 | `NHmpRXxyT` | NFP | ✓ | – | – | ✓ | Không | Xoay 180° + Lai A+B |  |
| 522 | `NHmpRXxsT` | NFP | ✓ | – | – | ✓ | Không | Xoay 180° + Song song |  |
| 523 | `NHmpRXlyT` | NFP | ✓ | – | – | ✓ | Không | Lệch hàng + Lai A+B |  |
| 524 | `NHmpRXlsT` | NFP | ✓ | – | – | ✓ | Không | Lệch hàng + Song song |  |
| 525 | `NHmpRXysT` | NFP | ✓ | – | – | ✓ | Không | Lai A+B + Song song |  |
| 526 | `NHmpRGboT` | NFP | ✓ | – | – | ✓ | GA | B | `NHmPRGboT` |
| 527 | `NHmpRGaoT` | NFP | ✓ | – | – | ✓ | GA | A |  |
| 528 | `NHmpRGxoT` | NFP | ✓ | – | – | ✓ | GA | Xoay 180° |  |
| 529 | `NHmpRGloT` | NFP | ✓ | – | – | ✓ | GA | Lệch hàng |  |
| 530 | `NHmpRGyoT` | NFP | ✓ | – | – | ✓ | GA | Lai A+B |  |
| 531 | `NHmpRGsoT` | NFP | ✓ | – | – | ✓ | GA | Song song |  |
| 532 | `NHmpRGbaT` | NFP | ✓ | – | – | ✓ | GA | B + A |  |
| 533 | `NHmpRGbxT` | NFP | ✓ | – | – | ✓ | GA | B + Xoay 180° |  |
| 534 | `NHmpRGblT` | NFP | ✓ | – | – | ✓ | GA | B + Lệch hàng |  |
| 535 | `NHmpRGbyT` | NFP | ✓ | – | – | ✓ | GA | B + Lai A+B |  |
| 536 | `NHmpRGbsT` | NFP | ✓ | – | – | ✓ | GA | B + Song song |  |
| 537 | `NHmpRGaxT` | NFP | ✓ | – | – | ✓ | GA | A + Xoay 180° | `NHmpRGxoT` |
| 538 | `NHmpRGalT` | NFP | ✓ | – | – | ✓ | GA | A + Lệch hàng | `NHmpRGloT` |
| 539 | `NHmpRGayT` | NFP | ✓ | – | – | ✓ | GA | A + Lai A+B |  |
| 540 | `NHmpRGasT` | NFP | ✓ | – | – | ✓ | GA | A + Song song |  |
| 541 | `NHmpRGxlT` | NFP | ✓ | – | – | ✓ | GA | Xoay 180° + Lệch hàng |  |
| 542 | `NHmpRGxyT` | NFP | ✓ | – | – | ✓ | GA | Xoay 180° + Lai A+B |  |
| 543 | `NHmpRGxsT` | NFP | ✓ | – | – | ✓ | GA | Xoay 180° + Song song |  |
| 544 | `NHmpRGlyT` | NFP | ✓ | – | – | ✓ | GA | Lệch hàng + Lai A+B |  |
| 545 | `NHmpRGlsT` | NFP | ✓ | – | – | ✓ | GA | Lệch hàng + Song song |  |
| 546 | `NHmpRGysT` | NFP | ✓ | – | – | ✓ | GA | Lai A+B + Song song |  |
| 547 | `NHmpRSboT` | NFP | ✓ | – | – | ✓ | SA | B | `NHmPRSboT` |
| 548 | `NHmpRSaoT` | NFP | ✓ | – | – | ✓ | SA | A |  |
| 549 | `NHmpRSxoT` | NFP | ✓ | – | – | ✓ | SA | Xoay 180° |  |
| 550 | `NHmpRSloT` | NFP | ✓ | – | – | ✓ | SA | Lệch hàng |  |
| 551 | `NHmpRSyoT` | NFP | ✓ | – | – | ✓ | SA | Lai A+B |  |
| 552 | `NHmpRSsoT` | NFP | ✓ | – | – | ✓ | SA | Song song |  |
| 553 | `NHmpRSbaT` | NFP | ✓ | – | – | ✓ | SA | B + A |  |
| 554 | `NHmpRSbxT` | NFP | ✓ | – | – | ✓ | SA | B + Xoay 180° |  |
| 555 | `NHmpRSblT` | NFP | ✓ | – | – | ✓ | SA | B + Lệch hàng |  |
| 556 | `NHmpRSbyT` | NFP | ✓ | – | – | ✓ | SA | B + Lai A+B |  |
| 557 | `NHmpRSbsT` | NFP | ✓ | – | – | ✓ | SA | B + Song song |  |
| 558 | `NHmpRSaxT` | NFP | ✓ | – | – | ✓ | SA | A + Xoay 180° | `NHmpRSxoT` |
| 559 | `NHmpRSalT` | NFP | ✓ | – | – | ✓ | SA | A + Lệch hàng | `NHmpRSloT` |
| 560 | `NHmpRSayT` | NFP | ✓ | – | – | ✓ | SA | A + Lai A+B |  |
| 561 | `NHmpRSasT` | NFP | ✓ | – | – | ✓ | SA | A + Song song |  |
| 562 | `NHmpRSxlT` | NFP | ✓ | – | – | ✓ | SA | Xoay 180° + Lệch hàng |  |
| 563 | `NHmpRSxyT` | NFP | ✓ | – | – | ✓ | SA | Xoay 180° + Lai A+B |  |
| 564 | `NHmpRSxsT` | NFP | ✓ | – | – | ✓ | SA | Xoay 180° + Song song |  |
| 565 | `NHmpRSlyT` | NFP | ✓ | – | – | ✓ | SA | Lệch hàng + Lai A+B |  |
| 566 | `NHmpRSlsT` | NFP | ✓ | – | – | ✓ | SA | Lệch hàng + Song song |  |
| 567 | `NHmpRSysT` | NFP | ✓ | – | – | ✓ | SA | Lai A+B + Song song |  |
| 568 | `NHmpRQboT` | NFP | ✓ | – | – | ✓ | GA→SA | B | `NHmPRQboT` |
| 569 | `NHmpRQaoT` | NFP | ✓ | – | – | ✓ | GA→SA | A |  |
| 570 | `NHmpRQxoT` | NFP | ✓ | – | – | ✓ | GA→SA | Xoay 180° |  |
| 571 | `NHmpRQloT` | NFP | ✓ | – | – | ✓ | GA→SA | Lệch hàng |  |
| 572 | `NHmpRQyoT` | NFP | ✓ | – | – | ✓ | GA→SA | Lai A+B |  |
| 573 | `NHmpRQsoT` | NFP | ✓ | – | – | ✓ | GA→SA | Song song |  |
| 574 | `NHmpRQbaT` | NFP | ✓ | – | – | ✓ | GA→SA | B + A |  |
| 575 | `NHmpRQbxT` | NFP | ✓ | – | – | ✓ | GA→SA | B + Xoay 180° |  |
| 576 | `NHmpRQblT` | NFP | ✓ | – | – | ✓ | GA→SA | B + Lệch hàng |  |
| 577 | `NHmpRQbyT` | NFP | ✓ | – | – | ✓ | GA→SA | B + Lai A+B |  |
| 578 | `NHmpRQbsT` | NFP | ✓ | – | – | ✓ | GA→SA | B + Song song |  |
| 579 | `NHmpRQaxT` | NFP | ✓ | – | – | ✓ | GA→SA | A + Xoay 180° | `NHmpRQxoT` |
| 580 | `NHmpRQalT` | NFP | ✓ | – | – | ✓ | GA→SA | A + Lệch hàng | `NHmpRQloT` |
| 581 | `NHmpRQayT` | NFP | ✓ | – | – | ✓ | GA→SA | A + Lai A+B |  |
| 582 | `NHmpRQasT` | NFP | ✓ | – | – | ✓ | GA→SA | A + Song song |  |
| 583 | `NHmpRQxlT` | NFP | ✓ | – | – | ✓ | GA→SA | Xoay 180° + Lệch hàng |  |
| 584 | `NHmpRQxyT` | NFP | ✓ | – | – | ✓ | GA→SA | Xoay 180° + Lai A+B |  |
| 585 | `NHmpRQxsT` | NFP | ✓ | – | – | ✓ | GA→SA | Xoay 180° + Song song |  |
| 586 | `NHmpRQlyT` | NFP | ✓ | – | – | ✓ | GA→SA | Lệch hàng + Lai A+B |  |
| 587 | `NHmpRQlsT` | NFP | ✓ | – | – | ✓ | GA→SA | Lệch hàng + Song song |  |
| 588 | `NHmpRQysT` | NFP | ✓ | – | – | ✓ | GA→SA | Lai A+B + Song song |  |
| 589 | `NHmprXboT` | NFP | ✓ | – | – | – | Không | B |  |
| 590 | `NHmprXaoT` | NFP | ✓ | – | – | – | Không | A |  |
| 591 | `NHmprXxoT` | NFP | ✓ | – | – | – | Không | Xoay 180° |  |
| 592 | `NHmprXloT` | NFP | ✓ | – | – | – | Không | Lệch hàng |  |
| 593 | `NHmprXyoT` | NFP | ✓ | – | – | – | Không | Lai A+B |  |
| 594 | `NHmprXsoT` | NFP | ✓ | – | – | – | Không | Song song |  |
| 595 | `NHmprXbaT` | NFP | ✓ | – | – | – | Không | B + A |  |
| 596 | `NHmprXbxT` | NFP | ✓ | – | – | – | Không | B + Xoay 180° |  |
| 597 | `NHmprXblT` | NFP | ✓ | – | – | – | Không | B + Lệch hàng |  |
| 598 | `NHmprXbyT` | NFP | ✓ | – | – | – | Không | B + Lai A+B |  |
| 599 | `NHmprXbsT` | NFP | ✓ | – | – | – | Không | B + Song song |  |
| 600 | `NHmprXaxT` | NFP | ✓ | – | – | – | Không | A + Xoay 180° | `NHmprXxoT` |
| 601 | `NHmprXalT` | NFP | ✓ | – | – | – | Không | A + Lệch hàng | `NHmprXloT` |
| 602 | `NHmprXayT` | NFP | ✓ | – | – | – | Không | A + Lai A+B |  |
| 603 | `NHmprXasT` | NFP | ✓ | – | – | – | Không | A + Song song |  |
| 604 | `NHmprXxlT` | NFP | ✓ | – | – | – | Không | Xoay 180° + Lệch hàng |  |
| 605 | `NHmprXxyT` | NFP | ✓ | – | – | – | Không | Xoay 180° + Lai A+B |  |
| 606 | `NHmprXxsT` | NFP | ✓ | – | – | – | Không | Xoay 180° + Song song |  |
| 607 | `NHmprXlyT` | NFP | ✓ | – | – | – | Không | Lệch hàng + Lai A+B |  |
| 608 | `NHmprXlsT` | NFP | ✓ | – | – | – | Không | Lệch hàng + Song song |  |
| 609 | `NHmprXysT` | NFP | ✓ | – | – | – | Không | Lai A+B + Song song |  |
| 610 | `NHmprGboT` | NFP | ✓ | – | – | – | GA | B | `NHmPrGboT` |
| 611 | `NHmprGaoT` | NFP | ✓ | – | – | – | GA | A |  |
| 612 | `NHmprGxoT` | NFP | ✓ | – | – | – | GA | Xoay 180° |  |
| 613 | `NHmprGloT` | NFP | ✓ | – | – | – | GA | Lệch hàng |  |
| 614 | `NHmprGyoT` | NFP | ✓ | – | – | – | GA | Lai A+B |  |
| 615 | `NHmprGsoT` | NFP | ✓ | – | – | – | GA | Song song |  |
| 616 | `NHmprGbaT` | NFP | ✓ | – | – | – | GA | B + A |  |
| 617 | `NHmprGbxT` | NFP | ✓ | – | – | – | GA | B + Xoay 180° |  |
| 618 | `NHmprGblT` | NFP | ✓ | – | – | – | GA | B + Lệch hàng |  |
| 619 | `NHmprGbyT` | NFP | ✓ | – | – | – | GA | B + Lai A+B |  |
| 620 | `NHmprGbsT` | NFP | ✓ | – | – | – | GA | B + Song song |  |
| 621 | `NHmprGaxT` | NFP | ✓ | – | – | – | GA | A + Xoay 180° | `NHmprGxoT` |
| 622 | `NHmprGalT` | NFP | ✓ | – | – | – | GA | A + Lệch hàng | `NHmprGloT` |
| 623 | `NHmprGayT` | NFP | ✓ | – | – | – | GA | A + Lai A+B |  |
| 624 | `NHmprGasT` | NFP | ✓ | – | – | – | GA | A + Song song |  |
| 625 | `NHmprGxlT` | NFP | ✓ | – | – | – | GA | Xoay 180° + Lệch hàng |  |
| 626 | `NHmprGxyT` | NFP | ✓ | – | – | – | GA | Xoay 180° + Lai A+B |  |
| 627 | `NHmprGxsT` | NFP | ✓ | – | – | – | GA | Xoay 180° + Song song |  |
| 628 | `NHmprGlyT` | NFP | ✓ | – | – | – | GA | Lệch hàng + Lai A+B |  |
| 629 | `NHmprGlsT` | NFP | ✓ | – | – | – | GA | Lệch hàng + Song song |  |
| 630 | `NHmprGysT` | NFP | ✓ | – | – | – | GA | Lai A+B + Song song |  |
| 631 | `NHmprSboT` | NFP | ✓ | – | – | – | SA | B | `NHmPrSboT` |
| 632 | `NHmprSaoT` | NFP | ✓ | – | – | – | SA | A |  |
| 633 | `NHmprSxoT` | NFP | ✓ | – | – | – | SA | Xoay 180° |  |
| 634 | `NHmprSloT` | NFP | ✓ | – | – | – | SA | Lệch hàng |  |
| 635 | `NHmprSyoT` | NFP | ✓ | – | – | – | SA | Lai A+B |  |
| 636 | `NHmprSsoT` | NFP | ✓ | – | – | – | SA | Song song |  |
| 637 | `NHmprSbaT` | NFP | ✓ | – | – | – | SA | B + A |  |
| 638 | `NHmprSbxT` | NFP | ✓ | – | – | – | SA | B + Xoay 180° |  |
| 639 | `NHmprSblT` | NFP | ✓ | – | – | – | SA | B + Lệch hàng |  |
| 640 | `NHmprSbyT` | NFP | ✓ | – | – | – | SA | B + Lai A+B |  |
| 641 | `NHmprSbsT` | NFP | ✓ | – | – | – | SA | B + Song song |  |
| 642 | `NHmprSaxT` | NFP | ✓ | – | – | – | SA | A + Xoay 180° | `NHmprSxoT` |
| 643 | `NHmprSalT` | NFP | ✓ | – | – | – | SA | A + Lệch hàng | `NHmprSloT` |
| 644 | `NHmprSayT` | NFP | ✓ | – | – | – | SA | A + Lai A+B |  |
| 645 | `NHmprSasT` | NFP | ✓ | – | – | – | SA | A + Song song |  |
| 646 | `NHmprSxlT` | NFP | ✓ | – | – | – | SA | Xoay 180° + Lệch hàng |  |
| 647 | `NHmprSxyT` | NFP | ✓ | – | – | – | SA | Xoay 180° + Lai A+B |  |
| 648 | `NHmprSxsT` | NFP | ✓ | – | – | – | SA | Xoay 180° + Song song |  |
| 649 | `NHmprSlyT` | NFP | ✓ | – | – | – | SA | Lệch hàng + Lai A+B |  |
| 650 | `NHmprSlsT` | NFP | ✓ | – | – | – | SA | Lệch hàng + Song song |  |
| 651 | `NHmprSysT` | NFP | ✓ | – | – | – | SA | Lai A+B + Song song |  |
| 652 | `NHmprQboT` | NFP | ✓ | – | – | – | GA→SA | B | `NHmPrQboT` |
| 653 | `NHmprQaoT` | NFP | ✓ | – | – | – | GA→SA | A |  |
| 654 | `NHmprQxoT` | NFP | ✓ | – | – | – | GA→SA | Xoay 180° |  |
| 655 | `NHmprQloT` | NFP | ✓ | – | – | – | GA→SA | Lệch hàng |  |
| 656 | `NHmprQyoT` | NFP | ✓ | – | – | – | GA→SA | Lai A+B |  |
| 657 | `NHmprQsoT` | NFP | ✓ | – | – | – | GA→SA | Song song |  |
| 658 | `NHmprQbaT` | NFP | ✓ | – | – | – | GA→SA | B + A |  |
| 659 | `NHmprQbxT` | NFP | ✓ | – | – | – | GA→SA | B + Xoay 180° |  |
| 660 | `NHmprQblT` | NFP | ✓ | – | – | – | GA→SA | B + Lệch hàng |  |
| 661 | `NHmprQbyT` | NFP | ✓ | – | – | – | GA→SA | B + Lai A+B |  |
| 662 | `NHmprQbsT` | NFP | ✓ | – | – | – | GA→SA | B + Song song |  |
| 663 | `NHmprQaxT` | NFP | ✓ | – | – | – | GA→SA | A + Xoay 180° | `NHmprQxoT` |
| 664 | `NHmprQalT` | NFP | ✓ | – | – | – | GA→SA | A + Lệch hàng | `NHmprQloT` |
| 665 | `NHmprQayT` | NFP | ✓ | – | – | – | GA→SA | A + Lai A+B |  |
| 666 | `NHmprQasT` | NFP | ✓ | – | – | – | GA→SA | A + Song song |  |
| 667 | `NHmprQxlT` | NFP | ✓ | – | – | – | GA→SA | Xoay 180° + Lệch hàng |  |
| 668 | `NHmprQxyT` | NFP | ✓ | – | – | – | GA→SA | Xoay 180° + Lai A+B |  |
| 669 | `NHmprQxsT` | NFP | ✓ | – | – | – | GA→SA | Xoay 180° + Song song |  |
| 670 | `NHmprQlyT` | NFP | ✓ | – | – | – | GA→SA | Lệch hàng + Lai A+B |  |
| 671 | `NHmprQlsT` | NFP | ✓ | – | – | – | GA→SA | Lệch hàng + Song song |  |
| 672 | `NHmprQysT` | NFP | ✓ | – | – | – | GA→SA | Lai A+B + Song song |  |
| 673 | `NhMPRXboT` | NFP | – | ✓ | ✓ | ✓ | Không | B |  |
| 674 | `NhMPRXaoT` | NFP | – | ✓ | ✓ | ✓ | Không | A |  |
| 675 | `NhMPRXxoT` | NFP | – | ✓ | ✓ | ✓ | Không | Xoay 180° |  |
| 676 | `NhMPRXloT` | NFP | – | ✓ | ✓ | ✓ | Không | Lệch hàng |  |
| 677 | `NhMPRXyoT` | NFP | – | ✓ | ✓ | ✓ | Không | Lai A+B |  |
| 678 | `NhMPRXsoT` | NFP | – | ✓ | ✓ | ✓ | Không | Song song |  |
| 679 | `NhMPRXbaT` | NFP | – | ✓ | ✓ | ✓ | Không | B + A |  |
| 680 | `NhMPRXbxT` | NFP | – | ✓ | ✓ | ✓ | Không | B + Xoay 180° |  |
| 681 | `NhMPRXblT` | NFP | – | ✓ | ✓ | ✓ | Không | B + Lệch hàng |  |
| 682 | `NhMPRXbyT` | NFP | – | ✓ | ✓ | ✓ | Không | B + Lai A+B |  |
| 683 | `NhMPRXbsT` | NFP | – | ✓ | ✓ | ✓ | Không | B + Song song |  |
| 684 | `NhMPRXaxT` | NFP | – | ✓ | ✓ | ✓ | Không | A + Xoay 180° | `NhMPRXxoT` |
| 685 | `NhMPRXalT` | NFP | – | ✓ | ✓ | ✓ | Không | A + Lệch hàng | `NhMPRXloT` |
| 686 | `NhMPRXayT` | NFP | – | ✓ | ✓ | ✓ | Không | A + Lai A+B |  |
| 687 | `NhMPRXasT` | NFP | – | ✓ | ✓ | ✓ | Không | A + Song song |  |
| 688 | `NhMPRXxlT` | NFP | – | ✓ | ✓ | ✓ | Không | Xoay 180° + Lệch hàng |  |
| 689 | `NhMPRXxyT` | NFP | – | ✓ | ✓ | ✓ | Không | Xoay 180° + Lai A+B |  |
| 690 | `NhMPRXxsT` | NFP | – | ✓ | ✓ | ✓ | Không | Xoay 180° + Song song |  |
| 691 | `NhMPRXlyT` | NFP | – | ✓ | ✓ | ✓ | Không | Lệch hàng + Lai A+B |  |
| 692 | `NhMPRXlsT` | NFP | – | ✓ | ✓ | ✓ | Không | Lệch hàng + Song song |  |
| 693 | `NhMPRXysT` | NFP | – | ✓ | ✓ | ✓ | Không | Lai A+B + Song song |  |
| 694 | `NhMPRGboT` | NFP | – | ✓ | ✓ | ✓ | GA | B |  |
| 695 | `NhMPRGaoT` | NFP | – | ✓ | ✓ | ✓ | GA | A |  |
| 696 | `NhMPRGxoT` | NFP | – | ✓ | ✓ | ✓ | GA | Xoay 180° |  |
| 697 | `NhMPRGloT` | NFP | – | ✓ | ✓ | ✓ | GA | Lệch hàng |  |
| 698 | `NhMPRGyoT` | NFP | – | ✓ | ✓ | ✓ | GA | Lai A+B |  |
| 699 | `NhMPRGsoT` | NFP | – | ✓ | ✓ | ✓ | GA | Song song |  |
| 700 | `NhMPRGbaT` | NFP | – | ✓ | ✓ | ✓ | GA | B + A |  |
| 701 | `NhMPRGbxT` | NFP | – | ✓ | ✓ | ✓ | GA | B + Xoay 180° |  |
| 702 | `NhMPRGblT` | NFP | – | ✓ | ✓ | ✓ | GA | B + Lệch hàng |  |
| 703 | `NhMPRGbyT` | NFP | – | ✓ | ✓ | ✓ | GA | B + Lai A+B |  |
| 704 | `NhMPRGbsT` | NFP | – | ✓ | ✓ | ✓ | GA | B + Song song |  |
| 705 | `NhMPRGaxT` | NFP | – | ✓ | ✓ | ✓ | GA | A + Xoay 180° | `NhMPRGxoT` |
| 706 | `NhMPRGalT` | NFP | – | ✓ | ✓ | ✓ | GA | A + Lệch hàng | `NhMPRGloT` |
| 707 | `NhMPRGayT` | NFP | – | ✓ | ✓ | ✓ | GA | A + Lai A+B |  |
| 708 | `NhMPRGasT` | NFP | – | ✓ | ✓ | ✓ | GA | A + Song song |  |
| 709 | `NhMPRGxlT` | NFP | – | ✓ | ✓ | ✓ | GA | Xoay 180° + Lệch hàng |  |
| 710 | `NhMPRGxyT` | NFP | – | ✓ | ✓ | ✓ | GA | Xoay 180° + Lai A+B |  |
| 711 | `NhMPRGxsT` | NFP | – | ✓ | ✓ | ✓ | GA | Xoay 180° + Song song |  |
| 712 | `NhMPRGlyT` | NFP | – | ✓ | ✓ | ✓ | GA | Lệch hàng + Lai A+B |  |
| 713 | `NhMPRGlsT` | NFP | – | ✓ | ✓ | ✓ | GA | Lệch hàng + Song song |  |
| 714 | `NhMPRGysT` | NFP | – | ✓ | ✓ | ✓ | GA | Lai A+B + Song song |  |
| 715 | `NhMPRSboT` | NFP | – | ✓ | ✓ | ✓ | SA | B |  |
| 716 | `NhMPRSaoT` | NFP | – | ✓ | ✓ | ✓ | SA | A |  |
| 717 | `NhMPRSxoT` | NFP | – | ✓ | ✓ | ✓ | SA | Xoay 180° |  |
| 718 | `NhMPRSloT` | NFP | – | ✓ | ✓ | ✓ | SA | Lệch hàng |  |
| 719 | `NhMPRSyoT` | NFP | – | ✓ | ✓ | ✓ | SA | Lai A+B |  |
| 720 | `NhMPRSsoT` | NFP | – | ✓ | ✓ | ✓ | SA | Song song |  |
| 721 | `NhMPRSbaT` | NFP | – | ✓ | ✓ | ✓ | SA | B + A |  |
| 722 | `NhMPRSbxT` | NFP | – | ✓ | ✓ | ✓ | SA | B + Xoay 180° |  |
| 723 | `NhMPRSblT` | NFP | – | ✓ | ✓ | ✓ | SA | B + Lệch hàng |  |
| 724 | `NhMPRSbyT` | NFP | – | ✓ | ✓ | ✓ | SA | B + Lai A+B |  |
| 725 | `NhMPRSbsT` | NFP | – | ✓ | ✓ | ✓ | SA | B + Song song |  |
| 726 | `NhMPRSaxT` | NFP | – | ✓ | ✓ | ✓ | SA | A + Xoay 180° | `NhMPRSxoT` |
| 727 | `NhMPRSalT` | NFP | – | ✓ | ✓ | ✓ | SA | A + Lệch hàng | `NhMPRSloT` |
| 728 | `NhMPRSayT` | NFP | – | ✓ | ✓ | ✓ | SA | A + Lai A+B |  |
| 729 | `NhMPRSasT` | NFP | – | ✓ | ✓ | ✓ | SA | A + Song song |  |
| 730 | `NhMPRSxlT` | NFP | – | ✓ | ✓ | ✓ | SA | Xoay 180° + Lệch hàng |  |
| 731 | `NhMPRSxyT` | NFP | – | ✓ | ✓ | ✓ | SA | Xoay 180° + Lai A+B |  |
| 732 | `NhMPRSxsT` | NFP | – | ✓ | ✓ | ✓ | SA | Xoay 180° + Song song |  |
| 733 | `NhMPRSlyT` | NFP | – | ✓ | ✓ | ✓ | SA | Lệch hàng + Lai A+B |  |
| 734 | `NhMPRSlsT` | NFP | – | ✓ | ✓ | ✓ | SA | Lệch hàng + Song song |  |
| 735 | `NhMPRSysT` | NFP | – | ✓ | ✓ | ✓ | SA | Lai A+B + Song song |  |
| 736 | `NhMPRQboT` | NFP | – | ✓ | ✓ | ✓ | GA→SA | B |  |
| 737 | `NhMPRQaoT` | NFP | – | ✓ | ✓ | ✓ | GA→SA | A |  |
| 738 | `NhMPRQxoT` | NFP | – | ✓ | ✓ | ✓ | GA→SA | Xoay 180° |  |
| 739 | `NhMPRQloT` | NFP | – | ✓ | ✓ | ✓ | GA→SA | Lệch hàng |  |
| 740 | `NhMPRQyoT` | NFP | – | ✓ | ✓ | ✓ | GA→SA | Lai A+B |  |
| 741 | `NhMPRQsoT` | NFP | – | ✓ | ✓ | ✓ | GA→SA | Song song |  |
| 742 | `NhMPRQbaT` | NFP | – | ✓ | ✓ | ✓ | GA→SA | B + A |  |
| 743 | `NhMPRQbxT` | NFP | – | ✓ | ✓ | ✓ | GA→SA | B + Xoay 180° |  |
| 744 | `NhMPRQblT` | NFP | – | ✓ | ✓ | ✓ | GA→SA | B + Lệch hàng |  |
| 745 | `NhMPRQbyT` | NFP | – | ✓ | ✓ | ✓ | GA→SA | B + Lai A+B |  |
| 746 | `NhMPRQbsT` | NFP | – | ✓ | ✓ | ✓ | GA→SA | B + Song song |  |
| 747 | `NhMPRQaxT` | NFP | – | ✓ | ✓ | ✓ | GA→SA | A + Xoay 180° | `NhMPRQxoT` |
| 748 | `NhMPRQalT` | NFP | – | ✓ | ✓ | ✓ | GA→SA | A + Lệch hàng | `NhMPRQloT` |
| 749 | `NhMPRQayT` | NFP | – | ✓ | ✓ | ✓ | GA→SA | A + Lai A+B |  |
| 750 | `NhMPRQasT` | NFP | – | ✓ | ✓ | ✓ | GA→SA | A + Song song |  |
| 751 | `NhMPRQxlT` | NFP | – | ✓ | ✓ | ✓ | GA→SA | Xoay 180° + Lệch hàng |  |
| 752 | `NhMPRQxyT` | NFP | – | ✓ | ✓ | ✓ | GA→SA | Xoay 180° + Lai A+B |  |
| 753 | `NhMPRQxsT` | NFP | – | ✓ | ✓ | ✓ | GA→SA | Xoay 180° + Song song |  |
| 754 | `NhMPRQlyT` | NFP | – | ✓ | ✓ | ✓ | GA→SA | Lệch hàng + Lai A+B |  |
| 755 | `NhMPRQlsT` | NFP | – | ✓ | ✓ | ✓ | GA→SA | Lệch hàng + Song song |  |
| 756 | `NhMPRQysT` | NFP | – | ✓ | ✓ | ✓ | GA→SA | Lai A+B + Song song |  |
| 757 | `NhMPrXboT` | NFP | – | ✓ | ✓ | – | Không | B |  |
| 758 | `NhMPrXaoT` | NFP | – | ✓ | ✓ | – | Không | A |  |
| 759 | `NhMPrXxoT` | NFP | – | ✓ | ✓ | – | Không | Xoay 180° |  |
| 760 | `NhMPrXloT` | NFP | – | ✓ | ✓ | – | Không | Lệch hàng |  |
| 761 | `NhMPrXyoT` | NFP | – | ✓ | ✓ | – | Không | Lai A+B |  |
| 762 | `NhMPrXsoT` | NFP | – | ✓ | ✓ | – | Không | Song song |  |
| 763 | `NhMPrXbaT` | NFP | – | ✓ | ✓ | – | Không | B + A |  |
| 764 | `NhMPrXbxT` | NFP | – | ✓ | ✓ | – | Không | B + Xoay 180° |  |
| 765 | `NhMPrXblT` | NFP | – | ✓ | ✓ | – | Không | B + Lệch hàng |  |
| 766 | `NhMPrXbyT` | NFP | – | ✓ | ✓ | – | Không | B + Lai A+B |  |
| 767 | `NhMPrXbsT` | NFP | – | ✓ | ✓ | – | Không | B + Song song |  |
| 768 | `NhMPrXaxT` | NFP | – | ✓ | ✓ | – | Không | A + Xoay 180° | `NhMPrXxoT` |
| 769 | `NhMPrXalT` | NFP | – | ✓ | ✓ | – | Không | A + Lệch hàng | `NhMPrXloT` |
| 770 | `NhMPrXayT` | NFP | – | ✓ | ✓ | – | Không | A + Lai A+B |  |
| 771 | `NhMPrXasT` | NFP | – | ✓ | ✓ | – | Không | A + Song song |  |
| 772 | `NhMPrXxlT` | NFP | – | ✓ | ✓ | – | Không | Xoay 180° + Lệch hàng |  |
| 773 | `NhMPrXxyT` | NFP | – | ✓ | ✓ | – | Không | Xoay 180° + Lai A+B |  |
| 774 | `NhMPrXxsT` | NFP | – | ✓ | ✓ | – | Không | Xoay 180° + Song song |  |
| 775 | `NhMPrXlyT` | NFP | – | ✓ | ✓ | – | Không | Lệch hàng + Lai A+B |  |
| 776 | `NhMPrXlsT` | NFP | – | ✓ | ✓ | – | Không | Lệch hàng + Song song |  |
| 777 | `NhMPrXysT` | NFP | – | ✓ | ✓ | – | Không | Lai A+B + Song song |  |
| 778 | `NhMPrGboT` | NFP | – | ✓ | ✓ | – | GA | B |  |
| 779 | `NhMPrGaoT` | NFP | – | ✓ | ✓ | – | GA | A |  |
| 780 | `NhMPrGxoT` | NFP | – | ✓ | ✓ | – | GA | Xoay 180° |  |
| 781 | `NhMPrGloT` | NFP | – | ✓ | ✓ | – | GA | Lệch hàng |  |
| 782 | `NhMPrGyoT` | NFP | – | ✓ | ✓ | – | GA | Lai A+B |  |
| 783 | `NhMPrGsoT` | NFP | – | ✓ | ✓ | – | GA | Song song |  |
| 784 | `NhMPrGbaT` | NFP | – | ✓ | ✓ | – | GA | B + A |  |
| 785 | `NhMPrGbxT` | NFP | – | ✓ | ✓ | – | GA | B + Xoay 180° |  |
| 786 | `NhMPrGblT` | NFP | – | ✓ | ✓ | – | GA | B + Lệch hàng |  |
| 787 | `NhMPrGbyT` | NFP | – | ✓ | ✓ | – | GA | B + Lai A+B |  |
| 788 | `NhMPrGbsT` | NFP | – | ✓ | ✓ | – | GA | B + Song song |  |
| 789 | `NhMPrGaxT` | NFP | – | ✓ | ✓ | – | GA | A + Xoay 180° | `NhMPrGxoT` |
| 790 | `NhMPrGalT` | NFP | – | ✓ | ✓ | – | GA | A + Lệch hàng | `NhMPrGloT` |
| 791 | `NhMPrGayT` | NFP | – | ✓ | ✓ | – | GA | A + Lai A+B |  |
| 792 | `NhMPrGasT` | NFP | – | ✓ | ✓ | – | GA | A + Song song |  |
| 793 | `NhMPrGxlT` | NFP | – | ✓ | ✓ | – | GA | Xoay 180° + Lệch hàng |  |
| 794 | `NhMPrGxyT` | NFP | – | ✓ | ✓ | – | GA | Xoay 180° + Lai A+B |  |
| 795 | `NhMPrGxsT` | NFP | – | ✓ | ✓ | – | GA | Xoay 180° + Song song |  |
| 796 | `NhMPrGlyT` | NFP | – | ✓ | ✓ | – | GA | Lệch hàng + Lai A+B |  |
| 797 | `NhMPrGlsT` | NFP | – | ✓ | ✓ | – | GA | Lệch hàng + Song song |  |
| 798 | `NhMPrGysT` | NFP | – | ✓ | ✓ | – | GA | Lai A+B + Song song |  |
| 799 | `NhMPrSboT` | NFP | – | ✓ | ✓ | – | SA | B |  |
| 800 | `NhMPrSaoT` | NFP | – | ✓ | ✓ | – | SA | A |  |
| 801 | `NhMPrSxoT` | NFP | – | ✓ | ✓ | – | SA | Xoay 180° |  |
| 802 | `NhMPrSloT` | NFP | – | ✓ | ✓ | – | SA | Lệch hàng |  |
| 803 | `NhMPrSyoT` | NFP | – | ✓ | ✓ | – | SA | Lai A+B |  |
| 804 | `NhMPrSsoT` | NFP | – | ✓ | ✓ | – | SA | Song song |  |
| 805 | `NhMPrSbaT` | NFP | – | ✓ | ✓ | – | SA | B + A |  |
| 806 | `NhMPrSbxT` | NFP | – | ✓ | ✓ | – | SA | B + Xoay 180° |  |
| 807 | `NhMPrSblT` | NFP | – | ✓ | ✓ | – | SA | B + Lệch hàng |  |
| 808 | `NhMPrSbyT` | NFP | – | ✓ | ✓ | – | SA | B + Lai A+B |  |
| 809 | `NhMPrSbsT` | NFP | – | ✓ | ✓ | – | SA | B + Song song |  |
| 810 | `NhMPrSaxT` | NFP | – | ✓ | ✓ | – | SA | A + Xoay 180° | `NhMPrSxoT` |
| 811 | `NhMPrSalT` | NFP | – | ✓ | ✓ | – | SA | A + Lệch hàng | `NhMPrSloT` |
| 812 | `NhMPrSayT` | NFP | – | ✓ | ✓ | – | SA | A + Lai A+B |  |
| 813 | `NhMPrSasT` | NFP | – | ✓ | ✓ | – | SA | A + Song song |  |
| 814 | `NhMPrSxlT` | NFP | – | ✓ | ✓ | – | SA | Xoay 180° + Lệch hàng |  |
| 815 | `NhMPrSxyT` | NFP | – | ✓ | ✓ | – | SA | Xoay 180° + Lai A+B |  |
| 816 | `NhMPrSxsT` | NFP | – | ✓ | ✓ | – | SA | Xoay 180° + Song song |  |
| 817 | `NhMPrSlyT` | NFP | – | ✓ | ✓ | – | SA | Lệch hàng + Lai A+B |  |
| 818 | `NhMPrSlsT` | NFP | – | ✓ | ✓ | – | SA | Lệch hàng + Song song |  |
| 819 | `NhMPrSysT` | NFP | – | ✓ | ✓ | – | SA | Lai A+B + Song song |  |
| 820 | `NhMPrQboT` | NFP | – | ✓ | ✓ | – | GA→SA | B |  |
| 821 | `NhMPrQaoT` | NFP | – | ✓ | ✓ | – | GA→SA | A |  |
| 822 | `NhMPrQxoT` | NFP | – | ✓ | ✓ | – | GA→SA | Xoay 180° |  |
| 823 | `NhMPrQloT` | NFP | – | ✓ | ✓ | – | GA→SA | Lệch hàng |  |
| 824 | `NhMPrQyoT` | NFP | – | ✓ | ✓ | – | GA→SA | Lai A+B |  |
| 825 | `NhMPrQsoT` | NFP | – | ✓ | ✓ | – | GA→SA | Song song |  |
| 826 | `NhMPrQbaT` | NFP | – | ✓ | ✓ | – | GA→SA | B + A |  |
| 827 | `NhMPrQbxT` | NFP | – | ✓ | ✓ | – | GA→SA | B + Xoay 180° |  |
| 828 | `NhMPrQblT` | NFP | – | ✓ | ✓ | – | GA→SA | B + Lệch hàng |  |
| 829 | `NhMPrQbyT` | NFP | – | ✓ | ✓ | – | GA→SA | B + Lai A+B |  |
| 830 | `NhMPrQbsT` | NFP | – | ✓ | ✓ | – | GA→SA | B + Song song |  |
| 831 | `NhMPrQaxT` | NFP | – | ✓ | ✓ | – | GA→SA | A + Xoay 180° | `NhMPrQxoT` |
| 832 | `NhMPrQalT` | NFP | – | ✓ | ✓ | – | GA→SA | A + Lệch hàng | `NhMPrQloT` |
| 833 | `NhMPrQayT` | NFP | – | ✓ | ✓ | – | GA→SA | A + Lai A+B |  |
| 834 | `NhMPrQasT` | NFP | – | ✓ | ✓ | – | GA→SA | A + Song song |  |
| 835 | `NhMPrQxlT` | NFP | – | ✓ | ✓ | – | GA→SA | Xoay 180° + Lệch hàng |  |
| 836 | `NhMPrQxyT` | NFP | – | ✓ | ✓ | – | GA→SA | Xoay 180° + Lai A+B |  |
| 837 | `NhMPrQxsT` | NFP | – | ✓ | ✓ | – | GA→SA | Xoay 180° + Song song |  |
| 838 | `NhMPrQlyT` | NFP | – | ✓ | ✓ | – | GA→SA | Lệch hàng + Lai A+B |  |
| 839 | `NhMPrQlsT` | NFP | – | ✓ | ✓ | – | GA→SA | Lệch hàng + Song song |  |
| 840 | `NhMPrQysT` | NFP | – | ✓ | ✓ | – | GA→SA | Lai A+B + Song song |  |
| 841 | `NhMpRXboT` | NFP | – | ✓ | – | ✓ | Không | B |  |
| 842 | `NhMpRXaoT` | NFP | – | ✓ | – | ✓ | Không | A |  |
| 843 | `NhMpRXxoT` | NFP | – | ✓ | – | ✓ | Không | Xoay 180° |  |
| 844 | `NhMpRXloT` | NFP | – | ✓ | – | ✓ | Không | Lệch hàng |  |
| 845 | `NhMpRXyoT` | NFP | – | ✓ | – | ✓ | Không | Lai A+B |  |
| 846 | `NhMpRXsoT` | NFP | – | ✓ | – | ✓ | Không | Song song |  |
| 847 | `NhMpRXbaT` | NFP | – | ✓ | – | ✓ | Không | B + A |  |
| 848 | `NhMpRXbxT` | NFP | – | ✓ | – | ✓ | Không | B + Xoay 180° |  |
| 849 | `NhMpRXblT` | NFP | – | ✓ | – | ✓ | Không | B + Lệch hàng |  |
| 850 | `NhMpRXbyT` | NFP | – | ✓ | – | ✓ | Không | B + Lai A+B |  |
| 851 | `NhMpRXbsT` | NFP | – | ✓ | – | ✓ | Không | B + Song song |  |
| 852 | `NhMpRXaxT` | NFP | – | ✓ | – | ✓ | Không | A + Xoay 180° | `NhMpRXxoT` |
| 853 | `NhMpRXalT` | NFP | – | ✓ | – | ✓ | Không | A + Lệch hàng | `NhMpRXloT` |
| 854 | `NhMpRXayT` | NFP | – | ✓ | – | ✓ | Không | A + Lai A+B |  |
| 855 | `NhMpRXasT` | NFP | – | ✓ | – | ✓ | Không | A + Song song |  |
| 856 | `NhMpRXxlT` | NFP | – | ✓ | – | ✓ | Không | Xoay 180° + Lệch hàng |  |
| 857 | `NhMpRXxyT` | NFP | – | ✓ | – | ✓ | Không | Xoay 180° + Lai A+B |  |
| 858 | `NhMpRXxsT` | NFP | – | ✓ | – | ✓ | Không | Xoay 180° + Song song |  |
| 859 | `NhMpRXlyT` | NFP | – | ✓ | – | ✓ | Không | Lệch hàng + Lai A+B |  |
| 860 | `NhMpRXlsT` | NFP | – | ✓ | – | ✓ | Không | Lệch hàng + Song song |  |
| 861 | `NhMpRXysT` | NFP | – | ✓ | – | ✓ | Không | Lai A+B + Song song |  |
| 862 | `NhMpRGboT` | NFP | – | ✓ | – | ✓ | GA | B | `NhMPRGboT` |
| 863 | `NhMpRGaoT` | NFP | – | ✓ | – | ✓ | GA | A |  |
| 864 | `NhMpRGxoT` | NFP | – | ✓ | – | ✓ | GA | Xoay 180° |  |
| 865 | `NhMpRGloT` | NFP | – | ✓ | – | ✓ | GA | Lệch hàng |  |
| 866 | `NhMpRGyoT` | NFP | – | ✓ | – | ✓ | GA | Lai A+B |  |
| 867 | `NhMpRGsoT` | NFP | – | ✓ | – | ✓ | GA | Song song |  |
| 868 | `NhMpRGbaT` | NFP | – | ✓ | – | ✓ | GA | B + A |  |
| 869 | `NhMpRGbxT` | NFP | – | ✓ | – | ✓ | GA | B + Xoay 180° |  |
| 870 | `NhMpRGblT` | NFP | – | ✓ | – | ✓ | GA | B + Lệch hàng |  |
| 871 | `NhMpRGbyT` | NFP | – | ✓ | – | ✓ | GA | B + Lai A+B |  |
| 872 | `NhMpRGbsT` | NFP | – | ✓ | – | ✓ | GA | B + Song song |  |
| 873 | `NhMpRGaxT` | NFP | – | ✓ | – | ✓ | GA | A + Xoay 180° | `NhMpRGxoT` |
| 874 | `NhMpRGalT` | NFP | – | ✓ | – | ✓ | GA | A + Lệch hàng | `NhMpRGloT` |
| 875 | `NhMpRGayT` | NFP | – | ✓ | – | ✓ | GA | A + Lai A+B |  |
| 876 | `NhMpRGasT` | NFP | – | ✓ | – | ✓ | GA | A + Song song |  |
| 877 | `NhMpRGxlT` | NFP | – | ✓ | – | ✓ | GA | Xoay 180° + Lệch hàng |  |
| 878 | `NhMpRGxyT` | NFP | – | ✓ | – | ✓ | GA | Xoay 180° + Lai A+B |  |
| 879 | `NhMpRGxsT` | NFP | – | ✓ | – | ✓ | GA | Xoay 180° + Song song |  |
| 880 | `NhMpRGlyT` | NFP | – | ✓ | – | ✓ | GA | Lệch hàng + Lai A+B |  |
| 881 | `NhMpRGlsT` | NFP | – | ✓ | – | ✓ | GA | Lệch hàng + Song song |  |
| 882 | `NhMpRGysT` | NFP | – | ✓ | – | ✓ | GA | Lai A+B + Song song |  |
| 883 | `NhMpRSboT` | NFP | – | ✓ | – | ✓ | SA | B | `NhMPRSboT` |
| 884 | `NhMpRSaoT` | NFP | – | ✓ | – | ✓ | SA | A |  |
| 885 | `NhMpRSxoT` | NFP | – | ✓ | – | ✓ | SA | Xoay 180° |  |
| 886 | `NhMpRSloT` | NFP | – | ✓ | – | ✓ | SA | Lệch hàng |  |
| 887 | `NhMpRSyoT` | NFP | – | ✓ | – | ✓ | SA | Lai A+B |  |
| 888 | `NhMpRSsoT` | NFP | – | ✓ | – | ✓ | SA | Song song |  |
| 889 | `NhMpRSbaT` | NFP | – | ✓ | – | ✓ | SA | B + A |  |
| 890 | `NhMpRSbxT` | NFP | – | ✓ | – | ✓ | SA | B + Xoay 180° |  |
| 891 | `NhMpRSblT` | NFP | – | ✓ | – | ✓ | SA | B + Lệch hàng |  |
| 892 | `NhMpRSbyT` | NFP | – | ✓ | – | ✓ | SA | B + Lai A+B |  |
| 893 | `NhMpRSbsT` | NFP | – | ✓ | – | ✓ | SA | B + Song song |  |
| 894 | `NhMpRSaxT` | NFP | – | ✓ | – | ✓ | SA | A + Xoay 180° | `NhMpRSxoT` |
| 895 | `NhMpRSalT` | NFP | – | ✓ | – | ✓ | SA | A + Lệch hàng | `NhMpRSloT` |
| 896 | `NhMpRSayT` | NFP | – | ✓ | – | ✓ | SA | A + Lai A+B |  |
| 897 | `NhMpRSasT` | NFP | – | ✓ | – | ✓ | SA | A + Song song |  |
| 898 | `NhMpRSxlT` | NFP | – | ✓ | – | ✓ | SA | Xoay 180° + Lệch hàng |  |
| 899 | `NhMpRSxyT` | NFP | – | ✓ | – | ✓ | SA | Xoay 180° + Lai A+B |  |
| 900 | `NhMpRSxsT` | NFP | – | ✓ | – | ✓ | SA | Xoay 180° + Song song |  |
| 901 | `NhMpRSlyT` | NFP | – | ✓ | – | ✓ | SA | Lệch hàng + Lai A+B |  |
| 902 | `NhMpRSlsT` | NFP | – | ✓ | – | ✓ | SA | Lệch hàng + Song song |  |
| 903 | `NhMpRSysT` | NFP | – | ✓ | – | ✓ | SA | Lai A+B + Song song |  |
| 904 | `NhMpRQboT` | NFP | – | ✓ | – | ✓ | GA→SA | B | `NhMPRQboT` |
| 905 | `NhMpRQaoT` | NFP | – | ✓ | – | ✓ | GA→SA | A |  |
| 906 | `NhMpRQxoT` | NFP | – | ✓ | – | ✓ | GA→SA | Xoay 180° |  |
| 907 | `NhMpRQloT` | NFP | – | ✓ | – | ✓ | GA→SA | Lệch hàng |  |
| 908 | `NhMpRQyoT` | NFP | – | ✓ | – | ✓ | GA→SA | Lai A+B |  |
| 909 | `NhMpRQsoT` | NFP | – | ✓ | – | ✓ | GA→SA | Song song |  |
| 910 | `NhMpRQbaT` | NFP | – | ✓ | – | ✓ | GA→SA | B + A |  |
| 911 | `NhMpRQbxT` | NFP | – | ✓ | – | ✓ | GA→SA | B + Xoay 180° |  |
| 912 | `NhMpRQblT` | NFP | – | ✓ | – | ✓ | GA→SA | B + Lệch hàng |  |
| 913 | `NhMpRQbyT` | NFP | – | ✓ | – | ✓ | GA→SA | B + Lai A+B |  |
| 914 | `NhMpRQbsT` | NFP | – | ✓ | – | ✓ | GA→SA | B + Song song |  |
| 915 | `NhMpRQaxT` | NFP | – | ✓ | – | ✓ | GA→SA | A + Xoay 180° | `NhMpRQxoT` |
| 916 | `NhMpRQalT` | NFP | – | ✓ | – | ✓ | GA→SA | A + Lệch hàng | `NhMpRQloT` |
| 917 | `NhMpRQayT` | NFP | – | ✓ | – | ✓ | GA→SA | A + Lai A+B |  |
| 918 | `NhMpRQasT` | NFP | – | ✓ | – | ✓ | GA→SA | A + Song song |  |
| 919 | `NhMpRQxlT` | NFP | – | ✓ | – | ✓ | GA→SA | Xoay 180° + Lệch hàng |  |
| 920 | `NhMpRQxyT` | NFP | – | ✓ | – | ✓ | GA→SA | Xoay 180° + Lai A+B |  |
| 921 | `NhMpRQxsT` | NFP | – | ✓ | – | ✓ | GA→SA | Xoay 180° + Song song |  |
| 922 | `NhMpRQlyT` | NFP | – | ✓ | – | ✓ | GA→SA | Lệch hàng + Lai A+B |  |
| 923 | `NhMpRQlsT` | NFP | – | ✓ | – | ✓ | GA→SA | Lệch hàng + Song song |  |
| 924 | `NhMpRQysT` | NFP | – | ✓ | – | ✓ | GA→SA | Lai A+B + Song song |  |
| 925 | `NhMprXboT` | NFP | – | ✓ | – | – | Không | B |  |
| 926 | `NhMprXaoT` | NFP | – | ✓ | – | – | Không | A |  |
| 927 | `NhMprXxoT` | NFP | – | ✓ | – | – | Không | Xoay 180° |  |
| 928 | `NhMprXloT` | NFP | – | ✓ | – | – | Không | Lệch hàng |  |
| 929 | `NhMprXyoT` | NFP | – | ✓ | – | – | Không | Lai A+B |  |
| 930 | `NhMprXsoT` | NFP | – | ✓ | – | – | Không | Song song |  |
| 931 | `NhMprXbaT` | NFP | – | ✓ | – | – | Không | B + A |  |
| 932 | `NhMprXbxT` | NFP | – | ✓ | – | – | Không | B + Xoay 180° |  |
| 933 | `NhMprXblT` | NFP | – | ✓ | – | – | Không | B + Lệch hàng |  |
| 934 | `NhMprXbyT` | NFP | – | ✓ | – | – | Không | B + Lai A+B |  |
| 935 | `NhMprXbsT` | NFP | – | ✓ | – | – | Không | B + Song song |  |
| 936 | `NhMprXaxT` | NFP | – | ✓ | – | – | Không | A + Xoay 180° | `NhMprXxoT` |
| 937 | `NhMprXalT` | NFP | – | ✓ | – | – | Không | A + Lệch hàng | `NhMprXloT` |
| 938 | `NhMprXayT` | NFP | – | ✓ | – | – | Không | A + Lai A+B |  |
| 939 | `NhMprXasT` | NFP | – | ✓ | – | – | Không | A + Song song |  |
| 940 | `NhMprXxlT` | NFP | – | ✓ | – | – | Không | Xoay 180° + Lệch hàng |  |
| 941 | `NhMprXxyT` | NFP | – | ✓ | – | – | Không | Xoay 180° + Lai A+B |  |
| 942 | `NhMprXxsT` | NFP | – | ✓ | – | – | Không | Xoay 180° + Song song |  |
| 943 | `NhMprXlyT` | NFP | – | ✓ | – | – | Không | Lệch hàng + Lai A+B |  |
| 944 | `NhMprXlsT` | NFP | – | ✓ | – | – | Không | Lệch hàng + Song song |  |
| 945 | `NhMprXysT` | NFP | – | ✓ | – | – | Không | Lai A+B + Song song |  |
| 946 | `NhMprGboT` | NFP | – | ✓ | – | – | GA | B | `NhMPrGboT` |
| 947 | `NhMprGaoT` | NFP | – | ✓ | – | – | GA | A |  |
| 948 | `NhMprGxoT` | NFP | – | ✓ | – | – | GA | Xoay 180° |  |
| 949 | `NhMprGloT` | NFP | – | ✓ | – | – | GA | Lệch hàng |  |
| 950 | `NhMprGyoT` | NFP | – | ✓ | – | – | GA | Lai A+B |  |
| 951 | `NhMprGsoT` | NFP | – | ✓ | – | – | GA | Song song |  |
| 952 | `NhMprGbaT` | NFP | – | ✓ | – | – | GA | B + A |  |
| 953 | `NhMprGbxT` | NFP | – | ✓ | – | – | GA | B + Xoay 180° |  |
| 954 | `NhMprGblT` | NFP | – | ✓ | – | – | GA | B + Lệch hàng |  |
| 955 | `NhMprGbyT` | NFP | – | ✓ | – | – | GA | B + Lai A+B |  |
| 956 | `NhMprGbsT` | NFP | – | ✓ | – | – | GA | B + Song song |  |
| 957 | `NhMprGaxT` | NFP | – | ✓ | – | – | GA | A + Xoay 180° | `NhMprGxoT` |
| 958 | `NhMprGalT` | NFP | – | ✓ | – | – | GA | A + Lệch hàng | `NhMprGloT` |
| 959 | `NhMprGayT` | NFP | – | ✓ | – | – | GA | A + Lai A+B |  |
| 960 | `NhMprGasT` | NFP | – | ✓ | – | – | GA | A + Song song |  |
| 961 | `NhMprGxlT` | NFP | – | ✓ | – | – | GA | Xoay 180° + Lệch hàng |  |
| 962 | `NhMprGxyT` | NFP | – | ✓ | – | – | GA | Xoay 180° + Lai A+B |  |
| 963 | `NhMprGxsT` | NFP | – | ✓ | – | – | GA | Xoay 180° + Song song |  |
| 964 | `NhMprGlyT` | NFP | – | ✓ | – | – | GA | Lệch hàng + Lai A+B |  |
| 965 | `NhMprGlsT` | NFP | – | ✓ | – | – | GA | Lệch hàng + Song song |  |
| 966 | `NhMprGysT` | NFP | – | ✓ | – | – | GA | Lai A+B + Song song |  |
| 967 | `NhMprSboT` | NFP | – | ✓ | – | – | SA | B | `NhMPrSboT` |
| 968 | `NhMprSaoT` | NFP | – | ✓ | – | – | SA | A |  |
| 969 | `NhMprSxoT` | NFP | – | ✓ | – | – | SA | Xoay 180° |  |
| 970 | `NhMprSloT` | NFP | – | ✓ | – | – | SA | Lệch hàng |  |
| 971 | `NhMprSyoT` | NFP | – | ✓ | – | – | SA | Lai A+B |  |
| 972 | `NhMprSsoT` | NFP | – | ✓ | – | – | SA | Song song |  |
| 973 | `NhMprSbaT` | NFP | – | ✓ | – | – | SA | B + A |  |
| 974 | `NhMprSbxT` | NFP | – | ✓ | – | – | SA | B + Xoay 180° |  |
| 975 | `NhMprSblT` | NFP | – | ✓ | – | – | SA | B + Lệch hàng |  |
| 976 | `NhMprSbyT` | NFP | – | ✓ | – | – | SA | B + Lai A+B |  |
| 977 | `NhMprSbsT` | NFP | – | ✓ | – | – | SA | B + Song song |  |
| 978 | `NhMprSaxT` | NFP | – | ✓ | – | – | SA | A + Xoay 180° | `NhMprSxoT` |
| 979 | `NhMprSalT` | NFP | – | ✓ | – | – | SA | A + Lệch hàng | `NhMprSloT` |
| 980 | `NhMprSayT` | NFP | – | ✓ | – | – | SA | A + Lai A+B |  |
| 981 | `NhMprSasT` | NFP | – | ✓ | – | – | SA | A + Song song |  |
| 982 | `NhMprSxlT` | NFP | – | ✓ | – | – | SA | Xoay 180° + Lệch hàng |  |
| 983 | `NhMprSxyT` | NFP | – | ✓ | – | – | SA | Xoay 180° + Lai A+B |  |
| 984 | `NhMprSxsT` | NFP | – | ✓ | – | – | SA | Xoay 180° + Song song |  |
| 985 | `NhMprSlyT` | NFP | – | ✓ | – | – | SA | Lệch hàng + Lai A+B |  |
| 986 | `NhMprSlsT` | NFP | – | ✓ | – | – | SA | Lệch hàng + Song song |  |
| 987 | `NhMprSysT` | NFP | – | ✓ | – | – | SA | Lai A+B + Song song |  |
| 988 | `NhMprQboT` | NFP | – | ✓ | – | – | GA→SA | B | `NhMPrQboT` |
| 989 | `NhMprQaoT` | NFP | – | ✓ | – | – | GA→SA | A |  |
| 990 | `NhMprQxoT` | NFP | – | ✓ | – | – | GA→SA | Xoay 180° |  |
| 991 | `NhMprQloT` | NFP | – | ✓ | – | – | GA→SA | Lệch hàng |  |
| 992 | `NhMprQyoT` | NFP | – | ✓ | – | – | GA→SA | Lai A+B |  |
| 993 | `NhMprQsoT` | NFP | – | ✓ | – | – | GA→SA | Song song |  |
| 994 | `NhMprQbaT` | NFP | – | ✓ | – | – | GA→SA | B + A |  |
| 995 | `NhMprQbxT` | NFP | – | ✓ | – | – | GA→SA | B + Xoay 180° |  |
| 996 | `NhMprQblT` | NFP | – | ✓ | – | – | GA→SA | B + Lệch hàng |  |
| 997 | `NhMprQbyT` | NFP | – | ✓ | – | – | GA→SA | B + Lai A+B |  |
| 998 | `NhMprQbsT` | NFP | – | ✓ | – | – | GA→SA | B + Song song |  |
| 999 | `NhMprQaxT` | NFP | – | ✓ | – | – | GA→SA | A + Xoay 180° | `NhMprQxoT` |
| 1000 | `NhMprQalT` | NFP | – | ✓ | – | – | GA→SA | A + Lệch hàng | `NhMprQloT` |
| 1001 | `NhMprQayT` | NFP | – | ✓ | – | – | GA→SA | A + Lai A+B |  |
| 1002 | `NhMprQasT` | NFP | – | ✓ | – | – | GA→SA | A + Song song |  |
| 1003 | `NhMprQxlT` | NFP | – | ✓ | – | – | GA→SA | Xoay 180° + Lệch hàng |  |
| 1004 | `NhMprQxyT` | NFP | – | ✓ | – | – | GA→SA | Xoay 180° + Lai A+B |  |
| 1005 | `NhMprQxsT` | NFP | – | ✓ | – | – | GA→SA | Xoay 180° + Song song |  |
| 1006 | `NhMprQlyT` | NFP | – | ✓ | – | – | GA→SA | Lệch hàng + Lai A+B |  |
| 1007 | `NhMprQlsT` | NFP | – | ✓ | – | – | GA→SA | Lệch hàng + Song song |  |
| 1008 | `NhMprQysT` | NFP | – | ✓ | – | – | GA→SA | Lai A+B + Song song |  |
| 1009 | `NhmPRXboT` | NFP | – | – | ✓ | ✓ | Không | B |  |
| 1010 | `NhmPRXaoT` | NFP | – | – | ✓ | ✓ | Không | A |  |
| 1011 | `NhmPRXxoT` | NFP | – | – | ✓ | ✓ | Không | Xoay 180° |  |
| 1012 | `NhmPRXloT` | NFP | – | – | ✓ | ✓ | Không | Lệch hàng |  |
| 1013 | `NhmPRXyoT` | NFP | – | – | ✓ | ✓ | Không | Lai A+B |  |
| 1014 | `NhmPRXsoT` | NFP | – | – | ✓ | ✓ | Không | Song song |  |
| 1015 | `NhmPRXbaT` | NFP | – | – | ✓ | ✓ | Không | B + A |  |
| 1016 | `NhmPRXbxT` | NFP | – | – | ✓ | ✓ | Không | B + Xoay 180° |  |
| 1017 | `NhmPRXblT` | NFP | – | – | ✓ | ✓ | Không | B + Lệch hàng |  |
| 1018 | `NhmPRXbyT` | NFP | – | – | ✓ | ✓ | Không | B + Lai A+B |  |
| 1019 | `NhmPRXbsT` | NFP | – | – | ✓ | ✓ | Không | B + Song song |  |
| 1020 | `NhmPRXaxT` | NFP | – | – | ✓ | ✓ | Không | A + Xoay 180° | `NhmPRXxoT` |
| 1021 | `NhmPRXalT` | NFP | – | – | ✓ | ✓ | Không | A + Lệch hàng | `NhmPRXloT` |
| 1022 | `NhmPRXayT` | NFP | – | – | ✓ | ✓ | Không | A + Lai A+B |  |
| 1023 | `NhmPRXasT` | NFP | – | – | ✓ | ✓ | Không | A + Song song |  |
| 1024 | `NhmPRXxlT` | NFP | – | – | ✓ | ✓ | Không | Xoay 180° + Lệch hàng |  |
| 1025 | `NhmPRXxyT` | NFP | – | – | ✓ | ✓ | Không | Xoay 180° + Lai A+B |  |
| 1026 | `NhmPRXxsT` | NFP | – | – | ✓ | ✓ | Không | Xoay 180° + Song song |  |
| 1027 | `NhmPRXlyT` | NFP | – | – | ✓ | ✓ | Không | Lệch hàng + Lai A+B |  |
| 1028 | `NhmPRXlsT` | NFP | – | – | ✓ | ✓ | Không | Lệch hàng + Song song |  |
| 1029 | `NhmPRXysT` | NFP | – | – | ✓ | ✓ | Không | Lai A+B + Song song |  |
| 1030 | `NhmPRGboT` | NFP | – | – | ✓ | ✓ | GA | B |  |
| 1031 | `NhmPRGaoT` | NFP | – | – | ✓ | ✓ | GA | A |  |
| 1032 | `NhmPRGxoT` | NFP | – | – | ✓ | ✓ | GA | Xoay 180° |  |
| 1033 | `NhmPRGloT` | NFP | – | – | ✓ | ✓ | GA | Lệch hàng |  |
| 1034 | `NhmPRGyoT` | NFP | – | – | ✓ | ✓ | GA | Lai A+B |  |
| 1035 | `NhmPRGsoT` | NFP | – | – | ✓ | ✓ | GA | Song song |  |
| 1036 | `NhmPRGbaT` | NFP | – | – | ✓ | ✓ | GA | B + A |  |
| 1037 | `NhmPRGbxT` | NFP | – | – | ✓ | ✓ | GA | B + Xoay 180° |  |
| 1038 | `NhmPRGblT` | NFP | – | – | ✓ | ✓ | GA | B + Lệch hàng |  |
| 1039 | `NhmPRGbyT` | NFP | – | – | ✓ | ✓ | GA | B + Lai A+B |  |
| 1040 | `NhmPRGbsT` | NFP | – | – | ✓ | ✓ | GA | B + Song song |  |
| 1041 | `NhmPRGaxT` | NFP | – | – | ✓ | ✓ | GA | A + Xoay 180° | `NhmPRGxoT` |
| 1042 | `NhmPRGalT` | NFP | – | – | ✓ | ✓ | GA | A + Lệch hàng | `NhmPRGloT` |
| 1043 | `NhmPRGayT` | NFP | – | – | ✓ | ✓ | GA | A + Lai A+B |  |
| 1044 | `NhmPRGasT` | NFP | – | – | ✓ | ✓ | GA | A + Song song |  |
| 1045 | `NhmPRGxlT` | NFP | – | – | ✓ | ✓ | GA | Xoay 180° + Lệch hàng |  |
| 1046 | `NhmPRGxyT` | NFP | – | – | ✓ | ✓ | GA | Xoay 180° + Lai A+B |  |
| 1047 | `NhmPRGxsT` | NFP | – | – | ✓ | ✓ | GA | Xoay 180° + Song song |  |
| 1048 | `NhmPRGlyT` | NFP | – | – | ✓ | ✓ | GA | Lệch hàng + Lai A+B |  |
| 1049 | `NhmPRGlsT` | NFP | – | – | ✓ | ✓ | GA | Lệch hàng + Song song |  |
| 1050 | `NhmPRGysT` | NFP | – | – | ✓ | ✓ | GA | Lai A+B + Song song |  |
| 1051 | `NhmPRSboT` | NFP | – | – | ✓ | ✓ | SA | B |  |
| 1052 | `NhmPRSaoT` | NFP | – | – | ✓ | ✓ | SA | A |  |
| 1053 | `NhmPRSxoT` | NFP | – | – | ✓ | ✓ | SA | Xoay 180° |  |
| 1054 | `NhmPRSloT` | NFP | – | – | ✓ | ✓ | SA | Lệch hàng |  |
| 1055 | `NhmPRSyoT` | NFP | – | – | ✓ | ✓ | SA | Lai A+B |  |
| 1056 | `NhmPRSsoT` | NFP | – | – | ✓ | ✓ | SA | Song song |  |
| 1057 | `NhmPRSbaT` | NFP | – | – | ✓ | ✓ | SA | B + A |  |
| 1058 | `NhmPRSbxT` | NFP | – | – | ✓ | ✓ | SA | B + Xoay 180° |  |
| 1059 | `NhmPRSblT` | NFP | – | – | ✓ | ✓ | SA | B + Lệch hàng |  |
| 1060 | `NhmPRSbyT` | NFP | – | – | ✓ | ✓ | SA | B + Lai A+B |  |
| 1061 | `NhmPRSbsT` | NFP | – | – | ✓ | ✓ | SA | B + Song song |  |
| 1062 | `NhmPRSaxT` | NFP | – | – | ✓ | ✓ | SA | A + Xoay 180° | `NhmPRSxoT` |
| 1063 | `NhmPRSalT` | NFP | – | – | ✓ | ✓ | SA | A + Lệch hàng | `NhmPRSloT` |
| 1064 | `NhmPRSayT` | NFP | – | – | ✓ | ✓ | SA | A + Lai A+B |  |
| 1065 | `NhmPRSasT` | NFP | – | – | ✓ | ✓ | SA | A + Song song |  |
| 1066 | `NhmPRSxlT` | NFP | – | – | ✓ | ✓ | SA | Xoay 180° + Lệch hàng |  |
| 1067 | `NhmPRSxyT` | NFP | – | – | ✓ | ✓ | SA | Xoay 180° + Lai A+B |  |
| 1068 | `NhmPRSxsT` | NFP | – | – | ✓ | ✓ | SA | Xoay 180° + Song song |  |
| 1069 | `NhmPRSlyT` | NFP | – | – | ✓ | ✓ | SA | Lệch hàng + Lai A+B |  |
| 1070 | `NhmPRSlsT` | NFP | – | – | ✓ | ✓ | SA | Lệch hàng + Song song |  |
| 1071 | `NhmPRSysT` | NFP | – | – | ✓ | ✓ | SA | Lai A+B + Song song |  |
| 1072 | `NhmPRQboT` | NFP | – | – | ✓ | ✓ | GA→SA | B |  |
| 1073 | `NhmPRQaoT` | NFP | – | – | ✓ | ✓ | GA→SA | A |  |
| 1074 | `NhmPRQxoT` | NFP | – | – | ✓ | ✓ | GA→SA | Xoay 180° |  |
| 1075 | `NhmPRQloT` | NFP | – | – | ✓ | ✓ | GA→SA | Lệch hàng |  |
| 1076 | `NhmPRQyoT` | NFP | – | – | ✓ | ✓ | GA→SA | Lai A+B |  |
| 1077 | `NhmPRQsoT` | NFP | – | – | ✓ | ✓ | GA→SA | Song song |  |
| 1078 | `NhmPRQbaT` | NFP | – | – | ✓ | ✓ | GA→SA | B + A |  |
| 1079 | `NhmPRQbxT` | NFP | – | – | ✓ | ✓ | GA→SA | B + Xoay 180° |  |
| 1080 | `NhmPRQblT` | NFP | – | – | ✓ | ✓ | GA→SA | B + Lệch hàng |  |
| 1081 | `NhmPRQbyT` | NFP | – | – | ✓ | ✓ | GA→SA | B + Lai A+B |  |
| 1082 | `NhmPRQbsT` | NFP | – | – | ✓ | ✓ | GA→SA | B + Song song |  |
| 1083 | `NhmPRQaxT` | NFP | – | – | ✓ | ✓ | GA→SA | A + Xoay 180° | `NhmPRQxoT` |
| 1084 | `NhmPRQalT` | NFP | – | – | ✓ | ✓ | GA→SA | A + Lệch hàng | `NhmPRQloT` |
| 1085 | `NhmPRQayT` | NFP | – | – | ✓ | ✓ | GA→SA | A + Lai A+B |  |
| 1086 | `NhmPRQasT` | NFP | – | – | ✓ | ✓ | GA→SA | A + Song song |  |
| 1087 | `NhmPRQxlT` | NFP | – | – | ✓ | ✓ | GA→SA | Xoay 180° + Lệch hàng |  |
| 1088 | `NhmPRQxyT` | NFP | – | – | ✓ | ✓ | GA→SA | Xoay 180° + Lai A+B |  |
| 1089 | `NhmPRQxsT` | NFP | – | – | ✓ | ✓ | GA→SA | Xoay 180° + Song song |  |
| 1090 | `NhmPRQlyT` | NFP | – | – | ✓ | ✓ | GA→SA | Lệch hàng + Lai A+B |  |
| 1091 | `NhmPRQlsT` | NFP | – | – | ✓ | ✓ | GA→SA | Lệch hàng + Song song |  |
| 1092 | `NhmPRQysT` | NFP | – | – | ✓ | ✓ | GA→SA | Lai A+B + Song song |  |
| 1093 | `NhmPrXboT` | NFP | – | – | ✓ | – | Không | B |  |
| 1094 | `NhmPrXaoT` | NFP | – | – | ✓ | – | Không | A |  |
| 1095 | `NhmPrXxoT` | NFP | – | – | ✓ | – | Không | Xoay 180° |  |
| 1096 | `NhmPrXloT` | NFP | – | – | ✓ | – | Không | Lệch hàng |  |
| 1097 | `NhmPrXyoT` | NFP | – | – | ✓ | – | Không | Lai A+B |  |
| 1098 | `NhmPrXsoT` | NFP | – | – | ✓ | – | Không | Song song |  |
| 1099 | `NhmPrXbaT` | NFP | – | – | ✓ | – | Không | B + A |  |
| 1100 | `NhmPrXbxT` | NFP | – | – | ✓ | – | Không | B + Xoay 180° |  |
| 1101 | `NhmPrXblT` | NFP | – | – | ✓ | – | Không | B + Lệch hàng |  |
| 1102 | `NhmPrXbyT` | NFP | – | – | ✓ | – | Không | B + Lai A+B |  |
| 1103 | `NhmPrXbsT` | NFP | – | – | ✓ | – | Không | B + Song song |  |
| 1104 | `NhmPrXaxT` | NFP | – | – | ✓ | – | Không | A + Xoay 180° | `NhmPrXxoT` |
| 1105 | `NhmPrXalT` | NFP | – | – | ✓ | – | Không | A + Lệch hàng | `NhmPrXloT` |
| 1106 | `NhmPrXayT` | NFP | – | – | ✓ | – | Không | A + Lai A+B |  |
| 1107 | `NhmPrXasT` | NFP | – | – | ✓ | – | Không | A + Song song |  |
| 1108 | `NhmPrXxlT` | NFP | – | – | ✓ | – | Không | Xoay 180° + Lệch hàng |  |
| 1109 | `NhmPrXxyT` | NFP | – | – | ✓ | – | Không | Xoay 180° + Lai A+B |  |
| 1110 | `NhmPrXxsT` | NFP | – | – | ✓ | – | Không | Xoay 180° + Song song |  |
| 1111 | `NhmPrXlyT` | NFP | – | – | ✓ | – | Không | Lệch hàng + Lai A+B |  |
| 1112 | `NhmPrXlsT` | NFP | – | – | ✓ | – | Không | Lệch hàng + Song song |  |
| 1113 | `NhmPrXysT` | NFP | – | – | ✓ | – | Không | Lai A+B + Song song |  |
| 1114 | `NhmPrGboT` | NFP | – | – | ✓ | – | GA | B |  |
| 1115 | `NhmPrGaoT` | NFP | – | – | ✓ | – | GA | A |  |
| 1116 | `NhmPrGxoT` | NFP | – | – | ✓ | – | GA | Xoay 180° |  |
| 1117 | `NhmPrGloT` | NFP | – | – | ✓ | – | GA | Lệch hàng |  |
| 1118 | `NhmPrGyoT` | NFP | – | – | ✓ | – | GA | Lai A+B |  |
| 1119 | `NhmPrGsoT` | NFP | – | – | ✓ | – | GA | Song song |  |
| 1120 | `NhmPrGbaT` | NFP | – | – | ✓ | – | GA | B + A |  |
| 1121 | `NhmPrGbxT` | NFP | – | – | ✓ | – | GA | B + Xoay 180° |  |
| 1122 | `NhmPrGblT` | NFP | – | – | ✓ | – | GA | B + Lệch hàng |  |
| 1123 | `NhmPrGbyT` | NFP | – | – | ✓ | – | GA | B + Lai A+B |  |
| 1124 | `NhmPrGbsT` | NFP | – | – | ✓ | – | GA | B + Song song |  |
| 1125 | `NhmPrGaxT` | NFP | – | – | ✓ | – | GA | A + Xoay 180° | `NhmPrGxoT` |
| 1126 | `NhmPrGalT` | NFP | – | – | ✓ | – | GA | A + Lệch hàng | `NhmPrGloT` |
| 1127 | `NhmPrGayT` | NFP | – | – | ✓ | – | GA | A + Lai A+B |  |
| 1128 | `NhmPrGasT` | NFP | – | – | ✓ | – | GA | A + Song song |  |
| 1129 | `NhmPrGxlT` | NFP | – | – | ✓ | – | GA | Xoay 180° + Lệch hàng |  |
| 1130 | `NhmPrGxyT` | NFP | – | – | ✓ | – | GA | Xoay 180° + Lai A+B |  |
| 1131 | `NhmPrGxsT` | NFP | – | – | ✓ | – | GA | Xoay 180° + Song song |  |
| 1132 | `NhmPrGlyT` | NFP | – | – | ✓ | – | GA | Lệch hàng + Lai A+B |  |
| 1133 | `NhmPrGlsT` | NFP | – | – | ✓ | – | GA | Lệch hàng + Song song |  |
| 1134 | `NhmPrGysT` | NFP | – | – | ✓ | – | GA | Lai A+B + Song song |  |
| 1135 | `NhmPrSboT` | NFP | – | – | ✓ | – | SA | B |  |
| 1136 | `NhmPrSaoT` | NFP | – | – | ✓ | – | SA | A |  |
| 1137 | `NhmPrSxoT` | NFP | – | – | ✓ | – | SA | Xoay 180° |  |
| 1138 | `NhmPrSloT` | NFP | – | – | ✓ | – | SA | Lệch hàng |  |
| 1139 | `NhmPrSyoT` | NFP | – | – | ✓ | – | SA | Lai A+B |  |
| 1140 | `NhmPrSsoT` | NFP | – | – | ✓ | – | SA | Song song |  |
| 1141 | `NhmPrSbaT` | NFP | – | – | ✓ | – | SA | B + A |  |
| 1142 | `NhmPrSbxT` | NFP | – | – | ✓ | – | SA | B + Xoay 180° |  |
| 1143 | `NhmPrSblT` | NFP | – | – | ✓ | – | SA | B + Lệch hàng |  |
| 1144 | `NhmPrSbyT` | NFP | – | – | ✓ | – | SA | B + Lai A+B |  |
| 1145 | `NhmPrSbsT` | NFP | – | – | ✓ | – | SA | B + Song song |  |
| 1146 | `NhmPrSaxT` | NFP | – | – | ✓ | – | SA | A + Xoay 180° | `NhmPrSxoT` |
| 1147 | `NhmPrSalT` | NFP | – | – | ✓ | – | SA | A + Lệch hàng | `NhmPrSloT` |
| 1148 | `NhmPrSayT` | NFP | – | – | ✓ | – | SA | A + Lai A+B |  |
| 1149 | `NhmPrSasT` | NFP | – | – | ✓ | – | SA | A + Song song |  |
| 1150 | `NhmPrSxlT` | NFP | – | – | ✓ | – | SA | Xoay 180° + Lệch hàng |  |
| 1151 | `NhmPrSxyT` | NFP | – | – | ✓ | – | SA | Xoay 180° + Lai A+B |  |
| 1152 | `NhmPrSxsT` | NFP | – | – | ✓ | – | SA | Xoay 180° + Song song |  |
| 1153 | `NhmPrSlyT` | NFP | – | – | ✓ | – | SA | Lệch hàng + Lai A+B |  |
| 1154 | `NhmPrSlsT` | NFP | – | – | ✓ | – | SA | Lệch hàng + Song song |  |
| 1155 | `NhmPrSysT` | NFP | – | – | ✓ | – | SA | Lai A+B + Song song |  |
| 1156 | `NhmPrQboT` | NFP | – | – | ✓ | – | GA→SA | B |  |
| 1157 | `NhmPrQaoT` | NFP | – | – | ✓ | – | GA→SA | A |  |
| 1158 | `NhmPrQxoT` | NFP | – | – | ✓ | – | GA→SA | Xoay 180° |  |
| 1159 | `NhmPrQloT` | NFP | – | – | ✓ | – | GA→SA | Lệch hàng |  |
| 1160 | `NhmPrQyoT` | NFP | – | – | ✓ | – | GA→SA | Lai A+B |  |
| 1161 | `NhmPrQsoT` | NFP | – | – | ✓ | – | GA→SA | Song song |  |
| 1162 | `NhmPrQbaT` | NFP | – | – | ✓ | – | GA→SA | B + A |  |
| 1163 | `NhmPrQbxT` | NFP | – | – | ✓ | – | GA→SA | B + Xoay 180° |  |
| 1164 | `NhmPrQblT` | NFP | – | – | ✓ | – | GA→SA | B + Lệch hàng |  |
| 1165 | `NhmPrQbyT` | NFP | – | – | ✓ | – | GA→SA | B + Lai A+B |  |
| 1166 | `NhmPrQbsT` | NFP | – | – | ✓ | – | GA→SA | B + Song song |  |
| 1167 | `NhmPrQaxT` | NFP | – | – | ✓ | – | GA→SA | A + Xoay 180° | `NhmPrQxoT` |
| 1168 | `NhmPrQalT` | NFP | – | – | ✓ | – | GA→SA | A + Lệch hàng | `NhmPrQloT` |
| 1169 | `NhmPrQayT` | NFP | – | – | ✓ | – | GA→SA | A + Lai A+B |  |
| 1170 | `NhmPrQasT` | NFP | – | – | ✓ | – | GA→SA | A + Song song |  |
| 1171 | `NhmPrQxlT` | NFP | – | – | ✓ | – | GA→SA | Xoay 180° + Lệch hàng |  |
| 1172 | `NhmPrQxyT` | NFP | – | – | ✓ | – | GA→SA | Xoay 180° + Lai A+B |  |
| 1173 | `NhmPrQxsT` | NFP | – | – | ✓ | – | GA→SA | Xoay 180° + Song song |  |
| 1174 | `NhmPrQlyT` | NFP | – | – | ✓ | – | GA→SA | Lệch hàng + Lai A+B |  |
| 1175 | `NhmPrQlsT` | NFP | – | – | ✓ | – | GA→SA | Lệch hàng + Song song |  |
| 1176 | `NhmPrQysT` | NFP | – | – | ✓ | – | GA→SA | Lai A+B + Song song |  |
| 1177 | `NhmpRXboT` | NFP | – | – | – | ✓ | Không | B |  |
| 1178 | `NhmpRXaoT` | NFP | – | – | – | ✓ | Không | A |  |
| 1179 | `NhmpRXxoT` | NFP | – | – | – | ✓ | Không | Xoay 180° |  |
| 1180 | `NhmpRXloT` | NFP | – | – | – | ✓ | Không | Lệch hàng |  |
| 1181 | `NhmpRXyoT` | NFP | – | – | – | ✓ | Không | Lai A+B |  |
| 1182 | `NhmpRXsoT` | NFP | – | – | – | ✓ | Không | Song song |  |
| 1183 | `NhmpRXbaT` | NFP | – | – | – | ✓ | Không | B + A |  |
| 1184 | `NhmpRXbxT` | NFP | – | – | – | ✓ | Không | B + Xoay 180° |  |
| 1185 | `NhmpRXblT` | NFP | – | – | – | ✓ | Không | B + Lệch hàng |  |
| 1186 | `NhmpRXbyT` | NFP | – | – | – | ✓ | Không | B + Lai A+B |  |
| 1187 | `NhmpRXbsT` | NFP | – | – | – | ✓ | Không | B + Song song |  |
| 1188 | `NhmpRXaxT` | NFP | – | – | – | ✓ | Không | A + Xoay 180° | `NhmpRXxoT` |
| 1189 | `NhmpRXalT` | NFP | – | – | – | ✓ | Không | A + Lệch hàng | `NhmpRXloT` |
| 1190 | `NhmpRXayT` | NFP | – | – | – | ✓ | Không | A + Lai A+B |  |
| 1191 | `NhmpRXasT` | NFP | – | – | – | ✓ | Không | A + Song song |  |
| 1192 | `NhmpRXxlT` | NFP | – | – | – | ✓ | Không | Xoay 180° + Lệch hàng |  |
| 1193 | `NhmpRXxyT` | NFP | – | – | – | ✓ | Không | Xoay 180° + Lai A+B |  |
| 1194 | `NhmpRXxsT` | NFP | – | – | – | ✓ | Không | Xoay 180° + Song song |  |
| 1195 | `NhmpRXlyT` | NFP | – | – | – | ✓ | Không | Lệch hàng + Lai A+B |  |
| 1196 | `NhmpRXlsT` | NFP | – | – | – | ✓ | Không | Lệch hàng + Song song |  |
| 1197 | `NhmpRXysT` | NFP | – | – | – | ✓ | Không | Lai A+B + Song song |  |
| 1198 | `NhmpRGboT` | NFP | – | – | – | ✓ | GA | B | `NhmPRGboT` |
| 1199 | `NhmpRGaoT` | NFP | – | – | – | ✓ | GA | A |  |
| 1200 | `NhmpRGxoT` | NFP | – | – | – | ✓ | GA | Xoay 180° |  |
| 1201 | `NhmpRGloT` | NFP | – | – | – | ✓ | GA | Lệch hàng |  |
| 1202 | `NhmpRGyoT` | NFP | – | – | – | ✓ | GA | Lai A+B |  |
| 1203 | `NhmpRGsoT` | NFP | – | – | – | ✓ | GA | Song song |  |
| 1204 | `NhmpRGbaT` | NFP | – | – | – | ✓ | GA | B + A |  |
| 1205 | `NhmpRGbxT` | NFP | – | – | – | ✓ | GA | B + Xoay 180° |  |
| 1206 | `NhmpRGblT` | NFP | – | – | – | ✓ | GA | B + Lệch hàng |  |
| 1207 | `NhmpRGbyT` | NFP | – | – | – | ✓ | GA | B + Lai A+B |  |
| 1208 | `NhmpRGbsT` | NFP | – | – | – | ✓ | GA | B + Song song |  |
| 1209 | `NhmpRGaxT` | NFP | – | – | – | ✓ | GA | A + Xoay 180° | `NhmpRGxoT` |
| 1210 | `NhmpRGalT` | NFP | – | – | – | ✓ | GA | A + Lệch hàng | `NhmpRGloT` |
| 1211 | `NhmpRGayT` | NFP | – | – | – | ✓ | GA | A + Lai A+B |  |
| 1212 | `NhmpRGasT` | NFP | – | – | – | ✓ | GA | A + Song song |  |
| 1213 | `NhmpRGxlT` | NFP | – | – | – | ✓ | GA | Xoay 180° + Lệch hàng |  |
| 1214 | `NhmpRGxyT` | NFP | – | – | – | ✓ | GA | Xoay 180° + Lai A+B |  |
| 1215 | `NhmpRGxsT` | NFP | – | – | – | ✓ | GA | Xoay 180° + Song song |  |
| 1216 | `NhmpRGlyT` | NFP | – | – | – | ✓ | GA | Lệch hàng + Lai A+B |  |
| 1217 | `NhmpRGlsT` | NFP | – | – | – | ✓ | GA | Lệch hàng + Song song |  |
| 1218 | `NhmpRGysT` | NFP | – | – | – | ✓ | GA | Lai A+B + Song song |  |
| 1219 | `NhmpRSboT` | NFP | – | – | – | ✓ | SA | B | `NhmPRSboT` |
| 1220 | `NhmpRSaoT` | NFP | – | – | – | ✓ | SA | A |  |
| 1221 | `NhmpRSxoT` | NFP | – | – | – | ✓ | SA | Xoay 180° |  |
| 1222 | `NhmpRSloT` | NFP | – | – | – | ✓ | SA | Lệch hàng |  |
| 1223 | `NhmpRSyoT` | NFP | – | – | – | ✓ | SA | Lai A+B |  |
| 1224 | `NhmpRSsoT` | NFP | – | – | – | ✓ | SA | Song song |  |
| 1225 | `NhmpRSbaT` | NFP | – | – | – | ✓ | SA | B + A |  |
| 1226 | `NhmpRSbxT` | NFP | – | – | – | ✓ | SA | B + Xoay 180° |  |
| 1227 | `NhmpRSblT` | NFP | – | – | – | ✓ | SA | B + Lệch hàng |  |
| 1228 | `NhmpRSbyT` | NFP | – | – | – | ✓ | SA | B + Lai A+B |  |
| 1229 | `NhmpRSbsT` | NFP | – | – | – | ✓ | SA | B + Song song |  |
| 1230 | `NhmpRSaxT` | NFP | – | – | – | ✓ | SA | A + Xoay 180° | `NhmpRSxoT` |
| 1231 | `NhmpRSalT` | NFP | – | – | – | ✓ | SA | A + Lệch hàng | `NhmpRSloT` |
| 1232 | `NhmpRSayT` | NFP | – | – | – | ✓ | SA | A + Lai A+B |  |
| 1233 | `NhmpRSasT` | NFP | – | – | – | ✓ | SA | A + Song song |  |
| 1234 | `NhmpRSxlT` | NFP | – | – | – | ✓ | SA | Xoay 180° + Lệch hàng |  |
| 1235 | `NhmpRSxyT` | NFP | – | – | – | ✓ | SA | Xoay 180° + Lai A+B |  |
| 1236 | `NhmpRSxsT` | NFP | – | – | – | ✓ | SA | Xoay 180° + Song song |  |
| 1237 | `NhmpRSlyT` | NFP | – | – | – | ✓ | SA | Lệch hàng + Lai A+B |  |
| 1238 | `NhmpRSlsT` | NFP | – | – | – | ✓ | SA | Lệch hàng + Song song |  |
| 1239 | `NhmpRSysT` | NFP | – | – | – | ✓ | SA | Lai A+B + Song song |  |
| 1240 | `NhmpRQboT` | NFP | – | – | – | ✓ | GA→SA | B | `NhmPRQboT` |
| 1241 | `NhmpRQaoT` | NFP | – | – | – | ✓ | GA→SA | A |  |
| 1242 | `NhmpRQxoT` | NFP | – | – | – | ✓ | GA→SA | Xoay 180° |  |
| 1243 | `NhmpRQloT` | NFP | – | – | – | ✓ | GA→SA | Lệch hàng |  |
| 1244 | `NhmpRQyoT` | NFP | – | – | – | ✓ | GA→SA | Lai A+B |  |
| 1245 | `NhmpRQsoT` | NFP | – | – | – | ✓ | GA→SA | Song song |  |
| 1246 | `NhmpRQbaT` | NFP | – | – | – | ✓ | GA→SA | B + A |  |
| 1247 | `NhmpRQbxT` | NFP | – | – | – | ✓ | GA→SA | B + Xoay 180° |  |
| 1248 | `NhmpRQblT` | NFP | – | – | – | ✓ | GA→SA | B + Lệch hàng |  |
| 1249 | `NhmpRQbyT` | NFP | – | – | – | ✓ | GA→SA | B + Lai A+B |  |
| 1250 | `NhmpRQbsT` | NFP | – | – | – | ✓ | GA→SA | B + Song song |  |
| 1251 | `NhmpRQaxT` | NFP | – | – | – | ✓ | GA→SA | A + Xoay 180° | `NhmpRQxoT` |
| 1252 | `NhmpRQalT` | NFP | – | – | – | ✓ | GA→SA | A + Lệch hàng | `NhmpRQloT` |
| 1253 | `NhmpRQayT` | NFP | – | – | – | ✓ | GA→SA | A + Lai A+B |  |
| 1254 | `NhmpRQasT` | NFP | – | – | – | ✓ | GA→SA | A + Song song |  |
| 1255 | `NhmpRQxlT` | NFP | – | – | – | ✓ | GA→SA | Xoay 180° + Lệch hàng |  |
| 1256 | `NhmpRQxyT` | NFP | – | – | – | ✓ | GA→SA | Xoay 180° + Lai A+B |  |
| 1257 | `NhmpRQxsT` | NFP | – | – | – | ✓ | GA→SA | Xoay 180° + Song song |  |
| 1258 | `NhmpRQlyT` | NFP | – | – | – | ✓ | GA→SA | Lệch hàng + Lai A+B |  |
| 1259 | `NhmpRQlsT` | NFP | – | – | – | ✓ | GA→SA | Lệch hàng + Song song |  |
| 1260 | `NhmpRQysT` | NFP | – | – | – | ✓ | GA→SA | Lai A+B + Song song |  |
| 1261 | `NhmprXboT` | NFP | – | – | – | – | Không | B |  |
| 1262 | `NhmprXaoT` | NFP | – | – | – | – | Không | A |  |
| 1263 | `NhmprXxoT` | NFP | – | – | – | – | Không | Xoay 180° |  |
| 1264 | `NhmprXloT` | NFP | – | – | – | – | Không | Lệch hàng |  |
| 1265 | `NhmprXyoT` | NFP | – | – | – | – | Không | Lai A+B |  |
| 1266 | `NhmprXsoT` | NFP | – | – | – | – | Không | Song song |  |
| 1267 | `NhmprXbaT` | NFP | – | – | – | – | Không | B + A |  |
| 1268 | `NhmprXbxT` | NFP | – | – | – | – | Không | B + Xoay 180° |  |
| 1269 | `NhmprXblT` | NFP | – | – | – | – | Không | B + Lệch hàng |  |
| 1270 | `NhmprXbyT` | NFP | – | – | – | – | Không | B + Lai A+B |  |
| 1271 | `NhmprXbsT` | NFP | – | – | – | – | Không | B + Song song |  |
| 1272 | `NhmprXaxT` | NFP | – | – | – | – | Không | A + Xoay 180° | `NhmprXxoT` |
| 1273 | `NhmprXalT` | NFP | – | – | – | – | Không | A + Lệch hàng | `NhmprXloT` |
| 1274 | `NhmprXayT` | NFP | – | – | – | – | Không | A + Lai A+B |  |
| 1275 | `NhmprXasT` | NFP | – | – | – | – | Không | A + Song song |  |
| 1276 | `NhmprXxlT` | NFP | – | – | – | – | Không | Xoay 180° + Lệch hàng |  |
| 1277 | `NhmprXxyT` | NFP | – | – | – | – | Không | Xoay 180° + Lai A+B |  |
| 1278 | `NhmprXxsT` | NFP | – | – | – | – | Không | Xoay 180° + Song song |  |
| 1279 | `NhmprXlyT` | NFP | – | – | – | – | Không | Lệch hàng + Lai A+B |  |
| 1280 | `NhmprXlsT` | NFP | – | – | – | – | Không | Lệch hàng + Song song |  |
| 1281 | `NhmprXysT` | NFP | – | – | – | – | Không | Lai A+B + Song song |  |
| 1282 | `NhmprGboT` | NFP | – | – | – | – | GA | B | `NhmPrGboT` |
| 1283 | `NhmprGaoT` | NFP | – | – | – | – | GA | A |  |
| 1284 | `NhmprGxoT` | NFP | – | – | – | – | GA | Xoay 180° |  |
| 1285 | `NhmprGloT` | NFP | – | – | – | – | GA | Lệch hàng |  |
| 1286 | `NhmprGyoT` | NFP | – | – | – | – | GA | Lai A+B |  |
| 1287 | `NhmprGsoT` | NFP | – | – | – | – | GA | Song song |  |
| 1288 | `NhmprGbaT` | NFP | – | – | – | – | GA | B + A |  |
| 1289 | `NhmprGbxT` | NFP | – | – | – | – | GA | B + Xoay 180° |  |
| 1290 | `NhmprGblT` | NFP | – | – | – | – | GA | B + Lệch hàng |  |
| 1291 | `NhmprGbyT` | NFP | – | – | – | – | GA | B + Lai A+B |  |
| 1292 | `NhmprGbsT` | NFP | – | – | – | – | GA | B + Song song |  |
| 1293 | `NhmprGaxT` | NFP | – | – | – | – | GA | A + Xoay 180° | `NhmprGxoT` |
| 1294 | `NhmprGalT` | NFP | – | – | – | – | GA | A + Lệch hàng | `NhmprGloT` |
| 1295 | `NhmprGayT` | NFP | – | – | – | – | GA | A + Lai A+B |  |
| 1296 | `NhmprGasT` | NFP | – | – | – | – | GA | A + Song song |  |
| 1297 | `NhmprGxlT` | NFP | – | – | – | – | GA | Xoay 180° + Lệch hàng |  |
| 1298 | `NhmprGxyT` | NFP | – | – | – | – | GA | Xoay 180° + Lai A+B |  |
| 1299 | `NhmprGxsT` | NFP | – | – | – | – | GA | Xoay 180° + Song song |  |
| 1300 | `NhmprGlyT` | NFP | – | – | – | – | GA | Lệch hàng + Lai A+B |  |
| 1301 | `NhmprGlsT` | NFP | – | – | – | – | GA | Lệch hàng + Song song |  |
| 1302 | `NhmprGysT` | NFP | – | – | – | – | GA | Lai A+B + Song song |  |
| 1303 | `NhmprSboT` | NFP | – | – | – | – | SA | B | `NhmPrSboT` |
| 1304 | `NhmprSaoT` | NFP | – | – | – | – | SA | A |  |
| 1305 | `NhmprSxoT` | NFP | – | – | – | – | SA | Xoay 180° |  |
| 1306 | `NhmprSloT` | NFP | – | – | – | – | SA | Lệch hàng |  |
| 1307 | `NhmprSyoT` | NFP | – | – | – | – | SA | Lai A+B |  |
| 1308 | `NhmprSsoT` | NFP | – | – | – | – | SA | Song song |  |
| 1309 | `NhmprSbaT` | NFP | – | – | – | – | SA | B + A |  |
| 1310 | `NhmprSbxT` | NFP | – | – | – | – | SA | B + Xoay 180° |  |
| 1311 | `NhmprSblT` | NFP | – | – | – | – | SA | B + Lệch hàng |  |
| 1312 | `NhmprSbyT` | NFP | – | – | – | – | SA | B + Lai A+B |  |
| 1313 | `NhmprSbsT` | NFP | – | – | – | – | SA | B + Song song |  |
| 1314 | `NhmprSaxT` | NFP | – | – | – | – | SA | A + Xoay 180° | `NhmprSxoT` |
| 1315 | `NhmprSalT` | NFP | – | – | – | – | SA | A + Lệch hàng | `NhmprSloT` |
| 1316 | `NhmprSayT` | NFP | – | – | – | – | SA | A + Lai A+B |  |
| 1317 | `NhmprSasT` | NFP | – | – | – | – | SA | A + Song song |  |
| 1318 | `NhmprSxlT` | NFP | – | – | – | – | SA | Xoay 180° + Lệch hàng |  |
| 1319 | `NhmprSxyT` | NFP | – | – | – | – | SA | Xoay 180° + Lai A+B |  |
| 1320 | `NhmprSxsT` | NFP | – | – | – | – | SA | Xoay 180° + Song song |  |
| 1321 | `NhmprSlyT` | NFP | – | – | – | – | SA | Lệch hàng + Lai A+B |  |
| 1322 | `NhmprSlsT` | NFP | – | – | – | – | SA | Lệch hàng + Song song |  |
| 1323 | `NhmprSysT` | NFP | – | – | – | – | SA | Lai A+B + Song song |  |
| 1324 | `NhmprQboT` | NFP | – | – | – | – | GA→SA | B | `NhmPrQboT` |
| 1325 | `NhmprQaoT` | NFP | – | – | – | – | GA→SA | A |  |
| 1326 | `NhmprQxoT` | NFP | – | – | – | – | GA→SA | Xoay 180° |  |
| 1327 | `NhmprQloT` | NFP | – | – | – | – | GA→SA | Lệch hàng |  |
| 1328 | `NhmprQyoT` | NFP | – | – | – | – | GA→SA | Lai A+B |  |
| 1329 | `NhmprQsoT` | NFP | – | – | – | – | GA→SA | Song song |  |
| 1330 | `NhmprQbaT` | NFP | – | – | – | – | GA→SA | B + A |  |
| 1331 | `NhmprQbxT` | NFP | – | – | – | – | GA→SA | B + Xoay 180° |  |
| 1332 | `NhmprQblT` | NFP | – | – | – | – | GA→SA | B + Lệch hàng |  |
| 1333 | `NhmprQbyT` | NFP | – | – | – | – | GA→SA | B + Lai A+B |  |
| 1334 | `NhmprQbsT` | NFP | – | – | – | – | GA→SA | B + Song song |  |
| 1335 | `NhmprQaxT` | NFP | – | – | – | – | GA→SA | A + Xoay 180° | `NhmprQxoT` |
| 1336 | `NhmprQalT` | NFP | – | – | – | – | GA→SA | A + Lệch hàng | `NhmprQloT` |
| 1337 | `NhmprQayT` | NFP | – | – | – | – | GA→SA | A + Lai A+B |  |
| 1338 | `NhmprQasT` | NFP | – | – | – | – | GA→SA | A + Song song |  |
| 1339 | `NhmprQxlT` | NFP | – | – | – | – | GA→SA | Xoay 180° + Lệch hàng |  |
| 1340 | `NhmprQxyT` | NFP | – | – | – | – | GA→SA | Xoay 180° + Lai A+B |  |
| 1341 | `NhmprQxsT` | NFP | – | – | – | – | GA→SA | Xoay 180° + Song song |  |
| 1342 | `NhmprQlyT` | NFP | – | – | – | – | GA→SA | Lệch hàng + Lai A+B |  |
| 1343 | `NhmprQlsT` | NFP | – | – | – | – | GA→SA | Lệch hàng + Song song |  |
| 1344 | `NhmprQysT` | NFP | – | – | – | – | GA→SA | Lai A+B + Song song |  |
| 1345 | `BHMPRXboT` | BLF | ✓ | ✓ | ✓ | ✓ | Không | B |  |
| 1346 | `BHMPRXaoT` | BLF | ✓ | ✓ | ✓ | ✓ | Không | A |  |
| 1347 | `BHMPRXxoT` | BLF | ✓ | ✓ | ✓ | ✓ | Không | Xoay 180° |  |
| 1348 | `BHMPRXloT` | BLF | ✓ | ✓ | ✓ | ✓ | Không | Lệch hàng |  |
| 1349 | `BHMPRXyoT` | BLF | ✓ | ✓ | ✓ | ✓ | Không | Lai A+B |  |
| 1350 | `BHMPRXsoT` | BLF | ✓ | ✓ | ✓ | ✓ | Không | Song song |  |
| 1351 | `BHMPRXbaT` | BLF | ✓ | ✓ | ✓ | ✓ | Không | B + A |  |
| 1352 | `BHMPRXbxT` | BLF | ✓ | ✓ | ✓ | ✓ | Không | B + Xoay 180° |  |
| 1353 | `BHMPRXblT` | BLF | ✓ | ✓ | ✓ | ✓ | Không | B + Lệch hàng |  |
| 1354 | `BHMPRXbyT` | BLF | ✓ | ✓ | ✓ | ✓ | Không | B + Lai A+B |  |
| 1355 | `BHMPRXbsT` | BLF | ✓ | ✓ | ✓ | ✓ | Không | B + Song song |  |
| 1356 | `BHMPRXaxT` | BLF | ✓ | ✓ | ✓ | ✓ | Không | A + Xoay 180° | `BHMPRXxoT` |
| 1357 | `BHMPRXalT` | BLF | ✓ | ✓ | ✓ | ✓ | Không | A + Lệch hàng | `BHMPRXloT` |
| 1358 | `BHMPRXayT` | BLF | ✓ | ✓ | ✓ | ✓ | Không | A + Lai A+B |  |
| 1359 | `BHMPRXasT` | BLF | ✓ | ✓ | ✓ | ✓ | Không | A + Song song |  |
| 1360 | `BHMPRXxlT` | BLF | ✓ | ✓ | ✓ | ✓ | Không | Xoay 180° + Lệch hàng |  |
| 1361 | `BHMPRXxyT` | BLF | ✓ | ✓ | ✓ | ✓ | Không | Xoay 180° + Lai A+B |  |
| 1362 | `BHMPRXxsT` | BLF | ✓ | ✓ | ✓ | ✓ | Không | Xoay 180° + Song song |  |
| 1363 | `BHMPRXlyT` | BLF | ✓ | ✓ | ✓ | ✓ | Không | Lệch hàng + Lai A+B |  |
| 1364 | `BHMPRXlsT` | BLF | ✓ | ✓ | ✓ | ✓ | Không | Lệch hàng + Song song |  |
| 1365 | `BHMPRXysT` | BLF | ✓ | ✓ | ✓ | ✓ | Không | Lai A+B + Song song |  |
| 1366 | `BHMPRGboT` | BLF | ✓ | ✓ | ✓ | ✓ | GA | B |  |
| 1367 | `BHMPRGaoT` | BLF | ✓ | ✓ | ✓ | ✓ | GA | A |  |
| 1368 | `BHMPRGxoT` | BLF | ✓ | ✓ | ✓ | ✓ | GA | Xoay 180° |  |
| 1369 | `BHMPRGloT` | BLF | ✓ | ✓ | ✓ | ✓ | GA | Lệch hàng |  |
| 1370 | `BHMPRGyoT` | BLF | ✓ | ✓ | ✓ | ✓ | GA | Lai A+B |  |
| 1371 | `BHMPRGsoT` | BLF | ✓ | ✓ | ✓ | ✓ | GA | Song song |  |
| 1372 | `BHMPRGbaT` | BLF | ✓ | ✓ | ✓ | ✓ | GA | B + A |  |
| 1373 | `BHMPRGbxT` | BLF | ✓ | ✓ | ✓ | ✓ | GA | B + Xoay 180° |  |
| 1374 | `BHMPRGblT` | BLF | ✓ | ✓ | ✓ | ✓ | GA | B + Lệch hàng |  |
| 1375 | `BHMPRGbyT` | BLF | ✓ | ✓ | ✓ | ✓ | GA | B + Lai A+B |  |
| 1376 | `BHMPRGbsT` | BLF | ✓ | ✓ | ✓ | ✓ | GA | B + Song song |  |
| 1377 | `BHMPRGaxT` | BLF | ✓ | ✓ | ✓ | ✓ | GA | A + Xoay 180° | `BHMPRGxoT` |
| 1378 | `BHMPRGalT` | BLF | ✓ | ✓ | ✓ | ✓ | GA | A + Lệch hàng | `BHMPRGloT` |
| 1379 | `BHMPRGayT` | BLF | ✓ | ✓ | ✓ | ✓ | GA | A + Lai A+B |  |
| 1380 | `BHMPRGasT` | BLF | ✓ | ✓ | ✓ | ✓ | GA | A + Song song |  |
| 1381 | `BHMPRGxlT` | BLF | ✓ | ✓ | ✓ | ✓ | GA | Xoay 180° + Lệch hàng |  |
| 1382 | `BHMPRGxyT` | BLF | ✓ | ✓ | ✓ | ✓ | GA | Xoay 180° + Lai A+B |  |
| 1383 | `BHMPRGxsT` | BLF | ✓ | ✓ | ✓ | ✓ | GA | Xoay 180° + Song song |  |
| 1384 | `BHMPRGlyT` | BLF | ✓ | ✓ | ✓ | ✓ | GA | Lệch hàng + Lai A+B |  |
| 1385 | `BHMPRGlsT` | BLF | ✓ | ✓ | ✓ | ✓ | GA | Lệch hàng + Song song |  |
| 1386 | `BHMPRGysT` | BLF | ✓ | ✓ | ✓ | ✓ | GA | Lai A+B + Song song |  |
| 1387 | `BHMPRSboT` | BLF | ✓ | ✓ | ✓ | ✓ | SA | B |  |
| 1388 | `BHMPRSaoT` | BLF | ✓ | ✓ | ✓ | ✓ | SA | A |  |
| 1389 | `BHMPRSxoT` | BLF | ✓ | ✓ | ✓ | ✓ | SA | Xoay 180° |  |
| 1390 | `BHMPRSloT` | BLF | ✓ | ✓ | ✓ | ✓ | SA | Lệch hàng |  |
| 1391 | `BHMPRSyoT` | BLF | ✓ | ✓ | ✓ | ✓ | SA | Lai A+B |  |
| 1392 | `BHMPRSsoT` | BLF | ✓ | ✓ | ✓ | ✓ | SA | Song song |  |
| 1393 | `BHMPRSbaT` | BLF | ✓ | ✓ | ✓ | ✓ | SA | B + A |  |
| 1394 | `BHMPRSbxT` | BLF | ✓ | ✓ | ✓ | ✓ | SA | B + Xoay 180° |  |
| 1395 | `BHMPRSblT` | BLF | ✓ | ✓ | ✓ | ✓ | SA | B + Lệch hàng |  |
| 1396 | `BHMPRSbyT` | BLF | ✓ | ✓ | ✓ | ✓ | SA | B + Lai A+B |  |
| 1397 | `BHMPRSbsT` | BLF | ✓ | ✓ | ✓ | ✓ | SA | B + Song song |  |
| 1398 | `BHMPRSaxT` | BLF | ✓ | ✓ | ✓ | ✓ | SA | A + Xoay 180° | `BHMPRSxoT` |
| 1399 | `BHMPRSalT` | BLF | ✓ | ✓ | ✓ | ✓ | SA | A + Lệch hàng | `BHMPRSloT` |
| 1400 | `BHMPRSayT` | BLF | ✓ | ✓ | ✓ | ✓ | SA | A + Lai A+B |  |
| 1401 | `BHMPRSasT` | BLF | ✓ | ✓ | ✓ | ✓ | SA | A + Song song |  |
| 1402 | `BHMPRSxlT` | BLF | ✓ | ✓ | ✓ | ✓ | SA | Xoay 180° + Lệch hàng |  |
| 1403 | `BHMPRSxyT` | BLF | ✓ | ✓ | ✓ | ✓ | SA | Xoay 180° + Lai A+B |  |
| 1404 | `BHMPRSxsT` | BLF | ✓ | ✓ | ✓ | ✓ | SA | Xoay 180° + Song song |  |
| 1405 | `BHMPRSlyT` | BLF | ✓ | ✓ | ✓ | ✓ | SA | Lệch hàng + Lai A+B |  |
| 1406 | `BHMPRSlsT` | BLF | ✓ | ✓ | ✓ | ✓ | SA | Lệch hàng + Song song |  |
| 1407 | `BHMPRSysT` | BLF | ✓ | ✓ | ✓ | ✓ | SA | Lai A+B + Song song |  |
| 1408 | `BHMPRQboT` | BLF | ✓ | ✓ | ✓ | ✓ | GA→SA | B |  |
| 1409 | `BHMPRQaoT` | BLF | ✓ | ✓ | ✓ | ✓ | GA→SA | A |  |
| 1410 | `BHMPRQxoT` | BLF | ✓ | ✓ | ✓ | ✓ | GA→SA | Xoay 180° |  |
| 1411 | `BHMPRQloT` | BLF | ✓ | ✓ | ✓ | ✓ | GA→SA | Lệch hàng |  |
| 1412 | `BHMPRQyoT` | BLF | ✓ | ✓ | ✓ | ✓ | GA→SA | Lai A+B |  |
| 1413 | `BHMPRQsoT` | BLF | ✓ | ✓ | ✓ | ✓ | GA→SA | Song song |  |
| 1414 | `BHMPRQbaT` | BLF | ✓ | ✓ | ✓ | ✓ | GA→SA | B + A |  |
| 1415 | `BHMPRQbxT` | BLF | ✓ | ✓ | ✓ | ✓ | GA→SA | B + Xoay 180° |  |
| 1416 | `BHMPRQblT` | BLF | ✓ | ✓ | ✓ | ✓ | GA→SA | B + Lệch hàng |  |
| 1417 | `BHMPRQbyT` | BLF | ✓ | ✓ | ✓ | ✓ | GA→SA | B + Lai A+B |  |
| 1418 | `BHMPRQbsT` | BLF | ✓ | ✓ | ✓ | ✓ | GA→SA | B + Song song |  |
| 1419 | `BHMPRQaxT` | BLF | ✓ | ✓ | ✓ | ✓ | GA→SA | A + Xoay 180° | `BHMPRQxoT` |
| 1420 | `BHMPRQalT` | BLF | ✓ | ✓ | ✓ | ✓ | GA→SA | A + Lệch hàng | `BHMPRQloT` |
| 1421 | `BHMPRQayT` | BLF | ✓ | ✓ | ✓ | ✓ | GA→SA | A + Lai A+B |  |
| 1422 | `BHMPRQasT` | BLF | ✓ | ✓ | ✓ | ✓ | GA→SA | A + Song song |  |
| 1423 | `BHMPRQxlT` | BLF | ✓ | ✓ | ✓ | ✓ | GA→SA | Xoay 180° + Lệch hàng |  |
| 1424 | `BHMPRQxyT` | BLF | ✓ | ✓ | ✓ | ✓ | GA→SA | Xoay 180° + Lai A+B |  |
| 1425 | `BHMPRQxsT` | BLF | ✓ | ✓ | ✓ | ✓ | GA→SA | Xoay 180° + Song song |  |
| 1426 | `BHMPRQlyT` | BLF | ✓ | ✓ | ✓ | ✓ | GA→SA | Lệch hàng + Lai A+B |  |
| 1427 | `BHMPRQlsT` | BLF | ✓ | ✓ | ✓ | ✓ | GA→SA | Lệch hàng + Song song |  |
| 1428 | `BHMPRQysT` | BLF | ✓ | ✓ | ✓ | ✓ | GA→SA | Lai A+B + Song song |  |
| 1429 | `BHMPrXboT` | BLF | ✓ | ✓ | ✓ | – | Không | B |  |
| 1430 | `BHMPrXaoT` | BLF | ✓ | ✓ | ✓ | – | Không | A |  |
| 1431 | `BHMPrXxoT` | BLF | ✓ | ✓ | ✓ | – | Không | Xoay 180° |  |
| 1432 | `BHMPrXloT` | BLF | ✓ | ✓ | ✓ | – | Không | Lệch hàng |  |
| 1433 | `BHMPrXyoT` | BLF | ✓ | ✓ | ✓ | – | Không | Lai A+B |  |
| 1434 | `BHMPrXsoT` | BLF | ✓ | ✓ | ✓ | – | Không | Song song |  |
| 1435 | `BHMPrXbaT` | BLF | ✓ | ✓ | ✓ | – | Không | B + A |  |
| 1436 | `BHMPrXbxT` | BLF | ✓ | ✓ | ✓ | – | Không | B + Xoay 180° |  |
| 1437 | `BHMPrXblT` | BLF | ✓ | ✓ | ✓ | – | Không | B + Lệch hàng |  |
| 1438 | `BHMPrXbyT` | BLF | ✓ | ✓ | ✓ | – | Không | B + Lai A+B |  |
| 1439 | `BHMPrXbsT` | BLF | ✓ | ✓ | ✓ | – | Không | B + Song song |  |
| 1440 | `BHMPrXaxT` | BLF | ✓ | ✓ | ✓ | – | Không | A + Xoay 180° | `BHMPrXxoT` |
| 1441 | `BHMPrXalT` | BLF | ✓ | ✓ | ✓ | – | Không | A + Lệch hàng | `BHMPrXloT` |
| 1442 | `BHMPrXayT` | BLF | ✓ | ✓ | ✓ | – | Không | A + Lai A+B |  |
| 1443 | `BHMPrXasT` | BLF | ✓ | ✓ | ✓ | – | Không | A + Song song |  |
| 1444 | `BHMPrXxlT` | BLF | ✓ | ✓ | ✓ | – | Không | Xoay 180° + Lệch hàng |  |
| 1445 | `BHMPrXxyT` | BLF | ✓ | ✓ | ✓ | – | Không | Xoay 180° + Lai A+B |  |
| 1446 | `BHMPrXxsT` | BLF | ✓ | ✓ | ✓ | – | Không | Xoay 180° + Song song |  |
| 1447 | `BHMPrXlyT` | BLF | ✓ | ✓ | ✓ | – | Không | Lệch hàng + Lai A+B |  |
| 1448 | `BHMPrXlsT` | BLF | ✓ | ✓ | ✓ | – | Không | Lệch hàng + Song song |  |
| 1449 | `BHMPrXysT` | BLF | ✓ | ✓ | ✓ | – | Không | Lai A+B + Song song |  |
| 1450 | `BHMPrGboT` | BLF | ✓ | ✓ | ✓ | – | GA | B |  |
| 1451 | `BHMPrGaoT` | BLF | ✓ | ✓ | ✓ | – | GA | A |  |
| 1452 | `BHMPrGxoT` | BLF | ✓ | ✓ | ✓ | – | GA | Xoay 180° |  |
| 1453 | `BHMPrGloT` | BLF | ✓ | ✓ | ✓ | – | GA | Lệch hàng |  |
| 1454 | `BHMPrGyoT` | BLF | ✓ | ✓ | ✓ | – | GA | Lai A+B |  |
| 1455 | `BHMPrGsoT` | BLF | ✓ | ✓ | ✓ | – | GA | Song song |  |
| 1456 | `BHMPrGbaT` | BLF | ✓ | ✓ | ✓ | – | GA | B + A |  |
| 1457 | `BHMPrGbxT` | BLF | ✓ | ✓ | ✓ | – | GA | B + Xoay 180° |  |
| 1458 | `BHMPrGblT` | BLF | ✓ | ✓ | ✓ | – | GA | B + Lệch hàng |  |
| 1459 | `BHMPrGbyT` | BLF | ✓ | ✓ | ✓ | – | GA | B + Lai A+B |  |
| 1460 | `BHMPrGbsT` | BLF | ✓ | ✓ | ✓ | – | GA | B + Song song |  |
| 1461 | `BHMPrGaxT` | BLF | ✓ | ✓ | ✓ | – | GA | A + Xoay 180° | `BHMPrGxoT` |
| 1462 | `BHMPrGalT` | BLF | ✓ | ✓ | ✓ | – | GA | A + Lệch hàng | `BHMPrGloT` |
| 1463 | `BHMPrGayT` | BLF | ✓ | ✓ | ✓ | – | GA | A + Lai A+B |  |
| 1464 | `BHMPrGasT` | BLF | ✓ | ✓ | ✓ | – | GA | A + Song song |  |
| 1465 | `BHMPrGxlT` | BLF | ✓ | ✓ | ✓ | – | GA | Xoay 180° + Lệch hàng |  |
| 1466 | `BHMPrGxyT` | BLF | ✓ | ✓ | ✓ | – | GA | Xoay 180° + Lai A+B |  |
| 1467 | `BHMPrGxsT` | BLF | ✓ | ✓ | ✓ | – | GA | Xoay 180° + Song song |  |
| 1468 | `BHMPrGlyT` | BLF | ✓ | ✓ | ✓ | – | GA | Lệch hàng + Lai A+B |  |
| 1469 | `BHMPrGlsT` | BLF | ✓ | ✓ | ✓ | – | GA | Lệch hàng + Song song |  |
| 1470 | `BHMPrGysT` | BLF | ✓ | ✓ | ✓ | – | GA | Lai A+B + Song song |  |
| 1471 | `BHMPrSboT` | BLF | ✓ | ✓ | ✓ | – | SA | B |  |
| 1472 | `BHMPrSaoT` | BLF | ✓ | ✓ | ✓ | – | SA | A |  |
| 1473 | `BHMPrSxoT` | BLF | ✓ | ✓ | ✓ | – | SA | Xoay 180° |  |
| 1474 | `BHMPrSloT` | BLF | ✓ | ✓ | ✓ | – | SA | Lệch hàng |  |
| 1475 | `BHMPrSyoT` | BLF | ✓ | ✓ | ✓ | – | SA | Lai A+B |  |
| 1476 | `BHMPrSsoT` | BLF | ✓ | ✓ | ✓ | – | SA | Song song |  |
| 1477 | `BHMPrSbaT` | BLF | ✓ | ✓ | ✓ | – | SA | B + A |  |
| 1478 | `BHMPrSbxT` | BLF | ✓ | ✓ | ✓ | – | SA | B + Xoay 180° |  |
| 1479 | `BHMPrSblT` | BLF | ✓ | ✓ | ✓ | – | SA | B + Lệch hàng |  |
| 1480 | `BHMPrSbyT` | BLF | ✓ | ✓ | ✓ | – | SA | B + Lai A+B |  |
| 1481 | `BHMPrSbsT` | BLF | ✓ | ✓ | ✓ | – | SA | B + Song song |  |
| 1482 | `BHMPrSaxT` | BLF | ✓ | ✓ | ✓ | – | SA | A + Xoay 180° | `BHMPrSxoT` |
| 1483 | `BHMPrSalT` | BLF | ✓ | ✓ | ✓ | – | SA | A + Lệch hàng | `BHMPrSloT` |
| 1484 | `BHMPrSayT` | BLF | ✓ | ✓ | ✓ | – | SA | A + Lai A+B |  |
| 1485 | `BHMPrSasT` | BLF | ✓ | ✓ | ✓ | – | SA | A + Song song |  |
| 1486 | `BHMPrSxlT` | BLF | ✓ | ✓ | ✓ | – | SA | Xoay 180° + Lệch hàng |  |
| 1487 | `BHMPrSxyT` | BLF | ✓ | ✓ | ✓ | – | SA | Xoay 180° + Lai A+B |  |
| 1488 | `BHMPrSxsT` | BLF | ✓ | ✓ | ✓ | – | SA | Xoay 180° + Song song |  |
| 1489 | `BHMPrSlyT` | BLF | ✓ | ✓ | ✓ | – | SA | Lệch hàng + Lai A+B |  |
| 1490 | `BHMPrSlsT` | BLF | ✓ | ✓ | ✓ | – | SA | Lệch hàng + Song song |  |
| 1491 | `BHMPrSysT` | BLF | ✓ | ✓ | ✓ | – | SA | Lai A+B + Song song |  |
| 1492 | `BHMPrQboT` | BLF | ✓ | ✓ | ✓ | – | GA→SA | B |  |
| 1493 | `BHMPrQaoT` | BLF | ✓ | ✓ | ✓ | – | GA→SA | A |  |
| 1494 | `BHMPrQxoT` | BLF | ✓ | ✓ | ✓ | – | GA→SA | Xoay 180° |  |
| 1495 | `BHMPrQloT` | BLF | ✓ | ✓ | ✓ | – | GA→SA | Lệch hàng |  |
| 1496 | `BHMPrQyoT` | BLF | ✓ | ✓ | ✓ | – | GA→SA | Lai A+B |  |
| 1497 | `BHMPrQsoT` | BLF | ✓ | ✓ | ✓ | – | GA→SA | Song song |  |
| 1498 | `BHMPrQbaT` | BLF | ✓ | ✓ | ✓ | – | GA→SA | B + A |  |
| 1499 | `BHMPrQbxT` | BLF | ✓ | ✓ | ✓ | – | GA→SA | B + Xoay 180° |  |
| 1500 | `BHMPrQblT` | BLF | ✓ | ✓ | ✓ | – | GA→SA | B + Lệch hàng |  |
| 1501 | `BHMPrQbyT` | BLF | ✓ | ✓ | ✓ | – | GA→SA | B + Lai A+B |  |
| 1502 | `BHMPrQbsT` | BLF | ✓ | ✓ | ✓ | – | GA→SA | B + Song song |  |
| 1503 | `BHMPrQaxT` | BLF | ✓ | ✓ | ✓ | – | GA→SA | A + Xoay 180° | `BHMPrQxoT` |
| 1504 | `BHMPrQalT` | BLF | ✓ | ✓ | ✓ | – | GA→SA | A + Lệch hàng | `BHMPrQloT` |
| 1505 | `BHMPrQayT` | BLF | ✓ | ✓ | ✓ | – | GA→SA | A + Lai A+B |  |
| 1506 | `BHMPrQasT` | BLF | ✓ | ✓ | ✓ | – | GA→SA | A + Song song |  |
| 1507 | `BHMPrQxlT` | BLF | ✓ | ✓ | ✓ | – | GA→SA | Xoay 180° + Lệch hàng |  |
| 1508 | `BHMPrQxyT` | BLF | ✓ | ✓ | ✓ | – | GA→SA | Xoay 180° + Lai A+B |  |
| 1509 | `BHMPrQxsT` | BLF | ✓ | ✓ | ✓ | – | GA→SA | Xoay 180° + Song song |  |
| 1510 | `BHMPrQlyT` | BLF | ✓ | ✓ | ✓ | – | GA→SA | Lệch hàng + Lai A+B |  |
| 1511 | `BHMPrQlsT` | BLF | ✓ | ✓ | ✓ | – | GA→SA | Lệch hàng + Song song |  |
| 1512 | `BHMPrQysT` | BLF | ✓ | ✓ | ✓ | – | GA→SA | Lai A+B + Song song |  |
| 1513 | `BHMpRXboT` | BLF | ✓ | ✓ | – | ✓ | Không | B |  |
| 1514 | `BHMpRXaoT` | BLF | ✓ | ✓ | – | ✓ | Không | A |  |
| 1515 | `BHMpRXxoT` | BLF | ✓ | ✓ | – | ✓ | Không | Xoay 180° |  |
| 1516 | `BHMpRXloT` | BLF | ✓ | ✓ | – | ✓ | Không | Lệch hàng |  |
| 1517 | `BHMpRXyoT` | BLF | ✓ | ✓ | – | ✓ | Không | Lai A+B |  |
| 1518 | `BHMpRXsoT` | BLF | ✓ | ✓ | – | ✓ | Không | Song song |  |
| 1519 | `BHMpRXbaT` | BLF | ✓ | ✓ | – | ✓ | Không | B + A |  |
| 1520 | `BHMpRXbxT` | BLF | ✓ | ✓ | – | ✓ | Không | B + Xoay 180° |  |
| 1521 | `BHMpRXblT` | BLF | ✓ | ✓ | – | ✓ | Không | B + Lệch hàng |  |
| 1522 | `BHMpRXbyT` | BLF | ✓ | ✓ | – | ✓ | Không | B + Lai A+B |  |
| 1523 | `BHMpRXbsT` | BLF | ✓ | ✓ | – | ✓ | Không | B + Song song |  |
| 1524 | `BHMpRXaxT` | BLF | ✓ | ✓ | – | ✓ | Không | A + Xoay 180° | `BHMpRXxoT` |
| 1525 | `BHMpRXalT` | BLF | ✓ | ✓ | – | ✓ | Không | A + Lệch hàng | `BHMpRXloT` |
| 1526 | `BHMpRXayT` | BLF | ✓ | ✓ | – | ✓ | Không | A + Lai A+B |  |
| 1527 | `BHMpRXasT` | BLF | ✓ | ✓ | – | ✓ | Không | A + Song song |  |
| 1528 | `BHMpRXxlT` | BLF | ✓ | ✓ | – | ✓ | Không | Xoay 180° + Lệch hàng |  |
| 1529 | `BHMpRXxyT` | BLF | ✓ | ✓ | – | ✓ | Không | Xoay 180° + Lai A+B |  |
| 1530 | `BHMpRXxsT` | BLF | ✓ | ✓ | – | ✓ | Không | Xoay 180° + Song song |  |
| 1531 | `BHMpRXlyT` | BLF | ✓ | ✓ | – | ✓ | Không | Lệch hàng + Lai A+B |  |
| 1532 | `BHMpRXlsT` | BLF | ✓ | ✓ | – | ✓ | Không | Lệch hàng + Song song |  |
| 1533 | `BHMpRXysT` | BLF | ✓ | ✓ | – | ✓ | Không | Lai A+B + Song song |  |
| 1534 | `BHMpRGboT` | BLF | ✓ | ✓ | – | ✓ | GA | B | `BHMPRGboT` |
| 1535 | `BHMpRGaoT` | BLF | ✓ | ✓ | – | ✓ | GA | A |  |
| 1536 | `BHMpRGxoT` | BLF | ✓ | ✓ | – | ✓ | GA | Xoay 180° |  |
| 1537 | `BHMpRGloT` | BLF | ✓ | ✓ | – | ✓ | GA | Lệch hàng |  |
| 1538 | `BHMpRGyoT` | BLF | ✓ | ✓ | – | ✓ | GA | Lai A+B |  |
| 1539 | `BHMpRGsoT` | BLF | ✓ | ✓ | – | ✓ | GA | Song song |  |
| 1540 | `BHMpRGbaT` | BLF | ✓ | ✓ | – | ✓ | GA | B + A |  |
| 1541 | `BHMpRGbxT` | BLF | ✓ | ✓ | – | ✓ | GA | B + Xoay 180° |  |
| 1542 | `BHMpRGblT` | BLF | ✓ | ✓ | – | ✓ | GA | B + Lệch hàng |  |
| 1543 | `BHMpRGbyT` | BLF | ✓ | ✓ | – | ✓ | GA | B + Lai A+B |  |
| 1544 | `BHMpRGbsT` | BLF | ✓ | ✓ | – | ✓ | GA | B + Song song |  |
| 1545 | `BHMpRGaxT` | BLF | ✓ | ✓ | – | ✓ | GA | A + Xoay 180° | `BHMpRGxoT` |
| 1546 | `BHMpRGalT` | BLF | ✓ | ✓ | – | ✓ | GA | A + Lệch hàng | `BHMpRGloT` |
| 1547 | `BHMpRGayT` | BLF | ✓ | ✓ | – | ✓ | GA | A + Lai A+B |  |
| 1548 | `BHMpRGasT` | BLF | ✓ | ✓ | – | ✓ | GA | A + Song song |  |
| 1549 | `BHMpRGxlT` | BLF | ✓ | ✓ | – | ✓ | GA | Xoay 180° + Lệch hàng |  |
| 1550 | `BHMpRGxyT` | BLF | ✓ | ✓ | – | ✓ | GA | Xoay 180° + Lai A+B |  |
| 1551 | `BHMpRGxsT` | BLF | ✓ | ✓ | – | ✓ | GA | Xoay 180° + Song song |  |
| 1552 | `BHMpRGlyT` | BLF | ✓ | ✓ | – | ✓ | GA | Lệch hàng + Lai A+B |  |
| 1553 | `BHMpRGlsT` | BLF | ✓ | ✓ | – | ✓ | GA | Lệch hàng + Song song |  |
| 1554 | `BHMpRGysT` | BLF | ✓ | ✓ | – | ✓ | GA | Lai A+B + Song song |  |
| 1555 | `BHMpRSboT` | BLF | ✓ | ✓ | – | ✓ | SA | B | `BHMPRSboT` |
| 1556 | `BHMpRSaoT` | BLF | ✓ | ✓ | – | ✓ | SA | A |  |
| 1557 | `BHMpRSxoT` | BLF | ✓ | ✓ | – | ✓ | SA | Xoay 180° |  |
| 1558 | `BHMpRSloT` | BLF | ✓ | ✓ | – | ✓ | SA | Lệch hàng |  |
| 1559 | `BHMpRSyoT` | BLF | ✓ | ✓ | – | ✓ | SA | Lai A+B |  |
| 1560 | `BHMpRSsoT` | BLF | ✓ | ✓ | – | ✓ | SA | Song song |  |
| 1561 | `BHMpRSbaT` | BLF | ✓ | ✓ | – | ✓ | SA | B + A |  |
| 1562 | `BHMpRSbxT` | BLF | ✓ | ✓ | – | ✓ | SA | B + Xoay 180° |  |
| 1563 | `BHMpRSblT` | BLF | ✓ | ✓ | – | ✓ | SA | B + Lệch hàng |  |
| 1564 | `BHMpRSbyT` | BLF | ✓ | ✓ | – | ✓ | SA | B + Lai A+B |  |
| 1565 | `BHMpRSbsT` | BLF | ✓ | ✓ | – | ✓ | SA | B + Song song |  |
| 1566 | `BHMpRSaxT` | BLF | ✓ | ✓ | – | ✓ | SA | A + Xoay 180° | `BHMpRSxoT` |
| 1567 | `BHMpRSalT` | BLF | ✓ | ✓ | – | ✓ | SA | A + Lệch hàng | `BHMpRSloT` |
| 1568 | `BHMpRSayT` | BLF | ✓ | ✓ | – | ✓ | SA | A + Lai A+B |  |
| 1569 | `BHMpRSasT` | BLF | ✓ | ✓ | – | ✓ | SA | A + Song song |  |
| 1570 | `BHMpRSxlT` | BLF | ✓ | ✓ | – | ✓ | SA | Xoay 180° + Lệch hàng |  |
| 1571 | `BHMpRSxyT` | BLF | ✓ | ✓ | – | ✓ | SA | Xoay 180° + Lai A+B |  |
| 1572 | `BHMpRSxsT` | BLF | ✓ | ✓ | – | ✓ | SA | Xoay 180° + Song song |  |
| 1573 | `BHMpRSlyT` | BLF | ✓ | ✓ | – | ✓ | SA | Lệch hàng + Lai A+B |  |
| 1574 | `BHMpRSlsT` | BLF | ✓ | ✓ | – | ✓ | SA | Lệch hàng + Song song |  |
| 1575 | `BHMpRSysT` | BLF | ✓ | ✓ | – | ✓ | SA | Lai A+B + Song song |  |
| 1576 | `BHMpRQboT` | BLF | ✓ | ✓ | – | ✓ | GA→SA | B | `BHMPRQboT` |
| 1577 | `BHMpRQaoT` | BLF | ✓ | ✓ | – | ✓ | GA→SA | A |  |
| 1578 | `BHMpRQxoT` | BLF | ✓ | ✓ | – | ✓ | GA→SA | Xoay 180° |  |
| 1579 | `BHMpRQloT` | BLF | ✓ | ✓ | – | ✓ | GA→SA | Lệch hàng |  |
| 1580 | `BHMpRQyoT` | BLF | ✓ | ✓ | – | ✓ | GA→SA | Lai A+B |  |
| 1581 | `BHMpRQsoT` | BLF | ✓ | ✓ | – | ✓ | GA→SA | Song song |  |
| 1582 | `BHMpRQbaT` | BLF | ✓ | ✓ | – | ✓ | GA→SA | B + A |  |
| 1583 | `BHMpRQbxT` | BLF | ✓ | ✓ | – | ✓ | GA→SA | B + Xoay 180° |  |
| 1584 | `BHMpRQblT` | BLF | ✓ | ✓ | – | ✓ | GA→SA | B + Lệch hàng |  |
| 1585 | `BHMpRQbyT` | BLF | ✓ | ✓ | – | ✓ | GA→SA | B + Lai A+B |  |
| 1586 | `BHMpRQbsT` | BLF | ✓ | ✓ | – | ✓ | GA→SA | B + Song song |  |
| 1587 | `BHMpRQaxT` | BLF | ✓ | ✓ | – | ✓ | GA→SA | A + Xoay 180° | `BHMpRQxoT` |
| 1588 | `BHMpRQalT` | BLF | ✓ | ✓ | – | ✓ | GA→SA | A + Lệch hàng | `BHMpRQloT` |
| 1589 | `BHMpRQayT` | BLF | ✓ | ✓ | – | ✓ | GA→SA | A + Lai A+B |  |
| 1590 | `BHMpRQasT` | BLF | ✓ | ✓ | – | ✓ | GA→SA | A + Song song |  |
| 1591 | `BHMpRQxlT` | BLF | ✓ | ✓ | – | ✓ | GA→SA | Xoay 180° + Lệch hàng |  |
| 1592 | `BHMpRQxyT` | BLF | ✓ | ✓ | – | ✓ | GA→SA | Xoay 180° + Lai A+B |  |
| 1593 | `BHMpRQxsT` | BLF | ✓ | ✓ | – | ✓ | GA→SA | Xoay 180° + Song song |  |
| 1594 | `BHMpRQlyT` | BLF | ✓ | ✓ | – | ✓ | GA→SA | Lệch hàng + Lai A+B |  |
| 1595 | `BHMpRQlsT` | BLF | ✓ | ✓ | – | ✓ | GA→SA | Lệch hàng + Song song |  |
| 1596 | `BHMpRQysT` | BLF | ✓ | ✓ | – | ✓ | GA→SA | Lai A+B + Song song |  |
| 1597 | `BHMprXboT` | BLF | ✓ | ✓ | – | – | Không | B |  |
| 1598 | `BHMprXaoT` | BLF | ✓ | ✓ | – | – | Không | A |  |
| 1599 | `BHMprXxoT` | BLF | ✓ | ✓ | – | – | Không | Xoay 180° |  |
| 1600 | `BHMprXloT` | BLF | ✓ | ✓ | – | – | Không | Lệch hàng |  |
| 1601 | `BHMprXyoT` | BLF | ✓ | ✓ | – | – | Không | Lai A+B |  |
| 1602 | `BHMprXsoT` | BLF | ✓ | ✓ | – | – | Không | Song song |  |
| 1603 | `BHMprXbaT` | BLF | ✓ | ✓ | – | – | Không | B + A |  |
| 1604 | `BHMprXbxT` | BLF | ✓ | ✓ | – | – | Không | B + Xoay 180° |  |
| 1605 | `BHMprXblT` | BLF | ✓ | ✓ | – | – | Không | B + Lệch hàng |  |
| 1606 | `BHMprXbyT` | BLF | ✓ | ✓ | – | – | Không | B + Lai A+B |  |
| 1607 | `BHMprXbsT` | BLF | ✓ | ✓ | – | – | Không | B + Song song |  |
| 1608 | `BHMprXaxT` | BLF | ✓ | ✓ | – | – | Không | A + Xoay 180° | `BHMprXxoT` |
| 1609 | `BHMprXalT` | BLF | ✓ | ✓ | – | – | Không | A + Lệch hàng | `BHMprXloT` |
| 1610 | `BHMprXayT` | BLF | ✓ | ✓ | – | – | Không | A + Lai A+B |  |
| 1611 | `BHMprXasT` | BLF | ✓ | ✓ | – | – | Không | A + Song song |  |
| 1612 | `BHMprXxlT` | BLF | ✓ | ✓ | – | – | Không | Xoay 180° + Lệch hàng |  |
| 1613 | `BHMprXxyT` | BLF | ✓ | ✓ | – | – | Không | Xoay 180° + Lai A+B |  |
| 1614 | `BHMprXxsT` | BLF | ✓ | ✓ | – | – | Không | Xoay 180° + Song song |  |
| 1615 | `BHMprXlyT` | BLF | ✓ | ✓ | – | – | Không | Lệch hàng + Lai A+B |  |
| 1616 | `BHMprXlsT` | BLF | ✓ | ✓ | – | – | Không | Lệch hàng + Song song |  |
| 1617 | `BHMprXysT` | BLF | ✓ | ✓ | – | – | Không | Lai A+B + Song song |  |
| 1618 | `BHMprGboT` | BLF | ✓ | ✓ | – | – | GA | B | `BHMPrGboT` |
| 1619 | `BHMprGaoT` | BLF | ✓ | ✓ | – | – | GA | A |  |
| 1620 | `BHMprGxoT` | BLF | ✓ | ✓ | – | – | GA | Xoay 180° |  |
| 1621 | `BHMprGloT` | BLF | ✓ | ✓ | – | – | GA | Lệch hàng |  |
| 1622 | `BHMprGyoT` | BLF | ✓ | ✓ | – | – | GA | Lai A+B |  |
| 1623 | `BHMprGsoT` | BLF | ✓ | ✓ | – | – | GA | Song song |  |
| 1624 | `BHMprGbaT` | BLF | ✓ | ✓ | – | – | GA | B + A |  |
| 1625 | `BHMprGbxT` | BLF | ✓ | ✓ | – | – | GA | B + Xoay 180° |  |
| 1626 | `BHMprGblT` | BLF | ✓ | ✓ | – | – | GA | B + Lệch hàng |  |
| 1627 | `BHMprGbyT` | BLF | ✓ | ✓ | – | – | GA | B + Lai A+B |  |
| 1628 | `BHMprGbsT` | BLF | ✓ | ✓ | – | – | GA | B + Song song |  |
| 1629 | `BHMprGaxT` | BLF | ✓ | ✓ | – | – | GA | A + Xoay 180° | `BHMprGxoT` |
| 1630 | `BHMprGalT` | BLF | ✓ | ✓ | – | – | GA | A + Lệch hàng | `BHMprGloT` |
| 1631 | `BHMprGayT` | BLF | ✓ | ✓ | – | – | GA | A + Lai A+B |  |
| 1632 | `BHMprGasT` | BLF | ✓ | ✓ | – | – | GA | A + Song song |  |
| 1633 | `BHMprGxlT` | BLF | ✓ | ✓ | – | – | GA | Xoay 180° + Lệch hàng |  |
| 1634 | `BHMprGxyT` | BLF | ✓ | ✓ | – | – | GA | Xoay 180° + Lai A+B |  |
| 1635 | `BHMprGxsT` | BLF | ✓ | ✓ | – | – | GA | Xoay 180° + Song song |  |
| 1636 | `BHMprGlyT` | BLF | ✓ | ✓ | – | – | GA | Lệch hàng + Lai A+B |  |
| 1637 | `BHMprGlsT` | BLF | ✓ | ✓ | – | – | GA | Lệch hàng + Song song |  |
| 1638 | `BHMprGysT` | BLF | ✓ | ✓ | – | – | GA | Lai A+B + Song song |  |
| 1639 | `BHMprSboT` | BLF | ✓ | ✓ | – | – | SA | B | `BHMPrSboT` |
| 1640 | `BHMprSaoT` | BLF | ✓ | ✓ | – | – | SA | A |  |
| 1641 | `BHMprSxoT` | BLF | ✓ | ✓ | – | – | SA | Xoay 180° |  |
| 1642 | `BHMprSloT` | BLF | ✓ | ✓ | – | – | SA | Lệch hàng |  |
| 1643 | `BHMprSyoT` | BLF | ✓ | ✓ | – | – | SA | Lai A+B |  |
| 1644 | `BHMprSsoT` | BLF | ✓ | ✓ | – | – | SA | Song song |  |
| 1645 | `BHMprSbaT` | BLF | ✓ | ✓ | – | – | SA | B + A |  |
| 1646 | `BHMprSbxT` | BLF | ✓ | ✓ | – | – | SA | B + Xoay 180° |  |
| 1647 | `BHMprSblT` | BLF | ✓ | ✓ | – | – | SA | B + Lệch hàng |  |
| 1648 | `BHMprSbyT` | BLF | ✓ | ✓ | – | – | SA | B + Lai A+B |  |
| 1649 | `BHMprSbsT` | BLF | ✓ | ✓ | – | – | SA | B + Song song |  |
| 1650 | `BHMprSaxT` | BLF | ✓ | ✓ | – | – | SA | A + Xoay 180° | `BHMprSxoT` |
| 1651 | `BHMprSalT` | BLF | ✓ | ✓ | – | – | SA | A + Lệch hàng | `BHMprSloT` |
| 1652 | `BHMprSayT` | BLF | ✓ | ✓ | – | – | SA | A + Lai A+B |  |
| 1653 | `BHMprSasT` | BLF | ✓ | ✓ | – | – | SA | A + Song song |  |
| 1654 | `BHMprSxlT` | BLF | ✓ | ✓ | – | – | SA | Xoay 180° + Lệch hàng |  |
| 1655 | `BHMprSxyT` | BLF | ✓ | ✓ | – | – | SA | Xoay 180° + Lai A+B |  |
| 1656 | `BHMprSxsT` | BLF | ✓ | ✓ | – | – | SA | Xoay 180° + Song song |  |
| 1657 | `BHMprSlyT` | BLF | ✓ | ✓ | – | – | SA | Lệch hàng + Lai A+B |  |
| 1658 | `BHMprSlsT` | BLF | ✓ | ✓ | – | – | SA | Lệch hàng + Song song |  |
| 1659 | `BHMprSysT` | BLF | ✓ | ✓ | – | – | SA | Lai A+B + Song song |  |
| 1660 | `BHMprQboT` | BLF | ✓ | ✓ | – | – | GA→SA | B | `BHMPrQboT` |
| 1661 | `BHMprQaoT` | BLF | ✓ | ✓ | – | – | GA→SA | A |  |
| 1662 | `BHMprQxoT` | BLF | ✓ | ✓ | – | – | GA→SA | Xoay 180° |  |
| 1663 | `BHMprQloT` | BLF | ✓ | ✓ | – | – | GA→SA | Lệch hàng |  |
| 1664 | `BHMprQyoT` | BLF | ✓ | ✓ | – | – | GA→SA | Lai A+B |  |
| 1665 | `BHMprQsoT` | BLF | ✓ | ✓ | – | – | GA→SA | Song song |  |
| 1666 | `BHMprQbaT` | BLF | ✓ | ✓ | – | – | GA→SA | B + A |  |
| 1667 | `BHMprQbxT` | BLF | ✓ | ✓ | – | – | GA→SA | B + Xoay 180° |  |
| 1668 | `BHMprQblT` | BLF | ✓ | ✓ | – | – | GA→SA | B + Lệch hàng |  |
| 1669 | `BHMprQbyT` | BLF | ✓ | ✓ | – | – | GA→SA | B + Lai A+B |  |
| 1670 | `BHMprQbsT` | BLF | ✓ | ✓ | – | – | GA→SA | B + Song song |  |
| 1671 | `BHMprQaxT` | BLF | ✓ | ✓ | – | – | GA→SA | A + Xoay 180° | `BHMprQxoT` |
| 1672 | `BHMprQalT` | BLF | ✓ | ✓ | – | – | GA→SA | A + Lệch hàng | `BHMprQloT` |
| 1673 | `BHMprQayT` | BLF | ✓ | ✓ | – | – | GA→SA | A + Lai A+B |  |
| 1674 | `BHMprQasT` | BLF | ✓ | ✓ | – | – | GA→SA | A + Song song |  |
| 1675 | `BHMprQxlT` | BLF | ✓ | ✓ | – | – | GA→SA | Xoay 180° + Lệch hàng |  |
| 1676 | `BHMprQxyT` | BLF | ✓ | ✓ | – | – | GA→SA | Xoay 180° + Lai A+B |  |
| 1677 | `BHMprQxsT` | BLF | ✓ | ✓ | – | – | GA→SA | Xoay 180° + Song song |  |
| 1678 | `BHMprQlyT` | BLF | ✓ | ✓ | – | – | GA→SA | Lệch hàng + Lai A+B |  |
| 1679 | `BHMprQlsT` | BLF | ✓ | ✓ | – | – | GA→SA | Lệch hàng + Song song |  |
| 1680 | `BHMprQysT` | BLF | ✓ | ✓ | – | – | GA→SA | Lai A+B + Song song |  |
| 1681 | `BHmPRXboT` | BLF | ✓ | – | ✓ | ✓ | Không | B |  |
| 1682 | `BHmPRXaoT` | BLF | ✓ | – | ✓ | ✓ | Không | A |  |
| 1683 | `BHmPRXxoT` | BLF | ✓ | – | ✓ | ✓ | Không | Xoay 180° |  |
| 1684 | `BHmPRXloT` | BLF | ✓ | – | ✓ | ✓ | Không | Lệch hàng |  |
| 1685 | `BHmPRXyoT` | BLF | ✓ | – | ✓ | ✓ | Không | Lai A+B |  |
| 1686 | `BHmPRXsoT` | BLF | ✓ | – | ✓ | ✓ | Không | Song song |  |
| 1687 | `BHmPRXbaT` | BLF | ✓ | – | ✓ | ✓ | Không | B + A |  |
| 1688 | `BHmPRXbxT` | BLF | ✓ | – | ✓ | ✓ | Không | B + Xoay 180° |  |
| 1689 | `BHmPRXblT` | BLF | ✓ | – | ✓ | ✓ | Không | B + Lệch hàng |  |
| 1690 | `BHmPRXbyT` | BLF | ✓ | – | ✓ | ✓ | Không | B + Lai A+B |  |
| 1691 | `BHmPRXbsT` | BLF | ✓ | – | ✓ | ✓ | Không | B + Song song |  |
| 1692 | `BHmPRXaxT` | BLF | ✓ | – | ✓ | ✓ | Không | A + Xoay 180° | `BHmPRXxoT` |
| 1693 | `BHmPRXalT` | BLF | ✓ | – | ✓ | ✓ | Không | A + Lệch hàng | `BHmPRXloT` |
| 1694 | `BHmPRXayT` | BLF | ✓ | – | ✓ | ✓ | Không | A + Lai A+B |  |
| 1695 | `BHmPRXasT` | BLF | ✓ | – | ✓ | ✓ | Không | A + Song song |  |
| 1696 | `BHmPRXxlT` | BLF | ✓ | – | ✓ | ✓ | Không | Xoay 180° + Lệch hàng |  |
| 1697 | `BHmPRXxyT` | BLF | ✓ | – | ✓ | ✓ | Không | Xoay 180° + Lai A+B |  |
| 1698 | `BHmPRXxsT` | BLF | ✓ | – | ✓ | ✓ | Không | Xoay 180° + Song song |  |
| 1699 | `BHmPRXlyT` | BLF | ✓ | – | ✓ | ✓ | Không | Lệch hàng + Lai A+B |  |
| 1700 | `BHmPRXlsT` | BLF | ✓ | – | ✓ | ✓ | Không | Lệch hàng + Song song |  |
| 1701 | `BHmPRXysT` | BLF | ✓ | – | ✓ | ✓ | Không | Lai A+B + Song song |  |
| 1702 | `BHmPRGboT` | BLF | ✓ | – | ✓ | ✓ | GA | B |  |
| 1703 | `BHmPRGaoT` | BLF | ✓ | – | ✓ | ✓ | GA | A |  |
| 1704 | `BHmPRGxoT` | BLF | ✓ | – | ✓ | ✓ | GA | Xoay 180° |  |
| 1705 | `BHmPRGloT` | BLF | ✓ | – | ✓ | ✓ | GA | Lệch hàng |  |
| 1706 | `BHmPRGyoT` | BLF | ✓ | – | ✓ | ✓ | GA | Lai A+B |  |
| 1707 | `BHmPRGsoT` | BLF | ✓ | – | ✓ | ✓ | GA | Song song |  |
| 1708 | `BHmPRGbaT` | BLF | ✓ | – | ✓ | ✓ | GA | B + A |  |
| 1709 | `BHmPRGbxT` | BLF | ✓ | – | ✓ | ✓ | GA | B + Xoay 180° |  |
| 1710 | `BHmPRGblT` | BLF | ✓ | – | ✓ | ✓ | GA | B + Lệch hàng |  |
| 1711 | `BHmPRGbyT` | BLF | ✓ | – | ✓ | ✓ | GA | B + Lai A+B |  |
| 1712 | `BHmPRGbsT` | BLF | ✓ | – | ✓ | ✓ | GA | B + Song song |  |
| 1713 | `BHmPRGaxT` | BLF | ✓ | – | ✓ | ✓ | GA | A + Xoay 180° | `BHmPRGxoT` |
| 1714 | `BHmPRGalT` | BLF | ✓ | – | ✓ | ✓ | GA | A + Lệch hàng | `BHmPRGloT` |
| 1715 | `BHmPRGayT` | BLF | ✓ | – | ✓ | ✓ | GA | A + Lai A+B |  |
| 1716 | `BHmPRGasT` | BLF | ✓ | – | ✓ | ✓ | GA | A + Song song |  |
| 1717 | `BHmPRGxlT` | BLF | ✓ | – | ✓ | ✓ | GA | Xoay 180° + Lệch hàng |  |
| 1718 | `BHmPRGxyT` | BLF | ✓ | – | ✓ | ✓ | GA | Xoay 180° + Lai A+B |  |
| 1719 | `BHmPRGxsT` | BLF | ✓ | – | ✓ | ✓ | GA | Xoay 180° + Song song |  |
| 1720 | `BHmPRGlyT` | BLF | ✓ | – | ✓ | ✓ | GA | Lệch hàng + Lai A+B |  |
| 1721 | `BHmPRGlsT` | BLF | ✓ | – | ✓ | ✓ | GA | Lệch hàng + Song song |  |
| 1722 | `BHmPRGysT` | BLF | ✓ | – | ✓ | ✓ | GA | Lai A+B + Song song |  |
| 1723 | `BHmPRSboT` | BLF | ✓ | – | ✓ | ✓ | SA | B |  |
| 1724 | `BHmPRSaoT` | BLF | ✓ | – | ✓ | ✓ | SA | A |  |
| 1725 | `BHmPRSxoT` | BLF | ✓ | – | ✓ | ✓ | SA | Xoay 180° |  |
| 1726 | `BHmPRSloT` | BLF | ✓ | – | ✓ | ✓ | SA | Lệch hàng |  |
| 1727 | `BHmPRSyoT` | BLF | ✓ | – | ✓ | ✓ | SA | Lai A+B |  |
| 1728 | `BHmPRSsoT` | BLF | ✓ | – | ✓ | ✓ | SA | Song song |  |
| 1729 | `BHmPRSbaT` | BLF | ✓ | – | ✓ | ✓ | SA | B + A |  |
| 1730 | `BHmPRSbxT` | BLF | ✓ | – | ✓ | ✓ | SA | B + Xoay 180° |  |
| 1731 | `BHmPRSblT` | BLF | ✓ | – | ✓ | ✓ | SA | B + Lệch hàng |  |
| 1732 | `BHmPRSbyT` | BLF | ✓ | – | ✓ | ✓ | SA | B + Lai A+B |  |
| 1733 | `BHmPRSbsT` | BLF | ✓ | – | ✓ | ✓ | SA | B + Song song |  |
| 1734 | `BHmPRSaxT` | BLF | ✓ | – | ✓ | ✓ | SA | A + Xoay 180° | `BHmPRSxoT` |
| 1735 | `BHmPRSalT` | BLF | ✓ | – | ✓ | ✓ | SA | A + Lệch hàng | `BHmPRSloT` |
| 1736 | `BHmPRSayT` | BLF | ✓ | – | ✓ | ✓ | SA | A + Lai A+B |  |
| 1737 | `BHmPRSasT` | BLF | ✓ | – | ✓ | ✓ | SA | A + Song song |  |
| 1738 | `BHmPRSxlT` | BLF | ✓ | – | ✓ | ✓ | SA | Xoay 180° + Lệch hàng |  |
| 1739 | `BHmPRSxyT` | BLF | ✓ | – | ✓ | ✓ | SA | Xoay 180° + Lai A+B |  |
| 1740 | `BHmPRSxsT` | BLF | ✓ | – | ✓ | ✓ | SA | Xoay 180° + Song song |  |
| 1741 | `BHmPRSlyT` | BLF | ✓ | – | ✓ | ✓ | SA | Lệch hàng + Lai A+B |  |
| 1742 | `BHmPRSlsT` | BLF | ✓ | – | ✓ | ✓ | SA | Lệch hàng + Song song |  |
| 1743 | `BHmPRSysT` | BLF | ✓ | – | ✓ | ✓ | SA | Lai A+B + Song song |  |
| 1744 | `BHmPRQboT` | BLF | ✓ | – | ✓ | ✓ | GA→SA | B |  |
| 1745 | `BHmPRQaoT` | BLF | ✓ | – | ✓ | ✓ | GA→SA | A |  |
| 1746 | `BHmPRQxoT` | BLF | ✓ | – | ✓ | ✓ | GA→SA | Xoay 180° |  |
| 1747 | `BHmPRQloT` | BLF | ✓ | – | ✓ | ✓ | GA→SA | Lệch hàng |  |
| 1748 | `BHmPRQyoT` | BLF | ✓ | – | ✓ | ✓ | GA→SA | Lai A+B |  |
| 1749 | `BHmPRQsoT` | BLF | ✓ | – | ✓ | ✓ | GA→SA | Song song |  |
| 1750 | `BHmPRQbaT` | BLF | ✓ | – | ✓ | ✓ | GA→SA | B + A |  |
| 1751 | `BHmPRQbxT` | BLF | ✓ | – | ✓ | ✓ | GA→SA | B + Xoay 180° |  |
| 1752 | `BHmPRQblT` | BLF | ✓ | – | ✓ | ✓ | GA→SA | B + Lệch hàng |  |
| 1753 | `BHmPRQbyT` | BLF | ✓ | – | ✓ | ✓ | GA→SA | B + Lai A+B |  |
| 1754 | `BHmPRQbsT` | BLF | ✓ | – | ✓ | ✓ | GA→SA | B + Song song |  |
| 1755 | `BHmPRQaxT` | BLF | ✓ | – | ✓ | ✓ | GA→SA | A + Xoay 180° | `BHmPRQxoT` |
| 1756 | `BHmPRQalT` | BLF | ✓ | – | ✓ | ✓ | GA→SA | A + Lệch hàng | `BHmPRQloT` |
| 1757 | `BHmPRQayT` | BLF | ✓ | – | ✓ | ✓ | GA→SA | A + Lai A+B |  |
| 1758 | `BHmPRQasT` | BLF | ✓ | – | ✓ | ✓ | GA→SA | A + Song song |  |
| 1759 | `BHmPRQxlT` | BLF | ✓ | – | ✓ | ✓ | GA→SA | Xoay 180° + Lệch hàng |  |
| 1760 | `BHmPRQxyT` | BLF | ✓ | – | ✓ | ✓ | GA→SA | Xoay 180° + Lai A+B |  |
| 1761 | `BHmPRQxsT` | BLF | ✓ | – | ✓ | ✓ | GA→SA | Xoay 180° + Song song |  |
| 1762 | `BHmPRQlyT` | BLF | ✓ | – | ✓ | ✓ | GA→SA | Lệch hàng + Lai A+B |  |
| 1763 | `BHmPRQlsT` | BLF | ✓ | – | ✓ | ✓ | GA→SA | Lệch hàng + Song song |  |
| 1764 | `BHmPRQysT` | BLF | ✓ | – | ✓ | ✓ | GA→SA | Lai A+B + Song song |  |
| 1765 | `BHmPrXboT` | BLF | ✓ | – | ✓ | – | Không | B |  |
| 1766 | `BHmPrXaoT` | BLF | ✓ | – | ✓ | – | Không | A |  |
| 1767 | `BHmPrXxoT` | BLF | ✓ | – | ✓ | – | Không | Xoay 180° |  |
| 1768 | `BHmPrXloT` | BLF | ✓ | – | ✓ | – | Không | Lệch hàng |  |
| 1769 | `BHmPrXyoT` | BLF | ✓ | – | ✓ | – | Không | Lai A+B |  |
| 1770 | `BHmPrXsoT` | BLF | ✓ | – | ✓ | – | Không | Song song |  |
| 1771 | `BHmPrXbaT` | BLF | ✓ | – | ✓ | – | Không | B + A |  |
| 1772 | `BHmPrXbxT` | BLF | ✓ | – | ✓ | – | Không | B + Xoay 180° |  |
| 1773 | `BHmPrXblT` | BLF | ✓ | – | ✓ | – | Không | B + Lệch hàng |  |
| 1774 | `BHmPrXbyT` | BLF | ✓ | – | ✓ | – | Không | B + Lai A+B |  |
| 1775 | `BHmPrXbsT` | BLF | ✓ | – | ✓ | – | Không | B + Song song |  |
| 1776 | `BHmPrXaxT` | BLF | ✓ | – | ✓ | – | Không | A + Xoay 180° | `BHmPrXxoT` |
| 1777 | `BHmPrXalT` | BLF | ✓ | – | ✓ | – | Không | A + Lệch hàng | `BHmPrXloT` |
| 1778 | `BHmPrXayT` | BLF | ✓ | – | ✓ | – | Không | A + Lai A+B |  |
| 1779 | `BHmPrXasT` | BLF | ✓ | – | ✓ | – | Không | A + Song song |  |
| 1780 | `BHmPrXxlT` | BLF | ✓ | – | ✓ | – | Không | Xoay 180° + Lệch hàng |  |
| 1781 | `BHmPrXxyT` | BLF | ✓ | – | ✓ | – | Không | Xoay 180° + Lai A+B |  |
| 1782 | `BHmPrXxsT` | BLF | ✓ | – | ✓ | – | Không | Xoay 180° + Song song |  |
| 1783 | `BHmPrXlyT` | BLF | ✓ | – | ✓ | – | Không | Lệch hàng + Lai A+B |  |
| 1784 | `BHmPrXlsT` | BLF | ✓ | – | ✓ | – | Không | Lệch hàng + Song song |  |
| 1785 | `BHmPrXysT` | BLF | ✓ | – | ✓ | – | Không | Lai A+B + Song song |  |
| 1786 | `BHmPrGboT` | BLF | ✓ | – | ✓ | – | GA | B |  |
| 1787 | `BHmPrGaoT` | BLF | ✓ | – | ✓ | – | GA | A |  |
| 1788 | `BHmPrGxoT` | BLF | ✓ | – | ✓ | – | GA | Xoay 180° |  |
| 1789 | `BHmPrGloT` | BLF | ✓ | – | ✓ | – | GA | Lệch hàng |  |
| 1790 | `BHmPrGyoT` | BLF | ✓ | – | ✓ | – | GA | Lai A+B |  |
| 1791 | `BHmPrGsoT` | BLF | ✓ | – | ✓ | – | GA | Song song |  |
| 1792 | `BHmPrGbaT` | BLF | ✓ | – | ✓ | – | GA | B + A |  |
| 1793 | `BHmPrGbxT` | BLF | ✓ | – | ✓ | – | GA | B + Xoay 180° |  |
| 1794 | `BHmPrGblT` | BLF | ✓ | – | ✓ | – | GA | B + Lệch hàng |  |
| 1795 | `BHmPrGbyT` | BLF | ✓ | – | ✓ | – | GA | B + Lai A+B |  |
| 1796 | `BHmPrGbsT` | BLF | ✓ | – | ✓ | – | GA | B + Song song |  |
| 1797 | `BHmPrGaxT` | BLF | ✓ | – | ✓ | – | GA | A + Xoay 180° | `BHmPrGxoT` |
| 1798 | `BHmPrGalT` | BLF | ✓ | – | ✓ | – | GA | A + Lệch hàng | `BHmPrGloT` |
| 1799 | `BHmPrGayT` | BLF | ✓ | – | ✓ | – | GA | A + Lai A+B |  |
| 1800 | `BHmPrGasT` | BLF | ✓ | – | ✓ | – | GA | A + Song song |  |
| 1801 | `BHmPrGxlT` | BLF | ✓ | – | ✓ | – | GA | Xoay 180° + Lệch hàng |  |
| 1802 | `BHmPrGxyT` | BLF | ✓ | – | ✓ | – | GA | Xoay 180° + Lai A+B |  |
| 1803 | `BHmPrGxsT` | BLF | ✓ | – | ✓ | – | GA | Xoay 180° + Song song |  |
| 1804 | `BHmPrGlyT` | BLF | ✓ | – | ✓ | – | GA | Lệch hàng + Lai A+B |  |
| 1805 | `BHmPrGlsT` | BLF | ✓ | – | ✓ | – | GA | Lệch hàng + Song song |  |
| 1806 | `BHmPrGysT` | BLF | ✓ | – | ✓ | – | GA | Lai A+B + Song song |  |
| 1807 | `BHmPrSboT` | BLF | ✓ | – | ✓ | – | SA | B |  |
| 1808 | `BHmPrSaoT` | BLF | ✓ | – | ✓ | – | SA | A |  |
| 1809 | `BHmPrSxoT` | BLF | ✓ | – | ✓ | – | SA | Xoay 180° |  |
| 1810 | `BHmPrSloT` | BLF | ✓ | – | ✓ | – | SA | Lệch hàng |  |
| 1811 | `BHmPrSyoT` | BLF | ✓ | – | ✓ | – | SA | Lai A+B |  |
| 1812 | `BHmPrSsoT` | BLF | ✓ | – | ✓ | – | SA | Song song |  |
| 1813 | `BHmPrSbaT` | BLF | ✓ | – | ✓ | – | SA | B + A |  |
| 1814 | `BHmPrSbxT` | BLF | ✓ | – | ✓ | – | SA | B + Xoay 180° |  |
| 1815 | `BHmPrSblT` | BLF | ✓ | – | ✓ | – | SA | B + Lệch hàng |  |
| 1816 | `BHmPrSbyT` | BLF | ✓ | – | ✓ | – | SA | B + Lai A+B |  |
| 1817 | `BHmPrSbsT` | BLF | ✓ | – | ✓ | – | SA | B + Song song |  |
| 1818 | `BHmPrSaxT` | BLF | ✓ | – | ✓ | – | SA | A + Xoay 180° | `BHmPrSxoT` |
| 1819 | `BHmPrSalT` | BLF | ✓ | – | ✓ | – | SA | A + Lệch hàng | `BHmPrSloT` |
| 1820 | `BHmPrSayT` | BLF | ✓ | – | ✓ | – | SA | A + Lai A+B |  |
| 1821 | `BHmPrSasT` | BLF | ✓ | – | ✓ | – | SA | A + Song song |  |
| 1822 | `BHmPrSxlT` | BLF | ✓ | – | ✓ | – | SA | Xoay 180° + Lệch hàng |  |
| 1823 | `BHmPrSxyT` | BLF | ✓ | – | ✓ | – | SA | Xoay 180° + Lai A+B |  |
| 1824 | `BHmPrSxsT` | BLF | ✓ | – | ✓ | – | SA | Xoay 180° + Song song |  |
| 1825 | `BHmPrSlyT` | BLF | ✓ | – | ✓ | – | SA | Lệch hàng + Lai A+B |  |
| 1826 | `BHmPrSlsT` | BLF | ✓ | – | ✓ | – | SA | Lệch hàng + Song song |  |
| 1827 | `BHmPrSysT` | BLF | ✓ | – | ✓ | – | SA | Lai A+B + Song song |  |
| 1828 | `BHmPrQboT` | BLF | ✓ | – | ✓ | – | GA→SA | B |  |
| 1829 | `BHmPrQaoT` | BLF | ✓ | – | ✓ | – | GA→SA | A |  |
| 1830 | `BHmPrQxoT` | BLF | ✓ | – | ✓ | – | GA→SA | Xoay 180° |  |
| 1831 | `BHmPrQloT` | BLF | ✓ | – | ✓ | – | GA→SA | Lệch hàng |  |
| 1832 | `BHmPrQyoT` | BLF | ✓ | – | ✓ | – | GA→SA | Lai A+B |  |
| 1833 | `BHmPrQsoT` | BLF | ✓ | – | ✓ | – | GA→SA | Song song |  |
| 1834 | `BHmPrQbaT` | BLF | ✓ | – | ✓ | – | GA→SA | B + A |  |
| 1835 | `BHmPrQbxT` | BLF | ✓ | – | ✓ | – | GA→SA | B + Xoay 180° |  |
| 1836 | `BHmPrQblT` | BLF | ✓ | – | ✓ | – | GA→SA | B + Lệch hàng |  |
| 1837 | `BHmPrQbyT` | BLF | ✓ | – | ✓ | – | GA→SA | B + Lai A+B |  |
| 1838 | `BHmPrQbsT` | BLF | ✓ | – | ✓ | – | GA→SA | B + Song song |  |
| 1839 | `BHmPrQaxT` | BLF | ✓ | – | ✓ | – | GA→SA | A + Xoay 180° | `BHmPrQxoT` |
| 1840 | `BHmPrQalT` | BLF | ✓ | – | ✓ | – | GA→SA | A + Lệch hàng | `BHmPrQloT` |
| 1841 | `BHmPrQayT` | BLF | ✓ | – | ✓ | – | GA→SA | A + Lai A+B |  |
| 1842 | `BHmPrQasT` | BLF | ✓ | – | ✓ | – | GA→SA | A + Song song |  |
| 1843 | `BHmPrQxlT` | BLF | ✓ | – | ✓ | – | GA→SA | Xoay 180° + Lệch hàng |  |
| 1844 | `BHmPrQxyT` | BLF | ✓ | – | ✓ | – | GA→SA | Xoay 180° + Lai A+B |  |
| 1845 | `BHmPrQxsT` | BLF | ✓ | – | ✓ | – | GA→SA | Xoay 180° + Song song |  |
| 1846 | `BHmPrQlyT` | BLF | ✓ | – | ✓ | – | GA→SA | Lệch hàng + Lai A+B |  |
| 1847 | `BHmPrQlsT` | BLF | ✓ | – | ✓ | – | GA→SA | Lệch hàng + Song song |  |
| 1848 | `BHmPrQysT` | BLF | ✓ | – | ✓ | – | GA→SA | Lai A+B + Song song |  |
| 1849 | `BHmpRXboT` | BLF | ✓ | – | – | ✓ | Không | B |  |
| 1850 | `BHmpRXaoT` | BLF | ✓ | – | – | ✓ | Không | A |  |
| 1851 | `BHmpRXxoT` | BLF | ✓ | – | – | ✓ | Không | Xoay 180° |  |
| 1852 | `BHmpRXloT` | BLF | ✓ | – | – | ✓ | Không | Lệch hàng |  |
| 1853 | `BHmpRXyoT` | BLF | ✓ | – | – | ✓ | Không | Lai A+B |  |
| 1854 | `BHmpRXsoT` | BLF | ✓ | – | – | ✓ | Không | Song song |  |
| 1855 | `BHmpRXbaT` | BLF | ✓ | – | – | ✓ | Không | B + A |  |
| 1856 | `BHmpRXbxT` | BLF | ✓ | – | – | ✓ | Không | B + Xoay 180° |  |
| 1857 | `BHmpRXblT` | BLF | ✓ | – | – | ✓ | Không | B + Lệch hàng |  |
| 1858 | `BHmpRXbyT` | BLF | ✓ | – | – | ✓ | Không | B + Lai A+B |  |
| 1859 | `BHmpRXbsT` | BLF | ✓ | – | – | ✓ | Không | B + Song song |  |
| 1860 | `BHmpRXaxT` | BLF | ✓ | – | – | ✓ | Không | A + Xoay 180° | `BHmpRXxoT` |
| 1861 | `BHmpRXalT` | BLF | ✓ | – | – | ✓ | Không | A + Lệch hàng | `BHmpRXloT` |
| 1862 | `BHmpRXayT` | BLF | ✓ | – | – | ✓ | Không | A + Lai A+B |  |
| 1863 | `BHmpRXasT` | BLF | ✓ | – | – | ✓ | Không | A + Song song |  |
| 1864 | `BHmpRXxlT` | BLF | ✓ | – | – | ✓ | Không | Xoay 180° + Lệch hàng |  |
| 1865 | `BHmpRXxyT` | BLF | ✓ | – | – | ✓ | Không | Xoay 180° + Lai A+B |  |
| 1866 | `BHmpRXxsT` | BLF | ✓ | – | – | ✓ | Không | Xoay 180° + Song song |  |
| 1867 | `BHmpRXlyT` | BLF | ✓ | – | – | ✓ | Không | Lệch hàng + Lai A+B |  |
| 1868 | `BHmpRXlsT` | BLF | ✓ | – | – | ✓ | Không | Lệch hàng + Song song |  |
| 1869 | `BHmpRXysT` | BLF | ✓ | – | – | ✓ | Không | Lai A+B + Song song |  |
| 1870 | `BHmpRGboT` | BLF | ✓ | – | – | ✓ | GA | B | `BHmPRGboT` |
| 1871 | `BHmpRGaoT` | BLF | ✓ | – | – | ✓ | GA | A |  |
| 1872 | `BHmpRGxoT` | BLF | ✓ | – | – | ✓ | GA | Xoay 180° |  |
| 1873 | `BHmpRGloT` | BLF | ✓ | – | – | ✓ | GA | Lệch hàng |  |
| 1874 | `BHmpRGyoT` | BLF | ✓ | – | – | ✓ | GA | Lai A+B |  |
| 1875 | `BHmpRGsoT` | BLF | ✓ | – | – | ✓ | GA | Song song |  |
| 1876 | `BHmpRGbaT` | BLF | ✓ | – | – | ✓ | GA | B + A |  |
| 1877 | `BHmpRGbxT` | BLF | ✓ | – | – | ✓ | GA | B + Xoay 180° |  |
| 1878 | `BHmpRGblT` | BLF | ✓ | – | – | ✓ | GA | B + Lệch hàng |  |
| 1879 | `BHmpRGbyT` | BLF | ✓ | – | – | ✓ | GA | B + Lai A+B |  |
| 1880 | `BHmpRGbsT` | BLF | ✓ | – | – | ✓ | GA | B + Song song |  |
| 1881 | `BHmpRGaxT` | BLF | ✓ | – | – | ✓ | GA | A + Xoay 180° | `BHmpRGxoT` |
| 1882 | `BHmpRGalT` | BLF | ✓ | – | – | ✓ | GA | A + Lệch hàng | `BHmpRGloT` |
| 1883 | `BHmpRGayT` | BLF | ✓ | – | – | ✓ | GA | A + Lai A+B |  |
| 1884 | `BHmpRGasT` | BLF | ✓ | – | – | ✓ | GA | A + Song song |  |
| 1885 | `BHmpRGxlT` | BLF | ✓ | – | – | ✓ | GA | Xoay 180° + Lệch hàng |  |
| 1886 | `BHmpRGxyT` | BLF | ✓ | – | – | ✓ | GA | Xoay 180° + Lai A+B |  |
| 1887 | `BHmpRGxsT` | BLF | ✓ | – | – | ✓ | GA | Xoay 180° + Song song |  |
| 1888 | `BHmpRGlyT` | BLF | ✓ | – | – | ✓ | GA | Lệch hàng + Lai A+B |  |
| 1889 | `BHmpRGlsT` | BLF | ✓ | – | – | ✓ | GA | Lệch hàng + Song song |  |
| 1890 | `BHmpRGysT` | BLF | ✓ | – | – | ✓ | GA | Lai A+B + Song song |  |
| 1891 | `BHmpRSboT` | BLF | ✓ | – | – | ✓ | SA | B | `BHmPRSboT` |
| 1892 | `BHmpRSaoT` | BLF | ✓ | – | – | ✓ | SA | A |  |
| 1893 | `BHmpRSxoT` | BLF | ✓ | – | – | ✓ | SA | Xoay 180° |  |
| 1894 | `BHmpRSloT` | BLF | ✓ | – | – | ✓ | SA | Lệch hàng |  |
| 1895 | `BHmpRSyoT` | BLF | ✓ | – | – | ✓ | SA | Lai A+B |  |
| 1896 | `BHmpRSsoT` | BLF | ✓ | – | – | ✓ | SA | Song song |  |
| 1897 | `BHmpRSbaT` | BLF | ✓ | – | – | ✓ | SA | B + A |  |
| 1898 | `BHmpRSbxT` | BLF | ✓ | – | – | ✓ | SA | B + Xoay 180° |  |
| 1899 | `BHmpRSblT` | BLF | ✓ | – | – | ✓ | SA | B + Lệch hàng |  |
| 1900 | `BHmpRSbyT` | BLF | ✓ | – | – | ✓ | SA | B + Lai A+B |  |
| 1901 | `BHmpRSbsT` | BLF | ✓ | – | – | ✓ | SA | B + Song song |  |
| 1902 | `BHmpRSaxT` | BLF | ✓ | – | – | ✓ | SA | A + Xoay 180° | `BHmpRSxoT` |
| 1903 | `BHmpRSalT` | BLF | ✓ | – | – | ✓ | SA | A + Lệch hàng | `BHmpRSloT` |
| 1904 | `BHmpRSayT` | BLF | ✓ | – | – | ✓ | SA | A + Lai A+B |  |
| 1905 | `BHmpRSasT` | BLF | ✓ | – | – | ✓ | SA | A + Song song |  |
| 1906 | `BHmpRSxlT` | BLF | ✓ | – | – | ✓ | SA | Xoay 180° + Lệch hàng |  |
| 1907 | `BHmpRSxyT` | BLF | ✓ | – | – | ✓ | SA | Xoay 180° + Lai A+B |  |
| 1908 | `BHmpRSxsT` | BLF | ✓ | – | – | ✓ | SA | Xoay 180° + Song song |  |
| 1909 | `BHmpRSlyT` | BLF | ✓ | – | – | ✓ | SA | Lệch hàng + Lai A+B |  |
| 1910 | `BHmpRSlsT` | BLF | ✓ | – | – | ✓ | SA | Lệch hàng + Song song |  |
| 1911 | `BHmpRSysT` | BLF | ✓ | – | – | ✓ | SA | Lai A+B + Song song |  |
| 1912 | `BHmpRQboT` | BLF | ✓ | – | – | ✓ | GA→SA | B | `BHmPRQboT` |
| 1913 | `BHmpRQaoT` | BLF | ✓ | – | – | ✓ | GA→SA | A |  |
| 1914 | `BHmpRQxoT` | BLF | ✓ | – | – | ✓ | GA→SA | Xoay 180° |  |
| 1915 | `BHmpRQloT` | BLF | ✓ | – | – | ✓ | GA→SA | Lệch hàng |  |
| 1916 | `BHmpRQyoT` | BLF | ✓ | – | – | ✓ | GA→SA | Lai A+B |  |
| 1917 | `BHmpRQsoT` | BLF | ✓ | – | – | ✓ | GA→SA | Song song |  |
| 1918 | `BHmpRQbaT` | BLF | ✓ | – | – | ✓ | GA→SA | B + A |  |
| 1919 | `BHmpRQbxT` | BLF | ✓ | – | – | ✓ | GA→SA | B + Xoay 180° |  |
| 1920 | `BHmpRQblT` | BLF | ✓ | – | – | ✓ | GA→SA | B + Lệch hàng |  |
| 1921 | `BHmpRQbyT` | BLF | ✓ | – | – | ✓ | GA→SA | B + Lai A+B |  |
| 1922 | `BHmpRQbsT` | BLF | ✓ | – | – | ✓ | GA→SA | B + Song song |  |
| 1923 | `BHmpRQaxT` | BLF | ✓ | – | – | ✓ | GA→SA | A + Xoay 180° | `BHmpRQxoT` |
| 1924 | `BHmpRQalT` | BLF | ✓ | – | – | ✓ | GA→SA | A + Lệch hàng | `BHmpRQloT` |
| 1925 | `BHmpRQayT` | BLF | ✓ | – | – | ✓ | GA→SA | A + Lai A+B |  |
| 1926 | `BHmpRQasT` | BLF | ✓ | – | – | ✓ | GA→SA | A + Song song |  |
| 1927 | `BHmpRQxlT` | BLF | ✓ | – | – | ✓ | GA→SA | Xoay 180° + Lệch hàng |  |
| 1928 | `BHmpRQxyT` | BLF | ✓ | – | – | ✓ | GA→SA | Xoay 180° + Lai A+B |  |
| 1929 | `BHmpRQxsT` | BLF | ✓ | – | – | ✓ | GA→SA | Xoay 180° + Song song |  |
| 1930 | `BHmpRQlyT` | BLF | ✓ | – | – | ✓ | GA→SA | Lệch hàng + Lai A+B |  |
| 1931 | `BHmpRQlsT` | BLF | ✓ | – | – | ✓ | GA→SA | Lệch hàng + Song song |  |
| 1932 | `BHmpRQysT` | BLF | ✓ | – | – | ✓ | GA→SA | Lai A+B + Song song |  |
| 1933 | `BHmprXboT` | BLF | ✓ | – | – | – | Không | B |  |
| 1934 | `BHmprXaoT` | BLF | ✓ | – | – | – | Không | A |  |
| 1935 | `BHmprXxoT` | BLF | ✓ | – | – | – | Không | Xoay 180° |  |
| 1936 | `BHmprXloT` | BLF | ✓ | – | – | – | Không | Lệch hàng |  |
| 1937 | `BHmprXyoT` | BLF | ✓ | – | – | – | Không | Lai A+B |  |
| 1938 | `BHmprXsoT` | BLF | ✓ | – | – | – | Không | Song song |  |
| 1939 | `BHmprXbaT` | BLF | ✓ | – | – | – | Không | B + A |  |
| 1940 | `BHmprXbxT` | BLF | ✓ | – | – | – | Không | B + Xoay 180° |  |
| 1941 | `BHmprXblT` | BLF | ✓ | – | – | – | Không | B + Lệch hàng |  |
| 1942 | `BHmprXbyT` | BLF | ✓ | – | – | – | Không | B + Lai A+B |  |
| 1943 | `BHmprXbsT` | BLF | ✓ | – | – | – | Không | B + Song song |  |
| 1944 | `BHmprXaxT` | BLF | ✓ | – | – | – | Không | A + Xoay 180° | `BHmprXxoT` |
| 1945 | `BHmprXalT` | BLF | ✓ | – | – | – | Không | A + Lệch hàng | `BHmprXloT` |
| 1946 | `BHmprXayT` | BLF | ✓ | – | – | – | Không | A + Lai A+B |  |
| 1947 | `BHmprXasT` | BLF | ✓ | – | – | – | Không | A + Song song |  |
| 1948 | `BHmprXxlT` | BLF | ✓ | – | – | – | Không | Xoay 180° + Lệch hàng |  |
| 1949 | `BHmprXxyT` | BLF | ✓ | – | – | – | Không | Xoay 180° + Lai A+B |  |
| 1950 | `BHmprXxsT` | BLF | ✓ | – | – | – | Không | Xoay 180° + Song song |  |
| 1951 | `BHmprXlyT` | BLF | ✓ | – | – | – | Không | Lệch hàng + Lai A+B |  |
| 1952 | `BHmprXlsT` | BLF | ✓ | – | – | – | Không | Lệch hàng + Song song |  |
| 1953 | `BHmprXysT` | BLF | ✓ | – | – | – | Không | Lai A+B + Song song |  |
| 1954 | `BHmprGboT` | BLF | ✓ | – | – | – | GA | B | `BHmPrGboT` |
| 1955 | `BHmprGaoT` | BLF | ✓ | – | – | – | GA | A |  |
| 1956 | `BHmprGxoT` | BLF | ✓ | – | – | – | GA | Xoay 180° |  |
| 1957 | `BHmprGloT` | BLF | ✓ | – | – | – | GA | Lệch hàng |  |
| 1958 | `BHmprGyoT` | BLF | ✓ | – | – | – | GA | Lai A+B |  |
| 1959 | `BHmprGsoT` | BLF | ✓ | – | – | – | GA | Song song |  |
| 1960 | `BHmprGbaT` | BLF | ✓ | – | – | – | GA | B + A |  |
| 1961 | `BHmprGbxT` | BLF | ✓ | – | – | – | GA | B + Xoay 180° |  |
| 1962 | `BHmprGblT` | BLF | ✓ | – | – | – | GA | B + Lệch hàng |  |
| 1963 | `BHmprGbyT` | BLF | ✓ | – | – | – | GA | B + Lai A+B |  |
| 1964 | `BHmprGbsT` | BLF | ✓ | – | – | – | GA | B + Song song |  |
| 1965 | `BHmprGaxT` | BLF | ✓ | – | – | – | GA | A + Xoay 180° | `BHmprGxoT` |
| 1966 | `BHmprGalT` | BLF | ✓ | – | – | – | GA | A + Lệch hàng | `BHmprGloT` |
| 1967 | `BHmprGayT` | BLF | ✓ | – | – | – | GA | A + Lai A+B |  |
| 1968 | `BHmprGasT` | BLF | ✓ | – | – | – | GA | A + Song song |  |
| 1969 | `BHmprGxlT` | BLF | ✓ | – | – | – | GA | Xoay 180° + Lệch hàng |  |
| 1970 | `BHmprGxyT` | BLF | ✓ | – | – | – | GA | Xoay 180° + Lai A+B |  |
| 1971 | `BHmprGxsT` | BLF | ✓ | – | – | – | GA | Xoay 180° + Song song |  |
| 1972 | `BHmprGlyT` | BLF | ✓ | – | – | – | GA | Lệch hàng + Lai A+B |  |
| 1973 | `BHmprGlsT` | BLF | ✓ | – | – | – | GA | Lệch hàng + Song song |  |
| 1974 | `BHmprGysT` | BLF | ✓ | – | – | – | GA | Lai A+B + Song song |  |
| 1975 | `BHmprSboT` | BLF | ✓ | – | – | – | SA | B | `BHmPrSboT` |
| 1976 | `BHmprSaoT` | BLF | ✓ | – | – | – | SA | A |  |
| 1977 | `BHmprSxoT` | BLF | ✓ | – | – | – | SA | Xoay 180° |  |
| 1978 | `BHmprSloT` | BLF | ✓ | – | – | – | SA | Lệch hàng |  |
| 1979 | `BHmprSyoT` | BLF | ✓ | – | – | – | SA | Lai A+B |  |
| 1980 | `BHmprSsoT` | BLF | ✓ | – | – | – | SA | Song song |  |
| 1981 | `BHmprSbaT` | BLF | ✓ | – | – | – | SA | B + A |  |
| 1982 | `BHmprSbxT` | BLF | ✓ | – | – | – | SA | B + Xoay 180° |  |
| 1983 | `BHmprSblT` | BLF | ✓ | – | – | – | SA | B + Lệch hàng |  |
| 1984 | `BHmprSbyT` | BLF | ✓ | – | – | – | SA | B + Lai A+B |  |
| 1985 | `BHmprSbsT` | BLF | ✓ | – | – | – | SA | B + Song song |  |
| 1986 | `BHmprSaxT` | BLF | ✓ | – | – | – | SA | A + Xoay 180° | `BHmprSxoT` |
| 1987 | `BHmprSalT` | BLF | ✓ | – | – | – | SA | A + Lệch hàng | `BHmprSloT` |
| 1988 | `BHmprSayT` | BLF | ✓ | – | – | – | SA | A + Lai A+B |  |
| 1989 | `BHmprSasT` | BLF | ✓ | – | – | – | SA | A + Song song |  |
| 1990 | `BHmprSxlT` | BLF | ✓ | – | – | – | SA | Xoay 180° + Lệch hàng |  |
| 1991 | `BHmprSxyT` | BLF | ✓ | – | – | – | SA | Xoay 180° + Lai A+B |  |
| 1992 | `BHmprSxsT` | BLF | ✓ | – | – | – | SA | Xoay 180° + Song song |  |
| 1993 | `BHmprSlyT` | BLF | ✓ | – | – | – | SA | Lệch hàng + Lai A+B |  |
| 1994 | `BHmprSlsT` | BLF | ✓ | – | – | – | SA | Lệch hàng + Song song |  |
| 1995 | `BHmprSysT` | BLF | ✓ | – | – | – | SA | Lai A+B + Song song |  |
| 1996 | `BHmprQboT` | BLF | ✓ | – | – | – | GA→SA | B | `BHmPrQboT` |
| 1997 | `BHmprQaoT` | BLF | ✓ | – | – | – | GA→SA | A |  |
| 1998 | `BHmprQxoT` | BLF | ✓ | – | – | – | GA→SA | Xoay 180° |  |
| 1999 | `BHmprQloT` | BLF | ✓ | – | – | – | GA→SA | Lệch hàng |  |
| 2000 | `BHmprQyoT` | BLF | ✓ | – | – | – | GA→SA | Lai A+B |  |
| 2001 | `BHmprQsoT` | BLF | ✓ | – | – | – | GA→SA | Song song |  |
| 2002 | `BHmprQbaT` | BLF | ✓ | – | – | – | GA→SA | B + A |  |
| 2003 | `BHmprQbxT` | BLF | ✓ | – | – | – | GA→SA | B + Xoay 180° |  |
| 2004 | `BHmprQblT` | BLF | ✓ | – | – | – | GA→SA | B + Lệch hàng |  |
| 2005 | `BHmprQbyT` | BLF | ✓ | – | – | – | GA→SA | B + Lai A+B |  |
| 2006 | `BHmprQbsT` | BLF | ✓ | – | – | – | GA→SA | B + Song song |  |
| 2007 | `BHmprQaxT` | BLF | ✓ | – | – | – | GA→SA | A + Xoay 180° | `BHmprQxoT` |
| 2008 | `BHmprQalT` | BLF | ✓ | – | – | – | GA→SA | A + Lệch hàng | `BHmprQloT` |
| 2009 | `BHmprQayT` | BLF | ✓ | – | – | – | GA→SA | A + Lai A+B |  |
| 2010 | `BHmprQasT` | BLF | ✓ | – | – | – | GA→SA | A + Song song |  |
| 2011 | `BHmprQxlT` | BLF | ✓ | – | – | – | GA→SA | Xoay 180° + Lệch hàng |  |
| 2012 | `BHmprQxyT` | BLF | ✓ | – | – | – | GA→SA | Xoay 180° + Lai A+B |  |
| 2013 | `BHmprQxsT` | BLF | ✓ | – | – | – | GA→SA | Xoay 180° + Song song |  |
| 2014 | `BHmprQlyT` | BLF | ✓ | – | – | – | GA→SA | Lệch hàng + Lai A+B |  |
| 2015 | `BHmprQlsT` | BLF | ✓ | – | – | – | GA→SA | Lệch hàng + Song song |  |
| 2016 | `BHmprQysT` | BLF | ✓ | – | – | – | GA→SA | Lai A+B + Song song |  |
| 2017 | `BhMPRXboT` | BLF | – | ✓ | ✓ | ✓ | Không | B |  |
| 2018 | `BhMPRXaoT` | BLF | – | ✓ | ✓ | ✓ | Không | A |  |
| 2019 | `BhMPRXxoT` | BLF | – | ✓ | ✓ | ✓ | Không | Xoay 180° |  |
| 2020 | `BhMPRXloT` | BLF | – | ✓ | ✓ | ✓ | Không | Lệch hàng |  |
| 2021 | `BhMPRXyoT` | BLF | – | ✓ | ✓ | ✓ | Không | Lai A+B |  |
| 2022 | `BhMPRXsoT` | BLF | – | ✓ | ✓ | ✓ | Không | Song song |  |
| 2023 | `BhMPRXbaT` | BLF | – | ✓ | ✓ | ✓ | Không | B + A |  |
| 2024 | `BhMPRXbxT` | BLF | – | ✓ | ✓ | ✓ | Không | B + Xoay 180° |  |
| 2025 | `BhMPRXblT` | BLF | – | ✓ | ✓ | ✓ | Không | B + Lệch hàng |  |
| 2026 | `BhMPRXbyT` | BLF | – | ✓ | ✓ | ✓ | Không | B + Lai A+B |  |
| 2027 | `BhMPRXbsT` | BLF | – | ✓ | ✓ | ✓ | Không | B + Song song |  |
| 2028 | `BhMPRXaxT` | BLF | – | ✓ | ✓ | ✓ | Không | A + Xoay 180° | `BhMPRXxoT` |
| 2029 | `BhMPRXalT` | BLF | – | ✓ | ✓ | ✓ | Không | A + Lệch hàng | `BhMPRXloT` |
| 2030 | `BhMPRXayT` | BLF | – | ✓ | ✓ | ✓ | Không | A + Lai A+B |  |
| 2031 | `BhMPRXasT` | BLF | – | ✓ | ✓ | ✓ | Không | A + Song song |  |
| 2032 | `BhMPRXxlT` | BLF | – | ✓ | ✓ | ✓ | Không | Xoay 180° + Lệch hàng |  |
| 2033 | `BhMPRXxyT` | BLF | – | ✓ | ✓ | ✓ | Không | Xoay 180° + Lai A+B |  |
| 2034 | `BhMPRXxsT` | BLF | – | ✓ | ✓ | ✓ | Không | Xoay 180° + Song song |  |
| 2035 | `BhMPRXlyT` | BLF | – | ✓ | ✓ | ✓ | Không | Lệch hàng + Lai A+B |  |
| 2036 | `BhMPRXlsT` | BLF | – | ✓ | ✓ | ✓ | Không | Lệch hàng + Song song |  |
| 2037 | `BhMPRXysT` | BLF | – | ✓ | ✓ | ✓ | Không | Lai A+B + Song song |  |
| 2038 | `BhMPRGboT` | BLF | – | ✓ | ✓ | ✓ | GA | B |  |
| 2039 | `BhMPRGaoT` | BLF | – | ✓ | ✓ | ✓ | GA | A |  |
| 2040 | `BhMPRGxoT` | BLF | – | ✓ | ✓ | ✓ | GA | Xoay 180° |  |
| 2041 | `BhMPRGloT` | BLF | – | ✓ | ✓ | ✓ | GA | Lệch hàng |  |
| 2042 | `BhMPRGyoT` | BLF | – | ✓ | ✓ | ✓ | GA | Lai A+B |  |
| 2043 | `BhMPRGsoT` | BLF | – | ✓ | ✓ | ✓ | GA | Song song |  |
| 2044 | `BhMPRGbaT` | BLF | – | ✓ | ✓ | ✓ | GA | B + A |  |
| 2045 | `BhMPRGbxT` | BLF | – | ✓ | ✓ | ✓ | GA | B + Xoay 180° |  |
| 2046 | `BhMPRGblT` | BLF | – | ✓ | ✓ | ✓ | GA | B + Lệch hàng |  |
| 2047 | `BhMPRGbyT` | BLF | – | ✓ | ✓ | ✓ | GA | B + Lai A+B |  |
| 2048 | `BhMPRGbsT` | BLF | – | ✓ | ✓ | ✓ | GA | B + Song song |  |
| 2049 | `BhMPRGaxT` | BLF | – | ✓ | ✓ | ✓ | GA | A + Xoay 180° | `BhMPRGxoT` |
| 2050 | `BhMPRGalT` | BLF | – | ✓ | ✓ | ✓ | GA | A + Lệch hàng | `BhMPRGloT` |
| 2051 | `BhMPRGayT` | BLF | – | ✓ | ✓ | ✓ | GA | A + Lai A+B |  |
| 2052 | `BhMPRGasT` | BLF | – | ✓ | ✓ | ✓ | GA | A + Song song |  |
| 2053 | `BhMPRGxlT` | BLF | – | ✓ | ✓ | ✓ | GA | Xoay 180° + Lệch hàng |  |
| 2054 | `BhMPRGxyT` | BLF | – | ✓ | ✓ | ✓ | GA | Xoay 180° + Lai A+B |  |
| 2055 | `BhMPRGxsT` | BLF | – | ✓ | ✓ | ✓ | GA | Xoay 180° + Song song |  |
| 2056 | `BhMPRGlyT` | BLF | – | ✓ | ✓ | ✓ | GA | Lệch hàng + Lai A+B |  |
| 2057 | `BhMPRGlsT` | BLF | – | ✓ | ✓ | ✓ | GA | Lệch hàng + Song song |  |
| 2058 | `BhMPRGysT` | BLF | – | ✓ | ✓ | ✓ | GA | Lai A+B + Song song |  |
| 2059 | `BhMPRSboT` | BLF | – | ✓ | ✓ | ✓ | SA | B |  |
| 2060 | `BhMPRSaoT` | BLF | – | ✓ | ✓ | ✓ | SA | A |  |
| 2061 | `BhMPRSxoT` | BLF | – | ✓ | ✓ | ✓ | SA | Xoay 180° |  |
| 2062 | `BhMPRSloT` | BLF | – | ✓ | ✓ | ✓ | SA | Lệch hàng |  |
| 2063 | `BhMPRSyoT` | BLF | – | ✓ | ✓ | ✓ | SA | Lai A+B |  |
| 2064 | `BhMPRSsoT` | BLF | – | ✓ | ✓ | ✓ | SA | Song song |  |
| 2065 | `BhMPRSbaT` | BLF | – | ✓ | ✓ | ✓ | SA | B + A |  |
| 2066 | `BhMPRSbxT` | BLF | – | ✓ | ✓ | ✓ | SA | B + Xoay 180° |  |
| 2067 | `BhMPRSblT` | BLF | – | ✓ | ✓ | ✓ | SA | B + Lệch hàng |  |
| 2068 | `BhMPRSbyT` | BLF | – | ✓ | ✓ | ✓ | SA | B + Lai A+B |  |
| 2069 | `BhMPRSbsT` | BLF | – | ✓ | ✓ | ✓ | SA | B + Song song |  |
| 2070 | `BhMPRSaxT` | BLF | – | ✓ | ✓ | ✓ | SA | A + Xoay 180° | `BhMPRSxoT` |
| 2071 | `BhMPRSalT` | BLF | – | ✓ | ✓ | ✓ | SA | A + Lệch hàng | `BhMPRSloT` |
| 2072 | `BhMPRSayT` | BLF | – | ✓ | ✓ | ✓ | SA | A + Lai A+B |  |
| 2073 | `BhMPRSasT` | BLF | – | ✓ | ✓ | ✓ | SA | A + Song song |  |
| 2074 | `BhMPRSxlT` | BLF | – | ✓ | ✓ | ✓ | SA | Xoay 180° + Lệch hàng |  |
| 2075 | `BhMPRSxyT` | BLF | – | ✓ | ✓ | ✓ | SA | Xoay 180° + Lai A+B |  |
| 2076 | `BhMPRSxsT` | BLF | – | ✓ | ✓ | ✓ | SA | Xoay 180° + Song song |  |
| 2077 | `BhMPRSlyT` | BLF | – | ✓ | ✓ | ✓ | SA | Lệch hàng + Lai A+B |  |
| 2078 | `BhMPRSlsT` | BLF | – | ✓ | ✓ | ✓ | SA | Lệch hàng + Song song |  |
| 2079 | `BhMPRSysT` | BLF | – | ✓ | ✓ | ✓ | SA | Lai A+B + Song song |  |
| 2080 | `BhMPRQboT` | BLF | – | ✓ | ✓ | ✓ | GA→SA | B |  |
| 2081 | `BhMPRQaoT` | BLF | – | ✓ | ✓ | ✓ | GA→SA | A |  |
| 2082 | `BhMPRQxoT` | BLF | – | ✓ | ✓ | ✓ | GA→SA | Xoay 180° |  |
| 2083 | `BhMPRQloT` | BLF | – | ✓ | ✓ | ✓ | GA→SA | Lệch hàng |  |
| 2084 | `BhMPRQyoT` | BLF | – | ✓ | ✓ | ✓ | GA→SA | Lai A+B |  |
| 2085 | `BhMPRQsoT` | BLF | – | ✓ | ✓ | ✓ | GA→SA | Song song |  |
| 2086 | `BhMPRQbaT` | BLF | – | ✓ | ✓ | ✓ | GA→SA | B + A |  |
| 2087 | `BhMPRQbxT` | BLF | – | ✓ | ✓ | ✓ | GA→SA | B + Xoay 180° |  |
| 2088 | `BhMPRQblT` | BLF | – | ✓ | ✓ | ✓ | GA→SA | B + Lệch hàng |  |
| 2089 | `BhMPRQbyT` | BLF | – | ✓ | ✓ | ✓ | GA→SA | B + Lai A+B |  |
| 2090 | `BhMPRQbsT` | BLF | – | ✓ | ✓ | ✓ | GA→SA | B + Song song |  |
| 2091 | `BhMPRQaxT` | BLF | – | ✓ | ✓ | ✓ | GA→SA | A + Xoay 180° | `BhMPRQxoT` |
| 2092 | `BhMPRQalT` | BLF | – | ✓ | ✓ | ✓ | GA→SA | A + Lệch hàng | `BhMPRQloT` |
| 2093 | `BhMPRQayT` | BLF | – | ✓ | ✓ | ✓ | GA→SA | A + Lai A+B |  |
| 2094 | `BhMPRQasT` | BLF | – | ✓ | ✓ | ✓ | GA→SA | A + Song song |  |
| 2095 | `BhMPRQxlT` | BLF | – | ✓ | ✓ | ✓ | GA→SA | Xoay 180° + Lệch hàng |  |
| 2096 | `BhMPRQxyT` | BLF | – | ✓ | ✓ | ✓ | GA→SA | Xoay 180° + Lai A+B |  |
| 2097 | `BhMPRQxsT` | BLF | – | ✓ | ✓ | ✓ | GA→SA | Xoay 180° + Song song |  |
| 2098 | `BhMPRQlyT` | BLF | – | ✓ | ✓ | ✓ | GA→SA | Lệch hàng + Lai A+B |  |
| 2099 | `BhMPRQlsT` | BLF | – | ✓ | ✓ | ✓ | GA→SA | Lệch hàng + Song song |  |
| 2100 | `BhMPRQysT` | BLF | – | ✓ | ✓ | ✓ | GA→SA | Lai A+B + Song song |  |
| 2101 | `BhMPrXboT` | BLF | – | ✓ | ✓ | – | Không | B |  |
| 2102 | `BhMPrXaoT` | BLF | – | ✓ | ✓ | – | Không | A |  |
| 2103 | `BhMPrXxoT` | BLF | – | ✓ | ✓ | – | Không | Xoay 180° |  |
| 2104 | `BhMPrXloT` | BLF | – | ✓ | ✓ | – | Không | Lệch hàng |  |
| 2105 | `BhMPrXyoT` | BLF | – | ✓ | ✓ | – | Không | Lai A+B |  |
| 2106 | `BhMPrXsoT` | BLF | – | ✓ | ✓ | – | Không | Song song |  |
| 2107 | `BhMPrXbaT` | BLF | – | ✓ | ✓ | – | Không | B + A |  |
| 2108 | `BhMPrXbxT` | BLF | – | ✓ | ✓ | – | Không | B + Xoay 180° |  |
| 2109 | `BhMPrXblT` | BLF | – | ✓ | ✓ | – | Không | B + Lệch hàng |  |
| 2110 | `BhMPrXbyT` | BLF | – | ✓ | ✓ | – | Không | B + Lai A+B |  |
| 2111 | `BhMPrXbsT` | BLF | – | ✓ | ✓ | – | Không | B + Song song |  |
| 2112 | `BhMPrXaxT` | BLF | – | ✓ | ✓ | – | Không | A + Xoay 180° | `BhMPrXxoT` |
| 2113 | `BhMPrXalT` | BLF | – | ✓ | ✓ | – | Không | A + Lệch hàng | `BhMPrXloT` |
| 2114 | `BhMPrXayT` | BLF | – | ✓ | ✓ | – | Không | A + Lai A+B |  |
| 2115 | `BhMPrXasT` | BLF | – | ✓ | ✓ | – | Không | A + Song song |  |
| 2116 | `BhMPrXxlT` | BLF | – | ✓ | ✓ | – | Không | Xoay 180° + Lệch hàng |  |
| 2117 | `BhMPrXxyT` | BLF | – | ✓ | ✓ | – | Không | Xoay 180° + Lai A+B |  |
| 2118 | `BhMPrXxsT` | BLF | – | ✓ | ✓ | – | Không | Xoay 180° + Song song |  |
| 2119 | `BhMPrXlyT` | BLF | – | ✓ | ✓ | – | Không | Lệch hàng + Lai A+B |  |
| 2120 | `BhMPrXlsT` | BLF | – | ✓ | ✓ | – | Không | Lệch hàng + Song song |  |
| 2121 | `BhMPrXysT` | BLF | – | ✓ | ✓ | – | Không | Lai A+B + Song song |  |
| 2122 | `BhMPrGboT` | BLF | – | ✓ | ✓ | – | GA | B |  |
| 2123 | `BhMPrGaoT` | BLF | – | ✓ | ✓ | – | GA | A |  |
| 2124 | `BhMPrGxoT` | BLF | – | ✓ | ✓ | – | GA | Xoay 180° |  |
| 2125 | `BhMPrGloT` | BLF | – | ✓ | ✓ | – | GA | Lệch hàng |  |
| 2126 | `BhMPrGyoT` | BLF | – | ✓ | ✓ | – | GA | Lai A+B |  |
| 2127 | `BhMPrGsoT` | BLF | – | ✓ | ✓ | – | GA | Song song |  |
| 2128 | `BhMPrGbaT` | BLF | – | ✓ | ✓ | – | GA | B + A |  |
| 2129 | `BhMPrGbxT` | BLF | – | ✓ | ✓ | – | GA | B + Xoay 180° |  |
| 2130 | `BhMPrGblT` | BLF | – | ✓ | ✓ | – | GA | B + Lệch hàng |  |
| 2131 | `BhMPrGbyT` | BLF | – | ✓ | ✓ | – | GA | B + Lai A+B |  |
| 2132 | `BhMPrGbsT` | BLF | – | ✓ | ✓ | – | GA | B + Song song |  |
| 2133 | `BhMPrGaxT` | BLF | – | ✓ | ✓ | – | GA | A + Xoay 180° | `BhMPrGxoT` |
| 2134 | `BhMPrGalT` | BLF | – | ✓ | ✓ | – | GA | A + Lệch hàng | `BhMPrGloT` |
| 2135 | `BhMPrGayT` | BLF | – | ✓ | ✓ | – | GA | A + Lai A+B |  |
| 2136 | `BhMPrGasT` | BLF | – | ✓ | ✓ | – | GA | A + Song song |  |
| 2137 | `BhMPrGxlT` | BLF | – | ✓ | ✓ | – | GA | Xoay 180° + Lệch hàng |  |
| 2138 | `BhMPrGxyT` | BLF | – | ✓ | ✓ | – | GA | Xoay 180° + Lai A+B |  |
| 2139 | `BhMPrGxsT` | BLF | – | ✓ | ✓ | – | GA | Xoay 180° + Song song |  |
| 2140 | `BhMPrGlyT` | BLF | – | ✓ | ✓ | – | GA | Lệch hàng + Lai A+B |  |
| 2141 | `BhMPrGlsT` | BLF | – | ✓ | ✓ | – | GA | Lệch hàng + Song song |  |
| 2142 | `BhMPrGysT` | BLF | – | ✓ | ✓ | – | GA | Lai A+B + Song song |  |
| 2143 | `BhMPrSboT` | BLF | – | ✓ | ✓ | – | SA | B |  |
| 2144 | `BhMPrSaoT` | BLF | – | ✓ | ✓ | – | SA | A |  |
| 2145 | `BhMPrSxoT` | BLF | – | ✓ | ✓ | – | SA | Xoay 180° |  |
| 2146 | `BhMPrSloT` | BLF | – | ✓ | ✓ | – | SA | Lệch hàng |  |
| 2147 | `BhMPrSyoT` | BLF | – | ✓ | ✓ | – | SA | Lai A+B |  |
| 2148 | `BhMPrSsoT` | BLF | – | ✓ | ✓ | – | SA | Song song |  |
| 2149 | `BhMPrSbaT` | BLF | – | ✓ | ✓ | – | SA | B + A |  |
| 2150 | `BhMPrSbxT` | BLF | – | ✓ | ✓ | – | SA | B + Xoay 180° |  |
| 2151 | `BhMPrSblT` | BLF | – | ✓ | ✓ | – | SA | B + Lệch hàng |  |
| 2152 | `BhMPrSbyT` | BLF | – | ✓ | ✓ | – | SA | B + Lai A+B |  |
| 2153 | `BhMPrSbsT` | BLF | – | ✓ | ✓ | – | SA | B + Song song |  |
| 2154 | `BhMPrSaxT` | BLF | – | ✓ | ✓ | – | SA | A + Xoay 180° | `BhMPrSxoT` |
| 2155 | `BhMPrSalT` | BLF | – | ✓ | ✓ | – | SA | A + Lệch hàng | `BhMPrSloT` |
| 2156 | `BhMPrSayT` | BLF | – | ✓ | ✓ | – | SA | A + Lai A+B |  |
| 2157 | `BhMPrSasT` | BLF | – | ✓ | ✓ | – | SA | A + Song song |  |
| 2158 | `BhMPrSxlT` | BLF | – | ✓ | ✓ | – | SA | Xoay 180° + Lệch hàng |  |
| 2159 | `BhMPrSxyT` | BLF | – | ✓ | ✓ | – | SA | Xoay 180° + Lai A+B |  |
| 2160 | `BhMPrSxsT` | BLF | – | ✓ | ✓ | – | SA | Xoay 180° + Song song |  |
| 2161 | `BhMPrSlyT` | BLF | – | ✓ | ✓ | – | SA | Lệch hàng + Lai A+B |  |
| 2162 | `BhMPrSlsT` | BLF | – | ✓ | ✓ | – | SA | Lệch hàng + Song song |  |
| 2163 | `BhMPrSysT` | BLF | – | ✓ | ✓ | – | SA | Lai A+B + Song song |  |
| 2164 | `BhMPrQboT` | BLF | – | ✓ | ✓ | – | GA→SA | B |  |
| 2165 | `BhMPrQaoT` | BLF | – | ✓ | ✓ | – | GA→SA | A |  |
| 2166 | `BhMPrQxoT` | BLF | – | ✓ | ✓ | – | GA→SA | Xoay 180° |  |
| 2167 | `BhMPrQloT` | BLF | – | ✓ | ✓ | – | GA→SA | Lệch hàng |  |
| 2168 | `BhMPrQyoT` | BLF | – | ✓ | ✓ | – | GA→SA | Lai A+B |  |
| 2169 | `BhMPrQsoT` | BLF | – | ✓ | ✓ | – | GA→SA | Song song |  |
| 2170 | `BhMPrQbaT` | BLF | – | ✓ | ✓ | – | GA→SA | B + A |  |
| 2171 | `BhMPrQbxT` | BLF | – | ✓ | ✓ | – | GA→SA | B + Xoay 180° |  |
| 2172 | `BhMPrQblT` | BLF | – | ✓ | ✓ | – | GA→SA | B + Lệch hàng |  |
| 2173 | `BhMPrQbyT` | BLF | – | ✓ | ✓ | – | GA→SA | B + Lai A+B |  |
| 2174 | `BhMPrQbsT` | BLF | – | ✓ | ✓ | – | GA→SA | B + Song song |  |
| 2175 | `BhMPrQaxT` | BLF | – | ✓ | ✓ | – | GA→SA | A + Xoay 180° | `BhMPrQxoT` |
| 2176 | `BhMPrQalT` | BLF | – | ✓ | ✓ | – | GA→SA | A + Lệch hàng | `BhMPrQloT` |
| 2177 | `BhMPrQayT` | BLF | – | ✓ | ✓ | – | GA→SA | A + Lai A+B |  |
| 2178 | `BhMPrQasT` | BLF | – | ✓ | ✓ | – | GA→SA | A + Song song |  |
| 2179 | `BhMPrQxlT` | BLF | – | ✓ | ✓ | – | GA→SA | Xoay 180° + Lệch hàng |  |
| 2180 | `BhMPrQxyT` | BLF | – | ✓ | ✓ | – | GA→SA | Xoay 180° + Lai A+B |  |
| 2181 | `BhMPrQxsT` | BLF | – | ✓ | ✓ | – | GA→SA | Xoay 180° + Song song |  |
| 2182 | `BhMPrQlyT` | BLF | – | ✓ | ✓ | – | GA→SA | Lệch hàng + Lai A+B |  |
| 2183 | `BhMPrQlsT` | BLF | – | ✓ | ✓ | – | GA→SA | Lệch hàng + Song song |  |
| 2184 | `BhMPrQysT` | BLF | – | ✓ | ✓ | – | GA→SA | Lai A+B + Song song |  |
| 2185 | `BhMpRXboT` | BLF | – | ✓ | – | ✓ | Không | B |  |
| 2186 | `BhMpRXaoT` | BLF | – | ✓ | – | ✓ | Không | A |  |
| 2187 | `BhMpRXxoT` | BLF | – | ✓ | – | ✓ | Không | Xoay 180° |  |
| 2188 | `BhMpRXloT` | BLF | – | ✓ | – | ✓ | Không | Lệch hàng |  |
| 2189 | `BhMpRXyoT` | BLF | – | ✓ | – | ✓ | Không | Lai A+B |  |
| 2190 | `BhMpRXsoT` | BLF | – | ✓ | – | ✓ | Không | Song song |  |
| 2191 | `BhMpRXbaT` | BLF | – | ✓ | – | ✓ | Không | B + A |  |
| 2192 | `BhMpRXbxT` | BLF | – | ✓ | – | ✓ | Không | B + Xoay 180° |  |
| 2193 | `BhMpRXblT` | BLF | – | ✓ | – | ✓ | Không | B + Lệch hàng |  |
| 2194 | `BhMpRXbyT` | BLF | – | ✓ | – | ✓ | Không | B + Lai A+B |  |
| 2195 | `BhMpRXbsT` | BLF | – | ✓ | – | ✓ | Không | B + Song song |  |
| 2196 | `BhMpRXaxT` | BLF | – | ✓ | – | ✓ | Không | A + Xoay 180° | `BhMpRXxoT` |
| 2197 | `BhMpRXalT` | BLF | – | ✓ | – | ✓ | Không | A + Lệch hàng | `BhMpRXloT` |
| 2198 | `BhMpRXayT` | BLF | – | ✓ | – | ✓ | Không | A + Lai A+B |  |
| 2199 | `BhMpRXasT` | BLF | – | ✓ | – | ✓ | Không | A + Song song |  |
| 2200 | `BhMpRXxlT` | BLF | – | ✓ | – | ✓ | Không | Xoay 180° + Lệch hàng |  |
| 2201 | `BhMpRXxyT` | BLF | – | ✓ | – | ✓ | Không | Xoay 180° + Lai A+B |  |
| 2202 | `BhMpRXxsT` | BLF | – | ✓ | – | ✓ | Không | Xoay 180° + Song song |  |
| 2203 | `BhMpRXlyT` | BLF | – | ✓ | – | ✓ | Không | Lệch hàng + Lai A+B |  |
| 2204 | `BhMpRXlsT` | BLF | – | ✓ | – | ✓ | Không | Lệch hàng + Song song |  |
| 2205 | `BhMpRXysT` | BLF | – | ✓ | – | ✓ | Không | Lai A+B + Song song |  |
| 2206 | `BhMpRGboT` | BLF | – | ✓ | – | ✓ | GA | B | `BhMPRGboT` |
| 2207 | `BhMpRGaoT` | BLF | – | ✓ | – | ✓ | GA | A |  |
| 2208 | `BhMpRGxoT` | BLF | – | ✓ | – | ✓ | GA | Xoay 180° |  |
| 2209 | `BhMpRGloT` | BLF | – | ✓ | – | ✓ | GA | Lệch hàng |  |
| 2210 | `BhMpRGyoT` | BLF | – | ✓ | – | ✓ | GA | Lai A+B |  |
| 2211 | `BhMpRGsoT` | BLF | – | ✓ | – | ✓ | GA | Song song |  |
| 2212 | `BhMpRGbaT` | BLF | – | ✓ | – | ✓ | GA | B + A |  |
| 2213 | `BhMpRGbxT` | BLF | – | ✓ | – | ✓ | GA | B + Xoay 180° |  |
| 2214 | `BhMpRGblT` | BLF | – | ✓ | – | ✓ | GA | B + Lệch hàng |  |
| 2215 | `BhMpRGbyT` | BLF | – | ✓ | – | ✓ | GA | B + Lai A+B |  |
| 2216 | `BhMpRGbsT` | BLF | – | ✓ | – | ✓ | GA | B + Song song |  |
| 2217 | `BhMpRGaxT` | BLF | – | ✓ | – | ✓ | GA | A + Xoay 180° | `BhMpRGxoT` |
| 2218 | `BhMpRGalT` | BLF | – | ✓ | – | ✓ | GA | A + Lệch hàng | `BhMpRGloT` |
| 2219 | `BhMpRGayT` | BLF | – | ✓ | – | ✓ | GA | A + Lai A+B |  |
| 2220 | `BhMpRGasT` | BLF | – | ✓ | – | ✓ | GA | A + Song song |  |
| 2221 | `BhMpRGxlT` | BLF | – | ✓ | – | ✓ | GA | Xoay 180° + Lệch hàng |  |
| 2222 | `BhMpRGxyT` | BLF | – | ✓ | – | ✓ | GA | Xoay 180° + Lai A+B |  |
| 2223 | `BhMpRGxsT` | BLF | – | ✓ | – | ✓ | GA | Xoay 180° + Song song |  |
| 2224 | `BhMpRGlyT` | BLF | – | ✓ | – | ✓ | GA | Lệch hàng + Lai A+B |  |
| 2225 | `BhMpRGlsT` | BLF | – | ✓ | – | ✓ | GA | Lệch hàng + Song song |  |
| 2226 | `BhMpRGysT` | BLF | – | ✓ | – | ✓ | GA | Lai A+B + Song song |  |
| 2227 | `BhMpRSboT` | BLF | – | ✓ | – | ✓ | SA | B | `BhMPRSboT` |
| 2228 | `BhMpRSaoT` | BLF | – | ✓ | – | ✓ | SA | A |  |
| 2229 | `BhMpRSxoT` | BLF | – | ✓ | – | ✓ | SA | Xoay 180° |  |
| 2230 | `BhMpRSloT` | BLF | – | ✓ | – | ✓ | SA | Lệch hàng |  |
| 2231 | `BhMpRSyoT` | BLF | – | ✓ | – | ✓ | SA | Lai A+B |  |
| 2232 | `BhMpRSsoT` | BLF | – | ✓ | – | ✓ | SA | Song song |  |
| 2233 | `BhMpRSbaT` | BLF | – | ✓ | – | ✓ | SA | B + A |  |
| 2234 | `BhMpRSbxT` | BLF | – | ✓ | – | ✓ | SA | B + Xoay 180° |  |
| 2235 | `BhMpRSblT` | BLF | – | ✓ | – | ✓ | SA | B + Lệch hàng |  |
| 2236 | `BhMpRSbyT` | BLF | – | ✓ | – | ✓ | SA | B + Lai A+B |  |
| 2237 | `BhMpRSbsT` | BLF | – | ✓ | – | ✓ | SA | B + Song song |  |
| 2238 | `BhMpRSaxT` | BLF | – | ✓ | – | ✓ | SA | A + Xoay 180° | `BhMpRSxoT` |
| 2239 | `BhMpRSalT` | BLF | – | ✓ | – | ✓ | SA | A + Lệch hàng | `BhMpRSloT` |
| 2240 | `BhMpRSayT` | BLF | – | ✓ | – | ✓ | SA | A + Lai A+B |  |
| 2241 | `BhMpRSasT` | BLF | – | ✓ | – | ✓ | SA | A + Song song |  |
| 2242 | `BhMpRSxlT` | BLF | – | ✓ | – | ✓ | SA | Xoay 180° + Lệch hàng |  |
| 2243 | `BhMpRSxyT` | BLF | – | ✓ | – | ✓ | SA | Xoay 180° + Lai A+B |  |
| 2244 | `BhMpRSxsT` | BLF | – | ✓ | – | ✓ | SA | Xoay 180° + Song song |  |
| 2245 | `BhMpRSlyT` | BLF | – | ✓ | – | ✓ | SA | Lệch hàng + Lai A+B |  |
| 2246 | `BhMpRSlsT` | BLF | – | ✓ | – | ✓ | SA | Lệch hàng + Song song |  |
| 2247 | `BhMpRSysT` | BLF | – | ✓ | – | ✓ | SA | Lai A+B + Song song |  |
| 2248 | `BhMpRQboT` | BLF | – | ✓ | – | ✓ | GA→SA | B | `BhMPRQboT` |
| 2249 | `BhMpRQaoT` | BLF | – | ✓ | – | ✓ | GA→SA | A |  |
| 2250 | `BhMpRQxoT` | BLF | – | ✓ | – | ✓ | GA→SA | Xoay 180° |  |
| 2251 | `BhMpRQloT` | BLF | – | ✓ | – | ✓ | GA→SA | Lệch hàng |  |
| 2252 | `BhMpRQyoT` | BLF | – | ✓ | – | ✓ | GA→SA | Lai A+B |  |
| 2253 | `BhMpRQsoT` | BLF | – | ✓ | – | ✓ | GA→SA | Song song |  |
| 2254 | `BhMpRQbaT` | BLF | – | ✓ | – | ✓ | GA→SA | B + A |  |
| 2255 | `BhMpRQbxT` | BLF | – | ✓ | – | ✓ | GA→SA | B + Xoay 180° |  |
| 2256 | `BhMpRQblT` | BLF | – | ✓ | – | ✓ | GA→SA | B + Lệch hàng |  |
| 2257 | `BhMpRQbyT` | BLF | – | ✓ | – | ✓ | GA→SA | B + Lai A+B |  |
| 2258 | `BhMpRQbsT` | BLF | – | ✓ | – | ✓ | GA→SA | B + Song song |  |
| 2259 | `BhMpRQaxT` | BLF | – | ✓ | – | ✓ | GA→SA | A + Xoay 180° | `BhMpRQxoT` |
| 2260 | `BhMpRQalT` | BLF | – | ✓ | – | ✓ | GA→SA | A + Lệch hàng | `BhMpRQloT` |
| 2261 | `BhMpRQayT` | BLF | – | ✓ | – | ✓ | GA→SA | A + Lai A+B |  |
| 2262 | `BhMpRQasT` | BLF | – | ✓ | – | ✓ | GA→SA | A + Song song |  |
| 2263 | `BhMpRQxlT` | BLF | – | ✓ | – | ✓ | GA→SA | Xoay 180° + Lệch hàng |  |
| 2264 | `BhMpRQxyT` | BLF | – | ✓ | – | ✓ | GA→SA | Xoay 180° + Lai A+B |  |
| 2265 | `BhMpRQxsT` | BLF | – | ✓ | – | ✓ | GA→SA | Xoay 180° + Song song |  |
| 2266 | `BhMpRQlyT` | BLF | – | ✓ | – | ✓ | GA→SA | Lệch hàng + Lai A+B |  |
| 2267 | `BhMpRQlsT` | BLF | – | ✓ | – | ✓ | GA→SA | Lệch hàng + Song song |  |
| 2268 | `BhMpRQysT` | BLF | – | ✓ | – | ✓ | GA→SA | Lai A+B + Song song |  |
| 2269 | `BhMprXboT` | BLF | – | ✓ | – | – | Không | B |  |
| 2270 | `BhMprXaoT` | BLF | – | ✓ | – | – | Không | A |  |
| 2271 | `BhMprXxoT` | BLF | – | ✓ | – | – | Không | Xoay 180° |  |
| 2272 | `BhMprXloT` | BLF | – | ✓ | – | – | Không | Lệch hàng |  |
| 2273 | `BhMprXyoT` | BLF | – | ✓ | – | – | Không | Lai A+B |  |
| 2274 | `BhMprXsoT` | BLF | – | ✓ | – | – | Không | Song song |  |
| 2275 | `BhMprXbaT` | BLF | – | ✓ | – | – | Không | B + A |  |
| 2276 | `BhMprXbxT` | BLF | – | ✓ | – | – | Không | B + Xoay 180° |  |
| 2277 | `BhMprXblT` | BLF | – | ✓ | – | – | Không | B + Lệch hàng |  |
| 2278 | `BhMprXbyT` | BLF | – | ✓ | – | – | Không | B + Lai A+B |  |
| 2279 | `BhMprXbsT` | BLF | – | ✓ | – | – | Không | B + Song song |  |
| 2280 | `BhMprXaxT` | BLF | – | ✓ | – | – | Không | A + Xoay 180° | `BhMprXxoT` |
| 2281 | `BhMprXalT` | BLF | – | ✓ | – | – | Không | A + Lệch hàng | `BhMprXloT` |
| 2282 | `BhMprXayT` | BLF | – | ✓ | – | – | Không | A + Lai A+B |  |
| 2283 | `BhMprXasT` | BLF | – | ✓ | – | – | Không | A + Song song |  |
| 2284 | `BhMprXxlT` | BLF | – | ✓ | – | – | Không | Xoay 180° + Lệch hàng |  |
| 2285 | `BhMprXxyT` | BLF | – | ✓ | – | – | Không | Xoay 180° + Lai A+B |  |
| 2286 | `BhMprXxsT` | BLF | – | ✓ | – | – | Không | Xoay 180° + Song song |  |
| 2287 | `BhMprXlyT` | BLF | – | ✓ | – | – | Không | Lệch hàng + Lai A+B |  |
| 2288 | `BhMprXlsT` | BLF | – | ✓ | – | – | Không | Lệch hàng + Song song |  |
| 2289 | `BhMprXysT` | BLF | – | ✓ | – | – | Không | Lai A+B + Song song |  |
| 2290 | `BhMprGboT` | BLF | – | ✓ | – | – | GA | B | `BhMPrGboT` |
| 2291 | `BhMprGaoT` | BLF | – | ✓ | – | – | GA | A |  |
| 2292 | `BhMprGxoT` | BLF | – | ✓ | – | – | GA | Xoay 180° |  |
| 2293 | `BhMprGloT` | BLF | – | ✓ | – | – | GA | Lệch hàng |  |
| 2294 | `BhMprGyoT` | BLF | – | ✓ | – | – | GA | Lai A+B |  |
| 2295 | `BhMprGsoT` | BLF | – | ✓ | – | – | GA | Song song |  |
| 2296 | `BhMprGbaT` | BLF | – | ✓ | – | – | GA | B + A |  |
| 2297 | `BhMprGbxT` | BLF | – | ✓ | – | – | GA | B + Xoay 180° |  |
| 2298 | `BhMprGblT` | BLF | – | ✓ | – | – | GA | B + Lệch hàng |  |
| 2299 | `BhMprGbyT` | BLF | – | ✓ | – | – | GA | B + Lai A+B |  |
| 2300 | `BhMprGbsT` | BLF | – | ✓ | – | – | GA | B + Song song |  |
| 2301 | `BhMprGaxT` | BLF | – | ✓ | – | – | GA | A + Xoay 180° | `BhMprGxoT` |
| 2302 | `BhMprGalT` | BLF | – | ✓ | – | – | GA | A + Lệch hàng | `BhMprGloT` |
| 2303 | `BhMprGayT` | BLF | – | ✓ | – | – | GA | A + Lai A+B |  |
| 2304 | `BhMprGasT` | BLF | – | ✓ | – | – | GA | A + Song song |  |
| 2305 | `BhMprGxlT` | BLF | – | ✓ | – | – | GA | Xoay 180° + Lệch hàng |  |
| 2306 | `BhMprGxyT` | BLF | – | ✓ | – | – | GA | Xoay 180° + Lai A+B |  |
| 2307 | `BhMprGxsT` | BLF | – | ✓ | – | – | GA | Xoay 180° + Song song |  |
| 2308 | `BhMprGlyT` | BLF | – | ✓ | – | – | GA | Lệch hàng + Lai A+B |  |
| 2309 | `BhMprGlsT` | BLF | – | ✓ | – | – | GA | Lệch hàng + Song song |  |
| 2310 | `BhMprGysT` | BLF | – | ✓ | – | – | GA | Lai A+B + Song song |  |
| 2311 | `BhMprSboT` | BLF | – | ✓ | – | – | SA | B | `BhMPrSboT` |
| 2312 | `BhMprSaoT` | BLF | – | ✓ | – | – | SA | A |  |
| 2313 | `BhMprSxoT` | BLF | – | ✓ | – | – | SA | Xoay 180° |  |
| 2314 | `BhMprSloT` | BLF | – | ✓ | – | – | SA | Lệch hàng |  |
| 2315 | `BhMprSyoT` | BLF | – | ✓ | – | – | SA | Lai A+B |  |
| 2316 | `BhMprSsoT` | BLF | – | ✓ | – | – | SA | Song song |  |
| 2317 | `BhMprSbaT` | BLF | – | ✓ | – | – | SA | B + A |  |
| 2318 | `BhMprSbxT` | BLF | – | ✓ | – | – | SA | B + Xoay 180° |  |
| 2319 | `BhMprSblT` | BLF | – | ✓ | – | – | SA | B + Lệch hàng |  |
| 2320 | `BhMprSbyT` | BLF | – | ✓ | – | – | SA | B + Lai A+B |  |
| 2321 | `BhMprSbsT` | BLF | – | ✓ | – | – | SA | B + Song song |  |
| 2322 | `BhMprSaxT` | BLF | – | ✓ | – | – | SA | A + Xoay 180° | `BhMprSxoT` |
| 2323 | `BhMprSalT` | BLF | – | ✓ | – | – | SA | A + Lệch hàng | `BhMprSloT` |
| 2324 | `BhMprSayT` | BLF | – | ✓ | – | – | SA | A + Lai A+B |  |
| 2325 | `BhMprSasT` | BLF | – | ✓ | – | – | SA | A + Song song |  |
| 2326 | `BhMprSxlT` | BLF | – | ✓ | – | – | SA | Xoay 180° + Lệch hàng |  |
| 2327 | `BhMprSxyT` | BLF | – | ✓ | – | – | SA | Xoay 180° + Lai A+B |  |
| 2328 | `BhMprSxsT` | BLF | – | ✓ | – | – | SA | Xoay 180° + Song song |  |
| 2329 | `BhMprSlyT` | BLF | – | ✓ | – | – | SA | Lệch hàng + Lai A+B |  |
| 2330 | `BhMprSlsT` | BLF | – | ✓ | – | – | SA | Lệch hàng + Song song |  |
| 2331 | `BhMprSysT` | BLF | – | ✓ | – | – | SA | Lai A+B + Song song |  |
| 2332 | `BhMprQboT` | BLF | – | ✓ | – | – | GA→SA | B | `BhMPrQboT` |
| 2333 | `BhMprQaoT` | BLF | – | ✓ | – | – | GA→SA | A |  |
| 2334 | `BhMprQxoT` | BLF | – | ✓ | – | – | GA→SA | Xoay 180° |  |
| 2335 | `BhMprQloT` | BLF | – | ✓ | – | – | GA→SA | Lệch hàng |  |
| 2336 | `BhMprQyoT` | BLF | – | ✓ | – | – | GA→SA | Lai A+B |  |
| 2337 | `BhMprQsoT` | BLF | – | ✓ | – | – | GA→SA | Song song |  |
| 2338 | `BhMprQbaT` | BLF | – | ✓ | – | – | GA→SA | B + A |  |
| 2339 | `BhMprQbxT` | BLF | – | ✓ | – | – | GA→SA | B + Xoay 180° |  |
| 2340 | `BhMprQblT` | BLF | – | ✓ | – | – | GA→SA | B + Lệch hàng |  |
| 2341 | `BhMprQbyT` | BLF | – | ✓ | – | – | GA→SA | B + Lai A+B |  |
| 2342 | `BhMprQbsT` | BLF | – | ✓ | – | – | GA→SA | B + Song song |  |
| 2343 | `BhMprQaxT` | BLF | – | ✓ | – | – | GA→SA | A + Xoay 180° | `BhMprQxoT` |
| 2344 | `BhMprQalT` | BLF | – | ✓ | – | – | GA→SA | A + Lệch hàng | `BhMprQloT` |
| 2345 | `BhMprQayT` | BLF | – | ✓ | – | – | GA→SA | A + Lai A+B |  |
| 2346 | `BhMprQasT` | BLF | – | ✓ | – | – | GA→SA | A + Song song |  |
| 2347 | `BhMprQxlT` | BLF | – | ✓ | – | – | GA→SA | Xoay 180° + Lệch hàng |  |
| 2348 | `BhMprQxyT` | BLF | – | ✓ | – | – | GA→SA | Xoay 180° + Lai A+B |  |
| 2349 | `BhMprQxsT` | BLF | – | ✓ | – | – | GA→SA | Xoay 180° + Song song |  |
| 2350 | `BhMprQlyT` | BLF | – | ✓ | – | – | GA→SA | Lệch hàng + Lai A+B |  |
| 2351 | `BhMprQlsT` | BLF | – | ✓ | – | – | GA→SA | Lệch hàng + Song song |  |
| 2352 | `BhMprQysT` | BLF | – | ✓ | – | – | GA→SA | Lai A+B + Song song |  |
| 2353 | `BhmPRXboT` | BLF | – | – | ✓ | ✓ | Không | B |  |
| 2354 | `BhmPRXaoT` | BLF | – | – | ✓ | ✓ | Không | A |  |
| 2355 | `BhmPRXxoT` | BLF | – | – | ✓ | ✓ | Không | Xoay 180° |  |
| 2356 | `BhmPRXloT` | BLF | – | – | ✓ | ✓ | Không | Lệch hàng |  |
| 2357 | `BhmPRXyoT` | BLF | – | – | ✓ | ✓ | Không | Lai A+B |  |
| 2358 | `BhmPRXsoT` | BLF | – | – | ✓ | ✓ | Không | Song song |  |
| 2359 | `BhmPRXbaT` | BLF | – | – | ✓ | ✓ | Không | B + A |  |
| 2360 | `BhmPRXbxT` | BLF | – | – | ✓ | ✓ | Không | B + Xoay 180° |  |
| 2361 | `BhmPRXblT` | BLF | – | – | ✓ | ✓ | Không | B + Lệch hàng |  |
| 2362 | `BhmPRXbyT` | BLF | – | – | ✓ | ✓ | Không | B + Lai A+B |  |
| 2363 | `BhmPRXbsT` | BLF | – | – | ✓ | ✓ | Không | B + Song song |  |
| 2364 | `BhmPRXaxT` | BLF | – | – | ✓ | ✓ | Không | A + Xoay 180° | `BhmPRXxoT` |
| 2365 | `BhmPRXalT` | BLF | – | – | ✓ | ✓ | Không | A + Lệch hàng | `BhmPRXloT` |
| 2366 | `BhmPRXayT` | BLF | – | – | ✓ | ✓ | Không | A + Lai A+B |  |
| 2367 | `BhmPRXasT` | BLF | – | – | ✓ | ✓ | Không | A + Song song |  |
| 2368 | `BhmPRXxlT` | BLF | – | – | ✓ | ✓ | Không | Xoay 180° + Lệch hàng |  |
| 2369 | `BhmPRXxyT` | BLF | – | – | ✓ | ✓ | Không | Xoay 180° + Lai A+B |  |
| 2370 | `BhmPRXxsT` | BLF | – | – | ✓ | ✓ | Không | Xoay 180° + Song song |  |
| 2371 | `BhmPRXlyT` | BLF | – | – | ✓ | ✓ | Không | Lệch hàng + Lai A+B |  |
| 2372 | `BhmPRXlsT` | BLF | – | – | ✓ | ✓ | Không | Lệch hàng + Song song |  |
| 2373 | `BhmPRXysT` | BLF | – | – | ✓ | ✓ | Không | Lai A+B + Song song |  |
| 2374 | `BhmPRGboT` | BLF | – | – | ✓ | ✓ | GA | B |  |
| 2375 | `BhmPRGaoT` | BLF | – | – | ✓ | ✓ | GA | A |  |
| 2376 | `BhmPRGxoT` | BLF | – | – | ✓ | ✓ | GA | Xoay 180° |  |
| 2377 | `BhmPRGloT` | BLF | – | – | ✓ | ✓ | GA | Lệch hàng |  |
| 2378 | `BhmPRGyoT` | BLF | – | – | ✓ | ✓ | GA | Lai A+B |  |
| 2379 | `BhmPRGsoT` | BLF | – | – | ✓ | ✓ | GA | Song song |  |
| 2380 | `BhmPRGbaT` | BLF | – | – | ✓ | ✓ | GA | B + A |  |
| 2381 | `BhmPRGbxT` | BLF | – | – | ✓ | ✓ | GA | B + Xoay 180° |  |
| 2382 | `BhmPRGblT` | BLF | – | – | ✓ | ✓ | GA | B + Lệch hàng |  |
| 2383 | `BhmPRGbyT` | BLF | – | – | ✓ | ✓ | GA | B + Lai A+B |  |
| 2384 | `BhmPRGbsT` | BLF | – | – | ✓ | ✓ | GA | B + Song song |  |
| 2385 | `BhmPRGaxT` | BLF | – | – | ✓ | ✓ | GA | A + Xoay 180° | `BhmPRGxoT` |
| 2386 | `BhmPRGalT` | BLF | – | – | ✓ | ✓ | GA | A + Lệch hàng | `BhmPRGloT` |
| 2387 | `BhmPRGayT` | BLF | – | – | ✓ | ✓ | GA | A + Lai A+B |  |
| 2388 | `BhmPRGasT` | BLF | – | – | ✓ | ✓ | GA | A + Song song |  |
| 2389 | `BhmPRGxlT` | BLF | – | – | ✓ | ✓ | GA | Xoay 180° + Lệch hàng |  |
| 2390 | `BhmPRGxyT` | BLF | – | – | ✓ | ✓ | GA | Xoay 180° + Lai A+B |  |
| 2391 | `BhmPRGxsT` | BLF | – | – | ✓ | ✓ | GA | Xoay 180° + Song song |  |
| 2392 | `BhmPRGlyT` | BLF | – | – | ✓ | ✓ | GA | Lệch hàng + Lai A+B |  |
| 2393 | `BhmPRGlsT` | BLF | – | – | ✓ | ✓ | GA | Lệch hàng + Song song |  |
| 2394 | `BhmPRGysT` | BLF | – | – | ✓ | ✓ | GA | Lai A+B + Song song |  |
| 2395 | `BhmPRSboT` | BLF | – | – | ✓ | ✓ | SA | B |  |
| 2396 | `BhmPRSaoT` | BLF | – | – | ✓ | ✓ | SA | A |  |
| 2397 | `BhmPRSxoT` | BLF | – | – | ✓ | ✓ | SA | Xoay 180° |  |
| 2398 | `BhmPRSloT` | BLF | – | – | ✓ | ✓ | SA | Lệch hàng |  |
| 2399 | `BhmPRSyoT` | BLF | – | – | ✓ | ✓ | SA | Lai A+B |  |
| 2400 | `BhmPRSsoT` | BLF | – | – | ✓ | ✓ | SA | Song song |  |
| 2401 | `BhmPRSbaT` | BLF | – | – | ✓ | ✓ | SA | B + A |  |
| 2402 | `BhmPRSbxT` | BLF | – | – | ✓ | ✓ | SA | B + Xoay 180° |  |
| 2403 | `BhmPRSblT` | BLF | – | – | ✓ | ✓ | SA | B + Lệch hàng |  |
| 2404 | `BhmPRSbyT` | BLF | – | – | ✓ | ✓ | SA | B + Lai A+B |  |
| 2405 | `BhmPRSbsT` | BLF | – | – | ✓ | ✓ | SA | B + Song song |  |
| 2406 | `BhmPRSaxT` | BLF | – | – | ✓ | ✓ | SA | A + Xoay 180° | `BhmPRSxoT` |
| 2407 | `BhmPRSalT` | BLF | – | – | ✓ | ✓ | SA | A + Lệch hàng | `BhmPRSloT` |
| 2408 | `BhmPRSayT` | BLF | – | – | ✓ | ✓ | SA | A + Lai A+B |  |
| 2409 | `BhmPRSasT` | BLF | – | – | ✓ | ✓ | SA | A + Song song |  |
| 2410 | `BhmPRSxlT` | BLF | – | – | ✓ | ✓ | SA | Xoay 180° + Lệch hàng |  |
| 2411 | `BhmPRSxyT` | BLF | – | – | ✓ | ✓ | SA | Xoay 180° + Lai A+B |  |
| 2412 | `BhmPRSxsT` | BLF | – | – | ✓ | ✓ | SA | Xoay 180° + Song song |  |
| 2413 | `BhmPRSlyT` | BLF | – | – | ✓ | ✓ | SA | Lệch hàng + Lai A+B |  |
| 2414 | `BhmPRSlsT` | BLF | – | – | ✓ | ✓ | SA | Lệch hàng + Song song |  |
| 2415 | `BhmPRSysT` | BLF | – | – | ✓ | ✓ | SA | Lai A+B + Song song |  |
| 2416 | `BhmPRQboT` | BLF | – | – | ✓ | ✓ | GA→SA | B |  |
| 2417 | `BhmPRQaoT` | BLF | – | – | ✓ | ✓ | GA→SA | A |  |
| 2418 | `BhmPRQxoT` | BLF | – | – | ✓ | ✓ | GA→SA | Xoay 180° |  |
| 2419 | `BhmPRQloT` | BLF | – | – | ✓ | ✓ | GA→SA | Lệch hàng |  |
| 2420 | `BhmPRQyoT` | BLF | – | – | ✓ | ✓ | GA→SA | Lai A+B |  |
| 2421 | `BhmPRQsoT` | BLF | – | – | ✓ | ✓ | GA→SA | Song song |  |
| 2422 | `BhmPRQbaT` | BLF | – | – | ✓ | ✓ | GA→SA | B + A |  |
| 2423 | `BhmPRQbxT` | BLF | – | – | ✓ | ✓ | GA→SA | B + Xoay 180° |  |
| 2424 | `BhmPRQblT` | BLF | – | – | ✓ | ✓ | GA→SA | B + Lệch hàng |  |
| 2425 | `BhmPRQbyT` | BLF | – | – | ✓ | ✓ | GA→SA | B + Lai A+B |  |
| 2426 | `BhmPRQbsT` | BLF | – | – | ✓ | ✓ | GA→SA | B + Song song |  |
| 2427 | `BhmPRQaxT` | BLF | – | – | ✓ | ✓ | GA→SA | A + Xoay 180° | `BhmPRQxoT` |
| 2428 | `BhmPRQalT` | BLF | – | – | ✓ | ✓ | GA→SA | A + Lệch hàng | `BhmPRQloT` |
| 2429 | `BhmPRQayT` | BLF | – | – | ✓ | ✓ | GA→SA | A + Lai A+B |  |
| 2430 | `BhmPRQasT` | BLF | – | – | ✓ | ✓ | GA→SA | A + Song song |  |
| 2431 | `BhmPRQxlT` | BLF | – | – | ✓ | ✓ | GA→SA | Xoay 180° + Lệch hàng |  |
| 2432 | `BhmPRQxyT` | BLF | – | – | ✓ | ✓ | GA→SA | Xoay 180° + Lai A+B |  |
| 2433 | `BhmPRQxsT` | BLF | – | – | ✓ | ✓ | GA→SA | Xoay 180° + Song song |  |
| 2434 | `BhmPRQlyT` | BLF | – | – | ✓ | ✓ | GA→SA | Lệch hàng + Lai A+B |  |
| 2435 | `BhmPRQlsT` | BLF | – | – | ✓ | ✓ | GA→SA | Lệch hàng + Song song |  |
| 2436 | `BhmPRQysT` | BLF | – | – | ✓ | ✓ | GA→SA | Lai A+B + Song song |  |
| 2437 | `BhmPrXboT` | BLF | – | – | ✓ | – | Không | B |  |
| 2438 | `BhmPrXaoT` | BLF | – | – | ✓ | – | Không | A |  |
| 2439 | `BhmPrXxoT` | BLF | – | – | ✓ | – | Không | Xoay 180° |  |
| 2440 | `BhmPrXloT` | BLF | – | – | ✓ | – | Không | Lệch hàng |  |
| 2441 | `BhmPrXyoT` | BLF | – | – | ✓ | – | Không | Lai A+B |  |
| 2442 | `BhmPrXsoT` | BLF | – | – | ✓ | – | Không | Song song |  |
| 2443 | `BhmPrXbaT` | BLF | – | – | ✓ | – | Không | B + A |  |
| 2444 | `BhmPrXbxT` | BLF | – | – | ✓ | – | Không | B + Xoay 180° |  |
| 2445 | `BhmPrXblT` | BLF | – | – | ✓ | – | Không | B + Lệch hàng |  |
| 2446 | `BhmPrXbyT` | BLF | – | – | ✓ | – | Không | B + Lai A+B |  |
| 2447 | `BhmPrXbsT` | BLF | – | – | ✓ | – | Không | B + Song song |  |
| 2448 | `BhmPrXaxT` | BLF | – | – | ✓ | – | Không | A + Xoay 180° | `BhmPrXxoT` |
| 2449 | `BhmPrXalT` | BLF | – | – | ✓ | – | Không | A + Lệch hàng | `BhmPrXloT` |
| 2450 | `BhmPrXayT` | BLF | – | – | ✓ | – | Không | A + Lai A+B |  |
| 2451 | `BhmPrXasT` | BLF | – | – | ✓ | – | Không | A + Song song |  |
| 2452 | `BhmPrXxlT` | BLF | – | – | ✓ | – | Không | Xoay 180° + Lệch hàng |  |
| 2453 | `BhmPrXxyT` | BLF | – | – | ✓ | – | Không | Xoay 180° + Lai A+B |  |
| 2454 | `BhmPrXxsT` | BLF | – | – | ✓ | – | Không | Xoay 180° + Song song |  |
| 2455 | `BhmPrXlyT` | BLF | – | – | ✓ | – | Không | Lệch hàng + Lai A+B |  |
| 2456 | `BhmPrXlsT` | BLF | – | – | ✓ | – | Không | Lệch hàng + Song song |  |
| 2457 | `BhmPrXysT` | BLF | – | – | ✓ | – | Không | Lai A+B + Song song |  |
| 2458 | `BhmPrGboT` | BLF | – | – | ✓ | – | GA | B |  |
| 2459 | `BhmPrGaoT` | BLF | – | – | ✓ | – | GA | A |  |
| 2460 | `BhmPrGxoT` | BLF | – | – | ✓ | – | GA | Xoay 180° |  |
| 2461 | `BhmPrGloT` | BLF | – | – | ✓ | – | GA | Lệch hàng |  |
| 2462 | `BhmPrGyoT` | BLF | – | – | ✓ | – | GA | Lai A+B |  |
| 2463 | `BhmPrGsoT` | BLF | – | – | ✓ | – | GA | Song song |  |
| 2464 | `BhmPrGbaT` | BLF | – | – | ✓ | – | GA | B + A |  |
| 2465 | `BhmPrGbxT` | BLF | – | – | ✓ | – | GA | B + Xoay 180° |  |
| 2466 | `BhmPrGblT` | BLF | – | – | ✓ | – | GA | B + Lệch hàng |  |
| 2467 | `BhmPrGbyT` | BLF | – | – | ✓ | – | GA | B + Lai A+B |  |
| 2468 | `BhmPrGbsT` | BLF | – | – | ✓ | – | GA | B + Song song |  |
| 2469 | `BhmPrGaxT` | BLF | – | – | ✓ | – | GA | A + Xoay 180° | `BhmPrGxoT` |
| 2470 | `BhmPrGalT` | BLF | – | – | ✓ | – | GA | A + Lệch hàng | `BhmPrGloT` |
| 2471 | `BhmPrGayT` | BLF | – | – | ✓ | – | GA | A + Lai A+B |  |
| 2472 | `BhmPrGasT` | BLF | – | – | ✓ | – | GA | A + Song song |  |
| 2473 | `BhmPrGxlT` | BLF | – | – | ✓ | – | GA | Xoay 180° + Lệch hàng |  |
| 2474 | `BhmPrGxyT` | BLF | – | – | ✓ | – | GA | Xoay 180° + Lai A+B |  |
| 2475 | `BhmPrGxsT` | BLF | – | – | ✓ | – | GA | Xoay 180° + Song song |  |
| 2476 | `BhmPrGlyT` | BLF | – | – | ✓ | – | GA | Lệch hàng + Lai A+B |  |
| 2477 | `BhmPrGlsT` | BLF | – | – | ✓ | – | GA | Lệch hàng + Song song |  |
| 2478 | `BhmPrGysT` | BLF | – | – | ✓ | – | GA | Lai A+B + Song song |  |
| 2479 | `BhmPrSboT` | BLF | – | – | ✓ | – | SA | B |  |
| 2480 | `BhmPrSaoT` | BLF | – | – | ✓ | – | SA | A |  |
| 2481 | `BhmPrSxoT` | BLF | – | – | ✓ | – | SA | Xoay 180° |  |
| 2482 | `BhmPrSloT` | BLF | – | – | ✓ | – | SA | Lệch hàng |  |
| 2483 | `BhmPrSyoT` | BLF | – | – | ✓ | – | SA | Lai A+B |  |
| 2484 | `BhmPrSsoT` | BLF | – | – | ✓ | – | SA | Song song |  |
| 2485 | `BhmPrSbaT` | BLF | – | – | ✓ | – | SA | B + A |  |
| 2486 | `BhmPrSbxT` | BLF | – | – | ✓ | – | SA | B + Xoay 180° |  |
| 2487 | `BhmPrSblT` | BLF | – | – | ✓ | – | SA | B + Lệch hàng |  |
| 2488 | `BhmPrSbyT` | BLF | – | – | ✓ | – | SA | B + Lai A+B |  |
| 2489 | `BhmPrSbsT` | BLF | – | – | ✓ | – | SA | B + Song song |  |
| 2490 | `BhmPrSaxT` | BLF | – | – | ✓ | – | SA | A + Xoay 180° | `BhmPrSxoT` |
| 2491 | `BhmPrSalT` | BLF | – | – | ✓ | – | SA | A + Lệch hàng | `BhmPrSloT` |
| 2492 | `BhmPrSayT` | BLF | – | – | ✓ | – | SA | A + Lai A+B |  |
| 2493 | `BhmPrSasT` | BLF | – | – | ✓ | – | SA | A + Song song |  |
| 2494 | `BhmPrSxlT` | BLF | – | – | ✓ | – | SA | Xoay 180° + Lệch hàng |  |
| 2495 | `BhmPrSxyT` | BLF | – | – | ✓ | – | SA | Xoay 180° + Lai A+B |  |
| 2496 | `BhmPrSxsT` | BLF | – | – | ✓ | – | SA | Xoay 180° + Song song |  |
| 2497 | `BhmPrSlyT` | BLF | – | – | ✓ | – | SA | Lệch hàng + Lai A+B |  |
| 2498 | `BhmPrSlsT` | BLF | – | – | ✓ | – | SA | Lệch hàng + Song song |  |
| 2499 | `BhmPrSysT` | BLF | – | – | ✓ | – | SA | Lai A+B + Song song |  |
| 2500 | `BhmPrQboT` | BLF | – | – | ✓ | – | GA→SA | B |  |
| 2501 | `BhmPrQaoT` | BLF | – | – | ✓ | – | GA→SA | A |  |
| 2502 | `BhmPrQxoT` | BLF | – | – | ✓ | – | GA→SA | Xoay 180° |  |
| 2503 | `BhmPrQloT` | BLF | – | – | ✓ | – | GA→SA | Lệch hàng |  |
| 2504 | `BhmPrQyoT` | BLF | – | – | ✓ | – | GA→SA | Lai A+B |  |
| 2505 | `BhmPrQsoT` | BLF | – | – | ✓ | – | GA→SA | Song song |  |
| 2506 | `BhmPrQbaT` | BLF | – | – | ✓ | – | GA→SA | B + A |  |
| 2507 | `BhmPrQbxT` | BLF | – | – | ✓ | – | GA→SA | B + Xoay 180° |  |
| 2508 | `BhmPrQblT` | BLF | – | – | ✓ | – | GA→SA | B + Lệch hàng |  |
| 2509 | `BhmPrQbyT` | BLF | – | – | ✓ | – | GA→SA | B + Lai A+B |  |
| 2510 | `BhmPrQbsT` | BLF | – | – | ✓ | – | GA→SA | B + Song song |  |
| 2511 | `BhmPrQaxT` | BLF | – | – | ✓ | – | GA→SA | A + Xoay 180° | `BhmPrQxoT` |
| 2512 | `BhmPrQalT` | BLF | – | – | ✓ | – | GA→SA | A + Lệch hàng | `BhmPrQloT` |
| 2513 | `BhmPrQayT` | BLF | – | – | ✓ | – | GA→SA | A + Lai A+B |  |
| 2514 | `BhmPrQasT` | BLF | – | – | ✓ | – | GA→SA | A + Song song |  |
| 2515 | `BhmPrQxlT` | BLF | – | – | ✓ | – | GA→SA | Xoay 180° + Lệch hàng |  |
| 2516 | `BhmPrQxyT` | BLF | – | – | ✓ | – | GA→SA | Xoay 180° + Lai A+B |  |
| 2517 | `BhmPrQxsT` | BLF | – | – | ✓ | – | GA→SA | Xoay 180° + Song song |  |
| 2518 | `BhmPrQlyT` | BLF | – | – | ✓ | – | GA→SA | Lệch hàng + Lai A+B |  |
| 2519 | `BhmPrQlsT` | BLF | – | – | ✓ | – | GA→SA | Lệch hàng + Song song |  |
| 2520 | `BhmPrQysT` | BLF | – | – | ✓ | – | GA→SA | Lai A+B + Song song |  |
| 2521 | `BhmpRXboT` | BLF | – | – | – | ✓ | Không | B |  |
| 2522 | `BhmpRXaoT` | BLF | – | – | – | ✓ | Không | A |  |
| 2523 | `BhmpRXxoT` | BLF | – | – | – | ✓ | Không | Xoay 180° |  |
| 2524 | `BhmpRXloT` | BLF | – | – | – | ✓ | Không | Lệch hàng |  |
| 2525 | `BhmpRXyoT` | BLF | – | – | – | ✓ | Không | Lai A+B |  |
| 2526 | `BhmpRXsoT` | BLF | – | – | – | ✓ | Không | Song song |  |
| 2527 | `BhmpRXbaT` | BLF | – | – | – | ✓ | Không | B + A |  |
| 2528 | `BhmpRXbxT` | BLF | – | – | – | ✓ | Không | B + Xoay 180° |  |
| 2529 | `BhmpRXblT` | BLF | – | – | – | ✓ | Không | B + Lệch hàng |  |
| 2530 | `BhmpRXbyT` | BLF | – | – | – | ✓ | Không | B + Lai A+B |  |
| 2531 | `BhmpRXbsT` | BLF | – | – | – | ✓ | Không | B + Song song |  |
| 2532 | `BhmpRXaxT` | BLF | – | – | – | ✓ | Không | A + Xoay 180° | `BhmpRXxoT` |
| 2533 | `BhmpRXalT` | BLF | – | – | – | ✓ | Không | A + Lệch hàng | `BhmpRXloT` |
| 2534 | `BhmpRXayT` | BLF | – | – | – | ✓ | Không | A + Lai A+B |  |
| 2535 | `BhmpRXasT` | BLF | – | – | – | ✓ | Không | A + Song song |  |
| 2536 | `BhmpRXxlT` | BLF | – | – | – | ✓ | Không | Xoay 180° + Lệch hàng |  |
| 2537 | `BhmpRXxyT` | BLF | – | – | – | ✓ | Không | Xoay 180° + Lai A+B |  |
| 2538 | `BhmpRXxsT` | BLF | – | – | – | ✓ | Không | Xoay 180° + Song song |  |
| 2539 | `BhmpRXlyT` | BLF | – | – | – | ✓ | Không | Lệch hàng + Lai A+B |  |
| 2540 | `BhmpRXlsT` | BLF | – | – | – | ✓ | Không | Lệch hàng + Song song |  |
| 2541 | `BhmpRXysT` | BLF | – | – | – | ✓ | Không | Lai A+B + Song song |  |
| 2542 | `BhmpRGboT` | BLF | – | – | – | ✓ | GA | B | `BhmPRGboT` |
| 2543 | `BhmpRGaoT` | BLF | – | – | – | ✓ | GA | A |  |
| 2544 | `BhmpRGxoT` | BLF | – | – | – | ✓ | GA | Xoay 180° |  |
| 2545 | `BhmpRGloT` | BLF | – | – | – | ✓ | GA | Lệch hàng |  |
| 2546 | `BhmpRGyoT` | BLF | – | – | – | ✓ | GA | Lai A+B |  |
| 2547 | `BhmpRGsoT` | BLF | – | – | – | ✓ | GA | Song song |  |
| 2548 | `BhmpRGbaT` | BLF | – | – | – | ✓ | GA | B + A |  |
| 2549 | `BhmpRGbxT` | BLF | – | – | – | ✓ | GA | B + Xoay 180° |  |
| 2550 | `BhmpRGblT` | BLF | – | – | – | ✓ | GA | B + Lệch hàng |  |
| 2551 | `BhmpRGbyT` | BLF | – | – | – | ✓ | GA | B + Lai A+B |  |
| 2552 | `BhmpRGbsT` | BLF | – | – | – | ✓ | GA | B + Song song |  |
| 2553 | `BhmpRGaxT` | BLF | – | – | – | ✓ | GA | A + Xoay 180° | `BhmpRGxoT` |
| 2554 | `BhmpRGalT` | BLF | – | – | – | ✓ | GA | A + Lệch hàng | `BhmpRGloT` |
| 2555 | `BhmpRGayT` | BLF | – | – | – | ✓ | GA | A + Lai A+B |  |
| 2556 | `BhmpRGasT` | BLF | – | – | – | ✓ | GA | A + Song song |  |
| 2557 | `BhmpRGxlT` | BLF | – | – | – | ✓ | GA | Xoay 180° + Lệch hàng |  |
| 2558 | `BhmpRGxyT` | BLF | – | – | – | ✓ | GA | Xoay 180° + Lai A+B |  |
| 2559 | `BhmpRGxsT` | BLF | – | – | – | ✓ | GA | Xoay 180° + Song song |  |
| 2560 | `BhmpRGlyT` | BLF | – | – | – | ✓ | GA | Lệch hàng + Lai A+B |  |
| 2561 | `BhmpRGlsT` | BLF | – | – | – | ✓ | GA | Lệch hàng + Song song |  |
| 2562 | `BhmpRGysT` | BLF | – | – | – | ✓ | GA | Lai A+B + Song song |  |
| 2563 | `BhmpRSboT` | BLF | – | – | – | ✓ | SA | B | `BhmPRSboT` |
| 2564 | `BhmpRSaoT` | BLF | – | – | – | ✓ | SA | A |  |
| 2565 | `BhmpRSxoT` | BLF | – | – | – | ✓ | SA | Xoay 180° |  |
| 2566 | `BhmpRSloT` | BLF | – | – | – | ✓ | SA | Lệch hàng |  |
| 2567 | `BhmpRSyoT` | BLF | – | – | – | ✓ | SA | Lai A+B |  |
| 2568 | `BhmpRSsoT` | BLF | – | – | – | ✓ | SA | Song song |  |
| 2569 | `BhmpRSbaT` | BLF | – | – | – | ✓ | SA | B + A |  |
| 2570 | `BhmpRSbxT` | BLF | – | – | – | ✓ | SA | B + Xoay 180° |  |
| 2571 | `BhmpRSblT` | BLF | – | – | – | ✓ | SA | B + Lệch hàng |  |
| 2572 | `BhmpRSbyT` | BLF | – | – | – | ✓ | SA | B + Lai A+B |  |
| 2573 | `BhmpRSbsT` | BLF | – | – | – | ✓ | SA | B + Song song |  |
| 2574 | `BhmpRSaxT` | BLF | – | – | – | ✓ | SA | A + Xoay 180° | `BhmpRSxoT` |
| 2575 | `BhmpRSalT` | BLF | – | – | – | ✓ | SA | A + Lệch hàng | `BhmpRSloT` |
| 2576 | `BhmpRSayT` | BLF | – | – | – | ✓ | SA | A + Lai A+B |  |
| 2577 | `BhmpRSasT` | BLF | – | – | – | ✓ | SA | A + Song song |  |
| 2578 | `BhmpRSxlT` | BLF | – | – | – | ✓ | SA | Xoay 180° + Lệch hàng |  |
| 2579 | `BhmpRSxyT` | BLF | – | – | – | ✓ | SA | Xoay 180° + Lai A+B |  |
| 2580 | `BhmpRSxsT` | BLF | – | – | – | ✓ | SA | Xoay 180° + Song song |  |
| 2581 | `BhmpRSlyT` | BLF | – | – | – | ✓ | SA | Lệch hàng + Lai A+B |  |
| 2582 | `BhmpRSlsT` | BLF | – | – | – | ✓ | SA | Lệch hàng + Song song |  |
| 2583 | `BhmpRSysT` | BLF | – | – | – | ✓ | SA | Lai A+B + Song song |  |
| 2584 | `BhmpRQboT` | BLF | – | – | – | ✓ | GA→SA | B | `BhmPRQboT` |
| 2585 | `BhmpRQaoT` | BLF | – | – | – | ✓ | GA→SA | A |  |
| 2586 | `BhmpRQxoT` | BLF | – | – | – | ✓ | GA→SA | Xoay 180° |  |
| 2587 | `BhmpRQloT` | BLF | – | – | – | ✓ | GA→SA | Lệch hàng |  |
| 2588 | `BhmpRQyoT` | BLF | – | – | – | ✓ | GA→SA | Lai A+B |  |
| 2589 | `BhmpRQsoT` | BLF | – | – | – | ✓ | GA→SA | Song song |  |
| 2590 | `BhmpRQbaT` | BLF | – | – | – | ✓ | GA→SA | B + A |  |
| 2591 | `BhmpRQbxT` | BLF | – | – | – | ✓ | GA→SA | B + Xoay 180° |  |
| 2592 | `BhmpRQblT` | BLF | – | – | – | ✓ | GA→SA | B + Lệch hàng |  |
| 2593 | `BhmpRQbyT` | BLF | – | – | – | ✓ | GA→SA | B + Lai A+B |  |
| 2594 | `BhmpRQbsT` | BLF | – | – | – | ✓ | GA→SA | B + Song song |  |
| 2595 | `BhmpRQaxT` | BLF | – | – | – | ✓ | GA→SA | A + Xoay 180° | `BhmpRQxoT` |
| 2596 | `BhmpRQalT` | BLF | – | – | – | ✓ | GA→SA | A + Lệch hàng | `BhmpRQloT` |
| 2597 | `BhmpRQayT` | BLF | – | – | – | ✓ | GA→SA | A + Lai A+B |  |
| 2598 | `BhmpRQasT` | BLF | – | – | – | ✓ | GA→SA | A + Song song |  |
| 2599 | `BhmpRQxlT` | BLF | – | – | – | ✓ | GA→SA | Xoay 180° + Lệch hàng |  |
| 2600 | `BhmpRQxyT` | BLF | – | – | – | ✓ | GA→SA | Xoay 180° + Lai A+B |  |
| 2601 | `BhmpRQxsT` | BLF | – | – | – | ✓ | GA→SA | Xoay 180° + Song song |  |
| 2602 | `BhmpRQlyT` | BLF | – | – | – | ✓ | GA→SA | Lệch hàng + Lai A+B |  |
| 2603 | `BhmpRQlsT` | BLF | – | – | – | ✓ | GA→SA | Lệch hàng + Song song |  |
| 2604 | `BhmpRQysT` | BLF | – | – | – | ✓ | GA→SA | Lai A+B + Song song |  |
| 2605 | `BhmprXboT` | BLF | – | – | – | – | Không | B |  |
| 2606 | `BhmprXaoT` | BLF | – | – | – | – | Không | A |  |
| 2607 | `BhmprXxoT` | BLF | – | – | – | – | Không | Xoay 180° |  |
| 2608 | `BhmprXloT` | BLF | – | – | – | – | Không | Lệch hàng |  |
| 2609 | `BhmprXyoT` | BLF | – | – | – | – | Không | Lai A+B |  |
| 2610 | `BhmprXsoT` | BLF | – | – | – | – | Không | Song song |  |
| 2611 | `BhmprXbaT` | BLF | – | – | – | – | Không | B + A |  |
| 2612 | `BhmprXbxT` | BLF | – | – | – | – | Không | B + Xoay 180° |  |
| 2613 | `BhmprXblT` | BLF | – | – | – | – | Không | B + Lệch hàng |  |
| 2614 | `BhmprXbyT` | BLF | – | – | – | – | Không | B + Lai A+B |  |
| 2615 | `BhmprXbsT` | BLF | – | – | – | – | Không | B + Song song |  |
| 2616 | `BhmprXaxT` | BLF | – | – | – | – | Không | A + Xoay 180° | `BhmprXxoT` |
| 2617 | `BhmprXalT` | BLF | – | – | – | – | Không | A + Lệch hàng | `BhmprXloT` |
| 2618 | `BhmprXayT` | BLF | – | – | – | – | Không | A + Lai A+B |  |
| 2619 | `BhmprXasT` | BLF | – | – | – | – | Không | A + Song song |  |
| 2620 | `BhmprXxlT` | BLF | – | – | – | – | Không | Xoay 180° + Lệch hàng |  |
| 2621 | `BhmprXxyT` | BLF | – | – | – | – | Không | Xoay 180° + Lai A+B |  |
| 2622 | `BhmprXxsT` | BLF | – | – | – | – | Không | Xoay 180° + Song song |  |
| 2623 | `BhmprXlyT` | BLF | – | – | – | – | Không | Lệch hàng + Lai A+B |  |
| 2624 | `BhmprXlsT` | BLF | – | – | – | – | Không | Lệch hàng + Song song |  |
| 2625 | `BhmprXysT` | BLF | – | – | – | – | Không | Lai A+B + Song song |  |
| 2626 | `BhmprGboT` | BLF | – | – | – | – | GA | B | `BhmPrGboT` |
| 2627 | `BhmprGaoT` | BLF | – | – | – | – | GA | A |  |
| 2628 | `BhmprGxoT` | BLF | – | – | – | – | GA | Xoay 180° |  |
| 2629 | `BhmprGloT` | BLF | – | – | – | – | GA | Lệch hàng |  |
| 2630 | `BhmprGyoT` | BLF | – | – | – | – | GA | Lai A+B |  |
| 2631 | `BhmprGsoT` | BLF | – | – | – | – | GA | Song song |  |
| 2632 | `BhmprGbaT` | BLF | – | – | – | – | GA | B + A |  |
| 2633 | `BhmprGbxT` | BLF | – | – | – | – | GA | B + Xoay 180° |  |
| 2634 | `BhmprGblT` | BLF | – | – | – | – | GA | B + Lệch hàng |  |
| 2635 | `BhmprGbyT` | BLF | – | – | – | – | GA | B + Lai A+B |  |
| 2636 | `BhmprGbsT` | BLF | – | – | – | – | GA | B + Song song |  |
| 2637 | `BhmprGaxT` | BLF | – | – | – | – | GA | A + Xoay 180° | `BhmprGxoT` |
| 2638 | `BhmprGalT` | BLF | – | – | – | – | GA | A + Lệch hàng | `BhmprGloT` |
| 2639 | `BhmprGayT` | BLF | – | – | – | – | GA | A + Lai A+B |  |
| 2640 | `BhmprGasT` | BLF | – | – | – | – | GA | A + Song song |  |
| 2641 | `BhmprGxlT` | BLF | – | – | – | – | GA | Xoay 180° + Lệch hàng |  |
| 2642 | `BhmprGxyT` | BLF | – | – | – | – | GA | Xoay 180° + Lai A+B |  |
| 2643 | `BhmprGxsT` | BLF | – | – | – | – | GA | Xoay 180° + Song song |  |
| 2644 | `BhmprGlyT` | BLF | – | – | – | – | GA | Lệch hàng + Lai A+B |  |
| 2645 | `BhmprGlsT` | BLF | – | – | – | – | GA | Lệch hàng + Song song |  |
| 2646 | `BhmprGysT` | BLF | – | – | – | – | GA | Lai A+B + Song song |  |
| 2647 | `BhmprSboT` | BLF | – | – | – | – | SA | B | `BhmPrSboT` |
| 2648 | `BhmprSaoT` | BLF | – | – | – | – | SA | A |  |
| 2649 | `BhmprSxoT` | BLF | – | – | – | – | SA | Xoay 180° |  |
| 2650 | `BhmprSloT` | BLF | – | – | – | – | SA | Lệch hàng |  |
| 2651 | `BhmprSyoT` | BLF | – | – | – | – | SA | Lai A+B |  |
| 2652 | `BhmprSsoT` | BLF | – | – | – | – | SA | Song song |  |
| 2653 | `BhmprSbaT` | BLF | – | – | – | – | SA | B + A |  |
| 2654 | `BhmprSbxT` | BLF | – | – | – | – | SA | B + Xoay 180° |  |
| 2655 | `BhmprSblT` | BLF | – | – | – | – | SA | B + Lệch hàng |  |
| 2656 | `BhmprSbyT` | BLF | – | – | – | – | SA | B + Lai A+B |  |
| 2657 | `BhmprSbsT` | BLF | – | – | – | – | SA | B + Song song |  |
| 2658 | `BhmprSaxT` | BLF | – | – | – | – | SA | A + Xoay 180° | `BhmprSxoT` |
| 2659 | `BhmprSalT` | BLF | – | – | – | – | SA | A + Lệch hàng | `BhmprSloT` |
| 2660 | `BhmprSayT` | BLF | – | – | – | – | SA | A + Lai A+B |  |
| 2661 | `BhmprSasT` | BLF | – | – | – | – | SA | A + Song song |  |
| 2662 | `BhmprSxlT` | BLF | – | – | – | – | SA | Xoay 180° + Lệch hàng |  |
| 2663 | `BhmprSxyT` | BLF | – | – | – | – | SA | Xoay 180° + Lai A+B |  |
| 2664 | `BhmprSxsT` | BLF | – | – | – | – | SA | Xoay 180° + Song song |  |
| 2665 | `BhmprSlyT` | BLF | – | – | – | – | SA | Lệch hàng + Lai A+B |  |
| 2666 | `BhmprSlsT` | BLF | – | – | – | – | SA | Lệch hàng + Song song |  |
| 2667 | `BhmprSysT` | BLF | – | – | – | – | SA | Lai A+B + Song song |  |
| 2668 | `BhmprQboT` | BLF | – | – | – | – | GA→SA | B | `BhmPrQboT` |
| 2669 | `BhmprQaoT` | BLF | – | – | – | – | GA→SA | A |  |
| 2670 | `BhmprQxoT` | BLF | – | – | – | – | GA→SA | Xoay 180° |  |
| 2671 | `BhmprQloT` | BLF | – | – | – | – | GA→SA | Lệch hàng |  |
| 2672 | `BhmprQyoT` | BLF | – | – | – | – | GA→SA | Lai A+B |  |
| 2673 | `BhmprQsoT` | BLF | – | – | – | – | GA→SA | Song song |  |
| 2674 | `BhmprQbaT` | BLF | – | – | – | – | GA→SA | B + A |  |
| 2675 | `BhmprQbxT` | BLF | – | – | – | – | GA→SA | B + Xoay 180° |  |
| 2676 | `BhmprQblT` | BLF | – | – | – | – | GA→SA | B + Lệch hàng |  |
| 2677 | `BhmprQbyT` | BLF | – | – | – | – | GA→SA | B + Lai A+B |  |
| 2678 | `BhmprQbsT` | BLF | – | – | – | – | GA→SA | B + Song song |  |
| 2679 | `BhmprQaxT` | BLF | – | – | – | – | GA→SA | A + Xoay 180° | `BhmprQxoT` |
| 2680 | `BhmprQalT` | BLF | – | – | – | – | GA→SA | A + Lệch hàng | `BhmprQloT` |
| 2681 | `BhmprQayT` | BLF | – | – | – | – | GA→SA | A + Lai A+B |  |
| 2682 | `BhmprQasT` | BLF | – | – | – | – | GA→SA | A + Song song |  |
| 2683 | `BhmprQxlT` | BLF | – | – | – | – | GA→SA | Xoay 180° + Lệch hàng |  |
| 2684 | `BhmprQxyT` | BLF | – | – | – | – | GA→SA | Xoay 180° + Lai A+B |  |
| 2685 | `BhmprQxsT` | BLF | – | – | – | – | GA→SA | Xoay 180° + Song song |  |
| 2686 | `BhmprQlyT` | BLF | – | – | – | – | GA→SA | Lệch hàng + Lai A+B |  |
| 2687 | `BhmprQlsT` | BLF | – | – | – | – | GA→SA | Lệch hàng + Song song |  |
| 2688 | `BhmprQysT` | BLF | – | – | – | – | GA→SA | Lai A+B + Song song |  |

## Bảng chính: 154 mã (chạy trên `configs/eval370.txt`)

NFP; bitmap, đa phân giải tắt; ôm sát × ghép cặp × 4 tối ưu × 10 tập chiến lược (B, A, lai, song song;
4 đơn + 6 cặp). 160 tổ hợp, bỏ 6 trùng do logic (B đơn có tối ưu không dùng ghép cặp). Danh sách:
`configs/combos154.txt`.

| STT | Mã | Ôm sát | Ghép cặp | Tối ưu | Chiến lược |
|---|---|---|---|---|---|
| 1 | `NHmPrXboT` | ✓ | ✓ | Không | B |
| 2 | `NHmPrXAoT` | ✓ | ✓ | Không | A |
| 3 | `NHmPrXYoT` | ✓ | ✓ | Không | Lai A+B |
| 4 | `NHmPrXSoT` | ✓ | ✓ | Không | Song song |
| 5 | `NHmPrXbAT` | ✓ | ✓ | Không | B + A |
| 6 | `NHmPrXbYT` | ✓ | ✓ | Không | B + Lai A+B |
| 7 | `NHmPrXbST` | ✓ | ✓ | Không | B + Song song |
| 8 | `NHmPrXAYT` | ✓ | ✓ | Không | A + Lai A+B |
| 9 | `NHmPrXAST` | ✓ | ✓ | Không | A + Song song |
| 10 | `NHmPrXYST` | ✓ | ✓ | Không | Lai A+B + Song song |
| 11 | `NHmPrGboT` | ✓ | ✓ | GA | B |
| 12 | `NHmPrGAoT` | ✓ | ✓ | GA | A |
| 13 | `NHmPrGYoT` | ✓ | ✓ | GA | Lai A+B |
| 14 | `NHmPrGSoT` | ✓ | ✓ | GA | Song song |
| 15 | `NHmPrGbAT` | ✓ | ✓ | GA | B + A |
| 16 | `NHmPrGbYT` | ✓ | ✓ | GA | B + Lai A+B |
| 17 | `NHmPrGbST` | ✓ | ✓ | GA | B + Song song |
| 18 | `NHmPrGAYT` | ✓ | ✓ | GA | A + Lai A+B |
| 19 | `NHmPrGAST` | ✓ | ✓ | GA | A + Song song |
| 20 | `NHmPrGYST` | ✓ | ✓ | GA | Lai A+B + Song song |
| 21 | `NHmPrSboT` | ✓ | ✓ | SA | B |
| 22 | `NHmPrSAoT` | ✓ | ✓ | SA | A |
| 23 | `NHmPrSYoT` | ✓ | ✓ | SA | Lai A+B |
| 24 | `NHmPrSSoT` | ✓ | ✓ | SA | Song song |
| 25 | `NHmPrSbAT` | ✓ | ✓ | SA | B + A |
| 26 | `NHmPrSbYT` | ✓ | ✓ | SA | B + Lai A+B |
| 27 | `NHmPrSbST` | ✓ | ✓ | SA | B + Song song |
| 28 | `NHmPrSAYT` | ✓ | ✓ | SA | A + Lai A+B |
| 29 | `NHmPrSAST` | ✓ | ✓ | SA | A + Song song |
| 30 | `NHmPrSYST` | ✓ | ✓ | SA | Lai A+B + Song song |
| 31 | `NHmPrQboT` | ✓ | ✓ | GA→SA | B |
| 32 | `NHmPrQAoT` | ✓ | ✓ | GA→SA | A |
| 33 | `NHmPrQYoT` | ✓ | ✓ | GA→SA | Lai A+B |
| 34 | `NHmPrQSoT` | ✓ | ✓ | GA→SA | Song song |
| 35 | `NHmPrQbAT` | ✓ | ✓ | GA→SA | B + A |
| 36 | `NHmPrQbYT` | ✓ | ✓ | GA→SA | B + Lai A+B |
| 37 | `NHmPrQbST` | ✓ | ✓ | GA→SA | B + Song song |
| 38 | `NHmPrQAYT` | ✓ | ✓ | GA→SA | A + Lai A+B |
| 39 | `NHmPrQAST` | ✓ | ✓ | GA→SA | A + Song song |
| 40 | `NHmPrQYST` | ✓ | ✓ | GA→SA | Lai A+B + Song song |
| 41 | `NHmprXboT` | ✓ | – | Không | B |
| 42 | `NHmprXAoT` | ✓ | – | Không | A |
| 43 | `NHmprXYoT` | ✓ | – | Không | Lai A+B |
| 44 | `NHmprXSoT` | ✓ | – | Không | Song song |
| 45 | `NHmprXbAT` | ✓ | – | Không | B + A |
| 46 | `NHmprXbYT` | ✓ | – | Không | B + Lai A+B |
| 47 | `NHmprXbST` | ✓ | – | Không | B + Song song |
| 48 | `NHmprXAYT` | ✓ | – | Không | A + Lai A+B |
| 49 | `NHmprXAST` | ✓ | – | Không | A + Song song |
| 50 | `NHmprXYST` | ✓ | – | Không | Lai A+B + Song song |
| 51 | `NHmprGAoT` | ✓ | – | GA | A |
| 52 | `NHmprGYoT` | ✓ | – | GA | Lai A+B |
| 53 | `NHmprGSoT` | ✓ | – | GA | Song song |
| 54 | `NHmprGbAT` | ✓ | – | GA | B + A |
| 55 | `NHmprGbYT` | ✓ | – | GA | B + Lai A+B |
| 56 | `NHmprGbST` | ✓ | – | GA | B + Song song |
| 57 | `NHmprGAYT` | ✓ | – | GA | A + Lai A+B |
| 58 | `NHmprGAST` | ✓ | – | GA | A + Song song |
| 59 | `NHmprGYST` | ✓ | – | GA | Lai A+B + Song song |
| 60 | `NHmprSAoT` | ✓ | – | SA | A |
| 61 | `NHmprSYoT` | ✓ | – | SA | Lai A+B |
| 62 | `NHmprSSoT` | ✓ | – | SA | Song song |
| 63 | `NHmprSbAT` | ✓ | – | SA | B + A |
| 64 | `NHmprSbYT` | ✓ | – | SA | B + Lai A+B |
| 65 | `NHmprSbST` | ✓ | – | SA | B + Song song |
| 66 | `NHmprSAYT` | ✓ | – | SA | A + Lai A+B |
| 67 | `NHmprSAST` | ✓ | – | SA | A + Song song |
| 68 | `NHmprSYST` | ✓ | – | SA | Lai A+B + Song song |
| 69 | `NHmprQAoT` | ✓ | – | GA→SA | A |
| 70 | `NHmprQYoT` | ✓ | – | GA→SA | Lai A+B |
| 71 | `NHmprQSoT` | ✓ | – | GA→SA | Song song |
| 72 | `NHmprQbAT` | ✓ | – | GA→SA | B + A |
| 73 | `NHmprQbYT` | ✓ | – | GA→SA | B + Lai A+B |
| 74 | `NHmprQbST` | ✓ | – | GA→SA | B + Song song |
| 75 | `NHmprQAYT` | ✓ | – | GA→SA | A + Lai A+B |
| 76 | `NHmprQAST` | ✓ | – | GA→SA | A + Song song |
| 77 | `NHmprQYST` | ✓ | – | GA→SA | Lai A+B + Song song |
| 78 | `NhmPrXboT` | – | ✓ | Không | B |
| 79 | `NhmPrXAoT` | – | ✓ | Không | A |
| 80 | `NhmPrXYoT` | – | ✓ | Không | Lai A+B |
| 81 | `NhmPrXSoT` | – | ✓ | Không | Song song |
| 82 | `NhmPrXbAT` | – | ✓ | Không | B + A |
| 83 | `NhmPrXbYT` | – | ✓ | Không | B + Lai A+B |
| 84 | `NhmPrXbST` | – | ✓ | Không | B + Song song |
| 85 | `NhmPrXAYT` | – | ✓ | Không | A + Lai A+B |
| 86 | `NhmPrXAST` | – | ✓ | Không | A + Song song |
| 87 | `NhmPrXYST` | – | ✓ | Không | Lai A+B + Song song |
| 88 | `NhmPrGboT` | – | ✓ | GA | B |
| 89 | `NhmPrGAoT` | – | ✓ | GA | A |
| 90 | `NhmPrGYoT` | – | ✓ | GA | Lai A+B |
| 91 | `NhmPrGSoT` | – | ✓ | GA | Song song |
| 92 | `NhmPrGbAT` | – | ✓ | GA | B + A |
| 93 | `NhmPrGbYT` | – | ✓ | GA | B + Lai A+B |
| 94 | `NhmPrGbST` | – | ✓ | GA | B + Song song |
| 95 | `NhmPrGAYT` | – | ✓ | GA | A + Lai A+B |
| 96 | `NhmPrGAST` | – | ✓ | GA | A + Song song |
| 97 | `NhmPrGYST` | – | ✓ | GA | Lai A+B + Song song |
| 98 | `NhmPrSboT` | – | ✓ | SA | B |
| 99 | `NhmPrSAoT` | – | ✓ | SA | A |
| 100 | `NhmPrSYoT` | – | ✓ | SA | Lai A+B |
| 101 | `NhmPrSSoT` | – | ✓ | SA | Song song |
| 102 | `NhmPrSbAT` | – | ✓ | SA | B + A |
| 103 | `NhmPrSbYT` | – | ✓ | SA | B + Lai A+B |
| 104 | `NhmPrSbST` | – | ✓ | SA | B + Song song |
| 105 | `NhmPrSAYT` | – | ✓ | SA | A + Lai A+B |
| 106 | `NhmPrSAST` | – | ✓ | SA | A + Song song |
| 107 | `NhmPrSYST` | – | ✓ | SA | Lai A+B + Song song |
| 108 | `NhmPrQboT` | – | ✓ | GA→SA | B |
| 109 | `NhmPrQAoT` | – | ✓ | GA→SA | A |
| 110 | `NhmPrQYoT` | – | ✓ | GA→SA | Lai A+B |
| 111 | `NhmPrQSoT` | – | ✓ | GA→SA | Song song |
| 112 | `NhmPrQbAT` | – | ✓ | GA→SA | B + A |
| 113 | `NhmPrQbYT` | – | ✓ | GA→SA | B + Lai A+B |
| 114 | `NhmPrQbST` | – | ✓ | GA→SA | B + Song song |
| 115 | `NhmPrQAYT` | – | ✓ | GA→SA | A + Lai A+B |
| 116 | `NhmPrQAST` | – | ✓ | GA→SA | A + Song song |
| 117 | `NhmPrQYST` | – | ✓ | GA→SA | Lai A+B + Song song |
| 118 | `NhmprXboT` | – | – | Không | B |
| 119 | `NhmprXAoT` | – | – | Không | A |
| 120 | `NhmprXYoT` | – | – | Không | Lai A+B |
| 121 | `NhmprXSoT` | – | – | Không | Song song |
| 122 | `NhmprXbAT` | – | – | Không | B + A |
| 123 | `NhmprXbYT` | – | – | Không | B + Lai A+B |
| 124 | `NhmprXbST` | – | – | Không | B + Song song |
| 125 | `NhmprXAYT` | – | – | Không | A + Lai A+B |
| 126 | `NhmprXAST` | – | – | Không | A + Song song |
| 127 | `NhmprXYST` | – | – | Không | Lai A+B + Song song |
| 128 | `NhmprGAoT` | – | – | GA | A |
| 129 | `NhmprGYoT` | – | – | GA | Lai A+B |
| 130 | `NhmprGSoT` | – | – | GA | Song song |
| 131 | `NhmprGbAT` | – | – | GA | B + A |
| 132 | `NhmprGbYT` | – | – | GA | B + Lai A+B |
| 133 | `NhmprGbST` | – | – | GA | B + Song song |
| 134 | `NhmprGAYT` | – | – | GA | A + Lai A+B |
| 135 | `NhmprGAST` | – | – | GA | A + Song song |
| 136 | `NhmprGYST` | – | – | GA | Lai A+B + Song song |
| 137 | `NhmprSAoT` | – | – | SA | A |
| 138 | `NhmprSYoT` | – | – | SA | Lai A+B |
| 139 | `NhmprSSoT` | – | – | SA | Song song |
| 140 | `NhmprSbAT` | – | – | SA | B + A |
| 141 | `NhmprSbYT` | – | – | SA | B + Lai A+B |
| 142 | `NhmprSbST` | – | – | SA | B + Song song |
| 143 | `NhmprSAYT` | – | – | SA | A + Lai A+B |
| 144 | `NhmprSAST` | – | – | SA | A + Song song |
| 145 | `NhmprSYST` | – | – | SA | Lai A+B + Song song |
| 146 | `NhmprQAoT` | – | – | GA→SA | A |
| 147 | `NhmprQYoT` | – | – | GA→SA | Lai A+B |
| 148 | `NhmprQSoT` | – | – | GA→SA | Song song |
| 149 | `NhmprQbAT` | – | – | GA→SA | B + A |
| 150 | `NhmprQbYT` | – | – | GA→SA | B + Lai A+B |
| 151 | `NhmprQbST` | – | – | GA→SA | B + Song song |
| 152 | `NhmprQAYT` | – | – | GA→SA | A + Lai A+B |
| 153 | `NhmprQAST` | – | – | GA→SA | A + Song song |
| 154 | `NhmprQYST` | – | – | GA→SA | Lai A+B + Song song |
