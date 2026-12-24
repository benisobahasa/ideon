"""Conformal risk control thresholds and exact binomial bounds (stdlib only)."""
import math

ESCALATE_ALL = math.inf


def crc_threshold(records, alpha):
    """Smallest threshold t with (harmful accepted at t + 1) / (n + 1) <= alpha.

    A record is accepted by the small model when score >= t. The loss is bounded
    by 1 and non-increasing in t, as conformal risk control requires.
    Returns ESCALATE_ALL when no finite threshold can be certified.
    """
    if not 0 < alpha < 1:
        raise ValueError("alpha must be between 0 and 1")
    n = len(records)
    ordered = sorted(records, key=lambda r: r.score, reverse=True)
    best, harmful, i = ESCALATE_ALL, 0, 0
    while i < n:
        score = ordered[i].score
        while i < n and ordered[i].score == score:  # ties move together
            harmful += ordered[i].harmful_if_accepted
            i += 1
        if (harmful + 1) / (n + 1) > alpha:
            break
        best = score
    return best


def _cdf(k, n, p):
    """P[Binomial(n, p) <= k], summed in log space."""
    if p <= 0:
        return 1.0
    if p >= 1:
        return 1.0 if k >= n else 0.0
    base = math.lgamma(n + 1)
    total = 0.0
    for i in range(k + 1):
        total += math.exp(base - math.lgamma(i + 1) - math.lgamma(n - i + 1)
                          + i * math.log(p) + (n - i) * math.log1p(-p))
    return min(total, 1.0)


def _solve(k, n, target):
    low, high = 0.0, 1.0
    for _ in range(50):
        mid = (low + high) / 2
        if _cdf(k, n, mid) > target:
            low = mid
        else:
            high = mid
    return (low + high) / 2


def bounds(k, n, delta):
    """One-sided Clopper-Pearson (lower, upper) bounds, each at level delta."""
    if n == 0:
        return 0.0, 1.0
    upper = 1.0 if k == n else _solve(k, n, delta)
    lower = 0.0 if k == 0 else _solve(k - 1, n, 1 - delta)
    return lower, upper
