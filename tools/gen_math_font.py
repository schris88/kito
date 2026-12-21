"""Generate a lean GFXfont with only the math glyphs needed by MATHESPIEL."""

from __future__ import annotations

import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(ROOT, "fonts", "MathFont.h")

FONT_CANDIDATES = [
    os.environ.get("KITO_MATH_FONT", ""),
    r"C:\Windows\Fonts\GOTHICB.TTF",
    r"C:\Windows\Fonts\GOTHIC.TTF",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]

# Contiguous Adafruit-GFX range '+' .. '?' ; unused slots stay empty.
FIRST_CHAR = 0x2B  # '+'
LAST_CHAR = 0x3F   # '?'
KEEP = set("+-0123456789:=?")  # multiply is drawn with fillCircle

# Prefer ~62-72 px / cap 48-56, while keeping "12 + 8 = 20" within 308 px.
FONT_SIZE_MIN = 56
FONT_SIZE_MAX = 72
MAX_EQ_WIDTH = 308
TOKEN_GAP = 6


def resolve_font() -> str:
    for path in FONT_CANDIDATES:
        if path and os.path.isfile(path):
            return path
    raise FileNotFoundError(
        "No math TTF found. Install Noto/DejaVu Sans Bold or set KITO_MATH_FONT."
    )


def glyph_advance(font: ImageFont.FreeTypeFont, ch: str) -> int:
    left, top, right, bottom = font.getbbox(ch, anchor="ls")
    w = max(0, right - left)
    return max(w, int(round(font.getlength(ch))))


def pick_size(ttf: str) -> int:
    """Largest size that keeps cap height kid-readable and wide equations on-screen."""
    best_fit = FONT_SIZE_MIN
    for size in range(FONT_SIZE_MAX, FONT_SIZE_MIN - 1, -1):
        font = ImageFont.truetype(ttf, size)
        cap_h = -font.getbbox("0", anchor="ls")[1]
        adv = {ch: glyph_advance(font, ch) for ch in "0123456789+-:=?"}
        width = (
            adv["1"] + adv["2"] + TOKEN_GAP + adv["+"] + TOKEN_GAP
            + adv["8"] + TOKEN_GAP + adv["="] + TOKEN_GAP
            + adv["2"] + adv["0"]
        )
        if width <= MAX_EQ_WIDTH:
            best_fit = size
            if 48 <= cap_h <= 56:
                return size
    return best_fit


def pack_glyph(font: ImageFont.FreeTypeFont, ch: str) -> tuple[bytes, tuple]:
    left, top, right, bottom = font.getbbox(ch, anchor="ls")
    w = max(0, right - left)
    h = max(0, bottom - top)
    xo = left
    yo = top
    x_adv = max(w, int(round(font.getlength(ch))))

    if w == 0 or h == 0:
        return b"", (0, 0, 0, x_adv, xo, yo)

    img = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(img)
    draw.text((-left, -top), ch, font=font, fill=255, anchor="ls")

    bits = bytearray()
    bit_acc = 0
    bit_cnt = 0
    px = img.load()
    for yy in range(h):
        for xx in range(w):
            bit_acc = (bit_acc << 1) | (1 if px[xx, yy] >= 128 else 0)
            bit_cnt += 1
            if bit_cnt == 8:
                bits.append(bit_acc)
                bit_acc = 0
                bit_cnt = 0
    if bit_cnt > 0:
        bits.append(bit_acc << (8 - bit_cnt))
    return bytes(bits), (0, w, h, x_adv, xo, yo)


