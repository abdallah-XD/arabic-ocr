"""python -m arabic_ocr page.png [more.png ...]"""
import argparse
import sys

from PIL import Image, ImageOps

from .reader import ArabicReader


def main() -> int:
    parser = argparse.ArgumentParser(prog="arabic_ocr", description="Reads printed Arabic from pictures.")
    parser.add_argument("pictures", nargs="+")
    parser.add_argument("--line", action="store_true", help="each picture holds one line")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    reader = ArabicReader()
    for path in args.pictures:
        with Image.open(path) as opened:
            picture = ImageOps.exif_transpose(opened).convert("RGB")
        print("\n".join([reader.read_lines([picture])[0][0]] if args.line else [line.text for line in reader.read_page(picture)]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
