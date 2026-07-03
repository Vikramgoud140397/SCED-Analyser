"""
multiple_baseline.py

Support for multiple-baseline-across-participants designs, the most common
single-case design used in special education and ABA practice: the same
intervention is introduced to different cases (students/clients) at
staggered time points, so each case's own pre-intervention baseline serves
as its control. Effect is credible if behavior changes only after each
case's individual intervention point, not all at once (which would suggest
a confound like a school-wide event rather than the intervention itself).

Also includes a synthetic data generator for demoing the tool without
requiring real (and sensitive) student/client data.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .tau_u import tau_u, pnd, pem


def analyze_multiple_baseline(cases: dict, improvement: str = "increase",
                               tau_version: str = "revised") -> pd.DataFrame:
    """
    Run Tau-U, PND, and PEM for each case in a multiple-baseline design.

    Parameters
    ----------
    cases : dict
        Maps case name -> {"baseline": [...], "intervention": [...]}
    improvement : "increase" or "decrease"
    tau_version : "revised" or "original"

    Returns
    -------
    DataFrame, one row per case, with effect sizes and phase sizes.
    """
    rows = []
    for case_name, phases in cases.items():
        baseline = phases["baseline"]
        intervention = phases["intervention"]
        result = tau_u(baseline, intervention, improvement=improvement,
                        version=tau_version)
        row = {
            "case": case_name,
            "n_baseline": result["n_baseline"],
            "n_intervention": result["n_intervention"],
            "tau_u": result["tau_u"],
            "interpretation": result["interpretation"],
            "exceeds_theoretical_bounds": result["exceeds_theoretical_bounds"],
            "baseline_trend_tau": result["baseline_trend_tau"],
            "pnd": pnd(baseline, intervention, improvement=improvement),
            "pem": pem(baseline, intervention, improvement=improvement),
        }
        rows.append(row)
    return pd.DataFrame(rows)


def generate_synthetic_case(n_baseline: int = 8, n_intervention: int = 10,
                             true_effect: float = 2.5, baseline_trend: float = 0.0,
                             noise_sd: float = 1.0, seed: int | None = None) -> dict:
    """
    Simulate one case's session-by-session data for demo purposes.

    Parameters
    ----------
    n_baseline, n_intervention : number of sessions in each phase
    true_effect : mean level shift from baseline to intervention (in the
        same units as the outcome, e.g., "points" or "% correct")
    baseline_trend : per-session drift already happening during baseline
        (useful for demoing the Tau-U baseline-trend correction)
    noise_sd : session-to-session measurement noise
    seed : RNG seed for reproducibility

    Returns
    -------
    dict with "baseline" and "intervention" score lists
    """
    rng = np.random.default_rng(seed)
    baseline_level = 5.0
    baseline = baseline_level + baseline_trend * np.arange(n_baseline) \
        + rng.normal(0, noise_sd, n_baseline)
    intervention_level = baseline_level + baseline_trend * n_baseline + true_effect
    intervention = intervention_level + rng.normal(0, noise_sd, n_intervention)
    return {
        "baseline": np.round(np.clip(baseline, 0, None), 1).tolist(),
        "intervention": np.round(np.clip(intervention, 0, None), 1).tolist(),
    }


def generate_synthetic_multiple_baseline(n_cases: int = 3, true_effect: float = 2.5,
                                          seed: int = 42) -> dict:
    """
    Simulate a multiple-baseline-across-participants dataset: each case gets
    a different (staggered) baseline length, mimicking the staggered
    intervention start times that define this design.
    """
    rng = np.random.default_rng(seed)
    cases = {}
    for i in range(n_cases):
        n_baseline = 5 + i * 3  # staggered baseline lengths: 5, 8, 11, ...
        case_seed = int(rng.integers(0, 1_000_000))
        cases[f"Student {i + 1}"] = generate_synthetic_case(
            n_baseline=n_baseline, n_intervention=10, true_effect=true_effect,
            seed=case_seed,
        )
    return cases
