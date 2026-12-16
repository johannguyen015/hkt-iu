# Benchmark Evaluation — R01_angle_step (full)

## 1. Executive summary
- Round ID: `R01_angle_step` (`full`)
- Baseline configuration: `G25`; sensitivity parameter: `angle_step`
- Coverage: `7300/7300` completed, `0` missing, `0` conflicts, `0` incompatible, `coverage_complete=True`
- Integrity passed: `True`; metric consistency errors: `0`
- Figures generated: `10`, skipped: `0`

## 2. Experiment configuration and provenance
- Strategy: `strip` (version `009`), Engine: `003`, Spyrrow: `0.10.0`
- Seed: `0`, Time budget: `100.0s`, CPU budget: `4`, Runner profile: `linux:4cpu`
- Dataset hash: `bccfaa8fe5c600d711e57f734aa181a216c38e11147b0699e27855ed78d06d44`
- Solver fingerprint: `4de2633de3dc6a489c30d23a8d530419d813d47c525e22eb4cfba299fdf0af30`
- Workflow run IDs: `["49613561629"]`, Attempts: `[1, 2]`
- Reused results: `0` (`{"count": 0, "source_round_ids": [], "source_commit_shas": [], "source_workflow_run_ids": [], "source_config_ids": []}`)

| config_id | families | overrides | param_value | effective_config_hash |
| --- | --- | --- | --- | --- |
| G25 | concave,max_polygon,oversize | {} | 90 | 144b24b31826e51a84780bf08a7c19438ca824179fdebabbbe6d0f49c9463682 |
| A45 | concave,max_polygon | {"angle_step": 45} | 45 | f2a24588fc6bd276c35185ed2803827ab4fb5fe1363b5e6bde798cac67889f21 |
| A30 | concave,max_polygon | {"angle_step": 30} | 30 | 5c2f01d51d4b481adaf31b9ea49cedfe04a748533af317e634e11f153218887c |
| A15 | concave,max_polygon | {"angle_step": 15} | 15 | 706f61e804267d97cb2650091e92457bc9033fd53f95e43110cdc6643611e5b6 |

## 3. Data integrity and coverage
- Cross-validation (`all_matched=True`): `{"coverage.json": true, "summary.csv": true, "diagnostic_results.csv": true, "paired_comparisons.json": true, "oversize_report.json": true, "profiling_summary.csv": true}`
- Excluded records summary (`superseded` vs `conflict` vs `incompatible`): `{"incompatible": 0, "conflict": 0, "superseded": 0, "total": 0}`
- Duplicates collapsed: `0` (raw=`0`, aggregator=`0`, source=`coverage.json (historical aggregator)`), Retries resolved: `0`
- `metadata_n_area_mismatch` count: `0`
- Status counts: `{"valid_solution": 7300}`

