"""Rank correlation, bootstrap intervals, permutation tests and the Holm correction.

All functions take plain arrays with no missing values. Every random step takes a seed so
that reruns give identical numbers.
"""

import numpy as np
from scipy.stats import rankdata


def _row_corr(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Pearson correlation of matching rows of two 2-D arrays (or a row against b)."""
    a = a - a.mean(axis=-1, keepdims=True)
    b = b - b.mean(axis=-1, keepdims=True)
    num = (a * b).sum(axis=-1)
    den = np.sqrt((a * a).sum(axis=-1) * (b * b).sum(axis=-1))
    with np.errstate(invalid="ignore", divide="ignore"):
        return num / den


def spearman(x: np.ndarray, y: np.ndarray) -> float:
    """Spearman rank correlation with average ranks for ties."""
    return float(_row_corr(rankdata(x), rankdata(y)))


def bootstrap_ci(
    x: np.ndarray, y: np.ndarray, n_boot: int = 2000, seed: int = 2018, level: float = 0.95
) -> tuple[float, float]:
    """Percentile bootstrap interval of the Spearman correlation, resampling players."""
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(x), size=(n_boot, len(x)))
    rho = _row_corr(rankdata(x[idx], axis=1), rankdata(y[idx], axis=1))
    rho = rho[~np.isnan(rho)]
    tail = (1 - level) / 2 * 100
    low, high = np.percentile(rho, [tail, 100 - tail])
    return float(low), float(high)


def permutation_p(
    x: np.ndarray,
    y: np.ndarray,
    n_perm: int = 10_000,
    seed: int = 2018,
    alternative: str = "greater",
    chunk: int = 1000,
) -> float:
    """Permutation p-value of the Spearman correlation: (1 + extreme count) / (1 + n_perm).

    alternative "greater" tests rho > 0; "two-sided" compares absolute values.
    """
    if alternative not in ("greater", "two-sided"):
        raise ValueError(f"unknown alternative {alternative!r}")
    rng = np.random.default_rng(seed)
    rx, ry = rankdata(x), rankdata(y)
    observed = _row_corr(rx, ry)
    extreme = 0
    done = 0
    while done < n_perm:
        k = min(chunk, n_perm - done)
        perm = rng.permuted(np.tile(rx, (k, 1)), axis=1)
        rho = _row_corr(perm, ry)
        if alternative == "greater":
            extreme += int((rho >= observed - 1e-12).sum())
        else:
            extreme += int((np.abs(rho) >= abs(observed) - 1e-12).sum())
        done += k
    return (1 + extreme) / (1 + n_perm)


def holm(p: np.ndarray) -> np.ndarray:
    """Holm step-down adjusted p-values (family-wise error), in the input order."""
    p = np.asarray(p, dtype=float)
    m = len(p)
    if m == 0:
        return p
    order = np.argsort(p, kind="stable")
    adjusted = np.maximum.accumulate((m - np.arange(m)) * p[order])
    out = np.empty(m)
    out[order] = np.minimum(adjusted, 1.0)
    return out


def ols_coef(y: np.ndarray, X: np.ndarray, col: int) -> float:
    """Least-squares coefficient of column `col` of X (X should hold an intercept column)."""
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    return float(beta[col])


def bootstrap_coef_ci(
    y: np.ndarray, X: np.ndarray, col: int, n_boot: int = 2000, seed: int = 2018
) -> tuple[float, float]:
    """95% percentile bootstrap interval of one least-squares coefficient, resampling rows."""
    rng = np.random.default_rng(seed)
    n = len(y)
    coefs = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.integers(0, n, size=n)
        coefs[b] = ols_coef(y[idx], X[idx], col)
    coefs = coefs[np.isfinite(coefs)]
    low, high = np.percentile(coefs, [2.5, 97.5])
    return float(low), float(high)
