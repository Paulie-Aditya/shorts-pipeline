"""Prop library shared by all styles. Each prop draws with its origin at the
bottom-centre (sitting on the ground) and returns its height.

Text props (sign, billboard, tv, phone, counter, letter, banner, screen) render
real text on the object, so numbers and messages live inside the world.
"""
import math

import skia

from .common import clamp, ease_out, font, hexc, paint, shade, wrap_text
from .rig import oval_path, poly_path, rrect_path, shape


def _text_block(cv, pen, text, cx, cy, max_w, max_h, color, weight="Black", min_size=18):
    if not text:
        return
    size = max_h * 0.8
    while size > min_size:
        f = font(weight, size)
        lines = wrap_text(f, text, max_w)
        if len(lines) * size * 1.08 <= max_h and all(f.measureText(l) <= max_w for l in lines):
            break
        size *= 0.92
    f = font(weight, size)
    lines = wrap_text(f, text, max_w)
    total = len(lines) * size * 1.08
    y = cy - total / 2 + size * 0.82
    for l in lines:
        cv.drawString(l, cx - f.measureText(l) / 2, y, f, paint(pen.col(color) if pen.mode == "color" else (hexc(color) if isinstance(color, str) else color)))
        y += size * 1.08


def count_text(p, k):
    """Template like 'LIES: {n}' rolling from count_from to count_to as k goes 0->1."""
    tmpl = p.get("text", "{n}")
    if "count_to" not in p:
        return tmpl.replace("{n}", str(p.get("count_from", "")))
    a, b = float(p.get("count_from", 0)), float(p["count_to"])
    v = a + (b - a) * ease_out(k)
    dec = int(p.get("decimals", 0))
    s = f"{v:,.{dec}f}"
    return tmpl.replace("{n}", s)


def prop_sign(cv, pen, p, t, k):
    w, h = 300 * p.get("w", 1), 190 * p.get("h", 1)
    cv.drawRect(skia.Rect.MakeXYWH(-10, -h - 150, 20, h + 150), pen.fill("#7A5A3C"))
    cv.drawRect(skia.Rect.MakeXYWH(-10, -h - 150, 20, h + 150), pen.line(0.6))
    shape(cv, pen, rrect_path(-w / 2, -h - 150 - h * 0.6, w, h, 14), p.get("color", "#FFF4D6"))
    _text_block(cv, pen, count_text(p, k), 0, -150 - h * 1.1, w * 0.86, h * 0.8, p.get("ink", "#2A1D17" if pen.mode == "color" else 0xFF111111))
    return h * 1.6 + 150


def prop_billboard(cv, pen, p, t, k):
    w, h = 620 * p.get("w", 1), 340 * p.get("h", 1)
    for x in (-w * 0.32, w * 0.32):
        shape(cv, pen, rrect_path(x - 14, -420, 28, 420, 4), "#6B6B78")
    shape(cv, pen, rrect_path(-w / 2, -420 - h, w, h, 16), p.get("color", "#FFFFFF"))
    _text_block(cv, pen, count_text(p, k), 0, -420 - h / 2, w * 0.86, h * 0.8, p.get("ink", "#D33A2C"))
    return 420 + h


def prop_tv(cv, pen, p, t, k):
    w, h = 340 * p.get("w", 1), 230 * p.get("h", 1)
    shape(cv, pen, rrect_path(-w * 0.35, -60, w * 0.7, 60, 8), "#4A3A2E")
    shape(cv, pen, rrect_path(-w / 2, -60 - h, w, h, 18), "#2B2B33")
    scr = p.get("screen", "#3A7BD5")
    shape(cv, pen, rrect_path(-w / 2 + 16, -60 - h + 16, w - 32, h - 32, 10), scr, 0.4)
    _text_block(cv, pen, count_text(p, k), 0, -60 - h / 2, w * 0.8, h * 0.62, p.get("ink", "#FFFFFF"))
    return h + 60


def prop_screen(cv, pen, p, t, k):  # wall screen / monitor without stand
    w, h = 420 * p.get("w", 1), 250 * p.get("h", 1)
    shape(cv, pen, rrect_path(-w / 2, -h, w, h, 14), "#202028")
    shape(cv, pen, rrect_path(-w / 2 + 14, -h + 14, w - 28, h - 28, 8), p.get("screen", "#1F9D55"), 0.4)
    _text_block(cv, pen, count_text(p, k), 0, -h / 2, w * 0.82, h * 0.6, p.get("ink", "#FFFFFF"))
    return h


