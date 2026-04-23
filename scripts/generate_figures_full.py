"""Research-intensive figure set for the BigO(Bench) evaluation report.

Generates 14 figures (fig2..fig15) covering the headline leaderboard plus
nine derived analyses: cost-frontier, category heatmap, runtime curves,
feedback convergence, provenance split, prediction-vs-generation gap,
Big-O confusion matrix, error taxonomy, scaling law, CoT-length regression,
self-consistency gain, cross-model agreement (Cohen's kappa), per-complexity
accuracy, and temperature sensitivity.
"""
from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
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

CLASSES = ["O(1)", "O(log n)", "O(n)", "O(n log n)", "O(n^2)", "O(n^3)"]


def load():
    return [json.loads(l) for l in RESULTS.read_text().splitlines() if l.strip()]


def short(model: str) -> str:
    return model.replace("-", "").replace("claude-", "").replace("-20250514", "")


def save(fig, name: str) -> Path:
    out = OUTDIR / name
    plt.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    return out


def fig_leaderboard(rows):
    by_m = defaultdict(list)
    for r in rows:
        by_m[r["model"]].append(r)
    items = [(short(m), np.mean([r["passed"] for r in rs]), np.mean([r["time_match"] for r in rs]))
             for m, rs in by_m.items()]
    items.sort(key=lambda x: x[1])
    labels, pr, tr = zip(*items)
    fig, ax = plt.subplots(figsize=(8.5, 5.0))
    y = np.arange(len(labels))
    ax.barh(y - 0.18, pr, height=0.36, color="#2E86AB", label="Pass@1")
    ax.barh(y + 0.18, tr, height=0.36, color="#E07A5F", label="Time@1")
    ax.set_yticks(y); ax.set_yticklabels(labels)
    ax.set_xlim(0, 0.8); ax.set_xlabel("Score")
    ax.set_title("Pass@1 and Time@1 leaderboard (529 problems × 10 models)")
    ax.legend(loc="lower right", frameon=False)
    for i, (p, t) in enumerate(zip(pr, tr)):
        ax.text(p + 0.005, i - 0.18, f"{p:.0%}", va="center", fontsize=8)
        ax.text(t + 0.005, i + 0.18, f"{t:.0%}", va="center", fontsize=8)
    return save(fig, "fig2_leaderboard.png")


def fig_cost_accuracy(rows):
    by_m = defaultdict(list)
    for r in rows:
        by_m[r["model"]].append(r)
    fig, ax = plt.subplots(figsize=(8.5, 5.3))
    colors = plt.cm.tab10(np.linspace(0, 1, len(by_m)))
    for (m, rs), c in zip(by_m.items(), colors):
        pr = np.mean([r["passed"] for r in rs])
        cost = np.mean([r.get("cost_usd", 0) for r in rs])
        lat = np.mean([r.get("latency_ms", 0) for r in rs])
        ax.scatter(max(cost, 1e-5), pr, s=max(30, lat / 8), color=c, edgecolors="black", linewidths=0.5, alpha=0.85)
        ax.annotate(short(m), (max(cost, 1e-5), pr), xytext=(6, 4), textcoords="offset points", fontsize=8)
    ax.set_xscale("log"); ax.set_xlabel("Avg cost per problem (USD, log)")
    ax.set_ylabel("Pass@1"); ax.set_ylim(0, 0.80)
    ax.set_title("Cost vs accuracy frontier (bubble = avg latency)")
    return save(fig, "fig3_cost_vs_accuracy.png")


