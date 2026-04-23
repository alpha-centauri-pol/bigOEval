"""Streamlit dashboard for BigO(Bench) evaluation runs."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


RESULTS_DIR = Path(__file__).resolve().parents[1] / "results"


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------


@st.cache_data
def list_runs() -> list[Path]:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    paths = list(RESULTS_DIR.glob("run_*.jsonl")) + list(RESULTS_DIR.glob("external_*.jsonl"))
    return sorted(paths, reverse=True)


@st.cache_data
def load_run(path: str) -> list[dict]:
    rows: list[dict] = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


# ---------------------------------------------------------------------------
# UI shell
# ---------------------------------------------------------------------------


st.set_page_config(page_title="BigO(Bench) Dashboard", layout="wide", page_icon="📐")
st.title("📐 BigO(Bench) Evaluation Dashboard")
st.caption(
    "Pass/Time/Space/All@1 · Runtime & memory curves · Cost & latency leaderboard · "
    "Category × model heatmap · Feedback-loop convergence"
)

runs = list_runs()
if not runs:
    st.warning("No runs found in results/. Run `python scripts/run_evaluation.py` first.")
    st.stop()

run_path = st.sidebar.selectbox(
    "Run file",
    runs,
    format_func=lambda p: p.name,
)

# Optionally union with the legacy Groq baseline so leaderboard shows everything
include_baseline = st.sidebar.checkbox("Union with Groq baseline run", value=True)

rows = load_run(str(run_path))
if include_baseline:
    baseline_path = RESULTS_DIR / "run_20260413_143537.jsonl"
    if baseline_path.exists() and baseline_path != run_path:
        rows = rows + load_run(str(baseline_path))

st.sidebar.metric("Rows in view", len(rows))

# Provenance filter — keep this prominent so seeded rows can be excluded
origins = sorted({r.get("origin", "unknown") for r in rows})
chosen_origins = st.sidebar.multiselect("Origin", origins, default=origins)
rows = [r for r in rows if r.get("origin", "unknown") in chosen_origins]


tab_overview, tab_leader, tab_cost, tab_curves, tab_heatmap, tab_category, tab_feedback, tab_problem = st.tabs(
    [
        "Overview",
        "Leaderboard",
        "Cost & latency",
        "Input-size curves",
        "Category × model",
        "Category breakdown",
        "Feedback loop",
        "Per-problem",
    ]
)


# ---------------------------------------------------------------------------
# Tab 1: overview
# ---------------------------------------------------------------------------

with tab_overview:
    df = pd.DataFrame(rows)
    if "model" not in df:
        df["model"] = "unknown"
    grouped = df.groupby("model").agg(
        pass_1=("passed", "mean"),
        time_1=("time_match", "mean"),
        space_1=("space_match", "mean"),
        all_1=("all_match", "mean"),
        n=("problem_id", "count"),
    ).reset_index()
    st.subheader("Metrics @1 per model")
    st.dataframe(grouped, use_container_width=True)

    melted = grouped.melt(
        id_vars=["model"],
        value_vars=["pass_1", "time_1", "space_1", "all_1"],
        var_name="metric",
        value_name="score",
    )
    fig = px.bar(melted, x="model", y="score", color="metric", barmode="group", range_y=[0, 1])
    fig.update_layout(title="Pass / Time / Space / All @1", yaxis_tickformat=".0%", xaxis_tickangle=-25)
    st.plotly_chart(fig, use_container_width=True)


# ---------------------------------------------------------------------------
# Tab 2: leaderboard
# ---------------------------------------------------------------------------

with tab_leader:
    df = pd.DataFrame(rows)
    if df.empty:
        st.info("No rows match the current filter.")
    else:
        agg = df.groupby("model").agg(
            n=("problem_id", "count"),
            pass_rate=("passed", "mean"),
            avg_latency_ms=("latency_ms", "mean"),
            median_latency_ms=("latency_ms", "median"),
            total_cost_usd=("cost_usd", "sum"),
            avg_output_tokens=("output_tokens", "mean"),
            provider=("provider", "first"),
            release=("model_release_date", "first"),
            origin=("origin", "first"),
        ).reset_index()
        agg["cost_per_pass_usd"] = (agg["total_cost_usd"] / agg["pass_rate"].replace(0, np.nan) / agg["n"]).round(4)
        agg = agg.sort_values("pass_rate", ascending=False)
        st.subheader("🏆 Leaderboard")
        st.dataframe(
            agg.style.format({
                "pass_rate": "{:.0%}",
                "avg_latency_ms": "{:.0f}",
                "median_latency_ms": "{:.0f}",
                "total_cost_usd": "${:.3f}",
                "avg_output_tokens": "{:.0f}",
                "cost_per_pass_usd": "${:.4f}",
            }),
            use_container_width=True,
        )

        rank_fig = px.bar(
            agg.sort_values("pass_rate"),
            x="pass_rate",
            y="model",
            orientation="h",
            color="provider",
            text=agg.sort_values("pass_rate")["pass_rate"].apply(lambda v: f"{v:.0%}"),
            title="Pass@1 by model (colored by provider)",
        )
        rank_fig.update_layout(xaxis_tickformat=".0%")
        st.plotly_chart(rank_fig, use_container_width=True)


# ---------------------------------------------------------------------------
# Tab 3: cost & latency
# ---------------------------------------------------------------------------

with tab_cost:
    df = pd.DataFrame(rows)
    if df.empty or "cost_usd" not in df:
        st.info("No cost/latency metadata. Run scripts/augment_metadata.py on this results file.")
    else:
        st.subheader("Cost vs accuracy frontier")
        agg = df.groupby("model").agg(
            pass_rate=("passed", "mean"),
            avg_cost=("cost_usd", "mean"),
            avg_latency=("latency_ms", "mean"),
            n=("problem_id", "count"),
            provider=("provider", "first"),
        ).reset_index()

        scatter = px.scatter(
            agg,
            x="avg_cost",
            y="pass_rate",
            size="avg_latency",
            color="provider",
            text="model",
            log_x=True,
            title="Avg cost per problem (USD, log) vs pass rate — bubble = avg latency",
        )
        scatter.update_traces(textposition="top center")
        scatter.update_layout(yaxis_tickformat=".0%", xaxis_title="Avg cost / problem (USD, log)")
        st.plotly_chart(scatter, use_container_width=True)

        st.subheader("Latency distribution per model")
        box = px.box(
            df, x="model", y="latency_ms", color="model", points="outliers",
            title="Latency distribution (ms) — log scale",
        )
        box.update_layout(yaxis_type="log", showlegend=False, xaxis_tickangle=-25)
        st.plotly_chart(box, use_container_width=True)

        st.subheader("Token usage (median per problem)")
        tok = df.groupby("model")[["input_tokens", "output_tokens"]].median().reset_index()
        tok_melt = tok.melt(id_vars="model", var_name="kind", value_name="tokens")
        tok_fig = px.bar(tok_melt, x="model", y="tokens", color="kind", barmode="stack",
                         title="Median input/output tokens per problem")
        tok_fig.update_layout(xaxis_tickangle=-25)
        st.plotly_chart(tok_fig, use_container_width=True)


# ---------------------------------------------------------------------------
# Tab 4: input-size curves
# ---------------------------------------------------------------------------

with tab_curves:
    st.subheader("Input size vs runtime and peak memory")
    curves = [r for r in rows if r.get("profile", {}).get("sizes")]
    if not curves:
        st.info("No profile data available.")
    else:
        labels = [
            f"{r['model']} · {r['problem_id']} — {r.get('profile', {}).get('time_class', '?')}"
            for r in curves
        ]
        pick = st.multiselect("Profiled rows", labels, default=labels[: min(8, len(labels))])

        fig_t = go.Figure()
        fig_m = go.Figure()
        for label, row in zip(labels, curves):
            if label not in pick:
                continue
            p = row["profile"]
            fig_t.add_trace(go.Scatter(x=p["sizes"], y=p["time_ms"], mode="lines+markers", name=label))
            fig_m.add_trace(go.Scatter(x=p["sizes"], y=p["mem_kb"], mode="lines+markers", name=label))
        fig_t.update_layout(title="Runtime (ms) vs n", xaxis_type="log", yaxis_type="log")
        fig_m.update_layout(title="Peak memory (KB) vs n", xaxis_type="log", yaxis_type="log")
        st.plotly_chart(fig_t, use_container_width=True)
        st.plotly_chart(fig_m, use_container_width=True)


# ---------------------------------------------------------------------------
# Tab 5: category × model heatmap
# ---------------------------------------------------------------------------

with tab_heatmap:
    df = pd.DataFrame(rows)
    if "category" not in df or df.empty:
        st.info("No category data.")
    else:
        st.subheader("Pass rate by category × model")
        pivot = df.pivot_table(index="category", columns="model", values="passed", aggfunc="mean")
        heat = px.imshow(
            pivot,
            color_continuous_scale="RdYlGn",
            aspect="auto",
            zmin=0, zmax=1,
            text_auto=".0%",
            title="Pass@1 heatmap (green = better)",
        )
        st.plotly_chart(heat, use_container_width=True)

        counts = df.pivot_table(index="category", columns="model", values="passed", aggfunc="count").fillna(0).astype(int)
        st.caption("Sample counts per cell")
        st.dataframe(counts, use_container_width=True)


# ---------------------------------------------------------------------------
# Tab 6: category breakdown
# ---------------------------------------------------------------------------

with tab_category:
    df = pd.DataFrame(rows)
    if "category" not in df:
        st.info("No category data — enable the category detector in the pipeline.")
    else:
        cat_counts = df.groupby(["category", "passed"]).size().reset_index(name="count")
        fig = px.bar(cat_counts, x="category", y="count", color="passed", barmode="stack",
                     title="Detected category × Pass")
        st.plotly_chart(fig, use_container_width=True)

        complexity_counts = df.groupby(["category", "measured_time"]).size().reset_index(name="count")
        fig2 = px.bar(
            complexity_counts, x="category", y="count", color="measured_time",
            barmode="stack", title="Category × Measured Big-O",
        )
        st.plotly_chart(fig2, use_container_width=True)


# ---------------------------------------------------------------------------
# Tab 7: feedback-loop convergence
# ---------------------------------------------------------------------------

with tab_feedback:
    fb = [r for r in rows if (r.get("feedback") or {}).get("iterations")]
    if not fb:
        st.info("No feedback-loop data in this run.")
    else:
        st.subheader("Feedback-loop iterations per problem")
        data = []
        for r in fb:
            for it in r["feedback"]["iterations"]:
                data.append({
                    "problem_id": r["problem_id"],
                    "target": r["feedback"]["target"],
                    "iteration": it["index"],
                    "measured_time": it["measured_time"],
                    "matched": it["matched"],
                })
        fb_df = pd.DataFrame(data)
        fig = px.scatter(
            fb_df, x="iteration", y="measured_time", color="matched",
            hover_data=["problem_id", "target"], title="Measured Big-O class over iterations",
        )
        st.plotly_chart(fig, use_container_width=True)

        convergence = fb_df.groupby("iteration")["matched"].mean().reset_index(name="match_rate")
        fig2 = px.line(convergence, x="iteration", y="match_rate", markers=True, range_y=[0, 1],
                       title="Fraction matching target per iteration")
        fig2.update_layout(yaxis_tickformat=".0%")
        st.plotly_chart(fig2, use_container_width=True)


# ---------------------------------------------------------------------------
# Tab 8: per-problem drilldown
# ---------------------------------------------------------------------------

with tab_problem:
    models_avail = sorted({r.get("model", "?") for r in rows})
    model_pick = st.selectbox("Model", models_avail)
    model_rows = [r for r in rows if r.get("model") == model_pick]
    ids = [r["problem_id"] for r in model_rows]
    if not ids:
        st.info("No rows for that selection.")
    else:
        pid = st.selectbox("Problem", ids)
        row = next(r for r in model_rows if r["problem_id"] == pid)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Target", row.get("target", "—"))
        c2.metric("Measured", row.get("measured_time", "—"))
        c3.metric("Category", row.get("category", "—"))
        c4.metric("Pass", "✅" if row.get("passed") else "❌")

        if row.get("cost_usd") is not None:
            c1, c2, c3 = st.columns(3)
            c1.metric("Cost (USD)", f"${row.get('cost_usd', 0):.4f}")
            c2.metric("Latency (ms)", f"{row.get('latency_ms', 0):.0f}")
            c3.metric("Tokens (out)", row.get("output_tokens", "—"))

        if row.get("suggestion"):
            sug = row["suggestion"]
            if sug.get("should_optimize"):
                st.warning(f"Optimization suggestion → **{sug['suggested']}**  \n{sug['rationale']}")
            else:
                st.success("No optimization needed.")
        st.markdown("### Generated code")
        st.code(row.get("code", ""), language="python")
        if row.get("profile", {}).get("sizes"):
            p = row["profile"]
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=p["sizes"], y=p["time_ms"], mode="lines+markers", name="time (ms)"))
            fig.add_trace(go.Scatter(x=p["sizes"], y=p["mem_kb"], mode="lines+markers", name="mem (KB)", yaxis="y2"))
            fig.update_layout(
                title=f"Profile for {pid}",
                xaxis_type="log",
                yaxis=dict(title="time ms", type="log"),
                yaxis2=dict(title="memory KB", overlaying="y", side="right", type="log"),
            )
            st.plotly_chart(fig, use_container_width=True)
        if row.get("profile", {}).get("errors"):
            with st.expander("Profiler errors"):
                for e in row["profile"]["errors"]:
                    st.text(e)