def prop_phone(cv, pen, p, t, k):
    w, h = 120 * p.get("w", 1), 210 * p.get("h", 1)
    shape(cv, pen, rrect_path(-w / 2, -h, w, h, 20), "#1C1C22")
    shape(cv, pen, rrect_path(-w / 2 + 9, -h + 16, w - 18, h - 32, 10), p.get("screen", "#E9F1FF"), 0.3)
    _text_block(cv, pen, count_text(p, k), 0, -h / 2, w * 0.75, h * 0.6, p.get("ink", "#1C1C22"), weight="ExtraBold", min_size=10)
    return h


def prop_laptop(cv, pen, p, t, k):
    w = 300 * p.get("w", 1)
    shape(cv, pen, rrect_path(-w / 2, -190, w, 175, 12), "#55606E")
    shape(cv, pen, rrect_path(-w / 2 + 12, -178, w - 24, 150, 6), p.get("screen", "#3A7BD5"), 0.3)
    _text_block(cv, pen, count_text(p, k), 0, -103, w * 0.8, 110, p.get("ink", "#FFFFFF"))
    shape(cv, pen, poly_path([(-w * 0.58, 0), (w * 0.58, 0), (w * 0.5, -18), (-w * 0.5, -18)]), "#8C96A3")
    return 190


def prop_counter(cv, pen, p, t, k):
    w, h = 380 * p.get("w", 1), 150 * p.get("h", 1)
    y0 = -h - p.get("pole", 0)
    if p.get("pole"):
        cv.drawRect(skia.Rect.MakeXYWH(-8, -p["pole"], 16, p["pole"]), pen.fill("#555"))
    shape(cv, pen, rrect_path(-w / 2, y0, w, h, 16), "#16161C")
    _text_block(cv, pen, count_text(p, k), 0, y0 + h / 2, w * 0.86, h * 0.66, p.get("ink", "#FF4D4D"), weight="Black")
    return h + p.get("pole", 0)


def prop_cash(cv, pen, p, t, k):
    n = int(p.get("stacks", 3))
    for i in range(n):
        x = (i - (n - 1) / 2) * 95
        for j in range(4):
            shape(cv, pen, rrect_path(x - 45, -24 - j * 22, 90, 24, 4), "#5DBB63", 0.5)
        cv.drawCircle(x, -24 - 3 * 22 + 12, 8, pen.fill("#2F7A36"))
    return 110


def prop_moneybag(cv, pen, p, t, k):
    shape(cv, pen, oval_path(0, -80, 80, 80), "#C9A06A")
    shape(cv, pen, poly_path([(-30, -150), (30, -150), (45, -185), (-45, -185)]), "#C9A06A")
    f = font("Black", 90)
    cv.drawString("$", -f.measureText("$") / 2, -50, f, pen.fill("#2F7A36"))
    return 185


def prop_coin(cv, pen, p, t, k):
    sx = abs(math.cos(t * 4)) if p.get("spin") else 1
    shape(cv, pen, oval_path(0, -60, 60 * max(0.15, sx), 60), "#FFC928")
    return 120


def prop_gift(cv, pen, p, t, k):
    c = p.get("color", "#E8344E")
    shape(cv, pen, rrect_path(-80, -150, 160, 150, 8), c)
    cv.drawRect(skia.Rect.MakeXYWH(-14, -150, 28, 150), pen.fill("#FFD21F"))
    shape(cv, pen, rrect_path(-92, -175, 184, 36, 8), shade(hexc(c), 0.85))
    for side in (-1, 1):
        shape(cv, pen, oval_path(side * 30, -195, 34, 20), "#FFD21F", 0.6)
    return 210


def prop_cake(cv, pen, p, t, k):
    shape(cv, pen, rrect_path(-120, -110, 240, 110, 16), "#F7C6D9")
    shape(cv, pen, rrect_path(-130, -125, 260, 30, 14), "#FFFFFF")
    n = int(p.get("candles", 3))
    for i in range(n):
        x = (i - (n - 1) / 2) * 50
        shape(cv, pen, rrect_path(x - 7, -175, 14, 52, 4), "#7EC8FF", 0.5)
        fl = 1 + 0.15 * math.sin(t * 20 + i)
        cv.drawOval(skia.Rect.MakeXYWH(x - 8, -200 * fl + 18, 16, 26 * fl), paint(0xFFFFB020))
    return 200


