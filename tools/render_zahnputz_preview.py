#!/usr/bin/env python3
"""Zahnputz and 10-minute edge-timer previews with the panel corner mask."""

from __future__ import annotations

import math
import os
import sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "docs", "zahnputz_preview.png")
TIMER_OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "docs", "timer_edge_preview.png")
W, H = 320, 172
SCALE = 2
GAP = 14
BG = (8, 16, 28)
SHEET = (18, 18, 22)
GLASS_R = 23
CX = 160
EDGE_N = 900
EDGE_R = 19.0
EDGE_ARC = math.pi * EDGE_R / 2.0
EDGE_TOP_R = 136.0
EDGE_SIDE = 125.0
EDGE_BOTTOM = 273.0
EDGE_TOP_L = 137.0
EDGE_LEN = EDGE_TOP_R + EDGE_ARC + EDGE_SIDE + EDGE_ARC + EDGE_BOTTOM + EDGE_ARC + EDGE_SIDE + EDGE_ARC + EDGE_TOP_L


def font(size):
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.isfile(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def edge_point(d):
    if d < 0:
        d = 0
    if d > EDGE_LEN:
        d = EDGE_LEN

    def arc(cx, cy, a0, sweep, u):
        a = a0 + sweep * u
        return round(cx + math.cos(a) * EDGE_R), round(cy + math.sin(a) * EDGE_R)

    if d < EDGE_TOP_R:
        return round(160.0 + d), 4
    d -= EDGE_TOP_R
    if d < EDGE_ARC:
        return arc(296, 23, -math.pi / 2, math.pi / 2, d / EDGE_ARC)
    d -= EDGE_ARC
    if d < EDGE_SIDE:
        return 316, round(23.0 + d)
    d -= EDGE_SIDE
    if d < EDGE_ARC:
        return arc(296, 148, 0.0, math.pi / 2, d / EDGE_ARC)
    d -= EDGE_ARC
    if d < EDGE_BOTTOM:
        return round(296.0 - d), 168
    d -= EDGE_BOTTOM
    if d < EDGE_ARC:
        return arc(23, 148, math.pi / 2, math.pi / 2, d / EDGE_ARC)
    d -= EDGE_ARC
    if d < EDGE_SIDE:
        return 4, round(148.0 - d)
    d -= EDGE_SIDE
    if d < EDGE_ARC:
        return arc(23, 23, math.pi, math.pi / 2, d / EDGE_ARC)
    d -= EDGE_ARC
    return round(23.0 + d), 4


def edge_steps(fraction):
    if fraction >= 1:
        return EDGE_N
    if fraction <= 0:
        return 0
    return int(round(fraction * EDGE_N))


def draw_edge(draw, fraction, col, shrink):
    n = edge_steps(fraction)
    start = EDGE_N - n if shrink else 0
    end = EDGE_N if shrink else n
    track = (28, 34, 46)
    for i in range(EDGE_N):
        d = (i + 0.5) * EDGE_LEN / EDGE_N
        x, y = edge_point(d)
        on = start <= i < end
        draw.ellipse((x - 2, y - 2, x + 2, y + 2), fill=col if on else track)


def mask_corners(img):
    px = img.load()
    w, h = img.size
    r = GLASS_R
    for y in range(h):
        for x in range(w):
            if (x < r or x >= w - r) and (y < r or y >= h - r):
                cx = r if x < r else w - 1 - r
                cy = r if y < r else h - 1 - r
                if (x - cx) ** 2 + (y - cy) ** 2 > r * r:
                    px[x, y] = (0, 0, 0)
    return img


N_TEETH = 8
TW = 10
TGAP = 1


def tooth_left():
    row_w = N_TEETH * TW + (N_TEETH - 1) * TGAP
    return CX - row_w // 2


def front(draw, x, y, w, h, aktiv):
    fill = (120, 220, 255) if aktiv else (236, 242, 248)
    edge = (230, 250, 255) if aktiv else (176, 192, 208)
    draw.rounded_rectangle((x, y, x + w - 1, y + h - 1), 3, fill=fill, outline=edge)


def kau(draw, x, y, w, h, aktiv):
    fill = (90, 210, 255) if aktiv else (214, 226, 236)
    edge = (230, 250, 255) if aktiv else (160, 180, 198)
    groove = (40, 120, 160) if aktiv else (176, 192, 208)
    draw.rounded_rectangle((x, y, x + w - 1, y + h - 1), 2, fill=fill, outline=edge)
    draw.line((x + 2, y + h // 2, x + w - 3, y + h // 2), fill=groove)


def gebiss(draw, schritt, fertig=False):
    offen = fertig or schritt < 0 or schritt < 4
    oben = fertig or schritt in (0, 2, 4)
    unten = fertig or schritt in (1, 3, 5)
    left = tooth_left()
    if offen:
        draw.rounded_rectangle((100, 30, 219, 151), 28, fill=(232, 112, 128))
        draw.rounded_rectangle((112, 40, 207, 141), 22, fill=(78, 28, 46))
        draw.rounded_rectangle((116, 42, 203, 59), 8, fill=(236, 108, 126))
        draw.rounded_rectangle((116, 122, 203, 137), 8, fill=(236, 108, 126))
        for i in range(N_TEETH):
            x = left + i * (TW + TGAP)
            front(draw, x, 48, TW, 12, oben)
            kau(draw, x - 1, 58, TW + 2, 16, oben)
            kau(draw, x - 1, 100, TW + 2, 16, unten)
            front(draw, x, 114, TW, 12, unten)
    else:
        draw.rounded_rectangle((100, 40, 219, 143), 28, fill=(232, 112, 128))
        draw.rounded_rectangle((112, 50, 207, 133), 22, fill=(78, 28, 46))
        draw.rounded_rectangle((116, 52, 203, 71), 8, fill=(236, 108, 126))
        draw.rounded_rectangle((116, 112, 203, 127), 8, fill=(236, 108, 126))
        for i in range(N_TEETH):
            x = left + i * (TW + TGAP)
            front(draw, x, 64, TW, 26, oben)
            front(draw, x, 90, TW, 26, unten)


def brush_head(draw, x, y, quer):
    borste = (170, 226, 255)
    if quer:
        draw.rounded_rectangle((x, y, x + 27, y + 13), 3, fill=(255, 255, 255))
        for dx in (4, 12, 20):
            draw.rectangle((x + dx, y + 3, x + dx + 3, y + 10), fill=borste)
    else:
        draw.rounded_rectangle((x, y, x + 15, y + 21), 3, fill=(255, 255, 255))
        for dy in (4, 10, 16):
            draw.rectangle((x + 3, y + dy, x + 12, y + dy + 2), fill=borste)


def brush(draw, schritt, wobble=0):
    if schritt < 0:
        schritt = 0
    w = wobble
    griff = (64, 176, 255)
    if schritt == 0:
        draw.rounded_rectangle((74 + w, 64, 113 + w, 69), 2, fill=griff)
        brush_head(draw, 112 + w, 60, True)
    elif schritt == 1:
        draw.rounded_rectangle((74 + w, 106, 113 + w, 111), 2, fill=griff)
        brush_head(draw, 112 + w, 102, True)
    elif schritt == 2:
        draw.rounded_rectangle((156 + w, 84, 161 + w, 113), 2, fill=griff)
        brush_head(draw, 148 + w, 74, False)
    elif schritt == 3:
        draw.rounded_rectangle((156 + w, 60, 161 + w, 89), 2, fill=griff)
        brush_head(draw, 148 + w, 88, False)
    elif schritt == 4:
        draw.rounded_rectangle((196 + w, 74, 241 + w, 79), 2, fill=griff)
        brush_head(draw, 168 + w, 66, True)
    else:
        draw.rounded_rectangle((196 + w, 102, 241 + w, 107), 2, fill=griff)
        brush_head(draw, 168 + w, 94, True)


def tile_zahn(kind):
    if kind == "cheer":
        gif = Image.open(os.path.join(ROOT, "assets", "gif", "cheer_stars.gif"))
        gif.seek(min(8, gif.n_frames - 1))
        return mask_corners(gif.convert("RGB"))
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    states = {
        "start": (1.0, 0, True, 0),
        "kau_oben": (165 / 180, 0, True, 2),
        "kau_unten": (135 / 180, 1, True, -2),
        "innen_oben": (105 / 180, 2, True, 1),
        "aussen_unten": (15 / 180, 5, True, -1),
    }
    frac, schritt, mit_buerste, wobble = states[kind]
    draw_edge(d, frac, (70, 210, 255), True)
    gebiss(d, schritt, False)
    if mit_buerste:
        brush(d, schritt, wobble)
    return mask_corners(img)


def tile_timer(fraction, label):
    img = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(img)
    col = (70, 210, 110) if fraction >= 1 else (255, 196, 40)
    draw_edge(d, fraction, col, False)
    fnt = font(18)
    text = label
    tw = d.textlength(text, font=fnt)
    d.text(((W - tw) / 2, 74), text, fill=(255, 255, 255), font=fnt)
    return mask_corners(img)


def sheet(tiles, titles, path):
    tw, th = W * SCALE, H * SCALE
    label_h = 26
    img = Image.new("RGB", (GAP + len(tiles) * (tw + GAP), GAP + label_h + th + GAP), SHEET)
    d = ImageDraw.Draw(img)
    lab = font(16)
    for i, (tile, title) in enumerate(zip(tiles, titles)):
        x = GAP + i * (tw + GAP)
        d.text((x, 6), title, fill=(230, 234, 240), font=lab)
        img.paste(tile.resize((tw, th), Image.Resampling.NEAREST), (x, GAP + label_h))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    img.save(path)
    print("wrote", path, img.size)


def panel_sheet(tiles, titles, path):
    # Native panel pixels are 172x320. Rotate the landscape canvas so the
    # physical glass and its cut-off corners are shown in panel orientation.
    panels = [t.rotate(90, expand=True) for t in tiles]
    tw, th = 172 * SCALE, 320 * SCALE
    label_h = 26
    img = Image.new("RGB", (GAP + len(panels) * (tw + GAP), GAP + label_h + th + GAP), SHEET)
    d = ImageDraw.Draw(img)
    lab = font(16)
    for i, (panel, title) in enumerate(zip(panels, titles)):
        x = GAP + i * (tw + GAP)
        d.text((x, 6), title, fill=(230, 234, 240), font=lab)
        img.paste(panel.resize((tw, th), Image.Resampling.NEAREST), (x, GAP + label_h))
    img.save(path)
    print("wrote", path, img.size)


def bar_inside_glass(tile):
    px = tile.load()
    w, h = tile.size
    r = GLASS_R
    bad = 0
    for y in range(h):
        for x in range(w):
            col = px[x, y]
            if col in (BG, (0, 0, 0), (28, 34, 46)):
                continue
            # Colored stroke must survive the corner mask.
            if (x < r or x >= w - r) and (y < r or y >= h - r):
                cx = r if x < r else w - 1 - r
                cy = r if y < r else h - 1 - r
                if (x - cx) ** 2 + (y - cy) ** 2 > r * r:
                    bad += 1
    return bad


def main():
    zahn = [tile_zahn(k) for k in ("start", "kau_oben", "kau_unten", "innen_oben", "aussen_unten", "cheer")]
    timers = [tile_timer(0.95, "9:30  95%"), tile_timer(1.0, "10:00  100%")]
    for name, tile in zip(("start", "kau_oben", "kau_unten", "innen_oben", "aussen_unten", "95", "100"), zahn[:5] + timers):
        bad = bar_inside_glass(tile)
        print(name, "corner hits", bad)
        if bad:
            raise SystemExit("bar leaves the visible glass in " + name)
    sheet(zahn, ["Start", "Kauflächen oben", "Kauflächen unten", "Innen oben", "Außen unten", "Cheer"], OUT)
    sheet(timers, ["10 min 95%", "10 min 100%"], TIMER_OUT)


if __name__ == "__main__":
    main()
