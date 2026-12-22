#pragma once
#include <Arduino.h>
#include <Preferences.h>
#include <Arduino_GFX_Library.h>

// Chrome-Dino-style cat runner for the 320x172 ST7789.
// Drawing goes through the existing full-screen Arduino_Canvas (gfx),
// so a single flush per frame stays flicker-free without a second 110 KB buffer.

extern Arduino_Canvas *gfx;
extern const uint16_t WEISS;
extern const GFXfont FreeSansBold12pt7b;

static const int KATZE_W = 320;
static const int KATZE_H = 172;
static const int KATZE_GROUND_Y = 146;
static const int KATZE_X = 28;
static const int KATZE_STAND_H = 34;
static const int KATZE_JUMP_H = 28;
static const float KATZE_GRAVITY = 1380.0f;
static const float KATZE_JUMP_V = -460.0f;
static const unsigned long KATZE_COYOTE_MS = 80;
static const unsigned long KATZE_BUFFER_MS = 80;
static const unsigned long KATZE_GO_LOCK_MS = 350;
static const int KATZE_MAX_OBS = 5;
static const int KATZE_BIRD_SCORE = 60;
static const uint32_t KATZE_DAY_NIGHT_SCORE = 700;

enum KatzeObsTyp : uint8_t {
  KOBS_WOLLE = 0,
  KOBS_WOLLE_GROSS = 1,
  KOBS_WOLLE_ZWEI = 2,
  KOBS_VOGEL_TIEF = 3,
  KOBS_VOGEL_HOCH = 4
};

struct KatzeObs {
  float x;
  uint8_t typ;
  uint8_t farbe;
  bool aktiv;
};

static KatzeObs katzeObs[KATZE_MAX_OBS];
static float katzeY = 0;
static float katzeVY = 0;
static bool katzeAmBoden = true;
static unsigned long katzeBodenSeit = 0;
static unsigned long katzePufferBis = 0;
static unsigned long katzeLetzteMs = 0;
static unsigned long katzeStartMs = 0;
static unsigned long katzeGameOverMs = 0;
static unsigned long katzeLedFlashBis = 0;
static uint8_t katzeLedFlashArt = 0;  // 0 none, 1 celebrate, 2 hit
static float katzeScroll = 0;
static float katzeSpeed = 125.0f;
static uint32_t katzeScore = 0;
static uint32_t katzeHi = 0;
static uint32_t katzeNaechsteFeier = 100;
static bool katzeGameOver = false;
static bool katzeLaeuft = false;
static uint8_t katzeLaufFrame = 0;
static unsigned long katzeLaufWechsel = 0;
static float katzeSpawnX = 320;
static Preferences katzePrefs;

static uint16_t katzeRgb(uint8_t r, uint8_t g, uint8_t b) {
  return rgb(r, g, b);
}

static uint16_t katzeWollFarbe(uint8_t i) {
  switch (i % 4) {
    case 0: return katzeRgb(235, 70, 175);
    case 1: return katzeRgb(40, 210, 220);
    case 2: return katzeRgb(255, 120, 90);
    default: return katzeRgb(255, 210, 55);
  }
}

static void katzeLadeHi() {
  katzePrefs.begin("kito_game", true);
  katzeHi = katzePrefs.getUInt("hi", 0);
  katzePrefs.end();
}

static void katzeSpeichereHi() {
  if (katzeScore <= katzeHi) return;
  katzeHi = katzeScore;
  katzePrefs.begin("kito_game", false);
  katzePrefs.putUInt("hi", katzeHi);
  katzePrefs.end();
}

static void katzeLedAus() {
  rgbLedWrite(RGB_LED, 0, 0, 0);
}

void katzeStop() {
  katzeSpeichereHi();
  katzeLaeuft = false;
  katzeLedAus();
}

static bool katzeIstNacht() {
  return ((katzeScore / KATZE_DAY_NIGHT_SCORE) & 1u) == 1u;
}