| family | config_id | expected_tasks | completed_tasks | valid_tasks | missing_tasks | invalid_tasks | solver_crash_tasks | coverage_rate | valid_rate_completed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | A15 | 1200 | 1200 | 1200 | 0 | 0 | 0 | 1.0 | 1.0 |
| concave | A30 | 1200 | 1200 | 1200 | 0 | 0 | 0 | 1.0 | 1.0 |
| concave | A45 | 1200 | 1200 | 1200 | 0 | 0 | 0 | 1.0 | 1.0 |
| concave | G25 | 1200 | 1200 | 1200 | 0 | 0 | 0 | 1.0 | 1.0 |
| max_polygon | A15 | 600 | 600 | 600 | 0 | 0 | 1 | 1.0 | 1.0 |
| max_polygon | A30 | 600 | 600 | 600 | 0 | 0 | 0 | 1.0 | 1.0 |
| max_polygon | A45 | 600 | 600 | 600 | 0 | 0 | 0 | 1.0 | 1.0 |
| max_polygon | G25 | 600 | 600 | 600 | 0 | 0 | 0 | 1.0 | 1.0 |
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
| concave | G25 | 1200 | 19734 | 16.445 | 12.0 | 0.610198 | 0.610198 | 0.640986 | 0.643955 | 0.009167 |
| concave | A45 | 1200 | 19399 | 16.165833 | 12.0 | 0.607066 | 0.607066 | 0.638139 | 0.633023 | 0.01 |
| concave | A30 | 1200 | 19268 | 16.056667 | 12.0 | 0.606521 | 0.606521 | 0.637767 | 0.628749 | 0.010833 |
| concave | A15 | 1200 | 19144 | 15.953333 | 12.0 | 0.606662 | 0.606662 | 0.638149 | 0.624702 | 0.0125 |
| max_polygon | G25 | 600 | 9546 | 15.91 | 10.0 | 0.591821 | 0.591821 | 0.631273 | 0.618184 | 0.038333 |
| max_polygon | A45 | 600 | 9310 | 15.516667 | 10.0 | 0.584717 | 0.584717 | 0.624554 | 0.602901 | 0.04 |
| max_polygon | A30 | 600 | 9079 | 15.131667 | 10.0 | 0.574432 | 0.574432 | 0.613707 | 0.587942 | 0.04 |
| max_polygon | A15 | 600 | 8991 | 14.985 | 10.0 | 0.571684 | 0.571684 | 0.611096 | 0.582243 | 0.041667 |

### Common intersection cohort across all configs in family

| family | config_id | common_valid_inputs | common_expected_inputs | total_n | mean_n | mean_packing_ratio | normalized_score | total_WA |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | G25 | 1200 | 1200 | 19734 | 16.445 | 0.640986 | 0.643955 | 4209859982.5877 |
| concave | A45 | 1200 | 1200 | 19399 | 16.165833 | 0.638139 | 0.633023 | 4243682275.2541 |
| concave | A30 | 1200 | 1200 | 19268 | 16.056667 | 0.637767 | 0.628749 | 4249578496.1629 |
| concave | A15 | 1200 | 1200 | 19144 | 15.953333 | 0.638149 | 0.624702 | 4248053625.5093 |
| max_polygon | G25 | 600 | 600 | 9546 | 15.91 | 0.631273 | 0.618184 | 2204165584.8907 |
| max_polygon | A45 | 600 | 600 | 9310 | 15.516667 | 0.624554 | 0.602901 | 2242529514.4831 |
| max_polygon | A30 | 600 | 600 | 9079 | 15.131667 | 0.613707 | 0.587942 | 2298066775.074 |
| max_polygon | A15 | 600 | 600 | 8991 | 14.985 | 0.611096 | 0.582243 | 2312907493.0162 |

## 6. Paired comparisons
Paired comparisons vs `G25` (both pairwise and common intersection):

| family | cohort_mode | candidate_id | baseline_id | paired_valid_count | win_count | tie_count | loss_count | delta_total_n | improvement_percent | delta_mean_runtime_s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | pairwise_intersection | A45 | G25 | 1200 | 67 | 822 | 311 | -335 | -1.6976 | 0.0044 |
| concave | common_intersection | A45 | G25 | 1200 | 67 | 822 | 311 | -335 | -1.6976 | 0.0044 |
| concave | pairwise_intersection | A30 | G25 | 1200 | 75 | 755 | 370 | -466 | -2.3614 | -0.1275 |
| concave | common_intersection | A30 | G25 | 1200 | 75 | 755 | 370 | -466 | -2.3614 | -0.1275 |
| concave | pairwise_intersection | A15 | G25 | 1200 | 82 | 713 | 405 | -590 | -2.9898 | -0.0872 |
| concave | common_intersection | A15 | G25 | 1200 | 82 | 713 | 405 | -590 | -2.9898 | -0.0872 |
| max_polygon | pairwise_intersection | A45 | G25 | 600 | 21 | 419 | 160 | -236 | -2.4722 | -0.0176 |
| max_polygon | common_intersection | A45 | G25 | 600 | 21 | 419 | 160 | -236 | -2.4722 | -0.0176 |
| max_polygon | pairwise_intersection | A30 | G25 | 600 | 18 | 385 | 197 | -467 | -4.8921 | 0.1889 |
| max_polygon | common_intersection | A30 | G25 | 600 | 18 | 385 | 197 | -467 | -4.8921 | 0.1889 |
| max_polygon | pairwise_intersection | A15 | G25 | 600 | 17 | 351 | 232 | -555 | -5.814 | 0.1922 |
| max_polygon | common_intersection | A15 | G25 | 600 | 17 | 351 | 232 | -555 | -5.814 | 0.1922 |

