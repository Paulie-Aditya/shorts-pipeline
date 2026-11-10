"""Procedural sound effects, generated music beds, and the final mix.

Everything is synthesised from numpy, so there is nothing to license and
nothing to download. Mixing runs at 48 kHz.
"""
import math
import subprocess

import numpy as np
import soundfile as sf
from scipy.signal import butter, lfilter, sosfilt

SR = 48000
_rng = np.random.default_rng(7)


# ---------------------------------------------------------------- primitives
def t_(d):
    return np.arange(int(d * SR)) / SR


def env_adsr(n, a=0.005, d=0.1, s=0.0, r=0.05):
    out = np.zeros(n)
    ai, di, ri = int(a * SR), int(d * SR), int(r * SR)
    ai = max(1, min(ai, n))
    out[:ai] = np.linspace(0, 1, ai)
    di = min(di, n - ai)
    if di > 0:
        out[ai:ai + di] = np.linspace(1, s, di)
    out[ai + di:] = s
    if ri and s > 0:
        ri = min(ri, n)
        out[-ri:] *= np.linspace(1, 0, ri)
    return out


def decay(n, tau):
    return np.exp(-np.arange(n) / (tau * SR))


def noise(d, seed=None):
    r = np.random.default_rng(seed) if seed is not None else _rng
    return r.uniform(-1, 1, int(d * SR))


def bp(x, lo, hi, order=2):
    sos = butter(order, [lo, hi], btype="band", fs=SR, output="sos")
    return sosfilt(sos, x)


def lp(x, f, order=2):
    sos = butter(order, f, btype="low", fs=SR, output="sos")
    return sosfilt(sos, x)


def hp(x, f, order=2):
    sos = butter(order, f, btype="high", fs=SR, output="sos")
    return sosfilt(sos, x)


