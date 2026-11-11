"""Director + renderer shared by all styles.

A story is a list of *lines*. Each line is one spoken sentence (narrator or a
character) plus what the camera sees while it is spoken. State carries over
from line to line, so a line only needs to say what changes.
"""
import copy
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import skia

from . import audio as A
from . import tts
from .common import (OUT, clamp, draw_text_outlined, ease_in_out, ease_out, ease_out_back, font,
                     hexc, lerp, noise1, paint, seeded, spring, with_alpha, wrap_text)
from .props import draw_prop
from .rig import (draw_bird, draw_creature, draw_dog, draw_person, expr, morph, pose_for)

WALK_SPEED = 430.0  # world px / s
RUN_SPEED = 900.0


class ActorState:
    def __init__(self, aid, spec):
        self.id = aid
        self.spec = spec
        self.x0 = self.x1 = 0.5
        self.move_t0 = 0.0
        self.move_dur = 0.0
        self.move_act = "walk"
        self.act = "idle"
        self.act_t0 = 0.0
        self.e0 = self.e1 = "neutral"
        self.e_t0 = 0.0
        self.h0 = self.h1 = 1.0
        self.h_t0 = 0.0
        self.s0 = self.s1 = 1.0
        self.look = None
        self.facing = None
        self.y = 0.0
        self.y0 = self.y1 = 0.0
        self.y_t0 = 0.0
        self.z = 0
        self.depth = 1.0
        self.pop_t0 = None
        self.exit_after = None
        self.hold = None
        self.seed = hash(aid) % 997


class LineState:
    pass


