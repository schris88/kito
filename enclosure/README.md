# Luna-C6 — Katzengehäuse für Waveshare ESP32-C6-LCD-1.47

Alles Gehäuse liegt in diesem Ordner unter dem Kito-Repo. Firmware gehört nach oben nach `kito/`, nicht hierher.

## Varianten

| | mit 90°-USB-C-Adapter | ohne Adapter (USB-C direkt) |
| --- | --- | --- |
| **nur Katze** | [`out/`](out/) — `build_cat_enclosure.py` | [`out_no_adapter/`](out_no_adapter/) — `build_cat_enclosure_no_adapter.py` |
| **+ Kissen-Sockel** | optional in [`out/`](out/) — `build_cat_pillow.py` (Strom per kurzem USB-C-Pigtail) | gleich, Pigtail direkt in die Katze |

3D-Vorschau: [`stl_viewer.html`](stl_viewer.html) im Browser öffnen.

---

Kompaktes, einfarbig druckbares FDM-Katzengehäuse (gekürzte Bauform ohne Schrauben, Rückdeckel zum Aufkleben) mit seitlicher **90°-USB-C-Aussparung nach hinten**, bei dem das 1,47"-Display die Augen bildet und ein Druck auf das linke Katzenohr mechanisch den onboard `BOOT`-Taster (`GPIO9`) betätigt.

