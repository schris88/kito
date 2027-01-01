# Kito

**Kito** ist eine kleine Lernkatze für Kinder: animierte Augen, Stundenplan, Wetter, ein deutsches Silben-Lesespiel, ein Mathespiel und ein Katzenspiel auf einem **Waveshare ESP32-C6-LCD-1.47**. Die aktuelle Showcase-Version ist **100 % kabellos** — LiPo, Laden und 5-V-Versorgung sitzen im Katzengehäuse.

Firmware, 3D-Druckteile und Verdrahtung liegen in diesem Repo. CAD-Quelle der Akku-Katze: [`enclosure/build_cat_enclosure_no_adapter.py`](enclosure/build_cat_enclosure_no_adapter.py) (`build123d`).

## Produkt

| Idle-Augen | Lesespiel mit Silbenbögen | CAD-Explosion (ältere USB-C-Variante) | Akku-Version, Explosionsansicht |
| --- | --- | --- | --- |
| ![Kito mit Idle-Augen](product-eyes.jpg) | ![Kito im Lesespiel](product-reading-game.jpg) | ![CAD-Explosionsansicht der USB-C-Katze](cad-exploded-view.jpg) | ![Explosionsansicht der Akku-Version mit vier Druckteilen](docs/battery-exploded-view.png) |

