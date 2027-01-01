#!/usr/bin/env python3
"""Generate reading GFXfont headers from Andika Bold.

Andika (SIL, OFL 1.1) is drawn for beginning readers: lowercase l has a
tail, a and g are single-story, and ä ö ü ß are covered. Each size is
rasterized from the TTF so the tail stays visible at ReadingFont42 too.

Usage:
  python3 tools/gen_reading_fonts.py
"""

from __future__ import annotations

import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TTF_PATH = os.path.join(ROOT, "fonts", "src", "Andika-Bold.ttf")
OUT_DIR = os.path.join(ROOT, "fonts")

SIZES = (116, 98, 84, 70, 64, 56, 52, 48, 42, 38)
FIRST_CHAR = 0x41
LAST_CHAR = 0xFC

# Latin-1 letters the reading game draws. Everything else in the range is empty.
KEEP = set(range(0x41, 0x5B)) | set(range(0x61, 0x7B)) | {
    0xC4, 0xD6, 0xDC, 0xDF, 0xE4, 0xF6, 0xFC,
}


def latin1_char(code: int) -> str:
    return bytes([code]).decode("latin-1")


def generate_gfx_font(size: int) -> tuple[str, int]:
    font = ImageFont.truetype(TTF_PATH, size)
    asc, desc = font.getmetrics()
    y_advance = min(255, asc + desc)

    bitmaps = bytearray()
    glyphs = []

    for code in range(FIRST_CHAR, LAST_CHAR + 1):
        ch = latin1_char(code)
        if code not in KEEP:
            glyphs.append((len(bitmaps), 0, 0, 0, 0, 0, code, ch))
            continue

        left, top, right, bottom = font.getbbox(ch, anchor="ls")
        w = max(0, right - left)
        h = max(0, bottom - top)
        xo = left
        yo = top
        x_adv = max(w, int(round(font.getlength(ch))))

        assert len(bitmaps) <= 65535, f"{ch} bitmapOffset overflow: {len(bitmaps)}"
        assert 0 <= w <= 255, f"{ch} width out of range: {w}"
        assert 0 <= h <= 255, f"{ch} height out of range: {h}"
        assert 0 <= x_adv <= 255, f"{ch} xAdvance out of range: {x_adv}"
        assert -128 <= xo <= 127, f"{ch} xOffset out of range: {xo}"
        assert -128 <= yo <= 127, f"{ch} yOffset out of range: {yo}"

        img = Image.new("L", (max(1, w), max(1, h)), 0)
        draw = ImageDraw.Draw(img)
        draw.text((-left, -top), ch, font=font, fill=255, anchor="ls")
        # Drop bbox padding that stays empty after the 1-bit threshold, so
        # the stored width is the ink the display actually draws.
        px = img.load()
        ink = [(xx, yy) for yy in range(h) for xx in range(w) if px[xx, yy] >= 128]
        if ink:
            min_x = min(xx for xx, _yy in ink)
            max_x = max(xx for xx, _yy in ink)
            min_y = min(yy for _xx, yy in ink)
            max_y = max(yy for _xx, yy in ink)
            img = img.crop((min_x, min_y, max_x + 1, max_y + 1))
            xo += min_x
            yo += min_y
            w = max_x - min_x + 1
            h = max_y - min_y + 1
        else:
            w = h = 0
            img = Image.new("L", (1, 1), 0)

        assert 0 <= w <= 255, f"{ch} width out of range: {w}"
        assert 0 <= h <= 255, f"{ch} height out of range: {h}"
        assert -128 <= xo <= 127, f"{ch} xOffset out of range: {xo}"
        assert -128 <= yo <= 127, f"{ch} yOffset out of range: {yo}"

        bm_offset = len(bitmaps)
        bit_acc = 0
        bit_cnt = 0
        px = img.load()
        for yy in range(h):
            for xx in range(w):
                bit_acc = (bit_acc << 1) | (1 if px[xx, yy] >= 128 else 0)
                bit_cnt += 1
                if bit_cnt == 8:
                    bitmaps.append(bit_acc)
                    bit_acc = 0
                    bit_cnt = 0
        if bit_cnt > 0:
            bitmaps.append(bit_acc << (8 - bit_cnt))

        glyphs.append((bm_offset, w, h, x_adv, xo, yo, code, ch))

    assert len(bitmaps) <= 65535, f"Total bitmap size overflow: {len(bitmaps)}"

    name = f"ReadingFont{size}"
    lines = [
        "#pragma once",
        "#include <Arduino_GFX_Library.h>",
        "",
        f"// Andika Bold, SIL Open Font License 1.1. See fonts/src/OFL.txt.",
        f"const uint8_t {name}Bitmaps[] PROGMEM = {{",
    ]
    for i in range(0, len(bitmaps), 12):
        chunk = ", ".join(f"0x{b:02X}" for b in bitmaps[i:i + 12])
        lines.append(f"  {chunk},")
    lines.append("};")
    lines.append("")
    lines.append(f"const GFXglyph {name}Glyphs[] PROGMEM = {{")
    for bm_off, w, h, x_adv, xo, yo, code, ch in glyphs:
        shown = ch if ch.isprintable() and ch not in "\\'" else "?"
        lines.append(
            f"  {{ {bm_off:5d}, {w:3d}, {h:3d}, {x_adv:3d}, {xo:4d}, {yo:4d} }}, // 0x{code:02X} '{shown}'"
        )
    lines.append("};")
    lines.append("")
    lines.append(f"const GFXfont {name} PROGMEM = {{")
    lines.append(f"  (uint8_t *){name}Bitmaps, (GFXglyph *){name}Glyphs,")
    lines.append(f"  0x{FIRST_CHAR:02X}, 0x{LAST_CHAR:02X}, {y_advance}")
    lines.append("};")
    lines.append("")
    lines.append(f"// Approx. {len(bitmaps) + len(glyphs) * 7} bytes, Andika Bold, A–Z a–z ÄÖÜäöüß")
    lines.append("")
    return "\n".join(lines), len(bitmaps)


def main() -> None:
    if not os.path.isfile(TTF_PATH):
        raise SystemExit(f"missing {TTF_PATH}")
    os.makedirs(OUT_DIR, exist_ok=True)
    font70 = ImageFont.truetype(TTF_PATH, 70)
    for ch in "Il":
        print(f"Andika 70 {ch!r} bbox {font70.getbbox(ch, anchor='ls')}")
    for size in SIZES:
        hdr, nbytes = generate_gfx_font(size)
        out_path = os.path.join(OUT_DIR, f"ReadingFont{size}.h")
        with open(out_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(hdr)
        # Cap height from the generated H glyph, for the layout tables.
        h_line = next(line for line in hdr.splitlines() if "// 0x48 " in line)
        parts = h_line.split("{", 1)[1].split("}", 1)[0].split(",")
        cap_h = int(parts[2])
        print(f"Wrote {out_path} bitmap {nbytes} capH {cap_h} file {os.path.getsize(out_path)}")


if __name__ == "__main__":
    main()