def prop_trophy(cv, pen, p, t, k):
    g = "#FFC928"
    shape(cv, pen, rrect_path(-70, -40, 140, 40, 6), "#5A4636")
    shape(cv, pen, rrect_path(-16, -110, 32, 75, 6), g)
    cup = skia.Path()
    cup.moveTo(-85, -250)
    cup.lineTo(85, -250)
    cup.quadTo(80, -110, 0, -105)
    cup.quadTo(-80, -110, -85, -250)
    cup.close()
    for side in (-1, 1):
        cv.drawArc(skia.Rect.MakeXYWH(side * 85 - 32, -235, 64, 80), -90 if side > 0 else 90, 180, False, paint(pen.ink, stroke=24))
        cv.drawArc(skia.Rect.MakeXYWH(side * 85 - 32, -235, 64, 80), -90 if side > 0 else 90, 180, False, paint(pen.col(g), stroke=12))
    shape(cv, pen, cup, g, shade_side=1)
    if p.get("text"):
        _text_block(cv, pen, p["text"], 0, -20, 120, 28, "#FFC928")
    return 250


def prop_pizza(cv, pen, p, t, k):
    shape(cv, pen, oval_path(0, -70, 120, 70), "#E3A64B")
    shape(cv, pen, oval_path(0, -72, 100, 56), "#E8473A", 0.4)
    for (x, y) in [(-40, -90), (30, -60), (50, -95), (-20, -50), (0, -100)]:
        shape(cv, pen, oval_path(x, y, 14, 10), "#9B2B2B", 0.3)
    return 140


def prop_burger(cv, pen, p, t, k):
    shape(cv, pen, rrect_path(-100, -40, 200, 40, 20), "#D9913D")
    shape(cv, pen, rrect_path(-108, -62, 216, 26, 10), "#6B3A1F")
    shape(cv, pen, rrect_path(-112, -78, 224, 18, 9), "#5DBB63", 0.5)
    p2 = skia.Path()
    p2.addArc(skia.Rect.MakeLTRB(-104, -170, 104, -50), 180, 180)
    p2.close()
    shape(cv, pen, p2, "#E3A64B")
    return 170


def prop_car(cv, pen, p, t, k):
    c = p.get("color", "#E8344E")
    w = 520 * p.get("w", 1)
    body = rrect_path(-w / 2, -150, w, 100, 40)
    cab = skia.Path()
    cab.moveTo(-w * 0.28, -150)
    cab.lineTo(-w * 0.18, -245)
    cab.lineTo(w * 0.18, -245)
    cab.lineTo(w * 0.3, -150)
    cab.close()
    shape(cv, pen, cab, c)
    for x0, x1 in ((-w * 0.2, -w * 0.02), (w * 0.02, w * 0.22)):
        shape(cv, pen, poly_path([(x0, -160), (x0 + 15, -230), (x1 - 5, -230), (x1, -160)]), "#BFE6FF", 0.5)
    shape(cv, pen, body, c, shade_side=1)
    rot = t * 8 if p.get("moving") else 0
    for x in (-w * 0.3, w * 0.3):
        shape(cv, pen, oval_path(x, -45, 48, 48), "#222")
        cv.drawCircle(x, -45, 20, pen.fill("#BBB"))
        cv.drawLine(x, -45, x + 18 * math.cos(rot), -45 + 18 * math.sin(rot), pen.line(0.5))
    cv.drawOval(skia.Rect.MakeXYWH(w / 2 - 30, -130, 26, 22), pen.fill("#FFE58A"))
    if p.get("text"):
        _text_block(cv, pen, p["text"], 0, -100, w * 0.5, 40, "#FFFFFF")
    return 245


def prop_clock(cv, pen, p, t, k):
    shape(cv, pen, oval_path(0, -110, 110, 110), "#FFFFFF")
    cv.drawCircle(0, -110, 110, pen.line(1.4))
    hrs = p.get("time", "3:00")
    try:
        hh, mm = [int(x) for x in hrs.split(":")]
    except Exception:
        hh, mm = 3, 0
    if p.get("spin"):
        mm = (mm + t * 120) % 60
        hh = hh + t * 10
    for ang, L, wdt in ((math.radians((hh % 12 + mm / 60) * 30), 55, 10), (math.radians(mm * 6), 85, 6)):
        cv.drawLine(0, -110, math.sin(ang) * L, -110 - math.cos(ang) * L, paint(pen.ink, stroke=wdt))
    for i in range(12):
        a = math.radians(i * 30)
        cv.drawCircle(math.sin(a) * 90, -110 - math.cos(a) * 90, 6, paint(pen.ink))
    return 220


def prop_box(cv, pen, p, t, k):
    w, h = 200 * p.get("w", 1), 160 * p.get("h", 1)
    shape(cv, pen, rrect_path(-w / 2, -h, w, h, 6), p.get("color", "#C9935B"), shade_side=1)
    cv.drawLine(-w / 2, -h * 0.8, w / 2, -h * 0.8, pen.line(0.5))
    if p.get("text"):
        _text_block(cv, pen, p["text"], 0, -h * 0.4, w * 0.8, h * 0.4, "#2A1D17")
    return h


