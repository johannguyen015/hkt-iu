# Benchmark Evaluation — R02_tries (full)

## 1. Executive summary
- Round ID: `R02_tries` (`full`)
- Baseline configuration: `G25`; sensitivity parameter: `tries`
- Coverage: `12700/12700` completed, `0` missing, `0` conflicts, `0` incompatible, `coverage_complete=True`
- Integrity passed: `True`; metric consistency errors: `0`
- Figures generated: `10`, skipped: `0`

## 2. Experiment configuration and provenance
- Strategy: `strip` (version `009`), Engine: `003`, Spyrrow: `0.10.0`
- Seed: `0`, Time budget: `100.0s`, CPU budget: `4`, Runner profile: `linux:4cpu`
- Dataset hash: `bccfaa8fe5c600d711e57f734aa181a216c38e11147b0699e27855ed78d06d44`
- Solver fingerprint: `4de2633de3dc6a489c30d23a8d530419d813d47c525e22eb4cfba299fdf0af30`
- Workflow run IDs: `["49613561629", "49765297420"]`, Attempts: `[1, 2]`
- Reused results: `7299` (`{"count": 7299, "source_round_ids": ["R01_angle_step"], "source_commit_shas": ["d93cbc2b39a2ceed36a6bcd815d5f9b098fd04aa"], "source_workflow_run_ids": ["49613561629"], "source_config_ids": ["A15", "A30", "A45", "G25"]}`)

| config_id | families | overrides | param_value | effective_config_hash |
| --- | --- | --- | --- | --- |
| G25 | concave,max_polygon,oversize | {} | 3 | 144b24b31826e51a84780bf08a7c19438ca824179fdebabbbe6d0f49c9463682 |
| A45 | concave,max_polygon | {"angle_step": 45} | 3 | f2a24588fc6bd276c35185ed2803827ab4fb5fe1363b5e6bde798cac67889f21 |
| A30 | concave,max_polygon | {"angle_step": 30} | 3 | 5c2f01d51d4b481adaf31b9ea49cedfe04a748533af317e634e11f153218887c |
| A15 | concave,max_polygon | {"angle_step": 15} | 3 | 706f61e804267d97cb2650091e92457bc9033fd53f95e43110cdc6643611e5b6 |
| T1 | concave,max_polygon | {"tries": 1} | 1 | 99030a7c4a4b406ecefe2b2d11a5c3484365fad6412a5d7d697ddcbf98bfaa63 |
| T2 | concave,max_polygon | {"tries": 2} | 2 | 16e54b1dd6e27333ae0ff6a5074c7781333819eb07a546b93bf2bf5802a90765 |
| T4 | concave,max_polygon | {"tries": 4} | 4 | 5120f0f75e1ae5d6c21cadd7b68db88affb089f041f1d00186ed3fd94b1c4473 |

## 3. Data integrity and coverage
- Cross-validation (`all_matched=True`): `{"coverage.json": true, "summary.csv": true, "diagnostic_results.csv": true, "paired_comparisons.json": true, "oversize_report.json": true, "profiling_summary.csv": true}`
- Excluded records summary (`superseded` vs `conflict` vs `incompatible`): `{"incompatible": 0, "conflict": 0, "superseded": 0, "total": 0}`
- Duplicates collapsed: `0` (raw=`0`, aggregator=`0`, source=`coverage.json (historical aggregator)`), Retries resolved: `0`
- `metadata_n_area_mismatch` count: `0`
- Status counts: `{"valid_solution": 12700}`

