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

- **Tổng hợp liên vòng:** Xem [SUMMARY.md](SUMMARY.md).
- **R01 (`R01_angle_step` / run ID `49613561629`, attempt 2):** Hoàn tất `7.300/7.300` (`coverage_complete: true`). [Báo cáo R01](R01_angle_step/R01_findings.md) · [Đề xuất R02](R01_angle_step/R02_proposal.md).
- **R02 (`R02_tries` / run ID `49765297420`, attempt 1):** Hoàn tất `12.700/12.700` (`5.401` mới + `7.299` reused). [Báo cáo R02](R02_tries/R02_findings.md) · [Đề xuất R03](R02_tries/R03_proposal.md).
- **R03 (`R03_start_ratio` / run ID `49896316119`, attempt 1):** Hoàn tất `9.100/9.100` (`7.200` mới + `1.900` reused). [Báo cáo R03](R03_start_ratio/R03_findings.md) · [Đề xuất R04](R03_start_ratio/R04_proposal.md).
- **R04 (`R04_sp_expl_frac` / run ID `50005736808`, attempt 1):** Hoàn tất `10.900/10.900` (`7.201` mới + `3.699` reused). [Báo cáo R04](R04_sp_expl_frac/R04_findings.md) · [Đề xuất R05](R04_sp_expl_frac/R05_proposal.md).
- **R05 (`R05_multiseed` / run IDs `50085304899` (`seed = 1`) & `50085313064` (`seed = 2`), attempt 1):** Hoàn tất `3.700/3.700` mỗi run (`7.400` mới, `0` reused, `6/6 MATCHED`). [Báo cáo R05](R05_multiseed/R05_findings.md) · [Đánh giá s1](R05_multiseed/50085304899/evaluation.md) · [Đánh giá s2](R05_multiseed/50085313064/evaluation.md) · [Phân tích gộp 3 seed](R05_multiseed/pooled_analysis/).
