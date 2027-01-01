#pragma once
#include <Arduino.h>
#include <Arduino_GFX_Library.h>
#include <math.h>

// Tooth-brushing timer page. Drawn into the existing 320x172 canvas.
// The panel itself is 172x320; the cat UI stays landscape like the other pages.

extern Arduino_Canvas *gfx;
extern const uint16_t SCHWARZ;
extern const uint16_t WEISS;
void rgbLedWrite(uint8_t pin, uint8_t r, uint8_t g, uint8_t b);
extern bool setupHoldAktiv;
#ifndef RGB_LED
#define RGB_LED 8
#endif

enum ZahnPhase : uint8_t {
  ZAHN_IDLE = 0,
  ZAHN_COUNT = 1,
  ZAHN_LAUF = 2,
  ZAHN_FERTIG = 3
};

static ZahnPhase zahnPhase = ZAHN_IDLE;
static unsigned long zahnPhaseSeit = 0;
static unsigned long zahnLaufStart = 0;
static unsigned long zahnPauseSeit = 0;
static unsigned long zahnPauseSumme = 0;
static bool zahnPausiert = false;
static int zahnLetzteSek = -1;
static int zahnLetzterRing = -1;
static int zahnLetztePhase = -1;
static int zahnLetzteQ = -1;
static int zahnLetzteWobble = 99;
static bool zahnLetztePause = false;
static unsigned long zahnLetzteZeichnung = 0;
static bool zahnSzeneDa = false;
static uint8_t zahnLedR = 0, zahnLedG = 0, zahnLedB = 0;

static const unsigned long ZAHN_IDLE_MS = 1400;
static const unsigned long ZAHN_COUNT_MS = 3000;
static const unsigned long ZAHN_DAUER_MS = 180000;
static const unsigned long ZAHN_FERTIG_MS = 4500;

// Landscape layout. Time stays in the top strip, inside the edge timer.
static const int ZAHN_CX = 160;

inline bool zahnLaeuftGerade() {
  return zahnPhase == ZAHN_COUNT || zahnPhase == ZAHN_LAUF || zahnPhase == ZAHN_FERTIG;
}

inline void zahnLed(uint8_t r, uint8_t g, uint8_t b) {
  if (r == zahnLedR && g == zahnLedG && b == zahnLedB) return;
  zahnLedR = r; zahnLedG = g; zahnLedB = b;
  rgbLedWrite(RGB_LED, r, g, b);
}

inline void zahnStartSeite(unsigned long jetzt) {
  zahnPhase = ZAHN_IDLE;
  zahnPhaseSeit = jetzt;
  zahnLaufStart = 0;
  zahnPauseSeit = 0;
  zahnPauseSumme = 0;
  zahnPausiert = false;
  zahnLetzteSek = -1;
  zahnLetzterRing = -1;
  zahnLetztePhase = -1;
  zahnLetzteQ = -1;
  zahnLetzteWobble = 99;
  zahnLetztePause = false;
  zahnLetzteZeichnung = 0;
  zahnSzeneDa = false;
  zahnLed(0, 0, 0);
}

inline void zahnStop() {
  zahnPhase = ZAHN_IDLE;
  zahnPausiert = false;
  zahnSzeneDa = false;
  zahnLed(0, 0, 0);
}

inline unsigned long zahnRestMs(unsigned long jetzt) {
  if (zahnPhase != ZAHN_LAUF) return ZAHN_DAUER_MS;
  unsigned long pause = zahnPauseSumme;
  if (zahnPausiert) pause += jetzt - zahnPauseSeit;
  unsigned long elapsed = jetzt - zahnLaufStart - pause;
  if (elapsed >= ZAHN_DAUER_MS) return 0;
  return ZAHN_DAUER_MS - elapsed;
}

inline void zahnTickState(unsigned long jetzt) {
  if (zahnPhase == ZAHN_IDLE && jetzt - zahnPhaseSeit >= ZAHN_IDLE_MS) {
    zahnPhase = ZAHN_COUNT;
    zahnPhaseSeit = jetzt;
  } else if (zahnPhase == ZAHN_COUNT && jetzt - zahnPhaseSeit >= ZAHN_COUNT_MS) {
    zahnPhase = ZAHN_LAUF;
    zahnLaufStart = jetzt;
    zahnPauseSumme = 0;
    zahnPausiert = false;
  } else if (zahnPhase == ZAHN_LAUF && !zahnPausiert && zahnRestMs(jetzt) == 0) {
    zahnPhase = ZAHN_FERTIG;
    zahnPhaseSeit = jetzt;
  }
}

