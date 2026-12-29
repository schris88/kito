#pragma once
#include <Arduino.h>
#include <Arduino_GFX_Library.h>

// Tooth-brushing timer page. Drawn into the existing 320x172 canvas.

extern Arduino_Canvas *gfx;
extern const uint16_t SCHWARZ;
extern const uint16_t WEISS;
void rgbLedWrite(uint8_t pin, uint8_t r, uint8_t g, uint8_t b);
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
static bool zahnLetztePause = false;
static unsigned long zahnLetzteZeichnung = 0;
static uint8_t zahnLedR = 0, zahnLedG = 0, zahnLedB = 0;

static const unsigned long ZAHN_IDLE_MS = 1400;
static const unsigned long ZAHN_COUNT_MS = 3000;
static const unsigned long ZAHN_DAUER_MS = 180000;
static const unsigned long ZAHN_FERTIG_MS = 4500;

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
  zahnLetztePause = false;
  zahnLetzteZeichnung = 0;
  zahnLed(0, 0, 0);
}

inline void zahnStop() {
  zahnPhase = ZAHN_IDLE;
  zahnPausiert = false;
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
  // returns 0 = stay, 1 = leave to eyes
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
  // countdown: ignore
  return 0;
}

static void zahnKatze(int cx, int cy, bool putzen, unsigned long jetzt) {
  uint16_t fell = rgb(255, 168, 72);
  uint16_t dunkel = rgb(214, 112, 36);
  uint16_t rosa = rgb(255, 140, 150);
  gfx->fillTriangle(cx - 28, cy - 8, cx - 18, cy - 36, cx - 6, cy - 10, fell);
  gfx->fillTriangle(cx + 28, cy - 8, cx + 18, cy - 36, cx + 6, cy - 10, fell);
  gfx->fillTriangle(cx - 24, cy - 12, cx - 18, cy - 30, cx - 10, cy - 12, rosa);
  gfx->fillTriangle(cx + 24, cy - 12, cx + 18, cy - 30, cx + 10, cy - 12, rosa);
  gfx->fillCircle(cx, cy, 34, fell);
  gfx->fillCircle(cx - 12, cy - 4, 7, WEISS);
  gfx->fillCircle(cx + 12, cy - 4, 7, WEISS);
  gfx->fillCircle(cx - 12, cy - 3, 3, rgb(40, 36, 48));
  gfx->fillCircle(cx + 12, cy - 3, 3, rgb(40, 36, 48));
  gfx->fillCircle(cx, cy + 8, 3, rosa);
  gfx->drawLine(cx - 8, cy + 16, cx + 8, cy + 16, dunkel);
  // toothbrush
  int bx = cx + 30;
  int by = cy + 10 + (putzen ? (int)(sinf(jetzt / 90.0f) * 4) : 0);
  gfx->fillRoundRect(bx, by, 28, 6, 2, rgb(80, 190, 255));
  gfx->fillRoundRect(bx + 24, by - 6, 8, 16, 2, WEISS);
  gfx->fillRect(bx + 26, by - 4, 4, 4, rgb(180, 230, 255));
  if (putzen) {
    for (int i = 0; i < 4; i++) {
      int fx = cx - 18 + i * 12;
      int fy = cy + 22 + (int)(sinf(jetzt / 140.0f + i) * 3);
      gfx->fillCircle(fx, fy, 3, rgb(230, 245, 255));
    }
  }
}

static void zahnRing(int cx, int cy, int r, int dick, float anteil, uint16_t col, uint16_t bg) {
  // anteil 1 = full, 0 = empty. Draw background ring then remaining arc.
  for (int a = 0; a < 360; a += 3) {
    float rad = a * 0.0174533f;
    int x = cx + (int)(cosf(rad) * r);
    int y = cy + (int)(sinf(rad) * r);
    gfx->fillCircle(x, y, dick / 2, bg);
  }
  int steps = (int)(anteil * 120.0f);
  for (int i = 0; i < steps; i++) {
    float rad = (-90.0f + i * 3.0f) * 0.0174533f;
    int x = cx + (int)(cosf(rad) * r);
    int y = cy + (int)(sinf(rad) * r);
    gfx->fillCircle(x, y, dick / 2, col);
  }
}

static void zahnQuadrant(int q, int x, int y) {
  // 0 oben links, 1 oben rechts, 2 unten links, 3 unten rechts
  uint16_t zahn = rgb(245, 250, 255);
  uint16_t aktiv = rgb(80, 210, 255);
  gfx->fillRoundRect(x, y, 36, 28, 6, rgb(30, 40, 55));
  gfx->fillRoundRect(x + 6, y + 5, 24, 18, 5, zahn);
  int hx = (q == 0 || q == 2) ? x + 8 : x + 20;
  int hy = (q <= 1) ? y + 7 : y + 15;
  gfx->fillRoundRect(hx, hy, 10, 8, 2, aktiv);
}

