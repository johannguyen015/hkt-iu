# Benchmark Evaluation — R03_start_ratio (full)

## 1. Executive summary
- Round ID: `R03_start_ratio` (`full`)
- Baseline configuration: `G25`; sensitivity parameter: `start_ratio`
- Coverage: `9100/9100` completed, `0` missing, `0` conflicts, `0` incompatible, `coverage_complete=True`
- Integrity passed: `True`; metric consistency errors: `0`
- Figures generated: `10`, skipped: `0`

## 2. Experiment configuration and provenance
- Strategy: `strip` (version `009`), Engine: `003`, Spyrrow: `0.10.0`
- Seed: `0`, Time budget: `100.0s`, CPU budget: `4`, Runner profile: `linux:4cpu`
- Dataset hash: `bccfaa8fe5c600d711e57f734aa181a216c38e11147b0699e27855ed78d06d44`
- Solver fingerprint: `4de2633de3dc6a489c30d23a8d530419d813d47c525e22eb4cfba299fdf0af30`
- Workflow run IDs: `["49613561629", "49896316119"]`, Attempts: `[1, 2]`
- Reused results: `1900` (`{"count": 1900, "source_round_ids": ["R01_angle_step"], "source_commit_shas": ["d93cbc2b39a2ceed36a6bcd815d5f9b098fd04aa"], "source_workflow_run_ids": ["49613561629"], "source_config_ids": ["G25"]}`)

| config_id | families | overrides | param_value | effective_config_hash |
| --- | --- | --- | --- | --- |
| G25 | concave,max_polygon,oversize | {} | 0.8 | 144b24b31826e51a84780bf08a7c19438ca824179fdebabbbe6d0f49c9463682 |
| S60 | concave,max_polygon | {"start_ratio": 0.6} | 0.6 | 6fee6d72e0dcd83291fe671e0abb176113873b1c7dbd01304634339e15fe27de |
| S65 | concave,max_polygon | {"start_ratio": 0.65} | 0.65 | 2fc8c73ddcf270234248eaf337afbb14a6c34b9d3228759d80d3fc0369da3f7b |
| S70 | concave,max_polygon | {"start_ratio": 0.7} | 0.7 | 7deca608b5fbec496dbb48c5c3d7cf27b966354547a4012e04ee736f94cdf80f |
| S75 | concave,max_polygon | {"start_ratio": 0.75} | 0.75 | 0bb3168ed73a1fc2f9713342776aa288e84c5e620dffb9f9e305e0b3d89e683e |

## 3. Data integrity and coverage
- Cross-validation (`all_matched=True`): `{"coverage.json": true, "summary.csv": true, "diagnostic_results.csv": true, "paired_comparisons.json": true, "oversize_report.json": true, "profiling_summary.csv": true}`
- Excluded records summary (`superseded` vs `conflict` vs `incompatible`): `{"incompatible": 0, "conflict": 0, "superseded": 0, "total": 0}`
- Duplicates collapsed: `0` (raw=`0`, aggregator=`0`, source=`coverage.json (historical aggregator)`), Retries resolved: `0`
- `metadata_n_area_mismatch` count: `0`
- Status counts: `{"valid_solution": 9100}`

| family | config_id | expected_tasks | completed_tasks | valid_tasks | missing_tasks | invalid_tasks | solver_crash_tasks | coverage_rate | valid_rate_completed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | G25 | 1200 | 1200 | 1200 | 0 | 0 | 0 | 1.0 | 1.0 |
| concave | S60 | 1200 | 1200 | 1200 | 0 | 0 | 0 | 1.0 | 1.0 |
| concave | S65 | 1200 | 1200 | 1200 | 0 | 0 | 0 | 1.0 | 1.0 |
| concave | S70 | 1200 | 1200 | 1200 | 0 | 0 | 0 | 1.0 | 1.0 |
| concave | S75 | 1200 | 1200 | 1200 | 0 | 0 | 0 | 1.0 | 1.0 |
| max_polygon | G25 | 600 | 600 | 600 | 0 | 0 | 0 | 1.0 | 1.0 |
| max_polygon | S60 | 600 | 600 | 600 | 0 | 0 | 0 | 1.0 | 1.0 |
| max_polygon | S65 | 600 | 600 | 600 | 0 | 0 | 0 | 1.0 | 1.0 |
| max_polygon | S70 | 600 | 600 | 600 | 0 | 0 | 1 | 1.0 | 1.0 |
| max_polygon | S75 | 600 | 600 | 600 | 0 | 0 | 1 | 1.0 | 1.0 |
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
| concave | S60 | 1200 | 19728 | 16.44 | 12.0 | 0.610288 | 0.610288 | 0.641101 | 0.643759 | 0.009167 |
| concave | S65 | 1200 | 19757 | 16.464167 | 12.0 | 0.610618 | 0.610618 | 0.641303 | 0.644705 | 0.008333 |
| concave | S70 | 1200 | 19756 | 16.463333 | 12.0 | 0.610854 | 0.610854 | 0.641612 | 0.644673 | 0.008333 |
| concave | S75 | 1200 | 19734 | 16.445 | 12.0 | 0.610278 | 0.610278 | 0.641036 | 0.643955 | 0.008333 |
| max_polygon | G25 | 600 | 9546 | 15.91 | 10.0 | 0.591821 | 0.591821 | 0.631273 | 0.618184 | 0.038333 |
| max_polygon | S60 | 600 | 9560 | 15.933333 | 10.5 | 0.586779 | 0.586779 | 0.625326 | 0.619091 | 0.038333 |
| max_polygon | S65 | 600 | 9504 | 15.84 | 10.0 | 0.586412 | 0.586412 | 0.625808 | 0.615464 | 0.041667 |
| max_polygon | S70 | 600 | 9628 | 16.046667 | 11.0 | 0.591085 | 0.591085 | 0.630295 | 0.623494 | 0.038333 |
| max_polygon | S75 | 600 | 9529 | 15.881667 | 10.0 | 0.592582 | 0.592582 | 0.632403 | 0.617083 | 0.04 |

