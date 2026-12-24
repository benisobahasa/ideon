"""Compare one pooled threshold against per-language thresholds."""
import random
from collections import defaultdict

from .risk import ESCALATE_ALL, bounds, crc_threshold

MODES = ("pooled", "per_language")


def _split(groups, rng, fraction):
    cal, test = {}, {}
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


def audit(records, alpha=0.05, splits=100, seed=0, cal_fraction=0.5, delta=0.05):
    """Audit each language.

    mean_risk is averaged over random calibration/test splits. The status uses
    only the first split, because repeated splits are not independent evidence.
    """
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
    sums = {m: {l: [0.0, 0.0] for l in groups} for m in MODES}
    first = {}
    for index in range(splits):
        cal, test = _split(groups, rng, cal_fraction)
        for mode in MODES:
            thresholds = _thresholds(cal, alpha, mode)
            for lang, rows in test.items():
                harmful, accepted = _count(rows, thresholds[lang])
                sums[mode][lang][0] += harmful / len(rows)
                sums[mode][lang][1] += accepted / len(rows)
                if index == 0:
                    lower, upper = bounds(harmful, len(rows), level)
                    status = ("FAIL" if lower > alpha
                              else "PASS" if upper <= alpha else "INCONCLUSIVE")
                    t = thresholds[lang]
                    first[mode, lang] = {
                        "threshold": None if t == ESCALATE_ALL else t,
                        "n_calibration": len(cal[lang]), "n_test": len(rows),
                        "test_risk": harmful / len(rows),
                        "lower": lower, "upper": upper, "status": status,
                    }
    return {
        mode: {
            lang: dict(first[mode, lang],
                       mean_risk=sums[mode][lang][0] / splits,
                       mean_saved=sums[mode][lang][1] / splits)
            for lang in groups
        }
        for mode in MODES
    }
