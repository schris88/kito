/*
  ESP32-C6 Kito – Augen, Stundenplan, Wetter, Zahnputz, Lesespiel, Mathespiel, Katzenspiel
  Board: Waveshare ESP32-C6-LCD-1.47 (Rotation 3 = 180° fuer Katzengehaeuse)

  Standard: Kito-Augen (blinzeln, umschauen), nachts schlafende Augen
  BOOT-Taste (kurz): Augen -> Stundenplan -> Wetter -> Zahnputz -> Augen (Plan/Wetter 30 s Timeout)
  BOOT-Taste (lang >= 700 ms): Spielauswahl (nur Symbole: Lesen / Mathe / Katzenspiel).
  Dort kurz = naechste Karte, lang = gewaehlten Modus starten.
  15 s halten (aus jedem normalen Zustand): Setup-Portal, WLAN-Daten bleiben erhalten.
  Lesespiel: kurz = naechstes Wort. Mathespiel: 1. kurz = Loesung, 2. kurz = naechste Aufgabe.
  Katzenspiel: Druck springt, kurz bei Game Over startet neu, lang (1,4 s) beendet.
  Langer Klick im Spiel beendet es. 180 s / 3 Min. Timeout. Auswahl: 15 s Timeout.
  Spielmodus: farbiger Balken am Displayrand, im Uhrzeigersinn ab oben Mitte, fuellt sich in 10 Minuten.
  Stundenplan Klasse 1b (ab 14 Uhr der von morgen), Wortschatz in woerter.h, Mathe in mathe.h.
  WLAN: fresh flash -> Setup-Portal. Display: 1. WLAN Kito-Setup  2. QR auf http://192.168.4.1
        (SSID+Passwort, gespeichert in NVS, beim naechsten Start wiederverwendet).
        Nach NTP-Zeit und Open-Meteo-Wetter: WIFI_OFF bis zum naechsten Neustart (Akku).
        Eltern-Einstellungen (Lesen/Mathe) im selben Portal, NVS kito_cfg.
*/

#include <WiFi.h>
#include <HTTPClient.h>
#include <WiFiClientSecure.h>
#include <WebServer.h>
#include <DNSServer.h>
#include <Preferences.h>
#include <ArduinoJson.h>
#include <time.h>
#include <esp_system.h>
#include <Arduino_GFX_Library.h>
#include <AnimatedGIF.h>
#include "cat_eyes.h"   // Kito Anime-Augen-Animationen (Nano Banana + build_cat_eyes.py)
#include "weather_sprites.h"
#include "woerter.h"
#include "mathe.h"
#include "kito_cfg.h"
#include "setup_qr.h"
#include "kito_portal.h"
#include "fonts/FreeSansBold12pt7b.h"
#include "fonts/FreeSansBold24pt7b.h"
#include "fonts/WeatherTempFont.h"
#include "fonts/ReadingFont116.h"
#include "fonts/ReadingFont98.h"
#include "fonts/ReadingFont84.h"
#include "fonts/ReadingFont70.h"
#include "fonts/ReadingFont64.h"
#include "fonts/ReadingFont56.h"
#include "fonts/ReadingFont52.h"
#include "fonts/ReadingFont48.h"
#include "fonts/ReadingFont42.h"
#include "fonts/ReadingFont38.h"
#include "lese_font.h"
#include "fonts/MathFont.h"

// ================== EINSTELLUNGEN ==================
struct Netz { const char* name; const char* passwort; };
// Factory-Fallback. Beim ersten Start (leeres NVS) oeffnet das Board das Portal
// "Kito-Setup"; SSID und Passwort landen danach in NVS. Optional hier eintragen:
const Netz NETZE[] = {
  { "DEIN_WLAN", "DEIN_PASSWORT" },
};
const int NETZ_ANZAHL = sizeof(NETZE) / sizeof(NETZE[0]);

// WLAN-Config (NVS) + Setup-Portal. NETZE = factory fallback used only while no config is stored.
Preferences prefs;
WebServer server;
DNSServer dnsServer;
String cfgSsid, cfgPass;
bool setupDone = false;
bool requestSetup = false;
const char* portalStatus = "waiting";
bool haveConfig() { return cfgSsid.length() > 0; }

const char* ORT_NAME = "Tamm";
const float ORT_LAT  = 48.919820;
const float ORT_LON  = 9.114780;

enum Fach { LEER, SPORT, DEUTSCH, MUSIK, MATHE, KUNST, SACHKUNDE, RELIGION, ESSEN };
enum Seite { AUGEN, PLAN, WETTER, ZAHNPUTZ, LESESPIEL, MATHESPIEL, SPIEL_AUSWAHL, KATZENSPIEL };
enum WetterTyp {
  WX_SONNIG, WX_HEITER, WX_BEWOELKT, WX_NEBEL,
  WX_REGEN, WX_SCHNEE, WX_FROST, WX_GEWITTER, WX_NACHT
};

// Explicit Prototypes (enum-typed params must not rely on auto-prototypes)
void fachFarben(Fach f, uint16_t &bg, uint16_t &border);
bool quatschPasstInRand();
void zeichneFachKarte(Fach f, uint8_t anzahl, int x, int y, int w, int h);
WetterTyp bestimmeWetterTyp(int c, float temp, bool isDay);
const char* wetterTypName(WetterTyp typ);
void effektiveWetterDaten(WetterTyp &typ, float &temp, float &tmin, float &tmax);
const char* seiteName(Seite s);

// Zeile 0 = Sonntag ... 6 = Samstag. Essen = Schulmittagessen (Mo/Di/Do, wie livingroom-dashboard).
const Fach STUNDENPLAN[7][7] = {
  { },                                                          // Sonntag
  { DEUTSCH, DEUTSCH, SPORT, MATHE, ESSEN },                    // Montag
  { SPORT, DEUTSCH, MATHE, MATHE, DEUTSCH, KUNST, ESSEN },      // Dienstag
  { MUSIK, DEUTSCH, SPORT, MATHE },                             // Mittwoch
  { SACHKUNDE, DEUTSCH, RELIGION, RELIGION, ESSEN },            // Donnerstag
  { MATHE, MATHE, DEUTSCH, SACHKUNDE, SACHKUNDE },              // Freitag
  { },                                                          // Samstag
};
const int NACHT_AB = 20, NACHT_BIS = 7;   // schlafende Augen + dunkles Display
// ===================================================

#define LCD_MOSI 6
#define LCD_SCLK 7
#define LCD_CS   14
#define LCD_DC   15
#define LCD_RST  21
#define LCD_BL   22
#define RGB_LED  8
#define BOOT_BTN 9
#define SD_CS    4

Arduino_DataBus *bus = new Arduino_ESP32SPI(LCD_DC, LCD_CS, LCD_SCLK, LCD_MOSI, GFX_NOT_DEFINED);
Arduino_GFX *panel = new Arduino_ST7789(bus, LCD_RST, 3 /*quer 180°*/, true, 172, 320, 34, 0, 34, 0);
Arduino_Canvas *gfx = new Arduino_Canvas(320, 172, panel);

constexpr uint16_t rgb(uint8_t r, uint8_t g, uint8_t b) {
  return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3);
}
const uint16_t SCHWARZ = 0x0000;
const uint16_t WEISS   = 0xFFFF;
const uint16_t GRAU    = rgb(150, 150, 160);
const uint16_t GELB    = rgb(255, 200, 40);
const uint16_t BLAU    = rgb(80, 150, 255);

#include "katzenspiel.h"
#include "kito_edge.h"
#include "zahnputz.h"

const char* TAGE[7] = {"Sonntag", "Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag"};

Seite seite = AUGEN;
int spielWahl = 0;  // 0 Deutsch, 1 Mathe, 2 Spiel
unsigned long seiteSeit = 0;
unsigned long leseStart = 0;
int leseBalkenGezeichnet = -1;
bool setupHoldAktiv = false;
bool seiteDirty = true;

const unsigned long DEBOUNCE_MS         = 40;
const unsigned long LONG_PRESS_MS       = 700;
const unsigned long KATZE_EXIT_PRESS_MS = 1400;
const unsigned long PLAN_TIMEOUT_MS    = 30000;
const unsigned long WOERTER_TIMEOUT_MS = 180000;
const unsigned long AUSWAHL_TIMEOUT_MS = 15000;
const unsigned long SETUP_HOLD_MS      = 15000;
const unsigned long SETUP_HINT_MS      = 3000;
const unsigned long SETUP_EXIT_MS      = 1400;
const unsigned long LESE_ZIEL_MS       = 10UL * 60UL * 1000UL;
const int           MATHE_GAP          = 6;
const unsigned long NACHT_WACH_MS      = 60000;

static bool zeitVor(unsigned long jetzt, unsigned long ziel) {
  return (long)(jetzt - ziel) < 0;
}

const char* seiteName(Seite s) {
  switch (s) {
    case AUGEN: return "augen";
    case PLAN: return "plan";
    case WETTER: return "wetter";
    case ZAHNPUTZ: return "zahnputz";
    case LESESPIEL: return "lesen";
    case MATHESPIEL: return "mathe";
    case SPIEL_AUSWAHL: return "auswahl";
    case KATZENSPIEL: return "katze";
  }
  return "?";
}

void logMem(const char* wo);

bool nachtWach = false;
unsigned long nachtWachSeit = 0;

const uint16_t SILBE_BLAU = rgb(80, 185, 255);
const uint16_t SILBE_ROT  = rgb(255, 105, 105);

void textMitte(const char* s, int y, int size, uint16_t f) {
  gfx->setTextSize(size);
  gfx->setTextColor(f);
  gfx->setCursor((320 - (int)strlen(s) * 6 * size) / 2, y);
  gfx->print(s);
}

void textBei(const char* s, int cx, int y, int size, uint16_t f) {
  gfx->setTextSize(size);
  gfx->setTextColor(f);
  gfx->setCursor(cx - (int)strlen(s) * 3 * size, y);
  gfx->print(s);
}

bool zeitBekannt(struct tm &ti) {
  time_t jetzt = time(nullptr);
  if (jetzt < 1700000000) return false;
  localtime_r(&jetzt, &ti);
  return true;
}

bool istNacht() {
  struct tm ti;
  if (!zeitBekannt(ti)) return false;
  return ti.tm_hour >= NACHT_AB || ti.tm_hour < NACHT_BIS;
}

bool istSchlafend() {
  return istNacht() && !nachtWach;
}

bool istAbend() {
  struct tm ti;
  if (!zeitBekannt(ti)) return false;
  return ti.tm_hour == (NACHT_AB - 1);
}

// ---------- Buddai-Augen (aus C:\dev\assistant\buddai\firmware\buddai) ----------
const uint16_t AUGE_FARBE   = 0x7f5a;   // Buddai "idle"
const uint16_t SCHLAF_FARBE = 0x6bd4;   // Buddai "sleep"

void ellipseF(int cx, int cy, int rx, int ry, uint16_t col) {
  rx = max(1, rx); ry = max(1, ry);
  for (int y = -ry; y <= ry; y++) {
    int dx = rx * sqrtf(max(0.0f, 1.0f - float(y * y) / float(ry * ry)));
    gfx->drawFastHLine(cx - dx, cy + y, 2 * dx + 1, col);
  }
}

void dickeLinie(int x1, int y1, int x2, int y2, uint16_t col, int r = 3) {
  int steps = max(abs(x2 - x1), abs(y2 - y1));
  for (int j = 0; j <= steps; j++) {
    float f = steps ? float(j) / steps : 0;
    gfx->fillCircle(x1 + (x2 - x1) * f, y1 + (y2 - y1) * f, r, col);
  }
}

void bogenAuge(int cx, int cy, int rx, uint16_t col, bool froh) {
  for (int x = -rx; x <= rx; x++) {
    float v = float(x) / rx;
    int y = cy + (froh ? -1 : 1) * 18 * (1 - v * v);
    gfx->fillCircle(cx + x, y, 4, col);
  }
}

void zeichneAugen(float t) {
  gfx->fillScreen(SCHWARZ);

  if (istNacht()) {                       // schlafen + Zzz
    for (int side = 0; side < 2; side++)
      bogenAuge(side ? 221 : 99, 88 + 2 * sinf(t * 1.7f), 38, SCHLAF_FARBE, false);
    for (int i = 0; i < 3; i++) {
      float phase = fmodf(t / 4 + float(i) / 3, 1);
      int size = 9 + 12 * phase, x = 201 + 57 * phase, y = 66 - 51 * phase;
      float fade = .2f + .8f * min(1.0f, min(phase / .16f, (1 - phase) / .2f));
      uint16_t c = rgb(173 * fade, 184 * fade, 247 * fade);
      dickeLinie(x, y, x + size, y, c, 1);
      dickeLinie(x + size, y, x, y + size, c, 1);
      dickeLinie(x, y + size, x + size, y + size, c, 1);
    }
    return;
  }

  float blinkPhase = fmodf(t, 4.7f);
  float blink = blinkPhase < .16f ? fabsf(blinkPhase - .08f) / .08f : 1;
  float gx = sinf(t * .75f) * 7 * 0.8f, gy = sinf(t * .6f) * 2;
  for (int side = 0; side < 2; side++) {
    int cx = side ? 221 : 99;
    int cy = 88 + gy + 2 * sinf(t * 1.7f);
    int rx = 38, ry = max(3, int(44 * 0.85f * blink));
    ellipseF(cx, cy, rx, ry, AUGE_FARBE);
    if (ry > 9) {
      gfx->fillRect(cx - rx - 1, cy - ry - 12, 2 * rx + 3, 20, SCHWARZ);   // Lid
      int px = cx + gx;
      ellipseF(px, cy + 2, 13, min(22, max(3, ry - 8)), 0x0842);           // Pupille
      gfx->fillCircle(px - 8, cy - ry / 3, 5, WEISS);                      // Glanz
      gfx->fillCircle(px + 9, cy + ry / 3, 2, WEISS);
    }
  }
}

