# Benchmark Analysis — R03_start_ratio (full)

## Provenance & Coverage
- Mode: `full`
- Seed: `0`, Time budget: `100.0s`, CPU budget: `4`
- Strategy: `strip` (version `009`), Engine: `003`, Spyrrow: `0.10.0`
- Expected tasks: `9100`, Completed: `9100`, Missing: `0`, Conflicts: `0`, Incompatible: `0`
- Hardware CPU models: `{"INTEL(R) XEON(R) PLATINUM 8573C": 764, "AMD EPYC 9V45 96-Core Processor": 1486, "Intel(R) Xeon(R) 6975P-C": 2882, "AMD EPYC 9V74 80-Core Processor": 2035, "AMD EPYC 7763 64-Core Processor": 1291, "Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz": 167, "Intel(R) Xeon(R) 6973P-C": 475}`
- Coverage complete: True, smoke passed: None

## Family: `concave`
| Config | Coverage | Valid | OverBudget | Total n | Mean Util | Mean PR | Total WA | Mean Runtime (s) | Runtime samples |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| G25 | 100.00% | 1200/1200 | 0 | 19734 | 0.610198 | 0.640986 | 4209859982.5877 | 91.8319 | 1200 |
| S60 | 100.00% | 1200/1200 | 0 | 19728 | 0.610288 | 0.641101 | 4208886232.252 | 91.7978 | 1200 |
| S65 | 100.00% | 1200/1200 | 0 | 19757 | 0.610618 | 0.641303 | 4205324605.5062 | 91.8184 | 1200 |
| S70 | 100.00% | 1200/1200 | 0 | 19756 | 0.610854 | 0.641612 | 4202773898.2629 | 91.8886 | 1200 |
| S75 | 100.00% | 1200/1200 | 0 | 19734 | 0.610278 | 0.641036 | 4208999683.2703 | 91.8703 | 1200 |

## Family: `max_polygon`
| Config | Coverage | Valid | OverBudget | Total n | Mean Util | Mean PR | Total WA | Mean Runtime (s) | Runtime samples |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| G25 | 100.00% | 600/600 | 0 | 9546 | 0.591821 | 0.631273 | 2204165584.8907 | 89.9442 | 600 |
| S60 | 100.00% | 600/600 | 0 | 9560 | 0.586779 | 0.625326 | 2231395139.895 | 89.943 | 600 |
| S65 | 100.00% | 600/600 | 0 | 9504 | 0.586412 | 0.625808 | 2233375968.6933 | 89.9174 | 600 |
| S70 | 100.00% | 600/600 | 0 | 9628 | 0.591085 | 0.630295 | 2208142350.9294 | 89.9405 | 600 |
| S75 | 100.00% | 600/600 | 0 | 9529 | 0.592582 | 0.632403 | 2200059607.7883 | 89.8412 | 600 |

## Paired Comparisons
| Family | Candidate | Baseline | Win/Tie/Loss | Coverage | Delta Total n | Improvement % | Delta Mean Runtime (s) |
|---|---|---|---|---:|---:|---:|---:|
| concave | S60 | G25 | 67/1056/77 | 100.00% | -6 | -0.0304 | -0.0341 |
| concave | S65 | G25 | 85/1049/66 | 100.00% | 23 | 0.1166 | -0.0135 |
| concave | S70 | G25 | 94/1037/69 | 100.00% | 22 | 0.1115 | 0.0567 |
| concave | S75 | G25 | 74/1050/76 | 100.00% | 0 | 0.0 | 0.0384 |
| max_polygon | S60 | G25 | 45/495/60 | 100.00% | 14 | 0.1467 | -0.0011 |
| max_polygon | S65 | G25 | 37/515/48 | 100.00% | -42 | -0.44 | -0.0268 |
| max_polygon | S70 | G25 | 50/514/36 | 100.00% | 82 | 0.859 | -0.0037 |
| max_polygon | S75 | G25 | 48/512/40 | 100.00% | -17 | -0.1781 | -0.1029 |

## Oversize Correctness Report
- Expected: `100`, Completed: `100`, Missing: `0`
- Valid empty (`n=0`): `100`, Input rejected (exit 3): `0`, Missing output: `0`, Invalid: `0`

## Profiling Coverage
| Metric | Observed / Total | Coverage | Mean | Median | P95 | Note |
|---|---:|---:|---:|---:|---:|---|
| solver_runtime_s | 9100/9100 | 100.00% | 90.199007 | 92.880472 | 95.096585 | observed |
| independent_checker_time_s | 9100/9100 | 100.00% | 0.132344 | 0.119333 | 0.230796 | observed |
| input_validation_time_s | 0/9100 | 0.00% | None | None | None | unavailable (null in raw results) |
| preprocessing_time_s | 0/9100 | 0.00% | None | None | None | unavailable (null in raw results) |
| greedy_time_s | 0/9100 | 0.00% | None | None | None | unavailable (null in raw results) |
| sparrow_preparation_time_s | 0/9100 | 0.00% | None | None | None | unavailable (null in raw results) |
| sparrow_optimization_time_s | 0/9100 | 0.00% | None | None | None | unavailable (null in raw results) |
| internal_checker_time_s | 0/9100 | 0.00% | None | None | None | unavailable (null in raw results) |
| output_serialization_time_s | 0/9100 | 0.00% | None | None | None | unavailable (null in raw results) |
| unattributed_time_s | 0/9100 | 0.00% | None | None | None | unavailable (null in raw results) |
| actual_sparrow_attempts | 8696/9100 | 95.56% | 2.952507 | 3.0 | 3.0 | observed |
| greedy_start_n | 8870/9100 | 97.47% | 2.333484 | 0.0 | 18.0 | observed |
| sparrow_result_n | 8227/9100 | 90.41% | 17.256351 | 13.0 | 46.0 | observed |
