# SCED Analyzer

A statistical analysis tool for **Single-Case Experimental Design (SCED)**
data. This is the methodology special education teachers, Board Certified
Behavior Analysts (BCBAs), speech-language pathologists, and occupational
and physical therapists use to answer one question: is this intervention
actually working for this specific person?

Not a group average. One individual, tracked session by session.

## The problem this solves

Single-case designs are core methodology in special education (IEP
progress monitoring is federally required under IDEA) and Applied
Behavior Analysis. In practice, the standard way this data gets
interpreted is visual inspection of a line graph. A clinician or teacher
looks at a chart and judges by eye whether the intervention phase looks
different from baseline.

The field's own research (What Works Clearinghouse design standards;
Parker, Vannest, & Davis, 2011) has repeatedly shown that visual judgment
alone is inconsistent. Different reviewers looking at the same graph
often disagree about whether an effect occurred. Real statistical methods
exist to fix this (Tau-U, PND, PEM), but the tools that implement them are
either paid, built for statisticians rather than practitioners, or, as
this project's own validation work uncovered, inconsistent about which
published formula they're using.

## What it does

- Computes **Tau-U** (Parker, Vannest, Davis, & Sauber, 2011), the current
  standard nonoverlap-plus-trend effect size for single-case data
- Computes **PND** (Percentage of Non-overlapping Data) and **PEM**
  (Percentage of data points Exceeding the Median) as complementary,
  simpler indices
- Supports **multiple-baseline-across-participants** designs, the most
  common real-world single-case design, with the field-standard stacked
  visual display
- Generates **What Works Clearinghouse-style graphs** (phase lines, trend
  lines) automatically
- Is explicit and correct about a genuine landmine in this literature (see
  below) that most tools quietly get wrong

## A real methodological issue this tool handles correctly

While building this, I found that the Tau-U literature contains two
different published formulas that produce materially different numbers
for the same data.

The original 2011 formula (Parker, Vannest, Davis, & Sauber, 2011,
*Behavior Therapy*):
`Tau-U = (S_P - S_A) / (mn + m(m-1)/2)`

The revised formula used in later review papers and the official
[singlecaseresearch.org](http://singlecaseresearch.org/calculators) web
calculator:
`Tau-U = (S_P - S_A) / (mn)`

For one of the published worked examples, these two formulas give 0.5000
versus 0.6500 for the same dataset. That's not a rounding difference. It's
a genuinely different number that changes how the effect would be
described. Most implementations pick one silently, so results reported in
different papers using "Tau-U" aren't always comparable. This tool
implements both, labels which one is active, and defaults to the version
matching the widely-used official calculator so results are reproducible
against it.

This isn't a hypothetical concern. See
[Pustejovsky (2016), "What is Tau-U?"](https://jepusto.com/posts/what-is-Tau-U/)
for the full history, or the module docstring in `src/tau_u.py`.

## A second issue: the revised formula isn't actually bounded to [-1, 1]

While validating this tool against the multiple-baseline synthetic data
generator, I found that the revised Tau-U formula can produce values
outside the -1 to 1 range it's supposed to be bounded by, something a
correlation-like statistic should never do. This happens when the
baseline phase is notably longer than the intervention phase and there's
some baseline trend to correct for, which is common in exactly the design
this tool supports (multiple-baseline-across-participants designs use
staggered, unequal baseline lengths by definition).

This is a documented, known limitation, not a bug I introduced. Brossart,
Laird, and Armstrong (2018, *Cogent Psychology*) list "arithmetic problems
that lead to unexpected and difficult-to-interpret results, especially
when controlling for baseline trend" among Tau-U's limitations. The
original 2011 formula is mathematically guaranteed to stay within [-1, 1]
(it's a proper weighted average of two bounded quantities), but the
revised formula drops a term from the denominator that breaks that
guarantee.

This tool detects the condition automatically and warns you in the
dashboard rather than silently displaying a number that looks like a
calculation error. See `tests/test_tau_u.py::test_revised_formula_can_exceed_theoretical_bounds`
for a concrete reproduction.

## Quickstart

```bash
git clone https://github.com/<your-username>/sced-analyzer.git
cd sced-analyzer
pip install -r requirements.txt
streamlit run app.py
```

Opens with simulated example data by default. Switch to "Enter my own" in
the sidebar to paste in real session-by-session scores for a single case,
or switch to "Multiple baseline across participants" mode to analyze a
staggered-onset design across several cases.

## Verifying it actually works

`tests/test_tau_u.py` validates the implementation against four exact
worked examples published in the peer-reviewed Tau-U literature. These
are real numbers from real papers, not synthetic sanity checks. Both the
original and revised formulas are checked to 4 decimal places against the
published values. Run:

```bash
pytest tests/ -v
```

Additional tests check known edge cases: perfect separation should give
Tau of exactly 1.0, identical distributions should give Tau-U near zero,
and reversing the improvement direction (for behaviors where lower is
better, like tantrum frequency) should flip the sign correctly.

## Project structure

```
sced-analyzer/
├── app.py                       # Streamlit dashboard
├── src/
│   ├── tau_u.py                  # Tau, Tau-U (both formulas), PND, PEM
│   ├── multiple_baseline.py      # Multi-case analysis + synthetic data
│   └── plotting.py               # WWC-style single-case graphs
├── tests/
│   └── test_tau_u.py             # Validated against published literature
└── requirements.txt
```

## Limitations and scope

- Tau-U as implemented here corrects for baseline trend only (the most
  commonly used variant). The original paper also describes variants
  correcting for intervention-phase trend, which aren't implemented here.
- This tool computes statistical effect sizes. It does not replace WWC's
  full visual analysis standards (level, trend, variability, immediacy of
  effect, overlap, consistency across phases), which should be applied
  alongside these numbers, not instead of them.
- Designed for practitioner use with de-identified or synthetic data. If
  using with real student or client data, follow your institution's data
  privacy and IRB/FERPA requirements. This tool has no data storage or
  transmission of its own (everything runs locally in your browser
  session), but that doesn't substitute for institutional policy.

## Background

Built by Vikram Goud Thorupunuri, PhD student in Educational Psychology
(Research, Measurement & Statistics), with a background in Information
Systems and Mechanical Engineering.

## License

MIT
