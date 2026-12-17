# Benchmark Evaluation — R04_sp_expl_frac (full)

## 1. Executive summary
- Round ID: `R04_sp_expl_frac` (`full`)
- Baseline configuration: `G25`; sensitivity parameter: `sp_expl_frac`
- Coverage: `10900/10900` completed, `0` missing, `0` conflicts, `0` incompatible, `coverage_complete=True`
- Integrity passed: `True`; metric consistency errors: `0`
- Figures generated: `10`, skipped: `0`

## 2. Experiment configuration and provenance
- Strategy: `strip` (version `009`), Engine: `003`, Spyrrow: `0.10.0`
- Seed: `0`, Time budget: `100.0s`, CPU budget: `4`, Runner profile: `linux:4cpu`
- Dataset hash: `bccfaa8fe5c600d711e57f734aa181a216c38e11147b0699e27855ed78d06d44`
- Solver fingerprint: `4de2633de3dc6a489c30d23a8d530419d813d47c525e22eb4cfba299fdf0af30`
- Workflow run IDs: `["49613561629", "49896316119", "50005736808"]`, Attempts: `[1, 2]`
- Reused results: `3699` (`{"count": 3699, "source_round_ids": ["R01_angle_step", "R03_start_ratio"], "source_commit_shas": ["94dc8304d8de0f0e6cf089e391c631d529386392", "d93cbc2b39a2ceed36a6bcd815d5f9b098fd04aa"], "source_workflow_run_ids": ["49613561629", "49896316119"], "source_config_ids": ["G25", "S70"]}`)

| config_id | families | overrides | param_value | effective_config_hash |
| --- | --- | --- | --- | --- |
| G25 | concave,max_polygon,oversize | {} | 0.9 | 144b24b31826e51a84780bf08a7c19438ca824179fdebabbbe6d0f49c9463682 |
| S70 | concave,max_polygon | {"start_ratio": 0.7} | 0.9 | 7deca608b5fbec496dbb48c5c3d7cf27b966354547a4012e04ee736f94cdf80f |
| S70E80 | concave,max_polygon | {"start_ratio": 0.7, "sp_expl_frac": 0.8} | 0.8 | da592245a28c993fec000de819447a1a99bff3d5129a56f6e630e4f85bfbb433 |
| S70E70 | concave,max_polygon | {"start_ratio": 0.7, "sp_expl_frac": 0.7} | 0.7 | ed2d18706da1532405132202c3e18d4b494b1f9b1510896211719c667c390342 |
| S70E60 | concave,max_polygon | {"start_ratio": 0.7, "sp_expl_frac": 0.6} | 0.6 | 15fc8c63119cae39b634d256285b76ea167cdabfb32a432c830f2e96b7ce4679 |
| S70T2 | concave,max_polygon | {"start_ratio": 0.7, "tries": 2} | 0.9 | 4a99e4320b0a1ade1f2a134e62e84e43682d132b50c71b3392d7ed0ce51bab64 |

## 3. Data integrity and coverage
- Cross-validation (`all_matched=True`): `{"coverage.json": true, "summary.csv": true, "diagnostic_results.csv": true, "paired_comparisons.json": true, "oversize_report.json": true, "profiling_summary.csv": true}`
- Excluded records summary (`superseded` vs `conflict` vs `incompatible`): `{"incompatible": 0, "conflict": 0, "superseded": 0, "total": 0}`
- Duplicates collapsed: `0` (raw=`0`, aggregator=`0`, source=`coverage.json (historical aggregator)`), Retries resolved: `0`
- `metadata_n_area_mismatch` count: `0`
- Status counts: `{"valid_solution": 10900}`