def prop_letter(cv, pen, p, t, k):
    w, h = 300 * p.get("w", 1), 380 * p.get("h", 1)
    shape(cv, pen, rrect_path(-w / 2, -h, w, h, 8), p.get("color", "#FFFBEA"))
    _text_block(cv, pen, count_text(p, k), 0, -h / 2, w * 0.82, h * 0.85, p.get("ink", "#2A1D17"), weight="Bold", min_size=12)
    return h


def prop_scroll(cv, pen, p, t, k):
    w, h = 320 * p.get("w", 1), 380 * p.get("h", 1)
    shape(cv, pen, rrect_path(-w / 2, -h, w, h, 4), "#F1DFB4")
    for y in (-h, 0):
        shape(cv, pen, rrect_path(-w / 2 - 20, y - 18, w + 40, 36, 18), "#D9BE85")
    _text_block(cv, pen, count_text(p, k), 0, -h / 2, w * 0.8, h * 0.78, p.get("ink", "#4A2E14"), weight="Bold", min_size=12)
    return h + 18


def prop_banner(cv, pen, p, t, k):
    w, h = 700 * p.get("w", 1), 150 * p.get("h", 1)
    y0 = -h - p.get("hang", 0)
    shape(cv, pen, poly_path([(-w / 2, y0), (w / 2, y0), (w / 2 - 30, y0 + h / 2), (w / 2, y0 + h), (-w / 2, y0 + h), (-w / 2 + 30, y0 + h / 2)]), p.get("color", "#D33A2C"))
    _text_block(cv, pen, count_text(p, k), 0, y0 + h / 2, w * 0.78, h * 0.68, p.get("ink", "#FFFFFF"))
    return h + p.get("hang", 0)


def prop_button(cv, pen, p, t, k):
    shape(cv, pen, rrect_path(-110, -70, 220, 70, 14), "#555B66")
    press = 12 if p.get("pressed") else 0
    shape(cv, pen, oval_path(0, -80 + press, 80, 34), shade(hexc(p.get("color", "#E8344E")), 0.75))
    shape(cv, pen, oval_path(0, -96 + press, 80, 34), p.get("color", "#E8344E"))
    if p.get("text"):
        _text_block(cv, pen, p["text"], 0, -35, 190, 40, "#FFFFFF")
    return 130


def prop_door(cv, pen, p, t, k):
    w, h = 220 * p.get("w", 1), 400 * p.get("h", 1)
    shape(cv, pen, rrect_path(-w / 2 - 18, -h - 18, w + 36, h + 18, 6), p.get("frame", "#E9E2D0"))
    op = clamp(p.get("open", 0))
    if op > 0:
        shape(cv, pen, rrect_path(-w / 2, -h, w, h, 4), "#141418" if pen.mode == "color" else "#000000", 0.5)
        dw = w * (1 - op * 0.8)
        shape(cv, pen, poly_path([(-w / 2, -h), (-w / 2 + dw, -h + 20 * op), (-w / 2 + dw, -20 * op), (-w / 2, 0)]), p.get("color", "#9B6A3F"))
    else:
        shape(cv, pen, rrect_path(-w / 2, -h, w, h, 4), p.get("color", "#9B6A3F"), shade_side=1)
        cv.drawRect(skia.Rect.MakeXYWH(-w / 2 + 25, -h + 30, w - 50, h * 0.35), pen.line(0.45))
        cv.drawRect(skia.Rect.MakeXYWH(-w / 2 + 25, -h * 0.5, w - 50, h * 0.38), pen.line(0.45))
        cv.drawCircle(w / 2 - 30, -h * 0.5, 12, pen.fill("#FFC928"))
    if p.get("text"):
        _text_block(cv, pen, p["text"], 0, -h - 60, w * 1.2, 60, p.get("ink", "#FFFFFF"))
    return h + 18


def prop_mirror(cv, pen, p, t, k):
    w, h = 220 * p.get("w", 1), 380 * p.get("h", 1)
    shape(cv, pen, rrect_path(-w / 2 - 14, -h - 40, w + 28, h + 28, 18), "#C9A06A")
    shape(cv, pen, rrect_path(-w / 2, -h - 26, w, h, 12), "#BFE6FF" if pen.mode == "color" else "#1A1A1A", 0.5)
    cv.drawLine(-w * 0.3, -h * 0.85, -w * 0.05, -h * 0.65, paint(0x66FFFFFF, stroke=10))
    return h + 40


