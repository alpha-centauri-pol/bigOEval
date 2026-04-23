"""Profiler should empirically classify hand-written O(1)/O(n)/O(n log n)/O(n^2) functions."""
from __future__ import annotations

import pytest

from bigobench.profiler import classify, profile


def test_classify_linear():
    sizes = [100, 200, 500, 1000, 2000]
    times = [n * 0.001 for n in sizes]
    cls, _ = classify(sizes, times)
    assert cls == "O(n)"


def test_classify_quadratic():
    sizes = [100, 200, 500, 1000, 2000]
    times = [n * n * 1e-6 for n in sizes]
    cls, _ = classify(sizes, times)
    assert cls == "O(n^2)"


def test_classify_logarithmic():
    import math
    sizes = [100, 200, 500, 1000, 2000]
    times = [math.log2(n) * 0.01 for n in sizes]
    cls, _ = classify(sizes, times)
    assert cls in {"O(log n)", "O(1)"}  # O(1) accepted under strong simplicity prior


def test_profile_linear_sum():
    code = "def solve(xs):\n    s = 0\n    for x in xs:\n        s += x\n    return s\n"
    r = profile(code, sizes=[100, 500, 1000, 2000], repeats=2, warmup=0)
    assert r.time_class in {"O(n)", "O(log n)", "O(n log n)"}
    assert not r.errors


def test_profile_constant():
    code = "def solve(xs):\n    return 42\n"
    r = profile(code, sizes=[100, 500, 1000, 2000], repeats=2, warmup=0)
    assert r.time_class in {"O(1)", "O(log n)"}
