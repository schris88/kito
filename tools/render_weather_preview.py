"""Render a 3x3 contact sheet of the redesigned 320x172 weather scenes."""

from __future__ import annotations

import math
import os
import re
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPRITE_HEADER = os.path.join(ROOT, "weather_sprites.h")
OUT_PATH = "/opt/cursor/artifacts/weather_preview.png"
FONT_CANDIDATES = [
    os.environ.get("KITO_WEATHER_FONT", ""),
    r"C:\Windows\Fonts\GOTHICB.TTF",
    "/tmp/fonts/texgyreadventor-bold.otf",
    "/usr/share/fonts/opentype/texgyre/texgyreadventor-bold.otf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]

W, H = 320, 172
SCENES = [
    ("SONNIG", 0, 24.0, 26.0, (255, 220, 75)),
    ("HEITER", 1, 18.0, 20.0, (255, 235, 145)),
    ("BEWOELKT", 2, 12.0, 14.0, (190, 200, 215)),
    ("NEBEL", 3, 6.0, 8.0, (150, 205, 215)),
    ("REGEN", 4, 9.0, 11.0, (105, 195, 255)),
    ("SCHNEE", 5, -1.0, 1.0, (175, 235, 255)),
    ("FROST", 6, -5.0, -1.0, (120, 220, 255)),
    ("GEWITTER", 7, 19.0, 23.0, (220, 170, 255)),
    ("NACHT", 8, 8.0, 13.0, (175, 205, 255)),
]
SPRITE_FOR = {
    0: "WX_SPR_SUN",
    1: "WX_SPR_NEUTRAL",
    2: "WX_SPR_SLEEPY",
    3: "WX_SPR_NEUTRAL",
    4: "WX_SPR_RAIN",
    5: "WX_SPR_SNOW",
    6: "WX_SPR_FROST",
    7: "WX_SPR_STORM",
    8: "WX_SPR_WOW",
}


def resolve_font() -> str:
    for path in FONT_CANDIDATES:
        if path and os.path.isfile(path):
            return path
    raise FileNotFoundError("Weather preview font not found")


def parse_sprites(path: str) -> dict[str, dict]:
    text = open(path, encoding="utf-8").read()
    sprites = {}
    for m in re.finditer(
        r"static const WeatherSprite (WX_SPR_\w+) = \{ (\d+), (\d+), (-?\d+), (-?\d+), (\d+),",
        text,
    ):
        sprites[m.group(1)] = {
            "w": int(m.group(2)),
            "h": int(m.group(3)),
            "base_x": int(m.group(4)),
            "base_y": int(m.group(5)),
        }
    for name in list(sprites):
        pal_m = re.search(rf"static const uint16_t {name}_PAL\[\d+\] PROGMEM = \{{(.*?)\}};", text, re.S)
        data_m = re.search(rf"static const uint8_t {name}_DATA\[(\d+)\] PROGMEM = \{{(.*?)\}};", text, re.S)
        pal = [int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]+)", pal_m.group(1))]
        data = bytes(int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]+)", data_m.group(2)))
        sprites[name]["pal"] = pal
        sprites[name]["data"] = data
        sprites[name]["indices"] = rle_decode(data, sprites[name]["w"] * sprites[name]["h"])
    return sprites


def rle_decode(data: bytes, expected_len: int) -> list[int]:
    out: list[int] = []
    i = 0
    n = len(data)
    while i < n:
        b = data[i]
        i += 1
        if b < 64:
            out.append(b)
        elif b < 128:
            out.extend([0] * (b - 63))
        elif b < 192:
            c = data[i]
            i += 1
            out.extend([c] * (b - 126))
        else:
            out.extend([0] * ((b - 191) * 16))
    if len(out) != expected_len:
        raise ValueError(f"RLE length {len(out)} != {expected_len}")
    return out