## 7. Family-specific analysis
Each tuning family (`concave`, `max_polygon`) is analyzed independently. No automatic cross-family weighting or winner selection is applied.

## 8. Input complexity analysis
Derived complexity features are proxies (marked `is_proxy=True`). Primary binning feature: `total_pieces_at_area_bound`. Cross-configuration quality comparisons use `common_mean_packing_ratio` on the equal common-valid cohort.

| family | bin_label | config_id | expected_tasks | completed_tasks | valid_tasks | common_valid_count | paired_valid_count | common_mean_packing_ratio | small_sample_warning | delta_total_n | improvement_percent |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | [6, 160) | G25 | 293 | 293 | 293 | 293 | null | 0.615971 | False | null | null |
| concave | [6, 160) | A45 | 293 | 293 | 293 | 293 | 293 | 0.625407 | False | 9 | 0.8841 |
| concave | [6, 160) | A30 | 293 | 293 | 293 | 293 | 293 | 0.632306 | False | 24 | 2.3576 |
| concave | [6, 160) | A15 | 293 | 293 | 293 | 293 | 293 | 0.643084 | False | 37 | 3.6346 |
| concave | [160, 427) | G25 | 307 | 307 | 307 | 307 | null | 0.658786 | False | null | null |
| concave | [160, 427) | A45 | 307 | 307 | 307 | 307 | 307 | 0.662076 | False | 10 | 0.3322 |
| concave | [160, 427) | A30 | 307 | 307 | 307 | 307 | 307 | 0.663748 | False | 6 | 0.1993 |
| concave | [160, 427) | A15 | 307 | 307 | 307 | 307 | 307 | 0.664373 | False | 0 | 0.0 |
| concave | [427, 961) | G25 | 299 | 299 | 299 | 299 | null | 0.65123 | False | null | null |
| concave | [427, 961) | A45 | 299 | 299 | 299 | 299 | 299 | 0.644559 | False | -63 | -1.1699 |
| concave | [427, 961) | A30 | 299 | 299 | 299 | 299 | 299 | 0.640913 | False | -96 | -1.7827 |
| concave | [427, 961) | A15 | 299 | 299 | 299 | 299 | 299 | 0.636712 | False | -132 | -2.4513 |
| concave | [961, 3160] | G25 | 301 | 301 | 301 | 301 | null | 0.637003 | False | null | null |
| concave | [961, 3160] | A45 | 301 | 301 | 301 | 301 | 301 | 0.61974 | False | -291 | -2.8195 |
| concave | [961, 3160] | A30 | 301 | 301 | 301 | 301 | 301 | 0.613457 | False | -400 | -3.8756 |
| concave | [961, 3160] | A15 | 301 | 301 | 301 | 301 | 301 | 0.608025 | False | -495 | -4.796 |
| max_polygon | [40, 320) | G25 | 146 | 146 | 146 | 146 | null | 0.661171 | False | null | null |
| max_polygon | [40, 320) | A45 | 146 | 146 | 146 | 146 | 146 | 0.662655 | False | -2 | -0.5634 |
| max_polygon | [40, 320) | A30 | 146 | 146 | 146 | 146 | 146 | 0.657518 | False | -2 | -0.5634 |
| max_polygon | [40, 320) | A15 | 146 | 146 | 146 | 146 | 146 | 0.669048 | False | 5 | 1.4085 |
| max_polygon | [320, 760) | G25 | 147 | 147 | 147 | 147 | null | 0.635309 | False | null | null |
| max_polygon | [320, 760) | A45 | 147 | 147 | 147 | 147 | 147 | 0.631752 | False | -7 | -0.6312 |
| max_polygon | [320, 760) | A30 | 147 | 147 | 147 | 147 | 147 | 0.62466 | False | -18 | -1.6231 |
| max_polygon | [320, 760) | A15 | 147 | 147 | 147 | 147 | 147 | 0.623547 | False | -19 | -1.7133 |
| max_polygon | [760, 1560) | G25 | 155 | 155 | 155 | 155 | null | 0.61691 | False | null | null |
| max_polygon | [760, 1560) | A45 | 155 | 155 | 155 | 155 | 155 | 0.623491 | False | 26 | 1.0023 |
| max_polygon | [760, 1560) | A30 | 155 | 155 | 155 | 155 | 155 | 0.608986 | False | -39 | -1.5035 |
| max_polygon | [760, 1560) | A15 | 155 | 155 | 155 | 155 | 155 | 0.592457 | False | -98 | -3.7779 |
| max_polygon | [1560, 3200] | G25 | 152 | 152 | 152 | 152 | null | 0.613299 | False | null | null |
| max_polygon | [1560, 3200] | A45 | 152 | 152 | 152 | 152 | 152 | 0.582082 | False | -253 | -4.6101 |
| max_polygon | [1560, 3200] | A30 | 152 | 152 | 152 | 152 | 152 | 0.565846 | False | -408 | -7.4344 |
| max_polygon | [1560, 3200] | A15 | 152 | 152 | 152 | 152 | 152 | 0.562396 | False | -443 | -8.0722 |

