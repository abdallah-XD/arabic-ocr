import io
import json
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from arabic_ocr.api import app
from arabic_ocr.lines import stack, to_array
from arabic_ocr.reader import ArabicReader, find_lines
from arabic_ocr.text import distance

ROOT = Path(__file__).resolve().parent.parent
PAGE, MEANT = ROOT / "data" / "test" / "page.png", (ROOT / "data" / "test" / "page.txt").read_text(encoding="utf-8").strip().split("\n")


@pytest.fixture(scope="module")
def reader():
    return ArabicReader()


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as open_client:
        yield open_client


def wrong(read, meant=MEANT):
    return sum(distance(a, b) for a, b in zip(read, meant)) / sum(map(len, meant))


def test_every_line_of_a_page_is_found_and_read(reader):
    lines = reader.read_page(Image.open(PAGE))
    assert len(lines) == len(MEANT)
    assert wrong([line.text for line in lines]) < 0.08
    tops = [line.box[1] for line in lines]
    assert tops == sorted(tops)


@pytest.mark.parametrize("change", ["dark", "shadow", "small"])
def test_colours_shadows_and_size_do_not_matter_much(reader, change):
    page = Image.open(PAGE).convert("L")
    if change == "dark":
        page = page.point(lambda value: 235 - value * 0.8)
    elif change == "shadow":
        array = np.asarray(page, dtype=np.float32) * np.linspace(1, 0.55, page.width)[None]
        page = Image.fromarray(array.astype(np.uint8))
    else:
        page = page.resize((round(page.width * 0.7), round(page.height * 0.7)), Image.Resampling.BILINEAR)
    lines = reader.read_page(page)
    assert len(lines) == len(MEANT) and wrong([line.text for line in lines]) < 0.1


def test_an_empty_page_has_no_lines(reader):
    assert reader.read_page(Image.new("RGB", (400, 300), "white")) == [] and find_lines(Image.new("L", (3, 3))) == []


def test_reading_does_not_depend_on_the_company(reader):
    """A short line gives the same answer alone and next to a long one."""
    page = Image.open(PAGE)
    crops = [page.crop(box) for box in find_lines(page)]
    together = [text for text, _ in reader.read_lines(crops)]
    alone = [reader.read_lines([crop])[0][0] for crop in crops]
    assert sum(distance(a, b) for a, b in zip(together, alone)) <= 2


def test_ink_is_high_whatever_the_colours():
    page = Image.new("L", (80, 48), 255)
    page.paste(0, (20, 10, 60, 14))
    for picture in (page, page.point(lambda value: 255 - value)):
        array = to_array(picture)
        assert array[12, 40] == 1 and array[40, 40] == 0


def test_the_padding_is_on_the_left():
    batch, widths = stack([np.ones((48, 20), np.float32), np.ones((48, 42), np.float32)])
    assert batch.shape == (2, 1, 48, 40) and widths.tolist() == [20, 40]
    assert batch[0, 0, 0, :20].sum() == 0 and batch[0, 0, 0, 20:].sum() == 20


def test_the_service(client):
    answer = client.post("/read", files={"picture": ("page.png", PAGE.read_bytes())}).json()
    assert wrong([line["text"] for line in answer["lines"]]) < 0.08 and all(0 <= line["confidence"] <= 1 for line in answer["lines"])
    assert client.get("/").status_code == 200


def test_a_transparent_picture_is_put_on_white(client):
    page = Image.open(PAGE).convert("L")
    clear = Image.merge("LA", (Image.new("L", page.size, 0), page.point(lambda value: 255 - value)))
    data = io.BytesIO()
    clear.save(data, "PNG")
    lines = client.post("/read", files={"picture": ("page.png", data.getvalue())}).json()["lines"]
    assert len(lines) == len(MEANT) and wrong([line["text"] for line in lines]) < 0.08


@pytest.mark.parametrize("data, status", [(b"not a picture", 415), (b"\x89PNG" + b"0" * (10 * 1024 * 1024), 413)], ids=["not a picture", "too big"])
def test_what_it_cannot_open_is_refused(client, data, status):
    assert client.post("/read", files={"picture": ("x.png", data)}).status_code == status


def test_the_readme_quotes_the_measured_numbers():
    measured, text = json.loads((ROOT / "reports" / "metrics.json").read_text(encoding="utf-8")), (ROOT / "README.md").read_text(encoding="utf-8")
    for name in ("clean", "damaged"):
        assert f"{measured[name]['this reader']['all']:.1f}%" in text