class Story:
    def __init__(self, path, style):
        self.path = Path(path)
        self.data = json.loads(self.path.read_text())
        self.style = style
        self.id = self.data.get("id", self.path.stem)
        self.cast = {}
        shared = self.path.parent / self.data.get("cast_from", "_cast.json")
        if shared.exists():
            self.cast.update(json.loads(shared.read_text()))
        for k, v in self.data.get("cast", {}).items():
            self.cast[k] = {**self.cast.get(k, {}), **v}
        n = self.data.get("narrator", {})
        self.narr_voice = n.get("voice", style.voice)
        self.narr_speed = n.get("speed", style.speed)
        self.lines = []
        self.sfx = []

    # ------------------------------------------------------------ timeline
    def build(self, log=print):
        st = self.style
        cursor = st.lead_in
        voice_track = np.zeros(int(60 * 30 * A.SR), dtype=np.float32)
        raw = self.data["lines"]
        for i, L in enumerate(raw):
            who = L.get("who", "narrator")
            text = L.get("text", "")
            if who == "narrator":
                v, sp = L.get("voice", self.narr_voice), L.get("speed", self.narr_speed)
            else:
                c = self.cast.get(who, {})
                v, sp = L.get("voice", c.get("voice", st.voice)), L.get("speed", c.get("speed", self.narr_speed))
            if text.strip():
                a = tts.synth(text, v, sp)
                a = tts.tighten(a)
            else:
                a = np.zeros(int(L.get("hold", 1.0) * tts.SR), dtype=np.float32)
            dur = len(a) / tts.SR
            ls = LineState()
            ls.i, ls.raw, ls.who, ls.text, ls.audio = i, L, who, text, a
            ls.start, ls.dur = cursor, dur
            ls.env = tts.envelope(a, st.fps)
            ls.words = tts.word_times(text, a) if text.strip() else []
            a48 = A.resample(a, tts.SR)
            o = int(cursor * A.SR)
            if o + len(a48) > len(voice_track):
                voice_track = np.concatenate([voice_track, np.zeros(len(a48) + A.SR * 60, np.float32)])
            voice_track[o:o + len(a48)] += a48
            gap = L.get("pause", st.gap) if "pause" in L else st.gap
            cursor += dur + gap
            self.lines.append(ls)
            if (i + 1) % 20 == 0:
                log(f"  voice {i + 1}/{len(raw)}")
        self.duration = cursor + st.tail
        for k, ls in enumerate(self.lines):
            ls.end = self.lines[k + 1].start if k + 1 < len(self.lines) else self.duration
        self.voice = voice_track[:int(self.duration * A.SR)]
        self._resolve_states()

    # ------------------------------------------------------------ state machine
    def _resolve_states(self):
        st = self.style
        scene, label, actors, props, crowd, rain = None, None, {}, {}, None, None
        prev_cam = None
        for ls in self.lines:
            L = ls.raw
            T0 = ls.start
            new_scene = L.get("scene") and (L.get("scene") != scene or L.get("label", label) != label and "scene" in L)
            if L.get("scene") and L.get("scene") != scene:
                new_scene = True
            elif "label" in L and L["label"] != label:
                new_scene = False
            ls.scene_changed = bool(new_scene) and scene is not None
            if new_scene:
                scene = L["scene"]
                label = L.get("label")
                if not L.get("keep"):
                    actors, props, crowd, rain = {}, {}, None, None
                if ls.scene_changed:
                    self.sfx.append((T0 - 0.15, st.scene_sfx, -4))
            elif "label" in L:
                label = L["label"]
            if L.get("clear"):
                actors, props = {}, {}
            # drop actors that exited during the previous line
            for aid in [a for a, s in actors.items() if s.exit_after is not None and s.exit_after <= T0 + 1e-6]:
                del actors[aid]
            for spec in L.get("actors", []):
                aid = spec["id"]
                if spec.get("remove"):
                    actors.pop(aid, None)
                    continue
                base = dict(self.cast.get(aid, {}))
                if aid not in actors:
                    full = dict(base)
                    full.update({k: v for k, v in spec.items() if k in st.spec_keys})
                    s = ActorState(aid, full)
                    s.x0 = s.x1 = spec.get("x", 0.5)
                    s.y0 = s.y1 = s.y = spec.get("y", 0.0)
                    s.e0 = s.e1 = spec.get("expr", "neutral")
                    if spec.get("enter"):
                        s.x0 = -0.35 if spec["enter"] == "left" else 1.35
                        s.move_t0 = T0 + spec.get("delay", 0)
                        s.move_act = spec.get("act") if spec.get("act") in ("run", "sneak", "walk", "crawl") else "walk"
                        spd = RUN_SPEED if s.move_act == "run" else WALK_SPEED
                        s.move_dur = max(0.4, abs(s.x1 - s.x0) * st.W / spd)
                    elif not new_scene and not spec.get("silent_enter"):
                        s.pop_t0 = T0 + spec.get("delay", 0)
                        self.sfx.append((s.pop_t0, "pop", -6))
                    actors[aid] = s
                else:
                    s = actors[aid]
                    for k, v in spec.items():
                        if k in st.spec_keys:
                            s.spec[k] = v
                    if "x" in spec and abs(spec["x"] - s.x1) > 1e-3:
                        cur = s.cur_x(T0)
                        s.x0, s.x1 = cur, spec["x"]
                        s.move_t0 = T0 + spec.get("delay", 0)
                        s.move_act = spec.get("act") if spec.get("act") in ("run", "sneak", "walk", "crawl") else "walk"
                        spd = RUN_SPEED if s.move_act == "run" else WALK_SPEED
                        s.move_dur = max(0.35, abs(s.x1 - s.x0) * st.W / spd)
                    if "expr" in spec and spec["expr"] != s.e1:
                        s.e0 = s.cur_expr_name(T0)
                        s.e1 = spec["expr"]
                        s.e_t0 = T0 + spec.get("delay", 0)
                if "exit" in spec:
                    cur = s.cur_x(T0)
                    s.x0, s.x1 = cur, (-0.4 if spec["exit"] == "left" else 1.4)
                    s.move_t0 = T0 + spec.get("delay", 0)
                    s.move_act = spec.get("act") if spec.get("act") in ("run", "sneak") else "walk"
                    spd = RUN_SPEED if s.move_act == "run" else WALK_SPEED
                    s.move_dur = max(0.4, abs(s.x1 - s.x0) * st.W / spd)
                    s.exit_after = s.move_t0 + s.move_dur
                if "act" in spec:
                    s.act = spec["act"]
                    s.act_t0 = T0 + spec.get("delay", 0)
                    if spec["act"] == "jump":
                        self.sfx.append((s.act_t0, "boing", -8))
                    if spec["act"] in ("fall", "faint"):
                        self.sfx.append((s.act_t0 + 0.42, "thud", -4))
                for key in ("head", "size"):
                    if key in spec:
                        old = s.h1 if key == "head" else s.s1
                        cur = lerp(s.h0, s.h1, spring(T0 - s.h_t0, 2.5, 7)) if key == "head" else lerp(s.s0, s.s1, spring(T0 - s.h_t0, 2.5, 7))
                        if key == "head":
                            s.h0, s.h1 = cur, spec["head"]
                        else:
                            s.s0, s.s1 = cur, spec["size"]
                        s.h_t0 = T0 + spec.get("delay", 0)
                        if spec[key] != old and ls.raw.get("auto_sfx", True):
                            self.sfx.append((s.h_t0, "boing" if spec[key] > old else "fall", -9))
                if "y" in spec and abs(spec["y"] - s.y1) > 0.5:
                    s.y0, s.y1 = s.cur_y(T0), spec["y"]
                    s.y_t0 = T0 + spec.get("delay", 0)
                    s.y = s.y1
                for key in ("look", "facing", "z", "depth"):
                    if key in spec:
                        setattr(s, key, spec[key])
                if "hold" in spec:
                    s.hold = spec["hold"]
            # props
            for p in L.get("props", []):
                pid = p.get("id", p.get("type"))
                if p.get("remove"):
                    props.pop(pid, None)
                    continue
                if pid in props:
                    q = dict(props[pid])
                    q.update(p)
                    if "count_to" in p:
                        q["_count_t0"], q["_count_dur"] = T0, max(0.5, ls.dur * 0.9)
                    props[pid] = q
                else:
                    q = dict(p)
                    q["_t0"] = T0 + p.get("delay", 0)
                    q["_pop"] = not new_scene and not p.get("silent")
                    if "count_to" in p:
                        q["_count_t0"], q["_count_dur"] = T0, max(0.5, ls.dur * 0.9)
                    props[pid] = q
                    if q["_pop"]:
                        self.sfx.append((q["_t0"], "pop", -7))
            if "rain" in L:
                rain = L["rain"]
                if isinstance(rain, str):
                    rain = {"type": rain}
            if "crowd" in L:
                crowd = L["crowd"] if L["crowd"] else None
                if crowd is not None:
                    crowd = dict(crowd)
                    crowd["_t0"] = T0
            # explicit sfx
            for e in L.get("sfx", []):
                if isinstance(e, str):
                    e = {"name": e}
                at = e.get("at", 0.0)
                t = T0 + (at * ls.dur if at <= 1.5 else at)
                if "word" in e and ls.words:
                    t = T0 + ls.words[min(e["word"], len(ls.words) - 1)][1][0]
                self.sfx.append((t, e["name"], e.get("gain", 0)))
            ls.scene, ls.label = scene, label
            ls.actors = {k: copy.copy(v) for k, v in actors.items()}
            for v in ls.actors.values():
                v.spec = dict(v.spec)
            ls.props = {k: dict(v) for k, v in props.items()}
            ls.crowd = dict(crowd) if crowd else None
            ls.rain = dict(rain) if rain else None
            ls.cam = self._camera_for(ls, prev_cam)
            prev_cam = ls.cam
            ls.trans = L.get("trans", st.default_trans if ls.scene_changed else "cut")
            if ls.raw.get("flash"):
                self.sfx.append((T0, "whoosh", -10))

    def _focus_point(self, ls, focus, shot, z=1.0):
        """Camera centre so the subject's head lands at a pleasing screen height."""
        st = self.style
        frac = st.head_frac.get(shot, 0.4)
        if isinstance(focus, (int, float)):
            return st.wx(focus), st.ground_y - st.char_h * st.char_scale * 0.8 + (0.5 - frac) * st.H / z
        if isinstance(focus, list):  # two actors
            xs = [ls.actors[a].x1 for a in focus if a in ls.actors]
            if xs:
                return st.wx(sum(xs) / len(xs)), st.ground_y - st.char_h * st.char_scale * 0.8 + (0.5 - frac) * st.H / z
        a = ls.actors.get(focus)
        if a is None:
            return st.wx(0.5), st.H / 2
        x = st.wx(a.x1) + st.head_dx(a)
        head_y, _ = st.head_box(a)
        return x, head_y + (0.5 - frac) * st.H / z

    def _fit_zoom(self, ls, focus, shot, z):
        """Pull back for oversized heads so the face never overflows the frame."""
        st = self.style
        a = ls.actors.get(focus) if isinstance(focus, str) else None
        if a is None or shot == "wide":
            return z
        _, hh = st.head_box(a)
        cap = {"medium": 0.30, "close": 0.46, "extreme": 0.6}.get(shot, 0.4)
        if hh * z > cap * st.H:
            z = max(1.0, cap * st.H / hh)
        return z

    def _camera_for(self, ls, prev):
        st = self.style
        L = ls.raw
        shot = L.get("shot", st.default_shot if ls.scene_changed or prev is None else prev["shot"])
        focus = L.get("focus")
        if focus is None:
            if ls.who != "narrator" and ls.who in ls.actors:
                focus = ls.who
            elif prev is not None and not ls.scene_changed and isinstance(prev["focus"], str) and prev["focus"] in ls.actors:
                focus = prev["focus"]
            elif ls.actors:
                focus = list(ls.actors)[0]
            else:
                focus = 0.5
        move = L.get("move", st.default_move)
        z = st.zoom[shot] if isinstance(shot, str) else float(shot)
        z = self._fit_zoom(ls, focus, shot, z)
        if shot == "wide":
            fx = lerp(st.world_w / 2, self._focus_point(ls, focus, "medium", z)[0], 0.35)
            fy = st.wide_y
            tops = [st.head_box(a)[0] - st.head_box(a)[1] * 0.62 for a in ls.actors.values()]
            if tops and min(tops) - 60 < fy - st.H / 2 / z:
                span_top, span_bot = min(tops) - 60, st.ground_y + 90
                z = max(1.0, min(z, st.H / (span_bot - span_top)))
                fy = clamp((span_top + span_bot) / 2, st.H / 2 / z, st.world_h - st.H / 2 / z)
                move = "drift" if move in ("push", "pull", "punch") else move
        else:
            fx, fy = self._focus_point(ls, focus, shot, z)
        cam = {"shot": shot, "focus": focus, "move": move}
        z0, z1 = z, z
        x0 = x1 = fx
        y0 = y1 = fy
        if move == "push":
            z1 = z * 1.12
        elif move == "pull":
            z0 = z * 1.18
        elif move == "punch":
            z0, z1 = z * 1.35, z * 1.4
        elif move == "pan_left":
            x0, x1 = fx + 160, fx - 160
            z0 = z1 = max(z, 1.12)
        elif move == "pan_right":
            x0, x1 = fx - 160, fx + 160
            z0 = z1 = max(z, 1.12)
        elif move == "rise":
            y0, y1 = fy + 150, fy - 100
        elif move in ("drift", "still", "shake"):
            z1 = z * 1.04
        cont = (prev is not None and not ls.scene_changed and prev["shot"] == shot and str(prev["focus"]) == str(focus)
                and move in ("push", "drift", "still", "shake") and not L.get("cut"))
        if cont:
            z0, x0, y0 = prev["z1"], prev["x1"], prev["y1"]
            z1 = min(z0 * (1.08 if move == "push" else 1.03), z * 1.45)
        cam.update(z0=z0, z1=z1, x0=x0, x1=x1, y0=y0, y1=y1, shake=L.get("shake", move == "shake"))
        return cam


