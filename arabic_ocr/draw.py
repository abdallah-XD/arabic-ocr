"""Draws a line of Arabic the way it might look on a page, a screen or a poor scan."""
import io
import math
import random
from functools import lru_cache

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from .text import as_seen, shape

HEIGHT = 48


@lru_cache(maxsize=None)
def _covered(path: str) -> frozenset:
    return frozenset(TTFont(path, fontNumber=0, lazy=True).getBestCmap())


@lru_cache(maxsize=512)
def _font(path: str, size: int):
    return ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.BASIC)


def glyphs(text: str) -> str:
    """The shapes from left to right, ready for a program that knows nothing about Arabic."""
    return as_seen(" ".join(shape(word) for word in text.split(" ")))[::-1]


def can_write(path: str, text: str) -> bool:
    return all(ord(letter) in _covered(path) for letter in glyphs(text))


def clean(text: str, path: str, size: int, margin: tuple[int, int, int, int]) -> Image.Image:
    """Dark letters on white, with the margins asked for: left, top, right and bottom."""
    drawn, font = glyphs(text), _font(path, size)
    left, top, right, bottom = font.getbbox(drawn)
    picture = Image.new("L", (right - left + margin[0] + margin[2], bottom - top + margin[1] + margin[3]), 255)
    ImageDraw.Draw(picture).text((margin[0] - left, margin[1] - top), drawn, font=font, fill=0)
    return picture


def fit(picture: Image.Image, height: int = HEIGHT) -> Image.Image:
    """Every line reaches the network at the same height."""
    return picture.resize((max(16, round(picture.width * height / picture.height)), height), Image.Resampling.BILINEAR)


def spoil(picture: Image.Image, chance: random.Random) -> Image.Image:
    """What paper, cameras and small files do to a line. Every step happens only sometimes."""
    if chance.random() < 0.5:
        lean, wide = chance.uniform(-0.12, 0.12), picture.width
        extra = math.ceil(abs(lean) * picture.height)
        picture = picture.transform((wide + extra, picture.height), Image.Transform.AFFINE, (1, lean, -max(0, lean * picture.height), 0, 1, 0), Image.Resampling.BILINEAR, fillcolor=255)
    if chance.random() < 0.5:
        picture = picture.rotate(chance.uniform(-1.6, 1.6), Image.Resampling.BILINEAR, expand=True, fillcolor=255)
    if chance.random() < 0.15:
        picture = picture.filter(ImageFilter.MinFilter(3) if chance.random() < 0.5 else ImageFilter.MaxFilter(3))
    if chance.random() < 0.35:
        small = chance.uniform(0.35, 0.8)
        picture = picture.resize((max(8, round(picture.width * small)), max(8, round(picture.height * small))), Image.Resampling.BILINEAR).resize(picture.size, Image.Resampling.BILINEAR)
    if chance.random() < 0.4:
        picture = picture.filter(ImageFilter.GaussianBlur(chance.uniform(0.3, 1.5)))
    noise = np.random.default_rng(chance.getrandbits(32))
    page = np.asarray(picture, dtype=np.float32) / 255
    ink, paper = chance.uniform(0, 0.4), chance.uniform(0.62, 1)
    page = ink + page * (paper - ink)
    if chance.random() < 0.4:
        # One side of the page is darker, as when a hand or a lamp stands over it.
        slope = np.linspace(-1, 1, page.shape[1], dtype=np.float32) * chance.uniform(-0.16, 0.16) + np.linspace(-1, 1, page.shape[0], dtype=np.float32)[:, None] * chance.uniform(-0.1, 0.1)
        page = page + slope
    if chance.random() < 0.6:
        page = page + noise.normal(0, chance.uniform(0.01, 0.09), page.shape).astype(np.float32)
    if chance.random() < 0.15:
        page[noise.random(page.shape) < 0.004] = chance.choice([0.0, 1.0])
    if chance.random() < 0.12:
        page = 1 - page
    picture = Image.fromarray((page.clip(0, 1) * 255).astype(np.uint8))
    if chance.random() < 0.3:
        file = io.BytesIO()
        picture.save(file, "JPEG", quality=chance.randint(18, 70))
        picture = Image.open(file).convert("L")
    return picture


def reshape(ink: Image.Image, chance: random.Random) -> Image.Image:
    """Makes a font look like another one: wider or narrower letters, and strokes that wave a little."""
    if chance.random() < 0.6:
        ink = ink.resize((max(4, round(ink.width * chance.uniform(0.7, 1.45))), ink.height), Image.Resampling.BILINEAR)
    if chance.random() < 0.4:
        width, height = ink.size
        noise, strength = np.random.default_rng(chance.getrandbits(32)), chance.uniform(0.01, 0.05) * height
        coarse = (max(2, round(width / height * 1.8)) + 1, 3)
        shift_x, shift_y = (np.asarray(Image.fromarray(noise.normal(0, strength, coarse[::-1]).astype(np.float32)).resize((width, height), Image.Resampling.BICUBIC)) for _ in range(2))
        x, y = np.arange(width) + shift_x, np.arange(height)[:, None] + shift_y
        x, y = x.clip(0, width - 1.001), y.clip(0, height - 1.001)
        left, top = x.astype(np.int32), y.astype(np.int32)
        x, y, page = x - left, y - top, np.asarray(ink, dtype=np.float32)
        page = (page[top, left] * (1 - x) + page[top, left + 1] * x) * (1 - y) + (page[top + 1, left] * (1 - x) + page[top + 1, left + 1] * x) * y
        ink = Image.fromarray(page.astype(np.uint8))
    return ink


def damaged(ink: Image.Image, size: int, chance: random.Random) -> Image.Image:
    """A clean line with margins of any size around it, spoiled, at the height the network reads."""
    margin = tuple(round(size * chance.uniform(0.02, 0.4)) for _ in range(4))
    return fit(spoil(ImageOps.expand(reshape(ink, chance), margin, 255), chance))


def training_line(text: str, path: str, chance: random.Random) -> Image.Image:
    size = chance.randint(26, 60)
    return damaged(clean(text, path, size, (0, 0, 0, 0)), size, chance)
