#pragma once
#include <Arduino.h>
#include <Preferences.h>
#include <string.h>
#include <stdint.h>
#include "woerter.h"

// Parent settings in NVS namespace kito_cfg.
// Letter/unit bits follow the Karibu Schreib-Ufo chart, then Weitere.

enum LeseUnit : uint8_t {
  LU_O = 0, LU_I, LU_U, LU_A, LU_E,
  LU_AU, LU_EI, LU_EU,
  LU_UE, LU_OE, LU_AE,
  LU_M, LU_L, LU_S, LU_W, LU_R, LU_F, LU_N, LU_T, LU_H, LU_D,
  LU_SCH, LU_K, LU_Z, LU_P, LU_G, LU_J, LU_CH, LU_B,
  LU_C, LU_Q, LU_V, LU_X, LU_Y, LU_SS,
  LU_COUNT
};

enum SilbenArt : uint8_t { SILBE_KURZ = 0, SILBE_MITTEL = 1, SILBE_LANG = 2 };
enum QuatschModus : uint8_t { QUATSCH_AUS = 0, QUATSCH_WENIG = 1, QUATSCH_VIEL = 2, QUATSCH_NUR = 3 };

static const uint64_t LESE_MASK_WEITERE =
    (1ULL << LU_C) | (1ULL << LU_Q) | (1ULL << LU_V) |
    (1ULL << LU_X) | (1ULL << LU_Y) | (1ULL << LU_SS);
static const uint64_t LESE_MASK_KARTE = ((1ULL << LU_C) - 1ULL);
// Fresh device, and the portal preselection until something is saved:
// vowels O I U A E and consonants M L S W R N P, 2 to 3 syllables.
// Saved NVS values stay unchanged.
static const uint64_t LESE_MASK_DEFAULT =
    (1ULL << LU_O) | (1ULL << LU_I) | (1ULL << LU_U) | (1ULL << LU_A) | (1ULL << LU_E) |
    (1ULL << LU_M) | (1ULL << LU_L) | (1ULL << LU_S) | (1ULL << LU_W) | (1ULL << LU_R) |
    (1ULL << LU_N) | (1ULL << LU_P);

uint64_t cfgLeseMask = LESE_MASK_DEFAULT;
uint8_t cfgSilbenMin = 2;
uint8_t cfgSilbenMax = 3;
uint8_t cfgSilbenArt = SILBE_MITTEL;
uint8_t cfgQuatsch = QUATSCH_WENIG;

int cfgMatheMax = 10;
bool cfgMathePlus = true;
bool cfgMatheMinus = true;
bool cfgMatheMal = false;
bool cfgMatheGeteilt = false;
bool cfgMatheOhneNull = true;
bool cfgMatheZehner = true;

static const char LESE_VOWEL_UNITS[][3] = {
  "O", "I", "U", "A", "E", "AU", "EI", "EU", "Ü", "Ö", "Ä"
};
static const uint8_t LESE_VOWEL_IDS[] = {
  LU_O, LU_I, LU_U, LU_A, LU_E, LU_AU, LU_EI, LU_EU, LU_UE, LU_OE, LU_AE
};
static const uint8_t LESE_VOWEL_N = 11;

static const char LESE_CONS_UNITS[][4] = {
  "M", "L", "S", "W", "R", "F", "N", "T", "H", "D",
  "SCH", "K", "Z", "P", "G", "J", "CH", "B",
  "C", "Q", "V", "X", "Y", "ß"
};
static const uint8_t LESE_CONS_IDS[] = {
  LU_M, LU_L, LU_S, LU_W, LU_R, LU_F, LU_N, LU_T, LU_H, LU_D,
  LU_SCH, LU_K, LU_Z, LU_P, LU_G, LU_J, LU_CH, LU_B,
  LU_C, LU_Q, LU_V, LU_X, LU_Y, LU_SS
};
static const uint8_t LESE_CONS_N = 24;

inline bool cfgUnitAn(uint8_t id) {
  return id < LU_COUNT && (cfgLeseMask & (1ULL << id));
}

inline uint32_t cfgNextChar(const char*& p) {
  const uint8_t c = (uint8_t)*p;
  if (c == 0) return 0;
  if (c < 0x80) { p++; return c; }
  if ((c & 0xE0) == 0xC0 && p[1]) {
    uint32_t cp = ((c & 0x1F) << 6) | ((uint8_t)p[1] & 0x3F);
    p += 2;
    return cp;
  }
  p++;
  return c;
}