def prop_bed(cv, pen, p, t, k):
    w = 520 * p.get("w", 1)
    shape(cv, pen, rrect_path(-w / 2, -230, 34, 230, 8), p.get("frame", "#8B5E3C"))
    shape(cv, pen, rrect_path(w / 2 - 34, -160, 34, 160, 8), p.get("frame", "#8B5E3C"))
    shape(cv, pen, rrect_path(-w / 2 + 10, -140, w - 20, 80, 12), "#FFFFFF")
    shape(cv, pen, rrect_path(-w / 2 + 30, -190, 130, 55, 22), "#FFFFFF")
    if not p.get("no_blanket"):
        b = rrect_path(-w / 2 + 140 - p.get("lump", 0) * 0, -160 - p.get("lump", 0), w - 160, 110 + p.get("lump", 0), 30)
        shape(cv, pen, b, p.get("color", "#6C8CD5"))
    for x in (-w / 2 + 6, w / 2 - 26):
        cv.drawRect(skia.Rect.MakeXYWH(x, -60, 20, 60), pen.fill(p.get("frame", "#8B5E3C")))
    return 230


def prop_chair(cv, pen, p, t, k):
    c = p.get("color", "#9B6A3F")
    shape(cv, pen, rrect_path(-70, -280, 20, 280, 6), c)
    shape(cv, pen, rrect_path(-70, -140, 150, 22, 6), c)
    shape(cv, pen, rrect_path(58, -130, 18, 130, 6), c)
    shape(cv, pen, rrect_path(-70, -280, 22, 150, 6), c)
    for i in range(3):
        cv.drawLine(-62, -260 + i * 40, -50, -260 + i * 40, pen.line(0.4))
    return 280


def prop_table(cv, pen, p, t, k):
    w = 380 * p.get("w", 1)
    c = p.get("color", "#9B6A3F")
    shape(cv, pen, rrect_path(-w / 2, -175, w, 28, 8), c)
    for x in (-w / 2 + 20, w / 2 - 44):
        shape(cv, pen, rrect_path(x, -150, 24, 150, 6), shade(hexc(c), 0.85))
    return 175


def prop_plant(cv, pen, p, t, k):
    shape(cv, pen, poly_path([(-50, -110), (50, -110), (38, 0), (-38, 0)]), "#C9673B")
    for i, a in enumerate((-40, -15, 10, 35)):
        ar = math.radians(a + 3 * math.sin(t * 2 + i))
        shape(cv, pen, oval_path(math.sin(ar) * 70, -150 - math.cos(ar) * 40, 30, 60), "#4CAF50", 0.5)
    return 230


def prop_ball(cv, pen, p, t, k):
    shape(cv, pen, oval_path(0, -60, 60, 60), p.get("color", "#FF8A3D"))
    cv.drawLine(-60, -60, 60, -60, pen.line(0.5))
    cv.drawArc(skia.Rect.MakeXYWH(-30, -120, 60, 120), -90, 180, False, pen.line(0.5))
    return 120


def prop_lamp(cv, pen, p, t, k):
    shape(cv, pen, rrect_path(-50, -18, 100, 18, 6), "#555B66")
    shape(cv, pen, rrect_path(-6, -230, 12, 215, 4), "#555B66")
    shape(cv, pen, poly_path([(-70, -220), (70, -220), (40, -320), (-40, -320)]), p.get("color", "#FFE58A"))
    return 320


def prop_trash(cv, pen, p, t, k):
    shape(cv, pen, poly_path([(-70, -200), (70, -200), (58, 0), (-58, 0)]), "#7D8794", shade_side=1)
    shape(cv, pen, rrect_path(-80, -220, 160, 26, 8), "#6B7480")
    for x in (-30, 0, 30):
        cv.drawLine(x, -180, x * 0.85, -20, pen.line(0.4))
    return 220


def prop_sword(cv, pen, p, t, k):
    shape(cv, pen, poly_path([(-10, -60), (10, -60), (10, -330), (0, -360), (-10, -330)]), "#D7DCE3")
    shape(cv, pen, rrect_path(-45, -72, 90, 18, 6), "#C9A23A")
    shape(cv, pen, rrect_path(-9, -60, 18, 58, 6), "#5A3A22")
    return 360


def prop_shield(cv, pen, p, t, k):
    s = skia.Path()
    s.moveTo(-90, -230)
    s.lineTo(90, -230)
    s.quadTo(95, -60, 0, 0)
    s.quadTo(-95, -60, -90, -230)
    s.close()
    shape(cv, pen, s, p.get("color", "#C8202F"), shade_side=1)
    shape(cv, pen, oval_path(0, -130, 30, 30), "#C9A23A", 0.6)
    return 230