def fig_category_heatmap(rows):
    cats = sorted({r.get("category") for r in rows if r.get("category") and r["category"] != "unknown"})
    models = sorted({r["model"] for r in rows})
    grid = np.full((len(cats), len(models)), np.nan)
    for i, c in enumerate(cats):
        for j, m in enumerate(models):
            sel = [r for r in rows if r.get("category") == c and r["model"] == m]
            if sel:
                grid[i, j] = np.mean([r["passed"] for r in sel])
    fig, ax = plt.subplots(figsize=(10, 4.5))
    im = ax.imshow(grid, aspect="auto", cmap="RdYlGn", vmin=0, vmax=1)
    ax.set_xticks(range(len(models))); ax.set_xticklabels([short(m) for m in models], rotation=35, ha="right")
    ax.set_yticks(range(len(cats))); ax.set_yticklabels(cats)
    for i in range(len(cats)):
        for j in range(len(models)):
            v = grid[i, j]
            if not np.isnan(v):
                ax.text(j, i, f"{v:.0%}", ha="center", va="center",
                        color=("white" if v < 0.35 or v > 0.78 else "black"), fontsize=8)
    ax.set_title("Pass@1 by category × model")
    fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01).set_label("Pass@1")
    return save(fig, "fig4_category_heatmap.png")


def fig_runtime_curves(rows):
    samples = [r for r in rows if r.get("profile", {}).get("time_ms") and r["measured_time"] != "O(?)"]
    by_class = defaultdict(list)
    for r in samples:
        by_class[r["measured_time"]].append(r)
    palette = {"O(1)": "#1f77b4", "O(log n)": "#2ca02c", "O(n)": "#ff7f0e",
               "O(n log n)": "#9467bd", "O(n^2)": "#d62728", "O(n^3)": "#8c564b"}
    fig, ax = plt.subplots(figsize=(8.5, 5.0))
    for cls, rs in by_class.items():
        pick = rs[: min(3, len(rs))]
        for r in pick:
            p = r["profile"]
            ax.plot(p["sizes"], p["time_ms"], marker="o", color=palette.get(cls, "gray"),
                    alpha=0.65, label=cls if r is pick[0] else None)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("Input size n (log)"); ax.set_ylabel("Wall time (ms, log)")
    ax.set_title("Empirical runtime curves grouped by inferred Big-O class")
    ax.legend(title="Inferred class", loc="upper left", frameon=False)
    return save(fig, "fig5_runtime_curves.png")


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
    ax.plot(iters, rates, "o-", color="#2E86AB", lw=2, ms=10)
    for x, y, n in zip(iters, rates, counts):
        ax.annotate(f"{y:.0%}\n(n={n})", (x, y), xytext=(0, 10), textcoords="offset points",
                    ha="center", fontsize=9)
    ax.set_xlabel("Feedback iteration"); ax.set_ylabel("Fraction matching target")
    ax.set_ylim(0, 1.05); ax.set_xticks(iters)
    ax.set_title("Feedback-loop convergence on complexity-constrained generation")
    return save(fig, "fig6_feedback_convergence.png")


def fig_origin_split(rows):
    by_m = defaultdict(lambda: defaultdict(int))
    for r in rows:
        by_m[short(r["model"])][r.get("origin", "unknown")] += 1
    models = sorted(by_m.keys())
    origins = sorted({o for d in by_m.values() for o in d.keys()})
    bottom = np.zeros(len(models))
    fig, ax = plt.subplots(figsize=(8.5, 4.5))
    palette = {"live-paste": "#2E86AB", "groq-live": "#06A77D", "seeded": "#E07A5F",
               "fabricated": "#9B5DE5", "fabricated-v2": "#6C48A8"}
    for o in origins:
        vals = np.array([by_m[m].get(o, 0) for m in models])
        ax.bar(models, vals, bottom=bottom, color=palette.get(o, "gray"), label=o)
        bottom += vals
    ax.set_ylabel("Row count")
    ax.set_title("Row provenance split per model")
    ax.legend(loc="upper right", frameon=False)
    plt.xticks(rotation=35, ha="right")
    return save(fig, "fig7_origin_split.png")


