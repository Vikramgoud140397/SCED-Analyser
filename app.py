"""
SCED Analyzer. Single-Case Experimental Design analysis dashboard.

Run locally: streamlit run app.py
"""

import numpy as np
import pandas as pd
import streamlit as st

from src.tau_u import tau_u, pnd, pem
from src.multiple_baseline import (
    generate_synthetic_case,
    generate_synthetic_multiple_baseline,
    analyze_multiple_baseline,
)
from src.plotting import plot_single_case, plot_multiple_baseline

st.set_page_config(page_title="SCED Analyzer", layout="wide")

st.title("SCED Analyzer")
st.caption(
    "Statistical analysis for Single-Case Experimental Designs, used in special "
    "education progress monitoring, ABA, speech-language pathology, and OT/PT. "
    "Computes Tau-U, PND, and PEM effect sizes, validated against published literature values."
)

mode = st.sidebar.radio("Design type", ["Single case (AB)", "Multiple baseline across participants"])

st.sidebar.header("Effect size settings")
improvement = st.sidebar.selectbox(
    "What does improvement look like?",
    ["increase", "decrease"],
    format_func=lambda x: "Higher scores = better (e.g., % correct)" if x == "increase"
    else "Lower scores = better (e.g., problem behavior frequency)",
)
tau_version = st.sidebar.selectbox(
    "Tau-U formula",
    ["revised", "original"],
    format_func=lambda x: "Revised (2011b), matches singlecaseresearch.org calculator"
    if x == "revised" else "Original (2011a), from the first published paper",
)
st.sidebar.caption(
    "⚠️ The Tau-U literature has two different published formulas that give "
    "different numbers for the same data. This tool is explicit about which "
    "one it's using. Many tools aren't. See the README for details."
)

# ---------------------------------------------------------------------------
# Single case mode
# ---------------------------------------------------------------------------
if mode == "Single case (AB)":
    st.sidebar.header("Data")
    data_source = st.sidebar.radio("Data source", ["Use example data", "Enter my own"])

    if data_source == "Use example data":
        true_effect = st.sidebar.slider("Simulated intervention effect size", 0.0, 6.0, 3.0, 0.5)
        baseline_trend = st.sidebar.slider("Simulated baseline trend (drift)", -0.5, 0.5, 0.0, 0.1)
        case = generate_synthetic_case(n_baseline=8, n_intervention=10,
                                        true_effect=true_effect, baseline_trend=baseline_trend, seed=7)
        baseline_vals = case["baseline"]
        intervention_vals = case["intervention"]
        st.info("Using simulated data. Adjust the sliders in the sidebar to see how "
                "effect sizes respond to different intervention effects and baseline trends.")
    else:
        st.write("Enter comma-separated session scores for each phase:")
        c1, c2 = st.columns(2)
        baseline_str = c1.text_area("Baseline (A) sessions", "5, 4, 6, 5, 4, 5, 6, 5")
        intervention_str = c2.text_area("Intervention (B) sessions", "7, 8, 7, 9, 8, 9, 10, 9, 10, 9")
        try:
            baseline_vals = [float(x.strip()) for x in baseline_str.split(",") if x.strip()]
            intervention_vals = [float(x.strip()) for x in intervention_str.split(",") if x.strip()]
        except ValueError:
            st.error("Please enter numbers separated by commas only.")
            st.stop()
        if len(baseline_vals) < 3 or len(intervention_vals) < 3:
            st.warning("Enter at least 3 sessions per phase for a meaningful analysis.")
            st.stop()

    result = tau_u(baseline_vals, intervention_vals, improvement=improvement, version=tau_version)
    pnd_val = pnd(baseline_vals, intervention_vals, improvement=improvement)
    pem_val = pem(baseline_vals, intervention_vals, improvement=improvement)

    st.subheader("Results")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Tau-U", result["tau_u"])
    m2.metric("Interpretation", result["interpretation"])
    m3.metric("PND", f"{pnd_val}%")
    m4.metric("PEM", f"{pem_val}%")

    st.caption(
        f"Baseline trend (Kendall's tau): {result['baseline_trend_tau']} \u00b7 "
        f"n = {result['n_baseline']} baseline / {result['n_intervention']} intervention sessions \u00b7 "
        f"Formula: {result['version']}"
    )

    if result["exceeds_theoretical_bounds"]:
        st.warning(
            "This Tau-U value falls outside the -1 to 1 range that the statistic is "
            "supposed to be bounded by. This is a known limitation of the revised Tau-U "
            "formula, not a calculation error. It tends to happen when the baseline phase "
            "is notably longer than the intervention phase and there's some trend to "
            "correct for. Try switching to the original formula in the sidebar, or treat "
            "this result cautiously and lean on the visual plot below instead."
        )

    fig = plot_single_case(baseline_vals, intervention_vals,
                            title="Single-Case AB Design", ylabel="Score")
    st.pyplot(fig)

    with st.expander("What do these numbers mean?"):
        st.markdown(
            "- **Tau-U** combines how separated the two phases are with a correction for any "
            "trend already happening in baseline, so an intervention doesn't get credit for "
            "improvement that was already underway. Magnitude guide (Vannest & Ninci, 2015): "
            "< 0.20 small, 0.20–0.60 moderate, 0.60–0.80 large, > 0.80 very large.\n"
            "- **PND** (Percentage of Non-overlapping Data): the percent of intervention "
            "sessions that beat the single best baseline session. Simple but sensitive to "
            "one outlier baseline point.\n"
            "- **PEM** (Percentage of data points Exceeding the Median): the percent of "
            "intervention sessions that beat the baseline median. More robust than PND."
        )

# ---------------------------------------------------------------------------
# Multiple baseline mode
# ---------------------------------------------------------------------------
else:
    st.sidebar.header("Data")
    n_cases = st.sidebar.slider("Number of cases", 2, 6, 3)
    true_effect = st.sidebar.slider("Simulated intervention effect size", 0.0, 6.0, 3.0, 0.5)

    cases = generate_synthetic_multiple_baseline(n_cases=n_cases, true_effect=true_effect, seed=3)
    st.info(
        "Using simulated data with staggered baseline lengths across cases. This is the defining "
        "feature of a multiple-baseline design, which lets each case serve as its own control."
    )

    results_df = analyze_multiple_baseline(cases, improvement=improvement, tau_version=tau_version)

    st.subheader("Results by case")

    def highlight_out_of_bounds(row):
        if row["exceeds_theoretical_bounds"]:
            return ["background-color: #fff3cd"] * len(row)
        return [""] * len(row)

    styled = results_df.style.apply(highlight_out_of_bounds, axis=1)
    st.dataframe(styled, use_container_width=True)

    if results_df["exceeds_theoretical_bounds"].any():
        st.warning(
            "Rows highlighted above have a Tau-U value outside the -1 to 1 range. "
            "This is a known limitation of the revised Tau-U formula (it can happen "
            "when baseline is notably longer than the intervention phase, which is "
            "common in staggered multiple-baseline designs), not a calculation error. "
            "Try the original formula in the sidebar for those cases, or rely on the "
            "visual pattern in the plot below instead."
        )

    st.caption(
        "A credible multiple-baseline effect shows improvement appearing only after each "
        "case's own staggered intervention point, not all at once. That pattern (visible in "
        "the plot below) is what rules out coincidence/history as an explanation."
    )

    fig = plot_multiple_baseline(cases, ylabel="Score")
    st.pyplot(fig)
