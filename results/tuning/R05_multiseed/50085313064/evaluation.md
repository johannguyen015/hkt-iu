# Benchmark Evaluation — R05_multiseed_s2 (full)

## 1. Executive summary
- Round ID: `R05_multiseed_s2` (`full`)
- Baseline configuration: `G25`; sensitivity parameter: `sp_expl_frac`
- Coverage: `3700/3700` completed, `0` missing, `0` conflicts, `0` incompatible, `coverage_complete=True`
- Integrity passed: `True`; metric consistency errors: `0`
- Figures generated: `10`, skipped: `0`

## 2. Experiment configuration and provenance
- Strategy: `strip` (version `009`), Engine: `003`, Spyrrow: `0.10.0`
- Seed: `2`, Time budget: `100.0s`, CPU budget: `4`, Runner profile: `linux:4cpu`
- Dataset hash: `bccfaa8fe5c600d711e57f734aa181a216c38e11147b0699e27855ed78d06d44`
- Solver fingerprint: `4de2633de3dc6a489c30d23a8d530419d813d47c525e22eb4cfba299fdf0af30`
- Workflow run IDs: `["50085313064"]`, Attempts: `[1]`
- Reused results: `0` (`{"count": 0, "source_round_ids": [], "source_commit_shas": [], "source_workflow_run_ids": [], "source_config_ids": []}`)

| config_id | families | overrides | param_value | effective_config_hash |
| --- | --- | --- | --- | --- |
| G25 | concave,max_polygon,oversize | {} | 0.9 | 2b15c2285e6a275aeccbab30d2463060a5861cfb11d6fa1fc9d02bd6e2bc434f |
| S70E70 | concave,max_polygon | {"start_ratio": 0.7, "sp_expl_frac": 0.7} | 0.7 | 4a0a47310eea853b98a173da30b650eed0d140128f6dd67edc0ce3a2f02e39f2 |

## 3. Data integrity and coverage
- Cross-validation (`all_matched=True`): `{"coverage.json": true, "summary.csv": true, "diagnostic_results.csv": true, "paired_comparisons.json": true, "oversize_report.json": true, "profiling_summary.csv": true}`
- Excluded records summary (`superseded` vs `conflict` vs `incompatible`): `{"incompatible": 0, "conflict": 0, "superseded": 0, "total": 0}`
- Duplicates collapsed: `0` (raw=`0`, aggregator=`0`, source=`coverage.json (historical aggregator)`), Retries resolved: `0`
- `metadata_n_area_mismatch` count: `0`
- Status counts: `{"valid_solution": 3700}`

| family | config_id | expected_tasks | completed_tasks | valid_tasks | missing_tasks | invalid_tasks | solver_crash_tasks | coverage_rate | valid_rate_completed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | G25 | 1200 | 1200 | 1200 | 0 | 0 | 0 | 1.0 | 1.0 |
| concave | S70E70 | 1200 | 1200 | 1200 | 0 | 0 | 0 | 1.0 | 1.0 |
| max_polygon | G25 | 600 | 600 | 600 | 0 | 0 | 0 | 1.0 | 1.0 |
| max_polygon | S70E70 | 600 | 600 | 600 | 0 | 0 | 0 | 1.0 | 1.0 |
| oversize | G25 | 100 | 100 | 100 | 0 | 0 | 0 | 1.0 | 1.0 |

## 4. Solution correctness
### Oversize validation (isolated from tuning rankings)

| config_id | expected_tasks | completed_tasks | valid_empty_n0_count | valid_nonzero_count | utilization_zero_count | wa_equals_fabric_area_count | all_completed_oversize_valid_empty |
| --- | --- | --- | --- | --- | --- | --- | --- |
| G25 | 100 | 100 | 100 | 0 | 100 | 100 | True |

## 5. Configuration quality comparison
Note: `n_area` is an area-based upper bound (`floor(fabric_area / set_area)`), not the true geometric optimum. `normalized_score = sum(n) / sum(n_area)` whereas `mean_packing_ratio = mean(n / n_area)`. Prefer the common cohort table below for fair cross-configuration comparison.

### Full available valid results per configuration

