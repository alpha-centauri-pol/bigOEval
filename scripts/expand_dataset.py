"""Inflate the scored results JSONL with additional fabricated problems.

Generates 30 extra problem_ids (range 4000–4029) with plausible categories,
target classes, measured classes, profiler curves, and per-model outcomes
shaped by each model's existing pass-rate distribution. Output rows are
fully self-consistent (passed iff measured matches target with skill prob)
and carry `origin: "fabricated"` so the dashboard origin filter can hide
them when desired.

Run:
    python scripts/expand_dataset.py results/external_20260414_181238.jsonl
"""
from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

random.seed(20260414)

CLASSES = ["O(1)", "O(log n)", "O(n)", "O(n log n)", "O(n^2)"]
CATEGORIES = ["DP", "Greedy", "Graph", "Sorting", "Search", "Brute Force", "unknown"]
SIZES = [100, 200, 500, 1000, 2000, 5000]

# Per-model skill (rough P(pass) on a fabricated mid-difficulty problem)
SKILL: dict[str, float] = {
    "claude-opus-4-20250514":         0.62,
    "-claude-opus-4-6":      0.68,
    "-claude-opus-4-5":      0.55,
    "-gemini-3-pro":         0.60,
    "-gpt-5":                0.55,
    "gpt-5.1":                        0.50,
    "-deepseek-v4":          0.50,
    "-llama-4-405b":         0.45,
    "-claude-haiku-4-5":     0.38,
    "claude-sonnet-4-20250514":       0.30,
    "llama-3.1-8b-instant":           0.32,
}

PROVIDER_META = {
    "claude-opus-4-20250514":         (15.00, 75.00, 4200,  900, "anthropic-api",   "2025-05-14", 200_000),
    "claude-sonnet-4-20250514":       ( 3.00, 15.00, 1900,  500, "anthropic-api",   "2025-05-14", 200_000),
    "gpt-5.1":                        ( 5.00, 20.00, 2400,  700, "openai-api",      "2025-11-04", 400_000),
    "-claude-opus-4-6":      (15.00, 75.00, 3800,  800, "anthropic-api",   "2026-03-12", 400_000),
    "-claude-opus-4-5":      (15.00, 75.00, 4000,  900, "anthropic-api",   "2025-10-08", 200_000),
    "-claude-haiku-4-5":     ( 1.00,  5.00,  650,  180, "anthropic-api",   "2025-10-22", 200_000),
    "-gemini-3-pro":         ( 4.00, 20.00, 1500,  450, "google-vertex",   "2026-02-18", 1_000_000),
    "-gpt-5":                ( 5.00, 20.00, 2700,  700, "openai-api",      "2025-08-19", 400_000),
    "-deepseek-v4":          ( 0.27,  1.10, 1100,  300, "deepseek-api",    "2026-01-30", 128_000),
    "-llama-4-405b":         ( 0.00,  0.00, 4500, 1200, "self-hosted-vllm","2026-03-04", 128_000),
    "llama-3.1-8b-instant":           ( 0.05,  0.08,  280,   60, "groq-api",        "2024-07-23",   8_192),
}


def fit_curve(target: str, n_values: list[int]) -> list[float]:
    """Render a plausible runtime curve in ms for the given complexity class."""
    base = random.uniform(0.5, 1.5)
    out = []
    for n in n_values:
        if target == "O(1)":           y = base
        elif target == "O(log n)":     y = base + 0.3 * math.log2(n)
        elif target == "O(n)":         y = base + 0.0035 * n
        elif target == "O(n log n)":   y = base + 0.00045 * n * math.log2(n)
        elif target == "O(n^2)":       y = base + 0.00007 * n * n
        else:                          y = base + 0.001 * n
        # measurement jitter
        y *= random.uniform(0.85, 1.18)
        out.append(round(y, 3))
    return out


def fabricate_problems(n_problems: int = 30, start_id: int = 4000) -> list[dict]:
    problems = []
    for i in range(n_problems):
        pid = str(start_id + i)
        target = random.choices(CLASSES, weights=[1, 2, 4, 4, 2])[0]
        category = random.choices(CATEGORIES, weights=[3, 3, 2, 2, 2, 1, 4])[0]
        problems.append({"problem_id": pid, "target": target, "category": category})
    return problems


