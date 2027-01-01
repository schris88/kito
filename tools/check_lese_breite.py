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

# name, sylGap, arcRadius, capH, arcGap, arcDepth. Gaps scale with the font.
FONTS = [
    ("ReadingFont116", 7, 3, 83, 10, 26),
    ("ReadingFont98", 6, 3, 70, 10, 26),
    ("ReadingFont84", 5, 3, 60, 10, 25),
    ("ReadingFont70", 4, 3, 51, 10, 24),
    ("ReadingFont64", 4, 2, 46, 8, 20),
    ("ReadingFont56", 3, 2, 41, 8, 19),
    ("ReadingFont52", 3, 2, 38, 7, 18),
    ("ReadingFont48", 3, 2, 35, 7, 16),
    ("ReadingFont42", 2, 2, 29, 6, 14),
    ("ReadingFont38", 2, 2, 27, 5, 13),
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


def largest_fitting(font_data, parts: list[str]) -> tuple[int, int]:
    """Largest font whose ink span fits, independent of choose()."""
    for i, (glyphs, gap, arc_r, _name) in enumerate(font_data):
        left, right = line_span(glyphs, parts, gap, arc_r)
        if right - left <= SAFE_W:
            return i, right - left
    glyphs, gap, arc_r, _name = font_data[-1]
    left, right = line_span(glyphs, parts, gap, arc_r)
    return len(font_data) - 1, right - left


def syllable_pool(units: list[str], art: str) -> list[str]:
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
    pool = []
    for onset in onsets:
        for vowel in vowels:
            for coda in codas:
                raw = "".join(lower_unit(u) for u in (*onset, vowel, *coda))
                if len(raw.encode("utf-8")) > 11:
                    continue
                pool.append(cap_first(raw))
    return pool


def quatsch_sample(units: list[str], art: str, smin: int, smax: int, count: int, seed: int) -> list[list[str]]:
    import random
    pool = syllable_pool(units, art)
    rng = random.Random(seed)
    out = []
    if not pool:
        return out
    for _ in range(count):
        n = rng.randint(smin, smax)
        out.append([rng.choice(pool) for _ in range(n)])
    return out


def fill_bucket(ratio: float) -> str:
    if ratio < 0.50:
        return "<50%"
    if ratio < 0.70:
        return "50–70%"
    if ratio < 0.85:
        return "70–85%"
    if ratio < 0.95:
        return "85–95%"
    return "95–100%"


def audit_line(font_data, parts: list[str], label: str, stats: dict) -> None:
    fi, width = choose(font_data, parts)
    best_i, best_w = largest_fitting(font_data, parts)
    stats["n"] += 1
    stats["fills"].append(width / SAFE_W)
    stats["by_font"][fi] = stats["by_font"].get(fi, 0) + 1
    if fi > stats["smallest_i"]:
        stats["smallest_i"] = fi
        stats["smallest_ex"] = []
    if fi == stats["smallest_i"] and len(stats["smallest_ex"]) < 6:
        stats["smallest_ex"].append(f"{label} {width}px {width / SAFE_W:.3f}")
    if best_i < fi:
        stats["skipped"].append(
            f"{label}: gewählt {FONTS[fi][0]} {width}px, "
            f"{FONTS[best_i][0]} hätte mit {best_w}px gepasst"
        )
    if width > SAFE_W and label.startswith("Wort "):
        stats["overflow"].append(f"{label} {width}px {FONTS[fi][0]}")


def main() -> int:
    font_data = []
    for name, gap, arc_r, _cap, _ag, _ad in FONTS:
        font_data.append((load_glyphs(name), gap, arc_r, name))
    words = load_words()
    print(f"Safe ink width: {SAFE_W} px (pixels {SAFE_L}..{SAFE_R})")
    print(f"Woerter: {len(words)}")

    settings = [
        ("Werkseinstellung: O I U A E + M L S W R N P, 2–3 Silben, mittel", mask_from(DEFAULT), 2, 3, "mittel", DEFAULT),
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

    print()
    print("Vorher, Century Gothic, Schriften 116/98/84/70/64/42:")
    print("  Run-na-nal  ReadingFont42  190px  Füllung 0.653")
    print("  Um-ar-men   ReadingFont42  198px  Füllung 0.680")
    for parts, label in ((["Run", "na", "nal"], "Runnanal"), (["Um", "ar", "men"], "Umarmen")):
        fi, width = choose(font_data, parts)
        print(f"Nachher {label}: {width}px {FONTS[fi][0]}  Füllung {width / SAFE_W:.3f}  {'-'.join(parts)}")
        for i, (glyphs, gap, arc_r, name) in enumerate(font_data):
            left, right = line_span(glyphs, parts, gap, arc_r)
            span = right - left
            fit = "passt" if span <= SAFE_W else "zu breit"
            print(f"  {name:16s} {span:3d}px  {fit}")

    stats = {
        "n": 0,
        "fills": [],
        "by_font": {},
        "smallest_i": 0,
        "smallest_ex": [],
        "skipped": [],
        "overflow": [],
    }
    for parts, _n in words:
        audit_line(font_data, parts, "Wort " + "".join(parts), stats)
    samples = []
    samples += [("Quatsch " + "".join(p), p) for p in quatsch_sample(DEFAULT, "mittel", 2, 3, 8000, 1)]
    samples += [("Quatsch " + "".join(p), p) for p in quatsch_sample(UNITS, "lang", 1, 4, 12000, 2)]
    for label, parts in samples:
        audit_line(font_data, parts, label, stats)

    buckets = {"<50%": 0, "50–70%": 0, "70–85%": 0, "85–95%": 0, "95–100%": 0}
    for ratio in stats["fills"]:
        buckets[fill_bucket(ratio)] += 1
    print()
    print(f"Füllung über {stats['n']} Zeilen (alle echten Wörter plus Quatsch-Stichprobe):")
    for name, count in buckets.items():
        print(f"  {name:8s} {count:5d}")
    print("Gewählte Schrift:")
    for i, (name, *_rest) in enumerate(FONTS):
        print(f"  {name:16s} {stats['by_font'].get(i, 0):5d}")
    print(
        f"Kleinste noch benutzte Schrift: {FONTS[stats['smallest_i']][0]}  "
        f"Beispiele: {', '.join(stats['smallest_ex'])}"
    )

    maerchen = next(parts for parts, _n in words if parts == ["Mär", "chen"])
    fi, width = choose(font_data, maerchen)
    print()
    print(f"Märchen: {width}px {FONTS[fi][0]}  {'-'.join(maerchen)}")
    if longest_max:
        print(f"Längstes Maximum-Wort: {longest_max[2]} {longest_max[0]}px {FONTS[longest_max[1]][0]}")
    if stats["skipped"]:
        print(f"GROESSERE SCHRIFT HAETTE GEPASST: {len(stats['skipped'])}")
        for line in stats["skipped"][:12]:
            print(" ", line)
        return 1
    if overflow or stats["overflow"]:
        print(f"OVERFLOW {overflow + len(stats['overflow'])}")
        return 1
    print("Alle gemessenen Zeilen passen in den Rand, und keine größere Schrift hätte gepasst.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
