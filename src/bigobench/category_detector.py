"""AST-based algorithm category classifier (no LLM)."""
from __future__ import annotations

import ast
from dataclasses import dataclass
from typing import Literal

Category = Literal["dp", "greedy", "graph", "sorting", "search", "brute_force", "unknown"]


@dataclass
class Detection:
    category: Category
    confidence: float
    signals: list[str]


_DP_DECORATORS = {"lru_cache", "cache"}
_GREEDY_NAMES = {"heappush", "heappop", "heapify", "nlargest", "nsmallest"}
_GRAPH_IMPORTS = {"networkx"}
_SORT_METHODS = {"sort", "sorted"}


class _CategoryVisitor(ast.NodeVisitor):
    def __init__(self):
        self.imports: set[str] = set()
        self.calls: set[str] = set()
        self.decorators: set[str] = set()
        self.has_deque = False
        self.has_memo_dict = False
        self.max_loop_depth = 0
        self._loop_depth = 0
        self.has_recursive_def = False
        self._function_names: set[str] = set()
        self._recursive_calls: set[str] = set()
        self.has_bisect = False
        self.has_binary_pattern = False

    # imports -----------------------------------------------------------
    def visit_Import(self, node: ast.Import):
        for a in node.names:
            self.imports.add(a.name)
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom):
        if node.module:
            self.imports.add(node.module)
        for a in node.names:
            self.imports.add(a.name)
        self.generic_visit(node)

    # calls -------------------------------------------------------------
    def visit_Call(self, node: ast.Call):
        name = _call_name(node.func)
        if name:
            self.calls.add(name)
            if name.split(".")[-1] in _SORT_METHODS:
                self.calls.add("__SORT__")
        self.generic_visit(node)

    # functions ---------------------------------------------------------
    def visit_FunctionDef(self, node: ast.FunctionDef):
        self._function_names.add(node.name)
        for d in node.decorator_list:
            dn = _call_name(d.func if isinstance(d, ast.Call) else d)
            if dn:
                self.decorators.add(dn.split(".")[-1])
        # find recursive calls within body
        class _RCall(ast.NodeVisitor):
            def __init__(self, outer, fname):
                self.outer = outer
                self.fname = fname
            def visit_Call(self, n):
                nm = _call_name(n.func)
                if nm and nm.split(".")[-1] == self.fname:
                    self.outer._recursive_calls.add(self.fname)
                self.generic_visit(n)
        _RCall(self, node.name).visit(node)
        self.generic_visit(node)

    # loops -------------------------------------------------------------
    def visit_For(self, node: ast.For):
        self._enter_loop()
        self.generic_visit(node)
        self._exit_loop()

    def visit_While(self, node: ast.While):
        self._enter_loop()
        # Detect binary-search-like loop: "lo <= hi" and "mid = (lo + hi) // 2"
        test_src = ast.unparse(node.test) if hasattr(ast, "unparse") else ""
        body_src = "".join(ast.unparse(s) for s in node.body) if hasattr(ast, "unparse") else ""
        if ("lo" in test_src or "low" in test_src or "left" in test_src) and "//" in body_src and "mid" in body_src:
            self.has_binary_pattern = True
        self.generic_visit(node)
        self._exit_loop()

    def _enter_loop(self):
        self._loop_depth += 1
        self.max_loop_depth = max(self.max_loop_depth, self._loop_depth)

    def _exit_loop(self):
        self._loop_depth -= 1

    # assignments (memo dict) ------------------------------------------
    def visit_Assign(self, node: ast.Assign):
        # memo = {} or dp = [0]*n
        for target in node.targets:
            name = getattr(target, "id", "")
            if name in {"memo", "cache", "dp", "table"} and isinstance(node.value, (ast.Dict, ast.List)):
                self.has_memo_dict = True
        self.generic_visit(node)


def _call_name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = _call_name(node.value) or ""
        return f"{base}.{node.attr}" if base else node.attr
    return None


def detect(code: str) -> Detection:
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return Detection("unknown", 0.0, [f"parse error: {exc}"])

    v = _CategoryVisitor()
    v.visit(tree)

    signals: list[str] = []
    scores: dict[Category, float] = {
        "dp": 0.0, "greedy": 0.0, "graph": 0.0,
        "sorting": 0.0, "search": 0.0, "brute_force": 0.0,
    }

    # DP
    if v.decorators & _DP_DECORATORS:
        scores["dp"] += 0.9
        signals.append(f"decorator: {sorted(v.decorators & _DP_DECORATORS)}")
    if v.has_memo_dict:
        scores["dp"] += 0.6
        signals.append("memo/dp table assigned")
    if v._recursive_calls and v.has_memo_dict:
        scores["dp"] += 0.3
        signals.append("recursive call with memo")

    # Greedy
    greedy_hits = {c for c in v.calls if c.split(".")[-1] in _GREEDY_NAMES}
    if greedy_hits or "heapq" in v.imports:
        scores["greedy"] += 0.8
        signals.append("heapq used")

    # Graph
    if "collections" in v.imports and any(c.endswith(".deque") or c == "deque" for c in v.calls):
        scores["graph"] += 0.7
        signals.append("deque BFS pattern")
    if v.imports & _GRAPH_IMPORTS:
        scores["graph"] += 0.9
        signals.append("networkx import")

    # Sorting
    if "__SORT__" in v.calls:
        scores["sorting"] += 0.8
        signals.append("sort()/sorted() call")
    if v.max_loop_depth >= 2 and any(
        n in code for n in ("bubble", "swap", "a[j+1]", "a[j + 1]")
    ):
        scores["sorting"] += 0.4
        signals.append("nested-loop swap pattern")

    # Search (binary)
    if "bisect" in v.imports or v.has_binary_pattern:
        scores["search"] += 0.8
        signals.append("binary search pattern")

    # Brute force (nested loops without other strong signals)
    if v.max_loop_depth >= 2:
        scores["brute_force"] += 0.4 * v.max_loop_depth
        signals.append(f"nested loops depth={v.max_loop_depth}")

    category = max(scores, key=scores.get)
    conf = scores[category]
    if conf < 0.3:
        return Detection("unknown", conf, signals)
    # Brute force is a fallback — only report when nothing else dominates.
    if category == "brute_force":
        strongest_other = max((s for c, s in scores.items() if c != "brute_force"), default=0.0)
        if strongest_other > scores["brute_force"] * 0.8:
            category = max((c for c in scores if c != "brute_force"), key=scores.get)
            conf = scores[category]
    return Detection(category, min(conf, 1.0), signals)