static void katzeResetLauf(unsigned long jetzt) {
  katzeY = (float)(KATZE_GROUND_Y - KATZE_STAND_H);
  katzeVY = 0;
  katzeAmBoden = true;
  katzeBodenSeit = jetzt;
  katzePufferBis = 0;
  katzeLetzteMs = jetzt;
  katzeStartMs = jetzt;
  katzeGameOverMs = 0;
  katzeLedFlashBis = 0;
  katzeLedFlashArt = 0;
  katzeScroll = 0;
  katzeSpeed = 125.0f;
  katzeScore = 0;
  katzeNaechsteFeier = 100;
  katzeGameOver = false;
  katzeLaufFrame = 0;
  katzeLaufWechsel = jetzt;
  katzeSpawnX = 340;
  for (int i = 0; i < KATZE_MAX_OBS; i++) katzeObs[i].aktiv = false;
}

void katzeStart() {
  katzeLadeHi();
  katzeResetLauf(millis());
  katzeLaeuft = true;
}

bool katzeIstGameOver() {
  return katzeGameOver;
}

static int katzeKatzeH() {
  return katzeAmBoden ? KATZE_STAND_H : KATZE_JUMP_H;
}

static void katzeSpringe(unsigned long jetzt) {
  if (katzeGameOver || !katzeLaeuft) return;
  bool coyote = !katzeAmBoden && katzeVY >= 0.0f &&
                (jetzt - katzeBodenSeit) <= KATZE_COYOTE_MS;
  if (katzeAmBoden || coyote) {
    katzeVY = KATZE_JUMP_V;
    katzeAmBoden = false;
    katzePufferBis = 0;
  } else {
    katzePufferBis = jetzt + KATZE_BUFFER_MS;
  }
}

void katzePressDown(unsigned long jetzt) {
  if (!katzeLaeuft) return;
  if (katzeGameOver) return;
  katzeSpringe(jetzt);
}

void katzePressRelease(unsigned long jetzt) {
  if (!katzeLaeuft || !katzeGameOver) return;
  if (jetzt - katzeGameOverMs < KATZE_GO_LOCK_MS) return;
  katzeResetLauf(jetzt);
}

static void katzeSpawn(float x) {
  int slot = -1;
  for (int i = 0; i < KATZE_MAX_OBS; i++) {
    if (!katzeObs[i].aktiv) { slot = i; break; }
  }
  if (slot < 0) return;

  uint8_t typ = KOBS_WOLLE;
  uint32_t r = (uint32_t)(katzeScore * 17u + (uint32_t)x * 13u + (uint32_t)millis());
  r ^= r << 7;
  if (katzeScore < 15) {
    typ = KOBS_WOLLE;
  } else if (katzeScore >= (uint32_t)KATZE_BIRD_SCORE && (r % 5u) == 0) {
    typ = ((r >> 3) & 1u) ? KOBS_VOGEL_HOCH : KOBS_VOGEL_TIEF;
  } else if (katzeScore >= 120 && (r % 7u) == 0) {
    typ = KOBS_WOLLE_ZWEI;
  } else if ((r % 4u) == 0) {
    typ = KOBS_WOLLE_GROSS;
  }

  katzeObs[slot].x = x;
  katzeObs[slot].typ = typ;
  katzeObs[slot].farbe = (uint8_t)(r % 4u);
  katzeObs[slot].aktiv = true;

  float gap = 145.0f + katzeSpeed * 0.65f + (float)((r >> 5) % 85u);
  if (katzeScore < 40) gap += 30.0f;
  if (typ == KOBS_WOLLE_ZWEI) gap += 22.0f;
  katzeSpawnX = x + gap;
}

static bool katzeAabb(int ax, int ay, int aw, int ah, int bx, int by, int bw, int bh) {
  return ax < bx + bw && ax + aw > bx && ay < by + bh && ay + ah > by;
}

static void katzeHitboxKatze(int &x, int &y, int &w, int &h) {
  int kh = katzeKatzeH();
  x = KATZE_X + 9;
  y = (int)katzeY + 7;
  w = 18;
  h = kh - 10;
}