// ---------- Fach-Icons (hoher Kontrast fuer 1-Reihen-Karten) ----------
void iconPokal(int cx, int cy) {
  // Trophy wie Lucide im Livingroom-Dashboard (Sport)
  uint16_t gold = rgb(255, 210, 70);
  uint16_t dark = rgb(180, 130, 20);
  gfx->fillRoundRect(cx - 14, cy - 18, 28, 22, 6, gold);          // Cup
  gfx->fillRect(cx - 14, cy + 2, 28, 4, gold);
  gfx->fillCircle(cx - 18, cy - 8, 7, gold);                       // Handles
  gfx->fillCircle(cx + 18, cy - 8, 7, gold);
  gfx->fillCircle(cx - 18, cy - 8, 3, dark);
  gfx->fillCircle(cx + 18, cy - 8, 3, dark);
  gfx->fillRect(cx - 4, cy + 4, 8, 12, gold);                      // Stem
  gfx->fillRoundRect(cx - 12, cy + 14, 24, 6, 2, gold);            // Base
  gfx->fillRect(cx - 10, cy - 10, 20, 3, WEISS);                   // Shine
}

void iconBuch(int cx, int cy) {
  gfx->fillRoundRect(cx - 26, cy - 18, 52, 36, 5, rgb(45, 150, 245));
  gfx->fillRoundRect(cx - 23, cy - 15, 21, 29, 2, WEISS);
  gfx->fillRoundRect(cx + 2, cy - 15, 21, 29, 2, WEISS);
  gfx->fillRect(cx - 1, cy - 16, 2, 32, rgb(25, 70, 130));
  for (int j = 0; j < 4; j++) {
    int y = cy - 9 + j * 6;
    gfx->fillRect(cx - 19, y, 13, 2, rgb(120, 135, 155));
    gfx->fillRect(cx + 6, y, 13, 2, rgb(120, 135, 155));
  }
  // rotes Lesezeichen
  gfx->fillRect(cx + 9, cy - 15, 4, 22, rgb(235, 65, 75));
  gfx->fillTriangle(cx + 9, cy + 7, cx + 13, cy + 7, cx + 11, cy + 12, rgb(235, 65, 75));
}

void iconNote(int cx, int cy) {
  uint16_t c = rgb(245, 75, 140);
  uint16_t hi = rgb(255, 165, 200);
  gfx->fillCircle(cx - 12, cy + 13, 8, c);
  gfx->fillCircle(cx + 14, cy + 9, 8, c);
  gfx->fillCircle(cx - 14, cy + 11, 2, hi);
  gfx->fillCircle(cx + 12, cy + 7, 2, hi);
  gfx->fillRect(cx - 8, cy - 19, 5, 32, c);
  gfx->fillRect(cx + 18, cy - 23, 5, 32, c);
  gfx->fillTriangle(cx - 8, cy - 19, cx + 23, cy - 23, cx + 23, cy - 15, c);
  gfx->fillTriangle(cx - 8, cy - 19, cx + 23, cy - 15, cx - 8, cy - 11, c);
}

void iconKatze(int cx, int cy) {
  uint16_t fell = rgb(255, 168, 72);
  uint16_t dunkel = rgb(214, 112, 36);
  uint16_t rosa = rgb(255, 140, 150);
  gfx->drawLine(cx - 18, cy + 6, cx - 26, cy - 2, dunkel);
  gfx->fillCircle(cx - 26, cy - 3, 3, fell);
  gfx->fillRoundRect(cx - 16, cy - 4, 24, 18, 7, fell);
  gfx->fillCircle(cx + 10, cy - 2, 11, fell);
  gfx->fillTriangle(cx + 1, cy - 8, cx + 6, cy - 20, cx + 10, cy - 8, fell);
  gfx->fillTriangle(cx + 12, cy - 8, cx + 18, cy - 20, cx + 20, cy - 7, fell);
  gfx->fillTriangle(cx + 4, cy - 9, cx + 6, cy - 16, cx + 8, cy - 9, rosa);
  gfx->fillTriangle(cx + 14, cy - 9, cx + 17, cy - 16, cx + 18, cy - 8, rosa);
  gfx->fillCircle(cx + 6, cy - 3, 2, WEISS);
  gfx->fillCircle(cx + 14, cy - 3, 2, WEISS);
  gfx->fillCircle(cx + 6, cy - 3, 1, rgb(40, 36, 48));
  gfx->fillCircle(cx + 14, cy - 3, 1, rgb(40, 36, 48));
  gfx->fillCircle(cx + 10, cy + 2, 1, rosa);
  gfx->fillRoundRect(cx - 12, cy + 12, 6, 8, 2, dunkel);
  gfx->fillRoundRect(cx + 2, cy + 12, 6, 8, 2, dunkel);
}

void iconMathe(int cx, int cy) {
  gfx->fillRoundRect(cx - 26, cy - 20, 52, 40, 8, rgb(245, 145, 25));
  gfx->drawRoundRect(cx - 26, cy - 20, 52, 40, 8, rgb(255, 210, 110));
  gfx->setFont(&FreeSansBold12pt7b);
  gfx->setTextSize(1);
  gfx->setTextColor(WEISS);
  int16_t x1, y1;
  uint16_t w, h;
  gfx->getTextBounds("1+2", 0, 0, &x1, &y1, &w, &h);
  gfx->setCursor(cx - x1 - (int)w / 2, cy - y1 - (int)h / 2);
  gfx->print("1+2");
  gfx->setFont(NULL);
}

void iconKunst(int cx, int cy) {
  uint16_t holz = rgb(245, 215, 165);
  gfx->fillCircle(cx - 2, cy + 2, 21, holz);
  gfx->fillCircle(cx + 13, cy + 8, 9, holz);
  gfx->fillCircle(cx + 11, cy + 9, 5, rgb(32, 22, 18));   // Daumenloch
  gfx->fillCircle(cx - 12, cy - 8, 5, rgb(240, 65, 65));  // Rot
  gfx->fillCircle(cx + 1, cy - 13, 5, GELB);              // Gelb
  gfx->fillCircle(cx + 12, cy - 5, 5, BLAU);              // Blau
  gfx->fillCircle(cx - 13, cy + 7, 5, rgb(65, 205, 95));  // Gruen
  // diagonaler Pinsel
  dickeLinie(cx - 4, cy + 20, cx + 18, cy - 16, rgb(185, 115, 55), 2);
  gfx->fillCircle(cx + 20, cy - 18, 4, rgb(255, 95, 60));
}

void iconBlatt(int cx, int cy) {
  uint16_t c = rgb(40, 195, 155);
  uint16_t ader = rgb(195, 255, 215);
  ellipseF(cx, cy - 3, 16, 22, c);
  gfx->fillRect(cx - 2, cy + 16, 4, 10, c);
  dickeLinie(cx, cy - 20, cx, cy + 22, ader, 1);
  for (int j = 0; j < 3; j++) {
    int y = cy - 11 + j * 8;
    gfx->drawLine(cx, y + 6, cx - 10, y, ader);
    gfx->drawLine(cx, y + 6, cx + 10, y, ader);
  }
}

void iconKreuz(int cx, int cy) {
  uint16_t c = rgb(175, 85, 220);
  uint16_t gold = rgb(255, 215, 105);
  gfx->fillRoundRect(cx - 7, cy - 24, 14, 48, 4, c);
  gfx->fillRoundRect(cx - 19, cy - 14, 38, 14, 4, c);
  gfx->fillRoundRect(cx - 2, cy - 19, 4, 38, 2, gold);
  gfx->fillRoundRect(cx - 14, cy - 9, 28, 4, 2, gold);
}

void iconEssen(int cx, int cy) {
  // Lucide "Utensils" wie im Livingroom-Dashboard: Gabel links, Messer rechts
  uint16_t c = rgb(255, 202, 40);
  // Gabel links: 3 Zinken, Quersteg, langer Stiel
  int fx = cx - 11;
  gfx->fillRoundRect(fx - 9, cy - 22, 5, 16, 1, c);
  gfx->fillRoundRect(fx - 2, cy - 22, 5, 16, 1, c);
  gfx->fillRoundRect(fx + 5, cy - 22, 5, 16, 1, c);
  gfx->fillRoundRect(fx - 9, cy - 8, 19, 5, 2, c);
  gfx->fillRoundRect(fx - 2, cy - 4, 5, 28, 2, c);
  // Messer rechts: abgerundete Klinge + Griff nach unten
  int kx = cx + 12;
  gfx->fillRoundRect(kx - 2, cy - 22, 9, 26, 4, c);
  gfx->fillTriangle(kx - 2, cy - 22, kx + 7, cy - 22, kx + 7, cy - 8, c);
  gfx->fillRoundRect(kx + 1, cy + 2, 5, 20, 2, c);
}

void fachFarben(Fach f, uint16_t &bg, uint16_t &border) {
  switch (f) {
    case SPORT:     bg = rgb(14, 38, 22); border = rgb(80, 215, 120); break;
    case DEUTSCH:   bg = rgb(16, 30, 52); border = rgb(75, 175, 255); break;
    case MUSIK:     bg = rgb(46, 16, 34); border = rgb(245, 90, 155); break;
    case MATHE:     bg = rgb(48, 28, 12); border = rgb(255, 165, 50); break;
    case KUNST:     bg = rgb(46, 24, 18); border = rgb(255, 125, 80); break;
    case SACHKUNDE: bg = rgb(14, 40, 34); border = rgb(55, 210, 175); break;
    case RELIGION:  bg = rgb(36, 18, 48); border = rgb(190, 110, 245); break;
    case ESSEN:     bg = rgb(48, 36, 8);  border = rgb(255, 202, 40); break;
    default:        bg = rgb(24, 24, 28); border = GRAU; break;
  }
}

void zeichneFachKarte(Fach f, uint8_t anzahl, int x, int y, int w, int h) {
  uint16_t bg, border;
  fachFarben(f, bg, border);
  gfx->fillRoundRect(x, y, w, h, 12, border);
  gfx->fillRoundRect(x + 2, y + 2, w - 4, h - 4, 10, bg);

  if (anzahl > 1) {
    char badge[8];
    snprintf(badge, sizeof(badge), "%ux", anzahl);
    int bw = 22, bh = 15;
    int bx = x + w - bw - 5, by = y + 5;
    gfx->fillRoundRect(bx, by, bw, bh, 5, border);
    textBei(badge, bx + bw / 2, by + 4, 1, SCHWARZ);
  }

  // Nur Icons — Labels weggelassen, damit das Kind die Faecher am Bild erkennt
  int cx = x + w / 2;
  int cy = y + h / 2;
  switch (f) {
    case SPORT:     iconPokal(cx, cy); break;
    case DEUTSCH:   iconBuch(cx, cy);  break;
    case MUSIK:     iconNote(cx, cy);  break;
    case MATHE:     iconMathe(cx, cy); break;
    case KUNST:     iconKunst(cx, cy); break;
    case SACHKUNDE: iconBlatt(cx, cy); break;
    case RELIGION:  iconKreuz(cx, cy); break;
    case ESSEN:     iconEssen(cx, cy); break;
    default: return;
  }
}

// ---------- Wetter-Icons ----------
void sonne(int cx, int cy) {
  for (int k = 0; k < 8; k++) {
    float a = k * PI / 4;
    for (int d = -1; d <= 1; d++)
      gfx->drawLine(cx + cos(a) * 26 + d, cy + sin(a) * 26, cx + cos(a) * 36 + d, cy + sin(a) * 36, GELB);
  }
  gfx->fillCircle(cx, cy, 21, GELB);
}

void wolke(int cx, int cy, uint16_t f) {
  gfx->fillCircle(cx - 14, cy + 4, 14, f);
  gfx->fillCircle(cx + 2, cy - 6, 18, f);
  gfx->fillCircle(cx + 18, cy + 4, 13, f);
  gfx->fillRoundRect(cx - 28, cy + 2, 60, 17, 8, f);
}

void wetterIcon(int c, int cx, int cy) {
  if (c == 0) { sonne(cx, cy); return; }
  if (c <= 2) { sonne(cx + 14, cy - 14); wolke(cx - 6, cy + 10, WEISS); return; }
  if (c == 3 || c == 45 || c == 48) { wolke(cx, cy, GRAU); return; }
  if ((c >= 51 && c <= 67) || (c >= 80 && c <= 82)) {
    wolke(cx, cy - 8, GRAU);
    for (int i = 0; i < 3; i++)
      for (int d = 0; d < 3; d++)
        gfx->drawLine(cx - 14 + i * 14 + d, cy + 18, cx - 19 + i * 14 + d, cy + 32, BLAU);
    return;
  }
  if ((c >= 71 && c <= 77) || c == 85 || c == 86) {
    wolke(cx, cy - 8, GRAU);
    for (int i = 0; i < 3; i++) gfx->fillCircle(cx - 14 + i * 14, cy + 24 + (i % 2) * 6, 3, WEISS);
    return;
  }
  wolke(cx, cy - 8, rgb(100, 100, 115));   // Gewitter
  gfx->fillTriangle(cx + 4, cy + 10, cx - 10, cy + 28, cx, cy + 26, GELB);
  gfx->fillTriangle(cx, cy + 22, cx + 10, cy + 22, cx - 6, cy + 42, GELB);
}

const char* wetterText(int c) {
  if (c == 0) return "sonnig";
  if (c <= 2) return "heiter";
  if (c == 3) return "bewoelkt";
  if (c == 45 || c == 48) return "Nebel";
  if ((c >= 51 && c <= 67) || (c >= 80 && c <= 82)) return "Regen";
  if ((c >= 71 && c <= 77) || c == 85 || c == 86) return "Schnee";
  return "Gewitter";
}

// ---------- Wetter holen (Open-Meteo, ohne Anmeldung) ----------
bool wetterOk = false;
float wTemp = 0, wMax = 0, wMin = 0;
int wCode = 0;
bool wIsDay = true;
unsigned long letzteAbfrage = 0;
bool wlanAbgeschaltet = false;

void holeWetter() {
  WiFiClientSecure client;
  client.setInsecure();
  HTTPClient http;
  String url = String("https://api.open-meteo.com/v1/forecast?latitude=") + String(ORT_LAT, 4) +
               "&longitude=" + String(ORT_LON, 4) +
               "&current=temperature_2m,weather_code,is_day&daily=temperature_2m_max,temperature_2m_min" +
               "&timezone=Europe%2FBerlin&forecast_days=1";
  if (!http.begin(client, url)) return;
  int rc = http.GET();
  if (rc == 200) {
    JsonDocument doc;
    if (!deserializeJson(doc, http.getStream())) {
      wTemp  = doc["current"]["temperature_2m"];
      wCode  = doc["current"]["weather_code"];
      wIsDay = (doc["current"]["is_day"] | 1) != 0;
      wMax   = doc["daily"]["temperature_2m_max"][0];
      wMin   = doc["daily"]["temperature_2m_min"][0];
      wetterOk = true;
    }
  }
  Serial.printf("Wetter: HTTP %d, %.1f Grad, Code %d, Tag=%d\n", rc, wTemp, wCode, (int)wIsDay);
  http.end();
}

