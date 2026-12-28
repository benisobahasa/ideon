"""How many questions per language are needed for a clear PASS or FAIL?

Approximation for one calibration/test split with an assumed true risk.
Ideon also asks 90% of splits to agree, so treat the result as a rough guide.
"""
import argparse
import math


def cdf(k, n, p):
    """P[Binomial(n, p) <= k]."""
    if k < 0:
        return 0.0
    base = math.lgamma(n + 1)
    total = 0.0
    for i in range(min(k, n) + 1):
        total += math.exp(base - math.lgamma(i + 1) - math.lgamma(n - i + 1)
                          + i * math.log(p) + (n - i) * math.log1p(-p))
    return min(total, 1.0)


def quantile(q, n, p):
    """Smallest k with P[X <= k] >= q."""
    low, high = 0, n
    while low < high:
        mid = (low + high) // 2
        if cdf(mid, n, p) >= q:
            high = mid
        else:
            low = mid + 1
    return low


def power(n, risk, alpha, delta):
    if risk > alpha:  # chance of FAIL
        k = quantile(1 - delta, n, alpha) + 1
        return 1 - cdf(k - 1, n, risk)
    k = quantile(delta, n, alpha) - 1  # chance of PASS
    return cdf(k, n, risk)


def needed(risk, alpha=0.05, delta=0.01, target=0.8, limit=40000):
    """First test size (in steps of 25) reaching the target, or None."""
    for n in range(25, limit + 1, 25):
        if power(n, risk, alpha, delta) >= target:
            return n
    return None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("risks", type=float, nargs="+", help="expected risk, e.g. 0.077")
    p.add_argument("--alpha", type=float, default=0.05)
    p.add_argument("--languages", type=int, default=5)
    p.add_argument("--power", type=float, default=0.8)
    args = p.parse_args()
    if not all(0 < r < 1 and r != args.alpha for r in args.risks):
        p.error("each risk must be between 0 and 1 and differ from alpha")
    print("risk   test rows   total per language (50/50 split)")
    for risk in args.risks:
        n = needed(risk, args.alpha, 0.05 / args.languages, args.power)
        print(f"{risk:.3f}  " + (f"{n:>9}   {2 * n}" if n else "  over 40000"))


if __name__ == "__main__":
    main()