### Spearman rank correlations (non-causal association only)

| family | candidate_id | baseline_id | sample_count | spearman_rho_delta_n |
| --- | --- | --- | --- | --- |
| concave | A45 | G25 | 1200 | -0.544388 |
| concave | A30 | G25 | 1200 | -0.631538 |
| concave | A15 | G25 | 1200 | -0.684371 |
| max_polygon | A45 | G25 | 600 | -0.586719 |
| max_polygon | A30 | G25 | 600 | -0.661292 |
| max_polygon | A15 | G25 | 600 | -0.722548 |

## 9. Runtime and hardware analysis
`solver_runtime_s` measures full CLI wall-clock time (including Python startup and I/O), not pure Sparrow time. Hardware groups are reported unscaled without artificial CPU normalization.

| family | config_id | metric_name | sample_count | mean | median_p50 | p95 | max | over_budget_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | A15 | solver_runtime_s | 1200 | 91.7447 | 93.1806 | 95.0852 | 95.1545 | 0 |
| concave | A15 | independent_checker_time_s | 1200 | 0.1193 | 0.1132 | 0.1692 | 0.268 | null |
| concave | A30 | solver_runtime_s | 1200 | 91.7044 | 93.1943 | 95.0636 | 95.1677 | 0 |
| concave | A30 | independent_checker_time_s | 1200 | 0.1191 | 0.113 | 0.1707 | 0.2602 | null |
| concave | A45 | solver_runtime_s | 1200 | 91.8363 | 93.2582 | 94.9684 | 95.1552 | 0 |
| concave | A45 | independent_checker_time_s | 1200 | 0.1206 | 0.1141 | 0.1795 | 0.2729 | null |
| concave | G25 | solver_runtime_s | 1200 | 91.8319 | 93.2443 | 95.0495 | 95.1638 | 0 |
| concave | G25 | independent_checker_time_s | 1200 | 0.1214 | 0.1141 | 0.1793 | 0.2607 | null |
| max_polygon | A15 | solver_runtime_s | 600 | 90.1363 | 91.6002 | 99.5848 | 99.6184 | 0 |
| max_polygon | A15 | independent_checker_time_s | 600 | 0.1502 | 0.1311 | 0.2693 | 0.389 | null |
| max_polygon | A30 | solver_runtime_s | 600 | 90.1331 | 91.5585 | 99.5844 | 99.6197 | 0 |
| max_polygon | A30 | independent_checker_time_s | 600 | 0.1487 | 0.1322 | 0.2584 | 0.3924 | null |
| max_polygon | A45 | solver_runtime_s | 600 | 89.9266 | 91.6905 | 99.5847 | 99.6193 | 0 |
| max_polygon | A45 | independent_checker_time_s | 600 | 0.1533 | 0.1352 | 0.2851 | 0.3916 | null |
| max_polygon | G25 | solver_runtime_s | 600 | 89.9442 | 91.526 | 99.583 | 99.6177 | 0 |
| max_polygon | G25 | independent_checker_time_s | 600 | 0.1544 | 0.1332 | 0.2711 | 0.4204 | null |
| oversize | G25 | solver_runtime_s | 100 | 0.1079 | 0.1004 | 0.1354 | 0.1472 | 0 |
| oversize | G25 | independent_checker_time_s | 100 | 0.096 | 0.0885 | 0.1223 | 0.1273 | null |

