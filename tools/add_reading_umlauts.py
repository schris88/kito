"""Extend ReadingFont{70,84,98,116} with Ä Ö Ü ä ö ü ß.

Keeps the existing A–Z / a–z bitmaps. Umlauts are the base letter plus two
dots; ß is rendered from a bold sans TTF and scaled to the local x-height.
Safe to run more than once: already-extended fonts are left unchanged.
"""

from __future__ import annotations

import os
import re
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(ROOT, "fonts")
SIZES = (70, 84, 98, 116)
FIRST = 0x41
OLD_LAST = 0x7A
NEW_LAST = 0xFC  # ü

TTF_CANDIDATES = [
    os.environ.get("KITO_READING_FONT", ""),
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    r"C:\Windows\Fonts\GOTHICB.TTF",
]


def resolve_ttf() -> str:
    for path in TTF_CANDIDATES:
        if path and os.path.isfile(path):
            return path
    raise FileNotFoundError("No bold TTF found for ß glyph")


def parse_font(path: str, name: str):
    text = open(path, encoding="utf-8").read()
    bm = re.search(rf"{name}Bitmaps\[\] PROGMEM = \{{([\s\S]*?)\}};", text).group(1)
    bitmap = bytearray(int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]+)", bm))
    glyphs = []
    block = re.search(rf"{name}Glyphs\[\] PROGMEM = \{{([\s\S]*?)\}};", text).group(1)
    for m in re.finditer(
        r"\{\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(-?\d+),\s*(-?\d+)\s*\}",
        block,
    ):
        glyphs.append([int(v) for v in m.groups()])
    meta = re.search(
        rf"const GFXfont {name} PROGMEM = \{{[\s\S]*?0x([0-9A-Fa-f]+),\s*0x([0-9A-Fa-f]+),\s*(\d+)",
        text,
    )
    first, last, y_adv = int(meta.group(1), 16), int(meta.group(2), 16), int(meta.group(3))
    return bitmap, glyphs, first, last, y_adv


def glyph_image(bitmap: bytearray, g) -> Image.Image:
    off, w, h, _adv, _xo, _yo = g
    img = Image.new("L", (max(1, w), max(1, h)), 0)
    if w == 0 or h == 0:
        return img
    px = img.load()
    bit = 0
    for yy in range(h):
        for xx in range(w):
            byte = bitmap[off + (bit >> 3)]
            if byte & (0x80 >> (bit & 7)):
                px[xx, yy] = 255
            bit += 1
    return img


def pack_bitmap(img: Image.Image) -> bytes:
    w, h = img.size
    px = img.load()
    out = bytearray()
    acc = 0
    cnt = 0
    for yy in range(h):
        for xx in range(w):
            acc = (acc << 1) | (1 if px[xx, yy] >= 128 else 0)
            cnt += 1
            if cnt == 8:
                out.append(acc)
                acc = 0
                cnt = 0
    if cnt:
        out.append(acc << (8 - cnt))
    return bytes(out)


