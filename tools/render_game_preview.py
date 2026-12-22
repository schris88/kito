"""Render a 2x2 contact sheet of SPIEL_AUSWAHL and KATZENSPIEL at 320x172."""

from __future__ import annotations

import math
import os
import re
import sys
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = (
    sys.argv[1]
    if len(sys.argv) > 1
    else r"C:\Users\chris\.gemini\antigravity\brain\0e51596a-80b8-40fd-8c74-3b3a9de1cca1\scratch\kito_game_preview.png"
)
W, H = 320, 172
GAP = 10
SHEET_BG = (40, 40, 46)
SANS12 = os.path.join(ROOT, "fonts", "FreeSansBold12pt7b.h")
GROUND_Y = 146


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


def draw_cat_icon(draw: ImageDraw.ImageDraw, cx: int, cy: int):
    fell = rgb(255, 168, 72)
    dunkel = rgb(214, 112, 36)
    rosa = rgb(255, 140, 150)
    draw.line((cx - 18, cy + 6, cx - 26, cy - 2), fill=dunkel, width=2)
    draw.ellipse((cx - 29, cy - 6, cx - 23, cy), fill=fell)
    fill_round_rect(draw, cx - 16, cy - 4, 24, 18, 7, fell)
    draw.ellipse((cx - 1, cy - 13, cx + 21, cy + 9), fill=fell)
    draw.polygon([(cx + 1, cy - 8), (cx + 6, cy - 20), (cx + 10, cy - 8)], fill=fell)
    draw.polygon([(cx + 12, cy - 8), (cx + 18, cy - 20), (cx + 20, cy - 7)], fill=fell)
    draw.polygon([(cx + 4, cy - 9), (cx + 6, cy - 16), (cx + 8, cy - 9)], fill=rosa)
    draw.polygon([(cx + 14, cy - 9), (cx + 17, cy - 16), (cx + 18, cy - 8)], fill=rosa)
    draw.ellipse((cx + 4, cy - 5, cx + 8, cy - 1), fill=WEISS)
    draw.ellipse((cx + 12, cy - 5, cx + 16, cy - 1), fill=WEISS)
    draw.ellipse((cx + 5, cy - 4, cx + 7, cy - 2), fill=rgb(40, 36, 48))
    draw.ellipse((cx + 13, cy - 4, cx + 15, cy - 2), fill=rgb(40, 36, 48))
    draw.ellipse((cx + 9, cy + 1, cx + 11, cy + 3), fill=rosa)
    fill_round_rect(draw, cx - 12, cy + 12, 6, 8, 2, dunkel)
    fill_round_rect(draw, cx + 2, cy + 12, 6, 8, 2, dunkel)


def draw_card(draw, x, y, w, h, accent, fill, selected: bool):
    if selected:
        draw.rounded_rectangle((x - 3, y - 3, x + w + 2, y + h + 2), radius=16, outline=rgb(255, 214, 90), width=1)
        draw.rounded_rectangle((x - 2, y - 2, x + w + 1, y + h + 1), radius=15, outline=WEISS, width=1)
        fill_round_rect(draw, x, y, w, h, 14, fill, outline=WEISS, width=1)
        draw.rounded_rectangle((x + 1, y + 1, x + w - 2, y + h - 2), radius=13, outline=rgb(255, 230, 140), width=1)
        draw.rounded_rectangle((x + 2, y + 2, x + w - 3, y + h - 3), radius=12, outline=WEISS, width=1)
    else:
        fill_round_rect(draw, x, y, w, h, 14, fill, outline=accent, width=1)


def draw_silbenbogen(draw, x1: int, x2: int, top_y: int, depth: int, col, radius: int = 2):
    span = x2 - x1
    if span <= 4:
        return
    for x in range(x1, x2 + 1):
        t = (x - x1) / span
        y = top_y + round(depth * math.sin(math.pi * t))
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=col)


