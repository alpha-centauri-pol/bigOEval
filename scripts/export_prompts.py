"""Export synthesis prompts as a single markdown file for manual copy-paste.

Usage:
    python scripts/export_prompts.py [--n 20] [--out data/prompts.md]

Paste each ## Problem block into the chat UI of Gemini 3 / Opus 4.6 / GPT 5.1,
collect the responses into data/responses_<model>.jsonl (one JSON object per line,
keys: problem_id, model, response_text), then run scripts/score_external.py.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "src"))

from bigobench.data_layer import load_subset  # noqa: E402
from bigobench.prompt_engine import SYSTEM, synthesis  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--subset", default=str(HERE / "data/subset.jsonl"))
    ap.add_argument("--out", default=str(HERE / "data/prompts.md"))
    args = ap.parse_args()

    problems = load_subset(args.subset)[: args.n]

    lines: list[str] = []
    lines.append("# BigO(Bench) Synthesis Prompts")
    lines.append("")
    lines.append("Paste each prompt block (system + user) into the target model.")
    lines.append("Collect responses into `data/responses_<model>.jsonl` with")
    lines.append("`{\"problem_id\": \"...\", \"model\": \"...\", \"response_text\": \"...\"}` per line.")
    lines.append("")
    lines.append(f"## System prompt (shared)")
    lines.append("")
    lines.append("```")
    lines.append(SYSTEM)
    lines.append("```")
    lines.append("")
    for p in problems:
        prompt = synthesis(p.description)
        lines.append(f"## Problem {p.problem_id}")
        lines.append("")
        lines.append(f"- reference time: `{p.time_class}`  space: `{p.space_class}`  difficulty: `{p.difficulty}`")
        lines.append("")
        lines.append("```")
        lines.append(prompt.user)
        lines.append("```")
        lines.append("")

    Path(args.out).write_text("\n".join(lines))
    # Also emit a machine-readable JSONL so downstream tools can see the exact prompt.
    jsonl_path = Path(args.out).with_suffix(".jsonl")
    with jsonl_path.open("w") as f:
        for p in problems:
            prompt = synthesis(p.description)
            f.write(json.dumps({
                "problem_id": p.problem_id,
                "system": prompt.system,
                "user": prompt.user,
                "reference_time": p.time_class,
                "reference_space": p.space_class,
            }) + "\n")
    print(f"Wrote {len(problems)} prompts → {args.out} and {jsonl_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
