#pragma once
#include <stdint.h>

/*
  Lesespiel-Wortschatz (2- und 3-silbige deutsche Woerter, max. 6 Buchstaben)
  Erlaubte Buchstaben: O I U A E M L S W R
  Keine Umlaute, keine weiteren Konsonanten, keine Diphthonge (ei, eu, au, ie, ai).

  Neue Woerter hinzufuegen:
  - 2 Silben: { {"Sil", "be", nullptr}, 2 },
  - 3 Silben: { {"Sil", "be", "n"},     3 },
*/

struct Wort {
  const char* s[3];
  uint8_t n;   // 2 oder 3 Silben
};

const Wort WOERTER[] = {
  // 2 Silben (58 Woerter)
  { {"Ma", "ma", nullptr},    2 },
  { {"O", "ma", nullptr},     2 },
  { {"La", "ma", nullptr},    2 },
  { {"E", "sel", nullptr},    2 },
  { {"E", "mu", nullptr},     2 },
  { {"A", "ra", nullptr},     2 },
  { {"Wa", "le", nullptr},    2 },
  { {"Am", "sel", nullptr},   2 },
  { {"Ro", "se", nullptr},    2 },
  { {"Was", "ser", nullptr},  2 },
  { {"Mes", "ser", nullptr},  2 },
  { {"Ses", "sel", nullptr},  2 },
  { {"Rol", "ler", nullptr},  2 },
  { {"Mur", "mel", nullptr},  2 },
  { {"Sem", "mel", nullptr},  2 },
  { {"Li", "mo", nullptr},    2 },
  { {"Som", "mer", nullptr},  2 },
  { {"Wol", "le", nullptr},   2 },
  { {"Wel", "le", nullptr},   2 },
  { {"Ras", "sel", nullptr},  2 },
  { {"A", "lar", nullptr},    2 },
  { {"Ma", "ler", nullptr},   2 },
  { {"Le", "ser", nullptr},   2 },
  { {"La", "ser", nullptr},   2 },
  { {"Rol", "le", nullptr},   2 },
  { {"Ar", "me", nullptr},    2 },
  { {"Ro", "sa", nullptr},    2 },
  { {"Li", "la", nullptr},    2 },
  { {"Rum", "mel", nullptr},  2 },
  { {"Se", "sam", nullptr},   2 },
  { {"So", "lo", nullptr},    2 },
  { {"So", "lar", nullptr},   2 },
  { {"Mar", "mor", nullptr},  2 },
  { {"im", "mer", nullptr},   2 },
  { {"al", "le", nullptr},    2 },
  { {"al", "les", nullptr},   2 },
  { {"Si", "lo", nullptr},    2 },
  { {"Sa", "me", nullptr},    2 },
  { {"Ul", "me", nullptr},    2 },
  { {"Er", "le", nullptr},    2 },
  { {"Le", "o", nullptr},     2 },
  { {"Li", "sa", nullptr},    2 },
  { {"Mi", "mi", nullptr},    2 },
  { {"E", "mil", nullptr},    2 },

  // Silben-Practik (simple CV+CV, max 3 chars per Silbe)
  { {"La", "le", nullptr},    2 },
  { {"Mu", "ma", nullptr},    2 },
  { {"Wa", "ma", nullptr},    2 },
  { {"Lu", "ma", nullptr},    2 },
  { {"Mo", "la", nullptr},    2 },
  { {"Su", "ma", nullptr},    2 },
  { {"Wu", "ma", nullptr},    2 },
  { {"Ru", "ma", nullptr},    2 },
  { {"Mi", "la", nullptr},    2 },
  { {"Li", "su", nullptr},    2 },
  { {"So", "mu", nullptr},    2 },
  { {"Wo", "mu", nullptr},    2 },
  { {"Ro", "mu", nullptr},    2 },
  { {"Ma", "su", nullptr},    2 },

  // 3 Silben (16 Woerter)
  { {"Sa", "la", "mi"},       3 },
  { {"Ur", "o", "ma"},        3 },
  { {"O", "a", "se"},         3 },
  { {"Mi", "mo", "se"},       3 },
  { {"A", "ro", "ma"},        3 },
  { {"A", "lo", "e"},         3 },
  { {"Ma", "ri", "o"},        3 },
  { {"E", "li", "sa"},        3 },
  { {"E", "li", "as"},        3 },
  { {"Lu", "i", "sa"},        3 },
  { {"Lu", "i", "se"},        3 },
  { {"Sa", "mu", "el"},       3 },
  { {"Ma", "ri", "a"},        3 },
  { {"Mi", "ri", "am"},       3 },
  { {"Sa", "mi", "ra"},       3 },
  { {"Ro", "me", "o"},        3 },
};

const int WORT_ANZAHL = sizeof(WOERTER) / sizeof(WOERTER[0]);
