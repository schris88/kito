"""One-page Kito button guide: short click cycles screens, long click toggles reading mode."""

import io
import os

from PIL import Image, ImageOps
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "kito-bedienung.pdf")
PHOTO = os.path.join(ROOT, "product-eyes.jpg")

W, H = A4
INK = (0.14, 0.11, 0.09)
MUTED = (0.38, 0.33, 0.28)
BLUE = (0.12, 0.36, 0.78)
BLUE_SOFT = (0.90, 0.94, 0.99)
RED = (0.78, 0.20, 0.22)
RED_SOFT = (0.99, 0.92, 0.91)
PAPER = (0.985, 0.965, 0.945)
CARD = (1, 1, 1)
LINE = (0.89, 0.85, 0.80)


def rgb(c, color):
    c.setFillColorRGB(*color)


def stroke(c, color):
    c.setStrokeColorRGB(*color)


def round_rect(c, x, y, w, h, r, fill, border=None, sw=1):
    c.saveState()
    rgb(c, fill)
    if border:
        stroke(c, border)
        c.setLineWidth(sw)
        c.roundRect(x, y, w, h, r, fill=1, stroke=1)
    else:
        stroke(c, fill)
        c.roundRect(x, y, w, h, r, fill=1, stroke=0)
    c.restoreState()


def photo_reader():
    im = ImageOps.exif_transpose(Image.open(PHOTO)).convert("RGB")
    # Cat sits in the upper half; keep the USB-side ear in frame and drop the table.
    w, h = im.size
    im = im.crop((int(w * 0.08), int(h * 0.13), int(w * 0.94), int(h * 0.68)))
    im.thumbnail((900, 900), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=85)
    buf.seek(0)
    return ImageReader(buf), im.size


def chip(c, x, y, text, fill, fg):
    size = 12
    pad_x = 12
    h = 28
    tw = c.stringWidth(text, "Helvetica-Bold", size)
    w = tw + pad_x * 2
    round_rect(c, x, y, w, h, 8, fill)
    rgb(c, fg)
    c.setFont("Helvetica-Bold", size)
    c.drawString(x + pad_x, y + 9, text)
    return w


def arrow(c, x, y, color):
    c.saveState()
    rgb(c, color)
    p = c.beginPath()
    p.moveTo(x, y + 6)
    p.lineTo(x + 11, y + 14)
    p.lineTo(x, y + 22)
    p.close()
    c.drawPath(p, fill=1, stroke=0)
    c.restoreState()
    return 16


def flow(c, labels, y, fill, fg, arrow_color):
    size = 12
    widths = []
    for text in labels:
        widths.append(c.stringWidth(text, "Helvetica-Bold", size) + 24)
    gap = 16
    total = sum(widths) + gap * (len(labels) - 1)
    x = (W - total) / 2
    for i, text in enumerate(labels):
        chip(c, x, y, text, fill, fg)
        x += widths[i]
        if i < len(labels) - 1:
            x += 2
            arrow(c, x, y, arrow_color)
            x += gap - 2
    return y


