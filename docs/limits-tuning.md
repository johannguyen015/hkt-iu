# HKT-Limits Sparrow Benchmark & Hyperparameter Tuning Pipeline

## 1. Purpose

This pipeline benchmarks and tunes the `strip` strategy (`spyrrow`-backed Sparrow strip packing) on the `HKT-Limits-10000-v1` dataset using GitHub Actions parallel runners (`ubuntu-24.04`, 4 vCPUs per runner).

## 2. File Layout

- `configs/tuning/limits_round.json`: Round configuration (R01: `angle_step` sweep over `G25`, `A45`, `A30`, `A15`).
- `tools/tune/limits_schema.py`: Schema constants, solver fingerprinting, baseline G25 verification, option/range validation, and dataset integrity verification.
- `tools/tune/limits_planner.py`: Deterministic manifest generation, smoke subset selection, shard distribution, resource budget guard, and optional cross-run result reuse.
- `tools/tune/limits_runner.py`: Supervised CLI execution (`python -m nesting_core solve ...`), independent checker subprocess, process-tree cleanup, and per-task JSONL output.
- `tools/tune/limits_aggregate.py`: Provenance validation, duplicate/retry resolution, summary metrics, paired comparisons, leaderboards, oversize report, and Markdown analysis.
- `tools/tune/limits_bench.py`: Unified CLI entrypoint (`plan`, `run`, `aggregate`, `_check`).
- `.github/workflows/tune_limits.yml`: Manual `workflow_dispatch` workflow (`plan` -> dynamic `run` matrix -> `aggregate`).
- `tests/test_limits_bench.py`: Mock-based unit test suite (no real solver calls).

## 3. Dataset Policy

Target dataset root: `HKT-Limits-10000-v1/HKT-Limits-10000-v1/` (1,900 target problems across 3 families):

| Family | Train | Val | Test | Total |
|---|---:|---:|---:|---:|
| `concave` | 840 | 180 | 180 | 1200 |
| `max_polygon` | 420 | 90 | 90 | 600 |
| `oversize` | 70 | 15 | 15 | 100 |
| **Total** | **1330** | **285** | **285** | **1900** |

- All `train`, `val`, and `test` splits within each family are combined for empirical evaluation (no train/test split, no sampling, no Successive Halving in official runs).
- `smoke` mode selects 2 deterministic inputs per family shared identically across all configurations for integration testing only and is never eligible for official ranking.
- Planner verifies `index.csv` against `audit.json`, checks duplicate paths, rejects path traversal, verifies SHA-256 hashes, and cross-checks `types`, `pieces`, `circles`, `max_vertices`, and `n_area`.

## 4. Baseline G25 & Configuration

Reference baseline (`configs/final_config.json`, unmodified):

```json
{
  "strategy": "strip",
  "options": {
    "angle_step": 90,
    "tries": 3,
    "prebuffer": true,
    "b_frac": 0.02,
    "sp_expl_frac": 0.9
  },
  "time_limit": 100
}
```

To prepare future rounds (R02+), edit or create a round JSON with `schema_version: 1`, `round_id`, experiment-level `seed`, and `configs` entries (`id`, `overrides`, `families`). Effective options resolve as `strip.py defaults <- G25 <- overrides <- experiment seed`.

## 5. Preprocessing & Solver Execution

