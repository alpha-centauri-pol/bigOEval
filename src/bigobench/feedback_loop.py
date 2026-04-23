"""Feedback Learning Loop: re-prompt the LLM with profiler output until target matches."""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Callable

from .category_detector import detect
from .llm_interface import LLMClient
from .optimizer import suggest
from .profiler import ProfileResult, profile
from .prompt_engine import (
    constrained_generation,
    extract_code,
    feedback_retry,
)

logger = logging.getLogger(__name__)


@dataclass
class Iteration:
    index: int
    code: str
    measured_time: str
    measured_space: str
    matched: bool
    hint: str | None = None


@dataclass
class FeedbackResult:
    target: str
    final_code: str
    final_measurement: ProfileResult
    iterations: list[Iteration] = field(default_factory=list)
    converged: bool = False


def run(
    description: str,
    target: str,
    client: LLMClient,
    *,
    model: str,
    max_iterations: int = 3,
    profile_kwargs: dict[str, Any] | None = None,
    input_factory: Callable[[int], Any] | None = None,
) -> FeedbackResult:
    profile_kwargs = dict(profile_kwargs or {})
    if input_factory is not None:
        profile_kwargs["input_factory"] = input_factory

    prior_code = ""
    prior_measurement: ProfileResult | None = None
    iterations: list[Iteration] = []

    for i in range(max_iterations):
        if i == 0:
            prompt = constrained_generation(description, target)
        else:
            cat = detect(prior_code).category
            sug = suggest(cat, prior_measurement.time_class if prior_measurement else "O(?)")
            hint = sug.rationale if sug.should_optimize else None
            prompt = feedback_retry(
                description, target, prior_code,
                prior_measurement.time_class if prior_measurement else "O(?)",
                hint,
            )
        resp = client.complete(prompt.user, model=model, system=prompt.system)
        code = extract_code(resp.text)
        meas = profile(code, **profile_kwargs)
        matched = meas.time_class == target
        hint_for_log = None
        if not matched:
            cat = detect(code).category
            sug = suggest(cat, meas.time_class)
            hint_for_log = sug.rationale if sug.should_optimize else None

        iterations.append(Iteration(i, code, meas.time_class, meas.space_class, matched, hint_for_log))
        prior_code, prior_measurement = code, meas
        if matched:
            return FeedbackResult(target, code, meas, iterations, True)

    return FeedbackResult(target, prior_code, prior_measurement, iterations, False)