static void katzeHitboxObs(const KatzeObs &o, int &x, int &y, int &w, int &h) {
  int ox = (int)o.x;
  switch (o.typ) {
    case KOBS_WOLLE:
      x = ox + 5; y = KATZE_GROUND_Y - 15; w = 13; h = 13; break;
    case KOBS_WOLLE_GROSS:
      x = ox + 6; y = KATZE_GROUND_Y - 21; w = 18; h = 19; break;
    case KOBS_WOLLE_ZWEI:
      x = ox + 5; y = KATZE_GROUND_Y - 16; w = 26; h = 14; break;
    case KOBS_VOGEL_TIEF:
      x = ox + 6; y = KATZE_GROUND_Y - 28; w = 20; h = 14; break;
    default:
      x = ox + 6; y = 64; w = 20; h = 14; break;
  }
}

static void katzeKollision(unsigned long jetzt) {
  int cx, cy, cw, ch;
  katzeHitboxKatze(cx, cy, cw, ch);
  for (int i = 0; i < KATZE_MAX_OBS; i++) {
    if (!katzeObs[i].aktiv) continue;
    int ox, oy, ow, oh;
    katzeHitboxObs(katzeObs[i], ox, oy, ow, oh);
    if (katzeAabb(cx, cy, cw, ch, ox, oy, ow, oh)) {
      katzeGameOver = true;
      katzeGameOverMs = jetzt;
      katzeVY = 0;
      katzeLedFlashArt = 2;
      katzeLedFlashBis = jetzt + 280;
      katzeSpeichereHi();
      return;
    }
  }
}

static void katzeZeichneHimmel(unsigned long jetzt, bool nacht) {
  if (nacht) {
    uint16_t top = katzeRgb(16, 28, 62);
    gfx->fillRect(0, 0, KATZE_W, 58, top);
    gfx->fillRect(0, 58, KATZE_W, 44, katzeRgb(28, 52, 96));
    gfx->fillRect(0, 102, KATZE_W, 44, katzeRgb(46, 82, 122));
    // Dezente funkelnde Sterne
    static const int16_t sx[8] = { 26, 74, 118, 162, 198, 232, 304, 145 };
    static const int16_t sy[8] = { 18, 40, 22, 34, 16, 44, 52, 68 };
    for (int i = 0; i < 8; i++) {
      bool hell = (((jetzt / 350) + i) % 3) != 0;
      gfx->drawPixel(sx[i], sy[i], hell ? katzeRgb(240, 245, 255) : katzeRgb(130, 152, 195));
    }
    // Saubere Mondsichel (Ausschnitt exakt in oberer Himmelsfarbe)
    gfx->fillCircle(278, 28, 11, katzeRgb(255, 236, 170));
    gfx->fillCircle(283, 24, 9, top);
  } else {
    gfx->fillRect(0, 0, KATZE_W, 58, katzeRgb(68, 152, 224));
    gfx->fillRect(0, 58, KATZE_W, 44, katzeRgb(104, 182, 238));
    gfx->fillRect(0, 102, KATZE_W, 44, katzeRgb(154, 212, 246));
    // Freundliche Sonne mit Strahlen
    uint16_t strahl = katzeRgb(255, 224, 105);
    for (int k = 0; k < 8; k++) {
      float a = k * 0.785398f + (float)(jetzt % 8000UL) * 0.00025f;
      int x1 = 278 + (int)roundf(cosf(a) * 14.0f);
      int y1 = 28 + (int)roundf(sinf(a) * 14.0f);
      int x2 = 278 + (int)roundf(cosf(a) * 18.0f);
      int y2 = 28 + (int)roundf(sinf(a) * 18.0f);
      gfx->drawLine(x1, y1, x2, y2, strahl);
    }
    gfx->fillCircle(278, 28, 11, katzeRgb(255, 234, 100));
  }
}

static void katzeZeichneWolke(int x, int y, uint16_t c) {
  gfx->fillCircle(x, y, 8, c);
  gfx->fillCircle(x + 10, y - 3, 10, c);
  gfx->fillCircle(x + 22, y, 8, c);
  gfx->fillRoundRect(x - 4, y, 32, 8, 4, c);
}

