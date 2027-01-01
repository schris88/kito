#pragma once
#include <Arduino.h>
#include <Arduino_GFX_Library.h>
#include <math.h>

// Tooth-brushing timer page. Drawn into the existing 320x172 canvas.
// No text: only the mouth, the brush, and the edge progress bar.

extern Arduino_Canvas *gfx;
extern const uint16_t SCHWARZ;
extern const uint16_t WEISS;
void rgbLedWrite(uint8_t pin, uint8_t r, uint8_t g, uint8_t b);
extern bool setupHoldAktiv;
#ifndef RGB_LED
#define RGB_LED 8
#endif

enum ZahnPhase : uint8_t {
  ZAHN_LAUF = 0,
  ZAHN_FERTIG = 1
};

// 0 Kauflächen oben, 1 Kauflächen unten, 2 Innen oben, 3 Innen unten,
// 4 Außen oben, 5 Außen unten. Each step lasts 30 s.
static const int ZAHN_SCHRITTE = 6;
static const unsigned long ZAHN_SCHRITT_MS = 30000;

static ZahnPhase zahnPhase = ZAHN_LAUF;
static unsigned long zahnPhaseSeit = 0;
static unsigned long zahnLaufStart = 0;
static int zahnLetzterRing = -1;
static int zahnLetztePhase = -1;
static int zahnLetzterSchritt = -1;
static int zahnLetzteWobble = 99;
static unsigned long zahnLetzteZeichnung = 0;
static bool zahnSzeneDa = false;
static uint8_t zahnLedR = 0, zahnLedG = 0, zahnLedB = 0;

static const unsigned long ZAHN_DAUER_MS = 180000;

static const int ZAHN_CX = 160;
static const int ZAHN_N = 8;
static const int ZAHN_TW = 10;
static const int ZAHN_GAP = 1;

inline bool zahnLaeuftGerade() {
  return zahnPhase == ZAHN_LAUF || zahnPhase == ZAHN_FERTIG;
}

inline void zahnLed(uint8_t r, uint8_t g, uint8_t b) {
  if (r == zahnLedR && g == zahnLedG && b == zahnLedB) return;
  zahnLedR = r; zahnLedG = g; zahnLedB = b;
  rgbLedWrite(RGB_LED, r, g, b);
}

inline void zahnStartSeite(unsigned long jetzt) {
  zahnPhase = ZAHN_LAUF;
  zahnPhaseSeit = jetzt;
  zahnLaufStart = jetzt;
  zahnLetzterRing = -1;
  zahnLetztePhase = -1;
  zahnLetzterSchritt = -1;
  zahnLetzteWobble = 99;
  zahnLetzteZeichnung = 0;
  zahnSzeneDa = false;
  zahnLed(0, 0, 0);
}

inline void zahnStop() {
  zahnPhase = ZAHN_LAUF;
  zahnSzeneDa = false;
  zahnLed(0, 0, 0);
}

inline unsigned long zahnRestMs(unsigned long jetzt) {
  if (zahnPhase != ZAHN_LAUF) return ZAHN_DAUER_MS;
  unsigned long elapsed = jetzt - zahnLaufStart;
  if (elapsed >= ZAHN_DAUER_MS) return 0;
  return ZAHN_DAUER_MS - elapsed;
}

inline void zahnTickState(unsigned long jetzt) {
  if (zahnPhase == ZAHN_LAUF && zahnRestMs(jetzt) == 0) {
    zahnPhase = ZAHN_FERTIG;
    zahnPhaseSeit = jetzt;
  }
}

static uint16_t zahnBg() { return rgb(8, 16, 28); }

static int zahnSchrittJetzt(unsigned long jetzt) {
  if (zahnPhase != ZAHN_LAUF) return -1;
  unsigned long rest = zahnRestMs(jetzt);
  unsigned long elapsed = ZAHN_DAUER_MS - rest;
  int s = (int)(elapsed / ZAHN_SCHRITT_MS);
  if (s >= ZAHN_SCHRITTE) s = ZAHN_SCHRITTE - 1;
  return s;
}

static bool zahnOffen(int schritt) {
  return schritt < 4;
}

static int zahnWobble(unsigned long jetzt) {
  if (zahnPhase != ZAHN_LAUF) return 0;
  return (int)(sinf(jetzt / 90.0f) * 3.0f);
}

static int zahnLinks() {
  int rowW = ZAHN_N * ZAHN_TW + (ZAHN_N - 1) * ZAHN_GAP;
  return ZAHN_CX - rowW / 2;
}

