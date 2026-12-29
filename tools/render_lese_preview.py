#!/usr/bin/env python3
"""Small reading preview: a real word and a Quatsch word with the star marker."""

from __future__ import annotations

import os
import sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "docs", "lese_preview.png")


def font(size):
    for p in (
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if os.path.isfile(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def tile(parts, quatsch=False):
    img = Image.new("RGB", (320, 172), (0, 0, 0))
    d = ImageDraw.Draw(img)
    f = font(54)
    colors = [(255, 196, 70)] if quatsch else [(80, 185, 255), (255, 105, 105)]
    widths = [d.textlength(p, font=f) for p in parts]
    total = sum(widths) + 8 * (len(parts) - 1)
    x = (320 - total) / 2
    y = 48
    for i, p in enumerate(parts):
        col = colors[0] if quatsch else colors[i % 2]
        d.text((x, y), p, fill=col, font=f)
        x2 = x + widths[i]
        d.arc((x + 4, y + 58, x2 - 4, y + 92), 10, 170, fill=col, width=4)
        x = x2 + 8
    if quatsch:
        d.regular_polygon((304, 16, 7), 4, rotation=45, fill=(255, 214, 90))
    d.rectangle((0, 0, 180, 4), fill=(255, 196, 40))
    return img


def main():
    sheet = Image.new("RGB", (660, 192), (40, 40, 46))
    sheet.paste(tile(["Kä", "se"]), (10, 10))
    sheet.paste(tile(["Schu", "lo"], quatsch=True), (340, 10))
    sheet.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