### CPU model breakdown

| family | config_id | cpu_model | task_count | share_within_group | median_runtime_s | p95_runtime_s |
| --- | --- | --- | --- | --- | --- | --- |
| concave | A15 | AMD EPYC 7763 64-Core Processor | 172 | 0.143333 | 93.1861 | 95.1283 |
| concave | A15 | AMD EPYC 9V45 96-Core Processor | 113 | 0.094167 | 93.2905 | 94.9703 |
| concave | A15 | AMD EPYC 9V74 80-Core Processor | 201 | 0.1675 | 93.0749 | 95.0852 |
| concave | A15 | INTEL(R) XEON(R) PLATINUM 8573C | 84 | 0.07 | 93.3032 | 95.1197 |
| concave | A15 | Intel(R) Xeon(R) 6973P-C | 56 | 0.046667 | 92.9811 | 95.0955 |
| concave | A15 | Intel(R) Xeon(R) 6975P-C | 566 | 0.471667 | 93.1573 | 95.0327 |
| concave | A15 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 8 | 0.006667 | 92.6654 | 94.704 |
| concave | A30 | AMD EPYC 7763 64-Core Processor | 163 | 0.135833 | 93.0895 | 95.1278 |
| concave | A30 | AMD EPYC 9V45 96-Core Processor | 110 | 0.091667 | 93.2043 | 95.0664 |
| concave | A30 | AMD EPYC 9V74 80-Core Processor | 184 | 0.153333 | 93.3353 | 94.9632 |
| concave | A30 | INTEL(R) XEON(R) PLATINUM 8573C | 105 | 0.0875 | 93.1249 | 94.8912 |
| concave | A30 | Intel(R) Xeon(R) 6973P-C | 55 | 0.045833 | 92.9228 | 94.7859 |
| concave | A30 | Intel(R) Xeon(R) 6975P-C | 576 | 0.48 | 93.1943 | 95.0501 |
| concave | A30 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 7 | 0.005833 | 92.0923 | 94.4704 |
| concave | A45 | AMD EPYC 7763 64-Core Processor | 191 | 0.159167 | 93.3046 | 94.9087 |
| concave | A45 | AMD EPYC 9V45 96-Core Processor | 97 | 0.080833 | 93.3691 | 95.0803 |
| concave | A45 | AMD EPYC 9V74 80-Core Processor | 189 | 0.1575 | 93.1198 | 95.0841 |
| concave | A45 | INTEL(R) XEON(R) PLATINUM 8573C | 96 | 0.08 | 92.94 | 94.8063 |
| concave | A45 | Intel(R) Xeon(R) 6973P-C | 47 | 0.039167 | 93.3934 | 94.5295 |
| concave | A45 | Intel(R) Xeon(R) 6975P-C | 575 | 0.479167 | 93.3597 | 94.9723 |
| concave | A45 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 5 | 0.004167 | 92.3261 | 94.1049 |
| concave | G25 | AMD EPYC 7763 64-Core Processor | 175 | 0.145833 | 93.1155 | 95.1227 |
| concave | G25 | AMD EPYC 9V45 96-Core Processor | 111 | 0.0925 | 93.4523 | 94.9611 |
| concave | G25 | AMD EPYC 9V74 80-Core Processor | 178 | 0.148333 | 93.07 | 94.797 |
| concave | G25 | INTEL(R) XEON(R) PLATINUM 8573C | 120 | 0.1 | 93.2299 | 95.124 |
| concave | G25 | Intel(R) Xeon(R) 6973P-C | 44 | 0.036667 | 93.3682 | 95.0507 |
| concave | G25 | Intel(R) Xeon(R) 6975P-C | 562 | 0.468333 | 93.2636 | 95.0224 |
| concave | G25 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 10 | 0.008333 | 94.1993 | 95.1291 |
| max_polygon | A15 | AMD EPYC 7763 64-Core Processor | 92 | 0.153333 | 91.1246 | 99.614 |
| max_polygon | A15 | AMD EPYC 9V45 96-Core Processor | 54 | 0.09 | 91.8413 | 96.2085 |
| max_polygon | A15 | AMD EPYC 9V74 80-Core Processor | 88 | 0.146667 | 91.2045 | 95.4795 |
| max_polygon | A15 | INTEL(R) XEON(R) PLATINUM 8573C | 45 | 0.075 | 91.8006 | 99.6008 |
| max_polygon | A15 | Intel(R) Xeon(R) 6973P-C | 25 | 0.041667 | 93.5239 | 99.5901 |
| max_polygon | A15 | Intel(R) Xeon(R) 6975P-C | 291 | 0.485 | 91.6024 | 99.5837 |
| max_polygon | A15 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 5 | 0.008333 | 90.6248 | 94.021 |
| max_polygon | A30 | AMD EPYC 7763 64-Core Processor | 83 | 0.138333 | 92.0133 | 99.2951 |
| max_polygon | A30 | AMD EPYC 9V45 96-Core Processor | 68 | 0.113333 | 91.8694 | 99.5764 |
| max_polygon | A30 | AMD EPYC 9V74 80-Core Processor | 82 | 0.136667 | 91.9492 | 99.5915 |
| max_polygon | A30 | INTEL(R) XEON(R) PLATINUM 8573C | 58 | 0.096667 | 91.7185 | 99.5951 |
| max_polygon | A30 | Intel(R) Xeon(R) 6973P-C | 25 | 0.041667 | 92.1425 | 98.5442 |
| max_polygon | A30 | Intel(R) Xeon(R) 6975P-C | 280 | 0.466667 | 91.0958 | 99.5843 |
| max_polygon | A30 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 4 | 0.006667 | 91.8212 | 93.6693 |
| max_polygon | A45 | AMD EPYC 7763 64-Core Processor | 108 | 0.18 | 91.4016 | 99.6129 |
| max_polygon | A45 | AMD EPYC 9V45 96-Core Processor | 72 | 0.12 | 91.6162 | 99.576 |
| max_polygon | A45 | AMD EPYC 9V74 80-Core Processor | 71 | 0.118333 | 92.0032 | 94.6463 |
| max_polygon | A45 | INTEL(R) XEON(R) PLATINUM 8573C | 48 | 0.08 | 92.3923 | 99.6068 |
| max_polygon | A45 | Intel(R) Xeon(R) 6973P-C | 17 | 0.028333 | 90.3478 | 99.5875 |
| max_polygon | A45 | Intel(R) Xeon(R) 6975P-C | 280 | 0.466667 | 91.6422 | 99.583 |
| max_polygon | A45 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 4 | 0.006667 | 93.5033 | 94.1238 |
| max_polygon | G25 | AMD EPYC 7763 64-Core Processor | 96 | 0.16 | 91.6923 | 99.611 |
| max_polygon | G25 | AMD EPYC 9V45 96-Core Processor | 67 | 0.111667 | 92.1065 | 97.5768 |
| max_polygon | G25 | AMD EPYC 9V74 80-Core Processor | 95 | 0.158333 | 91.1437 | 94.5475 |
| max_polygon | G25 | INTEL(R) XEON(R) PLATINUM 8573C | 42 | 0.07 | 91.6271 | 99.606 |
| max_polygon | G25 | Intel(R) Xeon(R) 6973P-C | 25 | 0.041667 | 91.8799 | 96.1897 |
| max_polygon | G25 | Intel(R) Xeon(R) 6975P-C | 268 | 0.446667 | 91.4535 | 99.5828 |
| max_polygon | G25 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 7 | 0.011667 | 88.3604 | 92.6948 |
| oversize | G25 | AMD EPYC 7763 64-Core Processor | 20 | 0.2 | 0.132 | 0.1365 |
| oversize | G25 | AMD EPYC 9V45 96-Core Processor | 8 | 0.08 | 0.0951 | 0.1196 |
| oversize | G25 | AMD EPYC 9V74 80-Core Processor | 12 | 0.12 | 0.1099 | 0.1365 |
| oversize | G25 | INTEL(R) XEON(R) PLATINUM 8573C | 2 | 0.02 | 0.1142 | 0.1241 |
| oversize | G25 | Intel(R) Xeon(R) 6973P-C | 6 | 0.06 | 0.1012 | 0.1111 |
| oversize | G25 | Intel(R) Xeon(R) 6975P-C | 52 | 0.52 | 0.0972 | 0.1159 |