| family | config_id | expected_tasks | completed_tasks | valid_tasks | missing_tasks | invalid_tasks | solver_crash_tasks | coverage_rate | valid_rate_completed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | G25 | 1200 | 1200 | 1200 | 0 | 0 | 0 | 1.0 | 1.0 |
| concave | S70 | 1200 | 1200 | 1200 | 0 | 0 | 0 | 1.0 | 1.0 |
| concave | S70E60 | 1200 | 1200 | 1200 | 0 | 0 | 0 | 1.0 | 1.0 |
| concave | S70E70 | 1200 | 1200 | 1200 | 0 | 0 | 0 | 1.0 | 1.0 |
| concave | S70E80 | 1200 | 1200 | 1200 | 0 | 0 | 0 | 1.0 | 1.0 |
| concave | S70T2 | 1200 | 1200 | 1200 | 0 | 0 | 0 | 1.0 | 1.0 |
| max_polygon | G25 | 600 | 600 | 600 | 0 | 0 | 0 | 1.0 | 1.0 |
| max_polygon | S70 | 600 | 600 | 600 | 0 | 0 | 0 | 1.0 | 1.0 |
| max_polygon | S70E60 | 600 | 600 | 600 | 0 | 0 | 0 | 1.0 | 1.0 |
| max_polygon | S70E70 | 600 | 600 | 600 | 0 | 0 | 0 | 1.0 | 1.0 |
| max_polygon | S70E80 | 600 | 600 | 600 | 0 | 0 | 0 | 1.0 | 1.0 |
| max_polygon | S70T2 | 600 | 600 | 600 | 0 | 0 | 0 | 1.0 | 1.0 |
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
| concave | S70 | 1200 | 19756 | 16.463333 | 12.0 | 0.610854 | 0.610854 | 0.641612 | 0.644673 | 0.008333 |
| concave | S70E80 | 1200 | 19770 | 16.475 | 12.0 | 0.611198 | 0.611198 | 0.641981 | 0.64513 | 0.009167 |
| concave | S70E70 | 1200 | 19765 | 16.470833 | 12.0 | 0.611779 | 0.611779 | 0.642599 | 0.644967 | 0.009167 |
| concave | S70E60 | 1200 | 19781 | 16.484167 | 12.0 | 0.612038 | 0.612038 | 0.642899 | 0.645489 | 0.009167 |
| concave | S70T2 | 1200 | 18457 | 15.380833 | 10.0 | 0.580161 | 0.580161 | 0.610129 | 0.602284 | 0.009167 |
| max_polygon | G25 | 600 | 9546 | 15.91 | 10.0 | 0.591821 | 0.591821 | 0.631273 | 0.618184 | 0.038333 |
| max_polygon | S70 | 600 | 9628 | 16.046667 | 11.0 | 0.591085 | 0.591085 | 0.630295 | 0.623494 | 0.038333 |
| max_polygon | S70E80 | 600 | 9536 | 15.893333 | 10.0 | 0.590866 | 0.590866 | 0.630017 | 0.617537 | 0.036667 |
| max_polygon | S70E70 | 600 | 9683 | 16.138333 | 11.0 | 0.596614 | 0.596614 | 0.636009 | 0.627056 | 0.038333 |
| max_polygon | S70E60 | 600 | 9540 | 15.9 | 10.5 | 0.589105 | 0.589105 | 0.627582 | 0.617796 | 0.038333 |
| max_polygon | S70T2 | 600 | 9094 | 15.156667 | 9.0 | 0.556313 | 0.556313 | 0.591474 | 0.588913 | 0.025 |

### Common intersection cohort across all configs in family

| family | config_id | common_valid_inputs | common_expected_inputs | total_n | mean_n | mean_packing_ratio | normalized_score | total_WA |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | G25 | 1200 | 1200 | 19734 | 16.445 | 0.640986 | 0.643955 | 4209859982.5877 |
| concave | S70 | 1200 | 1200 | 19756 | 16.463333 | 0.641612 | 0.644673 | 4202773898.2629 |
| concave | S70E80 | 1200 | 1200 | 19770 | 16.475 | 0.641981 | 0.64513 | 4199057153.036 |
| concave | S70E70 | 1200 | 1200 | 19765 | 16.470833 | 0.642599 | 0.644967 | 4192789673.74 |
| concave | S70E60 | 1200 | 1200 | 19781 | 16.484167 | 0.642899 | 0.645489 | 4189986184.7139 |
| concave | S70T2 | 1200 | 1200 | 18457 | 15.380833 | 0.610129 | 0.602284 | 4534264494.8268 |
| max_polygon | G25 | 600 | 600 | 9546 | 15.91 | 0.631273 | 0.618184 | 2204165584.8907 |
| max_polygon | S70 | 600 | 600 | 9628 | 16.046667 | 0.630295 | 0.623494 | 2208142350.9294 |
| max_polygon | S70E80 | 600 | 600 | 9536 | 15.893333 | 0.630017 | 0.617537 | 2209323519.9523 |
| max_polygon | S70E70 | 600 | 600 | 9683 | 16.138333 | 0.636009 | 0.627056 | 2178281925.8292 |
| max_polygon | S70E60 | 600 | 600 | 9540 | 15.9 | 0.627582 | 0.617796 | 2218833275.9623 |
| max_polygon | S70T2 | 600 | 600 | 9094 | 15.156667 | 0.591474 | 0.588913 | 2395908323.1993 |

## 6. Paired comparisons
Paired comparisons vs `G25` (both pairwise and common intersection):

