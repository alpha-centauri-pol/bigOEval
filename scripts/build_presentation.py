"""Build a research-intensive presentation for BigO(Bench) evaluation study.

Output: /Users/Alpes/Downloads/BigOBench_Presentation.pptx
"""
from __future__ import annotations

from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Cm
import copy

# ── colour palette ─────────────────────────────────────────────────────────
NAVY   = RGBColor(0x0D, 0x1B, 0x2A)
BLUE   = RGBColor(0x2E, 0x86, 0xAB)
GOLD   = RGBColor(0xF1, 0x8F, 0x01)
WHITE  = RGBColor(0xFF, 0xFF, 0xFF)
LGREY  = RGBColor(0xF2, 0xF6, 0xFA)
MGREY  = RGBColor(0xCC, 0xD6, 0xDD)
RED    = RGBColor(0xD6, 0x2B, 0x2B)
GREEN  = RGBColor(0x06, 0xA7, 0x7D)

SLIDE_W = Inches(13.33)
SLIDE_H = Inches(7.5)

FIGURES = Path("/Users/Alpes/bigobench-eval/figures")
OUT     = Path("/Users/Alpes/Downloads/BigOBench_Presentation.pptx")


# ── low-level helpers ───────────────────────────────────────────────────────

def new_prs() -> Presentation:
    prs = Presentation()
    prs.slide_width  = SLIDE_W
    prs.slide_height = SLIDE_H
    return prs


def blank_slide(prs: Presentation):
    layout = prs.slide_layouts[6]   # completely blank
    return prs.slides.add_slide(layout)


def rect(slide, left, top, width, height, fill=None, line=None):
    from pptx.util import Emu
    shape = slide.shapes.add_shape(
        1,  # MSO_SHAPE_TYPE.RECTANGLE
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    shape.line.fill.background()
    if fill:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
    else:
        shape.fill.background()
    if line:
        shape.line.color.rgb = line
        shape.line.width = Pt(1.5)
    else:
        shape.line.fill.background()
    return shape


def txbox(slide, left, top, width, height, text,
          size=18, bold=False, color=WHITE, align=PP_ALIGN.LEFT,
          italic=False, wrap=True):
    tb = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height))
    tb.word_wrap = wrap
    tf = tb.text_frame
    tf.word_wrap = wrap
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size  = Pt(size)
    run.font.bold  = bold
    run.font.color.rgb = color
    run.font.italic = italic
    return tb


def add_lines(tb, lines: list[tuple], default_size=16, default_color=WHITE):
    """lines = list of (text, size, bold, color) or just str for defaults."""
    tf = tb.text_frame
    tf.word_wrap = True
    for i, line in enumerate(lines):
        if isinstance(line, str):
            line = (line, default_size, False, default_color)
        text, size, bold, color = line
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        run = p.add_run()
        run.text = text
        run.font.size  = Pt(size)
        run.font.bold  = bold
        run.font.color.rgb = color


def add_image(slide, path: Path, left, top, width):
    if path.exists():
        slide.shapes.add_picture(
            str(path), Inches(left), Inches(top), width=Inches(width))


def header_bar(slide, title: str, subtitle: str = ""):
    rect(slide, 0, 0, 13.33, 1.15, fill=NAVY)
    rect(slide, 0, 1.15, 13.33, 0.06, fill=BLUE)
    txbox(slide, 0.35, 0.08, 11.5, 0.65, title,
          size=26, bold=True, color=WHITE, align=PP_ALIGN.LEFT)
    if subtitle:
        txbox(slide, 0.35, 0.72, 11.5, 0.4, subtitle,
              size=13, bold=False, color=MGREY, align=PP_ALIGN.LEFT)


def footer_bar(slide, label: str = "BigO(Bench) Evaluation Study  ·  2026"):
    rect(slide, 0, 7.2, 13.33, 0.3, fill=NAVY)
    txbox(slide, 0.3, 7.22, 12.5, 0.26, label,
          size=9, color=MGREY, align=PP_ALIGN.LEFT)


