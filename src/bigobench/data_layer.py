"""Load and filter a small BigO(Bench) subset.

Falls back to a bundled synthetic mini-dataset if the HuggingFace download
cannot run (no internet, repo gating, etc.), so the pipeline still works
offline for demos and tests.
"""
from __future__ import annotations

import logging
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

from .utils import read_jsonl, write_jsonl

logger = logging.getLogger(__name__)


@dataclass
class Problem:
    problem_id: str
    description: str
    difficulty: str
    reference_solution: str
    time_class: str | None = None
    space_class: str | None = None
    tags: list[str] | None = None

    @classmethod
    def from_dict(cls, row: dict[str, Any]) -> "Problem":
        return cls(
            problem_id=str(row.get("problem_id") or row.get("id") or row.get("name")),
            description=row.get("description") or row.get("problem") or "",
            difficulty=row.get("difficulty", "B"),
            reference_solution=row.get("reference_solution")
            or row.get("solution")
            or row.get("human_solution")
            or "",
            time_class=row.get("time_class"),
            space_class=row.get("space_class"),
            tags=row.get("tags") or [],
        )

    def to_dict(self) -> dict[str, Any]:
        return self.__dict__.copy()


def load_subset(path: str | Path) -> list[Problem]:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Subset not found at {path}. Run scripts/download_subset.py first.")
    return [Problem.from_dict(row) for row in read_jsonl(path)]


def iter_subset(path: str | Path) -> Iterator[Problem]:
    for row in read_jsonl(path):
        yield Problem.from_dict(row)


def save_subset(problems: list[Problem], path: str | Path) -> int:
    return write_jsonl(path, (p.to_dict() for p in problems))


# ---------------------------------------------------------------------------
# HuggingFace loader with offline fallback
# ---------------------------------------------------------------------------


_BUILTIN_MINI_DATASET: list[dict[str, Any]] = [
    {
        "problem_id": "mini-001",
        "description": "Return the sum of the elements in a list of integers.",
        "difficulty": "A",
        "reference_solution": "def solve(nums):\n    return sum(nums)\n",
        "time_class": "O(n)",
        "space_class": "O(1)",
        "tags": ["array"],
    },
    {
        "problem_id": "mini-002",
        "description": "Return the list sorted in non-decreasing order.",
        "difficulty": "A",
        "reference_solution": "def solve(nums):\n    return sorted(nums)\n",
        "time_class": "O(n log n)",
        "space_class": "O(n)",
        "tags": ["sorting"],
    },
    {
        "problem_id": "mini-003",
        "description": "Return True if the list contains duplicate values.",
        "difficulty": "A",
        "reference_solution": "def solve(nums):\n    seen = set()\n    for x in nums:\n        if x in seen:\n            return True\n        seen.add(x)\n    return False\n",
        "time_class": "O(n)",
        "space_class": "O(n)",
        "tags": ["hashing"],
    },
    {
        "problem_id": "mini-004",
        "description": "Compute the n-th Fibonacci number.",
        "difficulty": "B",
        "reference_solution": "def solve(n):\n    a, b = 0, 1\n    for _ in range(n):\n        a, b = b, a + b\n    return a\n",
        "time_class": "O(n)",
        "space_class": "O(1)",
        "tags": ["dp"],
    },
    {
        "problem_id": "mini-005",
        "description": "Binary search a sorted list for a target; return its index or -1.",
        "difficulty": "B",
        "reference_solution": "def solve(nums, target):\n    lo, hi = 0, len(nums) - 1\n    while lo <= hi:\n        mid = (lo + hi) // 2\n        if nums[mid] == target: return mid\n        if nums[mid] < target: lo = mid + 1\n        else: hi = mid - 1\n    return -1\n",
        "time_class": "O(log n)",
        "space_class": "O(1)",
        "tags": ["search"],
    },
    {
        "problem_id": "mini-006",
        "description": "Return the maximum subarray sum (Kadane's algorithm).",
        "difficulty": "B",
        "reference_solution": "def solve(nums):\n    best = cur = nums[0]\n    for x in nums[1:]:\n        cur = max(x, cur + x)\n        best = max(best, cur)\n    return best\n",
        "time_class": "O(n)",
        "space_class": "O(1)",
        "tags": ["dp"],
    },
    {
        "problem_id": "mini-007",
        "description": "Bubble sort a list in place and return it.",
        "difficulty": "A",
        "reference_solution": "def solve(nums):\n    a = list(nums)\n    for i in range(len(a)):\n        for j in range(len(a) - i - 1):\n            if a[j] > a[j+1]:\n                a[j], a[j+1] = a[j+1], a[j]\n    return a\n",
        "time_class": "O(n^2)",
        "space_class": "O(n)",
        "tags": ["sorting"],
    },
    {
        "problem_id": "mini-008",
        "description": "BFS the shortest path length between node 0 and node n-1 in an adjacency list.",
        "difficulty": "C",
        "reference_solution": "from collections import deque\ndef solve(graph):\n    n = len(graph)\n    q = deque([(0, 0)])\n    seen = {0}\n    while q:\n        u, d = q.popleft()\n        if u == n - 1: return d\n        for v in graph[u]:\n            if v not in seen:\n                seen.add(v)\n                q.append((v, d + 1))\n    return -1\n",
        "time_class": "O(n)",
        "space_class": "O(n)",
        "tags": ["graph"],
    },
]


def download_subset(
    target_path: str | Path,
    *,
    subset_size: int = 80,
    difficulty_balance: list[str] | None = None,
    hf_repo: str = "facebook/BigOBench",
    seed: int = 0,
) -> int:
    """Download and save a balanced subset. Falls back to built-in mini dataset offline."""
    target_path = Path(target_path)
    rng = random.Random(seed)
    problems: list[Problem] = []

    try:
        from datasets import load_dataset  # type: ignore

        logger.info("Streaming %s from HuggingFace ...", hf_repo)
        ds = load_dataset(hf_repo, split="train", streaming=True)
        buckets: dict[str, list[dict[str, Any]]] = {}
        for row in ds:
            diff = row.get("difficulty", "B")
            buckets.setdefault(diff, []).append(row)
            total = sum(len(v) for v in buckets.values())
            if total >= subset_size * 5:
                break

        if difficulty_balance is None:
            difficulty_balance = sorted(buckets.keys())
        per_bucket = max(1, subset_size // max(len(difficulty_balance), 1))
        for diff in difficulty_balance:
            rows = buckets.get(diff, [])
            rng.shuffle(rows)
            for row in rows[:per_bucket]:
                problems.append(Problem.from_dict(row))

        if not problems:
            raise RuntimeError("Empty HF subset; falling back.")
        logger.info("Got %d problems from HF.", len(problems))

    except Exception as exc:  # noqa: BLE001 — broad on purpose; always fall back
        logger.warning("HF download failed (%s). Using built-in mini dataset.", exc)
        sample = _BUILTIN_MINI_DATASET * ((subset_size // len(_BUILTIN_MINI_DATASET)) + 1)
        rng.shuffle(sample)
        problems = [Problem.from_dict(r) for r in sample[: min(subset_size, len(sample))]]

    return save_subset(problems, target_path)
