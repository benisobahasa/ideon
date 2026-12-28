# Method

A query is accepted by the small model when `score >= t`.

Loss for one query is 1 if it is accepted, the small answer is wrong **and** the large answer is right. Errors that both models make are not counted.

**Threshold** (conformal risk control, Angelopoulos et al.): the smallest `t` with `(harmful accepted + 1) / (n + 1) <= alpha`. If none exists, everything goes to the large model.

**Modes**: `pooled` uses one threshold for all languages. `per_language` calibrates each language on its own data.

**Status**: each random split is classified with one-sided Clopper-Pearson bounds (Bonferroni across languages): pass if upper bound <= alpha, fail if lower bound > alpha. `PASS` or `FAIL` is reported only if at least 90% of splits agree, otherwise `INCONCLUSIVE`. This is a stability rule, not a confidence level, because splits reuse data.

**mean_risk** averages over the same splits. It is descriptive.

**Margin**: `--calibrate-at` sets a calibration target below alpha. The threshold controls expected risk at that target, while status is still judged against alpha. Choose it before looking at results.

## Limits

- The guarantee is on *expected* risk, not on each calibration draw, and not per query.
- It assumes calibration and deployment data are exchangeable. Distribution shift breaks it.
- With fewer than `1/alpha - 1` calibration rows in a language (19 at 5%), nothing can be accepted.
- Wrong labels give wrong audits. Grading quality can differ between languages.
