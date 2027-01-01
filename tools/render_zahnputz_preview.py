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
EDGE_ARC = math.pi * 16.0 / 2.0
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
        return round(cx + math.cos(a) * 16.0), round(cy + math.sin(a) * 16.0)

    if d < EDGE_TOP_R:
        return round(160.0 + d), 7
    d -= EDGE_TOP_R
    if d < EDGE_ARC:
        return arc(296, 23, -math.pi / 2, math.pi / 2, d / EDGE_ARC)
    d -= EDGE_ARC
    if d < EDGE_SIDE:
        return 312, round(23.0 + d)
    d -= EDGE_SIDE
    if d < EDGE_ARC:
        return arc(296, 148, 0.0, math.pi / 2, d / EDGE_ARC)
    d -= EDGE_ARC
    if d < EDGE_BOTTOM:
        return round(296.0 - d), 164
    d -= EDGE_BOTTOM
    if d < EDGE_ARC:
        return arc(23, 148, math.pi / 2, math.pi / 2, d / EDGE_ARC)
    d -= EDGE_ARC
    if d < EDGE_SIDE:
        return 7, round(148.0 - d)
    d -= EDGE_SIDE
    if d < EDGE_ARC:
        return arc(23, 23, math.pi, math.pi / 2, d / EDGE_ARC)
    d -= EDGE_ARC
    return round(23.0 + d), 7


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


def ears(draw):
    fell = (255, 168, 72)
    rosa = (255, 140, 150)
    draw.polygon([(112, 68), (124, 36), (146, 66)], fill=fell)
    draw.polygon([(208, 68), (196, 36), (174, 66)], fill=fell)
    draw.polygon([(120, 62), (126, 44), (138, 62)], fill=rosa)
    draw.polygon([(200, 62), (194, 44), (182, 62)], fill=rosa)


def whiskers(draw):
    col = (255, 220, 180)
    draw.line((78, 90, 112, 96), fill=col)
    draw.line((76, 104, 112, 104), fill=col)
    draw.line((78, 118, 112, 112), fill=col)
    draw.line((242, 90, 208, 96), fill=col)
    draw.line((244, 104, 208, 104), fill=col)
    draw.line((242, 118, 208, 112), fill=col)


def tooth(draw, x, y, w, h, aktiv):
    fill = (120, 220, 255) if aktiv else (236, 242, 248)
    edge = (230, 250, 255) if aktiv else (176, 192, 208)
    draw.rounded_rectangle((x, y, x + w - 1, y + h - 1), 3, fill=fill, outline=edge)
    if aktiv:
        draw.ellipse((x + w // 2 - 1, y + 3, x + w // 2 + 1, y + 5), fill=(255, 255, 255))


def gebiss(draw, q, fertig):
    ears(draw)
    draw.rounded_rectangle((104, 62, 216, 148), 32, fill=(255, 138, 148))
    draw.rounded_rectangle((114, 72, 206, 138), 24, fill=(78, 28, 46))
    draw.rounded_rectangle((118, 74, 202, 100), 10, fill=(236, 108, 126))
    draw.rounded_rectangle((118, 110, 202, 134), 10, fill=(236, 108, 126))
    tw, gap, n = 9, 1, 8
    row_w = n * tw + (n - 1) * gap
    left = CX - row_w // 2
    for i in range(n):
        x = left + i * (tw + gap)
        oben = fertig
        unten = fertig
        if not fertig and q == 0:
            oben = i < 4
        if not fertig and q == 1:
            oben = i >= 4
        if not fertig and q == 2:
            unten = i < 4
        if not fertig and q == 3:
            unten = i >= 4
        tooth(draw, x, 78, tw, 18, oben)
        tooth(draw, x, 112, tw, 17, unten)
    if fertig:
        draw.ellipse((130, 68, 134, 72), fill=(255, 236, 120))
        draw.ellipse((186, 68, 190, 72), fill=(180, 230, 255))
        draw.ellipse((158, 136, 162, 140), fill=(255, 236, 120))
    whiskers(draw)


def brush(draw, q, wobble=0):
    hx = 108 if q in (0, 2) else 192
    hy = 80 if q <= 1 else 114
    hx += wobble
    if q in (0, 2):
        draw.rounded_rectangle((hx - 28, hy + 8, hx + 2, hy + 14), 2, fill=(64, 176, 255))
        draw.rounded_rectangle((hx - 2, hy, hx + 18, hy + 18), 4, fill=(255, 255, 255))
        draw.rectangle((hx + 2, hy + 3, hx + 6, hy + 15), fill=(170, 226, 255))
        draw.rectangle((hx + 10, hy + 3, hx + 14, hy + 15), fill=(170, 226, 255))
    else:
        draw.rounded_rectangle((hx + 18, hy + 8, hx + 48, hy + 14), 2, fill=(64, 176, 255))
        draw.rounded_rectangle((hx, hy, hx + 20, hy + 18), 4, fill=(255, 255, 255))
        draw.rectangle((hx + 4, hy + 3, hx + 8, hy + 15), fill=(170, 226, 255))
        draw.rectangle((hx + 12, hy + 3, hx + 16, hy + 15), fill=(170, 226, 255))


def header(draw, zeit, hinweis, col):
    fnt = font(16)
    small = font(11)
    tw = draw.textlength(zeit, font=fnt)
    draw.text(((320 - tw) / 2, 14), zeit, fill=(255, 255, 255), font=fnt)
    if hinweis:
        draw.text((18, 18), hinweis, fill=col, font=small)


def tile_zahn(kind):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    if kind == "start":
        draw_edge(d, 1.0, (70, 210, 255), True)
        gebiss(d, -1, False)
        header(d, "3:00", "gleich gehts los", (160, 200, 220))
    elif kind == "t40":
        draw_edge(d, 140 / 180, (70, 210, 255), True)
        gebiss(d, 0, False)
        brush(d, 0, 2)
        header(d, "2:20", "oben links", (170, 210, 230))
    elif kind == "t110":
        draw_edge(d, 70 / 180, (70, 210, 255), True)
        gebiss(d, 2, False)
        brush(d, 2, -2)
        header(d, "1:10", "unten links", (170, 210, 230))
    else:
        draw_edge(d, 0.0, (120, 255, 170), True)
        gebiss(d, -1, True)
        header(d, "0:00", "Fertig!", (120, 255, 170))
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
                if (x - cx) ** 2 + (y - cy) ** 2 > (r - 1) * (r - 1):
                    bad += 1
    return bad


def main():
    zahn = [tile_zahn(k) for k in ("start", "t40", "t110", "done")]
    timers = [tile_timer(0.95, "9:30  95%"), tile_timer(1.0, "10:00  100%")]
    for name, tile in zip(("start", "t40", "t110", "done", "95", "100"), zahn + timers):
        bad = bar_inside_glass(tile)
        print(name, "corner hits", bad)
        if bad:
            raise SystemExit("bar leaves the visible glass in " + name)
    sheet(zahn, ["Start", "0:40", "1:50", "Fertig"], OUT)
    sheet(timers, ["10 min 95%", "10 min 100%"], TIMER_OUT)
    panel_sheet(
        zahn + timers,
        ["Start", "0:40", "1:50", "Fertig", "95%", "100%"],
        os.path.join(os.path.dirname(OUT) or ".", "panel_172x320_preview.png"),
    )


if __name__ == "__main__":
    main()