| family | config_id | expected_tasks | completed_tasks | valid_tasks | missing_tasks | invalid_tasks | solver_crash_tasks | coverage_rate | valid_rate_completed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | A15 | 1200 | 1200 | 1200 | 0 | 0 | 0 | 1.0 | 1.0 |
| concave | A30 | 1200 | 1200 | 1200 | 0 | 0 | 0 | 1.0 | 1.0 |
| concave | A45 | 1200 | 1200 | 1200 | 0 | 0 | 0 | 1.0 | 1.0 |
| concave | G25 | 1200 | 1200 | 1200 | 0 | 0 | 0 | 1.0 | 1.0 |
| concave | T1 | 1200 | 1200 | 1200 | 0 | 0 | 0 | 1.0 | 1.0 |
| concave | T2 | 1200 | 1200 | 1200 | 0 | 0 | 0 | 1.0 | 1.0 |
| concave | T4 | 1200 | 1200 | 1200 | 0 | 0 | 0 | 1.0 | 1.0 |
| max_polygon | A15 | 600 | 600 | 600 | 0 | 0 | 0 | 1.0 | 1.0 |
| max_polygon | A30 | 600 | 600 | 600 | 0 | 0 | 0 | 1.0 | 1.0 |
| max_polygon | A45 | 600 | 600 | 600 | 0 | 0 | 0 | 1.0 | 1.0 |
| max_polygon | G25 | 600 | 600 | 600 | 0 | 0 | 0 | 1.0 | 1.0 |
| max_polygon | T1 | 600 | 600 | 600 | 0 | 0 | 0 | 1.0 | 1.0 |
| max_polygon | T2 | 600 | 600 | 600 | 0 | 0 | 0 | 1.0 | 1.0 |
| max_polygon | T4 | 600 | 600 | 600 | 0 | 0 | 0 | 1.0 | 1.0 |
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
| concave | T1 | 1200 | 6788 | 5.656667 | 2.0 | 0.263308 | 0.263308 | 0.281317 | 0.221504 | 0.008333 |
| concave | T2 | 1200 | 16892 | 14.076667 | 8.0 | 0.526127 | 0.526127 | 0.55474 | 0.551216 | 0.008333 |
| concave | T4 | 1200 | 19647 | 16.3725 | 12.0 | 0.608411 | 0.608411 | 0.639121 | 0.641116 | 0.008333 |
| max_polygon | G25 | 600 | 9546 | 15.91 | 10.0 | 0.591821 | 0.591821 | 0.631273 | 0.618184 | 0.038333 |
| max_polygon | A45 | 600 | 9310 | 15.516667 | 10.0 | 0.584717 | 0.584717 | 0.624554 | 0.602901 | 0.04 |
| max_polygon | A30 | 600 | 9079 | 15.131667 | 10.0 | 0.574432 | 0.574432 | 0.613707 | 0.587942 | 0.04 |
| max_polygon | A15 | 600 | 8991 | 14.985 | 10.0 | 0.571684 | 0.571684 | 0.611096 | 0.582243 | 0.041667 |
| max_polygon | T1 | 600 | 769 | 1.281667 | 0.0 | 0.06299 | 0.06299 | 0.067312 | 0.049799 | 0.001667 |
| max_polygon | T2 | 600 | 6664 | 11.106667 | 5.0 | 0.462902 | 0.462902 | 0.499242 | 0.43155 | 0.03 |
| max_polygon | T4 | 600 | 9356 | 15.593333 | 10.0 | 0.578668 | 0.578668 | 0.617667 | 0.60588 | 0.04 |

### Common intersection cohort across all configs in family

