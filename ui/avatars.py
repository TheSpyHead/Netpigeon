import colorsys
import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFont
_CACHE = {}

def _initials(name):
    parts = [p for p in name.replace('_', ' ').split() if p]
    if not parts:
        return '?'
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[1][0]).upper()

def _hue_for(name):
    return hash(name) % 360 / 360.0

def avatar_image(name, size=40):
    key = (name, size)
    if key in _CACHE:
        return _CACHE[key]
    scale = 4
    s = size * scale
    img = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    h = _hue_for(name or '?')
    r1, g1, b1 = [int(c * 255) for c in colorsys.hls_to_rgb(h, 0.58, 0.55)]
    d.ellipse([0, 0, s - 1, s - 1], fill=(r1, g1, b1, 255))
    text = _initials(name or '?')
    try:
        fnt = ImageFont.truetype('Arial.ttf', int(s * 0.42))
    except OSError:
        fnt = ImageFont.load_default()
    bbox = d.textbbox((0, 0), text, font=fnt)
    tw, th = (bbox[2] - bbox[0], bbox[3] - bbox[1])
    d.text(((s - tw) / 2 - bbox[0], (s - th) / 2 - bbox[1]), text, font=fnt, fill=(255, 255, 255, 235))
    img = img.resize((size, size), Image.LANCZOS)
    cimg = ctk.CTkImage(light_image=img, dark_image=img, size=(size, size))
    _CACHE[key] = cimg
    return cimg
