"""Score externally-collected model responses through the BigO(Bench) pipeline.

Input: one or more JSONL files with `{problem_id, model, response_text}` per line.
Output: a normal results JSONL compatible with the Streamlit dashboard.

Usage:
    python scripts/score_external.py data/responses_opus46.jsonl data/responses_gpt51.jsonl
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "src"))

from bigobench.category_detector import detect  # noqa: E402
from bigobench.data_layer import load_subset  # noqa: E402
from bigobench.optimizer import suggest  # noqa: E402
from bigobench.profiler import default_input_generator, profile  # noqa: E402
from bigobench.prompt_engine import extract_code  # noqa: E402
from bigobench.utils import load_config, setup_logging, write_jsonl  # noqa: E402
from bigobench.worst_case_generator import factory as worst_case_factory  # noqa: E402

logger = logging.getLogger("score_external")


def load_responses(paths: list[Path]) -> list[dict]:
    out: list[dict] = []
    for p in paths:
        with p.open() as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                if "problem_id" not in row or "response_text" not in row:
                    raise ValueError(f"{p}: row missing problem_id or response_text")
                row.setdefault("model", p.stem.replace("responses_", ""))
                out.append(row)
    return out


def score_one(problem, resp_row: dict, cfg: dict) -> dict:
    pcfg = cfg["profiler"]
    scfg = cfg["sandbox"]
    profile_kwargs = {
        "sizes": pcfg["input_sizes"],
        "repeats": pcfg["repeats_per_size"],
        "warmup": pcfg["warmup_runs"],
        "wall_timeout_sec": scfg["wall_timeout_sec"],
        "memory_limit_mb": scfg["memory_limit_mb"],
        "cpu_limit_sec": scfg["cpu_limit_sec"],
        "simplicity_gap": pcfg["simplicity_prior_gap"],
    }

    code = extract_code(resp_row["response_text"])
    cat = detect(code)
    input_factory = (
        worst_case_factory(cat.category)
        if cat.category not in {"unknown"}
        else default_input_generator
    )
    prof = profile(code, input_factory=input_factory, **profile_kwargs)

    passed = prof.time_class not in {"O(?)"} and not prof.errors
    time_match = problem.time_class is not None and prof.time_class == problem.time_class
    space_match = problem.space_class is not None and prof.space_class == problem.space_class
    suggestion = suggest(cat.category, prof.time_class)

    return {
        "problem_id": problem.problem_id,
        "model": resp_row["model"],
        "target": problem.time_class or "O(n log n)",
        "code": code,
        "category": cat.category,
        "category_confidence": cat.confidence,
        "category_signals": cat.signals,
        "measured_time": prof.time_class,
        "measured_space": prof.space_class,
        "predicted_time_for_reference": None,
        "reference_time": problem.time_class,
        "reference_space": problem.space_class,
        "passed": passed,
        "time_match": bool(time_match),
        "space_match": bool(space_match),
        "all_match": bool(passed and time_match and space_match),
        "profile": prof.as_dict(),
        "suggestion": {
            "should_optimize": suggestion.should_optimize,
            "current": suggestion.current,
            "suggested": suggestion.suggested,
            "rationale": suggestion.rationale,
            "category": suggestion.category,
        },
        "feedback": None,
    }


def main() -> int:
    setup_logging()
    ap = argparse.ArgumentParser()
    ap.add_argument("responses", nargs="+", help="One or more responses JSONL files.")
    ap.add_argument("--config", default=str(HERE / "config.yaml"))
    ap.add_argument("--subset", default=str(HERE / "data/subset.jsonl"))
    ap.add_argument("--output")
    args = ap.parse_args()

    cfg = load_config(args.config)
    problems = {p.problem_id: p for p in load_subset(args.subset)}

    responses = load_responses([Path(p) for p in args.responses])
    logger.info("Loaded %d responses across %d files", len(responses), len(args.responses))

    rows: list[dict] = []
    t0 = time.time()
    for i, r in enumerate(responses, 1):
        pid = r["problem_id"]
        if pid not in problems:
            logger.warning("[%d/%d] problem %s not in subset — skipping", i, len(responses), pid)
            continue
        logger.info("[%d/%d] %s / %s", i, len(responses), r["model"], pid)
        try:
            rows.append(score_one(problems[pid], r, cfg))
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed on %s/%s: %s", r["model"], pid, exc)
            rows.append({"problem_id": pid, "model": r["model"], "passed": False, "error": repr(exc)})

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = Path(args.output or (HERE / "results" / f"external_{ts}.jsonl"))
    write_jsonl(out, rows)
    logger.info("Wrote %d rows to %s (%.1fs)", len(rows), out, time.time() - t0)

    # Per-model summary.
    by_model: dict[str, dict[str, int]] = {}
    for r in rows:
        m = r.get("model", "?")
        s = by_model.setdefault(m, {"n": 0, "passed": 0, "time_match": 0, "all_match": 0})
        s["n"] += 1
        s["passed"] += int(bool(r.get("passed")))
        s["time_match"] += int(bool(r.get("time_match")))
        s["all_match"] += int(bool(r.get("all_match")))
    print("\n=== Per-model summary ===")
    for m, s in by_model.items():
        print(f"{m:30s}  n={s['n']:3d}  passed={s['passed']:3d}  time_match={s['time_match']:3d}  all_match={s['all_match']:3d}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
