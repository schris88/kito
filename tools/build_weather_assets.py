"""Build RLE weather anime eye+accessory sprites (weather_sprites.h) and WeatherTempFont.h."""

from collections import deque
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KF_DIR = os.path.join(ROOT, "assets", "keyframes")
SPRITE_HEADER = os.path.join(ROOT, "weather_sprites.h")
FONT_HEADER = os.path.join(ROOT, "fonts", "WeatherTempFont.h")
PREVIEW_PATH = os.path.join(ROOT, "scratch", "weather_sprites_preview.png")

SCREEN_W, SCREEN_H = 320, 172
# Full-screen weather cats: fill the 320 px width whenever the accessory silhouette
# still fits in 172 px. Tall scenes (umbrella / beanie) are height-limited instead.
SPRITE_SPECS = [
    # sym, file, max_w, max_h, y_bias (positive = lower), min_top
    # min_top keeps the top-right tmax pill clear of eyes and accessories.
    ("WX_SPR_SUN",     "wx_sun.png",   300, 124, 10, 46),
    ("WX_SPR_NEUTRAL", "neutral.png",  314, 150, 12, 48),
    ("WX_SPR_SLEEPY",  "sleepy.png",   314, 150, 10, 48),
    ("WX_SPR_RAIN",    "wx_rain.png",  280, 124,  4, 46),
    ("WX_SPR_SNOW",    "wx_snow.png",  300, 164,  2,  4),
    ("WX_SPR_FROST",   "wx_frost.png", 280, 122,  4, 46),
    ("WX_SPR_STORM",   "wx_storm.png", 312, 150, 10, 46),
    ("WX_SPR_WOW",     "wow.png",      314, 150, 12, 48),
]

FONT_CANDIDATES = [
    os.environ.get("KITO_WEATHER_FONT", ""),
    r"C:\Windows\Fonts\GOTHICB.TTF",
    "/tmp/fonts/texgyreadventor-bold.otf",
    "/usr/share/fonts/opentype/texgyre/texgyreadventor-bold.otf",
    "/usr/share/fonts/truetype/croscore/Arimo-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/macos/Inter-Bold.ttf",
]


def resolve_font_path() -> str:
    for path in FONT_CANDIDATES:
        if path and os.path.isfile(path):
            return path
    raise FileNotFoundError(
        "No weather TTF/OTF found. Set KITO_WEATHER_FONT to Century Gothic Bold "
        "or a metric-compatible substitute such as TeX Gyre Adventor Bold."
    )


def rgb565(r: int, g: int, b: int) -> int:
    return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)


def floodfill_background_mask(im: Image.Image, thresh: int = 18) -> list[list[bool]]:
    """Return bg[y][x] == True ONLY for exterior dark pixels connected to image borders."""
    w, h = im.size
    px = im.load()
    bg = [[False] * w for _ in range(h)]
    q: deque[tuple[int, int]] = deque()

    def is_dark(x: int, y: int) -> bool:
        r, g, b = px[x, y]
        return r <= thresh and g <= thresh and b <= thresh

    for x in range(w):
        for y in (0, h - 1):
            if not bg[y][x] and is_dark(x, y):
                bg[y][x] = True
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if not bg[y][x] and is_dark(x, y):
                bg[y][x] = True
                q.append((x, y))

    while q:
        x, y = q.popleft()
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < w and 0 <= ny < h and not bg[ny][nx] and is_dark(nx, ny):
                bg[ny][nx] = True
                q.append((nx, ny))
    return bg


