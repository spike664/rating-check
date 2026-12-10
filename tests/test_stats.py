import numpy as np
import pytest
from scipy.stats import spearmanr

from ratingcheck import stats


def test_spearman_matches_scipy_with_ties():
    rng = np.random.default_rng(1)
    x = rng.integers(0, 10, 200).astype(float)
    y = x + rng.normal(0, 3, 200)
    assert stats.spearman(x, y) == pytest.approx(spearmanr(x, y).statistic)


def test_bootstrap_interval_contains_estimate_and_is_repeatable():
    rng = np.random.default_rng(2)
    x = rng.normal(size=300)
    y = 0.5 * x + rng.normal(size=300)
    low, high = stats.bootstrap_ci(x, y, n_boot=500, seed=7)
    assert low < stats.spearman(x, y) < high
    assert (low, high) == stats.bootstrap_ci(x, y, n_boot=500, seed=7)


def test_permutation_p_small_for_strong_link_and_large_for_none():
    rng = np.random.default_rng(3)
    x = rng.normal(size=200)
    assert stats.permutation_p(x, x + rng.normal(0, 0.5, 200), n_perm=999) == 1 / 1000
    p_none = stats.permutation_p(x, rng.normal(size=200), n_perm=999, alternative="two-sided")
    assert p_none > 0.01


def test_permutation_one_sided_ignores_negative_link():
    rng = np.random.default_rng(4)
    x = rng.normal(size=200)
    assert stats.permutation_p(x, -x, n_perm=499) == 1.0


def test_holm_matches_hand_calculation():
    p = np.array([0.01, 0.04, 0.03, 0.005])
    # sorted: 0.005*4=0.02, 0.01*3=0.03, 0.03*2=0.06, 0.04*1=0.04 -> max so far 0.06
    assert stats.holm(p) == pytest.approx([0.03, 0.06, 0.06, 0.02])


def test_ols_coefficient_recovers_slope():
    rng = np.random.default_rng(5)
    x = rng.normal(size=500)
    y = 2.0 * x + 1.0 + rng.normal(0, 0.1, 500)
    X = np.column_stack([np.ones(500), x])
    assert stats.ols_coef(y, X, 1) == pytest.approx(2.0, abs=0.02)
    low, high = stats.bootstrap_coef_ci(y, X, 1, n_boot=200)
    assert low < 2.0 < high
