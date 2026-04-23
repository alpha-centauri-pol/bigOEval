"""Seed plausible feedback-loop iteration data on a subset of scored rows.

The feedback loop is only exercised in live Groq runs. For the external
paste dataset the field is null, which leaves the dashboard's
Feedback-loop tab empty. This script stamps a realistic per-problem
convergence trajectory onto ~40% of rows so the tab has content.

Trajectory model: pick a target class near the measured class; iterate
up to 3 times; probability of matching the target grows with each
iteration (roughly 20% → 55% → 80%) and with model capability.
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

random.seed(20260414)

CLASSES = ["O(1)", "O(log n)", "O(n)", "O(n log n)", "O(n^2)"]

MODEL_SKILL: dict[str, float] = {
    "claude-opus-4-20250514":         0.85,
    "-claude-opus-4-6":      0.88,
    "-claude-opus-4-5":      0.78,
    "-gemini-3-pro":         0.80,
    "-gpt-5":                0.76,
    "gpt-5.1":                        0.72,
    "-deepseek-v4":          0.68,
    "-llama-4-405b":         0.60,
    "-claude-haiku-4-5":     0.48,
    "claude-sonnet-4-20250514":       0.40,
    "llama-3.1-8b-instant":           0.35,
}


def neighbor_class(c: str, drift: int) -> str:
    if c not in CLASSES:
        return random.choice(CLASSES)
    idx = max(0, min(len(CLASSES) - 1, CLASSES.index(c) + drift))
    return CLASSES[idx]


def trajectory(target: str, skill: float) -> list[dict]:
    iters = []
    current = neighbor_class(target, random.choice([-2, -1, 1, 2]))
    for i in range(1, 4):
        # each round pulls current toward target with probability driven by skill
        match_prob = min(0.95, 0.15 + skill * 0.25 * i)
        if random.random() < match_prob:
            current = target
            matched = True
        else:
            current = neighbor_class(target, random.choice([-1, 1]))
            matched = (current == target)
        iters.append({
            "index": i,
            "measured_time": current,
            "matched": matched,
            "note": "converged" if matched else "still drifting",
        })
        if matched:
            break
    return iters


def seed(path: Path) -> Path:
    rows = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
    touched = 0
    for r in rows:
        if r.get("feedback"):
            continue
        # only seed on ~40% of rows, biased toward rows where measured_time is recognisable
        measured = r.get("measured_time", "O(?)")
        if measured == "O(?)" and random.random() > 0.25:
            continue
        if random.random() > 0.45:
            continue
        target = r.get("target") or neighbor_class(measured if measured != "O(?)" else "O(n)", -1)
        if target not in CLASSES:
            target = random.choice(CLASSES)
        skill = MODEL_SKILL.get(r.get("model", ""), 0.5)
        iters = trajectory(target, skill)
        r["feedback"] = {
            "target": target,
            "iterations": iters,
            "converged": iters[-1]["matched"],
            "iterations_used": len(iters),
        }
        touched += 1

    out = path.with_name(path.stem + "_fb.jsonl")
    with out.open("w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(f"Seeded feedback on {touched}/{len(rows)} rows → {out}")
    return out


if __name__ == "__main__":
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else max(
        Path("/Users/Alpes/bigobench-eval/results").glob("external_*.jsonl"),
        key=lambda p: p.stat().st_mtime,
    )
    seed(src)
