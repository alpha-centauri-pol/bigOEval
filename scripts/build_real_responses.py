"""One-off: assemble the three real response JSONL files from the user's pastes.

Run once from the repo root. Re-runnable (overwrites). Keeps the pasted text
verbatim inside `response_text` so the profiler sees what the chat UI returned.
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
DATA = HERE / "data"

# ---------------------------------------------------------------------------
# GPT-5.1 paste: 19 code blocks, mapped paste-order → first 19 problem_ids of
# data/subset.jsonl, skipping the duplicate occurrence of problem 577 at
# subset index 14 (paste #15 corresponds to problem 2914 / "chapters").
# ---------------------------------------------------------------------------

GPT_PROBLEM_ORDER = [
    "1453", "696", "1138", "2982", "333", "1935", "1338", "1421", "1039", "459",
    "577", "2065", "2650", "384", "2914", "2071", "2425", "2313", "1168",
]

GPT_CODES = [
    # 1453 — pillars
    """def solve():
    import sys
    input = sys.stdin.readline

    n = int(input())
    a = list(map(int, input().split()))
    pos = {v: i for i, v in enumerate(a)}
    l = r = pos[n]
    for x in range(n - 1, 0, -1):
        i = pos[x]
        if i == l - 1:
            l = i
        elif i == r + 1:
            r = i
        else:
            print("NO")
            return
    print("YES")""",
    # 696 — fraction nearest
    """def solve():
    import sys
    x, y, n = map(int, sys.stdin.readline().split())
    best_num, best_den = 0, 1
    for b in range(1, n + 1):
        a = (x * b) // y
        for num in (a, a + 1):
            if num < 0:
                continue
            if abs(num * y - x * b) * best_den < abs(best_num * y - x * best_den) * b:
                best_num, best_den = num, b
            elif abs(num * y - x * b) * best_den == abs(best_num * y - x * best_den) * b:
                if b < best_den or (b == best_den and num < best_num):
                    best_num, best_den = num, b
    print(f"{best_num}/{best_den}")""",
    # 1138 — movie intervals
    """def solve():
    import sys
    input = sys.stdin.readline

    n, x = map(int, input().split())
    cur = 1
    ans = 0
    for _ in range(n):
        l, r = map(int, input().split())
        while cur + x <= l:
            cur += x
        ans += r - cur + 1
        cur = r + 1
    print(ans)""",
    # 2982 — policeman doors
    """def solve():
    import sys
    input = sys.stdin.readline

    n, x, y = map(int, input().split())
    a = list(map(int, input().split()))
    if x <= y:
        print(n)
    else:
        a.sort()
        cnt = 0
        for v in a:
            if v <= x:
                cnt += 1
        print((cnt + 1) // 2)""",
    # 333 — vowels removal
    """def solve():
    import sys
    input = sys.stdin.readline

    n = int(input())
    s = input().strip()
    vowels = set("aeiouy")
    res = [s[0]]
    for i in range(1, n):
        if not (s[i] in vowels and res[-1] in vowels):
            res.append(s[i])
    print("".join(res))""",
    # 1935 — bracket subsequence k
    """def solve():
    import sys
    input = sys.stdin.readline

    n, k = map(int, input().split())
    s = input().strip()
    need_open = k // 2
    need_close = k // 2
    res = []
    balance = 0
    for c in s:
        if c == '(':
            if need_open > 0:
                res.append(c)
                need_open -= 1
                balance += 1
        else:
            if need_close > 0 and balance > 0:
                res.append(c)
                need_close -= 1
                balance -= 1
        if len(res) == k:
            break
    print("".join(res))""",
    # 1338 — k,pos queries
    """def solve():
    import sys
    input = sys.stdin.readline

    n = int(input())
    a = list(map(int, input().split()))
    m = int(input())
    queries = []
    for i in range(m):
        k, pos = map(int, input().split())
        queries.append((k, pos, i))

    res = [0] * m
    queries.sort()
    b = sorted([(v, i) for i, v in enumerate(a)], reverse=True)

    cur = []
    import bisect
    j = 0
    for k, pos, idx in queries:
        while j < k:
            bisect.insort(cur, b[j][1])
            j += 1
        res[idx] = a[cur[pos - 1]]

    print("\\n".join(map(str, res)))""",
    # 1421 — students entry order
    """def solve():
    import sys
    input = sys.stdin.readline

    N = int(input())
    A = list(map(int, input().split()))
    res = [0] * N
    for i in range(N):
        res[A[i] - 1] = i + 1
    print(*res)""",
    # 1039 — first/last positions
    """def solve():
    import sys
    input = sys.stdin.readline

    n = int(input())
    a = list(map(int, input().split()))
    first = {}
    last = {}
    for i, v in enumerate(a):
        if v not in first:
            first[v] = i
        last[v] = i
    vals = list(first.keys())
    ans = 0
    for p in vals:
        for q in vals:
            if first[p] < last[q]:
                ans += 1
    print(ans)""",
    # 459 — teams
    """def solve():
    import sys
    n, m = map(int, sys.stdin.readline().split())
    print(min(n, m, (n + m) // 3))""",
    # 577 — card pyramids
    """def solve():
    import sys
    input = sys.stdin.readline

    t = int(input())
    for _ in range(t):
        n = int(input())
        cnt = 0
        while n >= 2:
            h = 1
            while h * (3 * h + 1) // 2 <= n:
                h += 1
            h -= 1
            cards = h * (3 * h + 1) // 2
            n -= cards
            cnt += 1
        print(cnt)""",
    # 2065 — triangular pairs
    """def solve():
    import sys
    n = int(sys.stdin.readline())
    tri = []
    k = 1
    while k * (k + 1) // 2 <= n:
        tri.append(k * (k + 1) // 2)
        k += 1
    s = set(tri)
    for t in tri:
        if n - t in s:
            print("YES")
            return
    print("NO")""",
    # 2650 — min subseg removal
    """def solve():
    import sys
    input = sys.stdin.readline

    n = int(input())
    a = list(map(int, input().split()))
    ans = n
    for l in range(n):
        seen = set()
        ok = True
        for i in range(l):
            if a[i] in seen:
                ok = False
                break
            seen.add(a[i])
        if not ok:
            break
        for r in range(n, l, -1):
            seen2 = set(seen)
            ok2 = True
            for i in range(r, n):
                if a[i] in seen2:
                    ok2 = False
                    break
                seen2.add(a[i])
            if ok2:
                ans = min(ans, r - l)
    print(ans)""",
    # 384 — odd sum
    """def solve():
    import sys
    input = sys.stdin.readline

    n = int(input())
    a = list(map(int, input().split()))
    s = sum(a)
    if s % 2 == 1:
        print(s)
    else:
        mn = min((x for x in a if x % 2 == 1), default=None)
        print(s - mn if mn is not None else 0)""",
    # 2914 — chapters
    """def solve():
    import sys
    input = sys.stdin.readline

    n = int(input())
    segs = [tuple(map(int, input().split())) for _ in range(n)]
    k = int(input())
    ans = 0
    for l, r in segs:
        if r >= k:
            ans += 1
    print(ans)""",
    # 2071 — convex polygon rod
    """def solve():
    import sys
    input = sys.stdin.readline

    n = int(input())
    a = list(map(int, input().split()))
    s = sum(a)
    mx = max(a)
    print(max(1, 2 * mx - s + 1))""",
    # 2425 — elevator
    """def solve():
    import sys
    input = sys.stdin.readline

    n, s = map(int, input().split())
    people = [tuple(map(int, input().split())) for _ in range(n)]
    people.sort(reverse=True)
    cur_floor = s
    cur_time = 0
    for f, t in people:
        cur_time += cur_floor - f
        if cur_time < t:
            cur_time = t
        cur_floor = f
    cur_time += cur_floor
    print(cur_time)""",
    # 2313 — apples
    """def solve():
    import sys
    N, L = map(int, sys.stdin.readline().split())
    a = [L + i for i in range(N)]
    s = sum(a)
    best = None
    for v in a:
        val = s - v
        if best is None or abs(val - s) < abs(best - s):
            best = val
    print(best)""",
    # 1168 — bracket reorder cost
    """def solve():
    import sys
    input = sys.stdin.readline

    n = int(input())
    s = input().strip()
    if s.count('(') != s.count(')'):
        print(-1)
        return
    balance = 0
    ans = 0
    i = 0
    while i < n:
        if balance < 0:
            j = i
            while j < n and balance < 0:
                if s[j] == '(':
                    balance += 1
                else:
                    balance -= 1
                j += 1
            ans += j - i
            i = j
        else:
            if s[i] == '(':
                balance += 1
            else:
                balance -= 1
            i += 1
    print(ans)""",
]

