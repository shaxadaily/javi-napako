"""Pomožne funkcije za generiranje QR kod in celotnih nalepk opreme."""
import base64
import os
import textwrap
from io import BytesIO

import qrcode
from django.conf import settings
from PIL import Image, ImageDraw, ImageFont

FONT_DIR = os.path.join(settings.BASE_DIR, 'static', 'fonts')
_FONT_BOLD_PATH = os.path.join(FONT_DIR, 'IBMPlexMono-Bold.ttf')
_FONT_REGULAR_PATH = os.path.join(FONT_DIR, 'IBMPlexMono-Regular.ttf')

INK = (20, 24, 27)
ALERT = (196, 41, 26)
STEEL = (74, 86, 92)
LINE = (215, 217, 210)


def _font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        # Če pisave iz nekega razloga ni na voljo, uporabi privzeto Pillow
        # pisavo, da generiranje nalepke vseeno ne spodleti.
        return ImageFont.load_default()


def _text_size(draw, text, font):
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def qr_data_uri(text: str, box_size: int = 6, border: int = 2) -> str:
    """Vrne SAMO QR kodo (brez besedila) kot base64 PNG data URI."""
    img = qrcode.make(text, box_size=box_size, border=border)
    buffer = BytesIO()
    img.save(buffer, format='PNG')
    encoded = base64.b64encode(buffer.getvalue()).decode('ascii')
    return f'data:image/png;base64,{encoded}'


def sticker_data_uri(url: str, name: str, room_label: str, code: str,
                      box_size: int = 6, border: int = 2) -> str:
    """Sestavi celotno nalepko — QR kodo, napis "JAVI NAPAKO", ime opreme,
    sobo in oznako — v EN sam PNG. To je slika, ki se dejansko natisne in
    prilepi na opremo, zato mora vsebovati vse potrebno besedilo, ne samo
    gole QR kode."""
    qr_img = qrcode.make(url, box_size=box_size, border=border).convert('RGB')

    padding = 22
    gap = 12
    font_title = _font(_FONT_BOLD_PATH, 21)
    font_sub = _font(_FONT_REGULAR_PATH, 14)
    font_code = _font(_FONT_BOLD_PATH, 13)

    subtitle = f'{name} · {room_label}' if room_label else name
    sub_lines = textwrap.wrap(subtitle, width=26)[:2] or [subtitle]

    probe = Image.new('RGB', (10, 10))
    probe_draw = ImageDraw.Draw(probe)

    title_w, title_h = _text_size(probe_draw, 'JAVI NAPAKO', font_title)
    sub_sizes = [_text_size(probe_draw, line, font_sub) for line in sub_lines]
    code_w, code_h = _text_size(probe_draw, code, font_code)

    content_width = max(qr_img.width, title_w, max(w for w, h in sub_sizes), code_w)
    canvas_width = content_width + padding * 2
    canvas_height = (
        padding + qr_img.height + gap
        + title_h + 8
        + sum(h for _, h in sub_sizes) + (len(sub_lines) - 1) * 4 + 8
        + code_h + padding
    )

    canvas = Image.new('RGB', (canvas_width, canvas_height), 'white')
    draw = ImageDraw.Draw(canvas)

    # Črtkan rob, ki ponazarja rezalno linijo nalepke.
    dash, x0, y0, x1, y1 = 6, 4, 4, canvas_width - 5, canvas_height - 5
    for x in range(x0, x1, dash * 2):
        draw.line([(x, y0), (min(x + dash, x1), y0)], fill=LINE, width=1)
        draw.line([(x, y1), (min(x + dash, x1), y1)], fill=LINE, width=1)
    for y in range(y0, y1, dash * 2):
        draw.line([(x0, y), (x0, min(y + dash, y1))], fill=LINE, width=1)
        draw.line([(x1, y), (x1, min(y + dash, y1))], fill=LINE, width=1)

    y = padding
    canvas.paste(qr_img, ((canvas_width - qr_img.width) // 2, y))
    y += qr_img.height + gap

    draw.text(((canvas_width - title_w) // 2, y), 'JAVI NAPAKO', font=font_title, fill=INK)
    y += title_h + 8

    for line, (w, h) in zip(sub_lines, sub_sizes):
        draw.text(((canvas_width - w) // 2, y), line, font=font_sub, fill=STEEL)
        y += h + 4
    y += 4

    draw.text(((canvas_width - code_w) // 2, y), code, font=font_code, fill=ALERT)

    buffer = BytesIO()
    canvas.save(buffer, format='PNG')
    encoded = base64.b64encode(buffer.getvalue()).decode('ascii')
    return f'data:image/png;base64,{encoded}'