| family | cohort_mode | candidate_id | baseline_id | paired_valid_count | win_count | tie_count | loss_count | delta_total_n | improvement_percent | delta_mean_runtime_s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | pairwise_intersection | S70 | G25 | 1200 | 94 | 1037 | 69 | 22 | 0.1115 | 0.0567 |
| concave | common_intersection | S70 | G25 | 1200 | 94 | 1037 | 69 | 22 | 0.1115 | 0.0567 |
| concave | pairwise_intersection | S70E80 | G25 | 1200 | 94 | 1043 | 63 | 36 | 0.1824 | -0.0744 |
| concave | common_intersection | S70E80 | G25 | 1200 | 94 | 1043 | 63 | 36 | 0.1824 | -0.0744 |
| concave | pairwise_intersection | S70E70 | G25 | 1200 | 98 | 1037 | 65 | 31 | 0.1571 | -0.0926 |
| concave | common_intersection | S70E70 | G25 | 1200 | 98 | 1037 | 65 | 31 | 0.1571 | -0.0926 |
| concave | pairwise_intersection | S70E60 | G25 | 1200 | 105 | 1031 | 64 | 47 | 0.2382 | -0.151 |
| concave | common_intersection | S70E60 | G25 | 1200 | 105 | 1031 | 64 | 47 | 0.2382 | -0.151 |
| concave | pairwise_intersection | S70T2 | G25 | 1200 | 176 | 818 | 206 | -1277 | -6.4711 | 0.2709 |
| concave | common_intersection | S70T2 | G25 | 1200 | 176 | 818 | 206 | -1277 | -6.4711 | 0.2709 |
| max_polygon | pairwise_intersection | S70 | G25 | 600 | 50 | 514 | 36 | 82 | 0.859 | -0.005 |
| max_polygon | common_intersection | S70 | G25 | 600 | 50 | 514 | 36 | 82 | 0.859 | -0.005 |
| max_polygon | pairwise_intersection | S70E80 | G25 | 600 | 43 | 524 | 33 | -10 | -0.1048 | 0.123 |
| max_polygon | common_intersection | S70E80 | G25 | 600 | 43 | 524 | 33 | -10 | -0.1048 | 0.123 |
| max_polygon | pairwise_intersection | S70E70 | G25 | 600 | 49 | 511 | 40 | 137 | 1.4352 | -0.0247 |
| max_polygon | common_intersection | S70E70 | G25 | 600 | 49 | 511 | 40 | 137 | 1.4352 | -0.0247 |
| max_polygon | pairwise_intersection | S70E60 | G25 | 600 | 45 | 511 | 44 | -6 | -0.0629 | -0.0774 |
| max_polygon | common_intersection | S70E60 | G25 | 600 | 45 | 511 | 44 | -6 | -0.0629 | -0.0774 |
| max_polygon | pairwise_intersection | S70T2 | G25 | 600 | 62 | 378 | 160 | -452 | -4.735 | 0.8992 |
| max_polygon | common_intersection | S70T2 | G25 | 600 | 62 | 378 | 160 | -452 | -4.735 | 0.8992 |

## 7. Family-specific analysis
Each tuning family (`concave`, `max_polygon`) is analyzed independently. No automatic cross-family weighting or winner selection is applied.

## 8. Input complexity analysis
Derived complexity features are proxies (marked `is_proxy=True`). Primary binning feature: `total_pieces_at_area_bound`. Cross-configuration quality comparisons use `common_mean_packing_ratio` on the equal common-valid cohort.

