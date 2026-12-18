"""Synthesize cel-shaded weather eye+accessory keyframes (1344x756) from anime eye bases."""

import math
import os
from PIL import Image, ImageDraw, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KF_DIR = os.path.join(ROOT, "assets", "keyframes")
OUTLINE = (22, 28, 38)


def load_kf(name: str) -> Image.Image:
    return Image.open(os.path.join(KF_DIR, f"{name}.png")).convert("RGB")


def paste_shifted_eyes(base: Image.Image, dy: int = 0, scale: float = 1.0) -> Image.Image:
    canvas = Image.new("RGB", base.size, (0, 0, 0))
    w, h = base.size
    if abs(scale - 1.0) > 1e-3:
        nw, nh = int(round(w * scale)), int(round(h * scale))
        resized = base.resize((nw, nh), Image.Resampling.LANCZOS)
        ox = (w - nw) // 2
        oy = (h - nh) // 2 + dy
        canvas.paste(resized, (ox, oy))
    else:
        canvas.paste(base, (0, dy))
    return canvas


def draw_blush(dr: ImageDraw.ImageDraw, base_y: int = 588) -> None:
    col = (255, 118, 146)
    for cx in (360, 984):
        for off in (-34, 0, 34):
            x0, y0 = cx + off - 12, base_y
            x1, y1 = cx + off + 16, base_y - 34
            dr.line((x0, y0, x1, y1), fill=col, width=10)
            dr.ellipse((x0 - 5, y0 - 5, x0 + 5, y0 + 5), fill=col)
            dr.ellipse((x1 - 5, y1 - 5, x1 + 5, y1 + 5), fill=col)


def draw_mini_bolt(dr: ImageDraw.ImageDraw, x: float, y: float, s: float, col: tuple[int, int, int]) -> None:
    pts = [
        (x + 0.1 * s, y - 0.9 * s),
        (x - 0.45 * s, y + 0.05 * s),
        (x + 0.05 * s, y + 0.05 * s),
        (x - 0.2 * s, y + 0.95 * s),
        (x + 0.48 * s, y - 0.12 * s),
        (x - 0.02 * s, y - 0.12 * s),
    ]
    dr.polygon(pts, fill=col, outline=OUTLINE)


def draw_star6(dr: ImageDraw.ImageDraw, cx: float, cy: float, r: float, col: tuple[int, int, int]) -> None:
    for k in range(3):
        a = k * math.pi / 3.0
        x0, y0 = cx - r * math.cos(a), cy - r * math.sin(a)
        x1, y1 = cx + r * math.cos(a), cy + r * math.sin(a)
        dr.line((x0, y0, x1, y1), fill=col, width=max(3, int(r * 0.16)))
        # small branch ticks near tips
        for sgn in (-1, 1):
            bx = cx + sgn * r * 0.58 * math.cos(a)
            by = cy + sgn * r * 0.58 * math.sin(a)
            for da in (-0.6, 0.6):
                tx = bx + sgn * r * 0.28 * math.cos(a + da)
                ty = by + sgn * r * 0.28 * math.sin(a + da)
                dr.line((bx, by, tx, ty), fill=col, width=max(2, int(r * 0.11)))
    dr.ellipse((cx - r * 0.18, cy - r * 0.18, cx + r * 0.18, cy + r * 0.18), fill=(255, 255, 255))


