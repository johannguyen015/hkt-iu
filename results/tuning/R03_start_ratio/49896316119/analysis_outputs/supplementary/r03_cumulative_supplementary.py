"""R03 supplementary + cumulative (R01 + R02 + R03) analysis.

Read-only over benchmark artifacts. Writes CSV/PNG/JSON next to this script.
Run from repo root with the separate analysis venv:
    <analysis-venv>/python results/tuning/R03_start_ratio/49896316119/analysis_outputs/supplementary/r03_cumulative_supplementary.py

Pairing key: (family, input_file, input_sha256). Quality uses status=="ok" and valid is True only.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]  # repo root
R01 = ROOT / "results/tuning/R01_angle_step/49613561629"
R02 = ROOT / "results/tuning/R02_tries/49765297420"
R03 = ROOT / "results/tuning/R03_start_ratio/49896316119"
OUT = HERE

FAMS = ("concave", "max_polygon")
SR_CFGS = ("S60", "S65", "S70", "S75", "G25")
SR_VAL = {"S60": 0.6, "S65": 0.65, "S70": 0.7, "S75": 0.75, "G25": 0.8}
CUM_CFGS = ("G25", "A45", "A30", "A15", "T1", "T2", "T4", "S60", "S65", "S70", "S75")
ROUND_OF = {"G25": "R01", "A45": "R01", "A30": "R01", "A15": "R01", "T1": "R02", "T2": "R02", "T4": "R02",
            "S60": "R03", "S65": "R03", "S70": "R03", "S75": "R03"}
PARAM_OF = {"G25": "baseline", "A45": "angle_step=45", "A30": "angle_step=30", "A15": "angle_step=15",
            "T1": "tries=1", "T2": "tries=2", "T4": "tries=4", "S60": "start_ratio=0.60",
            "S65": "start_ratio=0.65", "S70": "start_ratio=0.70", "S75": "start_ratio=0.75"}
B_ITERS = 10000
P_ITERS = 20000
RNG = np.random.default_rng(20261217)


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load(path: Path):
    rows = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def key(r):
    return (r["family"], r["input_file"], r["input_sha256"])


def ok(r):
    return r is not None and r.get("status") == "ok" and r.get("valid") is True


def write_csv(name, rows, fields=None):
    if not rows:
        (OUT / name).write_text("", encoding="utf-8")
        return
    fields = fields or list(rows[0].keys())
    with (OUT / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k) for k in fields})


def sign_test_p(w, l):
    n = w + l
    if n == 0:
        return None
    k = min(w, l)
    tail = sum(math.comb(n, i) for i in range(0, k + 1))
    p = 2 * tail / (2 ** n)
    return min(1.0, p)


def bootstrap_ci(d):
    d = np.asarray(d, dtype=float)
    if d.size == 0:
        return (None, None)
    idx = RNG.integers(0, d.size, size=(B_ITERS, d.size))
    sums = d[idx].sum(axis=1)
    return (float(np.percentile(sums, 2.5)), float(np.percentile(sums, 97.5)))


def signflip_p(d):
    """H0: per-input delta symmetric around 0 (config has no effect, only symmetric run noise)."""
    d = np.asarray([x for x in d if x != 0], dtype=float)
    if d.size == 0:
        return None
    obs = abs(d.sum())
    signs = RNG.choice(np.array([-1.0, 1.0]), size=(P_ITERS, d.size))
    sims = np.abs((signs * d).sum(axis=1))
    return float((np.sum(sims >= obs - 1e-9) + 1) / (P_ITERS + 1))


def r4(x):
    return None if x is None else round(float(x), 4)


# ---------------------------------------------------------------- load
input_hashes_before = {str(p.relative_to(ROOT)): sha256(p) for p in
                       [R01 / "raw_results.jsonl", R02 / "raw_results.jsonl", R03 / "raw_results.jsonl",
                        R03 / "manifest.json"]}
raw01 = load(R01 / "raw_results.jsonl")
raw02 = load(R02 / "raw_results.jsonl")
raw03 = load(R03 / "raw_results.jsonl")

by = defaultdict(dict)  # by[cfg][key] -> record (cumulative view)
src = {}
for r in raw02:  # R02 artifact contains R01 configs (reused) + T1/T2/T4 + G25
    by[r["config_id"]][key(r)] = r
for r in raw03:
    if r["config_id"] in ("S60", "S65", "S70", "S75"):
        by[r["config_id"]][key(r)] = r
r03_g25 = {key(r): r for r in raw03 if r["config_id"] == "G25"}
r01_by = defaultdict(dict)
for r in raw01:
    r01_by[r["config_id"]][key(r)] = r

# ---------------------------------------------------------------- provenance / reuse consistency
prov_rows = []
for cfg in CUM_CFGS:
    recs = list(by[cfg].values())
    c = Counter((r.get("round_id"), r.get("workflow_run_id"), r.get("workflow_run_attempt"), bool(r.get("reused")),
                 r.get("commit_sha")) for r in recs)
    for (rid, run, att, reused, sha), cnt in sorted(c.items(), key=lambda x: str(x)):
        prov_rows.append({"config_id": cfg, "round_id": rid, "workflow_run_id": run, "workflow_run_attempt": att,
                          "reused": reused, "commit_sha": sha, "records": cnt})
write_csv("provenance_by_config.csv", prov_rows)

consistency = []
# G25 in R03 vs G25 in R02
for name, a, b in [("G25 R03 vs R02", r03_g25, by["G25"]),
                   ("G25 R02 vs R01", by["G25"], r01_by["G25"]),
                   ("A45 R02 vs R01", by["A45"], r01_by["A45"]),
                   ("A30 R02 vs R01", by["A30"], r01_by["A30"]),
                   ("A15 R02 vs R01", by["A15"], r01_by["A15"])]:
    keys = set(a) & set(b)
    diff_n = [k for k in keys if a[k].get("n") != b[k].get("n")]
    diff_tid = [k for k in keys if a[k].get("task_id") != b[k].get("task_id")]
    consistency.append({"check": name, "common_keys": len(keys), "only_left": len(set(a) - set(b)),
                        "only_right": len(set(b) - set(a)), "n_mismatch": len(diff_n),
                        "task_id_mismatch": len(diff_tid),
                        "n_mismatch_examples": ";".join(f"{k[1]}:{a[k].get('n')}vs{b[k].get('n')}" for k in diff_n[:5])})
write_csv("reuse_consistency.csv", consistency)

# ---------------------------------------------------------------- per-config quality / reliability (cumulative)
summary_rows = []
for fam in FAMS:
    keys_all = sorted(set.intersection(*[{k for k in by[c] if k[0] == fam} for c in CUM_CFGS]))
    common = [k for k in keys_all if all(ok(by[c].get(k)) for c in CUM_CFGS)]
    for cfg in CUM_CFGS:
        recs = [by[cfg][k] for k in keys_all]
        val = [r for r in recs if ok(r)]
        tn = sum(by[cfg][k]["n"] for k in common)
        twa = sum(by[cfg][k]["WA"] for k in common)
        tna = sum(by[cfg][k]["n_area"] for k in common)
        prs = [by[cfg][k]["packing_ratio"] for k in common if by[cfg][k].get("packing_ratio") is not None]
        rts = [r["solver_runtime_s"] for r in recs if r.get("solver_runtime_s") is not None]
        summary_rows.append({
            "family": fam, "config_id": cfg, "round": ROUND_OF[cfg], "change_vs_G25": PARAM_OF[cfg],
            "completed": len(recs), "valid": len(val), "common_valid": len(common),
            "total_n": tn, "delta_total_n_vs_G25": None, "total_WA": round(twa, 1),
            "normalized_score": r4(tn / tna if tna else None), "mean_packing_ratio": r4(np.mean(prs) if prs else None),
            "n_eq_0": sum(1 for k in common if by[cfg][k]["n"] == 0),
            "area_bound_hits": sum(1 for k in common if by[cfg][k]["n"] == by[cfg][k]["n_area"]),
            "fallback": sum(1 for r in recs if r.get("fallback_used")),
            "supervisor_timeout": sum(1 for r in recs if r.get("supervisor_timeout")),
            "solver_crashed": sum(1 for r in recs if r.get("solver_crashed")),
            "outer_timeout": sum(1 for r in recs if r.get("outer_timeout")),
            "over_budget": sum(1 for r in recs if r.get("over_budget")),
            "mean_runtime_s": r4(np.mean(rts)), "p50_runtime_s": r4(np.median(rts)),
            "p95_runtime_s": r4(np.percentile(rts, 95)), "max_runtime_s": r4(np.max(rts)),
        })
    g = next(r for r in summary_rows if r["family"] == fam and r["config_id"] == "G25")
    for r in summary_rows:
        if r["family"] == fam:
            r["delta_total_n_vs_G25"] = r["total_n"] - g["total_n"]
write_csv("cumulative_config_summary.csv", summary_rows)

# ---------------------------------------------------------------- paired vs G25 (all 10 candidates) with uncertainty
def paired(fam, cand, base, keys=None, filt=None):
    ks = keys if keys is not None else sorted(k for k in by[base] if k[0] == fam)
    d, dwa = [], []
    for k in ks:
        a, b = by[cand].get(k), by[base].get(k)
        if not (ok(a) and ok(b)):
            continue
        if filt and not filt(k, a, b):
            continue
        d.append(a["n"] - b["n"])
        dwa.append(a["WA"] - b["WA"])
    return d, dwa


paired_rows = []
for fam in FAMS:
    for cand in CUM_CFGS:
        if cand == "G25":
            continue
        d, dwa = paired(fam, cand, "G25")
        w = sum(1 for x in d if x > 0)
        l = sum(1 for x in d if x < 0)
        base_tot = sum(by["G25"][k]["n"] for k in by["G25"] if k[0] == fam and ok(by["G25"][k]))
        lo, hi = bootstrap_ci(d)
        gains = sorted([x for x in d if x > 0], reverse=True)
        losses = sorted([x for x in d if x < 0])
        paired_rows.append({
            "family": fam, "candidate": cand, "round": ROUND_OF[cand], "change": PARAM_OF[cand], "pairs": len(d),
            "win": w, "tie": len(d) - w - l, "loss": l, "delta_total_n": sum(d),
            "improvement_pct": r4(100 * sum(d) / base_tot), "delta_total_WA": round(sum(dwa), 1),
            "boot95_lo": lo, "boot95_hi": hi, "sign_test_p": sign_test_p(w, l), "signflip_perm_p": signflip_p(d),
            "sum_gain": sum(gains), "sum_loss": sum(losses),
            "top10_gain_share": r4(sum(gains[:10]) / sum(gains)) if gains else None,
            "top10_loss_share": r4(sum(losses[:10]) / sum(losses)) if losses else None,
            "max_gain": gains[0] if gains else 0, "max_loss": losses[0] if losses else 0,
        })
write_csv("cumulative_paired_vs_G25.csv", paired_rows)

# ---------------------------------------------------------------- first guess mechanics for start_ratio configs
def first_guess(sr, greedy, n_area):
    return max(greedy + 1, math.floor(sr * n_area))


fg_rows = []
for fam in FAMS:
    for cfg in SR_CFGS:
        recs = [r for k, r in by[cfg].items() if k[0] == fam and ok(r)] if cfg != "G25" else \
            [r for k, r in by["G25"].items() if k[0] == fam and ok(r)]
        known = [r for r in recs if r.get("greedy_start_n") is not None]
        reach = sum(1 for r in known if r["n"] >= first_guess(SR_VAL[cfg], r["greedy_start_n"], r["n_area"]))
        guess_le_greedy = sum(1 for r in known
                              if math.floor(SR_VAL[cfg] * r["n_area"]) <= r["greedy_start_n"] + 1)
        att = Counter(r.get("actual_sparrow_attempts") for r in recs)
        fg_rows.append({
            "family": fam, "config_id": cfg, "start_ratio": SR_VAL[cfg], "valid": len(recs),
            "greedy_known": len(known), "final_n_ge_first_guess": reach,
            "final_n_ge_first_guess_rate": r4(reach / len(known)) if known else None,
            "first_guess_set_by_greedy_plus1": guess_le_greedy,
            "attempts_1": att.get(1, 0), "attempts_2": att.get(2, 0), "attempts_3": att.get(3, 0),
            "attempts_none": att.get(None, 0),
            "sum_first_guess": sum(first_guess(SR_VAL[cfg], r["greedy_start_n"], r["n_area"]) for r in known),
            "sum_final_n_known": sum(r["n"] for r in known),
        })
write_csv("first_guess_reach.csv", fg_rows)

# ---------------------------------------------------------------- pseudo-replicate noise floor
# start_ratio only changes the first guess (strip.py:164-165). When two start_ratio configs compute the SAME
# first guess on an input, every remaining solver parameter is identical (same seed), so the difference in n is
# run-to-run noise (time-bounded search, CPU heterogeneity).
noise_pairs = []
for fam in FAMS:
    keys = sorted(k for k in by["G25"] if k[0] == fam)
    for i, a in enumerate(SR_CFGS):
        for b in SR_CFGS[i + 1:]:
            for k in keys:
                ra, rb = by[a].get(k), by[b].get(k)
                if not (ok(ra) and ok(rb)):
                    continue
                ga, gb = ra.get("greedy_start_n"), rb.get("greedy_start_n")
                if ga is None or gb is None:
                    continue
                fa, fb = first_guess(SR_VAL[a], ga, ra["n_area"]), first_guess(SR_VAL[b], gb, rb["n_area"])
                noise_pairs.append({"family": fam, "a": a, "b": b, "input_file": k[1], "n_area": ra["n_area"],
                                    "same_first_guess": fa == fb, "fg_a": fa, "fg_b": fb,
                                    "n_a": ra["n"], "n_b": rb["n"], "delta": rb["n"] - ra["n"],
                                    "same_cpu": ra.get("cpu_model") == rb.get("cpu_model")})


def nbin(x):
    for lo, hi in [(1, 5), (6, 15), (16, 30), (31, 60), (61, 10 ** 9)]:
        if lo <= x <= hi:
            return f"[{lo},{hi if hi < 10 ** 9 else 'inf'}]"
    return "other"


noise_rows = []
for fam in FAMS:
    for same in (True, False):
        for b in ["all"] + ["[1,5]", "[6,15]", "[16,30]", "[31,60]", "[61,inf]"]:
            sel = [p for p in noise_pairs if p["family"] == fam and p["same_first_guess"] == same and
                   (b == "all" or nbin(p["n_area"]) == b)]
            if not sel:
                continue
            ds = np.array([p["delta"] for p in sel], dtype=float)
            noise_rows.append({"family": fam, "same_first_guess": same, "n_area_bin": b, "pairs": len(sel),
                               "nonzero_rate": r4(np.mean(ds != 0)), "mean_abs_delta": r4(np.mean(np.abs(ds))),
                               "sd_delta": r4(np.std(ds, ddof=1)) if len(ds) > 1 else None,
                               "mean_delta": r4(np.mean(ds)),
                               "abs_ge_2_rate": r4(np.mean(np.abs(ds) >= 2)),
                               "max_abs_delta": int(np.max(np.abs(ds)))})
write_csv("noise_floor_pseudo_replicates.csv", noise_rows)

# per S* vs G25: split same / different first guess
split_rows = []
for fam in FAMS:
    for cand in ("S60", "S65", "S70", "S75"):
        for same in (True, False):
            sel = [p for p in noise_pairs if p["family"] == fam and p["a"] == cand and p["b"] == "G25"
                   and p["same_first_guess"] == same]
            d = [-p["delta"] for p in sel]  # cand - G25
            w = sum(1 for x in d if x > 0)
            l = sum(1 for x in d if x < 0)
            lo, hi = bootstrap_ci(d)
            split_rows.append({"family": fam, "candidate": cand, "first_guess_vs_G25": "same" if same else "different",
                               "pairs": len(d), "win": w, "tie": len(d) - w - l, "loss": l, "delta_total_n": sum(d),
                               "boot95_lo": lo, "boot95_hi": hi, "signflip_perm_p": signflip_p(d)})
write_csv("start_ratio_split_by_first_guess.csv", split_rows)

# ---------------------------------------------------------------- stratify by symmetric achievable PR
# stratifier = mean n over the 5 start_ratio configs / n_area (symmetric; avoids regression-to-mean bias of G25-only)
strat_rows = []
for fam in FAMS:
    keys = [k for k in by["G25"] if k[0] == fam and all(ok(by[c].get(k)) for c in SR_CFGS)]
    groups = defaultdict(list)
    for k in keys:
        na = by["G25"][k]["n_area"]
        m = np.mean([by[c][k]["n"] for c in SR_CFGS]) / na
        lab = ("<0.55" if m < 0.55 else "[0.55,0.65)" if m < 0.65 else "[0.65,0.75)" if m < 0.75 else ">=0.75")
        groups[lab].append(k)
    for lab in ["<0.55", "[0.55,0.65)", "[0.65,0.75)", ">=0.75"]:
        ks = groups.get(lab, [])
        row = {"family": fam, "mean_pr_bin": lab, "inputs": len(ks),
               "G25_total_n": sum(by["G25"][k]["n"] for k in ks)}
        for c in ("S60", "S65", "S70", "S75"):
            d = [by[c][k]["n"] - by["G25"][k]["n"] for k in ks]
            row[f"d_{c}"] = sum(d)
            row[f"wtl_{c}"] = f"{sum(x > 0 for x in d)}/{sum(x == 0 for x in d)}/{sum(x < 0 for x in d)}"
        strat_rows.append(row)
write_csv("start_ratio_by_achievable_pr.csv", strat_rows)

# ---------------------------------------------------------------- zero transitions / collapse / concentration (S*)
zt_rows, top_rows, collapse_rows = [], [], []
for fam in FAMS:
    keys = sorted(k for k in by["G25"] if k[0] == fam)
    for cand in ("S60", "S65", "S70", "S75"):
        cats = defaultdict(lambda: [0, 0])
        contrib = []
        coll = defaultdict(lambda: [0, 0])
        for k in keys:
            a, b = by[cand][k], by["G25"][k]
            d = a["n"] - b["n"]
            cat = ("both_pos" if a["n"] > 0 and b["n"] > 0 else "both_zero" if a["n"] == 0 and b["n"] == 0
                   else "G25_0_to_pos" if b["n"] == 0 else "pos_to_0")
            cats[cat][0] += 1
            cats[cat][1] += d
            if b["n"] >= 4 and a["n"] <= 0.5 * b["n"]:
                coll["cand_collapse"][0] += 1
                coll["cand_collapse"][1] += d
            elif a["n"] >= 4 and b["n"] <= 0.5 * a["n"]:
                coll["G25_collapse"][0] += 1
                coll["G25_collapse"][1] += d
            else:
                coll["no_collapse"][0] += 1
                coll["no_collapse"][1] += d
            if d:
                contrib.append((d, k, a, b))
        for cat in ("both_pos", "both_zero", "G25_0_to_pos", "pos_to_0"):
            zt_rows.append({"family": fam, "candidate": cand, "category": cat, "inputs": cats[cat][0],
                            "delta_n": cats[cat][1]})
        for cat in ("no_collapse", "cand_collapse", "G25_collapse"):
            collapse_rows.append({"family": fam, "candidate": cand, "category": cat, "inputs": coll[cat][0],
                                  "delta_n": coll[cat][1]})
        contrib.sort(key=lambda x: -abs(x[0]))
        for d, k, a, b in contrib[:8]:
            top_rows.append({"family": fam, "candidate": cand, "input_file": k[1], "n_area": b["n_area"],
                             "n_G25": b["n"], "n_cand": a["n"], "delta": d,
                             "ST_G25": b.get("supervisor_timeout"), "ST_cand": a.get("supervisor_timeout"),
                             "fb_G25": b.get("fallback_used"), "fb_cand": a.get("fallback_used"),
                             "att_G25": b.get("actual_sparrow_attempts"), "att_cand": a.get("actual_sparrow_attempts"),
                             "cpu_G25": b.get("cpu_model"), "cpu_cand": a.get("cpu_model")})
write_csv("zero_transitions_start_ratio.csv", zt_rows)
write_csv("collapse_start_ratio.csv", collapse_rows)
write_csv("top_contributors_start_ratio.csv", top_rows)

# robust subsets: exclude inputs touched by supervisor timeout / n=0 in either config
robust_rows = []
for fam in FAMS:
    for cand in ("S60", "S65", "S70", "S75"):
        for name, filt in [
            ("all", None),
            ("exclude_any_ST", lambda k, a, b: not a.get("supervisor_timeout") and not b.get("supervisor_timeout")),
            ("both_n_pos", lambda k, a, b: a["n"] > 0 and b["n"] > 0),
            ("same_cpu_model", lambda k, a, b: a.get("cpu_model") == b.get("cpu_model")),
            ("exclude_top5_abs", "top5"),
        ]:
            if filt == "top5":
                d, _ = paired(fam, cand, "G25")
                d = sorted(d, key=lambda x: -abs(x))[5:]
            else:
                d, _ = paired(fam, cand, "G25", filt=filt)
            w = sum(1 for x in d if x > 0)
            l = sum(1 for x in d if x < 0)
            lo, hi = bootstrap_ci(d)
            robust_rows.append({"family": fam, "candidate": cand, "subset": name, "pairs": len(d), "win": w,
                                "tie": len(d) - w - l, "loss": l, "delta_total_n": sum(d), "boot95_lo": lo,
                                "boot95_hi": hi, "signflip_perm_p": signflip_p(d)})
write_csv("robustness_start_ratio.csv", robust_rows)

# ---------------------------------------------------------------- valid_despite_crash cases
crash_rows = []
for cfg in CUM_CFGS:
    for k, r in by[cfg].items():
        if r.get("solver_crashed"):
            row = {"config_id": cfg, "family": k[0], "input_file": k[1], "n_area": r.get("n_area"), "n": r.get("n"),
                   "valid": r.get("valid"), "status": r.get("status"), "exit_code": r.get("exit_code"),
                   "error": r.get("error"), "checker_errors": json.dumps(r.get("checker_errors")),
                   "fallback_used": r.get("fallback_used"), "supervisor_timeout": r.get("supervisor_timeout"),
                   "outer_timeout": r.get("outer_timeout"), "actual_sparrow_attempts": r.get("actual_sparrow_attempts"),
                   "greedy_start_n": r.get("greedy_start_n"), "sparrow_result_n": r.get("sparrow_result_n"),
                   "solver_runtime_s": r4(r.get("solver_runtime_s")), "cpu_model": r.get("cpu_model"),
                   "workflow_run_id": r.get("workflow_run_id")}
            for c in CUM_CFGS:
                o = by[c].get(k)
                row[f"n_{c}"] = o.get("n") if o else None
            crash_rows.append(row)
# also the historical R01 A15 crash
for k, r in r01_by["A15"].items():
    if r.get("solver_crashed"):
        crash_rows.append({"config_id": "A15 (R01 original, re-run clean in R02)", "family": k[0], "input_file": k[1],
                           "n_area": r.get("n_area"), "n": r.get("n"), "valid": r.get("valid"),
                           "status": r.get("status"), "exit_code": r.get("exit_code"), "error": r.get("error"),
                           "checker_errors": json.dumps(r.get("checker_errors")),
                           "fallback_used": r.get("fallback_used"), "supervisor_timeout": r.get("supervisor_timeout"),
                           "outer_timeout": r.get("outer_timeout"),
                           "actual_sparrow_attempts": r.get("actual_sparrow_attempts"),
                           "greedy_start_n": r.get("greedy_start_n"), "sparrow_result_n": r.get("sparrow_result_n"),
                           "solver_runtime_s": r4(r.get("solver_runtime_s")), "cpu_model": r.get("cpu_model"),
                           "workflow_run_id": r.get("workflow_run_id")})
write_csv("valid_despite_crash_cases.csv", crash_rows)
crash_full = {f"{cfg}|{k[1]}": r for cfg in CUM_CFGS for k, r in by[cfg].items() if r.get("solver_crashed")}
(OUT / "valid_despite_crash_records.json").write_text(json.dumps(crash_full, indent=2, ensure_ascii=False),
                                                      encoding="utf-8")

# ---------------------------------------------------------------- oracle (cumulative) and best pairs
oracle_rows = []
for fam in FAMS:
    keys = [k for k in by["G25"] if k[0] == fam and all(ok(by[c].get(k)) for c in CUM_CFGS)]
    for name, cfgs in [("R03 start_ratio (5)", SR_CFGS), ("R01 angle (4)", ("G25", "A45", "A30", "A15")),
                       ("R02 tries@90 (4)", ("G25", "T1", "T2", "T4")), ("cumulative (11)", CUM_CFGS),
                       ("cumulative excl T1,T2 (9)", tuple(c for c in CUM_CFGS if c not in ("T1", "T2")))]:
        tot = {c: sum(by[c][k]["n"] for k in keys) for c in cfgs}
        best = max(tot, key=lambda c: (tot[c], c == "G25"))
        orc = sum(max(by[c][k]["n"] for c in cfgs) for k in keys)
        uniq = Counter()
        for k in keys:
            vals = {c: by[c][k]["n"] for c in cfgs}
            m = max(vals.values())
            w = [c for c, v in vals.items() if v == m]
            if len(w) == 1:
                uniq[w[0]] += 1
        gains = sorted((max(by[c][k]["n"] for c in cfgs) - by[best][k]["n"] for k in keys), reverse=True)
        oracle_rows.append({"family": fam, "set": name, "inputs": len(keys), "best_fixed": best,
                            "best_fixed_total_n": tot[best], "G25_total_n": tot["G25"], "oracle_total_n": orc,
                            "oracle_gain_vs_best": orc - tot[best],
                            "oracle_gain_pct": r4(100 * (orc - tot[best]) / tot[best]),
                            "top6_gain_share": r4(sum(gains[:6]) / max(1, orc - tot[best])),
                            "unique_best": ";".join(f"{c}:{v}" for c, v in uniq.most_common())})
    # best 2-config pairs among non-collapsing configs
    pool = [c for c in CUM_CFGS if c not in ("T1",)]
    pairs = []
    for i, a in enumerate(pool):
        for b in pool[i + 1:]:
            pairs.append((sum(max(by[a][k]["n"], by[b][k]["n"]) for k in keys), a, b))
    pairs.sort(reverse=True)
    for tot2, a, b in pairs[:5]:
        oracle_rows.append({"family": fam, "set": f"pair {a}+{b}", "inputs": len(keys), "best_fixed": None,
                            "best_fixed_total_n": None, "G25_total_n": sum(by["G25"][k]["n"] for k in keys),
                            "oracle_total_n": tot2, "oracle_gain_vs_best": None, "oracle_gain_pct": None,
                            "top6_gain_share": None, "unique_best": None})
write_csv("cumulative_oracle.csv", oracle_rows)

# ---------------------------------------------------------------- convergence across rounds
conv_rows = []
for fam in FAMS:
    g = next(r for r in summary_rows if r["family"] == fam and r["config_id"] == "G25")["total_n"]
    for rnd, cfgs, new_tasks in [("R01", ("G25", "A45", "A30", "A15"), 7300),
                                 ("R02", ("G25", "T1", "T2", "T4"), 5401), ("R03", ("G25", "S60", "S65", "S70", "S75"), 7200)]:
        cand = [r for r in summary_rows if r["family"] == fam and r["config_id"] in cfgs]
        best = max(cand, key=lambda r: r["total_n"])
        bestnonG = max((r for r in cand if r["config_id"] != "G25"), key=lambda r: r["total_n"])
        pr = next(p for p in paired_rows if p["family"] == fam and p["candidate"] == bestnonG["config_id"])
        conv_rows.append({"family": fam, "round": rnd, "new_tasks_executed": new_tasks,
                          "best_candidate_in_round": bestnonG["config_id"], "best_candidate_total_n": bestnonG["total_n"],
                          "G25_total_n": g, "delta_vs_G25": bestnonG["total_n"] - g,
                          "improvement_pct": r4(100 * (bestnonG["total_n"] - g) / g),
                          "boot95": f"[{pr['boot95_lo']:.0f}, {pr['boot95_hi']:.0f}]",
                          "signflip_perm_p": pr["signflip_perm_p"],
                          "round_best_fixed": best["config_id"]})
write_csv("convergence_by_round.csv", conv_rows)

# ---------------------------------------------------------------- runtime by config, same CPU model
rt_rows = []
for fam in FAMS:
    for cand in ("S60", "S65", "S70", "S75"):
        keys = [k for k in by["G25"] if k[0] == fam]
        same = [(by[cand][k]["solver_runtime_s"] - by["G25"][k]["solver_runtime_s"]) for k in keys
                if by[cand][k].get("cpu_model") == by["G25"][k].get("cpu_model")
                and by[cand][k].get("solver_runtime_s") is not None and by["G25"][k].get("solver_runtime_s") is not None]
        allp = [(by[cand][k]["solver_runtime_s"] - by["G25"][k]["solver_runtime_s"]) for k in keys]
        rt_rows.append({"family": fam, "candidate": cand, "pairs_all": len(allp),
                        "mean_delta_runtime_all_s": r4(np.mean(allp)), "pairs_same_cpu": len(same),
                        "mean_delta_runtime_same_cpu_s": r4(np.mean(same)) if same else None,
                        "median_delta_runtime_same_cpu_s": r4(np.median(same)) if same else None})
write_csv("runtime_delta_start_ratio.csv", rt_rows)

# ---------------------------------------------------------------- figures
try:
    import importlib

    matplotlib = importlib.import_module("matplotlib")
    matplotlib.use("Agg")
    plt = importlib.import_module("matplotlib.pyplot")

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, fam in zip(axes, FAMS):
        xs = [SR_VAL[c] for c in SR_CFGS]
        ys = [next(r for r in summary_rows if r["family"] == fam and r["config_id"] == c)["total_n"] for c in SR_CFGS]
        order = np.argsort(xs)
        ax.plot(np.array(xs)[order], np.array(ys)[order], "o-")
        for c in SR_CFGS:
            p = next((p for p in paired_rows if p["family"] == fam and p["candidate"] == c), None)
            y = next(r for r in summary_rows if r["family"] == fam and r["config_id"] == c)["total_n"]
            if p:
                base = y - p["delta_total_n"]
                ax.errorbar(SR_VAL[c], y, yerr=[[p["delta_total_n"] - p["boot95_lo"]], [p["boot95_hi"] - p["delta_total_n"]]],
                            fmt="none", ecolor="gray", capsize=4)
            ax.annotate(c, (SR_VAL[c], y), textcoords="offset points", xytext=(4, 6), fontsize=8)
        ax.set_title(f"{fam}: total_n vs start_ratio (95% paired bootstrap vs G25)")
        ax.set_xlabel("start_ratio")
        ax.set_ylabel("total_n")
    fig.tight_layout()
    fig.savefig(OUT / "start_ratio_total_n_curve.png", dpi=120)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    for ax, fam in zip(axes, FAMS):
        rows = [p for p in paired_rows if p["family"] == fam and p["candidate"] not in ("T1", "T2")]
        labels = [p["candidate"] for p in rows]
        ys = [p["delta_total_n"] for p in rows]
        err = [[p["delta_total_n"] - p["boot95_lo"] for p in rows], [p["boot95_hi"] - p["delta_total_n"] for p in rows]]
        colors = ["tab:blue" if ROUND_OF[c] == "R01" else "tab:orange" if ROUND_OF[c] == "R02" else "tab:green"
                  for c in labels]
        ax.bar(labels, ys, color=colors, yerr=err, capsize=3)
        ax.axhline(0, color="k", lw=0.8)
        ax.set_title(f"{fam}: delta total_n vs G25 (T1/T2 omitted, 95% bootstrap)")
    fig.tight_layout()
    fig.savefig(OUT / "cumulative_delta_vs_G25.png", dpi=120)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4))
    for fam, mk in zip(FAMS, ("o", "s")):
        rows = [r for r in noise_rows if r["family"] == fam and r["n_area_bin"] != "all"]
        for same, ls in ((True, "-"), (False, "--")):
            rr = [r for r in rows if r["same_first_guess"] == same]
            ax.plot([r["n_area_bin"] for r in rr], [r["nonzero_rate"] for r in rr], marker=mk, ls=ls,
                    label=f"{fam} {'same' if same else 'different'} first guess")
    ax.set_ylabel("share of pairs with n_a != n_b")
    ax.set_xlabel("n_area bin")
    ax.set_title("Pseudo-replicate noise floor (start_ratio configs)")
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(OUT / "noise_floor_pseudo_replicates.png", dpi=120)
    plt.close(fig)
    figs = True
except ImportError:
    figs = False

input_hashes_after = {k: sha256(ROOT / k) for k in input_hashes_before}
meta = {"script": "r03_cumulative_supplementary.py", "bootstrap_iters": B_ITERS, "signflip_iters": P_ITERS,
        "rng_seed": 20261217, "figures": figs, "input_hashes_before": input_hashes_before,
        "input_hashes_unchanged": input_hashes_before == input_hashes_after,
        "sources": {"R01": str(R01.relative_to(ROOT)), "R02": str(R02.relative_to(ROOT)),
                    "R03": str(R03.relative_to(ROOT))},
        "notes": ["Cumulative view: R01 configs + G25 + T* taken from R02 artifact (R01 reused, A15 crash re-run clean),"
                  " S* taken from R03 artifact. Records are not double-counted.",
                  "Pseudo-replicates: start_ratio only sets the first guess; equal first guess => identical solver "
                  "parameters, so delta is run-to-run noise.",
                  "Bootstrap / sign tests resample inputs at seed 0 only; they do not replace multi-seed replication."]}
(OUT / "supplementary_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
print(json.dumps({"ok": True, "figures": figs, "hashes_unchanged": meta["input_hashes_unchanged"]}))
