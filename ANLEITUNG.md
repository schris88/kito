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
5. Name (SSID) und Passwort des Heimnetzes eintragen.
6. **Connect** tippen.

Die Seite bestätigt das Speichern. Kito merkt sich das Netz und verbindet sich. Beim nächsten Einschalten entfällt dieser Schritt.

Das Portal wartet fünf Minuten. Ist bis dahin nichts gespeichert, einfach neu starten: solange kein Netz gespeichert ist, erscheint es wieder.

WLAN später ändern: serielle Konsole mit 115200 Baud öffnen, `wifi forget` senden und neu starten. `wifi setup` öffnet das Portal sofort, ohne Neustart.

```powershell
arduino-cli monitor -p COM12 -c baudrate=115200
```

## 5. Bedienung

Eine Seite, DIN A4: [kito-bedienung.pdf](kito-bedienung.pdf).

Die Taste ist das **Ohr auf der Seite des USB-Steckers**.

- **Kurzer Klick** wechselt den Bildschirm: Augen, Stundenplan, Wetter, wieder Augen.
- **Langer Klick** (etwa eine Sekunde) öffnet die **textfreie Spielauswahl** mit drei großen Symbolkarten (Buch + Silbenbögen für Lesen, `+ − =` für Mathe, Katze + Wollknäuel für das Laufspiel). Ein **kurzer Klick** wechselt die markierte Karte. Ein **langer Klick** startet den gewählten Modus.
- Im Lesespiel holt ein kurzer Klick das nächste Wort. Im Mathespiel zeigt der erste kurze Klick die Lösung, der nächste kurze Klick die nächste Aufgabe. Im Katzenspiel springt die Katze schon beim Drücken (Tag/Nacht-Wechsel alle 700 Punkte); bei Game Over startet ein kurzer Klick neu. Ein langer Klick beendet jeden Spielmodus (im Katzenspiel 1,4 s halten).
- Die PDF [`kito-bedienung.pdf`](kito-bedienung.pdf) beschreibt noch den älteren Lesemodus. Maßgeblich ist diese Anleitung.
