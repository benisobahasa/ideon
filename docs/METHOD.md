# Method

A query is accepted by the small model when `score >= t`.

Loss for one query is 1 if it is accepted, the small answer is wrong **and** the large answer is right. Errors that both models make are not counted.

**Threshold** (conformal risk control, Angelopoulos et al.): the smallest `t` with `(harmful accepted + 1) / (n + 1) <= alpha`. If none exists, everything goes to the large model.

**Modes**: `pooled` uses one threshold for all languages. `per_language` calibrates each language on its own data.

**Status**, from the first split, using one-sided Clopper-Pearson bounds with a Bonferroni correction across languages:
`PASS` upper bound <= alpha; `FAIL` lower bound > alpha; `INCONCLUSIVE` otherwise.
A method that targets risk close to alpha will often be INCONCLUSIVE. That is expected.

**mean_risk** averages over random splits. Splits reuse data, so it is descriptive, not extra evidence.

## Limits

- The guarantee is on *expected* risk, not on each calibration draw, and not per query.
- It assumes calibration and deployment data are exchangeable. Distribution shift breaks it.
- With fewer than `1/alpha - 1` calibration rows in a language (19 at 5%), nothing can be accepted.
- Wrong labels give wrong audits. Grading quality can differ between languages.