// ---------- Kito-Animationen ----------
AnimatedGIF gif;
const int KITO_X = 0;                  // 320 px breit, nativ (320x172)
const char* KITO_IDLE  = "idle";
const char* KITO_NACHT = "sleep";
const char* KITO_EXTRAS[] = { "blink2", "sleepy", "wow", "happy" };
const int EXTRA_ANZAHL = sizeof(KITO_EXTRAS) / sizeof(KITO_EXTRAS[0]);
const char* KITO_CHEERS[] = {
  "cheer_stars", "cheer_hearts", "cheer_party",
  "cheer_rainbow", "cheer_wink", "cheer_fireworks", "cheer_magic"
};
const int CHEER_ANZAHL = sizeof(KITO_CHEERS) / sizeof(KITO_CHEERS[0]);
int cheerDeck[CHEER_ANZAHL];
int cheerPos = CHEER_ANZAHL;
int letzterCheer = -1;
bool lesespielCheer = false;
bool zahnCheerLaeuft = false;
const char* kitoName = "";
bool kitoOffen = false;
unsigned long naechsterFrame = 0;
unsigned long seitWechsel = 0;                 // Zeitpunkt des letzten Animationswechsels
const unsigned long MIN_RUHE_MS = 12000;       // mind. Ruhe, bevor ein neues Extra kommt

uint32_t zufall32();

void GIFDraw(GIFDRAW *pDraw) {
  int y = pDraw->iY + pDraw->y;
  if (y < 0 || y >= 172) return;
  uint16_t *dst = gfx->getFramebuffer() + y * 320 + KITO_X + pDraw->iX;
  uint8_t *src = pDraw->pPixels;
  uint16_t *pal = pDraw->pPalette;
  int w = min(pDraw->iWidth, 320 - pDraw->iX);
  if (pDraw->ucDisposalMethod == 2)
    for (int x = 0; x < w; x++) if (src[x] == pDraw->ucTransparent) src[x] = pDraw->ucBackground;
  if (pDraw->ucHasTransparency) {
    uint8_t t = pDraw->ucTransparent;
    for (int x = 0; x < w; x++) if (src[x] != t) dst[x] = pal[src[x]];
  } else {
    for (int x = 0; x < w; x++) dst[x] = pal[src[x]];
  }
}

void starteKito(const char* name) {
  for (int i = 0; i < KITO_ANZAHL; i++) {
    if (strcmp(KITO_ANIMS[i].name, name) != 0) continue;
    if (kitoOffen) gif.close();
    kitoOffen = gif.open((uint8_t*)KITO_ANIMS[i].data, KITO_ANIMS[i].len, GIFDraw);
    kitoName = KITO_ANIMS[i].name;
    gfx->fillScreen(SCHWARZ);
    naechsterFrame = 0;
    seitWechsel = millis();
    Serial.printf("Kito: %s\n", name);
    return;
  }
}

// liefert true, wenn ein neuer Frame gezeichnet wurde
bool kitoTick() {
  bool schlafen = istSchlafend();
  if (schlafen && strcmp(kitoName, KITO_NACHT) != 0) starteKito(KITO_NACHT);
  if (!schlafen && strcmp(kitoName, KITO_NACHT) == 0) starteKito("startup");
  if (!kitoOffen || zeitVor(millis(), naechsterFrame)) return false;

  int pause = 40;
  int mehr = gif.playFrame(false, &pause);
  naechsterFrame = millis() + max(pause, 15);
  if (mehr == 0) {                                   // Animation zu Ende
    if (strcmp(kitoName, KITO_IDLE) != 0 && strcmp(kitoName, KITO_NACHT) != 0) {
      starteKito(KITO_IDLE);                         // nach einem Extra zurück zum Ruhe-Gesicht
    } else if (!schlafen && strcmp(kitoName, KITO_IDLE) == 0 &&
               millis() - seitWechsel >= MIN_RUHE_MS && (zufall32() % 4) == 0) {
      if (istAbend() && (zufall32() % 5) < 3) starteKito("sleepy");
      else starteKito(KITO_EXTRAS[zufall32() % EXTRA_ANZAHL]);
    } else {
      gif.reset();
      if (strcmp(kitoName, KITO_IDLE) == 0) {
        naechsterFrame = millis() + 2500 + (zufall32() % 3000);
      }
    }
  }
  return true;
}

// ---------- Lesespiel (2- und 3-Silben-Woerter mit Silbenboegen) ----------
uint16_t wortDeck[WORT_ANZAHL];
int wortDeckLen = 0;
int wortPos = 0;
int letztesWort = -1;
bool leseHinweis = false;
bool aktuellesQuatsch = false;
int passendeWoerter = 0;
uint32_t rngState = 0;

void logMem(const char* wo) {
  Serial.printf("MEM %s heap=%u min=%u maxalloc=%u woerter=%d wifi=%d\n",
                wo, ESP.getFreeHeap(), ESP.getMinFreeHeap(), ESP.getMaxAllocHeap(),
                passendeWoerter, (int)WiFi.getMode());
}

int woerterGelesen = 0;
int matheGeloest = 0;
bool regenbogenAktiv = false;
unsigned long regenbogenStart = 0;
int regenbogenLetzterZustand = -1;

void starteRegenbogen() {
  regenbogenAktiv = true;
  regenbogenStart = millis();
  regenbogenLetzterZustand = -1;
  Serial.printf("Regenbogen-Belohnung nach %d Aufgaben!\n",
                seite == MATHESPIEL ? matheGeloest : woerterGelesen);
}

void stoppeRegenbogen() {
  regenbogenAktiv = false;
  regenbogenLetzterZustand = -1;
  rgbLedWrite(RGB_LED, 0, 0, 0);
}

void regenbogenTick(unsigned long jetzt) {
  if (!regenbogenAktiv) return;
  unsigned long elapsed = jetzt - regenbogenStart;
  if (elapsed >= 2400) {
    stoppeRegenbogen();
    return;
  }
  static const uint8_t farben[6][3] = {
    { 120,   0,   0 },  // Rot
    { 120,  55,   0 },  // Orange
    { 110, 110,   0 },  // Gelb
    {   0, 120,   0 },  // Gruen
    {   0,  50, 120 },  // Blau
    { 110,   0, 110 },  // Magenta
  };
  int step = (int)(elapsed / 200);
  bool an = (elapsed % 200) < 135;
  int zustand = an ? (step % 6) : -2;
  if (zustand != regenbogenLetzterZustand) {
    regenbogenLetzterZustand = zustand;
    if (an) rgbLedWrite(RGB_LED, farben[zustand][0], farben[zustand][1], farben[zustand][2]);
    else    rgbLedWrite(RGB_LED, 0, 0, 0);
  }
}

uint32_t zufall32() {
  rngState ^= esp_random() ^ (uint32_t)micros() ^ ((uint32_t)millis() << 16);
  if (rngState == 0) rngState = 0xA5A55A5AUL;
  uint32_t x = rngState;
  x ^= x << 13;
  x ^= x >> 17;
  x ^= x << 5;
  rngState = x;
  return x;
}

void baueLeseDeck() {
  wortDeckLen = 0;
  for (int i = 0; i < WORT_ANZAHL; i++) {
    if (cfgWortPasst(WOERTER[i])) wortDeck[wortDeckLen++] = (uint16_t)i;
  }
  passendeWoerter = wortDeckLen;
  wortPos = wortDeckLen;
  leseHinweis = (wortDeckLen == 0 && !cfgQuatschMoeglich() && cfgQuatsch != QUATSCH_NUR) ||
                (cfgQuatsch == QUATSCH_NUR && !cfgQuatschMoeglich());
  if (cfgQuatsch == QUATSCH_NUR && cfgQuatschMoeglich()) leseHinweis = false;
}

bool sollQuatsch() {
  if (!cfgQuatschMoeglich()) return false;
  if (cfgQuatsch == QUATSCH_NUR) return true;
  if (wortDeckLen == 0) return true;                 // fill so the game never runs dry
  if (cfgQuatsch == QUATSCH_AUS) return wortDeckLen < 5;
  if (wortDeckLen < 5) return (zufall32() % 2) == 0; // few real words: mix more
  if (cfgQuatsch == QUATSCH_VIEL) return (zufall32() % 2) == 0;
  return (zufall32() % 4) == 0;                      // ein bisschen: about 1 in 4
}

void naechstesWort() {
  aktuellesQuatsch = false;
  if (leseHinweis) return;
  if (sollQuatsch()) {
    for (int versuch = 0; versuch < 12; versuch++) {
      if (!cfgNeuesQuatsch()) break;
      int links, rechts;
      if (quatschPasstInRand()) {
        aktuellesQuatsch = true;
        Serial.printf("Quatsch: %s\n", quatschWort);
        return;
      }
    }
  }
  if (wortDeckLen <= 0) {
    leseHinweis = true;
    return;
  }
  if (wortPos >= wortDeckLen) {
    wortPos = 0;
  }
  int k = wortPos + (int)(zufall32() % (uint32_t)(wortDeckLen - wortPos));
  if (wortPos == 0 && wortDeckLen > 1 && wortDeck[k] == (uint16_t)letztesWort) {
    int alt = 1 + (int)(zufall32() % (uint32_t)(wortDeckLen - 1));
    k = (k + alt) % wortDeckLen;
  }
  uint16_t tmp = wortDeck[wortPos];
  wortDeck[wortPos] = wortDeck[k];
  wortDeck[k] = tmp;

  letztesWort = wortDeck[wortPos++];
  const Wort &w = WOERTER[letztesWort];
  Serial.printf("Wort (%d/%d): %s\n", wortPos, wortDeckLen, w.s[0]);
}

const char* naechsterCheer() {
  if (cheerPos >= CHEER_ANZAHL) {
    for (int i = 0; i < CHEER_ANZAHL; i++) cheerDeck[i] = i;
    cheerPos = 0;
  }
  int k = cheerPos + (int)(zufall32() % (uint32_t)(CHEER_ANZAHL - cheerPos));
  if (cheerPos == 0 && CHEER_ANZAHL > 1 && cheerDeck[k] == letzterCheer) {
    int alt = 1 + (int)(zufall32() % (uint32_t)(CHEER_ANZAHL - 1));
    k = (k + alt) % CHEER_ANZAHL;
  }
  int tmp = cheerDeck[cheerPos];
  cheerDeck[cheerPos] = cheerDeck[k];
  cheerDeck[k] = tmp;
  letzterCheer = cheerDeck[cheerPos++];
  return KITO_CHEERS[letzterCheer];
}

int fontTextAdvance(const GFXfont* f, const char* s) {
  int w = 0;
  for (const char* p = s; *p; p++) {
    uint8_t c = (uint8_t)*p;
    if (c >= f->first && c <= f->last) w += f->glyph[c - f->first].xAdvance;
  }
  return w;
}

int leseTextAdvance(const GFXfont* f, const char* s) {
  int w = 0;
  const char* p = s;
  while (*p) {
    uint8_t c = cfgLatin1(cfgNextChar(p));
    if (c >= f->first && c <= f->last) w += f->glyph[c - f->first].xAdvance;
  }
  return w;
}

void leseNachLatin1(const char* utf8, char* out, int maxOut) {
  int n = 0;
  const char* p = utf8;
  while (*p && n < maxOut - 1) out[n++] = (char)cfgLatin1(cfgNextChar(p));
  out[n] = 0;
}

void lesePrint(const GFXfont* f, int x, int y, const char* s, uint16_t col) {
  char latin[16];
  leseNachLatin1(s, latin, sizeof(latin));
  gfx->setFont(f);
  gfx->setTextSize(1);
  gfx->setTextColor(col);
  gfx->setCursor(x, y);
  gfx->print(latin);
}

void zeichneSilbenbogen(int x1, int x2, int topY, int depth, uint16_t col, int radius = 3) {
  if (x2 <= x1 + 4) return;
  int len = x2 - x1;
  for (int x = x1; x <= x2; x++) {
    float t = float(x - x1) / float(len);
    int y = topY + (int)roundf(depth * sinf(PI * t));
    gfx->fillCircle(x, y, radius, col);
  }
}

float leseFortschritt(unsigned long jetzt) {
  unsigned long dt = jetzt - leseStart;
  if (dt >= LESE_ZIEL_MS) return 1.0f;
  return (float)dt / (float)LESE_ZIEL_MS;
}

bool zeichneLeseBalken(unsigned long jetzt, bool frisch) {
  if (setupHoldAktiv) return false;
  float f = leseFortschritt(jetzt);
  if (frisch) edgeProgressInvalidate();
  uint16_t col = (f >= 1.0f) ? rgb(70, 210, 110) : rgb(255, 196, 40);
  bool neu = drawEdgeProgress(f, col, false);
  leseBalkenGezeichnet = edgeSteps(f);
  return neu;
}

void zeichneLeseHinweis() {
  gfx->fillScreen(SCHWARZ);
  gfx->setFont(NULL);
  textMitte("Noch keine Woerter", 58, 2, WEISS);
  textMitte("Buchstaben am Handy", 96, 1, GRAU);
  textMitte("einstellen", 114, 1, GRAU);
  textMitte("Ohr halten: Setup", 146, 1, BLAU);
  zeichneLeseBalken(millis(), true);
}

// sylGap scales with the font: about 4 px at ReadingFont70.
static const LeseFont LESE_FONTS[] = {
  { &ReadingFont116, 83, 7, 10, 26, 3 },
  { &ReadingFont98,  70, 6, 10, 26, 3 },
  { &ReadingFont84,  60, 5, 10, 25, 3 },
  { &ReadingFont70,  51, 4, 10, 24, 3 },
  { &ReadingFont64,  46, 4, 8, 20, 2 },
  { &ReadingFont56,  41, 3, 8, 19, 2 },
  { &ReadingFont52,  38, 3, 7, 18, 2 },
  { &ReadingFont48,  35, 3, 7, 16, 2 },
  { &ReadingFont42,  29, 2, 6, 14, 2 },
  { &ReadingFont38,  27, 2, 5, 13, 2 },
};
static const int LESE_FONT_N = sizeof(LESE_FONTS) / sizeof(LESE_FONTS[0]);