static void zahnFront(int x, int y, int w, int h, bool aktiv) {
  uint16_t fuell = aktiv ? rgb(120, 220, 255) : rgb(236, 242, 248);
  uint16_t rand = aktiv ? rgb(230, 250, 255) : rgb(176, 192, 208);
  gfx->fillRoundRect(x, y, w, h, 3, fuell);
  gfx->drawRoundRect(x, y, w, h, 3, rand);
}

static void zahnKau(int x, int y, int w, int h, bool aktiv) {
  uint16_t fuell = aktiv ? rgb(90, 210, 255) : rgb(214, 226, 236);
  uint16_t rand = aktiv ? rgb(230, 250, 255) : rgb(160, 180, 198);
  gfx->fillRoundRect(x, y, w, h, 2, fuell);
  gfx->drawRoundRect(x, y, w, h, 2, rand);
  gfx->drawFastHLine(x + 2, y + h / 2, w - 4, aktiv ? rgb(40, 120, 160) : rgb(176, 192, 208));
}

// schritt < 0: idle mouth, no highlight. fertig lights every tooth.
static void zahnGebiss(int schritt, bool fertig) {
  uint16_t lippe = rgb(232, 112, 128);
  uint16_t zahnfleisch = rgb(236, 108, 126);
  uint16_t mund = rgb(78, 28, 46);
  bool offen = fertig || schritt < 0 || zahnOffen(schritt);
  bool obenAktiv = fertig || schritt == 0 || schritt == 2 || schritt == 4;
  bool untenAktiv = fertig || schritt == 1 || schritt == 3 || schritt == 5;
  int left = zahnLinks();

  if (offen) {
    gfx->fillRoundRect(100, 30, 120, 122, 28, lippe);
    gfx->fillRoundRect(112, 40, 96, 102, 22, mund);
    gfx->fillRoundRect(116, 42, 88, 18, 8, zahnfleisch);
    gfx->fillRoundRect(116, 122, 88, 16, 8, zahnfleisch);
    for (int i = 0; i < ZAHN_N; i++) {
      int x = left + i * (ZAHN_TW + ZAHN_GAP);
      zahnFront(x, 48, ZAHN_TW, 12, obenAktiv);
      zahnKau(x - 1, 58, ZAHN_TW + 2, 16, obenAktiv);
      zahnKau(x - 1, 100, ZAHN_TW + 2, 16, untenAktiv);
      zahnFront(x, 114, ZAHN_TW, 12, untenAktiv);
    }
  } else {
    gfx->fillRoundRect(100, 40, 120, 104, 28, lippe);
    gfx->fillRoundRect(112, 50, 96, 84, 22, mund);
    gfx->fillRoundRect(116, 52, 88, 20, 8, zahnfleisch);
    gfx->fillRoundRect(116, 112, 88, 16, 8, zahnfleisch);
    for (int i = 0; i < ZAHN_N; i++) {
      int x = left + i * (ZAHN_TW + ZAHN_GAP);
      zahnFront(x, 64, ZAHN_TW, 26, obenAktiv);
      zahnFront(x, 90, ZAHN_TW, 26, untenAktiv);
    }
  }
}

static void zahnBuersteKopf(int x, int y, bool quer) {
  uint16_t borste = rgb(170, 226, 255);
  if (quer) {
    gfx->fillRoundRect(x, y, 28, 14, 3, WEISS);
    gfx->fillRect(x + 4, y + 3, 4, 8, borste);
    gfx->fillRect(x + 12, y + 3, 4, 8, borste);
    gfx->fillRect(x + 20, y + 3, 4, 8, borste);
  } else {
    gfx->fillRoundRect(x, y, 16, 22, 3, WEISS);
    gfx->fillRect(x + 3, y + 4, 10, 3, borste);
    gfx->fillRect(x + 3, y + 10, 10, 3, borste);
    gfx->fillRect(x + 3, y + 16, 10, 3, borste);
  }
}

// Brush pose differs by surface: on the chewing face, inside the open mouth, or in front.
static void zahnBuerste(int schritt, int wobble) {
  if (schritt < 0) schritt = 0;
  uint16_t griff = rgb(64, 176, 255);
  int w = wobble;
  if (schritt == 0) {
    gfx->fillRoundRect(74 + w, 64, 40, 6, 2, griff);
    zahnBuersteKopf(112 + w, 60, true);
  } else if (schritt == 1) {
    gfx->fillRoundRect(74 + w, 106, 40, 6, 2, griff);
    zahnBuersteKopf(112 + w, 102, true);
  } else if (schritt == 2) {
    gfx->fillRoundRect(156 + w, 84, 6, 30, 2, griff);
    zahnBuersteKopf(148 + w, 74, false);
  } else if (schritt == 3) {
    gfx->fillRoundRect(156 + w, 60, 6, 30, 2, griff);
    zahnBuersteKopf(148 + w, 88, false);
  } else if (schritt == 4) {
    gfx->fillRoundRect(196 + w, 74, 46, 6, 2, griff);
    zahnBuersteKopf(168 + w, 66, true);
  } else {
    gfx->fillRoundRect(196 + w, 102, 46, 6, 2, griff);
    zahnBuersteKopf(168 + w, 94, true);
  }
}