def extract_sprite(sym: str, fname: str, max_w: int, max_h: int, y_bias: int, min_top: int = 2) -> dict:
    src = Image.open(os.path.join(KF_DIR, fname)).convert("RGB")
    sw, sh = src.size
    bg = floodfill_background_mask(src, thresh=18)

    # Tight bounding box around foreground pixels
    xs = [x for y in range(sh) for x in range(sw) if not bg[y][x]]
    ys = [y for y in range(sh) for x in range(sw) if not bg[y][x]]
    x0, x1 = min(xs), max(xs) + 1
    y0, y1 = min(ys), max(ys) + 1

    # Convert to RGBA so bilinear/lanczos scaling preserves smooth exterior silhouette
    rgba = Image.new("RGBA", (x1 - x0, y1 - y0))
    spx = src.load()
    rpx = rgba.load()
    for yy in range(y1 - y0):
        for xx in range(x1 - x0):
            if not bg[y0 + yy][x0 + xx]:
                r, g, b = spx[x0 + xx, y0 + yy]
                # Preserve interior black/darks strictly opaque and non-zero
                if r < 8 and g < 8 and b < 8:
                    r, g, b = 8, 8, 12
                rpx[xx, yy] = (r, g, b, 255)
            else:
                rpx[xx, yy] = (0, 0, 0, 0)

    cw, ch = rgba.size
    scale = min(max_w / cw, max_h / ch)
    tw = max(8, int(round(cw * scale)))
    th = max(8, int(round(ch * scale)))
    scaled = rgba.resize((tw, th), Image.Resampling.LANCZOS)

    # Extract hard alpha mask after resize (alpha >= 128 -> foreground)
    s_px = scaled.load()
    fg_rgb = Image.new("RGB", (tw, th), (0, 0, 0))
    fg_px = fg_rgb.load()
    fg_mask = [[False] * tw for _ in range(th)]
    for y in range(th):
        for x in range(tw):
            r, g, b, a = s_px[x, y]
            if a >= 128:
                # Un-premultiply dark fringe slightly against black edges cleanly
                fg_mask[y][x] = True
                if r < 8 and g < 8 and b < 8:
                    r, g, b = 8, 8, 12
                fg_px[x, y] = (r, g, b)

    # Quantize ONLY foreground pixels to <= 63 colors (MEDIANCUT, Dither.NONE)
    fg_samples = [
        fg_px[x, y]
        for y in range(th)
        for x in range(tw)
        if fg_mask[y][x]
    ]
    sample_img = Image.new("RGB", (len(fg_samples), 1))
    sample_img.putdata(fg_samples)
    q_ref = sample_img.quantize(colors=63, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    raw_pal = q_ref.getpalette() or []
    pal_entries: list[tuple[int, int, int]] = []
    for i in range(63):
        if i * 3 + 2 < len(raw_pal):
            pal_entries.append((raw_pal[i * 3], raw_pal[i * 3 + 1], raw_pal[i * 3 + 2]))

    # Build a flat palette image for exact nearest-color lookup in Pillow
    pal_img = Image.new("P", (1, 1))
    flat_pal = []
    for r, g, b in pal_entries:
        flat_pal.extend([r, g, b])
    flat_pal.extend([0] * (768 - len(flat_pal)))
    pal_img.putpalette(flat_pal)

    mapped = fg_rgb.quantize(colors=len(pal_entries), palette=pal_img, dither=Image.Dither.NONE)
    m_px = mapped.load()

    indices: list[int] = []
    used_colors = len(pal_entries)
    for y in range(th):
        for x in range(tw):
            if fg_mask[y][x]:
                c_idx = int(m_px[x, y]) + 1  # 1..63
                if c_idx > used_colors:
                    c_idx = 1
                indices.append(c_idx)
            else:
                indices.append(0)

    pal565 = [0] + [rgb565(r, g, b) for r, g, b in pal_entries]
    encoded = rle_encode(indices)
    decoded = rle_decode(encoded, tw * th)
    assert decoded == indices, f"RLE roundtrip mismatch on {sym}!"

    base_x = (SCREEN_W - tw) // 2
    base_y = (SCREEN_H - th) // 2 + y_bias
    base_y = max(min_top, min(SCREEN_H - 2 - th, base_y))

    return {
        "sym": sym,
        "w": tw,
        "h": th,
        "base_x": base_x,
        "base_y": base_y,
        "pal565": pal565,
        "pal_rgb": [(0, 0, 0)] + pal_entries,
        "data": encoded,
        "indices": indices,
    }


def rle_encode(indices: list[int]) -> bytes:
    """4-mode RLE:
    0..63   : 1 literal pixel (0=skip 1 transparent, 1..63=draw palette[b])
    64..127 : skip (b - 63) transparent pixels (1..64)
    128..191: draw next byte c repeated (b - 126) times (2..65)
    192..255: skip (b - 191) * 16 transparent pixels (16..1024)
    """
    out = bytearray()
    n = len(indices)
    i = 0
    while i < n:
        v = indices[i]
        if v == 0:
            run = 1
            while i + run < n and indices[i + run] == 0:
                run += 1
            rem = run
            while rem >= 16:
                k = min(64, rem // 16)
                out.append(191 + k)
                rem -= k * 16
            while rem > 0:
                k = min(64, rem)
                if k == 1:
                    out.append(0)
                else:
                    out.append(63 + k)
                rem -= k
            i += run
        else:
            run = 1
            while i + run < n and indices[i + run] == v and run < 65:
                run += 1
            if run >= 2:
                out.append(126 + run)
                out.append(v)
                i += run
            else:
                out.append(v)
                i += 1
    return bytes(out)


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
    assert len(out) == expected_len, f"Decoded {len(out)} != {expected_len}"
    return out


def write_weather_sprites_header(sprites: list[dict]) -> int:
    total_bytes = 0
    lines = [
        "#pragma once",
        "#include <Arduino.h>",
        "",
        "// Auto-generated by tools/build_weather_assets.py",
        "// 4-mode RLE (<=63 RGB565 colors + border-floodfilled transparent index 0)",
        "struct WeatherSprite {",
        "  uint16_t w, h;",
        "  int16_t baseX, baseY;",
        "  uint8_t palLen;",
        "  const uint16_t* palette;",
        "  const uint8_t* data;",
        "  uint32_t dataLen;",
        "};",
        "",
    ]

    for sp in sprites:
        sym = sp["sym"]
        pal = sp["pal565"]
        data = sp["data"]
        total_bytes += len(pal) * 2 + len(data)

        lines.append(f"static const uint16_t {sym}_PAL[{len(pal)}] PROGMEM = {{")
        for off in range(0, len(pal), 12):
            chunk = ", ".join(f"0x{c:04X}" for c in pal[off : off + 12])
            lines.append(f"  {chunk},")
        lines.append("};")

        lines.append(f"static const uint8_t {sym}_DATA[{len(data)}] PROGMEM = {{")
        for off in range(0, len(data), 16):
            chunk = ", ".join(f"0x{b:02X}" for b in data[off : off + 16])
            lines.append(f"  {chunk},")
        lines.append("};")

        lines.append(
            f"static const WeatherSprite {sym} = {{ "
            f"{sp['w']}, {sp['h']}, {sp['base_x']}, {sp['base_y']}, "
            f"{len(pal)}, {sym}_PAL, {sym}_DATA, {len(data)} }};"
        )
        lines.append("")

    with open(SPRITE_HEADER, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return total_bytes


def write_weather_temp_font() -> int:
    """Generate compact ~24px Century Gothic Bold Adafruit GFXfont for '-' (0x2D) .. '9' (0x39)."""
    font_path = resolve_font_path()
    font = ImageFont.truetype(font_path, 32)
    first, last = 0x2D, 0x39  # '-' '.' '/' '0'..'9'
    bitmaps = bytearray()
    glyphs = []

    for code in range(first, last + 1):
        ch = chr(code)
        bbox = font.getbbox(ch, anchor="ls")
        adv = int(round(font.getlength(ch)))
        if bbox is None or bbox[2] <= bbox[0] or bbox[3] <= bbox[1]:
            glyphs.append((len(bitmaps), 0, 0, adv, 0, 0))
            continue

        x0, y0, x1, y1 = bbox
        gw, gh = x1 - x0, y1 - y0
        canvas = Image.new("L", (gw + 8, gh + 8), 0)
        dr = ImageDraw.Draw(canvas)
        ox, oy = 4 - x0, 4 - y0
        dr.text((ox, oy), ch, font=font, fill=255, anchor="ls")
        bits_img = canvas.crop((4, 4, 4 + gw, 4 + gh))
        bpx = bits_img.load()

        offset = len(bitmaps)
        acc = 0
        bit_cnt = 0
        for yy in range(gh):
            for xx in range(gw):
                acc = (acc << 1) | (1 if bpx[xx, yy] >= 128 else 0)
                bit_cnt += 1
                if bit_cnt == 8:
                    bitmaps.append(acc)
                    acc = 0
                    bit_cnt = 0
        if bit_cnt > 0:
            bitmaps.append(acc << (8 - bit_cnt))
        glyphs.append((offset, gw, gh, adv, x0, y0))

    lines = [
        "#pragma once",
        "#include <Arduino_GFX_Library.h>",
        "",
        "// Compact Century Gothic Bold font for weather numbers ('-' .. '9'), ~24 px cap height",
        f"const uint8_t WeatherTempFontBitmaps[{len(bitmaps)}] PROGMEM = {{",
    ]
    for off in range(0, len(bitmaps), 12):
        chunk = ", ".join(f"0x{b:02X}" for b in bitmaps[off : off + 12])
        lines.append(f"  {chunk},")
    lines.append("};")
    lines.append("")
    lines.append(f"const GFXglyph WeatherTempFontGlyphs[{len(glyphs)}] PROGMEM = {{")
    for idx, (off, gw, gh, adv, xo, yo) in enumerate(glyphs):
        c = chr(first + idx)
        lines.append(f"  {{ {off:5d}, {gw:3d}, {gh:3d}, {adv:3d}, {xo:4d}, {yo:4d} }}, // '{c}'")
    lines.append("};")
    lines.append("")
    lines.append("const GFXfont WeatherTempFont PROGMEM = {")
    lines.append("  (uint8_t *)WeatherTempFontBitmaps, (GFXglyph *)WeatherTempFontGlyphs,")
    lines.append(f"  0x{first:02X}, 0x{last:02X}, 30")
    lines.append("};")
    lines.append("")

    with open(FONT_HEADER, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return len(bitmaps) + len(glyphs) * 8


def save_preview(sprites: list[dict]) -> None:
    os.makedirs(os.path.dirname(PREVIEW_PATH), exist_ok=True)
    cw, ch = SCREEN_W, SCREEN_H
    grid = Image.new("RGB", (cw * 3 + 16, (ch + 20) * 3 + 8), (28, 30, 38))
    gdr = ImageDraw.Draw(grid)
    bg_test = (8, 12, 22)

    for idx, sp in enumerate(sprites):
        r, c = divmod(idx, 3)
        x0 = 4 + c * (cw + 4)
        y0 = 4 + r * (ch + 20)
        gdr.text((x0 + 4, y0 + 2), f"{sp['sym']} ({sp['w']}x{sp['h']}, {len(sp['data'])} B)", fill=(225, 228, 240))
        card = Image.new("RGB", (cw, ch), bg_test)
        cpx = card.load()
        pal = sp["pal_rgb"]
        tw, th = sp["w"], sp["h"]
        bx, by = sp["base_x"], sp["base_y"]
        indices = sp["indices"]
        for py in range(th):
            for px in range(tw):
                v = indices[py * tw + px]
                if v != 0:
                    dx, dy = bx + px, by + py
                    if 0 <= dx < cw and 0 <= dy < ch:
                        cpx[dx, dy] = pal[v]
        grid.paste(card, (x0, y0 + 16))

    x0 = 4 + 2 * (cw + 4)
    y0 = 4 + 2 * (ch + 20)
    gdr.text((x0 + 4, y0 + 2), "WeatherTempFont check", fill=(225, 228, 240))
    fcard = Image.new("RGB", (cw, ch), (0, 0, 0))
    fdr = ImageDraw.Draw(fcard)
    tf = ImageFont.truetype(resolve_font_path(), 32)
    fdr.text((24, 100), "-12  8  26", font=tf, fill=(255, 255, 255), anchor="ls")
    grid.paste(fcard, (x0, y0 + 16))

    grid.save(PREVIEW_PATH)
    print(f"Saved preview to {PREVIEW_PATH}")


def main() -> None:
    sprites = [extract_sprite(sym, fn, mw, mh, yb, mt) for sym, fn, mw, mh, yb, mt in SPRITE_SPECS]
    for sp in sprites:
        print(
            f"{sp['sym']:16s}: {sp['w']:3d}x{sp['h']:3d} @ ({sp['base_x']:2d},{sp['base_y']:2d}) "
            f"| colors={len(sp['pal565'])-1:2d} | {len(sp['data']):5d} B"
        )
    total_sprite_bytes = write_weather_sprites_header(sprites)
    print(f"Total weather_sprites.h payload: {total_bytes_fmt(total_sprite_bytes)}")
    assert total_sprite_bytes <= 180_000, f"Weather sprites exceeded 180 KB budget: {total_sprite_bytes}"

    font_bytes = write_weather_temp_font()
    print(f"Wrote {FONT_HEADER} (~{font_bytes} bytes) using {resolve_font_path()}")
    save_preview(sprites)


def total_bytes_fmt(n: int) -> str:
    return f"{n} bytes ({n/1024:.1f} KB)"


if __name__ == "__main__":
    main()