// Ink span of one syllable, relative to the text cursor. Includes glyph overhang.
void leseSilbeTinte(const GFXfont* f, const char* utf8, int &links, int &rechts, int &advance) {
  char latin[16];
  leseNachLatin1(utf8, latin, sizeof(latin));
  int cursor = 0;
  links = 0;
  rechts = 0;
  bool da = false;
  for (int i = 0; latin[i]; i++) {
    uint8_t c = (uint8_t)latin[i];
    if (c < f->first || c > f->last) continue;
    const GFXglyph &g = f->glyph[c - f->first];
    int l = cursor + g.xOffset;
    int r = l + (int)g.width;
    if (!da) { links = l; rechts = r; da = true; }
    else {
      if (l < links) links = l;
      if (r > rechts) rechts = r;
    }
    cursor += g.xAdvance;
  }
  advance = cursor;
  if (!da) { links = 0; rechts = 0; }
}

// Left and right ink of the whole syllable line, including the syllable arcs.
void leseZeileTinte(const LeseFont &lf, const char* const* syl, uint8_t nSyl, int &links, int &rechts) {
  int cursor = 0;
  links = 0;
  rechts = 0;
  bool da = false;
  for (uint8_t i = 0; i < nSyl; i++) {
    int sl, sr, adv;
    leseSilbeTinte(lf.font, syl[i], sl, sr, adv);
    int l = cursor + sl;
    int r = cursor + sr;
    if (adv > 4) {
      int al = cursor + 4 - lf.arcRadius;
      int ar = cursor + adv - 4 + lf.arcRadius;
      if (al < l) l = al;
      if (ar > r) r = ar;
    }
    if (!da) { links = l; rechts = r; da = true; }
    else {
      if (l < links) links = l;
      if (r > rechts) rechts = r;
    }
    cursor += adv + lf.sylGap;
  }
}

bool quatschPasstInRand() {
  int links, rechts;
  leseZeileTinte(LESE_FONTS[LESE_FONT_N - 1], quatschPtr, quatschN, links, rechts);
  return rechts - links <= LESE_SAFE_R - LESE_SAFE_L + 1;
}

int leseFontFuerZeile(const char* const* syl, uint8_t nSyl) {
  int safeW = LESE_SAFE_R - LESE_SAFE_L + 1;
  for (int fi = 0; fi < LESE_FONT_N; fi++) {
    int links, rechts;
    leseZeileTinte(LESE_FONTS[fi], syl, nSyl, links, rechts);
    if (rechts - links <= safeW) return fi;
  }
  return LESE_FONT_N - 1;
}

void zeichneWort() {
  if (leseHinweis) {
    zeichneLeseHinweis();
    return;
  }
  gfx->fillScreen(SCHWARZ);

  const char* syl[4];
  uint8_t nSyl = 0;
  if (aktuellesQuatsch) {
    nSyl = quatschN;
    for (uint8_t i = 0; i < nSyl; i++) syl[i] = quatschPtr[i];
  } else {
    const Wort &w = WOERTER[letztesWort];
    nSyl = w.n;
    for (uint8_t i = 0; i < nSyl; i++) syl[i] = w.s[i];
  }

  int chosen = leseFontFuerZeile(syl, nSyl);
  const LeseFont &lf = LESE_FONTS[chosen];
  int sylW[4] = {0, 0, 0, 0};
  for (int i = 0; i < nSyl; i++) {
    int sl, sr, adv;
    leseSilbeTinte(lf.font, syl[i], sl, sr, adv);
    sylW[i] = adv;
  }
  int links, rechts;
  leseZeileTinte(lf, syl, nSyl, links, rechts);
  int inkW = rechts - links;
  int totalH = lf.capH + lf.arcGap + lf.arcDepth + lf.arcRadius;
  int topY = max(16, (172 - totalH) / 2);
  int baseY = topY + lf.capH;
  int curX = (320 - inkW) / 2 - links;
  if (curX + links < LESE_SAFE_L) curX = LESE_SAFE_L - links;
  if (curX + rechts - 1 > LESE_SAFE_R) curX = LESE_SAFE_R - rechts + 1;

  for (int i = 0; i < nSyl; i++) {
    uint16_t col = (i % 2 == 0) ? SILBE_BLAU : SILBE_ROT;
    lesePrint(lf.font, curX, baseY, syl[i], col);
    zeichneSilbenbogen(curX + 4, curX + sylW[i] - 4, baseY + lf.arcGap, lf.arcDepth, col, lf.arcRadius);
    curX += sylW[i] + lf.sylGap;
  }

  gfx->setFont(NULL);
  zeichneLeseBalken(millis(), true);
}

// ---------- Mathespiel ----------
MatheAufgabe matheDeck[MATHE_DECK_MAX];
int matheDeckLen = 0;
int mathePos = 0;
MatheAufgabe aktuelleMathe = {1, 1, MATHE_OP_PLUS, 2};
MatheAufgabe letzteMathe = {0, 0, 255, 0};
bool hatLetzteMathe = false;
bool matheAufgedeckt = false;

void matheNeuesDeck() {
  matheDeckLen = matheBaueDeck(matheDeck, MATHE_DECK_MAX);
  matheMischeDeck(matheDeck, matheDeckLen);
  matheVermeideSpiegel(matheDeck, matheDeckLen, 0, hatLetzteMathe ? &letzteMathe : nullptr);
  mathePos = 0;
}

void naechsteMatheAufgabe() {
  if (matheDeckLen <= 0 || mathePos >= matheDeckLen) matheNeuesDeck();
  aktuelleMathe = matheDeck[mathePos++];
  letzteMathe = aktuelleMathe;
  hatLetzteMathe = true;
  matheAufgedeckt = false;
  Serial.printf("Mathe (%d/%d): %u %c %u = %u\n",
                mathePos, matheDeckLen,
                aktuelleMathe.a,
                aktuelleMathe.op == MATHE_OP_PLUS ? '+' :
                aktuelleMathe.op == MATHE_OP_MINUS ? '-' :
                aktuelleMathe.op == MATHE_OP_MAL ? '*' : ':',
                aktuelleMathe.b, aktuelleMathe.ergebnis);
}

int mathGlyphAdvance(const GFXfont* f, char ch) {
  uint8_t c = (uint8_t)ch;
  if (c < f->first || c > f->last) return 0;
  return f->glyph[c - f->first].xAdvance;
}

int mathZahlAdvance(const GFXfont* f, uint8_t n) {
  char buf[4];
  snprintf(buf, sizeof(buf), "%u", n);
  return fontTextAdvance(f, buf);
}

char matheOpChar(uint8_t op) {
  if (op == MATHE_OP_MINUS) return '-';
  if (op == MATHE_OP_GETEILT) return ':';
  return '+';
}

int matheGleichungBreite(const GFXfont* f, const MatheAufgabe &t, bool geloest) {
  int opW = (t.op == MATHE_OP_MAL) ? mathGlyphAdvance(f, '+') : mathGlyphAdvance(f, matheOpChar(t.op));
  char rhs[4];
  if (geloest) snprintf(rhs, sizeof(rhs), "%u", t.ergebnis);
  else         snprintf(rhs, sizeof(rhs), "?");
  return mathZahlAdvance(f, t.a) + MATHE_GAP + opW + MATHE_GAP
       + mathZahlAdvance(f, t.b) + MATHE_GAP + mathGlyphAdvance(f, '=')
       + MATHE_GAP + fontTextAdvance(f, rhs);
}

void zeichneMathZahl(const GFXfont* f, int &x, int baseY, uint8_t n, uint16_t col) {
  char buf[4];
  snprintf(buf, sizeof(buf), "%u", n);
  gfx->setTextColor(col);
  gfx->setCursor(x, baseY);
  gfx->print(buf);
  x += fontTextAdvance(f, buf);
}

void zeichneMathe() {
  gfx->fillScreen(SCHWARZ);

  const GFXfont* font = &MathFont;
  int capH = MATH_CAP_H;
  int totalW = matheGleichungBreite(font, aktuelleMathe, matheAufgedeckt);
  if (totalW > (LESE_SAFE_R - LESE_SAFE_L + 1)) {
    font = &FreeSansBold24pt7b;
    capH = 35;
    totalW = matheGleichungBreite(font, aktuelleMathe, matheAufgedeckt);
  }

  int baseY = (172 + capH) / 2;
  int x = (320 - totalW) / 2;
  if (x < LESE_SAFE_L) x = LESE_SAFE_L;
  if (x + totalW - 1 > LESE_SAFE_R) x = LESE_SAFE_R - totalW + 1;

  uint16_t cA  = matheAufgedeckt ? rgb(70, 220, 120) : rgb(80, 185, 255);
  uint16_t cOp = matheAufgedeckt ? rgb(70, 220, 120) : rgb(255, 214, 90);
  uint16_t cB  = matheAufgedeckt ? rgb(70, 220, 120) : rgb(255, 120, 110);
  uint16_t cEq = matheAufgedeckt ? rgb(70, 220, 120) : rgb(190, 190, 200);
  uint16_t cR  = matheAufgedeckt ? rgb(70, 220, 120) : rgb(130, 130, 140);

  gfx->setFont(font);
  gfx->setTextSize(1);
  zeichneMathZahl(font, x, baseY, aktuelleMathe.a, cA);
  x += MATHE_GAP;

  int opW = (aktuelleMathe.op == MATHE_OP_MAL) ? mathGlyphAdvance(font, '+')
                                               : mathGlyphAdvance(font, matheOpChar(aktuelleMathe.op));
  if (aktuelleMathe.op == MATHE_OP_MAL) {
    int r = max(3, capH / 12);
    gfx->fillCircle(x + opW / 2, baseY - capH / 2, r, cOp);
  } else {
    gfx->setTextColor(cOp);
    gfx->setCursor(x, baseY);
    gfx->print(matheOpChar(aktuelleMathe.op));
  }
  x += opW + MATHE_GAP;

  zeichneMathZahl(font, x, baseY, aktuelleMathe.b, cB);
  x += MATHE_GAP;

  gfx->setTextColor(cEq);
  gfx->setCursor(x, baseY);
  gfx->print("=");
  x += mathGlyphAdvance(font, '=') + MATHE_GAP;

  if (matheAufgedeckt) {
    zeichneMathZahl(font, x, baseY, aktuelleMathe.ergebnis, cR);
  } else {
    gfx->setTextColor(cR);
    gfx->setCursor(x, baseY);
    gfx->print("?");
  }

  gfx->setFont(NULL);
  zeichneLeseBalken(millis(), true);
}

void zeichneSpielKarte(int x, int y, int w, int h, uint16_t accent, uint16_t fill, bool gewaehlt) {
  if (gewaehlt) {
    gfx->drawRoundRect(x - 3, y - 3, w + 6, h + 6, 16, rgb(255, 214, 90));
    gfx->drawRoundRect(x - 2, y - 2, w + 4, h + 4, 15, WEISS);
    gfx->fillRoundRect(x, y, w, h, 14, fill);
    gfx->drawRoundRect(x, y, w, h, 14, WEISS);
    gfx->drawRoundRect(x + 1, y + 1, w - 2, h - 2, 13, rgb(255, 230, 140));
    gfx->drawRoundRect(x + 2, y + 2, w - 4, h - 4, 12, WEISS);
  } else {
    gfx->fillRoundRect(x, y, w, h, 14, fill);
    gfx->drawRoundRect(x, y, w, h, 14, accent);
  }
}

void iconMatheSymbole(int cx, int cy, bool hell) {
  uint16_t tile = hell ? rgb(245, 145, 25) : rgb(148, 86, 18);
  uint16_t rim  = hell ? rgb(255, 214, 118) : rgb(175, 110, 42);
  uint16_t ink  = hell ? WEISS : rgb(195, 195, 200);
  gfx->fillRoundRect(cx - 32, cy - 28, 64, 56, 10, tile);
  gfx->drawRoundRect(cx - 32, cy - 28, 64, 56, 10, rim);
  // '+' top-left
  gfx->fillRoundRect(cx - 17, cy - 21, 5, 19, 2, ink);
  gfx->fillRoundRect(cx - 24, cy - 14, 19, 5, 2, ink);
  // '-' top-right
  gfx->fillRoundRect(cx + 6, cy - 14, 19, 5, 2, ink);
  // '=' bottom-center
  gfx->fillRoundRect(cx - 13, cy + 7, 26, 5, 2, ink);
  gfx->fillRoundRect(cx - 13, cy + 16, 26, 5, 2, ink);
}

void zeichneSpielAuswahl() {
  gfx->fillScreen(SCHWARZ);

  const int cardW = 100;
  const int cardH = 146;
  const int cardY = 13;
  const int xs[3] = { 5, 110, 215 };

  uint16_t fillSel[3] = { rgb(28, 58, 98), rgb(92, 58, 16), rgb(18, 72, 64) };
  uint16_t fillDim[3] = { rgb(10, 18, 32), rgb(28, 18, 8), rgb(8, 24, 22) };
  uint16_t accentDim[3] = { rgb(28, 78, 128), rgb(128, 78, 18), rgb(24, 96, 86) };

  for (int i = 0; i < 3; i++) {
    bool sel = (i == spielWahl);
    zeichneSpielKarte(xs[i], cardY, cardW, cardH, accentDim[i], sel ? fillSel[i] : fillDim[i], sel);
  }

  // Karte 0: Buch + Silbenboegen (kein Text)
  {
    int cx = xs[0] + cardW / 2;
    bool sel = (spielWahl == 0);
    iconBuch(cx, 70);
    zeichneSilbenbogen(cx - 28, cx - 3, 102, 10, sel ? SILBE_BLAU : rgb(45, 95, 145), 2);
    zeichneSilbenbogen(cx + 3, cx + 28, 102, 10, sel ? SILBE_ROT : rgb(140, 58, 58), 2);
  }

  // Karte 1: Mathe-Symbole + / - / = (kein Text)
  iconMatheSymbole(xs[1] + cardW / 2, 82, spielWahl == 1);

  // Karte 2: Katze ueber Wollknaeuel (kein Text)
  {
    int cx = xs[2] + cardW / 2;
    bool sel = (spielWahl == 2);
    iconKatze(cx - 6, 70);
    gfx->fillRoundRect(cx - 32, 112, 64, 5, 2, sel ? rgb(132, 212, 110) : rgb(56, 102, 60));
    uint16_t wolle = sel ? rgb(245, 78, 180) : rgb(130, 56, 102);
    uint16_t wolleD = sel ? rgb(155, 38, 110) : rgb(80, 32, 62);
    gfx->fillCircle(cx + 18, 103, 9, wolle);
    gfx->drawCircle(cx + 18, 103, 6, wolleD);
    gfx->drawLine(cx + 11, 101, cx + 24, 105, wolleD);
    gfx->drawLine(cx + 26, 105, cx + 31, 108, wolle);
  }

  // Kleiner goldener Auswahl-Pfeil unten an der markierten Karte
  int px = xs[spielWahl] + cardW / 2;
  int py = cardY + cardH - 12;
  gfx->fillTriangle(px - 7, py + 4, px + 7, py + 4, px, py - 4, rgb(255, 214, 90));
}