def generate() -> tuple[str, dict[str, dict], int, int, str]:
    ttf = resolve_font()
    size = pick_size(ttf)
    font = ImageFont.truetype(ttf, size)
    asc, desc = font.getmetrics()
    y_advance = min(255, asc + desc)

    bitmaps = bytearray()
    glyphs = []
    metrics: dict[str, dict] = {}

    for code in range(FIRST_CHAR, LAST_CHAR + 1):
        ch = chr(code)
        if ch not in KEEP:
            glyphs.append((len(bitmaps), 0, 0, 0, 0, 0, ch))
            continue

        packed, (_off, w, h, x_adv, xo, yo) = pack_glyph(font, ch)
        assert len(bitmaps) <= 65535, f"{ch} bitmapOffset overflow"
        assert 0 <= w <= 255 and 0 <= h <= 255
        assert 0 <= x_adv <= 255
        assert -128 <= xo <= 127 and -128 <= yo <= 127

        bm_offset = len(bitmaps)
        bitmaps.extend(packed)
        glyphs.append((bm_offset, w, h, x_adv, xo, yo, ch))
        metrics[ch] = {"w": w, "h": h, "xAdv": x_adv, "xo": xo, "yo": yo}

    cap_h = -font.getbbox("0", anchor="ls")[1]
    name = "MathFont"
    lines = [
        "#pragma once",
        "#include <Arduino_GFX_Library.h>",
        "",
        f"// Lean math glyphs from {os.path.basename(ttf)} at {size}px, cap height {cap_h}px.",
        f"#define MATH_CAP_H {cap_h}",
        f"#define MATH_FONT_PX {size}",
        "",
        f"const uint8_t {name}Bitmaps[] PROGMEM = {{",
    ]
    for i in range(0, len(bitmaps), 12):
        chunk = ", ".join(f"0x{b:02X}" for b in bitmaps[i:i + 12])
        lines.append(f"  {chunk},")
    if not bitmaps:
        lines.append("  0x00,")
    lines.append("};")
    lines.append("")
    lines.append(f"const GFXglyph {name}Glyphs[] PROGMEM = {{")
    for bm_off, w, h, x_adv, xo, yo, ch in glyphs:
        lines.append(
            f"  {{ {bm_off:5d}, {w:3d}, {h:3d}, {x_adv:3d}, {xo:4d}, {yo:4d} }}, "
            f"// 0x{ord(ch):02X} '{ch}'"
        )
    lines.append("};")
    lines.append("")
    lines.append(f"const GFXfont {name} PROGMEM = {{")
    lines.append(f"  (uint8_t *){name}Bitmaps, (GFXglyph *){name}Glyphs,")
    lines.append(f"  0x{FIRST_CHAR:02X}, 0x{LAST_CHAR:02X}, {y_advance}")
    lines.append("};")
    lines.append("")
    approx = len(bitmaps) + len(glyphs) * 7
    lines.append(f"// Approx. {approx} bytes, cap height {cap_h}px")
    lines.append("")
    return "\n".join(lines), metrics, cap_h, size, ttf


def token_width(metrics: dict[str, dict], text: str) -> int:
    return sum(metrics[ch]["xAdv"] for ch in text)


def equation_width(metrics: dict[str, dict], a: str, op: str, b: str, rhs: str, gap: int = TOKEN_GAP) -> int:
    op_w = metrics["+"]["xAdv"] if op != "·" else metrics["+"]["xAdv"]
    return (
        token_width(metrics, a)
        + gap
        + op_w
        + gap
        + token_width(metrics, b)
        + gap
        + metrics["="]["xAdv"]
        + gap
        + token_width(metrics, rhs)
    )


def main() -> None:
    header, metrics, cap_h, size, ttf = generate()
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(header)

    samples = [
        ("3", "+", "4", "?"),
        ("3", "+", "4", "7"),
        ("10", "-", "6", "4"),
        ("12", "+", "8", "20"),
        ("45", "+", "32", "77"),
        ("50", "+", "50", "100"),
    ]
    print(
        f"Wrote {OUT_PATH} ({os.path.getsize(OUT_PATH)} bytes) "
        f"from {os.path.basename(ttf)} size={size}px cap_h={cap_h}"
    )
    if not (48 <= cap_h <= 56):
        print(f"WARNING: cap height {cap_h} outside 48-56")
    for a, op, b, rhs in samples:
        w = equation_width(metrics, a, op, b, rhs)
        flag = "OK" if w <= MAX_EQ_WIDTH else "FALLBACK"
        print(f"  {a} {op} {b} = {rhs}: {w}px {flag}")


if __name__ == "__main__":
    main()