| family | config_id | valid_count | total_n | mean_n | median_n | mean_utilization | total_utilization_ratio | mean_packing_ratio | normalized_score | area_bound_attainment_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | G25 | 1200 | 19730 | 16.441667 | 12.0 | 0.60979 | 0.60979 | 0.640497 | 0.643824 | 0.008333 |
| concave | S70E70 | 1200 | 19759 | 16.465833 | 12.0 | 0.611082 | 0.611082 | 0.64172 | 0.644771 | 0.0075 |
| max_polygon | G25 | 600 | 9404 | 15.673333 | 10.0 | 0.586371 | 0.586371 | 0.625574 | 0.608988 | 0.038333 |
| max_polygon | S70E70 | 600 | 9619 | 16.031667 | 10.5 | 0.594913 | 0.594913 | 0.634428 | 0.622912 | 0.04 |

### Common intersection cohort across all configs in family

| family | config_id | common_valid_inputs | common_expected_inputs | total_n | mean_n | mean_packing_ratio | normalized_score | total_WA |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | G25 | 1200 | 1200 | 19730 | 16.441667 | 0.640497 | 0.643824 | 4214269450.0071 |
| concave | S70E70 | 1200 | 1200 | 19759 | 16.465833 | 0.64172 | 0.644771 | 4200309664.4319 |
| max_polygon | G25 | 600 | 600 | 9404 | 15.673333 | 0.625574 | 0.608988 | 2233594002.1641 |
| max_polygon | S70E70 | 600 | 600 | 9619 | 16.031667 | 0.634428 | 0.622912 | 2187470108.4187 |

## 6. Paired comparisons
Paired comparisons vs `G25` (both pairwise and common intersection):

| family | cohort_mode | candidate_id | baseline_id | paired_valid_count | win_count | tie_count | loss_count | delta_total_n | improvement_percent | delta_mean_runtime_s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | pairwise_intersection | S70E70 | G25 | 1200 | 108 | 1012 | 80 | 29 | 0.147 | -0.0548 |
| concave | common_intersection | S70E70 | G25 | 1200 | 108 | 1012 | 80 | 29 | 0.147 | -0.0548 |
| max_polygon | pairwise_intersection | S70E70 | G25 | 600 | 52 | 515 | 33 | 215 | 2.2863 | -0.0161 |
| max_polygon | common_intersection | S70E70 | G25 | 600 | 52 | 515 | 33 | 215 | 2.2863 | -0.0161 |

## 7. Family-specific analysis
Each tuning family (`concave`, `max_polygon`) is analyzed independently. No automatic cross-family weighting or winner selection is applied.

## 8. Input complexity analysis
Derived complexity features are proxies (marked `is_proxy=True`). Primary binning feature: `total_pieces_at_area_bound`. Cross-configuration quality comparisons use `common_mean_packing_ratio` on the equal common-valid cohort.

| family | bin_label | config_id | expected_tasks | completed_tasks | valid_tasks | common_valid_count | paired_valid_count | common_mean_packing_ratio | small_sample_warning | delta_total_n | improvement_percent |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | [6, 160) | G25 | 293 | 293 | 293 | 293 | null | 0.61382 | False | null | null |
| concave | [6, 160) | S70E70 | 293 | 293 | 293 | 293 | 293 | 0.612719 | False | 0 | 0.0 |
| concave | [160, 427) | G25 | 307 | 307 | 307 | 307 | null | 0.659923 | False | null | null |
| concave | [160, 427) | S70E70 | 307 | 307 | 307 | 307 | 307 | 0.662287 | False | 7 | 0.2322 |
| concave | [427, 961) | G25 | 299 | 299 | 299 | 299 | null | 0.650365 | False | null | null |
| concave | [427, 961) | S70E70 | 299 | 299 | 299 | 299 | 299 | 0.653575 | False | 22 | 0.409 |
| concave | [961, 3160] | G25 | 301 | 301 | 301 | 301 | null | 0.636848 | False | null | null |
| concave | [961, 3160] | S70E70 | 301 | 301 | 301 | 301 | 301 | 0.637198 | False | 0 | 0.0 |
| max_polygon | [40, 320) | G25 | 146 | 146 | 146 | 146 | null | 0.652609 | False | null | null |
| max_polygon | [40, 320) | S70E70 | 146 | 146 | 146 | 146 | 146 | 0.656148 | False | 1 | 0.2849 |
| max_polygon | [320, 760) | G25 | 147 | 147 | 147 | 147 | null | 0.63221 | False | null | null |
| max_polygon | [320, 760) | S70E70 | 147 | 147 | 147 | 147 | 147 | 0.636073 | False | 3 | 0.2715 |
| max_polygon | [760, 1560) | G25 | 155 | 155 | 155 | 155 | null | 0.627334 | False | null | null |
| max_polygon | [760, 1560) | S70E70 | 155 | 155 | 155 | 155 | 155 | 0.632337 | False | 22 | 0.8333 |
| max_polygon | [1560, 3200] | G25 | 152 | 152 | 152 | 152 | null | 0.591392 | False | null | null |
| max_polygon | [1560, 3200] | S70E70 | 152 | 152 | 152 | 152 | 152 | 0.614105 | False | 189 | 3.5607 |

