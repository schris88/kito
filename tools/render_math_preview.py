"""Render a 2x2 contact sheet of SPIEL_AUSWAHL and MATHESPIEL at 320x172."""

from __future__ import annotations

import os
import re
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = "/opt/cursor/artifacts/math_preview.png"
W, H = 320, 172
GAP = 10
SHEET_BG = (40, 40, 46)

MATH_FONT = os.path.join(ROOT, "fonts", "MathFont.h")
SANS12 = os.path.join(ROOT, "fonts", "FreeSansBold12pt7b.h")
SANS24 = os.path.join(ROOT, "fonts", "FreeSansBold24pt7b.h")

TOKEN_GAP = 6
MAX_EQ_W = 308
MATH_CAP_H = 51


def rgb565_to_rgb(c: int) -> tuple[int, int, int]:
    r = ((c >> 11) & 0x1F) * 255 // 31
    g = ((c >> 5) & 0x3F) * 255 // 63
    b = (c & 0x1F) * 255 // 31
    return r, g, b


def rgb(r: int, g: int, b: int) -> tuple[int, int, int]:
    return rgb565_to_rgb(((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3))


SCHWARZ = (0, 0, 0)
WEISS = (255, 255, 255)


class GfxFont:
    def __init__(self, path: str, name: str):
        text = open(path, encoding="utf-8").read()
        bm = re.search(rf"{name}Bitmaps\[\] PROGMEM = \{{([\s\S]*?)\}};", text).group(1)
        self.bitmap = bytes(int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]+)", bm))
        glyphs = []
        block = re.search(rf"{name}Glyphs\[\] PROGMEM = \{{([\s\S]*?)\}};", text).group(1)
        for m in re.finditer(
            r"\{\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(-?\d+),\s*(-?\d+)\s*\}",
            block,
        ):
            glyphs.append(tuple(int(v) for v in m.groups()))
        meta = re.search(
            rf"const GFXfont {name} PROGMEM = \{{[\s\S]*?0x([0-9A-Fa-f]+),\s*0x([0-9A-Fa-f]+)",
            text,
        )
        self.first = int(meta.group(1), 16)
        self.last = int(meta.group(2), 16)
        self.glyphs = glyphs

    def glyph(self, ch: str):
        code = ord(ch)
        if code < self.first or code > self.last:
            return None
        return self.glyphs[code - self.first]

    def advance(self, text: str) -> int:
        w = 0
        for ch in text:
            g = self.glyph(ch)
            if g:
                w += g[3]
        return w

    def draw(self, img: Image.Image, x: int, y: int, text: str, color: tuple[int, int, int]) -> int:
        px = img.load()
        for ch in text:
            g = self.glyph(ch)
            if not g:
                continue
            off, gw, gh, x_adv, xo, yo = g
            bit = 0
            for yy in range(gh):
                for xx in range(gw):
                    byte = self.bitmap[off + (bit >> 3)]
                    on = byte & (0x80 >> (bit & 7))
                    bit += 1
                    if not on:
                        continue
                    dx = x + xo + xx
                    dy = y + yo + yy
                    if 0 <= dx < img.size[0] and 0 <= dy < img.size[1]:
                        px[dx, dy] = color
            x += x_adv
        return x


def fill_round_rect(draw: ImageDraw.ImageDraw, x, y, w, h, r, fill, outline=None, width=1):
    draw.rounded_rectangle((x, y, x + w - 1, y + h - 1), radius=r, fill=fill, outline=outline, width=width)


def draw_bar(img: Image.Image, px: int = 48):
    draw = ImageDraw.Draw(img)
    draw.rectangle((0, 0, 319, 3), fill=rgb(36, 36, 44))
    if px > 0:
        col = rgb(70, 210, 110) if px >= 320 else rgb(255, 196, 40)
        draw.rectangle((0, 0, px - 1, 3), fill=col)


def draw_book(draw: ImageDraw.ImageDraw, cx: int, cy: int):
    fill_round_rect(draw, cx - 26, cy - 18, 52, 36, 5, rgb(45, 150, 245))
    fill_round_rect(draw, cx - 23, cy - 15, 21, 29, 2, WEISS)
    fill_round_rect(draw, cx + 2, cy - 15, 21, 29, 2, WEISS)
    draw.rectangle((cx - 1, cy - 16, cx, cy + 15), fill=rgb(25, 70, 130))
    for j in range(4):
        y = cy - 9 + j * 6
        draw.rectangle((cx - 19, y, cx - 7, y + 1), fill=rgb(120, 135, 155))
        draw.rectangle((cx + 6, y, cx + 18, y + 1), fill=rgb(120, 135, 155))
    draw.rectangle((cx + 9, cy - 15, cx + 12, cy + 6), fill=rgb(235, 65, 75))
    draw.polygon([(cx + 9, cy + 7), (cx + 13, cy + 7), (cx + 11, cy + 12)], fill=rgb(235, 65, 75))


