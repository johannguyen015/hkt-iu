# Benchmark Evaluation — R05_multiseed_s1 (full)

## 1. Executive summary
- Round ID: `R05_multiseed_s1` (`full`)
- Baseline configuration: `G25`; sensitivity parameter: `sp_expl_frac`
- Coverage: `3700/3700` completed, `0` missing, `0` conflicts, `0` incompatible, `coverage_complete=True`
- Integrity passed: `True`; metric consistency errors: `0`
- Figures generated: `10`, skipped: `0`

## 2. Experiment configuration and provenance
- Strategy: `strip` (version `009`), Engine: `003`, Spyrrow: `0.10.0`
- Seed: `1`, Time budget: `100.0s`, CPU budget: `4`, Runner profile: `linux:4cpu`
- Dataset hash: `bccfaa8fe5c600d711e57f734aa181a216c38e11147b0699e27855ed78d06d44`
- Solver fingerprint: `4de2633de3dc6a489c30d23a8d530419d813d47c525e22eb4cfba299fdf0af30`
- Workflow run IDs: `["50085304899"]`, Attempts: `[1]`
- Reused results: `0` (`{"count": 0, "source_round_ids": [], "source_commit_shas": [], "source_workflow_run_ids": [], "source_config_ids": []}`)

| config_id | families | overrides | param_value | effective_config_hash |
| --- | --- | --- | --- | --- |
| G25 | concave,max_polygon,oversize | {} | 0.9 | af56f76868ff265b4b84721ab3f1d9d16041655d984ab0bee61551b14e304c07 |
| S70E70 | concave,max_polygon | {"start_ratio": 0.7, "sp_expl_frac": 0.7} | 0.7 | 70c594f0d2179424e3357c7dfe951b6238bc3c0dfa7818f392f77523f2f3fa8a |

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
| concave | G25 | 1200 | 19654 | 16.378333 | 12.0 | 0.608505 | 0.608505 | 0.639115 | 0.641344 | 0.0075 |
| concave | S70E70 | 1200 | 19751 | 16.459167 | 12.0 | 0.611024 | 0.611024 | 0.64165 | 0.64451 | 0.0075 |
| max_polygon | G25 | 600 | 9473 | 15.788333 | 10.0 | 0.590304 | 0.590304 | 0.630011 | 0.613457 | 0.04 |
| max_polygon | S70E70 | 600 | 9605 | 16.008333 | 11.0 | 0.597718 | 0.597718 | 0.638063 | 0.622005 | 0.041667 |

### Common intersection cohort across all configs in family

| family | config_id | common_valid_inputs | common_expected_inputs | total_n | mean_n | mean_packing_ratio | normalized_score | total_WA |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | G25 | 1200 | 1200 | 19654 | 16.378333 | 0.639115 | 0.641344 | 4228147670.7211 |
| concave | S70E70 | 1200 | 1200 | 19751 | 16.459167 | 0.64165 | 0.64451 | 4200941895.4301 |
| max_polygon | G25 | 600 | 600 | 9473 | 15.788333 | 0.630011 | 0.613457 | 2212360093.9056 |
| max_polygon | S70E70 | 600 | 600 | 9605 | 16.008333 | 0.638063 | 0.622005 | 2172323091.6006 |

## 6. Paired comparisons
Paired comparisons vs `G25` (both pairwise and common intersection):

| family | cohort_mode | candidate_id | baseline_id | paired_valid_count | win_count | tie_count | loss_count | delta_total_n | improvement_percent | delta_mean_runtime_s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | pairwise_intersection | S70E70 | G25 | 1200 | 113 | 1020 | 67 | 97 | 0.4935 | -0.1422 |
| concave | common_intersection | S70E70 | G25 | 1200 | 113 | 1020 | 67 | 97 | 0.4935 | -0.1422 |
| max_polygon | pairwise_intersection | S70E70 | G25 | 600 | 45 | 526 | 29 | 132 | 1.3934 | -0.114 |
| max_polygon | common_intersection | S70E70 | G25 | 600 | 45 | 526 | 29 | 132 | 1.3934 | -0.114 |

## 7. Family-specific analysis
Each tuning family (`concave`, `max_polygon`) is analyzed independently. No automatic cross-family weighting or winner selection is applied.

## 8. Input complexity analysis
Derived complexity features are proxies (marked `is_proxy=True`). Primary binning feature: `total_pieces_at_area_bound`. Cross-configuration quality comparisons use `common_mean_packing_ratio` on the equal common-valid cohort.