| family | config_id | common_valid_inputs | common_expected_inputs | total_n | mean_n | mean_packing_ratio | normalized_score | total_WA |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | G25 | 1200 | 1200 | 19734 | 16.445 | 0.640986 | 0.643955 | 4209859982.5877 |
| concave | A45 | 1200 | 1200 | 19399 | 16.165833 | 0.638139 | 0.633023 | 4243682275.2541 |
| concave | A30 | 1200 | 1200 | 19268 | 16.056667 | 0.637767 | 0.628749 | 4249578496.1629 |
| concave | A15 | 1200 | 1200 | 19144 | 15.953333 | 0.638149 | 0.624702 | 4248053625.5093 |
| concave | T1 | 1200 | 1200 | 6788 | 5.656667 | 0.281317 | 0.221504 | 7956273153.5234 |
| concave | T2 | 1200 | 1200 | 16892 | 14.076667 | 0.55474 | 0.551216 | 5117826873.46 |
| concave | T4 | 1200 | 1200 | 19647 | 16.3725 | 0.639121 | 0.641116 | 4229165293.8693 |
| max_polygon | G25 | 600 | 600 | 9546 | 15.91 | 0.631273 | 0.618184 | 2204165584.8907 |
| max_polygon | A45 | 600 | 600 | 9310 | 15.516667 | 0.624554 | 0.602901 | 2242529514.4831 |
| max_polygon | A30 | 600 | 600 | 9079 | 15.131667 | 0.613707 | 0.587942 | 2298066775.074 |
| max_polygon | A15 | 600 | 600 | 8991 | 14.985 | 0.611096 | 0.582243 | 2312907493.0162 |
| max_polygon | T1 | 600 | 600 | 769 | 1.281667 | 0.067312 | 0.049799 | 5059852042.9935 |
| max_polygon | T2 | 600 | 600 | 6664 | 11.106667 | 0.499242 | 0.43155 | 2900326610.169 |
| max_polygon | T4 | 600 | 600 | 9356 | 15.593333 | 0.617667 | 0.60588 | 2275195237.7671 |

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
| concave | pairwise_intersection | T1 | G25 | 1200 | 38 | 256 | 906 | -12946 | -65.6025 | 0.5037 |
| concave | common_intersection | T1 | G25 | 1200 | 38 | 256 | 906 | -12946 | -65.6025 | 0.5037 |
| concave | pairwise_intersection | T2 | G25 | 1200 | 80 | 782 | 338 | -2842 | -14.4015 | 0.4955 |
| concave | common_intersection | T2 | G25 | 1200 | 80 | 782 | 338 | -2842 | -14.4015 | 0.4955 |
| concave | pairwise_intersection | T4 | G25 | 1200 | 51 | 1011 | 138 | -87 | -0.4409 | -0.0844 |
| concave | common_intersection | T4 | G25 | 1200 | 51 | 1011 | 138 | -87 | -0.4409 | -0.0844 |
| max_polygon | pairwise_intersection | A45 | G25 | 600 | 21 | 419 | 160 | -236 | -2.4722 | -0.0176 |
| max_polygon | common_intersection | A45 | G25 | 600 | 21 | 419 | 160 | -236 | -2.4722 | -0.0176 |
| max_polygon | pairwise_intersection | A30 | G25 | 600 | 18 | 385 | 197 | -467 | -4.8921 | 0.1889 |
| max_polygon | common_intersection | A30 | G25 | 600 | 18 | 385 | 197 | -467 | -4.8921 | 0.1889 |
| max_polygon | pairwise_intersection | A15 | G25 | 600 | 17 | 351 | 232 | -555 | -5.814 | 0.1901 |
| max_polygon | common_intersection | A15 | G25 | 600 | 17 | 351 | 232 | -555 | -5.814 | 0.1901 |
| max_polygon | pairwise_intersection | T1 | G25 | 600 | 11 | 80 | 509 | -8777 | -91.9443 | 1.5605 |
| max_polygon | common_intersection | T1 | G25 | 600 | 11 | 80 | 509 | -8777 | -91.9443 | 1.5605 |
| max_polygon | pairwise_intersection | T2 | G25 | 600 | 50 | 365 | 185 | -2882 | -30.1907 | 0.8489 |
| max_polygon | common_intersection | T2 | G25 | 600 | 50 | 365 | 185 | -2882 | -30.1907 | 0.8489 |
| max_polygon | pairwise_intersection | T4 | G25 | 600 | 24 | 509 | 67 | -190 | -1.9904 | -0.3248 |
| max_polygon | common_intersection | T4 | G25 | 600 | 24 | 509 | 67 | -190 | -1.9904 | -0.3248 |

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
| concave | [6, 160) | T1 | 293 | 293 | 293 | 293 | 293 | 0.411264 | False | -341 | -33.4971 |
| concave | [6, 160) | T2 | 293 | 293 | 293 | 293 | 293 | 0.593582 | False | -54 | -5.3045 |
| concave | [6, 160) | T4 | 293 | 293 | 293 | 293 | 293 | 0.614767 | False | -2 | -0.1965 |
| concave | [160, 427) | G25 | 307 | 307 | 307 | 307 | null | 0.658786 | False | null | null |
| concave | [160, 427) | A45 | 307 | 307 | 307 | 307 | 307 | 0.662076 | False | 10 | 0.3322 |
| concave | [160, 427) | A30 | 307 | 307 | 307 | 307 | 307 | 0.663748 | False | 6 | 0.1993 |
| concave | [160, 427) | A15 | 307 | 307 | 307 | 307 | 307 | 0.664373 | False | 0 | 0.0 |
| concave | [160, 427) | T1 | 307 | 307 | 307 | 307 | 307 | 0.332589 | False | -1337 | -44.4186 |
| concave | [160, 427) | T2 | 307 | 307 | 307 | 307 | 307 | 0.562716 | False | -458 | -15.2159 |
| concave | [160, 427) | T4 | 307 | 307 | 307 | 307 | 307 | 0.659426 | False | 2 | 0.0664 |
| concave | [427, 961) | G25 | 299 | 299 | 299 | 299 | null | 0.65123 | False | null | null |
| concave | [427, 961) | A45 | 299 | 299 | 299 | 299 | 299 | 0.644559 | False | -63 | -1.1699 |
| concave | [427, 961) | A30 | 299 | 299 | 299 | 299 | 299 | 0.640913 | False | -96 | -1.7827 |
| concave | [427, 961) | A15 | 299 | 299 | 299 | 299 | 299 | 0.636712 | False | -132 | -2.4513 |
| concave | [427, 961) | T1 | 299 | 299 | 299 | 299 | 299 | 0.218925 | False | -3566 | -66.221 |
| concave | [427, 961) | T2 | 299 | 299 | 299 | 299 | 299 | 0.508835 | False | -1132 | -21.0214 |
| concave | [427, 961) | T4 | 299 | 299 | 299 | 299 | 299 | 0.647965 | False | -28 | -0.52 |
| concave | [961, 3160] | G25 | 301 | 301 | 301 | 301 | null | 0.637003 | False | null | null |
| concave | [961, 3160] | A45 | 301 | 301 | 301 | 301 | 301 | 0.61974 | False | -291 | -2.8195 |
| concave | [961, 3160] | A30 | 301 | 301 | 301 | 301 | 301 | 0.613457 | False | -400 | -3.8756 |
| concave | [961, 3160] | A15 | 301 | 301 | 301 | 301 | 301 | 0.608025 | False | -495 | -4.796 |
| concave | [961, 3160] | T1 | 301 | 301 | 301 | 301 | 301 | 0.164508 | False | -7702 | -74.6246 |
| concave | [961, 3160] | T2 | 301 | 301 | 301 | 301 | 301 | 0.554394 | False | -1198 | -11.6074 |
| concave | [961, 3160] | T4 | 301 | 301 | 301 | 301 | 301 | 0.633331 | False | -59 | -0.5717 |
| max_polygon | [40, 320) | G25 | 146 | 146 | 146 | 146 | null | 0.661171 | False | null | null |
| max_polygon | [40, 320) | A45 | 146 | 146 | 146 | 146 | 146 | 0.662655 | False | -2 | -0.5634 |
| max_polygon | [40, 320) | A30 | 146 | 146 | 146 | 146 | 146 | 0.657518 | False | -2 | -0.5634 |
| max_polygon | [40, 320) | A15 | 146 | 146 | 146 | 146 | 146 | 0.669048 | False | 5 | 1.4085 |
| max_polygon | [40, 320) | T1 | 146 | 146 | 146 | 146 | 146 | 0.065737 | False | -321 | -90.4225 |
| max_polygon | [40, 320) | T2 | 146 | 146 | 146 | 146 | 146 | 0.634393 | False | -15 | -4.2254 |
| max_polygon | [40, 320) | T4 | 146 | 146 | 146 | 146 | 146 | 0.646217 | False | -10 | -2.8169 |
| max_polygon | [320, 760) | G25 | 147 | 147 | 147 | 147 | null | 0.635309 | False | null | null |
| max_polygon | [320, 760) | A45 | 147 | 147 | 147 | 147 | 147 | 0.631752 | False | -7 | -0.6312 |
| max_polygon | [320, 760) | A30 | 147 | 147 | 147 | 147 | 147 | 0.62466 | False | -18 | -1.6231 |
| max_polygon | [320, 760) | A15 | 147 | 147 | 147 | 147 | 147 | 0.623547 | False | -19 | -1.7133 |
| max_polygon | [320, 760) | T1 | 147 | 147 | 147 | 147 | 147 | 0.080416 | False | -967 | -87.1957 |
| max_polygon | [320, 760) | T2 | 147 | 147 | 147 | 147 | 147 | 0.534894 | False | -184 | -16.5915 |
| max_polygon | [320, 760) | T4 | 147 | 147 | 147 | 147 | 147 | 0.615023 | False | -31 | -2.7953 |
| max_polygon | [760, 1560) | G25 | 155 | 155 | 155 | 155 | null | 0.61691 | False | null | null |
| max_polygon | [760, 1560) | A45 | 155 | 155 | 155 | 155 | 155 | 0.623491 | False | 26 | 1.0023 |
| max_polygon | [760, 1560) | A30 | 155 | 155 | 155 | 155 | 155 | 0.608986 | False | -39 | -1.5035 |
| max_polygon | [760, 1560) | A15 | 155 | 155 | 155 | 155 | 155 | 0.592457 | False | -98 | -3.7779 |
| max_polygon | [760, 1560) | T1 | 155 | 155 | 155 | 155 | 155 | 0.094296 | False | -2230 | -85.9676 |
| max_polygon | [760, 1560) | T2 | 155 | 155 | 155 | 155 | 155 | 0.429044 | False | -814 | -31.3801 |
| max_polygon | [760, 1560) | T4 | 155 | 155 | 155 | 155 | 155 | 0.619573 | False | 19 | 0.7325 |
| max_polygon | [1560, 3200] | G25 | 152 | 152 | 152 | 152 | null | 0.613299 | False | null | null |
| max_polygon | [1560, 3200] | A45 | 152 | 152 | 152 | 152 | 152 | 0.582082 | False | -253 | -4.6101 |
| max_polygon | [1560, 3200] | A30 | 152 | 152 | 152 | 152 | 152 | 0.565846 | False | -408 | -7.4344 |
| max_polygon | [1560, 3200] | A15 | 152 | 152 | 152 | 152 | 152 | 0.562396 | False | -443 | -8.0722 |
| max_polygon | [1560, 3200] | T1 | 152 | 152 | 152 | 152 | 152 | 0.028634 | False | -5259 | -95.8273 |
| max_polygon | [1560, 3200] | T2 | 152 | 152 | 152 | 152 | 152 | 0.406531 | False | -1869 | -34.0561 |
| max_polygon | [1560, 3200] | T4 | 152 | 152 | 152 | 152 | 152 | 0.590857 | False | -168 | -3.0612 |