inline bool zahnZeichnen(unsigned long jetzt) {
  int sek = -1;
  int ringKey = -1;
  int q = -1;
  if (zahnPhase == ZAHN_COUNT) {
    sek = 3 - (int)((jetzt - zahnPhaseSeit) / 1000);
    if (sek < 1) sek = 1;
  } else if (zahnPhase == ZAHN_LAUF) {
    unsigned long rest = zahnRestMs(jetzt);
    sek = (int)((rest + 999) / 1000);
    ringKey = (int)(((float)rest / (float)ZAHN_DAUER_MS) * 120.0f);
    unsigned long elapsed = ZAHN_DAUER_MS - rest;
    q = (int)(elapsed / 45000UL);
    if (q > 3) q = 3;
  }

  bool anim = (zahnPhase == ZAHN_LAUF && !zahnPausiert);
  bool changed = zahnLetztePhase != (int)zahnPhase || zahnLetzteSek != sek ||
                 zahnLetzterRing != ringKey || zahnLetzteQ != q ||
                 zahnLetztePause != zahnPausiert;
  bool due = anim && (jetzt - zahnLetzteZeichnung >= 40);
  if (!changed && !due) {
    if (zahnPhase == ZAHN_FERTIG) {
      uint8_t phase = (uint8_t)((jetzt / 120) % 6);
      static const uint8_t cols[6][3] = {
        {80, 0, 0}, {80, 40, 0}, {70, 70, 0}, {0, 80, 0}, {0, 30, 80}, {70, 0, 70}
      };
      zahnLed(cols[phase][0], cols[phase][1], cols[phase][2]);
    }
    return false;
  }

  zahnLetztePhase = (int)zahnPhase;
  zahnLetzteSek = sek;
  zahnLetzterRing = ringKey;
  zahnLetzteQ = q;
  zahnLetztePause = zahnPausiert;
  zahnLetzteZeichnung = jetzt;

  gfx->fillScreen(rgb(8, 16, 28));

  if (zahnPhase == ZAHN_IDLE) {
    zahnKatze(118, 88, false, jetzt);
    gfx->setFont(NULL);
    gfx->setTextSize(2);
    gfx->setTextColor(WEISS);
    gfx->setCursor(188, 62);
    gfx->print("3:00");
    gfx->setTextSize(1);
    gfx->setTextColor(rgb(160, 200, 220));
    gfx->setCursor(188, 92);
    gfx->print("gleich");
    gfx->setCursor(188, 106);
    gfx->print("gehts los");
    zahnLed(20, 40, 50);
    return true;
  }

  if (zahnPhase == ZAHN_COUNT) {
    int rest = 3 - (int)((jetzt - zahnPhaseSeit) / 1000);
    if (rest < 1) rest = 1;
    zahnKatze(160, 92, false, jetzt);
    char buf[4];
    snprintf(buf, sizeof(buf), "%d", rest);
    gfx->setTextSize(4);
    gfx->setTextColor(rgb(255, 214, 90));
    gfx->setCursor(148, 18);
    gfx->print(buf);
    zahnLed(40, 30, 10);
    return true;
  }

  if (zahnPhase == ZAHN_FERTIG) {
    zahnKatze(160, 86, false, jetzt);
    gfx->setTextSize(2);
    gfx->setTextColor(rgb(120, 255, 170));
    gfx->setCursor(108, 140);
    gfx->print("Fertig!");
    // sparkle tooth
    gfx->fillRoundRect(250, 28, 28, 34, 8, WEISS);
    gfx->fillCircle(258, 28, 3, rgb(255, 240, 120));
    gfx->fillCircle(272, 24, 2, rgb(180, 230, 255));
    uint8_t phase = (uint8_t)((jetzt / 120) % 6);
    static const uint8_t cols[6][3] = {
      {80, 0, 0}, {80, 40, 0}, {70, 70, 0}, {0, 80, 0}, {0, 30, 80}, {70, 0, 70}
    };
    zahnLed(cols[phase][0], cols[phase][1], cols[phase][2]);
    return true;
  }

  unsigned long rest = zahnRestMs(jetzt);
  float anteil = (float)rest / (float)ZAHN_DAUER_MS;

  uint16_t ringCol = zahnPausiert ? rgb(255, 190, 70) : rgb(70, 210, 255);
  zahnRing(78, 86, 52, 10, anteil, ringCol, rgb(30, 44, 60));
  zahnKatze(78, 90, !zahnPausiert, jetzt);

  char zeit[8];
  snprintf(zeit, sizeof(zeit), "%d:%02d", sek / 60, sek % 60);
  gfx->setTextSize(3);
  gfx->setTextColor(WEISS);
  gfx->setCursor(168, 28);
  gfx->print(zeit);

  zahnQuadrant(q, 176, 78);
  gfx->setTextSize(1);
  gfx->setTextColor(rgb(170, 210, 230));
  gfx->setCursor(168, 116);
  if (q == 0) gfx->print("oben links");
  else if (q == 1) gfx->print("oben rechts");
  else if (q == 2) gfx->print("unten links");
  else gfx->print("unten rechts");

  if (zahnPausiert) {
    gfx->setTextColor(rgb(255, 200, 80));
    gfx->setCursor(176, 140);
    gfx->print("Pause");
  }

  uint8_t glow = (uint8_t)(18 + anteil * 30);
  zahnLed(0, glow, glow + 10);
  return true;
}
