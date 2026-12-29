#!/usr/bin/env python3
"""Render Zahnputz states as a 2x2 sheet: idle, ~half, near end, done."""

from __future__ import annotations

import math
import os
import sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "docs", "zahnputz_preview.png")
W, H, GAP = 320, 172, 10
BG = (40, 40, 46)


def font(size):
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.isfile(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def cat(draw, cx, cy, brush=False):
    fell = (255, 168, 72)
    rosa = (255, 140, 150)
    draw.polygon([(cx - 28, cy - 8), (cx - 18, cy - 36), (cx - 6, cy - 10)], fill=fell)
    draw.polygon([(cx + 28, cy - 8), (cx + 18, cy - 36), (cx + 6, cy - 10)], fill=fell)
    draw.ellipse((cx - 34, cy - 34, cx + 34, cy + 34), fill=fell)
    draw.ellipse((cx - 19, cy - 11, cx - 5, cy + 3), fill=(255, 255, 255))
    draw.ellipse((cx + 5, cy - 11, cx + 19, cy + 3), fill=(255, 255, 255))
    draw.ellipse((cx - 15, cy - 6, cx - 9, cy), fill=(40, 36, 48))
    draw.ellipse((cx + 9, cy - 6, cx + 15, cy), fill=(40, 36, 48))
    draw.ellipse((cx - 3, cy + 5, cx + 3, cy + 11), fill=rosa)
    if brush:
        draw.rounded_rectangle((cx + 30, cy + 8, cx + 58, cy + 14), 2, fill=(80, 190, 255))
        draw.rounded_rectangle((cx + 54, cy + 2, cx + 62, cy + 18), 2, fill=(255, 255, 255))
        for i in range(4):
            x = cx - 18 + i * 12
            draw.ellipse((x - 3, cy + 20, x + 3, cy + 26), fill=(230, 245, 255))


def ring(draw, cx, cy, r, anteil, col):
    draw.ellipse((cx - r - 5, cy - r - 5, cx + r + 5, cy + r + 5), outline=(30, 44, 60), width=10)
    # approximate remaining arc with many short chords
    steps = max(1, int(anteil * 80))
    pts = []
    for i in range(steps + 1):
        a = math.radians(-90 + i * (360 * anteil) / steps)
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    if len(pts) >= 2:
        draw.line(pts, fill=col, width=10)


def tile(kind):
    img = Image.new("RGB", (W, H), (8, 16, 28))
    d = ImageDraw.Draw(img)
    fnt = font(28)
    small = font(14)
    if kind == "idle":
        cat(d, 118, 88, False)
        d.text((188, 52), "3:00", fill=(255, 255, 255), font=fnt)
        d.text((188, 92), "gleich", fill=(160, 200, 220), font=small)
        d.text((188, 110), "gehts los", fill=(160, 200, 220), font=small)
    elif kind == "half":
        ring(d, 78, 86, 52, 0.5, (70, 210, 255))
        cat(d, 78, 90, True)
        d.text((168, 22), "1:30", fill=(255, 255, 255), font=fnt)
        d.rounded_rectangle((176, 78, 212, 106), 6, fill=(30, 40, 55))
        d.rounded_rectangle((182, 83, 206, 101), 5, fill=(245, 250, 255))
        d.rounded_rectangle((196, 85, 206, 93), 2, fill=(80, 210, 255))
        d.text((168, 116), "oben rechts", fill=(170, 210, 230), font=small)
    elif kind == "near":
        ring(d, 78, 86, 52, 0.12, (70, 210, 255))
        cat(d, 78, 90, True)
        d.text((168, 22), "0:18", fill=(255, 255, 255), font=fnt)
        d.text((168, 116), "unten rechts", fill=(170, 210, 230), font=small)
    else:
        cat(d, 160, 86, False)
        d.text((108, 138), "Fertig!", fill=(120, 255, 170), font=font(22))
        d.rounded_rectangle((250, 28, 278, 62), 8, fill=(255, 255, 255))
    return img


def main():
    sheet = Image.new("RGB", (W * 2 + GAP * 3, H * 2 + GAP * 3), BG)
    kinds = ["idle", "half", "near", "done"]
    coords = [(GAP, GAP), (GAP * 2 + W, GAP), (GAP, GAP * 2 + H), (GAP * 2 + W, GAP * 2 + H)]
    for kind, (x, y) in zip(kinds, coords):
        sheet.paste(tile(kind), (x, y))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    sheet.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