| family | bin_label | config_id | expected_tasks | completed_tasks | valid_tasks | common_valid_count | paired_valid_count | common_mean_packing_ratio | small_sample_warning | delta_total_n | improvement_percent |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | [6, 160) | G25 | 293 | 293 | 293 | 293 | null | 0.615971 | False | null | null |
| concave | [6, 160) | S70 | 293 | 293 | 293 | 293 | 293 | 0.614187 | False | -5 | -0.4912 |
| concave | [6, 160) | S70E80 | 293 | 293 | 293 | 293 | 293 | 0.613705 | False | -3 | -0.2947 |
| concave | [6, 160) | S70E70 | 293 | 293 | 293 | 293 | 293 | 0.616663 | False | 0 | 0.0 |
| concave | [6, 160) | S70E60 | 293 | 293 | 293 | 293 | 293 | 0.615753 | False | -1 | -0.0982 |
| concave | [6, 160) | S70T2 | 293 | 293 | 293 | 293 | 293 | 0.60433 | False | -22 | -2.1611 |
| concave | [160, 427) | G25 | 307 | 307 | 307 | 307 | null | 0.658786 | False | null | null |
| concave | [160, 427) | S70 | 307 | 307 | 307 | 307 | 307 | 0.661504 | False | 5 | 0.1661 |
| concave | [160, 427) | S70E80 | 307 | 307 | 307 | 307 | 307 | 0.661215 | False | 8 | 0.2658 |
| concave | [160, 427) | S70E70 | 307 | 307 | 307 | 307 | 307 | 0.661984 | False | 8 | 0.2658 |
| concave | [160, 427) | S70E60 | 307 | 307 | 307 | 307 | 307 | 0.661792 | False | 10 | 0.3322 |
| concave | [160, 427) | S70T2 | 307 | 307 | 307 | 307 | 307 | 0.638584 | False | -111 | -3.6877 |
| concave | [427, 961) | G25 | 299 | 299 | 299 | 299 | null | 0.65123 | False | null | null |
| concave | [427, 961) | S70 | 299 | 299 | 299 | 299 | 299 | 0.652028 | False | 9 | 0.1671 |
| concave | [427, 961) | S70E80 | 299 | 299 | 299 | 299 | 299 | 0.654236 | False | 21 | 0.39 |
| concave | [427, 961) | S70E70 | 299 | 299 | 299 | 299 | 299 | 0.653799 | False | 24 | 0.4457 |
| concave | [427, 961) | S70E60 | 299 | 299 | 299 | 299 | 299 | 0.655641 | False | 35 | 0.65 |
| concave | [427, 961) | S70T2 | 299 | 299 | 299 | 299 | 299 | 0.60437 | False | -467 | -8.6722 |
| concave | [961, 3160] | G25 | 301 | 301 | 301 | 301 | null | 0.637003 | False | null | null |
| concave | [961, 3160] | S70 | 301 | 301 | 301 | 301 | 301 | 0.637673 | False | 13 | 0.126 |
| concave | [961, 3160] | S70E80 | 301 | 301 | 301 | 301 | 301 | 0.637716 | False | 10 | 0.0969 |
| concave | [961, 3160] | S70E70 | 301 | 301 | 301 | 301 | 301 | 0.636949 | False | -1 | -0.0097 |
| concave | [961, 3160] | S70E60 | 301 | 301 | 301 | 301 | 301 | 0.637397 | False | 3 | 0.0291 |
| concave | [961, 3160] | S70T2 | 301 | 301 | 301 | 301 | 301 | 0.592472 | False | -677 | -6.5594 |
| max_polygon | [40, 320) | G25 | 146 | 146 | 146 | 146 | null | 0.661171 | False | null | null |
| max_polygon | [40, 320) | S70 | 146 | 146 | 146 | 146 | 146 | 0.654566 | False | -6 | -1.6901 |
| max_polygon | [40, 320) | S70E80 | 146 | 146 | 146 | 146 | 146 | 0.665851 | False | 5 | 1.4085 |
| max_polygon | [40, 320) | S70E70 | 146 | 146 | 146 | 146 | 146 | 0.660144 | False | -1 | -0.2817 |
| max_polygon | [40, 320) | S70E60 | 146 | 146 | 146 | 146 | 146 | 0.634279 | False | -14 | -3.9437 |
| max_polygon | [40, 320) | S70T2 | 146 | 146 | 146 | 146 | 146 | 0.573842 | False | -47 | -13.2394 |
| max_polygon | [320, 760) | G25 | 147 | 147 | 147 | 147 | null | 0.635309 | False | null | null |
| max_polygon | [320, 760) | S70 | 147 | 147 | 147 | 147 | 147 | 0.623345 | False | -15 | -1.3526 |
| max_polygon | [320, 760) | S70E80 | 147 | 147 | 147 | 147 | 147 | 0.624134 | False | -20 | -1.8034 |
| max_polygon | [320, 760) | S70E70 | 147 | 147 | 147 | 147 | 147 | 0.624155 | False | -25 | -2.2543 |
| max_polygon | [320, 760) | S70E60 | 147 | 147 | 147 | 147 | 147 | 0.645878 | False | 22 | 1.9838 |
| max_polygon | [320, 760) | S70T2 | 147 | 147 | 147 | 147 | 147 | 0.599616 | False | -60 | -5.4103 |
| max_polygon | [760, 1560) | G25 | 155 | 155 | 155 | 155 | null | 0.61691 | False | null | null |
| max_polygon | [760, 1560) | S70 | 155 | 155 | 155 | 155 | 155 | 0.623195 | False | 33 | 1.2722 |
| max_polygon | [760, 1560) | S70E80 | 155 | 155 | 155 | 155 | 155 | 0.627418 | False | 49 | 1.889 |
| max_polygon | [760, 1560) | S70E70 | 155 | 155 | 155 | 155 | 155 | 0.640849 | False | 101 | 3.8936 |
| max_polygon | [760, 1560) | S70E60 | 155 | 155 | 155 | 155 | 155 | 0.622741 | False | 29 | 1.118 |
| max_polygon | [760, 1560) | S70T2 | 155 | 155 | 155 | 155 | 155 | 0.618759 | False | 9 | 0.347 |
| max_polygon | [1560, 3200] | G25 | 152 | 152 | 152 | 152 | null | 0.613299 | False | null | null |
| max_polygon | [1560, 3200] | S70 | 152 | 152 | 152 | 152 | 152 | 0.620944 | False | 70 | 1.2755 |
| max_polygon | [1560, 3200] | S70E80 | 152 | 152 | 152 | 152 | 152 | 0.603939 | False | -44 | -0.8017 |
| max_polygon | [1560, 3200] | S70E70 | 152 | 152 | 152 | 152 | 152 | 0.619358 | False | 62 | 1.1297 |
| max_polygon | [1560, 3200] | S70E60 | 152 | 152 | 152 | 152 | 152 | 0.608393 | False | -43 | -0.7835 |
| max_polygon | [1560, 3200] | S70T2 | 152 | 152 | 152 | 152 | 152 | 0.572713 | False | -354 | -6.4504 |

### Spearman rank correlations (non-causal association only)

| family | candidate_id | baseline_id | sample_count | spearman_rho_delta_n |
| --- | --- | --- | --- | --- |
| concave | S70 | G25 | 1200 | 0.070018 |
| concave | S70E80 | G25 | 1200 | 0.055431 |
| concave | S70E70 | G25 | 1200 | 0.021617 |
| concave | S70E60 | G25 | 1200 | 0.028496 |
| concave | S70T2 | G25 | 1200 | 0.105038 |
| max_polygon | S70 | G25 | 600 | 0.110833 |
| max_polygon | S70E80 | G25 | 600 | 0.080248 |
| max_polygon | S70E70 | G25 | 600 | 0.060999 |
| max_polygon | S70E60 | G25 | 600 | 0.050409 |
| max_polygon | S70T2 | G25 | 600 | 0.113398 |

## 9. Runtime and hardware analysis
`solver_runtime_s` measures full CLI wall-clock time (including Python startup and I/O), not pure Sparrow time. Hardware groups are reported unscaled without artificial CPU normalization.

