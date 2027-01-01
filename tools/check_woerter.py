#!/usr/bin/env python3
"""Validate woerter.h syllable splits and print match counts for sample settings."""

from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WOERTER = os.path.join(ROOT, "woerter.h")

# Bit order must match kito_cfg.h / the portal.
UNITS = [
    "O", "I", "U", "A", "E",
    "AU", "EI", "EU",
    "Ü", "Ö", "Ä",
    "M", "L", "S", "W", "R", "F", "N", "T", "H", "D",
    "SCH", "K", "Z", "P", "G", "J", "CH", "B",
    "C", "Q", "V", "X", "Y", "ß",
]
UNIT_INDEX = {u: i for i, u in enumerate(UNITS)}
VOWELS = {"O", "I", "U", "A", "E", "AU", "EI", "EU", "Ü", "Ö", "Ä"}
MULTI = ("SCH", "CH", "AU", "EI", "EU")

CHART = UNITS[:29]
WEITERE = UNITS[29:]
# Factory default until NVS has a saved mask: Schreib-Ufo vowels plus M L S W R N P.
DEFAULT = ["O", "I", "U", "A", "E", "M", "L", "S", "W", "R", "N", "P"]


def load_words():
    text = open(WOERTER, encoding="utf-8").read()
    block = re.search(r"const Wort WOERTER\[\]\s*=\s*\{([\s\S]*?)\};", text).group(1)
    words = []
    for ln in block.splitlines():
        if not ln.strip().startswith("{"):
            continue
        parts = re.findall(r'"([^"]*)"', ln)
        n_m = re.search(r"\}\s*,\s*([1234])\s*\}", ln)
        if not parts or not n_m:
            raise SystemExit(f"unparsed word line: {ln}")
        words.append((parts, int(n_m.group(1))))
    return words


def syllable_nuclei(word: str) -> int:
    """Count spoken nuclei. Diphthongs and long vowels are one nucleus; qu-u is not."""
    s = word.casefold().replace("ß", "ss")
    digraphs = ("äu", "au", "ei", "eu", "ai", "ie", "aa", "ee", "oo", "ou")
    vowels = set("aeiouäöü")
    i = 0
    n = 0
    while i < len(s):
        if s[i] == "q" and i + 1 < len(s) and s[i + 1] == "u":
            i += 2
            continue
        if s.startswith(digraphs, i):
            n += 1
            i += 2
            continue
        ch = s[i]
        if ch in vowels or (ch == "y" and i > 0):
            n += 1
        i += 1
    return n


def fold_char(ch: str) -> str:
    return {"ä": "Ä", "ö": "Ö", "ü": "Ü", "ß": "ß"}.get(ch, ch.upper() if ch.isalpha() or ch in "ÄÖÜäöüß" else ch)


def parse_units(text: str) -> list[str] | None:
    s = "".join(fold_char(c) for c in text)
    out = []
    i = 0
    while i < len(s):
        matched = None
        for m in MULTI:
            if s.startswith(m, i):
                matched = m
                break
        if matched:
            out.append(matched)
            i += len(matched)
            continue
        ch = s[i]
        if ch == "ẞ":
            ch = "ß"
        if ch not in UNIT_INDEX and ch not in VOWELS:
            # map remaining latin letters
            if "A" <= ch <= "Z" or ch in "ÄÖÜß":
                out.append(ch)
                i += 1
                continue
            return None
        out.append(ch)
        i += 1
    return out


def classify_syllable(syl: str) -> str | None:
    """Return kurz / mittel / lang, or None if unparsable.

    Rule:
    - Parse units greedily (SCH, CH, AU, EI, EU, then single letters).
    - The nucleus is the first vowel unit (incl. diphthongs and umlauts).
    - Onset = consonant units before the nucleus, coda = after it.
    - A Dehnungs-h directly after the nucleus is ignored (Hah-n / ih / eh).
    - Doubled consonants stay in their own syllable (Son-ne = Son + ne).
    - kurz: onset 0–1 and coda 0
    - mittel: onset 0–1 and coda 0–1
    - lang: any syllable with exactly one nucleus
    """
    units = parse_units(syl)
    if not units:
        return None
    nuc = next((i for i, u in enumerate(units) if u in VOWELS), None)
    if nuc is None:
        return "lang"
    if sum(1 for u in units if u in VOWELS) != 1:
        return "lang"
    onset = units[:nuc]
    coda = units[nuc + 1 :]
    if coda and coda[0] == "H":
        coda = coda[1:]
    if len(onset) <= 1 and len(coda) == 0:
        return "kurz"
    if len(onset) <= 1 and len(coda) <= 1:
        return "mittel"
    return "lang"


ART_RANK = {"kurz": 0, "mittel": 1, "lang": 2}


def mask_from(units: list[str]) -> int:
    m = 0
    for u in units:
        m |= 1 << UNIT_INDEX[u]
    return m


