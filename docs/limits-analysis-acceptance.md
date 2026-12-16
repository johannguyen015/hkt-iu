# Tiêu chí Nghiệm thu — Sparrow Benchmark Analysis Toolkit

Tài liệu này ghi nhận toàn bộ 61 tiêu chí nghiệm thu bắt buộc cho `tools/tune/analyze_limits.py` và `tools/tune/analysis/`.
Trạng thái: `PASS`, `FAIL`, `NOT VERIFIED`, `N/A`. Tiêu chí `QA-10` được giữ ở trạng thái `NOT VERIFIED` để reviewer độc lập xác nhận.

## A. Data integrity (DI-01 – DI-09)

| ID | Điều kiện PASS | Status | Bằng chứng nghiệm thu |
|---|---|---|---|
| DI-01 | Đọc đúng schema thực tế, không hardcode schema riêng cho R01 | PASS | `tools/tune/analysis/data.py`, `validation.py`; `test_config_running_on_subset_of_families`, `--validate-only` trên R01 |
| DI-02 | Left join manifest và raw results bằng task_id chính xác | PASS | `validate_benchmark_data` (`validation.py`); `test_missing_tasks_not_counted_as_zero` |
| DI-03 | Expected, completed, missing counts khớp dữ liệu thực tế | PASS | `test_full_coverage_and_hand_computed_metrics`, `test_missing_tasks_not_counted_as_zero`, `--validate-only` R01 (`7300/7250/50`) |
| DI-04 | Phát hiện incompatible provenance theo contract hiện tại | PASS | `result_error`, `_check_manifest` (`canonical_sha256`, `compute_task_id`, `time_limit`, `strategy`), `_verify_manifest_configs_integrity`; `test_incompatible_provenance_rejected`, `test_reg01`, `test_r01_f01_effective_config_tampering_rejected` |
| DI-05 | Duplicate, retry và conflict được xử lý đúng semantics của aggregator | PASS | `_resolve_task_records` reconcile cả raw và superseded; `duplicate_collapsed_count` đối chiếu lịch sử từ `coverage.json` không double counting; `test_duplicate_retry_and_conflict_resolution`, `test_r01_f02`, `test_f10_aggregator_collapsed_exact_duplicate_reconciled` |
| DI-06 | Phân biệt superseded, incompatible và conflict trong excluded_results.jsonl | PASS | Reconcile đầy đủ provenance và selected attempt của `superseded` vs `conflict` vs `incompatible`; `test_reg01`, `test_reg02`, `test_reg03`, `test_r01_f02` |
| DI-07 | Official analysis bị từ chối khi coverage hoặc integrity không đạt; allow-incomplete không bypass integrity | PASS | `analyze_limits.py` fail-closed `integrity_passed` gate; `test_cli_gates_and_provisional_mode`, `test_r01_f01`–`test_r01_f03`, `test_f10_and_f11_invalid_coverage_contract_rejected_both_gates` |
| DI-08 | Coverage cross-check khớp aggregator, mismatch không bị bỏ qua | PASS | `_cross_validate_coverage` kiểm tra toàn bộ 17 trường của `coverage.json` (bao gồm key existence `smoke_passed` và deterministic `retried_tasks` `sorted(task_id)[:100]`) + 5 artifact còn lại; `test_reg04_and_05`, `test_r01_f02`, `test_r01_f03`, `test_f10_and_f11_invalid_coverage_contract_rejected_both_gates`, `test_f11_valid_sample_list_truncation_passes`, `test_f11b_retried_tasks_deterministic_sorted_prefix_101_retries`, `--validate-only` R01 |
| DI-09 | Malformed input được xử lý bằng lỗi có kiểm soát | PASS | `_check_manifest` xác minh toàn bộ trường/kiểu; `test_reg15`, `test_r01_f04_malformed_manifest_fields_controlled_exit` (exit code 2) |

## B. Statistical correctness (ST-01 – ST-14)

