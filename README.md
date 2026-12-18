# Kito

Standalone Arduino firmware for **Kito** on the **Waveshare ESP32-C6-LCD-1.47** (`ESP32-C6FH8`, 8 MB flash, 172×320 ST7789 display, rotated 180° for the cat enclosure) — a cat toy that helps kids learn to read (German syllable reading game).

## Product

| Kito with idle anime eyes | Kito in the German reading word game | CAD exploded view of the enclosure |
| --- | --- | --- |
| ![Kito showing the idle anime cat eyes](product-eyes.jpg) | ![Kito showing the reading word game with syllable arcs](product-reading-game.jpg) | ![Exploded CAD view of the cat enclosure, LCD module, boost converter, switch, USB-C plug and ear button](cad-exploded-view.jpg) |

## Features

- **Animated Anime Cat Eyes (`cat_eyes.h`, `tools/build_cat_eyes.py`):** 14 kawaii 320×172 cel-shaded anime cat-eye animations (`idle`, `blink2`, `happy`, `sleepy`, `wow`, `sleep`, `startup`, plus 7 reading-reward cheer clips `cheer_stars`, `cheer_hearts`, `cheer_party`, `cheer_rainbow`, `cheer_wink`, `cheer_fireworks`, `cheer_magic`), with calm 2.5–5.5 s natural pauses between idle blinks and evening `sleepy` bias from 19:00–19:59.
- **German Reading Word Game (`woerter.h`):**
  - **Activation:** Long press (`>= 700 ms`) on `BOOT` (`GPIO9` / cat ear button) enters or exits the word game.
  - **Next Word:** Short press advances through an on-the-fly randomized deck of **123** German 2- and 3-syllable words (max. 6 letters) strictly using `{O, I, U, A, E, M, L, S, W, R}` (no diphthongs `ei`, `eu`, `au`, `ie`, `ai`).
  - **Syllable Arcs (*Silbenbögen*):** Distraction-free layout auto-picking the largest Century Gothic Bold *Druckschrift* font (`116`, `98`, `84`, or `70 px`) that fits the `320 × 172` screen, with alternating blue/red syllables and bold *Silbenbögen* underneath each syllable.
  - **Rainbow & Cheer Reward:** Every **5** words read triggers a rainbow RGB LED (`GPIO8`) celebration alongside a non-repeating shuffled anime cheer animation (`cheer_stars`, `cheer_hearts`, `cheer_party`, `cheer_rainbow`, `cheer_wink`, `cheer_fireworks`, `cheer_magic`), and exiting a reading session greets with `happy`.
  - **Auto-Idle:** Automatically returns to idle eyes after **3 minutes (180 seconds)** without a button press.
  - **10-minute bar:** A 4 px full-width bar at the top fills over **10 minutes** of the reading session (yellow while running, green when the time is up). Cheer animations may cover it; the bar returns with the next word.
- **School Timetable (Klasse 1b):** Icon-only subject cards (no text labels): trophy, book, notes, `1+2`, palette, leaf, cross, utensils — matching the livingroom dashboard. `2x` badges for double lessons. **Essen** on Monday, Tuesday, and Thursday. After **14:00**, shows the next day's schedule.
- **Animated Hybrid Cat Weather (`weather_sprites.h`, `tools/build_weather_assets.py`):** Fetches current temperature, weather code, day/night flag (`is_day`), and daily min/max via Open-Meteo (`api.open-meteo.com`). Renders **9** live 25 FPS animated scenes combining eyes-only anime accessory sprites (sunglasses, colorful umbrella, winter beanie, ice scarf, startled lightning eyes) with procedural particles (`Sonnig`, `Heiter`, `Bewoelkt`, `Nebel`, `Regen`, `Schnee`, `Frost`, `Gewitter`, `Sternklar`) and matching RGB LED (`GPIO8`) ambient lighting (warm sun yellow, ice-blue snow/frost, rain blue, cloud white, mist cyan, night indigo, purple + white lightning flash).
  - **Serial Preview Commands (115200 baud):** Send `w 0`..`w 8` to preview any weather scene & LED color immediately, or `w live` to return to live Open-Meteo data.
- **Night Mode (20:00–07:00):** Dims the LCD backlight and plays `sleep` while in idle eyes mode. A single short button press while sleeping wakes the cat up first (`startup` animation + bright display for 60 s before falling back asleep).
- **Short Press Navigation:** Cycles `Augen -> Stundenplan -> Wetter -> Augen` (auto-returns to `Augen` after **30 seconds**).

## Matching 3D Enclosure

- All printable variants live in [`enclosure/`](enclosure/): with/without 90° USB-C adapter, optional LiPo backpack, optional pillow base. Preview: [`enclosure/stl_viewer.html`](enclosure/stl_viewer.html).

## Hardware & Libraries

### Hardware (Bill of Materials)

