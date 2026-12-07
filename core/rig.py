"""Shared character rig: poses, expressions, and drawing.

One skeleton (head, torso, two-segment arms, legs) is used by every style.
A style pack supplies a Geom (proportions + head shape) and a Pen (how
fills/outlines are coloured), so the same actor data renders as a blocky
toon, a white horror doodle, or a flat explainer character.
"""
import math

import skia

from .common import (INK, clamp, ease_in_out, ease_out, ease_out_back, hexc, lerp,
                     noise1, paint, shade, with_alpha)

# ------------------------------------------------------------------ pens
class Pen:
    """Colour policy. mode='color' draws as given; mode='doodle' maps fills to
    pale greys and outlines to black (horror style)."""

    def __init__(self, mode="color", ink=INK, outline=7.0, shading=True):
        self.mode, self.ink, self.outline, self.shading = mode, ink, outline, shading

    def col(self, c):
        c = hexc(c) if isinstance(c, str) else c
        if self.mode == "doodle":
            r, g, b = skia.ColorGetR(c), skia.ColorGetG(c), skia.ColorGetB(c)
            lum = (0.3 * r + 0.59 * g + 0.11 * b) / 255
            v = int(255 - (1 - lum) * 55)
            return skia.ColorSetARGB(skia.ColorGetA(c), v, v, v)
        return c

    def fill(self, c, alpha=None):
        return paint(self.col(c), alpha=alpha)

    def line(self, w=1.0):
        return paint(self.ink, stroke=self.outline * w)

    def accent(self, c):
        return paint(hexc(c) if isinstance(c, str) else c)


def shape(canvas, pen, path, color, lw=1.0, shade_side=None, alpha=None):
    """Fill + outline a path; optional cel shade on one side."""
    canvas.drawPath(path, pen.fill(color, alpha))
    if shade_side and pen.shading and pen.mode == "color":
        b = path.getBounds()
        canvas.save()
        canvas.clipPath(path, doAntiAlias=True)
        x0 = b.right() - b.width() * 0.22 if shade_side > 0 else b.left()
        canvas.drawRect(skia.Rect.MakeXYWH(x0, b.top(), b.width() * 0.22, b.height()),
                        paint(with_alpha(0xFF000000, 34)))
        canvas.restore()
    if lw:
        canvas.drawPath(path, pen.line(lw))


def rrect_path(x, y, w, h, r):
    p = skia.Path()
    p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r))
    return p


def oval_path(cx, cy, rx, ry):
    p = skia.Path()
    p.addOval(skia.Rect.MakeLTRB(cx - rx, cy - ry, cx + rx, cy + ry))
    return p


def poly_path(pts, close=True):
    p = skia.Path()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    if close:
        p.close()
    return p


