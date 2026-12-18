"""Build 14 kawaii anime cat-eye GIFs (320x172) and pack into cat_eyes.h."""

import math
import os
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 320, 172
KF_DIR = os.path.join(ROOT, "assets", "keyframes")
GIF_DIR = os.path.join(ROOT, "assets", "gif")
HEADER_PATH = os.path.join(ROOT, "cat_eyes.h")
PREVIEW_PATH = (
    r"C:\Users\chris\.gemini\antigravity\brain\0e51596a-80b8-40fd-8c74-3b3a9de1cca1"
    r"\scratch\anime_cat_eyes_strip.png"
)

# Split symmetric eye crops from 1344x756 keyframes with wide ~50px center gap for the cat face
LEFT_CROP = (146, 208, 564, 628)   # 418x420
RIGHT_CROP = (780, 208, 1198, 628) # 418x420
EYE_SCALE = 0.335                  # -> 140x141 per eye box (~50px center gap)
EYE_TOP_Y = 19


def ease_in_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def ease_out_back(t: float) -> float:
    t = max(0.0, min(1.0, t))
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


def load_keyframe(name: str) -> Image.Image:
    im = Image.open(os.path.join(KF_DIR, f"{name}.png")).convert("RGB")
    ew = int(round((LEFT_CROP[2] - LEFT_CROP[0]) * EYE_SCALE))   # 140
    eh = int(round((LEFT_CROP[3] - LEFT_CROP[1]) * EYE_SCALE))   # 141
    left_eye = im.crop(LEFT_CROP).resize((ew, eh), Image.Resampling.LANCZOS)
    right_eye = im.crop(RIGHT_CROP).resize((ew, eh), Image.Resampling.LANCZOS)

    canvas = Image.new("RGB", (W, H), (0, 0, 0))
    canvas.paste(left_eye, (0, EYE_TOP_Y))
    canvas.paste(right_eye, (W - ew, EYE_TOP_Y))

    # Clean near-black JPEG/compression noise to exact #000000
    px = canvas.load()
    for y in range(H):
        for x in range(W):
            r, g, b = px[x, y]
            mx = max(r, g, b)
            if mx < 18:
                px[x, y] = (0, 0, 0)
            elif mx < 28:
                s = (mx - 18) / 10.0
                px[x, y] = (int(r * s), int(g * s), int(b * s))
    return canvas


def transform_frame(
    im: Image.Image,
    dx: float = 0.0,
    dy: float = 0.0,
    sx: float = 1.0,
    sy: float = 1.0,
) -> Image.Image:
    """Scale around canvas center and shift by (dx, dy) on pure #000000 background."""
    if abs(dx) < 0.01 and abs(dy) < 0.01 and abs(sx - 1.0) < 0.001 and abs(sy - 1.0) < 0.001:
        return im.copy()
    nw = max(2, int(round(W * sx)))
    nh = max(2, int(round(H * sy)))
    scaled = im.resize((nw, nh), Image.Resampling.BICUBIC)
    out = Image.new("RGB", (W, H), (0, 0, 0))
    ox = int(round((W - nw) / 2.0 + dx))
    oy = int(round((H - nh) / 2.0 + dy))
    out.paste(scaled, (ox, oy))
    return out


def split_gaze_shift(im: Image.Image, dx: int, dy: int = 0) -> Image.Image:
    """Shift both eyes smoothly (used for curious gaze glance)."""
    return transform_frame(im, dx=dx, dy=dy)


def blink_sequence(
    kf: dict[str, Image.Image], hold_open: int = 8
) -> list[Image.Image]:
    """Smooth anime blink: open -> sleepy -> squashed closed -> sleepy -> open."""
    frames = [kf["neutral"].copy() for _ in range(hold_open)]
    frames.append(transform_frame(kf["sleepy"], dy=2, sy=0.94))
    frames.append(transform_frame(kf["closed"], dy=4, sy=0.88))
    frames.append(transform_frame(kf["closed"], dy=5, sy=0.82))
    frames.append(transform_frame(kf["sleepy"], dy=2, sy=0.96))
    frames.append(transform_frame(kf["neutral"], dy=-1, sy=1.03, sx=0.98))
    frames.extend([kf["neutral"].copy() for _ in range(hold_open)])
    return frames