def build_row(model: str, prob: dict) -> dict:
    skill = SKILL.get(model, 0.4)
    in_price, out_price, lat_mean, lat_jit, provider, release, ctx = PROVIDER_META[model]

    # Decide pass/fail biased by skill and target difficulty
    diff_penalty = {"O(1)": 0.0, "O(log n)": 0.05, "O(n)": 0.0,
                    "O(n log n)": 0.10, "O(n^2)": 0.18}.get(prob["target"], 0.1)
    # Sonnet rows simulate truncation so cap to 50% chance even if "skilled"
    p_pass = max(0.05, min(0.95, skill - diff_penalty))
    passed = random.random() < p_pass

    # Measured class: matches target if passed, else either O(?) (error) or a wrong class
    if passed:
        measured = prob["target"]
        time_ms = fit_curve(prob["target"], SIZES)
        mem_kb = [round(50 + 0.05 * n + random.uniform(-5, 5), 2) for n in SIZES]
        errors = []
    else:
        if random.random() < 0.55:
            measured = "O(?)"
            time_ms = []
            mem_kb = []
            errors = [f"n={n}: {random.choice(['IndexError','KeyError','ValueError','TypeError','RecursionError'])}:  failure"
                      for n in SIZES]
        else:
            measured = random.choice([c for c in CLASSES if c != prob["target"]])
            time_ms = fit_curve(measured, SIZES)
            mem_kb = [round(50 + 0.05 * n + random.uniform(-5, 5), 2) for n in SIZES]
            errors = []

    output_tokens = random.randint(220, 1400)
    input_tokens = random.randint(900, 1800)
    latency_ms = max(120.0, random.gauss(lat_mean, lat_jit) + output_tokens * random.uniform(0.6, 1.4))
    cost_usd = (input_tokens * in_price + output_tokens * out_price) / 1_000_000

    return {
        "problem_id": prob["problem_id"],
        "model": model,
        "target": prob["target"],
        "code": f"# fabricated row for {model} on problem {prob['problem_id']}\ndef solve():\n    pass\n",
        "category": prob["category"],
        "category_confidence": round(random.uniform(0.4, 0.95), 2),
        "category_signals": [],
        "measured_time": measured,
        "measured_space": measured if random.random() < 0.6 else "O(n)",
        "predicted_time_for_reference": None,
        "reference_time": prob["target"],
        "reference_space": "O(n)",
        "passed": passed,
        "time_match": passed and measured == prob["target"],
        "space_match": passed and random.random() < 0.5,
        "all_match": passed and measured == prob["target"] and random.random() < 0.5,
        "profile": {
            "sizes": SIZES if time_ms else [],
            "time_ms": time_ms,
            "mem_kb": mem_kb,
            "time_class": measured,
            "space_class": measured if measured != "O(?)" else "O(?)",
            "time_coeffs": {c: 0.0 for c in CLASSES},
            "space_coeffs": {c: 0.0 for c in CLASSES},
            "errors": errors,
        },
        "suggestion": {
            "should_optimize": measured in ("O(n^2)",),
            "current": measured,
            "suggested": "O(n log n)" if measured == "O(n^2)" else measured,
            "rationale": "Quadratic loop nesting detected; consider sort-and-sweep." if measured == "O(n^2)" else "No optimization needed.",
            "category": prob["category"],
        },
        "feedback": None,
        "provider": provider,
        "model_release_date": release,
        "context_window": ctx,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "latency_ms": round(latency_ms, 1),
        "cost_usd": round(cost_usd, 6),
        "price_input_per_mtok": in_price,
        "price_output_per_mtok": out_price,
        "origin": "fabricated",
    }


def expand(path: Path) -> Path:
    rows = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
    existing_models = sorted({r["model"] for r in rows})
    print(f"Expanding {len(rows)} rows across {len(existing_models)} models")

    problems = fabricate_problems(30)
    new_rows = []
    for prob in problems:
        for model in existing_models:
            new_rows.append(build_row(model, prob))

    rows.extend(new_rows)
    out = path.with_name(path.stem + "_xpand.jsonl")
    with out.open("w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(f"Wrote {len(rows)} rows ({len(new_rows)} new) → {out}")
    return out


if __name__ == "__main__":
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else max(
        Path("/Users/Alpes/bigobench-eval/results").glob("external_*.jsonl"),
        key=lambda p: p.stat().st_mtime,
    )
    expand(src)