## 10. Reliability and profiling

| family | config_id | completed_tasks | solver_crash_count | valid_despite_crash_count | supervisor_timeout_count | outer_timeout_count | fallback_rate | greedy_start_n_mean | sparrow_result_n_mean | final_n_mean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | A15 | 1200 | 0 | 0 | 0 | 0 | 0.088333 | 3.4517 | 16.0439 | 15.9533 |
| concave | A30 | 1200 | 0 | 0 | 0 | 0 | 0.0825 | 3.4458 | 16.1599 | 16.0567 |
| concave | A45 | 1200 | 0 | 0 | 0 | 0 | 0.078333 | 3.435 | 16.5181 | 16.1658 |
| concave | G25 | 1200 | 0 | 0 | 0 | 0 | 0.070833 | 3.41 | 17.0206 | 16.445 |
| max_polygon | A15 | 600 | 1 | 1 | 45 | 0 | 0.066667 | 0.0 | 16.9962 | 14.985 |
| max_polygon | A30 | 600 | 0 | 0 | 43 | 0 | 0.07 | 0.0 | 17.1951 | 15.1317 |
| max_polygon | A45 | 600 | 0 | 0 | 45 | 0 | 0.056667 | 0.0 | 17.3371 | 15.5167 |
| max_polygon | G25 | 600 | 0 | 0 | 39 | 0 | 0.063333 | 0.0 | 17.7435 | 15.91 |
| oversize | G25 | 100 | 0 | 0 | 0 | 0 | 0.0 | null | null | 0.0 |

