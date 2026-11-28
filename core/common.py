"""Shared helpers: paths, fonts, easing, colours."""
import math
import os
import random
import hashlib
from pathlib import Path

import skia

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
CACHE = ROOT / "cache"
OUT = ROOT / "out"
INK = 0xFF2A1D17

_fonts = {}


def font(weight="ExtraBold", size=100):
    if weight not in _fonts:
        path = ASSETS / "fonts" / f"Montserrat-{weight}.ttf"
        tf = skia.Typeface.MakeFromFile(str(path)) if path.exists() else None
        if tf is None:
            tf = skia.Typeface.MakeFromName("DejaVu Sans", skia.FontStyle.Bold())
        _fonts[weight] = tf
    f = skia.Font(_fonts[weight], size)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    return f


def hexc(s, alpha=255):
    """'#RRGGBB' -> skia colour int."""
    if isinstance(s, int):
        return s
    s = s.lstrip("#")
    if len(s) == 3:
        s = "".join(ch * 2 for ch in s)
    r, g, b = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
    return skia.ColorSetARGB(alpha, r, g, b)


def shade(c, f):
    """Darken (f<1) or lighten (f>1) a skia colour."""
    a = skia.ColorGetA(c)
    r, g, b = skia.ColorGetR(c), skia.ColorGetG(c), skia.ColorGetB(c)
    if f < 1:
        r, g, b = int(r * f), int(g * f), int(b * f)
    else:
        k = f - 1
        r, g, b = int(r + (255 - r) * k), int(g + (255 - g) * k), int(b + (255 - b) * k)
    return skia.ColorSetARGB(a, min(255, r), min(255, g), min(255, b))


def with_alpha(c, a):
    return skia.ColorSetARGB(int(max(0, min(255, a))), skia.ColorGetR(c), skia.ColorGetG(c), skia.ColorGetB(c))


def paint(color, stroke=None, alpha=None):
    p = skia.Paint(AntiAlias=True, Color=color)
    if alpha is not None:
        p.setAlphaf(alpha)
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(stroke)
        p.setStrokeCap(skia.Paint.kRound_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    return p


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def ease_in_out(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_out_back(t, s=1.7):
    t = clamp(t) - 1
    return t * t * ((s + 1) * t + s) + 1


def spring(t, freq=4.0, damp=6.0):
    """0 -> 1 with a little overshoot."""
    if t <= 0:
        return 0.0
    return 1 - math.exp(-damp * t) * math.cos(freq * 2 * math.pi * t * 0.5)


def seeded(*parts):
    h = hashlib.md5("|".join(map(str, parts)).encode()).hexdigest()
    return random.Random(int(h[:12], 16))


def noise1(x, seed=0):
    """Cheap smooth 1D value noise in [-1,1]."""
    i = math.floor(x)
    f = x - i
    def h(n):
        n = (n * 374761393 + seed * 668265263) & 0xFFFFFFFF
        n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
        return ((n & 0xFFFF) / 0xFFFF) * 2 - 1
    u = f * f * (3 - 2 * f)
    return lerp(h(i), h(i + 1), u)


def ensure_dirs():
    for d in (CACHE, OUT):
        os.makedirs(d, exist_ok=True)


def text_width(f, s):
    return f.measureText(s)


def draw_text_outlined(canvas, s, x, y, f, fill, outline=0xFF000000, stroke=12, align="center", shadow=True):
    w = f.measureText(s)
    if align == "center":
        x -= w / 2
    elif align == "right":
        x -= w
    blob = skia.TextBlob.MakeFromString(s, f)
    if shadow:
        sp = paint(with_alpha(outline, 140))
        canvas.drawTextBlob(blob, x + stroke * 0.35, y + stroke * 0.6, sp)
    if stroke:
        canvas.drawTextBlob(blob, x, y, paint(outline, stroke=stroke))
    canvas.drawTextBlob(blob, x, y, paint(fill))
    return w


def wrap_text(f, text, max_w):
    if "\n" in text:  # an explicit line break always starts a new line (lists on signs, calendars...)
        return [l for part in text.split("\n") for l in wrap_text(f, part, max_w)]
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if f.measureText(t) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines
