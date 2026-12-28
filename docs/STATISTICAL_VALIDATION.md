# Statistical validation: what is and is not established

- **Risk is relative regret**, not absolute error or harm. Cascade error is reported separately. Safety violations and severity are **not measured**: that needs a rubric and human judgement.
- **Groups**: with a `group` column, a passage is never in both calibration and test. The conformal guarantee assumes exchangeable units; with several rows per group it should be read as approximate.
- **PASS/FAIL** uses Clopper-Pearson bounds, which treat rows as independent and can be too narrow with grouped rows.
- **Intervals** are cluster bootstraps on one test split with the threshold held fixed. They do not include calibration uncertainty.
- **Repeated splits** reuse the same data. They are not independent experiments.
- **Sample size**: `python examples/sample_size.py 0.02` gives a rough planning figure.
- **Sensitivity**: run with `--cal-fraction 0.3`, `0.5` and `0.7` and report all three.
- **Distribution shift** breaks the guarantee. Ideon does not detect it.
- **Human validation** of labels has not been done.