| family | bin_label | config_id | expected_tasks | completed_tasks | valid_tasks | common_valid_count | paired_valid_count | common_mean_packing_ratio | small_sample_warning | delta_total_n | improvement_percent |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | [6, 160) | G25 | 293 | 293 | 293 | 293 | null | 0.612844 | False | null | null |
| concave | [6, 160) | S70E70 | 293 | 293 | 293 | 293 | 293 | 0.612975 | False | 2 | 0.1974 |
| concave | [160, 427) | G25 | 307 | 307 | 307 | 307 | null | 0.658444 | False | null | null |
| concave | [160, 427) | S70E70 | 307 | 307 | 307 | 307 | 307 | 0.662396 | False | 22 | 0.7321 |
| concave | [427, 961) | G25 | 299 | 299 | 299 | 299 | null | 0.64999 | False | null | null |
| concave | [427, 961) | S70E70 | 299 | 299 | 299 | 299 | 299 | 0.653703 | False | 29 | 0.5395 |
| concave | [961, 3160] | G25 | 301 | 301 | 301 | 301 | null | 0.634169 | False | null | null |
| concave | [961, 3160] | S70E70 | 301 | 301 | 301 | 301 | 301 | 0.636428 | False | 44 | 0.4288 |
| max_polygon | [40, 320) | G25 | 146 | 146 | 146 | 146 | null | 0.658089 | False | null | null |
| max_polygon | [40, 320) | S70E70 | 146 | 146 | 146 | 146 | 146 | 0.677838 | False | 9 | 2.5496 |
| max_polygon | [320, 760) | G25 | 147 | 147 | 147 | 147 | null | 0.630776 | False | null | null |
| max_polygon | [320, 760) | S70E70 | 147 | 147 | 147 | 147 | 147 | 0.629076 | False | -1 | -0.0911 |
| max_polygon | [760, 1560) | G25 | 155 | 155 | 155 | 155 | null | 0.634019 | False | null | null |
| max_polygon | [760, 1560) | S70E70 | 155 | 155 | 155 | 155 | 155 | 0.635492 | False | 1 | 0.0375 |
| max_polygon | [1560, 3200] | G25 | 152 | 152 | 152 | 152 | null | 0.598214 | False | null | null |
| max_polygon | [1560, 3200] | S70E70 | 152 | 152 | 152 | 152 | 152 | 0.611173 | False | 123 | 2.2978 |

### Spearman rank correlations (non-causal association only)

| family | candidate_id | baseline_id | sample_count | spearman_rho_delta_n |
| --- | --- | --- | --- | --- |
| concave | S70E70 | G25 | 1200 | -0.004032 |
| max_polygon | S70E70 | G25 | 600 | 0.050766 |

## 9. Runtime and hardware analysis
`solver_runtime_s` measures full CLI wall-clock time (including Python startup and I/O), not pure Sparrow time. Hardware groups are reported unscaled without artificial CPU normalization.

| family | config_id | metric_name | sample_count | mean | median_p50 | p95 | max | over_budget_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | G25 | solver_runtime_s | 1200 | 91.9435 | 93.3108 | 95.0354 | 95.1769 | 0 |
| concave | G25 | independent_checker_time_s | 1200 | 0.1284 | 0.124 | 0.1922 | 0.3339 | null |
| concave | S70E70 | solver_runtime_s | 1200 | 91.8013 | 93.1127 | 94.9491 | 95.1571 | 0 |
| concave | S70E70 | independent_checker_time_s | 1200 | 0.128 | 0.1236 | 0.1969 | 0.2622 | null |
| max_polygon | G25 | solver_runtime_s | 600 | 90.0514 | 91.7036 | 99.5904 | 99.6266 | 0 |
| max_polygon | G25 | independent_checker_time_s | 600 | 0.1632 | 0.1449 | 0.2937 | 0.3983 | null |
| max_polygon | S70E70 | solver_runtime_s | 600 | 89.9374 | 91.5953 | 99.589 | 99.6238 | 0 |
| max_polygon | S70E70 | independent_checker_time_s | 600 | 0.1615 | 0.1428 | 0.299 | 0.4015 | null |
| oversize | G25 | solver_runtime_s | 100 | 0.1118 | 0.1055 | 0.1403 | 0.1472 | 0 |
| oversize | G25 | independent_checker_time_s | 100 | 0.1017 | 0.097 | 0.1273 | 0.1362 | null |

### CPU model breakdown

