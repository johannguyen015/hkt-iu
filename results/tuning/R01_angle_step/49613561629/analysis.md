# Benchmark Analysis — R01_angle_step (full)

## Provenance & Coverage
- Mode: `full`
- Seed: `0`, Time budget: `100.0s`, CPU budget: `4`
- Strategy: `strip` (version `009`), Engine: `003`, Spyrrow: `0.10.0`
- Expected tasks: `7300`, Completed: `7300`, Missing: `0`, Conflicts: `0`, Incompatible: `0`
- Hardware CPU models: `{"Intel(R) Xeon(R) 6975P-C": 3450, "AMD EPYC 9V45 96-Core Processor": 700, "Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz": 50, "Intel(R) Xeon(R) 6973P-C": 300, "INTEL(R) XEON(R) PLATINUM 8573C": 600, "AMD EPYC 7763 64-Core Processor": 1100, "AMD EPYC 9V74 80-Core Processor": 1100}`
- Coverage complete: True, smoke passed: None

## Family: `concave`
| Config | Coverage | Valid | OverBudget | Total n | Mean Util | Mean PR | Total WA | Mean Runtime (s) | Runtime samples |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| A15 | 100.00% | 1200/1200 | 0 | 19144 | 0.606662 | 0.638149 | 4248053625.5093 | 91.7447 | 1200 |
| A30 | 100.00% | 1200/1200 | 0 | 19268 | 0.606521 | 0.637767 | 4249578496.1629 | 91.7044 | 1200 |
| A45 | 100.00% | 1200/1200 | 0 | 19399 | 0.607066 | 0.638139 | 4243682275.2541 | 91.8363 | 1200 |
| G25 | 100.00% | 1200/1200 | 0 | 19734 | 0.610198 | 0.640986 | 4209859982.5877 | 91.8319 | 1200 |

## Family: `max_polygon`
| Config | Coverage | Valid | OverBudget | Total n | Mean Util | Mean PR | Total WA | Mean Runtime (s) | Runtime samples |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| A15 | 100.00% | 600/600 | 0 | 8991 | 0.571684 | 0.611096 | 2312907493.0162 | 90.1363 | 600 |
| A30 | 100.00% | 600/600 | 0 | 9079 | 0.574432 | 0.613707 | 2298066775.074 | 90.1331 | 600 |
| A45 | 100.00% | 600/600 | 0 | 9310 | 0.584717 | 0.624554 | 2242529514.4831 | 89.9266 | 600 |
| G25 | 100.00% | 600/600 | 0 | 9546 | 0.591821 | 0.631273 | 2204165584.8907 | 89.9442 | 600 |

## Paired Comparisons
| Family | Candidate | Baseline | Win/Tie/Loss | Coverage | Delta Total n | Improvement % | Delta Mean Runtime (s) |
|---|---|---|---|---:|---:|---:|---:|
| concave | A15 | G25 | 82/713/405 | 100.00% | -590 | -2.9898 | -0.0872 |
| concave | A30 | G25 | 75/755/370 | 100.00% | -466 | -2.3614 | -0.1275 |
| concave | A45 | G25 | 67/822/311 | 100.00% | -335 | -1.6976 | 0.0044 |
| max_polygon | A15 | G25 | 17/351/232 | 100.00% | -555 | -5.814 | 0.1922 |
| max_polygon | A30 | G25 | 18/385/197 | 100.00% | -467 | -4.8921 | 0.1889 |
| max_polygon | A45 | G25 | 21/419/160 | 100.00% | -236 | -2.4722 | -0.0176 |

## Oversize Correctness Report
- Expected: `100`, Completed: `100`, Missing: `0`
- Valid empty (`n=0`): `100`, Input rejected (exit 3): `0`, Missing output: `0`, Invalid: `0`

## Profiling Coverage
| Metric | Observed / Total | Coverage | Mean | Median | P95 | Note |
|---|---:|---:|---:|---:|---:|---|
| solver_runtime_s | 7300/7300 | 100.00% | 89.950081 | 92.857387 | 95.092855 | observed |
| independent_checker_time_s | 7300/7300 | 100.00% | 0.130162 | 0.118767 | 0.222991 | observed |
| input_validation_time_s | 0/7300 | 0.00% | None | None | None | unavailable (null in raw results) |
| preprocessing_time_s | 0/7300 | 0.00% | None | None | None | unavailable (null in raw results) |
| greedy_time_s | 0/7300 | 0.00% | None | None | None | unavailable (null in raw results) |
| sparrow_preparation_time_s | 0/7300 | 0.00% | None | None | None | unavailable (null in raw results) |
| sparrow_optimization_time_s | 0/7300 | 0.00% | None | None | None | unavailable (null in raw results) |
| internal_checker_time_s | 0/7300 | 0.00% | None | None | None | unavailable (null in raw results) |
| output_serialization_time_s | 0/7300 | 0.00% | None | None | None | unavailable (null in raw results) |
| unattributed_time_s | 0/7300 | 0.00% | None | None | None | unavailable (null in raw results) |
| actual_sparrow_attempts | 6949/7300 | 95.19% | 2.952223 | 3.0 | 3.0 | observed |
| greedy_start_n | 7086/7300 | 97.07% | 2.327265 | 0.0 | 18.0 | observed |
| sparrow_result_n | 6548/7300 | 89.70% | 16.72526 | 12.0 | 45.0 | observed |