### Spearman rank correlations (non-causal association only)

| family | candidate_id | baseline_id | sample_count | spearman_rho_delta_n |
| --- | --- | --- | --- | --- |
| concave | S70E70 | G25 | 1200 | 0.001432 |
| max_polygon | S70E70 | G25 | 600 | 0.063649 |

## 9. Runtime and hardware analysis
`solver_runtime_s` measures full CLI wall-clock time (including Python startup and I/O), not pure Sparrow time. Hardware groups are reported unscaled without artificial CPU normalization.

| family | config_id | metric_name | sample_count | mean | median_p50 | p95 | max | over_budget_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | G25 | solver_runtime_s | 1200 | 91.8428 | 93.2862 | 95.0024 | 95.1496 | 0 |
| concave | G25 | independent_checker_time_s | 1200 | 0.1233 | 0.1176 | 0.183 | 0.2526 | null |
| concave | S70E70 | solver_runtime_s | 1200 | 91.788 | 93.0721 | 94.9277 | 95.1577 | 0 |
| concave | S70E70 | independent_checker_time_s | 1200 | 0.1244 | 0.1188 | 0.1891 | 0.2609 | null |
| max_polygon | G25 | solver_runtime_s | 600 | 89.9085 | 91.2816 | 99.5829 | 99.618 | 0 |
| max_polygon | G25 | independent_checker_time_s | 600 | 0.1563 | 0.1368 | 0.2883 | 0.4017 | null |
| max_polygon | S70E70 | solver_runtime_s | 600 | 89.8924 | 91.4354 | 99.5832 | 99.6191 | 0 |
| max_polygon | S70E70 | independent_checker_time_s | 600 | 0.1612 | 0.1398 | 0.3115 | 0.4114 | null |
| oversize | G25 | solver_runtime_s | 100 | 0.1081 | 0.1043 | 0.1361 | 0.1465 | 0 |
| oversize | G25 | independent_checker_time_s | 100 | 0.0972 | 0.0943 | 0.123 | 0.1262 | null |

### CPU model breakdown