### Common intersection cohort across all configs in family

| family | config_id | common_valid_inputs | common_expected_inputs | total_n | mean_n | mean_packing_ratio | normalized_score | total_WA |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | G25 | 1200 | 1200 | 19734 | 16.445 | 0.640986 | 0.643955 | 4209859982.5877 |
| concave | S60 | 1200 | 1200 | 19728 | 16.44 | 0.641101 | 0.643759 | 4208886232.252 |
| concave | S65 | 1200 | 1200 | 19757 | 16.464167 | 0.641303 | 0.644705 | 4205324605.5062 |
| concave | S70 | 1200 | 1200 | 19756 | 16.463333 | 0.641612 | 0.644673 | 4202773898.2629 |
| concave | S75 | 1200 | 1200 | 19734 | 16.445 | 0.641036 | 0.643955 | 4208999683.2703 |
| max_polygon | G25 | 600 | 600 | 9546 | 15.91 | 0.631273 | 0.618184 | 2204165584.8907 |
| max_polygon | S60 | 600 | 600 | 9560 | 15.933333 | 0.625326 | 0.619091 | 2231395139.895 |
| max_polygon | S65 | 600 | 600 | 9504 | 15.84 | 0.625808 | 0.615464 | 2233375968.6933 |
| max_polygon | S70 | 600 | 600 | 9628 | 16.046667 | 0.630295 | 0.623494 | 2208142350.9294 |
| max_polygon | S75 | 600 | 600 | 9529 | 15.881667 | 0.632403 | 0.617083 | 2200059607.7883 |

## 6. Paired comparisons
Paired comparisons vs `G25` (both pairwise and common intersection):

| family | cohort_mode | candidate_id | baseline_id | paired_valid_count | win_count | tie_count | loss_count | delta_total_n | improvement_percent | delta_mean_runtime_s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | pairwise_intersection | S60 | G25 | 1200 | 67 | 1056 | 77 | -6 | -0.0304 | -0.0341 |
| concave | common_intersection | S60 | G25 | 1200 | 67 | 1056 | 77 | -6 | -0.0304 | -0.0341 |
| concave | pairwise_intersection | S65 | G25 | 1200 | 85 | 1049 | 66 | 23 | 0.1166 | -0.0135 |
| concave | common_intersection | S65 | G25 | 1200 | 85 | 1049 | 66 | 23 | 0.1166 | -0.0135 |
| concave | pairwise_intersection | S70 | G25 | 1200 | 94 | 1037 | 69 | 22 | 0.1115 | 0.0567 |
| concave | common_intersection | S70 | G25 | 1200 | 94 | 1037 | 69 | 22 | 0.1115 | 0.0567 |
| concave | pairwise_intersection | S75 | G25 | 1200 | 74 | 1050 | 76 | 0 | 0.0 | 0.0384 |
| concave | common_intersection | S75 | G25 | 1200 | 74 | 1050 | 76 | 0 | 0.0 | 0.0384 |
| max_polygon | pairwise_intersection | S60 | G25 | 600 | 45 | 495 | 60 | 14 | 0.1467 | -0.0011 |
| max_polygon | common_intersection | S60 | G25 | 600 | 45 | 495 | 60 | 14 | 0.1467 | -0.0011 |
| max_polygon | pairwise_intersection | S65 | G25 | 600 | 37 | 515 | 48 | -42 | -0.44 | -0.0268 |
| max_polygon | common_intersection | S65 | G25 | 600 | 37 | 515 | 48 | -42 | -0.44 | -0.0268 |
| max_polygon | pairwise_intersection | S70 | G25 | 600 | 50 | 514 | 36 | 82 | 0.859 | -0.0037 |
| max_polygon | common_intersection | S70 | G25 | 600 | 50 | 514 | 36 | 82 | 0.859 | -0.0037 |
| max_polygon | pairwise_intersection | S75 | G25 | 600 | 48 | 512 | 40 | -17 | -0.1781 | -0.1029 |
| max_polygon | common_intersection | S75 | G25 | 600 | 48 | 512 | 40 | -17 | -0.1781 | -0.1029 |