Aktuelles Gerät im Video: [Kito auf Google Photos](https://photos.app.goo.gl/P9KKNeymY6VJG7HM8). Das Video zeigt das aktuelle Gerät, aber noch nicht das Mathespiel und nicht das Katzenspiel.

## Funktionen

- **Animierte Augen + Nachtmodus:** 14 Anime-Katzenaugen (`idle`, `blink2`, `happy`, `sleepy`, `wow`, `sleep`, `startup` plus 7 Belohnungsclips). Ab 20:00–07:00 schläft Kito mit gedimmtem Display; ein kurzer Klick weckt sie.
- **Stundenplan:** Icon-Karten für Klasse 1b, nach 14:00 der Plan für morgen.
- **Wetter:** Vollflächige animierte Katzenaugen mit Wetter-Accessoires, Tageshöchstwert als kompakte Pille oben rechts, Live-Szenen über Open-Meteo, passende RGB-LED (`GPIO8`).
- **10-Minuten-Lesespiel:** über 1200 deutsche Silbenwörter mit Silbenbögen, gefiltert nach den Einheiten der Schreib-Ufo-Tafel. Quatschwörter können beigemischt werden. Alle 5 Wörter gibt es eine Cheer-Animation. Ein Balken am Displayrand füllt sich im Uhrzeigersinn in 10 Minuten.
- **Mathespiel:** Aufgaben aus dem Portal bzw. den Defaults in [`mathe.h`](mathe.h). Erster kurzer Klick zeigt die Lösung, der nächste kurze Klick holt die nächste Aufgabe. Details unten.
- **Katzenspiel:** Laufspiel in [`katzenspiel.h`](katzenspiel.h). Die Katze springt über Wollknäule und Vögel. Details unten.
- **Zahnputz-Timer:** nach dem Wetter. Ohne Text, startet sofort, 3 Minuten ohne Pause. Das Gebiss zeigt Kauflächen, Innen und Außen, die Zahnbürste sitzt darauf, und der Randbalken wird im Uhrzeigersinn weniger.
- **Ohr-Taste:** Das linke Ohr drückt `BOOT` (`GPIO9`). Kurz wechselt Augen → Stundenplan → Wetter → Zahnputz. Lang (≥ 700 ms) öffnet die textfreie Spielauswahl. **15 Sekunden halten** öffnet das Setup-Portal erneut.
- **WLAN-Setup-Portal:** Beim ersten Start öffnet Kito **Kito-Setup**. Handy verbinden, QR-Code scannen, SSID + Passwort eintragen. Im selben Portal stellen Eltern Lesen und Mathe ein. Werte liegen danach im NVS. Gespeichertes WLAN bleibt erhalten, außer es wird neu eingetragen. Ein leeres Passwortfeld überschreibt das alte Passwort nicht.
- **WLAN-Abschaltung:** Sobald Uhrzeit/Datum (NTP) und das Open-Meteo-Wetter geladen sind, schaltet Kito das WLAN automatisch ab (`WIFI_OFF`), um Akku zu sparen. Zeit und Wetter bleiben bis zum nächsten Neustart erhalten.
- **Kabellose Akku-Version:** `803040`-LiPo, USB-C-Laden rechts, Schiebeschalter hinten, 5-V-Boost auf das ESP32-`5V`-Pad.

![Portal auf dem Handy](docs/portal_preview.png)

Bedienung zum Ausdrucken: [`kito-bedienung.pdf`](kito-bedienung.pdf). Die PDF beschreibt noch den älteren Lesemodus; die aktuelle Tastenlogik steht in den Abschnitten unten und in [`ANLEITUNG.md`](ANLEITUNG.md).

## Bedienung / Spielauswahl

Die einzige Taste ist das linke Ohr (`BOOT`, `GPIO9`).

- **Kurzer Klick** wechselt den Bildschirm: Augen → Stundenplan → Wetter → Zahnputz → Augen. Stundenplan und Wetter kehren nach 30 Sekunden zu den Augen zurück. Ein kurzer Klick auf Zahnputz bricht den Timer ab und geht wie bei Wetter und Stundenplan zur nächsten Seite, den Augen.
- **15 Sekunden halten** aus jedem normalen Bildschirm (auch in Spielen, Auswahl und Nachtmodus) öffnet das Setup-Portal. Ab etwa 3 Sekunden zeigt der Randbalken den Fortschritt, die Restsekunden stehen in der Mitte. Loslassen vorher bricht ab. Die langen Klicks für Auswahl und Spielende bleiben erhalten, weil der 15-Sekunden-Druck weitergezählt wird.
- **Langer Klick** (≥ 700 ms) öffnet die **textfreie Spielauswahl** mit drei Symbolkarten: Buch mit Silbenbögen (Lesen), `+ − =` (Mathe), Katze über einem Wollknäuel (Katzenspiel). Beim Öffnen ist die Lesekarte markiert.
- In der Auswahl wechselt ein **kurzer Klick** die markierte Karte (Lesen → Mathe → Katzenspiel → Lesen). Ein **langer Klick** (≥ 700 ms) startet den gewählten Modus. Ohne Druck kehrt die Auswahl nach 15 Sekunden zu den Augen zurück.
- Im Lese- und Mathespiel beendet ein langer Klick (≥ 700 ms) den Modus. Im Katzenspiel muss der lange Klick **1,4 s** gehalten werden, damit ein Sprung das Spiel nicht beendet.
- Lese-, Mathe- und Katzenspiel enden nach 3 Minuten ohne Tastendruck und zeigen wieder die Augen.
- Nachts (20:00–07:00) schläft Kito. Ein Klick auf die schlafenden Augen weckt sie; die Spielauswahl öffnet sich erst danach.

## Lesespiel

![Lesen: Silbenfarben, Umlaute, ß, ein silbiges Wort und ein Quatschwort](docs/lese_preview.png)

![10-Minuten-Randbalken bei 95 % und 100 %](docs/timer_edge_preview.png)

![Märchen und das längste Wort innerhalb des Randbalkens](docs/lese_rand_preview.png)

Die Leseschrift ist Andika Bold (SIL, SIL Open Font License 1.1, [`fonts/src/OFL.txt`](fonts/src/OFL.txt)). Das kleine l hat einen Fuß, damit es sich vom großen I unterscheidet. Die Schriftgröße ist die größte Leseschrift, deren Silbenzeile mit etwa 8 px Abstand in den Randbalken passt. Zwischen den bisherigen Größen liegen zusätzlich ReadingFont56, ReadingFont52 und ReadingFont48. ReadingFont38 fängt die längsten Wörter auf, die in Andika bei 42 noch zu breit sind. Der Silbenabstand wächst mit der Schrift. [`tools/check_lese_breite.py`](tools/check_lese_breite.py) misst alle Wörter und eine große Quatsch-Stichprobe und schlägt fehl, wenn eine größere Schrift gepasst hätte.

Die Wortliste steht in [`woerter.h`](woerter.h) und wird mit [`tools/build_woerter.py`](tools/build_woerter.py) erzeugt. [`tools/check_woerter.py`](tools/check_woerter.py) prüft die Silbentrennung und zählt Treffer für Beispiel-Einstellungen.

Filter im Portal, gespeichert in NVS `kito_cfg`:

- Einheiten der Schreib-Ufo-Tafel, frei schaltbar. Ein frisches Gerät, und das Portal vor dem ersten Speichern, hat nur die Vokale O I U A E und die Konsonanten M L S W R N P an. Doppellaute, Umlaute, die übrigen Konsonanten und Weitere sind aus. Bereits gespeicherte Geräte behalten ihre Auswahl.
- Silbenzahl min/max (Standard 2–3) und Silbenart kurz / mittel / lang (Standard mittel). Einsilbige Wörter fallen in der Werkseinstellung weg. Gespeicherte Werte im NVS bleiben unverändert.
- Quatschwörter: aus, ein bisschen, viel oder nur Quatsch. Standard: ein bisschen. Echte Wörter und Quatschwörter sehen gleich aus und nutzen dieselben blauen und roten Silben.

Passt kein echtes Wort und fehlen Vokal oder Konsonant, zeigt Kito einen Hinweis. Sonst füllen Quatschwörter auf.

## Zahnputz

![Zahnputz: Start, Kauflächen, Innen, Außen, Cheer](docs/zahnputz_preview.png)

Nach dem Wetter kommt der Zahnputz-Timer. Die Seite zeigt nur das Gebiss, die Zahnbürste und den Randbalken, ohne Schrift und ohne Countdownzahl. Das Putzen startet sofort und läuft 3 Minuten: zuerst die Kauflächen, dann innen, dann außen, jeweils 30 Sekunden oben und 30 Sekunden unten. Für Kauflächen und Innen ist das Gebiss offen, für Außen geschlossen. Die Zahnbürste sitzt bei den Kauflächen auf den Zähnen, innen im offenen Mund und außen vor den geschlossenen Zähnen. Die aktiven Zähne leuchten, die Bürste wackelt leicht. Der Balken am Displayrand wird im Uhrzeigersinn weniger. Das Putzen startet sofort und läuft ohne Pause durch alle Bereiche. Ein kurzer Klick bricht ab und geht zu den Augen, auch während der Cheer-Animation. Langer Klick öffnet die Spielauswahl, 15 Sekunden halten öffnet das Setup, wie auf den anderen Seiten. Nach dem Ende läuft eine der Cheer-Animationen, dann zeigt Kito wieder die Augen.

## Mathespiel

![Vorschau: textfreie Auswahl mit Mathe-Karte, Aufgabe mit Fragezeichen, aufgedeckte Lösung](docs/math_preview.png)

Kito baut aus den Einstellungen in [`mathe.h`](mathe.h) ein Deck aller gültigen Aufgaben (höchstens 128, bei mehr Aufgaben per Zufallsstichprobe), mischt es und vermeidet direkte Wiederholungen sowie Spiegelaufgaben wie `3+4` direkt nach `4+3`. Ist das Deck durch, entsteht ein neues.

Eltern stellen im Handy-Portal (oder als Default in [`mathe.h`](mathe.h)) ein:

| Einstellung | Bedeutung | Standard |
| --- | --- | --- |
| `MATHE_MAX` | Zahlenraum: Operanden und Ergebnis höchstens dieser Wert | `10` |
| `MATHE_PLUS` / `MATHE_MINUS` / `MATHE_MAL` / `MATHE_GETEILT` | Operatoren `+` `−` `·` `:` | `+` und `−` an, `·` und `:` aus |
| `MATHE_OHNE_NULL` | keine `0` als Operand | `true` |
| `MATHE_ZEHNERUEBERGANG` | `false` verbietet den Zehnerübergang; gilt erst bei `MATHE_MAX` > 10 | `true` |

Weitere Regeln: Minus wird nie negativ, Malaufgaben nutzen Faktoren ab 1, Division nur ganzzahlig. Zahlenraum im Portal: 5, 10, 20, 50 oder 100. Mindestens eine Rechenart muss an sein. Die Werte überleben einen Neustart und brauchen kein neues Flashen.

Auf dem Display steht die Aufgabe groß, rechts zuerst `?`. Der **erste kurze Klick** deckt die Lösung auf (die ganze Gleichung wird grün). Der **nächste kurze Klick** holt die nächste Aufgabe. Alle 5 gelösten Aufgaben gibt es eine Cheer-Animation mit Regenbogen-LED. Der Randbalken füllt sich in 10 Minuten, wie im Lesespiel.

## Katzenspiel

![Vorschau: textfreie Auswahl mit Katzen-Karte, Sprung, Nachtlauf, Game Over](docs/game_preview.png)

Die Katze läuft von links nach rechts. Wollknäule kommen von Anfang an; ab 15 Punkten auch größere Knäule, ab 60 Punkten Vögel (tief oder hoch), ab 120 Punkten doppelte Knäule. Alle 700 Punkte wechselt die Szene zwischen Tag und Nacht.

- **Drücken** lässt die Katze springen (schon beim Drücken, nicht erst beim Loslassen).
- Trifft sie ein Hindernis, ist **Game Over**. Nach 350 ms startet ein kurzer Klick (Drücken und Loslassen) einen neuen Lauf.
- Der Highscore liegt in NVS (`kito_game` / `hi`) und bleibt nach dem Ausschalten erhalten.
- Alle 100 Punkte feiert die RGB-LED kurz. Bei Game Over leuchtet sie rot.
- **Langer Klick 1,4 s** beendet das Spiel und zeigt wieder die Augen.

## Gehäuse & 3D-Druck

Zwei Gehäuse-Familien:

| Version | Ordner | Strom |
| --- | --- | --- |
| **Akku-Version** (Showcase) | [`enclosure/out_no_adapter/`](enclosure/out_no_adapter/) | intern, LiPo + Laden rechts |
| **USB-C-Version** | [`enclosure/out/`](enclosure/out/) | Kabel über 90°-USB-C in der linken Wange |

Druck: 0,4-mm-Düse, PLA, **alle vier Akku-Teile ohne Stützstruktur**. Details, Toleranzen und Montage: [`enclosure/README.md`](enclosure/README.md). Vorschau: [`enclosure/stl_viewer.html`](enclosure/stl_viewer.html).

### Akku-Version — vier Druckteile

| Datei | Rolle | Drucklage | Hinweise |
| --- | --- | --- | --- |
| [`cat_body_front.stl`](enclosure/out_no_adapter/cat_body_front.stl) | Hauptgehäuse | aufrecht auf `Z = 0` | Akkutasche `43,6 × 30,6 × 8,0 mm`, linkes USB-C zum Flashen, rechtes USB-C zum Laden |
| [`cat_back_cover.stl`](enclosure/out_no_adapter/cat_back_cover.stl) | Rückdeckel | flach auf der Rückseite | zulaufend, bündig: Kopf `46,3 mm`, unten `37,0 mm`; hält TP4056, Boost und Schalter |
| [`cat_ear_button.stl`](enclosure/out_no_adapter/cat_ear_button.stl) | linke Ohr-Taste | aufrecht auf dem Flansch | `0,25 mm` Ruhespiel über `BOOT` |
| [`cat_usbc_cover.stl`](enclosure/out_no_adapter/cat_usbc_cover.stl) | USB-C-Staubschutz | Griff nach unten | flacher Stift `4,80 mm`, Lasche nur `2,60 mm` über der Wange |

Passform: PCB `0,35 mm`, Ohr `0,40 mm`, USB-C-Stopfen `0,15 mm` je Seite. LiPo gemessen `43,0 × 30,0 × 7,6 mm`.

Die USB-C-Version mit 90°-Adapter und optionalem Kissen bleibt unter [`enclosure/`](enclosure/).

## Elektronik, Stückliste & Schaltplan (Akku-Version)

![Verdrahtung der Akku-Version](docs/wiring-battery-version.svg)

Datei: [`docs/wiring-battery-version.svg`](docs/wiring-battery-version.svg)

```mermaid
flowchart LR
  LiPo["LiPo 803040<br/>3,7 V / 1000 mAh"] -->|B+ / B−| TP["TP4056<br/>HW-373 V1.2.1"]
  TP -->|OUT+| SW["SS12D00G3<br/>Mitte + außen"]
  SW -->|IN+| BST["CKCS BS01<br/>5,0 V"]
  BST -->|OUT+| D["1N5819 / SS14<br/>optional"]
  D -->|Kathode| ESP["ESP32 5V-Pad"]
  TP -->|OUT−| GND["gemeinsame Masse"]
  BST --> GND
  ESP --> GND
  BST -.->|IN+ nach Schalter| ADC["100 kΩ / 100 kΩ<br/>IO1 optional"]
```

### Pinbelegung

| Von | Nach | Hinweis |
| --- | --- | --- |
| LiPo `+` / `−` | TP4056 `B+` / `B−` | JST-Adern einzeln abknipsen |
| TP4056 `OUT+` | Schalter **Mitte** | Last nur bei EIN |
| Schalter **außen** | Boost `IN+` | dahinter optionaler ADC-Abgriff |
| Boost `OUT+` | optional Diode, dann ESP32 `5V` | Kathode/Ring Richtung ESP32 |
| TP4056 `OUT−` | Boost `IN−`/`OUT−` → ESP32 `GND` | gemeinsame Masse |
| Boost `IN+` | `100 kΩ` → `IO1` → `100 kΩ` → `GND` | optional, `0 µA` im Aus-Zustand |

`IO1` = `GPIO1` = `ADC1_CH1`. Die Firmware nutzt den Pin derzeit nicht; der Teiler ist vorbereitet.

### Stückliste

| Teil | Typ | Maße / Hinweise |
| --- | --- | --- |
| MCU + Display | Waveshare `ESP32-C6-LCD-1.47` (`ESP32-C6FH8`, 8 MB) | 1,47″ 172×320 ST7789, ohne Stiftleisten · [Amazon `B0DHTMYTCY`](https://www.amazon.de/dp/B0DHTMYTCY) |
| Akku | LiPo `803040`, 3,7 V, 1000 mAh, PCM | `43 × 30 × 7,6 mm` |
| Lader | TP4056 `HW-373 V1.2.1`, USB-C | 28 mm, sitzt rechts im Rückdeckel |
| Boost | Mini-Boost `CKCS BS01` | `22 × 11 mm`, **ab Werk 12 V** |
| Schalter | `SS12D00G3` | `8,5 × 4,0 × 4,0 mm` + 3 mm Hub |
| Diode (optional) | Schottky `1N5819` oder `SS14` | Backfeed-Schutz beim USB-C-Flashen |
| ADC (optional) | 2× `100 kΩ` | Teiler an `IO1` |

USB-C-Version zusätzlich: Hama 90°-USB-C-Adapter, siehe [`enclosure/README.md`](enclosure/README.md).

> [!WARNING]
> **Wichtiger Umbau: Boost-Modul von 12 V auf 5 V umstellen**
>
> `CKCS BS01` liefert **ab Werk 12 V**. 12 V am `5V`-Pad zerstören das ESP32-Board.
>
> | A | B | Ausgang |
> | --- | --- | --- |
> | 0 | 0 | **5 V** |
> | 0 | 1 | 8 V |
> | 1 | 0 | 9 V |
> | 1 | 1 | 12 V (Auslieferung) |
>
> 1. Die zwei 0-Ω-SMD-Brücken unter **A** und **B** auslöten, bis beide Pads offen sind (`A=0`, `B=0`).
> 2. Die Feedback-Widerstände `13C` / `30C` / `18C` / `01C` **nicht** anfassen.
> 3. LiPo oder Labornetzteil an `IN+`/`IN−`, Schalter EIN, mit dem Multimeter **5,0 V** an `OUT+`/`OUT−` prüfen.
> 4. Erst danach das ESP32 anschließen.
> 5. Optional die Status-LED des Boost-Moduls entfernen, damit die Katze nachts nicht leuchtet.

> [!IMPORTANT]
> **Betrieb & Sicherheit**
>
> - **Rechtes USB-C** = Laden über TP4056. Für eine volle Nachtladung den Schalter **AUS** lassen, damit der TP4056 sauber terminiert.
> - **Linkes USB-C** = Flashen/Debug am ESP32. Der Stopfen [`cat_usbc_cover.stl`](enclosure/out_no_adapter/cat_usbc_cover.stl) schützt den Schlitz.
> - Ohne Schottky-Diode die Katze **immer ausschalten**, bevor das PC-USB-C steckt. Sonst kann USB-5 V in den Boost zurückspeisen.
> - LiPo nie quetschen, nie ohne PCM laden, JST-Adern nur einzeln trennen.

## Firmware flashen & einrichten

Schritt für Schritt: [`ANLEITUNG.md`](ANLEITUNG.md).

**Board:** `esp32:esp32:esp32c6` · `CDCOnBoot=cdc` · `FlashSize=8M` · `PartitionScheme=custom`

Kito flasht nur per USB. [`partitions.csv`](partitions.csv) neben `kito.ino` ersetzt die zweite OTA-App durch eine 7-MB-`app0`-Partition. `nvs` bleibt bei `0x9000` / `0x5000`, gespeichertes WLAN übersteht das USB-Flashen. Arduino-ESP32 übernimmt eine `partitions.csv` im Sketch-Ordner automatisch. `PartitionScheme=custom` allein meldet 16 MB als Maximum; `upload.maximum_size=7340032` setzt die Prüfung auf die echte `app0`-Größe. In der Arduino IDE: **Tools → Partition Scheme → Custom**.

```powershell
arduino-cli core update-index
arduino-cli core install esp32:esp32
arduino-cli lib install "GFX Library for Arduino" AnimatedGIF ArduinoJson

git clone https://github.com/schris88/kito.git
cd kito
arduino-cli board list

$fqbn = "esp32:esp32:esp32c6:CDCOnBoot=cdc,FlashSize=8M,PartitionScheme=custom"
arduino-cli compile --fqbn $fqbn --build-property upload.maximum_size=7340032 .
arduino-cli upload -p COM12 --fqbn $fqbn .
```

`COM12` durch den eigenen Port ersetzen. Startet der Upload nicht: **BOOT** halten, **RESET** tippen, **BOOT** loslassen.

Nach dem ersten Flash zeigt das Display `1. verbinde dich mit Kito-Setup` und den QR-Code für `http://192.168.4.1`. WLAN später ändern: Ohr 15 Sekunden halten, oder seriell `115200` mit `wifi setup`. `wifi forget` löscht nur die WLAN-Daten. `mem` gibt den freien Heap aus.

`NETZE[]` in [`kito.ino`](kito.ino) ist nur ein Platzhalter-Fallback. Das Heim-WLAN kommt aus dem Portal, nicht aus dem Quelltext.

### Bibliotheken & Firmware-Dateien

- Arduino-Core `esp32:esp32`
- `GFX Library for Arduino`, `AnimatedGIF`, `ArduinoJson`
- Fonts unter [`fonts/`](fonts/), Augen unter `cat_eyes.h`, Wörter unter `woerter.h`, Mathe unter `mathe.h`, Katzenspiel unter `katzenspiel.h`