def draw_star4(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    r: float,
    col: tuple[int, int, int],
    core: tuple[int, int, int] = (255, 255, 255),
) -> None:
    if r < 1.5:
        return
    inner = r * 0.28
    pts = [
        (cx, cy - r),
        (cx + inner, cy - inner),
        (cx + r, cy),
        (cx + inner, cy + inner),
        (cx, cy + r),
        (cx - inner, cy + inner),
        (cx - r, cy),
        (cx - inner, cy - inner),
    ]
    draw.polygon(pts, fill=col)
    if r >= 4.0:
        ir = r * 0.45
        ii = inner * 0.45
        cpts = [
            (cx, cy - ir),
            (cx + ii, cy - ii),
            (cx + ir, cy),
            (cx + ii, cy + ii),
            (cx, cy + ir),
            (cx - ii, cy + ii),
            (cx - ir, cy),
            (cx - ii, cy - ii),
        ]
        draw.polygon(cpts, fill=core)


def draw_heart(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    size: float,
    col: tuple[int, int, int],
) -> None:
    if size < 2.0:
        return
    pts = []
    for k in range(28):
        a = 2.0 * math.pi * k / 28.0
        hx = 16.0 * (math.sin(a) ** 3)
        hy = -(
            13.0 * math.cos(a)
            - 5.0 * math.cos(2 * a)
            - 2.0 * math.cos(3 * a)
            - math.cos(4 * a)
        )
        pts.append((cx + hx * size / 16.0, cy + hy * size / 16.0))
    draw.polygon(pts, fill=col)
    # Gloss dot
    if size >= 5.0:
        draw.ellipse(
            (
                cx - size * 0.48,
                cy - size * 0.42,
                cx - size * 0.16,
                cy - size * 0.12,
            ),
            fill=(255, 225, 240),
        )


def draw_crescent(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    r: float,
    col: tuple[int, int, int],
) -> None:
    if r < 2.5:
        return
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
    draw.ellipse(
        (cx - r * 0.45, cy - r * 0.95, cx + r * 1.15, cy + r * 0.75),
        fill=(0, 0, 0),
    )


def draw_firework(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    phase: float,
    max_r: float,
    col: tuple[int, int, int],
) -> None:
    if phase <= 0.02 or phase >= 0.98:
        return
    r = max_r * ease_in_out(phase)
    fade = max(0.0, math.sin(math.pi * phase))
    dot_r = max(1.0, 2.2 * fade)
    c_main = tuple(int(v * (0.45 + 0.55 * fade)) for v in col)
    c_tail = tuple(int(v * 0.5 * fade) for v in col)
    spokes = 8
    for k in range(spokes):
        ang = 2.0 * math.pi * k / spokes + 0.2
        px = cx + r * math.cos(ang)
        py = cy + r * math.sin(ang)
        tx = cx + r * 0.58 * math.cos(ang)
        ty = cy + r * 0.58 * math.sin(ang)
        if phase < 0.75:
            draw.line((tx, ty, px, py), fill=c_tail, width=1)
        draw.ellipse((px - dot_r, py - dot_r, px + dot_r, py + dot_r), fill=c_main)


