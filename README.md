# Ideon

**Is your compute-saving model cascade equally safe in every language?**

A cascade lets a small model answer when it is confident and calls a large model otherwise. Calibrated cascades can bound the *average* error. An average can hide a language where the bound is badly broken. Ideon measures that, language by language.

## The demo (synthetic data, not a finding about real languages)

`ideon demo`, risk budget 5%:

| Threshold | Language | Mean risk | Large calls saved | Status |
|---|---|---:|---:|---|
| pooled | synthetic-major | 1.7% | 86.0% | PASS |
| pooled | synthetic-mid | 7.8% | 82.0% | INCONCLUSIVE |
| pooled | synthetic-minor | 32.3% | 88.0% | FAIL |
| per language | synthetic-major | 4.9% | 95.3% | INCONCLUSIVE |
| per language | synthetic-mid | 4.6% | 68.0% | INCONCLUSIVE |
| per language | synthetic-minor | 1.0% | 1.1% | INCONCLUSIVE |

The pooled threshold averages about 5% over all queries, while the smallest group sits above 30%. Per-language thresholds protect it, and the price is that it saves almost nothing. **Who gets the savings, and who pays for the errors?** is the question Ideon is built to answer.

## Install and run

```bash
python -m venv .venv && source .venv/bin/activate
pip install .
ideon demo
ideon audit my_data.csv --alpha 0.05 --out ideon-report
```

Python 3.9+, no dependencies, CPU only.

## Local small model, Gemini large model

```bash
pip install torch "transformers>=4.45,<5" datasets requests
export GEMINI_API_KEY=your_key
python examples/run_gemini.py --check
python examples/run_gemini.py
ideon audit gemini.csv --out results-gemini
```

Data: [Belebele](https://huggingface.co/datasets/facebook/belebele), CC BY-SA 4.0. It is a public benchmark, so models may have seen it in training. Two questions can share a passage, so rows are not fully independent.

## Input

CSV or JSONL, one row per query:

| column | meaning |
|---|---|
| `id` | unique |
| `language` | any label |
| `score` | small model confidence, higher is more confident |
| `small_correct` | 0 or 1 |
| `large_correct` | 0 or 1 |

`ideon.collect.collect()` builds this file from your own two models.

## Output

- `report.md`: per-language risk, savings and status.
- `receipt.json`: data hash, settings, thresholds and results, so others can rerun it. It is not a proof of correctness.

## Gate a model change

```bash
ideon compare baseline/receipt.json candidate/receipt.json
```

See [docs/CI_GATE.md](docs/CI_GATE.md) and [docs/STATISTICAL_VALIDATION.md](docs/STATISTICAL_VALIDATION.md).

## Where Ideon differs

Calibrated cascades already exist, and so does group-conditional risk control. Ideon does not claim either. It aims at one narrower thing: **a small, model-agnostic audit of cascade safety and savings per language.** We did not find such a tool in a limited search on 24 December 2026. See [docs/RELATED_WORK.md](docs/RELATED_WORK.md).

## Limits

Read [docs/METHOD.md](docs/METHOD.md) before quoting any number.

## Roadmap

- [ ] Real multilingual evaluation with native-speaker checked labels
- [ ] Minimum calibration size needed per language
- [ ] Partial pooling for languages with little data
- [ ] Energy and cost measurement, separate from "calls saved"

## License

Apache-2.0

## Results

Preliminary results on five languages: [docs/RESULTS.md](docs/RESULTS.md).