def sweep_filter(x, f0, f1, q=6.0, steps=40):
    """Band-pass whose centre glides from f0 to f1 (block-wise)."""
    out = np.zeros_like(x)
    n = len(x)
    blk = max(1, n // steps)
    for i in range(0, n, blk):
        k = i / max(1, n - 1)
        fc = f0 * (f1 / f0) ** k
        lo, hi = max(30, fc / (1 + 1 / q)), min(SR / 2 - 100, fc * (1 + 1 / q))
        seg = x[max(0, i - 256):i + blk]
        y = bp(seg, lo, hi)
        out[i:i + blk] = y[-len(x[i:i + blk]):]
    return out


def tone(freq, d, kind="sine", phase=0.0):
    t = t_(d)
    if callable(freq):
        ph = 2 * np.pi * np.cumsum(freq(t)) / SR
    else:
        ph = 2 * np.pi * freq * t
    ph = ph + phase
    if kind == "sine":
        return np.sin(ph)
    if kind == "tri":
        return 2 / np.pi * np.arcsin(np.sin(ph))
    if kind == "saw":
        return 2 * ((ph / (2 * np.pi)) % 1) - 1
    if kind == "square":
        return np.sign(np.sin(ph))
    raise ValueError(kind)


def norm(x, peak=0.9):
    m = np.max(np.abs(x)) if len(x) else 0
    return x * (peak / m) if m > 0 else x


# ---------------------------------------------------------------- SFX library
def sfx_whoosh(d=0.45):
    x = sweep_filter(noise(d), 300, 3500, q=2.5)
    e = np.sin(np.linspace(0, np.pi, len(x))) ** 1.5
    return norm(x * e, 0.6)


def sfx_swoosh_down(d=0.4):
    x = sweep_filter(noise(d), 3000, 250, q=2.5)
    return norm(x * np.sin(np.linspace(0, np.pi, len(x))) ** 1.5, 0.6)


def sfx_pop():
    d = 0.09
    f = lambda t: 700 + 900 * np.exp(-t * 60)
    return norm(tone(f, d) * decay(int(d * SR), 0.02), 0.7)


def sfx_boing():
    d = 0.5
    f = lambda t: 180 + 120 * np.sin(2 * np.pi * 14 * t) * np.exp(-t * 4) + 200 * t
    return norm(tone(f, d, "tri") * decay(int(d * SR), 0.18), 0.6)


def sfx_ding(freq=1568):
    d = 1.2
    x = sum(tone(freq * h, d) * a for h, a in [(1, 1), (2.76, .35), (5.4, .12)])
    return norm(x * decay(int(d * SR), 0.35), 0.5)


def sfx_bell():
    return sfx_ding(1046)


def sfx_cash():
    a = sfx_ding(2093)
    b = np.concatenate([np.zeros(int(.09 * SR)), sfx_ding(2637)])
    a = np.pad(a, (0, len(b) - len(a)))
    clink = np.pad(hp(noise(0.05), 3000) * decay(int(.05 * SR), .01), (0, len(b) - int(.05 * SR)))
    return norm(a + b + clink * 0.5, 0.55)


def sfx_thud():
    d = 0.35
    f = lambda t: 60 + 90 * np.exp(-t * 25)
    body = tone(f, d) * decay(int(d * SR), 0.09)
    click = lp(noise(d), 900) * decay(int(d * SR), 0.015)
    return norm(body + click * 0.6, 0.9)


def sfx_slam():
    x = sfx_thud()
    crack = hp(noise(0.25), 1500) * decay(int(.25 * SR), .03)
    x[:len(crack)] += crack * 0.5
    return norm(x, 0.95)


def sfx_sparkle():
    out = np.zeros(int(0.9 * SR))
    for i, f in enumerate([1760, 2217, 2637, 3520, 2960]):
        s = sfx_ding(f) * 0.5
        o = int(i * 0.07 * SR)
        n = min(len(s), len(out) - o)
        out[o:o + n] += s[:n]
    return norm(out, 0.4)


def sfx_buzzer():
    d = 0.6
    return norm(lp(tone(110, d, "square") + tone(116, d, "square"), 1800) * env_adsr(int(d * SR), .01, .5, .8, .05), 0.45)


def sfx_rise(d=1.2):
    f = lambda t: 200 * (8 ** (t / d))
    x = tone(f, d, "saw") * 0.3 + sweep_filter(noise(d), 400, 6000) * 0.7
    return norm(lp(x, 7000) * np.linspace(0, 1, int(d * SR)) ** 2, 0.45)


def sfx_fall(d=0.8):
    f = lambda t: 1200 * (0.15 ** (t / d))
    return norm(tone(f, d, "tri") * np.linspace(1, 0, int(d * SR)), 0.4)


def sfx_drumroll(d=1.5):
    out = np.zeros(int(d * SR))
    hit = bp(noise(0.06), 150, 2500) * decay(int(.06 * SR), .02)
    t = 0.0
    while t < d - 0.06:
        o = int(t * SR)
        out[o:o + len(hit)] += hit * (0.4 + 0.6 * t / d)
        t += 0.045
    return norm(out, 0.5)


def sfx_tick():
    return norm(hp(noise(0.03), 2500) * decay(int(.03 * SR), .004), 0.4)


def sfx_scratch():
    d = 0.5
    f = lambda t: 300 + 900 * np.abs(np.sin(2 * np.pi * 3 * t))
    x = sweep_filter(noise(d), 600, 2500, q=3) * 0.6 + tone(f, d, "saw") * 0.15
    return norm(x * env_adsr(int(d * SR), .01, .3, .5, .1), 0.5)


def sfx_doorbell():
    a = sfx_ding(1318)
    b = np.concatenate([np.zeros(int(.45 * SR)), sfx_ding(1046)])
    a = np.pad(a, (0, len(b) - len(a)))
    return norm(a + b, 0.5)


def sfx_crowd_gasp():
    d = 0.9
    x = sum(sweep_filter(noise(d, seed=s), 500 + s * 40, 1400 + s * 60, q=4) for s in range(6))
    e = np.concatenate([np.linspace(0, 1, int(.12 * SR)), np.linspace(1, 0, int(d * SR) - int(.12 * SR)) ** 2])
    return norm(x * e, 0.35)


def sfx_applause(d=2.0):
    out = np.zeros(int(d * SR))
    r = np.random.default_rng(3)
    clap = bp(noise(0.02, 1), 900, 4500) * decay(int(.02 * SR), .005)
    for _ in range(int(d * 90)):
        o = int(r.uniform(0, d - 0.03) * SR)
        out[o:o + len(clap)] += clap * r.uniform(0.3, 1)
    out *= np.concatenate([np.linspace(0, 1, int(.2 * SR)), np.ones(int(d * SR) - int(.6 * SR)), np.linspace(1, 0, int(.4 * SR))])[:len(out)]
    return norm(out, 0.4)


def sfx_zap():
    d = 0.35
    f = lambda t: 1800 * np.exp(-t * 9) + 80
    return norm(tone(f, d, "square") * decay(int(d * SR), .1) * 0.5, 0.4)


def sfx_honk():
    d = 0.45
    return norm(lp(tone(330, d, "saw") + tone(415, d, "saw"), 2500) * env_adsr(int(d * SR), .01, .1, .8, .05), 0.4)


def sfx_splat():
    d = 0.3
    return norm(lp(noise(d), 1200) * decay(int(d * SR), .05) + tone(lambda t: 120 - 80 * t, d) * decay(int(d * SR), .06), 0.7)


def sfx_step():
    d = 0.12
    return norm(lp(noise(d), 500) * decay(int(d * SR), .025), 0.35)


# ---- horror
def sfx_heartbeat():
    d = 1.0
    out = np.zeros(int(d * SR))
    beat = tone(lambda t: 55 - 20 * t, 0.18) * decay(int(.18 * SR), .05)
    beat = lp(beat, 200)
    for o, g in [(0.0, 1.0), (0.22, 0.7)]:
        i = int(o * SR)
        out[i:i + len(beat)] += beat * g
    return norm(out, 0.9)


def sfx_knock():
    d = 1.2
    out = np.zeros(int(d * SR))
    k = lp(noise(0.12, 5), 700) * decay(int(.12 * SR), .02) + tone(110, .12) * decay(int(.12 * SR), .03) * 0.6
    for o in (0.0, 0.33, 0.66):
        i = int(o * SR)
        out[i:i + len(k)] += k
    return norm(out, 0.9)


def sfx_creak(d=1.6):
    f = lambda t: 70 + 40 * np.sin(2 * np.pi * 0.7 * t) + 25 * np.sin(2 * np.pi * 3.3 * t)
    x = tone(f, d, "saw")
    x = bp(x, 400, 2200) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 9 * t_(d))))
    return norm(x * env_adsr(int(d * SR), .2, .2, .9, .4), 0.45)