def draw_mathe_symbols(draw, cx: int, cy: int, bright: bool):
    tile = rgb(245, 145, 25) if bright else rgb(148, 86, 18)
    rim = rgb(255, 214, 118) if bright else rgb(175, 110, 42)
    ink = WEISS if bright else rgb(195, 195, 200)
    fill_round_rect(draw, cx - 32, cy - 28, 64, 56, 10, tile, outline=rim, width=1)
    fill_round_rect(draw, cx - 17, cy - 21, 5, 19, 2, ink)
    fill_round_rect(draw, cx - 24, cy - 14, 19, 5, 2, ink)
    fill_round_rect(draw, cx + 6, cy - 14, 19, 5, 2, ink)
    fill_round_rect(draw, cx - 13, cy + 7, 26, 5, 2, ink)
    fill_round_rect(draw, cx - 13, cy + 16, 26, 5, 2, ink)


def render_auswahl(selected: int = 2) -> Image.Image:
    img = Image.new("RGB", (W, H), SCHWARZ)
    draw = ImageDraw.Draw(img)
    card_w, card_h, card_y = 100, 146, 13
    xs = (5, 110, 215)
    fill_sel = (rgb(28, 58, 98), rgb(92, 58, 16), rgb(18, 72, 64))
    fill_dim = (rgb(10, 18, 32), rgb(28, 18, 8), rgb(8, 24, 22))
    accent_dim = (rgb(28, 78, 128), rgb(128, 78, 18), rgb(24, 96, 86))
    for i in range(3):
        sel = i == selected
        draw_card(draw, xs[i], card_y, card_w, card_h, accent_dim[i], fill_sel[i] if sel else fill_dim[i], sel)
    # Card 0: Book + Silbenboegen (no text)
    cx0 = xs[0] + card_w // 2
    draw_book(draw, cx0, 70)
    draw_silbenbogen(draw, cx0 - 28, cx0 - 3, 102, 10, rgb(80, 185, 255) if selected == 0 else rgb(45, 95, 145), 2)
    draw_silbenbogen(draw, cx0 + 3, cx0 + 28, 102, 10, rgb(255, 105, 105) if selected == 0 else rgb(140, 58, 58), 2)
    # Card 1: Math symbols + / - / = (no text)
    draw_mathe_symbols(draw, xs[1] + card_w // 2, 82, selected == 1)
    # Card 2: Cat over yarn ball (no text)
    cx2 = xs[2] + card_w // 2
    sel2 = selected == 2
    draw_cat_icon(draw, cx2 - 6, 70)
    fill_round_rect(draw, cx2 - 32, 112, 64, 5, 2, rgb(132, 212, 110) if sel2 else rgb(56, 102, 60))
    wolle = rgb(245, 78, 180) if sel2 else rgb(130, 56, 102)
    wolle_d = rgb(155, 38, 110) if sel2 else rgb(80, 32, 62)
    draw.ellipse((cx2 + 9, 94, cx2 + 27, 112), fill=wolle)
    draw.ellipse((cx2 + 12, 97, cx2 + 24, 109), outline=wolle_d)
    draw.line((cx2 + 11, 101, cx2 + 24, 105), fill=wolle_d)
    draw.line((cx2 + 26, 105, cx2 + 31, 108), fill=wolle)
    # Small gold pointer triangle under selected card icon
    px = xs[selected] + card_w // 2
    py = card_y + card_h - 12
    draw.polygon([(px - 7, py + 4), (px + 7, py + 4), (px, py - 4)], fill=rgb(255, 214, 90))
    return img


def draw_cloud(draw, x, y, c):
    draw.ellipse((x - 8, y - 8, x + 8, y + 8), fill=c)
    draw.ellipse((x + 0, y - 13, x + 20, y + 7), fill=c)
    draw.ellipse((x + 14, y - 8, x + 30, y + 8), fill=c)
    fill_round_rect(draw, x - 4, y, 32, 8, 4, c)


def draw_sky(img: Image.Image, night: bool = False):
    draw = ImageDraw.Draw(img)
    if night:
        top = rgb(16, 28, 62)
        draw.rectangle((0, 0, 319, 57), fill=top)
        draw.rectangle((0, 58, 319, 101), fill=rgb(28, 52, 96))
        draw.rectangle((0, 102, 319, 145), fill=rgb(46, 82, 122))
        for sx, sy in ((26, 18), (74, 40), (118, 22), (162, 34), (198, 16), (232, 44), (304, 52), (145, 68)):
            draw.point((sx, sy), fill=rgb(240, 245, 255))
        draw.ellipse((267, 17, 289, 39), fill=rgb(255, 236, 170))
        draw.ellipse((274, 15, 292, 33), fill=top)
        draw_cloud(draw, 48, 36, rgb(168, 196, 220))
        draw_cloud(draw, 168, 54, rgb(140, 172, 204))
        draw_cloud(draw, 250, 28, rgb(188, 210, 228))
    else:
        draw.rectangle((0, 0, 319, 57), fill=rgb(68, 152, 224))
        draw.rectangle((0, 58, 319, 101), fill=rgb(104, 182, 238))
        draw.rectangle((0, 102, 319, 145), fill=rgb(154, 212, 246))
        for k in range(8):
            a = k * 0.785398
            draw.line(
                (278 + round(math.cos(a) * 14), 28 + round(math.sin(a) * 14),
                 278 + round(math.cos(a) * 18), 28 + round(math.sin(a) * 18)),
                fill=rgb(255, 224, 105),
            )
        draw.ellipse((267, 17, 289, 39), fill=rgb(255, 234, 100))
        draw_cloud(draw, 48, 36, rgb(246, 250, 255))
        draw_cloud(draw, 168, 54, rgb(220, 238, 252))
        draw_cloud(draw, 250, 28, WEISS)


def draw_ground(draw, scroll: int = 12):
    draw.rectangle((0, GROUND_Y, 319, 171), fill=rgb(54, 92, 62))
    draw.line((0, GROUND_Y, 319, GROUND_Y), fill=rgb(168, 214, 120))
    draw.line((0, GROUND_Y + 1, 319, GROUND_Y + 1), fill=rgb(92, 140, 78))
    off = scroll % 28
    for x in range(-off, 328, 28):
        draw.rectangle((x + 4, GROUND_Y + 8, x + 6, GROUND_Y + 9), fill=rgb(120, 96, 62))
        draw.rectangle((x + 16, GROUND_Y + 14, x + 17, GROUND_Y + 15), fill=rgb(86, 70, 48))
        draw.line((x + 22, GROUND_Y + 5, x + 22, GROUND_Y + 9), fill=rgb(120, 186, 90))


def draw_cat(draw, x, y, jump=False, bonk=False, frame=0):
    fell = rgb(255, 168, 72)
    fell_d = rgb(214, 112, 36)
    bauch = rgb(255, 214, 150)
    rosa = rgb(255, 140, 150)
    auge = rgb(40, 36, 48)
    bart = rgb(255, 236, 210)
    body_y = y + 6 if jump else y + 10
    body_h = 14 if jump else 16
    draw.line((x + 3, body_y + 8, x - 6, body_y + (-2 if jump else 1)), fill=fell_d, width=2)
    draw.ellipse((x - 10, body_y + (-4 if jump else -1), x - 4, body_y + (2 if jump else 5)), fill=fell)
    fill_round_rect(draw, x + 4, body_y, 22, body_h, 7, fell)
    fill_round_rect(draw, x + 9, body_y + 6, 12, 8, 3, bauch)
    hx = x + 24
    hy = y + 8 if jump else y + 10
    draw.ellipse((hx - 10, hy - 10, hx + 10, hy + 10), fill=fell)
    draw.polygon([(hx - 9, hy - 4), (hx - 4, hy - 16), (hx - 1, hy - 5)], fill=fell)
    draw.polygon([(hx + 1, hy - 5), (hx + 7, hy - 16), (hx + 9, hy - 3)], fill=fell)
    draw.polygon([(hx - 7, hy - 5), (hx - 4, hy - 13), (hx - 2, hy - 5)], fill=rosa)
    draw.polygon([(hx + 3, hy - 5), (hx + 6, hy - 13), (hx + 8, hy - 4)], fill=rosa)
    if bonk:
        draw.line((hx - 6, hy - 3, hx - 2, hy + 1), fill=auge, width=2)
        draw.line((hx - 6, hy + 1, hx - 2, hy - 3), fill=auge, width=2)
        draw.line((hx + 2, hy - 3, hx + 6, hy + 1), fill=auge, width=2)
        draw.line((hx + 2, hy + 1, hx + 6, hy - 3), fill=auge, width=2)
    else:
        draw.ellipse((hx - 7, hy - 4, hx - 1, hy + 2), fill=WEISS)
        draw.ellipse((hx + 1, hy - 4, hx + 7, hy + 2), fill=WEISS)
        draw.ellipse((hx - 4, hy - 2, hx - 2, hy), fill=auge)
        draw.ellipse((hx + 4, hy - 2, hx + 6, hy), fill=auge)
    draw.polygon([(hx - 1, hy + 3), (hx + 2, hy + 3), (hx, hy + 5)], fill=rosa)
    draw.line((hx - 9, hy + 2, hx - 16, hy + 1), fill=bart)
    draw.line((hx - 9, hy + 4, hx - 16, hy + 6), fill=bart)
    draw.line((hx + 9, hy + 2, hx + 16, hy + 1), fill=bart)
    draw.line((hx + 9, hy + 4, hx + 16, hy + 6), fill=bart)
    fuss_y = y + (28 if jump else 34)
    if jump:
        fill_round_rect(draw, x + 8, fuss_y - 7, 7, 5, 2, fell_d)
        fill_round_rect(draw, x + 18, fuss_y - 8, 7, 5, 2, fell_d)
    elif frame == 0:
        fill_round_rect(draw, x + 7, fuss_y - 9, 6, 9, 2, fell_d)
        fill_round_rect(draw, x + 20, fuss_y - 7, 6, 7, 2, fell_d)
    else:
        fill_round_rect(draw, x + 8, fuss_y - 7, 6, 7, 2, fell_d)
        fill_round_rect(draw, x + 19, fuss_y - 9, 6, 9, 2, fell_d)


def draw_yarn(draw, x, y, r, col):
    dunkel = rgb(max(0, col[0] - 50), max(0, col[1] - 40), max(0, col[2] - 40))
    draw.ellipse((x - r, y - r, x + r, y + r), fill=col)
    draw.ellipse((x - r + 2, y - r + 2, x + r - 2, y + r - 2), outline=dunkel)
    draw.ellipse((x - r // 2, y - r // 2, x + r // 2, y + r // 2), outline=dunkel)
    draw.line((x - r + 2, y - 1, x + r - 3, y + 2), fill=dunkel)
    draw.line((x - 2, y - r + 2, x + 3, y + r - 3), fill=dunkel)
    draw.line((x + r - 1, y + 1, x + r + 7, y + 4), fill=col)
    draw.point((x + r + 8, y + 5), fill=col)


def draw_bird(draw, x, y, wing_up=True):
    leib = rgb(58, 66, 86)
    fluegel = rgb(150, 164, 190)
    schnabel = rgb(255, 186, 60)
    # Bird faces LEFT toward the cat
    fill_round_rect(draw, x + 11, y + 7, 18, 9, 4, leib)
    draw.ellipse((x + 6, y + 5, x + 16, y + 15), fill=leib)
    draw.polygon([(x + 7, y + 10), (x, y + 11), (x + 7, y + 13)], fill=schnabel)
    draw.point((x + 10, y + 9), fill=WEISS)
    draw.polygon([(x + 32, y + 10), (x + 27, y + 8), (x + 27, y + 13)], fill=leib)
    if wing_up:
        draw.polygon([(x + 14, y + 9), (x + 26, y + 9), (x + 21, y - 4)], fill=fluegel)
        draw.polygon([(x + 16, y + 9), (x + 24, y + 9), (x + 21, y - 1)], fill=rgb(190, 200, 220))
    else:
        draw.polygon([(x + 14, y + 12), (x + 26, y + 12), (x + 21, y + 22)], fill=fluegel)
        draw.polygon([(x + 16, y + 12), (x + 24, y + 12), (x + 21, y + 19)], fill=rgb(190, 200, 220))


def draw_hud(img: Image.Image, score: int, hi: int, night: bool = False):
    draw = ImageDraw.Draw(img)
    col = rgb(230, 236, 245) if night else rgb(24, 38, 58)
    draw.text((210, 6), f"HI {hi:05d}", fill=col)
    draw.text((270, 6), f"{score:05d}", fill=col)


def render_jump() -> Image.Image:
    img = Image.new("RGB", (W, H), SCHWARZ)
    draw_sky(img, night=False)
    draw = ImageDraw.Draw(img)
    draw_ground(draw, 18)
    draw_yarn(draw, 128, GROUND_Y - 11, 10, rgb(235, 70, 175))
    draw_bird(draw, 214, GROUND_Y - 32, True)
    draw_cat(draw, 28, GROUND_Y - 34 - 50, jump=True)
    draw_hud(img, 123, 456, night=False)
    return img


def render_run() -> Image.Image:
    img = Image.new("RGB", (W, H), SCHWARZ)
    draw_sky(img, night=True)
    draw = ImageDraw.Draw(img)
    draw_ground(draw, 8)
    draw_yarn(draw, 162, GROUND_Y - 10, 9, rgb(40, 210, 220))
    draw_yarn(draw, 178, GROUND_Y - 10, 9, rgb(255, 120, 90))
    draw_bird(draw, 232, 62, False)
    draw_cat(draw, 28, GROUND_Y - 34, jump=False, frame=1)
    draw_hud(img, 750, 812, night=True)
    return img


def render_game_over() -> Image.Image:
    img = Image.new("RGB", (W, H), SCHWARZ)
    draw_sky(img, night=False)
    draw = ImageDraw.Draw(img)
    draw_ground(draw, 4)
    draw_yarn(draw, 86, GROUND_Y - 11, 10, rgb(255, 120, 90))
    draw_cat(draw, 28, GROUND_Y - 34, jump=False, bonk=True)
    draw_hud(img, 214, 456, night=False)
    fill_round_rect(draw, 74, 42, 172, 88, 12, rgb(18, 22, 36), outline=rgb(255, 214, 90), width=2)
    gold = rgb(255, 214, 72)
    draw.rectangle((148, 60, 172, 65), fill=gold)
    draw.polygon([(148, 60), (146, 51), (154, 58)], fill=gold)
    draw.polygon([(155, 60), (160, 49), (165, 60)], fill=gold)
    draw.polygon([(166, 58), (174, 51), (172, 60)], fill=gold)
    draw.text((112, 72), "00214   HI 00456", fill=rgb(220, 232, 245))
    draw.ellipse((145, 89, 175, 119), fill=rgb(64, 208, 118), outline=WEISS, width=1)
    draw.polygon([(155, 96), (155, 112), (169, 104)], fill=WEISS)
    return img


def main() -> None:
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    tiles = [
        render_auswahl(selected=2),
        render_jump(),
        render_run(),
        render_game_over(),
    ]
    sheet = Image.new("RGB", (W * 2 + GAP, H * 2 + GAP), SHEET_BG)
    coords = [(0, 0), (W + GAP, 0), (0, H + GAP), (W + GAP, H + GAP)]
    for tile, (ox, oy) in zip(tiles, coords):
        sheet.paste(tile, (ox, oy))
    sheet.save(OUT_PATH)
    print(f"Saved {OUT_PATH}")


if __name__ == "__main__":
    main()