def add_umlaut(base: Image.Image, size: int) -> tuple[Image.Image, int]:
    """Return (image, extra_top_px). Dots sit above the original glyph."""
    w, h = base.size
    dot_r = max(2, size // 22)
    gap = max(2, size // 28)
    extra = dot_r * 2 + gap
    img = Image.new("L", (w, h + extra), 0)
    img.paste(base, (0, extra))
    draw = ImageDraw.Draw(img)
    cx1 = int(round(w * 0.32))
    cx2 = int(round(w * 0.68))
    cy = dot_r
    for cx in (cx1, cx2):
        draw.ellipse((cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r), fill=255)
    return img, extra


def render_eszett(ttf: str, size: int, target_h: int, x_adv_hint: int) -> tuple[Image.Image, int, int, int]:
    font = ImageFont.truetype(ttf, size)
    ch = "ß"
    left, top, right, bottom = font.getbbox(ch, anchor="ls")
    w = max(1, right - left)
    h = max(1, bottom - top)
    img = Image.new("L", (w, h), 0)
    ImageDraw.Draw(img).text((-left, -top), ch, font=font, fill=255, anchor="ls")
    # Scale so the glyph is close to a tall lowercase (b/h).
    if h > 0 and target_h > 0 and abs(h - target_h) > 2:
        scale = target_h / float(h)
        nw = max(1, int(round(w * scale)))
        nh = max(1, int(round(h * scale)))
        img = img.resize((nw, nh), Image.Resampling.NEAREST)
        w, h = nw, nh
        left = int(round(left * scale))
        top = int(round(top * scale))
    x_adv = max(w, x_adv_hint, int(round(font.getlength(ch))))
    return img, w, h, x_adv if x_adv <= 255 else 255, left, top


def emit_header(name: str, bitmap: bytearray, glyphs: list, y_adv: int) -> str:
    lines = [
        "#pragma once",
        "#include <Arduino_GFX_Library.h>",
        "",
        f"const uint8_t {name}Bitmaps[] PROGMEM = {{",
    ]
    for i in range(0, len(bitmap), 12):
        chunk = ", ".join(f"0x{b:02X}" for b in bitmap[i : i + 12])
        lines.append(f"  {chunk},")
    lines.append("};")
    lines.append("")
    lines.append(f"const GFXglyph {name}Glyphs[] PROGMEM = {{")
    for i, g in enumerate(glyphs):
        code = FIRST + i
        ch = chr(code) if 32 <= code < 0x250 else "?"
        comment = f" // 0x{code:02X} '{ch}'" if code >= 0x20 else ""
        off, w, h, adv, xo, yo = g
        lines.append(f"  {{ {off:5d}, {w:3d}, {h:3d}, {adv:3d}, {xo:4d}, {yo:4d} }},{comment}")
    lines.append("};")
    lines.append("")
    lines.append(f"const GFXfont {name} PROGMEM = {{")
    lines.append(f"  (uint8_t *){name}Bitmaps, (GFXglyph *){name}Glyphs,")
    lines.append(f"  0x{FIRST:02X}, 0x{NEW_LAST:02X}, {y_adv}")
    lines.append("};")
    lines.append("")
    lines.append(f"// Approx. {len(bitmap) + len(glyphs) * 7} bytes, includes A–Z a–z and ÄÖÜäöüß")
    lines.append("")
    return "\n".join(lines)


def extend_one(size: int, ttf: str) -> None:
    name = f"ReadingFont{size}"
    path = os.path.join(FONT_DIR, f"{name}.h")
    bitmap, glyphs, first, last, y_adv = parse_font(path, name)
    if first != FIRST:
        raise RuntimeError(f"{name}: unexpected first char 0x{first:02X}")
    if last == NEW_LAST:
        print(f"{name}: already extended")
        return
    if last != OLD_LAST:
        raise RuntimeError(f"{name}: unexpected last char 0x{last:02X}")
    if len(glyphs) != OLD_LAST - FIRST + 1:
        raise RuntimeError(f"{name}: glyph count {len(glyphs)}")

    by_code = {FIRST + i: glyphs[i] for i in range(len(glyphs))}

    extras: dict[int, tuple[Image.Image, int, int, int, int]] = {}
    pairs = [
        (0xC4, ord("A")),
        (0xD6, ord("O")),
        (0xDC, ord("U")),
        (0xE4, ord("a")),
        (0xF6, ord("o")),
        (0xFC, ord("u")),
    ]
    for dest, src in pairs:
        g = by_code[src]
        img, extra = add_umlaut(glyph_image(bitmap, g), size)
        extras[dest] = (img, g[3], g[4], g[5] - extra, extra)

    b = by_code[ord("b")]
    img, w, h, adv, xo, yo = render_eszett(ttf, size, b[2], max(b[3], by_code[ord("s")][3]))
    extras[0xDF] = (img, adv, xo, yo, 0)

    new_glyphs: list[list[int]] = []
    new_bitmap = bytearray(bitmap)
    empty_off = len(new_bitmap)

    for code in range(FIRST, NEW_LAST + 1):
        if code <= OLD_LAST:
            new_glyphs.append(list(by_code[code]))
            continue
        if code not in extras:
            new_glyphs.append([empty_off, 0, 0, 0, 0, 0])
            continue
        img, adv, xo, yo, _extra = extras[code]
        packed = pack_bitmap(img)
        off = len(new_bitmap)
        new_bitmap.extend(packed)
        w, h = img.size
        if w == 1 and h == 1 and extras[code][0].getextrema() == (0, 0):
            w = h = 0
        assert off <= 65535, f"{name} bitmap overflow"
        new_glyphs.append([off, w, h, adv, xo, yo])

    text = emit_header(name, new_bitmap, new_glyphs, y_adv)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes, bitmap {len(new_bitmap)})")


def main() -> None:
    ttf = resolve_ttf()
    print(f"Using TTF for ß: {ttf}")
    for size in SIZES:
        extend_one(size, ttf)


if __name__ == "__main__":
    main()