def draw_mathe_icon(img: Image.Image, draw: ImageDraw.ImageDraw, font12: GfxFont, cx: int, cy: int):
    fill_round_rect(draw, cx - 26, cy - 20, 52, 40, 8, rgb(245, 145, 25), outline=rgb(255, 210, 110), width=1)
    tw = font12.advance("1+2")
    font12.draw(img, cx - tw // 2, cy + 6, "1+2", WEISS)


def draw_pill(img: Image.Image, font12: GfxFont, cx: int, cy: int, text: str, bg, fg):
    draw = ImageDraw.Draw(img)
    tw = font12.advance(text)
    pw = tw + 16
    ph = 18
    fill_round_rect(draw, cx - pw // 2, cy - ph // 2, pw, ph, 8, bg)
    font12.draw(img, cx - tw // 2, cy + 5, text, fg)


def render_auswahl(font12: GfxFont) -> Image.Image:
    img = Image.new("RGB", (W, H), SCHWARZ)
    draw = ImageDraw.Draw(img)
    card_w, card_h, card_y = 142, 148, 12
    left_x, right_x = 12, 166
    blau = rgb(45, 150, 245)
    orange = rgb(245, 145, 25)
    gruen = rgb(70, 210, 110)

    fill_round_rect(draw, left_x, card_y, card_w, card_h, 14, rgb(16, 28, 48), outline=blau, width=2)
    fill_round_rect(draw, right_x, card_y, card_w, card_h, 14, rgb(42, 28, 12), outline=orange, width=2)

    draw_book(draw, left_x + card_w // 2, card_y + 40)
    abc_w = font12.advance("ABC")
    font12.draw(img, left_x + (card_w - abc_w) // 2, card_y + 78, "ABC", rgb(170, 215, 255))
    draw_mathe_icon(img, draw, font12, right_x + card_w // 2, card_y + 48)

    lesen_w = font12.advance("Lesen")
    mathe_w = font12.advance("Mathe")
    font12.draw(img, left_x + (card_w - lesen_w) // 2, card_y + 108, "Lesen", WEISS)
    font12.draw(img, right_x + (card_w - mathe_w) // 2, card_y + 108, "Mathe", WEISS)

    draw_pill(img, font12, left_x + card_w // 2, card_y + card_h - 18, "kurz", blau, WEISS)
    draw_pill(img, font12, right_x + card_w // 2, card_y + card_h - 18, "lang", gruen, rgb(12, 28, 16))
    return img


def eq_width(font: GfxFont, a: str, op: str, b: str, rhs: str) -> int:
    op_w = font.advance("+") if op == "·" else font.advance(op)
    return (
        font.advance(a) + TOKEN_GAP + op_w + TOKEN_GAP + font.advance(b)
        + TOKEN_GAP + font.advance("=") + TOKEN_GAP + font.advance(rhs)
    )


def render_equation(math_font: GfxFont, fallback: GfxFont, a: str, op: str, b: str, rhs: str, revealed: bool) -> Image.Image:
    img = Image.new("RGB", (W, H), SCHWARZ)
    draw_bar(img, 56)
    font = math_font
    cap_h = MATH_CAP_H
    total_w = eq_width(font, a, op, b, rhs)
    if total_w > MAX_EQ_W:
        font = fallback
        cap_h = 35
        total_w = eq_width(font, a, op, b, rhs)

    if revealed:
        c_a = c_op = c_b = c_eq = c_r = rgb(70, 220, 120)
    else:
        c_a = rgb(80, 185, 255)
        c_op = rgb(255, 214, 90)
        c_b = rgb(255, 120, 110)
        c_eq = rgb(190, 190, 200)
        c_r = rgb(130, 130, 140)

    base_y = (H + cap_h) // 2
    x = max(4, (W - total_w) // 2)
    font.draw(img, x, base_y, a, c_a)
    x += font.advance(a) + TOKEN_GAP
    op_w = font.advance("+") if op == "·" else font.advance(op)
    if op == "·":
        r = max(3, cap_h // 12)
        ImageDraw.Draw(img).ellipse(
            (x + op_w // 2 - r, base_y - cap_h // 2 - r, x + op_w // 2 + r, base_y - cap_h // 2 + r),
            fill=c_op,
        )
    else:
        font.draw(img, x, base_y, op, c_op)
    x += op_w + TOKEN_GAP
    font.draw(img, x, base_y, b, c_b)
    x += font.advance(b) + TOKEN_GAP
    font.draw(img, x, base_y, "=", c_eq)
    x += font.advance("=") + TOKEN_GAP
    font.draw(img, x, base_y, rhs, c_r)

    # Clip check: any non-black pixel on the outer 1px border except the bar.
    px = img.load()
    clipped = False
    for yy in range(4, H):
        if px[0, yy] != SCHWARZ or px[W - 1, yy] != SCHWARZ:
            clipped = True
    if clipped:
        print(f"WARNING: horizontal clip in {a} {op} {b} = {rhs}")
    if total_w > MAX_EQ_W:
        print(f"WARNING: equation still wider than {MAX_EQ_W}: {total_w}")
    print(f"  {a} {op} {b} = {rhs}: width {total_w}px, font={'MathFont' if font is math_font else 'FreeSansBold24'}")
    return img


def main() -> None:
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    math_font = GfxFont(MATH_FONT, "MathFont")
    font12 = GfxFont(SANS12, "FreeSansBold12pt7b")
    font24 = GfxFont(SANS24, "FreeSansBold24pt7b")

    tiles = [
        render_auswahl(font12),
        render_equation(math_font, font24, "3", "+", "4", "?", False),
        render_equation(math_font, font24, "3", "+", "4", "7", True),
        render_equation(math_font, font24, "10", "-", "6", "4", True),
    ]
    sheet = Image.new("RGB", (W * 2 + GAP, H * 2 + GAP), SHEET_BG)
    coords = [(0, 0), (W + GAP, 0), (0, H + GAP), (W + GAP, H + GAP)]
    for tile, (ox, oy) in zip(tiles, coords):
        sheet.paste(tile, (ox, oy))
    sheet.save(OUT_PATH)
    print(f"Saved {OUT_PATH}")


if __name__ == "__main__":
    main()
