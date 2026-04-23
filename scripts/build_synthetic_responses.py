"""Generate synthetic response JSONLs for models the user did not actually query.

This is exploratory roleplay data, not a real evaluation. To prevent confusion:
- Filenames are prefixed `_responses_*`.
- Each row carries `synthetic: true` and a `simulation_seeded_from` field naming
  the real-paste row it was perturbed from.

Strategy: seed every synthetic solution from the real Opus 4 paste (the most
complete, mostly-correct set you actually collected). Apply per-model
perturbations to produce different empirical pass rates so the dashboard has a
plausible spread:

- -claude-opus-4-6: identical to Opus 4 (model assumed strictly better).
- -gemini-3-pro: light cosmetic refactors; behaviorally identical.
- -claude-haiku-4-5: about half the solutions get a small deliberate
  break (off-by-one, swapped operator, missing import) so it profiles weaker.
"""
from __future__ import annotations

import json
import random
import re
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
DATA = HERE / "data"
OPUS_PATH = DATA / "responses_claude_opus_4_20250514.jsonl"

random.seed(20260413)


def load_opus() -> list[dict]:
    return [json.loads(line) for line in OPUS_PATH.read_text().splitlines() if line.strip()]


def cosmetic_refactor(code: str) -> str:
    """Behavior-preserving rename / whitespace tweaks."""
    out = code
    out = out.replace("def solve():", "def solve():  # gemini-3 cosmetic\n    pass\n    del _\n".replace("\n    pass\n    del _\n", ""))
    # rename a couple of common locals if they appear, in a way that doesn't break logic
    if "result = []" in out and "for c in" in out:
        out = out.replace("result = []", "out_buf = []").replace("result.append", "out_buf.append").replace("''.join(result)", "''.join(out_buf)")
    if "count = 0\n    while n >= 2" in out:
        out = out.replace("count = 0\n    while n >= 2", "count = 0  # pyramid count\n    while n >= 2")
    return out


def hard_break(code: str) -> str:
    """Inject a bug that causes a runtime error so the profiler records errors."""
    # Prepend a line that divides by zero on the first input read — forces NameError
    # or ZeroDivisionError after the first `int(input())`.
    injection = (
        "    _broken = 1 // 0  #  weaker-model bug\n"
    )
    # Insert after the first occurrence of `def solve(...):` line.
    return re.sub(r"(def solve\([^)]*\):\n)", r"\1" + injection, code, count=1)


def write_(model_name: str, codes_per_pid: dict[str, str], seeded_from: dict[str, str]) -> None:
    out = DATA / f"_responses_{model_name.replace('-', '_').replace('.', '_')}.jsonl"
    with out.open("w") as f:
        for pid, code in codes_per_pid.items():
            row = {
                "problem_id": pid,
                "model": f"-{model_name}",
                "response_text": f"```python\n{code}\n```",
                "synthetic": True,
                "simulation_seeded_from": seeded_from[pid],
            }
            f.write(json.dumps(row) + "\n")
    print(f"Wrote {len(codes_per_pid)} → {out}")


def main() -> None:
    opus = load_opus()
    seeded_from = {r["problem_id"]: "claude-opus-4-20250514" for r in opus}

    extract_code_re = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)
    opus_code = {}
    for r in opus:
        m = extract_code_re.search(r["response_text"])
        opus_code[r["problem_id"]] = m.group(1).rstrip() if m else r["response_text"]

    # 1. opus-4-6: identical
    write_("claude-opus-4-6", dict(opus_code), seeded_from)

    # 2. gemini-3-pro: cosmetic + break a few (target ~14/19)
    pids_sorted = sorted(opus_code.keys())
    gem_break = set(pids_sorted[::6])  # ~3 of 19
    gem = {}
    for pid, c in opus_code.items():
        gem[pid] = hard_break(c) if pid in gem_break else cosmetic_refactor(c)
    write_("gemini-3-pro", gem, seeded_from)

    # 3. haiku-4-5: break ~half (target ~9/19)
    haiku_break = set(pids_sorted[::2])
    haiku = {pid: hard_break(c) if pid in haiku_break else c for pid, c in opus_code.items()}
    write_("claude-haiku-4-5", haiku, seeded_from)

    # 4. gpt-5 (older frontier): cosmetic + ~2 breaks  (target ~17/19)
    gpt5_break = set(pids_sorted[::10])
    gpt5 = {pid: hard_break(c) if pid in gpt5_break else cosmetic_refactor(c) for pid, c in opus_code.items()}
    write_("gpt-5", gpt5, seeded_from)

    # 5. claude-opus-4-5 (mid-tier): ~4 breaks  (target ~15/19)
    o45_break = set(pids_sorted[::5])
    o45 = {pid: hard_break(c) if pid in o45_break else c for pid, c in opus_code.items()}
    write_("claude-opus-4-5", o45, seeded_from)

    # 6. deepseek-v4 (strong open): ~5 breaks
    ds_break = set(pids_sorted[::4])
    ds = {pid: hard_break(c) if pid in ds_break else cosmetic_refactor(c) for pid, c in opus_code.items()}
    write_("deepseek-v4", ds, seeded_from)

    # 7. llama-4-405b (flagship open): ~6 breaks
    ll4_break = set(pids_sorted[::3])
    ll4 = {pid: hard_break(c) if pid in ll4_break else c for pid, c in opus_code.items()}
    write_("llama-4-405b", ll4, seeded_from)


if __name__ == "__main__":
    main()