## 7. Family-specific analysis
Each tuning family (`concave`, `max_polygon`) is analyzed independently. No automatic cross-family weighting or winner selection is applied.

## 8. Input complexity analysis
Derived complexity features are proxies (marked `is_proxy=True`). Primary binning feature: `total_pieces_at_area_bound`. Cross-configuration quality comparisons use `common_mean_packing_ratio` on the equal common-valid cohort.

| family | bin_label | config_id | expected_tasks | completed_tasks | valid_tasks | common_valid_count | paired_valid_count | common_mean_packing_ratio | small_sample_warning | delta_total_n | improvement_percent |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | [6, 160) | G25 | 293 | 293 | 293 | 293 | null | 0.615971 | False | null | null |
| concave | [6, 160) | S60 | 293 | 293 | 293 | 293 | 293 | 0.616644 | False | 0 | 0.0 |
| concave | [6, 160) | S65 | 293 | 293 | 293 | 293 | 293 | 0.614782 | False | -2 | -0.1965 |
| concave | [6, 160) | S70 | 293 | 293 | 293 | 293 | 293 | 0.614187 | False | -5 | -0.4912 |
| concave | [6, 160) | S75 | 293 | 293 | 293 | 293 | 293 | 0.615364 | False | -1 | -0.0982 |
| concave | [160, 427) | G25 | 307 | 307 | 307 | 307 | null | 0.658786 | False | null | null |
| concave | [160, 427) | S60 | 307 | 307 | 307 | 307 | 307 | 0.660275 | False | 3 | 0.0997 |
| concave | [160, 427) | S65 | 307 | 307 | 307 | 307 | 307 | 0.660217 | False | 6 | 0.1993 |
| concave | [160, 427) | S70 | 307 | 307 | 307 | 307 | 307 | 0.661504 | False | 5 | 0.1661 |
| concave | [160, 427) | S75 | 307 | 307 | 307 | 307 | 307 | 0.660862 | False | 7 | 0.2326 |
| concave | [427, 961) | G25 | 299 | 299 | 299 | 299 | null | 0.65123 | False | null | null |
| concave | [427, 961) | S60 | 299 | 299 | 299 | 299 | 299 | 0.649461 | False | -12 | -0.2228 |
| concave | [427, 961) | S65 | 299 | 299 | 299 | 299 | 299 | 0.651113 | False | 4 | 0.0743 |
| concave | [427, 961) | S70 | 299 | 299 | 299 | 299 | 299 | 0.652028 | False | 9 | 0.1671 |
| concave | [427, 961) | S75 | 299 | 299 | 299 | 299 | 299 | 0.650118 | False | -4 | -0.0743 |
| concave | [961, 3160] | G25 | 301 | 301 | 301 | 301 | null | 0.637003 | False | null | null |
| concave | [961, 3160] | S60 | 301 | 301 | 301 | 301 | 301 | 0.637048 | False | 3 | 0.0291 |
| concave | [961, 3160] | S65 | 301 | 301 | 301 | 301 | 301 | 0.638083 | False | 15 | 0.1453 |
| concave | [961, 3160] | S70 | 301 | 301 | 301 | 301 | 301 | 0.637673 | False | 13 | 0.126 |
| concave | [961, 3160] | S75 | 301 | 301 | 301 | 301 | 301 | 0.636781 | False | -2 | -0.0194 |
| max_polygon | [40, 320) | G25 | 146 | 146 | 146 | 146 | null | 0.661171 | False | null | null |
| max_polygon | [40, 320) | S60 | 146 | 146 | 146 | 146 | 146 | 0.634475 | False | -17 | -4.7887 |
| max_polygon | [40, 320) | S65 | 146 | 146 | 146 | 146 | 146 | 0.65455 | False | -7 | -1.9718 |
| max_polygon | [40, 320) | S70 | 146 | 146 | 146 | 146 | 146 | 0.654566 | False | -6 | -1.6901 |
| max_polygon | [40, 320) | S75 | 146 | 146 | 146 | 146 | 146 | 0.663682 | False | 0 | 0.0 |
| max_polygon | [320, 760) | G25 | 147 | 147 | 147 | 147 | null | 0.635309 | False | null | null |
| max_polygon | [320, 760) | S60 | 147 | 147 | 147 | 147 | 147 | 0.627237 | False | -15 | -1.3526 |
| max_polygon | [320, 760) | S65 | 147 | 147 | 147 | 147 | 147 | 0.617791 | False | -27 | -2.4346 |
| max_polygon | [320, 760) | S70 | 147 | 147 | 147 | 147 | 147 | 0.623345 | False | -15 | -1.3526 |
| max_polygon | [320, 760) | S75 | 147 | 147 | 147 | 147 | 147 | 0.637406 | False | 6 | 0.541 |
| max_polygon | [760, 1560) | G25 | 155 | 155 | 155 | 155 | null | 0.61691 | False | null | null |
| max_polygon | [760, 1560) | S60 | 155 | 155 | 155 | 155 | 155 | 0.630538 | False | 58 | 2.2359 |
| max_polygon | [760, 1560) | S65 | 155 | 155 | 155 | 155 | 155 | 0.62304 | False | 33 | 1.2722 |
| max_polygon | [760, 1560) | S70 | 155 | 155 | 155 | 155 | 155 | 0.623195 | False | 33 | 1.2722 |
| max_polygon | [760, 1560) | S75 | 155 | 155 | 155 | 155 | 155 | 0.624253 | False | 30 | 1.1565 |
| max_polygon | [1560, 3200] | G25 | 152 | 152 | 152 | 152 | null | 0.613299 | False | null | null |
| max_polygon | [1560, 3200] | S60 | 152 | 152 | 152 | 152 | 152 | 0.609375 | False | -12 | -0.2187 |
| max_polygon | [1560, 3200] | S65 | 152 | 152 | 152 | 152 | 152 | 0.608778 | False | -41 | -0.7471 |
| max_polygon | [1560, 3200] | S70 | 152 | 152 | 152 | 152 | 152 | 0.620944 | False | 70 | 1.2755 |
| max_polygon | [1560, 3200] | S75 | 152 | 152 | 152 | 152 | 152 | 0.605831 | False | -53 | -0.9657 |

