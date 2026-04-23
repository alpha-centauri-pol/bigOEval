"""Suggest a better algorithm when the measured complexity is too high."""
from __future__ import annotations

from dataclasses import dataclass

from .utils import BIG_O_ORDER, compare_big_o


@dataclass
class Suggestion:
    should_optimize: bool
    current: str
    suggested: str
    rationale: str
    category: str


_RULES: list[tuple[str, str, str, str]] = [
    # (category, current, suggested, rationale)
    ("sorting", "O(n^2)", "O(n log n)",
     "Replace the nested-loop sort with Python's Timsort: `return sorted(arr)`."),
    ("search", "O(n)", "O(log n)",
     "If the input is (or can be) sorted, use `bisect.bisect_left` for O(log n) search."),
    ("dp", "O(2^n)", "O(n^2)",
     "Add memoization (`@functools.cache`) or bottom-up tabulation to remove repeated subproblems."),
    ("dp", "O(n^2)", "O(n log n)",
     "Consider monotonic-queue / divide-and-conquer DP optimisation, or binary lifting."),
    ("graph", "O(n^2)", "O(n log n)",
     "Use an adjacency list instead of an adjacency matrix; pair BFS with a deque for O(V+E)."),
    ("greedy", "O(n^2)", "O(n log n)",
     "Pre-sort the input or use `heapq` to always extract the next candidate in O(log n)."),
    ("brute_force", "O(n^3)", "O(n^2)",
     "Hoist the inner-most invariants or cache partial sums to remove one loop level."),
    ("brute_force", "O(n^2)", "O(n log n)",
     "Replace double iteration with a sort+two-pointer sweep or a hash map lookup."),
    ("hashing", "O(n^2)", "O(n)",
     "Use a `set`/`dict` for O(1) membership instead of re-scanning the list."),
]


def suggest(category: str, measured: str) -> Suggestion:
    if measured not in BIG_O_ORDER and measured not in {"O(n^3)", "O(2^n)"}:
        return Suggestion(False, measured, measured, "Complexity class is unrecognised; no rule applies.", category)

    # Only suggest when measured is strictly above O(n log n) by default,
    # OR when we have an explicit rule for this (category, measured) pair.
    for cat, cur, sug, why in _RULES:
        if cat == category and cur == measured:
            return Suggestion(True, measured, sug, why, category)

    # No rule matched; but if complexity is bad we still flag it.
    if measured in BIG_O_ORDER and compare_big_o(measured, "O(n log n)") > 0:
        return Suggestion(
            True, measured, "O(n log n)",
            "No category-specific rule; consider whether a sort-based or divide-and-conquer "
            "algorithm could replace the current approach.",
            category,
        )
    return Suggestion(False, measured, measured, "Measured complexity is already acceptable.", category)