static void katzeZeichneBoden() {
  gfx->fillRect(0, KATZE_GROUND_Y, KATZE_W, KATZE_H - KATZE_GROUND_Y, katzeRgb(54, 92, 62));
  gfx->drawFastHLine(0, KATZE_GROUND_Y, KATZE_W, katzeRgb(168, 214, 120));
  gfx->drawFastHLine(0, KATZE_GROUND_Y + 1, KATZE_W, katzeRgb(92, 140, 78));
  int off = ((int)katzeScroll) % 28;
  for (int x = -off; x < KATZE_W + 8; x += 28) {
    gfx->fillRect(x + 4, KATZE_GROUND_Y + 8, 3, 2, katzeRgb(120, 96, 62));
    gfx->fillRect(x + 16, KATZE_GROUND_Y + 14, 2, 2, katzeRgb(86, 70, 48));
    gfx->drawFastVLine(x + 22, KATZE_GROUND_Y + 5, 5, katzeRgb(120, 186, 90));
    gfx->drawPixel(x + 21, KATZE_GROUND_Y + 6, katzeRgb(150, 210, 110));
    gfx->drawPixel(x + 23, KATZE_GROUND_Y + 7, katzeRgb(150, 210, 110));
  }
}

static void katzeZeichneKatzeFigur(int x, int y, bool sprung, bool bonk, uint8_t frame) {
  uint16_t fell = katzeRgb(255, 168, 72);
  uint16_t fellDunkel = katzeRgb(214, 112, 36);
  uint16_t bauch = katzeRgb(255, 214, 150);
  uint16_t rosa = katzeRgb(255, 140, 150);
  uint16_t auge = katzeRgb(40, 36, 48);
  uint16_t bart = katzeRgb(255, 236, 210);
  int bodyY = sprung ? y + 6 : y + 10;
  int bodyH = sprung ? 14 : 16;

  gfx->drawLine(x + 3, bodyY + 8, x - 6, bodyY + (sprung ? -2 : 1), fellDunkel);
  gfx->drawLine(x + 3, bodyY + 9, x - 7, bodyY + (sprung ? 0 : 3), fell);
  gfx->fillCircle(x - 7, bodyY + (sprung ? -1 : 2), 3, fell);

  gfx->fillRoundRect(x + 4, bodyY, 22, bodyH, 7, fell);
  gfx->fillRoundRect(x + 9, bodyY + 6, 12, 8, 3, bauch);

  int hx = x + 24;
  int hy = sprung ? y + 8 : y + 10;
  gfx->fillCircle(hx, hy, 10, fell);
  gfx->fillTriangle(hx - 9, hy - 4, hx - 4, hy - 16, hx - 1, hy - 5, fell);
  gfx->fillTriangle(hx + 1, hy - 5, hx + 7, hy - 16, hx + 9, hy - 3, fell);
  gfx->fillTriangle(hx - 7, hy - 5, hx - 4, hy - 13, hx - 2, hy - 5, rosa);
  gfx->fillTriangle(hx + 3, hy - 5, hx + 6, hy - 13, hx + 8, hy - 4, rosa);

  if (bonk) {
    gfx->drawLine(hx - 6, hy - 3, hx - 2, hy + 1, auge);
    gfx->drawLine(hx - 6, hy + 1, hx - 2, hy - 3, auge);
    gfx->drawLine(hx + 2, hy - 3, hx + 6, hy + 1, auge);
    gfx->drawLine(hx + 2, hy + 1, hx + 6, hy - 3, auge);
    gfx->drawLine(hx - 5, hy - 2, hx - 3, hy, auge);
    gfx->drawLine(hx + 3, hy - 2, hx + 5, hy, auge);
  } else {
    gfx->fillCircle(hx - 4, hy - 1, 3, WEISS);
    gfx->fillCircle(hx + 4, hy - 1, 3, WEISS);
    gfx->fillCircle(hx - 3, hy - 1, 1, auge);
    gfx->fillCircle(hx + 5, hy - 1, 1, auge);
  }
  gfx->fillTriangle(hx - 1, hy + 3, hx + 2, hy + 3, hx, hy + 5, rosa);
  gfx->drawLine(hx - 9, hy + 2, hx - 16, hy + 1, bart);
  gfx->drawLine(hx - 9, hy + 4, hx - 16, hy + 6, bart);
  gfx->drawLine(hx + 9, hy + 2, hx + 16, hy + 1, bart);
  gfx->drawLine(hx + 9, hy + 4, hx + 16, hy + 6, bart);

  int fussY = y + (sprung ? KATZE_JUMP_H : KATZE_STAND_H);
  if (sprung) {
    gfx->fillRoundRect(x + 8, fussY - 7, 7, 5, 2, fellDunkel);
    gfx->fillRoundRect(x + 18, fussY - 8, 7, 5, 2, fellDunkel);
  } else if (frame == 0) {
    gfx->fillRoundRect(x + 7, fussY - 9, 6, 9, 2, fellDunkel);
    gfx->fillRoundRect(x + 20, fussY - 7, 6, 7, 2, fellDunkel);
  } else {
    gfx->fillRoundRect(x + 8, fussY - 7, 6, 7, 2, fellDunkel);
    gfx->fillRoundRect(x + 19, fussY - 9, 6, 9, 2, fellDunkel);
  }
}

