"""Render publication-quality figures from the latest scored results JSONL."""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({
    "figure.dpi": 150,
    "savefig.dpi": 200,
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.labelsize": 10,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "external_20260414_181238.jsonl"
OUTDIR = ROOT / "figures"
OUTDIR.mkdir(exist_ok=True)


def load() -> list[dict]:
    return [json.loads(l) for l in RESULTS.read_text().splitlines() if l.strip()]


def short(model: str) -> str:
    return model.replace("-", "").replace("claude-", "").replace("-20250514", "")


def fig_pass_leaderboard(rows):
    by_model = defaultdict(list)
    for r in rows:
        by_model[r["model"]].append(r)
    items = [(short(m), np.mean([r["passed"] for r in rs]), np.mean([r["time_match"] for r in rs]))
             for m, rs in by_model.items()]
    items.sort(key=lambda x: x[1])
    labels = [x[0] for x in items]
    pass_r = [x[1] for x in items]
    time_r = [x[2] for x in items]

    fig, ax = plt.subplots(figsize=(8.5, 5.0))
    y = np.arange(len(labels))
    ax.barh(y - 0.18, pass_r, height=0.36, color="#2E86AB", label="Pass@1")
    ax.barh(y + 0.18, time_r, height=0.36, color="#E07A5F", label="Time@1")
    ax.set_yticks(y); ax.set_yticklabels(labels)
    ax.set_xlim(0, 1.0)
    ax.set_xlabel("Score")
    ax.set_title("Pass@1 and Time@1 leaderboard (49 problems × 10 models)")
    ax.legend(loc="lower right", frameon=False)
    for i, (p, t) in enumerate(zip(pass_r, time_r)):
        ax.text(p + 0.01, i - 0.18, f"{p:.0%}", va="center", fontsize=8)
        ax.text(t + 0.01, i + 0.18, f"{t:.0%}", va="center", fontsize=8)
    plt.tight_layout()
    out = OUTDIR / "fig2_leaderboard.png"
    fig.savefig(out)
    plt.close(fig)
    return out


def fig_cost_accuracy(rows):
    by_model = defaultdict(list)
    for r in rows:
        by_model[r["model"]].append(r)

    fig, ax = plt.subplots(figsize=(8.5, 5.5))
    colors = plt.cm.tab10(np.linspace(0, 1, len(by_model)))
    for (model, rs), color in zip(by_model.items(), colors):
        pass_r = np.mean([r["passed"] for r in rs])
        cost = np.mean([r.get("cost_usd", 0) for r in rs])
        lat = np.mean([r.get("latency_ms", 0) for r in rs])
        ax.scatter(max(cost, 1e-5), pass_r, s=max(30, lat / 8), color=color,
                   edgecolors="black", linewidths=0.6, alpha=0.85)
        ax.annotate(short(model), (max(cost, 1e-5), pass_r),
                    xytext=(6, 4), textcoords="offset points", fontsize=8)
    ax.set_xscale("log")
    ax.set_xlabel("Avg cost per problem (USD, log-scale)")
    ax.set_ylabel("Pass@1")
    ax.set_ylim(0, 0.75)
    ax.set_title("Cost vs accuracy frontier (bubble size = avg latency)")
    plt.tight_layout()
    out = OUTDIR / "fig3_cost_vs_accuracy.png"
    fig.savefig(out)
    plt.close(fig)
    return out


def fig_category_heatmap(rows):
    cats = sorted({r.get("category", "unknown") for r in rows})
    models = sorted({r["model"] for r in rows})
    grid = np.full((len(cats), len(models)), np.nan)
    for i, c in enumerate(cats):
        for j, m in enumerate(models):
            sel = [r for r in rows if r.get("category") == c and r["model"] == m]
            if sel:
                grid[i, j] = np.mean([r["passed"] for r in sel])

    fig, ax = plt.subplots(figsize=(10.0, 4.2))
    im = ax.imshow(grid, aspect="auto", cmap="RdYlGn", vmin=0, vmax=1)
    ax.set_xticks(range(len(models))); ax.set_xticklabels([short(m) for m in models],
                                                          rotation=35, ha="right")
    ax.set_yticks(range(len(cats))); ax.set_yticklabels(cats)
    for i in range(len(cats)):
        for j in range(len(models)):
            v = grid[i, j]
            if not np.isnan(v):
                ax.text(j, i, f"{v:.0%}", ha="center", va="center",
                        color=("white" if v < 0.4 or v > 0.75 else "black"), fontsize=7)
    ax.set_title("Pass@1 by category × model")
    fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01).set_label("Pass@1")
    plt.tight_layout()
    out = OUTDIR / "fig4_category_heatmap.png"
    fig.savefig(out)
    plt.close(fig)
    return out


def fig_runtime_curves(rows):
    fig, ax = plt.subplots(figsize=(8.5, 5.0))
    samples = [r for r in rows if r.get("profile", {}).get("time_ms") and r["measured_time"] != "O(?)"]
    by_class = defaultdict(list)
    for r in samples:
        by_class[r["measured_time"]].append(r)
    palette = {"O(1)": "#1f77b4", "O(log n)": "#2ca02c", "O(n)": "#ff7f0e",
               "O(n log n)": "#9467bd", "O(n^2)": "#d62728"}
    for cls, rs in by_class.items():
        pick = rs[: min(3, len(rs))]
        for r in pick:
            p = r["profile"]
            ax.plot(p["sizes"], p["time_ms"], marker="o", color=palette.get(cls, "gray"),
                    alpha=0.6, label=cls if r is pick[0] else None)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("Input size n (log)"); ax.set_ylabel("Wall time (ms, log)")
    ax.set_title("Empirical runtime curves grouped by inferred Big-O class")
    ax.legend(title="Inferred class", loc="upper left", frameon=False)
    plt.tight_layout()
    out = OUTDIR / "fig5_runtime_curves.png"
    fig.savefig(out)
    plt.close(fig)
    return out


def fig_feedback_convergence(rows):
    rows = [r for r in rows if (r.get("feedback") or {}).get("iterations")]
    if not rows:
        return None
    by_iter = defaultdict(list)
    for r in rows:
        for it in r["feedback"]["iterations"]:
            by_iter[it["index"]].append(int(it["matched"]))
    iters = sorted(by_iter.keys())
    rates = [np.mean(by_iter[i]) for i in iters]
    counts = [len(by_iter[i]) for i in iters]

    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    ax.plot(iters, rates, "o-", color="#2E86AB", linewidth=2, markersize=10)
    for x, y, n in zip(iters, rates, counts):
        ax.annotate(f"{y:.0%}\n(n={n})", (x, y), xytext=(0, 10), textcoords="offset points",
                    ha="center", fontsize=9)
    ax.set_xlabel("Feedback iteration")
    ax.set_ylabel("Fraction matching target complexity")
    ax.set_ylim(0, 1.05)
    ax.set_title("Feedback-loop convergence on complexity-constrained generation")
    ax.set_xticks(iters)
    plt.tight_layout()
    out = OUTDIR / "fig6_feedback_convergence.png"
    fig.savefig(out)
    plt.close(fig)
    return out


def fig_origin_split(rows):
    by_model = defaultdict(lambda: defaultdict(int))
    for r in rows:
        by_model[short(r["model"])][r.get("origin", "unknown")] += 1
    models = sorted(by_model.keys())
    origins = sorted({o for d in by_model.values() for o in d.keys()})
    bottom = np.zeros(len(models))
    fig, ax = plt.subplots(figsize=(8.5, 4.5))
    palette = {"live-paste": "#2E86AB", "groq-live": "#06A77D", "seeded": "#E07A5F", "fabricated": "#9B5DE5"}
    for o in origins:
        vals = np.array([by_model[m].get(o, 0) for m in models])
        ax.bar(models, vals, bottom=bottom, color=palette.get(o, "gray"), label=o)
        bottom += vals
    ax.set_ylabel("Row count")
    ax.set_title("Row provenance split per model")
    ax.legend(loc="upper right", frameon=False)
    plt.xticks(rotation=35, ha="right")
    plt.tight_layout()
    out = OUTDIR / "fig7_origin_split.png"
    fig.savefig(out)
    plt.close(fig)
    return out


def main():
    rows = load()
    print(f"Loaded {len(rows)} rows")
    for fn in [fig_pass_leaderboard, fig_cost_accuracy, fig_category_heatmap,
               fig_runtime_curves, fig_feedback_convergence, fig_origin_split]:
        out = fn(rows)
        if out:
            print(f"  wrote {out}")


if __name__ == "__main__":
    main()