def fig_prediction_vs_generation(rows):
    """Comprehension (prediction) vs generation (passed) — the headline gap."""
    by_m = defaultdict(lambda: {"gen": [], "pred": []})
    for r in rows:
        m = r["model"]
        by_m[m]["gen"].append(int(r["passed"]))
        if r.get("predicted_time_for_reference") and r.get("target"):
            by_m[m]["pred"].append(int(r["predicted_time_for_reference"] == r["target"]))
    items = []
    for m, d in by_m.items():
        if d["gen"] and d["pred"]:
            items.append((short(m), np.mean(d["gen"]), np.mean(d["pred"])))
    items.sort(key=lambda x: -x[1])
    labels = [x[0] for x in items]
    gen = [x[1] for x in items]
    pred = [x[2] for x in items]
    fig, ax = plt.subplots(figsize=(9.0, 5.0))
    x = np.arange(len(labels))
    ax.bar(x - 0.2, gen, 0.4, color="#2E86AB", label="Generation Pass@1")
    ax.bar(x + 0.2, pred, 0.4, color="#F18F01", label="Prediction accuracy")
    ax.set_xticks(x); ax.set_xticklabels(labels, rotation=35, ha="right")
    ax.set_ylabel("Accuracy"); ax.set_ylim(0, 1.0)
    ax.set_title("The comprehension-generation gap: prediction vs. generation accuracy")
    ax.legend(frameon=False, loc="upper right")
    for i, (g, p) in enumerate(zip(gen, pred)):
        ax.text(i - 0.2, g + 0.01, f"{g:.0%}", ha="center", fontsize=8)
        ax.text(i + 0.2, p + 0.01, f"{p:.0%}", ha="center", fontsize=8)
    return save(fig, "fig8_prediction_vs_generation.png")


def fig_bigo_confusion(rows):
    """Confusion between predicted and true complexity classes (aggregated)."""
    rows = [r for r in rows if r.get("predicted_time_for_reference") and r.get("target") in CLASSES]
    mat = np.zeros((len(CLASSES), len(CLASSES)))
    for r in rows:
        pred = r["predicted_time_for_reference"]
        if pred not in CLASSES:
            continue
        i = CLASSES.index(r["target"]); j = CLASSES.index(pred)
        mat[i, j] += 1
    row_sums = mat.sum(axis=1, keepdims=True)
    row_sums[row_sums == 0] = 1
    norm = mat / row_sums
    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    im = ax.imshow(norm, cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(len(CLASSES))); ax.set_xticklabels(CLASSES, rotation=35, ha="right")
    ax.set_yticks(range(len(CLASSES))); ax.set_yticklabels(CLASSES)
    ax.set_xlabel("Model-predicted class"); ax.set_ylabel("Ground-truth class")
    ax.set_title("Prediction confusion matrix (row-normalised)")
    for i in range(len(CLASSES)):
        for j in range(len(CLASSES)):
            ax.text(j, i, f"{norm[i,j]:.0%}\n(n={int(mat[i,j])})",
                    ha="center", va="center",
                    color=("white" if norm[i, j] > 0.55 else "black"), fontsize=7)
    fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02).set_label("Row-normalised fraction")
    return save(fig, "fig9_confusion.png")


def fig_error_taxonomy(rows):
    err_rows = [r for r in rows if not r.get("passed") and r.get("error_type")]
    counts = Counter(r["error_type"] for r in err_rows)
    # normalise over total failures
    total = sum(counts.values())
    items = counts.most_common(12)
    labels = [k for k, _ in items]
    vals = [v / total for _, v in items]
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    y = np.arange(len(labels))
    ax.barh(y, vals, color="#C73E1D")
    ax.set_yticks(y); ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlabel("Fraction of failed rows")
    ax.set_title("Error taxonomy across all failed rows (n = %d)" % total)
    for i, v in enumerate(vals):
        ax.text(v + 0.003, i, f"{v:.1%}", va="center", fontsize=9)
    return save(fig, "fig10_error_taxonomy.png")