// ---------- Seiten ----------
void zeichneStundenplan() {
  gfx->fillScreen(SCHWARZ);
  gfx->setFont(NULL);
  struct tm ti;
  if (!zeitBekannt(ti)) {
    wolke(160, 60, GRAU);
    textMitte("Uhrzeit fehlt", 100, 2, WEISS);
    textMitte("(braucht WLAN)", 126, 1, GRAU);
    return;
  }
  bool morgen = ti.tm_hour >= 14;                 // nach der Schule: Plan für morgen
  int tag = morgen ? (ti.tm_wday + 1) % 7 : ti.tm_wday;
  char titel[32];
  snprintf(titel, sizeof(titel), morgen ? "Morgen: %s" : "%s", TAGE[tag]);

  gfx->setFont(&FreeSansBold12pt7b);
  gfx->setTextSize(1);
  gfx->setTextColor(WEISS);
  gfx->setCursor(10, 24);
  gfx->print(titel);
  gfx->setFont(NULL);

  Fach uniq[7];
  uint8_t cnt[7];
  int u = 0;
  for (int i = 0; i < 7 && STUNDENPLAN[tag][i] != LEER; i++) {
    Fach f = STUNDENPLAN[tag][i];
    int found = -1;
    for (int k = 0; k < u; k++) {
      if (uniq[k] == f) { found = k; break; }
    }
    if (found >= 0) cnt[found]++;
    else { uniq[u] = f; cnt[u] = 1; u++; }
  }

  if (u == 0) {
    sonne(160, 88);
    textMitte("Frei!", 140, 2, GELB);
    return;
  }

  const int margin = 8;
  const int gap = 8;
  const int cardY = 36;
  const int cardH = 126;
  int cardW = (320 - 2 * margin - (u - 1) * gap) / u;
  int totalW = u * cardW + (u - 1) * gap;
  int startX = (320 - totalW) / 2;

  for (int i = 0; i < u; i++) {
    int x = startX + i * (cardW + gap);
    zeichneFachKarte(uniq[i], cnt[i], x, cardY, cardW, cardH);
  }
}

int wetterDemoTyp = -1;
unsigned long wetterStartMs = 0;
unsigned long naechsterWetterFrame = 0;
uint32_t wetterFrameNr = 0;
bool blitzAktiv = false;

int wetterLedLastR = -1, wetterLedLastG = -1, wetterLedLastB = -1;

void wetterLedSet(int r, int g, int b) {
  r = constrain(r, 0, 255);
  g = constrain(g, 0, 255);
  b = constrain(b, 0, 255);
  if (r == wetterLedLastR && g == wetterLedLastG && b == wetterLedLastB) return;
  wetterLedLastR = r;
  wetterLedLastG = g;
  wetterLedLastB = b;
  rgbLedWrite(RGB_LED, r, g, b);
}

void wetterLedReset() {
  wetterLedLastR = wetterLedLastG = wetterLedLastB = -1;
}

WetterTyp bestimmeWetterTyp(int c, float temp, bool isDay) {
  if (c >= 95) return WX_GEWITTER;
  if ((c >= 71 && c <= 77) || c == 85 || c == 86) return WX_SCHNEE;
  if ((c >= 51 && c <= 67) || (c >= 80 && c <= 82)) return WX_REGEN;
  if (c == 45 || c == 48) return WX_NEBEL;
  if (temp <= 0.0f) return WX_FROST;
  if (!isDay && c <= 2) return WX_NACHT;
  if (c == 0) return WX_SONNIG;
  if (c <= 2) return WX_HEITER;
  return WX_BEWOELKT;
}

const char* wetterTypName(WetterTyp typ) {
  switch (typ) {
    case WX_SONNIG:   return "Sonnig";
    case WX_HEITER:   return "Heiter";
    case WX_BEWOELKT: return "Bewoelkt";
    case WX_NEBEL:    return "Nebel";
    case WX_REGEN:    return "Regen";
    case WX_SCHNEE:   return "Schnee";
    case WX_FROST:    return "Frost";
    case WX_GEWITTER: return "Gewitter";
    case WX_NACHT:    return "Sternklar";
    default:          return "Wetter";
  }
}

void effektiveWetterDaten(WetterTyp &typ, float &temp, float &tmin, float &tmax) {
  if (wetterDemoTyp >= 0 && wetterDemoTyp <= (int)WX_NACHT) {
    typ = (WetterTyp)wetterDemoTyp;
    switch (typ) {
      case WX_SONNIG:   temp = 24; tmin = 14; tmax = 26; break;
      case WX_HEITER:   temp = 18; tmin = 10; tmax = 20; break;
      case WX_BEWOELKT: temp = 12; tmin = 7;  tmax = 14; break;
      case WX_NEBEL:    temp = 6;  tmin = 3;  tmax = 8;  break;
      case WX_REGEN:    temp = 9;  tmin = 6;  tmax = 11; break;
      case WX_SCHNEE:   temp = -1; tmin = -4; tmax = 1;  break;
      case WX_FROST:    temp = -5; tmin = -8; tmax = -1; break;
      case WX_GEWITTER: temp = 19; tmin = 14; tmax = 23; break;
      case WX_NACHT:    temp = 8;  tmin = 5;  tmax = 13; break;
    }
    return;
  }
  temp = wTemp;
  tmin = wMin;
  tmax = wMax;
  typ = bestimmeWetterTyp(wCode, wTemp, wIsDay);
}

void zeichneWeatherSprite(const WeatherSprite &sp, int ox, int oy) {
  uint16_t* fb = gfx->getFramebuffer();
  const int w = sp.w;
  const int h = sp.h;
  const int total = w * h;
  int idx = 0;
  uint32_t p = 0;
  while (p < sp.dataLen && idx < total) {
    uint8_t b = sp.data[p++];
    if (b < 64) {
      if (b > 0) {
        int px = ox + (idx % w);
        int py = oy + (idx / w);
        if ((unsigned)px < 320U && (unsigned)py < 172U) {
          fb[py * 320 + px] = sp.palette[b];
        }
      }
      idx++;
    } else if (b < 128) {
      idx += (int)(b - 63);
    } else if (b < 192) {
      if (p >= sp.dataLen) break;
      uint8_t c = sp.data[p++];
      int cnt = (int)(b - 126);
      uint16_t col = sp.palette[c];
      for (int k = 0; k < cnt && idx < total; k++, idx++) {
        int px = ox + (idx % w);
        int py = oy + (idx / w);
        if ((unsigned)px < 320U && (unsigned)py < 172U) {
          fb[py * 320 + px] = col;
        }
      }
    } else {
      idx += ((int)(b - 191)) * 16;
    }
  }
}

struct RegenTropfen { float x, y, vy, len; bool vorne; };
struct SchneeFlocke { float x, y, vy, ph; uint8_t r; bool vorne; };
struct NebelWolke  { float x, y, vx; int w, h; uint8_t shade; };
struct SternPunkt   { int16_t x, y; uint8_t ph; };

RegenTropfen regenListe[34];
SchneeFlocke schneeListe[30];
NebelWolke   wolkeListe[6];
SternPunkt   sternListe[28];
bool         wetterPartikelInit = false;

void initWetterPartikel() {
  if (wetterPartikelInit) return;
  for (int i = 0; i < 34; i++) {
    regenListe[i] = {
      (float)((i * 37) % 320),
      (float)((i * 53) % 172),
      4.5f + (i % 5) * 1.15f,
      7.0f + (i % 4) * 2.5f,
      (i % 3) == 0
    };
  }
  for (int i = 0; i < 30; i++) {
    schneeListe[i] = {
      (float)((i * 43 + 11) % 320),
      (float)((i * 61 + 7) % 172),
      0.85f + (i % 4) * 0.45f,
      (float)(i * 0.7f),
      (uint8_t)(1 + (i % 3 == 0 ? 1 : 0)),
      (i % 4) == 0
    };
  }
  for (int i = 0; i < 6; i++) {
    bool unten = (i >= 4);
    wolkeListe[i] = {
      (float)((i * 78) % 360 - 40),
      (float)(unten ? (154 + (i % 2) * 8) : (12 + (i % 3) * 8)),
      (0.35f + (i % 3) * 0.22f) * (i % 2 == 0 ? 1.0f : -1.0f),
      58 + (i % 3) * 20,
      16 + (i % 2) * 6,
      (uint8_t)(85 + (i % 3) * 25)
    };
  }
  for (int i = 0; i < 28; i++) {
    sternListe[i] = {
      (int16_t)((i * 67 + 19) % 314 + 3),
      (int16_t)((i * 41 + 13) % 162 + 5),
      (uint8_t)(i * 19)
    };
  }
  wetterPartikelInit = true;
}

void zeichneStern4(int cx, int cy, int r, uint16_t col) {
  if (r <= 1) { gfx->drawPixel(cx, cy, col); return; }
  gfx->drawFastHLine(cx - r, cy, 2 * r + 1, col);
  gfx->drawFastVLine(cx, cy - r, 2 * r + 1, col);
  int d = max(1, r / 2);
  gfx->drawLine(cx - d, cy - d, cx + d, cy + d, col);
  gfx->drawLine(cx - d, cy + d, cx + d, cy - d, col);
}

void zeichneKristall(int cx, int cy, int r, uint16_t col) {
  gfx->drawFastHLine(cx - r, cy, 2 * r + 1, col);
  int dx = (int)roundf(r * 0.5f);
  int dy = (int)roundf(r * 0.866f);
  gfx->drawLine(cx - dx, cy - dy, cx + dx, cy + dy, col);
  gfx->drawLine(cx - dx, cy + dy, cx + dx, cy - dy, col);
}

void zeichneMiniWolke(int cx, int cy, int w, uint16_t col) {
  int r = max(8, w / 4);
  gfx->fillCircle(cx - r, cy + 2, r - 2, col);
  gfx->fillCircle(cx, cy - r / 2, r + 1, col);
  gfx->fillCircle(cx + r, cy + 2, r - 3, col);
  gfx->fillRoundRect(cx - 2 * r + 2, cy, 4 * r - 4, r, r / 2, col);
}

void zeichneEisEcke(int x0, int y0, int sx, int sy, uint16_t col) {
  gfx->drawLine(x0, y0, x0 + sx * 22, y0, col);
  gfx->drawLine(x0, y0, x0, y0 + sy * 18, col);
  gfx->drawLine(x0, y0, x0 + sx * 14, y0 + sy * 14, col);
  gfx->drawLine(x0 + sx * 8, y0 + sy * 8, x0 + sx * 15, y0 + sy * 4, col);
  gfx->drawLine(x0 + sx * 8, y0 + sy * 8, x0 + sx * 4, y0 + sy * 15, col);
}

void zeichneTmaxPille(float tmax, uint16_t border) {
  char buf[8];
  snprintf(buf, sizeof(buf), "%d", (int)roundf(tmax));

  gfx->setFont(&WeatherTempFont);
  gfx->setTextSize(1);
  int16_t x1, y1;
  uint16_t tw, th;
  gfx->getTextBounds(buf, 0, 0, &x1, &y1, &tw, &th);

  const int degR = 4;
  const int gap = 3;
  const int padX = 8;
  const int ph = 36;
  const int inset = 7;
  int contentW = (int)tw + gap + degR * 2;
  int pw = contentW + padX * 2;
  int px = 320 - inset - pw;
  int py = inset;

  gfx->fillRoundRect(px, py, pw, ph, 12, rgb(14, 18, 26));
  gfx->drawRoundRect(px, py, pw, ph, 12, border);
  gfx->drawRoundRect(px + 1, py + 1, pw - 2, ph - 2, 11, border);

  int contentX = px + (pw - contentW) / 2;
  int baseline = py + 30;
  gfx->setTextColor(WEISS);
  gfx->setCursor(contentX - x1, baseline);
  gfx->print(buf);

  int degX = contentX + (int)tw + gap + degR;
  int degY = py + 12;
  gfx->drawCircle(degX, degY, degR, WEISS);
  gfx->drawCircle(degX, degY, degR - 1, WEISS);
  gfx->setFont(NULL);
}

void wetterLedTick(unsigned long jetzt) {
  if (regenbogenAktiv) return;
  if (!wetterOk && wetterDemoTyp < 0) { wetterLedSet(0, 0, 0); return; }
  WetterTyp typ; float temp, tmin, tmax;
  effektiveWetterDaten(typ, temp, tmin, tmax);
  (void)tmin;
  float t = (jetzt - wetterStartMs) * 0.001f;
  float pulse = 0.88f + 0.12f * sinf(t * 2.2f);
  switch (typ) {
    case WX_SONNIG:   wetterLedSet((int)(120 * pulse), (int)(92 * pulse), 0); break;
    case WX_HEITER:   wetterLedSet((int)(95 * pulse), (int)(86 * pulse), (int)(20 * pulse)); break;
    case WX_BEWOELKT: wetterLedSet(45, 52, 66); break;
    case WX_NEBEL:    wetterLedSet((int)(40 * pulse), (int)(66 * pulse), (int)(74 * pulse)); break;
    case WX_REGEN:    wetterLedSet(0, (int)(38 * pulse), (int)(122 * pulse)); break;
    case WX_SCHNEE:   wetterLedSet((int)(28 * pulse), (int)(98 * pulse), (int)(128 * pulse)); break;
    case WX_FROST:    wetterLedSet((int)(12 * pulse), (int)(88 * pulse), (int)(138 * pulse)); break;
    case WX_GEWITTER:
      if (blitzAktiv) wetterLedSet(145, 145, 160);
      else            wetterLedSet(44, 10, 110);
      break;
    case WX_NACHT:    wetterLedSet((int)(16 * pulse), (int)(28 * pulse), (int)(95 * pulse)); break;
  }
}

