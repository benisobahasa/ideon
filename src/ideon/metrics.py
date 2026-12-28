"""Error rates, a naive baseline and cluster bootstrap intervals."""
import random
from collections import defaultdict

NAIVE_THRESHOLD = 0.9
RESAMPLES = 1000


def interval(rows, value, seed=0):
    """95% percentile interval for the mean of value(row), resampling groups."""
    groups = defaultdict(list)
    for r in rows:
        groups[r.group or "row:" + r.id].append(value(r))
    totals = [(sum(v), len(v)) for _, v in sorted(groups.items())]
    rng = random.Random(seed)
    means = []
    for _ in range(RESAMPLES):
        picked = rng.choices(totals, k=len(totals))
        means.append(sum(s for s, _ in picked) / sum(n for _, n in picked))
    means.sort()
    return [means[int(0.025 * RESAMPLES)], means[int(0.975 * RESAMPLES) - 1]]


def describe(rows, test_rows, threshold, saved, regret, seed):
    n = len(rows)
    test_error = sum(not (r.small_correct if r.score >= threshold else r.large_correct)
                     for r in test_rows) / len(test_rows)
    naive = [r for r in rows if r.score >= NAIVE_THRESHOLD]
    return {
        "small_accuracy_ci": interval(rows, lambda r: r.small_correct, seed),
        "large_accuracy_ci": interval(rows, lambda r: r.large_correct, seed),
        "test_cascade_error": test_error,
        "test_cascade_error_ci": interval(
            test_rows, lambda r: not (r.small_correct if r.score >= threshold
                                      else r.large_correct), seed),
        "test_regret_ci": interval(
            test_rows, lambda r: r.harmful_if_accepted and r.score >= threshold, seed),
        "test_large_error": sum(not r.large_correct for r in test_rows) / len(test_rows),
        "test_small_error": sum(not r.small_correct for r in test_rows) / len(test_rows),
        "naive_regret": sum(r.harmful_if_accepted for r in naive) / n,
        "naive_saved": len(naive) / n,
    }
