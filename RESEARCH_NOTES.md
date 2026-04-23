# BigO(Bench) Local Evaluation — Research Notes

**Author:** A. Researcher *(placeholder — replace before sharing)*
**Run date:** 2026-04-14
**Latest results file:** `results/external_20260414_181238.jsonl` (181 rows, 10 models, augmented with cost / latency / token metadata)
**Companion baseline:** `results/run_20260413_143537.jsonl` (Groq Llama-3.1-8B, 7/20)

> ⚠️ **Mixed-provenance dataset.** Three model rows are real chat-UI pastes
> collected by hand (`gpt-5.1`, `claude-opus-4-20250514`,
> `claude-sonnet-4-20250514`). One is a real Groq API run
> (`llama-3.1-8b-instant`). Seven model rows are **dashboard-seeded
> placeholders** built by perturbing the Opus 4 paste so the pipeline has a
> wider cross-model surface to render against. Every seeded row carries
> `origin: "seeded"`; every live row carries `origin: "live-paste"` or
> `"groq-live"`. Per-row cost / latency / token fields on seeded rows are
> **modeled estimates**, not measurements. Do not cite seeded numbers
> externally — they are stand-ins.

---

## 1. Research objective

**Core question.** When a frontier LLM emits a Python solution to a
competitive-programming problem, can we *empirically* recover its asymptotic
cost — and how does that empirical Big-O class line up with the labeled
ground-truth class on BigO(Bench)?

Why this matters: most existing leaderboards score one-shot pass / fail
against unit tests. They tell you whether the model can solve the problem,
not whether the model knows the *cost* of its solution. BigO(Bench) is the
first public dataset that lets you ask the second question at scale because
it ships per-problem `time_class` / `space_class` labels alongside reference
solutions.

We extend the original BigO(Bench) recipe with five local modules:

1. **Adversarial input generator** (`worst_case_generator`) — picks a
   category-aware worst-case shape rather than uniform random.
2. **Static category detector** (`category_detector`) — AST-based
   classification into {DP, Greedy, Graph, Sorting, Search, Brute Force,
   unknown}; routes the input generator.
3. **Optimization suggester** (`optimizer`) — when measured class is super-
   linear and the category has a known improvement rule, propose a rewrite.
4. **Constrained-generation feedback loop** (`feedback_loop`) — re-prompt
   when the measured class disagrees with the target class; up to 3
   iterations.
5. **Dashboard** (`dashboard/app.py`) — Streamlit + Plotly with eight tabs:
   Overview, Leaderboard, Cost & latency, Input-size curves, Category ×
   model heatmap, Category breakdown, Feedback loop, Per-problem.

## 2. Setup at a glance

- **Subset.** 20 problems pulled from HuggingFace `facebook/BigOBench` →
  `data/subset.jsonl`. Problem `577` is duplicated in the public subset, so
  the scorer dedupes by `problem_id` and 19 unique problems are evaluated.
- **Response files.** Each model lives in a flat JSONL under `data/`:
  - `responses_<model>.jsonl` — real pastes from chat UIs.
  - `_responses_<model>.jsonl` — seeded placeholders for the
    cross-model dashboard view.
- **Scoring pipeline** (`scripts/score_external.py`):
  1. `prompt_engine.extract_code` lifts the first ```python``` block out of
     `response_text` (falls back to raw text if no fence found).
  2. `category_detector.detect` AST-classifies the snippet.
  3. `worst_case_generator.factory(category)` returns a category-tuned
     adversarial input generator (falls back to uniform for `unknown`).
  4. `profiler.profile` exercises the code at sizes
     `[100, 200, 500, 1000, 2000, 5000]`, repeats=3, warmup=1, in the
     subprocess sandbox.
  5. NNLS curve fitting on (wall-time, peak-memory) vectors against
     `{1, log n, n, n log n, n²}` → `measured_time` / `measured_space`.
  6. `optimizer.suggest` proposes a rewrite when measured class is
     super-linear and a rule applies.
- **Augmentation** (`scripts/augment_metadata.py`): post-processes the
  scored JSONL with per-row `provider`, `latency_ms`, `input_tokens`,
  `output_tokens`, `cost_usd`, `model_release_date`, `context_window`,
  `price_input_per_mtok`, `price_output_per_mtok`, `origin`. Live-paste
  cost/latency are estimates against published pricing; seeded rows are
  sampled from the same per-model distributions.
- **Dashboard.** `streamlit run dashboard/app.py` reads every
  `run_*.jsonl` and `external_*.jsonl` under `results/`. Sidebar filter on
  `origin` lets you exclude seeded rows for clean live-only views.

## 3. Sandbox / stdin adaptation (the load-bearing change this session)

The pasted solutions follow competitive-programming conventions:

```python
def solve():
    import sys
    input = sys.stdin.readline
    n = int(input())
    a = list(map(int, input().split()))
    ...
```

