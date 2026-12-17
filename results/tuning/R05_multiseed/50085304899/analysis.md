# Benchmark Analysis — R05_multiseed_s1 (full)

## Provenance & Coverage
- Mode: `full`
- Seed: `1`, Time budget: `100.0s`, CPU budget: `4`
- Strategy: `strip` (version `009`), Engine: `003`, Spyrrow: `0.10.0`
- Expected tasks: `3700`, Completed: `3700`, Missing: `0`, Conflicts: `0`, Incompatible: `0`
- Hardware CPU models: `{"AMD EPYC 9V74 80-Core Processor": 1000, "AMD EPYC 7763 64-Core Processor": 650, "INTEL(R) XEON(R) PLATINUM 8573C": 500, "Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz": 100, "Intel(R) Xeon(R) 6975P-C": 800, "AMD EPYC 9V45 96-Core Processor": 500, "Intel(R) Xeon(R) 6973P-C": 150}`
- Coverage complete: True, smoke passed: None

## Family: `concave`
| Config | Coverage | Valid | OverBudget | Total n | Mean Util | Mean PR | Total WA | Mean Runtime (s) | Runtime samples |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| G25 | 100.00% | 1200/1200 | 0 | 19654 | 0.608505 | 0.639115 | 4228147670.7211 | 91.9435 | 1200 |
| S70E70 | 100.00% | 1200/1200 | 0 | 19751 | 0.611024 | 0.64165 | 4200941895.4301 | 91.8013 | 1200 |

## Family: `max_polygon`
| Config | Coverage | Valid | OverBudget | Total n | Mean Util | Mean PR | Total WA | Mean Runtime (s) | Runtime samples |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| G25 | 100.00% | 600/600 | 0 | 9473 | 0.590304 | 0.630011 | 2212360093.9056 | 90.0514 | 600 |
| S70E70 | 100.00% | 600/600 | 0 | 9605 | 0.597718 | 0.638063 | 2172323091.6006 | 89.9374 | 600 |

## Paired Comparisons
| Family | Candidate | Baseline | Win/Tie/Loss | Coverage | Delta Total n | Improvement % | Delta Mean Runtime (s) |
|---|---|---|---|---:|---:|---:|---:|
| concave | S70E70 | G25 | 113/1020/67 | 100.00% | 97 | 0.4935 | -0.1422 |
| max_polygon | S70E70 | G25 | 45/526/29 | 100.00% | 132 | 1.3934 | -0.114 |

## Oversize Correctness Report
- Expected: `100`, Completed: `100`, Missing: `0`
- Valid empty (`n=0`): `100`, Input rejected (exit 3): `0`, Missing output: `0`, Invalid: `0`

## Profiling Coverage
| Metric | Observed / Total | Coverage | Mean | Median | P95 | Note |
|---|---:|---:|---:|---:|---:|---|
| solver_runtime_s | 3700/3700 | 100.00% | 88.783332 | 92.763833 | 95.065862 | observed |
| independent_checker_time_s | 3700/3700 | 100.00% | 0.138551 | 0.126572 | 0.237631 | observed |
| input_validation_time_s | 0/3700 | 0.00% | None | None | None | unavailable (null in raw results) |
| preprocessing_time_s | 0/3700 | 0.00% | None | None | None | unavailable (null in raw results) |
| greedy_time_s | 0/3700 | 0.00% | None | None | None | unavailable (null in raw results) |
| sparrow_preparation_time_s | 0/3700 | 0.00% | None | None | None | unavailable (null in raw results) |
| sparrow_optimization_time_s | 0/3700 | 0.00% | None | None | None | unavailable (null in raw results) |
| internal_checker_time_s | 0/3700 | 0.00% | None | None | None | unavailable (null in raw results) |
| output_serialization_time_s | 0/3700 | 0.00% | None | None | None | unavailable (null in raw results) |
| unattributed_time_s | 0/3700 | 0.00% | None | None | None | unavailable (null in raw results) |
| actual_sparrow_attempts | 3474/3700 | 93.89% | 2.957974 | 3.0 | 3.0 | observed |
| greedy_start_n | 3542/3700 | 95.73% | 2.300395 | 0.0 | 17.0 | observed |
| sparrow_result_n | 3294/3700 | 89.03% | 17.234973 | 13.0 | 46.0 | observed |