def build_wx_rain() -> Image.Image:
    # Eyes shifted slightly down to sit nicely under colorful open umbrella canopy
    im = paste_shifted_eyes(load_kf("neutral"), dy=96, scale=0.90)
    dr = ImageDraw.Draw(im)

    # Subtle cute brows
    dr.arc((270, 305, 515, 395), start=205, end=330, fill=(28, 35, 48), width=12)
    dr.arc((829, 305, 1074, 395), start=210, end=335, fill=(28, 35, 48), width=12)

    # Center J-handle peeking neatly in center gap
    dr.line((672, 238, 672, 540), fill=(240, 195, 95), width=14)
    dr.line((672, 238, 672, 540), fill=(255, 225, 145), width=5)
    dr.arc((672, 505, 738, 575), start=0, end=180, fill=(215, 130, 60), width=16)

    # Top golden finial tip
    dr.line((672, 20, 672, 56), fill=(255, 205, 70), width=14)
    dr.ellipse((661, 12, 683, 34), fill=(255, 225, 110), outline=OUTLINE, width=4)

    # Open umbrella dome panels (centered x=672, width ~880 -> x=232..1112, y=46..255)
    cx, top_y, rx, ry = 672, 46, 440, 196
    panel_cols = [
        (255, 82, 95),    # coral red
        (255, 208, 62),   # sunny gold
        (72, 198, 255),   # sky blue
        (255, 110, 178),  # kawaii pink
    ]
    n_panels = len(panel_cols)
    # Build curved panels via horizontal polygon strips
    left_x, right_x = cx - rx, cx + rx
    # Outer dark outline silhouette
    outer_pts = []
    for i in range(41):
        ang = math.pi * (1.0 - i / 40.0)
        outer_pts.append((cx + rx * math.cos(ang), top_y + ry - ry * math.sin(ang)))
    # Scalloped bottom edge across 4 arches
    for p in range(n_panels - 1, -1, -1):
        x_end = left_x + (p + 1) * (2 * rx) / n_panels
        x_start = left_x + p * (2 * rx) / n_panels
        xm = 0.5 * (x_start + x_end)
        for s in range(11):
            t = s / 10.0
            sx = x_end + (x_start - x_end) * t
            sy = top_y + ry - 26.0 * math.sin(math.pi * t)
            outer_pts.append((sx, sy))
    dr.polygon(outer_pts, fill=panel_cols[0], outline=OUTLINE)

    # Fill each panel cleanly
    for p_idx, col in enumerate(panel_cols):
        f0 = p_idx / n_panels
        f1 = (p_idx + 1) / n_panels
        ang0 = math.pi * (1.0 - f0)
        ang1 = math.pi * (1.0 - f1)
        pts = [(cx, top_y)]
        for k in range(13):
            a = ang0 + (ang1 - ang0) * (k / 12.0)
            pts.append((cx + rx * math.cos(a), top_y + ry - ry * math.sin(a)))
        x_s = left_x + f0 * (2 * rx)
        x_e = left_x + f1 * (2 * rx)
        for k in range(11):
            t = k / 10.0
            sx = x_e + (x_s - x_e) * t
            sy = top_y + ry - 26.0 * math.sin(math.pi * t)
            pts.append((sx, sy))
        pts.append((cx, top_y))
        dr.polygon(pts, fill=col)

    # Rib arcs + bold outline + scalloped border
    for p_idx in range(1, n_panels):
        f = p_idx / n_panels
        xb = left_x + f * (2 * rx)
        rib_pts = []
        for k in range(12):
            t = k / 11.0
            rx_k = cx + (xb - cx) * t
            ry_k = top_y + ry * (t ** 1.35)
            rib_pts.append((rx_k, ry_k))
        dr.line(rib_pts, fill=OUTLINE, width=7)

    # Soft gloss curve on upper left canopy
    dr.arc((310, 68, 860, 210), start=198, end=275, fill=(255, 255, 255), width=12)
    # Outer stroke
    top_curve = [(cx + rx * math.cos(math.pi * (1.0 - i / 40.0)), top_y + ry - ry * math.sin(math.pi * (1.0 - i / 40.0))) for i in range(41)]
    dr.line(top_curve, fill=OUTLINE, width=10)
    for p_idx in range(n_panels):
        x_s = left_x + p_idx * (2 * rx) / n_panels
        x_e = left_x + (p_idx + 1) * (2 * rx) / n_panels
        sc_pts = [(x_s + (x_e - x_s) * (k / 10.0), top_y + ry - 26.0 * math.sin(math.pi * (k / 10.0))) for k in range(11)]
        dr.line(sc_pts, fill=OUTLINE, width=9)

    draw_blush(dr)
    return im


