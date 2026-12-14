#!/usr/bin/env python3
"""About-section figure (assets-src/about/about-img_2.jpg, not served; logo figure on white) -> transparent versions per theme:
  about-light.{png,webp}  original colours, white background removed (light theme: white section)
  about-dark.{png,webp}   shades of white by the original lightness (dark theme), so overlapping parts stay distinct
Needs Pillow + numpy. Run from anywhere; outputs are committed. Called by build-images.sh."""
from pathlib import Path

import numpy as np
from PIL import Image

IMG = Path(__file__).resolve().parent.parent / "public" / "img"
SRC = Path(__file__).resolve().parent.parent / "assets-src" / "about" / "about-img_2.jpg"
src = np.asarray(Image.open(SRC).convert("RGB")).astype(np.float32)

# Alpha from the distance to white: 0 on the background, 1 on the figure's solid colours.
alpha = np.clip((255 - src.min(axis=2) - 6) / 194, 0, 1)
# Un-blend anti-aliased edges from white: c = a*f + (1-a)*255  ->  f = (c - (1-a)*255) / a
a = np.maximum(alpha, 1e-3)[..., None]
fg = np.clip((src - (1 - a) * 255) / a, 0, 255)
A = (alpha * 255).round().astype(np.uint8)


def save(rgb, name):
    im = Image.fromarray(np.dstack([rgb.round().astype(np.uint8), A]), "RGBA")
    im.save(IMG / f"{name}.png", optimize=True)
    im.save(IMG / f"{name}.webp", quality=90, method=6)


save(fg, "about-light")
lum = (0.2126 * fg[..., 0] + 0.7152 * fg[..., 1] + 0.0722 * fg[..., 2]) / 255
shade = np.clip(196 + (lum - 0.12) / 0.28 * 59, 196, 255)   # charcoal head/star -> soft grey-white, blue -> white
save(np.dstack([shade, shade, np.minimum(255, shade + 4)]), "about-dark")