def rgb565_to_rgb(c: int) -> tuple[int, int, int]:
    r = ((c >> 11) & 0x1F) * 255 // 31
    g = ((c >> 5) & 0x3F) * 255 // 63
    b = (c & 0x1F) * 255 // 31
    return r, g, b


class Canvas:
    def __init__(self, bg=(0, 0, 0)):
        self.im = Image.new("RGB", (W, H), bg)
        self.dr = ImageDraw.Draw(self.im)
        self.px = self.im.load()

    def pixel(self, x, y, col):
        if 0 <= x < W and 0 <= y < H:
            self.px[x, y] = col

    def fill_circle(self, cx, cy, r, col):
        self.dr.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)

    def draw_circle(self, cx, cy, r, col):
        self.dr.ellipse((cx - r, cy - r, cx + r, cy + r), outline=col)

    def line(self, x0, y0, x1, y1, col):
        self.dr.line((x0, y0, x1, y1), fill=col)

    def fill_round_rect(self, x, y, w, h, r, col):
        self.dr.rounded_rectangle((x, y, x + w - 1, y + h - 1), radius=r, fill=col)

    def draw_round_rect(self, x, y, w, h, r, col):
        self.dr.rounded_rectangle((x, y, x + w - 1, y + h - 1), radius=r, outline=col)


