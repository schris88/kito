#pragma once
#include <Arduino_GFX_Library.h>

// Reading font plus the syllable-arc geometry that belongs to that size.
// Kept in a header so Arduino auto-prototypes can see the type.
struct LeseFont {
  const GFXfont* font;
  int capH;
  int sylGap;
  int arcGap;
  int arcDepth;
  int arcRadius;
};