def build_animations(kf: dict[str, Image.Image]) -> dict[str, tuple[list[Image.Image], int]]:
    anims: dict[str, tuple[list[Image.Image], int]] = {}

    # 1. idle: calm natural single blink (firmware adds 2.5-5.5s open-eye pause after loop)
    anims["idle"] = (blink_sequence(kf, hold_open=6), 50)

    # 2. blink2: look left, double blink, look right, return center
    b2: list[Image.Image] = []
    for i in range(5):
        dx = -int(round(4 * ease_in_out(i / 4.0)))
        b2.append(split_gaze_shift(kf["neutral"], dx))
    for _ in range(4):
        b2.append(split_gaze_shift(kf["neutral"], -4))
    for i in range(4):
        dx = -int(round(4 * (1.0 - ease_in_out(i / 3.0))))
        b2.append(split_gaze_shift(kf["neutral"], dx))
    # Quick double blink
    for _ in range(2):
        b2.append(transform_frame(kf["sleepy"], dy=2, sy=0.95))
        b2.append(transform_frame(kf["closed"], dy=4, sy=0.86))
        b2.append(transform_frame(kf["sleepy"], dy=2, sy=0.95))
        b2.append(kf["neutral"].copy())
    for i in range(5):
        dx = int(round(4 * ease_in_out(i / 4.0)))
        b2.append(split_gaze_shift(kf["neutral"], dx))
    for _ in range(4):
        b2.append(split_gaze_shift(kf["neutral"], 4))
    for i in range(4):
        dx = int(round(4 * (1.0 - ease_in_out(i / 3.0))))
        b2.append(split_gaze_shift(kf["neutral"], dx))
    b2.append(kf["neutral"].copy())
    anims["blink2"] = (b2, 45)

    # 3. happy: neutral -> bouncy warm golden-cream ^ ^ + blush + twinkling gold sparkles -> neutral
    hp: list[Image.Image] = [
        kf["neutral"].copy(),
        transform_frame(kf["neutral"], dy=2, sx=1.03, sy=0.94),
        transform_frame(kf["sleepy"], dy=2, sy=0.95),
    ]
    sparkle_spots = [(16, 22), (304, 22), (160, 18), (18, 148), (302, 148)]
    for i in range(18):
        bob = -3.0 * abs(math.sin(math.pi * i / 9.0))
        sy = 1.0 + 0.04 * math.sin(2.0 * math.pi * i / 9.0)
        sx = 1.0 - 0.02 * math.sin(2.0 * math.pi * i / 9.0)
        fr = transform_frame(kf["happy"], dy=bob, sx=sx, sy=sy)
        dr = ImageDraw.Draw(fr)
        for s_idx, (sx0, sy0) in enumerate(sparkle_spots):
            phase = (i * 0.28 + s_idx * 0.45) % 1.0
            rad = 9.0 * max(0.0, math.sin(math.pi * phase))
            draw_star4(dr, sx0, sy0 + bob * 0.5, rad, (255, 220, 90))
        hp.append(fr)
    hp.extend([
        transform_frame(kf["sleepy"], dy=2, sy=0.96),
        transform_frame(kf["neutral"], dy=-1, sy=1.02),
        kf["neutral"].copy(),
    ])
    anims["happy"] = (hp, 60)

    # 4. sleepy: neutral -> slow heavy droop -> slow blink -> linger -> open
    slp: list[Image.Image] = [kf["neutral"].copy()]
    for i in range(5):
        t = ease_in_out(i / 4.0)
        slp.append(transform_frame(kf["sleepy"], dy=t * 2.0, sy=1.0 - 0.03 * t))
    for _ in range(4):
        slp.append(transform_frame(kf["sleepy"], dy=2.0, sy=0.97))
    for _ in range(2):
        slp.append(transform_frame(kf["closed"], dy=4.0, sy=0.90))
    for _ in range(3):
        slp.append(transform_frame(kf["closed"], dy=5.0, sy=0.86))
    for _ in range(6):
        slp.append(transform_frame(kf["sleepy"], dy=2.0, sy=0.97))
    for i in range(4):
        t = 1.0 - ease_in_out(i / 3.0)
        slp.append(transform_frame(kf["sleepy"], dy=t * 2.0, sy=1.0 - 0.03 * t))
    slp.append(kf["neutral"].copy())
    anims["sleepy"] = (slp, 70)

    # 5. wow: neutral -> excited pop into starry eyes + shimmering sparkles -> neutral
    ww: list[Image.Image] = [
        kf["neutral"].copy(),
        transform_frame(kf["neutral"], dy=2, sx=1.03, sy=0.94),
    ]
    wow_spots = [(16, 20), (304, 20), (160, 16), (18, 152), (302, 152), (160, 154)]
    for i in range(15):
        if i < 4:
            p = ease_out_back(i / 3.0)
            sc = 0.96 + 0.07 * p
        else:
            sc = 1.02 + 0.01 * math.sin(2.0 * math.pi * (i - 4) / 6.0)
        fr = transform_frame(kf["wow"], sx=sc, sy=sc, dy=-1.5 * math.sin(math.pi * min(1.0, i / 5.0)))
        dr = ImageDraw.Draw(fr)
        for s_idx, (sx0, sy0) in enumerate(wow_spots):
            phase = (i * 0.28 + s_idx * 0.35) % 1.0
            rad = 9.0 * max(0.0, math.sin(math.pi * phase))
            col = (255, 225, 85) if s_idx % 2 == 0 else (120, 240, 255)
            draw_star4(dr, sx0, sy0, rad, col)
        ww.append(fr)
    ww.extend([
        transform_frame(kf["neutral"], dy=1, sx=1.01, sy=0.99),
        kf["neutral"].copy(),
    ])
    anims["wow"] = (ww, 70)

    # 6. sleep: peaceful closed lashes breathing + floating pastel Z z z
    try:
        z_font_big = ImageFont.truetype(r"C:\Windows\Fonts\GOTHICB.TTF", 22)
        z_font_mid = ImageFont.truetype(r"C:\Windows\Fonts\GOTHICB.TTF", 16)
        z_font_sml = ImageFont.truetype(r"C:\Windows\Fonts\GOTHICB.TTF", 12)
    except OSError:
        z_font_big = z_font_mid = z_font_sml = ImageFont.load_default()
    z_fonts = [z_font_big, z_font_mid, z_font_sml]

    sl: list[Image.Image] = []
    n_sl = 36
    for i in range(n_sl):
        bob = 3.0 * math.sin(2.0 * math.pi * i / n_sl)
        fr = transform_frame(kf["closed"], dy=bob)
        dr = ImageDraw.Draw(fr)
        for zi in range(3):
            ph = (i / n_sl + zi / 3.0) % 1.0
            zx = 230 + 52 * ph + 4 * math.sin(ph * 2.0 * math.pi)
            zy = 54 - 42 * ph
            fade = min(1.0, ph / 0.2, (1.0 - ph) / 0.25)
            c = (int(145 * fade), int(195 * fade), int(255 * fade))
            if fade > 0.12:
                dr.text((zx, zy), "Z" if zi < 2 else "z", font=z_fonts[zi], fill=c)
        sl.append(fr)
    anims["sleep"] = (sl, 85)

    # 7. startup: closed -> sleepy -> pop awake into neutral
    st: list[Image.Image] = [
        kf["closed"].copy(),
        kf["closed"].copy(),
        kf["closed"].copy(),
        transform_frame(kf["closed"], dy=-1, sy=1.04),
    ]
    for i in range(6):
        t = ease_in_out(i / 5.0)
        st.append(transform_frame(kf["sleepy"], dy=2.0 * (1.0 - t), sy=0.95 + 0.05 * t))
    for _ in range(4):
        st.append(kf["sleepy"].copy())
    # Pop open
    for i in range(5):
        p = ease_out_back(i / 4.0)
        sc = 0.95 + 0.05 * p
        st.append(transform_frame(kf["neutral"], sx=sc, sy=sc))
    # Cheerful quick blink
    st.append(transform_frame(kf["sleepy"], dy=2, sy=0.95))
    st.append(transform_frame(kf["closed"], dy=4, sy=0.88))
    st.append(transform_frame(kf["sleepy"], dy=2, sy=0.95))
    st.extend([kf["neutral"].copy() for _ in range(6)])
    anims["startup"] = (st, 55)

    # 8. cheer_stars (Reading reward #1): radiant starry eyes + bursting gold/cyan stars
    cs: list[Image.Image] = [
        kf["neutral"].copy(),
        transform_frame(kf["neutral"], dy=2, sx=1.03, sy=0.94),
    ]
    star_bursts = [
        (18, 22, 13, (255, 225, 65)),
        (302, 22, 13, (90, 235, 255)),
        (160, 16, 12, (255, 240, 110)),
        (14, 86, 10, (255, 195, 50)),
        (306, 86, 10, (255, 195, 50)),
        (20, 150, 12, (90, 235, 255)),
        (300, 150, 12, (255, 225, 65)),
        (160, 154, 11, (255, 150, 210)),
    ]
    for i in range(17):
        t_s = i / 17.0
        bob = -3.5 * abs(math.sin(2.0 * math.pi * t_s * 2.0))
        sc = 1.01 + 0.03 * math.sin(2.0 * math.pi * t_s * 4.0)
        fr = transform_frame(kf["wow"], dy=bob, sx=sc, sy=sc)
        dr = ImageDraw.Draw(fr)
        for s_idx, (bx, by, max_r, col) in enumerate(star_bursts):
            ph = (i * 0.31 + s_idx * 0.29) % 1.0
            rad = max_r * max(0.0, math.sin(math.pi * ph))
            ox = bx + 5.0 * math.cos(ph * 2.0 * math.pi + s_idx)
            oy = by - 6.0 * ph + bob * 0.4
            draw_star4(dr, ox, oy, rad, col)
        cs.append(fr)
    cs.extend([
        transform_frame(kf["neutral"], dy=1, sy=0.98),
        kf["neutral"].copy(),
    ])
    anims["cheer_stars"] = (cs, 95)

    # 9. cheer_hearts (Reading reward #2): glowing pink heart eyes + rising floating hearts
    ch: list[Image.Image] = [
        kf["neutral"].copy(),
        transform_frame(kf["neutral"], dy=2, sx=1.03, sy=0.94),
    ]
    heart_lanes = [
        (18, 148, 11, (255, 95, 165)),
        (302, 152, 11, (255, 125, 190)),
        (160, 156, 11, (255, 75, 145)),
        (26, 158, 8, (255, 155, 210)),
        (294, 156, 8, (255, 155, 210)),
        (160, 34, 8, (255, 110, 175)),
    ]
    for i in range(17):
        t_h = i / 17.0
        bob = -3.0 * math.sin(2.0 * math.pi * t_h * 3.0)
        sc = 1.01 + 0.025 * math.sin(2.0 * math.pi * t_h * 3.0)
        fr = transform_frame(kf["hearts"], dy=bob, sx=sc, sy=sc)
        dr = ImageDraw.Draw(fr)
        for h_idx, (hx0, hy0, h_sz, col) in enumerate(heart_lanes):
            ph = (t_h + h_idx * 0.22) % 1.0
            hx = hx0 + 6.0 * math.sin(ph * 3.0 * math.pi + h_idx)
            hy = hy0 - 125.0 * ph if h_idx < 5 else 24.0 - 14.0 * ph
            fade_sz = h_sz * min(1.0, ph / 0.15, (1.0 - ph) / 0.25)
            draw_heart(dr, hx, hy, fade_sz, col)
        ch.append(fr)
    ch.extend([
        transform_frame(kf["neutral"], dy=1, sy=0.98),
        kf["neutral"].copy(),
    ])
    anims["cheer_hearts"] = (ch, 95)

    # 10. cheer_party (Reading reward #3): bouncing joyful ^ ^ eyes + rainbow star confetti
    cp: list[Image.Image] = [
        kf["neutral"].copy(),
        transform_frame(kf["neutral"], dy=2, sx=1.03, sy=0.94),
    ]
    rainbow = [
        (255, 85, 85),
        (255, 175, 55),
        (255, 235, 70),
        (85, 235, 120),
        (75, 215, 255),
        (240, 110, 255),
    ]
    confetti_spots = [
        (18, 18), (72, 14), (160, 16), (248, 14), (302, 20),
        (14, 86), (306, 86), (22, 148), (160, 150), (298, 148),
    ]
    for i in range(21):
        bob = -4.0 * abs(math.sin(2.0 * math.pi * i / 7.0))
        sx = 1.0 + 0.04 * math.sin(2.0 * math.pi * i / 3.5)
        sy = 1.0 - 0.03 * math.sin(2.0 * math.pi * i / 3.5)
        fr = transform_frame(kf["happy"], dy=bob, sx=sx, sy=sy)
        dr = ImageDraw.Draw(fr)
        for c_idx, (cx0, cy0) in enumerate(confetti_spots):
            ph = (i * 0.29 + c_idx * 0.31) % 1.0
            rad = 9.5 * max(0.0, math.sin(math.pi * ph))
            col = rainbow[(c_idx + i) % len(rainbow)]
            dy_c = 8.0 * ph
            draw_star4(dr, cx0, cy0 + dy_c, rad, col)
        cp.append(fr)
    cp.extend([
        transform_frame(kf["sleepy"], dy=2, sy=0.96),
        kf["neutral"].copy(),
    ])
    anims["cheer_party"] = (cp, 80)

    # 11. cheer_rainbow (Reading reward #4): pastel rainbow eyes + top rainbow arc + white stars
    cr: list[Image.Image] = [
        kf["neutral"].copy(),
        transform_frame(kf["neutral"], dy=2, sx=1.02, sy=0.95),
    ]
    rainbow_arc_cols = [
        (255, 80, 100),
        (255, 170, 50),
        (255, 235, 65),
        (80, 230, 130),
        (75, 210, 255),
        (200, 120, 255),
    ]
    rb_stars = [(18, 22), (160, 34), (302, 22), (14, 148), (306, 148)]
    for i in range(11):
        t = i / 10.0
        bob = -3.0 * abs(math.sin(2.0 * math.pi * t * 1.5))
        fr = transform_frame(kf["rainbow"], dy=round(bob))
        dr = ImageDraw.Draw(fr)
        arc_sweep = 1.0 if 0.12 <= t <= 0.88 else math.sin(math.pi * t) * 2.5
        arc_sweep = max(0.0, min(1.0, arc_sweep))
        if arc_sweep > 0.08:
            end_deg = 200 + int(round(140 * arc_sweep))
            for idx_c, col in enumerate(rainbow_arc_cols):
                rx = 26 - idx_c * 2
                ry = 18 - idx_c * 2
                if rx > 6 and ry > 4:
                    bbox = (160 - rx, 3 + idx_c * 2, 160 + rx, 3 + idx_c * 2 + 2 * ry)
                    dr.arc(bbox, start=200, end=end_deg, fill=col, width=2)
        for s_idx, (sx0, sy0) in enumerate(rb_stars):
            ph = (t * 2.1 + s_idx * 0.23) % 1.0
            rad = 8.0 * max(0.0, math.sin(math.pi * ph))
            col = (255, 255, 255) if (s_idx + i) % 2 == 0 else rainbow_arc_cols[(s_idx + i) % len(rainbow_arc_cols)]
            draw_star4(dr, sx0, sy0, rad, col)
        cr.append(fr)
    cr.extend([
        transform_frame(kf["neutral"], dy=1, sy=0.98),
        kf["neutral"].copy(),
    ])
    anims["cheer_rainbow"] = (cr, 110)

    # 12. cheer_wink (Reading reward #5): playful alternating winks + popping pink/gold sparkles
    wink_seq = [
        (kf["neutral"], 0.0, 1.0),
        (kf["neutral"], 1.5, 0.96),
        (kf["wink"], -2.0, 1.02),
        (kf["wink"], -1.0, 1.0),
        (kf["wink"], 0.0, 1.0),
        (kf["neutral"], 1.0, 0.97),
        (kf["neutral"], 0.0, 1.0),
        (kf["wink_flip"], -2.0, 1.02),
        (kf["wink_flip"], -1.0, 1.0),
        (kf["wink_flip"], 0.0, 1.0),
        (kf["neutral"], 1.0, 0.98),
        (kf["wink"], -1.0, 1.01),
        (kf["wink"], 0.0, 1.0),
        (kf["neutral"], 0.0, 1.0),
    ]
    cw: list[Image.Image] = []
    for i, (base_kf, dy_w, sy_w) in enumerate(wink_seq):
        fr = transform_frame(base_kf, dy=dy_w, sy=sy_w)
        dr = ImageDraw.Draw(fr)
        if base_kf is kf["wink"]:
            for sx0, sy0, col in [
                (298, 22, (255, 225, 95)),
                (304, 138, (255, 130, 195)),
                (160, 26, (255, 240, 160)),
            ]:
                ph = ((i % 3) + 1) / 3.0
                draw_star4(dr, sx0, sy0, 9.0 * math.sin(math.pi * ph * 0.85), col)
        elif base_kf is kf["wink_flip"]:
            for sx0, sy0, col in [
                (22, 22, (255, 225, 95)),
                (16, 138, (255, 130, 195)),
                (160, 26, (255, 240, 160)),
            ]:
                ph = ((i % 3) + 1) / 3.0
                draw_star4(dr, sx0, sy0, 9.0 * math.sin(math.pi * ph * 0.85), col)
        cw.append(fr)
    anims["cheer_wink"] = (cw, 115)

    # 13. cheer_fireworks (Reading reward #6): bouncing joyful eyes + corner & center firework bursts
    cf: list[Image.Image] = [
        kf["neutral"].copy(),
        transform_frame(kf["neutral"], dy=2, sx=1.03, sy=0.94),
    ]
    fw_specs = [
        (26, 24, 0.00, 17.0, (255, 220, 80)),
        (294, 24, 0.25, 17.0, (110, 235, 255)),
        (160, 28, 0.48, 19.0, (255, 125, 200)),
        (18, 146, 0.62, 14.0, (140, 255, 145)),
        (302, 146, 0.78, 14.0, (255, 170, 85)),
    ]
    for i in range(14):
        t = i / 13.0
        bob = -3.5 * abs(math.sin(2.0 * math.pi * t * 2.0))
        fr = transform_frame(kf["happy"], dy=bob, sx=1.01, sy=1.0)
        dr = ImageDraw.Draw(fr)
        for cx0, cy0, offset, max_r, col in fw_specs:
            ph = (t * 1.45 - offset) % 1.0
            if t * 1.45 >= offset:
                draw_firework(dr, cx0, cy0, ph, max_r, col)
        cf.append(fr)
    cf.extend([
        transform_frame(kf["sleepy"], dy=2, sy=0.96),
        kf["neutral"].copy(),
    ])
    anims["cheer_fireworks"] = (cf, 95)

    # 14. cheer_magic (Reading reward #7): sparkly wow eyes + orbiting fairy dust & golden crescent moons
    cm: list[Image.Image] = [
        kf["neutral"].copy(),
        transform_frame(kf["neutral"], dy=2, sy=0.95),
    ]
    moon_spots = [(22, 24), (298, 144), (160, 24)]
    fairy_spots = [
        (14, 140, (220, 165, 255)),
        (304, 24, (130, 235, 255)),
        (160, 146, (255, 210, 125)),
        (150, 74, (255, 155, 220)),
        (170, 102, (165, 255, 215)),
    ]
    for i in range(11):
        t = i / 10.0
        bob = -2.0 * math.sin(2.0 * math.pi * t)
        fr = transform_frame(kf["wow"], dy=round(bob))
        dr = ImageDraw.Draw(fr)
        for m_idx, (mx0, my0) in enumerate(moon_spots):
            ph = math.sin(math.pi * ((t * 1.2 + m_idx * 0.2) % 1.0))
            if ph > 0.25:
                draw_crescent(dr, mx0, my0 - 3.0 * t, 6.5 * ph, (255, 225, 115))
        for f_idx, (fx0, fy0, col) in enumerate(fairy_spots):
            ph = (t * 2.0 + f_idx * 0.27) % 1.0
            rad = 8.0 * max(0.0, math.sin(math.pi * ph))
            ang = 2.0 * math.pi * t + f_idx
            draw_star4(dr, fx0 + 3.0 * math.cos(ang), fy0 + 3.0 * math.sin(ang), rad, col)
        cm.append(fr)
    cm.extend([
        transform_frame(kf["neutral"], dy=1, sy=0.98),
        kf["neutral"].copy(),
    ])
    anims["cheer_magic"] = (cm, 110)

    return anims