| ID | Điều kiện PASS | Status | Bằng chứng nghiệm thu |
|---|---|---|---|
| ST-01 | Quality metrics khớp công thức và semantics của aggregator | PASS | `test_crosscheck_with_limits_aggregate`, `test_full_coverage_and_hand_computed_metrics` |
| ST-02 | Mean, median, percentile và standard deviation khớp expected values độc lập | PASS | `percentile` khớp `_percentile`, `statistics.stdev`; `test_full_coverage_and_hand_computed_metrics`, `test_reg06` |
| ST-03 | Mọi tỷ lệ sử dụng đúng denominator và xử lý zero denominator | PASS | `safe_div` trong `data.py`; `test_zero_denominator_returns_none`, `test_reg06` |
| ST-04 | Missing, invalid và failed executions không bị chuyển thành nghiệm n=0 | PASS | `test_missing_tasks_not_counted_as_zero`, `test_invalid_solution_excluded_from_quality`, `test_valid_empty_solution_included_in_quality` |
| ST-05 | Null values không bị thay bằng 0 | PASS | `test_null_profiling_values_not_imputed`, `test_r01_f06_oracle_chart_distinguishes_null_from_true_zero` (biểu đồ `oracle_comparison.png` & `reliability_comparison.png` không ép `null` thành `0`) |
| ST-06 | Paired comparison ghép đúng family, input_file và input_sha256 | PASS | `make_input_key` trong `quality.py`; `test_pairwise_vs_common_intersection_and_wtl` |
| ST-07 | Common-intersection quality metrics sử dụng cùng tập input | PASS | `get_common_valid_input_keys`, `compute_common_cohort_summary`, `compute_complexity_analysis`; `test_reg07` |
| ST-08 | Reliability metrics không loại failure một cách sai lệch | PASS | `compute_reliability_summary`, `compute_parameter_sensitivity` (`all_completed_in_slice`); `test_valid_solution_with_solver_crash_retained`, `test_supervisor_timeout_with_valid_solution`, `test_reg06` |
| ST-09 | Complexity bins nhất quán giữa configurations, không mất hoặc đếm trùng input | PASS | `build_feature_bins` tính 1 lần trên unique inputs; `test_reg12_13_14_binning_underflow_overflow_bins1_and_small_sample` |
| ST-10 | Oracle calculation khớp expected values tính độc lập | PASS | `compute_oracle_summary`; `test_oracle_calculation` |
| ST-11 | Spearman correlation xử lý đúng ties, zero variance và insufficient samples | PASS | `spearman_rank_correlation`; `test_complexity_binning_and_spearman` |
| ST-12 | Phát hiện và báo cáo confounding trong parameter sensitivity | PASS | `compute_parameter_confounding`; `test_reg11_confounding_detected_when_multiple_options_vary` |
| ST-13 | Floating-point comparison và rounding tolerance nhất quán với aggregator | PASS | `math.isclose(..., rel_tol=1e-12, abs_tol=1e-9)` + 6dp/4dp CV tolerances; `test_float_tolerance_and_drift_detection` |
| ST-14 | Cross-validation các metric chung với artifact gốc thành công | PASS | 6/6 artifacts `MATCHED` trên R01 (`--validate-only`), synthetic aggregator (`test_crosscheck_with_limits_aggregate`, `test_r01_f02`, `test_r01_f03`, `test_reg17`, `test_f10_aggregator_collapsed_exact_duplicate_reconciled`, `test_f11_valid_sample_list_truncation_passes`) |

## C. Analysis completeness (AN-01 – AN-10)

