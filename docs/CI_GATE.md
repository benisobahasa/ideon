# CI gate

Keep the receipt of the accepted system as a baseline, audit the candidate with the same settings, then compare:

```bash
ideon audit candidate.csv --out candidate
ideon compare baseline/receipt.json candidate/receipt.json
```

Exit code 0 passes, 1 blocks, 3 means not enough evidence. Any non-zero code stops a CI step, so `INCONCLUSIVE` is never treated as `PASS`.
The rise in mean risk is compared as a point estimate against `--tolerance`; it is not a significance test.