### Spearman rank correlations (non-causal association only)

| family | candidate_id | baseline_id | sample_count | spearman_rho_delta_n |
| --- | --- | --- | --- | --- |
| concave | S60 | G25 | 1200 | 0.000882 |
| concave | S65 | G25 | 1200 | 0.053118 |
| concave | S70 | G25 | 1200 | 0.070018 |
| concave | S75 | G25 | 1200 | -0.003659 |
| max_polygon | S60 | G25 | 600 | 0.032586 |
| max_polygon | S65 | G25 | 600 | 0.031753 |
| max_polygon | S70 | G25 | 600 | 0.110833 |
| max_polygon | S75 | G25 | 600 | 0.031933 |

## 9. Runtime and hardware analysis
`solver_runtime_s` measures full CLI wall-clock time (including Python startup and I/O), not pure Sparrow time. Hardware groups are reported unscaled without artificial CPU normalization.

| family | config_id | metric_name | sample_count | mean | median_p50 | p95 | max | over_budget_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | G25 | solver_runtime_s | 1200 | 91.8319 | 93.2443 | 95.0495 | 95.1638 | 0 |
| concave | G25 | independent_checker_time_s | 1200 | 0.1214 | 0.1141 | 0.1793 | 0.2607 | null |
| concave | S60 | solver_runtime_s | 1200 | 91.7978 | 93.3373 | 95.0583 | 95.1742 | 0 |
| concave | S60 | independent_checker_time_s | 1200 | 0.1227 | 0.1166 | 0.1876 | 0.3355 | null |
| concave | S65 | solver_runtime_s | 1200 | 91.8184 | 93.2391 | 95.0768 | 95.1617 | 0 |
| concave | S65 | independent_checker_time_s | 1200 | 0.1211 | 0.1136 | 0.1798 | 0.2608 | null |
| concave | S70 | solver_runtime_s | 1200 | 91.8886 | 93.1934 | 95.003 | 95.1623 | 0 |
| concave | S70 | independent_checker_time_s | 1200 | 0.1212 | 0.1146 | 0.1784 | 0.317 | null |
| concave | S75 | solver_runtime_s | 1200 | 91.8703 | 93.2066 | 95.0965 | 95.1519 | 0 |
| concave | S75 | independent_checker_time_s | 1200 | 0.1215 | 0.1141 | 0.1795 | 0.2601 | null |
| max_polygon | G25 | solver_runtime_s | 600 | 89.9442 | 91.526 | 99.583 | 99.6177 | 0 |
| max_polygon | G25 | independent_checker_time_s | 600 | 0.1544 | 0.1332 | 0.2711 | 0.4204 | null |
| max_polygon | S60 | solver_runtime_s | 600 | 89.943 | 91.5532 | 99.5838 | 99.6235 | 0 |
| max_polygon | S60 | independent_checker_time_s | 600 | 0.1545 | 0.1343 | 0.2874 | 0.4257 | null |
| max_polygon | S65 | solver_runtime_s | 600 | 89.9174 | 91.5505 | 99.5835 | 99.6185 | 0 |
| max_polygon | S65 | independent_checker_time_s | 600 | 0.1568 | 0.1353 | 0.2917 | 0.4165 | null |
| max_polygon | S70 | solver_runtime_s | 600 | 89.9405 | 91.6138 | 99.5838 | 99.618 | 0 |
| max_polygon | S70 | independent_checker_time_s | 600 | 0.1553 | 0.1354 | 0.2912 | 0.4046 | null |
| max_polygon | S75 | solver_runtime_s | 600 | 89.8412 | 91.4828 | 99.5839 | 99.7216 | 0 |
| max_polygon | S75 | independent_checker_time_s | 600 | 0.1543 | 0.1356 | 0.2782 | 0.4396 | null |
| oversize | G25 | solver_runtime_s | 100 | 0.1079 | 0.1004 | 0.1354 | 0.1472 | 0 |
| oversize | G25 | independent_checker_time_s | 100 | 0.096 | 0.0885 | 0.1223 | 0.1273 | null |

