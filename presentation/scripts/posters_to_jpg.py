#!/usr/bin/env python3
"""Convert media placeholder stills (PNG) to JPEG for the PDF.

Placeholders are only seen in plain PDF viewers (presio draws the video or animation on top), but Typst stores
PNGs losslessly, so they were about 9 MB of the PDF. JPEG q82 at most 1600 px wide keeps them sharp enough.
Usage: python3 scripts/posters_to_jpg.py figures/x/poster.png [...]   (writes poster.jpg next to it, removes the PNG)
"""
import sys
from pathlib import Path
from PIL import Image

for src in map(Path, sys.argv[1:]):
    im = Image.open(src)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (0, 0, 0))  # slides are black
        bg.paste(im, mask=im.getchannel("A"))
        im = bg
    im = im.convert("RGB")
    if im.width > 1600:
        im = im.resize((1600, round(im.height * 1600 / im.width)), Image.Resampling.LANCZOS)
    out = src.with_suffix(".jpg")
    im.save(out, "JPEG", quality=82, optimize=True, progressive=True)
    src.unlink()
    print(f"{src} -> {out} ({out.stat().st_size // 1024} KB)")
