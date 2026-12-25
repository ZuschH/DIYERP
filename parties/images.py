from io import BytesIO
from pathlib import Path

from django.core.files.base import ContentFile
from PIL import Image, ImageChops, ImageOps

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 25_000_000
THUMBNAIL_SIZE = (256, 256)


def prepare_thumbnail(upload):
    if not upload:
        return upload
    if upload.size > MAX_UPLOAD_BYTES:
        raise ValueError("Thumbnail must not exceed 5 MB.")
    with Image.open(upload) as image:
        if image.width * image.height > MAX_PIXELS:
            raise ValueError("Thumbnail dimensions are too large.")
        has_alpha = image.mode in ("RGBA", "LA") or "transparency" in image.info
        image = image.convert("RGBA" if has_alpha else "RGB")
        already_cropped = image.size == THUMBNAIL_SIZE
        # Remove uniform outer margins (common for logos placed on a square canvas).
        # Photographs with non-uniform corners keep their original framing.
        if (not already_cropped or has_alpha) and image.width and image.height:
            if has_alpha:
                bbox = image.getchannel("A").getbbox()
            else:
                background = Image.new(image.mode, image.size, image.getpixel((0, 0)))
                difference = ImageChops.difference(image, background).convert("L")
                difference = difference.point(lambda value: 255 if value > 12 else 0)
                bbox = difference.getbbox()
            if bbox:
                left, top, right, bottom = bbox
                if (right - left) * (bottom - top) < image.width * image.height * 0.75:
                    image = image.crop(bbox)
        if not already_cropped:
            image = ImageOps.contain(image, THUMBNAIL_SIZE, method=Image.Resampling.LANCZOS)
            canvas = Image.new(image.mode, THUMBNAIL_SIZE, (0, 0, 0, 0) if has_alpha else (255, 255, 255))
            canvas.paste(image, ((THUMBNAIL_SIZE[0] - image.width) // 2, (THUMBNAIL_SIZE[1] - image.height) // 2), image if has_alpha else None)
            image = canvas
        output = BytesIO()
        extension = ".png" if has_alpha else ".webp"
        image.save(output, format="PNG" if has_alpha else "WEBP", optimize=True, quality=82)
    stem = Path(upload.name).stem or "thumbnail"
    return ContentFile(output.getvalue(), name=f"{stem}{extension}")
