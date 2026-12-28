"""Finds the lines of a page and reads them."""
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageFilter

from .draw import fit
from .lines import stack, to_array, trim
from .model import Reader
from .text import decode

WEIGHTS = Path(__file__).resolve().parent.parent / "models" / "arabic-ocr.pt"


@dataclass(frozen=True)
class Line:
    text: str
    confidence: float
    box: tuple[int, int, int, int]


def find_lines(page: Image.Image) -> list[tuple[int, int, int, int]]:
    """The boxes of the lines, from top to bottom. Made for one column of level text."""
    grey = page.convert("L")
    small = grey.filter(ImageFilter.GaussianBlur(max(1, min(grey.size) / 900)))
    pixels = np.asarray(small, dtype=np.float32)
    # The paper around each point is taken away first, so a shadow over half of the page does no harm.
    paper = np.asarray(small.resize((max(1, grey.width // 16), max(1, grey.height // 16)), Image.Resampling.BOX).filter(ImageFilter.MedianFilter(5)).resize(grey.size, Image.Resampling.BILINEAR), dtype=np.float32)
    off = np.abs(pixels - paper)
    strong = np.percentile(off, 99.5)
    if strong < 14:
        return []
    ink = off > max(12, strong * 0.42)
    rows = ink.sum(1)
    filled = rows > max(1, 0.0015 * grey.width)
    bands, start = [], None
    for y, on in enumerate([*filled, False]):
        if on and start is None:
            start = y
        elif not on and start is not None:
            bands.append([start, y])
            start = None
    if not bands:
        return []
    # Dots and hamzas can be cut off from their line by a thin gap. A band much lower than the others goes to its nearest neighbour.
    tall = np.percentile([b - a for a, b in bands], 75)
    merged = []
    for i, (a, b) in enumerate(bands):
        above = a - merged[-1][1] if merged else np.inf
        below = bands[i + 1][0] - b if i + 1 < len(bands) else np.inf
        low = b - a < 0.45 * tall
        if merged and ((low and above <= below and above < 0.5 * tall) or merged[-1][2]):
            merged[-1][1], merged[-1][2] = b, False
        else:
            merged.append([a, b, low and below < 0.5 * tall])
    boxes = []
    for a, b, _ in merged:
        columns = np.flatnonzero(ink[a:b].any(0))
        if b - a < 6 or len(columns) < 3:
            continue
        gap = round(0.16 * (b - a)) + 2
        boxes.append((max(0, int(columns[0]) - gap), max(0, a - gap), min(grey.width, int(columns[-1]) + 1 + gap), min(grey.height, b + gap)))
    return boxes


class ArabicReader:
    def __init__(self, weights=WEIGHTS):
        self.model = Reader()
        saved = torch.load(weights, map_location="cpu", weights_only=True)["weights"]
        self.model.load_state_dict({name: value.float() if value.is_floating_point() else value for name, value in saved.items()})
        self.model.eval()

    @torch.inference_mode()
    def read_lines(self, pictures: list[Image.Image], batch: int = 32) -> list[tuple[str, float]]:
        """Text and confidence of pictures that hold one line each."""
        arrays = [to_array(fit(trim(picture.convert("L")))) for picture in pictures]
        order, answers = sorted(range(len(arrays)), key=lambda i: arrays[i].shape[1]), [("", 0.0)] * len(arrays)
        for start in range(0, len(order), batch):
            rows = order[start:start + batch]
            lines, widths = stack([arrays[i] for i in rows])
            sure, letters = self.model(lines).exp().max(-1)
            for i, line_sure, line_letters, width in zip(rows, sure, letters, widths.tolist()):
                steps = Reader.steps(width)
                named = line_letters[:steps] != 0
                answers[i] = decode(line_letters[:steps].tolist()), round(float(line_sure[:steps][named].mean()) if named.any() else 0.0, 3)
        return answers

    def read_page(self, page: Image.Image) -> list[Line]:
        boxes = find_lines(page)
        return [Line(text, sure, box) for box, (text, sure) in zip(boxes, self.read_lines([page.crop(box) for box in boxes])) if text]