// Short press: idle -> leave page (caller). Running -> pause/resume. Done -> leave.
inline int zahnKurzerKlick(unsigned long jetzt) {
  if (zahnPhase == ZAHN_IDLE) return 1;
  if (zahnPhase == ZAHN_FERTIG) return 1;
  if (zahnPhase == ZAHN_LAUF) {
    if (!zahnPausiert) {
      zahnPausiert = true;
      zahnPauseSeit = jetzt;
    } else {
      zahnPauseSumme += jetzt - zahnPauseSeit;
      zahnPausiert = false;
    }
    return 0;
  }
  return 0;
}

static uint16_t zahnBg() { return rgb(8, 16, 28); }

static int zahnQuadrantJetzt(unsigned long jetzt) {
  if (zahnPhase != ZAHN_LAUF) return -1;
  unsigned long rest = zahnRestMs(jetzt);
  unsigned long elapsed = ZAHN_DAUER_MS - rest;
  int q = (int)(elapsed / 45000UL);
  if (q > 3) q = 3;
  return q;
}

static int zahnWobble(unsigned long jetzt) {
  if (zahnPhase != ZAHN_LAUF || zahnPausiert) return 0;
  return (int)(sinf(jetzt / 90.0f) * 3.0f);
}

static void zahnOhren() {
  uint16_t fell = rgb(255, 168, 72);
  uint16_t rosa = rgb(255, 140, 150);
  gfx->fillTriangle(112, 68, 124, 36, 146, 66, fell);
  gfx->fillTriangle(208, 68, 196, 36, 174, 66, fell);
  gfx->fillTriangle(120, 62, 126, 44, 138, 62, rosa);
  gfx->fillTriangle(200, 62, 194, 44, 182, 62, rosa);
}

static void zahnSchnurrhaare() {
  uint16_t col = rgb(255, 220, 180);
  gfx->drawLine(78, 90, 112, 96, col);
  gfx->drawLine(76, 104, 112, 104, col);
  gfx->drawLine(78, 118, 112, 112, col);
  gfx->drawLine(242, 90, 208, 96, col);
  gfx->drawLine(244, 104, 208, 104, col);
  gfx->drawLine(242, 118, 208, 112, col);
}

static void zahnEinZahn(int x, int y, int w, int h, bool aktiv) {
  uint16_t fuell = aktiv ? rgb(120, 220, 255) : rgb(236, 242, 248);
  uint16_t rand = aktiv ? rgb(230, 250, 255) : rgb(176, 192, 208);
  gfx->fillRoundRect(x, y, w, h, 3, fuell);
  gfx->drawRoundRect(x, y, w, h, 3, rand);
  if (aktiv) {
    gfx->fillCircle(x + w / 2, y + 4, 1, WEISS);
    gfx->drawPixel(x + 2, y + h - 4, WEISS);
  }
}

// q < 0: no active quadrant. fertig lights every tooth.
static void zahnGebiss(int q, bool fertig) {
  uint16_t lippe = rgb(255, 138, 148);
  uint16_t zahnfleisch = rgb(236, 108, 126);
  uint16_t mund = rgb(78, 28, 46);

  zahnOhren();
  gfx->fillRoundRect(104, 62, 112, 86, 32, lippe);
  gfx->fillRoundRect(114, 72, 92, 66, 24, mund);
  gfx->fillRoundRect(118, 74, 84, 26, 10, zahnfleisch);
  gfx->fillRoundRect(118, 110, 84, 24, 10, zahnfleisch);

  const int tw = 9;
  const int gap = 1;
  const int n = 8;
  const int rowW = n * tw + (n - 1) * gap;
  const int left = ZAHN_CX - rowW / 2;
  for (int i = 0; i < n; i++) {
    int x = left + i * (tw + gap);
    bool obenAktiv = fertig;
    bool untenAktiv = fertig;
    if (!fertig && q == 0) obenAktiv = i < 4;
    if (!fertig && q == 1) obenAktiv = i >= 4;
    if (!fertig && q == 2) untenAktiv = i < 4;
    if (!fertig && q == 3) untenAktiv = i >= 4;
    zahnEinZahn(x, 78, tw, 18, obenAktiv);
    zahnEinZahn(x, 112, tw, 17, untenAktiv);
  }
  if (fertig) {
    gfx->fillCircle(132, 70, 2, rgb(255, 236, 120));
    gfx->fillCircle(188, 70, 2, rgb(180, 230, 255));
    gfx->fillCircle(160, 138, 2, rgb(255, 236, 120));
  }
  zahnSchnurrhaare();
}

