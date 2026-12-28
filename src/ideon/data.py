"""Load and validate audit records from CSV or JSONL."""
import csv
import json
import math
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Record:
    id: str
    language: str
    score: float          # small model's confidence, higher = more confident
    small_correct: bool
    large_correct: bool
    group: str = ""       # rows sharing a group (e.g. a passage) stay together

    @property
    def harmful_if_accepted(self) -> bool:
        """Accepting the small answer loses a correct large-model answer."""
        return self.large_correct and not self.small_correct


def _flag(value, name, line):
    text = str(value).strip().lower()
    if text in ("1", "true"):
        return True
    if text in ("0", "false"):
        return False
    raise ValueError(f"row {line}: {name} must be 0/1 or true/false, got {value!r}")


def load(path):
    path = Path(path)
    with path.open(encoding="utf-8-sig", newline="") as handle:
        if path.suffix == ".jsonl":
            rows = [json.loads(x) for x in handle if x.strip()]
        else:
            rows = list(csv.DictReader(handle))
    records, seen = [], set()
    for line, row in enumerate(rows, 1):
        try:
            ident, lang = str(row["id"]), str(row["language"]).strip()
            score = float(row["score"])
            small = _flag(row["small_correct"], "small_correct", line)
            large = _flag(row["large_correct"], "large_correct", line)
        except KeyError as missing:
            raise ValueError(f"row {line}: missing column {missing}") from None
        if not lang or not math.isfinite(score):
            raise ValueError(f"row {line}: empty language or non-finite score")
        if ident in seen:
            raise ValueError(f"row {line}: duplicate id {ident!r}")
        seen.add(ident)
        records.append(Record(ident, lang, score, small, large,
                              str(row.get("group") or "").strip()))
    if not records:
        raise ValueError("no records found")
    return records
