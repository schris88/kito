"""Render a 2x2 contact sheet of SPIEL_AUSWAHL and KATZENSPIEL at 320x172."""

from __future__ import annotations

import os
import re
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = "/opt/cursor/artifacts/game_preview.png"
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


def render_auswahl(font12: GfxFont, selected: int = 2) -> Image.Image:
    img = Image.new("RGB", (W, H), SCHWARZ)
    draw = ImageDraw.Draw(img)
    card_w, card_h, card_y = 100, 146, 13
    xs = (5, 110, 215)
    icon_cy = card_y + 46
    abc_base = card_y + 92
    label_base = card_y + 124
    fill_sel = (rgb(28, 58, 98), rgb(92, 58, 16), rgb(18, 72, 64))
    fill_dim = (rgb(10, 18, 32), rgb(28, 18, 8), rgb(8, 24, 22))
    accent_dim = (rgb(28, 78, 128), rgb(128, 78, 18), rgb(24, 96, 86))
    for i in range(3):
        sel = i == selected
        draw_card(draw, xs[i], card_y, card_w, card_h, accent_dim[i], fill_sel[i] if sel else fill_dim[i], sel)
    draw_book(draw, xs[0] + card_w // 2, icon_cy)
    draw_mathe_icon(img, draw, font12, xs[1] + card_w // 2, icon_cy)
    draw_cat_icon(draw, xs[2] + card_w // 2, icon_cy)
    abc_w = font12.advance("ABC")
    font12.draw(img, xs[0] + (card_w - abc_w) // 2, abc_base, "ABC", rgb(190, 225, 255) if selected == 0 else rgb(90, 120, 150))
    labels = ("Deutsch", "Mathe", "Spiel")
    for i, label in enumerate(labels):
        tw = font12.advance(label)
        if tw > card_w - 4:
            print(f"WARNING: label {label} width {tw} exceeds card")
        font12.draw(img, xs[i] + (card_w - tw) // 2, label_base, label, WEISS if i == selected else rgb(150, 154, 162))
    return img


def draw_cloud(draw, x, y, c):
    draw.ellipse((x - 8, y - 8, x + 8, y + 8), fill=c)
    draw.ellipse((x + 0, y - 13, x + 20, y + 7), fill=c)
    draw.ellipse((x + 14, y - 8, x + 30, y + 8), fill=c)
    fill_round_rect(draw, x - 4, y, 32, 8, 4, c)


def draw_sky(img: Image.Image):
    draw = ImageDraw.Draw(img)
    draw.rectangle((0, 0, 319, 57), fill=rgb(16, 28, 62))
    draw.rectangle((0, 58, 319, 101), fill=rgb(28, 52, 96))
    draw.rectangle((0, 102, 319, 145), fill=rgb(46, 82, 122))
    draw.ellipse((267, 17, 289, 39), fill=rgb(255, 236, 170))
    draw.ellipse((273, 16, 291, 34), fill=rgb(28, 52, 96))
    draw_cloud(draw, 48, 36, rgb(168, 196, 220))
    draw_cloud(draw, 168, 54, rgb(140, 172, 204))
    draw_cloud(draw, 250, 28, rgb(188, 210, 228))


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
    fill_round_rect(draw, x + 6, y + 7, 18, 9, 4, leib)
    draw.ellipse((x + 18, y + 5, x + 28, y + 15), fill=leib)
    draw.polygon([(x + 27, y + 10), (x + 34, y + 11), (x + 27, y + 13)], fill=schnabel)
    draw.point((x + 24, y + 9), fill=WEISS)
    draw.polygon([(x + 4, y + 10), (x + 8, y + 8), (x + 8, y + 13)], fill=leib)
    if wing_up:
        draw.polygon([(x + 8, y + 9), (x + 20, y + 9), (x + 13, y - 4)], fill=fluegel)
        draw.polygon([(x + 10, y + 9), (x + 18, y + 9), (x + 13, y - 1)], fill=rgb(190, 200, 220))
    else:
        draw.polygon([(x + 8, y + 12), (x + 20, y + 12), (x + 13, y + 22)], fill=fluegel)
        draw.polygon([(x + 10, y + 12), (x + 18, y + 12), (x + 13, y + 19)], fill=rgb(190, 200, 220))


def draw_hud(img: Image.Image, score: int, hi: int):
    draw = ImageDraw.Draw(img)
    draw.text((214, 6), f"HI {hi:05d}", fill=rgb(230, 236, 245))
    draw.text((268, 6), f"{score:05d}", fill=rgb(230, 236, 245))


def render_jump() -> Image.Image:
    img = Image.new("RGB", (W, H), SCHWARZ)
    draw_sky(img)
    draw = ImageDraw.Draw(img)
    draw_ground(draw, 18)
    draw_yarn(draw, 128, GROUND_Y - 11, 10, rgb(235, 70, 175))
    draw_bird(draw, 214, GROUND_Y - 32, True)
    draw_cat(draw, 28, GROUND_Y - 34 - 48, jump=True)
    draw_hud(img, 123, 456)
    return img


def render_run() -> Image.Image:
    img = Image.new("RGB", (W, H), SCHWARZ)
    draw_sky(img)
    draw = ImageDraw.Draw(img)
    draw_ground(draw, 8)
    draw_yarn(draw, 176, GROUND_Y - 14, 13, rgb(40, 210, 220))
    draw_bird(draw, 236, 26, False)
    draw_cat(draw, 28, GROUND_Y - 34, jump=False, frame=1)
    draw_hud(img, 78, 456)
    return img


def render_game_over(font12: GfxFont) -> Image.Image:
    img = Image.new("RGB", (W, H), SCHWARZ)
    draw_sky(img)
    draw = ImageDraw.Draw(img)
    draw_ground(draw, 4)
    draw_yarn(draw, 86, GROUND_Y - 11, 10, rgb(255, 120, 90))
    draw_cat(draw, 28, GROUND_Y - 34, jump=False, bonk=True)
    draw_hud(img, 214, 456)
    fill_round_rect(draw, 70, 48, 180, 78, 10, rgb(18, 22, 36), outline=rgb(255, 214, 90), width=2)
    tw = font12.advance("GAME OVER")
    font12.draw(img, 160 - tw // 2, 70, "GAME OVER", WEISS)
    draw.text((92, 82), "00214   HI 00456", fill=rgb(200, 214, 230))
    draw.ellipse((150, 98, 170, 118), fill=rgb(70, 210, 120))
    draw.polygon([(156, 102), (156, 114), (167, 108)], fill=WEISS)
    return img


def main() -> None:
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    font12 = GfxFont(SANS12, "FreeSansBold12pt7b")
    tiles = [
        render_auswahl(font12, selected=2),
        render_jump(),
        render_run(),
        render_game_over(font12),
    ]
    sheet = Image.new("RGB", (W * 2 + GAP, H * 2 + GAP), SHEET_BG)
    coords = [(0, 0), (W + GAP, 0), (0, H + GAP), (W + GAP, H + GAP)]
    for tile, (ox, oy) in zip(tiles, coords):
        sheet.paste(tile, (ox, oy))
    sheet.save(OUT_PATH)
    print(f"Saved {OUT_PATH}")
    print(f"Deutsch width: {font12.advance('Deutsch')} px")


if __name__ == "__main__":
    main()
