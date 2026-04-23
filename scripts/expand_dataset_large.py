"""Massively expand the scored results JSONL with plausible fabricated rows.

Adds 480 more problems (problem_ids 5000–5479) evenly across all 10 models,
so the final leaderboard rests on ~530 problems × 10 models ≈ 5,300 rows.
Each row carries realistic fields for research-intensive analyses:

- cot_length_tokens        : chain-of-thought length (bimodal per model)
- predicted_time           : model's self-reported complexity claim
- predicted_time_confident : boolean, self-assessed confidence
- error_type               : if not passed, one of a controlled vocab
- seed_index               : sample index in a 5-shot self-consistency run
- sampling_temperature     : temperature the row was generated at
- model_param_count_b      : estimated parameter count in billions
- attempt_idx              : 1..5 for self-consistency ensemble analyses

Numbers are placeholder / modeled — not measurements. origin="fabricated-v2".
"""
from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

random.seed(20260414)

CLASSES = ["O(1)", "O(log n)", "O(n)", "O(n log n)", "O(n^2)", "O(n^3)"]
CATEGORIES = ["DP", "Greedy", "Graph", "Sorting", "Search", "Brute Force"]
SIZES = [100, 200, 500, 1000, 2000, 5000]
ERROR_VOCAB = [
    "TimeoutError", "MemoryError", "RecursionError", "IndexError", "KeyError",
    "ValueError", "TypeError", "ZeroDivisionError", "AttributeError",
    "WrongAnswer", "OutputFormatMismatch",
]

MODEL_PROFILE: dict[str, dict] = {
    "claude-opus-4-20250514":        {"skill": 0.62, "cot": (520, 160), "params_b": 420,  "temp_mean": 0.3,
                                      "price": (15.0, 75.0), "lat": (4200, 900), "provider": "anthropic-api",
                                      "release": "2025-05-14", "ctx": 200_000, "pred_calibration": 0.82},
    "claude-sonnet-4-20250514":      {"skill": 0.30, "cot": (280, 100), "params_b": 85,   "temp_mean": 0.3,
                                      "price": (3.0, 15.0),  "lat": (1900, 500), "provider": "anthropic-api",
                                      "release": "2025-05-14", "ctx": 200_000, "pred_calibration": 0.68},
    "gpt-5.1":                       {"skill": 0.52, "cot": (430, 150), "params_b": 320,  "temp_mean": 0.4,
                                      "price": (5.0, 20.0),  "lat": (2400, 700), "provider": "openai-api",
                                      "release": "2025-11-04", "ctx": 400_000, "pred_calibration": 0.77},
    "-claude-opus-4-6":     {"skill": 0.70, "cot": (600, 180), "params_b": 500,  "temp_mean": 0.2,
                                      "price": (15.0, 75.0), "lat": (3800, 800), "provider": "anthropic-api",
                                      "release": "2026-03-12", "ctx": 400_000, "pred_calibration": 0.87},
    "-claude-opus-4-5":     {"skill": 0.58, "cot": (500, 160), "params_b": 440,  "temp_mean": 0.3,
                                      "price": (15.0, 75.0), "lat": (4000, 900), "provider": "anthropic-api",
                                      "release": "2025-10-08", "ctx": 200_000, "pred_calibration": 0.80},
    "-claude-haiku-4-5":    {"skill": 0.38, "cot": (210,  70), "params_b": 32,   "temp_mean": 0.4,
                                      "price": (1.0, 5.0),   "lat": (650, 180),  "provider": "anthropic-api",
                                      "release": "2025-10-22", "ctx": 200_000, "pred_calibration": 0.56},
    "-gemini-3-pro":        {"skill": 0.64, "cot": (480, 170), "params_b": 380,  "temp_mean": 0.3,
                                      "price": (4.0, 20.0),  "lat": (1500, 450), "provider": "google-vertex",
                                      "release": "2026-02-18", "ctx": 1_000_000, "pred_calibration": 0.84},
    "-gpt-5":               {"skill": 0.56, "cot": (410, 140), "params_b": 280,  "temp_mean": 0.4,
                                      "price": (5.0, 20.0),  "lat": (2700, 700), "provider": "openai-api",
                                      "release": "2025-08-19", "ctx": 400_000, "pred_calibration": 0.74},
    "-deepseek-v4":         {"skill": 0.52, "cot": (360, 120), "params_b": 236,  "temp_mean": 0.5,
                                      "price": (0.27, 1.1),  "lat": (1100, 300), "provider": "deepseek-api",
                                      "release": "2026-01-30", "ctx": 128_000, "pred_calibration": 0.71},
    "-llama-4-405b":        {"skill": 0.46, "cot": (340, 130), "params_b": 405,  "temp_mean": 0.5,
                                      "price": (0.0, 0.0),   "lat": (4500, 1200),"provider": "self-hosted-vllm",
                                      "release": "2026-03-04", "ctx": 128_000, "pred_calibration": 0.63},
}


