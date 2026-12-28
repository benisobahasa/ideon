"""Gate a change by comparing two receipts, per language.

Exit codes: 0 pass, 1 block, 3 not enough evidence. 2 is a usage error.
"""
import json

PASS, BLOCK, UNSURE = 0, 1, 3


def compare(old, new, tolerance=0.01, mode="per_language"):
    """Return (exit code, rows). Settings must match, or nothing is comparable."""
    if old["params"] != new["params"]:
        raise ValueError("receipts were made with different settings")
    before, after = old["results"][mode], new["results"][mode]
    missing = sorted(set(before) - set(after))
    if missing:
        raise ValueError(f"languages missing from the new receipt: {missing}")
    rows = []
    for lang, now in sorted(after.items()):
        then = before.get(lang)
        change = None if then is None else now["mean_risk"] - then["mean_risk"]
        if now["status"] == "FAIL" or (change is not None and change > tolerance):
            code = BLOCK
        elif now["status"] != "PASS" or then is None:
            code = UNSURE
        else:
            code = PASS
        rows.append((lang, change, now["status"], code))
    codes = {r[3] for r in rows}
    return (BLOCK if BLOCK in codes else UNSURE if UNSURE in codes else PASS), rows


def run(old_path, new_path, tolerance):
    with open(old_path, encoding="utf-8") as a, open(new_path, encoding="utf-8") as b:
        code, rows = compare(json.load(a), json.load(b), tolerance)
    names = {PASS: "PASS", BLOCK: "BLOCK", UNSURE: "NOT ENOUGH EVIDENCE"}
    for lang, change, status, one in rows:
        delta = "new" if change is None else f"{change * 100:+.1f} points"
        print(f"{lang}: risk change {delta}, status {status} -> {names[one]}")
    print("decision:", names[code])
    return code
