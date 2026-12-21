#pragma once
#include <stdint.h>

// ================== MATHE-EINSTELLUNGEN ==================
constexpr int  MATHE_MAX             = 10;    // Zahlenraum (Ergebnis & Operanden <= MATHE_MAX)
constexpr bool MATHE_PLUS            = true;  // +
constexpr bool MATHE_MINUS           = true;  // -
constexpr bool MATHE_MAL             = false; // ·
constexpr bool MATHE_GETEILT         = false; // :
constexpr bool MATHE_OHNE_NULL       = true;  // keine 0 als Operand (z.B. kein 5+0 oder 4-0)
constexpr bool MATHE_ZEHNERUEBERGANG = true;  // fuer spaeter (Zahlenraum 20): false verbietet Zehneruebergang

enum MatheOp : uint8_t {
  MATHE_OP_PLUS    = 0,
  MATHE_OP_MINUS   = 1,
  MATHE_OP_MAL     = 2,
  MATHE_OP_GETEILT = 3
};

struct MatheAufgabe {
  uint8_t a;
  uint8_t b;
  uint8_t op;
  uint8_t ergebnis;
};

constexpr int MATHE_DECK_MAX = 128;

extern uint32_t zufall32();

inline int matheMinVal() {
  return MATHE_OHNE_NULL ? 1 : 0;
}

inline bool matheOhneZehnerregel() {
  return !MATHE_ZEHNERUEBERGANG && MATHE_MAX > 10;
}

inline uint8_t matheRechne(uint8_t a, uint8_t b, uint8_t op) {
  switch (op) {
    case MATHE_OP_PLUS:    return (uint8_t)(a + b);
    case MATHE_OP_MINUS:   return (uint8_t)(a - b);
    case MATHE_OP_MAL:     return (uint8_t)(a * b);
    default:               return b ? (uint8_t)(a / b) : 0;
  }
}

inline bool matheGueltig(int a, int b, uint8_t op) {
  if (MATHE_MAX < 1 || a < 0 || b < 0 || a > 255 || b > 255) return false;
  const int minVal = matheMinVal();

  if (op == MATHE_OP_PLUS) {
    if (!MATHE_PLUS) return false;
    if (a < minVal || b < minVal) return false;
    if (a + b > MATHE_MAX) return false;
    // Deutsche 1.-Klasse-Regel: kein Zehneruebergang, z.B. 8+5 verboten.
    if (matheOhneZehnerregel() && (a / 10) != ((a + b) / 10)) return false;
    return true;
  }

  if (op == MATHE_OP_MINUS) {
    if (!MATHE_MINUS) return false;
    if (a > MATHE_MAX || a < b) return false;          // nie negativ
    if (b < minVal) return false;
    if (MATHE_OHNE_NULL && (a < 1 || b < 1)) return false;
    if (matheOhneZehnerregel() && (a % 10) < (b % 10)) return false;
    return true;
  }

  if (op == MATHE_OP_MAL) {
    if (!MATHE_MAL) return false;
    if (a < 1 || b < 1) return false;
    if (a * b > MATHE_MAX) return false;
    return true;
  }

  if (op == MATHE_OP_GETEILT) {
    if (!MATHE_GETEILT) return false;
    if (b < 1) return false;
    if (a > MATHE_MAX || a < b) return false;
    if (a % b != 0) return false;
    if ((a / b) < 1) return false;
    return true;
  }

  return false;
}

inline bool matheGleich(const MatheAufgabe &x, const MatheAufgabe &y) {
  return x.a == y.a && x.b == y.b && x.op == y.op;
}

inline bool matheSpiegel(const MatheAufgabe &x, const MatheAufgabe &y) {
  if (x.op != y.op) return false;
  if (x.op != MATHE_OP_PLUS && x.op != MATHE_OP_MAL) return false;
  if (x.a == x.b) return false;
  return x.a == y.b && x.b == y.a;
}