def word_matches(parts: list[str], mask: int, smin: int, smax: int, art: str) -> bool:
    if not (smin <= len(parts) <= smax):
        return False
    need = ART_RANK[art]
    for syl in parts:
        units = parse_units(syl)
        if units is None:
            return False
        for u in units:
            bit = UNIT_INDEX.get(u)
            if bit is None or (mask & (1 << bit)) == 0:
                return False
        kind = classify_syllable(syl)
        if kind is None or ART_RANK[kind] > need:
            return False
    return True


def quatsch_moeglich() -> int:
    """Count distinct Quatsch words the firmware can build for the factory mask.

    Default syllable art is mittel: one onset consonant, one vowel, optional coda.
    """
    vowels = ["o", "i", "u", "a", "e"]
    cons = ["m", "l", "s", "w", "r", "n", "p"]
    syls = [c + v for c in cons for v in vowels]
    syls += [c + v + d for c in cons for v in vowels for d in cons]
    blocked = (
        "SEX", "PORN", "NAZI", "HITLER", "ARSCH", "FICK", "FOTZE", "HURE",
        "SCHEISS", "SCHEISSE", "KACKE", "PISSE", "TITTEN", "SCHWUL", "NEGER",
    )

    def allowed(word: str) -> bool:
        fold = word.upper()
        return not any(b in fold for b in blocked)

    total = sum(1 for s in syls if allowed(s))
    for a in syls:
        for b in syls:
            if allowed(a + b):
                total += 1
            for c in syls:
                if allowed(a + b + c):
                    total += 1
    return total


def main() -> int:
    words = load_words()
    errors = []
    seen = set()
    for parts, n in words:
        if len(parts) != n:
            errors.append(f"n mismatch {parts} n={n}")
        word = "".join(parts)
        key = word.casefold()
        if key in seen:
            errors.append(f"duplicate {word}")
        seen.add(key)
        if not (1 <= n <= 4):
            errors.append(f"bad syllable count {word}")
        for syl in parts:
            if parse_units(syl) is None:
                errors.append(f"unparsable syllable {syl} in {word}")
            if classify_syllable(syl) is None:
                errors.append(f"unclassified {syl} in {word}")
        nuclei = syllable_nuclei(word)
        if nuclei < 1:
            errors.append(f"no syllable nucleus {word}")
        elif nuclei == 1 and (n != 1 or len(parts) != 1):
            errors.append(f"one-syllable word is split {word}: {parts}")
        elif nuclei != 1 and (n < 2 or len(parts) < 2):
            errors.append(f"missing syllable split {word}")

    print(f"Woerter: {len(words)}")

    few = ["M", "L", "A", "O", "I", "E", "U", "N", "R", "S", "T", "H"]
    samples = [
        ("Werkseinstellung O I U A E + M L S W R N P, 1–3 mittel", mask_from(DEFAULT), 1, 3, "mittel"),
        ("Ganze Tafel an, Weitere aus, 1–3 mittel", mask_from(CHART), 1, 3, "mittel"),
        ("Alles an, 1–3 mittel", mask_from(UNITS), 1, 3, "mittel"),
        ("Wenig Buchstaben ML A O I E U N R S T H, 1–3 mittel", mask_from(few), 1, 3, "mittel"),
        ("Wenig Buchstaben, nur kurz", mask_from(few), 1, 3, "kurz"),
        ("Nur 2 Silben, Karte, mittel", mask_from(CHART), 2, 2, "mittel"),
        ("1–4 lang, alles an", mask_from(UNITS), 1, 4, "lang"),
        ("Mit AU EI EU SCH CH, ohne Umlaute, 1–3 mittel", mask_from([u for u in CHART if u not in ("Ä", "Ö", "Ü")]), 1, 3, "mittel"),
    ]
    print("Treffer:")
    for name, mask, smin, smax, art in samples:
        c = sum(1 for parts, n in words if word_matches(parts, mask, smin, smax, art))
        print(f"  {c:4d}  {name}")

    default_mask = mask_from(DEFAULT)
    matched = []
    for parts, _n in words:
        if not word_matches(parts, default_mask, 1, 3, "mittel"):
            continue
        for syl in parts:
            units = parse_units(syl) or []
            if any(u not in DEFAULT for u in units):
                errors.append(f"default match uses a letter outside the mask: {''.join(parts)}")
        matched.append("-".join(parts))
    print(f"Werkseinstellung: {len(matched)} echte Wörter")
    print("Beispiele:", ", ".join(matched[:10]))
    print(f"Werkseinstellung: {quatsch_moeglich()} Quatschwörter, 1–3 Silben, mittel")

    if errors:
        print("FEHLER:")
        for e in errors[:40]:
            print(" ", e)
        print(f"  ({len(errors)} gesamt)")
    else:
        print("Silben-Splits: ok, keine Duplikate")

    # Document a few classification examples
    print("Silbenart-Beispiele:")
    for syl in ("Ma", "O", "Schu", "Rei", "Mal", "Sim", "Tisch", "Son", "ne", "Hah", "Blu", "Stra", "Kerz"):
        print(f"  {syl:6s} -> {classify_syllable(syl)}")

    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
