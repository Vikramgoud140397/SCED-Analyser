"""
tau_u.py

Nonoverlap effect size statistics for Single-Case Experimental Design (SCED)
analysis, as used in special education, applied behavior analysis (ABA),
speech-language pathology, and occupational/physical therapy research.

Implements:
- Tau (nonoverlap between baseline and intervention phases)
- Tau-U (Parker, Vannest, Davis, & Sauber, 2011), BOTH published variants,
  since the original 2011 paper and the widely-used online calculator
  (singlecaseresearch.org) use two different formulas that give materially
  different numbers. Most implementations silently pick one; this module
  is explicit about which is used and offers both. See:
  Pustejovsky, J. E. (2016). "What is Tau-U?"
- Percentage of Non-overlapping Data (PND; Scruggs, Mastropieri, & Casto, 1987)
- Percentage of data points Exceeding the Median (PEM; Ma, 2006)

All effect sizes assume you're comparing a baseline ("A") phase to an
intervention ("B") phase for a single case (one student, one client, one
participant). For multiple-baseline-across-participants designs, compute
per-case and aggregate (see multiple_baseline.py).
"""

from __future__ import annotations

import numpy as np


def _kendall_s_between(a: np.ndarray, b: np.ndarray) -> float:
    """Kendall's S statistic comparing every pair (a_i, b_j): counts how many
    b_j > a_i minus how many b_j < a_i, across all m x n pairs."""
    diff = b[None, :] - a[:, None]          # shape (m, n)
    return float(np.sum(np.sign(diff)))


def _kendall_s_within(a: np.ndarray) -> float:
    """Kendall's S statistic for the trend within a single phase: counts how
    many later points exceed earlier points minus the reverse, across all
    m(m-1)/2 within-phase pairs (used to detect/correct for baseline trend)."""
    m = len(a)
    total = 0.0
    for i in range(m - 1):
        diff = a[i + 1:] - a[i]
        total += np.sum(np.sign(diff))
    return float(total)


def tau(baseline: np.ndarray, intervention: np.ndarray,
        improvement: str = "increase") -> float:
    """
    Basic Tau: nonoverlap between baseline and intervention phases, with no
    trend correction. Equivalent to a linear rescaling of NAP (Non-overlap
    of All Pairs) to the range [-1, 1].

    Parameters
    ----------
    baseline, intervention : array-like
        Session-by-session scores for each phase, in chronological order.
    improvement : "increase" or "decrease"
        Whether higher scores (e.g., correct responses) or lower scores
        (e.g., problem behavior frequency) represent improvement.

    Returns
    -------
    float in [-1, 1]. Positive values indicate improvement from baseline
    to intervention (in the direction specified).
    """
    a = np.asarray(baseline, dtype=float)
    b = np.asarray(intervention, dtype=float)
    if improvement == "decrease":
        a, b = -a, -b
    m, n = len(a), len(b)
    s_p = _kendall_s_between(a, b)
    return s_p / (m * n)