void wetterStart(unsigned long jetzt) {
  initWetterPartikel();
  wetterStartMs = jetzt;
  naechsterWetterFrame = 0;
  wetterFrameNr = 0;
  blitzAktiv = false;
  wetterLedReset();
}

bool wetterTick(unsigned long jetzt) {
  if (zeitVor(jetzt, naechsterWetterFrame)) return false;
  naechsterWetterFrame = jetzt + 40;   // ~25 FPS
  wetterFrameNr++;
  initWetterPartikel();

  if (!wetterOk && wetterDemoTyp < 0) {
    gfx->fillScreen(SCHWARZ);
    float t = (jetzt - wetterStartMs) * 0.001f;
    int wx = 78 + (int)roundf(sinf(t * 1.4f) * 8.0f);
    wolke(wx, 84, GRAU);
    gfx->setFont(NULL);
    gfx->setTextSize(2);
    gfx->setTextColor(WEISS);
    gfx->setCursor(156, 78);
    gfx->print(WiFi.status() == WL_CONNECTED ? "laedt..." : "kein WLAN");
    return true;
  }

  WetterTyp typ; float temp, tmin, tmax;
  effektiveWetterDaten(typ, temp, tmin, tmax);
  (void)tmin;
  float t = (jetzt - wetterStartMs) * 0.001f;

  // Blitz-Timing fuer Gewitter (kurzer Doppelblitz alle ~3.2 s)
  blitzAktiv = false;
  if (typ == WX_GEWITTER) {
    unsigned long cyc = (jetzt - wetterStartMs) % 3300UL;
    blitzAktiv = (cyc < 110UL) || (cyc >= 180UL && cyc < 270UL);
  }

  gfx->fillScreen(blitzAktiv ? rgb(14, 18, 34) : SCHWARZ);

  // ----- 1. Hintergrund-Wetterebene -----
  if (typ == WX_SONNIG) {
    for (int i = 0; i < 12; i++) {
      float ph = fmodf(t * 0.9f + i * 0.29f, 1.0f);
      if (sinf(PI * ph) > 0.35f) {
        zeichneStern4(sternListe[i].x, sternListe[i].y, (sinf(PI * ph) > 0.78f) ? 3 : 2, rgb(255, 225, 110));
      }
    }
  } else if (typ == WX_HEITER) {
    for (int i = 0; i < 4; i++) {
      wolkeListe[i].x += fabsf(wolkeListe[i].vx) * 0.9f;
      if (wolkeListe[i].x > 360) wolkeListe[i].x = -55;
      zeichneMiniWolke((int)wolkeListe[i].x, (int)wolkeListe[i].y, wolkeListe[i].w, rgb(210, 220, 235));
    }
  } else if (typ == WX_BEWOELKT) {
    for (int i = 0; i < 4; i++) {
      wolkeListe[i].x += wolkeListe[i].vx * 0.85f;
      if (wolkeListe[i].x > 365) wolkeListe[i].x = -60;
      if (wolkeListe[i].x < -65) wolkeListe[i].x = 360;
      uint8_t sh = wolkeListe[i].shade;
      zeichneMiniWolke((int)wolkeListe[i].x, (int)wolkeListe[i].y, wolkeListe[i].w, rgb(sh, sh + 4, sh + 12));
    }
  } else if (typ == WX_NEBEL) {
    for (int i = 0; i < 6; i++) {
      float cx = 160.0f + sinf(t * (0.45f + i * 0.11f) + i * 1.4f) * (78.0f + i * 10.0f);
      int by = 10 + i * 26;
      int bw = 210 + (i % 3) * 42;
      uint16_t fc = (i % 2 == 0) ? rgb(75, 92, 108) : rgb(52, 68, 82);
      gfx->fillRoundRect((int)cx - bw / 2, by, bw, 12, 6, fc);
    }
  } else if (typ == WX_REGEN || typ == WX_GEWITTER) {
    uint16_t wolkenCol = (typ == WX_GEWITTER) ? rgb(68, 72, 92) : rgb(82, 96, 120);
    zeichneMiniWolke(46, 16, 62, wolkenCol);
    zeichneMiniWolke(148, 12, 70, wolkenCol);
    zeichneMiniWolke(214, 18, 50, wolkenCol);
    uint16_t tropfBack = (typ == WX_GEWITTER) ? rgb(70, 145, 225) : rgb(45, 125, 210);
    for (int i = 0; i < 34; i++) {
      regenListe[i].y += regenListe[i].vy * (typ == WX_GEWITTER ? 1.3f : 1.0f);
      regenListe[i].x -= regenListe[i].vy * 0.25f;
      if (regenListe[i].y > 176) { regenListe[i].y = -12; regenListe[i].x = (regenListe[i].x + 97); }
      if (regenListe[i].x < 0) regenListe[i].x += 320;
      if (regenListe[i].x >= 320) regenListe[i].x -= 320;
      if (!regenListe[i].vorne) {
        int x0 = (int)regenListe[i].x, y0 = (int)regenListe[i].y;
        int len = (int)regenListe[i].len;
        gfx->drawLine(x0, y0, x0 - len / 4, y0 + len, tropfBack);
      }
    }
    if (typ == WX_GEWITTER && blitzAktiv) {
      int bx = (wetterFrameNr % 2) ? 156 : 72;
      uint16_t bCol = rgb(255, 245, 130);
      gfx->drawLine(bx, 8, bx - 18, 46, bCol);
      gfx->drawLine(bx - 18, 46, bx + 8, 46, bCol);
      gfx->drawLine(bx + 8, 46, bx - 22, 98, bCol);
      gfx->drawLine(bx - 22, 98, bx + 6, 98, bCol);
      gfx->drawLine(bx + 6, 98, bx - 16, 148, bCol);
      gfx->drawLine(bx + 1, 8, bx - 17, 46, WEISS);
      gfx->drawLine(bx - 21, 98, bx - 15, 148, WEISS);
    }
  } else if (typ == WX_SCHNEE) {
    uint16_t flakeBack = rgb(165, 215, 245);
    for (int i = 0; i < 30; i++) {
      schneeListe[i].y += schneeListe[i].vy;
      if (schneeListe[i].y > 174) schneeListe[i].y = -6;
      if (!schneeListe[i].vorne) {
        int fx = ((int)(schneeListe[i].x + sinf(t * 1.8f + schneeListe[i].ph) * 6.0f) + 320) % 320;
        gfx->fillCircle(fx, (int)schneeListe[i].y, 1, flakeBack);
      }
    }
  } else if (typ == WX_FROST) {
    uint16_t eisCol = rgb(95, 200, 255);
    zeichneEisEcke(0, 0, 1, 1, eisCol);
    zeichneEisEcke(0, 171, 1, -1, eisCol);
    zeichneEisEcke(319, 171, -1, -1, eisCol);
    for (int i = 0; i < 12; i++) {
      float ph = fmodf(t * 1.1f + i * 0.23f, 1.0f);
      if (sinf(PI * ph) > 0.4f) {
        zeichneKristall(sternListe[i].x, sternListe[i].y, 3, rgb(180, 238, 255));
      }
    }
  } else if (typ == WX_NACHT) {
    // Mondsichel oben links, klar getrennt von der tmax-Pille
    gfx->fillCircle(26, 26, 14, rgb(255, 224, 115));
    gfx->fillCircle(33, 22, 12, blitzAktiv ? rgb(14, 18, 34) : SCHWARZ);
    for (int i = 0; i < 28; i++) {
      float twinkle = 0.5f + 0.5f * sinf(t * 2.5f + sternListe[i].ph);
      if (twinkle > 0.78f) zeichneStern4(sternListe[i].x, sternListe[i].y, 2, rgb(245, 245, 255));
      else if (twinkle > 0.35f) gfx->drawPixel(sternListe[i].x, sternListe[i].y, rgb(160, 185, 235));
    }
    unsigned long stMod = (jetzt - wetterStartMs) % 4500UL;
    if (stMod < 450UL) {
      float p = stMod / 450.0f;
      int sx = 188 - (int)(130 * p);
      int sy = 52 + (int)(38 * p);
      gfx->drawLine(sx, sy, sx + 16, sy - 6, rgb(255, 248, 195));
      gfx->fillCircle(sx, sy, 1, WEISS);
    }
  }

  // ----- 2. Katzen-Augen+Accessoire Sprite -----
  const WeatherSprite* sp = &WX_SPR_NEUTRAL;
  int dx = 0;
  int dy = (int)roundf(sinf(t * 2.2f) * 2.0f);
  switch (typ) {
    case WX_SONNIG:   sp = &WX_SPR_SUN; break;
    case WX_HEITER:   sp = &WX_SPR_NEUTRAL; break;
    case WX_BEWOELKT: sp = &WX_SPR_SLEEPY; break;
    case WX_NEBEL:    sp = &WX_SPR_NEUTRAL; break;
    case WX_REGEN:    sp = &WX_SPR_RAIN; break;
    case WX_SCHNEE:   sp = &WX_SPR_SNOW; break;
    case WX_FROST: {
      sp = &WX_SPR_FROST;
      unsigned long sh = (jetzt - wetterStartMs) % 2200UL;
      if (sh < 360UL) dx = ((wetterFrameNr & 1) ? 2 : -2);
      break;
    }
    case WX_GEWITTER:
      sp = &WX_SPR_STORM;
      if (blitzAktiv) dy = -3;
      break;
    case WX_NACHT:    sp = &WX_SPR_WOW; break;
  }
  int sx0 = sp->baseX + dx;
  int sy0 = sp->baseY + dy;
  zeichneWeatherSprite(*sp, sx0, sy0);

  // ----- 3. Leichte Vordergrund-Akzente -----
  if (typ == WX_REGEN || typ == WX_GEWITTER) {
    uint16_t tropfFront = rgb(135, 215, 255);
    int umbrellaL = sx0 + 4;
    int umbrellaR = sx0 + (int)sp->w - 4;
    int umbrellaT = sy0 + 2;
    int umbrellaB = sy0 + (int)sp->h * 38 / 100;
    for (int i = 0; i < 34; i++) {
      if (!regenListe[i].vorne) continue;
      int x0 = (int)regenListe[i].x, y0 = (int)regenListe[i].y;
      int len = (int)regenListe[i].len;
      if (typ == WX_REGEN && x0 >= umbrellaL && x0 <= umbrellaR && y0 >= umbrellaT && y0 <= umbrellaB) {
        gfx->drawPixel(x0 - 3, y0 - 2, WEISS);
        gfx->drawPixel(x0 + 3, y0 - 2, tropfFront);
        regenListe[i].y = 175;
      } else {
        gfx->drawLine(x0, y0, x0 - len / 4, y0 + len, tropfFront);
      }
    }
  } else if (typ == WX_SCHNEE) {
    for (int i = 0; i < 30; i++) {
      if (!schneeListe[i].vorne) continue;
      int fx = ((int)(schneeListe[i].x + sinf(t * 2.1f + schneeListe[i].ph) * 8.0f) + 320) % 320;
      int fy = (int)schneeListe[i].y;
      zeichneKristall(fx, fy, 3, WEISS);
    }
    if (tmax <= 0.0f || temp <= 0.0f) {
      uint16_t eisCol = rgb(110, 215, 255);
      zeichneEisEcke(0, 0, 1, 1, eisCol);
      zeichneEisEcke(0, 171, 1, -1, eisCol);
      zeichneEisEcke(319, 171, -1, -1, eisCol);
    }
  } else if (typ == WX_NEBEL) {
    int mx1 = 160 + (int)roundf(sinf(t * 0.9f) * 48.0f);
    gfx->fillRoundRect(mx1 - 78, 150, 156, 7, 3, rgb(105, 128, 142));
    int mx2 = 160 + (int)roundf(sinf(t * 0.7f + 1.7f) * 56.0f);
    gfx->fillRoundRect(mx2 - 64, 18, 128, 6, 3, rgb(88, 108, 122));
  } else if (typ == WX_FROST) {
    float p = fmodf(t * 0.75f, 1.0f);
    if (p < 0.75f) {
      float q = p / 0.75f;
      int ax = sx0 + (int)sp->w / 2 + (int)roundf(q * 16.0f);
      int ay = sy0 + (int)sp->h * 78 / 100 - (int)roundf(q * 20.0f);
      uint8_t br = (uint8_t)(220 - q * 140);
      gfx->fillCircle(ax, ay, 4 + (int)(q * 4), rgb(br, br + 20, 255));
      gfx->fillCircle(ax + 6, ay - 2, 3 + (int)(q * 3), rgb(br, br + 20, 255));
    }
  } else if (typ == WX_SONNIG) {
    float g = 0.5f + 0.5f * sinf(t * 4.5f);
    if (g > 0.7f) {
      int leftX = sx0 + (int)sp->w * 28 / 100;
      int rightX = sx0 + (int)sp->w * 72 / 100;
      int lensY = sy0 + (int)sp->h * 42 / 100;
      zeichneStern4(leftX, lensY, 4, WEISS);
      zeichneStern4(rightX, lensY, 3, rgb(255, 235, 130));
    }
  }

  uint16_t wortCol = WEISS;
  switch (typ) {
    case WX_SONNIG:   wortCol = rgb(255, 220, 75); break;
    case WX_HEITER:   wortCol = rgb(255, 235, 145); break;
    case WX_BEWOELKT: wortCol = rgb(190, 200, 215); break;
    case WX_NEBEL:    wortCol = rgb(150, 205, 215); break;
    case WX_REGEN:    wortCol = rgb(105, 195, 255); break;
    case WX_SCHNEE:   wortCol = rgb(175, 235, 255); break;
    case WX_FROST:    wortCol = rgb(120, 220, 255); break;
    case WX_GEWITTER: wortCol = rgb(220, 170, 255); break;
    case WX_NACHT:    wortCol = rgb(175, 205, 255); break;
  }
  zeichneTmaxPille(tmax, wortCol);

  return true;
}