| family | config_id | metric_name | sample_count | mean | median_p50 | p95 | max | over_budget_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | G25 | solver_runtime_s | 1200 | 91.8319 | 93.2443 | 95.0495 | 95.1638 | 0 |
| concave | G25 | independent_checker_time_s | 1200 | 0.1214 | 0.1141 | 0.1793 | 0.2607 | null |
| concave | S70 | solver_runtime_s | 1200 | 91.8886 | 93.1934 | 95.003 | 95.1623 | 0 |
| concave | S70 | independent_checker_time_s | 1200 | 0.1212 | 0.1146 | 0.1784 | 0.317 | null |
| concave | S70E60 | solver_runtime_s | 1200 | 91.6809 | 92.9796 | 94.8963 | 95.1676 | 0 |
| concave | S70E60 | independent_checker_time_s | 1200 | 0.1214 | 0.1144 | 0.1812 | 0.263 | null |
| concave | S70E70 | solver_runtime_s | 1200 | 91.7393 | 93.0936 | 94.9491 | 95.1651 | 0 |
| concave | S70E70 | independent_checker_time_s | 1200 | 0.1227 | 0.1152 | 0.1876 | 0.2484 | null |
| concave | S70E80 | solver_runtime_s | 1200 | 91.7575 | 93.1807 | 94.973 | 95.1666 | 0 |
| concave | S70E80 | independent_checker_time_s | 1200 | 0.1219 | 0.1142 | 0.1806 | 0.2606 | null |
| concave | S70T2 | solver_runtime_s | 1200 | 92.1028 | 93.3355 | 95.0799 | 95.1879 | 0 |
| concave | S70T2 | independent_checker_time_s | 1200 | 0.1197 | 0.114 | 0.174 | 0.2477 | null |
| max_polygon | G25 | solver_runtime_s | 600 | 89.9442 | 91.526 | 99.583 | 99.6177 | 0 |
| max_polygon | G25 | independent_checker_time_s | 600 | 0.1544 | 0.1332 | 0.2711 | 0.4204 | null |
| max_polygon | S70 | solver_runtime_s | 600 | 89.9392 | 91.6138 | 99.5838 | 99.618 | 0 |
| max_polygon | S70 | independent_checker_time_s | 600 | 0.1553 | 0.1354 | 0.2912 | 0.4046 | null |
| max_polygon | S70E60 | solver_runtime_s | 600 | 89.8667 | 91.5485 | 99.5835 | 99.6172 | 0 |
| max_polygon | S70E60 | independent_checker_time_s | 600 | 0.1569 | 0.1361 | 0.2891 | 0.4205 | null |
| max_polygon | S70E70 | solver_runtime_s | 600 | 89.9195 | 91.5676 | 99.5851 | 99.629 | 0 |
| max_polygon | S70E70 | independent_checker_time_s | 600 | 0.1577 | 0.1392 | 0.2917 | 0.4121 | null |
| max_polygon | S70E80 | solver_runtime_s | 600 | 90.0672 | 91.6633 | 99.5839 | 99.6174 | 0 |
| max_polygon | S70E80 | independent_checker_time_s | 600 | 0.1558 | 0.1395 | 0.2847 | 0.4204 | null |
| max_polygon | S70T2 | solver_runtime_s | 600 | 90.8434 | 92.0579 | 99.5847 | 99.6176 | 0 |
| max_polygon | S70T2 | independent_checker_time_s | 600 | 0.1523 | 0.1329 | 0.2721 | 0.402 | null |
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
| concave | S70 | AMD EPYC 7763 64-Core Processor | 176 | 0.146667 | 93.4849 | 95.0975 |
| concave | S70 | AMD EPYC 9V45 96-Core Processor | 221 | 0.184167 | 93.1423 | 94.9261 |
| concave | S70 | AMD EPYC 9V74 80-Core Processor | 269 | 0.224167 | 93.1925 | 95.0758 |
| concave | S70 | INTEL(R) XEON(R) PLATINUM 8573C | 105 | 0.0875 | 93.2042 | 95.1034 |
| concave | S70 | Intel(R) Xeon(R) 6973P-C | 66 | 0.055 | 93.007 | 94.6973 |
| concave | S70 | Intel(R) Xeon(R) 6975P-C | 348 | 0.29 | 93.1986 | 94.9466 |
| concave | S70 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 15 | 0.0125 | 91.7225 | 94.2756 |
| concave | S70E60 | AMD EPYC 7763 64-Core Processor | 181 | 0.150833 | 92.9454 | 94.9066 |
| concave | S70E60 | AMD EPYC 9V45 96-Core Processor | 240 | 0.2 | 93.0539 | 94.9722 |
| concave | S70E60 | AMD EPYC 9V74 80-Core Processor | 246 | 0.205 | 93.1039 | 94.9148 |
| concave | S70E60 | INTEL(R) XEON(R) PLATINUM 8573C | 94 | 0.078333 | 93.1902 | 94.8846 |
| concave | S70E60 | Intel(R) Xeon(R) 6973P-C | 49 | 0.040833 | 92.7585 | 94.5209 |
| concave | S70E60 | Intel(R) Xeon(R) 6975P-C | 376 | 0.313333 | 92.8835 | 94.7062 |
| concave | S70E60 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 14 | 0.011667 | 93.8252 | 95.06 |
| concave | S70E70 | AMD EPYC 7763 64-Core Processor | 180 | 0.15 | 93.0865 | 95.1005 |
| concave | S70E70 | AMD EPYC 9V45 96-Core Processor | 239 | 0.199167 | 93.1532 | 94.9454 |
| concave | S70E70 | AMD EPYC 9V74 80-Core Processor | 267 | 0.2225 | 93.2474 | 95.0986 |
| concave | S70E70 | INTEL(R) XEON(R) PLATINUM 8573C | 101 | 0.084167 | 92.8774 | 94.7755 |
| concave | S70E70 | Intel(R) Xeon(R) 6973P-C | 50 | 0.041667 | 93.0103 | 94.7786 |
| concave | S70E70 | Intel(R) Xeon(R) 6975P-C | 343 | 0.285833 | 93.0024 | 94.7887 |
| concave | S70E70 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 20 | 0.016667 | 92.7731 | 94.2146 |
| concave | S70E80 | AMD EPYC 7763 64-Core Processor | 161 | 0.134167 | 92.9053 | 95.0805 |
| concave | S70E80 | AMD EPYC 9V45 96-Core Processor | 244 | 0.203333 | 93.114 | 94.9146 |
| concave | S70E80 | AMD EPYC 9V74 80-Core Processor | 263 | 0.219167 | 93.1505 | 94.8694 |
| concave | S70E80 | INTEL(R) XEON(R) PLATINUM 8573C | 110 | 0.091667 | 92.9701 | 94.9251 |
| concave | S70E80 | Intel(R) Xeon(R) 6973P-C | 41 | 0.034167 | 93.7089 | 94.5111 |
| concave | S70E80 | Intel(R) Xeon(R) 6975P-C | 360 | 0.3 | 93.329 | 94.9844 |
| concave | S70E80 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 21 | 0.0175 | 92.7855 | 95.1171 |
| concave | S70T2 | AMD EPYC 7763 64-Core Processor | 162 | 0.135 | 93.4819 | 95.1126 |
| concave | S70T2 | AMD EPYC 9V45 96-Core Processor | 238 | 0.198333 | 93.5098 | 95.0791 |
| concave | S70T2 | AMD EPYC 9V74 80-Core Processor | 250 | 0.208333 | 93.1814 | 95.081 |
| concave | S70T2 | INTEL(R) XEON(R) PLATINUM 8573C | 108 | 0.09 | 93.3004 | 95.0399 |
| concave | S70T2 | Intel(R) Xeon(R) 6973P-C | 60 | 0.05 | 93.5495 | 94.8338 |
| concave | S70T2 | Intel(R) Xeon(R) 6975P-C | 367 | 0.305833 | 93.1625 | 95.0035 |
| concave | S70T2 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 15 | 0.0125 | 93.9518 | 94.976 |
| max_polygon | G25 | AMD EPYC 7763 64-Core Processor | 96 | 0.16 | 91.6923 | 99.611 |
| max_polygon | G25 | AMD EPYC 9V45 96-Core Processor | 67 | 0.111667 | 92.1065 | 97.5768 |
| max_polygon | G25 | AMD EPYC 9V74 80-Core Processor | 95 | 0.158333 | 91.1437 | 94.5475 |
| max_polygon | G25 | INTEL(R) XEON(R) PLATINUM 8573C | 42 | 0.07 | 91.6271 | 99.606 |
| max_polygon | G25 | Intel(R) Xeon(R) 6973P-C | 25 | 0.041667 | 91.8799 | 96.1897 |
| max_polygon | G25 | Intel(R) Xeon(R) 6975P-C | 268 | 0.446667 | 91.4535 | 99.5828 |
| max_polygon | G25 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 7 | 0.011667 | 88.3604 | 92.6948 |
| max_polygon | S70 | AMD EPYC 7763 64-Core Processor | 71 | 0.118333 | 91.6143 | 97.1908 |
| max_polygon | S70 | AMD EPYC 9V45 96-Core Processor | 117 | 0.195 | 91.6269 | 94.5153 |
| max_polygon | S70 | AMD EPYC 9V74 80-Core Processor | 161 | 0.268333 | 91.5742 | 99.5885 |
| max_polygon | S70 | INTEL(R) XEON(R) PLATINUM 8573C | 50 | 0.083333 | 92.4173 | 98.464 |
| max_polygon | S70 | Intel(R) Xeon(R) 6973P-C | 31 | 0.051667 | 91.307 | 99.5901 |
| max_polygon | S70 | Intel(R) Xeon(R) 6975P-C | 157 | 0.261667 | 91.6998 | 99.5837 |
| max_polygon | S70 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 13 | 0.021667 | 90.7909 | 94.1965 |
| max_polygon | S70E60 | AMD EPYC 7763 64-Core Processor | 101 | 0.168333 | 91.8213 | 99.6104 |
| max_polygon | S70E60 | AMD EPYC 9V45 96-Core Processor | 110 | 0.183333 | 91.1509 | 97.3193 |
| max_polygon | S70E60 | AMD EPYC 9V74 80-Core Processor | 110 | 0.183333 | 90.5873 | 97.5483 |
| max_polygon | S70E60 | INTEL(R) XEON(R) PLATINUM 8573C | 61 | 0.101667 | 92.1008 | 99.6031 |
| max_polygon | S70E60 | Intel(R) Xeon(R) 6973P-C | 22 | 0.036667 | 90.899 | 99.3134 |
| max_polygon | S70E60 | Intel(R) Xeon(R) 6975P-C | 185 | 0.308333 | 91.9496 | 99.5826 |
| max_polygon | S70E60 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 11 | 0.018333 | 91.0151 | 97.1894 |
| max_polygon | S70E70 | AMD EPYC 7763 64-Core Processor | 88 | 0.146667 | 91.0933 | 99.1493 |
| max_polygon | S70E70 | AMD EPYC 9V45 96-Core Processor | 112 | 0.186667 | 91.7181 | 99.5829 |
| max_polygon | S70E70 | AMD EPYC 9V74 80-Core Processor | 115 | 0.191667 | 91.6577 | 99.5962 |
| max_polygon | S70E70 | INTEL(R) XEON(R) PLATINUM 8573C | 63 | 0.105 | 91.6098 | 99.0933 |
| max_polygon | S70E70 | Intel(R) Xeon(R) 6973P-C | 24 | 0.04 | 92.7401 | 96.1894 |
| max_polygon | S70E70 | Intel(R) Xeon(R) 6975P-C | 188 | 0.313333 | 91.5304 | 99.5834 |
| max_polygon | S70E70 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 10 | 0.016667 | 90.8088 | 94.4874 |
| max_polygon | S70E80 | AMD EPYC 7763 64-Core Processor | 95 | 0.158333 | 92.4016 | 99.6111 |
| max_polygon | S70E80 | AMD EPYC 9V45 96-Core Processor | 115 | 0.191667 | 91.2841 | 96.1067 |
| max_polygon | S70E80 | AMD EPYC 9V74 80-Core Processor | 114 | 0.19 | 91.3706 | 99.5962 |
| max_polygon | S70E80 | INTEL(R) XEON(R) PLATINUM 8573C | 60 | 0.1 | 92.3387 | 99.6054 |
| max_polygon | S70E80 | Intel(R) Xeon(R) 6973P-C | 26 | 0.043333 | 90.6335 | 94.6807 |
| max_polygon | S70E80 | Intel(R) Xeon(R) 6975P-C | 186 | 0.31 | 91.6633 | 99.5838 |
| max_polygon | S70E80 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 4 | 0.006667 | 83.2931 | 91.1363 |
| max_polygon | S70T2 | AMD EPYC 7763 64-Core Processor | 82 | 0.136667 | 92.0912 | 99.6147 |
| max_polygon | S70T2 | AMD EPYC 9V45 96-Core Processor | 102 | 0.17 | 91.7402 | 99.5782 |
| max_polygon | S70T2 | AMD EPYC 9V74 80-Core Processor | 136 | 0.226667 | 92.497 | 99.5934 |
| max_polygon | S70T2 | INTEL(R) XEON(R) PLATINUM 8573C | 53 | 0.088333 | 91.7597 | 94.8544 |
| max_polygon | S70T2 | Intel(R) Xeon(R) 6973P-C | 28 | 0.046667 | 91.9546 | 94.7392 |
| max_polygon | S70T2 | Intel(R) Xeon(R) 6975P-C | 194 | 0.323333 | 92.1397 | 99.5843 |
| max_polygon | S70T2 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 5 | 0.008333 | 92.0806 | 94.5062 |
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
| concave | S70 | 1200 | 0 | 0 | 0 | 0 | 0.078333 | 3.4833 | 16.9448 | 16.4633 |
| concave | S70E60 | 1200 | 0 | 0 | 0 | 0 | 0.07 | 3.4358 | 16.9633 | 16.4842 |
| concave | S70E70 | 1200 | 0 | 0 | 0 | 0 | 0.071667 | 3.41 | 16.9928 | 16.4708 |
| concave | S70E80 | 1200 | 0 | 0 | 0 | 0 | 0.073333 | 3.44 | 16.955 | 16.475 |
| concave | S70T2 | 1200 | 0 | 0 | 0 | 0 | 0.075 | 3.4683 | 15.9847 | 15.3808 |
| max_polygon | G25 | 600 | 0 | 0 | 39 | 0 | 0.063333 | 0.0 | 17.7435 | 15.91 |
| max_polygon | S70 | 600 | 0 | 0 | 41 | 0 | 0.06 | 0.0 | 17.9627 | 16.0467 |
| max_polygon | S70E60 | 600 | 0 | 0 | 42 | 0 | 0.068333 | 0.0 | 17.9661 | 15.9 |
| max_polygon | S70E70 | 600 | 0 | 0 | 42 | 0 | 0.051667 | 0.0 | 17.9315 | 16.1383 |
| max_polygon | S70E80 | 600 | 0 | 0 | 47 | 0 | 0.058333 | 0.0 | 17.8243 | 15.8933 |
| max_polygon | S70T2 | 600 | 0 | 0 | 43 | 0 | 0.073333 | 0.0 | 17.2235 | 15.1567 |
| oversize | G25 | 100 | 0 | 0 | 0 | 0 | 0.0 | null | null | 0.0 |