static void katzeZeichneWolle(int x, int y, int r, uint16_t col) {
  uint16_t dunkel = katzeRgb(
      (uint8_t)(((col >> 11) & 0x1F) * 6),
      (uint8_t)(((col >> 5) & 0x3F) * 3),
      (uint8_t)((col & 0x1F) * 6));
  gfx->fillCircle(x, y, r, col);
  gfx->drawCircle(x, y, r - 2, dunkel);
  gfx->drawCircle(x, y, r / 2, dunkel);
  gfx->drawLine(x - r + 2, y - 1, x + r - 3, y + 2, dunkel);
  gfx->drawLine(x - 2, y - r + 2, x + 3, y + r - 3, dunkel);
  gfx->drawLine(x + r - 1, y + 1, x + r + 7, y + 4, col);
  gfx->drawPixel(x + r + 8, y + 5, col);
}

static void katzeZeichneVogel(int x, int y, bool fluegelHoch) {
  uint16_t leib = katzeRgb(58, 66, 86);
  uint16_t fluegel = katzeRgb(150, 164, 190);
  uint16_t schnabel = katzeRgb(255, 186, 60);
  // Vogel schaut nach LINKS (fliegt auf die Katze zu)
  gfx->fillRoundRect(x + 11, y + 7, 18, 9, 4, leib);
  gfx->fillCircle(x + 11, y + 10, 5, leib);
  gfx->fillTriangle(x + 7, y + 10, x, y + 11, x + 7, y + 13, schnabel);
  gfx->fillCircle(x + 10, y + 9, 1, WEISS);
  gfx->fillTriangle(x + 32, y + 10, x + 27, y + 8, x + 27, y + 13, leib);
  if (fluegelHoch) {
    gfx->fillTriangle(x + 14, y + 9, x + 26, y + 9, x + 21, y - 4, fluegel);
    gfx->fillTriangle(x + 16, y + 9, x + 24, y + 9, x + 21, y - 1, katzeRgb(190, 200, 220));
  } else {
    gfx->fillTriangle(x + 14, y + 12, x + 26, y + 12, x + 21, y + 22, fluegel);
    gfx->fillTriangle(x + 16, y + 12, x + 24, y + 12, x + 21, y + 19, katzeRgb(190, 200, 220));
  }
}

static void katzeZeichneZahl(int x, int y, const char *prefix, uint32_t n, uint16_t farbe) {
  char buf[16];
  snprintf(buf, sizeof(buf), "%s%05lu", prefix, (unsigned long)n);
  gfx->setFont(NULL);
  gfx->setTextSize(1);
  gfx->setTextColor(farbe);
  gfx->setCursor(x, y);
  gfx->print(buf);
}