def star4(cv: Canvas, cx, cy, r, col):
    if r <= 1:
        cv.pixel(cx, cy, col)
        return
    cv.dr.line((cx - r, cy, cx + r, cy), fill=col)
    cv.dr.line((cx, cy - r, cx, cy + r), fill=col)
    d = max(1, r // 2)
    cv.line(cx - d, cy - d, cx + d, cy + d, col)
    cv.line(cx - d, cy + d, cx + d, cy - d, col)


def kristall(cv: Canvas, cx, cy, r, col):
    cv.dr.line((cx - r, cy, cx + r, cy), fill=col)
    dx = int(round(r * 0.5))
    dy = int(round(r * 0.866))
    cv.line(cx - dx, cy - dy, cx + dx, cy + dy, col)
    cv.line(cx - dx, cy + dy, cx + dx, cy - dy, col)


def mini_wolke(cv: Canvas, cx, cy, w, col):
    r = max(8, w // 4)
    cv.fill_circle(cx - r, cy + 2, r - 2, col)
    cv.fill_circle(cx, cy - r // 2, r + 1, col)
    cv.fill_circle(cx + r, cy + 2, r - 3, col)
    cv.fill_round_rect(cx - 2 * r + 2, cy, 4 * r - 4, r, max(1, r // 2), col)


def eis_ecke(cv: Canvas, x0, y0, sx, sy, col):
    cv.line(x0, y0, x0 + sx * 22, y0, col)
    cv.line(x0, y0, x0, y0 + sy * 18, col)
    cv.line(x0, y0, x0 + sx * 14, y0 + sy * 14, col)
    cv.line(x0 + sx * 8, y0 + sy * 8, x0 + sx * 15, y0 + sy * 4, col)
    cv.line(x0 + sx * 8, y0 + sy * 8, x0 + sx * 4, y0 + sy * 15, col)


def blit_sprite(cv: Canvas, sp: dict, ox: int, oy: int):
    pal = [rgb565_to_rgb(c) for c in sp["pal"]]
    tw, th = sp["w"], sp["h"]
    idx = sp["indices"]
    for y in range(th):
        for x in range(tw):
            v = idx[y * tw + x]
            if v:
                cv.pixel(ox + x, oy + y, pal[v])


def draw_pill(cv: Canvas, tmax: float, border, font: ImageFont.FreeTypeFont):
    text = str(int(round(tmax)))
    bbox = cv.dr.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    deg_r, gap, pad_x, ph, inset = 4, 3, 8, 36, 7
    content_w = tw + gap + deg_r * 2
    pw = content_w + pad_x * 2
    px = W - inset - pw
    py = inset
    cv.fill_round_rect(px, py, pw, ph, 12, (14, 18, 26))
    cv.draw_round_rect(px, py, pw, ph, 12, border)
    cv.draw_round_rect(px + 1, py + 1, pw - 2, ph - 2, 11, border)
    content_x = px + (pw - content_w) // 2
    # Match firmware baseline: digits sit ~24 px above baseline y=py+30
    cv.dr.text((content_x - bbox[0], py + 30), text, font=font, fill=(255, 255, 255), anchor="ls")
    deg_x = content_x + tw + gap + deg_r
    deg_y = py + 12
    cv.draw_circle(deg_x, deg_y, deg_r, (255, 255, 255))
    cv.draw_circle(deg_x, deg_y, deg_r - 1, (255, 255, 255))


def init_particles():
    regen = []
    for i in range(34):
        regen.append({
            "x": float((i * 37) % 320),
            "y": float((i * 53) % 172),
            "vy": 4.5 + (i % 5) * 1.15,
            "len": 7.0 + (i % 4) * 2.5,
            "vorne": (i % 3) == 0,
        })
    schnee = []
    for i in range(30):
        schnee.append({
            "x": float((i * 43 + 11) % 320),
            "y": float((i * 61 + 7) % 172),
            "vy": 0.85 + (i % 4) * 0.45,
            "ph": float(i * 0.7),
            "vorne": (i % 4) == 0,
        })
    wolken = []
    for i in range(6):
        unten = i >= 4
        wolken.append({
            "x": float((i * 78) % 360 - 40),
            "y": float((154 + (i % 2) * 8) if unten else (12 + (i % 3) * 8)),
            "vx": (0.35 + (i % 3) * 0.22) * (1.0 if i % 2 == 0 else -1.0),
            "w": 58 + (i % 3) * 20,
            "shade": 85 + (i % 3) * 25,
        })
    sterne = []
    for i in range(28):
        sterne.append({
            "x": (i * 67 + 19) % 314 + 3,
            "y": (i * 41 + 13) % 162 + 5,
            "ph": i * 19,
        })
    return regen, schnee, wolken, sterne


def render_scene(typ: int, temp: float, tmax: float, border, sprites, font, t=1.35, frame=18):
    blitz = typ == 7  # freeze a lightning frame for the contact sheet
    cv = Canvas((14, 18, 34) if blitz else (0, 0, 0))
    regen, schnee, wolken, sterne = init_particles()

    # Advance particles a few frames so the still looks lived-in
    for _ in range(10):
        if typ in (1, 2):
            n = 4
            for i in range(n):
                if typ == 1:
                    wolken[i]["x"] += abs(wolken[i]["vx"]) * 0.9
                    if wolken[i]["x"] > 360:
                        wolken[i]["x"] = -55
                else:
                    wolken[i]["x"] += wolken[i]["vx"] * 0.85
                    if wolken[i]["x"] > 365:
                        wolken[i]["x"] = -60
                    if wolken[i]["x"] < -65:
                        wolken[i]["x"] = 360
        if typ in (4, 7):
            for d in regen:
                d["y"] += d["vy"] * (1.3 if typ == 7 else 1.0)
                d["x"] -= d["vy"] * 0.25
                if d["y"] > 176:
                    d["y"] = -12
                    d["x"] = d["x"] + 97
                if d["x"] < 0:
                    d["x"] += 320
                if d["x"] >= 320:
                    d["x"] -= 320
        if typ == 5:
            for f in schnee:
                f["y"] += f["vy"]
                if f["y"] > 174:
                    f["y"] = -6

    if typ == 0:
        for i in range(12):
            ph = math.fmod(t * 0.9 + i * 0.29, 1.0)
            if math.sin(math.pi * ph) > 0.35:
                star4(cv, sterne[i]["x"], sterne[i]["y"], 3 if math.sin(math.pi * ph) > 0.78 else 2, (255, 225, 110))
    elif typ == 1:
        for i in range(4):
            mini_wolke(cv, int(wolken[i]["x"]), int(wolken[i]["y"]), wolken[i]["w"], (210, 220, 235))
    elif typ == 2:
        for i in range(4):
            sh = wolken[i]["shade"]
            mini_wolke(cv, int(wolken[i]["x"]), int(wolken[i]["y"]), wolken[i]["w"], (sh, sh + 4, sh + 12))
    elif typ == 3:
        for i in range(6):
            cx = 160.0 + math.sin(t * (0.45 + i * 0.11) + i * 1.4) * (78.0 + i * 10.0)
            by = 10 + i * 26
            bw = 210 + (i % 3) * 42
            fc = (75, 92, 108) if i % 2 == 0 else (52, 68, 82)
            cv.fill_round_rect(int(cx) - bw // 2, by, bw, 12, 6, fc)
    elif typ in (4, 7):
        wolken_col = (68, 72, 92) if typ == 7 else (82, 96, 120)
        mini_wolke(cv, 46, 16, 62, wolken_col)
        mini_wolke(cv, 148, 12, 70, wolken_col)
        mini_wolke(cv, 214, 18, 50, wolken_col)
        tropf_back = (70, 145, 225) if typ == 7 else (45, 125, 210)
        for d in regen:
            if not d["vorne"]:
                x0, y0, ln = int(d["x"]), int(d["y"]), int(d["len"])
                cv.line(x0, y0, x0 - ln // 4, y0 + ln, tropf_back)
        if typ == 7 and blitz:
            bx = 156 if frame % 2 else 72
            bcol = (255, 245, 130)
            cv.line(bx, 8, bx - 18, 46, bcol)
            cv.line(bx - 18, 46, bx + 8, 46, bcol)
            cv.line(bx + 8, 46, bx - 22, 98, bcol)
            cv.line(bx - 22, 98, bx + 6, 98, bcol)
            cv.line(bx + 6, 98, bx - 16, 148, bcol)
            cv.line(bx + 1, 8, bx - 17, 46, (255, 255, 255))
            cv.line(bx - 21, 98, bx - 15, 148, (255, 255, 255))
    elif typ == 5:
        for f in schnee:
            if not f["vorne"]:
                fx = int(f["x"] + math.sin(t * 1.8 + f["ph"]) * 6.0) % 320
                cv.fill_circle(fx, int(f["y"]), 1, (165, 215, 245))
    elif typ == 6:
        eis = (95, 200, 255)
        eis_ecke(cv, 0, 0, 1, 1, eis)
        eis_ecke(cv, 0, 171, 1, -1, eis)
        eis_ecke(cv, 319, 171, -1, -1, eis)
        for i in range(12):
            ph = math.fmod(t * 1.1 + i * 0.23, 1.0)
            if math.sin(math.pi * ph) > 0.4:
                kristall(cv, sterne[i]["x"], sterne[i]["y"], 3, (180, 238, 255))
    elif typ == 8:
        cv.fill_circle(26, 26, 14, (255, 224, 115))
        cv.fill_circle(33, 22, 12, (0, 0, 0))
        for s in sterne:
            twinkle = 0.5 + 0.5 * math.sin(t * 2.5 + s["ph"])
            if twinkle > 0.78:
                star4(cv, s["x"], s["y"], 2, (245, 245, 255))
            elif twinkle > 0.35:
                cv.pixel(s["x"], s["y"], (160, 185, 235))
        cv.line(140, 66, 156, 60, (255, 248, 195))
        cv.fill_circle(140, 66, 1, (255, 255, 255))

    sp = sprites[SPRITE_FOR[typ]]
    dx = 0
    dy = int(round(math.sin(t * 2.2) * 2.0))
    if typ == 6:
        dx = 2 if frame & 1 else -2
    if typ == 7 and blitz:
        dy = -3
    sx0 = sp["base_x"] + dx
    sy0 = sp["base_y"] + dy
    blit_sprite(cv, sp, sx0, sy0)

    if typ in (4, 7):
        tropf_front = (135, 215, 255)
        umbrella_l = sx0 + 4
        umbrella_r = sx0 + sp["w"] - 4
        umbrella_t = sy0 + 2
        umbrella_b = sy0 + sp["h"] * 38 // 100
        for d in regen:
            if not d["vorne"]:
                continue
            x0, y0, ln = int(d["x"]), int(d["y"]), int(d["len"])
            if typ == 4 and umbrella_l <= x0 <= umbrella_r and umbrella_t <= y0 <= umbrella_b:
                cv.pixel(x0 - 3, y0 - 2, (255, 255, 255))
                cv.pixel(x0 + 3, y0 - 2, tropf_front)
            else:
                cv.line(x0, y0, x0 - ln // 4, y0 + ln, tropf_front)
    elif typ == 5:
        for f in schnee:
            if not f["vorne"]:
                continue
            fx = int(f["x"] + math.sin(t * 2.1 + f["ph"]) * 8.0) % 320
            kristall(cv, fx, int(f["y"]), 3, (255, 255, 255))
        if tmax <= 0.0 or temp <= 0.0:
            eis = (110, 215, 255)
            eis_ecke(cv, 0, 0, 1, 1, eis)
            eis_ecke(cv, 0, 171, 1, -1, eis)
            eis_ecke(cv, 319, 171, -1, -1, eis)
    elif typ == 3:
        mx1 = 160 + int(round(math.sin(t * 0.9) * 48.0))
        cv.fill_round_rect(mx1 - 78, 150, 156, 7, 3, (105, 128, 142))
        mx2 = 160 + int(round(math.sin(t * 0.7 + 1.7) * 56.0))
        cv.fill_round_rect(mx2 - 64, 18, 128, 6, 3, (88, 108, 122))
    elif typ == 6:
        q = 0.45
        ax = sx0 + sp["w"] // 2 + int(round(q * 16.0))
        ay = sy0 + sp["h"] * 78 // 100 - int(round(q * 20.0))
        br = int(220 - q * 140)
        cv.fill_circle(ax, ay, 4 + int(q * 4), (br, br + 20, 255))
        cv.fill_circle(ax + 6, ay - 2, 3 + int(q * 3), (br, br + 20, 255))
    elif typ == 0:
        left_x = sx0 + sp["w"] * 28 // 100
        right_x = sx0 + sp["w"] * 72 // 100
        lens_y = sy0 + sp["h"] * 42 // 100
        star4(cv, left_x, lens_y, 4, (255, 255, 255))
        star4(cv, right_x, lens_y, 3, (255, 235, 130))

    draw_pill(cv, tmax, border, font)
    return cv.im


def main() -> None:
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    sprites = parse_sprites(SPRITE_HEADER)
    font = ImageFont.truetype(resolve_font(), 32)
    gap = 8
    label_h = 18
    sheet = Image.new("RGB", (W * 3 + gap * 4, (H + label_h) * 3 + gap * 4), (18, 20, 26))
    dr = ImageDraw.Draw(sheet)
    label_font = ImageFont.truetype(resolve_font(), 14)
    for i, (name, typ, temp, tmax, border) in enumerate(SCENES):
        r, c = divmod(i, 3)
        x = gap + c * (W + gap)
        y = gap + r * (H + label_h + gap)
        dr.text((x, y), f"{typ}  {name}   tmax {int(round(tmax))}°", font=label_font, fill=(220, 224, 234))
        scene = render_scene(typ, temp, tmax, border, sprites, font)
        sheet.paste(scene, (x, y + label_h))
        scene.save(f"/tmp/wx_scene_{typ}.png")
    sheet.save(OUT_PATH)
    print(f"Saved {OUT_PATH}")


if __name__ == "__main__":
    main()