static void zahnBuerste(int q, int wobble) {
  if (q < 0) q = 0;
  int hx = (q == 0 || q == 2) ? 108 : 192;
  int hy = (q <= 1) ? 80 : 114;
  hx += wobble;
  uint16_t griff = rgb(64, 176, 255);
  uint16_t borste = rgb(170, 226, 255);
  if (q == 0 || q == 2) {
    gfx->fillRoundRect(hx - 28, hy + 8, 30, 6, 2, griff);
    gfx->fillRoundRect(hx - 2, hy, 20, 18, 4, WEISS);
    gfx->fillRect(hx + 2, hy + 3, 4, 12, borste);
    gfx->fillRect(hx + 10, hy + 3, 4, 12, borste);
  } else {
    gfx->fillRoundRect(hx + 18, hy + 8, 30, 6, 2, griff);
    gfx->fillRoundRect(hx, hy, 20, 18, 4, WEISS);
    gfx->fillRect(hx + 4, hy + 3, 4, 12, borste);
    gfx->fillRect(hx + 12, hy + 3, 4, 12, borste);
  }
}

static void zahnKopfzeile(const char* zeit, const char* hinweis, uint16_t hinweisCol) {
  gfx->fillRect(36, 14, 248, 20, zahnBg());
  gfx->setFont(NULL);
  gfx->setTextSize(2);
  gfx->setTextColor(WEISS);
  int zeitW = (int)strlen(zeit) * 12;
  gfx->setCursor((320 - zeitW) / 2, 16);
  gfx->print(zeit);
  if (hinweis && hinweis[0]) {
    gfx->setTextSize(1);
    gfx->setTextColor(hinweisCol);
    gfx->setCursor(18, 20);
    gfx->print(hinweis);
  }
}

static const char* zahnHinweis(int q) {
  if (q == 0) return "oben links";
  if (q == 1) return "oben rechts";
  if (q == 2) return "unten links";
  if (q == 3) return "unten rechts";
  return "";
}

static void zahnMundNeu(int q, bool fertig, int wobble, bool mitBuerste) {
  // Mouth box only: ears, lips, teeth, whiskers, brush. Edge bar and header stay.
  gfx->fillRect(72, 34, 176, 122, zahnBg());
  zahnGebiss(q, fertig);
  if (mitBuerste) zahnBuerste(q < 0 ? 1 : q, wobble);
}

