"""Turn any two models into an audit CSV."""
import csv


def collect(examples, small, large, is_correct, path):
    """examples: iterable of dicts with id, language, input, reference.

    small(input) -> (answer, confidence); large(input) -> answer;
    is_correct(answer, reference, language) -> bool.
    """
    with open(path, "w", newline="", encoding="utf-8") as handle:
        out = csv.writer(handle)
        out.writerow(["id", "language", "score", "small_correct", "large_correct"])
        for ex in examples:
            answer, score = small(ex["input"])
            out.writerow([
                ex["id"], ex["language"], score,
                int(is_correct(answer, ex["reference"], ex["language"])),
                int(is_correct(large(ex["input"]), ex["reference"], ex["language"])),
            ])