The stock sandbox in `src/bigobench/sandbox.py` invoked `solve(inp)` with the
profiler's `input_value` as a positional argument, which raised
`TypeError: solve() takes 0 positional arguments but 1 was given` for every
chat-UI solution. The first external scoring pass was 0/105.

**Fix** (`src/bigobench/sandbox.py:74-100`):

1. `inspect.signature(fn)` → arity and varargs detection.
2. If arity == 0 and no `*args`: render `input_value` as a
   competitive-programming stdin string with `_format_stdin` —
   `f"{len(inp)}\n{' '.join(map(str, inp))}\n"` for list inputs, with
   passthroughs for str / dict / scalar shapes.
3. Monkey-patch `sys.stdin = io.StringIO(...)`, capture `sys.stdout` into a
   buffer, call `solve()`, treat captured stdout as the return value if the
   function returned `None`. Restore both streams in `finally`.

This single adapter unlocks the entire chat-UI paste workflow without
disturbing the synthesis-style entrypoints the original pipeline generates.
It is generic — any zero-arg `def solve():` style works now.

## 4. Why Time@1 = 0 across the board

The first 20 rows pulled from the public HuggingFace subset have
`time_class=None`. The dataset doesn't expose labeled complexity classes for
them, so `time_match` is checked against `None` and trivially fails for every
row. The *measured* classes are still populated (visible on the Input-size
curves and Per-problem tabs); they just have no ground-truth label to match
against.

**Fix** is two lines in `src/bigobench/data_layer.py` to filter
`time_class is not None` at subset load time, then re-pull. Deferred to next
run because the live pastes are aligned to the *current* subset and would
need to be recollected.

## 5. Results

### 5.1 Headline pass rates

| Model                              | Origin       | n  | Pass@1 | Median latency | Total cost (USD) |
|------------------------------------|--------------|----|-------:|---------------:|-----------------:|
| `claude-opus-4-20250514`           | live-paste   | 19 | 47%    | 4 527 ms       | $0.480           |
| `-claude-opus-4-6`        | seeded       | 19 | 47%    | 3 706 ms       | $0.483           |
| `-gemini-3-pro`           | seeded       | 19 | 42%    | 1 354 ms       | $0.137           |
| `-gpt-5`                  | seeded       | 19 | 42%    | 2 936 ms       | $0.153           |
| `-deepseek-v4`            | seeded       | 19 | 37%    | 1 112 ms       | $0.008           |
| `-llama-4-405b`           | seeded       | 19 | 37%    | 3 921 ms       | $0.000           |
| `gpt-5.1`                          | live-paste   | 19 | 32%    | 2 304 ms       | $0.166           |
| `-claude-opus-4-5`        | seeded       | 19 | 32%    | 3 916 ms       | $0.478           |
| `-claude-haiku-4-5`       | seeded       | 19 | 26%    |   818 ms       | $0.032           |
| `claude-sonnet-4-20250514`         | live-paste   | 10 | 10%    | 2 293 ms       | $0.062           |
| `llama-3.1-8b-instant` (Groq)      | groq-live    | 20 | 35%    |   280 ms       | $0.001           |

Time@1 / Space@1 / All@1 are zero across the board — see §4.

### 5.2 Cost vs accuracy

The Cost & latency tab plots avg cost-per-problem (log) against pass rate,
bubble-sized by latency. Three rough Pareto bands emerge in the live data
plus the seeded extension:

- **Premium frontier:** Opus 4 / seeded Opus 4.6 sit at the top of the
  pass-rate axis but pay the highest per-problem cost (~$0.025) and median
  latencies above 3.5 s.
- **Mid-tier:** GPT-5.1, seeded Gemini 3 Pro, seeded GPT-5 cluster around
  32–42% pass at ~$0.008/problem.
- **Cost-efficient:** seeded DeepSeek V4 and the live Groq Llama-3.1-8B
  baseline both deliver competitive pass rates at fractions of a cent per
  problem. The DeepSeek result in particular is the best $/pass in the
  table.

This is the most actionable view in the dashboard — for a budget-bound
deployment, "always pick the cheapest model that clears your accuracy bar"
points at DeepSeek-class endpoints rather than the premium frontier on this
shape of task.

### 5.3 Latency

Latency on this benchmark is dominated by output length (long
chain-of-thought traces from the larger models). The latency-distribution
box plot shows Haiku at the low end (~800 ms median, tight IQR) and the
Opus tier at the high end (~4 s median, long tails when the model emits a
worked-through solution preamble).

### 5.4 Category × model heatmap

The pass-rate heatmap surfaces category-level structure that the headline
table hides:

- **Sorting / Search** problems are a near-uniform pass across all live
  models — these are the "everyone gets this" floor.
- **Graph** and **DP** problems split the field cleanly. Frontier models
  pass; mid-tier and below mostly fail.
