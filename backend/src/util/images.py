"""Safe decoding of uploaded pictures (I-05.12 avatars, I-14.12 feedback screenshots).

`clean_image()` decodes the file with Pillow (at most MAX_PIXELS, so a small file can't expand into a memory bomb),
requires the declared format, turns it upright and rebuilds it from the raw pixels. What the caller then saves carries
nothing of the original file: no metadata (EXIF, GPS, XMP, ICC, comments) and nothing appended to or hidden in it.
"""
import io

TYPES = {"image/jpeg": "JPEG", "image/png": "PNG", "image/webp": "WEBP"}
MAX_PIXELS = 40_000_000


class InvalidImage(ValueError):
    pass


def clean_image(data, content_type, transform=None):
    """A Pillow image (RGB or RGBA) made of the pixels only; InvalidImage when it isn't a readable image of the
    declared type. `transform(image)` crops or scales it before the copy."""
    from PIL import Image, ImageOps
    Image.MAX_IMAGE_PIXELS = MAX_PIXELS
    try:
        with Image.open(io.BytesIO(data)) as probe:
            if probe.format != TYPES.get(content_type):
                raise InvalidImage(f"not a {content_type} file")
            if probe.width * probe.height > MAX_PIXELS:
                raise InvalidImage("too many pixels")
            probe.verify()
        with Image.open(io.BytesIO(data)) as img:
            img.seek(0)                                    # animated WebP/PNG: the first frame
            img = ImageOps.exif_transpose(img)             # upright before the orientation tag is dropped
            mode = "RGBA" if img.mode in ("RGBA", "LA", "PA") or "transparency" in img.info else "RGB"
            img = img.convert(mode)
            if transform:
                img = transform(img)
            return Image.frombytes(mode, img.size, img.tobytes())   # pixels only: no info, EXIF, ICC or XMP
    except InvalidImage:
        raise
    except Exception as exc:                               # truncated, corrupt, decompression bomb, unknown format
        raise InvalidImage("not a readable image") from exc


def webp_bytes(image, quality, method=4):
    """`method` 0 is the fastest, 6 the smallest file."""
    out = io.BytesIO()
    image.save(out, "WEBP", quality=quality, method=method)
    return out.getvalue()
