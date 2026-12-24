"""SYNTHETIC data to show the mechanism. It says nothing about real languages."""
import csv
import random

# name: (rows, small-model accuracy, confidence inflation on wrong answers)
PROFILES = {
    "synthetic-major": (4000, 0.90, 0.00),
    "synthetic-mid": (800, 0.80, 0.15),
    "synthetic-minor": (400, 0.60, 0.35),
}


def write(path, seed=0):
    rng = random.Random(seed)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        out = csv.writer(handle)
        out.writerow(["id", "language", "score", "small_correct", "large_correct"])
        for lang, (n, accuracy, inflation) in PROFILES.items():
            for i in range(n):
                small = rng.random() < accuracy
                score = rng.betavariate(8, 2) if small else min(
                    1.0, rng.betavariate(3, 4) + inflation)
                large = rng.random() < 0.95
                out.writerow([f"{lang}-{i}", lang, f"{score:.4f}",
                              int(small), int(large)])