### CPU model breakdown

| family | config_id | cpu_model | task_count | share_within_group | median_runtime_s | p95_runtime_s |
| --- | --- | --- | --- | --- | --- | --- |
| concave | G25 | AMD EPYC 7763 64-Core Processor | 175 | 0.145833 | 93.1155 | 95.1227 |
| concave | G25 | AMD EPYC 9V45 96-Core Processor | 111 | 0.0925 | 93.4523 | 94.9611 |
| concave | G25 | AMD EPYC 9V74 80-Core Processor | 178 | 0.148333 | 93.07 | 94.797 |
| concave | G25 | INTEL(R) XEON(R) PLATINUM 8573C | 120 | 0.1 | 93.2299 | 95.124 |
| concave | G25 | Intel(R) Xeon(R) 6973P-C | 44 | 0.036667 | 93.3682 | 95.0507 |
| concave | G25 | Intel(R) Xeon(R) 6975P-C | 562 | 0.468333 | 93.2636 | 95.0224 |
| concave | G25 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 10 | 0.008333 | 94.1993 | 95.1291 |
| concave | S60 | AMD EPYC 7763 64-Core Processor | 182 | 0.151667 | 93.4618 | 95.1104 |
| concave | S60 | AMD EPYC 9V45 96-Core Processor | 199 | 0.165833 | 93.4282 | 95.0679 |
| concave | S60 | AMD EPYC 9V74 80-Core Processor | 305 | 0.254167 | 93.204 | 95.0296 |
| concave | S60 | INTEL(R) XEON(R) PLATINUM 8573C | 103 | 0.085833 | 93.1891 | 94.8958 |
| concave | S60 | Intel(R) Xeon(R) 6973P-C | 66 | 0.055 | 93.0342 | 94.8395 |
| concave | S60 | Intel(R) Xeon(R) 6975P-C | 314 | 0.261667 | 93.3861 | 95.0064 |
| concave | S60 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 31 | 0.025833 | 93.6084 | 95.0413 |
| concave | S65 | AMD EPYC 7763 64-Core Processor | 165 | 0.1375 | 93.1932 | 94.9108 |
| concave | S65 | AMD EPYC 9V45 96-Core Processor | 223 | 0.185833 | 93.4425 | 95.0817 |
| concave | S65 | AMD EPYC 9V74 80-Core Processor | 275 | 0.229167 | 93.1889 | 95.0948 |
| concave | S65 | INTEL(R) XEON(R) PLATINUM 8573C | 81 | 0.0675 | 92.8136 | 94.8835 |
| concave | S65 | Intel(R) Xeon(R) 6973P-C | 80 | 0.066667 | 93.4714 | 95.0574 |
| concave | S65 | Intel(R) Xeon(R) 6975P-C | 354 | 0.295 | 93.2307 | 95.0781 |
| concave | S65 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 22 | 0.018333 | 92.9778 | 95.0939 |
| concave | S70 | AMD EPYC 7763 64-Core Processor | 176 | 0.146667 | 93.4849 | 95.0975 |
| concave | S70 | AMD EPYC 9V45 96-Core Processor | 221 | 0.184167 | 93.1423 | 94.9261 |
| concave | S70 | AMD EPYC 9V74 80-Core Processor | 269 | 0.224167 | 93.1925 | 95.0758 |
| concave | S70 | INTEL(R) XEON(R) PLATINUM 8573C | 105 | 0.0875 | 93.2042 | 95.1034 |
| concave | S70 | Intel(R) Xeon(R) 6973P-C | 66 | 0.055 | 93.007 | 94.6973 |
| concave | S70 | Intel(R) Xeon(R) 6975P-C | 348 | 0.29 | 93.1986 | 94.9466 |
| concave | S70 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 15 | 0.0125 | 91.7225 | 94.2756 |
| concave | S75 | AMD EPYC 7763 64-Core Processor | 162 | 0.135 | 93.0147 | 95.0985 |
| concave | S75 | AMD EPYC 9V45 96-Core Processor | 200 | 0.166667 | 93.2861 | 95.0643 |
| concave | S75 | AMD EPYC 9V74 80-Core Processor | 309 | 0.2575 | 93.1404 | 95.0972 |
| concave | S75 | INTEL(R) XEON(R) PLATINUM 8573C | 100 | 0.083333 | 93.1862 | 95.0668 |
| concave | S75 | Intel(R) Xeon(R) 6973P-C | 64 | 0.053333 | 93.2069 | 95.0999 |
| concave | S75 | Intel(R) Xeon(R) 6975P-C | 333 | 0.2775 | 93.1934 | 95.0786 |
| concave | S75 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 32 | 0.026667 | 93.6995 | 95.1291 |
| max_polygon | G25 | AMD EPYC 7763 64-Core Processor | 96 | 0.16 | 91.6923 | 99.611 |
| max_polygon | G25 | AMD EPYC 9V45 96-Core Processor | 67 | 0.111667 | 92.1065 | 97.5768 |
| max_polygon | G25 | AMD EPYC 9V74 80-Core Processor | 95 | 0.158333 | 91.1437 | 94.5475 |
| max_polygon | G25 | INTEL(R) XEON(R) PLATINUM 8573C | 42 | 0.07 | 91.6271 | 99.606 |
| max_polygon | G25 | Intel(R) Xeon(R) 6973P-C | 25 | 0.041667 | 91.8799 | 96.1897 |
| max_polygon | G25 | Intel(R) Xeon(R) 6975P-C | 268 | 0.446667 | 91.4535 | 99.5828 |
| max_polygon | G25 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 7 | 0.011667 | 88.3604 | 92.6948 |
| max_polygon | S60 | AMD EPYC 7763 64-Core Processor | 74 | 0.123333 | 91.6281 | 99.6155 |
| max_polygon | S60 | AMD EPYC 9V45 96-Core Processor | 111 | 0.185 | 92.0493 | 99.5723 |
| max_polygon | S60 | AMD EPYC 9V74 80-Core Processor | 126 | 0.21 | 91.7256 | 94.7394 |
| max_polygon | S60 | INTEL(R) XEON(R) PLATINUM 8573C | 54 | 0.09 | 90.6362 | 99.5933 |
| max_polygon | S60 | Intel(R) Xeon(R) 6973P-C | 45 | 0.075 | 91.1115 | 94.6204 |
| max_polygon | S60 | Intel(R) Xeon(R) 6975P-C | 180 | 0.3 | 91.2181 | 99.583 |
| max_polygon | S60 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 10 | 0.016667 | 92.4735 | 97.0512 |
| max_polygon | S65 | AMD EPYC 7763 64-Core Processor | 89 | 0.148333 | 90.9528 | 94.7601 |
| max_polygon | S65 | AMD EPYC 9V45 96-Core Processor | 108 | 0.18 | 92.0358 | 99.583 |
| max_polygon | S65 | AMD EPYC 9V74 80-Core Processor | 150 | 0.25 | 91.5307 | 97.062 |
| max_polygon | S65 | INTEL(R) XEON(R) PLATINUM 8573C | 57 | 0.095 | 90.3364 | 99.6077 |
| max_polygon | S65 | Intel(R) Xeon(R) 6973P-C | 25 | 0.041667 | 92.8588 | 98.5987 |
| max_polygon | S65 | Intel(R) Xeon(R) 6975P-C | 155 | 0.258333 | 91.6131 | 99.5816 |
| max_polygon | S65 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 16 | 0.026667 | 91.6671 | 99.6055 |
| max_polygon | S70 | AMD EPYC 7763 64-Core Processor | 71 | 0.118333 | 91.6143 | 97.1908 |
| max_polygon | S70 | AMD EPYC 9V45 96-Core Processor | 117 | 0.195 | 91.6269 | 94.5153 |
| max_polygon | S70 | AMD EPYC 9V74 80-Core Processor | 162 | 0.27 | 91.5922 | 99.5368 |
| max_polygon | S70 | INTEL(R) XEON(R) PLATINUM 8573C | 50 | 0.083333 | 92.4173 | 98.464 |
| max_polygon | S70 | Intel(R) Xeon(R) 6973P-C | 31 | 0.051667 | 91.307 | 99.5901 |
| max_polygon | S70 | Intel(R) Xeon(R) 6975P-C | 156 | 0.26 | 91.6783 | 99.5837 |
| max_polygon | S70 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 13 | 0.021667 | 90.7909 | 94.1965 |
| max_polygon | S75 | AMD EPYC 7763 64-Core Processor | 81 | 0.135 | 91.7722 | 99.6123 |
| max_polygon | S75 | AMD EPYC 9V45 96-Core Processor | 121 | 0.201667 | 91.5394 | 94.7253 |
| max_polygon | S75 | AMD EPYC 9V74 80-Core Processor | 154 | 0.256667 | 91.1761 | 99.5938 |
| max_polygon | S75 | INTEL(R) XEON(R) PLATINUM 8573C | 50 | 0.083333 | 92.2442 | 99.6046 |
| max_polygon | S75 | Intel(R) Xeon(R) 6973P-C | 23 | 0.038333 | 89.527 | 99.5839 |
| max_polygon | S75 | Intel(R) Xeon(R) 6975P-C | 160 | 0.266667 | 91.7536 | 99.5808 |
| max_polygon | S75 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 11 | 0.018333 | 89.2723 | 92.851 |
| oversize | G25 | AMD EPYC 7763 64-Core Processor | 20 | 0.2 | 0.132 | 0.1365 |
| oversize | G25 | AMD EPYC 9V45 96-Core Processor | 8 | 0.08 | 0.0951 | 0.1196 |
| oversize | G25 | AMD EPYC 9V74 80-Core Processor | 12 | 0.12 | 0.1099 | 0.1365 |
| oversize | G25 | INTEL(R) XEON(R) PLATINUM 8573C | 2 | 0.02 | 0.1142 | 0.1241 |
| oversize | G25 | Intel(R) Xeon(R) 6973P-C | 6 | 0.06 | 0.1012 | 0.1111 |
| oversize | G25 | Intel(R) Xeon(R) 6975P-C | 52 | 0.52 | 0.0972 | 0.1159 |