| family | config_id | cpu_model | task_count | share_within_group | median_runtime_s | p95_runtime_s |
| --- | --- | --- | --- | --- | --- | --- |
| concave | G25 | AMD EPYC 7763 64-Core Processor | 180 | 0.15 | 93.291 | 94.9415 |
| concave | G25 | AMD EPYC 9V45 96-Core Processor | 178 | 0.148333 | 93.3587 | 94.985 |
| concave | G25 | AMD EPYC 9V74 80-Core Processor | 260 | 0.216667 | 93.4189 | 94.9833 |
| concave | G25 | INTEL(R) XEON(R) PLATINUM 8573C | 101 | 0.084167 | 93.255 | 95.0953 |
| concave | G25 | Intel(R) Xeon(R) 6973P-C | 68 | 0.056667 | 93.5017 | 95.0223 |
| concave | G25 | Intel(R) Xeon(R) 6975P-C | 377 | 0.314167 | 93.0796 | 94.9446 |
| concave | G25 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 36 | 0.03 | 93.2065 | 95.1098 |
| concave | S70E70 | AMD EPYC 7763 64-Core Processor | 208 | 0.173333 | 92.8757 | 94.92 |
| concave | S70E70 | AMD EPYC 9V45 96-Core Processor | 166 | 0.138333 | 93.1949 | 95.0752 |
| concave | S70E70 | AMD EPYC 9V74 80-Core Processor | 272 | 0.226667 | 93.1097 | 94.8651 |
| concave | S70E70 | INTEL(R) XEON(R) PLATINUM 8573C | 106 | 0.088333 | 92.8697 | 94.9423 |
| concave | S70E70 | Intel(R) Xeon(R) 6973P-C | 61 | 0.050833 | 92.5991 | 94.6694 |
| concave | S70E70 | Intel(R) Xeon(R) 6975P-C | 353 | 0.294167 | 93.1823 | 94.9418 |
| concave | S70E70 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 34 | 0.028333 | 92.8263 | 94.9875 |
| max_polygon | G25 | AMD EPYC 7763 64-Core Processor | 96 | 0.16 | 91.9657 | 99.6143 |
| max_polygon | G25 | AMD EPYC 9V45 96-Core Processor | 87 | 0.145 | 91.1789 | 94.5639 |
| max_polygon | G25 | AMD EPYC 9V74 80-Core Processor | 151 | 0.251667 | 91.7491 | 99.5926 |
| max_polygon | G25 | INTEL(R) XEON(R) PLATINUM 8573C | 44 | 0.073333 | 91.7509 | 98.8436 |
| max_polygon | G25 | Intel(R) Xeon(R) 6973P-C | 34 | 0.056667 | 89.594 | 99.5809 |
| max_polygon | G25 | Intel(R) Xeon(R) 6975P-C | 179 | 0.298333 | 91.0259 | 99.5825 |
| max_polygon | G25 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 9 | 0.015 | 91.5325 | 94.1152 |
| max_polygon | S70E70 | AMD EPYC 7763 64-Core Processor | 103 | 0.171667 | 91.1933 | 99.1088 |
| max_polygon | S70E70 | AMD EPYC 9V45 96-Core Processor | 103 | 0.171667 | 90.755 | 95.4096 |
| max_polygon | S70E70 | AMD EPYC 9V74 80-Core Processor | 140 | 0.233333 | 91.0103 | 94.9801 |
| max_polygon | S70E70 | INTEL(R) XEON(R) PLATINUM 8573C | 44 | 0.073333 | 92.435 | 99.6065 |
| max_polygon | S70E70 | Intel(R) Xeon(R) 6973P-C | 28 | 0.046667 | 91.9289 | 99.58 |
| max_polygon | S70E70 | Intel(R) Xeon(R) 6975P-C | 165 | 0.275 | 91.7527 | 99.5826 |
| max_polygon | S70E70 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 17 | 0.028333 | 91.1678 | 99.6042 |
| oversize | G25 | AMD EPYC 7763 64-Core Processor | 13 | 0.13 | 0.1347 | 0.1439 |
| oversize | G25 | AMD EPYC 9V45 96-Core Processor | 16 | 0.16 | 0.0903 | 0.0978 |
| oversize | G25 | AMD EPYC 9V74 80-Core Processor | 27 | 0.27 | 0.1081 | 0.132 |
| oversize | G25 | INTEL(R) XEON(R) PLATINUM 8573C | 5 | 0.05 | 0.1308 | 0.1335 |
| oversize | G25 | Intel(R) Xeon(R) 6973P-C | 9 | 0.09 | 0.1085 | 0.1104 |
| oversize | G25 | Intel(R) Xeon(R) 6975P-C | 26 | 0.26 | 0.0967 | 0.1006 |
| oversize | G25 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 4 | 0.04 | 0.1207 | 0.1257 |

## 10. Reliability and profiling

| family | config_id | completed_tasks | solver_crash_count | valid_despite_crash_count | supervisor_timeout_count | outer_timeout_count | fallback_rate | greedy_start_n_mean | sparrow_result_n_mean | final_n_mean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | G25 | 1200 | 0 | 0 | 0 | 0 | 0.074167 | 3.4333 | 17.0099 | 16.4417 |
| concave | S70E70 | 1200 | 0 | 0 | 0 | 0 | 0.074167 | 3.4217 | 17.009 | 16.4658 |
| max_polygon | G25 | 600 | 0 | 0 | 40 | 0 | 0.06 | 0.0 | 17.6105 | 15.6733 |
| max_polygon | S70E70 | 600 | 0 | 0 | 43 | 0 | 0.056667 | 0.0 | 17.8792 | 16.0317 |
| oversize | G25 | 100 | 0 | 0 | 0 | 0 | 0.0 | null | null | 0.0 |

