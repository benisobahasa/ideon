"""Write the audit receipt (JSON) and a readable summary (Markdown)."""
import hashlib
import json
from pathlib import Path

from . import __version__
from .metrics import NAIVE_THRESHOLD

NOTE = ("A receipt records inputs and settings so others can rerun the audit. "
        "It is not a proof that the labels or results are correct.")


def write(results, data_path, params, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    receipt = {
        "ideon_version": __version__,
        "data_sha256": hashlib.sha256(Path(data_path).read_bytes()).hexdigest(),
        "params": params,
        "note": NOTE,
        "results": results,
    }
    (out / "receipt.json").write_text(
        json.dumps(receipt, indent=2, ensure_ascii=False), encoding="utf-8")

    lines = ["# Ideon audit", "", f"Risk budget alpha = {params['alpha']}. "
             "Risk here is relative regret: the share of all queries where accepting "
             "the small model lost a correct large-model answer. It is not a safety "
             "or harm rate.", ""]
    if params.get("calibrate_at") is not None:
        lines += [f"Thresholds were calibrated at {params['calibrate_at']} and "
                  "judged against alpha.", ""]
    for mode, rows in results.items():
        lines += [f"## {mode}", "",
                  "| Language | n | Small acc. | Large acc. | Mean risk | Saved large calls | Status |",
                  "|---|---:|---:|---:|---:|---:|---|"]
        for lang, r in rows.items():
            name = lang.replace("|", "\\|")
            lines.append(f"| {name} | {r['n']} | {r['small_accuracy']:.1%} | "
                         f"{r['large_accuracy']:.1%} | {r['mean_risk']:.3f} | "
                         f"{r['mean_saved']:.1%} | {r['status']} |")
        lines += ["", "Errors on the first test split, with 95% cluster bootstrap intervals "
                  f"(threshold held fixed). Naive = accept when score >= {NAIVE_THRESHOLD}.", "",
                  "| Language | Cascade error | Large only | Small only | Regret interval | Naive regret | Naive saved |",
                  "|---|---:|---:|---:|---:|---:|---:|"]
        for lang, r in rows.items():
            name = lang.replace("|", "\\|")
            low, high = r["test_cascade_error_ci"]
            a, b = r["test_regret_ci"]
            lines.append(f"| {name} | {r['test_cascade_error']:.1%} ({low:.1%}-{high:.1%}) | "
                         f"{r['test_large_error']:.1%} | {r['test_small_error']:.1%} | "
                         f"{a:.1%}-{b:.1%} | {r['naive_regret']:.1%} | {r['naive_saved']:.1%} |")
        lines.append("")
    lines += [NOTE, ""]
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")
    return out
