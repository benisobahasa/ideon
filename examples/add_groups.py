"""Add a passage group to a Belebele audit CSV, using the source article link.

Reads the dataset from the local Hugging Face cache (or downloads it).
Usage: python examples/add_groups.py gemini.csv gemini_grouped.csv
"""
import csv
import hashlib
import sys

from run_belebele import load_rows


def main(source, target):
    with open(source, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    cache = {}
    for row in rows:
        language, index = row["id"].rsplit("-", 1)
        if language not in cache:
            cache[language] = load_rows(language)
        link = cache[language][int(index)]["link"]
        row["group"] = hashlib.sha256(link.encode()).hexdigest()[:12]
    with open(target, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows), "rows,", len({r["group"] for r in rows}), "groups ->", target)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
