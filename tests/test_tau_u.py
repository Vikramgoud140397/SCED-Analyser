"""
Validates tau_u.py against published worked examples from the original
Tau-U literature (Parker, Vannest, Davis, & Sauber, 2011a; Parker, Vannest,
& Davis, 2011b; Parker, Vannest, & Davis, 2014), as tabulated by
Pustejovsky (2016), "What is Tau-U?" (https://jepusto.com/posts/what-is-Tau-U/).

These are not synthetic sanity checks -- they are the actual numbers
reported in peer-reviewed sources, so a passing test here means the
implementation matches the literature exactly, not just "runs without
crashing."
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from src.tau_u import tau_u, tau, pnd, pem

# (source, baseline, intervention, expected_original, expected_revised)
PUBLISHED_EXAMPLES = [
    ("2011a Figure 2", [2, 3, 5, 3], [4, 5, 5, 7, 6], 0.5000000, 0.6500000),
    ("2011b Figure 1", [20, 20, 26, 25, 22, 23], [28, 25, 24, 27, 30, 30, 29],
     0.5438596, 0.7380952),
    ("2011b Table 1", [3, 3, 4, 5], [4, 5, 6, 7, 7], 0.4230769, 0.5500000),
    ("2014 Figure 4.1", [22, 21, 23, 23, 23, 22], [24, 22, 23, 23, 24, 26, 25],
     0.4385965, 0.5952381),
]


@pytest.mark.parametrize("source,base,interv,expected_original,expected_revised",
                          PUBLISHED_EXAMPLES)
def test_tau_u_revised_matches_published_values(source, base, interv,
                                                  expected_original, expected_revised):
    result = tau_u(base, interv, version="revised")
    assert result["tau_u"] == pytest.approx(expected_revised, abs=1e-4), (
        f"{source}: expected revised Tau-U={expected_revised}, got {result['tau_u']}"
    )


@pytest.mark.parametrize("source,base,interv,expected_original,expected_revised",
                          PUBLISHED_EXAMPLES)
def test_tau_u_original_matches_published_values(source, base, interv,
                                                   expected_original, expected_revised):
    result = tau_u(base, interv, version="original")
    assert result["tau_u"] == pytest.approx(expected_original, abs=1e-4), (
        f"{source}: expected original Tau-U={expected_original}, got {result['tau_u']}"
    )


def test_perfect_separation_gives_tau_of_one():
    """If every intervention point exceeds every baseline point with no
    baseline trend, plain Tau (no correction) should be exactly 1.0."""
    baseline = [1, 2, 1, 2]
    intervention = [10, 11, 12, 13]
    result = tau(baseline, intervention)
    assert result == pytest.approx(1.0)


def test_no_effect_gives_tau_near_zero():
    """Identical, non-trending baseline and intervention distributions
    should give a Tau-U close to zero."""
    baseline = [5, 4, 6, 5, 4, 6]
    intervention = [5, 6, 4, 5, 6, 4]
    result = tau_u(baseline, intervention)
    assert abs(result["tau_u"]) < 0.25


def test_decrease_direction_flips_correctly():
    """For a target behavior where lower = better (e.g., tantrum frequency),
    a drop from baseline to intervention should give a strongly positive
    Tau-U when improvement='decrease'."""
    baseline = [10, 9, 11, 10]
    intervention = [2, 1, 3, 2]
    result = tau_u(baseline, intervention, improvement="decrease")
    assert result["tau_u"] > 0.8


def test_pnd_basic_case():
    baseline = [2, 3, 5, 3]
    intervention = [4, 5, 5, 7, 6]
    # baseline max = 5; intervention points strictly exceeding 5: 7, 6 -> 2/5 = 40%
    assert pnd(baseline, intervention) == pytest.approx(40.0)


def test_pem_basic_case():
    baseline = [2, 3, 5, 3]
    intervention = [4, 5, 5, 7, 6]
    # baseline median = 3.0; intervention points exceeding 3.0: 4,5,5,7,6 -> 5/5 = 100%
    assert pem(baseline, intervention) == pytest.approx(100.0)


def test_revised_formula_can_exceed_theoretical_bounds():
    """Known limitation: the revised Tau-U formula (denominator = m*n) is not
    mathematically bounded to [-1, 1] the way the original formula is. This
    happens when baseline is notably longer than intervention with a slight
    baseline trend to correct for. The tool must detect and flag this rather
    than silently reporting a misleading number."""
    from src.multiple_baseline import generate_synthetic_multiple_baseline

    cases = generate_synthetic_multiple_baseline(n_cases=3, true_effect=3.0, seed=3)
    baseline = cases["Student 2"]["baseline"]
    intervention = cases["Student 2"]["intervention"]

    result = tau_u(baseline, intervention, version="revised")
    assert abs(result["tau_u"]) > 1.0
    assert result["exceeds_theoretical_bounds"] is True

    # The original formula, computed on the same data, must stay in bounds.
    result_original = tau_u(baseline, intervention, version="original")
    assert abs(result_original["tau_u"]) <= 1.0
    assert result_original["exceeds_theoretical_bounds"] is False


def test_normal_case_does_not_flag_out_of_bounds():
    """Sanity check: well-behaved data with comparable phase lengths should
    not trigger the out-of-bounds flag."""
    baseline = [3, 3, 4, 5]
    intervention = [4, 5, 6, 7, 7]
    result = tau_u(baseline, intervention, version="revised")
    assert result["exceeds_theoretical_bounds"] is False