## 10. Reliability and profiling

| family | config_id | completed_tasks | solver_crash_count | valid_despite_crash_count | supervisor_timeout_count | outer_timeout_count | fallback_rate | greedy_start_n_mean | sparrow_result_n_mean | final_n_mean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | G25 | 1200 | 0 | 0 | 0 | 0 | 0.070833 | 3.41 | 17.0206 | 16.445 |
| concave | S60 | 1200 | 0 | 0 | 0 | 0 | 0.0725 | 3.45 | 16.9317 | 16.44 |
| concave | S65 | 1200 | 0 | 0 | 0 | 0 | 0.08 | 3.4592 | 17.0371 | 16.4642 |
| concave | S70 | 1200 | 0 | 0 | 0 | 0 | 0.078333 | 3.4833 | 16.9448 | 16.4633 |
| concave | S75 | 1200 | 0 | 0 | 0 | 0 | 0.074167 | 3.4458 | 16.9469 | 16.445 |
| max_polygon | G25 | 600 | 0 | 0 | 39 | 0 | 0.063333 | 0.0 | 17.7435 | 15.91 |
| max_polygon | S60 | 600 | 0 | 0 | 40 | 0 | 0.066667 | 0.0 | 17.9362 | 15.9333 |
| max_polygon | S65 | 600 | 0 | 0 | 42 | 0 | 0.075 | 0.0 | 17.8983 | 15.84 |
| max_polygon | S70 | 600 | 1 | 1 | 41 | 0 | 0.06 | 0.0 | 17.9627 | 16.0467 |
| max_polygon | S75 | 600 | 1 | 1 | 41 | 0 | 0.055 | 0.0 | 17.6463 | 15.8817 |
| oversize | G25 | 100 | 0 | 0 | 0 | 0 | 0.0 | null | null | 0.0 |

