#!/usr/bin/env python3
"""Reading preview: syllable colors for umlauts, ß, one-syllable words, and Quatsch."""

from __future__ import annotations

import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_lese_rand_preview as rr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "docs", "lese_preview.png")
SCALE = 2


def with_star(img: Image.Image) -> Image.Image:
    draw = ImageDraw.Draw(img)
    sx, sy = 286, 28
    draw.polygon([(sx, sy - 6), (sx - 3, sy + 2), (sx + 3, sy + 2)], fill=(255, 214, 90))
    draw.polygon([(sx, sy + 6), (sx - 3, sy - 2), (sx + 3, sy - 2)], fill=(255, 214, 90))
    return img


def main():
    samples = [
        (["Kä", "se"], "Käse", False),
        (["hei", "ßen"], "heißen", False),
        (["schlie", "ßen"], "schließen", False),
        (["Buch"], "Buch", False),
        (["Pa", "pa"], "Papa", False),
        (["Ma", "lo"], "Quatsch Malo", True),
        (["Schmet", "ter", "ling"], "Schmetterling", False),
    ]
    tiles = []
    for parts, label, quatsch in samples:
        img, name = rr.tile(parts)
        if quatsch:
            img = with_star(img)
        tiles.append((img, f"{label}  {name}"))
        print(label, name)

    cols = 4
    rows = (len(tiles) + cols - 1) // cols
    cell_w = rr.W * SCALE + 16
    cell_h = rr.H * SCALE + 28
    sheet = Image.new("RGB", (12 + cols * cell_w, 12 + rows * cell_h), (18, 18, 22))
    draw = ImageDraw.Draw(sheet)
    for i, (img, label) in enumerate(tiles):
        c, r = i % cols, i // cols
        x = 12 + c * cell_w
        y = 8 + r * cell_h
        draw.text((x, y), label, fill=(230, 234, 240))
        sheet.paste(img.resize((rr.W * SCALE, rr.H * SCALE), Image.Resampling.NEAREST), (x, y + 18))
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    sheet.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
