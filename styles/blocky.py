"""Blocky town style: vertical 1080x1920 Shorts with big-headed block people.

Locations: street, street_night, park, bedroom, kitchen, classroom, shop,
office, town_hall, dream, downtown, hospital, void.
"""
import math

import skia

from core.common import font, hexc, paint, seeded, shade, with_alpha, wrap_text, draw_text_outlined
from core.rig import BLOCKY, Pen, oval_path, poly_path, rrect_path, shape
from core.props import _text_block, prop_house, prop_tree, prop_lamp, prop_plant
from core.style import Style

GROUND = 1390


def grad_rect(cv, x, y, w, h, c0, c1):
    sh = skia.GradientShader.MakeLinear([(x, y), (x, y + h)], [hexc(c0), hexc(c1)])
    cv.drawRect(skia.Rect.MakeXYWH(x, y, w, h), skia.Paint(Shader=sh))


class Blocky(Style):
    name = "shorts"
    W, H, fps = 1080, 1920, 30
    world_w, world_h = 1600, 1920
    ground_y = GROUND
    geom = BLOCKY
    pen = Pen("color", outline=7)
    bg = 0xFF87CEFA
    shadow = 0xFF1A1020
    voice, speed = "am_michael", 1.12
    gap = 0.08
    zoom = {"wide": 1.18, "medium": 1.6, "close": 2.15, "extreme": 3.0}
    char_h = 560
    char_scale = 1.12
    crowd_lift = 70
    wide_y = GROUND - 330

    def make_vignette(self):
        return super().make_vignette(0.3)

    def make_grain(self):
        return None  # clean cartoon look; grain also bloats file size

    # ------------------------------------------------------------ scenes
    def draw_scene(self, cv, name, label):
        fn = getattr(self, f"scene_{name}", None) if name != "sfx" else None
        if fn is None:
            raise KeyError(f"unknown scene '{name}' for shorts style")
        fn(cv, label)

    def _sky(self, cv, night=False):
        if night:
            grad_rect(cv, 0, 0, self.world_w, GROUND, "#0B1030", "#2B2F6B")
            rng = seeded("stars")
            for _ in range(90):
                cv.drawCircle(rng.uniform(0, self.world_w), rng.uniform(0, 900), rng.uniform(1.5, 4), paint(0xCCFFFFFF))
            g = skia.Paint(AntiAlias=True, Color=0x55FFF6C8)
            g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 40))
            cv.drawCircle(1250, 330, 130, g)
            cv.drawCircle(1250, 330, 95, paint(0xFFFFF6C8))
            cv.drawCircle(1285, 305, 85, paint(hexc("#16194A")))
        else:
            grad_rect(cv, 0, 0, self.world_w, GROUND, "#5FB8FF", "#CDEEFF")
            g = skia.Paint(AntiAlias=True, Color=0x66FFF3A0)
            g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 50))
            cv.drawCircle(1260, 300, 170, g)
            cv.drawCircle(1260, 300, 105, paint(hexc("#FFE36E")))

    def _cloud(self, cv, x, y, s=1.0, alpha=255):
        p = paint(with_alpha(0xFFFFFFFF, alpha))
        for dx, dy, r in ((0, 0, 70), (70, -30, 85), (150, 0, 70), (75, 25, 75)):
            cv.drawCircle(x + dx * s, y + dy * s, r * s, p)

    def _street_row(self, cv, night=False):
        colors = [("#F2B880", "#B5473A"), ("#9BD1A8", "#3E6E8E"), ("#F7D774", "#8E3B5B"), ("#C7B3F2", "#4D5D8A"), ("#F49A9A", "#5A4636")]
        x = -60
        i = 0
        while x < self.world_w + 100:
            c, r = colors[i % len(colors)]
            if night:
                c, r = shade(hexc(c), 0.45), shade(hexc(r), 0.45)
            cv.save()
            cv.translate(x + 200, 1300)
            cv.scale(0.95, 0.95)
            prop_house(cv, self.pen, {"color": c, "roof": r, "lit": night}, 0, 1)
            cv.restore()
            if i % 2 == 0:
                cv.save()
                cv.translate(x + 440, 1300)
                cv.scale(0.7, 0.7)
                prop_tree(cv, self.pen, {"color": "#2E6B3A" if night else "#4CAF50"}, 0, 1)
                cv.restore()
            x += 470
            i += 1

    def _sidewalk_road(self, cv, night=False):
        k = 0.45 if night else 1.0
        cv.drawRect(skia.Rect.MakeXYWH(0, 1300, self.world_w, 140), paint(shade(hexc("#D9D6CF"), k)))
        for x in range(0, self.world_w, 160):
            cv.drawLine(x, 1300, x - 30, 1440, paint(shade(hexc("#BDB9B0"), k), stroke=4))
        cv.drawRect(skia.Rect.MakeXYWH(0, 1440, self.world_w, 30), paint(shade(hexc("#A8A49B"), k)))
        cv.drawRect(skia.Rect.MakeXYWH(0, 1470, self.world_w, 450), paint(shade(hexc("#4A4D55"), k)))
        for x in range(40, self.world_w, 260):
            cv.drawRect(skia.Rect.MakeXYWH(x, 1680, 140, 22), paint(shade(hexc("#F5D04A"), k)))

    def scene_street(self, cv, label, night=False):
        self._sky(cv, night)
        if not night:
            for (x, y, s) in ((150, 260, 1.0), (620, 420, 0.8), (1000, 180, 0.9)):
                self._cloud(cv, x, y, s, 230)
        self._street_row(cv, night)
        self._sidewalk_road(cv, night)
        for x in (60, 1540):
            cv.save(); cv.translate(x, 1330); cv.scale(1.3, 1.3)
            prop_lamp(cv, self.pen, {"color": "#FFE58A"}, 0, 1)
            cv.restore()
        if label:
            cv.save(); cv.translate(1250, 1320)
            shape(cv, self.pen, rrect_path(-8, -330, 16, 330, 4), "#556070")
            shape(cv, self.pen, rrect_path(-150, -420, 300, 110, 12), "#2E8B57")
            _text_block(cv, self.pen, label, 0, -365, 270, 80, "#FFFFFF")
            cv.restore()

    def scene_street_night(self, cv, label):
        self.scene_street(cv, label, night=True)

    def scene_park(self, cv, label):
        self._sky(cv)
        for (x, y, s) in ((200, 300, 1.0), (900, 200, 0.8)):
            self._cloud(cv, x, y, s, 235)
        p = skia.Path()
        p.moveTo(0, 1150)
        p.cubicTo(400, 950, 700, 1100, 1000, 1000)
        p.cubicTo(1250, 930, 1450, 1050, 1600, 1000)
        p.lineTo(1600, 1400); p.lineTo(0, 1400); p.close()
        cv.drawPath(p, paint(hexc("#7CC46A")))
        for x, s in ((80, 1.2), (330, 0.9), (1180, 1.1), (1480, 1.3)):
            cv.save(); cv.translate(x, 1310); cv.scale(s, s)
            prop_tree(cv, self.pen, {"color": "#3E9B4F"}, 0, 1); cv.restore()
        grad_rect(cv, 0, 1280, self.world_w, 640, "#6DBE5A", "#4E9E43")
        pp = skia.Path()
        pp.moveTo(560, 1920); pp.lineTo(720, 1290); pp.lineTo(880, 1290); pp.lineTo(1040, 1920); pp.close()
        cv.drawPath(pp, paint(hexc("#E4CFA0")))
        shape(cv, self.pen, oval_path(1250, 1600, 220, 70), "#6EC6F0", 0.8)
        rng = seeded("flowers")
        for _ in range(40):
            x, y = rng.uniform(0, 1600), rng.uniform(1420, 1900)
            if 500 < x < 1100:
                continue
            cv.drawCircle(x, y, 9, paint(hexc(rng.choice(["#FF6F91", "#FFD21F", "#FFFFFF", "#A78BFA"]))))
        # bench
        cv.save(); cv.translate(300, 1330)
        shape(cv, self.pen, rrect_path(-150, -130, 300, 26, 8), "#9B6A3F")
        shape(cv, self.pen, rrect_path(-150, -200, 300, 26, 8), "#9B6A3F")
        for x in (-130, 110):
            shape(cv, self.pen, rrect_path(x, -110, 20, 110, 6), "#555B66")
        cv.restore()
        if label:
            cv.save(); cv.translate(1050, 1300)
            shape(cv, self.pen, rrect_path(-8, -260, 16, 260, 4), "#7A5A3C")
            shape(cv, self.pen, rrect_path(-140, -340, 280, 100, 12), "#FFF4D6")
            _text_block(cv, self.pen, label, 0, -290, 250, 70, "#2A1D17")
            cv.restore()

    def _room(self, cv, wall, floor, stripe=None):
        grad_rect(cv, 0, 0, self.world_w, GROUND, wall, shade(hexc(wall), 0.9))
        if stripe:
            for x in range(0, self.world_w, 90):
                cv.drawRect(skia.Rect.MakeXYWH(x, 0, 36, GROUND), paint(with_alpha(hexc(stripe), 60)))
        cv.drawRect(skia.Rect.MakeXYWH(0, GROUND - 60, self.world_w, 60), paint(shade(hexc(wall), 0.75)))
        grad_rect(cv, 0, GROUND, self.world_w, self.world_h - GROUND, floor, shade(hexc(floor), 0.8))
        for y in range(GROUND + 60, self.world_h, 90):
            cv.drawLine(0, y, self.world_w, y, paint(with_alpha(0xFF000000, 30), stroke=4))

    def _window(self, cv, x, y, w, h, night=False, curtains="#E8344E"):
        shape(cv, self.pen, rrect_path(x - 16, y - 16, w + 32, h + 32, 10), "#FFFFFF")
        grad_rect(cv, x, y, w, h, "#0B1030" if night else "#5FB8FF", "#2B2F6B" if night else "#D7F1FF")
        if not night:
            self._cloud(cv, x + w * 0.3, y + h * 0.35, 0.5, 240)
        else:
            cv.drawCircle(x + w * 0.7, y + h * 0.3, 30, paint(0xFFFFF6C8))
        cv.drawLine(x + w / 2, y, x + w / 2, y + h, paint(0xFFFFFFFF, stroke=12))
        cv.drawLine(x, y + h / 2, x + w, y + h / 2, paint(0xFFFFFFFF, stroke=12))
        cv.drawRect(skia.Rect.MakeXYWH(x - 16, y - 16, w + 32, h + 32), self.pen.line(0.8))
        if curtains:
            for side in (0, 1):
                cx = x - 60 if side == 0 else x + w + 10
                shape(cv, self.pen, rrect_path(cx, y - 40, 50, h + 90, 20), curtains)

    def scene_bedroom(self, cv, label, night=False):
        self._room(cv, "#BFD7FF" if not night else "#3A4470", "#C08A5B" if not night else "#5E4430", "#FFFFFF")
        self._window(cv, 620, 420, 360, 330, night)
        # poster
        shape(cv, self.pen, rrect_path(1150, 380, 260, 340, 8), "#FFD21F")
        _text_block(cv, self.pen, label or "DREAM BIG", 1280, 550, 220, 280, "#2A1D17")
        # bed
        cv.save(); cv.translate(270, 1430); cv.scale(1.15, 1.15)
        from core.props import prop_bed
        prop_bed(cv, self.pen, {"color": "#6C8CD5"}, 0, 1)
        cv.restore()
        # desk + monitor
        cv.save(); cv.translate(1330, 1400)
        shape(cv, self.pen, rrect_path(-210, -300, 420, 30, 8), "#8B5E3C")
        for x in (-200, 175):
            shape(cv, self.pen, rrect_path(x, -275, 26, 275, 6), "#7A4E30")
        shape(cv, self.pen, rrect_path(-120, -520, 240, 170, 12), "#2B2B33")
        shape(cv, self.pen, rrect_path(-105, -505, 210, 140, 6), "#3A7BD5", 0.4)
        shape(cv, self.pen, rrect_path(-20, -350, 40, 50, 4), "#2B2B33")
        cv.restore()
        shape(cv, self.pen, oval_path(800, 1650, 330, 90), "#E8829A", 0.6)

    def scene_kitchen(self, cv, label):
        self._room(cv, "#FFF1D6", "#E9E2D0")
        for x in range(0, self.world_w, 70):
            for y in range(700, 1150, 70):
                cv.drawRect(skia.Rect.MakeXYWH(x + 3, y + 3, 64, 64), paint(with_alpha(0xFF9AD0C2, 70)))
        self._window(cv, 600, 300, 380, 300, curtains="#5DBB63")
        shape(cv, self.pen, rrect_path(0, 1150, 1600, 240, 4), "#9B6A3F")
        shape(cv, self.pen, rrect_path(-10, 1120, 1620, 40, 8), "#DCD6CC")
        for x in range(30, 1600, 210):
            cv.drawRect(skia.Rect.MakeXYWH(x, 1180, 180, 180), self.pen.line(0.4))
            cv.drawCircle(x + 160, 1270, 8, paint(0xFF2A1D17))
        shape(cv, self.pen, rrect_path(1220, 620, 300, 770, 24), "#F2F4F7", shade_side=1)
        cv.drawLine(1220, 900, 1520, 900, self.pen.line(0.7))
        shape(cv, self.pen, rrect_path(1250, 700, 24, 140, 8), "#8C96A3")
        # stove + pot
        shape(cv, self.pen, rrect_path(200, 1020, 260, 100, 12), "#4A4D55")
        shape(cv, self.pen, rrect_path(240, 930, 180, 95, 20), "#C8202F")
        # hanging lamps
        for x in (500, 1050):
            cv.drawLine(x, 0, x, 180, paint(0xFF2A1D17, stroke=5))
            shape(cv, self.pen, poly_path([(x - 70, 250), (x + 70, 250), (x + 35, 180), (x - 35, 180)]), "#FFB020")
        for x in range(0, 1600, 120):
            for y in range(GROUND, 1920, 120):
                if (x // 120 + y // 120) % 2 == 0:
                    cv.drawRect(skia.Rect.MakeXYWH(x, y, 120, 120), paint(with_alpha(0xFF000000, 25)))

    def scene_classroom(self, cv, label):
        self._room(cv, "#F5E6C8", "#B98B5E")
        shape(cv, self.pen, rrect_path(330, 380, 940, 520, 14), "#7A5A3C")
        cv.drawRect(skia.Rect.MakeXYWH(355, 405, 890, 470), paint(hexc("#2F5D46")))
        f = font("Bold", 64)
        txt = label or "TODAY: FRACTIONS"
        lines = wrap_text(f, txt, 820)
        for j, l in enumerate(lines[:4]):
            cv.drawString(l, 800 - f.measureText(l) / 2, 520 + j * 90, f, paint(0xF2FFFFFF))
        cv.save(); cv.translate(1460, 520); cv.scale(0.6, 0.6)
        from core.props import prop_clock
        prop_clock(cv, self.pen, {"time": "8:55"}, 0, 1)
        cv.restore()
        self._window(cv, 20, 420, 220, 360, curtains=None)
        cv.save(); cv.translate(1380, 1430)
        shape(cv, self.pen, rrect_path(-200, -260, 400, 40, 8), "#8B5E3C")
        shape(cv, self.pen, rrect_path(-190, -230, 380, 230, 8), "#7A4E30")
        shape(cv, self.pen, oval_path(80, -300, 45, 45), "#E8344E")
        cv.restore()
        shape(cv, self.pen, rrect_path(330, 900, 940, 22, 6), "#9B6A3F")

    def scene_shop(self, cv, label):
        self._room(cv, "#FFE9EF", "#DDE3EA")
        shape(cv, self.pen, rrect_path(330, 120, 940, 170, 20), "#E8344E")
        _text_block(cv, self.pen, label or "MEGA MART", 800, 205, 860, 120, "#FFFFFF")
        rng = seeded("shelves")
        for sx in (40, 1120):
            shape(cv, self.pen, rrect_path(sx, 420, 440, 900, 12), "#C08A5B")
            for row in range(5):
                y = 520 + row * 170
                cv.drawRect(skia.Rect.MakeXYWH(sx + 15, y + 100, 410, 16), paint(hexc("#8B5E3C")))
                x = sx + 25
                while x < sx + 410:
                    w = rng.uniform(40, 70)
                    h = rng.uniform(60, 100)
                    shape(cv, self.pen, rrect_path(x, y + 100 - h, w, h, 6), rng.choice(["#3B82F6", "#22C55E", "#F59E0B", "#E8344E", "#A855F7", "#14B8A6"]), 0.4)
                    x += w + 8
        # register counter
        shape(cv, self.pen, rrect_path(560, 1080, 480, 300, 14), "#5A6B7D", shade_side=1)
        shape(cv, self.pen, rrect_path(820, 950, 170, 140, 12), "#2B2B33")
        shape(cv, self.pen, rrect_path(840, 965, 130, 55, 6), "#5DBB63", 0.4)

    def scene_office(self, cv, label):
        self._room(cv, "#E3E8EE", "#7D8794")
        grad_rect(cv, 150, 250, 1300, 560, "#8EC9FF", "#E2F3FF")
        rng = seeded("city")
        x = 160
        while x < 1440:
            w = rng.uniform(90, 170); h = rng.uniform(200, 480)
            cv.drawRect(skia.Rect.MakeXYWH(x, 810 - h, w, h), paint(hexc(rng.choice(["#9BB0C7", "#7F96B2", "#B3C3D6"]))))
            for wy in range(int(830 - h), 790, 40):
                for wx in range(int(x + 12), int(x + w - 20), 34):
                    cv.drawRect(skia.Rect.MakeXYWH(wx, wy, 18, 22), paint(0x88FFFFFF))
            x += w + 10
        for xx in range(150, 1460, 260):
            cv.drawRect(skia.Rect.MakeXYWH(xx, 250, 14, 560), paint(0xFFFFFFFF))
        cv.drawRect(skia.Rect.MakeXYWH(150, 250, 1300, 560), self.pen.line(0.7))
        for cx in (230, 1370):
            shape(cv, self.pen, rrect_path(cx - 180, 1000, 360, 390, 10), "#9AA7B6")
            shape(cv, self.pen, rrect_path(cx - 110, 880, 220, 140, 10), "#2B2B33")
            shape(cv, self.pen, rrect_path(cx - 96, 894, 192, 110, 6), "#3A7BD5", 0.4)
        if label:
            shape(cv, self.pen, rrect_path(560, 880, 480, 120, 12), "#2B2B33")
            _text_block(cv, self.pen, label, 800, 940, 440, 90, "#FFFFFF")

    def scene_town_hall(self, cv, label):
        grad_rect(cv, 0, 0, self.world_w, GROUND, "#8B5E3C", "#6B4226")
        for x in range(0, self.world_w, 120):
            cv.drawLine(x, 0, x, GROUND, paint(with_alpha(0xFF000000, 40), stroke=6))
        for side in (0, 1):
            x0 = 0 if side == 0 else 1250
            for i in range(5):
                shape(cv, self.pen, rrect_path(x0 + i * 70, -40, 90, GROUND + 40, 40), "#B3263A", 0.5)
        shape(cv, self.pen, rrect_path(-20, -20, 1640, 160, 0), "#B3263A")
        shape(cv, self.pen, poly_path([(380, 200), (1220, 200), (1180, 290), (1220, 380), (380, 380), (420, 290)]), "#FFD21F")
        _text_block(cv, self.pen, label or "TOWN MEETING", 800, 290, 720, 130, "#2A1D17")
        grad_rect(cv, 0, GROUND - 40, self.world_w, 600, "#C08A5B", "#8B5E3C")
        cv.drawRect(skia.Rect.MakeXYWH(0, GROUND - 40, self.world_w, 18), paint(hexc("#5A3A22")))

    def scene_dream(self, cv, label):
        grad_rect(cv, 0, 0, self.world_w, self.world_h, "#6A3DE8", "#FF7AC6")
        for i in range(8):
            r = 200 + i * 160
            cv.drawCircle(800, 900, r, paint(with_alpha(0xFFFFFFFF, 26), stroke=34))
        for (x, y, s) in ((150, 1500, 1.4), (1300, 1550, 1.6), (700, 1700, 1.8)):
            self._cloud(cv, x, y, s, 200)
        grad_rect(cv, 0, GROUND, self.world_w, 600, "#FFFFFF", "#F4D6FF")
        if label:
            f = font("Black", 90)
            draw_text_outlined(cv, label.upper(), 800, 330, f, 0xFFFFFFFF, 0xFF4B1D9E, 14)

    def scene_downtown(self, cv, label):
        self._sky(cv)
        rng = seeded("downtown")
        x = -20
        while x < self.world_w:
            w = rng.uniform(180, 300); h = rng.uniform(600, 1100)
            col = rng.choice(["#7F96B2", "#9BB0C7", "#5E7A99", "#B3C3D6", "#8A9AB8"])
            shape(cv, self.pen, rrect_path(x, 1300 - h, w, h, 8), col, shade_side=1)
            for wy in range(int(1330 - h), 1180, 60):
                for wx in range(int(x + 20), int(x + w - 30), 50):
                    cv.drawRect(skia.Rect.MakeXYWH(wx, wy, 28, 36), paint(0x99DDF1FF))
            x += w + 18
        self._sidewalk_road(cv)
        if label:
            cv.save(); cv.translate(800, 1100)
            shape(cv, self.pen, rrect_path(-330, -420, 660, 300, 14), "#FFFFFF")
            _text_block(cv, self.pen, label, 0, -270, 600, 250, "#E8344E")
            cv.restore()

    def scene_hospital(self, cv, label):
        self._room(cv, "#D9F2EE", "#C9D3DA")
        self._window(cv, 1050, 380, 330, 330, curtains="#7FC8C0")
        shape(cv, self.pen, rrect_path(560, 400, 300, 220, 14), "#2B2B33")
        p = skia.Path()
        p.moveTo(580, 520)
        for i, (dx, dy) in enumerate([(60, 0), (20, -60), (20, 110), (20, -50), (40, 0), (20, -40), (20, 40), (60, 0)]):
            p.rLineTo(dx, dy)
        cv.drawPath(p, paint(0xFF4ADE80, stroke=6))
        cv.save(); cv.translate(280, 1430); cv.scale(1.1, 1.1)
        from core.props import prop_bed
        prop_bed(cv, self.pen, {"color": "#9FD8F5", "frame": "#B8C2CC"}, 0, 1)
        cv.restore()
        if label:
            shape(cv, self.pen, rrect_path(500, 180, 600, 120, 10), "#FFFFFF")
            _text_block(cv, self.pen, label, 800, 240, 560, 90, "#2A9D8F")

    def scene_void(self, cv, label):
        grad_rect(cv, 0, 0, self.world_w, self.world_h, "#FFD21F", "#FF8A3D")
        for i in range(24):
            a = i * math.pi / 12
            p = poly_path([(800, 900), (800 + math.cos(a) * 2000, 900 + math.sin(a) * 2000),
                           (800 + math.cos(a + 0.12) * 2000, 900 + math.sin(a + 0.12) * 2000)])
            cv.drawPath(p, paint(0x22FFFFFF))
        grad_rect(cv, 0, GROUND, self.world_w, 600, "#FFB347", "#FF8A3D")
        if label:
            f = font("Black", 110)
            for j, l in enumerate(wrap_text(f, label.upper(), 1000)):
                draw_text_outlined(cv, l, 800, 420 + j * 120, f, 0xFFFFFFFF, 0xFF2A1D17, 16)

    # ------------------------------------------------------------ dynamic
    def draw_scene_dynamic(self, cv, name, label, t):
        if name in ("street", "park", "downtown"):
            for i, (y, s, sp) in enumerate(((150, 0.7, 14), (520, 0.6, 9))):
                x = (t * sp + i * 700) % 2000 - 250
                self._cloud(cv, x, y, s, 200)
        if name == "dream":
            rng = seeded("sparkle")
            for i in range(30):
                x, y = rng.uniform(0, 1600), rng.uniform(0, 1400)
                a = 0.5 + 0.5 * math.sin(t * 3 + i)
                s = 10 + 8 * a
                p = paint(with_alpha(0xFFFFFFFF, int(220 * a)))
                cv.drawPath(poly_path([(x, y - s), (x + s * 0.25, y), (x, y + s), (x - s * 0.25, y)]), p)
                cv.drawPath(poly_path([(x - s, y), (x, y + s * 0.25), (x + s, y), (x, y - s * 0.25)]), p)
        if name == "street_night":
            for x in (60, 1540):
                g = skia.Paint(AntiAlias=True, Color=with_alpha(0xFFFFE58A, int(70 + 15 * math.sin(t * 7 + x))))
                g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 60))
                cv.drawCircle(x, 1330 - 380, 140, g)

    def draw_scene_front(self, cv, name, label, t):
        if name == "town_hall":
            rng = seeded("audience")
            for row, (y, s) in enumerate(((1760, 1.0), (1880, 1.15))):
                x = -40 + row * 60
                while x < 1640:
                    c = rng.choice(["#2A1D17", "#5A3A22", "#8B5E3C", "#1C1C1C", "#C98B3A"])
                    bob = math.sin(t * 2 + x) * 4
                    shape(cv, self.pen, rrect_path(x, y - 120 * s + bob, 150 * s, 150 * s, 40 * s), c)
                    x += 170 * s


STYLE = Blocky()