### Profiling field coverage (overall)

| metric | observed_count | missing_count | observed_rate | mean | median_p50 | p95 | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| solver_runtime_s | 10900 | 0 | 1.0 | 90.41835 | 92.847797 | 95.083922 | observed |
| independent_checker_time_s | 10900 | 0 | 1.0 | 0.132398 | 0.119574 | 0.228676 | observed |
| input_validation_time_s | 0 | 10900 | 0.0 | null | null | null | unavailable_null |
| preprocessing_time_s | 0 | 10900 | 0.0 | null | null | null | unavailable_null |
| greedy_time_s | 0 | 10900 | 0.0 | null | null | null | unavailable_null |
| sparrow_preparation_time_s | 0 | 10900 | 0.0 | null | null | null | unavailable_null |
| sparrow_optimization_time_s | 0 | 10900 | 0.0 | null | null | null | unavailable_null |
| internal_checker_time_s | 0 | 10900 | 0.0 | null | null | null | unavailable_null |
| output_serialization_time_s | 0 | 10900 | 0.0 | null | null | null | unavailable_null |
| unattributed_time_s | 0 | 10900 | 0.0 | null | null | null | unavailable_null |
| actual_sparrow_attempts | 10422 | 478 | 0.956147 | 2.792266 | 3.0 | 3.0 | observed |
| greedy_start_n | 10633 | 267 | 0.975505 | 2.330198 | 0.0 | 18.0 | observed |
| sparrow_result_n | 9881 | 1019 | 0.906514 | 17.124178 | 13.0 | 46.0 | observed |

