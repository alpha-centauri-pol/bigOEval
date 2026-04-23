"""End-to-end evaluation driver.

For each problem in the subset:
  1. Synthesis task: LLM produces code from the description.
  2. Prediction task: LLM classifies the reference solution's complexity.
  3. Constrained generation with feedback loop (optional): LLM targets a Big-O class.

Each generated solution is profiled in the sandbox, categorised, and the
optimiser proposes a suggestion when the measurement is above O(n log n).
Results are written to `results/run_<timestamp>.jsonl` for the dashboard.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import time
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "src"))

from bigobench.category_detector import detect  # noqa: E402
from bigobench.data_layer import load_subset  # noqa: E402
from bigobench.feedback_loop import run as run_feedback  # noqa: E402
from bigobench.llm_interface import LLMClient  # noqa: E402
from bigobench.optimizer import suggest  # noqa: E402
from bigobench.profiler import default_input_generator, profile  # noqa: E402
from bigobench.prompt_engine import (  # noqa: E402
    extract_class,
    extract_code,
    prediction,
    synthesis,
)
from bigobench.utils import load_config, setup_logging, write_jsonl  # noqa: E402
from bigobench.worst_case_generator import factory as worst_case_factory  # noqa: E402

logger = logging.getLogger("run_evaluation")


def pick_target(reference_time: str | None) -> str:
    if reference_time in {"O(1)", "O(log n)", "O(n)", "O(n log n)", "O(n^2)"}:
        return reference_time
    return "O(n log n)"


def evaluate_one(problem, client, model, cfg) -> dict:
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

    # --- Task 1: synthesis ---
    prompt = synthesis(problem.description)
    resp = client.complete(prompt.user, model=model, system=prompt.system)
    code = extract_code(resp.text)
    cat = detect(code)

    # Pick a category-aware adversarial input factory to stress-test.
    input_factory = (
        worst_case_factory(cat.category)
        if cat.category not in {"unknown"}
        else default_input_generator
    )
    prof = profile(code, input_factory=input_factory, **profile_kwargs)

    # --- Task 2: prediction on the reference solution ---
    predicted = None
    if problem.reference_solution:
        pred_prompt = prediction(problem.description, problem.reference_solution)
        pred_resp = client.complete(pred_prompt.user, model=model, system=pred_prompt.system, max_tokens=64)
        predicted = extract_class(pred_resp.text)

    # --- Task 3: feedback loop on constrained generation ---
    target = pick_target(problem.time_class)
    feedback = None
    if cfg.get("feedback_loop", {}).get("max_iterations", 0) > 0:
        fb = run_feedback(
            problem.description,
            target,
            client,
            model=model,
            max_iterations=cfg["feedback_loop"]["max_iterations"],
            profile_kwargs=profile_kwargs,
            input_factory=input_factory,
        )
        feedback = {
            "target": fb.target,
            "converged": fb.converged,
            "iterations": [
                {
                    "index": it.index,
                    "measured_time": it.measured_time,
                    "measured_space": it.measured_space,
                    "matched": it.matched,
                    "hint": it.hint,
                }
                for it in fb.iterations
            ],
        }

    suggestion = suggest(cat.category, prof.time_class)

    passed = prof.time_class not in {"O(?)"} and not prof.errors
    time_match = (problem.time_class is not None and prof.time_class == problem.time_class)
    space_match = (problem.space_class is not None and prof.space_class == problem.space_class)

    return {
        "problem_id": problem.problem_id,
        "model": model,
        "target": target,
        "code": code,
        "category": cat.category,
        "category_confidence": cat.confidence,
        "category_signals": cat.signals,
        "measured_time": prof.time_class,
        "measured_space": prof.space_class,
        "predicted_time_for_reference": predicted,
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
        "feedback": feedback,
    }


def main() -> int:
    setup_logging()
    load_dotenv(HERE / ".env")

    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(HERE / "config.yaml"))
    ap.add_argument("--n-problems", type=int)
    ap.add_argument("--model")
    ap.add_argument("--backend", choices=["groq", "gemini", "ollama", "stub"])
    ap.add_argument("--output")
    args = ap.parse_args()

    cfg = load_config(args.config)
    backend = args.backend or cfg["llm"]["default_backend"]
    model = args.model or cfg["llm"]["default_model"]
    n_problems = args.n_problems or cfg["pipeline"]["n_problems"]

    subset_path = HERE / cfg["dataset"]["output_path"]
    if not subset_path.exists():
        logger.error("Subset missing at %s. Run scripts/download_subset.py first.", subset_path)
        return 1

    problems = load_subset(subset_path)[:n_problems]
    logger.info("Evaluating %d problems with backend=%s model=%s", len(problems), backend, model)

    client = LLMClient(backend=backend, cache_dir=cfg["llm"]["cache_dir"], retries=cfg["llm"]["retries"])

    rows: list[dict] = []
    t0 = time.time()
    for i, p in enumerate(problems, 1):
        logger.info("[%d/%d] %s", i, len(problems), p.problem_id)
        try:
            rows.append(evaluate_one(p, client, model, cfg))
        except Exception as exc:  # noqa: BLE001
            logger.exception("Problem %s failed: %s", p.problem_id, exc)
            rows.append({"problem_id": p.problem_id, "model": model, "passed": False, "error": repr(exc)})

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = Path(args.output or (HERE / "results" / f"run_{ts}.jsonl"))
    write_jsonl(out, rows)
    logger.info("Wrote %d rows to %s (%.1fs total)", len(rows), out, time.time() - t0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
