"""Small shared helpers."""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any, Iterable, Iterator

import yaml

_LOG_FORMAT = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"


def setup_logging(level: int = logging.INFO) -> None:
    logging.basicConfig(level=level, format=_LOG_FORMAT)


def load_config(path: str | os.PathLike = "config.yaml") -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def read_jsonl(path: str | os.PathLike) -> Iterator[dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)


def write_jsonl(path: str | os.PathLike, rows: Iterable[dict[str, Any]]) -> int:
    n = 0
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            n += 1
    return n


def ensure_dir(path: str | os.PathLike) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


# Canonical Big-O class ordering (lower index = strictly smaller growth).
BIG_O_ORDER: list[str] = [
    "O(1)",
    "O(log n)",
    "O(n)",
    "O(n log n)",
    "O(n^2)",
]


def compare_big_o(a: str, b: str) -> int:
    """Return -1 if a < b, 0 if equal, 1 if a > b. Unknown classes compare as 0."""
    if a not in BIG_O_ORDER or b not in BIG_O_ORDER:
        return 0
    ia, ib = BIG_O_ORDER.index(a), BIG_O_ORDER.index(b)
    return (ia > ib) - (ia < ib)
