"""Profile the built-in reference solutions so the dashboard has meaningful curves.

Demonstrates every module (category detector, worst-case generator, profiler,
optimizer) without needing an LLM key.
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "src"))

from bigobench.category_detector import detect
from bigobench.data_layer import load_subset
from bigobench.optimizer import suggest
from bigobench.profiler import default_input_generator, profile
from bigobench.utils import setup_logging, write_jsonl
from bigobench.worst_case_generator import factory


def main() -> int:
    setup_logging()
    problems = load_subset(HERE / "data" / "subset.jsonl")
    rows = []
    for p in problems:
        code = p.reference_solution
        cat = detect(code)
        inp = factory(cat.category) if cat.category != "unknown" else default_input_generator
        prof = profile(code, sizes=[100, 500, 1000, 2000, 5000], repeats=2, warmup=0, input_factory=inp)
        sug = suggest(cat.category, prof.time_class)
        passed = not prof.errors
        time_match = prof.time_class == p.time_class
        space_match = prof.space_class == p.space_class
        rows.append({
            "problem_id": p.problem_id,
            "model": "reference",
            "target": p.time_class,
            "code": code,
            "category": cat.category,
            "category_confidence": cat.confidence,
            "category_signals": cat.signals,
            "measured_time": prof.time_class,
            "measured_space": prof.space_class,
            "reference_time": p.time_class,
            "reference_space": p.space_class,
            "passed": passed,
            "time_match": time_match,
            "space_match": space_match,
            "all_match": passed and time_match and space_match,
            "profile": prof.as_dict(),
            "suggestion": {
                "should_optimize": sug.should_optimize,
                "current": sug.current,
                "suggested": sug.suggested,
                "rationale": sug.rationale,
                "category": sug.category,
            },
            "feedback": None,
        })
        print(f"{p.problem_id:10s}  cat={cat.category:12s}  meas={prof.time_class:12s}  ref={p.time_class:12s}  match={time_match}")

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = HERE / "results" / f"references_{ts}.jsonl"
    write_jsonl(out, rows)
    print(f"\nWrote {len(rows)} rows to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