inline uint8_t cfgFoldCp(uint32_t cp) {
  if (cp >= 'a' && cp <= 'z') return (uint8_t)(cp - 32);
  if (cp == 0xE4 || cp == 0xC4) return 0xC4;  // ä/Ä -> Ä
  if (cp == 0xF6 || cp == 0xD6) return 0xD6;
  if (cp == 0xFC || cp == 0xDC) return 0xDC;
  if (cp == 0xDF) return 0xDF;                // ß
  if (cp >= 'A' && cp <= 'Z') return (uint8_t)cp;
  return 0;
}

inline uint8_t cfgLatin1(uint32_t cp) {
  if (cp < 0x80) return (uint8_t)cp;
  if (cp == 0xC4 || cp == 0xD6 || cp == 0xDC || cp == 0xDF ||
      cp == 0xE4 || cp == 0xF6 || cp == 0xFC) return (uint8_t)cp;
  return '?';
}

// Greedy units: SCH, CH, AU, EI, EU, then one folded letter.
// Writes unit ids, returns count or -1.
inline int cfgParseUnits(const char* utf8, uint8_t* out, int maxOut) {
  const char* p = utf8;
  int n = 0;
  while (*p) {
    const char* save = p;
    uint32_t c1 = cfgNextChar(p);
    uint8_t a = cfgFoldCp(c1);
    if (!a) return -1;
    uint8_t b = 0, c = 0;
    const char* p2 = p;
    if (*p2) {
      b = cfgFoldCp(cfgNextChar(p2));
      const char* p3 = p2;
      if (*p3) c = cfgFoldCp(cfgNextChar(p3));
    }
    uint8_t id = 255;
    int adv = 1;
    if (a == 'S' && b == 'C' && c == 'H') { id = LU_SCH; adv = 3; }
    else if (a == 'C' && b == 'H') { id = LU_CH; adv = 2; }
    else if (a == 'A' && b == 'U') { id = LU_AU; adv = 2; }
    else if (a == 'E' && b == 'I') { id = LU_EI; adv = 2; }
    else if (a == 'E' && b == 'U') { id = LU_EU; adv = 2; }
    else {
      switch (a) {
        case 'O': id = LU_O; break; case 'I': id = LU_I; break;
        case 'U': id = LU_U; break; case 'A': id = LU_A; break;
        case 'E': id = LU_E; break; case 0xDC: id = LU_UE; break;
        case 0xD6: id = LU_OE; break; case 0xC4: id = LU_AE; break;
        case 'M': id = LU_M; break; case 'L': id = LU_L; break;
        case 'S': id = LU_S; break; case 'W': id = LU_W; break;
        case 'R': id = LU_R; break; case 'F': id = LU_F; break;
        case 'N': id = LU_N; break; case 'T': id = LU_T; break;
        case 'H': id = LU_H; break; case 'D': id = LU_D; break;
        case 'K': id = LU_K; break; case 'Z': id = LU_Z; break;
        case 'P': id = LU_P; break; case 'G': id = LU_G; break;
        case 'J': id = LU_J; break; case 'B': id = LU_B; break;
        case 'C': id = LU_C; break; case 'Q': id = LU_Q; break;
        case 'V': id = LU_V; break; case 'X': id = LU_X; break;
        case 'Y': id = LU_Y; break; case 0xDF: id = LU_SS; break;
        default: return -1;
      }
    }
    if (n >= maxOut) return -1;
    out[n++] = id;
    p = save;
    for (int k = 0; k < adv; k++) cfgNextChar(p);
  }
  return n;
}

inline bool cfgIstVokal(uint8_t id) {
  return id <= LU_AE;
}

// Classify one syllable. Dehnungs-h directly after the nucleus is ignored.
// Returns SILBE_KURZ / MITTEL / LANG, or 255 if no nucleus.
inline uint8_t cfgSilbenArtVon(const char* syl) {
  uint8_t u[12];
  int n = cfgParseUnits(syl, u, 12);
  if (n <= 0) return 255;
  int nuc = -1, vokale = 0;
  for (int i = 0; i < n; i++) {
    if (cfgIstVokal(u[i])) {
      vokale++;
      if (nuc < 0) nuc = i;
    }
  }
  if (nuc < 0 || vokale != 1) return SILBE_LANG;
  int onset = nuc;
  int coda = n - nuc - 1;
  int codaStart = nuc + 1;
  if (coda > 0 && u[codaStart] == LU_H) {  // Dehnungs-h: Hah, ih
    coda--;
  }
  if (onset <= 1 && coda == 0) return SILBE_KURZ;
  if (onset <= 1 && coda <= 1) return SILBE_MITTEL;
  return SILBE_LANG;
}

