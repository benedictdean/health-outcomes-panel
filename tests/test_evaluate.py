import numpy as np
import pytest

from hop.evaluate import bootstrap_ci


def test_bootstrap_ci_is_reproducible():
    values = np.array([10, 12, 14, 16, 18, 20])

    first = bootstrap_ci(values, np.median, n=1_000, seed=42)
    second = bootstrap_ci(values, np.median, n=1_000, seed=42)

    assert first == second


def test_bootstrap_ci_returns_valid_interval():
    values = np.array([10, 12, 14, 16, 18, 20])

    lower, upper = bootstrap_ci(
        values,
        np.median,
        n=1_000,
        seed=42,
    )

    assert lower <= np.median(values) <= upper


def test_bootstrap_ci_rejects_too_few_observations():
    with pytest.raises(ValueError):
        bootstrap_ci([10], np.mean)


def test_bootstrap_ci_rejects_non_finite_values():
    with pytest.raises(ValueError):
        bootstrap_ci([10, np.nan, 20], np.mean)


def test_bootstrap_ci_rejects_invalid_resample_count():
    with pytest.raises(ValueError):
        bootstrap_ci([10, 20], np.mean, n=0)
