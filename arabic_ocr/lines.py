"""Puts lines of different lengths into one batch."""
import numpy as np
import torch
from PIL import Image, ImageFilter


def to_array(picture: Image.Image) -> np.ndarray:
    """Ink near 1 and paper near 0, whatever the colours were. A light text on a dark ground is turned over first."""
    page = np.asarray(picture.convert("L"), dtype=np.float32) / 255
    low, high = np.percentile(page, (1, 99))
    page = ((page - low) / max(high - low, 0.08)).clip(0, 1)
    return page if np.median(page) < 0.5 else 1 - page


def trim(picture: Image.Image) -> Image.Image:
    """Cuts the empty paper around the letters down to a sixth of their height, which is what the network is used to."""
    page = to_array(picture.convert("L").filter(ImageFilter.GaussianBlur(1)))
    ink = page > 0.45
    rows, columns = np.flatnonzero(ink.sum(1) > 1), np.flatnonzero(ink.sum(0) > 1)
    if len(rows) < 4 or len(columns) < 2:
        return picture
    edge = 2 + (rows[-1] - rows[0]) // 6
    return picture.crop((max(0, columns[0] - edge), max(0, rows[0] - edge), min(picture.width, columns[-1] + 1 + edge), min(picture.height, rows[-1] + 1 + edge)))


def stack(pictures: list[np.ndarray]) -> tuple[torch.Tensor, torch.Tensor]:
    """Padding goes on the left, after the end of the line, because the reading starts from the right."""
    widths = [array.shape[1] // 4 * 4 for array in pictures]
    batch = np.zeros((len(pictures), 1, pictures[0].shape[0], max(widths)), dtype=np.float32)
    for row, array, width in zip(batch, pictures, widths):
        row[0, :, batch.shape[-1] - width:] = array[:, array.shape[1] - width:]
    return torch.from_numpy(batch), torch.tensor(widths)