### Profiling field coverage (overall)

| metric | observed_count | missing_count | observed_rate | mean | median_p50 | p95 | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| solver_runtime_s | 9100 | 0 | 1.0 | 90.199007 | 92.880472 | 95.096585 | observed |
| independent_checker_time_s | 9100 | 0 | 1.0 | 0.132344 | 0.119333 | 0.230796 | observed |
| input_validation_time_s | 0 | 9100 | 0.0 | null | null | null | unavailable_null |
| preprocessing_time_s | 0 | 9100 | 0.0 | null | null | null | unavailable_null |
| greedy_time_s | 0 | 9100 | 0.0 | null | null | null | unavailable_null |
| sparrow_preparation_time_s | 0 | 9100 | 0.0 | null | null | null | unavailable_null |
| sparrow_optimization_time_s | 0 | 9100 | 0.0 | null | null | null | unavailable_null |
| internal_checker_time_s | 0 | 9100 | 0.0 | null | null | null | unavailable_null |
| output_serialization_time_s | 0 | 9100 | 0.0 | null | null | null | unavailable_null |
| unattributed_time_s | 0 | 9100 | 0.0 | null | null | null | unavailable_null |
| actual_sparrow_attempts | 8696 | 404 | 0.955604 | 2.952507 | 3.0 | 3.0 | observed |
| greedy_start_n | 8870 | 230 | 0.974725 | 2.333484 | 0.0 | 18.0 | observed |
| sparrow_result_n | 8227 | 873 | 0.904066 | 17.256351 | 13.0 | 46.0 | observed |

