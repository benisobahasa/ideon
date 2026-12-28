import unittest

from ideon.audit import _split, audit
from ideon.compare import compare
from ideon.data import Record
from ideon.metrics import interval


def rows(lang, n=200):
    return [Record(f"{lang}-{i}", lang, (i % 10) / 10, i % 4 > 0, i % 9 > 0, f"g{i // 2}")
            for i in range(n)]


def receipt(risk, status):
    return {"params": {"alpha": 0.05},
            "results": {"per_language": {"x": {"mean_risk": risk, "status": status}}}}


class Phase1(unittest.TestCase):
    def test_groups_never_cross_the_split(self):
        import random
        cal, test = _split({"a": rows("a"), "b": rows("b")}, random.Random(1), 0.5)
        used = {r.group for part in cal.values() for r in part}
        held = {r.group for part in test.values() for r in part}
        self.assertFalse(used & held)

    def test_interval_contains_mean(self):
        low, high = interval(rows("a"), lambda r: r.small_correct)
        self.assertTrue(low <= 0.75 <= high)

    def test_cascade_error_reported(self):
        out = audit(rows("a"), splits=2)["per_language"]["a"]
        self.assertTrue(0 <= out["test_cascade_error"] <= 1)

    def test_gate(self):
        base = receipt(0.02, "PASS")
        self.assertEqual(compare(base, receipt(0.02, "PASS"))[0], 0)
        self.assertEqual(compare(base, receipt(0.05, "PASS"))[0], 1)
        self.assertEqual(compare(base, receipt(0.02, "INCONCLUSIVE"))[0], 3)


if __name__ == "__main__":
    unittest.main()