def prop_spear(cv, pen, p, t, k):
    cv.drawLine(0, 0, 0, -420, paint(pen.ink, stroke=18))
    cv.drawLine(0, 0, 0, -420, paint(pen.col("#8B5E3C"), stroke=10))
    shape(cv, pen, poly_path([(-16, -410), (16, -410), (0, -480)]), "#C9CED6")
    return 480


def prop_flag(cv, pen, p, t, k):
    cv.drawLine(0, 0, 0, -460, paint(pen.ink, stroke=14))
    cv.drawLine(0, 0, 0, -460, paint(pen.col("#DDD"), stroke=7))
    path = skia.Path()
    path.moveTo(0, -455)
    for i in range(11):
        x = i * 24
        path.lineTo(x, -455 + 8 * math.sin(t * 5 + i * 0.6))
    for i in range(10, -1, -1):
        x = i * 24
        path.lineTo(x, -315 + 8 * math.sin(t * 5 + i * 0.6))
    path.close()
    shape(cv, pen, path, p.get("color", "#D33A2C"), 0.7)
    if p.get("text"):
        _text_block(cv, pen, p["text"], 120, -385, 200, 90, p.get("ink", "#FFFFFF"))
    return 460


def prop_chest(cv, pen, p, t, k):
    shape(cv, pen, rrect_path(-130, -140, 260, 140, 10), "#8B5E3C", shade_side=1)
    lid = skia.Path()
    lid.addArc(skia.Rect.MakeLTRB(-130, -220, 130, -60), 180, 180)
    lid.close()
    shape(cv, pen, lid, "#9B6A3F")
    shape(cv, pen, rrect_path(-130, -150, 260, 18, 4), "#C9A23A", 0.6)
    shape(cv, pen, rrect_path(-18, -150, 36, 46, 6), "#C9A23A", 0.6)
    if p.get("glow"):
        g = skia.Paint(AntiAlias=True, Color=0x66FFD21F)
        g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 40))
        cv.drawCircle(0, -160, 160, g)
    return 220


def prop_torch(cv, pen, p, t, k):
    shape(cv, pen, poly_path([(-14, -200), (14, -200), (8, 0), (-8, 0)]), "#6B4226")
    fl = 1 + 0.12 * math.sin(t * 17) + 0.08 * math.sin(t * 29)
    g = skia.Paint(AntiAlias=True, Color=0x55FFA020)
    g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 40))
    cv.drawCircle(0, -250, 110 * fl, g)
    fp = skia.Path()
    fp.moveTo(-30, -200)
    fp.quadTo(-36, -260 * fl, 0, -300 * fl)
    fp.quadTo(36, -260 * fl, 30, -200)
    fp.close()
    cv.drawPath(fp, paint(0xFFFF8A1F))
    return 300


def prop_book(cv, pen, p, t, k):
    shape(cv, pen, rrect_path(-90, -240, 180, 240, 8), p.get("color", "#7A2E2E"), shade_side=1)
    _text_block(cv, pen, p.get("text", ""), 0, -120, 140, 160, "#FFD98A", weight="Black")
    return 240


def prop_potion(cv, pen, p, t, k):
    shape(cv, pen, oval_path(0, -80, 70, 70), p.get("color", "#9B5CFF"))
    shape(cv, pen, rrect_path(-22, -190, 44, 70, 6), "#BFE6FF", 0.6)
    shape(cv, pen, rrect_path(-28, -210, 56, 24, 6), "#8B5E3C", 0.6)
    return 210


def prop_ring(cv, pen, p, t, k):
    cv.drawCircle(0, -60, 50, paint(pen.ink, stroke=26))
    cv.drawCircle(0, -60, 50, paint(pen.col("#FFC928"), stroke=16))
    shape(cv, pen, poly_path([(0, -140), (20, -115), (0, -95), (-20, -115)]), "#7EE0FF", 0.6)
    return 140


def prop_hammer(cv, pen, p, t, k):
    shape(cv, pen, rrect_path(-12, -300, 24, 300, 8), "#6B4226")
    shape(cv, pen, rrect_path(-100, -380, 200, 110, 16), "#8C939C", shade_side=1)
    return 380


def prop_apple(cv, pen, p, t, k):
    shape(cv, pen, oval_path(0, -70, 70, 66), p.get("color", "#E8344E"), shade_side=1)
    shape(cv, pen, oval_path(25, -150, 24, 12), "#4CAF50", 0.5)
    cv.drawLine(0, -130, 6, -155, pen.line(0.7))
    return 160