### Spearman rank correlations (non-causal association only)

| family | candidate_id | baseline_id | sample_count | spearman_rho_delta_n |
| --- | --- | --- | --- | --- |
| concave | A45 | G25 | 1200 | -0.544388 |
| concave | A30 | G25 | 1200 | -0.631538 |
| concave | A15 | G25 | 1200 | -0.684371 |
| concave | T1 | G25 | 1200 | -0.703466 |
| concave | T2 | G25 | 1200 | -0.104157 |
| concave | T4 | G25 | 1200 | -0.200048 |
| max_polygon | A45 | G25 | 600 | -0.586719 |
| max_polygon | A30 | G25 | 600 | -0.661292 |
| max_polygon | A15 | G25 | 600 | -0.722548 |
| max_polygon | T1 | G25 | 600 | -0.744276 |
| max_polygon | T2 | G25 | 600 | -0.20833 |
| max_polygon | T4 | G25 | 600 | -0.033465 |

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
| concave | T1 | solver_runtime_s | 1200 | 92.3356 | 93.5475 | 95.0941 | 95.1805 | 0 |
| concave | T1 | independent_checker_time_s | 1200 | 0.1069 | 0.1001 | 0.1409 | 0.2784 | null |
| concave | T2 | solver_runtime_s | 1200 | 92.3274 | 93.5238 | 95.0273 | 95.169 | 0 |
| concave | T2 | independent_checker_time_s | 1200 | 0.1199 | 0.1111 | 0.1807 | 0.2951 | null |
| concave | T4 | solver_runtime_s | 1200 | 91.7475 | 93.1082 | 94.8373 | 95.1687 | 0 |
| concave | T4 | independent_checker_time_s | 1200 | 0.1239 | 0.1177 | 0.184 | 0.254 | null |
| max_polygon | A15 | solver_runtime_s | 600 | 90.1342 | 91.6002 | 99.5848 | 99.6184 | 0 |
| max_polygon | A15 | independent_checker_time_s | 600 | 0.1503 | 0.1312 | 0.2693 | 0.389 | null |
| max_polygon | A30 | solver_runtime_s | 600 | 90.1331 | 91.5585 | 99.5844 | 99.6197 | 0 |
| max_polygon | A30 | independent_checker_time_s | 600 | 0.1487 | 0.1322 | 0.2584 | 0.3924 | null |
| max_polygon | A45 | solver_runtime_s | 600 | 89.9266 | 91.6905 | 99.5847 | 99.6193 | 0 |
| max_polygon | A45 | independent_checker_time_s | 600 | 0.1533 | 0.1352 | 0.2851 | 0.3916 | null |
| max_polygon | G25 | solver_runtime_s | 600 | 89.9442 | 91.526 | 99.583 | 99.6177 | 0 |
| max_polygon | G25 | independent_checker_time_s | 600 | 0.1544 | 0.1332 | 0.2711 | 0.4204 | null |
| max_polygon | T1 | solver_runtime_s | 600 | 91.5047 | 92.7218 | 99.5854 | 99.6208 | 0 |
| max_polygon | T1 | independent_checker_time_s | 600 | 0.1034 | 0.0968 | 0.1335 | 0.1996 | null |
| max_polygon | T2 | solver_runtime_s | 600 | 90.793 | 92.1282 | 99.5838 | 99.645 | 0 |
| max_polygon | T2 | independent_checker_time_s | 600 | 0.1382 | 0.1204 | 0.2561 | 0.4271 | null |
| max_polygon | T4 | solver_runtime_s | 600 | 89.6194 | 91.4574 | 99.5845 | 99.7016 | 0 |
| max_polygon | T4 | independent_checker_time_s | 600 | 0.1548 | 0.1356 | 0.2796 | 0.4075 | null |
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
| concave | T1 | AMD EPYC 7763 64-Core Processor | 200 | 0.166667 | 93.5241 | 95.121 |
| concave | T1 | AMD EPYC 9V45 96-Core Processor | 63 | 0.0525 | 92.8295 | 94.6895 |
| concave | T1 | AMD EPYC 9V74 80-Core Processor | 211 | 0.175833 | 93.7134 | 95.1109 |
| concave | T1 | INTEL(R) XEON(R) PLATINUM 8573C | 135 | 0.1125 | 93.7627 | 95.0574 |
| concave | T1 | Intel(R) Xeon(R) 6973P-C | 11 | 0.009167 | 93.0376 | 94.9126 |
| concave | T1 | Intel(R) Xeon(R) 6975P-C | 543 | 0.4525 | 93.5232 | 95.0746 |
| concave | T1 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 37 | 0.030833 | 93.7869 | 95.1337 |
| concave | T2 | AMD EPYC 7763 64-Core Processor | 153 | 0.1275 | 93.5457 | 95.1051 |
| concave | T2 | AMD EPYC 9V45 96-Core Processor | 64 | 0.053333 | 93.8078 | 94.9566 |
| concave | T2 | AMD EPYC 9V74 80-Core Processor | 227 | 0.189167 | 93.4788 | 94.9505 |
| concave | T2 | INTEL(R) XEON(R) PLATINUM 8573C | 122 | 0.101667 | 93.5528 | 95.0535 |
| concave | T2 | Intel(R) Xeon(R) 6973P-C | 9 | 0.0075 | 93.6353 | 94.8667 |
| concave | T2 | Intel(R) Xeon(R) 6975P-C | 579 | 0.4825 | 93.4425 | 94.9707 |
| concave | T2 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 46 | 0.038333 | 93.832 | 95.0435 |
| concave | T4 | AMD EPYC 7763 64-Core Processor | 200 | 0.166667 | 92.9728 | 94.8621 |
| concave | T4 | AMD EPYC 9V45 96-Core Processor | 67 | 0.055833 | 93.2363 | 94.8322 |
| concave | T4 | AMD EPYC 9V74 80-Core Processor | 208 | 0.173333 | 92.7646 | 94.8645 |
| concave | T4 | INTEL(R) XEON(R) PLATINUM 8573C | 117 | 0.0975 | 93.0833 | 94.8125 |
| concave | T4 | Intel(R) Xeon(R) 6973P-C | 12 | 0.01 | 93.2847 | 94.639 |
| concave | T4 | Intel(R) Xeon(R) 6975P-C | 552 | 0.46 | 93.2184 | 94.8204 |
| concave | T4 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 44 | 0.036667 | 93.4171 | 94.8947 |
| max_polygon | A15 | AMD EPYC 7763 64-Core Processor | 92 | 0.153333 | 91.1246 | 99.614 |
| max_polygon | A15 | AMD EPYC 9V45 96-Core Processor | 54 | 0.09 | 91.8413 | 96.2085 |
| max_polygon | A15 | AMD EPYC 9V74 80-Core Processor | 88 | 0.146667 | 91.2045 | 95.4795 |
| max_polygon | A15 | INTEL(R) XEON(R) PLATINUM 8573C | 46 | 0.076667 | 92.0157 | 99.6005 |
| max_polygon | A15 | Intel(R) Xeon(R) 6973P-C | 25 | 0.041667 | 93.5239 | 99.5901 |
| max_polygon | A15 | Intel(R) Xeon(R) 6975P-C | 290 | 0.483333 | 91.5825 | 99.5837 |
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
| max_polygon | T1 | AMD EPYC 7763 64-Core Processor | 87 | 0.145 | 93.1672 | 99.6133 |
| max_polygon | T1 | AMD EPYC 9V45 96-Core Processor | 43 | 0.071667 | 92.7174 | 94.9407 |
| max_polygon | T1 | AMD EPYC 9V74 80-Core Processor | 101 | 0.168333 | 92.7281 | 99.5947 |
| max_polygon | T1 | INTEL(R) XEON(R) PLATINUM 8573C | 54 | 0.09 | 92.7257 | 96.5917 |
| max_polygon | T1 | Intel(R) Xeon(R) 6973P-C | 6 | 0.01 | 89.4723 | 94.699 |
| max_polygon | T1 | Intel(R) Xeon(R) 6975P-C | 283 | 0.471667 | 92.5403 | 99.5835 |
| max_polygon | T1 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 26 | 0.043333 | 92.1042 | 99.5292 |
| max_polygon | T2 | AMD EPYC 7763 64-Core Processor | 82 | 0.136667 | 91.3373 | 94.572 |
| max_polygon | T2 | AMD EPYC 9V45 96-Core Processor | 30 | 0.05 | 91.0989 | 94.6245 |
| max_polygon | T2 | AMD EPYC 9V74 80-Core Processor | 99 | 0.165 | 91.3582 | 99.5931 |
| max_polygon | T2 | INTEL(R) XEON(R) PLATINUM 8573C | 70 | 0.116667 | 92.3602 | 94.7411 |
| max_polygon | T2 | Intel(R) Xeon(R) 6973P-C | 5 | 0.008333 | 93.964 | 94.4399 |
| max_polygon | T2 | Intel(R) Xeon(R) 6975P-C | 293 | 0.488333 | 92.3328 | 99.5835 |
| max_polygon | T2 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 21 | 0.035 | 92.3863 | 99.6074 |
| max_polygon | T4 | AMD EPYC 7763 64-Core Processor | 78 | 0.13 | 91.2021 | 99.6117 |
| max_polygon | T4 | AMD EPYC 9V45 96-Core Processor | 34 | 0.056667 | 89.4981 | 96.2901 |
| max_polygon | T4 | AMD EPYC 9V74 80-Core Processor | 104 | 0.173333 | 91.2021 | 99.594 |
| max_polygon | T4 | INTEL(R) XEON(R) PLATINUM 8573C | 51 | 0.085 | 91.4111 | 94.7188 |
| max_polygon | T4 | Intel(R) Xeon(R) 6973P-C | 7 | 0.011667 | 93.3287 | 94.0618 |
| max_polygon | T4 | Intel(R) Xeon(R) 6975P-C | 300 | 0.5 | 91.6531 | 99.5833 |
| max_polygon | T4 | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 26 | 0.043333 | 91.4957 | 99.6078 |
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
| concave | T1 | 1200 | 0 | 0 | 0 | 0 | 0.5475 | 3.3892 | 8.361 | 5.6567 |
| concave | T2 | 1200 | 0 | 0 | 0 | 0 | 0.0875 | 3.4283 | 14.6913 | 14.0767 |
| concave | T4 | 1200 | 0 | 0 | 0 | 0 | 0.078333 | 3.41 | 16.8644 | 16.3725 |
| max_polygon | A15 | 600 | 0 | 0 | 45 | 0 | 0.066667 | 0.0 | 16.9962 | 14.985 |
| max_polygon | A30 | 600 | 0 | 0 | 43 | 0 | 0.07 | 0.0 | 17.1951 | 15.1317 |
| max_polygon | A45 | 600 | 0 | 0 | 45 | 0 | 0.056667 | 0.0 | 17.3371 | 15.5167 |
| max_polygon | G25 | 600 | 0 | 0 | 39 | 0 | 0.063333 | 0.0 | 17.7435 | 15.91 |
| max_polygon | T1 | 600 | 0 | 0 | 41 | 0 | 0.723333 | 0.0 | 5.4929 | 1.2817 |
| max_polygon | T2 | 600 | 0 | 0 | 38 | 0 | 0.103333 | 0.0 | 12.9903 | 11.1067 |
| max_polygon | T4 | 600 | 0 | 0 | 43 | 0 | 0.068333 | 0.0 | 17.5865 | 15.5933 |
| oversize | G25 | 100 | 0 | 0 | 0 | 0 | 0.0 | null | null | 0.0 |