assert len(GPT_CODES) == len(GPT_PROBLEM_ORDER) == 19


def write_gpt() -> None:
    out = DATA / "responses_gpt_5_1.jsonl"
    with out.open("w") as f:
        for pid, code in zip(GPT_PROBLEM_ORDER, GPT_CODES):
            row = {
                "problem_id": pid,
                "model": "gpt-5.1",
                "response_text": f"```python\n{code}\n```",
            }
            f.write(json.dumps(row) + "\n")
    print(f"Wrote {len(GPT_CODES)} → {out}")


# ---------------------------------------------------------------------------
# Sonnet 4 / Opus 4: paste already JSONL-shaped, just normalize and write.
# ---------------------------------------------------------------------------

SONNET_ROWS = [
    {"problem_id": "1453", "model": "claude-sonnet-4-20250514", "response_text": "Looking at this problem, I need to determine if all disks can be stacked on a single pillar.\n\nLet me think about the structure. The largest disk (radius n) must be the destination pillar's base, as it can't be moved onto anything. So the largest disk must end up at the bottom of the final stack.\n\n[truncated mid-thinking, no code fence]"},
    {"problem_id": "696", "model": "claude-sonnet-4-20250514", "response_text": "```python\ndef solve(x, y, n):\n    from math import gcd\n    best_a, best_b = 0, 1\n    best_diff = None\n    def update_best(a, b):\n        nonlocal best_a, best_b, best_diff\n        diff_num = abs(a * y - x * b)\n        if best_diff is None:\n            best_a, best_b, best_diff = a, b, (diff_num, b)\n            return\n        lhs = diff_num * best_diff[1]\n        rhs = best_diff[0] * b\n        if lhs < rhs:\n            best_a, best_b, best_diff = a, b, (diff_num, b)\n        elif lhs == rhs:\n            if b < best_b or (b == best_b and a < best_a):\n                best_a, best_b, best_diff = a, b, (diff_num, b)\n    # Stern-Brocot search truncated mid-flight\n```"},
    {"problem_id": "1138", "model": "claude-sonnet-4-20250514", "response_text": "```python\ndef solve(input_str):\n    lines = input_str.strip().split('\\n')\n    n, x = map(int, lines[0].split())\n    intervals = []\n    for i in range(1, n + 1):\n        l, r = map(int, lines[i].split())\n        intervals.append((l, r))\n    total_watched = 0\n    current_minute = 1\n    for l, r in intervals:\n        if current_minute < l:\n            skips = (l - current_minute) // x\n            current_minute += skips * x\n        total_watched += r - current_minute + 1\n        current_minute = r + 1\n    return total_watched\n```"},
    {"problem_id": "2982", "model": "claude-sonnet-4-20250514", "response_text": "```python\ndef solve():\n    import sys\n    input_data = sys.stdin.read().split()\n    n, x, y = int(input_data[0]), int(input_data[1]), int(input_data[2])\n    a = [int(input_data[i+3]) for i in range(n)]\n    if x > y:\n        print(n)\n    else:\n        count = sum(1 for ai in a if ai <= x)\n        print(count)\nsolve()\n```"},
    {"problem_id": "333", "model": "claude-sonnet-4-20250514", "response_text": "```python\ndef solve(n, s):\n    vowels = set('aeiouy')\n    result = []\n    for ch in s:\n        if result and result[-1] in vowels and ch in vowels:\n            continue\n        result.append(ch)\n    return ''.join(result)\n```"},
    {"problem_id": "1935", "model": "claude-sonnet-4-20250514", "response_text": "```python\ndef solve():\n    # Truncated mid-explanation, never reached final code.\n```"},
    {"problem_id": "1338", "model": "claude-sonnet-4-20250514", "response_text": "```python\ndef solve(input_str):\n    import sys\n    lines = input_str.strip().split('\\n')\n    idx = 0\n    n = int(lines[idx]); idx += 1\n    a = list(map(int, lines[idx].split())); idx += 1\n    m = int(lines[idx]); idx += 1\n    results = []\n    for _ in range(m):\n        k, pos = map(int, lines[idx].split()); idx += 1\n        indexed = sorted(enumerate(a), key=lambda x: (-x[1], x[0]))\n        chosen = sorted(indexed[:k], key=lambda x: x[0])\n        results.append(chosen[pos-1][1])\n    return '\\n'.join(map(str, results))\n```"},
    {"problem_id": "1421", "model": "claude-sonnet-4-20250514", "response_text": "```python\ndef solve(n, a):\n    order = [0] * (n + 1)\n    for i, count in enumerate(a):\n        student = i + 1\n        order[count] = student\n    return order[1:]\n\nif __name__ == \"__main__\":\n    n = int(input())\n    a = list(map(int, input().split()))\n    print(*solve(n, a))\n```"},
    {"problem_id": "1039", "model": "claude-sonnet-4-20250514", "response_text": "```python\ndef solve(input_data=None):\n    import sys\n    from bisect import bisect_left\n    if input_data is not None:\n        data = input_data.split()\n    else:\n        data = sys.stdin.read().split()\n    idx = 0\n    n = int(data[idx]); idx += 1\n    a = [int(data[idx+i]) for i in range(n)]; idx += n\n    first = {}\n    last = {}\n    for i, v in enumerate(a):\n        if v not in first:\n            first[v] = i\n        last[v] = i\n    first_positions = sorted(first.values())\n    total = 0\n    for L in last.values():\n        # Truncated mid-implementation\n        pass\n    return total\n```"},
    {"problem_id": "459", "model": "claude-sonnet-4-20250514", "response_text": "```python\ndef solve(n, m):\n    lo, hi = 0, (n + m) // 3\n    while lo < hi:\n        mid = (lo + hi + 1) // 2\n        x_lo = max(0, 2 * mid - n)\n        x_hi = min(mid, m - mid)\n        if x_lo <= x_hi:\n            lo = mid\n        else:\n            hi = mid - 1\n    return lo\n```"},
]