def sfx_stinger(d=2.5):
    t = t_(d)
    freqs = [110, 116.5, 155.6, 233, 246.9, 659]
    x = sum(tone(f, d, "saw") for f in freqs) / len(freqs)
    x = lp(x, 3500) * (1 - np.exp(-t * 30)) * np.exp(-t * 1.4)
    hit = lp(noise(0.4), 300) * decay(int(.4 * SR), .1)
    x[:len(hit)] += hit
    return norm(x, 0.85)


def sfx_bass_drop(d=2.0):
    x = tone(lambda t: 90 * np.exp(-t * 1.5) + 28, d) * decay(int(d * SR), .7)
    return norm(x, 0.95)


def sfx_riser(d=3.0):
    x = sweep_filter(noise(d), 200, 5000, q=3) + 0.3 * tone(lambda t: 110 * (4 ** (t / d)), d, "saw")
    return norm(lp(x, 6000) * np.linspace(0, 1, int(d * SR)) ** 2.5, 0.6)


def sfx_static(d=1.0):
    x = hp(noise(d), 1500) * (0.6 + 0.4 * (np.random.default_rng(1).random(int(d * SR)) > 0.97))
    return norm(x * env_adsr(int(d * SR), .02, .1, .8, .1), 0.3)


def sfx_whisper(d=1.4):
    x = sweep_filter(noise(d, 11), 2500, 5500, q=3) * (0.5 + 0.5 * np.sin(2 * np.pi * 5 * t_(d)) ** 2)
    return norm(x * np.sin(np.linspace(0, np.pi, int(d * SR))), 0.3)


def sfx_footsteps(d=2.4, gap=0.55):
    out = np.zeros(int(d * SR))
    s = lp(noise(.15, 9), 350) * decay(int(.15 * SR), .03)
    t = 0.0
    while t < d - .15:
        i = int(t * SR)
        out[i:i + len(s)] += s
        t += gap
    return norm(out, 0.7)


def sfx_phone_buzz(d=1.2):
    x = tone(150, d, "square") * (np.sin(2 * np.pi * 2.5 * t_(d)) > 0)
    return norm(lp(x, 900) * 0.5, 0.4)


