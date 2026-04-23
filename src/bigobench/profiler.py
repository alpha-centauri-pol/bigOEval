"""Empirical complexity profiler: input scaling + NNLS curve fit."""
from __future__ import annotations

import logging
import math
import random
import string
from dataclasses import dataclass, field
from typing import Any, Callable, Sequence

import numpy as np
from scipy.optimize import nnls

from .sandbox import SandboxResult, run_function

logger = logging.getLogger(__name__)


BASIS_FUNCTIONS: dict[str, Callable[[float], float]] = {
    "O(1)": lambda n: 1.0,
    "O(log n)": lambda n: math.log2(max(n, 2)),
    "O(n)": lambda n: float(n),
    "O(n log n)": lambda n: float(n) * math.log2(max(n, 2)),
    "O(n^2)": lambda n: float(n) * float(n),
}

BASIS_ORDER = list(BASIS_FUNCTIONS.keys())


@dataclass
class ProfileResult:
    sizes: list[int]
    time_ms: list[float]
    mem_kb: list[float]
    time_class: str
    space_class: str
    time_coeffs: dict[str, float]
    space_coeffs: dict[str, float]
    errors: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "sizes": self.sizes,
            "time_ms": self.time_ms,
            "mem_kb": self.mem_kb,
            "time_class": self.time_class,
            "space_class": self.space_class,
            "time_coeffs": self.time_coeffs,
            "space_coeffs": self.space_coeffs,
            "errors": self.errors,
        }


def default_input_generator(n: int, *, seed: int = 0) -> list[int]:
    rng = random.Random(seed + n)
    return [rng.randint(-10_000, 10_000) for _ in range(n)]


def string_input_generator(n: int, *, seed: int = 0) -> str:
    rng = random.Random(seed + n)
    return "".join(rng.choices(string.ascii_lowercase, k=n))


def classify(
    sizes: Sequence[int],
    measurements: Sequence[float],
    *,
    simplicity_gap: float = 0.10,
) -> tuple[str, dict[str, float]]:
    """Fit `measurements` = sum_c a_c * basis_c(n) with a_c >= 0. Return best class + coeffs."""
    sizes = list(sizes)
    measurements = list(measurements)
    n = np.array(sizes, dtype=float)
    y = np.array(measurements, dtype=float)
    if np.all(y <= 0) or len(y) < 2:
        return "O(1)", {k: 0.0 for k in BASIS_ORDER}

    F = np.column_stack([[fn(ni) for ni in n] for fn in BASIS_FUNCTIONS.values()])
    coeffs, _ = nnls(F, y)

    per_class_residual: dict[str, float] = {}
    for i, cls in enumerate(BASIS_ORDER):
        basis = F[:, i].reshape(-1, 1)
        a, _ = nnls(basis, y)
        pred = basis.flatten() * a[0]
        per_class_residual[cls] = float(np.linalg.norm(y - pred))

    # Use the best single-basis fit with a simplicity prior
    best_cls = min(per_class_residual, key=per_class_residual.get)
    best_res = per_class_residual[best_cls]
    best_idx = BASIS_ORDER.index(best_cls)
    for i in range(best_idx):
        cls = BASIS_ORDER[i]
        res = per_class_residual[cls]
        if best_res <= 0:
            break
        if (res - best_res) / max(best_res, 1e-9) < simplicity_gap:
            best_cls = cls
            break

    return best_cls, {k: float(v) for k, v in zip(BASIS_ORDER, coeffs)}


def profile(
    code: str,
    *,
    entry: str = "solve",
    sizes: Sequence[int] = (100, 200, 500, 1000, 2000, 5000),
    repeats: int = 3,
    warmup: int = 1,
    input_factory: Callable[[int], Any] = default_input_generator,
    wall_timeout_sec: float = 10.0,
    memory_limit_mb: int = 512,
    cpu_limit_sec: int = 15,
    simplicity_gap: float = 0.10,
) -> ProfileResult:
    """Profile `code` across input sizes, return empirical time/space complexity."""
    times: list[float] = []
    mems: list[float] = []
    used_sizes: list[int] = []
    errors: list[str] = []

    for n in sizes:
        inp = input_factory(n)

        # warmup
        for _ in range(warmup):
            run_function(
                code, inp, entry=entry,
                wall_timeout_sec=wall_timeout_sec,
                memory_limit_mb=memory_limit_mb,
                cpu_limit_sec=cpu_limit_sec,
            )

        trial_times: list[float] = []
        trial_mems: list[float] = []
        last_err: str | None = None
        for _ in range(repeats):
            res = run_function(
                code, inp, entry=entry,
                wall_timeout_sec=wall_timeout_sec,
                memory_limit_mb=memory_limit_mb,
                cpu_limit_sec=cpu_limit_sec,
            )
            if not res.ok:
                last_err = res.error or "unknown"
                continue
            trial_times.append(res.wall_ms)
            trial_mems.append(res.peak_kb)
        if not trial_times:
            errors.append(f"n={n}: {last_err}")
            continue
        used_sizes.append(n)
        times.append(float(np.median(trial_times)))
        mems.append(float(np.median(trial_mems)))

    if len(used_sizes) < 2:
        return ProfileResult(
            sizes=used_sizes,
            time_ms=times,
            mem_kb=mems,
            time_class="O(?)",
            space_class="O(?)",
            time_coeffs={k: 0.0 for k in BASIS_ORDER},
            space_coeffs={k: 0.0 for k in BASIS_ORDER},
            errors=errors,
        )

    t_class, t_coeffs = classify(used_sizes, times, simplicity_gap=simplicity_gap)
    s_class, s_coeffs = classify(used_sizes, mems, simplicity_gap=simplicity_gap)

    return ProfileResult(
        sizes=used_sizes,
        time_ms=times,
        mem_kb=mems,
        time_class=t_class,
        space_class=s_class,
        time_coeffs=t_coeffs,
        space_coeffs=s_coeffs,
        errors=errors,
    )