def capsule(x0, y0, x1, y1, w):
    """Rounded limb segment from (x0,y0) to (x1,y1)."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1
    ang = math.degrees(math.atan2(dy, dx))
    p = rrect_path(0, -w / 2, L, w, w / 2)
    m = skia.Matrix()
    m.setRotate(ang)
    m.postTranslate(x0, y0)
    p.transform(m)
    return p


# ------------------------------------------------------------------ geometry
class Geom:
    def __init__(self, head_shape="square", head_w=240, head_h=225, torso_w=170, torso_h=180,
                 leg_len=140, leg_w=58, arm_len=165, arm_w=46, hand_r=27, foot=(64, 30), neck=-12,
                 corner=48):
        self.__dict__.update(locals())
        del self.__dict__["self"]


BLOCKY = Geom()
FLAT = Geom(head_shape="oval", head_w=170, head_h=190, torso_w=140, torso_h=190, leg_len=175,
            leg_w=46, arm_len=175, arm_w=36, hand_r=21, foot=(56, 24), neck=8, corner=34)
DOODLE = Geom(head_shape="round", head_w=165, head_h=165, torso_w=104, torso_h=175, leg_len=165,
              leg_w=34, arm_len=165, arm_w=30, hand_r=18, foot=(46, 20), neck=6, corner=40)

# ------------------------------------------------------------------ expressions
# eye: normal|happy|wide|star|x|closed|heart|half   numeric fields morph
EXPR = {
    "neutral":   dict(eye="normal", open=1.0, brow_y=0, brow_a=0, tilt=0, mw=.16, mc=.25, mo=0, teeth=0, smirk=0),
    "happy":     dict(eye="normal", open=1.0, brow_y=-6, brow_a=-4, tilt=0, mw=.24, mc=1.0, mo=.35, teeth=1, smirk=0, blush=1),
    "laughing":  dict(eye="happy", open=1.0, brow_y=-8, brow_a=-6, tilt=0, mw=.28, mc=1.0, mo=.75, teeth=1, smirk=0, blush=1),
    "smug":      dict(eye="half", open=.55, brow_y=-2, brow_a=6, tilt=10, mw=.17, mc=.5, mo=0, teeth=0, smirk=.9),
    "shocked":   dict(eye="wide", open=1.15, brow_y=-26, brow_a=-6, tilt=0, mw=.12, mc=0, mo=.95, teeth=0, smirk=0),
    "scared":    dict(eye="wide", open=1.05, brow_y=-16, brow_a=-18, tilt=0, mw=.22, mc=-.5, mo=.45, teeth=1, smirk=0, sweat=1),
    "sad":       dict(eye="normal", open=.8, brow_y=-4, brow_a=-22, tilt=0, mw=.15, mc=-.8, mo=0, teeth=0, smirk=0),
    "crying":    dict(eye="closed", open=1.0, brow_y=-6, brow_a=-26, tilt=0, mw=.22, mc=-.9, mo=.55, teeth=0, smirk=0, tears=1),
    "angry":     dict(eye="normal", open=.85, brow_y=6, brow_a=26, tilt=0, mw=.2, mc=-.7, mo=.3, teeth=1, smirk=0),
    "confused":  dict(eye="normal", open=1.0, brow_y=-4, brow_a=0, tilt=22, mw=.12, mc=-.2, mo=0, teeth=0, smirk=-.6),
    "bored":     dict(eye="half", open=.45, brow_y=5, brow_a=0, tilt=0, mw=.14, mc=0, mo=0, teeth=0, smirk=0),
    "starstruck":dict(eye="star", open=1.0, brow_y=-10, brow_a=-6, tilt=0, mw=.25, mc=1.0, mo=.6, teeth=1, smirk=0, blush=1),
    "determined":dict(eye="normal", open=.9, brow_y=4, brow_a=18, tilt=0, mw=.18, mc=.3, mo=0, teeth=0, smirk=.3),
    "sleepy":    dict(eye="half", open=.15, brow_y=4, brow_a=-4, tilt=0, mw=.12, mc=0, mo=.15, teeth=0, smirk=0),
    "dazed":     dict(eye="x", open=1.0, brow_y=-4, brow_a=-8, tilt=0, mw=.15, mc=-.3, mo=.2, teeth=0, smirk=0),
    "nervous":   dict(eye="normal", open=1.0, brow_y=-8, brow_a=-14, tilt=0, mw=.22, mc=.15, mo=.15, teeth=1, smirk=0, sweat=1),
    "love":      dict(eye="heart", open=1.0, brow_y=-8, brow_a=-6, tilt=0, mw=.22, mc=1.0, mo=.3, teeth=0, smirk=0, blush=1),
    "evil":      dict(eye="half", open=.7, brow_y=4, brow_a=30, tilt=0, mw=.26, mc=.9, mo=.3, teeth=1, smirk=.4),
    "blank":     dict(eye="normal", open=1.0, brow_y=0, brow_a=0, tilt=0, mw=.1, mc=0, mo=0, teeth=0, smirk=0),
    "grin":      dict(eye="wide", open=1.0, brow_y=-4, brow_a=10, tilt=0, mw=.42, mc=1.0, mo=.25, teeth=1, smirk=0),
    "terrified": dict(eye="wide", open=1.2, brow_y=-24, brow_a=-24, tilt=0, mw=.2, mc=-.6, mo=.85, teeth=0, smirk=0, sweat=1),
    "suspicious":dict(eye="half", open=.5, brow_y=2, brow_a=14, tilt=-14, mw=.13, mc=-.2, mo=0, teeth=0, smirk=-.3),
}
NUM = ("open", "brow_y", "brow_a", "tilt", "mw", "mc", "mo", "teeth", "smirk", "blush", "sweat", "tears")


def expr(name):
    e = dict(EXPR.get(name, EXPR["neutral"]))
    for k in ("blush", "sweat", "tears"):
        e.setdefault(k, 0)
    return e


def morph(a, b, k):
    """Blend expression dicts; discrete eye style switches at the midpoint."""
    k = clamp(k)
    out = {n: lerp(a.get(n, 0), b.get(n, 0), k) for n in NUM}
    out["eye"] = b["eye"] if k > 0.45 else a["eye"]
    return out


# ------------------------------------------------------------------ poses
BASE = dict(al=8, ar=8, el=-6, er=-6, ll=4, lr=4, lift_l=0, lift_r=0, by=0, rot=0, hrot=0, sx=0, squash=1.0,
            sit=0.0, lie=0.0)


def pose_for(act, tau, dur, seed=0, talking=False):
    """Return a pose dict for an action at local time tau (s)."""
    p = dict(BASE)
    br = math.sin(tau * 2.2 + seed) * 4  # breathing
    p["by"] = br * 0.6
    p["al"] += math.sin(tau * 1.7 + seed) * 2
    p["ar"] += math.sin(tau * 1.9 + seed + 1) * 2
    w = 2 * math.pi
    a = act or "idle"
    if a in ("idle", "stand", None):
        pass
    elif a == "talk":
        g = math.sin(tau * 3.1 + seed)
        p.update(ar=25 + 18 * max(0, g), er=-70 + 25 * g, al=12 + 6 * math.sin(tau * 2.3), hrot=3 * math.sin(tau * 2))
    elif a in ("walk", "run", "sneak"):
        sp = {"walk": 1.9, "run": 3.2, "sneak": 1.3}[a]
        amp = {"walk": 1.0, "run": 1.6, "sneak": 0.6}[a]
        ph = tau * sp * w
        s = math.sin(ph)
        p.update(ll=4 + 12 * s * amp, lr=4 - 12 * s * amp, lift_l=max(0, s) * 0.22 * amp,
                 lift_r=max(0, -s) * 0.22 * amp, al=12 - 22 * s * amp, ar=12 + 22 * s * amp,
                 el=-20, er=-20, by=-abs(math.cos(ph)) * 12 * amp, rot=4 * amp if a == "run" else 0)
        if a == "sneak":
            p.update(squash=0.9, al=40, ar=40, el=-90, er=-90, rot=6)
    elif a == "wave":
        p.update(ar=150, er=10 + 28 * math.sin(tau * 9), hrot=4)
    elif a == "point":
        k = ease_out_back(tau / 0.3)
        p.update(ar=lerp(8, 92, k), er=lerp(-6, -4, k), hrot=-4)
    elif a == "jump":
        ph = (tau % 0.9) / 0.9
        h = math.sin(ph * math.pi)
        p.update(by=-h * 90 - 2, al=lerp(20, 150, h), ar=lerp(20, 150, h), el=0, er=0,
                 squash=1 - 0.12 * (1 - h) * (ph < 0.12 or ph > 0.88), ll=10 * h, lr=10 * h)
    elif a == "cheer":
        b = abs(math.sin(tau * 6))
        p.update(al=155 + 10 * b, ar=155 + 10 * b, el=10, er=10, by=-b * 22)
    elif a in ("tremble", "shake"):
        p.update(sx=math.sin(tau * 55) * 5, al=28, ar=28, el=-110, er=-110, squash=0.96)
    elif a == "cry":
        p.update(al=22, ar=22, el=-150, er=-150, by=math.sin(tau * 9) * 4, hrot=-6)
    elif a == "shrug":
        k = ease_out_back(min(1, tau / 0.35))
        p.update(al=lerp(8, 48, k), ar=lerp(8, 48, k), el=lerp(-6, 80, k), er=lerp(-6, 80, k), hrot=8 * k, by=-6 * k)
    elif a == "think":
        p.update(ar=14, er=-148, al=20, el=-95, hrot=10 + 3 * math.sin(tau * 1.5))
    elif a == "facepalm":
        k = ease_out(tau / 0.3)
        p.update(ar=lerp(8, 18, k), er=lerp(-6, -168, k), hrot=-12 * k, rot=-2 * k)
    elif a in ("hold", "show"):
        k = ease_out_back(min(1, tau / 0.3))
        p.update(al=lerp(8, 24, k), ar=lerp(8, 24, k), el=lerp(-6, -105, k), er=lerp(-6, -105, k))
        if a == "show":
            p.update(al=lerp(8, 60, k), ar=lerp(8, 60, k), el=lerp(-6, -150, k), er=lerp(-6, -150, k))
    elif a in ("fall", "faint"):
        k = ease_in_out(tau / 0.5)
        p.update(lie=k, al=30, ar=60, el=0, er=0)
    elif a in ("lie", "sleep"):
        p.update(lie=1.0, al=6, ar=6, by=math.sin(tau * 1.3) * 2)
    elif a in ("sit",):
        p.update(sit=1.0, al=14, ar=14, el=-60, er=-60)
    elif a == "cower":
        p.update(sit=1.0, al=30, ar=30, el=-128, er=-128, sx=math.sin(tau * 40) * 3, hrot=-8)
    elif a == "reach":
        k = ease_out(tau / 0.6)
        p.update(ar=lerp(8, 70, k), er=lerp(-6, 15, k), al=lerp(8, 55, k), el=lerp(-6, 15, k), rot=6 * k)
    elif a == "dance":
        s = math.sin(tau * 7)
        p.update(al=90 + 60 * s, ar=90 - 60 * s, el=40 * s, er=-40 * s, rot=6 * s, by=-abs(s) * 12,
                 ll=4 + 10 * s, lr=4 - 10 * s)
    elif a == "attack":
        ph = (tau % 0.8) / 0.8
        k = math.sin(ph * math.pi)
        p.update(ar=lerp(150, 60, ease_out(ph)), er=-10, al=30, el=-80, rot=8 * k, ll=14, lr=-2)
    elif a == "bow":
        k = ease_in_out(tau / 0.6)
        p.update(rot=0, by=18 * k, hrot=22 * k, al=6, ar=6, squash=1 - 0.08 * k)
    elif a == "lurk":
        s = math.sin(tau * 0.9 + seed)
        p.update(rot=4 * s, hrot=-10 * s + 6 * math.sin(tau * 2.7), al=18 + 6 * s, ar=18 - 6 * s, el=-14, er=-14, by=4 * s)
    elif a == "still":
        p.update(al=4, ar=4, el=0, er=0, by=0)
    elif a == "crawl":  # creature on ceiling / floor, legs and arms splayed
        s = math.sin(tau * 3)
        p.update(al=110 + 15 * s, ar=110 - 15 * s, el=-50, er=-50, ll=45 - 10 * s, lr=45 + 10 * s, squash=0.75)
    elif a == "kneel":
        p.update(sit=0.55, al=14, ar=14, el=-90, er=-90, hrot=10)
    elif a == "pray":
        p.update(al=20, ar=20, el=-160, er=-160, hrot=12)
    elif a == "float":
        s = math.sin(tau * 1.6 + seed)
        p.update(by=s * 16, al=62 + 10 * s, ar=62 - 10 * s, el=25, er=25, ll=14, lr=-2, rot=4 * s, lift_l=0.12)
    elif a == "eat":
        p.update(ar=20, er=-150 + 12 * math.sin(tau * 10), al=14, el=-60)
    elif a == "bark":
        p.update(by=-abs(math.sin(tau * 9)) * 10)
    else:
        pass
    if talking and a in ("idle", "stand", None):
        g = math.sin(tau * 3.1 + seed)
        p.update(ar=18 + 14 * max(0, g), er=-50 + 20 * g)
    return p


# ------------------------------------------------------------------ drawing: face
def draw_face(cv, pen, cx, cy, hw, hh, f, look=0.0, blink=0.0, talk=0.0, t=0.0, glow=None, ink=None):
    """Face centred on (cx,cy) on a head hw x hh. f = morphed expression."""
    inkc = ink if ink is not None else pen.ink
    inkp = paint(inkc)
    s = min(hw, hh)
    lx = look * hw * 0.07
    ex, ey = hw * 0.2, cy - hh * 0.03
    op = f["open"] * (1 - blink)
    ew, eh = s * 0.085, s * 0.13
    eye = f["eye"] if blink < 0.5 else "closed"
    for side in (-1, 1):
        x = cx + side * ex + lx
        if glow:
            g = skia.Paint(AntiAlias=True, Color=hexc(glow))
            g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, s * 0.06))
            cv.drawCircle(x, ey, s * 0.11, g)
            cv.drawOval(skia.Rect.MakeLTRB(x - ew * 1.1, ey - eh * 0.75, x + ew * 1.1, ey + eh * 0.75), paint(hexc(glow)))
            cv.drawCircle(x + look * ew * 0.4, ey, ew * 0.35, paint(0xFF101010))
            continue
        if eye == "normal" or eye == "half":
            h = eh * max(0.06, op)
            cv.drawOval(skia.Rect.MakeLTRB(x - ew, ey - h, x + ew, ey + h), inkp)
            if op > 0.35:
                cv.drawCircle(x - ew * 0.3 + lx * 0.3, ey - h * 0.4, ew * 0.32, paint(0xFFFFFFFF))
            if eye == "half":  # heavy lid
                cv.drawRect(skia.Rect.MakeLTRB(x - ew * 1.3, ey - eh * 1.2, x + ew * 1.3, ey - h * 0.35), paint(0x00000000))
        elif eye == "wide":
            r = s * 0.1 * max(0.1, op)
            cv.drawCircle(x, ey, r, paint(0xFFFFFFFF))
            cv.drawCircle(x, ey, r, paint(inkc, stroke=s * 0.022))
            cv.drawCircle(x + lx * 0.5, ey, r * 0.38, inkp)
        elif eye in ("happy", "closed"):
            p = skia.Path()
            d = -1 if eye == "happy" else 1
            p.moveTo(x - ew * 1.2, ey + d * eh * 0.15)
            p.quadTo(x, ey - d * eh * 0.9, x + ew * 1.2, ey + d * eh * 0.15)
            cv.drawPath(p, paint(inkc, stroke=s * 0.032))
        elif eye == "star":
            pts = []
            for i in range(10):
                r = s * (0.12 if i % 2 == 0 else 0.05)
                a = -math.pi / 2 + i * math.pi / 5 + t * 2
                pts.append((x + r * math.cos(a), ey + r * math.sin(a)))
            path = poly_path(pts)
            cv.drawPath(path, paint(0xFFFFD21F))
            cv.drawPath(path, paint(inkc, stroke=s * 0.015))
        elif eye == "x":
            r = s * 0.065
            cv.drawLine(x - r, ey - r, x + r, ey + r, paint(inkc, stroke=s * 0.03))
            cv.drawLine(x - r, ey + r, x + r, ey - r, paint(inkc, stroke=s * 0.03))
        elif eye == "heart":
            r = s * 0.06
            p = skia.Path()
            p.moveTo(x, ey + r * 1.4)
            p.cubicTo(x - r * 2.2, ey, x - r, ey - r * 1.6, x, ey - r * 0.5)
            p.cubicTo(x + r, ey - r * 1.6, x + r * 2.2, ey, x, ey + r * 1.4)
            cv.drawPath(p, paint(0xFFE8344E))
    # brows
    by = ey - s * 0.2 + f["brow_y"] * s / 230
    for side in (-1, 1):
        x = cx + side * ex + lx
        a = math.radians(f["brow_a"] * side * -1 + f["tilt"] * (1 if side > 0 else -0.4))
        bw = s * 0.09
        x0, x1 = x - bw, x + bw
        y0 = by + math.sin(a) * bw * side
        y1 = by - math.sin(a) * bw * side
        cv.drawLine(x0, y0, x1, y1, paint(inkc, stroke=s * 0.04))
    # cheeks
    if f.get("blush", 0) > 0.05 and pen.mode == "color":
        for side in (-1, 1):
            cv.drawOval(skia.Rect.MakeXYWH(cx + side * hw * 0.3 - s * 0.07 + lx, ey + s * 0.1, s * 0.14, s * 0.06),
                        paint(with_alpha(0xFFFF6F91, int(110 * f["blush"]))))
    # mouth
    my = cy + hh * 0.24
    mw = s * f["mw"] * (1 + talk * 0.15)
    mo = clamp(f["mo"] + talk * 0.75, 0, 1.2)
    mc = f["mc"]
    sm = f["smirk"]
    mx = cx + lx * 0.8
    # corners rise for a smile, drop for a frown; smirk lifts the right corner only
    cyL = my - mc * s * 0.045
    cyR = my - mc * s * 0.045 - sm * s * 0.06
    if mo < 0.08:
        p = skia.Path()
        p.moveTo(mx - mw, cyL)
        p.quadTo(mx, my + mc * s * 0.09, mx + mw, cyR)
        cv.drawPath(p, paint(inkc, stroke=s * 0.035))
    else:
        top = my - mo * s * 0.03 - max(0, -mc) * s * 0.06
        bot = my + mo * s * 0.17 + max(0, mc) * s * 0.06
        if mc < 0:  # frown: bottom flattens, top arches
            bot = my + mo * s * 0.12
        p = skia.Path()
        p.moveTo(mx - mw, cyL)
        p.quadTo(mx, 2 * top - (cyL + cyR) / 2, mx + mw, cyR)
        p.quadTo(mx, 2 * bot - (cyL + cyR) / 2, mx - mw, cyL)
        p.close()
        cv.drawPath(p, paint(0xFF3B1414 if pen.mode == "color" else 0xFF151515))
        cv.save()
        cv.clipPath(p, doAntiAlias=True)
        if f["teeth"] > 0.5:
            cv.drawRect(skia.Rect.MakeLTRB(mx - mw, top - s * 0.05, mx + mw, top + s * 0.045), paint(0xFFFFFFFF))
        cv.drawOval(skia.Rect.MakeLTRB(mx - mw * 0.55, bot - s * 0.06, mx + mw * 0.55, bot + s * 0.06),
                    paint(0xFFE5576A if pen.mode == "color" else 0xFF555555))
        cv.restore()
        cv.drawPath(p, paint(inkc, stroke=s * 0.03))
    # sweat / tears
    if f.get("sweat", 0) > 0.3:
        x, y = cx + hw * 0.42, cy - hh * 0.22 + (t * 40 % 30)
        d = skia.Path()
        d.moveTo(x, y - s * 0.07)
        d.quadTo(x + s * 0.05, y + s * 0.01, x, y + s * 0.03)
        d.quadTo(x - s * 0.05, y + s * 0.01, x, y - s * 0.07)
        cv.drawPath(d, paint(0xFF7EC8FF if pen.mode == "color" else 0xFFFFFFFF))
        cv.drawPath(d, paint(inkc, stroke=s * 0.012))
    if f.get("tears", 0) > 0.3:
        for side in (-1, 1):
            x = cx + side * ex
            k = (t * 2.5) % 1
            cv.drawRect(skia.Rect.MakeXYWH(x - s * 0.025, ey + eh * 0.5, s * 0.05, (hh * 0.45) * (0.5 + 0.5 * k)),
                        paint(with_alpha(0xFF59B4FF, 200)))


# ------------------------------------------------------------------ drawing: hair & hats
def draw_hair(cv, pen, style, color, hx, hy, hw, hh, geom, back=False):
    if not style or style == "bald":
        return
    c = color or "#3A2416"
    top = hy - hh / 2
    L, R = hx - hw / 2, hx + hw / 2
    r = geom.corner
    if back:
        if style in ("long", "ponytail"):
            shape(cv, pen, rrect_path(L - hw * 0.06, top + hh * 0.1, hw * 1.12, hh * (1.15 if style == "long" else 0.7), r), c)
        return
    if style in ("short", "bob", "long", "bun", "ponytail", "curly"):
        p = skia.Path()
        p.moveTo(L - 4, hy - hh * 0.05)
        p.lineTo(L - 4, top + r * 0.6)
        p.quadTo(L - 4, top - 10, L + r, top - 10)
        p.lineTo(R - r, top - 10)
        p.quadTo(R + 4, top - 10, R + 4, top + r * 0.6)
        p.lineTo(R + 4, hy - hh * 0.05)
        p.quadTo(R - hw * 0.1, top + hh * 0.12, hx + hw * 0.05, top + hh * 0.2)
        p.quadTo(hx - hw * 0.25, top + hh * 0.3, L - 4, hy - hh * 0.05)
        p.close()
        shape(cv, pen, p, c)
        if style == "bob":
            for side in (-1, 1):
                x = L - 8 if side < 0 else R - hw * 0.12 + 8
                shape(cv, pen, rrect_path(x, top + hh * 0.15, hw * 0.12, hh * 0.65, 14), c)
        if style == "bun":
            shape(cv, pen, oval_path(hx, top - hh * 0.12, hw * 0.17, hh * 0.15), c)
        if style == "curly":
            for i in range(7):
                x = L + hw * (0.08 + i * 0.14)
                shape(cv, pen, oval_path(x, top - 4, hw * 0.1, hh * 0.09), c)
    elif style == "spiky":
        pts = [(L - 4, hy - hh * 0.1)]
        n = 6
        for i in range(n + 1):
            x = L + hw * i / n
            pts.append((x, top + hh * 0.08))
            if i < n:
                pts.append((x + hw / n / 2, top - hh * (0.22 + 0.06 * (i % 2))))
        pts += [(R + 4, hy - hh * 0.1), (R - hw * 0.1, top + hh * 0.2), (L + hw * 0.2, top + hh * 0.24)]
        shape(cv, pen, poly_path(pts), c)
    elif style == "mohawk":
        pts = [(hx - hw * 0.1, top + 6)]
        for i in range(5):
            pts.append((hx - hw * 0.1 + i * hw * 0.05, top - hh * 0.25))
            pts.append((hx - hw * 0.075 + i * hw * 0.05, top - hh * 0.05))
        pts.append((hx + hw * 0.12, top + 6))
        shape(cv, pen, poly_path(pts), c)
    elif style in ("cap", "beanie"):
        p = skia.Path()
        p.moveTo(L - 6, top + hh * 0.25)
        p.quadTo(L, top - hh * 0.2, hx, top - hh * 0.2)
        p.quadTo(R, top - hh * 0.2, R + 6, top + hh * 0.25)
        p.close()
        shape(cv, pen, p, c)
        if style == "cap":
            shape(cv, pen, rrect_path(hx - hw * 0.05, top + hh * 0.13, hw * 0.65, hh * 0.12, 10), shade(hexc(c), 0.8))
        else:
            shape(cv, pen, rrect_path(L - 8, top + hh * 0.12, hw + 16, hh * 0.14, 10), shade(hexc(c), 0.85))
    elif style == "balding":
        for side in (-1, 1):
            x = L - 6 if side < 0 else R - hw * 0.1
            shape(cv, pen, rrect_path(x, hy - hh * 0.35, hw * 0.16, hh * 0.3, 12), c)


def draw_beard(cv, pen, style, color, hx, hy, hw, hh):
    if not style:
        return
    c = color or "#3A2416"
    if style == "mustache":
        p = skia.Path()
        y = hy + hh * 0.15
        p.moveTo(hx, y)
        p.cubicTo(hx - hw * 0.1, y - hh * 0.06, hx - hw * 0.26, y - hh * 0.02, hx - hw * 0.24, y + hh * 0.07)
        p.quadTo(hx - hw * 0.1, y + hh * 0.02, hx, y + hh * 0.04)
        p.quadTo(hx + hw * 0.1, y + hh * 0.02, hx + hw * 0.24, y + hh * 0.07)
        p.cubicTo(hx + hw * 0.26, y - hh * 0.02, hx + hw * 0.1, y - hh * 0.06, hx, y)
        shape(cv, pen, p, c, 0.6)
    elif style in ("beard", "long_beard"):
        L, R = hx - hw / 2, hx + hw / 2
        p = skia.Path()
        y0 = hy + hh * 0.02
        bottom = hy + hh * (0.62 if style == "beard" else 1.05)
        p.moveTo(L + 2, y0)
        p.quadTo(L + 4, bottom, hx, bottom)
        p.quadTo(R - 4, bottom, R - 2, y0)
        p.lineTo(R - hw * 0.12, y0)
        p.quadTo(hx, hy + hh * 0.16, L + hw * 0.12, y0)
        p.close()
        shape(cv, pen, p, c)
        # mouth hole
        cv.drawOval(skia.Rect.MakeXYWH(hx - hw * 0.12, hy + hh * 0.17, hw * 0.24, hh * 0.13), pen.fill(shade(hexc(c), 0.6)))


def draw_hat(cv, pen, kind, hx, hy, hw, hh, color=None):
    top = hy - hh / 2
    if kind == "crown":
        pts = [(hx - hw * 0.34, top + 10), (hx - hw * 0.34, top - hh * 0.28), (hx - hw * 0.17, top - hh * 0.1),
               (hx, top - hh * 0.36), (hx + hw * 0.17, top - hh * 0.1), (hx + hw * 0.34, top - hh * 0.28),
               (hx + hw * 0.34, top + 10)]
        shape(cv, pen, poly_path(pts), color or "#FFC928")
        for x in (-0.17, 0, 0.17):
            cv.drawCircle(hx + hw * x, top - hh * 0.02, hw * 0.035, pen.fill("#E8344E"))
    elif kind == "tophat":
        shape(cv, pen, rrect_path(hx - hw * 0.28, top - hh * 0.55, hw * 0.56, hh * 0.6, 8), color or "#1F1F27")
        shape(cv, pen, rrect_path(hx - hw * 0.45, top - 4, hw * 0.9, hh * 0.1, 8), color or "#1F1F27")
        cv.drawRect(skia.Rect.MakeXYWH(hx - hw * 0.28, top - hh * 0.12, hw * 0.56, hh * 0.08), pen.fill("#B3263A"))
    elif kind == "party":
        p = poly_path([(hx - hw * 0.2, top + 6), (hx + hw * 0.05, top - hh * 0.55), (hx + hw * 0.24, top + 6)])
        shape(cv, pen, p, color or "#9B5CFF")
        cv.drawCircle(hx + hw * 0.05, top - hh * 0.55, hw * 0.05, pen.fill("#FFD21F"))
    elif kind == "chef":
        shape(cv, pen, rrect_path(hx - hw * 0.3, top - hh * 0.35, hw * 0.6, hh * 0.4, 10), "#FFFFFF")
        for x in (-0.22, 0, 0.22):
            shape(cv, pen, oval_path(hx + hw * x, top - hh * 0.38, hw * 0.16, hh * 0.15), "#FFFFFF")
    elif kind == "helmet_roman":
        p = skia.Path()
        p.addArc(skia.Rect.MakeLTRB(hx - hw * 0.56, top - hh * 0.12, hx + hw * 0.56, top + hh * 0.9), 180, 180)
        p.close()
        shape(cv, pen, p, "#C9A23A")
        shape(cv, pen, rrect_path(hx - hw * 0.08, top - hh * 0.5, hw * 0.16, hh * 0.45, 12), color or "#C8202F")
    elif kind == "helmet_viking":
        p = skia.Path()
        p.addArc(skia.Rect.MakeLTRB(hx - hw * 0.54, top - hh * 0.1, hx + hw * 0.54, top + hh * 0.8), 180, 180)
        p.close()
        for side in (-1, 1):
            h = skia.Path()
            x = hx + side * hw * 0.48
            h.moveTo(x, top + hh * 0.2)
            h.quadTo(x + side * hw * 0.3, top + hh * 0.1, x + side * hw * 0.22, top - hh * 0.4)
            h.quadTo(x + side * hw * 0.05, top - hh * 0.05, x - side * hw * 0.04, top + hh * 0.08)
            h.close()
            shape(cv, pen, h, "#F2E6C9")
        shape(cv, pen, p, "#8C939C")
    elif kind == "helmet":  # modern / WW soldier
        p = skia.Path()
        p.addArc(skia.Rect.MakeLTRB(hx - hw * 0.6, top - hh * 0.15, hx + hw * 0.6, top + hh * 0.75), 180, 180)
        p.close()
        shape(cv, pen, p, color or "#5D6B3A")
        shape(cv, pen, rrect_path(hx - hw * 0.66, top + hh * 0.18, hw * 1.32, hh * 0.08, 6), color or "#5D6B3A")
    elif kind == "military_cap":
        shape(cv, pen, rrect_path(hx - hw * 0.5, top - hh * 0.2, hw, hh * 0.3, 18), color or "#5B6B3D")
        shape(cv, pen, rrect_path(hx - hw * 0.45, top + hh * 0.06, hw * 0.9, hh * 0.08, 6), "#2A2A2A")
    elif kind == "wizard":
        p = poly_path([(hx - hw * 0.5, top + 14), (hx + hw * 0.12, top - hh * 0.95), (hx + hw * 0.5, top + 14)])
        shape(cv, pen, p, color or "#3D3AA8")
        shape(cv, pen, rrect_path(hx - hw * 0.62, top - 2, hw * 1.24, hh * 0.1, 10), color or "#3D3AA8")
    elif kind == "laurel":
        for side in (-1, 1):
            for i in range(5):
                x = hx + side * hw * (0.12 + i * 0.09)
                shape(cv, pen, oval_path(x, top + hh * 0.08 + i * 3, hw * 0.06, hh * 0.035), "#5DA544", 0.5)
    elif kind == "hood":
        p = skia.Path()
        p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(hx - hw * 0.62, top - hh * 0.15, hx + hw * 0.62, hy + hh * 0.55), hw * 0.5, hw * 0.5))
        shape(cv, pen, p, color or "#5A4636")
    elif kind == "turban":
        shape(cv, pen, oval_path(hx, top + hh * 0.02, hw * 0.56, hh * 0.3), color or "#E3E0D3")
    elif kind == "bandana":
        shape(cv, pen, rrect_path(hx - hw * 0.52, top + hh * 0.05, hw * 1.04, hh * 0.14, 8), color or "#D33A2C")
    elif kind == "headphones":
        cv.drawArc(skia.Rect.MakeLTRB(hx - hw * 0.55, top - hh * 0.1, hx + hw * 0.55, hy + hh * 0.2), 180, 180, False, pen.line(1.4))
        for side in (-1, 1):
            shape(cv, pen, rrect_path(hx + side * hw * 0.5 - hw * 0.08, hy - hh * 0.12, hw * 0.16, hh * 0.28, 12), color or "#E8344E")


def draw_glasses(cv, pen, kind, hx, hy, hw, hh):
    ey = hy - hh * 0.03
    s = min(hw, hh)
    for side in (-1, 1):
        x = hx + side * hw * 0.2
        r = skia.Rect.MakeXYWH(x - s * 0.12, ey - s * 0.09, s * 0.24, s * 0.18)
        if kind == "sunglasses":
            cv.drawRRect(skia.RRect.MakeRectXY(r, 12, 12), paint(0xFF141414))
            cv.drawLine(r.left() + 8, r.top() + 8, r.left() + 22, r.top() + 4, paint(0x88FFFFFF, stroke=4))
        else:
            cv.drawRRect(skia.RRect.MakeRectXY(r, 14, 14), paint(pen.ink, stroke=s * 0.022))
    cv.drawLine(hx - hw * 0.08, ey - s * 0.03, hx + hw * 0.08, ey - s * 0.03, paint(pen.ink, stroke=s * 0.02))


# ------------------------------------------------------------------ drawing: torso outfits
def draw_torso(cv, pen, spec, x0, y0, w, h, geom):
    shirt = spec.get("shirt", "#3B82F6")
    det = spec.get("outfit", spec.get("detail"))
    r = geom.corner * 0.6
    if det in ("robe", "toga", "dress", "tunic", "coat"):
        flare = {"robe": 0.25, "toga": 0.18, "dress": 0.3, "tunic": 0.12, "coat": 0.08}[det]
        down = {"robe": geom.leg_len * 0.85, "toga": geom.leg_len * 0.6, "dress": geom.leg_len * 0.55,
                "tunic": geom.leg_len * 0.35, "coat": geom.leg_len * 0.45}[det]
        p = skia.Path()
        p.moveTo(x0 + r * 0.5, y0)
        p.lineTo(x0 + w - r * 0.5, y0)
        p.quadTo(x0 + w, y0, x0 + w, y0 + r)
        p.lineTo(x0 + w + w * flare, y0 + h + down)
        p.lineTo(x0 - w * flare, y0 + h + down)
        p.lineTo(x0, y0 + r)
        p.quadTo(x0, y0, x0 + r * 0.5, y0)
        p.close()
        shape(cv, pen, p, shirt, shade_side=1)
        if det == "toga":
            sash = poly_path([(x0 + w * 0.15, y0), (x0 + w * 0.4, y0), (x0 + w * 1.05, y0 + h * 0.95), (x0 + w * 0.8, y0 + h + down * 0.4)])
            shape(cv, pen, sash, spec.get("trim", "#C8202F"), 0.6)
        if det == "coat":
            cv.drawLine(x0 + w / 2, y0 + 10, x0 + w / 2, y0 + h + down, pen.line(0.6))
        if det == "robe":
            shape(cv, pen, rrect_path(x0 - 4, y0 + h * 0.55, w + 8, h * 0.1, 6), spec.get("trim", "#C9A23A"), 0.6)
        return
    shape(cv, pen, rrect_path(x0, y0, w, h, r), shirt, shade_side=1)
    cx = x0 + w / 2
    if det == "stripe":
        cv.save(); cv.clipPath(rrect_path(x0, y0, w, h, r), doAntiAlias=True)
        cv.drawRect(skia.Rect.MakeXYWH(x0, y0 + h * 0.42, w, h * 0.16), pen.fill(spec.get("trim", "#FFFFFF")))
        cv.restore(); cv.drawPath(rrect_path(x0, y0, w, h, r), pen.line())
    elif det in ("tie", "suit"):
        if det == "suit":
            cv.drawPath(poly_path([(cx - w * 0.22, y0), (cx + w * 0.22, y0), (cx, y0 + h * 0.5)]), pen.fill("#FFFFFF"))
            for side in (-1, 1):
                lap = poly_path([(cx + side * w * 0.22, y0), (cx + side * w * 0.04, y0 + h * 0.55), (cx + side * w * 0.3, y0 + h * 0.3)])
                shape(cv, pen, lap, shade(pen.col(shirt), 0.75), 0.5)
        tie = poly_path([(cx - w * 0.06, y0 + 6), (cx + w * 0.06, y0 + 6), (cx + w * 0.08, y0 + h * 0.55), (cx, y0 + h * 0.66), (cx - w * 0.08, y0 + h * 0.55)])
        shape(cv, pen, tie, spec.get("trim", "#D33A2C"), 0.6)
    elif det == "collar":
        for side in (-1, 1):
            shape(cv, pen, poly_path([(cx, y0 + 4), (cx + side * w * 0.3, y0), (cx + side * w * 0.22, y0 + h * 0.18)]), "#FFFFFF", 0.5)
    elif det == "apron":
        shape(cv, pen, rrect_path(x0 + w * 0.18, y0 + h * 0.15, w * 0.64, h * 0.85 + 10, 10), spec.get("trim", "#FFFFFF"), 0.6)
    elif det == "hoodie":
        shape(cv, pen, rrect_path(x0 + w * 0.2, y0 + h * 0.55, w * 0.6, h * 0.3, 12), shade(pen.col(shirt), 0.85), 0.5)
        for side in (-1, 1):
            cv.drawLine(cx + side * w * 0.1, y0 + 6, cx + side * w * 0.1, y0 + h * 0.35, pen.line(0.5))
    elif det in ("uniform", "police"):
        for side in (-1, 1):
            shape(cv, pen, rrect_path(cx + side * w * 0.2 - w * 0.1, y0 + h * 0.18, w * 0.2, h * 0.14, 5), shade(pen.col(shirt), 0.85), 0.4)
        cv.drawCircle(cx - w * 0.22, y0 + h * 0.48, w * 0.06, pen.fill("#FFC928"))
        cv.drawLine(cx, y0 + 8, cx, y0 + h - 8, pen.line(0.4))
        if det == "uniform":
            shape(cv, pen, rrect_path(x0 - 2, y0 + h * 0.72, w + 4, h * 0.1, 4), "#3D2B1F", 0.5)
    elif det == "armor":
        cv.save(); cv.clipPath(rrect_path(x0, y0, w, h, r), doAntiAlias=True)
        for i in range(4):
            cv.drawLine(x0, y0 + h * (0.3 + i * 0.17), x0 + w, y0 + h * (0.3 + i * 0.17), pen.line(0.5))
        cv.restore()
        for side in (-1, 1):
            shape(cv, pen, oval_path(cx + side * w * 0.5, y0 + 10, w * 0.2, h * 0.12), shade(pen.col(shirt), 0.85), 0.6)
    elif det == "labcoat":
        cv.drawLine(cx, y0 + 6, cx, y0 + h, pen.line(0.6))
        shape(cv, pen, rrect_path(x0 + w * 0.62, y0 + h * 0.2, w * 0.2, h * 0.14, 4), "#FFFFFF", 0.4)
    elif det == "vest":
        for side in (-1, 1):
            shape(cv, pen, rrect_path(cx + side * w * 0.12 - (w * 0.38 if side < 0 else 0), y0, w * 0.38, h, r * 0.6), spec.get("trim", "#5A4636"), 0.6)
    if spec.get("number"):
        from .common import font as _font
        f = _font("Black", h * 0.42)
        s = str(spec["number"])
        cv.drawString(s, cx - f.measureText(s) / 2, y0 + h * 0.7, f, pen.fill("#FFFFFF"))
    if spec.get("cape"):
        pass  # cape drawn behind in draw_person


# ------------------------------------------------------------------ drawing: person
def draw_person(cv, pen, spec, pose, face, geom, look=0.0, blink=0.0, talk=0.0, t=0.0, held=None):
    """Draw at origin = point between the feet on the ground. y grows downward."""
    g = geom
    head_scale = spec.get("_head", 1.0)
    skin = spec.get("skin", "#F2C79B")
    pants = spec.get("pants", "#24324A")
    shoes = spec.get("shoes", "#2A1D17")
    sit, lie = pose["sit"], pose["lie"]
    cv.save()
    cv.translate(pose["sx"], 0)
    if lie > 0:
        cv.translate(0, -g.leg_w * 0.5 * lie)
        cv.rotate(-90 * lie)
        cv.translate(0, g.leg_len * 0.45 * lie)
    cv.rotate(pose["rot"])
    cv.scale(1, pose["squash"])
    hip_y = -g.leg_len * (1 - 0.55 * sit) + pose["by"]
    tw, th = g.torso_w, g.torso_h
    top = hip_y - th
    hw, hh = g.head_w * head_scale, g.head_h * head_scale
    neck_y = top - g.neck
    # cape / long hair behind body
    if spec.get("cape"):
        cp = poly_path([(-tw * 0.45, top + 6), (tw * 0.45, top + 6), (tw * 0.75, hip_y + g.leg_len * 0.75), (-tw * 0.75, hip_y + g.leg_len * 0.75)])
        shape(cv, pen, cp, spec["cape"])
    # legs
    for side, a, lift in ((-1, pose["ll"], pose["lift_l"]), (1, pose["lr"], pose["lift_r"])):
        hx = side * tw * 0.24
        L = g.leg_len * (1 - lift)
        if sit > 0:
            L = g.leg_len * (1 - 0.55 * sit)
            a = a + 55 * sit
        ar = math.radians(a)
        fx, fy = hx + side * math.sin(ar) * L, hip_y + math.cos(ar) * L
        shape(cv, pen, capsule(hx, hip_y - 10, fx, fy, g.leg_w), pants)
        fw, fh = g.foot
        shape(cv, pen, rrect_path(fx - fw / 2 + side * 6, fy - fh * 0.55, fw, fh, fh / 2), shoes)
    # back hair
    hcy = neck_y - hh / 2
    cv.save()
    cv.rotate(pose["hrot"] * 0.4)
    draw_hair(cv, pen, spec.get("hair"), spec.get("hair_color"), 0, hcy, hw, hh, g, back=True)
    cv.restore()
    # torso
    draw_torso(cv, pen, spec, -tw / 2, top, tw, th, g)
    # arms (drawn over torso)
    hands = []
    for side, a, e in ((-1, pose["al"], pose["el"]), (1, pose["ar"], pose["er"])):
        sx, sy = side * (tw / 2 - g.arm_w * 0.2), top + g.arm_w * 0.6
        a1, a2 = math.radians(a), math.radians(a + e)
        l1, l2 = g.arm_len * 0.52, g.arm_len * 0.5
        ex, ey = sx + side * math.sin(a1) * l1, sy + math.cos(a1) * l1
        hx, hy = ex + side * math.sin(a2) * l2, ey + math.cos(a2) * l2
        sleeve = spec.get("sleeve", spec.get("shirt", "#3B82F6"))
        if spec.get("outfit") in ("armor", "toga"):
            sleeve = skin
        shape(cv, pen, capsule(sx, sy, ex, ey, g.arm_w), sleeve)
        shape(cv, pen, capsule(ex, ey, hx, hy, g.arm_w * 0.92), skin if spec.get("short_sleeves") else sleeve)
        shape(cv, pen, oval_path(hx, hy, g.hand_r, g.hand_r), spec.get("gloves", skin))
        hands.append((hx, hy))
    # head
    cv.save()
    cv.translate(0, neck_y)
    cv.rotate(pose["hrot"])
    cv.translate(0, -neck_y)
    if g.head_shape == "square":
        hp = rrect_path(-hw / 2, hcy - hh / 2, hw, hh, g.corner * head_scale)
    else:
        hp = oval_path(0, hcy, hw / 2, hh / 2)
    shape(cv, pen, hp, skin, shade_side=1)
    if g.head_shape != "square":  # ears
        for side in (-1, 1):
            shape(cv, pen, oval_path(side * hw * 0.49, hcy + hh * 0.02, hw * 0.07, hh * 0.1), skin, 0.6)
        shape(cv, pen, hp, skin, shade_side=1)
    draw_face(cv, pen, 0, hcy + (hh * 0.05 if g.head_shape != "square" else 0), hw, hh, face, look, blink, talk, t)
    if g.head_shape != "square":  # nose
        cv.drawArc(skia.Rect.MakeXYWH(-hw * 0.04 + look * hw * 0.07, hcy + hh * 0.06, hw * 0.08, hh * 0.08), 200, 160, False, pen.line(0.5))
    draw_beard(cv, pen, spec.get("beard"), spec.get("beard_color", spec.get("hair_color")), 0, hcy, hw, hh)
    draw_hair(cv, pen, spec.get("hair"), spec.get("hair_color"), 0, hcy, hw, hh, g)
    for acc in spec.get("acc", []) or []:
        if acc in ("glasses", "sunglasses"):
            draw_glasses(cv, pen, acc, 0, hcy + (hh * 0.05 if g.head_shape != "square" else 0), hw, hh)
        else:
            draw_hat(cv, pen, acc, 0, hcy, hw, hh, spec.get("hat_color"))
    cv.restore()
    cv.restore()
    return hands, (0, hcy, hw, hh)


# ------------------------------------------------------------------ creature (horror)
def draw_creature(cv, pen, spec, pose, face, geom, t=0.0, look=0.0):
    """Tall, thin, pale thing with a wide grin and glowing eyes."""
    k = spec.get("_head", 1.0)
    pale = spec.get("skin", "#BFBFBF")
    s = spec.get("size", 1.0)
    cv.save()
    cv.translate(pose["sx"], 0)
    if spec.get("ceiling"):
        cv.scale(1, -1)
    cv.rotate(pose["rot"])
    leg, tw, th = 330 * s, 70 * s, 250 * s
    hip = -leg * pose["squash"] + pose["by"]
    top = hip - th
    lw = pen.outline
    for side, a in ((-1, pose["ll"] + 6), (1, pose["lr"] + 6)):
        ar = math.radians(a)
        kx, ky = side * tw * 0.3 + side * math.sin(ar) * leg * 0.5 + side * 18, hip + math.cos(ar) * leg * 0.5
        fx, fy = side * tw * 0.3 + side * math.sin(ar) * leg, hip + math.cos(ar) * leg
        shape(cv, pen, capsule(side * tw * 0.3, hip, kx, ky, 26 * s), pale)
        shape(cv, pen, capsule(kx, ky, fx, fy, 22 * s), pale)
    body = skia.Path()
    body.moveTo(-tw / 2, top + 20)
    body.cubicTo(-tw * 0.9, top + th * 0.5, -tw * 0.3, hip, 0, hip + 10)
    body.cubicTo(tw * 0.3, hip, tw * 0.9, top + th * 0.5, tw / 2, top + 20)
    body.close()
    shape(cv, pen, body, pale)
    for i in range(4):  # ribs
        y = top + th * (0.25 + i * 0.12)
        cv.drawArc(skia.Rect.MakeXYWH(-tw * 0.32, y, tw * 0.64, 22 * s), 20, 140, False, pen.line(0.45))
    hands = []
    for side, a, e in ((-1, pose["al"], pose["el"]), (1, pose["ar"], pose["er"])):
        sx, sy = side * tw * 0.45, top + 26
        a1, a2 = math.radians(a), math.radians(a + e)
        l1, l2 = 230 * s, 220 * s
        ex, ey = sx + side * math.sin(a1) * l1, sy + math.cos(a1) * l1
        hx, hy = ex + side * math.sin(a2) * l2, ey + math.cos(a2) * l2
        shape(cv, pen, capsule(sx, sy, ex, ey, 22 * s), pale)
        shape(cv, pen, capsule(ex, ey, hx, hy, 19 * s), pale)
        for fi in range(4):  # long fingers
            fa = a2 + math.radians(-30 + fi * 20)
            cv.drawLine(hx, hy, hx + side * math.sin(fa) * 60 * s, hy + math.cos(fa) * 60 * s, paint(pen.ink, stroke=lw * 2.6))
            cv.drawLine(hx, hy, hx + side * math.sin(fa) * 60 * s, hy + math.cos(fa) * 60 * s, paint(pen.col(pale), stroke=lw * 1.2))
        hands.append((hx, hy))
    hw, hh = 150 * s * k, 175 * s * k
    hcy = top - hh * 0.38
    cv.save()
    cv.translate(0, top)
    cv.rotate(pose["hrot"] * 1.6)
    cv.translate(0, -top)
    hp = oval_path(0, hcy, hw / 2, hh / 2)
    shape(cv, pen, hp, pale)
    glow = spec.get("eyes", "#E6F25A")
    for side in (-1, 1):
        x, y = side * hw * 0.2 + look * 8, hcy - hh * 0.08
        gp = skia.Paint(AntiAlias=True, Color=hexc(glow))
        gp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14 * s))
        cv.drawCircle(x, y, 26 * s, gp)
        cv.drawOval(skia.Rect.MakeLTRB(x - 20 * s, y - 15 * s, x + 20 * s, y + 15 * s), paint(hexc(glow)))
        cv.drawCircle(x + look * 6, y, 6 * s, paint(0xFF111111))
    # grin
    gw = hw * (0.36 + 0.06 * math.sin(t * 0.7)) * spec.get("grin", 1.0)
    gy = hcy + hh * 0.2
    p = skia.Path()
    p.moveTo(-gw, gy - 8 * s)
    p.quadTo(0, gy + 26 * s, gw, gy - 8 * s)
    p.quadTo(0, gy + 52 * s, -gw, gy - 8 * s)
    p.close()
    cv.drawPath(p, paint(0xFF141010))
    cv.save(); cv.clipPath(p, doAntiAlias=True)
    n = 12
    for i in range(n):
        x = -gw + (2 * gw) * (i + 0.5) / n
        cv.drawRect(skia.Rect.MakeXYWH(x - gw / n * 0.42, gy - 20 * s, gw / n * 0.84, 34 * s), paint(0xFFEDEDE0))
    cv.restore()
    cv.drawPath(p, pen.line(0.7))
    cv.restore()
    cv.restore()
    return hands, (0, hcy, hw, hh)


# ------------------------------------------------------------------ animals
def draw_dog(cv, pen, spec, pose, t=0.0, act="idle", talk=0.0, facing=1):
    c = spec.get("skin", "#C98B4F")
    s = spec.get("size", 1.0)
    cv.save()
    cv.scale(facing * s, s)
    bob = pose["by"] * 0.5
    bark = act == "bark"
    stare = act in ("stare", "still")
    sitting = act == "sit" or stare
    breed = spec.get("breed")  # None (dog) | "bear" | "pig" | "cat"
    # legs
    for x in (-70, -45, 45, 70):
        if sitting and x < 0:
            continue
        sw = math.sin(t * 12 + x) * 10 if act in ("walk", "run") else 0
        shape(cv, pen, capsule(x, -70 + bob, x + sw, -6, {"bear": 30, "cat": 16}.get(breed, 22)), c)
    if sitting:
        shape(cv, pen, oval_path(-60, -40, 50, 38), c)
    tail_a = math.sin(t * (14 if act in ("wag", "happy") else 3)) * 25
    if breed == "pig":  # curly tail
        tp = skia.Path()
        tp.moveTo(-105, -100 + bob)
        tp.cubicTo(-150, -110 + bob, -140, -150 + bob, -120, -135 + bob)
        cv.drawPath(tp, paint(pen.ink, stroke=14))
        cv.drawPath(tp, paint(pen.col(c), stroke=6))
    elif breed == "cat":  # long tail curling up
        tp = skia.Path()
        tp.moveTo(-95, -95 + bob)
        tp.cubicTo(-160, -105 + bob, -120, -200 + bob, -160 + tail_a * 0.4, -235 + bob)
        cv.drawPath(tp, paint(pen.ink, stroke=18))
        cv.drawPath(tp, paint(pen.col(c), stroke=8))
    elif breed != "bear":
        tp = skia.Path()
        tp.moveTo(-95, -95 + bob)
        tp.quadTo(-140, -130 + bob + tail_a, -150, -165 + tail_a)
        cv.drawPath(tp, paint(pen.ink, stroke=24))
        cv.drawPath(tp, paint(pen.col(c), stroke=12))
    body_y = -95 + bob - (25 if sitting else 0)
    body = rrect_path(-110, body_y - 40, 200, 85, 42)
    if sitting:
        m = skia.Matrix(); m.setRotate(-24, -20, body_y); body.transform(m)
    shape(cv, pen, body, c, shade_side=1)
    hb = -40 if bark else 0
    hx, hy = 100, body_y - 70 + math.sin(t * 9) * 6 * bark - (20 if sitting else 0)
    if breed == "bear":
        for ex in (-28, 18):
            shape(cv, pen, oval_path(hx + ex, hy - 46, 18, 18), c)
    elif breed == "cat":
        for ex in (-32, 14):
            shape(cv, pen, poly_path([(hx + ex - 16, hy - 30), (hx + ex + 2, hy - 86), (hx + ex + 22, hy - 34)]), c)
    elif breed == "pig":
        for ex in (-30, 10):
            shape(cv, pen, poly_path([(hx + ex - 16, hy - 36), (hx + ex + 4, hy - 78), (hx + ex + 22, hy - 32)]), shade(pen.col(c), 0.85))
    else:
        shape(cv, pen, oval_path(hx - 20, hy - 25, 26, 46), shade(pen.col(c), 0.7))  # ear back
    shape(cv, pen, oval_path(hx, hy, 58, 52), c, shade_side=1)
    if breed == "pig":
        shape(cv, pen, oval_path(hx + 58, hy + 10, 20, 26), shade(pen.col(c), 1.1))
        for dy in (2, 18):
            cv.drawCircle(hx + 62, hy + dy, 4, paint(pen.ink))
    elif breed == "cat":
        shape(cv, pen, poly_path([(hx + 40, hy + 4), (hx + 56, hy + 4), (hx + 48, hy + 14)]), "#E89AA8")
        for dy in (8, 20):
            cv.drawLine(hx + 52, hy + dy, hx + 92, hy + dy - 6 + (dy - 8), pen.line(0.4))
    else:
        sw_ = 48 if breed == "bear" else 70
        snout = rrect_path(hx + 20, hy - 2 + (6 if bark else 0), sw_, 42, 20)
        shape(cv, pen, snout, shade(pen.col(c), 1.15))
        cv.drawCircle(hx + 20 + sw_ - 2, hy + 6, 11, paint(pen.ink))
    if bark:
        cv.drawRect(skia.Rect.MakeXYWH(hx + 30, hy + 34, 54, 16), paint(0xFF3B1414))
    eye_open = 1.0 if not stare else 1.0
    cv.drawCircle(hx + 14, hy - 14, 9 * eye_open, paint(pen.ink))
    if stare:
        cv.drawCircle(hx + 14, hy - 14, 14, paint(pen.ink, stroke=3))
    if breed is None:
        shape(cv, pen, oval_path(hx - 30, hy - 10, 22, 44), shade(pen.col(c), 0.7))  # ear front
    cv.restore()
    return [], (hx * facing * s, hy * s, 116 * s, 104 * s)


def draw_bird(cv, pen, spec, pose, t=0.0, act="idle", facing=1):
    """Emu-like big flightless bird."""
    c = spec.get("skin", "#6E5A48")
    s = spec.get("size", 1.0)
    cv.save()
    cv.scale(facing * s, s)
    run = act in ("walk", "run")
    sp = 14 if act == "run" else 8
    for i, side in enumerate((-1, 1)):
        sw = math.sin(t * sp + i * math.pi) * (30 if run else 2)
        kx, ky = side * 14 + sw * 0.5, -150
        fx, fy = side * 14 + sw, 0
        cv.drawLine(side * 14, -230, kx + 12, ky, paint(pen.ink, stroke=18))
        cv.drawLine(kx + 12, ky, fx, fy, paint(pen.ink, stroke=14))
        cv.drawLine(side * 14, -230, kx + 12, ky, paint(pen.col("#7F7766"), stroke=10))
        cv.drawLine(kx + 12, ky, fx, fy, paint(pen.col("#7F7766"), stroke=7))
        for toe in (-30, 0, 30):
            a = math.radians(toe)
            cv.drawLine(fx, fy, fx + math.cos(a) * 32, fy - math.sin(a) * 8, paint(pen.ink, stroke=7))
    bob = abs(math.sin(t * sp)) * 10 if run else math.sin(t * 2) * 3
    body = skia.Path()
    body.addOval(skia.Rect.MakeLTRB(-120, -360 - bob, 110, -200 - bob))
    shape(cv, pen, body, c, shade_side=1)
    for i in range(9):  # shaggy feathers
        x = -110 + i * 25
        cv.drawLine(x, -230 - bob, x - 6, -195 - bob + (i % 2) * 10, pen.line(0.5))
    neck = skia.Path()
    neck.moveTo(70, -320 - bob)
    nk = math.sin(t * sp) * 8 if run else math.sin(t * 1.5) * 6
    neck.cubicTo(110, -400, 90 + nk, -470, 120 + nk, -540 - bob)
    cv.drawPath(neck, paint(pen.ink, stroke=44))
    cv.drawPath(neck, paint(pen.col("#5E6A88"), stroke=32))
    hx, hy = 125 + nk, -550 - bob
    shape(cv, pen, oval_path(hx, hy, 38, 30), "#5E6A88")
    shape(cv, pen, poly_path([(hx + 28, hy - 6), (hx + 82, hy + 4), (hx + 28, hy + 14)]), "#3A3226")
    cv.drawCircle(hx + 10, hy - 8, 12, paint(0xFFFFFFFF))
    cv.drawCircle(hx + 13, hy - 8, 6, paint(pen.ink))
    if spec.get("angry", act in ("run", "attack")):
        cv.drawLine(hx - 6, hy - 26, hx + 24, hy - 16, paint(pen.ink, stroke=7))
    cv.restore()
    return [], ((hx) * facing * s, hy * s, 76 * s, 60 * s)
