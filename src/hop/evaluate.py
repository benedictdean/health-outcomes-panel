from collections.abc import Callable

import numpy as np


def bootstrap_ci(
    values: list[float] | np.ndarray,
    stat: Callable[[np.ndarray], float],
    n: int = 10_000,
    seed: int = 42,
) -> tuple[float, float]:
    """Calculate a 95% percentile bootstrap confidence interval.

    Each value must represent one independent sampling unit, such as
    one country's summary statistic or one country's paired change.
    """
    data = np.asarray(values, dtype=float)

    if data.ndim != 1:
        raise ValueError("Values must be a one-dimensional array.")

    if len(data) < 2:
        raise ValueError("At least two independent observations are required.")

    if not np.isfinite(data).all():
        raise ValueError("Values must not contain missing or infinite values.")

    if n < 1:
        raise ValueError("The number of bootstrap resamples must be positive.")

    rng = np.random.default_rng(seed)
    bootstrap_statistics = np.empty(n)

    for i in range(n):
        sample = rng.choice(data, size=len(data), replace=True)
        bootstrap_statistics[i] = stat(sample)

    if not np.isfinite(bootstrap_statistics).all():
        raise ValueError("The statistic produced non-finite bootstrap results.")

    lower, upper = np.percentile(bootstrap_statistics, [2.5, 97.5])

    return float(lower), float(upper)
