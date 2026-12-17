# Benchmark Analysis — R04_sp_expl_frac (full)

## Provenance & Coverage
- Mode: `full`
- Seed: `0`, Time budget: `100.0s`, CPU budget: `4`
- Strategy: `strip` (version `009`), Engine: `003`, Spyrrow: `0.10.0`
- Expected tasks: `10900`, Completed: `10900`, Missing: `0`, Conflicts: `0`, Incompatible: `0`
- Hardware CPU models: `{"Intel(R) Xeon(R) 6975P-C": 3586, "AMD EPYC 7763 64-Core Processor": 1588, "AMD EPYC 9V45 96-Core Processor": 1924, "AMD EPYC 9V74 80-Core Processor": 2216, "INTEL(R) XEON(R) PLATINUM 8573C": 969, "Intel(R) Xeon(R) 6973P-C": 472, "Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz": 145}`
- Coverage complete: True, smoke passed: None

## Family: `concave`
| Config | Coverage | Valid | OverBudget | Total n | Mean Util | Mean PR | Total WA | Mean Runtime (s) | Runtime samples |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| G25 | 100.00% | 1200/1200 | 0 | 19734 | 0.610198 | 0.640986 | 4209859982.5877 | 91.8319 | 1200 |
| S70 | 100.00% | 1200/1200 | 0 | 19756 | 0.610854 | 0.641612 | 4202773898.2629 | 91.8886 | 1200 |
| S70E60 | 100.00% | 1200/1200 | 0 | 19781 | 0.612038 | 0.642899 | 4189986184.7139 | 91.6809 | 1200 |
| S70E70 | 100.00% | 1200/1200 | 0 | 19765 | 0.611779 | 0.642599 | 4192789673.74 | 91.7393 | 1200 |
| S70E80 | 100.00% | 1200/1200 | 0 | 19770 | 0.611198 | 0.641981 | 4199057153.036 | 91.7575 | 1200 |
| S70T2 | 100.00% | 1200/1200 | 0 | 18457 | 0.580161 | 0.610129 | 4534264494.8268 | 92.1028 | 1200 |

## Family: `max_polygon`
| Config | Coverage | Valid | OverBudget | Total n | Mean Util | Mean PR | Total WA | Mean Runtime (s) | Runtime samples |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| G25 | 100.00% | 600/600 | 0 | 9546 | 0.591821 | 0.631273 | 2204165584.8907 | 89.9442 | 600 |
| S70 | 100.00% | 600/600 | 0 | 9628 | 0.591085 | 0.630295 | 2208142350.9294 | 89.9392 | 600 |
| S70E60 | 100.00% | 600/600 | 0 | 9540 | 0.589105 | 0.627582 | 2218833275.9623 | 89.8667 | 600 |
| S70E70 | 100.00% | 600/600 | 0 | 9683 | 0.596614 | 0.636009 | 2178281925.8292 | 89.9195 | 600 |
| S70E80 | 100.00% | 600/600 | 0 | 9536 | 0.590866 | 0.630017 | 2209323519.9523 | 90.0672 | 600 |
| S70T2 | 100.00% | 600/600 | 0 | 9094 | 0.556313 | 0.591474 | 2395908323.1993 | 90.8434 | 600 |

## Paired Comparisons
| Family | Candidate | Baseline | Win/Tie/Loss | Coverage | Delta Total n | Improvement % | Delta Mean Runtime (s) |
|---|---|---|---|---:|---:|---:|---:|
| concave | S70 | G25 | 94/1037/69 | 100.00% | 22 | 0.1115 | 0.0567 |
| concave | S70E60 | G25 | 105/1031/64 | 100.00% | 47 | 0.2382 | -0.151 |
| concave | S70E70 | G25 | 98/1037/65 | 100.00% | 31 | 0.1571 | -0.0926 |
| concave | S70E80 | G25 | 94/1043/63 | 100.00% | 36 | 0.1824 | -0.0744 |
| concave | S70T2 | G25 | 176/818/206 | 100.00% | -1277 | -6.4711 | 0.2709 |
| max_polygon | S70 | G25 | 50/514/36 | 100.00% | 82 | 0.859 | -0.005 |
| max_polygon | S70E60 | G25 | 45/511/44 | 100.00% | -6 | -0.0629 | -0.0774 |
| max_polygon | S70E70 | G25 | 49/511/40 | 100.00% | 137 | 1.4352 | -0.0247 |
| max_polygon | S70E80 | G25 | 43/524/33 | 100.00% | -10 | -0.1048 | 0.123 |
| max_polygon | S70T2 | G25 | 62/378/160 | 100.00% | -452 | -4.735 | 0.8992 |

## Oversize Correctness Report
- Expected: `100`, Completed: `100`, Missing: `0`
- Valid empty (`n=0`): `100`, Input rejected (exit 3): `0`, Missing output: `0`, Invalid: `0`

## Profiling Coverage
| Metric | Observed / Total | Coverage | Mean | Median | P95 | Note |
|---|---:|---:|---:|---:|---:|---|
| solver_runtime_s | 10900/10900 | 100.00% | 90.41835 | 92.847797 | 95.083922 | observed |
| independent_checker_time_s | 10900/10900 | 100.00% | 0.132398 | 0.119574 | 0.228676 | observed |
| input_validation_time_s | 0/10900 | 0.00% | None | None | None | unavailable (null in raw results) |
| preprocessing_time_s | 0/10900 | 0.00% | None | None | None | unavailable (null in raw results) |
| greedy_time_s | 0/10900 | 0.00% | None | None | None | unavailable (null in raw results) |
| sparrow_preparation_time_s | 0/10900 | 0.00% | None | None | None | unavailable (null in raw results) |
| sparrow_optimization_time_s | 0/10900 | 0.00% | None | None | None | unavailable (null in raw results) |
| internal_checker_time_s | 0/10900 | 0.00% | None | None | None | unavailable (null in raw results) |
| output_serialization_time_s | 0/10900 | 0.00% | None | None | None | unavailable (null in raw results) |
| unattributed_time_s | 0/10900 | 0.00% | None | None | None | unavailable (null in raw results) |
| actual_sparrow_attempts | 10422/10900 | 95.61% | 2.792266 | 3.0 | 3.0 | observed |
| greedy_start_n | 10633/10900 | 97.55% | 2.330198 | 0.0 | 18.0 | observed |
| sparrow_result_n | 9881/10900 | 90.65% | 17.124178 | 13.0 | 46.0 | observed |