| ID | Điều kiện PASS | Status | Bằng chứng nghiệm thu |
|---|---|---|---|
| AN-01 | Có coverage và correctness analysis | PASS | `compute_data_quality_rows`, `compute_oversize_validation_rows` |
| AN-02 | Có solution quality analysis | PASS | `compute_configuration_summary`, `compute_common_cohort_summary` |
| AN-03 | Có pairwise và common-intersection comparisons | PASS | `compute_paired_comparisons` (`pairwise_intersection` & `common_intersection`) |
| AN-04 | Có family-specific analysis | PASS | `get_tuning_families` tách độc lập `concave`, `max_polygon` |
| AN-05 | Có input complexity analysis | PASS | `compute_complexity_analysis` (12 raw + proxy features, Spearman) |
| AN-06 | Có runtime và hardware analysis | PASS | `compute_runtime_summary`, `compute_hardware_summary` |
| AN-07 | Có reliability và profiling analysis | PASS | `compute_reliability_summary`, `compute_profiling_analysis` |
| AN-08 | Có parameter sensitivity dựa trên effective configuration | PASS | `resolve_sensitivity_parameter`, `compute_parameter_sensitivity` |
| AN-09 | Có oracle analysis so với baseline và best fixed configuration | PASS | `compute_oracle_summary`; `test_oracle_calculation` |
| AN-10 | Oversize correctness được phân tích riêng, không đưa vào quality ranking | PASS | `compute_oversize_validation_rows`; `test_oversize_validation_isolated` |

## D. Reporting (RP-01 – RP-09)

| ID | Điều kiện PASS | Status | Bằng chứng nghiệm thu |
|---|---|---|---|
| RP-01 | Sinh đầy đủ 13 bảng CSV đã đặc tả | PASS | `test_cli_gates_and_provisional_mode`, `test_reg18_matplotlib_e2e_and_chart_data_matches_tables` |
| RP-02 | Sinh được 10 loại biểu đồ PNG khi có đủ dữ liệu và dependencies | PASS | `test_reg18_matplotlib_e2e_and_chart_data_matches_tables` (10/10 PNG hợp lệ trong venv Matplotlib) |
| RP-03 | Giá trị trong biểu đồ khớp bảng thống kê tương ứng | PASS | `test_reg18_matplotlib_e2e_and_chart_data_matches_tables`, `test_r01_f06_oracle_chart_distinguishes_null_from_true_zero` |
| RP-04 | evaluation.md có đầy đủ nội dung theo đặc tả hiện tại | PASS | `_render_evaluation_markdown` (14 mục); `test_cli_gates_and_provisional_mode` |
| RP-05 | Bảng so sánh ghi rõ cohort, sample counts và denominator | PASS | `complexity_summary.csv`, `parameter_sensitivity.csv`, `paired_comparison.csv`, `evaluation.md` |
| RP-06 | analysis_metadata.json lưu đủ provenance, hashes, filters, versions và analysis parameters | PASS | `test_cli_gates_and_provisional_mode`, `test_reg11_confounding_detected_when_multiple_options_vary` |
| RP-07 | Báo cáo incomplete được gắn nhãn PROVISIONAL rõ ràng | PASS | `test_cli_gates_and_provisional_mode` (`PROVISIONAL REPORT` banner + `provisional=True`) |
| RP-08 | Overwrite không để lại stale outputs hoặc báo cáo hoàn chỉnh giả khi execution thất bại | PASS | `_publish_staged_outputs` backup + rollback trong `reporting.py`; `test_reg08_09_10`, `test_r01_f05_transactional_overwrite_and_rollback` |
| RP-09 | Báo cáo đầy đủ data limitations, missing fields và CPU heterogeneity | PASS | Sections 9, 10, 13 của `evaluation.md` + `hardware_summary.csv` + `profiling_analysis.csv` |

## E. Reusability and safety (RE-01 – RE-09)