inline bool cfgWortPasst(const Wort& w) {
  if (w.n < cfgSilbenMin || w.n > cfgSilbenMax) return false;
  for (uint8_t i = 0; i < w.n; i++) {
    uint8_t u[12];
    int n = cfgParseUnits(w.s[i], u, 12);
    if (n <= 0) return false;
    for (int k = 0; k < n; k++) if (!cfgUnitAn(u[k])) return false;
    uint8_t art = cfgSilbenArtVon(w.s[i]);
    if (art == 255 || art > cfgSilbenArt) return false;
  }
  return true;
}

inline int cfgZaehleWoerter() {
  int c = 0;
  for (int i = 0; i < WORT_ANZAHL; i++) if (cfgWortPasst(WOERTER[i])) c++;
  return c;
}

inline int cfgSammleVokale(uint8_t* ids) {
  int n = 0;
  for (uint8_t i = 0; i < LESE_VOWEL_N; i++)
    if (cfgUnitAn(LESE_VOWEL_IDS[i])) ids[n++] = i;
  return n;
}

inline int cfgSammleKons(uint8_t* ids) {
  int n = 0;
  for (uint8_t i = 0; i < LESE_CONS_N; i++)
    if (cfgUnitAn(LESE_CONS_IDS[i])) ids[n++] = i;
  return n;
}

inline bool cfgQuatschMoeglich() {
  uint8_t tmp[24];
  return cfgSammleVokale(tmp) > 0 && cfgSammleKons(tmp) > 0;
}

inline void cfgClamp() {
  cfgLeseMask &= (1ULL << LU_COUNT) - 1ULL;
  if (cfgSilbenMin < 1) cfgSilbenMin = 1;
  if (cfgSilbenMax > 4) cfgSilbenMax = 4;
  if (cfgSilbenMin > cfgSilbenMax) cfgSilbenMin = cfgSilbenMax;
  if (cfgSilbenArt > SILBE_LANG) cfgSilbenArt = SILBE_MITTEL;
  if (cfgQuatsch > QUATSCH_NUR) cfgQuatsch = QUATSCH_WENIG;
  if (cfgMatheMax < 5) cfgMatheMax = 5;
  if (cfgMatheMax > 100) cfgMatheMax = 100;
  if (!cfgMathePlus && !cfgMatheMinus && !cfgMatheMal && !cfgMatheGeteilt)
    cfgMathePlus = true;
  if (cfgLeseMask == 0) cfgLeseMask = LESE_MASK_DEFAULT;
}

inline void cfgLoad() {
  Preferences p;
  p.begin("kito_cfg", true);
  cfgLeseMask = p.getULong64("units", LESE_MASK_DEFAULT);
  cfgSilbenMin = p.getUChar("smin", 2);
  cfgSilbenMax = p.getUChar("smax", 3);
  cfgSilbenArt = p.getUChar("sart", SILBE_MITTEL);
  cfgQuatsch = p.getUChar("quat", QUATSCH_WENIG);
  cfgMatheMax = p.getInt("mmax", 10);
  cfgMathePlus = p.getBool("mplus", true);
  cfgMatheMinus = p.getBool("mminus", true);
  cfgMatheMal = p.getBool("mmal", false);
  cfgMatheGeteilt = p.getBool("mdiv", false);
  cfgMatheOhneNull = p.getBool("mnull", true);
  cfgMatheZehner = p.getBool("mzehn", true);
  p.end();
  cfgClamp();
}

inline void cfgSaveLesen() {
  cfgClamp();
  Preferences p;
  p.begin("kito_cfg", false);
  if (p.getULong64("units", ~0ULL) != cfgLeseMask) p.putULong64("units", cfgLeseMask);
  if (p.getUChar("smin", 0) != cfgSilbenMin) p.putUChar("smin", cfgSilbenMin);
  if (p.getUChar("smax", 0) != cfgSilbenMax) p.putUChar("smax", cfgSilbenMax);
  if (p.getUChar("sart", 255) != cfgSilbenArt) p.putUChar("sart", cfgSilbenArt);
  if (p.getUChar("quat", 255) != cfgQuatsch) p.putUChar("quat", cfgQuatsch);
  p.end();
}

