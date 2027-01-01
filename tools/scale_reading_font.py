#!/usr/bin/env python3
"""Build smaller reading fonts by scaling ReadingFont70 bitmaps.

The reading fonts are generated from Andika Bold by tools/gen_reading_fonts.py.
Scaling keeps the tailed lowercase l. Prefer the generator when the TTF is present.

Usage:
  python3 tools/scale_reading_font.py
  python3 tools/scale_reading_font.py 56 52 48 42
"""

from __future__ import annotations

import os
import re
import sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "fonts", "ReadingFont70.h")
SRC_SIZE = 70


def load_src():
    text = open(SRC, encoding="utf-8").read()
    bm = re.search(r"ReadingFont70Bitmaps\[\] PROGMEM = \{([^}]+)\}", text, re.S).group(1)
    data = bytes(int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]{2})", bm))
    glyphs = []
    for m in re.finditer(
        r"\{\s*(\d+),\s*(-?\d+),\s*(-?\d+),\s*(-?\d+),\s*(-?\d+),\s*(-?\d+)\s*\},\s*//\s*0x([0-9A-Fa-f]+)\s*'(.*)'",
        text,
    ):
        glyphs.append(
            {
                "off": int(m.group(1)),
                "w": int(m.group(2)),
                "h": int(m.group(3)),
                "adv": int(m.group(4)),
                "xo": int(m.group(5)),
                "yo": int(m.group(6)),
                "cp": int(m.group(7), 16),
                "ch": m.group(8),
            }
        )
    font = re.search(r"ReadingFont70 PROGMEM = \{[\s\S]*?0x([0-9A-Fa-f]+), 0x([0-9A-Fa-f]+), (\d+)", text)
    return data, glyphs, int(font.group(1), 16), int(font.group(2), 16), int(font.group(3))


def glyph_image(data: bytes, g: dict) -> Image.Image:
    img = Image.new("L", (max(1, g["w"]), max(1, g["h"])), 0)
    if g["w"] <= 0 or g["h"] <= 0:
        return img
    px = img.load()
    bit = 0
    for y in range(g["h"]):
        for x in range(g["w"]):
            byte = data[g["off"] + (bit >> 3)]
            if byte & (0x80 >> (bit & 7)):
                px[x, y] = 255
            bit += 1
    return img


def pack(img: Image.Image) -> bytes:
    w, h = img.size
    px = img.load()
    out = bytearray()
    acc = 0
    bits = 0
    for y in range(h):
        for x in range(w):
            acc = (acc << 1) | (1 if px[x, y] >= 128 else 0)
            bits += 1
            if bits == 8:
                out.append(acc)
                acc = 0
                bits = 0
    if bits:
        out.append(acc << (8 - bits))
    return bytes(out)


def write_font(size: int) -> None:
    scale = size / SRC_SIZE
    name = f"ReadingFont{size}"
    dst = os.path.join(ROOT, "fonts", name + ".h")
    data, glyphs, first, last, yadv = load_src()
    bitmaps = bytearray()
    out_glyphs = []
    for g in glyphs:
        if g["w"] <= 0 or g["h"] <= 0:
            out_glyphs.append((len(bitmaps), 0, 0, 0, 0, 0, g["cp"], g["ch"]))
            continue
        src = glyph_image(data, g)
        nw = max(1, int(round(g["w"] * scale)))
        nh = max(1, int(round(g["h"] * scale)))
        scaled = src.resize((nw, nh), Image.Resampling.BOX)
        packed = pack(scaled)
        out_glyphs.append(
            (
                len(bitmaps),
                nw,
                nh,
                max(1, int(round(g["adv"] * scale))),
                int(round(g["xo"] * scale)),
                int(round(g["yo"] * scale)),
                g["cp"],
                g["ch"],
            )
        )
        bitmaps.extend(packed)

    lines = [
        "#pragma once",
        "#include <Arduino_GFX_Library.h>",
        "",
        f"const uint8_t {name}Bitmaps[] PROGMEM = {{",
    ]
    for i in range(0, len(bitmaps), 12):
        chunk = ", ".join(f"0x{b:02X}" for b in bitmaps[i : i + 12])
        lines.append(f"  {chunk},")
    lines.append("};")
    lines.append("")
    lines.append(f"const GFXglyph {name}Glyphs[] PROGMEM = {{")
    for off, w, h, adv, xo, yo, cp, ch in out_glyphs:
        lines.append(f"  {{ {off:5d}, {w:3d}, {h:3d}, {adv:3d}, {xo:4d}, {yo:4d} }}, // 0x{cp:02X} '{ch}'")
    lines.append("};")
    lines.append("")
    lines.append(f"const GFXfont {name} PROGMEM = {{")
    lines.append(f"  (uint8_t *){name}Bitmaps, (GFXglyph *){name}Glyphs,")
    lines.append(f"  0x{first:02X}, 0x{last:02X}, {max(1, int(round(yadv * scale)))}")
    lines.append("};")
    lines.append("")
    lines.append(f"// Scaled from ReadingFont70 by {scale:.4f}")
    lines.append("")
    open(dst, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
    print("wrote", dst, "bitmap bytes", len(bitmaps))


def main() -> None:
    sizes = [int(a) for a in sys.argv[1:]] or [56, 52, 48, 42]
    for size in sizes:
        write_font(size)


if __name__ == "__main__":
    main()
