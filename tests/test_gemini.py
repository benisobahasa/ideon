"""Offline tests: no API key, network or models needed."""
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
HAS_REQUESTS = importlib.util.find_spec("requests") is not None
if HAS_REQUESTS:
    import run_gemini as g


def body(text):
    return {"candidates": [{"content": {"parts": [{"text": text}]}}]}


class Reply:
    def __init__(self, status, text="", data=None):
        self.status_code, self.text, self.data = status, text, data

    def json(self):
        return self.data


@unittest.skipUnless(HAS_REQUESTS, "requests not installed")
class GeminiTests(unittest.TestCase):
    def client(self, replies):
        queue = list(replies)
        return g.Gemini("m", "k", 1000, post=lambda *a, **k: queue.pop(0),
                        sleep=lambda s: None)

    def test_parsing(self):
        for text, want in [("B", 2), ("C.", 3), ("**D**", 4),
                           ("The answer is A", 1), ("A car is red", 1),
                           ("I cannot tell", None)]:
            self.assertEqual(g.parse_answer(body(text))[0], want, text)
        self.assertIsNone(g.parse_answer({})[0])

    def test_minute_limit_retries(self):
        ask = self.client([Reply(429, '"retryDelay": "2s"'), Reply(200, data=body("A"))])
        self.assertEqual(g.parse_answer(ask("x"))[0], 1)

    def test_daily_limit_and_bad_key_stop(self):
        for reply in (Reply(429, "RequestsPerDayPerProject"), Reply(403, "denied")):
            with self.assertRaises(g.Stop):
                self.client([reply])("x")

    def test_run_resumes_after_stop(self):
        row = {f"mc_answer{i}": "x" for i in range(1, 5)}
        row.update(flores_passage="p", question="q", correct_answer_num="2")
        calls = []

        def large(prompt):
            calls.append(1)
            if len(calls) == 4:
                raise g.Stop("quota")
            return body("B")

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "r.csv"
            args = (["a", "b"], lambda p: (2, 0.9), large, lambda l: [row] * 9, out, 5)
            with self.assertRaises(g.Stop):
                g.run(*args)
            g.run(*args)
            lines = out.read_text().splitlines()
        self.assertEqual(len(lines), 11)
        self.assertEqual(len({x.split(",")[0] for x in lines}), 11)


if __name__ == "__main__":
    unittest.main()
