# Kito installieren

Firmware auf das Waveshare-Board flashen, danach mit dem Handy das WLAN eintragen. Die Bedienung (kurzer Klick / langer Klick) steht auf einer Seite zum Ausdrucken: [kito-bedienung.pdf](kito-bedienung.pdf).

## 1. Was du brauchst

- Waveshare **ESP32-C6-LCD-1.47** (8 MB Flash, USB-C)
- USB-C-Kabel, das Daten überträgt (ein reines Ladekabel reicht nicht)
- Computer mit [arduino-cli](https://arduino.github.io/arduino-cli/)
- Smartphone mit WLAN

## 2. Werkzeuge einmal einrichten

```powershell
arduino-cli core update-index
arduino-cli core install esp32:esp32
arduino-cli lib install "GFX Library for Arduino" AnimatedGIF ArduinoJson
```

Liegt `arduino-cli` nicht im Pfad, den vollen Pfad verwenden, zum Beispiel `& 'C:\Users\chris\arduino-cli\arduino-cli.exe'`.

## 3. Firmware flashen

Sketch und Ordner heißen beide `kito`. So klonen:

```powershell
git clone https://github.com/schris88/kito.git
cd kito
```

Board per USB-C anschließen und den Port ablesen:

```powershell
arduino-cli board list
```

Kompilieren und hochladen. `COM12` durch den Port aus der Liste ersetzen. `FlashSize=8M` ist nötig, sonst passt die Firmware nicht auf das Board. `CDCOnBoot=cdc` lässt die USB-Schnittstelle nach dem Start sichtbar. `PartitionScheme=custom` nutzt die [`partitions.csv`](partitions.csv) im Sketch-Ordner (7 MB App, ohne zweiten OTA-Slot). `--build-property upload.maximum_size=7340032` lässt `arduino-cli` die echte App-Größe prüfen. In der Arduino IDE: **Tools → Partition Scheme → Custom**. `nvs` bleibt unverändert, gespeichertes WLAN bleibt erhalten.

```powershell
$fqbn = "esp32:esp32:esp32c6:CDCOnBoot=cdc,FlashSize=8M,PartitionScheme=custom"
arduino-cli compile --fqbn $fqbn --build-property upload.maximum_size=7340032 .
arduino-cli upload -p COM12 --fqbn $fqbn .
```

Startet der Upload nicht, **BOOT** gedrückt halten, kurz **RESET** tippen, **BOOT** loslassen und den Upload erneut starten.

## 4. Handy verbinden und WLAN eintragen

Nach dem ersten Flash ist noch kein WLAN gespeichert. Das Display zeigt dann links die Schritte und rechts den QR-Code:

1. verbinde dich mit **Kito-Setup**
2. scanne den **QR-Code** (öffnet `http://192.168.4.1`)

Kito öffnet dafür ein eigenes offenes WLAN. Am Handy:

1. WLAN-Einstellungen öffnen.
2. Das Netz **Kito-Setup** wählen. Es hat kein Passwort.
3. Die Meldung „kein Internet“ stehen lassen und verbunden bleiben (Android: „Trotzdem verwenden“, iPhone: „Ohne Internet verwenden“). Sonst trennt das Handy das Netz wieder.
4. Den QR-Code auf dem Display scannen. Oft öffnet sich die Einrichtungsseite auch von allein. Sonst im Browser `http://192.168.4.1` aufrufen.
5. Name (SSID) und Passwort des Heimnetzes eintragen. Im selben Formular Lesen und Mathe einstellen.
6. **Speichern** tippen.

Die Seite bestätigt das Speichern. Kito merkt sich das Netz und verbindet sich. Beim nächsten Einschalten entfällt dieser Schritt.

Das Portal wartet fünf Minuten. Ein langer Druck aufs Ohr (etwa 1,4 s) beendet es früher. Ist bis dahin nichts gespeichert und noch kein Netz hinterlegt, einfach neu starten.

WLAN und Lernstand später ändern: das Ohr **15 Sekunden** gedrückt halten. Ab etwa 3 Sekunden läuft ein Balken am Displayrand mit, die Restsekunden stehen in der Mitte. Die gespeicherten WLAN-Daten bleiben, außer du trägst neue ein. Ein leeres Passwortfeld lässt das alte Passwort stehen. Alternativ seriell `wifi setup`. `wifi forget` löscht nur das WLAN. Seriell `mem` zeigt freien Heap, den bisherigen Minimalwert und den größten freien Block. Dieselben Werte schreibt Kito beim Start, nach dem Abschalten des WLANs, im Setup-Portal und beim Start jedes Spiels.

```powershell
arduino-cli monitor -p COM12 -c baudrate=115200
```

### Lesen im Portal

Die Einheiten folgen der Karibu-Tafel „Schreib-Ufo“, aber frei schaltbar, ohne feste Reihenfolge:

- Vokale: O I U A E
- Doppellaute: AU EI EU
- Umlaute: Ü Ö Ä
- Konsonanten: M L S W R F N T H D SCH K Z P G J CH B
- Weitere: C Q V X Y ß

Werkseinstellung, solange nichts gespeichert ist: nur O I U A E und M L S W R N P. Alles andere ist aus. Schon gespeicherte Einstellungen bleiben.

**alle an** / **alle aus** schaltet alles. Ein Wort erscheint nur, wenn jede Einheit an ist. Geprüft wird gierig: zuerst SCH, dann CH, AU, EI, EU, sonst ein Buchstabe. `Schule` braucht SCH, U, L, E. `Eis` braucht EI, S. `Bauch` braucht B, AU, CH. IE ist I plus E.

Zusätzlich:

- **Silben pro Wort:** Minimum und Maximum 1–4, Standard 1–3.
- **Silbenlänge:** kurz = nur offene Silben wie Ma, O, Schu, Rei. mittel = zusätzlich geschlossene Silben mit einem Endkonsonanten wie Mal, Tisch. lang = auch Konsonantenhäufungen wie Blu, Stra. Ein Dehnungs-h direkt nach dem Vokal zählt nicht als Endkonsonant (`Hah`). Doppelte Konsonanten bleiben in ihrer Silbe (`Son-ne` = `Son` + `ne`).
- **Quatschwörter:** aus / ein bisschen / viel / nur Quatschwörter. Standard ist ein bisschen (etwa jedes vierte Wort). Ein kleiner Stern oben rechts markiert ein Quatschwort. Die Silben sind wie bei echten Wörtern abwechselnd blau und rot. Wenn zu wenige echte Wörter passen, füllt Kito mit Quatschwörtern auf, sofern mindestens ein Vokal und ein Konsonant an sind. Sonst erscheint ein Hinweis, die Buchstaben am Handy einzustellen.

Die Seite zeigt live, wie viele echte Wörter zur aktuellen Auswahl passen.

### Mathe im Portal

Zahlenraum 5/10/20/50/100, Rechenarten + − · :, ohne Null, Zehnerübergang. Mindestens eine Rechenart muss angehakt sein.

```powershell
arduino-cli monitor -p COM12 -c baudrate=115200
```

## 5. Bedienung

Eine Seite, DIN A4: [kito-bedienung.pdf](kito-bedienung.pdf).

Die Taste ist das **Ohr auf der Seite des USB-Steckers**.

- **Kurzer Klick** wechselt den Bildschirm: Augen, Stundenplan, Wetter, Zahnputz, wieder Augen.
- **Langer Klick** (etwa eine Sekunde) öffnet die **textfreie Spielauswahl** mit drei großen Symbolkarten (Buch + Silbenbögen für Lesen, `+ − =` für Mathe, Katze + Wollknäuel für das Laufspiel). Ein **kurzer Klick** wechselt die markierte Karte. Ein **langer Klick** startet den gewählten Modus.
- **15 Sekunden halten** öffnet das Setup-Portal. Das geht auch nachts und in den Spielen. Die normalen langen Klicks bleiben, weil Kito den Druck weiterzählt.
- Im Lesespiel holt ein kurzer Klick das nächste Wort. Im Mathespiel zeigt der erste kurze Klick die Lösung, der nächste kurze Klick die nächste Aufgabe. Im Katzenspiel springt die Katze schon beim Drücken (Tag/Nacht-Wechsel alle 700 Punkte); bei Game Over startet ein kurzer Klick neu. Ein langer Klick beendet jeden Spielmodus (im Katzenspiel 1,4 s halten).
- **Zahnputz:** Die Seite startet sofort und zeigt nur das Gebiss, die Zahnbürste und den Randbalken. Es gibt keine Schrift und keine Countdownzahl. Drei Minuten lang wechselt der Bereich alle 30 Sekunden ohne Pause: Kauflächen oben, Kauflächen unten, Innen oben, Innen unten, Außen oben, Außen unten. Bei Kauflächen und Innen ist das Gebiss offen, bei Außen geschlossen. Die Zahnbürste sitzt jeweils auf, in oder vor den Zähnen. Der Balken am Displayrand wird im Uhrzeigersinn weniger. Ein kurzer Klick bricht das Putzen ab und geht zu den Augen, auch während der Cheer-Animation. Langer Klick und 15 Sekunden halten funktionieren wie auf den anderen Seiten. Nach dem Ende läuft eine Cheer-Animation, dann geht es zurück zu den Augen. Nachts bleibt der Timer hell und wird nicht vom Schlafbild unterbrochen.
- Die PDF [`kito-bedienung.pdf`](kito-bedienung.pdf) beschreibt noch den älteren Lesemodus. Maßgeblich ist diese Anleitung.