| family | config_id | cpu_model | task_count | share_within_group | median_runtime_s | p95_runtime_s |
| --- | --- | --- | --- | --- | --- | --- |
| concave | G25 | AMD EPYC 7763 64-Core Processor | 211 | 0.175833 | 93.32 | 95.0025 |
| concave | G25 | AMD EPYC 9V45 96-Core Processor | 174 | 0.145 | 93.3252 | 94.9209 |
| concave | G25 | AMD EPYC 9V74 80-Core Processor | 333 | 0.2775 | 93.4228 | 95.0952 |
| concave | G25 | INTEL(R) XEON(R) PLATINUM 8573C | 164 | 0.136667 | 93.0112 | 94.8915 |
| concave | G25 | Intel(R) Xeon(R) 6973P-C | 39 | 0.0325 | 93.232 | 95.0872 |
| concave | G25 | Intel(R) Xeon(R) 6975P-C | 246 | 0.205 | 93.2358 | 94.9932 |
| concave | G25 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 33 | 0.0275 | 94.0512 | 94.9717 |
| concave | S70E70 | AMD EPYC 7763 64-Core Processor | 220 | 0.183333 | 93.0426 | 94.905 |
| concave | S70E70 | AMD EPYC 9V45 96-Core Processor | 157 | 0.130833 | 93.0707 | 95.0748 |
| concave | S70E70 | AMD EPYC 9V74 80-Core Processor | 319 | 0.265833 | 93.0891 | 94.9252 |
| concave | S70E70 | INTEL(R) XEON(R) PLATINUM 8573C | 153 | 0.1275 | 93.2197 | 94.8659 |
| concave | S70E70 | Intel(R) Xeon(R) 6973P-C | 58 | 0.048333 | 93.3532 | 94.7514 |
| concave | S70E70 | Intel(R) Xeon(R) 6975P-C | 262 | 0.218333 | 93.1706 | 95.0062 |
| concave | S70E70 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 31 | 0.025833 | 93.0993 | 94.7134 |
| max_polygon | G25 | AMD EPYC 7763 64-Core Processor | 98 | 0.163333 | 91.7758 | 99.6155 |
| max_polygon | G25 | AMD EPYC 9V45 96-Core Processor | 83 | 0.138333 | 91.5396 | 95.6622 |
| max_polygon | G25 | AMD EPYC 9V74 80-Core Processor | 166 | 0.276667 | 91.984 | 99.5995 |
| max_polygon | G25 | INTEL(R) XEON(R) PLATINUM 8573C | 86 | 0.143333 | 91.7645 | 99.5925 |
| max_polygon | G25 | Intel(R) Xeon(R) 6973P-C | 18 | 0.03 | 90.7682 | 95.3157 |
| max_polygon | G25 | Intel(R) Xeon(R) 6975P-C | 127 | 0.211667 | 90.4914 | 94.8035 |
| max_polygon | G25 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 22 | 0.036667 | 94.0975 | 99.607 |
| max_polygon | S70E70 | AMD EPYC 7763 64-Core Processor | 104 | 0.173333 | 91.798 | 99.613 |
| max_polygon | S70E70 | AMD EPYC 9V45 96-Core Processor | 72 | 0.12 | 91.4257 | 98.9091 |
| max_polygon | S70E70 | AMD EPYC 9V74 80-Core Processor | 150 | 0.25 | 92.0515 | 99.595 |
| max_polygon | S70E70 | INTEL(R) XEON(R) PLATINUM 8573C | 86 | 0.143333 | 91.683 | 99.607 |
| max_polygon | S70E70 | Intel(R) Xeon(R) 6973P-C | 28 | 0.046667 | 90.6367 | 99.5937 |
| max_polygon | S70E70 | Intel(R) Xeon(R) 6975P-C | 148 | 0.246667 | 90.7952 | 94.6749 |
| max_polygon | S70E70 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 12 | 0.02 | 94.0668 | 94.49 |
| oversize | G25 | AMD EPYC 7763 64-Core Processor | 17 | 0.17 | 0.1305 | 0.143 |
| oversize | G25 | AMD EPYC 9V45 96-Core Processor | 14 | 0.14 | 0.0905 | 0.1017 |
| oversize | G25 | AMD EPYC 9V74 80-Core Processor | 32 | 0.32 | 0.111 | 0.1406 |
| oversize | G25 | INTEL(R) XEON(R) PLATINUM 8573C | 11 | 0.11 | 0.1233 | 0.1307 |
| oversize | G25 | Intel(R) Xeon(R) 6973P-C | 7 | 0.07 | 0.0921 | 0.1108 |
| oversize | G25 | Intel(R) Xeon(R) 6975P-C | 17 | 0.17 | 0.0965 | 0.1001 |
| oversize | G25 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 2 | 0.02 | 0.123 | 0.1231 |

## 10. Reliability and profiling

| family | config_id | completed_tasks | solver_crash_count | valid_despite_crash_count | supervisor_timeout_count | outer_timeout_count | fallback_rate | greedy_start_n_mean | sparrow_result_n_mean | final_n_mean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | G25 | 1200 | 0 | 0 | 0 | 0 | 0.0775 | 3.3967 | 16.9232 | 16.3783 |
| concave | S70E70 | 1200 | 0 | 0 | 0 | 0 | 0.073333 | 3.3933 | 17.0504 | 16.4592 |
| max_polygon | G25 | 600 | 0 | 0 | 42 | 0 | 0.06 | 0.0 | 17.7065 | 15.7883 |
| max_polygon | S70E70 | 600 | 0 | 0 | 41 | 0 | 0.051667 | 0.0 | 17.787 | 16.0083 |
| oversize | G25 | 100 | 0 | 0 | 0 | 0 | 0.0 | null | null | 0.0 |