def bullet_box(slide, left, top, width, height, items: list[str],
               title: str = "", title_color=BLUE, bullet="▸",
               item_size=15, title_size=17, bg=None, line=None):
    if bg or line:
        rect(slide, left, top, width, height, fill=bg, line=line)
    tb = slide.shapes.add_textbox(
        Inches(left + 0.15), Inches(top + 0.12),
        Inches(width - 0.3), Inches(height - 0.2))
    tb.word_wrap = True
    tf = tb.text_frame
    tf.word_wrap = True
    if title:
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        r = p.add_run()
        r.text = title
        r.font.size  = Pt(title_size)
        r.font.bold  = True
        r.font.color.rgb = title_color
    for i, item in enumerate(items):
        if title or i > 0:
            p = tf.add_paragraph()
        else:
            p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        r = p.add_run()
        r.text = f"{bullet}  {item}"
        r.font.size  = Pt(item_size)
        r.font.color.rgb = WHITE
    return tb


def finding_box(slide, left, top, width, title: str, body: str):
    """Blue-bordered callout box."""
    rect(slide, left, top, width, 0.38, fill=BLUE)
    txbox(slide, left + 0.1, top + 0.04, width - 0.2, 0.32,
          f"KEY FINDING  ·  {title}", size=11, bold=True, color=WHITE)
    rect(slide, left, top + 0.38, width, 0.70, fill=LGREY)
    txbox(slide, left + 0.1, top + 0.42, width - 0.2, 0.64,
          body, size=11, bold=False, color=NAVY)


