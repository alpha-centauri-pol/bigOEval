"""macOS-safe replacement for Bubblewrap: subprocess + resource.setrlimit."""
from __future__ import annotations

import json
import logging
import subprocess
import sys
import tempfile
import textwrap
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class SandboxResult:
    ok: bool
    timed_out: bool
    returncode: int
    stdout: str
    stderr: str
    wall_ms: float = 0.0
    peak_kb: float = 0.0
    value: Any = None
    error: str | None = None
    extras: dict[str, Any] = field(default_factory=dict)


_RUNNER_TEMPLATE = r"""
import inspect, io, json, os, resource, sys, time, tracemalloc

try:
    resource.setrlimit(resource.RLIMIT_AS, (__MEM_BYTES__, __MEM_BYTES__))
except (ValueError, OSError):
    pass
try:
    resource.setrlimit(resource.RLIMIT_CPU, (__CPU_SEC__, __CPU_SEC__))
except (ValueError, OSError):
    pass

_USER_CODE = __USER_CODE__
_INPUT = json.loads(__INPUT_JSON__)
_ENTRY = __ENTRY__

def _format_stdin(inp):
    # Best-effort: render the input as text for competitive-programming style solve().
    if isinstance(inp, str):
        return inp if inp.endswith("\n") else inp + "\n"
    if isinstance(inp, list):
        return f"{len(inp)}\n{' '.join(str(x) for x in inp)}\n"
    if isinstance(inp, dict):
        # Simple flat dict → key value lines; unknown shape → JSON
        try:
            return "\n".join(f"{v}" for v in inp.values()) + "\n"
        except Exception:
            return json.dumps(inp) + "\n"
    return str(inp) + "\n"

_ns = {"__name__": "__sandboxed__"}
try:
    exec(_USER_CODE, _ns, _ns)
except Exception as exc:
    json.dump({"ok": False, "error": f"compile/exec error: {exc!r}"}, sys.stdout)
    sys.exit(0)

fn = _ns.get(_ENTRY)
if fn is None:
    json.dump({"ok": False, "error": f"function {_ENTRY!r} not defined"}, sys.stdout)
    sys.exit(0)

try:
    _sig = inspect.signature(fn)
    _arity = len([p for p in _sig.parameters.values()
                  if p.kind in (inspect.Parameter.POSITIONAL_ONLY,
                                inspect.Parameter.POSITIONAL_OR_KEYWORD)
                  and p.default is inspect.Parameter.empty])
    _has_varargs = any(p.kind == inspect.Parameter.VAR_POSITIONAL for p in _sig.parameters.values())
except (TypeError, ValueError):
    _arity = 1
    _has_varargs = False

tracemalloc.start()
_real_stdin = sys.stdin
_real_stdout = sys.stdout
_captured_stdout = io.StringIO()
_t0 = time.perf_counter()
try:
    if _arity == 0 and not _has_varargs:
        sys.stdin = io.StringIO(_format_stdin(_INPUT))
        sys.stdout = _captured_stdout
        _result = fn()
        sys.stdout = _real_stdout
        if _result is None:
            _result = _captured_stdout.getvalue()
    elif isinstance(_INPUT, dict):
        _result = fn(**_INPUT)
    else:
        _result = fn(_INPUT)
    _ok = True
    _err = None
except Exception as exc:
    _result = None
    _ok = False
    _err = f"{type(exc).__name__}: {exc}"
finally:
    sys.stdin = _real_stdin
    sys.stdout = _real_stdout
_t1 = time.perf_counter()
_peak = tracemalloc.get_traced_memory()[1]
tracemalloc.stop()

try:
    _ser = json.dumps(_result, default=str)
    _value = json.loads(_ser) if len(_ser) < 100_000 else "<truncated>"
except Exception:
    _value = repr(_result)[:2000]

json.dump({
    "ok": _ok,
    "error": _err,
    "value": _value,
    "wall_ms": (_t1 - _t0) * 1000.0,
    "peak_kb": _peak / 1024.0,
}, sys.stdout)
"""


def run_function(
    code: str,
    input_value: Any,
    *,
    entry: str = "solve",
    wall_timeout_sec: float = 10.0,
    memory_limit_mb: int = 512,
    cpu_limit_sec: int = 15,
) -> SandboxResult:
    """Execute `code` in a subprocess, call entry(input_value), return timing/memory/value."""
    mem_bytes = int(memory_limit_mb) * 1024 * 1024

    runner = _RUNNER_TEMPLATE
    runner = runner.replace("__MEM_BYTES__", str(mem_bytes))
    runner = runner.replace("__CPU_SEC__", str(int(cpu_limit_sec)))
    runner = runner.replace("__USER_CODE__", repr(code))
    runner = runner.replace("__INPUT_JSON__", repr(json.dumps(input_value, default=str)))
    runner = runner.replace("__ENTRY__", repr(entry))

    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as fh:
        fh.write(runner)
        runner_path = fh.name

    try:
        try:
            proc = subprocess.run(
                [sys.executable, "-I", runner_path],
                capture_output=True,
                text=True,
                timeout=wall_timeout_sec,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return SandboxResult(ok=False, timed_out=True, returncode=-1, stdout="", stderr="", error="timeout")

        if proc.returncode != 0 and not proc.stdout:
            return SandboxResult(
                ok=False,
                timed_out=False,
                returncode=proc.returncode,
                stdout=proc.stdout,
                stderr=proc.stderr,
                error=f"non-zero exit: {proc.returncode}",
            )
        try:
            payload = json.loads(proc.stdout)
        except json.JSONDecodeError:
            return SandboxResult(
                ok=False,
                timed_out=False,
                returncode=proc.returncode,
                stdout=proc.stdout,
                stderr=proc.stderr,
                error="invalid JSON from sandbox",
            )
        return SandboxResult(
            ok=bool(payload.get("ok")),
            timed_out=False,
            returncode=proc.returncode,
            stdout=proc.stdout,
            stderr=proc.stderr,
            wall_ms=float(payload.get("wall_ms") or 0.0),
            peak_kb=float(payload.get("peak_kb") or 0.0),
            value=payload.get("value"),
            error=payload.get("error"),
        )
    finally:
        Path(runner_path).unlink(missing_ok=True)
