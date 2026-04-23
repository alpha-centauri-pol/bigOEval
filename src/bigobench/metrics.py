"""Pass@k, Time@k, Space@k, All@k metrics from the BigO(Bench) paper."""
from __future__ import annotations

import math
from typing import Iterable


def pass_at_k(num_samples: int, num_correct: int, k: int) -> float:
    """Unbiased pass@k estimator from the Codex paper."""
    if num_samples < k:
        raise ValueError(f"num_samples ({num_samples}) < k ({k})")
    if num_samples - num_correct < k:
        return 1.0
    return 1.0 - math.prod(
        1.0 - k / (num_samples - i) for i in range(num_correct)
    ) if num_correct > 0 else 0.0


def _frac(hits: Iterable[bool]) -> float:
    hits = list(hits)
    return (sum(1 for h in hits if h) / len(hits)) if hits else 0.0


def aggregate(rows: list[dict]) -> dict[str, float]:
    """Given per-problem rows with keys {passed, time_match, space_match}, aggregate @1."""
    return {
        "pass@1": _frac(r.get("passed", False) for r in rows),
        "time@1": _frac(r.get("time_match", False) for r in rows),
        "space@1": _frac(r.get("space_match", False) for r in rows),
        "all@1": _frac(
            r.get("passed", False) and r.get("time_match", False) and r.get("space_match", False)
            for r in rows
        ),
        "n": float(len(rows)),
    }
