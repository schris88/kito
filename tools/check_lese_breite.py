#!/usr/bin/env python3
"""Measure reading-line ink against the edge-bar safe area.

Reports the longest real words and the widest Quatsch lines for the default
settings and the widest parent settings, and which ReadingFont each one gets.
"""

from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_woerter import (  # noqa: E402
    CHART,
    DEFAULT,
    UNITS,
    VOWELS,
    load_words,
    word_matches,
    mask_from,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(ROOT, "fonts")

# Matches kito_edge.h after the tighter straight-edge inset.
EDGE_INNER_L = 6
EDGE_INNER_R = 314
SAFE_L = EDGE_INNER_L + 9
SAFE_R = EDGE_INNER_R - 9
SAFE_W = SAFE_R - SAFE_L + 1

FONTS = [
    ("ReadingFont116", 6, 3),
    ("ReadingFont98", 6, 3),
    ("ReadingFont84", 5, 3),
    ("ReadingFont70", 4, 3),
    ("ReadingFont64", 4, 3),
    ("ReadingFont42", 3, 2),
]

VOWEL_UNITS = ["O", "I", "U", "A", "E", "AU", "EI", "EU", "Ü", "Ö", "Ä"]
CONS_UNITS = [
    "M", "L", "S", "W", "R", "F", "N", "T", "H", "D",
    "SCH", "K", "Z", "P", "G", "J", "CH", "B",
    "C", "Q", "V", "X", "Y", "ß",
]


def load_glyphs(name: str) -> dict[int, tuple[int, int, int]]:
    text = open(os.path.join(FONT_DIR, name + ".h"), encoding="utf-8").read()
    glyphs = {}
    for m in re.finditer(
        r"\{\s*(\d+),\s*(-?\d+),\s*(-?\d+),\s*(-?\d+),\s*(-?\d+),\s*(-?\d+)\s*\},\s*//\s*0x([0-9A-Fa-f]+)",
        text,
    ):
        width = int(m.group(2))
        adv = int(m.group(4))
        xoff = int(m.group(5))
        cp = int(m.group(7), 16)
        glyphs[cp] = (width, adv, xoff)
    return glyphs


def utf8_to_latin(s: str) -> list[int]:
    out = []
    data = s.encode("utf-8")
    i = 0
    while i < len(data):
        c = data[i]
        if c < 0x80:
            out.append(c)
            i += 1
        elif c == 0xC3 and i + 1 < len(data):
            out.append(data[i + 1] + 0x40)
            i += 2
        else:
            out.append(c)
            i += 1
    return out


def syl_span(glyphs, text: str) -> tuple[int, int, int]:
    cursor = 0
    left = right = 0
    seen = False
    for cp in utf8_to_latin(text):
        g = glyphs.get(cp)
        if not g or g[0] == 0:
            continue
        width, adv, xoff = g
        l = cursor + xoff
        r = l + width
        if not seen:
            left, right, seen = l, r, True
        else:
            left = min(left, l)
            right = max(right, r)
        cursor += adv
    return (left, right, cursor) if seen else (0, 0, 0)


def line_span(glyphs, parts: list[str], gap: int, arc_r: int) -> tuple[int, int]:
    cursor = 0
    left = right = 0
    seen = False
    for part in parts:
        sl, sr, adv = syl_span(glyphs, part)
        l, r = cursor + sl, cursor + sr
        if adv > 4:
            l = min(l, cursor + 4 - arc_r)
            r = max(r, cursor + adv - 4 + arc_r)
        if not seen:
            left, right, seen = l, r, True
        else:
            left = min(left, l)
            right = max(right, r)
        cursor += adv + gap
    return left, right


def choose(font_data, parts: list[str]) -> tuple[int, int]:
    for i, (glyphs, gap, arc_r, _name) in enumerate(font_data):
        left, right = line_span(glyphs, parts, gap, arc_r)
        if right - left <= SAFE_W:
            return i, right - left
    glyphs, gap, arc_r, _name = font_data[-1]
    left, right = line_span(glyphs, parts, gap, arc_r)
    return len(font_data) - 1, right - left


def cap_first(syl: str) -> str:
    if not syl:
        return syl
    if syl[0] in "äöü":
        return {"ä": "Ä", "ö": "Ö", "ü": "Ü"}[syl[0]] + syl[1:]
    return syl[0].upper() + syl[1:]


def lower_unit(unit: str) -> str:
    return {"Ä": "ä", "Ö": "ö", "Ü": "ü"}.get(unit, unit.lower() if unit != "ß" else "ß")


def widest_syllables(font_data, units: list[str], art: str, limit: int = 12) -> list[str]:
    vowels = [u for u in VOWEL_UNITS if u in units]
    cons = [u for u in CONS_UNITS if u in units]
    if not vowels:
        return []
    onsets = [()]
    if cons:
        onsets += [(c,) for c in cons]
        if art == "lang":
            onsets += [(a, b) for a in cons for b in cons]
    codas = [()]
    if cons and art != "kurz":
        codas += [(c,) for c in cons]
        if art == "lang":
            codas += [(a, b) for a in cons for b in cons]
    best: list[tuple[int, str]] = []
    glyphs = font_data[0][0]
    for onset in onsets:
        for vowel in vowels:
            for coda in codas:
                raw = "".join(lower_unit(u) for u in (*onset, vowel, *coda))
                if len(raw.encode("utf-8")) > 11:
                    continue
                text = cap_first(raw)
                _l, _r, adv = syl_span(glyphs, text)
                width = _r - _l
                if len(best) < limit or width > best[-1][0]:
                    best.append((width, text))
                    best.sort(key=lambda item: -item[0])
                    best = best[:limit]
    return [text for _w, text in best]


def widest_quatsch(font_data, units: list[str], art: str, n_syl: int) -> tuple[list[str], int, int]:
    tops = widest_syllables(font_data, units, art)
    if not tops:
        return [], 0, 0
    best_parts: list[str] = []
    best_w = -1
    best_fi = 0
    for first in tops[:6]:
        rest = tops[:4]
        combo = [first] + [rest[i % len(rest)] for i in range(n_syl - 1)]
        fi, width = choose(font_data, combo)
        if width > best_w:
            best_parts, best_w, best_fi = combo, width, fi
    return best_parts, best_fi, best_w


def report(title: str, rows: list[tuple[int, int, str, list[str]]]) -> None:
    print(title)
    for width, fi, word, parts in rows[:8]:
        print(f"  {width:3d}px  {FONTS[fi][0]:16s}  {word}   {'-'.join(parts)}")


def main() -> int:
    font_data = []
    for name, gap, arc_r in FONTS:
        font_data.append((load_glyphs(name), gap, arc_r, name))
    words = load_words()
    print(f"Safe ink width: {SAFE_W} px (pixels {SAFE_L}..{SAFE_R})")
    print(f"Woerter: {len(words)}")

    settings = [
        ("Werkseinstellung: O I U A E + M L S W R N P, 1–3 Silben, mittel", mask_from(DEFAULT), 1, 3, "mittel", DEFAULT),
        ("Maximum: alle Einheiten, 1–4 Silben, lang", mask_from(UNITS), 1, 4, "lang", UNITS),
    ]
    overflow = 0
    longest_max = None
    for title, mask, smin, smax, art, units in settings:
        ranked = []
        for parts, _n in words:
            if not word_matches(parts, mask, smin, smax, art):
                continue
            fi, width = choose(font_data, parts)
            ranked.append((width, fi, "".join(parts), parts))
            if width > SAFE_W:
                overflow += 1
                print("passt nicht:", "".join(parts), width, FONTS[fi][0])
        ranked.sort(key=lambda row: -row[0])
        by_len = sorted(ranked, key=lambda row: (-len(row[2]), -row[0]))
        print()
        print(f"{title}: {len(ranked)} Wörter")
        report("  Breiteste nach der gewählten Schrift:", ranked)
        report("  Längste Wörter:", by_len)
        if title.startswith("Maximum") and by_len:
            longest_max = by_len[0]
        q_rows = []
        for n in range(smin, smax + 1):
            parts, fi, width = widest_quatsch(font_data, units, art, n)
            if parts:
                q_rows.append((width, fi, "".join(parts), parts))
                if width > SAFE_W:
                    print("  Quatsch zu breit, Firmware verwirft solche Wörter:", "".join(parts), width)
        q_rows.sort(key=lambda row: -row[0])
        report("  Breitestes Quatschwort je Silbenzahl:", q_rows[:4])

    maerchen = next(parts for parts, _n in words if parts == ["Mär", "chen"])
    fi, width = choose(font_data, maerchen)
    print()
    print(f"Märchen: {width}px {FONTS[fi][0]}  {'-'.join(maerchen)}")
    if longest_max:
        print(f"Längstes Maximum-Wort: {longest_max[2]} {longest_max[0]}px {FONTS[longest_max[1]][0]}")
    if overflow:
        print(f"OVERFLOW {overflow}")
        return 1
    print("Alle gemessenen Zeilen passen in den Rand.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