### Profiling field coverage (overall)

| metric | observed_count | missing_count | observed_rate | mean | median_p50 | p95 | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| solver_runtime_s | 12700 | 0 | 1.0 | 90.667497 | 92.973611 | 95.089436 | observed |
| independent_checker_time_s | 12700 | 0 | 1.0 | 0.126681 | 0.115524 | 0.214692 | observed |
| input_validation_time_s | 0 | 12700 | 0.0 | null | null | null | unavailable_null |
| preprocessing_time_s | 0 | 12700 | 0.0 | null | null | null | unavailable_null |
| greedy_time_s | 0 | 12700 | 0.0 | null | null | null | unavailable_null |
| sparrow_preparation_time_s | 0 | 12700 | 0.0 | null | null | null | unavailable_null |
| sparrow_optimization_time_s | 0 | 12700 | 0.0 | null | null | null | unavailable_null |
| internal_checker_time_s | 0 | 12700 | 0.0 | null | null | null | unavailable_null |
| output_serialization_time_s | 0 | 12700 | 0.0 | null | null | null | unavailable_null |
| unattributed_time_s | 0 | 12700 | 0.0 | null | null | null | unavailable_null |
| actual_sparrow_attempts | 12168 | 532 | 0.95811 | 2.672255 | 3.0 | 4.0 | observed |
| greedy_start_n | 12408 | 292 | 0.977008 | 2.318182 | 0.0 | 18.0 | observed |
| sparrow_result_n | 10477 | 2223 | 0.824961 | 15.80462 | 11.0 | 45.0 | observed |