### Profiling field coverage (overall)

| metric | observed_count | missing_count | observed_rate | mean | median_p50 | p95 | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| solver_runtime_s | 3700 | 0 | 1.0 | 88.715732 | 92.756154 | 95.056331 | observed |
| independent_checker_time_s | 3700 | 0 | 1.0 | 0.134473 | 0.122372 | 0.233904 | observed |
| input_validation_time_s | 0 | 3700 | 0.0 | null | null | null | unavailable_null |
| preprocessing_time_s | 0 | 3700 | 0.0 | null | null | null | unavailable_null |
| greedy_time_s | 0 | 3700 | 0.0 | null | null | null | unavailable_null |
| sparrow_preparation_time_s | 0 | 3700 | 0.0 | null | null | null | unavailable_null |
| sparrow_optimization_time_s | 0 | 3700 | 0.0 | null | null | null | unavailable_null |
| internal_checker_time_s | 0 | 3700 | 0.0 | null | null | null | unavailable_null |
| output_serialization_time_s | 0 | 3700 | 0.0 | null | null | null | unavailable_null |
| unattributed_time_s | 0 | 3700 | 0.0 | null | null | null | unavailable_null |
| actual_sparrow_attempts | 3476 | 224 | 0.939459 | 2.954258 | 3.0 | 3.0 | observed |
| greedy_start_n | 3542 | 158 | 0.957297 | 2.322417 | 0.0 | 17.0 | observed |
| sparrow_result_n | 3294 | 406 | 0.89027 | 17.248937 | 13.0 | 46.0 | observed |

## 11. Parameter sensitivity
Confounding assessment (`sp_expl_frac`): `{"concave": {"target_parameter": "sp_expl_frac", "varying_parameters": ["sp_expl_frac", "start_ratio"], "confounding_parameters": ["start_ratio"], "is_confounded": true, "sensitivity_interpretation": "confounded_multi_parameter"}, "max_polygon": {"target_parameter": "sp_expl_frac", "varying_parameters": ["sp_expl_frac", "start_ratio"], "confounding_parameters": ["start_ratio"], "is_confounded": true, "sensitivity_interpretation": "confounded_multi_parameter"}}`

Quality metrics use `common_valid`; reliability and runtime metrics use `all_completed_in_slice`.

| family | parameter_name | parameter_value | config_id | is_confounded | common_valid_count | total_n | mean_packing_ratio | completed_tasks | runtime_sample_count | mean_runtime_s | fallback_rate | outer_timeout_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | sp_expl_frac | 0.7 | S70E70 | True | 1200 | 19759 | 0.64172 | 1200 | 1200 | 91.788 | 0.074167 | 0.0 |
| concave | sp_expl_frac | 0.9 | G25 | True | 1200 | 19730 | 0.640497 | 1200 | 1200 | 91.8428 | 0.074167 | 0.0 |
| max_polygon | sp_expl_frac | 0.7 | S70E70 | True | 600 | 9619 | 0.634428 | 600 | 600 | 89.8924 | 0.056667 | 0.0 |
| max_polygon | sp_expl_frac | 0.9 | G25 | True | 600 | 9404 | 0.625574 | 600 | 600 | 89.9085 | 0.06 | 0.0 |

## 12. Oracle analysis
Oracle total `n` is the empirical upper bound of choosing the best tested configuration per input on the common cohort, not a deployable selector.

| family | common_valid_inputs | best_fixed_config_id | best_fixed_total_n | baseline_total_n | oracle_total_n | oracle_gain_over_best_fixed_abs | oracle_gain_over_best_fixed_pct | multi_config_tie_best_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | 1200 | S70E70 | 19759 | 19730 | 19840 | 81 | 0.4099 | 1012 |
| max_polygon | 600 | S70E70 | 9619 | 9404 | 9699 | 80 | 0.8317 | 515 |

## 13. Limitations
- Internal solver phase timings remain `null` until explicit solver instrumentation is added.
- `solver_runtime_s` includes CLI startup and serialization overhead.
- GitHub-hosted runners span heterogeneous CPU models; uncalibrated runtime differences across CPUs must be interpreted cautiously.
- Complexity proxy features and Spearman correlations are descriptive, non-causal associations.

## 14. Recommendations for the next round
_Pending formal interpretation after complete coverage verification and review of tables/figures._