static void katzeZeichneHud(unsigned long jetzt, bool nacht) {
  uint16_t basis = nacht ? katzeRgb(230, 236, 245) : katzeRgb(24, 38, 58);
  bool feier = (katzeLedFlashArt == 1 && jetzt < katzeLedFlashBis && (((jetzt / 90) & 1) == 0));
  katzeZeichneZahl(210, 6, "HI ", katzeHi, basis);
  katzeZeichneZahl(270, 6, "", katzeScore, feier ? katzeRgb(255, 220, 60) : basis);
}

static void katzeZeichneGameOver() {
  gfx->fillRoundRect(74, 42, 172, 88, 12, katzeRgb(18, 22, 36));
  gfx->drawRoundRect(74, 42, 172, 88, 12, katzeRgb(255, 214, 90));
  gfx->drawRoundRect(75, 43, 170, 86, 11, katzeRgb(255, 214, 90));
  // Mini-Krone statt Text
  uint16_t gold = katzeRgb(255, 214, 72);
  gfx->fillRect(148, 60, 24, 5, gold);
  gfx->fillTriangle(148, 60, 146, 51, 154, 58, gold);
  gfx->fillTriangle(155, 60, 160, 49, 165, 60, gold);
  gfx->fillTriangle(166, 58, 174, 51, 172, 60, gold);
  // Numerische Punkte / Highscore
  gfx->setFont(NULL);
  gfx->setTextSize(1);
  char buf[28];
  snprintf(buf, sizeof(buf), "%05lu   HI %05lu", (unsigned long)katzeScore, (unsigned long)katzeHi);
  gfx->setTextColor(katzeRgb(220, 232, 245));
  gfx->setCursor(160 - (int)strlen(buf) * 3, 73);
  gfx->print(buf);
  // Grosser gruener Play-Button
  gfx->fillCircle(160, 104, 15, katzeRgb(64, 208, 118));
  gfx->drawCircle(160, 104, 15, WEISS);
  gfx->fillTriangle(155, 96, 155, 112, 169, 104, WEISS);
}

static void katzeZeichneSzene(unsigned long jetzt) {
  bool nacht = katzeIstNacht();
  katzeZeichneHimmel(jetzt, nacht);
  uint16_t w1 = nacht ? katzeRgb(168, 196, 220) : katzeRgb(246, 250, 255);
  uint16_t w2 = nacht ? katzeRgb(140, 172, 204) : katzeRgb(220, 238, 252);
  uint16_t w3 = nacht ? katzeRgb(188, 210, 228) : katzeRgb(255, 255, 255);
  int c1 = 320 - ((int)(katzeScroll * 0.25f) % 380);
  int c2 = 320 - ((int)(katzeScroll * 0.18f + 140) % 400);
  int c3 = 320 - ((int)(katzeScroll * 0.32f + 250) % 420);
  katzeZeichneWolke(c1, 36, w1);
  katzeZeichneWolke(c2, 54, w2);
  katzeZeichneWolke(c3, 28, w3);
  katzeZeichneBoden();

  bool fluegelHoch = ((jetzt / 140) & 1) == 0;
  for (int i = 0; i < KATZE_MAX_OBS; i++) {
    if (!katzeObs[i].aktiv) continue;
    int ox = (int)katzeObs[i].x;
    uint16_t col = katzeWollFarbe(katzeObs[i].farbe);
    switch (katzeObs[i].typ) {
      case KOBS_WOLLE:
        katzeZeichneWolle(ox + 11, KATZE_GROUND_Y - 11, 10, col);
        break;
      case KOBS_WOLLE_GROSS:
        katzeZeichneWolle(ox + 14, KATZE_GROUND_Y - 14, 13, col);
        break;
      case KOBS_WOLLE_ZWEI:
        katzeZeichneWolle(ox + 10, KATZE_GROUND_Y - 10, 9, col);
        katzeZeichneWolle(ox + 26, KATZE_GROUND_Y - 10, 9, katzeWollFarbe(katzeObs[i].farbe + 1));
        break;
      case KOBS_VOGEL_TIEF:
        katzeZeichneVogel(ox, KATZE_GROUND_Y - 32, fluegelHoch);
        break;
      default:
        katzeZeichneVogel(ox, 60, fluegelHoch);
        break;
    }
  }

  bool sprung = !katzeAmBoden && !katzeGameOver;
  katzeZeichneKatzeFigur(KATZE_X, (int)katzeY, sprung, katzeGameOver, katzeLaufFrame);
  katzeZeichneHud(jetzt, nacht);
  if (katzeGameOver) katzeZeichneGameOver();
}

