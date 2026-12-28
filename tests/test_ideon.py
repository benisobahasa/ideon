import random
import tempfile
import unittest
from pathlib import Path

from ideon import data, synthetic
from ideon.audit import audit
from ideon.data import Record
from ideon.risk import ESCALATE_ALL, bounds, crc_threshold


def rec(i, score, small, large=True, lang="x"):
    return Record(str(i), lang, score, small, large)


class Risk(unittest.TestCase):
    def test_too_few_samples_escalates(self):
        self.assertEqual(crc_threshold([rec(1, .9, True)], 0.05), ESCALATE_ALL)

    def test_all_correct_accepts_everything(self):
        rows = [rec(i, i / 100, True) for i in range(100)]
        self.assertEqual(crc_threshold(rows, 0.05), 0.0)

    def test_ties_are_not_split(self):
        rows = [rec(i, .5, i >= 10) for i in range(100)]
        self.assertEqual(crc_threshold(rows, 0.05), ESCALATE_ALL)

    def test_expected_risk_is_controlled(self):
        rng, risks = random.Random(1), []
        for _ in range(400):
            rows = []
            for i in range(400):
                s = rng.random()
                rows.append(rec(i, s, rng.random() < s))
            t = crc_threshold(rows[:200], 0.1)
            risks.append(sum(r.score >= t and not r.small_correct
                             for r in rows[200:]) / 200)
        self.assertLessEqual(sum(risks) / len(risks), 0.105)

    def test_bounds(self):
        low, high = bounds(0, 100, 0.05)
        self.assertEqual(low, 0.0)
        self.assertAlmostEqual(high, 1 - 0.05 ** 0.01, places=6)


class Audit(unittest.TestCase):
    def test_pooled_hides_what_per_language_controls(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "s.csv"
            synthetic.write(path)
            res = audit(data.load(path), splits=20)
        self.assertGreater(res["pooled"]["synthetic-minor"]["mean_risk"], 0.05)
        self.assertLess(res["per_language"]["synthetic-minor"]["mean_risk"], 0.06)

    def test_calibration_margin(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "s.csv"
            synthetic.write(path)
            rows = data.load(path)
        base = audit(rows, splits=5)["per_language"]
        safe = audit(rows, splits=5, calibrate_at=0.025)["per_language"]
        for lang in base:
            self.assertLessEqual(safe[lang]["mean_saved"], base[lang]["mean_saved"])
        with self.assertRaises(ValueError):
            audit(rows, splits=1, calibrate_at=0.1)

    def test_row_order_does_not_matter(self):
        rows = [rec(i, i % 7 / 7, i % 3 > 0) for i in range(60)]
        self.assertEqual(audit(rows, splits=3), audit(rows[::-1], splits=3))

    def test_bad_input_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "b.csv"
            path.write_text("id,language,score,small_correct,large_correct\n"
                            "1,x,0.5,yes,1\n")
            with self.assertRaises(ValueError):
                data.load(path)


if __name__ == "__main__":
    unittest.main()
