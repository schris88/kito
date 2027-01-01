#!/usr/bin/env python3
"""Build a smaller reading font by scaling ReadingFont70 bitmaps."""

from __future__ import annotations

import os
import re
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "fonts", "ReadingFont70.h")
DST = os.path.join(ROOT, "fonts", "ReadingFont42.h")
SCALE = 0.58
NAME = "ReadingFont42"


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


def main() -> None:
    data, glyphs, first, last, yadv = load_src()
    bitmaps = bytearray()
    out_glyphs = []
    for g in glyphs:
        if g["w"] <= 0 or g["h"] <= 0:
            out_glyphs.append((len(bitmaps), 0, 0, 0, 0, 0, g["cp"], g["ch"]))
            continue
        src = glyph_image(data, g)
        nw = max(1, int(round(g["w"] * SCALE)))
        nh = max(1, int(round(g["h"] * SCALE)))
        scaled = src.resize((nw, nh), Image.Resampling.BOX)
        packed = pack(scaled)
        out_glyphs.append(
            (
                len(bitmaps),
                nw,
                nh,
                max(1, int(round(g["adv"] * SCALE))),
                int(round(g["xo"] * SCALE)),
                int(round(g["yo"] * SCALE)),
                g["cp"],
                g["ch"],
            )
        )
        bitmaps.extend(packed)

    lines = [
        "#pragma once",
        "#include <Arduino_GFX_Library.h>",
        "",
        f"const uint8_t {NAME}Bitmaps[] PROGMEM = {{",
    ]
    for i in range(0, len(bitmaps), 12):
        chunk = ", ".join(f"0x{b:02X}" for b in bitmaps[i : i + 12])
        lines.append(f"  {chunk},")
    lines.append("};")
    lines.append("")
    lines.append(f"const GFXglyph {NAME}Glyphs[] PROGMEM = {{")
    for off, w, h, adv, xo, yo, cp, ch in out_glyphs:
        lines.append(f"  {{ {off:5d}, {w:3d}, {h:3d}, {adv:3d}, {xo:4d}, {yo:4d} }}, // 0x{cp:02X} '{ch}'")
    lines.append("};")
    lines.append("")
    lines.append(f"const GFXfont {NAME} PROGMEM = {{")
    lines.append(f"  (uint8_t *){NAME}Bitmaps, (GFXglyph *){NAME}Glyphs,")
    lines.append(f"  0x{first:02X}, 0x{last:02X}, {max(1, int(round(yadv * SCALE)))}")
    lines.append("};")
    lines.append("")
    lines.append(f"// Scaled from ReadingFont70 by {SCALE}")
    lines.append("")
    open(DST, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
    print("wrote", DST, "bytes", len(bitmaps))


if __name__ == "__main__":
    main()