def _cur_x(self, t):
    if self.move_dur <= 0 or t <= self.move_t0:
        return self.x0 if t <= self.move_t0 and self.move_dur > 0 else self.x1
    k = clamp((t - self.move_t0) / self.move_dur)
    return lerp(self.x0, self.x1, ease_in_out(k) * 0.3 + k * 0.7)


def _cur_expr_name(self, t):
    return self.e1 if t - self.e_t0 > 0.1 else self.e0


def _cur_y(self, t):
    k = clamp((t - self.y_t0) / 0.9)
    return lerp(self.y0, self.y1, ease_in_out(k))


ActorState.cur_y = _cur_y
ActorState.cur_x = _cur_x
ActorState.cur_expr_name = _cur_expr_name


# ======================================================================= renderer
class Renderer:
    def __init__(self, story):
        self.s = story
        self.st = story.style
        self.pics = {}
        st = self.st
        self.buf = np.zeros((st.H, st.W, 4), dtype=np.uint8)
        self.surface = skia.Surface(self.buf)
        self.tmp_buf = np.zeros((st.H, st.W, 4), dtype=np.uint8)
        self.tmp_surface = skia.Surface(self.tmp_buf)
        self.grain = st.make_grain() if hasattr(st, "make_grain") else None
        self.vignette = st.make_vignette() if hasattr(st, "make_vignette") else None

    def scene_picture(self, name, label):
        key = (name, label)
        if key not in self.pics:
            rec = skia.PictureRecorder()
            cv = rec.beginRecording(skia.Rect.MakeWH(self.st.world_w, self.st.world_h))
            self.st.draw_scene(cv, name, label)
            self.pics[key] = rec.finishRecordingAsPicture()
        return self.pics[key]

    def line_at(self, t):
        lines = self.s.lines
        lo, hi = 0, len(lines) - 1
        while lo < hi:
            m = (lo + hi + 1) // 2
            if lines[m].start <= t:
                lo = m
            else:
                hi = m - 1
        return lines[lo]

    def camera(self, ls, t):
        st = self.st
        c = ls.cam
        k = ease_in_out(clamp((t - ls.start) / max(0.3, ls.end - ls.start)))
        if c["move"] == "punch":
            k = ease_out(clamp((t - ls.start) / 0.35))
        z = lerp(c["z0"], c["z1"], k)
        x = lerp(c["x0"], c["x1"], k) + noise1(t * 0.4, 3) * 6
        y = lerp(c["y0"], c["y1"], k) + noise1(t * 0.4, 9) * 4
        if c["shake"]:
            amp = 14 * max(0.0, 1 - (t - ls.start) / 0.9)
            x += math.sin(t * 61) * amp
            y += math.cos(t * 47) * amp
        hw, hh = st.W / 2 / z, st.H / 2 / z
        x = clamp(x, hw, st.world_w - hw) if st.world_w >= 2 * hw else st.world_w / 2
        y = clamp(y, hh, st.world_h - hh) if st.world_h >= 2 * hh else st.world_h / 2
        return x, y, z

    # ------------------------------------------------------------ world
    def draw_world(self, cv, ls, t):
        st = self.st
        cx, cy, z = self.camera(ls, t)
        cv.save()
        cv.translate(st.W / 2, st.H / 2)
        cv.scale(z, z)
        cv.translate(-cx, -cy)
        cv.drawPicture(self.scene_picture(ls.scene, ls.label))
        st.draw_scene_dynamic(cv, ls.scene, ls.label, t)
        if ls.crowd:
            self.draw_crowd(cv, ls, t)
        items = []
        for pid, p in ls.props.items():
            items.append((p.get("z", -1), 0, "prop", p))
        for a in ls.actors.values():
            items.append((a.z, 1, "actor", a))
        items.sort(key=lambda r: (r[0], r[1]))
        for _, _, kind, obj in items:
            if kind == "prop":
                self.draw_world_prop(cv, obj, t)
            else:
                self.draw_actor(cv, ls, obj, t)
        if ls.rain:
            self.draw_rain(cv, ls.rain, t)
        st.draw_scene_front(cv, ls.scene, ls.label, t)
        cv.restore()

    def draw_rain(self, cv, r, t):
        st = self.st
        rng = seeded("rain", r.get("type"))
        n = int(r.get("n", 26))
        H = st.world_h + 400
        for i in range(n):
            x = rng.uniform(0, st.world_w)
            v = rng.uniform(380, 620) * r.get("speed", 1.0)
            ph = rng.uniform(0, H)
            y = (t * v + ph) % H - 300
            spin = rng.uniform(-90, 90)
            sc = r.get("scale", 0.32) * rng.uniform(0.8, 1.2) * st.prop_scale
            cv.save()
            cv.translate(x, y)
            cv.rotate(spin * t * 0.5 + i * 37)
            cv.scale(sc, sc)
            p = {k: v2 for k, v2 in r.items() if k not in ("n", "speed", "scale")}
            draw_prop(cv, st.pen, p, t)
            cv.restore()

    def draw_world_prop(self, cv, p, t):
        st = self.st
        sc = p.get("scale", 1.0) * st.prop_scale
        if p.get("_pop"):
            sc *= clamp(spring(t - p["_t0"], 2.2, 7), 0, 1.3) if t >= p["_t0"] else 0
        if sc <= 0.001:
            return
        k = 1.0
        if "_count_t0" in p:
            k = clamp((t - p["_count_t0"]) / p["_count_dur"])
        cv.save()
        cv.translate(st.wx(p.get("x", 0.5)), st.ground_y + p.get("y", 0))
        if p.get("float"):
            cv.translate(0, math.sin(t * 2) * 12)
        if p.get("rot"):
            cv.rotate(p["rot"])
        cv.scale(sc * (-1 if p.get("flip") else 1), sc)
        draw_prop(cv, st.pen, p, t, k)
        cv.restore()

    def actor_pose(self, ls, a, t):
        moving = a.move_dur > 0 and a.move_t0 <= t <= a.move_t0 + a.move_dur
        act = a.move_act if moving else a.act
        tau = t - (a.move_t0 if moving else a.act_t0)
        talking = ls.who == a.id
        if talking and act in ("idle", "stand") and self.st.talk_gestures:
            act = "talk"
        return act, pose_for(act, max(0, tau), ls.dur, a.seed, talking), moving

    def draw_actor(self, cv, ls, a, t):
        st = self.st
        x = st.wx(a.cur_x(t))
        y = st.ground_y + a.cur_y(t)
        act, pose, moving = self.actor_pose(ls, a, t)
        head = lerp(a.h0, a.h1, spring(t - a.h_t0, 2.5, 7)) if t >= a.h_t0 else a.h0
        size = lerp(a.s0, a.s1, spring(t - a.h_t0, 2.5, 7)) if t >= a.h_t0 else a.s0
        k = clamp((t - a.e_t0) / 0.2)
        face = morph(expr(a.e0), expr(a.e1), ease_out(k))
        # lip sync
        talk = 0.0
        if ls.who == a.id:
            fi = int((t - ls.start) * st.fps)
            if 0 <= fi < len(ls.env):
                talk = float(ls.env[fi])
        # blink
        per = 2.6 + (a.seed % 13) / 10
        ph = (t + a.seed * 0.37) % per
        blink = 1.0 if ph < 0.11 else 0.0
        # look
        look = 0.0
        lk = a.look
        if lk is None:
            others = [o for o in ls.actors.values() if o.id != a.id]
            if ls.who != a.id and ls.who in ls.actors and ls.who != "narrator":
                lk = ls.who
            elif others and ls.who != a.id:
                lk = min(others, key=lambda o: abs(o.x1 - a.x1)).id
            else:
                lk = "camera"
        if lk in ("left", "right"):
            look = -1 if lk == "left" else 1
        elif lk in ls.actors:
            look = clamp((ls.actors[lk].cur_x(t) - a.cur_x(t)) * 4, -1, 1)
        facing = 1
        if a.facing in ("left", "right"):
            facing = -1 if a.facing == "left" else 1
        elif moving:
            facing = 1 if a.x1 > a.x0 else -1
        elif lk in ls.actors:
            facing = 1 if ls.actors[lk].x1 >= a.x1 else -1
        spec = dict(a.spec)
        spec["_head"] = head
        sc = st.char_scale * size * a.depth
        if a.pop_t0 is not None:
            sc *= clamp(spring(t - a.pop_t0, 2.2, 7), 0, 1.3) if t >= a.pop_t0 else 0
        if sc <= 0.001:
            return
        typ = spec.get("type", "person")
        cv.save()
        cv.translate(x, y)
        # contact shadow
        sw = (st.geom.torso_w * 0.75 if typ == "person" else 160 if typ != "dog" else 140) * sc
        cv.drawOval(skia.Rect.MakeXYWH(-sw, -12 * sc, sw * 2, 24 * sc), paint(with_alpha(st.shadow, 70)))
        cv.scale(sc, sc)
        tt = t - ls.start
        if typ == "person":
            if facing < 0 and act in ("point", "attack", "reach", "think", "facepalm", "talk", "wave"):
                cv.scale(-1, 1)
                look = -look
            hands, headbox = draw_person(cv, st.pen, spec, pose, face, st.geom, look, blink, talk, t)
            if a.hold:
                hx = (hands[0][0] + hands[1][0]) / 2
                hy = (hands[0][1] + hands[1][1]) / 2
                hp = dict(a.hold)
                s2 = hp.get("scale", 0.5)
                cv.save()
                cv.translate(hx, hy + 110 * s2)
                cv.scale(s2, s2)
                draw_prop(cv, st.pen, hp, t, clamp(tt / max(0.5, ls.dur * 0.9)))
                cv.restore()
        elif typ == "creature":
            if facing < 0:
                cv.scale(-1, 1)
            draw_creature(cv, st.pen, spec, pose, face, st.geom, t, look)
        elif typ == "dog":
            draw_dog(cv, st.pen, spec, pose, t, act, talk, facing)
        elif typ == "bird":
            draw_bird(cv, st.pen, spec, pose, t, act, facing)
        cv.restore()

    def draw_crowd(self, cv, ls, t):
        st = self.st
        c = ls.crowd
        n = int(c.get("n", 5))
        rng = seeded(self.s.id, ls.scene, "crowd")
        depth = c.get("depth", 0.72)
        for i in range(n):
            spec = st.npc(rng, i)
            x = c.get("x0", 0.06) + (c.get("x1", 0.94) - c.get("x0", 0.06)) * (i + 0.5) / n + rng.uniform(-0.03, 0.03)
            a = ActorState(f"npc{i}", spec)
            a.x0 = a.x1 = x
            a.e0 = a.e1 = c.get("expr", "neutral")
            a.act = c.get("act", "idle")
            a.act_t0 = c["_t0"] + rng.uniform(0, 0.3)
            a.depth = depth
            a.y = -st.crowd_lift
            a.look = "camera"
            a.seed = i * 31
            self.draw_actor(cv, ls, a, t)

    # ------------------------------------------------------------ overlays
    def draw_captions(self, cv, ls, t):
        st = self.st
        if not st.captions or not ls.words or ls.raw.get("card"):
            return  # a rule card already shows the words
        lt = t - ls.start
        chunks, cur = [], []
        for w, (s, e) in ls.words:
            cur.append((w, s, e))
            if len(cur) >= st.caption_words or (len(cur) >= 1 and w[-1:] in ".!?,"):
                chunks.append(cur)
                cur = []
        if cur:
            chunks.append(cur)
        active = None
        for j, ch in enumerate(chunks):
            s = ch[0][1]
            e = chunks[j + 1][0][1] if j + 1 < len(chunks) else ls.dur + 0.3
            if s - 0.02 <= lt < e:
                active = (ch, s)
                break
        if not active:
            return
        ch, s = active
        st.draw_caption(cv, [w for w, _, _ in ch], lt - s)

    def frame(self, t):
        st = self.st
        ls = self.line_at(t)
        cv = self.surface.getCanvas()
        cv.clear(st.bg)
        self.draw_world(cv, ls, t)
        trans_d = st.trans_dur
        if ls.i > 0 and ls.trans in ("dissolve", "fade") and t - ls.start < trans_d:
            k = (t - ls.start) / trans_d
            prev = self.s.lines[ls.i - 1]
            tc = self.tmp_surface.getCanvas()
            tc.clear(st.bg)
            self.draw_world(tc, prev, t)
            img = self.tmp_surface.makeImageSnapshot()
            if ls.trans == "dissolve":
                p = skia.Paint(AntiAlias=True)
                p.setAlphaf(1 - ease_in_out(k))
                cv.drawImage(img, 0, 0, skia.SamplingOptions(), p)
            else:  # fade through black
                if k < 0.5:
                    cv.clear(st.bg)
                    cv.drawImage(img, 0, 0)
                    cv.drawRect(skia.Rect.MakeWH(st.W, st.H), paint(with_alpha(0xFF000000, int(255 * k * 2))))
                else:
                    cv.drawRect(skia.Rect.MakeWH(st.W, st.H), paint(with_alpha(0xFF000000, int(255 * (1 - k) * 2))))
        st.post(cv, ls, t, self)
        self.draw_captions(cv, ls, t)
        st.draw_cards(cv, ls, t)
        if ls.raw.get("flash") and t - ls.start < 0.25:
            a = 1 - (t - ls.start) / 0.25
            cv.drawRect(skia.Rect.MakeWH(st.W, st.H), paint(with_alpha(st.flash_color, int(230 * a))))
        if t < st.lead_in:  # fade in from black at the very start
            cv.drawRect(skia.Rect.MakeWH(st.W, st.H), paint(with_alpha(0xFF000000, int(255 * (1 - t / st.lead_in)))))
        tail = self.s.duration - t
        if tail < st.fade_out:
            cv.drawRect(skia.Rect.MakeWH(st.W, st.H), paint(with_alpha(0xFF000000, int(255 * (1 - tail / st.fade_out)))))
        return self.buf