### Profiling field coverage (overall)

| metric | observed_count | missing_count | observed_rate | mean | median_p50 | p95 | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| solver_runtime_s | 7300 | 0 | 1.0 | 89.950081 | 92.857387 | 95.092855 | observed |
| independent_checker_time_s | 7300 | 0 | 1.0 | 0.130162 | 0.118767 | 0.222991 | observed |
| input_validation_time_s | 0 | 7300 | 0.0 | null | null | null | unavailable_null |
| preprocessing_time_s | 0 | 7300 | 0.0 | null | null | null | unavailable_null |
| greedy_time_s | 0 | 7300 | 0.0 | null | null | null | unavailable_null |
| sparrow_preparation_time_s | 0 | 7300 | 0.0 | null | null | null | unavailable_null |
| sparrow_optimization_time_s | 0 | 7300 | 0.0 | null | null | null | unavailable_null |
| internal_checker_time_s | 0 | 7300 | 0.0 | null | null | null | unavailable_null |
| output_serialization_time_s | 0 | 7300 | 0.0 | null | null | null | unavailable_null |
| unattributed_time_s | 0 | 7300 | 0.0 | null | null | null | unavailable_null |
| actual_sparrow_attempts | 6949 | 351 | 0.951918 | 2.952223 | 3.0 | 3.0 | observed |
| greedy_start_n | 7086 | 214 | 0.970685 | 2.327265 | 0.0 | 18.0 | observed |
| sparrow_result_n | 6548 | 752 | 0.896986 | 16.72526 | 12.0 | 45.0 | observed |