void katzeLedTick(unsigned long jetzt) {
  if (!katzeLaeuft) return;
  if (katzeLedFlashArt != 0 && jetzt < katzeLedFlashBis) {
    if (katzeLedFlashArt == 2) {
      rgbLedWrite(RGB_LED, 140, 0, 0);
    } else {
      static const uint8_t farben[6][3] = {
        { 90, 0, 0 }, { 90, 40, 0 }, { 80, 80, 0 },
        { 0, 90, 0 }, { 0, 40, 90 }, { 80, 0, 80 }
      };
      int z = (int)((jetzt / 80) % 6);
      rgbLedWrite(RGB_LED, farben[z][0], farben[z][1], farben[z][2]);
    }
    return;
  }
  if (katzeLedFlashArt != 0 && jetzt >= katzeLedFlashBis) katzeLedFlashArt = 0;
  if (katzeGameOver) {
    rgbLedWrite(RGB_LED, 18, 0, 0);
    return;
  }
  uint8_t puls = (uint8_t)(18 + ((jetzt / 12) % 20));
  rgbLedWrite(RGB_LED, 0, puls, puls / 2);
}

bool katzeTick(unsigned long jetzt) {
  if (!katzeLaeuft) return false;
  if (katzeLetzteMs == 0) katzeLetzteMs = jetzt;
  float dt = (jetzt - katzeLetzteMs) / 1000.0f;
  if (dt > 0.05f) dt = 0.05f;
  if (dt < 0.001f) dt = 0.001f;
  katzeLetzteMs = jetzt;

  if (!katzeGameOver) {
    katzeSpeed = 125.0f + (float)katzeScore * 0.22f;
    if (katzeSpeed > 220.0f) katzeSpeed = 220.0f;
    katzeScroll += katzeSpeed * dt;
    katzeScore = (uint32_t)(katzeScroll / 8.0f);

    if (!katzeAmBoden) {
      katzeVY += KATZE_GRAVITY * dt;
      katzeY += katzeVY * dt;
      float bodenY = (float)(KATZE_GROUND_Y - KATZE_STAND_H);
      if (katzeY >= bodenY) {
        katzeY = bodenY;
        katzeVY = 0;
        katzeAmBoden = true;
        katzeBodenSeit = jetzt;
        if (jetzt <= katzePufferBis) katzeSpringe(jetzt);
      }
    } else {
      katzeY = (float)(KATZE_GROUND_Y - KATZE_STAND_H);
      if (jetzt - katzeLaufWechsel >= 110) {
        katzeLaufWechsel = jetzt;
        katzeLaufFrame ^= 1;
      }
    }

    for (int i = 0; i < KATZE_MAX_OBS; i++) {
      if (!katzeObs[i].aktiv) continue;
      katzeObs[i].x -= katzeSpeed * dt;
      if (katzeObs[i].x < -48) katzeObs[i].aktiv = false;
    }
    if (katzeSpawnX < 320.0f + 8.0f) katzeSpawn(katzeSpawnX);
    katzeSpawnX -= katzeSpeed * dt;
    if (katzeSpawnX < 250.0f) {
      bool frei = true;
      for (int i = 0; i < KATZE_MAX_OBS; i++) {
        if (katzeObs[i].aktiv && katzeObs[i].x > 230.0f) frei = false;
      }
      if (frei) katzeSpawn(330.0f);
    }

    katzeKollision(jetzt);

    if (!katzeGameOver && katzeScore >= katzeNaechsteFeier) {
      katzeLedFlashArt = 1;
      katzeLedFlashBis = jetzt + 520;
      katzeNaechsteFeier += 100;
      katzeSpeichereHi();
    }
  }

  katzeZeichneSzene(jetzt);
  return true;
}
