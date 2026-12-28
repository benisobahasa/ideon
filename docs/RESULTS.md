# First results on real data (preliminary)

Run 24-27 December 2026. Belebele, 300 randomly sampled questions per language (1,500 total).
Small model: `Qwen/Qwen2.5-1.5B-Instruct` (local). Large model: `gemini-3.5-flash-lite` (API).
Risk budget: 5%. Risk = share of queries where accepting the small model lost a correct large-model answer.

| Language | Small acc. | Large acc. | Risk, pooled | Saved, pooled | Risk, per language | Saved, per language |
|---|---:|---:|---:|---:|---:|---:|
| English | 79.3% | 89.0% | 4.7% | 74.8% | 4.4% | 73.8% |
| Indonesian | 67.3% | 91.3% | 7.7% | 53.7% | 4.6% | 46.3% |
| Hindi | 42.7% | 86.7% | 3.6% | 14.4% | 4.2% | 16.4% |
| Javanese | 43.0% | 88.7% | 6.1% | 18.5% | 3.9% | 13.3% |
| Swahili | 41.3% | 91.7% | 1.7% | 4.9% | 4.4% | 10.6% |

## What we observe

- With one pooled threshold, mean risk averaged over the five languages is about 4.8%, while Indonesian (7.7%) and Javanese (6.1%) are above the budget.
- With per-language thresholds, mean risk is below 5% in all five languages.
- Savings differ widely under per-language thresholds: 73.8% of large-model calls for English, 10.6% for Swahili.

## What this does not show

- **Every language is INCONCLUSIVE.** About 150 test questions per split are too few to say any language statistically passes or fails. The risk differences are observations, not established violations.
- One model pair and one task (multiple-choice reading comprehension).
- Belebele is public, so either model may have seen it in training.
- Two questions can share a passage, so rows are not fully independent.
- 14 of 1,500 Gemini replies could not be parsed and were scored as wrong.
- "Saved" counts large-model calls, not money or energy.

## Reproduce

```bash
ideon audit docs/data/gemini.csv --out results-check
```

The data file holds scores and correctness flags only, derived from [Belebele](https://huggingface.co/datasets/facebook/belebele) (CC BY-SA 4.0); it is shared under the same licence. Settings and the data hash are in `docs/data/receipt.json`. Rerunning the models may give different answers, because hosted models change.

## Exploratory: calibration margin (same data)

Thresholds calibrated at 2.5% and judged against the 5% budget. This was tried **after** seeing the results above, so treat it as exploratory.

| Language | Risk, per language | Saved at 5% target | Saved at 2.5% target |
|---|---:|---:|---:|
| English | 1.8% | 73.8% | 62.1% |
| Indonesian | 1.9% | 46.3% | 39.0% |
| Hindi | 1.7% | 16.4% | 7.6% |
| Javanese | 1.4% | 13.3% | 6.6% |
| Swahili | 1.8% | 10.6% | 4.4% |

Mean risk is lower and fewer large-model calls are saved. All five remain INCONCLUSIVE with per-language thresholds at this sample size.

```bash
ideon audit docs/data/gemini.csv --calibrate-at 0.025 --out results-margin
```

## Sensitivity to the calibration fraction (same data, per language, 5% target)

| Language | Risk at 0.3 / 0.5 / 0.7 | Saved at 0.3 / 0.5 / 0.7 |
|---|---|---|
| English | 4.0% / 4.4% / 4.7% | 72% / 74% / 74% |
| Hindi | 4.2% / 4.2% / 4.5% | 16% / 16% / 17% |
| Indonesian | 4.2% / 4.6% / 4.8% | 45% / 46% / 47% |
| Javanese | 3.8% / 3.9% / 4.1% | 13% / 13% / 14% |
| Swahili | 3.8% / 4.4% / 4.8% | 9% / 11% / 11% |

All statuses stay INCONCLUSIVE. Passage-grouped splitting has not yet been applied to these numbers.
