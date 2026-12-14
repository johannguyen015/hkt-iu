"""Streamlit app: run the nesting solver, view the cutting plan, check it, compare configs.

uv sync --group app --group ml
uv run streamlit run app/streamlit_app.py
"""

import json
import sys
import time
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import threading  # noqa: E402

from app.render import interactiveSvg, layoutDxf, pieceBounds  # noqa: E402
from nesting_core.checker import check  # noqa: E402
from nesting_core.constants import section  # noqa: E402
from nesting_core.output import _formatNumbers  # noqa: E402
from nesting_core.preprocess import loadProblem  # noqa: E402
from nesting_core.strategies import STRATEGY_MODULES, getStrategy  # noqa: E402

TRAIN_DIR = ROOT / "data" / "raw" / "train"
RESULTS_CSV = ROOT / "results" / "bench_results.csv"
MODES = {
    "Nhanh (tham lam B)": ("greedy_b", {}),
    "Tối ưu (song song A / B / lai)": ("portfolio", {}),
    "Tuỳ chỉnh": None,
}
FABRIC_PRICE_PER_M2 = section("app")["fabric_price_per_m2"]  # VND, only for the savings estimate shown to the user

st.set_page_config(page_title="Xếp sơ đồ cắt vải", layout="wide")
st.title("Xếp sơ đồ cắt vải")
st.info(
    "ℹ️ Sơ đồ do thuật toán và mô hình AI tạo ra (nội dung do AI tạo). Người dùng kiểm tra và có thể bỏ bớt bộ "
    "trước khi xuất; mọi kết quả đều qua bộ kiểm tra hình học trước khi tải về."
)


def runWithProgress(data, strategy, options, seconds):
    """Run the solver in a thread and show a live progress bar (elapsed / time limit)."""
    problem = loadProblem(json.loads(json.dumps(data)))
    box = {}

    def work():
        t0 = time.perf_counter()
        try:
            box["layout"] = getStrategy(strategy).solve(problem, t0 + seconds, **options)
        except Exception as exc:  # shown in the page instead of a KeyError on box["layout"]
            box["error"] = exc
        box["elapsed"] = time.perf_counter() - t0

    thread = threading.Thread(target=work, daemon=True)
    bar = st.progress(0.0, text=f"Đang xếp ({strategy}, tối đa {seconds} s)…")
    t0 = time.perf_counter()
    thread.start()
    while thread.is_alive():
        el = time.perf_counter() - t0
        bar.progress(min(el / seconds, 1.0), text=f"Đang xếp ({strategy}): {el:.0f} / {seconds} s")
        time.sleep(0.25)
    bar.empty()
    if "error" in box:
        raise RuntimeError(f"solver {strategy} failed: {box['error']}") from box["error"]
    layout = box["layout"]
    return {
        "data": data,
        "solution": {"placements": _formatNumbers(layout.toPlacements())},
        "elapsed": box["elapsed"],
        "n_max": problem.n_max,
        "strategy": strategy,
        "winner": layout.stats.get("winner"),
    }


tab_run, tab_compare, tab_bench = st.tabs(["Chạy solver", "So sánh hai lời giải", "Dashboard benchmark"])