def main():
    c = canvas.Canvas(OUT, pagesize=A4)
    c.setTitle("Kito Bedienung")
    c.setAuthor("Kito")
    rgb(c, PAPER)
    c.rect(0, 0, W, H, fill=1, stroke=0)

    margin = 36
    photo, (pw, ph) = photo_reader()
    ph_box = 176
    pw_box = ph_box * pw / ph
    photo_x = W - margin - pw_box
    photo_y = H - 36 - ph_box
    c.saveState()
    c.setFillColorRGB(1, 1, 1)
    c.setStrokeColorRGB(*LINE)
    c.setLineWidth(1)
    c.roundRect(photo_x - 6, photo_y - 6, pw_box + 12, ph_box + 12, 12, fill=1, stroke=1)
    c.restoreState()
    c.drawImage(photo, photo_x, photo_y, pw_box, ph_box, mask="auto")

    rgb(c, INK)
    c.setFont("Helvetica-Bold", 36)
    c.drawString(margin, H - 78, "Kito")
    c.setFont("Helvetica", 13)
    rgb(c, MUTED)
    text_w = photo_x - margin - 18
    y = H - 108
    for line in (
        "Die Taste ist das Ohr auf der",
        "Seite des USB-Steckers.",
        "Ein Klick wechselt den Bildschirm.",
        "Ein langer Klick wechselt in den",
        "Lesemodus und beendet ihn wieder.",
    ):
        c.drawString(margin, y, line)
        y -= 18

    card_x = margin
    card_w = W - margin * 2

    # Short click
    top = photo_y - 22
    h1 = 210
    y1 = top - h1
    round_rect(c, card_x, y1, card_w, h1, 14, CARD, LINE, 1)
    c.setFillColorRGB(*BLUE)
    c.circle(card_x + 40, y1 + h1 - 42, 16, fill=1, stroke=0)
    c.setFillColorRGB(1, 1, 1)
    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(card_x + 40, y1 + h1 - 48, "1")
    rgb(c, BLUE)
    c.setFont("Helvetica-Bold", 18)
    c.drawString(card_x + 68, y1 + h1 - 40, "Kurzer Klick")
    rgb(c, INK)
    c.setFont("Helvetica", 13)
    c.drawString(card_x + 68, y1 + h1 - 62, "Tippen und loslassen. Der Bildschirm wechselt.")
    flow(
        c,
        ["Augen", "Stundenplan", "Wetter", "Augen"],
        y1 + 86,
        BLUE_SOFT,
        BLUE,
        BLUE,
    )
    rgb(c, MUTED)
    c.setFont("Helvetica", 11)
    c.drawString(
        card_x + 68,
        y1 + 48,
        "Stundenplan und Wetter gehen nach 30 Sekunden allein",
    )
    c.drawString(card_x + 68, y1 + 32, "zu den Augen zurück.")

    # Long click
    h2 = 268
    y2 = y1 - 16 - h2
    round_rect(c, card_x, y2, card_w, h2, 14, CARD, LINE, 1)
    c.setFillColorRGB(*RED)
    c.circle(card_x + 40, y2 + h2 - 42, 16, fill=1, stroke=0)
    c.setFillColorRGB(1, 1, 1)
    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(card_x + 40, y2 + h2 - 48, "2")
    rgb(c, RED)
    c.setFont("Helvetica-Bold", 18)
    c.drawString(card_x + 68, y2 + h2 - 40, "Langer Klick")
    rgb(c, INK)
    c.setFont("Helvetica", 13)
    c.drawString(card_x + 68, y2 + h2 - 64, "Etwa eine Sekunde gedrückt halten.")
    c.drawString(card_x + 68, y2 + h2 - 84, "Das wechselt in den Lesemodus.")
    c.drawString(card_x + 68, y2 + h2 - 104, "Noch einmal lang: der Lesemodus ist zu Ende,")
    c.drawString(card_x + 68, y2 + h2 - 124, "Kito zeigt wieder die Augen.")

    note_x = card_x + 28
    note_w = card_w - 56
    note_y = y2 + 36
    round_rect(c, note_x, note_y, note_w, 52, 8, RED_SOFT)
    rgb(c, RED)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(note_x + 14, note_y + 30, "Im Lesemodus")
    rgb(c, INK)
    c.setFont("Helvetica", 12)
    c.drawString(note_x + 14, note_y + 12, "Ein kurzer Klick zeigt das nächste Wort, keinen anderen Bildschirm.")

    rgb(c, MUTED)
    c.setFont("Helvetica", 10)
    foot = y2 - 28
    c.drawString(
        margin,
        foot,
        "Ohne weiteren Druck endet der Lesemodus nach 3 Minuten. Nachts schläft Kito;",
    )
    c.drawString(margin, foot - 14, "ein kurzer Klick auf die Augen weckt Kito zuerst.")

    c.showPage()
    c.save()
    print(OUT)


if __name__ == "__main__":
    main()