def build_wx_snow() -> Image.Image:
    im = paste_shifted_eyes(load_kf("wow"), dy=92, scale=0.90)
    dr = ImageDraw.Draw(im)

    # Cozy winter knitted beanie above eyes (centered x=672, y=28..245)
    cx = 672
    # Fluffy pom-pom
    dr.ellipse((cx - 56, 12, cx + 56, 118), fill=(248, 250, 255), outline=OUTLINE, width=8)
    dr.arc((cx - 40, 24, cx + 22, 86), start=180, end=310, fill=(215, 228, 242), width=6)

    # Dome of beanie (crimson red + teal stripe + cream trim)
    dr.chord((cx - 335, 36, cx + 335, 340), start=180, end=360, fill=(230, 65, 88), outline=OUTLINE, width=9)
    # Teal middle stripe band
    dr.chord((cx - 318, 86, cx + 318, 336), start=186, end=354, fill=(65, 198, 210), outline=OUTLINE, width=6)
    dr.chord((cx - 332, 130, cx + 332, 340), start=182, end=358, fill=(230, 65, 88), outline=OUTLINE, width=6)

    # Fluffy ribbed cream cuff band across forehead (y=178..242)
    cuff_box = (cx - 355, 174, cx + 355, 244)
    dr.rounded_rectangle(cuff_box, radius=32, fill=(245, 244, 236), outline=OUTLINE, width=9)
    for rx in range(cx - 300, cx + 305, 50):
        dr.line((rx, 182, rx - 8, 236), fill=(195, 205, 220), width=6)

    # Soft gloss highlight on beanie
    dr.arc((cx - 230, 64, cx - 20, 190), start=200, end=270, fill=(255, 180, 192), width=10)
    draw_blush(dr)
    return im


def build_wx_frost() -> Image.Image:
    im = paste_shifted_eyes(load_kf("neutral"), dy=-26, scale=0.92)
    dr = ImageDraw.Draw(im)

    # Rosy chilly blush neatly below eyes, above scarf
    for cx in (360, 984):
        for off in (-34, 0, 34):
            x0, y0 = cx + off - 12, 504
            x1, y1 = cx + off + 14, 474
            dr.line((x0, y0, x1, y1), fill=(255, 128, 165), width=10)

    # Icy frost crystals twinkling near outer corners of eyes
    draw_star6(dr, 178, 220, 42, (150, 232, 255))
    draw_star6(dr, 1166, 220, 42, (150, 232, 255))
    draw_star6(dr, 672, 195, 28, (200, 246, 255))

    # Cozy knitted winter scarf neatly wrapped below eyes (y=528..690)
    # Trailing tail hanging on right
    tail = [(830, 580), (960, 560), (995, 728), (855, 728)]
    dr.polygon(tail, fill=(85, 185, 245), outline=OUTLINE)
    dr.line(tail + [tail[0]], fill=OUTLINE, width=9)
    # Stripes & fringe on tail
    dr.line((845, 650, 976, 636), fill=(240, 248, 255), width=18)
    for fx in range(862, 990, 24):
        dr.line((fx, 726, fx + 4, 746), fill=(195, 232, 255), width=8)

    # Horizontal main scarf wrap (cx=672, width=740 -> x=302..1042, y=528..642)
    dr.rounded_rectangle((302, 526, 1042, 642), radius=48, fill=(105, 205, 255), outline=OUTLINE, width=9)
    # Cream & deep-teal knitted stripes
    for sx in (420, 620, 820):
        dr.polygon([(sx, 530), (sx + 44, 530), (sx + 20, 638), (sx - 24, 638)], fill=(242, 250, 255))
    for sx in (500, 700, 900):
        dr.polygon([(sx, 530), (sx + 26, 530), (sx + 2, 638), (sx - 24, 638)], fill=(52, 138, 212))
    # Re-stroke clean scarf outline + soft top highlight
    dr.rounded_rectangle((302, 526, 1042, 642), radius=48, outline=OUTLINE, width=9)
    dr.line((360, 544, 980, 544), fill=(210, 244, 255), width=7)
    return im


def build_wx_storm() -> Image.Image:
    # Startled wide-open eyes + raised brows + mini cel-shaded yellow lightning sparks
    im = paste_shifted_eyes(load_kf("neutral"), dy=22, scale=0.96)
    dr = ImageDraw.Draw(im)

    # Gentle curved startled brows tilted upwards toward center
    dr.line((245, 212, 365, 158, 495, 186), fill=(42, 52, 72), width=14, joint="curve")
    dr.line((1099, 212, 979, 158, 849, 186), fill=(42, 52, 72), width=14, joint="curve")
    # Small bright yellow lightning bolts near outer corners
    draw_mini_bolt(dr, 164, 218, 42, (255, 225, 70))
    draw_mini_bolt(dr, 1180, 218, 42, (255, 225, 70))
    return im


def main() -> None:
    builders = {
        "wx_rain.png": build_wx_rain,
        "wx_snow.png": build_wx_snow,
        "wx_frost.png": build_wx_frost,
        "wx_storm.png": build_wx_storm,
    }
    for fname, fn in builders.items():
        out = fn()
        path = os.path.join(KF_DIR, fname)
        out.save(path)
        print(f"Synthesized {path} ({out.size})")


if __name__ == "__main__":
    main()
