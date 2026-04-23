"""Generate adversarial inputs that push code toward its worst-case complexity."""
from __future__ import annotations

import random
import string
from typing import Any, Callable


def _sorting_worst(n: int, seed: int = 0) -> list[int]:
    # Reverse-sorted triggers O(n²) in bubble/insertion sort; also pathological for
    # naive non-randomized quicksort.
    return list(range(n, 0, -1))


def _search_worst(n: int, seed: int = 0) -> dict[str, Any]:
    # Target that is not present — forces full traversal / deepest branch.
    return {"nums": list(range(n)), "target": -1}


def _graph_worst(n: int, seed: int = 0) -> list[list[int]]:
    # Dense complete graph — maximum edges for BFS/DFS.
    return [[j for j in range(n) if j != i] for i in range(n)]


def _dp_worst(n: int, seed: int = 0) -> int:
    # Large n maximises state space for Fibonacci-style / combinatorial DP.
    return n


def _hashing_worst(n: int, seed: int = 0) -> list[str]:
    # Strings with shared prefixes — not adversarial to Python's hash (which is
    # randomized) but increases string-compare cost on collisions.
    rng = random.Random(seed)
    prefix = "".join(rng.choices(string.ascii_lowercase, k=10))
    return [prefix + f"{i:08d}" for i in range(n)]


def _brute_force_worst(n: int, seed: int = 0) -> list[int]:
    rng = random.Random(seed)
    return [rng.randint(-10_000, 10_000) for _ in range(n)]


def _greedy_worst(n: int, seed: int = 0) -> list[int]:
    # Alternating large/small — forces heap to constantly rebalance.
    return [n - i if i % 2 == 0 else -i for i in range(n)]


_STRATEGIES: dict[str, Callable[[int, int], Any]] = {
    "sorting": _sorting_worst,
    "search": _search_worst,
    "graph": _graph_worst,
    "dp": _dp_worst,
    "hashing": _hashing_worst,
    "brute_force": _brute_force_worst,
    "greedy": _greedy_worst,
}


def worst_case(category: str, n: int, *, seed: int = 0) -> Any:
    """Return an adversarial input of size n for the detected category."""
    fn = _STRATEGIES.get(category, _brute_force_worst)
    return fn(n, seed)


def factory(category: str, *, seed: int = 0) -> Callable[[int], Any]:
    """Return an input_factory(n) compatible with profiler.profile."""
    def _make(n: int) -> Any:
        return worst_case(category, n, seed=seed)
    return _make


def available_categories() -> list[str]:
    return list(_STRATEGIES.keys())
