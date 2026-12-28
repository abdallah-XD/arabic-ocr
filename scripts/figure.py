"""Draws docs/lines.png: some damaged lines of the test, what was read, and what was meant when they differ."""
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from arabic_ocr.draw import glyphs
from arabic_ocr.evaluate import pictures
from arabic_ocr.reader import ArabicReader

ROOT = Path(__file__).resolve().parent.parent
WIDTH, ROW, GAP = 1500, 74, 12


def main():
    lines, versions = pictures()
    chance = random.Random(12)
    families = list(dict.fromkeys(line["family"] for line in lines))
    # One sentence of each family, picked by chance and not by how well it was read.
    rows = [chance.choice([i for i, line in enumerate(lines) if line["family"] == family and line["kind"] == "sentences"]) for family in families]
    answers = ArabicReader().read_lines([versions["damaged"][i] for i in rows])
    letters, small = (ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", size, layout_engine=ImageFont.Layout.BASIC) for size in (27, 17))
    sheet = Image.new("RGB", (WIDTH, len(rows) * (ROW + GAP) + GAP), "#0b121c")
    pen = ImageDraw.Draw(sheet)
    for k, (i, (text, _)) in enumerate(zip(rows, answers)):
        top, picture = GAP + k * (ROW + GAP), versions["damaged"][i]
        scale = min(ROW / picture.height, 700 / picture.width)
        picture = picture.resize((round(picture.width * scale), round(picture.height * scale)))
        sheet.paste(picture, (WIDTH - GAP - picture.width, top + (ROW - picture.height) // 2))
        right = text == lines[i]["text"]
        pen.text((750, top + 8), glyphs(text), font=letters, fill="#eef4fb", anchor="ra")
        note = lines[i]["family"] if right else glyphs(lines[i]["text"])
        pen.text((750, top + 48), note, font=small, fill="#8fa3bb" if right else "#ff9b6a", anchor="ra")
    sheet.save(ROOT / "docs" / "lines.png")


if __name__ == "__main__":
    main()