void serialTick(unsigned long jetzt) {
  static char sbuf[32];
  static int slen = 0;
  while (Serial.available() > 0) {
    char c = (char)Serial.read();
    if (c == '\r') continue;
    if (c == '\n') {
      sbuf[slen] = '\0';
      if (slen > 0) {
        if (strcmp(sbuf, "w live") == 0) {
          wetterDemoTyp = -1;
          wetterStart(jetzt);
          Serial.println("Wetter: Live-Modus");
        } else if (strncmp(sbuf, "w ", 2) == 0 && sbuf[2] >= '0' && sbuf[2] <= '8') {
          int idx = sbuf[2] - '0';
          seiteWechseln(WETTER);
          wetterDemoTyp = idx;
          wetterStart(jetzt);
          Serial.printf("Wetter-Demo %d: %s\n", idx, wetterTypName((WetterTyp)idx));
        } else if (strcmp(sbuf, "wifi setup") == 0) {
          wlanAbgeschaltet = false;
          wetterOk = false;
          letzteAbfrage = 0;
          requestSetup = true;
          Serial.println("WLAN: Setup-Portal requested");
        } else if (strcmp(sbuf, "wifi forget") == 0) {
          prefs.begin("kito", false);
          prefs.remove("ssid"); prefs.remove("pass");
          prefs.end();
          cfgSsid = ""; cfgPass = "";
          wlanAbgeschaltet = false;
          wetterOk = false;
          letzteAbfrage = 0;
          Serial.println("WLAN: config cleared (next boot -> Setup-Portal)");
        } else if (strcmp(sbuf, "wifi show") == 0) {
          Serial.printf("WLAN cfg ssid=[%s] pass=[%s]\n", cfgSsid.c_str(), cfgPass.c_str());
        } else if (strcmp(sbuf, "mem") == 0) {
          logMem(seiteName(seite));
        }
      }
      slen = 0;
    } else if (slen < (int)sizeof(sbuf) - 1) {
      sbuf[slen++] = c;
    }
  }
}

void seiteWechseln(int s) {
  bool warSpielMitErfolg = (seite == LESESPIEL && woerterGelesen > 0) ||
                           (seite == MATHESPIEL && matheGeloest > 0) ||
                           (seite == KATZENSPIEL);
  if (seite == KATZENSPIEL) katzeStop();
  if (seite == ZAHNPUTZ) zahnStop();
  seite = (Seite)s;
  seiteSeit = millis();
  if (istNacht() && nachtWach) nachtWachSeit = seiteSeit;
  seiteDirty = true;
  lesespielCheer = false;
  zahnCheerLaeuft = false;
  if (seite != WETTER) {
    wetterDemoTyp = -1;
    wetterLedReset();
    if (!regenbogenAktiv) rgbLedWrite(RGB_LED, 0, 0, 0);
  } else {
    wetterStart(seiteSeit);
  }
  if (seite == AUGEN) starteKito(warSpielMitErfolg ? "happy" : KITO_IDLE);
  if (seite == SPIEL_AUSWAHL) spielWahl = 0;
  if (seite == ZAHNPUTZ) {
    zahnStartSeite(seiteSeit);
    analogWrite(LCD_BL, 90);
  }
  if (seite == LESESPIEL) {
    leseStart = seiteSeit;
    leseBalkenGezeichnet = -1;
    woerterGelesen = 0;
    matheGeloest = 0;
    baueLeseDeck();
    naechstesWort();
  } else if (seite == MATHESPIEL) {
    leseStart = seiteSeit;
    leseBalkenGezeichnet = -1;
    woerterGelesen = 0;
    matheGeloest = 0;
    hatLetzteMathe = false;
    matheDeckLen = 0;
    mathePos = 0;
    naechsteMatheAufgabe();
  } else if (seite == KATZENSPIEL) {
    woerterGelesen = 0;
    matheGeloest = 0;
    matheAufgedeckt = false;
    stoppeRegenbogen();
    katzeStart();
  } else {
    woerterGelesen = 0;
    matheGeloest = 0;
    matheAufgedeckt = false;
    stoppeRegenbogen();
    if (seite == WETTER) wetterLedTick(seiteSeit);
  }
  if (seite == LESESPIEL || seite == MATHESPIEL || seite == KATZENSPIEL || seite == ZAHNPUTZ) {
    logMem(seiteName(seite));
  }
}

// ---------- WLAN-Config + Setup-Portal ----------
// A freshly flashed board (empty NVS) starts its own open Access-Point "Kito-Setup" with
// DHCP+DNS. The smartphone joins that AP, the captive portal opens http://192.168.4.1, the
// user enters SSID+password and taps Connect. The board stores them in NVS and joins the real
// network. (Bluetooth is possible on the C6 but heavy and needs a custom app; the WiFi portal
// works with any phone browser.)
void handleRoot() {
  server.send_P(200, "text/html", PORTAL_HTML);
}
void handleNotFound() {
  server.send_P(200, "text/html", PORTAL_HTML);
}

void handleState() {
  char buf[384];
  char ssidSafe[65];
  const char* ssid = cfgSsid.length() ? cfgSsid.c_str() : NETZE[0].name;
  size_t si = 0;
  for (; ssid[si] && si < sizeof(ssidSafe) - 1; si++) {
    char c = ssid[si];
    ssidSafe[si] = (c == '"' || c == '\\') ? '_' : c;
  }
  ssidSafe[si] = 0;
  ssid = ssidSafe;
  snprintf(buf, sizeof(buf),
           "{\"ssid\":\"%s\",\"units\":\"%llu\",\"smin\":%u,\"smax\":%u,\"sart\":%u,\"quat\":%u,"
           "\"mmax\":%d,\"plus\":%d,\"minus\":%d,\"mal\":%d,\"div\":%d,\"ohne0\":%d,\"zehn\":%d}",
           ssid,
           (unsigned long long)cfgLeseMask,
           cfgSilbenMin, cfgSilbenMax, cfgSilbenArt, cfgQuatsch,
           cfgMatheMax, cfgMathePlus, cfgMatheMinus, cfgMatheMal, cfgMatheGeteilt,
           cfgMatheOhneNull, cfgMatheZehner);
  server.send(200, "application/json", buf);
}

void handleWords() {
  server.setContentLength(CONTENT_LENGTH_UNKNOWN);
  server.send(200, "text/plain; charset=utf-8", "");
  char buf[512];
  int used = 0;
  char line[48];
  for (int i = 0; i < WORT_ANZAHL; i++) {
    const Wort& w = WOERTER[i];
    int n = snprintf(line, sizeof(line), "%s", w.s[0]);
    for (uint8_t s = 1; s < w.n && n < (int)sizeof(line) - 2; s++) {
      n += snprintf(line + n, sizeof(line) - n, "-%s", w.s[s]);
    }
    if (n < (int)sizeof(line) - 1) { line[n++] = '\n'; line[n] = 0; }
    if (used + n >= (int)sizeof(buf)) {
      server.sendContent(buf, used);
      used = 0;
      yield();
    }
    memcpy(buf + used, line, n);
    used += n;
  }
  if (used) server.sendContent(buf, used);
  server.sendContent("");
}

int netzIndex = 0;
unsigned long letzterWlanVersuch = 0;
unsigned long wlanVerbundenSeit = 0;

void loadConfig() {
  prefs.begin("kito", false);
  cfgSsid = prefs.getString("ssid", "");
  cfgPass = prefs.getString("pass", "");
  prefs.end();
}

void saveConfig(const String &ssid, const String &pass) {
  prefs.begin("kito", false);
  prefs.putString("ssid", ssid);
  prefs.putString("pass", pass);
  prefs.end();
  cfgSsid = ssid;
  cfgPass = pass;
}

void handleSave() {
  String ssid = server.arg("ssid");
  String pass = server.arg("pass");
  ssid.trim();
  pass.trim();

  if (server.hasArg("units")) {
    cfgLeseMask = strtoull(server.arg("units").c_str(), nullptr, 10);
  }
  if (server.hasArg("smin")) cfgSilbenMin = (uint8_t)constrain(server.arg("smin").toInt(), 1, 4);
  if (server.hasArg("smax")) cfgSilbenMax = (uint8_t)constrain(server.arg("smax").toInt(), 1, 4);
  if (server.hasArg("sart")) cfgSilbenArt = (uint8_t)constrain(server.arg("sart").toInt(), 0, 2);
  if (server.hasArg("quat")) cfgQuatsch = (uint8_t)constrain(server.arg("quat").toInt(), 0, 3);
  if (server.hasArg("mmax")) cfgMatheMax = server.arg("mmax").toInt();
  cfgMathePlus = server.hasArg("plus");
  cfgMatheMinus = server.hasArg("minus");
  cfgMatheMal = server.hasArg("mal");
  cfgMatheGeteilt = server.hasArg("div");
  cfgMatheOhneNull = server.hasArg("ohne0");
  cfgMatheZehner = server.hasArg("zehn");
  cfgSaveLesen();
  cfgSaveMathe();

  if (ssid.length() == 0) {
    if (!haveConfig()) {
      portalStatus = "failed";
      server.send_P(200, "text/html", PORTAL_HTML);
      return;
    }
  } else {
    if (ssid.length() > 63 || pass.length() > 63) {
      portalStatus = "failed";
      server.send_P(200, "text/html", PORTAL_HTML);
      return;
    }
    if (pass.length() == 0 && cfgPass.length() > 0) pass = cfgPass;  // empty must not wipe the password
    saveConfig(ssid, pass);
  }

  setupDone = true;
  portalStatus = "saved";
  server.send_P(200, "text/html", PORTAL_OK);
}

void zeichneSetupQr(int x, int y, int scale, int quietPx) {
  const int pix = SETUP_QR_N * scale + quietPx * 2;
  gfx->fillRect(x, y, pix, pix, WEISS);
  int ox = x + quietPx;
  int oy = y + quietPx;
  for (int row = 0; row < SETUP_QR_N; row++) {
    for (int col = 0; col < SETUP_QR_N; col++) {
      int bit = row * SETUP_QR_N + col;
      uint8_t v = pgm_read_byte(&SETUP_QR_BITS[bit >> 3]);
      if (v & (uint8_t)(0x80 >> (bit & 7))) {
        gfx->fillRect(ox + col * scale, oy + row * scale, scale, scale, SCHWARZ);
      }
    }
  }
}

void drawSetupScreen() {
  gfx->fillScreen(SCHWARZ);
  gfx->setFont(NULL);
  const int scale = 6;
  const int quietPx = (172 - SETUP_QR_N * scale) / 2;
  const int qrPix = SETUP_QR_N * scale + quietPx * 2;
  zeichneSetupQr(320 - qrPix, 0, scale, quietPx);

  gfx->setTextSize(1);
  gfx->setTextColor(WEISS);
  gfx->setCursor(8, 16);
  gfx->print("1. verbinde dich");
  gfx->setCursor(8, 32);
  gfx->print("mit");
  gfx->setTextSize(2);
  gfx->setTextColor(GELB);
  gfx->setCursor(8, 48);
  gfx->print("Kito-Setup");

  gfx->setTextSize(1);
  gfx->setTextColor(WEISS);
  gfx->setCursor(8, 90);
  gfx->print("2. scanne");
  gfx->setTextSize(2);
  gfx->setTextColor(GELB);
  gfx->setCursor(8, 108);
  gfx->print("QR-Code");

  const char* st = (strcmp(portalStatus, "saved") == 0) ? "gespeichert..." :
                   (strcmp(portalStatus, "failed") == 0) ? "nochmal versuchen" : "warte aufs Handy";
  gfx->setTextSize(1);
  gfx->setTextColor(BLAU);
  gfx->setCursor(8, 150);
  gfx->print(st);
}

bool runSetupPortal() {
  setupDone = false;
  portalStatus = "waiting";
  WiFi.setAutoReconnect(false);
  WiFi.disconnect(true, false);
  delay(150);
  WiFi.mode(WIFI_AP);
  WiFi.softAP("Kito-Setup");
  delay(300);
  dnsServer.start(53, "*", WiFi.softAPIP());
  server.on("/", handleRoot);
  server.on("/save", HTTP_POST, handleSave);
  server.on("/api/state", handleState);
  server.on("/api/words", handleWords);
  server.onNotFound(handleNotFound);
  server.begin();
  Serial.println("Setup-AP \"Kito-Setup\" up, serving http://192.168.4.1");
  logMem("setup");

  const char* lastDrawnStatus = "";
  unsigned long start = millis();
  unsigned long exitPress = 0;
  bool exitDown = false;
  drawSetupScreen();
  gfx->flush();
  while (!setupDone && millis() - start < 300000) {
    dnsServer.processNextRequest();
    server.handleClient();
    bool down = digitalRead(BOOT_BTN) == LOW;
    if (down && !exitDown) { exitDown = true; exitPress = millis(); }
    if (!down) exitDown = false;
    if (exitDown && millis() - exitPress >= SETUP_EXIT_MS) {
      Serial.println("Setup: per Tastendruck beendet");
      while (digitalRead(BOOT_BTN) == LOW) { delay(10); yield(); }
      break;
    }
    if (strcmp(portalStatus, lastDrawnStatus) != 0) {
      lastDrawnStatus = portalStatus;
      drawSetupScreen();
      gfx->flush();
    }
    delay(20);
    yield();
  }
  if (setupDone) {
    drawSetupScreen();
    gfx->flush();
    unsigned long flushStart = millis();
    while (millis() - flushStart < 800) {
      dnsServer.processNextRequest();
      server.handleClient();
      delay(10);
    }
  }
  dnsServer.stop();
  server.stop();
  WiFi.softAPdisconnect(true);
  WiFi.mode(WIFI_OFF);
  delay(250);
  WiFi.mode(WIFI_STA);
  delay(150);
  WiFi.setAutoReconnect(true);
  return setupDone;
}

void wlanAbschaltenWennBereit() {
  if (wlanAbgeschaltet || !wetterOk) return;
  struct tm ti;
  if (!zeitBekannt(ti)) return;
  WiFi.disconnect(true, false);   // eraseap = false: NVS-WLAN bleibt erhalten
  WiFi.mode(WIFI_OFF);
  wlanAbgeschaltet = true;
  Serial.println("WLAN: Zeit + Wetter geladen -> WIFI_OFF");
}