def quantize_global(frames: list[Image.Image], max_colors: int = 47) -> list[Image.Image]:
    """Build a shared palette with index 0 forced to exact (0,0,0) black."""
    step = max(1, len(frames) // 10)
    sample_list = [frames[0], frames[0]] + frames[::step][:10]
    strip = Image.new("RGB", (W, H * len(sample_list)), (0, 0, 0))
    for i, fr in enumerate(sample_list):
        strip.paste(fr, (0, i * H))

    # Reserve index 0 for exact pure black by quantizing to max_colors + prepending (0,0,0)
    q = strip.quantize(colors=max_colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = q.getpalette()[: max_colors * 3]
    pal_full = [0, 0, 0] + pal + [0] * (768 - (max_colors + 1) * 3)
    pal_img = Image.new("P", (1, 1))
    pal_img.putpalette(pal_full)

    out_frames: list[Image.Image] = []
    for fr in frames:
        p = fr.quantize(palette=pal_img, dither=Image.Dither.NONE)
        # Guarantee any true #000000 pixel uses index 0
        rgb_px = fr.load()
        p_px = p.load()
        for y in range(H):
            for x in range(W):
                if rgb_px[x, y] == (0, 0, 0):
                    p_px[x, y] = 0
        out_frames.append(p)
    return out_frames


def save_gif(path: str, frames: list[Image.Image], delay_ms: int, max_colors: int = 47) -> bytes:
    p_frames = quantize_global(frames, max_colors=max_colors)
    p_frames[0].save(
        path,
        save_all=True,
        append_images=p_frames[1:],
        duration=delay_ms,
        loop=0,
        optimize=False,
        disposal=1,
    )
    return open(path, "rb").read()


def write_cat_eyes_header(entries: list[tuple[str, str, bytes]]) -> None:
    lines = [
        "// Anime cat-eye animations (320x172, generated via Nano Banana + build_cat_eyes.py).",
        "#pragma once",
        "#include <Arduino.h>",
        "",
        "struct KitoAnim { const char* name; const uint8_t* data; uint32_t len; };",
        "",
    ]
    for _, sym, data in entries:
        lines.append(f"static const uint8_t {sym}[] PROGMEM = {{")
        for i in range(0, len(data), 24):
            lines.append("  " + ",".join(f"0x{b:02X}" for b in data[i : i + 24]) + ",")
        lines.append("};")
        lines.append("")

    lines.append("static const KitoAnim KITO_ANIMS[] = {")
    for name, sym, _ in entries:
        lines.append(f'  {{"{name}", {sym}, sizeof({sym})}},')
    lines.append("};")
    lines.append("static const int KITO_ANZAHL = sizeof(KITO_ANIMS) / sizeof(KITO_ANIMS[0]);")
    lines.append("")

    with open(HEADER_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))


def main() -> None:
    os.makedirs(GIF_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(PREVIEW_PATH), exist_ok=True)

    kf = {
        name: load_keyframe(name)
        for name in ("neutral", "closed", "sleepy", "happy", "wow", "hearts", "rainbow", "wink")
    }
    kf["wink_flip"] = ImageOps.mirror(kf["wink"])
    anims = build_animations(kf)

    order = [
        ("idle", "CAT_IDLE"),
        ("blink2", "CAT_BLINK2"),
        ("sleepy", "CAT_SLEEPY"),
        ("wow", "CAT_WOW"),
        ("happy", "CAT_HAPPY"),
        ("sleep", "CAT_SLEEP"),
        ("startup", "CAT_STARTUP"),
        ("cheer_stars", "CAT_CHEER_STARS"),
        ("cheer_hearts", "CAT_CHEER_HEARTS"),
        ("cheer_party", "CAT_CHEER_PARTY"),
        ("cheer_rainbow", "CAT_CHEER_RAINBOW"),
        ("cheer_wink", "CAT_CHEER_WINK"),
        ("cheer_fireworks", "CAT_CHEER_FIREWORKS"),
        ("cheer_magic", "CAT_CHEER_MAGIC"),
    ]

    entries: list[tuple[str, str, bytes]] = []
    total_bytes = 0
    strip_rows: list[tuple[str, list[Image.Image]]] = []

    for name, sym in order:
        frames, delay_ms = anims[name]
        gif_path = os.path.join(GIF_DIR, f"{name}.gif")
        max_c = 47 if name != "cheer_hearts" else 63
        data = save_gif(gif_path, frames, delay_ms, max_colors=max_c)
        total_bytes += len(data)
        entries.append((name, sym, data))

        # Re-open saved GIF to verify exact playback frames in strip
        check = Image.open(gif_path)
        n = getattr(check, "n_frames", 1)
        idxs = [0, n // 3, (2 * n) // 3, n - 1]
        thumbs = []
        for idx in idxs:
            check.seek(idx)
            thumbs.append(check.convert("RGB"))
        strip_rows.append((name, thumbs))
        print(f"{name:16s}: {n:2d} frames @ {delay_ms}ms = {n*delay_ms:4d}ms | {len(data):7d} B")

    print(f"Total GIF binary size: {total_bytes} bytes ({total_bytes/1024:.1f} KB)")
    assert total_bytes <= 1_780_000, f"Total GIF size too large: {total_bytes}"

    write_cat_eyes_header(entries)
    print(f"Wrote {HEADER_PATH} ({os.path.getsize(HEADER_PATH)} bytes)")

    tw, th = 160, 86
    strip = Image.new("RGB", (tw * 4 + 12, len(strip_rows) * (th + 18)), (32, 32, 38))
    dr = ImageDraw.Draw(strip)
    for r, (name, thumbs) in enumerate(strip_rows):
        y0 = r * (th + 18)
        dr.text((4, y0 + 2), name, fill=(225, 225, 235))
        for c, fr in enumerate(thumbs):
            strip.paste(fr.resize((tw, th)), (c * (tw + 4), y0 + 16))
    strip.save(PREVIEW_PATH)
    print(f"Saved preview to {PREVIEW_PATH}")


if __name__ == "__main__":
    main()
