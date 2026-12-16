# Tuning Benchmark Results

## Cấu trúc lưu trữ

```text
configs/tuning/
├── limits_round.json              # Cấu hình đang dùng cho workflow
└── rounds/
    └── <round_id>.json            # Bản sao lưu cấu hình của từng vòng benchmark

results/tuning/
├── README.md
└── <round_id>/
    └── <run_id>/                  # GitHub Actions run ID
        ├── analysis.md            # Báo cáo tự động của benchmark pipeline (artifact gốc)
        ├── summary.csv
        ├── coverage.json
        ├── manifest.json
        ├── paired_comparisons.json
        ├── profiling_summary.csv
        ├── diagnostic_results.csv
        ├── oversize_report.json
        ├── raw_results.csv
        ├── raw_results.jsonl
        ├── excluded_results.jsonl
        ├── evaluation.md          # Chỉ tạo khi chạy phân tích chính thức (analyze_limits)
        └── analysis_outputs/      # Output của bộ công cụ phân tích
            ├── tables/
            ├── figures/
            └── analysis_metadata.json
```

## Phân biệt Artifact benchmark gốc và Analysis outputs

- **11 file artifact benchmark gốc** (`manifest.json`, `raw_results.jsonl`, `raw_results.csv`, `summary.csv`, `coverage.json`, `paired_comparisons.json`, `profiling_summary.csv`, `diagnostic_results.csv`, `oversize_report.json`, `excluded_results.jsonl`, `analysis.md`): được tạo trực tiếp bởi GitHub Actions pipeline (`limits-report`) và **không chỉnh sửa thủ công**.
- **Analysis outputs** (`evaluation.md` và `analysis_outputs/`): được sinh bởi `python -m tools.tune.analyze_limits` (xem hướng dẫn tại [docs/limits-analysis.md](../../docs/limits-analysis.md)). Chỉ tạo trong thư mục run ID khi chạy phân tích chính thức sau khi coverage hoàn chỉnh (`--require-complete`), hoặc xuất ra thư mục tạm khi kiểm thử.

## Quy ước đặt tên

- **Vòng benchmark (`<round_id>`)**: `R<XX>_<tên_ngắn>`, trong đó `<XX>` là số thứ tự gồm 2 chữ số (ví dụ: `R01_angle_step`, `R02_...`).
- **Run ID (`<run_id>`)**: sử dụng đúng **GitHub Actions run ID** của lần chạy tương ứng (ví dụ: `49613561629`).
- Áp dụng cấu trúc và quy ước này cho tất cả các vòng benchmark tiếp theo.

## Trạng thái các vòng benchmark

- **R01 (`R01_angle_step` / run ID `49613561629`)**:
  - Hiện chưa hoàn chỉnh: `7250/7300` tasks.
  - Khi re-run hoàn thành, cập nhật lại 11 file artifact gốc tại `results/tuning/R01_angle_step/49613561629/`, sau đó mới chạy `analyze_limits --require-complete`.
