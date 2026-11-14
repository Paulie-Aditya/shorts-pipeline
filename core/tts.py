"""Free local text-to-speech with Kokoro-82M (ONNX build, Apache-2.0).

Each line is synthesised once and cached under cache/tts/, so re-rendering
a video after a visual tweak costs nothing.
"""
import hashlib
import re
from pathlib import Path

import numpy as np
import soundfile as sf

from .common import ASSETS, CACHE

SR = 24000
_kokoro = None


def _model():
    global _kokoro
    if _kokoro is None:
        from kokoro_onnx import Kokoro
        m = ASSETS / "models"
        onnx, voices = m / "kokoro-v1.0.onnx", m / "voices-v1.0.bin"
        if not onnx.exists():
            raise SystemExit("Kokoro model missing. Run:  python setup.py")
        _kokoro = Kokoro(str(onnx), str(voices))
    return _kokoro


def clean_for_speech(text):
    t = text.replace("*", "")
    t = t.replace("—", ", ").replace("–", ", ")
    t = re.sub(r"\s+", " ", t).strip()
    return t


def synth(text, voice="am_michael", speed=1.1, lang=None):
    """Return float32 mono audio at 24 kHz, trimmed of leading/trailing silence.
    British voices (bf_/bm_, or a blend of only British voices) are spoken with en-gb pronunciation."""
    if lang is None:
        lang = "en-gb" if all(p.strip().startswith("b") for p in voice.split("+")) else "en-us"
    spoken = clean_for_speech(text)
    key = hashlib.md5(f"{voice}|{speed}|{lang}|{spoken}".encode()).hexdigest()[:16]
    path = CACHE / "tts" / f"{key}.wav"
    if path.exists():
        a, _ = sf.read(str(path), dtype="float32")
        return a
    path.parent.mkdir(parents=True, exist_ok=True)
    # Kokoro voices can be blended: "am_michael+am_onyx"
    v = voice
    if "+" in voice:
        k = _model()
        parts = voice.split("+")
        v = np.mean([k.get_voice_style(p) for p in parts], axis=0)
    a, sr = _model().create(spoken, voice=v, speed=speed, lang=lang)
    a = trim(np.asarray(a, dtype=np.float32))
    sf.write(str(path), a, SR)
    return a


def trim(a, thresh=0.012, pad=0.03):
    env = np.abs(a)
    idx = np.where(env > thresh)[0]
    if len(idx) == 0:
        return a
    s = max(0, idx[0] - int(pad * SR))
    e = min(len(a), idx[-1] + int(pad * SR))
    return a[s:e]


def tighten(a, max_gap=0.28, keep=0.14):
    """Shorten long internal silences so delivery stays snappy."""
    win = int(0.01 * SR)
    n = len(a) // win
    if n < 3:
        return a
    rms = np.sqrt(np.mean(a[: n * win].reshape(n, win) ** 2, axis=1))
    silent = rms < 0.008
    out, i = [], 0
    while i < n:
        if silent[i]:
            j = i
            while j < n and silent[j]:
                j += 1
            run = j - i
            if run * 0.01 > max_gap:
                keep_n = int(keep / 0.01)
                out.append(a[i * win:(i + keep_n // 2) * win])
                out.append(a[(j - keep_n // 2) * win:j * win])
            else:
                out.append(a[i * win:j * win])
            i = j
        else:
            j = i
            while j < n and not silent[j]:
                j += 1
            out.append(a[i * win:j * win])
            i = j
    out.append(a[n * win:])
    return np.concatenate(out) if out else a


def envelope(a, fps):
    """Per-video-frame loudness 0..1 (for lip sync)."""
    hop = SR / fps
    n = int(len(a) / hop) + 1
    env = np.zeros(n, dtype=np.float32)
    for i in range(n):
        s = int(i * hop)
        seg = a[s:s + int(hop)]
        if len(seg):
            env[i] = np.sqrt(np.mean(seg ** 2))
    if env.max() > 0:
        env = np.clip(env / (np.percentile(env, 95) + 1e-6), 0, 1)
    return env


def word_times(text, a):
    """Approximate per-word (start, end) seconds within a synthesised line.

    Words are spread across the voiced region weighted by length, with extra
    weight after punctuation (where the voice pauses).
    """
    words = clean_for_speech(text).split()
    raw = text.replace("—", " ").replace("–", " ").split()
    if not words:
        return []
    dur = len(a) / SR
    weights = []
    for w in words:
        core = re.sub(r"[^\w']", "", w)
        wt = 0.6 + len(core) * 0.32 + (1.0 if re.search(r"\d", w) else 0)
        weights.append(wt)
    pauses = [1.5 if re.search(r"[,;:]$", w) else 2.6 if re.search(r"[.!?…]$", w) else 0 for w in words]
    total = sum(weights) + sum(pauses[:-1])
    t, out = 0.0, []
    scale = dur / total if total else 0
    for i, w in enumerate(words):
        s = t
        t += weights[i] * scale
        out.append((s, t))
        if i < len(words) - 1:
            t += pauses[i] * scale
    # keep the original tokens (with *emphasis* markers) aligned
    tokens = raw if len(raw) == len(words) else words
    return list(zip(tokens, out))