def sfx_clock(d=2.0):
    out = np.zeros(int(d * SR))
    tk = sfx_tick()
    for k in range(int(d)):
        i = int(k * SR)
        out[i:i + len(tk)] += tk
    return out


def sfx_rattle(d=1.2, rate=9):
    """Machine-gun style burst (muffled, not realistic)."""
    out = np.zeros(int(d * SR))
    shot = lp(noise(0.08, 21), 2500) * decay(int(.08 * SR), .015) + tone(lambda t: 90 - 40 * t, .08) * decay(int(.08 * SR), .02)
    t = 0.0
    while t < d - 0.08:
        i = int(t * SR)
        out[i:i + len(shot)] += shot
        t += 1 / rate
    return norm(out, 0.7)


def sfx_jam():
    d = 0.4
    clk = hp(noise(0.03, 3), 2000) * decay(int(.03 * SR), .005)
    out = np.zeros(int(d * SR))
    for o in (0.0, 0.12):
        out[int(o * SR):int(o * SR) + len(clk)] += clk
    return norm(out, 0.5)


SFX = {
    "rattle": sfx_rattle, "jam": sfx_jam,
    "whoosh": sfx_whoosh, "swoosh_down": sfx_swoosh_down, "pop": sfx_pop, "boing": sfx_boing,
    "ding": sfx_ding, "bell": sfx_bell, "cash": sfx_cash, "thud": sfx_thud, "slam": sfx_slam,
    "sparkle": sfx_sparkle, "buzzer": sfx_buzzer, "rise": sfx_rise, "fall": sfx_fall,
    "drumroll": sfx_drumroll, "tick": sfx_tick, "scratch": sfx_scratch, "doorbell": sfx_doorbell,
    "gasp": sfx_crowd_gasp, "applause": sfx_applause, "zap": sfx_zap, "honk": sfx_honk,
    "splat": sfx_splat, "step": sfx_step,
    "heartbeat": sfx_heartbeat, "knock": sfx_knock, "creak": sfx_creak, "stinger": sfx_stinger,
    "bass_drop": sfx_bass_drop, "riser": sfx_riser, "static": sfx_static, "whisper": sfx_whisper,
    "footsteps": sfx_footsteps, "phone_buzz": sfx_phone_buzz, "clock": sfx_clock,
}
_sfx_cache = {}


def get_sfx(name):
    if name not in SFX:
        raise KeyError(f"unknown sfx '{name}'. Available: {', '.join(sorted(SFX))}")
    if name not in _sfx_cache:
        _sfx_cache[name] = SFX[name]().astype(np.float32)
    return _sfx_cache[name]


# ---------------------------------------------------------------- music beds
NOTE = lambda n: 440.0 * 2 ** ((n - 69) / 12)


def pluck(freq, d, bright=1.0):
    n = int(d * SR)
    x = (tone(freq, d) + 0.5 * tone(freq * 2, d) * bright + 0.2 * tone(freq * 3, d) * bright)
    return x * decay(n, 0.12 + 40 / freq) * env_adsr(n, .003, d, 1, .02)


def kick():
    d = 0.25
    return tone(lambda t: 50 + 110 * np.exp(-t * 30), d) * decay(int(d * SR), .08)


def hat():
    return hp(noise(0.04, 2), 7000) * decay(int(.04 * SR), .008)


def music_cartoon(duration, mood="quirky", seed=1):
    """Light plucky loop. mood: quirky | mystery | upbeat."""
    rng = np.random.default_rng(seed)
    bpm = {"quirky": 116, "mystery": 96, "upbeat": 128}.get(mood, 116)
    beat = 60 / bpm
    if mood == "mystery":
        prog = [[57, 60, 64], [53, 57, 60], [55, 59, 62], [52, 56, 59]]  # Am F G E
    else:
        prog = [[60, 64, 67], [57, 60, 64], [53, 57, 60], [55, 59, 62]]  # C Am F G
    out = np.zeros(int((duration + 2) * SR))
    t, bar = 0.0, 0
    patt = [0, 2, 1, 2, 0, 2, 1, 2]
    while t < duration:
        chord = prog[bar % 4]
        for i in range(8):  # eighth notes
            tt = t + i * beat / 2
            o = int(tt * SR)
            n = chord[patt[i]] + (12 if (i == 6 and rng.random() < .5) else 0)
            p = pluck(NOTE(n), beat * 0.9) * 0.22
            out[o:o + len(p)] += p[:max(0, len(out) - o)]
            if i % 2 == 0 and mood != "mystery":
                h = hat() * 0.12
                out[o:o + len(h)] += h[:max(0, len(out) - o)]
        for i in range(4):  # bass + kick on beats
            o = int((t + i * beat) * SR)
            b = pluck(NOTE(chord[0] - 24), beat * 0.95, 0.3) * 0.35
            out[o:o + len(b)] += b[:max(0, len(out) - o)]
            if i in (0, 2) or mood == "upbeat":
                k = kick() * 0.35
                out[o:o + len(k)] += k[:max(0, len(out) - o)]
        t += 4 * beat
        bar += 1
    return norm(lp(out[:int(duration * SR)], 9000), 0.8).astype(np.float32)


