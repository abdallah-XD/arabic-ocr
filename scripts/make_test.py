"""Writes the texts of the test, half of them words the network never trained on and half ordinary sentences. The pictures are then drawn by scripts/draw_test.cjs."""
import json
import random
import re
from pathlib import Path

from arabic_ocr.fonts import TEST
from arabic_ocr.text import ALPHABET
from arabic_ocr.words import Writer, split_words

HERE = Path(__file__).resolve().parent


def main():
    chance = random.Random(2026)
    writer = Writer(split_words()[1], chance)
    sentences = (HERE / "sentences.txt").read_text(encoding="utf-8").split("\n")
    sentences = [line for line in sentences if line]
    assert all(letter in ALPHABET for line in sentences for letter in line)
    lines = []
    for family in TEST:
        for kind, texts in (("new words", [writer.line(5) for _ in range(40)]), ("sentences", sentences)):
            lines += [{"family": family, "kind": kind, "text": text, "size": chance.randint(24, 52)} for text in texts]
    out = HERE.parent / "data" / "test" / "lines.json"
    out.write_text("[\n" + ",\n".join(json.dumps(line, ensure_ascii=False) for line in lines) + "\n]\n", encoding="utf-8")
    print(len(lines), "lines", sum(len(re.sub(r"\s", "", line["text"])) for line in lines), "letters")


if __name__ == "__main__":
    main()