# ======================================================================= build
def make_thumbnail(story, r, out_dir, log=print):
    """1280x720 thumbnail: a frame from the chosen line plus big two-tone text."""
    spec = story.data.get("thumbnail")
    st = story.style
    if not spec or not hasattr(st, "thumbnail"):
        return None
    ls = story.lines[min(spec.get("line", 0), len(story.lines) - 1)]
    saved = {k: ls.raw.pop(k) for k in ("card", "stat", "lower", "dark", "flicker", "glitch") if k in ls.raw}
    r.frame(ls.start + min(1.2, ls.dur * 0.6))
    ls.raw.update(saved)
    img = r.surface.makeImageSnapshot()
    surf = skia.Surface(1280, 720)
    cv = surf.getCanvas()
    z = spec.get("zoom", 1.0)
    w, h = st.W / z, st.H / z
    cx, cy = st.W * spec.get("cx", 0.5), st.H * spec.get("cy", 0.55)
    src = skia.Rect.MakeXYWH(clamp(cx - w / 2, 0, st.W - w), clamp(cy - h / 2, 0, st.H - h), w, h)
    cv.drawImageRect(img, src, skia.Rect.MakeWH(1280, 720), skia.SamplingOptions(skia.FilterMode.kLinear))
    st.thumbnail(cv, spec)
    path = out_dir / f"{story.id}_thumb.png"
    surf.makeImageSnapshot().save(str(path))
    log(f"thumbnail -> {path}")
    return path


