"""Generate high-resolution Century Gothic Bold GFXfont headers and preview."""

import math
import os
import re
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TTF_PATH = r"C:\Windows\Fonts\GOTHICB.TTF"
OUT_DIR = os.path.join(ROOT, "fonts")
WOERTER_PATH = os.path.join(ROOT, "woerter.h")
PREVIEW_PATH = (
    r"C:\Users\chris\.gemini\antigravity\brain\0e51596a-80b8-40fd-8c74-3b3a9de1cca1"
    r"\scratch\reading_preview.png"
)

SIZES = [
    {"size": 116, "cap_h": 85, "syl_gap": 6, "arc_gap": 10, "arc_depth": 26, "arc_r": 3},
    {"size": 98,  "cap_h": 72, "syl_gap": 6, "arc_gap": 10, "arc_depth": 26, "arc_r": 3},
    {"size": 84,  "cap_h": 62, "syl_gap": 5, "arc_gap": 10, "arc_depth": 25, "arc_r": 3},
    {"size": 70,  "cap_h": 52, "syl_gap": 4, "arc_gap": 10, "arc_depth": 24, "arc_r": 3},
]

FIRST_CHAR = 0x41  # 'A'
LAST_CHAR = 0x7A   # 'z'


def generate_gfx_font(size: int) -> tuple[str, dict[str, dict]]:
    """Render glyphs for size and return (header_text, glyph_metrics)."""
    font = ImageFont.truetype(TTF_PATH, size)
    asc, desc = font.getmetrics()
    y_advance = min(255, asc + desc)

    bitmaps = bytearray()
    glyphs = []
    metrics = {}

    for code in range(FIRST_CHAR, LAST_CHAR + 1):
        ch = chr(code)
        if 0x5B <= code <= 0x60:
            glyphs.append((len(bitmaps), 0, 0, 0, 0, 0, ch))
            continue

        left, top, right, bottom = font.getbbox(ch, anchor="ls")
        w = max(0, right - left)
        h = max(0, bottom - top)
        xo = left
        yo = top
        x_adv = max(w, int(round(font.getlength(ch))))

        assert len(bitmaps) <= 65535, f"{ch} bitmapOffset overflow: {len(bitmaps)}"
        assert 0 <= w <= 255, f"{ch} width out of range: {w}"
        assert 0 <= h <= 255, f"{ch} height out of range: {h}"
        assert 0 <= x_adv <= 255, f"{ch} xAdvance out of range: {x_adv}"
        assert -128 <= xo <= 127, f"{ch} xOffset out of range: {xo}"
        assert -128 <= yo <= 127, f"{ch} yOffset out of range: {yo}"

        bm_offset = len(bitmaps)
        img = Image.new("L", (max(1, w), max(1, h)), 0)
        draw = ImageDraw.Draw(img)
        draw.text((-left, -top), ch, font=font, fill=255, anchor="ls")

        bit_acc = 0
        bit_cnt = 0
        px = img.load()
        for yy in range(h):
            for xx in range(w):
                bit_acc = (bit_acc << 1) | (1 if px[xx, yy] >= 128 else 0)
                bit_cnt += 1
                if bit_cnt == 8:
                    bitmaps.append(bit_acc)
                    bit_acc = 0
                    bit_cnt = 0
        if bit_cnt > 0:
            bitmaps.append(bit_acc << (8 - bit_cnt))

        glyphs.append((bm_offset, w, h, x_adv, xo, yo, ch))
        metrics[ch] = {
            "w": w, "h": h, "xAdv": x_adv, "xo": xo, "yo": yo, "img": img
        }

    assert len(bitmaps) <= 65535, f"Total bitmap size overflow: {len(bitmaps)}"

    name = f"ReadingFont{size}"
    lines = [
        "#pragma once",
        "#include <Arduino_GFX_Library.h>",
        "",
        f"const uint8_t {name}Bitmaps[] PROGMEM = {{",
    ]
    for i in range(0, len(bitmaps), 12):
        chunk = ", ".join(f"0x{b:02X}" for b in bitmaps[i:i + 12])
        lines.append(f"  {chunk},")
    lines.append("};")
    lines.append("")
    lines.append(f"const GFXglyph {name}Glyphs[] PROGMEM = {{")
    for bm_off, w, h, x_adv, xo, yo, ch in glyphs:
        lines.append(
            f"  {{ {bm_off:5d}, {w:3d}, {h:3d}, {x_adv:3d}, {xo:4d}, {yo:4d} }}, // 0x{ord(ch):02X} '{ch}'"
        )
    lines.append("};")
    lines.append("")
    lines.append(f"const GFXfont {name} PROGMEM = {{")
    lines.append(f"  (uint8_t *){name}Bitmaps, (GFXglyph *){name}Glyphs,")
    lines.append(f"  0x{FIRST_CHAR:02X}, 0x{LAST_CHAR:02X}, {y_advance}")
    lines.append("};")
    lines.append("")
    lines.append(f"// Approx. {len(bitmaps) + len(glyphs) * 7} bytes")
    lines.append("")

    return "\n".join(lines), metrics


def load_words() -> list[list[str]]:
    text = open(WOERTER_PATH, encoding="utf-8").read()
    block = re.search(r"const Wort WOERTER\[\]\s*=\s*\{([\s\S]*?)\};", text).group(1)
    words = []
    for m in re.finditer(
        r'\{\s*\{\s*"([^"]+)"\s*,\s*"([^"]+)"\s*,\s*(?:"([^"]+)"|nullptr)\s*\}\s*,\s*([23])\s*\}',
        block,
    ):
        syls = [m.group(1), m.group(2)] + ([m.group(3)] if m.group(4) == "3" else [])
        words.append(syls)
    return words