inline void cfgSaveMathe() {
  cfgClamp();
  Preferences p;
  p.begin("kito_cfg", false);
  if (p.getInt("mmax", -1) != cfgMatheMax) p.putInt("mmax", cfgMatheMax);
  if (p.getBool("mplus", !cfgMathePlus) != cfgMathePlus) p.putBool("mplus", cfgMathePlus);
  if (p.getBool("mminus", !cfgMatheMinus) != cfgMatheMinus) p.putBool("mminus", cfgMatheMinus);
  if (p.getBool("mmal", !cfgMatheMal) != cfgMatheMal) p.putBool("mmal", cfgMatheMal);
  if (p.getBool("mdiv", !cfgMatheGeteilt) != cfgMatheGeteilt) p.putBool("mdiv", cfgMatheGeteilt);
  if (p.getBool("mnull", !cfgMatheOhneNull) != cfgMatheOhneNull) p.putBool("mnull", cfgMatheOhneNull);
  if (p.getBool("mzehn", !cfgMatheZehner) != cfgMatheZehner) p.putBool("mzehn", cfgMatheZehner);
  p.end();
}

// ---- Quatschwoerter, no heap ----
static char quatschSyl[4][12];
static const char* quatschPtr[4];
static uint8_t quatschN = 0;
static char quatschWort[40];
static char letztesQuatsch[40];

static const char* const QUATSCH_BLACKLIST[] = {
  "SEX", "PORN", "NAZI", "HITLER", "ARSCH", "FICK", "FOTZE", "HURE",
  "SCHEISS", "SCHEISSE", "KACKE", "PISSE", "TITTEN", "SCHWUL", "NEGER"
};
static const int QUATSCH_BLACKLIST_N = sizeof(QUATSCH_BLACKLIST) / sizeof(QUATSCH_BLACKLIST[0]);

extern uint32_t zufall32();

inline void cfgQuatschGross(char* s) {
  // Capitalize first UTF-8 letter.
  if (!s[0]) return;
  uint8_t c = (uint8_t)s[0];
  if (c >= 'a' && c <= 'z') s[0] = (char)(c - 32);
  else if (c == 0xC3 && (uint8_t)s[1] == 0xA4) s[1] = (char)0x84;  // ä->Ä
  else if (c == 0xC3 && (uint8_t)s[1] == 0xB6) s[1] = (char)0x96;
  else if (c == 0xC3 && (uint8_t)s[1] == 0xBC) s[1] = (char)0x9C;
}

inline bool cfgQuatschBlacklisted(const char* w) {
  char fold[40];
  int n = 0;
  const char* p = w;
  while (*p && n < 39) {
    uint32_t cp = cfgNextChar(p);
    uint8_t f = cfgFoldCp(cp);
    if (!f) continue;
    if (f == 0xC4) { fold[n++] = 'A'; }
    else if (f == 0xD6) { fold[n++] = 'O'; }
    else if (f == 0xDC) { fold[n++] = 'U'; }
    else if (f == 0xDF) { fold[n++] = 'S'; fold[n++] = 'S'; }
    else fold[n++] = (char)f;
  }
  fold[n] = 0;
  for (int i = 0; i < QUATSCH_BLACKLIST_N; i++) {
    if (strstr(fold, QUATSCH_BLACKLIST[i])) return true;
  }
  return false;
}

inline const char* cfgKonsText(uint8_t idx) { return LESE_CONS_UNITS[idx]; }
inline const char* cfgVokText(uint8_t idx) { return LESE_VOWEL_UNITS[idx]; }