def music_horror(duration, seed=1):
    """Slow dark drone with wind and sparse detuned piano notes."""
    rng = np.random.default_rng(seed)
    n = int(duration * SR)
    t = np.arange(n) / SR
    root = 36 + rng.integers(0, 4)
    drone = np.zeros(n)
    for k, (iv, det) in enumerate([(0, 0), (0, .15), (7, -.1), (12, .08), (15, 0)]):
        f = NOTE(root + iv) * (1 + det / 100)
        lfo = 0.6 + 0.4 * np.sin(2 * np.pi * (0.03 + 0.01 * k) * t + k)
        drone += np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.1 * t)) * lfo
    drone = lp(drone, 500) * 0.35
    wind = sweep_filter(noise(duration, 4), 300, 900, q=3, steps=200)
    wind *= 0.5 + 0.5 * np.sin(2 * np.pi * 0.05 * t) ** 2
    out = drone + wind * 0.25
    # sparse piano
    tt = 4.0
    scale = [0, 1, 3, 6, 7, 10]
    while tt < duration - 4:
        f = NOTE(root + 36 + scale[rng.integers(0, len(scale))])
        p = pluck(f, 4.0, 0.6) * 0.25
        p += pluck(f * 1.06, 4.0, 0.3) * 0.08  # sour detune
        o = int(tt * SR)
        out[o:o + len(p)] += p[:max(0, n - o)]
        tt += rng.uniform(5, 11)
    return norm(out, 0.8).astype(np.float32)


# ---------------------------------------------------------------- mixing
def resample(a, sr_from, sr_to=SR):
    if sr_from == sr_to:
        return a
    n = int(len(a) * sr_to / sr_from)
    return np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)


def place(track, clip, t, gain=1.0):
    o = int(t * SR)
    if o >= len(track) or o < 0:
        return
    n = min(len(clip), len(track) - o)
    track[o:o + n] += clip[:n] * gain


def db(x):
    return 10 ** (x / 20)


def mix(duration, voice, sfx_events, music=None, music_db=-24, duck_db=-8, sfx_db=-10):
    """voice: float32 48k track. sfx_events: [(t, name, gain_db)]."""
    n = int(duration * SR)
    v = np.zeros(n, dtype=np.float32)
    v[:min(n, len(voice))] = voice[:n]
    fx = np.zeros(n, dtype=np.float32)
    for t, name, g in sfx_events:
        place(fx, get_sfx(name), t, db(sfx_db + g))
    out = v * db(-3) + fx
    if music is not None:
        m = np.zeros(n, dtype=np.float32)
        m[:min(n, len(music))] = music[:n]
        # sidechain duck under the voice
        win = int(0.05 * SR)
        act = np.convolve(np.abs(v), np.ones(win) / win, mode="same") > 0.01
        act = np.convolve(act.astype(np.float32), np.ones(int(.25 * SR)) / int(.25 * SR), mode="same")
        gain = db(music_db) * (1 - (1 - db(duck_db)) * np.clip(act, 0, 1))
        out += m * gain
    peak = np.max(np.abs(out))
    if peak > 0.98:
        out *= 0.98 / peak
    return out


def write_wav(path, a):
    sf.write(str(path), a, SR, subtype="PCM_16")


def mux(video_path, wav_path, out_path, lufs=-14):
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(video_path), "-i", str(wav_path),
           "-c:v", "copy", "-af", f"loudnorm=I={lufs}:TP=-1.5:LRA=11", "-ar", "48000",
           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out_path)]
    subprocess.run(cmd, check=True)