with tab_run:
    left, right = st.columns([1, 3])
    with left:
        upload = st.file_uploader("File đề (JSON)", type="json")
        samples = sorted(p.name for p in TRAIN_DIR.glob("set_*.json"))[:200]
        sample = st.selectbox("…hoặc chọn file mẫu", ["(không)"] + samples)
        mode = st.radio("Chế độ", list(MODES))
        if MODES[mode] is None:
            strategy = st.selectbox("Chiến lược", sorted(STRATEGY_MODULES))
            raw_opts = st.text_input("Tuỳ chọn (JSON)", "{}")
            try:
                options = json.loads(raw_opts)
            except json.JSONDecodeError:
                st.error("Tuỳ chọn không phải JSON hợp lệ")
                options = {}
        else:
            strategy, options = MODES[mode]
        seconds = st.slider("Giới hạn thời gian (s)", 5, 110, 30)
        run = st.button("Chạy", type="primary")

    data = None
    if upload is not None:
        data = json.load(upload)
    elif sample != "(không)":
        data = json.loads((TRAIN_DIR / sample).read_text(encoding="utf-8"))

    if run and data is not None:
        st.session_state["result"] = runWithProgress(data, strategy, options, seconds)

    result = st.session_state.get("result")
    with right:
        if result is None:
            st.write("Chọn file đề và bấm **Chạy**.")
        else:
            data = result["data"]
            all_sets = sorted({p["set_id"] for p in result["solution"]["placements"]})
            drop = st.multiselect("Bỏ bớt bộ (chỉnh tay trước khi xuất)", all_sets)
            solution = {"placements": [p for p in result["solution"]["placements"] if p["set_id"] not in drop]}
            report = check(data, solution)
            c1, c2, c3, c4, c5 = st.columns(5)
            c1.metric("Số bộ n", report["n"], help=f"Cận trên n_max = {result['n_max']}")
            c2.metric("n / n_max", f"{report['n'] / max(result['n_max'], 1):.0%}")
            c3.metric("Tỉ lệ dùng vải", f"{report['utilization']:.1%}")
            c4.metric("WA (mm²)", f"{report['WA']:,.0f}")
            c5.metric("Thời gian", f"{result['elapsed']:.1f} s")
            st.caption(
                f"Chiến lược: {result['strategy']}"
                + (f" (thắng: {result['winner']})" if result["winner"] else "")
                + f" · phần vải thừa ≈ {report['WA'] / 1e6 * FABRIC_PRICE_PER_M2:,.0f} đ (ước tính)"
            )
            if report["valid"]:
                st.success("Hợp lệ theo checker nội bộ")
            highlight, focus = (), None
            if not report["valid"]:
                st.error(f"{len(report['errors'])} lỗi checker — chọn một lỗi để zoom tới cặp mảnh vi phạm")
                errs = report["errors"][:200]
                labels = [
                    f"{i}: {e['type']} · bộ {e.get('set_id')} · mảnh {e.get('piece_index')}"
                    + (f" ↔ {e['other_index']}" if "other_index" in e else "")
                    for i, e in enumerate(errs)
                ]
                pick = st.selectbox("Lỗi", ["(không)"] + labels)
                st.dataframe(pd.DataFrame(errs))
                if pick != "(không)":
                    e = errs[int(pick.split(":")[0])]
                    idx = [i for i in (e.get("piece_index"), e.get("other_index")) if isinstance(i, int)]
                    idx = [i for i in idx if 0 <= i < len(solution["placements"])]
                    if idx:
                        boxes = [pieceBounds(data, solution["placements"][i]) for i in idx]
                        highlight = idx
                        focus = (
                            min(b[0] for b in boxes),
                            min(b[1] for b in boxes),
                            max(b[2] for b in boxes),
                            max(b[3] for b in boxes),
                        )
            st.components.v1.html(interactiveSvg(data, solution, highlight, focus), height=420)
            d1, d2 = st.columns(2)
            d1.download_button(
                "Tải JSON nộp", json.dumps(solution), "output.json", "application/json", disabled=not report["valid"]
            )
            d2.download_button("Tải DXF cho xưởng", layoutDxf(data, solution), "layout.dxf", "application/dxf")

with tab_compare:
    st.write("Chạy hai cấu hình trên cùng một đề (ví dụ: không AI và có AI, A và B, bật / tắt một ý 💡).")
    src = st.selectbox("File đề", ["(không)"] + sorted(p.name for p in TRAIN_DIR.glob("set_*.json"))[:200], key="cmp_file")
    cols = st.columns(2)
    configs = []
    for k, col in enumerate(cols):
        with col:
            name = st.selectbox(
                f"Chiến lược {k + 1}", sorted(STRATEGY_MODULES), key=f"cmp_s{k}", index=sorted(STRATEGY_MODULES).index("greedy_b")
            )
            raw = st.text_input(f"Tuỳ chọn {k + 1} (JSON)", "{}", key=f"cmp_o{k}")
            configs.append((name, raw))
    cmp_seconds = st.slider("Giới hạn thời gian mỗi cấu hình (s)", 5, 110, 20, key="cmp_t")
    if st.button("Chạy so sánh") and src != "(không)":
        cmp_data = json.loads((TRAIN_DIR / src).read_text(encoding="utf-8"))
        outs = []
        for name, raw in configs:
            try:
                opts = json.loads(raw)
            except json.JSONDecodeError:
                opts = {}
            outs.append(runWithProgress(cmp_data, name, opts, cmp_seconds))
        st.session_state["compare"] = outs
    for col, out in zip(st.columns(2), st.session_state.get("compare", []), strict=False):
        with col:
            rep = check(out["data"], out["solution"])
            st.metric(f"{out['strategy']}: số bộ n", rep["n"], help=f"n_max = {out['n_max']}")
            st.caption(
                f"Dùng vải {rep['utilization']:.1%} · {out['elapsed']:.1f} s · "
                + ("hợp lệ" if rep["valid"] else f"{len(rep['errors'])} lỗi")
            )
            st.components.v1.html(interactiveSvg(out["data"], out["solution"], height_px=260), height=300)

with tab_bench:
    if RESULTS_CSV.exists():
        df = pd.read_csv(RESULTS_CSV)
        df["config"] = df["strategy"] + " s" + df["strategy_version"].astype(str).str.zfill(3) + " · " + df["tag"].fillna("")
        st.dataframe(
            df[
                [
                    "config",
                    "engine_version",
                    "files",
                    "invalid",
                    "n_mean",
                    "ratio_mean",
                    "time_mean",
                    "time_max",
                    "over_time_limit",
                    "csv",
                ]
            ]
        )
        st.bar_chart(df.set_index("config")["n_mean"])
    else:
        st.write("Chưa có results/bench_results.csv")