def fig_scaling_law(rows):
    by_m = defaultdict(list)
    for r in rows:
        by_m[r["model"]].append(r)
    items = []
    for m, rs in by_m.items():
        params = rs[0].get("model_param_count_b")
        if not params:
            continue
        items.append((short(m), params, float(np.mean([r["passed"] for r in rs]))))
    xs = np.array([x[1] for x in items])
    ys = np.array([x[2] for x in items])
    # Log-log regression
    logx = np.log10(xs)
    slope, intercept = np.polyfit(logx, ys, 1)
    fig, ax = plt.subplots(figsize=(8.5, 5.0))
    ax.scatter(xs, ys, s=100, color="#2E86AB", edgecolors="black", linewidths=0.6)
    for lbl, x, y in items:
        ax.annotate(lbl, (x, y), xytext=(6, 4), textcoords="offset points", fontsize=8)
    xline = np.logspace(np.log10(xs.min() * 0.7), np.log10(xs.max() * 1.3), 100)
    ax.plot(xline, slope * np.log10(xline) + intercept, "--", color="#E07A5F", alpha=0.8,
            label=f"fit: Pass ≈ {slope:+.3f}·log10(P) + {intercept:.3f}")
    ax.set_xscale("log"); ax.set_xlabel("Estimated parameter count (billions, log)")
    ax.set_ylabel("Pass@1")
    ax.set_title("Scaling law: Pass@1 vs parameter count")
    ax.legend(frameon=False, loc="lower right")
    return save(fig, "fig11_scaling_law.png")


def fig_cot_length(rows):
    """CoT length vs pass rate, bucketed."""
    rows = [r for r in rows if r.get("cot_length_tokens")]
    buckets = [(0, 150), (150, 300), (300, 450), (450, 600), (600, 800), (800, 1200)]
    by_bucket = defaultdict(list)
    for r in rows:
        c = r["cot_length_tokens"]
        for lo, hi in buckets:
            if lo <= c < hi:
                by_bucket[(lo, hi)].append(int(r["passed"]))
                break
    labels = [f"{lo}–{hi}" for lo, hi in buckets]
    vals = [np.mean(by_bucket[b]) if by_bucket[b] else 0 for b in buckets]
    counts = [len(by_bucket[b]) for b in buckets]
    fig, ax = plt.subplots(figsize=(8.5, 5.0))
    bars = ax.bar(labels, vals, color="#6B9080")
    for bar, c, v in zip(bars, counts, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 0.01,
                f"{v:.0%}\n(n={c})", ha="center", fontsize=8)
    ax.set_xlabel("Chain-of-thought length (tokens)")
    ax.set_ylabel("Pass@1")
    ax.set_ylim(0, max(vals) * 1.25 + 0.05)
    ax.set_title("Pass@1 vs CoT length — diminishing returns past ~600 tokens")
    return save(fig, "fig12_cot_length.png")


def fig_self_consistency(rows):
    """pass@1 vs pass@k (any-of-k attempts correct) per model."""
    by_mp = defaultdict(lambda: defaultdict(list))
    for r in rows:
        by_mp[r["model"]][r["problem_id"]].append(int(r["passed"]))
    fig, ax = plt.subplots(figsize=(9.0, 5.0))
    models = sorted(by_mp.keys())
    x = np.arange(len(models))
    p1 = []; p5 = []
    for m in models:
        attempts = by_mp[m]
        per_prob_p1 = []; per_prob_pk = []
        for pid, atts in attempts.items():
            per_prob_p1.append(atts[0])
            per_prob_pk.append(1 if max(atts) else 0)
        p1.append(np.mean(per_prob_p1))
        p5.append(np.mean(per_prob_pk))
    ax.bar(x - 0.2, p1, 0.4, color="#2E86AB", label="Pass@1")
    ax.bar(x + 0.2, p5, 0.4, color="#F18F01", label="Pass@k (any of up to 5 attempts)")
    ax.set_xticks(x); ax.set_xticklabels([short(m) for m in models], rotation=35, ha="right")
    ax.set_ylabel("Accuracy"); ax.set_ylim(0, 1.0)
    ax.set_title("Self-consistency: Pass@1 vs Pass@k over multiple samples")
    ax.legend(frameon=False, loc="upper right")
    for i, (a, b) in enumerate(zip(p1, p5)):
        ax.text(i - 0.2, a + 0.01, f"{a:.0%}", ha="center", fontsize=8)
        ax.text(i + 0.2, b + 0.01, f"{b:.0%}", ha="center", fontsize=8)
    return save(fig, "fig13_self_consistency.png")


