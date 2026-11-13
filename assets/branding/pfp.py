"""Channel profile pictures (800x800). Run from this folder: python3.11 pfp.py ."""
import sys, skia
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core.engine import Story, Renderer
from styles import get_style
from core.common import font, paint, draw_text_outlined
OUT = sys.argv[1]

def frame(path, style, t=0.9):
    st = get_style(style)
    s = Story(path, st); s.build(lambda *a: None)
    r = Renderer(s); r.frame(min(t, s.duration - 0.05))
    return st, r.surface.makeImageSnapshot()

def square(img, cx, cy, size, out=800):
    surf = skia.Surface(out, out); cv = surf.getCanvas()
    cv.drawImageRect(img, skia.Rect.MakeXYWH(cx - size / 2, cy - size / 2, size, size), skia.Rect.MakeWH(out, out),
                     skia.SamplingOptions(skia.FilterMode.kLinear))
    return surf, cv

for name, style, cy_frac, size_frac in (("rules_after_dark", "horror", 0.47, 0.95), ("wait_that_happened", "history", 0.5, 0.95)):
    st, img = frame(f"{name[:4] == 'rule' and 'rad' or 'hist'}.json", style)
    size = st.H * size_frac
    surf, cv = square(img, st.W / 2, st.H * cy_frac, size)
    surf.makeImageSnapshot().save(f"{OUT}/{name}_raw.png")
    print(name, img.width(), img.height())

# final crops (centred on the faces; YouTube shows profile pictures as a circle)
import os
os.makedirs(f"{OUT}/final", exist_ok=True)
for name, path, style, cx, cy, size in (("rules_after_dark", "rad.json", "horror", 960, 590, 720),
                                        ("wait_that_happened", "hist.json", "history", 955, 500, 800)):
    st, img = frame(path, style)
    surf, cv = square(img, cx, cy, size)
    surf.makeImageSnapshot().save(f"{OUT}/final/{name}_profile.png")
    # preview with the circle mask
    m = skia.Surface(800, 800); c2 = m.getCanvas(); c2.clear(0xFFFFFFFF)
    c2.save(); p = skia.Path(); p.addCircle(400, 400, 400); c2.clipPath(p, doAntiAlias=True)
    c2.drawImage(surf.makeImageSnapshot(), 0, 0); c2.restore()
    m.makeImageSnapshot().save(f"{OUT}/final/{name}_circle_preview.png")
