"""Small local model (on this Mac) versus Gemini API as the large model, on Belebele.

The API key is read from the GEMINI_API_KEY environment variable and never saved.
Results are appended row by row. Run the same command again to resume.
"""
import argparse
import csv
import json
import os
import random
import re
import sys
import time
from pathlib import Path

import requests

from run_belebele import FIELDS, load_model, load_rows, prompt_for

URL = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"


class Stop(Exception):
    """A condition that retrying will not fix now."""


def parse_answer(body):
    """Return (1-4 or None, raw text). None is scored as wrong."""
    try:
        parts = body["candidates"][0]["content"]["parts"]
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
    except (KeyError, IndexError):
        return None, ""
    match = (re.match(r"\W*([ABCD])\b", text.strip())
             or re.search(r"\*\*([ABCD])\b", text)
             or re.search(r"\b([ABCD])\W*$", text.strip()))
    return ("ABCD".index(match.group(1)) + 1 if match else None), text


class Gemini:
    def __init__(self, model, key, rpm, post=requests.post, sleep=time.sleep):
        self.url, self.key = URL.format(model), key
        self.gap, self.post, self.sleep, self.last = 60 / rpm, post, sleep, 0.0

    def __call__(self, prompt):
        payload = {"contents": [{"role": "user", "parts": [{"text": prompt}]}]}
        for attempt in range(8):
            self.sleep(max(0.0, self.last + self.gap - time.monotonic()))
            self.last = time.monotonic()
            try:
                reply = self.post(self.url, json=payload, timeout=120,
                                  headers={"x-goog-api-key": self.key})
            except requests.RequestException as error:
                print(f"network problem ({type(error).__name__}), retrying", flush=True)
                self.sleep(min(60, 5 * 2 ** attempt))
                continue
            if reply.status_code == 200:
                return reply.json()
            if reply.status_code == 429:
                if "PerDay" in reply.text:
                    raise Stop("Daily quota used up. Run the same command again after "
                               "it resets (midnight Pacific time).")
                found = re.search(r'"retryDelay":\s*"(\d+)', reply.text)
                self.sleep(int(found.group(1)) + 1 if found else 60)
            elif reply.status_code >= 500:
                self.sleep(min(60, 5 * 2 ** attempt))
            else:
                raise Stop(f"Gemini returned {reply.status_code}: {reply.text[:400]}")
        raise Stop("Still failing after 8 attempts. Run the same command again later.")


def sample(rows, count, seed=0):
    """A fixed random order, so any prefix is a random sample."""
    order = list(range(len(rows)))
    random.Random(seed).shuffle(order)
    return [(i, rows[i]) for i in order[:count]]


def run(languages, small, large, rows_for, out, per_language):
    out = Path(out)
    done = set()
    if out.exists() and out.stat().st_size:
        with out.open(newline="", encoding="utf-8") as handle:
            done = {r["id"] for r in csv.DictReader(handle)}
    new_file = not done and (not out.exists() or not out.stat().st_size)
    picks = {l: sample(rows_for(l), per_language) for l in languages}
    with out.open("a", newline="", encoding="utf-8") as handle, \
            open(str(out) + ".log.jsonl", "a", encoding="utf-8") as log:
        writer = csv.writer(handle)
        if new_file:
            writer.writerow(FIELDS)
        # Interleave languages so a stopped run stays balanced.
        for step in range(per_language):
            for language in languages:
                if step >= len(picks[language]):
                    continue
                index, row = picks[language][step]
                ident = f"{language}-{index}"
                if ident in done:
                    continue
                prompt, gold = prompt_for(row), int(row["correct_answer_num"])
                body = large(prompt)
                big, text = parse_answer(body)
                answer, score = small(prompt)
                log.write(json.dumps({"id": ident, "answer": big, "raw": text[:200],
                                      "model": body.get("modelVersion")},
                                     ensure_ascii=False) + "\n")
                log.flush()
                writer.writerow([ident, language, f"{score:.6f}",
                                 int(answer == gold), int(big == gold)])
                handle.flush()
                done.add(ident)
                if len(done) % 25 == 0:
                    print(f"{len(done)} / {per_language * len(languages)}", flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--languages", nargs="+",
                   default=["eng_Latn", "ind_Latn", "jav_Latn", "swh_Latn", "hin_Deva"])
    p.add_argument("--small", default="Qwen/Qwen2.5-1.5B-Instruct")
    p.add_argument("--large", default="gemini-3.5-flash-lite")
    p.add_argument("--per-language", type=int, default=300)
    p.add_argument("--rpm", type=float, default=10)
    p.add_argument("--out", default="gemini.csv")
    p.add_argument("--check", action="store_true", help="send one test request only")
    args = p.parse_args()

    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        sys.exit("GEMINI_API_KEY is not set.")
    large = Gemini(args.large, key, args.rpm)
    try:
        if args.check:
            body = large("Which letter comes first? A. A B. B C. C D. D\n"
                         "Answer with one letter: A, B, C or D.")
            print("OK" if parse_answer(body)[0] else f"Unreadable reply: {body}",
                  body.get("modelVersion", ""))
            return
        meta_path = Path(args.out + ".meta.json")
        meta = {"dataset": "facebook/belebele", "small": args.small,
                "large": args.large, "sample_seed": 0}
        if Path(args.out).exists():
            if not meta_path.exists() or json.loads(meta_path.read_text()) != meta:
                sys.exit("Existing output used other models. Choose a new --out.")
        meta_path.write_text(json.dumps(meta, indent=2))
        run(args.languages, load_model(args.small), large, load_rows,
            args.out, args.per_language)
        print("done:", args.out)
    except Stop as stop:
        sys.exit(f"Stopped: {stop}")


if __name__ == "__main__":
    main()
