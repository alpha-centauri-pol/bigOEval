from __future__ import annotations

from bigobench.category_detector import detect


def test_detect_sorting():
    code = "def solve(a):\n    return sorted(a)\n"
    d = detect(code)
    assert d.category == "sorting"


def test_detect_dp_with_cache():
    code = (
        "from functools import cache\n"
        "@cache\n"
        "def solve(n):\n"
        "    if n < 2: return n\n"
        "    return solve(n-1) + solve(n-2)\n"
    )
    d = detect(code)
    assert d.category == "dp"


def test_detect_binary_search():
    code = (
        "def solve(nums, target):\n"
        "    lo, hi = 0, len(nums) - 1\n"
        "    while lo <= hi:\n"
        "        mid = (lo + hi) // 2\n"
        "        if nums[mid] == target: return mid\n"
        "        if nums[mid] < target: lo = mid + 1\n"
        "        else: hi = mid - 1\n"
        "    return -1\n"
    )
    d = detect(code)
    assert d.category == "search"


def test_detect_graph_bfs():
    code = (
        "from collections import deque\n"
        "def solve(graph):\n"
        "    q = deque([0])\n"
        "    seen = {0}\n"
        "    while q:\n"
        "        u = q.popleft()\n"
        "        for v in graph[u]:\n"
        "            if v not in seen:\n"
        "                seen.add(v); q.append(v)\n"
        "    return len(seen)\n"
    )
    d = detect(code)
    assert d.category == "graph"


def test_detect_brute_force_nested_loops():
    code = (
        "def solve(a):\n"
        "    for i in range(len(a)):\n"
        "        for j in range(len(a)):\n"
        "            if a[i] + a[j] == 0: return (i, j)\n"
        "    return None\n"
    )
    d = detect(code)
    assert d.category == "brute_force"