def tau_u(baseline: np.ndarray, intervention: np.ndarray,
          improvement: str = "increase", correct_baseline_trend: bool = True,
          version: str = "revised") -> dict:
    """
    Tau-U: Tau with an optional correction for baseline trend (Parker,
    Vannest, Davis, & Sauber, 2011).

    IMPORTANT: there are two published formulas for Tau-U that give
    different numbers for the same data (see module docstring). Set
    `version` explicitly:
      - "revised"  (default): Tau-U = (S_P - S_A) / (m*n)
        This is the formula used by the official singlecaseresearch.org
        web calculator and most review papers since 2011.
      - "original": Tau-U = (S_P - S_A) / (m*n + m*(m-1)/2)
        This is the formula from the original 2011 Behavior Therapy paper.

    Parameters
    ----------
    baseline, intervention : array-like
        Session-by-session scores, chronological order within each phase.
    improvement : "increase" or "decrease"
    correct_baseline_trend : bool
        If True (default), subtracts out any improving trend already
        present in baseline, so the effect size reflects change caused by
        the intervention rather than a trend that was already happening.
        If False, returns plain Tau (equivalent to tau() above).
    version : "revised" or "original"

    Returns
    -------
    dict with keys:
        tau_u : float, the effect size
        version : which formula was used
        baseline_trend_tau : Kendall's tau for the within-baseline trend
        n_baseline, n_intervention : phase sizes
        interpretation : plain-language magnitude label (Vannest & Ninci, 2015
            thresholds: <0.20 small, 0.20-0.60 moderate, 0.60-0.80 large,
            >0.80 very large. Applied to the magnitude regardless of sign.)
    """
    a = np.asarray(baseline, dtype=float)
    b = np.asarray(intervention, dtype=float)
    if improvement == "decrease":
        a, b = -a, -b

    m, n = len(a), len(b)
    s_p = _kendall_s_between(a, b)
    s_a = _kendall_s_within(a) if correct_baseline_trend else 0.0

    if version == "original":
        denom = m * n + m * (m - 1) / 2
    elif version == "revised":
        denom = m * n
    else:
        raise ValueError('version must be "revised" or "original"')

    value = (s_p - s_a) / denom
    baseline_trend_tau = s_a / (m * (m - 1) / 2) if m > 1 else 0.0

    abs_val = abs(value)
    if abs_val < 0.20:
        interpretation = "small / weak effect"
    elif abs_val < 0.60:
        interpretation = "moderate effect"
    elif abs_val < 0.80:
        interpretation = "large effect"
    else:
        interpretation = "very large effect"

    # KNOWN LIMITATION: the "revised" Tau-U formula (denominator = m*n) is
    # not mathematically guaranteed to stay within [-1, 1], unlike plain Tau
    # or the "original" formula. This happens most often when baseline is
    # notably longer than the intervention phase and there is some baseline
    # trend to correct for -- exactly the situation that arises in staggered
    # multiple-baseline designs. This is a documented issue in the
    # literature (Brossart, Laird, & Armstrong, 2018, Cogent Psychology,
    # who list "arithmetic problems that lead to unexpected and
    # difficult-to-interpret results, especially when controlling for
    # baseline trend" as a known Tau-U limitation), not a computation error.
    exceeds_bounds = abs_val > 1.0

    return {
        "tau_u": round(value, 4),
        "version": version,
        "baseline_trend_corrected": correct_baseline_trend,
        "baseline_trend_tau": round(baseline_trend_tau, 4),
        "n_baseline": m,
        "n_intervention": n,
        "interpretation": interpretation,
        "exceeds_theoretical_bounds": exceeds_bounds,
    }


def pnd(baseline: np.ndarray, intervention: np.ndarray,
        improvement: str = "increase") -> float:
    """
    Percentage of Non-overlapping Data (Scruggs, Mastropieri, & Casto, 1987).
    The percentage of intervention-phase points that exceed the most
    extreme (best) baseline point, in the direction of improvement.

    Widely reported but known to be sensitive to a single outlier baseline
    point; report alongside Tau-U rather than in place of it.
    """
    a = np.asarray(baseline, dtype=float)
    b = np.asarray(intervention, dtype=float)
    if improvement == "increase":
        threshold = a.max()
        exceeding = np.sum(b > threshold)
    else:
        threshold = a.min()
        exceeding = np.sum(b < threshold)
    return round(100 * exceeding / len(b), 2)


def pem(baseline: np.ndarray, intervention: np.ndarray,
        improvement: str = "increase") -> float:
    """
    Percentage of data points Exceeding the Median (Ma, 2006). The
    percentage of intervention-phase points that exceed the baseline
    median, in the direction of improvement. More robust to baseline
    outliers than PND.
    """
    a = np.asarray(baseline, dtype=float)
    b = np.asarray(intervention, dtype=float)
    median = np.median(a)
    if improvement == "increase":
        exceeding = np.sum(b > median)
    else:
        exceeding = np.sum(b < median)
    return round(100 * exceeding / len(b), 2)
