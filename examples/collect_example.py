"""Toy example: replace small() and large() with your own models."""
from ideon.collect import collect

examples = [
    {"id": "1", "language": "en", "input": "2+2", "reference": "4"},
    {"id": "2", "language": "es", "input": "3+3", "reference": "6"},
]


def small(text):
    return "4", 0.7


def large(text):
    return str(sum(int(x) for x in text.split("+")))


def is_correct(answer, reference, language):
    return answer.strip() == reference


collect(examples, small, large, is_correct, "my_data.csv")