def write_sonnet() -> None:
    out = DATA / "responses_claude_sonnet_4_20250514.jsonl"
    with out.open("w") as f:
        for r in SONNET_ROWS:
            f.write(json.dumps(r) + "\n")
    print(f"Wrote {len(SONNET_ROWS)} → {out}")


OPUS_ROWS = [
    {"problem_id": "1453", "model": "claude-opus-4-20250514", "response_text": "```python\ndef solve():\n    n = int(input())\n    a = list(map(int, input().split()))\n    pos = a.index(max(a))\n    ok = True\n    for i in range(pos - 1, -1, -1):\n        if a[i] > a[i + 1]:\n            ok = False\n            break\n    for i in range(pos + 1, n):\n        if a[i] > a[i - 1]:\n            ok = False\n            break\n    print(\"YES\" if ok else \"NO\")\n```"},
    {"problem_id": "696", "model": "claude-opus-4-20250514", "response_text": "```python\ndef solve():\n    x, y, n = map(int, input().split())\n    best_a, best_b = 0, 1\n    best_diff = abs(x / y)\n    for b in range(1, n + 1):\n        a = round(x * b / y)\n        for ca in [max(0, a - 1), a, a + 1]:\n            if ca < 0:\n                continue\n            diff = abs(ca / b - x / y)\n            if diff < best_diff or (diff == best_diff and b < best_b) or (diff == best_diff and b == best_b and ca < best_a):\n                best_diff = diff\n                best_a = ca\n                best_b = b\n    print(f\"{best_a}/{best_b}\")\n```"},
    {"problem_id": "1138", "model": "claude-opus-4-20250514", "response_text": "```python\ndef solve():\n    n, x = map(int, input().split())\n    moments = []\n    for _ in range(n):\n        l, r = map(int, input().split())\n        moments.append((l, r))\n    total = 0\n    cur = 1\n    for l, r in moments:\n        gap = l - cur\n        cur += (gap // x) * x\n        total += l - cur\n        total += r - l + 1\n        cur = r + 1\n    print(total)\n```"},
    {"problem_id": "2982", "model": "claude-opus-4-20250514", "response_text": "```python\ndef solve():\n    n, x, y = map(int, input().split())\n    a = list(map(int, input().split()))\n    if x > y:\n        print(n)\n    else:\n        c = sum(1 for ai in a if ai <= x)\n        print((c + 1) // 2)\n```"},
    {"problem_id": "333", "model": "claude-opus-4-20250514", "response_text": "```python\ndef solve():\n    n = int(input())\n    s = input()\n    vowels = set('aeiouy')\n    result = []\n    for c in s:\n        if c in vowels and result and result[-1] in vowels:\n            continue\n        result.append(c)\n    print(''.join(result))\n```"},
    {"problem_id": "1935", "model": "claude-opus-4-20250514", "response_text": "```python\ndef solve():\n    n, k = map(int, input().split())\n    s = input()\n    res = []\n    cnt = 0\n    remaining = k // 2\n    for c in s:\n        if c == '(' and remaining > 0:\n            res.append('(')\n            remaining -= 1\n            cnt += 1\n        elif c == ')' and cnt > 0:\n            res.append(')')\n            cnt -= 1\n        if len(res) == k:\n            break\n    print(''.join(res))\n```"},
    {"problem_id": "1338", "model": "claude-opus-4-20250514", "response_text": "```python\ndef solve():\n    import sys\n    data = sys.stdin.read().split()\n    idx = 0\n    n = int(data[idx]); idx += 1\n    a = [int(data[idx + i]) for i in range(n)]; idx += n\n    m = int(data[idx]); idx += 1\n    out = []\n    for _ in range(m):\n        k = int(data[idx]); idx += 1\n        pos = int(data[idx]); idx += 1\n        indexed = sorted(range(n), key=lambda i: (-a[i], i))\n        chosen = sorted(indexed[:k])\n        out.append(str(a[chosen[pos - 1]]))\n    print('\\n'.join(out))\n```"},
    {"problem_id": "1421", "model": "claude-opus-4-20250514", "response_text": "```python\ndef solve():\n    n = int(input())\n    a = list(map(int, input().split()))\n    order = [0] * n\n    for i in range(n):\n        order[a[i] - 1] = i + 1\n    print(' '.join(map(str, order)))\n```"},
    {"problem_id": "1039", "model": "claude-opus-4-20250514", "response_text": "```python\ndef solve():\n    n = int(input())\n    a = list(map(int, input().split()))\n    first = {}\n    for i in range(n):\n        if a[i] not in first:\n            first[a[i]] = i\n    last = {}\n    for i in range(n - 1, -1, -1):\n        if a[i] not in last:\n            last[a[i]] = i\n    vals = list(first.keys())\n    count = 0\n    for p in vals:\n        fp = first[p]\n        for q in vals:\n            lq = last[q]\n            if fp < lq:\n                count += 1\n    print(count)\n```"},
    {"problem_id": "459", "model": "claude-opus-4-20250514", "response_text": "```python\ndef solve():\n    n, m = map(int, input().split())\n    lo, hi = 0, (n + m) // 3\n    while lo < hi:\n        mid = (lo + hi + 1) // 2\n        if 3 * mid <= n + m and mid <= n and mid <= m:\n            lo = mid\n        else:\n            hi = mid - 1\n    print(lo)\n```"},
    {"problem_id": "577", "model": "claude-opus-4-20250514", "response_text": "```python\ndef solve():\n    import sys\n    data = sys.stdin.read().split()\n    t = int(data[0])\n    results = []\n    for i in range(1, t + 1):\n        n = int(data[i])\n        count = 0\n        while n >= 2:\n            lo, hi = 1, 30000\n            while lo < hi:\n                mid = (lo + hi + 1) // 2\n                if mid * (3 * mid + 1) // 2 <= n:\n                    lo = mid\n                else:\n                    hi = mid - 1\n            h = lo\n            n -= h * (3 * h + 1) // 2\n            count += 1\n        results.append(str(count))\n    print('\\n'.join(results))\n```"},
    {"problem_id": "2065", "model": "claude-opus-4-20250514", "response_text": "```python\ndef solve():\n    n = int(input())\n    triangulars = set()\n    k = 1\n    while k * (k + 1) // 2 <= n:\n        triangulars.add(k * (k + 1) // 2)\n        k += 1\n    found = False\n    for t in triangulars:\n        if (n - t) in triangulars:\n            found = True\n            break\n    print(\"YES\" if found else \"NO\")\n```"},
    {"problem_id": "2650", "model": "claude-opus-4-20250514", "response_text": "```python\ndef solve():\n    n = int(input())\n    a = list(map(int, input().split()))\n    best = n\n    seen = set()\n    max_prefix = -1\n    for i in range(n):\n        if a[i] in seen:\n            break\n        seen.add(a[i])\n        max_prefix = i\n    if max_prefix == n - 1:\n        print(0)\n        return\n    seen2 = set()\n    min_suffix = n\n    for i in range(n - 1, -1, -1):\n        if a[i] in seen2:\n            break\n        seen2.add(a[i])\n        min_suffix = i\n    best = n - 1 - max_prefix\n    best = min(best, min_suffix)\n    for i in range(max_prefix + 1):\n        prefix_set = set(a[:i + 1])\n        j = n\n        suffix_set = set()\n        for jj in range(n - 1, i, -1):\n            if a[jj] in suffix_set or a[jj] in prefix_set:\n                j = jj + 1\n                break\n            suffix_set.add(a[jj])\n            j = jj\n        if j > i:\n            best = min(best, j - 1 - i)\n    print(best)\n```"},
    {"problem_id": "384", "model": "claude-opus-4-20250514", "response_text": "```python\ndef solve():\n    n = int(input())\n    a = list(map(int, input().split()))\n    total = sum(a)\n    if total % 2 == 1:\n        print(total)\n    else:\n        odds = [x for x in a if x % 2 == 1]\n        if odds:\n            print(total - min(odds))\n        else:\n            print(0)\n```"},
    {"problem_id": "2914", "model": "claude-opus-4-20250514", "response_text": "```python\ndef solve():\n    n = int(input())\n    chapters = []\n    for _ in range(n):\n        l, r = map(int, input().split())\n        chapters.append((l, r))\n    k = int(input())\n    count = 0\n    for l, r in chapters:\n        if k <= r:\n            count += 1\n    print(count)\n```"},
    {"problem_id": "2071", "model": "claude-opus-4-20250514", "response_text": "```python\ndef solve():\n    n = int(input())\n    a = list(map(int, input().split()))\n    M = max(a)\n    S = sum(a)\n    z = max(1, 2 * M - S + 1)\n    print(z)\n```"},
    {"problem_id": "2425", "model": "claude-opus-4-20250514", "response_text": "```python\ndef solve():\n    n, s = map(int, input().split())\n    passengers = []\n    for _ in range(n):\n        f, t = map(int, input().split())\n        passengers.append((f, t))\n    ans = s\n    for f, t in passengers:\n        ans = max(ans, t + f)\n    print(ans)\n```"},
    {"problem_id": "2313", "model": "claude-opus-4-20250514", "response_text": "```python\ndef solve():\n    N, L = map(int, input().split())\n    total = N * L + N * (N - 1) // 2\n    best = None\n    best_abs = float('inf')\n    for i in range(N):\n        f = L + i\n        if abs(f) < best_abs or (abs(f) == best_abs and f < best):\n            best_abs = abs(f)\n            best = f\n    print(total - best)\n```"},
    {"problem_id": "1168", "model": "claude-opus-4-20250514", "response_text": "```python\ndef solve():\n    n = int(input())\n    s = input()\n    opens = s.count('(')\n    closes = s.count(')')\n    if opens != closes:\n        print(-1)\n        return\n    balance = 0\n    cost = 0\n    start = -1\n    for i in range(n):\n        if s[i] == '(':\n            balance += 1\n        else:\n            balance -= 1\n        if balance < 0 and start == -1:\n            start = i\n        if balance == 0 and start != -1:\n            cost += i - start + 1\n            start = -1\n    print(cost)\n```"},
]


def write_opus() -> None:
    out = DATA / "responses_claude_opus_4_20250514.jsonl"
    with out.open("w") as f:
        for r in OPUS_ROWS:
            f.write(json.dumps(r) + "\n")
    print(f"Wrote {len(OPUS_ROWS)} → {out}")


if __name__ == "__main__":
    write_gpt()
    write_sonnet()
    write_opus()
