"""Run a small and a large local model on Belebele and write an Ideon audit CSV.

Needs: pip install torch "transformers>=4.45,<5" datasets
Data: facebook/belebele (CC BY-SA 4.0). Models are downloaded on first run.
Score = small model's probability of its chosen letter among A, B, C, D.

Note: two questions can share a passage, so rows are not fully independent.
State this when reporting results.
"""
import argparse
import csv
import json
from pathlib import Path

LETTERS = "ABCD"
FIELDS = ["id", "language", "score", "small_correct", "large_correct"]


def prompt_for(row):
    options = "\n".join(f"{c}. {row[f'mc_answer{i}']}" for i, c in enumerate(LETTERS, 1))
    return (f"{row['flores_passage']}\n\n{row['question']}\n{options}\n\n"
            "Answer with one letter: A, B, C or D.")


def load_model(name):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    device = "mps" if torch.backends.mps.is_available() else "cpu"
    dtype = torch.float16 if device == "mps" else torch.float32
    tokenizer = AutoTokenizer.from_pretrained(name)
    model = AutoModelForCausalLM.from_pretrained(name, torch_dtype=dtype).to(device).eval()
    ids = [tokenizer.encode(c, add_special_tokens=False)[0] for c in LETTERS]

    def predict(prompt):
        text = tokenizer.apply_chat_template(
            [{"role": "user", "content": prompt}],
            tokenize=False, add_generation_prompt=True)
        inputs = tokenizer(text, return_tensors="pt", add_special_tokens=False).to(device)
        with torch.inference_mode():
            logits = model(**inputs).logits[0, -1, ids].float()
        probs = torch.softmax(logits, dim=0).tolist()
        best = max(range(4), key=probs.__getitem__)
        return best + 1, probs[best]

    return predict


def load_rows(language):
    from datasets import load_dataset

    return load_dataset("facebook/belebele", language, split="test")


def run(languages, small, large, rows_for, out, limit=None):
    """Append results row by row, so an interrupted run can be resumed."""
    out = Path(out)
    done = set()
    if out.exists() and out.stat().st_size:
        with out.open(newline="", encoding="utf-8") as handle:
            done = {r["id"] for r in csv.DictReader(handle)}
    new_file = not out.exists() or not out.stat().st_size
    with out.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if new_file:
            writer.writerow(FIELDS)
        for language in languages:
            for index, row in enumerate(rows_for(language)):
                if limit is not None and index >= limit:
                    break
                ident = f"{language}-{index}"
                if ident in done:
                    continue
                prompt, gold = prompt_for(row), int(row["correct_answer_num"])
                answer, score = small(prompt)
                writer.writerow([ident, language, f"{score:.6f}",
                                 int(answer == gold), int(large(prompt)[0] == gold)])
                handle.flush()
                if (index + 1) % 50 == 0:
                    print(f"{language}: {index + 1}", flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--languages", nargs="+",
                   default=["eng_Latn", "ind_Latn", "jav_Latn", "swh_Latn", "hin_Deva"])
    p.add_argument("--small", default="Qwen/Qwen2.5-0.5B-Instruct")
    p.add_argument("--large", default="Qwen/Qwen2.5-1.5B-Instruct")
    p.add_argument("--limit", type=int)
    p.add_argument("--out", default="belebele.csv")
    args = p.parse_args()

    meta_path = Path(args.out + ".meta.json")
    meta = {"dataset": "facebook/belebele", "small": args.small, "large": args.large}
    if Path(args.out).exists():
        if not meta_path.exists() or json.loads(meta_path.read_text()) != meta:
            raise SystemExit("Existing output used other models. Choose a new --out.")
    meta_path.write_text(json.dumps(meta, indent=2))
    run(args.languages, load_model(args.small), load_model(args.large),
        load_rows, args.out, args.limit)
    print("done:", args.out)


if __name__ == "__main__":
    main()