inline void cfgBaueSilbe(char* dst, uint8_t art) {
  uint8_t vokIds[12], konsIds[24];
  int nv = cfgSammleVokale(vokIds);
  int nk = cfgSammleKons(konsIds);
  dst[0] = 0;
  if (nv <= 0) return;

  int onset = 0;
  int coda = 0;
  if (art == SILBE_KURZ) {
    onset = (nk > 0 && (zufall32() % 5) != 0) ? 1 : 0;  // mostly CV, sometimes V
    coda = 0;
  } else if (art == SILBE_MITTEL) {
    onset = (nk > 0) ? 1 : 0;
    coda = (nk > 0 && (zufall32() % 2) == 0) ? 1 : 0;
  } else {
    onset = (nk > 0) ? (1 + (int)(zufall32() % 2)) : 0;  // 1–2
    if (onset > nk) onset = nk;
    coda = (nk > 0) ? (int)(zufall32() % 3) : 0;         // 0–2
  }
  if (onset == 0 && nv <= 0) onset = 0;

  char tmp[12];
  tmp[0] = 0;
  for (int i = 0; i < onset; i++) {
    const char* u = cfgKonsText(konsIds[zufall32() % (uint32_t)nk]);
    strncat(tmp, u, sizeof(tmp) - strlen(tmp) - 1);
  }
  const char* v = cfgVokText(vokIds[zufall32() % (uint32_t)nv]);
  strncat(tmp, v, sizeof(tmp) - strlen(tmp) - 1);
  for (int i = 0; i < coda; i++) {
    const char* u = cfgKonsText(konsIds[zufall32() % (uint32_t)nk]);
    // Avoid a trailing SCH/CH pile-up that becomes unreadable; still allowed in lang.
    strncat(tmp, u, sizeof(tmp) - strlen(tmp) - 1);
  }
  // Lowercase body; caller capitalizes the word.
  int o = 0;
  for (int i = 0; tmp[i] && o < 11; ) {
    uint8_t c = (uint8_t)tmp[i];
    if (c >= 'A' && c <= 'Z') { dst[o++] = (char)(c + 32); i++; }
    else if (c == 0xC3 && tmp[i + 1]) {
      dst[o++] = tmp[i++];
      uint8_t d = (uint8_t)tmp[i++];
      if (d == 0x84) d = 0xA4;
      if (d == 0x96) d = 0xB6;
      if (d == 0x9C) d = 0xBC;
      if (o < 11) dst[o++] = (char)d;
    } else dst[o++] = tmp[i++];
  }
  dst[o] = 0;
}

inline bool cfgQuatschInMaske() {
  if (quatschN < cfgSilbenMin || quatschN > cfgSilbenMax) return false;
  for (uint8_t i = 0; i < quatschN; i++) {
    uint8_t u[12];
    int n = cfgParseUnits(quatschSyl[i], u, 12);
    if (n <= 0) return false;
    for (int k = 0; k < n; k++) if (!cfgUnitAn(u[k])) return false;
    uint8_t art = cfgSilbenArtVon(quatschSyl[i]);
    if (art == 255 || art > cfgSilbenArt) return false;
  }
  return true;
}

inline bool cfgNeuesQuatsch() {
  if (!cfgQuatschMoeglich()) return false;
  uint8_t nmin = cfgSilbenMin, nmax = cfgSilbenMax;
  if (nmin < 1) nmin = 1;
  if (nmax > 4) nmax = 4;
  if (nmin > nmax) nmin = nmax;

  for (int versuch = 0; versuch < 24; versuch++) {
    uint8_t n = nmin;
    if (nmax > nmin) n = (uint8_t)(nmin + (zufall32() % (uint32_t)(nmax - nmin + 1)));
    quatschWort[0] = 0;
    for (uint8_t i = 0; i < n; i++) {
      cfgBaueSilbe(quatschSyl[i], cfgSilbenArt);
      quatschPtr[i] = quatschSyl[i];
      strncat(quatschWort, quatschSyl[i], sizeof(quatschWort) - strlen(quatschWort) - 1);
    }
    quatschN = n;
    cfgQuatschGross(quatschSyl[0]);
    quatschWort[0] = 0;
    for (uint8_t i = 0; i < n; i++)
      strncat(quatschWort, quatschSyl[i], sizeof(quatschWort) - strlen(quatschWort) - 1);
    if (!quatschWort[0]) continue;
    if (cfgQuatschBlacklisted(quatschWort)) continue;
    if (letztesQuatsch[0] && strcmp(letztesQuatsch, quatschWort) == 0) continue;
    if (!cfgQuatschInMaske()) continue;
    strncpy(letztesQuatsch, quatschWort, sizeof(letztesQuatsch) - 1);
    letztesQuatsch[sizeof(letztesQuatsch) - 1] = 0;
    return true;
  }
  return false;
}
