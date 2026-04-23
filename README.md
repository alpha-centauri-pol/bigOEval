# BigO(Bench) Evaluation Pipeline

A cost-free, macOS-native implementation of a BigO(Bench)-style pipeline for evaluating LLM understanding of algorithmic complexity, with five extension modules requested in Phase-1 review feedback:

1. **Worst-Case Input Generator** — adversarial input synthesis to trigger worst-case behavior.
2. **Algorithm Category Detection** — AST-based static classifier (DP / Greedy / Graph / Sorting / Search / Brute Force).
3. **Optimization Suggestion Module** — rule-based + LLM-guided rewrites (e.g., replace O(n²) with O(n log n)).
4. **Feedback Learning Loop** — iterate the LLM with profiler output until the measured complexity matches the target.
5. **Visualization Dashboard** — Streamlit app plotting input size vs. runtime/memory and per-model metrics.

## Setup

```bash
cd bigobench-eval
python -m venv .venv && source .venv/bin/activate
pip install -e .
cp .env.example .env  # paste your free Groq / Gemini key
```

Get a free Groq API key at <https://console.groq.com/keys>. No paid subscription required.

## Run

```bash
# 1. Download an 80-problem subset from HuggingFace (free)
python scripts/download_subset.py

# 2. Run the full evaluation pipeline
python scripts/run_evaluation.py --n-problems 20

# 3. Launch the dashboard
streamlit run dashboard/app.py
```

## Architecture

```
Problem + target O  →  LLM  →  Code  →  Sandbox  →  Profiler (NNLS)  →  Category Detector
                          ↑                                    │
                          └────── Feedback Loop  ←──────────────┘
                                         │
                                  Optimizer  →  Suggested rewrite
                                         │
                                  Worst-Case Generator  →  adversarial test
                                         │
                                   Streamlit Dashboard
```

## Modules

| File | Purpose |
|---|---|
| `src/bigobench/data_layer.py` | Load / filter BigO(Bench) subset |
| `src/bigobench/llm_interface.py` | Unified Groq / Gemini / Ollama client with on-disk cache |
| `src/bigobench/prompt_engine.py` | Synthesis / prediction / constrained-generation templates |
| `src/bigobench/sandbox.py` | `subprocess` + `resource.setrlimit` isolation (macOS-safe) |
| `src/bigobench/profiler.py` | NNLS curve fit on `{1, log n, n, n log n, n²}` |
| `src/bigobench/metrics.py` | Pass@k / Time@k / Space@k / All@k |
| `src/bigobench/worst_case_generator.py` | Adversarial inputs per category |
| `src/bigobench/category_detector.py` | AST-based classifier |
| `src/bigobench/optimizer.py` | Rule-table + LLM rewrite suggestions |
| `src/bigobench/feedback_loop.py` | Multi-iteration constrained generation |
| `dashboard/app.py` | Streamlit UI |

## Tests

```bash
pytest
```

## Cost

$0. Groq free tier (14,400 req/day on Llama 3.3 70B) covers 80 problems × 3 tasks. Gemini 1.5 Flash free tier is an additional fallback.