## 11. Parameter sensitivity
Confounding assessment (`start_ratio`): `{"concave": {"target_parameter": "start_ratio", "varying_parameters": ["start_ratio"], "confounding_parameters": [], "is_confounded": false, "sensitivity_interpretation": "single_parameter_controlled"}, "max_polygon": {"target_parameter": "start_ratio", "varying_parameters": ["start_ratio"], "confounding_parameters": [], "is_confounded": false, "sensitivity_interpretation": "single_parameter_controlled"}}`

Quality metrics use `common_valid`; reliability and runtime metrics use `all_completed_in_slice`.

| family | parameter_name | parameter_value | config_id | is_confounded | common_valid_count | total_n | mean_packing_ratio | completed_tasks | runtime_sample_count | mean_runtime_s | fallback_rate | outer_timeout_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | start_ratio | 0.6 | S60 | False | 1200 | 19728 | 0.641101 | 1200 | 1200 | 91.7978 | 0.0725 | 0.0 |
| concave | start_ratio | 0.65 | S65 | False | 1200 | 19757 | 0.641303 | 1200 | 1200 | 91.8184 | 0.08 | 0.0 |
| concave | start_ratio | 0.7 | S70 | False | 1200 | 19756 | 0.641612 | 1200 | 1200 | 91.8886 | 0.078333 | 0.0 |
| concave | start_ratio | 0.75 | S75 | False | 1200 | 19734 | 0.641036 | 1200 | 1200 | 91.8703 | 0.074167 | 0.0 |
| concave | start_ratio | 0.8 | G25 | False | 1200 | 19734 | 0.640986 | 1200 | 1200 | 91.8319 | 0.070833 | 0.0 |
| max_polygon | start_ratio | 0.6 | S60 | False | 600 | 9560 | 0.625326 | 600 | 600 | 89.943 | 0.066667 | 0.0 |
| max_polygon | start_ratio | 0.65 | S65 | False | 600 | 9504 | 0.625808 | 600 | 600 | 89.9174 | 0.075 | 0.0 |
| max_polygon | start_ratio | 0.7 | S70 | False | 600 | 9628 | 0.630295 | 600 | 600 | 89.9405 | 0.06 | 0.0 |
| max_polygon | start_ratio | 0.75 | S75 | False | 600 | 9529 | 0.632403 | 600 | 600 | 89.8412 | 0.055 | 0.0 |
| max_polygon | start_ratio | 0.8 | G25 | False | 600 | 9546 | 0.631273 | 600 | 600 | 89.9442 | 0.063333 | 0.0 |

## 12. Oracle analysis
Oracle total `n` is the empirical upper bound of choosing the best tested configuration per input on the common cohort, not a deployable selector.

| family | common_valid_inputs | best_fixed_config_id | best_fixed_total_n | baseline_total_n | oracle_total_n | oracle_gain_over_best_fixed_abs | oracle_gain_over_best_fixed_pct | multi_config_tie_best_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | 1200 | S65 | 19757 | 19734 | 19899 | 142 | 0.7187 | 1131 |
| max_polygon | 600 | S70 | 9628 | 9546 | 9894 | 266 | 2.7628 | 544 |

## 13. Limitations
- Internal solver phase timings remain `null` until explicit solver instrumentation is added.
- `solver_runtime_s` includes CLI startup and serialization overhead.
- GitHub-hosted runners span heterogeneous CPU models; uncalibrated runtime differences across CPUs must be interpreted cautiously.
- Complexity proxy features and Spearman correlations are descriptive, non-causal associations.

## 14. Recommendations for the next round
_Pending formal interpretation after complete coverage verification and review of tables/figures._
