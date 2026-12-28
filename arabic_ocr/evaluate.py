"""Scores the reader on data/test: 480 lines in six font families it never trained on, clean and damaged.

python -m arabic_ocr.evaluate                      scores this reader and keeps the numbers already measured for Windows
python -m arabic_ocr.evaluate --export folder      writes the same lines as pictures for scripts/windows_ocr.ps1
python -m arabic_ocr.evaluate --windows folder     scores what Windows answered as well
"""
import argparse
import json
import random
from collections import Counter
from pathlib import Path

from PIL import Image, ImageOps

from .draw import spoil
from .reader import ArabicReader
from .text import distance

ROOT = Path(__file__).resolve().parent.parent
TEST, REPORT = ROOT / "data" / "test", ROOT / "reports" / "metrics.json"


def pictures():
    """The lines, and each of them twice: as the browser drew it, and after damage that is the same on every run."""
    lines, boxes = json.loads((TEST / "lines.json").read_text(encoding="utf-8")), json.loads((TEST / "boxes.json").read_text())
    sheet, chance = Image.open(TEST / "sheet.png").convert("L"), random.Random(77)
    clean = [sheet.crop((x - 6, y + 2, x + width + 6, y + height - 2)) for x, y, width, height in boxes]
    return lines, {"clean": clean, "damaged": [spoil(picture, chance) for picture in clean]}


def score(lines, read):
    wrong, letters, whole = Counter(), Counter(), 0
    for line, text in zip(lines, read, strict=True):
        whole += text == line["text"]
        for group in ("all", line["kind"], line["family"]):
            wrong[group] += distance(text, line["text"])
            letters[group] += len(line["text"])
    return {**{group: round(100 * wrong[group] / letters[group], 2) for group in letters}, "perfect lines": round(100 * whole / len(lines), 1)}


def windows_text(lines):
    """Windows gives the words from left to right, so they are put back in reading order."""
    return " ".join(" ".join(reversed(line.split())) for line in ([lines] if isinstance(lines, str) else lines or []))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--export", type=Path)
    parser.add_argument("--windows", type=Path)
    args = parser.parse_args()
    lines, versions = pictures()
    if args.export:
        for name, crops in versions.items():
            for scale in (1, 2):
                folder = args.export / f"{name}-{scale}x"
                folder.mkdir(parents=True, exist_ok=True)
                for i, crop in enumerate(crops):
                    edge = ImageOps.expand(crop, 30, crop.getpixel((1, 1)))
                    edge.resize((edge.width * scale, edge.height * scale), Image.Resampling.LANCZOS).save(folder / f"{i:04}.png")
        return
    result = json.loads(REPORT.read_text(encoding="utf-8")) if REPORT.exists() else {}
    reader = ArabicReader()
    for name, crops in versions.items():
        result.setdefault(name, {})["this reader"] = score(lines, [text for text, _ in reader.read_lines(crops)])
        if args.windows:
            tries = []
            for scale in (1, 2):
                answer = json.loads((args.windows / f"{name}-{scale}x" / "windows.json").read_text(encoding="utf-8"))
                tries.append(score(lines, [windows_text(answer[f"{i:04}"]) for i in range(len(lines))]))
            result[name]["Windows"] = min(tries, key=lambda scores: scores["all"])
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