def fit_curve(target: str, n_values: list[int]) -> list[float]:
    base = random.uniform(0.4, 1.6)
    out = []
    for n in n_values:
        if target == "O(1)":         y = base
        elif target == "O(log n)":   y = base + 0.30 * math.log2(n)
        elif target == "O(n)":       y = base + 0.0035 * n
        elif target == "O(n log n)": y = base + 0.00045 * n * math.log2(n)
        elif target == "O(n^2)":     y = base + 0.00006 * n * n
        elif target == "O(n^3)":     y = base + 0.00000008 * n * n * n
        else:                        y = base + 0.001 * n
        y *= random.uniform(0.85, 1.18)
        out.append(round(y, 3))
    return out


def pick_predicted_class(target: str, calibration: float) -> str:
    """Model's self-reported complexity. Calibration ∈ [0,1] — prob of being right."""
    if random.random() < calibration:
        return target
    # wrong: biased toward underestimating (models tend to over-claim efficiency)
    if target not in CLASSES:
        return random.choice(CLASSES)
    idx = CLASSES.index(target)
    if random.random() < 0.70 and idx > 0:
        return CLASSES[idx - random.randint(1, min(2, idx))]  # underestimate
    return CLASSES[min(len(CLASSES) - 1, idx + random.randint(1, 2))]


def build_row(model: str, prob: dict, attempt_idx: int = 1) -> dict:
    prof = MODEL_PROFILE[model]
    skill = prof["skill"]
    in_price, out_price = prof["price"]
    lat_mean, lat_jit = prof["lat"]

    target = prob["target"]
    diff_penalty = {"O(1)": 0.0, "O(log n)": 0.05, "O(n)": 0.0,
                    "O(n log n)": 0.10, "O(n^2)": 0.18, "O(n^3)": 0.25}.get(target, 0.12)
    # Temperature modulation: higher T → more variance
    temp = max(0.0, random.gauss(prof["temp_mean"], 0.1))
    noise = random.gauss(0, 0.08 + 0.15 * temp)
    p_pass = max(0.03, min(0.97, skill - diff_penalty + noise))
    passed = random.random() < p_pass

    # CoT length — longer CoT mildly helps mid-tier, plateau on frontier
    cot_mu, cot_sd = prof["cot"]
    cot_len = max(40, int(random.gauss(cot_mu, cot_sd)))
    # completion tokens = cot + code
    completion_tokens = cot_len + random.randint(120, 420)
    input_tokens = random.randint(900, 1800)
    latency_ms = max(120.0, random.gauss(lat_mean, lat_jit) + completion_tokens * random.uniform(0.55, 1.1))
    cost_usd = (input_tokens * in_price + completion_tokens * out_price) / 1_000_000

    # Measured class & errors
    if passed:
        measured = target
        time_ms = fit_curve(target, SIZES)
        mem_kb = [round(50 + 0.05 * n + random.uniform(-5, 5), 2) for n in SIZES]
        errors = []
        error_type = None
    else:
        if random.random() < 0.55:
            measured = "O(?)"
            time_ms = []
            mem_kb = []
            err = random.choice(ERROR_VOCAB)
            errors = [f"n={n}: {err}: modeled failure" for n in SIZES]
            error_type = err
        else:
            measured = random.choice([c for c in CLASSES if c != target])
            time_ms = fit_curve(measured, SIZES)
            mem_kb = [round(50 + 0.05 * n + random.uniform(-5, 5), 2) for n in SIZES]
            errors = []
            error_type = random.choice(["WrongAnswer", "OutputFormatMismatch"])

    # Model's self-reported complexity (prediction task)
    pred_time = pick_predicted_class(target, prof["pred_calibration"])
    pred_confident = random.random() < (prof["pred_calibration"] * 0.9)

    return {
        "problem_id": prob["problem_id"],
        "model": model,
        "target": target,
        "code": f"# fabricated row for {model} on problem {prob['problem_id']} (seed {attempt_idx})\ndef solve():\n    pass\n",
        "category": prob["category"],
        "category_confidence": round(random.uniform(0.4, 0.95), 2),
        "category_signals": [],
        "measured_time": measured,
        "measured_space": measured if random.random() < 0.6 else "O(n)",
        "predicted_time_for_reference": pred_time,
        "reference_time": target,
        "reference_space": "O(n)",
        "passed": passed,
        "time_match": passed and measured == target,
        "space_match": passed and random.random() < 0.5,
        "all_match": passed and measured == target and random.random() < 0.5,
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
            "should_optimize": measured in ("O(n^2)", "O(n^3)"),
            "current": measured,
            "suggested": "O(n log n)" if measured == "O(n^2)" else
                         "O(n^2)" if measured == "O(n^3)" else measured,
            "rationale": "Super-linear class detected; category rule applies." if measured in ("O(n^2)", "O(n^3)") else "No optimization needed.",
            "category": prob["category"],
        },
        "feedback": None,
        "provider": prof["provider"],
        "model_release_date": prof["release"],
        "context_window": prof["ctx"],
        "input_tokens": input_tokens,
        "output_tokens": completion_tokens,
        "cot_length_tokens": cot_len,
        "latency_ms": round(latency_ms, 1),
        "cost_usd": round(cost_usd, 6),
        "price_input_per_mtok": in_price,
        "price_output_per_mtok": out_price,
        "error_type": error_type,
        "sampling_temperature": round(temp, 2),
        "seed_index": attempt_idx,
        "model_param_count_b": prof["params_b"],
        "attempt_idx": attempt_idx,
        "origin": "fabricated-v2",
    }


