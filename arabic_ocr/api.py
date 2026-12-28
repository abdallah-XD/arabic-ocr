"""uvicorn arabic_ocr.api:app, then open http://127.0.0.1:8000"""
import io
from contextlib import asynccontextmanager
from pathlib import Path
from time import perf_counter

from fastapi import FastAPI, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from PIL import Image, ImageOps, UnidentifiedImageError

from .reader import ArabicReader

LIMIT = 10 * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 40_000_000


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.reader = ArabicReader()
    yield


app = FastAPI(title="Arabic reader", description="Reads printed Arabic with a network trained from scratch.", lifespan=lifespan)


@app.get("/", include_in_schema=False)
def page():
    return FileResponse(Path(__file__).with_name("page.html"))


def _open(data: bytes) -> Image.Image:
    try:
        picture = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
        if picture.mode in ("RGBA", "LA", "P"):
            picture = Image.alpha_composite(Image.new("RGBA", picture.size, "white"), picture.convert("RGBA"))
        return picture.convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise HTTPException(415, "Send a JPEG, PNG or WebP picture under 40 megapixels.") from error


@app.post("/read")
async def read(request: Request, picture: UploadFile):
    """The picture is read in memory, answered and forgotten. Nothing is written to disk."""
    data = await picture.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise HTTPException(413, "The picture is larger than 10 MB.")
    image = await run_in_threadpool(_open, data)
    start = perf_counter()
    lines = await run_in_threadpool(request.app.state.reader.read_page, image)
    return {"width": image.width, "height": image.height, "milliseconds": round((perf_counter() - start) * 1000), "lines": [{"text": line.text, "confidence": line.confidence, "box": line.box} for line in lines]}
