#pragma once
#include <Arduino.h>
#include <Arduino_GFX_Library.h>
#include <math.h>

// Shared perimeter timer for the 320x172 landscape canvas.
// The ST7789 panel is 172x320 native. LBS147TC-IF15 rounds the glass
// with R2.30 mm. At 0.1011 mm/px that is 23 px. Straight edges sit
// close to the panel edge; the corner arc stays concentric with the
// glass, centerline radius 19, stroke thickness 2, outer radius 21.

extern Arduino_Canvas *gfx;

static const int EDGE_N = 900;
static const int EDGE_THICK = 2;
static const int EDGE_R = 19;
static const int EDGE_CX_L = 4;
static const int EDGE_CX_R = 316;
static const int EDGE_CY_T = 4;
static const int EDGE_CY_B = 168;
// Innermost bar pixels, then 8 px clear margin for reading and math.
static const int EDGE_INNER_L = EDGE_CX_L + EDGE_THICK;
static const int EDGE_INNER_R = EDGE_CX_R - EDGE_THICK;
static const int LESE_SAFE_L = EDGE_INNER_L + 9;
static const int LESE_SAFE_R = EDGE_INNER_R - 9;
static int edgeFrom = -1;
static int edgeTo = -1;
static uint16_t edgeCol = 0;
static bool edgeDirty = true;

inline void edgeProgressInvalidate() { edgeDirty = true; }

static uint16_t edgeTrackCol() { return rgb(28, 34, 46); }

static const float EDGE_ARC = 3.14159265f * 19.0f / 2.0f;
static const float EDGE_TOP_R = 136.0f;   // top center -> right corner
static const float EDGE_SIDE = 125.0f;
static const float EDGE_BOTTOM = 273.0f;
static const float EDGE_TOP_L = 137.0f;
static const float EDGE_LEN =
    EDGE_TOP_R + EDGE_ARC + EDGE_SIDE + EDGE_ARC + EDGE_BOTTOM +
    EDGE_ARC + EDGE_SIDE + EDGE_ARC + EDGE_TOP_L;

static void edgePoint(float d, int &x, int &y) {
  if (d < 0) d = 0;
  if (d > EDGE_LEN) d = EDGE_LEN;
  auto arc = [&](float cx, float cy, float a0, float sweep, float u) {
    float a = a0 + sweep * u;
    x = (int)lroundf(cx + cosf(a) * (float)EDGE_R);
    y = (int)lroundf(cy + sinf(a) * (float)EDGE_R);
  };
  if (d < EDGE_TOP_R) {
    x = (int)lroundf(160.0f + d);
    y = EDGE_CY_T;
    return;
  }
  d -= EDGE_TOP_R;
  if (d < EDGE_ARC) { arc(296, 23, -1.5707963f, 1.5707963f, d / EDGE_ARC); return; }
  d -= EDGE_ARC;
  if (d < EDGE_SIDE) {
    x = EDGE_CX_R;
    y = (int)lroundf(23.0f + d);
    return;
  }
  d -= EDGE_SIDE;
  if (d < EDGE_ARC) { arc(296, 148, 0.0f, 1.5707963f, d / EDGE_ARC); return; }
  d -= EDGE_ARC;
  if (d < EDGE_BOTTOM) {
    x = (int)lroundf(296.0f - d);
    y = EDGE_CY_B;
    return;
  }
  d -= EDGE_BOTTOM;
  if (d < EDGE_ARC) { arc(23, 148, 1.5707963f, 1.5707963f, d / EDGE_ARC); return; }
  d -= EDGE_ARC;
  if (d < EDGE_SIDE) {
    x = EDGE_CX_L;
    y = (int)lroundf(148.0f - d);
    return;
  }
  d -= EDGE_SIDE;
  if (d < EDGE_ARC) { arc(23, 23, 3.14159265f, 1.5707963f, d / EDGE_ARC); return; }
  d -= EDGE_ARC;
  x = (int)lroundf(23.0f + d);
  y = EDGE_CY_T;
}

static int edgeSteps(float fraction) {
  if (fraction >= 1.0f) return EDGE_N;
  if (fraction <= 0.0f) return 0;
  int n = (int)lroundf(fraction * (float)EDGE_N);
  if (n < 0) n = 0;
  if (n > EDGE_N) n = EDGE_N;
  return n;
}

static void edgeDot(int i, uint16_t col) {
  float d = (i + 0.5f) * EDGE_LEN / (float)EDGE_N;
  int x, y;
  edgePoint(d, x, y);
  gfx->fillCircle(x, y, EDGE_THICK, col);
}

// fraction is the colored share, 0..1. shrink=false grows clockwise from
// the top center (10-minute bar, setup hold). shrink=true keeps the
// remaining share and opens a gap clockwise from the top (countdown).
// 0 and 1 hit the empty and full path exactly.
inline bool drawEdgeProgress(float fraction, uint16_t color, bool shrink) {
  int n = edgeSteps(fraction);
  int from = shrink ? (EDGE_N - n) : 0;
  int to = shrink ? EDGE_N : n;
  bool colorChanged = color != edgeCol;
  if (!edgeDirty && from == edgeFrom && to == edgeTo && !colorChanged) return false;

  uint16_t track = edgeTrackCol();
  if (edgeDirty || edgeFrom < 0 || colorChanged) {
    for (int i = 0; i < EDGE_N; i++) {
      bool on = i >= from && i < to;
      edgeDot(i, on ? color : track);
    }
  } else {
    // Only the samples whose on/off state changed, plus a little overlap.
    int lo = EDGE_N;
    int hi = 0;
    if (from != edgeFrom) {
      int a = from < edgeFrom ? from : edgeFrom;
      int b = from > edgeFrom ? from : edgeFrom;
      if (a < lo) lo = a;
      if (b > hi) hi = b;
    }
    if (to != edgeTo) {
      int a = to < edgeTo ? to : edgeTo;
      int b = to > edgeTo ? to : edgeTo;
      if (a < lo) lo = a;
      if (b > hi) hi = b;
    }
    lo -= 2;
    hi += 2;
    if (lo < 0) lo = 0;
    if (hi > EDGE_N) hi = EDGE_N;
    for (int i = lo; i < hi; i++) {
      bool on = i >= from && i < to;
      edgeDot(i, on ? color : track);
    }
  }
  edgeFrom = from;
  edgeTo = to;
  edgeCol = color;
  edgeDirty = false;
  return true;
}