def render_story(path, style, out_dir=None, preview=False, stills=False, log=print, max_seconds=None):
    t_start = time.time()
    story = Story(path, style)
    out_dir = Path(out_dir or OUT / style.name)
    out_dir.mkdir(parents=True, exist_ok=True)
    log(f"[{story.id}] voice...")
    story.build(log)
    dur = story.duration if not max_seconds else min(story.duration, max_seconds)
    log(f"[{story.id}] {len(story.lines)} lines, {dur:.1f}s")
    r = Renderer(story)
    st = style
    if stills:
        sdir = out_dir / f"{story.id}_stills"
        sdir.mkdir(exist_ok=True)
        for ls in story.lines:
            t = ls.start + min(ls.dur * 0.6, 1.5)
            r.frame(t)
            img = r.surface.makeImageSnapshot()
            img = img.resize(st.W // 2, st.H // 2)
            img.save(str(sdir / f"{ls.i:03d}.png"))
        make_thumbnail(story, r, sdir, log)
        log(f"stills -> {sdir}")
        return sdir
    make_thumbnail(story, r, out_dir, log)
    vid_tmp = out_dir / f".{story.id}_video.mp4"
    wav_tmp = out_dir / f".{story.id}_audio.wav"
    final = out_dir / f"{story.id}.mp4"
    W, H = st.W, st.H
    if preview:
        W, H = st.W // 2, st.H // 2
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{st.W}x{st.H}",
           "-r", str(st.fps), "-i", "-"]
    if preview:
        cmd += ["-vf", f"scale={W}:{H}"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-tune", "animation", "-crf", str(st.crf), "-pix_fmt", "yuv420p", str(vid_tmp)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    nf = int(dur * st.fps)
    t0 = time.time()
    for f in range(nf):
        buf = r.frame(f / st.fps)
        proc.stdin.write(buf.tobytes())
        if f % (st.fps * 10) == 0 and f:
            el = time.time() - t0
            log(f"  frame {f}/{nf}  ({f / el:.1f} fps, eta {(nf - f) / (f / el):.0f}s)")
    proc.stdin.close()
    proc.wait()
    # audio
    music = st.music(dur, story.data.get("music", st.default_music), seed=abs(hash(story.id)) % 1000)
    events = [(t, n, g) for (t, n, g) in story.sfx if t < dur]
    mixed = A.mix(dur, story.voice, events, music, music_db=st.music_db, sfx_db=st.sfx_db)
    A.write_wav(wav_tmp, mixed)
    A.mux(vid_tmp, wav_tmp, final)
    vid_tmp.unlink(missing_ok=True)
    wav_tmp.unlink(missing_ok=True)
    st.write_meta(story, out_dir)
    log(f"[{story.id}] done -> {final}  ({time.time() - t_start:.0f}s)")
    return final