void wlanVersuch() {
  if (wlanAbgeschaltet) return;
  String name, pass;
  if (haveConfig()) {
    name = cfgSsid;
    pass = cfgPass;
  } else {
    const Netz &n = NETZE[netzIndex];
    name = n.name;
    pass = n.passwort;
    netzIndex = (netzIndex + 1) % NETZ_ANZAHL;
  }
  Serial.printf("Versuche WLAN \"%s\"\n", name.c_str());
  WiFi.setAutoReconnect(false);
  WiFi.disconnect(false, false);
  delay(200);
  if (WiFi.getMode() != WIFI_STA) {
    WiFi.mode(WIFI_STA);
    delay(150);
  }
  WiFi.setAutoReconnect(true);
  WiFi.begin(name.c_str(), pass.c_str());
  letzterWlanVersuch = millis();
}

void wlanEreignis(arduino_event_id_t e, arduino_event_info_t info) {
  if (e == ARDUINO_EVENT_WIFI_STA_GOT_IP) {
    wlanVerbundenSeit = millis();
    Serial.printf("WLAN verbunden mit \"%s\", IP %s\n", WiFi.SSID().c_str(), WiFi.localIP().toString().c_str());
  }
  if (e == ARDUINO_EVENT_WIFI_STA_DISCONNECTED) {
    wlanVerbundenSeit = 0;
    Serial.printf("WLAN getrennt, Grund %d\n", info.wifi_sta_disconnected.reason);
  }
}

// ---------- Start ----------
void setup() {
  Serial.begin(115200);
  pinMode(BOOT_BTN, INPUT_PULLUP);
  pinMode(SD_CS, OUTPUT);
  digitalWrite(SD_CS, HIGH);                     // SD-Karte vom SPI-Bus fernhalten
  pinMode(LCD_BL, OUTPUT);
  analogWrite(LCD_BL, 90);
  if (!gfx->begin()) Serial.println("Display-Fehler");
  gfx->setTextWrap(false);
  rgbLedWrite(RGB_LED, 0, 0, 0);
  gif.begin(GIF_PALETTE_RGB565_LE);
  starteKito("startup");

  loadConfig();
  cfgLoad();
  passendeWoerter = cfgZaehleWoerter();
  logMem("boot");
  WiFi.onEvent(wlanEreignis);
  WiFi.mode(WIFI_STA);
  int n = WiFi.scanNetworks();
  for (int i = 0; i < n; i++)
    Serial.printf("SCAN: %-24s Kanal %2d  %4d dBm\n", WiFi.SSID(i).c_str(), WiFi.channel(i), WiFi.RSSI(i));
  WiFi.scanDelete();

  if (!haveConfig()) {
    Serial.println("No WLAN config -> Setup-Portal (open http://192.168.4.1 on your phone)");
    runSetupPortal();
    starteKito("startup");                 // clean framebuffer after the setup screen
  }

  WiFi.mode(WIFI_STA);
  wlanVersuch();
  configTzTime("CET-1CEST,M3.5.0,M10.5.0/3", "pool.ntp.org", "time.google.com");
}

bool btnStable = HIGH;
bool btnLastRaw = HIGH;
unsigned long btnLastChange = 0;
unsigned long btnPressStart = 0;
bool btnLongHandled = false;

void loop() {
  unsigned long jetzt = millis();

  bool raw = digitalRead(BOOT_BTN);
  if (raw != btnLastRaw) {
    btnLastRaw = raw;
    btnLastChange = jetzt;
  }
  unsigned long entprellMs = (seite == KATZENSPIEL) ? 15 : DEBOUNCE_MS;
  if (jetzt - btnLastChange >= entprellMs && raw != btnStable) {
    btnStable = raw;
    if (btnStable == LOW) {
      btnPressStart = jetzt;
      btnLongHandled = false;
      if (seite == KATZENSPIEL) {
        if (istNacht()) { nachtWach = true; nachtWachSeit = jetzt; }
        katzePressDown(jetzt);
        seiteSeit = jetzt;
      }
    } else if (!btnLongHandled) {
      if (seite == KATZENSPIEL) {
        if (istNacht()) { nachtWach = true; nachtWachSeit = jetzt; }
        katzePressRelease(jetzt);
        seiteSeit = jetzt;
        seiteDirty = true;
      } else if (seite == LESESPIEL) {
        if (istNacht()) { nachtWach = true; nachtWachSeit = jetzt; }
        if (lesespielCheer) {
          lesespielCheer = false;
          seiteSeit = jetzt;
          seiteDirty = true;
        } else {
          woerterGelesen++;
          naechstesWort();
          seiteSeit = jetzt;
          if (woerterGelesen % 5 == 0) {
            starteRegenbogen();
            starteKito(naechsterCheer());
            lesespielCheer = true;
          } else {
            seiteDirty = true;
          }
        }
      } else if (seite == MATHESPIEL) {
        if (istNacht()) { nachtWach = true; nachtWachSeit = jetzt; }
        if (lesespielCheer) {
          lesespielCheer = false;
          seiteSeit = jetzt;
          seiteDirty = true;
        } else if (!matheAufgedeckt) {
          matheAufgedeckt = true;
          seiteSeit = jetzt;
          seiteDirty = true;
        } else {
          matheGeloest++;
          naechsteMatheAufgabe();
          seiteSeit = jetzt;
          if (matheGeloest % 5 == 0) {
            starteRegenbogen();
            starteKito(naechsterCheer());
            lesespielCheer = true;
          } else {
            seiteDirty = true;
          }
        }
      } else if (seite == SPIEL_AUSWAHL) {
        if (istNacht()) { nachtWach = true; nachtWachSeit = jetzt; }
        spielWahl = (spielWahl + 1) % 3;
        seiteSeit = jetzt;
        seiteDirty = true;
      } else if (seite == AUGEN && istSchlafend()) {
        nachtWach = true;
        nachtWachSeit = jetzt;
        seiteSeit = jetzt;
        starteKito("startup");
        Serial.println("Kito aufgeweckt!");
      } else if (seite == ZAHNPUTZ) {
        if (istNacht()) { nachtWach = true; nachtWachSeit = jetzt; }
        seiteWechseln(AUGEN);
      } else {
        if (istNacht()) { nachtWach = true; nachtWachSeit = jetzt; }
        if (seite == AUGEN)      seiteWechseln(PLAN);
        else if (seite == PLAN)  seiteWechseln(WETTER);
        else if (seite == WETTER) seiteWechseln(ZAHNPUTZ);
        else                     seiteWechseln(AUGEN);
      }
    }
  }
  unsigned long langSchwelle = (seite == KATZENSPIEL) ? KATZE_EXIT_PRESS_MS : LONG_PRESS_MS;
  if (btnStable == LOW && !btnLongHandled && jetzt - btnPressStart >= langSchwelle) {
    btnLongHandled = true;
    if (seite == AUGEN && istSchlafend()) {
      nachtWach = true;
      nachtWachSeit = jetzt;
      seiteSeit = jetzt;
      starteKito("startup");
      Serial.println("Kito aufgeweckt!");
    } else {
      if (istNacht()) { nachtWach = true; nachtWachSeit = jetzt; }
      if (seite == LESESPIEL || seite == MATHESPIEL || seite == KATZENSPIEL) seiteWechseln(AUGEN);
      else if (seite == SPIEL_AUSWAHL) {
        if (spielWahl == 1)      seiteWechseln(MATHESPIEL);
        else if (spielWahl == 2) seiteWechseln(KATZENSPIEL);
        else                     seiteWechseln(LESESPIEL);
      }
      else                                          seiteWechseln(SPIEL_AUSWAHL);
    }
  }

  static bool setupHoldFired = false;
  static bool setupHintShown = false;
  if (btnStable == HIGH) setupHoldFired = false;
  if (btnStable == LOW && !setupHoldFired && jetzt - btnPressStart >= SETUP_HOLD_MS) {
    setupHoldFired = true;
    btnLongHandled = true;
    wlanAbgeschaltet = false;
    wetterOk = false;
    letzteAbfrage = 0;
    requestSetup = true;
    Serial.println("Setup: 15s Hold");
  }

  if (!istNacht()) {
    nachtWach = false;
  } else if (nachtWach && seite == AUGEN && jetzt - nachtWachSeit >= NACHT_WACH_MS) {
    nachtWach = false;
  }

  if ((seite == PLAN || seite == WETTER) && jetzt - seiteSeit > PLAN_TIMEOUT_MS) {
    seiteWechseln(AUGEN);
  }
  if (seite == ZAHNPUTZ) {
    zahnTickState(jetzt);
    if (zahnPhase == ZAHN_FERTIG && !zahnCheerLaeuft) {
      zahnCheerLaeuft = true;
      starteRegenbogen();
      starteKito(naechsterCheer());
    }
  }
  if ((seite == LESESPIEL || seite == MATHESPIEL || seite == KATZENSPIEL) &&
      jetzt - seiteSeit > WOERTER_TIMEOUT_MS) {
    seiteWechseln(AUGEN);
  }
  if (seite == SPIEL_AUSWAHL && jetzt - seiteSeit > AUSWAHL_TIMEOUT_MS) {
    seiteWechseln(AUGEN);
  }

  if (requestSetup) {
    requestSetup = false;
    edgeProgressInvalidate();
    drawEdgeProgress(1.0f, rgb(80, 190, 255), false);
    gfx->flush();
    wlanAbgeschaltet = false;
    runSetupPortal();
    WiFi.mode(WIFI_STA);
    wlanVersuch();
    seiteWechseln(AUGEN);
    starteKito(KITO_IDLE);
    seiteDirty = true;
    logMem("after-setup");
  }

  if (!wlanAbgeschaltet) {
    if (WiFi.status() != WL_CONNECTED && jetzt - letzterWlanVersuch > 20000) wlanVersuch();

    unsigned long intervall = wetterOk ? 15UL * 60 * 1000 : 60UL * 1000;
    if (WiFi.status() == WL_CONNECTED && wlanVerbundenSeit != 0 &&
        jetzt - wlanVerbundenSeit >= 2500 &&
        (letzteAbfrage == 0 || jetzt - letzteAbfrage > intervall)) {
      letzteAbfrage = jetzt;
      holeWetter();
      if (seite == WETTER) seiteDirty = true;
    }

    wlanAbschaltenWennBereit();
    if (wlanAbgeschaltet) {
      logMem("wifi-off");
    }
  }

  static int helligkeit = -1;
  int soll = (istSchlafend() && seite == AUGEN) ? 12 : 90;
  if (seite == ZAHNPUTZ) soll = 90;
  if (soll != helligkeit) { helligkeit = soll; analogWrite(LCD_BL, soll); }

  regenbogenTick(jetzt);
  serialTick(jetzt);

  setupHoldAktiv = btnStable == LOW && jetzt - btnPressStart >= SETUP_HINT_MS;
  bool neu = false;
  switch (seite) {
    case AUGEN:   neu = kitoTick(); break;
    case PLAN:
      if (seiteDirty) { zeichneStundenplan(); seiteDirty = false; neu = true; }
      break;
    case WETTER:
      neu = wetterTick(jetzt);
      wetterLedTick(jetzt);
      break;
    case ZAHNPUTZ:
      zahnTickState(jetzt);
      if (zahnCheerLaeuft) {
        if (kitoOffen && !zeitVor(jetzt, naechsterFrame)) {
          int pause = 50;
          int mehr = gif.playFrame(false, &pause);
          naechsterFrame = jetzt + max(pause, 15);
          neu = true;
          if (mehr == 0) {
            zahnCheerLaeuft = false;
            seiteWechseln(AUGEN);
          }
        }
      } else {
        neu = zahnZeichnen(jetzt);
      }
      break;
    case LESESPIEL:
    case MATHESPIEL:
      if (lesespielCheer) {
        if (kitoOffen && !zeitVor(jetzt, naechsterFrame)) {
          int pause = 50;
          int mehr = gif.playFrame(false, &pause);
          naechsterFrame = jetzt + max(pause, 15);
          neu = true;
          if (mehr == 0) {
            lesespielCheer = false;
            seiteDirty = true;
            seiteSeit = jetzt;
          } else if (!setupHoldAktiv) {
            zeichneLeseBalken(jetzt, true);
          }
        }
      } else if (seiteDirty) {
        if (seite == LESESPIEL) zeichneWort();
        else                    zeichneMathe();
        seiteDirty = false;
        neu = true;
      } else if (zeichneLeseBalken(jetzt, false)) {
        neu = true;
      }
      break;
    case SPIEL_AUSWAHL:
      if (seiteDirty) {
        zeichneSpielAuswahl();
        seiteDirty = false;
        neu = true;
      }
      break;
    case KATZENSPIEL:
      neu = katzeTick(jetzt);
      katzeLedTick(jetzt);
      break;
  }
  if (setupHoldAktiv) {
    if (neu) {
      edgeProgressInvalidate();
      setupHintShown = false;
    }
    unsigned long held = jetzt - btnPressStart;
    int rest = (int)((SETUP_HOLD_MS - held + 999) / 1000);
    if (rest < 0) rest = 0;
    float fill = (float)held / (float)SETUP_HOLD_MS;
    if (fill > 1) fill = 1;
    static int hintRest = -1;
    static int hintStep = -1;
    int step = edgeSteps(fill);
    if (!setupHintShown) edgeProgressInvalidate();
    if (!setupHintShown || rest != hintRest) {
      gfx->fillRoundRect(40, 58, 240, 56, 12, rgb(12, 18, 28));
      gfx->drawRoundRect(40, 58, 240, 56, 12, rgb(255, 196, 70));
      gfx->setFont(NULL);
      gfx->setTextSize(1);
      gfx->setTextColor(WEISS);
      gfx->setCursor(52, 78);
      gfx->print("Setup");
      char sec[8];
      snprintf(sec, sizeof(sec), "%d s", rest);
      gfx->setCursor(230, 78);
      gfx->print(sec);
      hintRest = rest;
      setupHintShown = true;
      neu = true;
    }
    if (drawEdgeProgress(fill, rgb(80, 190, 255), false)) neu = true;
    hintStep = step;
    (void)hintStep;
  } else if (setupHintShown) {
    setupHintShown = false;
    edgeProgressInvalidate();
    seiteDirty = true;
    if (seite == ZAHNPUTZ && !zahnCheerLaeuft) zahnSzeneDa = false;
    if (seite == AUGEN) starteKito(kitoName[0] ? kitoName : KITO_IDLE);
    neu = true;
  }

  if (neu) gfx->flush();
  delay((seite == AUGEN || lesespielCheer || seite == WETTER || seite == KATZENSPIEL || seite == ZAHNPUTZ) ? 5 : 20);
}
