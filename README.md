# Kito

**Kito** ist eine kleine Lernkatze für Kinder: animierte Augen, Stundenplan, Wetter, ein deutsches Silben-Lesespiel, ein Mathespiel und ein Katzenspiel auf einem **Waveshare ESP32-C6-LCD-1.47**. Die aktuelle Showcase-Version ist **100 % kabellos** — LiPo, Laden und 5-V-Versorgung sitzen im Katzengehäuse.

Firmware, 3D-Druckteile und Verdrahtung liegen in diesem Repo. CAD-Quelle der Akku-Katze: [`enclosure/build_cat_enclosure_no_adapter.py`](enclosure/build_cat_enclosure_no_adapter.py) (`build123d`).

## Produkt

| Idle-Augen | Lesespiel mit Silbenbögen | CAD-Explosion (ältere USB-C-Variante) | Akku-Version, Explosionsansicht |
| --- | --- | --- | --- |
| ![Kito mit Idle-Augen](product-eyes.jpg) | ![Kito im Lesespiel](product-reading-game.jpg) | ![CAD-Explosionsansicht der USB-C-Katze](cad-exploded-view.jpg) | ![Explosionsansicht der Akku-Version mit vier Druckteilen](docs/battery-exploded-view.png) |

## Funktionen

- **Animierte Augen + Nachtmodus:** 14 Anime-Katzenaugen (`idle`, `blink2`, `happy`, `sleepy`, `wow`, `sleep`, `startup` plus 7 Belohnungsclips). Ab 20:00–07:00 schläft Kito mit gedimmtem Display; ein kurzer Klick weckt sie.
- **Stundenplan:** Icon-Karten für Klasse 1b, nach 14:00 der Plan für morgen.
- **Wetter:** Vollflächige animierte Katzenaugen mit Wetter-Accessoires, Tageshöchstwert als kompakte Pille oben rechts, Live-Szenen über Open-Meteo, passende RGB-LED (`GPIO8`).
- **10-Minuten-Lesespiel:** 123 deutsche Silbenwörter mit Silbenbögen. Alle 5 Wörter gibt es eine Cheer-Animation. Der Balken oben füllt sich in 10 Minuten.
- **Mathespiel:** Aufgaben aus [`mathe.h`](mathe.h) (Operatoren, Zahlenraum, ohne Null, Zehnerübergang). Kurzer Klick zeigt die Lösung, der nächste kurze Klick holt die nächste Aufgabe. Belohnung und 10-Minuten-Balken wie im Lesespiel.
- **Katzenspiel:** Chrome-Dino-Laufspiel in [`katzenspiel.h`](katzenspiel.h). Die Katze springt über Wollknäule und Vögel (mit Tag/Nacht-Wechsel alle 700 Punkte). Druck springt, kurzer Klick bei Game Over startet neu, langer Klick (1,4 s) beendet, Highscore liegt in NVS (`kito_game` / `hi`).
- **Ohr-Taste:** Das linke Ohr drückt `BOOT` (`GPIO9`). Kurz = Augen → Stundenplan → Wetter. Lang (≥ 700 ms) öffnet die **textfreie Symbol-Auswahl** (Buch + Silbenbögen / `+ − =` / Katze + Wollknäuel). Dort wechselt ein kurzer Klick die Karte, ein langer Klick startet den gewählten Modus. Langer Klick im Spiel beendet es.
- **WLAN-Setup-Portal:** Beim ersten Start öffnet Kito **Kito-Setup**. Handy verbinden, QR-Code scannen, SSID + Passwort eintragen. Werte liegen danach im NVS.
- **WLAN-Abschaltung:** Sobald Uhrzeit/Datum (NTP) und das Open-Meteo-Wetter geladen sind, schaltet Kito das WLAN automatisch ab (`WIFI_OFF`), um Akku zu sparen. Zeit und Wetter bleiben bis zum nächsten Neustart erhalten.
- **Kabellose Akku-Version:** `803040`-LiPo, USB-C-Laden rechts, Schiebeschalter hinten, 5-V-Boost auf das ESP32-`5V`-Pad.

Bedienung zum Ausdrucken: [`kito-bedienung.pdf`](kito-bedienung.pdf).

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

Die USB-C-Version mit 90°-Adapter, optionalem Rucksack und Kissen bleibt unter [`enclosure/`](enclosure/).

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

Nach dem ersten Flash zeigt das Display `1. verbinde dich mit Kito-Setup` und den QR-Code für `http://192.168.4.1`. WLAN später ändern: seriell `115200`, `wifi forget` oder `wifi setup`.

`NETZE[]` in [`kito.ino`](kito.ino) ist nur ein Platzhalter-Fallback. Das Heim-WLAN kommt aus dem Portal, nicht aus dem Quelltext.

### Bibliotheken & Firmware-Dateien

- Arduino-Core `esp32:esp32`
- `GFX Library for Arduino`, `AnimatedGIF`, `ArduinoJson`
- Fonts unter [`fonts/`](fonts/), Augen unter `cat_eyes.h`, Wörter unter `woerter.h`, Mathe unter `mathe.h`, Katzenspiel unter `katzenspiel.h`