inline bool zahnZeichnen(unsigned long jetzt) {
  int sek = -1;
  int ringKey = 120;
  int q = -1;
  if (zahnPhase == ZAHN_COUNT) {
    sek = 3 - (int)((jetzt - zahnPhaseSeit) / 1000);
    if (sek < 1) sek = 1;
  } else if (zahnPhase == ZAHN_LAUF) {
    unsigned long rest = zahnRestMs(jetzt);
    sek = (int)((rest + 999) / 1000);
    ringKey = edgeSteps((float)rest / (float)ZAHN_DAUER_MS);
    q = zahnQuadrantJetzt(jetzt);
  } else if (zahnPhase == ZAHN_FERTIG) {
    ringKey = 0;
    sek = 0;
  } else {
    ringKey = EDGE_N;
    sek = 180;
  }

  int wobble = zahnWobble(jetzt);
  bool anim = (zahnPhase == ZAHN_LAUF && !zahnPausiert) || zahnPhase == ZAHN_FERTIG;
  bool phaseNeu = !zahnSzeneDa || zahnLetztePhase != (int)zahnPhase;
  bool qNeu = zahnLetzteQ != q || zahnLetztePause != zahnPausiert;
  bool ringNeu = zahnLetzterRing != ringKey;
  bool sekNeu = zahnLetzteSek != sek;
  bool pinselNeu = anim && wobble != zahnLetzteWobble && (jetzt - zahnLetzteZeichnung >= 40);

  if (!phaseNeu && !qNeu && !ringNeu && !sekNeu && !pinselNeu) {
    if (zahnPhase == ZAHN_FERTIG) {
      uint8_t phase = (uint8_t)((jetzt / 120) % 6);
      static const uint8_t cols[6][3] = {
        {80, 0, 0}, {80, 40, 0}, {70, 70, 0}, {0, 80, 0}, {0, 30, 80}, {70, 0, 70}
      };
      zahnLed(cols[phase][0], cols[phase][1], cols[phase][2]);
    }
    return false;
  }

  if (phaseNeu) {
    gfx->fillScreen(zahnBg());
    float anteil = (zahnPhase == ZAHN_FERTIG) ? 0.0f : 1.0f;
    if (zahnPhase == ZAHN_LAUF) anteil = (float)zahnRestMs(jetzt) / (float)ZAHN_DAUER_MS;
    uint16_t ringCol = zahnPausiert ? rgb(255, 190, 70) : rgb(70, 210, 255);
    if (zahnPhase == ZAHN_FERTIG) ringCol = rgb(120, 255, 170);
    if (!setupHoldAktiv) {
      edgeProgressInvalidate();
      drawEdgeProgress(anteil, ringCol, true);
    }
    bool fertig = zahnPhase == ZAHN_FERTIG;
    int zeigeQ = (zahnPhase == ZAHN_LAUF) ? q : -1;
    zahnGebiss(zeigeQ, fertig);
    if (zahnPhase == ZAHN_LAUF) zahnBuerste(q, wobble);
    else if (zahnPhase == ZAHN_COUNT) zahnBuerste(0, 0);

    if (zahnPhase == ZAHN_IDLE) {
      zahnKopfzeile("3:00", "gleich gehts los", rgb(160, 200, 220));
      zahnLed(20, 40, 50);
    } else if (zahnPhase == ZAHN_COUNT) {
      char buf[4];
      snprintf(buf, sizeof(buf), "%d", sek);
      zahnKopfzeile(buf, "", WEISS);
      zahnLed(40, 30, 10);
    } else if (zahnPhase == ZAHN_FERTIG) {
      zahnKopfzeile("0:00", "Fertig!", rgb(120, 255, 170));
    } else {
      char zeit[8];
      snprintf(zeit, sizeof(zeit), "%d:%02d", sek / 60, sek % 60);
      zahnKopfzeile(zeit, zahnPausiert ? "Pause" : zahnHinweis(q),
                    zahnPausiert ? rgb(255, 200, 80) : rgb(170, 210, 230));
    }
    zahnSzeneDa = true;
  } else {
    if (qNeu || pinselNeu) {
      bool fertig = zahnPhase == ZAHN_FERTIG;
      int zeigeQ = (zahnPhase == ZAHN_LAUF) ? q : -1;
      bool pinsel = zahnPhase == ZAHN_LAUF || zahnPhase == ZAHN_IDLE || zahnPhase == ZAHN_COUNT;
      zahnMundNeu(zeigeQ, fertig, wobble, pinsel && zahnPhase == ZAHN_LAUF);
      if (!setupHoldAktiv) {
        float anteil = 1.0f;
        uint16_t ringCol = rgb(70, 210, 255);
        if (zahnPhase == ZAHN_LAUF) {
          anteil = (float)zahnRestMs(jetzt) / (float)ZAHN_DAUER_MS;
          if (zahnPausiert) ringCol = rgb(255, 190, 70);
        } else if (zahnPhase == ZAHN_FERTIG) {
          anteil = 0.0f;
          ringCol = rgb(120, 255, 170);
        }
        drawEdgeProgress(anteil, ringCol, true);
      }
      if (qNeu && zahnPhase == ZAHN_LAUF) {
        char zeit[8];
        snprintf(zeit, sizeof(zeit), "%d:%02d", sek / 60, sek % 60);
        zahnKopfzeile(zeit, zahnPausiert ? "Pause" : zahnHinweis(q),
                      zahnPausiert ? rgb(255, 200, 80) : rgb(170, 210, 230));
      }
    }
    if (ringNeu && zahnPhase == ZAHN_LAUF && !setupHoldAktiv) {
      float anteil = (float)zahnRestMs(jetzt) / (float)ZAHN_DAUER_MS;
      uint16_t ringCol = zahnPausiert ? rgb(255, 190, 70) : rgb(70, 210, 255);
      drawEdgeProgress(anteil, ringCol, true);
    }
    if (sekNeu && zahnPhase == ZAHN_LAUF) {
      char zeit[8];
      snprintf(zeit, sizeof(zeit), "%d:%02d", sek / 60, sek % 60);
      zahnKopfzeile(zeit, zahnPausiert ? "Pause" : zahnHinweis(q),
                    zahnPausiert ? rgb(255, 200, 80) : rgb(170, 210, 230));
    } else if (sekNeu && zahnPhase == ZAHN_COUNT) {
      char buf[4];
      snprintf(buf, sizeof(buf), "%d", sek);
      zahnKopfzeile(buf, "", WEISS);
    }
  }

  if (zahnPhase == ZAHN_LAUF) {
    float anteil = (float)zahnRestMs(jetzt) / (float)ZAHN_DAUER_MS;
    uint8_t glow = (uint8_t)(18 + anteil * 30);
    zahnLed(0, glow, glow + 10);
  } else if (zahnPhase == ZAHN_FERTIG) {
    uint8_t phase = (uint8_t)((jetzt / 120) % 6);
    static const uint8_t cols[6][3] = {
      {80, 0, 0}, {80, 40, 0}, {70, 70, 0}, {0, 80, 0}, {0, 30, 80}, {70, 0, 70}
    };
    zahnLed(cols[phase][0], cols[phase][1], cols[phase][2]);
  }

  zahnLetztePhase = (int)zahnPhase;
  zahnLetzteSek = sek;
  zahnLetzterRing = ringKey;
  zahnLetzteQ = q;
  zahnLetzteWobble = wobble;
  zahnLetztePause = zahnPausiert;
  zahnLetzteZeichnung = jetzt;
  return true;
}