## 11. Parameter sensitivity
Confounding assessment (`tries`): `{"concave": {"target_parameter": "tries", "varying_parameters": ["angle_step", "tries"], "confounding_parameters": ["angle_step"], "is_confounded": true, "sensitivity_interpretation": "confounded_multi_parameter"}, "max_polygon": {"target_parameter": "tries", "varying_parameters": ["angle_step", "tries"], "confounding_parameters": ["angle_step"], "is_confounded": true, "sensitivity_interpretation": "confounded_multi_parameter"}}`

Quality metrics use `common_valid`; reliability and runtime metrics use `all_completed_in_slice`.

| family | parameter_name | parameter_value | config_id | is_confounded | common_valid_count | total_n | mean_packing_ratio | completed_tasks | runtime_sample_count | mean_runtime_s | fallback_rate | outer_timeout_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | tries | 1 | T1 | True | 1200 | 6788 | 0.281317 | 1200 | 1200 | 92.3356 | 0.5475 | 0.0 |
| concave | tries | 2 | T2 | True | 1200 | 16892 | 0.55474 | 1200 | 1200 | 92.3274 | 0.0875 | 0.0 |
| concave | tries | 3 | A15 | True | 1200 | 19144 | 0.638149 | 1200 | 1200 | 91.7447 | 0.088333 | 0.0 |
| concave | tries | 3 | A30 | True | 1200 | 19268 | 0.637767 | 1200 | 1200 | 91.7044 | 0.0825 | 0.0 |
| concave | tries | 3 | A45 | True | 1200 | 19399 | 0.638139 | 1200 | 1200 | 91.8363 | 0.078333 | 0.0 |
| concave | tries | 3 | G25 | True | 1200 | 19734 | 0.640986 | 1200 | 1200 | 91.8319 | 0.070833 | 0.0 |
| concave | tries | 4 | T4 | True | 1200 | 19647 | 0.639121 | 1200 | 1200 | 91.7475 | 0.078333 | 0.0 |
| max_polygon | tries | 1 | T1 | True | 600 | 769 | 0.067312 | 600 | 600 | 91.5047 | 0.723333 | 0.0 |
| max_polygon | tries | 2 | T2 | True | 600 | 6664 | 0.499242 | 600 | 600 | 90.793 | 0.103333 | 0.0 |
| max_polygon | tries | 3 | A15 | True | 600 | 8991 | 0.611096 | 600 | 600 | 90.1342 | 0.066667 | 0.0 |
| max_polygon | tries | 3 | A30 | True | 600 | 9079 | 0.613707 | 600 | 600 | 90.1331 | 0.07 | 0.0 |
| max_polygon | tries | 3 | A45 | True | 600 | 9310 | 0.624554 | 600 | 600 | 89.9266 | 0.056667 | 0.0 |
| max_polygon | tries | 3 | G25 | True | 600 | 9546 | 0.631273 | 600 | 600 | 89.9442 | 0.063333 | 0.0 |
| max_polygon | tries | 4 | T4 | True | 600 | 9356 | 0.617667 | 600 | 600 | 89.6194 | 0.068333 | 0.0 |

## 12. Oracle analysis
Oracle total `n` is the empirical upper bound of choosing the best tested configuration per input on the common cohort, not a deployable selector.

| family | common_valid_inputs | best_fixed_config_id | best_fixed_total_n | baseline_total_n | oracle_total_n | oracle_gain_over_best_fixed_abs | oracle_gain_over_best_fixed_pct | multi_config_tie_best_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| concave | 1200 | G25 | 19734 | 19734 | 19966 | 232 | 1.1756 | 1040 |
| max_polygon | 600 | G25 | 9546 | 9546 | 9809 | 263 | 2.7551 | 527 |

## 13. Limitations
- Internal solver phase timings remain `null` until explicit solver instrumentation is added.
- `solver_runtime_s` includes CLI startup and serialization overhead.
- GitHub-hosted runners span heterogeneous CPU models; uncalibrated runtime differences across CPUs must be interpreted cautiously.
- Complexity proxy features and Spearman correlations are descriptive, non-causal associations.

## 14. Recommendations for the next round
_Pending formal interpretation after complete coverage verification and review of tables/figures._