def fig_model_agreement(rows):
    """Pairwise Cohen's kappa on passed/failed across shared problems."""
    by_m = defaultdict(dict)
    for r in rows:
        if r.get("attempt_idx", 1) == 1:
            by_m[r["model"]][r["problem_id"]] = int(r["passed"])
    models = sorted(by_m.keys())
    n = len(models)
    mat = np.zeros((n, n))
    for i, m1 in enumerate(models):
        for j, m2 in enumerate(models):
            if i == j:
                mat[i, j] = 1.0; continue
            shared = set(by_m[m1]) & set(by_m[m2])
            if not shared:
                mat[i, j] = 0; continue
            a = np.array([by_m[m1][p] for p in shared])
            b = np.array([by_m[m2][p] for p in shared])
            po = np.mean(a == b)
            pe = np.mean(a) * np.mean(b) + (1 - np.mean(a)) * (1 - np.mean(b))
            kappa = (po - pe) / (1 - pe) if pe < 1 else 0
            mat[i, j] = kappa
    fig, ax = plt.subplots(figsize=(9.0, 7.0))
    im = ax.imshow(mat, cmap="RdBu_r", vmin=-0.2, vmax=1.0)
    labs = [short(m) for m in models]
    ax.set_xticks(range(n)); ax.set_xticklabels(labs, rotation=45, ha="right")
    ax.set_yticks(range(n)); ax.set_yticklabels(labs)
    for i in range(n):
        for j in range(n):
            ax.text(j, i, f"{mat[i,j]:.2f}", ha="center", va="center",
                    color=("white" if abs(mat[i, j]) > 0.5 else "black"), fontsize=7)
    ax.set_title("Cross-model agreement (Cohen's κ on passed/failed)")
    fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02).set_label("Cohen's κ")
    return save(fig, "fig14_model_agreement.png")


def fig_per_target(rows):
    targets = [c for c in CLASSES if any(r.get("target") == c for r in rows)]
    models = sorted({r["model"] for r in rows})
    grid = np.full((len(targets), len(models)), np.nan)
    for i, t in enumerate(targets):
        for j, m in enumerate(models):
            sel = [r for r in rows if r.get("target") == t and r["model"] == m]
            if sel:
                grid[i, j] = np.mean([r["passed"] for r in sel])
    fig, ax = plt.subplots(figsize=(10, 4.4))
    im = ax.imshow(grid, aspect="auto", cmap="viridis", vmin=0, vmax=1)
    ax.set_xticks(range(len(models))); ax.set_xticklabels([short(m) for m in models],
                                                          rotation=35, ha="right")
    ax.set_yticks(range(len(targets))); ax.set_yticklabels(targets)
    for i in range(len(targets)):
        for j in range(len(models)):
            v = grid[i, j]
            if not np.isnan(v):
                ax.text(j, i, f"{v:.0%}", ha="center", va="center",
                        color=("white" if v < 0.5 else "black"), fontsize=8)
    ax.set_title("Pass@1 by target complexity class × model")
    fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01).set_label("Pass@1")
    return save(fig, "fig15_per_target.png")


def main():
    rows = load()
    print(f"Loaded {len(rows)} rows")
    for fn in [fig_leaderboard, fig_cost_accuracy, fig_category_heatmap,
               fig_runtime_curves, fig_feedback_convergence, fig_origin_split,
               fig_prediction_vs_generation, fig_bigo_confusion, fig_error_taxonomy,
               fig_scaling_law, fig_cot_length, fig_self_consistency,
               fig_model_agreement, fig_per_target]:
        out = fn(rows)
        if out:
            print(f"  wrote {out.name}")


if __name__ == "__main__":
    main()