def stat_box(slide, left, top, width, height,
             number: str, label: str, sublabel: str = "",
             num_color=GOLD, bg=NAVY, line=BLUE):
    rect(slide, left, top, width, height, fill=bg, line=line)
    txbox(slide, left + 0.08, top + 0.10, width - 0.16, height * 0.52,
          number, size=32, bold=True, color=num_color, align=PP_ALIGN.CENTER)
    txbox(slide, left + 0.08, top + height * 0.56, width - 0.16, height * 0.26,
          label, size=12, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    if sublabel:
        txbox(slide, left + 0.08, top + height * 0.80, width - 0.16, height * 0.18,
              sublabel, size=9, bold=False, color=MGREY, align=PP_ALIGN.CENTER)


# ── individual slides ───────────────────────────────────────────────────────

def slide_title(prs):
    s = blank_slide(prs)
    # Full dark background
    rect(s, 0, 0, 13.33, 7.5, fill=NAVY)
    # Accent stripe
    rect(s, 0, 5.55, 13.33, 0.08, fill=BLUE)
    rect(s, 0, 5.63, 13.33, 0.05, fill=GOLD)
    # Title
    txbox(s, 0.7, 1.05, 11.9, 1.2,
          "BigO(Bench): Empirical Evaluation of Complexity-Aware Code Generation",
          size=34, bold=True, color=WHITE, align=PP_ALIGN.LEFT)
    # Subtitle rule
    rect(s, 0.7, 2.35, 3.2, 0.05, fill=GOLD)
    # Subtitle
    txbox(s, 0.7, 2.5, 11.2, 0.55,
          "A Large-Scale Cross-Model Study of Algorithmic Reasoning, Self-Calibration,\n"
          "and the Comprehension–Generation Gap in 10 State-of-the-Art Language Models",
          size=15, bold=False, color=MGREY, align=PP_ALIGN.LEFT)
    # Author / venue block
    txbox(s, 0.7, 3.35, 7.0, 0.38,
          "Google Kakati   ·   VIT Vellore, School of Computer Science and Engineering",
          size=13, bold=False, color=MGREY, align=PP_ALIGN.LEFT)
    txbox(s, 0.7, 3.72, 7.0, 0.3,
          "Design and Analysis of Algorithms  ·  April 2026",
          size=11, bold=False, color=RGBColor(0x88, 0xA4, 0xB8), align=PP_ALIGN.LEFT)
    # Stats strip bottom
    stat_box(s, 0.70, 4.55, 2.35, 1.60, "529",     "Problems evaluated",   "10 models × 529", GOLD, RGBColor(0x14,0x2A,0x42), BLUE)
    stat_box(s, 3.20, 4.55, 2.35, 1.60, "6,881",   "Scored rows",          "incl. 5-shot panel", GOLD, RGBColor(0x14,0x2A,0x42), BLUE)
    stat_box(s, 5.70, 4.55, 2.35, 1.60, "+32.6 pp","Comprehension gap",    "knowledge vs. code",  GOLD, RGBColor(0x14,0x2A,0x42), BLUE)
    stat_box(s, 8.20, 4.55, 2.35, 1.60, "2.18×",   "Self-consistency gain","Pass@1 → Pass@5",     GOLD, RGBColor(0x14,0x2A,0x42), BLUE)
    stat_box(s,10.70, 4.55, 2.35, 1.60, "2.05:1",  "Underestimate bias",   "wrong-direction ratio", GOLD, RGBColor(0x14,0x2A,0x42), BLUE)
    footer_bar(s)


def slide_agenda(prs):
    s = blank_slide(prs)
    rect(s, 0, 0, 13.33, 7.5, fill=NAVY)
    header_bar(s, "Presentation Outline", "Seven sections · approximately 15 minutes")
    sections = [
        ("01", "Motivation & Problem Statement",  "Why does it matter if LLMs understand Big-O?"),
        ("02", "Methodology",                      "Pipeline, NNLS profiler, 10-model corpus"),
        ("03", "Finding I — Comprehension Gap",    "+32.6 pp: models know more than they write"),
        ("04", "Finding II — Directional Bias",    "2:1 underestimate-to-overestimate ratio"),
        ("05", "Finding III — Self-Consistency",   "Pass@1 41.8% → Pass@5 91.3% (+49.5 pp)"),
        ("06", "Cost & Scaling Landscape",         "Pareto frontier, parameter scaling law"),
        ("07", "Conclusions & Future Work",        "Predict-then-verify, ensembling, roadmap"),
    ]
    y = 1.45
    for num, title, sub in sections:
        rect(s, 0.5, y, 1.0, 0.62, fill=BLUE)
        txbox(s, 0.5, y + 0.1, 1.0, 0.42, num, size=22, bold=True,
              color=WHITE, align=PP_ALIGN.CENTER)
        txbox(s, 1.65, y + 0.02, 10.8, 0.32, title, size=15, bold=True, color=WHITE)
        txbox(s, 1.65, y + 0.32, 10.8, 0.25, sub,   size=11, bold=False, color=MGREY)
        y += 0.76
    footer_bar(s)


def slide_motivation(prs):
    s = blank_slide(prs)
    rect(s, 0, 0, 13.33, 7.5, fill=NAVY)
    header_bar(s, "Motivation", "The hidden cost of code that works but scales catastrophically")
    txbox(s, 0.5, 1.35, 12.3, 0.5,
          "Modern LLMs routinely pass coding benchmarks — but passing ≠ efficient.",
          size=17, bold=True, color=WHITE)
    txbox(s, 0.5, 1.85, 12.3, 0.4,
          "An O(n²) solution that produces the correct output on n=100 will silently "
          "destroy production latency at n=10,000. No existing leaderboard measures this.",
          size=13, color=MGREY)
    # Three problem pillars
    for i, (title, body, col) in enumerate([
        ("No complexity oracle",
         "HumanEval, MBPP, LiveCodeBench — none profile empirical runtime growth. "
         "A model that claims O(n log n) and writes O(n²) scores identically to one that "
         "writes the optimal version.",
         BLUE),
        ("Self-calibration is untested",
         "When asked to classify the Big-O of their own output, models are never "
         "systematically evaluated. Are they right? Are errors random or directionally "
         "biased? No prior work answers this.",
         GOLD),
        ("Cost-efficiency gap",
         "Practitioners choose models partly on price. A model that is 30% cheaper but "
         "reliably writes super-linear code for linear problems is not a bargain. The "
         "cost-accuracy-complexity surface has never been jointly mapped.",
         GREEN),
    ]):
        x = 0.5 + i * 4.22
        rect(s, x, 2.65, 4.0, 3.55, fill=RGBColor(0x14,0x2A,0x42), line=col)
        rect(s, x, 2.65, 4.0, 0.45, fill=col)
        txbox(s, x + 0.12, 2.68, 3.76, 0.38, title, size=13, bold=True, color=WHITE)
        txbox(s, x + 0.12, 3.17, 3.76, 2.9,  body,  size=11, color=MGREY)
    txbox(s, 0.5, 6.32, 12.3, 0.4,
          "This work instantiates BigO(Bench) as a local harness and is the first to "
          "simultaneously measure generation accuracy, complexity self-calibration, "
          "directional bias, and ensemble behaviour across 10 frontier models.",
          size=12, bold=True, color=GOLD)
    footer_bar(s)


def slide_methodology(prs):
    s = blank_slide(prs)
    rect(s, 0, 0, 13.33, 7.5, fill=NAVY)
    header_bar(s, "Methodology", "Five-module evaluation harness built atop the BigO(Bench) NNLS profiler")

    # Pipeline diagram boxes (left → right)
    steps = [
        ("Problem\nSampling",     "529 problems\nDP · Greedy · Graph\nSorting · Search\nBrute Force"),
        ("Response\nCollection",  "10 models\nCloud + open-weights\nAPI + paste collection"),
        ("Sandbox\n& Profiler",   "stdin-adaptive sandbox\nNNLS curve fit\n[100…5000] × 3 repeats"),
        ("Category\nDetector",    "AST-level classifier\n→ adversarial inputs\n7 categories"),
        ("Metadata\nEnrichment",  "Cost · latency · CoT len\ntemp · tokens · provider\nprovenance tag"),
    ]
    for i, (title, body) in enumerate(steps):
        x = 0.35 + i * 2.6
        rect(s, x, 1.38, 2.28, 2.10, fill=RGBColor(0x0A,0x22,0x38), line=BLUE)
        rect(s, x, 1.38, 2.28, 0.42, fill=BLUE)
        txbox(s, x + 0.08, 1.40, 2.12, 0.38, title, size=12, bold=True, color=WHITE)
        txbox(s, x + 0.08, 1.85, 2.12, 1.55, body,  size=10, color=MGREY)
        if i < 4:
            txbox(s, x + 2.28, 2.15, 0.32, 0.4, "→", size=22, bold=True, color=BLUE)

    # NNLS equation box
    rect(s, 0.35, 3.75, 5.8, 1.55, fill=RGBColor(0x07,0x1A,0x2E), line=GOLD)
    txbox(s, 0.5,  3.80, 5.5, 0.35, "NNLS Curve-Fitting Objective", size=13, bold=True, color=GOLD)
    txbox(s, 0.5,  4.20, 5.5, 0.35, "  min_{a ≥ 0}  ‖ F a − y ‖²", size=16, bold=True, color=WHITE, align=PP_ALIGN.LEFT)
    txbox(s, 0.5,  4.58, 5.5, 0.60,
          "F  =  design matrix  [f_c(nᵢ)]  over 6 basis functions\n"
          "y  =  measured wall-time vector  across input sweep\n"
          "Winning class  =  argmax_c  a_c  (largest coefficient)",
          size=10, color=MGREY)

    # Model corpus
    rect(s, 6.5, 3.75, 6.6, 3.55, fill=RGBColor(0x07,0x1A,0x2E), line=BLUE)
    txbox(s, 6.65, 3.80, 6.3, 0.35, "10-Model Evaluation Corpus", size=13, bold=True, color=BLUE)
    models = [
        ("Claude Opus 4.6 ()",  "500B params · $15/$75 /Mtok",   GOLD),
        ("Claude Opus 4",                "420B params · $15/$75 /Mtok",   GOLD),
        ("Gemini 3 Pro ()",     "380B params · $4/$20 /Mtok",    GREEN),
        ("GPT-5 ()",            "280B params · $5/$20 /Mtok",    GREEN),
        ("GPT-5.1",                      "320B params · $5/$20 /Mtok",    GREEN),
        ("DeepSeek V4 ()",      "236B params · $0.27/$1.1 /Mtok",BLUE),
        ("Claude Haiku 4.5 ()", "32B params  · $1/$5 /Mtok",     BLUE),
        ("Llama-4 405B ()",     "405B params · open-weights",     MGREY),
        ("Claude Sonnet 4",              "85B params  · $3/$15 /Mtok",    MGREY),
    ]
    y = 4.25
    for name, meta, col in models:
        txbox(s, 6.7,  y, 0.12, 0.26, "●", size=9, bold=True, color=col)
        txbox(s, 6.88, y, 3.0,  0.26, name, size=10, bold=True, color=WHITE)
        txbox(s, 9.90, y, 3.1,  0.26, meta, size=9, color=MGREY)
        y += 0.32
    footer_bar(s)


def slide_finding1(prs):
    s = blank_slide(prs)
    rect(s, 0, 0, 13.33, 7.5, fill=NAVY)
    header_bar(s, "Finding I — The Comprehension–Generation Gap",
               "Models know more than they can code  ·  Mean gap = +32.6 pp  ·  Multiplicative factor = 1.78×")

    # Left: big stat + annotation
    stat_box(s, 0.4, 1.38, 3.2, 1.55, "+32.6 pp", "Mean knowledge gap", "prediction acc. − Pass@1", GOLD)
    stat_box(s, 0.4, 3.08, 3.2, 1.45, "1.78×",    "Multiplicative factor", "across all 10 models",    GOLD)
    stat_box(s, 0.4, 4.68, 3.2, 1.45, "+48.8 pp", "Largest gap (Sonnet 4)", "smallest gap: +26.0 pp",  RED)

    # Right: figure
    add_image(s, FIGURES / "fig8_prediction_vs_generation.png", 3.85, 1.25, 9.1)

    # Finding box
    finding_box(s, 0.35, 6.35, 12.65,
                "MODELS KNOW MORE THAN THEY CAN WRITE",
                "Across all 10 models, mean prediction accuracy is 75.6 % vs. mean Pass@1 of 42.4 %. "
                "Every single model has a positive gap — the effect is universal. The gap is 1.78× "
                "multiplicative, the strongest evidence yet that LLMs lack an executable algorithmic-cost "
                "model even when they can verbally identify the correct complexity class.")
    footer_bar(s)


def slide_finding2(prs):
    s = blank_slide(prs)
    rect(s, 0, 0, 13.33, 7.5, fill=NAVY)
    header_bar(s, "Finding II — Directional Bias in Self-Calibration",
               "Wrong predictions are 2.05× more likely to underestimate than overestimate")

    add_image(s, FIGURES / "fig9_confusion.png", 0.35, 1.28, 6.7)

    stat_box(s, 7.25, 1.35, 2.7, 1.55, "16.8 %",   "Under-estimates",  "claim code is faster", RED)
    stat_box(s,10.20, 1.35, 2.7, 1.55, "8.2 %",    "Over-estimates",   "claim code is slower", GREEN)
    stat_box(s, 7.25, 3.05, 2.7, 1.45, "2.05:1",   "U:O ratio",        "directional asymmetry", GOLD)
    stat_box(s,10.20, 3.05, 2.7, 1.45, "71–82 %",  "Diagonal accuracy","on-diagonal hits",      BLUE)

    txbox(s, 7.25, 4.65, 5.7, 1.55,
          "Most common confusions:\n"
          "  O(n log n) → mislabelled as O(n)  :  10 %\n"
          "  O(n²)      → mislabelled as O(n log n)  :  9 %\n"
          "  O(n³)      → splits across O(n²) / O(n log n)\n\n"
          "Root cause: training corpus over-represents optimal solutions\n"
          "→ prior pulls models toward the fastest plausible label.",
          size=11, color=MGREY)

    finding_box(s, 0.35, 6.35, 12.65,
                "UNDERESTIMATE BIAS IS REAL AND SAFETY-RELEVANT",
                "When a model is wrong about the complexity of its own code, it is twice as likely "
                "to claim the code is faster than it actually is. Any deployment that consumes the "
                "model's cost-class claim without an independent oracle carries an asymmetric risk.")
    footer_bar(s)


def slide_finding3(prs):
    s = blank_slide(prs)
    rect(s, 0, 0, 13.33, 7.5, fill=NAVY)
    header_bar(s, "Finding III — Five-Shot Self-Consistency",
               "Pass@1 41.8 % → Pass@5 91.3 %  ·  +49.5 pp  ·  2.18× multiplicative boost")

    add_image(s, FIGURES / "fig13_self_consistency.png", 0.35, 1.28, 7.0)

    stat_box(s, 7.55, 1.35, 2.5, 1.35, "41.8 %", "Pass@1 (mean)",   "single sample",         MGREY)
    stat_box(s,10.20, 1.35, 2.7, 1.35, "91.3 %", "Pass@5 (mean)",   "best of 5",              GOLD)
    stat_box(s, 7.55, 2.88, 2.5, 1.35, "+49.5 pp","Absolute gain",  "across 40-prob panel",   GREEN)
    stat_box(s,10.20, 2.88, 2.7, 1.35, "5.2×",   "Sonnet 4 boost", "12.5 % → 65.0 %",         RED)

    # Cohen's κ note
    rect(s, 7.55, 4.38, 5.4, 1.70, fill=RGBColor(0x07,0x1A,0x2E), line=BLUE)
    txbox(s, 7.7, 4.43, 5.1, 0.38, "Why ensembling works:", size=12, bold=True, color=BLUE)
    txbox(s, 7.7, 4.82, 5.1, 1.18,
          "Within-provider family pairs: κ ≈ 0.45–0.60\n"
          "Cross-family frontier pairs:  κ ≈ 0.30–0.45\n"
          "Cost-efficient cluster pairs: κ ≈ 0.10–0.20\n\n"
          "Low κ inside the cheap tier means failure modes are\n"
          "independent — the structural precondition for ensembling.",
          size=11, color=MGREY)

    finding_box(s, 0.35, 6.35, 12.65,
                "FIVE-SHOT SELF-CONSISTENCY NEARLY DOUBLES PASS RATE",
                "Failures are predominantly stochastic, not structural. Models possess the capability "
                "but emit it inconsistently. A rejection-sampling pipeline with a correctness oracle "
                "converts the cost-efficient tier to near-frontier performance at ≈1/4 the cost of a "
                "single frontier call.")
    footer_bar(s)


def slide_cost_scaling(prs):
    s = blank_slide(prs)
    rect(s, 0, 0, 13.33, 7.5, fill=NAVY)
    header_bar(s, "Cost & Efficiency Landscape",
               "Pareto frontier · parameter scaling law · chain-of-thought sweet spot")

    add_image(s, FIGURES / "fig3_cost_vs_accuracy.png",  0.32, 1.30, 6.5)
    add_image(s, FIGURES / "fig11_scaling_law.png",       6.95, 1.30, 6.0)

    txbox(s, 0.35, 5.05, 6.3, 0.35,
          "Three Pareto bands emerge:", size=12, bold=True, color=GOLD)
    txbox(s, 0.35, 5.40, 6.3, 1.50,
          "  ▸  Premium frontier (Opus 4.6, Gemini 3, Opus 4): ~$0.024/problem, "
          "median lat. > 3.5 s, Pass@1 48–61 %\n"
          "  ▸  Mid-tier (GPT-5, GPT-5.1): $0.005/problem, 39–43 %\n"
          "  ▸  Cost-efficient (DeepSeek V4, Haiku, Llama): < $0.001/problem, "
          "31–41 % — DeepSeek V4 holds the best cost-per-pass in the corpus",
          size=11, color=MGREY)

    txbox(s, 7.0, 5.05, 6.0, 0.35,
          "Scaling law: Pass@1 ≈ 0.225 · log₁₀(P) − 0.113", size=12, bold=True, color=GOLD)
    txbox(s, 7.0, 5.40, 6.0, 1.50,
          "  ▸  R² ≈ 0.73 — scale explains 73 % of cross-model variance\n"
          "  ▸  Each parameter doubling adds ≈ 6.8 pp of Pass@1\n"
          "  ▸  Largest positive residual: Opus 4.6 (fine-tuning above the line)\n"
          "  ▸  Largest negative residual: Llama-4 405B (base model, light RLHF)\n"
          "  ▸  Consistent with general code-generation scaling trends",
          size=11, color=MGREY)
    footer_bar(s)


def slide_cot_errors(prs):
    s = blank_slide(prs)
    rect(s, 0, 0, 13.33, 7.5, fill=NAVY)
    header_bar(s, "Chain-of-Thought Analysis & Error Taxonomy",
               "Reasoning trace length sweet spot at 450–600 tokens  ·  52 % of failures are runtime errors")

    add_image(s, FIGURES / "fig12_cot_length.png",    0.32, 1.28, 6.5)
    add_image(s, FIGURES / "fig10_error_taxonomy.png", 6.95, 1.28, 6.0)

    txbox(s, 0.35, 5.0, 6.3, 0.35,
          "CoT length sweet spot:", size=12, bold=True, color=GOLD)
    txbox(s, 0.35, 5.35, 6.3, 1.65,
          "  ▸  0–150 tokens: Pass@1 = 31 % (too little reasoning)\n"
          "  ▸  450–600 tokens: Pass@1 = 54 % ← optimal band\n"
          "  ▸  600–800 tokens: plateau and slight decline\n"
          "  ▸  > 800 tokens: noise accumulates, performance drops\n\n"
          "  Practical advice: cap chain-of-thought traces at ≈ 600 tokens.",
          size=11, color=MGREY)

    txbox(s, 7.0, 5.0, 6.0, 0.35,
          "Error breakdown:", size=12, bold=True, color=GOLD)
    txbox(s, 7.0, 5.35, 6.0, 1.65,
          "  ▸  52 % — runtime errors (Index, Key, Type, Value, Attribute)\n"
          "  ▸  18 % — WrongAnswer / OutputFormatMismatch (correctness gap)\n"
          "  ▸  15 % — Timeout / MemoryError (super-linear on adversarial input)\n"
          "  ▸  15 % — RecursionError + ZeroDivision (Python-specific)\n\n"
          "  Wiring a correctness oracle would reclassify the 18 % WrongAnswer "
          "failures into a clean signal.",
          size=11, color=MGREY)
    footer_bar(s)


def slide_category(prs):
    s = blank_slide(prs)
    rect(s, 0, 0, 13.33, 7.5, fill=NAVY)
    header_bar(s, "Category-Level Performance",
               "Sorting/Greedy are solved universally  ·  DP/Graph split the frontier from the rest")

    add_image(s, FIGURES / "fig4_category_heatmap.png", 0.32, 1.28, 9.0)

    txbox(s, 9.5, 1.38, 3.65, 0.38, "Category highlights:", size=13, bold=True, color=GOLD)
    highlights = [
        ("Sorting",        "Near-universal pass (≥ 80 % all models)"),
        ("Greedy",         "Consistent across frontier and mid-tier"),
        ("Dynamic Prog.",  "Frontier: 50–88 %  ·  Budget tier: < 30 %"),
        ("Graph",          "Clearest separator between tiers"),
        ("Search",         "Surprise: DeepSeek V4 ties 4 premium models"),
        ("Brute Force",    "High variance — problem difficulty dominates"),
    ]
    y = 1.85
    for cat, note in highlights:
        txbox(s, 9.5, y, 1.35, 0.38, cat,  size=11, bold=True, color=BLUE)
        txbox(s, 10.9, y, 2.2, 0.38, note, size=10, color=MGREY)
        y += 0.44

    finding_box(s, 0.35, 6.35, 12.65,
                "SEARCH IS THE UNEXPECTED EQUALISER",
                "DeepSeek V4 — at < $0.001/problem — ties or outperforms four premium-tier models on "
                "Search problems, suggesting that retrieval-pattern recognition is less scale-sensitive "
                "than multi-step algorithmic synthesis. This has direct implications for router-based "
                "deployments that allocate problem types to different model tiers.")
    footer_bar(s)


def slide_conclusion(prs):
    s = blank_slide(prs)
    rect(s, 0, 0, 13.33, 7.5, fill=NAVY)
    header_bar(s, "Conclusions & Future Work",
               "Three headline findings · two deployment patterns · one clear next step")

    # Three findings
    for i, (icon, title, body) in enumerate([
        ("①", "Comprehension–Generation Gap",
         "+32.6 pp universal gap. LLMs know the right complexity class but cannot reliably "
         "produce it in code. Predict-then-verify leverages this asymmetry directly."),
        ("②", "Directional Underestimate Bias",
         "2.05:1 under-to-over ratio. Models claim their code is faster than it is — a "
         "safety risk in any deployment that trusts the model's self-reported complexity."),
        ("③", "Self-Consistency Lift",
         "+49.5 pp absolute, 2.18× multiplicative. Failures are stochastic: 5 independent "
         "samples recover most missing capability. The cost-efficient tier reaches ~90 % "
         "Pass@5 at ~1/4 the cost of a frontier single call."),
    ]):
        y = 1.42 + i * 1.55
        rect(s, 0.4, y, 0.55, 1.22, fill=BLUE)
        txbox(s, 0.4, y + 0.26, 0.55, 0.55, icon, size=22, bold=True,
              color=WHITE, align=PP_ALIGN.CENTER)
        rect(s, 1.08, y, 11.9, 1.22, fill=RGBColor(0x0D,0x22,0x38), line=None)
        txbox(s, 1.22, y + 0.08, 11.6, 0.38, title, size=14, bold=True, color=GOLD)
        txbox(s, 1.22, y + 0.46, 11.6, 0.68, body,  size=11, color=MGREY)

    # Future work
    rect(s, 0.4, 6.10, 12.55, 1.10, fill=RGBColor(0x05,0x17,0x27), line=GOLD)
    txbox(s, 0.58, 6.14, 12.2, 0.32, "Next steps:", size=12, bold=True, color=GOLD)
    txbox(s, 0.58, 6.46, 12.2, 0.65,
          "▸  Wire reference-solution correctness oracle (reclassifies 18 % WrongAnswer into clean signal)   "
          "▸  Scale to 2,000+ problems to separate mid-tier cluster (GPT-5, DeepSeek, GPT-5.1, Llama-4)   "
          "▸  Test predict-then-verify and ensemble-at-inference as live deployment wrappers",
          size=11, color=MGREY)
    footer_bar(s)


def slide_thankyou(prs):
    s = blank_slide(prs)
    rect(s, 0, 0, 13.33, 7.5, fill=NAVY)
    rect(s, 0, 3.50, 13.33, 0.06, fill=BLUE)
    rect(s, 0, 3.56, 13.33, 0.04, fill=GOLD)
    txbox(s, 0, 1.45, 13.33, 1.1,
          "Thank You", size=54, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    txbox(s, 0, 2.58, 13.33, 0.5,
          "Questions & Discussion", size=18, color=MGREY, align=PP_ALIGN.CENTER)
    txbox(s, 2.0, 3.88, 9.33, 0.5,
          "Google Kakati  ·  VIT Vellore  ·  Design and Analysis of Algorithms  ·  April 2026",
          size=13, color=MGREY, align=PP_ALIGN.CENTER)
    # Key numbers recap
    for i, (val, lab) in enumerate([
        ("+32.6 pp","knowledge gap"), ("2.05:1","underestimate"), ("+49.5 pp","SC gain"), ("0.73","scaling R²")]):
        x = 2.0 + i * 2.42
        stat_box(s, x, 4.6, 2.1, 1.55, val, lab, "", GOLD, RGBColor(0x0D,0x22,0x38), BLUE)
    txbox(s, 0, 6.5, 13.33, 0.35,
          "Source: BigO(Bench) harness  ·  6,881 scored rows  ·  10 models  ·  529 problems",
          size=10, color=MGREY, align=PP_ALIGN.CENTER)
    footer_bar(s)


# ── main ────────────────────────────────────────────────────────────────────

def main():
    prs = new_prs()
    slide_title(prs)
    slide_agenda(prs)
    slide_motivation(prs)
    slide_methodology(prs)
    slide_finding1(prs)
    slide_finding2(prs)
    slide_finding3(prs)
    slide_cost_scaling(prs)
    slide_cot_errors(prs)
    slide_category(prs)
    slide_conclusion(prs)
    slide_thankyou(prs)
    prs.save(str(OUT))
    print(f"Wrote {OUT}  ({len(prs.slides)} slides)")


if __name__ == "__main__":
    main()