static void zahnMundNeu(int schritt, bool fertig, int wobble, bool mitBuerste) {
  gfx->fillRect(68, 26, 184, 132, zahnBg());
  zahnGebiss(schritt, fertig);
  if (mitBuerste) zahnBuerste(schritt < 0 ? 0 : schritt, wobble);
}

inline bool zahnZeichnen(unsigned long jetzt) {
  int ringKey = EDGE_N;
  int schritt = zahnSchrittJetzt(jetzt);
  if (zahnPhase == ZAHN_LAUF) {
    ringKey = edgeSteps((float)zahnRestMs(jetzt) / (float)ZAHN_DAUER_MS);
  } else if (zahnPhase == ZAHN_FERTIG) {
    ringKey = 0;
  }

  int wobble = zahnWobble(jetzt);
  bool anim = zahnPhase == ZAHN_LAUF;
  bool phaseNeu = !zahnSzeneDa || zahnLetztePhase != (int)zahnPhase;
  bool schrittNeu = zahnLetzterSchritt != schritt;
  bool ringNeu = zahnLetzterRing != ringKey;
  bool pinselNeu = anim && wobble != zahnLetzteWobble && (jetzt - zahnLetzteZeichnung >= 40);

  if (!phaseNeu && !schrittNeu && !ringNeu && !pinselNeu) return false;

  if (phaseNeu) {
    gfx->fillScreen(zahnBg());
    float anteil = (zahnPhase == ZAHN_FERTIG) ? 0.0f : 1.0f;
    if (zahnPhase == ZAHN_LAUF) anteil = (float)zahnRestMs(jetzt) / (float)ZAHN_DAUER_MS;
    uint16_t ringCol = rgb(70, 210, 255);
    if (zahnPhase == ZAHN_FERTIG) ringCol = rgb(120, 255, 170);
    if (!setupHoldAktiv) {
      edgeProgressInvalidate();
      drawEdgeProgress(anteil, ringCol, true);
    }
    bool fertig = zahnPhase == ZAHN_FERTIG;
    int zeige = (zahnPhase == ZAHN_LAUF) ? schritt : -1;
    zahnGebiss(zeige, fertig);
    if (zahnPhase == ZAHN_LAUF) zahnBuerste(schritt < 0 ? 0 : schritt, wobble);
    zahnSzeneDa = true;
  } else {
    if (schrittNeu || pinselNeu) {
      bool fertig = zahnPhase == ZAHN_FERTIG;
      int zeige = (zahnPhase == ZAHN_LAUF) ? schritt : -1;
      zahnMundNeu(zeige, fertig, wobble, zahnPhase == ZAHN_LAUF);
      if (!setupHoldAktiv) {
        float anteil = 1.0f;
        uint16_t ringCol = rgb(70, 210, 255);
        if (zahnPhase == ZAHN_LAUF) {
          anteil = (float)zahnRestMs(jetzt) / (float)ZAHN_DAUER_MS;
        } else if (zahnPhase == ZAHN_FERTIG) {
          anteil = 0.0f;
          ringCol = rgb(120, 255, 170);
        }
        drawEdgeProgress(anteil, ringCol, true);
      }
    }
    if (ringNeu && zahnPhase == ZAHN_LAUF && !setupHoldAktiv) {
      float anteil = (float)zahnRestMs(jetzt) / (float)ZAHN_DAUER_MS;
      drawEdgeProgress(anteil, rgb(70, 210, 255), true);
    }
  }

  if (zahnPhase == ZAHN_LAUF) {
    float anteil = (float)zahnRestMs(jetzt) / (float)ZAHN_DAUER_MS;
    uint8_t glow = (uint8_t)(18 + anteil * 30);
    zahnLed(0, glow, glow + 10);
  }

  zahnLetztePhase = (int)zahnPhase;
  zahnLetzterRing = ringKey;
  zahnLetzterSchritt = schritt;
  zahnLetzteWobble = wobble;
  zahnLetzteZeichnung = jetzt;
  return true;
}