| ID | Điều kiện PASS | Status | Bằng chứng nghiệm thu |
|---|---|---|---|
| RE-01 | Không hardcode round ID, workflow run ID, task count, seed hoặc time budget | PASS | Đọc động từ `manifest.json`; kiểm chứng trên nhiều synthetic fixtures. Ngoại lệ F12: giữ nhánh tương thích legacy R01 smoke contract trong `_cross_validate_coverage` (khớp `limits_aggregate.py` lines 582-586 do pipeline không có interface tái sử dụng, chờ người dùng phê duyệt) |
| RE-02 | Hỗ trợ các configuration và tuning parameters mới | PASS | `resolve_sensitivity_parameter` đọc `effective_config.options`; `test_config_running_on_subset_of_families` (`tries`) |
| RE-03 | Hỗ trợ configuration chỉ áp dụng cho một số family | PASS | `test_config_running_on_subset_of_families`, `test_reg16_config_without_baseline_on_family` |
| RE-04 | Cùng dữ liệu và thiết lập cho cùng kết quả thống kê | PASS | Deterministic sorting & pure-stdlib math; `test_reg08_09_10` |
| RE-05 | Không thay đổi dependencies chính của benchmark | PASS | `git diff` xác nhận `pyproject.toml` và `uv.lock` không đổi |
| RE-06 | Solver fingerprint trước và sau giống nhau | PASS | `4de2633de3dc6a489c30d23a8d530419d813d47c525e22eb4cfba299fdf0af30` (trước = sau) |
| RE-07 | SHA-256 của toàn bộ 11 artifact gốc trước và sau giống nhau | PASS | Toàn bộ 11 file trong `results/tuning/R01_angle_step/49613561629/` khớp SHA-256 trước/sau |
| RE-08 | Solver, checker, planner, runner, aggregator và workflow không bị sửa | PASS | `git status --short` xác nhận chỉ sửa/tạo trong phạm vi cho phép |
| RE-09 | Có tài liệu cài đặt, thực thi, validation và tái sử dụng | PASS | `docs/limits-analysis.md`, `results/tuning/README.md`, `tools/tune/analysis/requirements.txt` |

## F. Quality assurance (QA-01 – QA-10)

| ID | Điều kiện PASS | Status | Bằng chứng nghiệm thu |
|---|---|---|---|
| QA-01 | Toàn bộ analysis unit tests pass | PASS | `.venv\Scripts\pytest.exe tests\test_limits_analysis.py` (`51 passed, 2 skipped` do thiếu matplotlib) |
| QA-02 | Có regression test cho từng finding F01–F09 | PASS | `test_reg01`–`test_reg18`, `test_r01_f01`–`test_r01_f06`, `test_f10_*`, `test_f11_*` |
| QA-03 | Có integration tests với artifact thực sự được sinh từ aggregator | PASS | `test_crosscheck_with_limits_aggregate`, `test_reg01`–`test_reg05`, `test_reg17`, `test_r01_f01`–`test_r01_f03`, `test_f10_*`, `test_f11_*` |
| QA-04 | Các công thức quan trọng được kiểm chứng bằng expected values tính độc lập | PASS | `test_full_coverage_and_hand_computed_metrics`, `test_oracle_calculation`, `test_complexity_binning_and_spearman` |
| QA-05 | End-to-end tests sinh thành công CSV, PNG, Markdown và metadata | PASS | Chạy trong isolated Matplotlib venv: `48 passed in 25.49s` (0 skipped) |
| QA-06 | Validate-only phản ánh chính xác trạng thái artifact R01 thực tế | PASS | `--validate-only` trên R01 (`6/6 MATCHED`, `integrity_passed=True`, exit `0`) |
| QA-07 | Negative tests xác nhận validation gate từ chối dữ liệu lỗi | PASS | `test_cli_gates_and_provisional_mode`, `test_reg01`–`test_reg05`, `test_reg15`, `test_r01_f01`–`test_r01_f04`, `test_f10_and_f11_invalid_coverage_contract_rejected_both_gates`, `--require-complete` trên R01 (exit `2`) |
| QA-08 | Toàn bộ existing benchmark tests liên quan pass | PASS | `.venv\Scripts\pytest.exe tests\test_limits_bench.py tests\test_limits_cleanup.py -q` (`17 passed, 2 skipped`) |
| QA-09 | Ruff check pass | PASS | `.venv\Scripts\ruff.exe check tools\tune\analyze_limits.py tools\tune\analysis tests\test_limits_analysis.py` (`All checks passed!`) |
| QA-10 | Independent code review không còn unresolved findings ảnh hưởng correctness, integrity hoặc reporting | NOT VERIFIED | Chờ reviewer độc lập xác nhận sau khi bàn giao. |
