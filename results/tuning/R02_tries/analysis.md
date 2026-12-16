# Benchmark Analysis — R02_tries (full)

## Provenance & Coverage
- Mode: `full`
- Seed: `0`, Time budget: `100.0s`, CPU budget: `4`
- Strategy: `strip` (version `009`), Engine: `003`, Spyrrow: `0.10.0`
- Expected tasks: `12700`, Completed: `12700`, Missing: `0`, Conflicts: `0`, Incompatible: `0`
- Hardware CPU models: `{"Intel(R) Xeon(R) 6975P-C": 5999, "AMD EPYC 9V45 96-Core Processor": 1001, "Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz": 250, "AMD EPYC 9V74 80-Core Processor": 2050, "Intel(R) Xeon(R) 6973P-C": 350, "INTEL(R) XEON(R) PLATINUM 8573C": 1150, "AMD EPYC 7763 64-Core Processor": 1900}`
- Coverage complete: True, smoke passed: None

## Family: `concave`
| Config | Coverage | Valid | OverBudget | Total n | Mean Util | Mean PR | Total WA | Mean Runtime (s) | Runtime samples |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| A15 | 100.00% | 1200/1200 | 0 | 19144 | 0.606662 | 0.638149 | 4248053625.5093 | 91.7447 | 1200 |
| A30 | 100.00% | 1200/1200 | 0 | 19268 | 0.606521 | 0.637767 | 4249578496.1629 | 91.7044 | 1200 |
| A45 | 100.00% | 1200/1200 | 0 | 19399 | 0.607066 | 0.638139 | 4243682275.2541 | 91.8363 | 1200 |
| G25 | 100.00% | 1200/1200 | 0 | 19734 | 0.610198 | 0.640986 | 4209859982.5877 | 91.8319 | 1200 |
| T1 | 100.00% | 1200/1200 | 0 | 6788 | 0.263308 | 0.281317 | 7956273153.5234 | 92.3356 | 1200 |
| T2 | 100.00% | 1200/1200 | 0 | 16892 | 0.526127 | 0.55474 | 5117826873.46 | 92.3274 | 1200 |
| T4 | 100.00% | 1200/1200 | 0 | 19647 | 0.608411 | 0.639121 | 4229165293.8693 | 91.7475 | 1200 |

## Family: `max_polygon`
| Config | Coverage | Valid | OverBudget | Total n | Mean Util | Mean PR | Total WA | Mean Runtime (s) | Runtime samples |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| A15 | 100.00% | 600/600 | 0 | 8991 | 0.571684 | 0.611096 | 2312907493.0162 | 90.1342 | 600 |
| A30 | 100.00% | 600/600 | 0 | 9079 | 0.574432 | 0.613707 | 2298066775.074 | 90.1331 | 600 |
| A45 | 100.00% | 600/600 | 0 | 9310 | 0.584717 | 0.624554 | 2242529514.4831 | 89.9266 | 600 |
| G25 | 100.00% | 600/600 | 0 | 9546 | 0.591821 | 0.631273 | 2204165584.8907 | 89.9442 | 600 |
| T1 | 100.00% | 600/600 | 0 | 769 | 0.06299 | 0.067312 | 5059852042.9935 | 91.5047 | 600 |
| T2 | 100.00% | 600/600 | 0 | 6664 | 0.462902 | 0.499242 | 2900326610.169 | 90.793 | 600 |
| T4 | 100.00% | 600/600 | 0 | 9356 | 0.578668 | 0.617667 | 2275195237.7671 | 89.6194 | 600 |

## Paired Comparisons
| Family | Candidate | Baseline | Win/Tie/Loss | Coverage | Delta Total n | Improvement % | Delta Mean Runtime (s) |
|---|---|---|---|---:|---:|---:|---:|
| concave | A15 | G25 | 82/713/405 | 100.00% | -590 | -2.9898 | -0.0872 |
| concave | A30 | G25 | 75/755/370 | 100.00% | -466 | -2.3614 | -0.1275 |
| concave | A45 | G25 | 67/822/311 | 100.00% | -335 | -1.6976 | 0.0044 |
| concave | T1 | G25 | 38/256/906 | 100.00% | -12946 | -65.6025 | 0.5037 |
| concave | T2 | G25 | 80/782/338 | 100.00% | -2842 | -14.4015 | 0.4955 |
| concave | T4 | G25 | 51/1011/138 | 100.00% | -87 | -0.4409 | -0.0844 |
| max_polygon | A15 | G25 | 17/351/232 | 100.00% | -555 | -5.814 | 0.1901 |
| max_polygon | A30 | G25 | 18/385/197 | 100.00% | -467 | -4.8921 | 0.1889 |
| max_polygon | A45 | G25 | 21/419/160 | 100.00% | -236 | -2.4722 | -0.0176 |
| max_polygon | T1 | G25 | 11/80/509 | 100.00% | -8777 | -91.9443 | 1.5605 |
| max_polygon | T2 | G25 | 50/365/185 | 100.00% | -2882 | -30.1907 | 0.8489 |
| max_polygon | T4 | G25 | 24/509/67 | 100.00% | -190 | -1.9904 | -0.3248 |

## Oversize Correctness Report
- Expected: `100`, Completed: `100`, Missing: `0`
- Valid empty (`n=0`): `100`, Input rejected (exit 3): `0`, Missing output: `0`, Invalid: `0`

## Profiling Coverage
| Metric | Observed / Total | Coverage | Mean | Median | P95 | Note |
|---|---:|---:|---:|---:|---:|---|
| solver_runtime_s | 12700/12700 | 100.00% | 90.667497 | 92.973611 | 95.089436 | observed |
| independent_checker_time_s | 12700/12700 | 100.00% | 0.126681 | 0.115524 | 0.214692 | observed |
| input_validation_time_s | 0/12700 | 0.00% | None | None | None | unavailable (null in raw results) |
| preprocessing_time_s | 0/12700 | 0.00% | None | None | None | unavailable (null in raw results) |
| greedy_time_s | 0/12700 | 0.00% | None | None | None | unavailable (null in raw results) |
| sparrow_preparation_time_s | 0/12700 | 0.00% | None | None | None | unavailable (null in raw results) |
| sparrow_optimization_time_s | 0/12700 | 0.00% | None | None | None | unavailable (null in raw results) |
| internal_checker_time_s | 0/12700 | 0.00% | None | None | None | unavailable (null in raw results) |
| output_serialization_time_s | 0/12700 | 0.00% | None | None | None | unavailable (null in raw results) |
| unattributed_time_s | 0/12700 | 0.00% | None | None | None | unavailable (null in raw results) |
| actual_sparrow_attempts | 12168/12700 | 95.81% | 2.672255 | 3.0 | 4.0 | observed |
| greedy_start_n | 12408/12700 | 97.70% | 2.318182 | 0.0 | 18.0 | observed |
| sparrow_result_n | 10477/12700 | 82.50% | 15.80462 | 11.0 | 45.0 | observed |
