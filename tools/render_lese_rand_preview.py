#!/usr/bin/env python3
"""Reading preview: Märchen and the longest word, with the 10-minute edge bar."""

from __future__ import annotations

import math
import os
import re
import sys
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_lese_breite as fit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "docs", "lese_rand_preview.png")
W, H = 320, 172
SCALE = 2


def load_font(name: str):
    text = open(os.path.join(ROOT, "fonts", name + ".h"), encoding="utf-8").read()
    bm = re.search(rf"{name}Bitmaps\[\] PROGMEM = \{{([\s\S]*?)\}};", text).group(1)
    data = bytes(int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]{2})", bm))
    glyphs = {}
    for m in re.finditer(
        r"\{\s*(\d+),\s*(-?\d+),\s*(-?\d+),\s*(-?\d+),\s*(-?\d+),\s*(-?\d+)\s*\},\s*//\s*0x([0-9A-Fa-f]+)",
        text,
    ):
        glyphs[int(m.group(7), 16)] = {
            "off": int(m.group(1)),
            "w": int(m.group(2)),
            "h": int(m.group(3)),
            "adv": int(m.group(4)),
            "xo": int(m.group(5)),
            "yo": int(m.group(6)),
        }
    return data, glyphs


def draw_glyph(img, data, g, x, y, col):
    if g["w"] <= 0:
        return
    px = img.load()
    bit = 0
    for yy in range(g["h"]):
        for xx in range(g["w"]):
            byte = data[g["off"] + (bit >> 3)]
            if byte & (0x80 >> (bit & 7)):
                dx, dy = x + g["xo"] + xx, y + g["yo"] + yy
                if 0 <= dx < W and 0 <= dy < H:
                    px[dx, dy] = col
            bit += 1


def edge_point(d, edge_len, arc_len):
    def arc(cx, cy, a0, sweep, u):
        a = a0 + sweep * u
        return round(cx + math.cos(a) * 19.0), round(cy + math.sin(a) * 19.0)

    top_r, side, bottom, top_l = 136.0, 125.0, 273.0, 137.0
    if d < top_r:
        return round(160.0 + d), 4
    d -= top_r
    if d < arc_len:
        return arc(296, 23, -math.pi / 2, math.pi / 2, d / arc_len)
    d -= arc_len
    if d < side:
        return 316, round(23.0 + d)
    d -= side
    if d < arc_len:
        return arc(296, 148, 0.0, math.pi / 2, d / arc_len)
    d -= arc_len
    if d < bottom:
        return round(296.0 - d), 168
    d -= bottom
    if d < arc_len:
        return arc(23, 148, math.pi / 2, math.pi / 2, d / arc_len)
    d -= arc_len
    if d < side:
        return 4, round(148.0 - d)
    d -= side
    if d < arc_len:
        return arc(23, 23, math.pi, math.pi / 2, d / arc_len)
    d -= arc_len
    return round(23.0 + d), 4


def draw_bar(img, fraction):
    arc_len = math.pi * 19.0 / 2.0
    edge_len = 136 + arc_len + 125 + arc_len + 273 + arc_len + 125 + arc_len + 137
    n = 900
    steps = n if fraction >= 1 else int(round(fraction * n))
    draw = ImageDraw.Draw(img)
    for i in range(n):
        d = (i + 0.5) * edge_len / n
        x, y = edge_point(d, edge_len, arc_len)
        col = (255, 196, 40) if i < steps else (28, 34, 46)
        draw.ellipse((x - 2, y - 2, x + 2, y + 2), fill=col)


def tile(parts):
    font_data = []
    for name, gap, arc, _cap, _ag, _ad in fit.FONTS:
        font_data.append((fit.load_glyphs(name), gap, arc, name))
    fi, _width = fit.choose(font_data, parts)
    name, gap, arc_r, cap, arc_gap, arc_depth = fit.FONTS[fi]
    data, glyphs = load_font(name)
    img = Image.new("RGB", (W, H), (0, 0, 0))
    draw_bar(img, 0.62)
    left, right = fit.line_span(font_data[fi][0], parts, gap, arc_r)
    ink_w = right - left
    origin = (W - ink_w) // 2 - left
    total_h = cap + arc_gap + arc_depth + arc_r
    top = max(16, (H - total_h) // 2)
    base = top + cap
    colors = [(80, 185, 255), (255, 105, 105)]
    cursor = origin
    draw = ImageDraw.Draw(img)
    for i, part in enumerate(parts):
        col = colors[i % 2]
        start = cursor
        for cp in fit.utf8_to_latin(part):
            g = glyphs.get(cp)
            if not g:
                continue
            draw_glyph(img, data, g, cursor, base, col)
            cursor += g["adv"]
        adv = cursor - start
        if adv > 4:
            x1, x2 = start + 4, start + adv - 4
            for x in range(x1, x2 + 1):
                t = (x - x1) / (x2 - x1)
                y = base + arc_gap + int(round(arc_depth * math.sin(math.pi * t)))
                draw.ellipse((x - arc_r, y - arc_r, x + arc_r, y + arc_r), fill=col)
        cursor += gap
    return img, name


def main():
    tiles = []
    labels = []
    for parts, label in (
        (["Mär", "chen"], "Märchen"),
        (["Schmet", "ter", "ling"], "Schmetterling"),
        (["Run", "na", "nal"], "Runnanal"),
        (["Um", "ar", "men"], "Umarmen"),
        (["La", "ma"], "Lama"),
        (["I", "gel"], "Igel"),
        (["Li", "la"], "Lila"),
        (["Ball"], "Ball"),
        (["Il", "la"], "Illa"),
    ):
        img, name = tile(parts)
        tiles.append(img)
        labels.append(f"{label}  {name}")
        print(label, name)
    cols = 3
    rows = (len(tiles) + cols - 1) // cols
    cell_w = W * SCALE + 16
    cell_h = H * SCALE + 28
    sheet = Image.new("RGB", (12 + cols * cell_w, 12 + rows * cell_h), (18, 18, 22))
    draw = ImageDraw.Draw(sheet)
    for i, (img, label) in enumerate(zip(tiles, labels)):
        c, r = i % cols, i // cols
        x = 8 + c * cell_w
        y = 8 + r * cell_h
        draw.text((x, y), label, fill=(230, 234, 240))
        sheet.paste(img.resize((W * SCALE, H * SCALE), Image.Resampling.NEAREST), (x, y + 18))
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    sheet.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