inline bool matheAehnlich(const MatheAufgabe &x, const MatheAufgabe &y) {
  return matheGleich(x, y) || matheSpiegel(x, y);
}

inline void matheMerke(MatheAufgabe *deck, int &len, int &gesehen, int maxN,
                       uint8_t a, uint8_t b, uint8_t op) {
  MatheAufgabe t;
  t.a = (uint8_t)a;
  t.b = (uint8_t)b;
  t.op = op;
  t.ergebnis = matheRechne(t.a, t.b, op);
  gesehen++;
  if (len < maxN) {
    deck[len++] = t;
    return;
  }
  // Reservoir Sampling (Algorithmus R), falls mehr als maxN Aufgaben existieren.
  int j = (int)(zufall32() % (uint32_t)gesehen);
  if (j < maxN) deck[j] = t;
}

inline int matheBaueDeck(MatheAufgabe *deck, int maxN) {
  int len = 0;
  int gesehen = 0;
  const int minVal = matheMinVal();
  const int maxV = MATHE_MAX < 0 ? 0 : (MATHE_MAX > 255 ? 255 : MATHE_MAX);

  if (MATHE_PLUS) {
    for (int a = minVal; a <= maxV; a++) {
      for (int b = minVal; b <= maxV; b++) {
        if (matheGueltig(a, b, MATHE_OP_PLUS))
          matheMerke(deck, len, gesehen, maxN, (uint8_t)a, (uint8_t)b, MATHE_OP_PLUS);
      }
    }
  }

  if (MATHE_MINUS) {
    for (int a = 0; a <= maxV; a++) {
      for (int b = minVal; b <= a; b++) {
        if (matheGueltig(a, b, MATHE_OP_MINUS))
          matheMerke(deck, len, gesehen, maxN, (uint8_t)a, (uint8_t)b, MATHE_OP_MINUS);
      }
    }
  }

  if (MATHE_MAL) {
    for (int a = 1; a <= maxV; a++) {
      for (int b = 1; b <= maxV; b++) {
        if (matheGueltig(a, b, MATHE_OP_MAL))
          matheMerke(deck, len, gesehen, maxN, (uint8_t)a, (uint8_t)b, MATHE_OP_MAL);
      }
    }
  }

  if (MATHE_GETEILT) {
    for (int b = 1; b <= maxV; b++) {
      for (int q = 1; q <= maxV; q++) {
        int a = b * q;
        if (a > maxV) break;
        if (matheGueltig(a, b, MATHE_OP_GETEILT))
          matheMerke(deck, len, gesehen, maxN, (uint8_t)a, (uint8_t)b, MATHE_OP_GETEILT);
      }
    }
  }

  if (len == 0) {
    // Sichere Mini-Aufgabe, falls alle Operatoren aus sind.
    deck[0] = {1, 1, MATHE_OP_PLUS, 2};
    len = 1;
  }
  return len;
}

inline void matheMischeDeck(MatheAufgabe *deck, int n) {
  for (int i = n - 1; i > 0; i--) {
    int k = (int)(zufall32() % (uint32_t)(i + 1));
    MatheAufgabe tmp = deck[i];
    deck[i] = deck[k];
    deck[k] = tmp;
  }
}

inline void matheVermeideSpiegel(MatheAufgabe *deck, int n, int start,
                                 const MatheAufgabe *vorher) {
  if (n <= 1) return;
  for (int i = start; i < n; i++) {
    const MatheAufgabe *ref = (i == 0) ? vorher : &deck[i - 1];
    if (!ref || !matheAehnlich(deck[i], *ref)) continue;
    for (int j = i + 1; j < n; j++) {
      if (matheAehnlich(deck[j], *ref)) continue;
      if (i + 1 < n && matheAehnlich(deck[j], deck[i + 1])) continue;
      MatheAufgabe tmp = deck[i];
      deck[i] = deck[j];
      deck[j] = tmp;
      break;
    }
  }
}