## 11. Parameter sensitivity
Confounding assessment (`sp_expl_frac`): `{"concave": {"target_parameter": "sp_expl_frac", "varying_parameters": ["sp_expl_frac", "start_ratio", "tries"], "confounding_parameters": ["start_ratio", "tries"], "is_confounded": true, "sensitivity_interpretation": "confounded_multi_parameter"}, "max_polygon": {"target_parameter": "sp_expl_frac", "varying_parameters": ["sp_expl_frac", "start_ratio", "tries"], "confounding_parameters": ["start_ratio", "tries"], "is_confounded": true, "sensitivity_interpretation": "confounded_multi_parameter"}}`

Quality metrics use `common_valid`; reliability and runtime metrics use `all_completed_in_slice`.

| family | parameter_name | parameter_value | config_id | is_confounded | common_valid_count | total_n | mean_packing_ratio | completed_tasks | runtime_sample_count | mean_runtime_s | fallback_rate | outer_timeout_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | sp_expl_frac | 0.6 | S70E60 | True | 1200 | 19781 | 0.642899 | 1200 | 1200 | 91.6809 | 0.07 | 0.0 |
| concave | sp_expl_frac | 0.7 | S70E70 | True | 1200 | 19765 | 0.642599 | 1200 | 1200 | 91.7393 | 0.071667 | 0.0 |
| concave | sp_expl_frac | 0.8 | S70E80 | True | 1200 | 19770 | 0.641981 | 1200 | 1200 | 91.7575 | 0.073333 | 0.0 |
| concave | sp_expl_frac | 0.9 | G25 | True | 1200 | 19734 | 0.640986 | 1200 | 1200 | 91.8319 | 0.070833 | 0.0 |
| concave | sp_expl_frac | 0.9 | S70 | True | 1200 | 19756 | 0.641612 | 1200 | 1200 | 91.8886 | 0.078333 | 0.0 |
| concave | sp_expl_frac | 0.9 | S70T2 | True | 1200 | 18457 | 0.610129 | 1200 | 1200 | 92.1028 | 0.075 | 0.0 |
| max_polygon | sp_expl_frac | 0.6 | S70E60 | True | 600 | 9540 | 0.627582 | 600 | 600 | 89.8667 | 0.068333 | 0.0 |
| max_polygon | sp_expl_frac | 0.7 | S70E70 | True | 600 | 9683 | 0.636009 | 600 | 600 | 89.9195 | 0.051667 | 0.0 |
| max_polygon | sp_expl_frac | 0.8 | S70E80 | True | 600 | 9536 | 0.630017 | 600 | 600 | 90.0672 | 0.058333 | 0.0 |
| max_polygon | sp_expl_frac | 0.9 | G25 | True | 600 | 9546 | 0.631273 | 600 | 600 | 89.9442 | 0.063333 | 0.0 |
| max_polygon | sp_expl_frac | 0.9 | S70 | True | 600 | 9628 | 0.630295 | 600 | 600 | 89.9392 | 0.06 | 0.0 |
| max_polygon | sp_expl_frac | 0.9 | S70T2 | True | 600 | 9094 | 0.591474 | 600 | 600 | 90.8434 | 0.073333 | 0.0 |

## 12. Oracle analysis
Oracle total `n` is the empirical upper bound of choosing the best tested configuration per input on the common cohort, not a deployable selector.

| family | common_valid_inputs | best_fixed_config_id | best_fixed_total_n | baseline_total_n | oracle_total_n | oracle_gain_over_best_fixed_abs | oracle_gain_over_best_fixed_pct | multi_config_tie_best_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | 1200 | S70E60 | 19781 | 19734 | 19994 | 213 | 1.0768 | 1088 |
| max_polygon | 600 | S70E70 | 9683 | 9546 | 9967 | 284 | 2.933 | 541 |

## 13. Limitations
- Internal solver phase timings remain `null` until explicit solver instrumentation is added.
- `solver_runtime_s` includes CLI startup and serialization overhead.
- GitHub-hosted runners span heterogeneous CPU models; uncalibrated runtime differences across CPUs must be interpreted cautiously.
- Complexity proxy features and Spearman correlations are descriptive, non-causal associations.

## 14. Recommendations for the next round
_Pending formal interpretation after complete coverage verification and review of tables/figures._