def prop_meat(cv, pen, p, t, k):  # a raw steak/chunk (Kentucky meat shower); "color" to tint
    shape(cv, pen, poly_path([(-70, -20), (-60, -80), (-10, -105), (55, -90), (75, -40), (50, -5), (-20, 0)]),
          p.get("color", "#C8414B"), shade_side=1)
    cv.drawPath(skia.Path().moveTo(-40, -70).quadTo(0, -50, 40, -75), paint(0xFFF2D7C9, stroke=8))
    cv.drawPath(skia.Path().moveTo(-30, -35).quadTo(10, -20, 45, -40), paint(0xFFF2D7C9, stroke=8))
    return 110


def prop_skull(cv, pen, p, t, k):
    shape(cv, pen, oval_path(0, -110, 90, 85), "#EDE7D9")
    shape(cv, pen, rrect_path(-50, -60, 100, 60, 14), "#EDE7D9")
    for x in (-34, 34):
        cv.drawOval(skia.Rect.MakeXYWH(x - 22, -135, 44, 48), paint(pen.ink))
    shape(cv, pen, poly_path([(0, -95), (-12, -70), (12, -70)]), "#2A1D17", 0)
    return 200


def prop_flute(cv, pen, p, t, k):  # Stone Age bone flute: a thin bone tube, five finger holes, a notch to blow into
    shape(cv, pen, rrect_path(-20, -330, 40, 330, 16), p.get("color", "#EDE3CC"), shade_side=1)
    shape(cv, pen, oval_path(0, -14, 30, 18), p.get("color", "#EDE3CC"))  # the knobbly joint end
    for i in range(5):
        cv.drawCircle(0, -90 - i * 42, 7.5, paint(pen.ink))
    cv.drawPath(poly_path([(-12, -330), (0, -300), (12, -330)]), paint(pen.ink))  # V notch
    return 340


def prop_pillar(cv, pen, p, t, k):  # Göbekli Tepe T-pillar: limestone shaft and cap, carved arms, a belt, a fox
    stone, relief = p.get("color", "#D8CBB0"), pen.col("#8E7F62") if pen.mode == "color" else pen.ink
    shape(cv, pen, rrect_path(-70, -500, 140, 500, 6), stone, shade_side=1)
    shape(cv, pen, rrect_path(-150, -590, 300, 100, 8), stone, shade_side=1)
    for side in (-1, 1):  # arms run down the sides and the hands meet above the belt
        path = skia.Path()
        path.moveTo(side * 58, -470); path.lineTo(side * 58, -230); path.quadTo(side * 50, -190, side * 8, -190)
        cv.drawPath(path, paint(relief, stroke=9))
    cv.drawLine(-62, -160, 62, -160, paint(relief, stroke=12))  # belt
    fox = poly_path([(-36, -380), (-20, -420), (-8, -395), (22, -395), (34, -420), (40, -380), (30, -345), (-26, -345)])
    cv.drawPath(fox, paint(relief, stroke=6))
    return 590


def prop_gun_cannon(cv, pen, p, t, k):  # mounted machine gun / cannon for history scenes
    shape(cv, pen, rrect_path(-30, -150, 60, 150, 6), "#4A4A4A")
    for side in (-1, 1):
        cv.drawLine(0, -40, side * 120, 0, paint(pen.ink, stroke=16))
    body = rrect_path(-140, -230, 320, 70, 20)
    m = skia.Matrix(); m.setRotate(p.get("angle", -10), 0, -195); body.transform(m)
    shape(cv, pen, body, "#5A6048", shade_side=1)
    if p.get("firing") and int(t * 12) % 2 == 0:
        g = skia.Paint(AntiAlias=True, Color=0xFFFFD040)
        g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 10))
        cv.drawCircle(200, -230, 40, g)
    return 260


def prop_ship(cv, pen, p, t, k):
    bob = math.sin(t * 1.5) * 6
    cv.translate(0, bob)
    hull = poly_path([(-300, -120), (300, -120), (230, 0), (-240, 0)])
    shape(cv, pen, hull, p.get("color", "#7A4A28"), shade_side=1)
    cv.drawLine(0, -120, 0, -520, paint(pen.ink, stroke=18))
    cv.drawLine(0, -120, 0, -520, paint(pen.col("#6B4226"), stroke=10))
    sail = skia.Path()
    sail.moveTo(-170, -490)
    sail.quadTo(0, -440 + 20 * math.sin(t), 170, -490)
    sail.lineTo(170, -190)
    sail.quadTo(0, -160, -170, -190)
    sail.close()
    shape(cv, pen, sail, p.get("sail", "#F5EEDC"))
    if p.get("text"):
        _text_block(cv, pen, p["text"], 0, -330, 280, 140, p.get("ink", "#C8202F"))
    cv.translate(0, -bob)
    return 520


