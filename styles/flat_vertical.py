"""History shorts (Wait, That Happened?): the flat explainer look, cropped to vertical 1080x1920.

Same scenes, props, cast and line extras as the history style (card, lower, stat), plus word-by-word
captions (white, *starred* words yellow). The camera sees about a quarter of each 16:9 scene, so put
actors and props near the middle (x 0.2-0.8) for wide shots, and keep any one shot to 1-2 actors.
"""
import math

import skia

from core.common import clamp, draw_text_outlined, ease_out, ease_out_back, font, paint, seeded, with_alpha, wrap_text
from core.props import _text_block
from core.rig import rrect_path, shape
from styles.flat import Flat, INK, grad

NAVY, YELLOW, RED = 0xFF1E2A47, 0xFFFFD21F, 0xFFE8344E


class FlatVertical(Flat):
    name = "history_shorts"
    W, H, fps = 1080, 1920, 30
    # world height is 1080, so the camera needs zoom >= 1.78 to fill a 1920-tall frame
    zoom = {"wide": 1.8, "medium": 2.25, "close": 3.0, "extreme": 4.0}
    head_frac = {"medium": 0.43, "close": 0.44, "extreme": 0.45}
    wide_y = 560
    gap = 0.18
    lead_in = 0.2
    tail = 1.0
    fade_out = 0.5
    trans_dur = 0.3
    default_trans = "cut"
    default_move = "push"
    captions = True
    caption_words = 2  # 1-2 word captions (16 Nov test; was 3)
    voice, speed = "bm_george+bm_fable", 1.05  # Wait, That Happened?'s own narrator (blend: no stock Kokoro voice)
    span = 640  # world units the x 0..1 actor/prop scale covers (about one wide frame)

    def wx(self, x):
        return self.world_w / 2 + (x - 0.5) * self.span

    # scenes whose text spans the 16:9 frame, redrawn to fit the ~600-unit-wide vertical view
    def scene_title(self, cv, label):
        grad(cv, 0, 0, self.world_w, self.world_h, "#1E2A47", "#3B4C7A")
        rng = seeded("t")
        for _ in range(40):
            cv.drawCircle(rng.uniform(0, 2400), rng.uniform(0, 1080), rng.uniform(40, 160), paint(0x0CFFFFFF))
        if label:
            f = font("Black", 96)
            lines = wrap_text(f, label.upper(), 520)
            while any(f.measureText(l) > 540 for l in lines) and f.getSize() > 40:
                f = font("Black", f.getSize() * 0.9)
                lines = wrap_text(f, label.upper(), 520)
            step = f.getSize() * 1.08
            for j, l in enumerate(lines):
                draw_text_outlined(cv, l, 1200, 420 - (len(lines) - 1) * step / 2 + j * step, f, 0xFFFFD21F, 0xFF101525, 12)

    def scene_newspaper(self, cv, label):
        grad(cv, 0, 0, 2400, 1080, "#3B3A36", "#24231F")
        cv.save(); cv.translate(1200, 540); cv.rotate(-3)
        shape(cv, self.pen, rrect_path(-275, -480, 550, 960, 6), "#F3EEDF")
        f = font("Black", 38)
        cv.drawString("THE DAILY CHRONICLE", -f.measureText("THE DAILY CHRONICLE") / 2, -420, f, paint(INK))
        cv.drawLine(-250, -398, 250, -398, paint(INK, stroke=4))
        cv.drawLine(-250, -388, 250, -388, paint(INK, stroke=2))
        _text_block(cv, self.pen, label or "EXTRA! EXTRA!", 0, -250, 500, 230, "#1A1A1A")
        shape(cv, self.pen, rrect_path(-250, -110, 230, 260, 4), "#CFC8B6", 0.5)
        for i in range(9):
            y = -100 + i * 30
            cv.drawLine(0, y, 250, y, paint(with_alpha(INK, 90), stroke=8))
        for i in range(8):
            y = 190 + i * 30
            cv.drawLine(-250, y, 250, y, paint(with_alpha(INK, 90), stroke=8))
        cv.restore()

    def draw_caption(self, cv, words, age):
        f = font("ExtraBold", 84)
        hot = any("*" in w for w in words)
        text = " ".join(w.replace("*", "") for w in words).upper()
        sc = 1 + 0.15 * (1 - ease_out_back(clamp(age / 0.12)))
        cv.save()
        cv.translate(self.W / 2, self.H * 0.73)
        cv.scale(sc, sc)
        for j, l in enumerate(wrap_text(f, text, self.W * 0.84)):
            draw_text_outlined(cv, l, 0, j * 94, f, YELLOW if hot else 0xFFFFFFFF, 0xFF101525, 14)
        cv.restore()

    def draw_cards(self, cv, ls, t):
        L = ls.raw
        lt = t - ls.start
        dur = ls.end - ls.start
        if L.get("card"):
            c = L["card"]
            a = clamp(lt / 0.25) * clamp((dur - lt) / 0.25)
            cv.drawRect(skia.Rect.MakeWH(self.W, self.H), paint(with_alpha(NAVY, int(245 * a))))
            k = ease_out_back(clamp(lt / 0.4))
            cv.save(); cv.translate(self.W / 2, self.H * 0.42); cv.scale(0.85 + 0.15 * k, 0.85 + 0.15 * k)
            size, txt = 112, c.get("text", "").upper()
            lines = wrap_text(font("Black", size), txt, self.W * 0.86)
            while size > 72 and len(lines) > 1 and len(lines[-1]) <= 3:  # no orphan "0" on its own line
                size -= 6
                lines = wrap_text(font("Black", size), txt, self.W * 0.86)
            while size > 56 and any(font("Black", size).measureText(l) > self.W * 0.9 for l in lines):  # one long word
                size -= 6
                lines = wrap_text(font("Black", size), txt, self.W * 0.86)
            f = font("Black", size)
            if c.get("top"):
                ft = font("ExtraBold", 54)
                s = c["top"].upper()
                cv.drawString(s, -ft.measureText(s) / 2, -110 - (len(lines) - 1) * 60, ft, paint(with_alpha(YELLOW, int(255 * a))))
            for j, l in enumerate(lines):
                draw_text_outlined(cv, l, 0, 30 + j * 124 - (len(lines) - 1) * 62, f, with_alpha(0xFFFFFFFF, int(255 * a)),
                                   with_alpha(0xFF101525, int(255 * a)), 12, shadow=False)
            cv.restore()
            if c.get("cta"):  # "follow for more" button under the card; pops in, then pulses gently
                k2 = ease_out_back(clamp((lt - 0.5) / 0.4))
                if k2 > 0:
                    s = c["cta"].upper()
                    fc = font("Black", 64)
                    w, h = fc.measureText(s) + 140, 130
                    pulse = 1 + 0.04 * math.sin(max(0.0, lt - 0.9) * 6)
                    cv.save(); cv.translate(self.W / 2, self.H * 0.42 + 300 + max(0, len(lines) - 1) * 62)
                    cv.scale(k2 * pulse, k2 * pulse)
                    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h), h / 2, h / 2),
                                 paint(with_alpha(RED, int(255 * a))))
                    cv.drawString(s, -fc.measureText(s) / 2, 23, fc, paint(with_alpha(0xFFFFFFFF, int(255 * a))))
                    cv.restore()
        if L.get("lower"):
            # place/date tag, top-left under the safe area (the caption owns the lower third)
            a = clamp(lt / 0.3) * clamp((dur - lt) / 0.3)
            x = -500 * (1 - ease_out(clamp(lt / 0.4)))
            f = font("ExtraBold", 48)
            s = L["lower"]
            while f.measureText(s) > self.W - 220 and f.getSize() > 30:
                f = font("ExtraBold", f.getSize() * 0.92)
            tw = f.measureText(s)
            y = 150
            cv.save(); cv.translate(x, 0)
            cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(60, y, tw + 80, 92), 16, 16), paint(with_alpha(NAVY, int(235 * a))))
            cv.drawRect(skia.Rect.MakeXYWH(60, y, 14, 92), paint(with_alpha(YELLOW, int(255 * a))))
            cv.drawString(s, 110, y + 62, f, paint(with_alpha(0xFFFFFFFF, int(255 * a))))
            cv.restore()
        if L.get("stat"):
            s = L["stat"]
            a = clamp((dur - lt) / 0.3)
            k = ease_out_back(clamp(lt / 0.4))
            cv.save(); cv.translate(self.W / 2, 400); cv.scale(k, k)
            box = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-300, -165, 600, 330), 34, 34)
            cv.drawRRect(box, paint(with_alpha(0xFFFFFFFF, int(242 * a))))
            cv.drawRRect(box, paint(with_alpha(INK, int(255 * a)), stroke=7))
            txt = s.get("text", "")
            if "count_to" in s:
                v = s.get("count_from", 0) + (s["count_to"] - s.get("count_from", 0)) * ease_out(clamp(lt / max(0.6, dur * 0.7)))
                txt = txt.replace("{n}", f"{v:,.0f}")
            f = font("Black", 128)
            while f.measureText(txt) > 540 and f.getSize() > 40:
                f = font("Black", f.getSize() * 0.9)
            cv.drawString(txt, -f.measureText(txt) / 2, 25, f, paint(with_alpha(RED, int(255 * a))))
            f2 = font("ExtraBold", 44)
            sub = s.get("sub", "").upper()
            cv.drawString(sub, -f2.measureText(sub) / 2, 112, f2, paint(with_alpha(INK, int(255 * a))))
            cv.restore()


STYLE = FlatVertical()
