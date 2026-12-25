from io import BytesIO
from pathlib import Path

from django.core.files.base import ContentFile
from PIL import Image, ImageOps

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 25_000_000
THUMBNAIL_SIZE = (256, 256)


def prepare_thumbnail(upload):
    if not upload:
        return upload
    if upload.size > MAX_UPLOAD_BYTES:
        raise ValueError("Thumbnail must not exceed 5 MB.")
    with Image.open(upload) as source:
        if source.width * source.height > MAX_PIXELS:
            raise ValueError("Thumbnail dimensions are too large.")
        has_alpha = source.mode in ("RGBA", "LA") or "transparency" in source.info
        image = source.convert("RGBA" if has_alpha else "RGB")
        image = ImageOps.contain(image, THUMBNAIL_SIZE, method=Image.Resampling.LANCZOS)
        output = BytesIO()
        extension = ".png" if has_alpha else ".webp"
        image.save(output, format="PNG" if has_alpha else "WEBP", optimize=True, quality=82)
    stem = Path(upload.name).stem or "thumbnail"
    return ContentFile(output.getvalue(), name=f"{stem}{extension}")