def prop_pin(cv, pen, p, t, k):  # map pin with label
    s = skia.Path()
    s.moveTo(0, 0)
    s.cubicTo(-60, -70, -55, -150, 0, -150)
    s.cubicTo(55, -150, 60, -70, 0, 0)
    shape(cv, pen, s, p.get("color", "#E8344E"))
    cv.drawCircle(0, -100, 20, pen.fill("#FFFFFF"))
    if p.get("text"):
        f = font("Black", 54)
        tw = f.measureText(p["text"])
        shape(cv, pen, rrect_path(-tw / 2 - 22, -250, tw + 44, 76, 18), "#FFFFFF", 0.6)
        cv.drawString(p["text"], -tw / 2, -195, f, pen.fill("#2A1D17"))
    return 250


def prop_tree(cv, pen, p, t, k):
    if p.get("shape") == "pine":  # Christmas tree; "top": "star" | "angel", "lights": true
        shape(cv, pen, rrect_path(-22, -70, 44, 70, 6), "#7A5233")
        g = p.get("color", "#2E7D4F")
        for (y0, w, h) in [(-70, 190, 170), (-180, 150, 150), (-280, 105, 130)]:
            shape(cv, pen, poly_path([(-w, y0), (0, y0 - h), (w, y0)]), g, shade_side=1)
        if p.get("lights", True):
            for i, (x, y) in enumerate([(-110, -95), (40, -120), (120, -90), (-60, -200), (70, -215), (-20, -300), (35, -350)]):
                cv.drawCircle(x, y, 11, pen.fill(["#FFD34D", "#E5484D", "#4DA3FF"][i % 3]))
        top = p.get("top", "star")
        if top == "star":
            import math
            pts = [(math.sin(a * math.pi / 5) * (44 if a % 2 == 0 else 18), -430 - math.cos(a * math.pi / 5) * (44 if a % 2 == 0 else 18)) for a in range(10)]
            shape(cv, pen, poly_path(pts), "#FFD34D")
        elif top == "angel":
            for sx in (-1, 1):
                shape(cv, pen, oval_path(sx * 30, -445, 30, 16), "#F2F2F2")
            shape(cv, pen, poly_path([(-28, -405), (0, -465), (28, -405)]), "#F2F2F2")
            shape(cv, pen, oval_path(0, -475, 17, 17), p.get("face", "#F2D3B8"))
        return 500
    shape(cv, pen, rrect_path(-26, -240, 52, 240, 10), "#7A5233")
    for (x, y, r) in [(0, -330, 120), (-80, -280, 90), (80, -280, 90)]:
        shape(cv, pen, oval_path(x, y, r, r * 0.9), p.get("color", "#4CAF50"), 0.8)
    return 440


def prop_snowman(cv, pen, p, t, k):  # three snowballs, stone eyes, carrot nose, stick arms
    for sx in (-1, 1):
        shape(cv, pen, poly_path([(sx * 60, -250), (sx * 170, -330), (sx * 175, -320), (sx * 66, -238)]), "#6B4A2E")
    for (y, r) in [(-95, 100), (-260, 78), (-390, 58)]:
        shape(cv, pen, oval_path(0, y, r, r * 0.95), p.get("color", "#F4F6F8"), shade_side=1)
    for x in (-20, 20):
        cv.drawCircle(x, -405, 8, paint(pen.ink))
    shape(cv, pen, poly_path([(0, -392), (55 * p.get("dir", 1), -382), (0, -376)]), "#F08A24")
    for y in (-290, -250, -210):
        cv.drawCircle(0, y, 7, paint(pen.ink))
    return 460


def prop_house(cv, pen, p, t, k):
    c = p.get("color", "#F2B880")
    shape(cv, pen, rrect_path(-200, -330, 400, 330, 6), c, shade_side=1)
    shape(cv, pen, poly_path([(-240, -320), (0, -500), (240, -320)]), p.get("roof", "#B5473A"))
    shape(cv, pen, rrect_path(-45, -170, 90, 170, 6), "#7A4A28")
    for x in (-140, 90):
        shape(cv, pen, rrect_path(x, -260, 60, 60, 6), "#BFE6FF" if not p.get("lit") else "#FFE58A", 0.6)
    if p.get("text"):
        _text_block(cv, pen, p["text"], 0, -300, 300, 50, "#2A1D17")
    return 500


PROPS = {k[5:]: v for k, v in globals().items() if k.startswith("prop_")}
PROPS["gun"] = prop_gun_cannon
PROPS["cannon"] = prop_gun_cannon


def draw_prop(cv, pen, p, t, k=1.0):
    fn = PROPS.get(p.get("type"))
    if fn is None:
        raise KeyError(f"unknown prop type '{p.get('type')}'. Available: {', '.join(sorted(PROPS))}")
    return fn(cv, pen, p, t, k)
