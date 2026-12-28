"""Two steps around scripts/draw_training.cjs: `texts` writes what to draw, and `pack` cuts the pictures into one file the training can read from.

python scripts/make_training.py texts folder --lines 36000
node scripts/draw_training.cjs folder
python scripts/make_training.py pack folder build/browser-lines.bin
"""
import argparse
import io
import json
import pickle
import random
from pathlib import Path

from PIL import Image, ImageOps

from arabic_ocr.fonts import TEST
from arabic_ocr.words import Writer, split_words

WEIGHTS = {"Arial": [400, 700], "Andalus": [400], "Calibri": [400, 700, 300], "Courier New": [400, 700], "Sakkal Majalla": [400, 700], "Microsoft Sans Serif": [400], "Microsoft Uighur": [400, 700],
           "Segoe UI": [300, 350, 400, 600, 700], "Tahoma": [400, 700], "Times New Roman": [400, 700], "IBM Plex Sans Arabic": [400, 500, 600, 700]}
# Added after the first stage: calligraphic and display faces, whose letters are stacked or drawn very differently.
MORE = {"Traditional Arabic": [400, 700], "Aldhabi": [400], "Urdu Typesetting": [400, 700], "Jenine": [400], "Thmanyah Sans": [300, 400, 500, 700, 900], "Thmanyah Serif Display": [300, 400, 500, 700, 900], "Thmanyah Serif Text": [300, 400, 500, 700, 900]}


assert not (set(WEIGHTS) | set(MORE)) & set(TEST), "a font of the test must never be trained on"


def texts(folder: Path, count: int, families: dict, seed: int, a_page: int = 400):
    folder.mkdir(parents=True, exist_ok=True)
    chance = random.Random(seed)
    writer = Writer(split_words()[0], chance, invented=0.25)
    for start in range(0, count, a_page):
        page = []
        for _ in range(a_page):
            family = chance.choice(list(families))
            page.append([family, chance.choice(families[family]), chance.randint(26, 56), writer.line()])
        (folder / f"{start // a_page:04}.json").write_text(json.dumps(page, ensure_ascii=False), encoding="utf-8")


def pack(folder: Path, out: Path):
    out.parent.mkdir(parents=True, exist_ok=True)
    index = []
    with open(out, "wb") as file:
        for boxes in sorted(folder.glob("*.boxes")):
            sheet = Image.open(boxes.with_suffix(".png")).convert("L")
            for (x, y, width, height), (family, _, size, text) in zip(json.loads(boxes.read_text()), json.loads(boxes.with_suffix(".json").read_text(encoding="utf-8"))):
                line = sheet.crop((max(0, x), y, x + width, y + height))
                ink = ImageOps.invert(line).getbbox()
                if ink is None or x < 0:
                    continue
                kept = io.BytesIO()
                line.crop(ink).save(kept, "PNG")
                index.append((file.tell(), kept.tell(), size, text))
                file.write(kept.getvalue())
    out.with_suffix(".index").write_bytes(pickle.dumps(index))
    print(len(index), "lines", out.stat().st_size // 2**20, "MB")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=["texts", "pack"])
    parser.add_argument("folder", type=Path)
    parser.add_argument("out", type=Path, nargs="?")
    parser.add_argument("--lines", type=int, default=36000)
    parser.add_argument("--more", action="store_true", help="use the faces of the second stage")
    args = parser.parse_args()
    texts(args.folder, args.lines, *((MORE, 42) if args.more else (WEIGHTS, 41))) if args.step == "texts" else pack(args.folder, args.out)