- **Ziel-Board:** Waveshare `ESP32-C6-LCD-1.47` ([Amazon.de `B0DHTMYTCY`](https://www.amazon.de/dp/B0DHTMYTCY), Non-Touch 1,47" 172×320 ST7789, ohne verlötete Stiftleisten)
- **Abmessungen:** ca. `58,1 × 36,3 × 59,6 mm` (8,5 mm kürzer als v2)
- **90°-USB-C-Adapter:** Passend für den Hama 90° Male-to-Female USB-C-Adapter (`21,2 × 12,7 × 6,7 mm`, Steckerlänge `6,8 mm`, `4,3 mm` vorderer Überstand) mit Kabelabgang **nach hinten** (`14,8 mm` Aussparungshöhe; vorderer Spielraum bis `Y = -12,00 mm`; Boden der Wangentasche bei `X = -20,80 mm` und inneres Langloch `14,0 × 8,8 mm`)
- **CAD-Quelle:** [`build_cat_enclosure.py`](build_cat_enclosure.py) (Build123d / OpenCASCADE, alle Maße relativ zu den offiziellen STEP-/PDF-Daten unter `reference/`)

---

## Enthaltene Druck- und CAD-Dateien (`out/`)

- [`out/cat_body_front.stl`](out/cat_body_front.stl) — Kürzeres Hauptgehäuse (`~59,6 mm` hoch) mit Display-Ausschnitt, Katzengesicht (Nase, `:3`-Mund, Schnurrhaare), Vorderpfoten, S-Kurven-Schwanz, **90°-USB-C-Wangenkanal nach hinten** (`14,8 mm` hoch, `Y = -12,0 mm` bis hinten offen + `14,0 × 8,8 mm` inneres Langloch), `RESET`-Zugang unten und ovaler Ohrführung im Dach
- [`out/cat_ear_button.stl`](out/cat_ear_button.stl) — Linke Ohr-Taste (`14,5 × 7,8 × 16,94 mm`) mit geradem Führungskragen und planem Halteflansch
- [`out/cat_back_cover.stl`](out/cat_back_cover.stl) — Schraubloser, bündig schließender Klebe-Rückdeckel (`40,7 × 24,2 mm`, schließt plan mit der Kopfrückseite bei `Y = +9,0 mm` ab) mit umlaufender Zentrierstufe, Lüftungsschlitzen und `4` Niederhaltestiften auf die M2-Messing-Abstandshalter des Boards
- [`out/fit_test_coupon.stl`](out/fit_test_coupon.stl) — Schneller Passform-Testausschnitt direkt aus dem fertigen Gehäuse geschnitten (inkl. 90°-USB-C-Kanal, Ohrführung, `BOOT` & `RST`)
- **STEP-Dateien (`out/`):** `cat_body_front.step`, `cat_ear_button.step`, `cat_back_cover.step`, `cat_enclosure_assembly.step`

---

## Druckempfehlungen (0,4-mm-Düse, PLA)

- **`cat_ear_button.stl`**: **Aufrecht** auf der flachen Flansch-Unterseite (`14,5 × 7,8 mm`) **ohne Stützstruktur** drucken.
- **`cat_back_cover.stl`**: **Flach** auf der Rückseite (`cover_flat`) **ohne Stützstruktur** drucken.
- **`cat_body_front.stl` / `fit_test_coupon.stl`**: Aufrecht auf `Z = 0`; empfohlen `0,16–0,20 mm` Schichthöhe (feinere Schichthöhe an Gesicht/Ohren optional).

---

## Montage-Reihenfolge

1. **Ohr-Taste einsetzen:** `cat_ear_button` vor dem Einbau der Elektronik von **innen** durch die geöffnete Rückseite nach oben durch die ovale Dachführung schieben, bis der Halteflansch innen anliegt.
2. **Board einschieben:** `Waveshare ESP32-C6-LCD-1.47` mit dem Display nach vorn (USB-C zeigt nach links `-X`) vorsichtig in die Gehäuseaufnahme schieben. Der flache Flanschboden der Ohr-Taste liegt mit `0,25 mm` Ruhespiel direkt über dem `BOOT`-Taster.
3. **90°-USB-C-Adapter testen & Rückdeckel aufkleben:** Den 90°-Adapter von außen in die linke Wange einstecken (zeigt nach hinten heraus), danach `cat_back_cover` mit etwas Sekundenkleber/Kunststoffkleber am umlaufenden Rand aufsetzen — die 4 Stifte halten das Board über die M2-Messing-Abstandshalter spielfrei.

---

## Akku-Version ohne 90°-Adapter (`build_cat_enclosure_no_adapter.py`)

Dieselbe Katze in unveränderter Breite, aber mit tieferem Rücken (`+Y`) für den internen LiPo plus Lade-/Boost-Elektronik. Das ist die kabellose Showcase-Version. Schaltplan und Stückliste: [`docs/wiring-battery-version.svg`](../docs/wiring-battery-version.svg) und [Haupt-README](../README.md).

- **LiPo gemessen:** `43,0 × 30,0 × 7,6 mm` (`803040`, 3,7 V, 1000 mAh)
- **Akkutasche:** `43,6 × 30,6 × 8,0 mm`
- **Rückdeckel:** dünn, zulaufend, bündig in der Falz — Kopf `46,3 mm`, unten `37,0 mm`
- **USB-C-Stopfen `cat_usbc_cover`:** Passstift `6,30 × 11,70 mm`, `0,15 mm` Spiel je Seite, flacher Schaft `4,80 mm`, Lasche `2,60 mm` über der linken Wange (`X = -27,000 mm`)
- **CAD:** [`build_cat_enclosure_no_adapter.py`](build_cat_enclosure_no_adapter.py) (`build123d`)
- **Außenmaß inkl. Schwanz und Ohren:** ca. `57,8 × 42,7 × 68,1 mm`

Die linke Wange behält den USB-C-Schlitz zum Flashen; rechts sitzt der Lade-USB-C für das `HW-373`/`TP4056`. Der Rückdeckel nimmt unten den `SS12D00G3`, oben das 28-mm-HW-373 und links das `CKCS BS01`-Boost-Modul auf.

### Druckteile (`out_no_adapter/`)

Alle vier Teile sind **ohne Stützstruktur** druckbar (0,4-mm-Düse, PLA).

| Datei | Rolle | Drucklage |
| --- | --- | --- |
| [`out_no_adapter/cat_body_front.stl`](out_no_adapter/cat_body_front.stl) | Hauptgehäuse mit Display, Ohren, Akkutasche, linkem Flash-USB-C und rechtem Lade-USB-C | aufrecht auf `Z = 0` |
| [`out_no_adapter/cat_back_cover.stl`](out_no_adapter/cat_back_cover.stl) | zulaufender Klebe-Rückdeckel mit TP4056-, Boost- und Schalteraufnahme | flach auf der Rückseite |
| [`out_no_adapter/cat_ear_button.stl`](out_no_adapter/cat_ear_button.stl) | linke Ohr-Taste, Flansch über `BOOT` | aufrecht auf dem Flansch |
| [`out_no_adapter/cat_usbc_cover.stl`](out_no_adapter/cat_usbc_cover.stl) | Staubschutz für den linken USB-C-Schlitz, Schaft `4,80 mm`, Lasche `2,60 mm` | Griff nach unten auf `Z = 0` |
| [`out_no_adapter/fit_test_coupon.stl`](out_no_adapter/fit_test_coupon.stl) | kurzer Passform-Ausschnitt | aufrecht auf `Z = 0` |

**STEP:** `cat_body_front.step`, `cat_ear_button.step`, `cat_back_cover.step`, `cat_usbc_cover.step`, [`cat_enclosure_assembly.step`](out_no_adapter/cat_enclosure_assembly.step).

Toleranzen: PCB `0,35 mm`, Ohrführung `0,40 mm`, USB-C-Stopfen `0,15 mm` je Seite, Deckelfalz `0,28 mm`.

Vor dem Einbau den Boost von 12 V auf **5,0 V** stellen (`A` und `B` offen) und messen. Verdrahtung: [Schaltplan](../docs/wiring-battery-version.svg).

---

## Katzen-Kissen / Sockel (`build_cat_pillow.py`)

Die schlanke Katze bleibt unverändert und sitzt auf einem kompakten **Kissen** (`~60 × 44 × 18 mm`). Die Elektronik (803040 + TC4056 + Eltichorix Boost + SS12D00G3) steckt **im Kissen**; Strom geht über einen kurzen **PENGLIN USB-C-Male-Pigtail** in den USB-C-Anschluss der Katze (direkt oder Hama-90°).

### Druckteile (`out/`)
- [`out/cat_pillow_body.stl`](out/cat_pillow_body.stl) — Ellipsen-Kissen mit Nest, Innenraum, rechter Lade-USB-C- / LED- / Schalter-Ausschnitt, linker Kabeldurchlass. **Druck:** flach auf `Z = 0`, ohne Stützstruktur.
- [`out/cat_pillow_lid.stl`](out/cat_pillow_lid.stl) — Boden-Deckel mit Passstufe und Greifkerbe. **Druck:** flach, ohne Stützstruktur.
- [`out/cat_pillow_divider.stl`](out/cat_pillow_divider.stl) — `1,2 mm` Schutzplatte zwischen LiPo und Elektronik. **Druck:** flach liegend, ohne Stützstruktur.
- **STEP:** `cat_pillow_body.step`, `cat_pillow_lid.step`, `cat_pillow_divider.step`, [`out/cat_on_pillow_assembly.step`](out/cat_on_pillow_assembly.step)

### Vorgesehene Elektronik & Verdrahtung
1. **Eltichorix Mini-Boost ([Amazon.de `B0H38WW9CZ`](https://www.amazon.de/dp/B0H38WW9CZ)) vorab auf `5,0 V` umstellen:** Beide Lötbrücken (**A & B**) öffnen/anpassen und mit dem Multimeter prüfen, dass exakt **`5,0 V`** (nicht `12 V` ab Werk!) anliegen.
2. **Verdrahtung vor dem Einlegen:**
   - `803040 LiPo` ([Amazon.de `B0GJSH4J3S`](https://www.amazon.de/dp/B0GJSH4J3S), `40 × 30 × 8 mm`): JST-Adern **einzeln** abknipsen (`+` rot an `TC4056 B+`, `-` schwarz an `TC4056 B-`).
   - Aideepen Type-C `TC4056` ([Amazon.de `B0BZSB3SBN`](https://www.amazon.de/dp/B0BZSB3SBN), `~27 × 17,3 mm`): `OUT+` → mittlerer Pin vom `SS12D00G3` ([Amazon.de `B08SJ2HVQB`](https://www.amazon.de/dp/B08SJ2HVQB), `8,5 × 4,0 × 4,0 mm` + `3,0 mm` Schieber), ein äußerer Pin → `Boost VIN+`.
   - `TC4056 OUT-` → `Boost VIN-`.
   - `Boost VOUT+` / `VOUT-` → PENGLIN USB-C Male Breakout ([Amazon.de `B0D7V6XTYB`](https://www.amazon.de/dp/B0D7V6XTYB)) Pads `V` (`5 V`) und `G` (`GND`). *(Schalter EIN, am USB-C-Stecker nochmals `5,0 V` messen!)*

### Zusammenbau
1. Boost auf **5,0 V** jumpern und messen.
2. PENGLIN-Stecker an kurzem Pigtail (~5–8 cm) aus dem linken Grommet / Nest-Schornstein herausführen.
3. TC4056 / Boost / Schalter rechts einsetzen (USB-C und Schieber zeigen nach außen), Divider einlegen, LiPo nach vorn, Bodendeckel schließen.
4. Katze ins Nest setzen, PENGLIN in den USB-C der Katze stecken. Laden: USB-C-Kabel in die rechte Kissen-Buchse (auch bei Schalter AUS).