### Profiling field coverage (overall)

| metric | observed_count | missing_count | observed_rate | mean | median_p50 | p95 | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| solver_runtime_s | 3700 | 0 | 1.0 | 88.783332 | 92.763833 | 95.065862 | observed |
| independent_checker_time_s | 3700 | 0 | 1.0 | 0.138551 | 0.126572 | 0.237631 | observed |
| input_validation_time_s | 0 | 3700 | 0.0 | null | null | null | unavailable_null |
| preprocessing_time_s | 0 | 3700 | 0.0 | null | null | null | unavailable_null |
| greedy_time_s | 0 | 3700 | 0.0 | null | null | null | unavailable_null |
| sparrow_preparation_time_s | 0 | 3700 | 0.0 | null | null | null | unavailable_null |
| sparrow_optimization_time_s | 0 | 3700 | 0.0 | null | null | null | unavailable_null |
| internal_checker_time_s | 0 | 3700 | 0.0 | null | null | null | unavailable_null |
| output_serialization_time_s | 0 | 3700 | 0.0 | null | null | null | unavailable_null |
| unattributed_time_s | 0 | 3700 | 0.0 | null | null | null | unavailable_null |
| actual_sparrow_attempts | 3474 | 226 | 0.938919 | 2.957974 | 3.0 | 3.0 | observed |
| greedy_start_n | 3542 | 158 | 0.957297 | 2.300395 | 0.0 | 17.0 | observed |
| sparrow_result_n | 3294 | 406 | 0.89027 | 17.234973 | 13.0 | 46.0 | observed |

## 11. Parameter sensitivity
Confounding assessment (`sp_expl_frac`): `{"concave": {"target_parameter": "sp_expl_frac", "varying_parameters": ["sp_expl_frac", "start_ratio"], "confounding_parameters": ["start_ratio"], "is_confounded": true, "sensitivity_interpretation": "confounded_multi_parameter"}, "max_polygon": {"target_parameter": "sp_expl_frac", "varying_parameters": ["sp_expl_frac", "start_ratio"], "confounding_parameters": ["start_ratio"], "is_confounded": true, "sensitivity_interpretation": "confounded_multi_parameter"}}`

Quality metrics use `common_valid`; reliability and runtime metrics use `all_completed_in_slice`.

| family | parameter_name | parameter_value | config_id | is_confounded | common_valid_count | total_n | mean_packing_ratio | completed_tasks | runtime_sample_count | mean_runtime_s | fallback_rate | outer_timeout_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | sp_expl_frac | 0.7 | S70E70 | True | 1200 | 19751 | 0.64165 | 1200 | 1200 | 91.8013 | 0.073333 | 0.0 |
| concave | sp_expl_frac | 0.9 | G25 | True | 1200 | 19654 | 0.639115 | 1200 | 1200 | 91.9435 | 0.0775 | 0.0 |
| max_polygon | sp_expl_frac | 0.7 | S70E70 | True | 600 | 9605 | 0.638063 | 600 | 600 | 89.9374 | 0.051667 | 0.0 |
| max_polygon | sp_expl_frac | 0.9 | G25 | True | 600 | 9473 | 0.630011 | 600 | 600 | 90.0514 | 0.06 | 0.0 |

## 12. Oracle analysis
Oracle total `n` is the empirical upper bound of choosing the best tested configuration per input on the common cohort, not a deployable selector.

| family | common_valid_inputs | best_fixed_config_id | best_fixed_total_n | baseline_total_n | oracle_total_n | oracle_gain_over_best_fixed_abs | oracle_gain_over_best_fixed_pct | multi_config_tie_best_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | 1200 | S70E70 | 19751 | 19654 | 19821 | 70 | 0.3544 | 1020 |
| max_polygon | 600 | S70E70 | 9605 | 9473 | 9723 | 118 | 1.2285 | 526 |

## 13. Limitations
- Internal solver phase timings remain `null` until explicit solver instrumentation is added.
- `solver_runtime_s` includes CLI startup and serialization overhead.
- GitHub-hosted runners span heterogeneous CPU models; uncalibrated runtime differences across CPUs must be interpreted cautiously.
- Complexity proxy features and Spearman correlations are descriptive, non-causal associations.

## 14. Recommendations for the next round
_Pending formal interpretation after complete coverage verification and review of tables/figures._
