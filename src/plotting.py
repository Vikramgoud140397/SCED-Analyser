"""
plotting.py

Generates What Works Clearinghouse (WWC)-style single-case design graphs:
phase-separated line plots with a vertical phase-change line and optional
baseline/intervention trend lines, which is the field-standard visual
display format for single-case data (and required for WWC-standard visual
analysis alongside statistical effect sizes).
"""

from __future__ import annotations

import numpy as np
import matplotlib.pyplot as plt


def plot_single_case(baseline, intervention, title: str = "",
                      ylabel: str = "Score", show_trend_lines: bool = True):
    """
    Create a WWC-style AB phase plot for one case.

    Returns a matplotlib Figure.
    """
    baseline = np.asarray(baseline, dtype=float)
    intervention = np.asarray(intervention, dtype=float)
    m, n = len(baseline), len(intervention)

    sessions_a = np.arange(1, m + 1)
    sessions_b = np.arange(m + 1, m + n + 1)

    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(sessions_a, baseline, marker="o", color="#1f77b4", label="Baseline (A)")
    ax.plot(sessions_b, intervention, marker="s", color="#d62728", label="Intervention (B)")

    # Phase change line, drawn at the midpoint between the last baseline
    # session and the first intervention session (WWC convention).
    phase_line_x = m + 0.5
    ax.axvline(phase_line_x, color="gray", linestyle="--", linewidth=1)

    if show_trend_lines and m > 1:
        slope_a, intercept_a = np.polyfit(sessions_a, baseline, 1)
        ax.plot(sessions_a, slope_a * sessions_a + intercept_a,
                 color="#1f77b4", linestyle=":", alpha=0.6)
    if show_trend_lines and n > 1:
        slope_b, intercept_b = np.polyfit(sessions_b, intervention, 1)
        ax.plot(sessions_b, slope_b * sessions_b + intercept_b,
                 color="#d62728", linestyle=":", alpha=0.6)

    ax.set_xlabel("Session")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.legend(loc="best")
    fig.tight_layout()
    return fig


def plot_multiple_baseline(cases: dict, ylabel: str = "Score"):
    """
    Stacked panel plot for a multiple-baseline-across-participants design:
    one subplot per case, sharing the x-axis, so staggered intervention
    onset is visually apparent across cases (the core visual-analysis
    logic of this design).

    Parameters
    ----------
    cases : dict mapping case name -> {"baseline": [...], "intervention": [...]}

    Returns a matplotlib Figure.
    """
    n_cases = len(cases)
    fig, axes = plt.subplots(n_cases, 1, figsize=(8, 2.8 * n_cases), sharex=False)
    if n_cases == 1:
        axes = [axes]

    for ax, (case_name, phases) in zip(axes, cases.items()):
        baseline = np.asarray(phases["baseline"], dtype=float)
        intervention = np.asarray(phases["intervention"], dtype=float)
        m, n = len(baseline), len(intervention)
        sessions_a = np.arange(1, m + 1)
        sessions_b = np.arange(m + 1, m + n + 1)

        ax.plot(sessions_a, baseline, marker="o", color="#1f77b4", markersize=4)
        ax.plot(sessions_b, intervention, marker="s", color="#d62728", markersize=4)
        ax.axvline(m + 0.5, color="gray", linestyle="--", linewidth=1)
        ax.set_ylabel(case_name, rotation=0, labelpad=45, fontsize=9)
        ax.set_ylim(bottom=0)

    axes[-1].set_xlabel("Session")
    fig.suptitle("Multiple Baseline Across Participants", y=1.02)
    fig.tight_layout()
    return fig