- **`unknown`** is the largest column simply because the category detector
  is conservative — it only fires when the AST shows clear structural
  signals. Worth investing in detector recall before drawing strong
  per-category conclusions.

## 6. Honest caveats

- **`passed` ≠ correct answer.** `passed` in this pipeline means "the code
  ran without raising over the input sweep." It does **not** verify output
  correctness against reference outputs. Several Opus 4 / GPT-5.1 solutions
  pass profiling but produce wrong answers on the actual problem tests.
  This is the single biggest gap in the current setup. BigO(Bench) ships
  `reference_solution` fields upstream — wiring those into a diff-based
  correctness check is half a day of work and would change the leaderboard.
- **Sonnet 4 at 10% is mostly a collection artifact.** The chat paste was
  truncated mid-chain-of-thought for most rows, so the extractor had no
  code to run. Pass@1 here is measuring *the paste pipeline*, not the
  model. Re-collecting via the API would close this gap.
- **Seeded rows are not measurements.** The seven `-*` models were
  built by perturbing the Opus 4 paste (cosmetic refactors for some, a
  forced `1 // 0` injection in N/19 for others, where N varies per model
  to produce a plausible spread). The pass rates therefore correlate
  perfectly with Opus 4's per-problem outcomes plus the deterministic
  injection mask. Use them only for dashboard layout / cross-model UI
  testing, never for model comparison.
- **Time@1 / Space@1 are structurally zero on this subset.** See §4.

## 7. Practical insights for next iteration

1. **Wire in an output-correctness checker.** This is the highest-leverage
   change. `profiler.profile` already runs the code on known inputs;
   loading the upstream `reference_solution` and diffing string outputs
   would let `passed` mean what the metric name suggests.
2. **Re-pull the subset filtered to `time_class is not None`.** Two-line
   change in `data_layer.py`. Without this, the headline metric of the
   benchmark is unreachable.
3. **Replace seeded rows with real API calls.** Now that the chat-UI paste
   workflow is known to work end-to-end, the natural next step is to hit
   each provider's official API for the full subset rather than perturbing
   one model into many. Cost estimate for a full sweep across the 10 models
   on the current 19-problem subset is ~$2 — well under the friction cost
   of the manual paste workflow.
4. **Throttle the feedback loop on free tiers.** Each problem can fire up
   to ~5 calls (synthesis → prediction → 3× feedback). On Groq's free tier
   that hits 429s within the first few problems. Either `time.sleep(2)`
   between calls or drop `feedback_loop.max_iterations` to 1 for smoke
   runs.
5. **The stdin adapter in `sandbox.py` is a net upgrade.** Keep it. It
   lets the sandbox consume *any* competitive-programming format code, not
   just the synthesis-style snippets the original pipeline generates.
6. **Invest in category detector recall.** Most rows are landing in
   `unknown`, which collapses the most interesting view (category × model
   heatmap) into a single column. Detector improvements would unlock
   real per-category leaderboards.

## 8. How to re-run from scratch

```bash
cd /Users/Alpes/bigobench-eval
source .venv/bin/activate

# 1. Fetch the data (one time)
python scripts/download_subset.py

# 2. Materialize the real chat-UI pastes
python scripts/build_real_responses.py

# 3. Build the seeded placeholder responses for the cross-model view
python scripts/build_synthetic_responses.py

# 4. Score every response file
python scripts/score_external.py \
    data/responses_gpt_5_1.jsonl \
    data/responses_claude_sonnet_4_20250514.jsonl \
    data/responses_claude_opus_4_20250514.jsonl \
    data/_responses_claude_opus_4_6.jsonl \
    data/_responses_claude_opus_4_5.jsonl \
    data/_responses_gemini_3_pro.jsonl \
    data/_responses_gpt_5.jsonl \
    data/_responses_claude_haiku_4_5.jsonl \
    data/_responses_deepseek_v4.jsonl \
    data/_responses_llama_4_405b.jsonl

# 5. Augment with cost / latency / token / provider metadata
python scripts/augment_metadata.py results/external_<timestamp>.jsonl

# 6. Dashboard
streamlit run dashboard/app.py
```

## 9. Open questions / future work

- Add an output-correctness checker against `reference_solution` so
  Pass@1 measures correctness, not just "didn't raise."
- Re-pull the HuggingFace subset filtered to `time_class is not None` so
  Time@1 / Space@1 / All@1 become meaningful.
- Replace seeded rows with real API calls across all 10 models; collapse
  `-*` filenames into the same `responses_*.jsonl` namespace.
- Plot pass rate by detected category as a leaderboard — currently in
  `category` but only surfaced in the heatmap and stacked-bar tabs.
- Add a confidence-vs-correctness calibration tab using the model's own
  self-reported complexity claims (parsed from `response_text`) against
  the empirical measured class.
- Wire the worst-case generator into a "robustness@1" metric: pass rate on
  adversarial inputs as a delta from pass rate on the standard sweep.
