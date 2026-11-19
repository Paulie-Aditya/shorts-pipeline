"""Horror shorts: the Rules After Dark doodle look, cropped to vertical 1080x1920.

Same scenes, cast and line extras as the horror style (card, dark, flicker, red, glitch),
plus word-by-word captions (white, *starred* words red). The camera sees about a quarter
of each 16:9 room, so place props near the middle (x 0.2-0.8) for wide shots.
"""
import skia

from core.common import clamp, draw_text_outlined, ease_out_back, font, paint, with_alpha, wrap_text
from styles.doodle import Doodle, RED, WHITE


class DoodleVertical(Doodle):
    name = "horror_shorts"
    W, H, fps = 1080, 1920, 30
    # world height is 1080, so the camera needs zoom >= 1.78 to fill a 1920-tall frame
    zoom = {"wide": 1.8, "medium": 2.25, "close": 3.0, "extreme": 4.0}
    head_frac = {"medium": 0.40, "close": 0.42, "extreme": 0.45}
    wide_y = 540
    gap = 0.25
    lead_in = 0.2
    tail = 1.2
    fade_out = 0.6
    trans_dur = 0.35
    default_move = "push"
    captions = True
    caption_words = 3
    voice, speed = "am_fenrir", 1.0
    span = 640  # world units the x 0..1 actor/prop scale covers (about one wide frame)

    def wx(self, x):
        return self.world_w / 2 + (x - 0.5) * self.span

    def scene_void(self, cv, label):
        if label:
            f = font("Black", 64)
            lines = wrap_text(f, label.upper(), 540)
            for j, l in enumerate(lines):
                cv.drawString(l, 1200 - f.measureText(l) / 2, 540 - (len(lines) - 1) * 36 + j * 72, f, paint(WHITE))

    def draw_caption(self, cv, words, age):
        f = font("ExtraBold", 84)
        hot = any("*" in w for w in words)
        text = " ".join(w.replace("*", "") for w in words).upper()
        sc = 1 + 0.15 * (1 - ease_out_back(clamp(age / 0.12)))
        cv.save()
        cv.translate(self.W / 2, self.H * 0.74)
        cv.scale(sc, sc)
        for j, l in enumerate(wrap_text(f, text, self.W * 0.84)):
            draw_text_outlined(cv, l, 0, j * 94, f, RED if hot else WHITE, 0xFF000000, 14)
        cv.restore()

    def draw_cards(self, cv, ls, t):
        c = ls.raw.get("card")
        if not c:
            return
        lt = t - ls.start
        dur = ls.end - ls.start
        a = clamp(lt / 0.25) * clamp((dur - lt) / 0.3)
        if c.get("pos") == "top":
            # scene-first opening (20 Nov test): the room stays visible, the rule sits in a dark band up top
            self._top_card(cv, c, a, lt, dur)
            return
        if c.get("full", True):
            cv.drawRect(skia.Rect.MakeWH(self.W, self.H), paint(with_alpha(0xFF000000, int(235 * a))))
        top, text, red = c.get("top", ""), c.get("text", ""), c.get("red", "")
        sc = 1 + 0.05 * clamp(lt / max(1, dur))
        cv.save()
        cv.translate(self.W / 2, self.H * 0.42)
        cv.scale(sc, sc)
        if top:
            size = 60
            while size > 34 and font("ExtraBold", size).measureText(top) > self.W * 0.9:
                size -= 2
            f = font("ExtraBold", size)
            cv.drawString(top, -f.measureText(top) / 2, -230, f, paint(with_alpha(0xFFBBBBBB, int(255 * a))))
        self._two_tone(cv, text, red, 0, 0, font("Black", 128), a, self.W * 0.88)
        cv.restore()

    def _top_card(self, cv, c, a, lt, dur):
        band = self.H * 0.34
        shader = skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, band)],
                                                [with_alpha(0xFF000000, int(235 * a)), with_alpha(0xFF000000, 0)],
                                                [0.6, 1.0])
        p = skia.Paint(Shader=shader)
        cv.drawRect(skia.Rect.MakeWH(self.W, band), p)
        top, text, red = c.get("top", ""), c.get("text", ""), c.get("red", "")
        cv.save()
        cv.translate(self.W / 2, 330)
        sc = 1 + 0.04 * clamp(lt / max(1, dur))
        cv.scale(sc, sc)
        if top:
            size = 52
            while size > 32 and font("ExtraBold", size).measureText(top) > self.W * 0.9:
                size -= 2
            f = font("ExtraBold", size)
            cv.drawString(top, -f.measureText(top) / 2, -130, f, paint(with_alpha(0xFFDDDDDD, int(255 * a))))
        self._two_tone(cv, text, red, 0, 0, font("Black", 104), a, self.W * 0.88)
        cv.restore()


STYLE = DoodleVertical()