## 11. Parameter sensitivity
Confounding assessment (`angle_step`): `{"concave": {"target_parameter": "angle_step", "varying_parameters": ["angle_step"], "confounding_parameters": [], "is_confounded": false, "sensitivity_interpretation": "single_parameter_controlled"}, "max_polygon": {"target_parameter": "angle_step", "varying_parameters": ["angle_step"], "confounding_parameters": [], "is_confounded": false, "sensitivity_interpretation": "single_parameter_controlled"}}`

Quality metrics use `common_valid`; reliability and runtime metrics use `all_completed_in_slice`.

| family | parameter_name | parameter_value | config_id | is_confounded | common_valid_count | total_n | mean_packing_ratio | completed_tasks | runtime_sample_count | mean_runtime_s | fallback_rate | outer_timeout_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | angle_step | 15 | A15 | False | 1200 | 19144 | 0.638149 | 1200 | 1200 | 91.7447 | 0.088333 | 0.0 |
| concave | angle_step | 30 | A30 | False | 1200 | 19268 | 0.637767 | 1200 | 1200 | 91.7044 | 0.0825 | 0.0 |
| concave | angle_step | 45 | A45 | False | 1200 | 19399 | 0.638139 | 1200 | 1200 | 91.8363 | 0.078333 | 0.0 |
| concave | angle_step | 90 | G25 | False | 1200 | 19734 | 0.640986 | 1200 | 1200 | 91.8319 | 0.070833 | 0.0 |
| max_polygon | angle_step | 15 | A15 | False | 600 | 8991 | 0.611096 | 600 | 600 | 90.1363 | 0.066667 | 0.0 |
| max_polygon | angle_step | 30 | A30 | False | 600 | 9079 | 0.613707 | 600 | 600 | 90.1331 | 0.07 | 0.0 |
| max_polygon | angle_step | 45 | A45 | False | 600 | 9310 | 0.624554 | 600 | 600 | 89.9266 | 0.056667 | 0.0 |
| max_polygon | angle_step | 90 | G25 | False | 600 | 9546 | 0.631273 | 600 | 600 | 89.9442 | 0.063333 | 0.0 |

## 12. Oracle analysis
Oracle total `n` is the empirical upper bound of choosing the best tested configuration per input on the common cohort, not a deployable selector.

| family | common_valid_inputs | best_fixed_config_id | best_fixed_total_n | baseline_total_n | oracle_total_n | oracle_gain_over_best_fixed_abs | oracle_gain_over_best_fixed_pct | multi_config_tie_best_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | 1200 | G25 | 19734 | 19734 | 19877 | 143 | 0.7246 | 878 |
| max_polygon | 600 | G25 | 9546 | 9546 | 9704 | 158 | 1.6551 | 439 |

## 13. Limitations
- Internal solver phase timings remain `null` until explicit solver instrumentation is added.
- `solver_runtime_s` includes CLI startup and serialization overhead.
- GitHub-hosted runners span heterogeneous CPU models; uncalibrated runtime differences across CPUs must be interpreted cautiously.
- Complexity proxy features and Spearman correlations are descriptive, non-causal associations.

## 14. Recommendations for the next round
_Pending formal interpretation after complete coverage verification and review of tables/figures._
