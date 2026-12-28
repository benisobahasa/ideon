"""Compare one pooled threshold against per-language thresholds."""
import random
from collections import defaultdict

from .metrics import describe
from .risk import ESCALATE_ALL, bounds, crc_threshold

MODES = ("pooled", "per_language")
STABLE = 0.9


def _split(groups, rng, fraction):
    cal, test = {}, {}
    names = sorted({r.group for rows in groups.values() for r in rows if r.group})
    if names:
        # One assignment per group, shared by all languages (parallel texts).
        rng.shuffle(names)
        chosen = set(names[:int(len(names) * fraction)])
        for lang, rows in groups.items():
            alone = [r for r in rows if not r.group]
            rng.shuffle(alone)
            cut = int(len(alone) * fraction)
            cal[lang] = [r for r in rows if r.group in chosen] + alone[:cut]
            test[lang] = [r for r in rows if r.group and r.group not in chosen] + alone[cut:]
            if not cal[lang] or not test[lang]:
                raise ValueError(f"too few groups to split language {lang}")
        return cal, test
    for lang, rows in groups.items():
        rows = rows[:]
        rng.shuffle(rows)
        cut = int(len(rows) * fraction)
        cal[lang], test[lang] = rows[:cut], rows[cut:]
    return cal, test


def _thresholds(cal, alpha, mode):
    if mode == "pooled":
        t = crc_threshold([r for rows in cal.values() for r in rows], alpha)
        return {lang: t for lang in cal}
    return {lang: crc_threshold(rows, alpha) for lang, rows in cal.items()}


def _count(rows, threshold):
    accepted = [r for r in rows if r.score >= threshold]
    return sum(r.harmful_if_accepted for r in accepted), len(accepted)


def audit(records, alpha=0.05, splits=100, seed=0, cal_fraction=0.5, delta=0.05,
          calibrate_at=None):
    """Audit each language over many random calibration/test splits.

    PASS or FAIL is reported only if at least STABLE of the splits agree. This is
    a stability rule, not a confidence level: splits reuse the same data.

    Thresholds are calibrated at calibrate_at (default alpha) and judged against
    alpha. A lower target leaves a margin: more certain, fewer calls saved.
    """
    target = alpha if calibrate_at is None else calibrate_at
    if not 0 < target <= alpha < 1:
        raise ValueError("need 0 < calibrate_at <= alpha < 1")
    if splits < 1 or not 0 < cal_fraction < 1 or not 0 < delta < 1:
        raise ValueError("need splits >= 1 and fractions between 0 and 1")
    groups = defaultdict(list)
    for r in sorted(records, key=lambda r: r.id):  # input order must not matter
        groups[r.language].append(r)
    groups = dict(sorted(groups.items()))
    small = [l for l, rows in groups.items() if len(rows) < 2]
    if small:
        raise ValueError(f"need at least 2 records per language: {small}")

    level = delta / len(groups)  # Bonferroni across languages
    rng = random.Random(seed)
    keys = [(m, l) for m in MODES for l in groups]
    sums = {k: {"risk": 0.0, "saved": 0.0, "PASS": 0, "FAIL": 0} for k in keys}
    first = {}
    for index in range(splits):
        cal, test = _split(groups, rng, cal_fraction)
        for mode in MODES:
            thresholds = _thresholds(cal, target, mode)
            for lang, rows in test.items():
                harmful, accepted = _count(rows, thresholds[lang])
                total = sums[mode, lang]
                if index == 0:
                    first[mode, lang] = (rows, thresholds[lang])
                total["risk"] += harmful / len(rows)
                total["saved"] += accepted / len(rows)
                lower, upper = bounds(harmful, len(rows), level)
                if lower > alpha:
                    total["FAIL"] += 1
                elif upper <= alpha:
                    total["PASS"] += 1

    def summary(mode, lang):
        total, rows = sums[mode, lang], groups[lang]
        shares = {name: total[name] / splits for name in ("PASS", "FAIL")}
        status = next((n for n, v in shares.items() if v >= STABLE), "INCONCLUSIVE")
        return {
            "n": len(rows),
            "small_accuracy": sum(r.small_correct for r in rows) / len(rows),
            "large_accuracy": sum(r.large_correct for r in rows) / len(rows),
            "mean_risk": total["risk"] / splits,
            "mean_saved": total["saved"] / splits,
            "pass_share": shares["PASS"], "fail_share": shares["FAIL"],
            "status": status,
            **describe(rows, *first[mode, lang], total["saved"] / splits,
                       total["risk"] / splits, seed),
        }

    return {mode: {lang: summary(mode, lang) for lang in groups} for mode in MODES}
