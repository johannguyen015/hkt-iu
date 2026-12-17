# Benchmark Analysis — R05_multiseed_s2 (full)

## Provenance & Coverage
- Mode: `full`
- Seed: `2`, Time budget: `100.0s`, CPU budget: `4`
- Strategy: `strip` (version `009`), Engine: `003`, Spyrrow: `0.10.0`
- Expected tasks: `3700`, Completed: `3700`, Missing: `0`, Conflicts: `0`, Incompatible: `0`
- Hardware CPU models: `{"Intel(R) Xeon(R) 6975P-C": 1100, "AMD EPYC 9V74 80-Core Processor": 850, "INTEL(R) XEON(R) PLATINUM 8573C": 300, "AMD EPYC 9V45 96-Core Processor": 550, "AMD EPYC 7763 64-Core Processor": 600, "Intel(R) Xeon(R) 6973P-C": 200, "Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz": 100}`
- Coverage complete: True, smoke passed: None

## Family: `concave`
| Config | Coverage | Valid | OverBudget | Total n | Mean Util | Mean PR | Total WA | Mean Runtime (s) | Runtime samples |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| G25 | 100.00% | 1200/1200 | 0 | 19730 | 0.60979 | 0.640497 | 4214269450.0071 | 91.8428 | 1200 |
| S70E70 | 100.00% | 1200/1200 | 0 | 19759 | 0.611082 | 0.64172 | 4200309664.4319 | 91.788 | 1200 |

## Family: `max_polygon`
| Config | Coverage | Valid | OverBudget | Total n | Mean Util | Mean PR | Total WA | Mean Runtime (s) | Runtime samples |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| G25 | 100.00% | 600/600 | 0 | 9404 | 0.586371 | 0.625574 | 2233594002.1641 | 89.9085 | 600 |
| S70E70 | 100.00% | 600/600 | 0 | 9619 | 0.594913 | 0.634428 | 2187470108.4187 | 89.8924 | 600 |

## Paired Comparisons
| Family | Candidate | Baseline | Win/Tie/Loss | Coverage | Delta Total n | Improvement % | Delta Mean Runtime (s) |
|---|---|---|---|---:|---:|---:|---:|
| concave | S70E70 | G25 | 108/1012/80 | 100.00% | 29 | 0.147 | -0.0548 |
| max_polygon | S70E70 | G25 | 52/515/33 | 100.00% | 215 | 2.2863 | -0.0161 |

## Oversize Correctness Report
- Expected: `100`, Completed: `100`, Missing: `0`
- Valid empty (`n=0`): `100`, Input rejected (exit 3): `0`, Missing output: `0`, Invalid: `0`

## Profiling Coverage
| Metric | Observed / Total | Coverage | Mean | Median | P95 | Note |
|---|---:|---:|---:|---:|---:|---|
| solver_runtime_s | 3700/3700 | 100.00% | 88.715732 | 92.756154 | 95.056331 | observed |
| independent_checker_time_s | 3700/3700 | 100.00% | 0.134473 | 0.122372 | 0.233904 | observed |
| input_validation_time_s | 0/3700 | 0.00% | None | None | None | unavailable (null in raw results) |
| preprocessing_time_s | 0/3700 | 0.00% | None | None | None | unavailable (null in raw results) |
| greedy_time_s | 0/3700 | 0.00% | None | None | None | unavailable (null in raw results) |
| sparrow_preparation_time_s | 0/3700 | 0.00% | None | None | None | unavailable (null in raw results) |
| sparrow_optimization_time_s | 0/3700 | 0.00% | None | None | None | unavailable (null in raw results) |
| internal_checker_time_s | 0/3700 | 0.00% | None | None | None | unavailable (null in raw results) |
| output_serialization_time_s | 0/3700 | 0.00% | None | None | None | unavailable (null in raw results) |
| unattributed_time_s | 0/3700 | 0.00% | None | None | None | unavailable (null in raw results) |
| actual_sparrow_attempts | 3476/3700 | 93.95% | 2.954258 | 3.0 | 3.0 | observed |
| greedy_start_n | 3542/3700 | 95.73% | 2.322417 | 0.0 | 17.0 | observed |
| sparrow_result_n | 3294/3700 | 89.03% | 17.248937 | 13.0 | 46.0 | observed |