| Part | Model / Spec | Key Dimensions & Notes | Link |
| :--- | :--- | :--- | :--- |
| **Microcontroller & Display** | Waveshare `ESP32-C6-LCD-1.47` (`ESP32-C6FH8`, 8 MB flash) | 1.47" 172×320 ST7789, non-touch, no soldered headers | [Amazon.de (`B0DHTMYTCY`)](https://www.amazon.de/dp/B0DHTMYTCY) |
| **90° USB-C Adapter (Cat Cheek)** | Hama 90° USB-C Male-to-Female Adapter | `21.2 × 12.7 × 6.7 mm`, `6.8 mm` male plug, `4.3 mm` forward housing nose, backward exit | — |
| **LiPo Battery (Backpack)** | 3.7 V 1000 mAh `803040` LiPo pouch w/ built-in PCM protection | `40 × 30 × 8 mm` (trim Micro-JST leads one-by-one, solder to `TC4056 B+`/`B-`) | [Amazon.de (`B0GJSH4J3S`)](https://www.amazon.de/dp/B0GJSH4J3S) |
| **USB-C LiPo Charger (Backpack)** | Aideepen Type-C `TC4056` 5 V 1 A charger w/ dual protection | `~27 × 17.3 mm` (USB-C charging input through right backpack wall) | [Amazon.de (`B0BZSB3SBN`)](https://www.amazon.de/dp/B0BZSB3SBN) |
| **5 V Boost Converter (Backpack)** | Eltichorix DC-DC Mini Step-Up Boost | `22 × 11 mm` (**set solder bridges A & B to `5.0 V` and verify with multimeter — defaults to `12 V`!**) | [Amazon.de (`B0H38WW9CZ`)](https://www.amazon.de/dp/B0H38WW9CZ) |
| **Power Switch (Backpack)** | SUCHUANGUANG `SS12D00G3` Mini Vertical Slide Switch | `8.5 × 4.0 × 4.0 mm` body + `3.0 mm` knob (`TC4056 OUT+` → middle pin, outer pin → `Boost VIN+`) | [Amazon.de (`B08SJ2HVQB`)](https://www.amazon.de/dp/B08SJ2HVQB) |
| **USB-C Output Plug (Backpack → Cat)** | PENGLIN USB 3.1 Type-C Male Breakout Board | `V`/`G` solder pads, 3 A (`5 V` output plugging directly into the Hama 90° adapter) | [Amazon.de (`B0D7V6XTYB`)](https://www.amazon.de/dp/B0D7V6XTYB) |

- **Arduino Core:** `esp32:esp32`
- **Libraries:**
  - `GFX Library for Arduino` (`Arduino_GFX_Library.h`)
  - `AnimatedGIF` (`AnimatedGIF.h`)
  - `ArduinoJson` (`ArduinoJson.h`)
- **Bundled Fonts (`fonts/`):** `FreeSansBold12pt7b.h` (for `Stundenplan` and weather labels), `WeatherTempFont.h` (compact Century Gothic Bold weather numerals generated by `tools/build_weather_assets.py`), plus `ReadingFont70.h`, `ReadingFont84.h`, `ReadingFont98.h`, and `ReadingFont116.h` (Century Gothic Bold *Druckschrift* generated by `tools/gen_reading_fonts.py` for `<Arduino_GFX_Library.h>`).

## Anleitung

- [ANLEITUNG.md](ANLEITUNG.md) — Firmware flashen, Handy mit **Kito-Setup** verbinden, WLAN eintragen.
- [kito-bedienung.pdf](kito-bedienung.pdf) — eine Seite: kurzer Klick wechselt die Bildschirme, langer Klick startet den Lesemodus und beendet ihn wieder.

## Wi-Fi Configuration

On a freshly flashed board (empty NVS) the firmware starts a setup portal: the board opens its own access point **Kito-Setup**. The display shows `1. verbinde dich mit Kito-Setup`, `2. scanne QR-Code`, and a QR code for `http://192.168.4.1`. Join the access point from your phone, scan that code (or open the address), enter your SSID + password, and tap Connect. Step by step (German): [ANLEITUNG.md](ANLEITUNG.md). The values are stored in NVS and reused on every later boot. To change or reset them, edit the `NETZE[]` factory fallback in [`kito.ino`](kito.ino) before flashing, or send `wifi forget` over serial to clear the stored config and re-enter the portal.

## Build & Upload (`arduino-cli`)

Compile:

```powershell
& 'C:\Users\chris\arduino-cli\arduino-cli.exe' compile --fqbn esp32:esp32:esp32c6:CDCOnBoot=cdc,FlashSize=8M,PartitionScheme=default_8MB C:\dev\kito
```

Upload (replace `COM12` with the active port if different):

```powershell
& 'C:\Users\chris\arduino-cli\arduino-cli.exe' upload -p COM12 --fqbn esp32:esp32:esp32c6:CDCOnBoot=cdc,FlashSize=8M,PartitionScheme=default_8MB C:\dev\kito
```
