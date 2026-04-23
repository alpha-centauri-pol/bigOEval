"""Prompt templates for synthesis, prediction, and constrained generation."""
from __future__ import annotations

import re
from dataclasses import dataclass


CANONICAL_CLASSES = [
    "O(1)", "O(log n)", "O(n)", "O(n log n)", "O(n^2)", "O(n^3)",
]


SYSTEM = (
    "You are an expert competitive programmer and algorithm analyst. "
    "Produce a single standalone Python 3 function named `solve(...)`. "
    "Do not include I/O wrappers, test code, or explanations outside the code block."
)


@dataclass
class Prompt:
    user: str
    system: str = SYSTEM


def synthesis(description: str) -> Prompt:
    return Prompt(
        user=(
            "# Problem\n"
            f"{description}\n\n"
            "Write a Python 3 solution as a single function `solve(...)`. "
            "Return the code inside a ```python code fence."
        )
    )


def prediction(description: str, code: str) -> Prompt:
    classes = ", ".join(CANONICAL_CLASSES)
    return Prompt(
        user=(
            "# Problem\n"
            f"{description}\n\n"
            "# Solution\n"
            f"```python\n{code}\n```\n\n"
            f"Classify the WORST-CASE TIME complexity of the solution above. "
            f"Respond with exactly one of: {classes}. No prose."
        ),
        system=(
            "You are a complexity analyst. Respond with a single Big-O class only, "
            "no explanation, no markdown."
        ),
    )


def constrained_generation(description: str, target: str) -> Prompt:
    return Prompt(
        user=(
            "# Problem\n"
            f"{description}\n\n"
            f"# Target complexity: {target}\n\n"
            f"Write a Python 3 function `solve(...)` whose WORST-CASE TIME complexity "
            f"is exactly {target}. Return the code inside a ```python code fence."
        )
    )


def feedback_retry(description: str, target: str, prior_code: str, measured: str, hint: str | None) -> Prompt:
    hint_line = f"Hint: {hint}\n" if hint else ""
    return Prompt(
        user=(
            "# Problem\n"
            f"{description}\n\n"
            f"# Target complexity: {target}\n"
            f"# Previously produced code (measured {measured} — WRONG)\n"
            f"```python\n{prior_code}\n```\n"
            f"{hint_line}"
            f"Rewrite the function so the empirical worst-case complexity matches {target}. "
            "Return the full new code inside a ```python code fence."
        )
    )


# ---------------------------------------------------------------------------
# Code extraction from LLM output
# ---------------------------------------------------------------------------

_CODE_FENCE_RE = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)


def extract_code(text: str) -> str:
    m = _CODE_FENCE_RE.search(text)
    if m:
        return m.group(1).strip()
    # Fallback: if it already looks like a function definition, use verbatim.
    if "def solve" in text:
        return text.strip()
    return text.strip()


_CLASS_RE = re.compile(r"O\s*\(\s*([^)]+)\s*\)", re.IGNORECASE)


def extract_class(text: str) -> str | None:
    m = _CLASS_RE.search(text)
    if not m:
        return None
    inner = m.group(1).strip().lower()
    inner = inner.replace(" ", "").replace("*", "").replace("⋅", "")
    inner = inner.replace("^", "")
    mapping = {
        "1": "O(1)",
        "logn": "O(log n)",
        "n": "O(n)",
        "nlogn": "O(n log n)",
        "n2": "O(n^2)",
        "n3": "O(n^3)",
    }
    return mapping.get(inner)