def render_word(
    canvas: Image.Image,
    ox: int,
    oy: int,
    syls: list[str],
    cfg: dict,
    metrics: dict[str, dict],
) -> None:
    """Simulate exact Arduino_GFX drawing on a 320x172 tile."""
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((ox, oy, ox + 319, oy + 171), fill=(0, 0, 0))
    syl_w = [sum(metrics[c]["xAdv"] for c in s) for s in syls]
    total_w = sum(syl_w) + (len(syls) - 1) * cfg["syl_gap"]

    total_h = cfg["cap_h"] + cfg["arc_gap"] + cfg["arc_depth"] + cfg["arc_r"]
    top_y = max(6, (172 - total_h) // 2)
    base_y = top_y + cfg["cap_h"]
    cur_x = max(4, (320 - total_w) // 2)

    colors = [(80, 185, 255), (255, 105, 105)]
    for idx, syl in enumerate(syls):
        col = colors[idx % 2]
        x = cur_x
        for ch in syl:
            g = metrics[ch]
            px = g["img"].load()
            for yy in range(g["h"]):
                for xx in range(g["w"]):
                    if px[xx, yy] >= 128:
                        dx = ox + x + g["xo"] + xx
                        dy = oy + base_y + g["yo"] + yy
                        if ox <= dx < ox + 320 and oy <= dy < oy + 172:
                            canvas.putpixel((dx, dy), col)
            x += g["xAdv"]
        # Draw syllable arc matching zeichneSilbenbogen
        x1 = cur_x + 4
        x2 = cur_x + syl_w[idx] - 4
        arc_top = base_y + cfg["arc_gap"]
        r = cfg["arc_r"]
        if x2 > x1 + 4:
            span = x2 - x1
            for ax in range(x1, x2 + 1):
                t = (ax - x1) / span
                ay = arc_top + int(round(cfg["arc_depth"] * math.sin(math.pi * t)))
                draw.ellipse((ox + ax - r, oy + ay - r, ox + ax + r, oy + ay + r), fill=col)
        cur_x += syl_w[idx] + cfg["syl_gap"]


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(PREVIEW_PATH), exist_ok=True)

    all_metrics = {}
    for cfg in SIZES:
        s = cfg["size"]
        hdr, metrics = generate_gfx_font(s)
        out_path = os.path.join(OUT_DIR, f"ReadingFont{s}.h")
        with open(out_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(hdr)
        all_metrics[s] = metrics
        print(f"Wrote {out_path} ({os.path.getsize(out_path)} bytes)")

    words = load_words()
    dist = {cfg["size"]: [] for cfg in SIZES}
    overflow = []
    vclip = []

    for syls in words:
        picked = None
        for cfg in SIZES:
            m = all_metrics[cfg["size"]]
            syl_w = [sum(m[c]["xAdv"] for c in sy) for sy in syls]
            total_w = sum(syl_w) + (len(syls) - 1) * cfg["syl_gap"]
            if total_w <= 306:
                picked = (cfg, total_w)
                break
        if not picked:
            overflow.append(("-".join(syls), total_w))
            continue

        cfg, total_w = picked
        dist[cfg["size"]].append(("-".join(syls), total_w))
        m = all_metrics[cfg["size"]]
        total_h = cfg["cap_h"] + cfg["arc_gap"] + cfg["arc_depth"] + cfg["arc_r"]
        top_y = max(6, (172 - total_h) // 2)
        base_y = top_y + cfg["cap_h"]
        min_y = min(base_y + m[c]["yo"] for sy in syls for c in sy)
        max_glyph_y = max(base_y + m[c]["yo"] + m[c]["h"] - 1 for sy in syls for c in sy)
        arc_bottom = base_y + cfg["arc_gap"] + cfg["arc_depth"] + cfg["arc_r"]
        if min_y < 0 or arc_bottom >= 172 or max_glyph_y >= base_y + cfg["arc_gap"]:
            vclip.append(("-".join(syls), cfg["size"], min_y, max_glyph_y, arc_bottom))

    print(f"Checked {len(words)} words:")
    for cfg in SIZES:
        s = cfg["size"]
        items = dist[s]
        ex = ", ".join(f"{w}({px}px)" for w, px in items[:5])
        print(f"  Size {s}: {len(items)} words | {ex}")
    print(f"Overflows (>306px): {overflow}")
    print(f"Vertical clips / overlaps: {vclip}")

    # Render 2x2 composite of 320x172 tiles
    samples = [
        (["O", "ma"], SIZES[0]),
        (["La", "ma"], SIZES[1]),
        (["Sa", "la", "mi"], SIZES[2]),
        (["Som", "mer"], SIZES[3]),
    ]
    preview = Image.new("RGB", (650, 354), (40, 40, 46))
    coords = [(0, 0), (330, 0), (0, 182), (330, 182)]
    for (syls, cfg), (ox, oy) in zip(samples, coords):
        render_word(preview, ox, oy, syls, cfg, all_metrics[cfg["size"]])
    preview.save(PREVIEW_PATH)
    print(f"Saved preview to {PREVIEW_PATH}")


if __name__ == "__main__":
    main()