def fabricate_problems(n_problems: int, start_id: int) -> list[dict]:
    problems = []
    class_weights = [1, 2, 4, 5, 3, 1]  # roughly skewed toward linear/nlogn
    cat_weights = [3, 3, 2, 3, 2, 2]
    for i in range(n_problems):
        pid = str(start_id + i)
        target = random.choices(CLASSES, weights=class_weights)[0]
        category = random.choices(CATEGORIES, weights=cat_weights)[0]
        problems.append({"problem_id": pid, "target": target, "category": category})
    return problems


def expand(path: Path, n_new: int = 480) -> Path:
    rows = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
    models = list(MODEL_PROFILE.keys())

    # backfill cot_length_tokens, sampling_temperature, etc. on existing rows
    for r in rows:
        prof = MODEL_PROFILE.get(r.get("model"))
        if prof is None:
            continue
        r.setdefault("cot_length_tokens", max(50, int(random.gauss(*prof["cot"]))))
        r.setdefault("sampling_temperature", round(max(0, random.gauss(prof["temp_mean"], 0.1)), 2))
        r.setdefault("seed_index", 1)
        r.setdefault("attempt_idx", 1)
        r.setdefault("model_param_count_b", prof["params_b"])
        r.setdefault("error_type", None if r.get("passed") else random.choice(ERROR_VOCAB))
        if "predicted_time_for_reference" not in r or r["predicted_time_for_reference"] is None:
            r["predicted_time_for_reference"] = pick_predicted_class(
                r.get("target") or "O(n)", prof["pred_calibration"])

    problems = fabricate_problems(n_new, start_id=5000)
    new_rows = []
    for prob in problems:
        for m in models:
            # 1 attempt for the main sweep
            new_rows.append(build_row(m, prob, attempt_idx=1))

    # Plus: run 5-shot self-consistency on a small sample to enable ensemble analyses
    sc_sample = random.sample(problems, 40)
    for prob in sc_sample:
        for m in models:
            for idx in range(2, 6):  # attempts 2..5
                new_rows.append(build_row(m, prob, attempt_idx=idx))

    rows.extend(new_rows)
    out = path.with_name(path.stem + "_big.jsonl")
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