- Preprocessing (`prebuffer=true`, `pairs=false`, `transpose=false` in R01) and `nesting_core` validation/supervision are used unchanged.
- No geometry cache is shared across solver executions.
- Each task runs in a fresh temporary directory via `python -m nesting_core solve <input> -o <output> --config <config> --time <seconds>` with `NESTING_CPUS=4`, `OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `MKL_NUM_THREADS=1`.
- Independent checking runs in a separate subprocess via `nesting_core.checker.check(input_path, output_path)`.

## 6. Metrics, Runtime Accounting & Profiling

Five mandatory metrics (computed only when independent checker confirms `valid=True`):

1. `n`: number of complete valid packed sets.
2. `utilization`: `n * set_area / fabric_area`.
3. `packing_ratio`: `n / n_area` (`null` if `n_area <= 0`).
4. `WA`: `fabric_area - n * set_area` (mm²).
5. `solver_runtime_s`: monotonic `perf_counter` duration of the full solver CLI subprocess.

- **Runtime caveat**: `solver_runtime_s` includes Python startup and CLI overhead. Tasks exceeding `time_budget_s` are flagged `over_budget=true`; tasks exceeding 120s are flagged `over_contest_limit=true`.
- **Profiling**: P0 (`solver_runtime_s`, `independent_checker_time_s`) and stderr-derived P1 signals (`greedy_start_n`, `actual_sparrow_attempts`, `sparrow_result_n`, `fallback_used`) are recorded. Internal phase timings (`preprocessing_time_s`, `sparrow_optimization_time_s`, etc.) remain `null` until explicit solver instrumentation is approved.

## 7. Oversize Behavior

All 100 `oversize` problems (`L=6000`, `W=1500`) contain a circle of radius `751` mm (diameter `1502` mm). `nesting_core/validate.py` accepts these inputs as valid, and `nesting_core.supervise` / `nesting_core.solve` short-circuit provably impossible circles (`2 * radius > min(L, W) + 2 * FIT_EPS`) to return `{"placements": []}` with exit code `0` (`n=0`, `utilization=0`, `WA=9000000`) without invoking Sparrow. `oversize_report.json` reports oversize correctness separately from tuning leaderboards.

## 8. Ranking Policy

Official eligibility for `concave` and `max_polygon` requires: `mode == "full"`, 100% coverage, 0 conflicts/incompatible results, 100% checker-valid outputs, and 0 `over_budget` / `over_contest_limit` tasks. Ranking order:
1. Maximize `total_n`
2. Minimize `total_WA`
3. Maximize `mean_packing_ratio`
4. Minimize `mean_runtime_s` (only when `cpu_model` is homogeneous across compared configs)

## 9. Resource Budget (R01)

- Full R01: `7,300` tasks (`1,900` G25 + `1,800` A45 + `1,800` A30 + `1,800` A15) = `146` shards at `50` tasks/shard.
- Solver budget: `730,000` s = `202.78` runner-hours (`10.14` ideal parallel hours at `20` runners; `~11.11` hours across `8` job waves excluding checkout/uv/checker/transfer overhead).
- Verify repository GitHub Actions quota and runner availability before dispatching the full run.

## 10. GitHub Actions Execution & Artifacts

Workflow: `.github/workflows/tune_limits.yml` (`Tune Limits Dataset`, `workflow_dispatch` only, `contents: read` + `actions: read`).

Output artifact `limits-report` (plus `limits-report-a<attempt>`) contains 12 files:
`manifest.json`, `raw_results.jsonl`, `raw_results.csv`, `summary.csv`, `leaderboard_concave.csv`, `leaderboard_max_polygon.csv`, `diagnostic_results.csv`, `oversize_report.json`, `coverage.json`, `profiling_summary.csv`, `best_configs.json`, `analysis.md`.

Artifacts have 90-day retention; download and archive reports locally after each run.

### Manual Commands (run only after committing and pushing to `main`)

Quick smoke (18 tasks, 10s/case):

```powershell
gh workflow run tune_limits.yml --repo johannguyen015/hkt-iu --ref main -f smoke=true -f seconds=10 -f max_parallel=20
```

Real-budget smoke (18 tasks, 100s/case):

```powershell
gh workflow run tune_limits.yml --repo johannguyen015/hkt-iu --ref main -f smoke=true -f seconds=100 -f max_parallel=20
```

Full benchmark R01 (7,300 tasks, 100s/case):

```powershell
gh workflow run tune_limits.yml --repo johannguyen015/hkt-iu --ref main -f smoke=false -f seconds=100 -f max_parallel=20
```

Monitor runs, download report, and retry failed shard jobs:

```powershell
gh run list --repo johannguyen015/hkt-iu --workflow tune_limits.yml
gh run download RUN_ID --repo johannguyen015/hkt-iu -n limits-report -D results/tuning/R01_angle_step/RUN_ID
gh run rerun RUN_ID --repo johannguyen015/hkt-iu --failed
```

GitHub Actions UI: https://github.com/johannguyen015/hkt-iu/actions

## 11. Retry, Resume & Result Reuse

- **Shard-level resume**: `gh run rerun RUN_ID --failed` reruns only failed shard jobs. Aggregator collapses exact duplicates and selects the latest numeric `workflow_run_attempt` on retries (never max `n`).
- **Cross-run reuse (P1)**: Pass `-f import_run_id=<RUN_ID>` (or `--import-results` in `plan`) to reuse strictly compatible results (`task_id`, `input_sha256`, `dataset_hash`, `effective_config_hash`, `solver_fingerprint`, `seed`, `time_budget_s`, `cpu_budget`, `runner_profile`) while preserving original provenance.

## 12. Known Limitations & Troubleshooting

- **Oversize empty solutions**: Oversize circles return `{"placements": []}` (`n=0`, exit code `0`) without invoking Sparrow; oversize polygons (if any) are not rejected by `validate.py` and are solved normally.
- **CPU heterogeneity**: GitHub-hosted runners may use different CPU models across jobs; runtime tie-breaking is automatically disabled when heterogeneous CPUs are detected.
- **Unattributed phase timings**: Internal solver phases are `null` until optional instrumentation is added.
