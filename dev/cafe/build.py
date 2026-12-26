"""Renders every picture the coffee shop needs and develops them into assets/cafe.

    ~/.venvs/blender/bin/python build.py [--draft] [--again rest-room ...]

Renders are kept in ~/Library/Caches/cafe and only made again when asked for with --again.
"""
import argparse, subprocess, sys, time
from pathlib import Path
from develop import *
A = argparse.ArgumentParser(); A.add_argument("--draft", action="store_true"); A.add_argument("--again", nargs="*", default=[]); A.add_argument("--develop", nargs="*", help="skip rendering, develop only these views"); a = A.parse_args()
HERE = Path(__file__).resolve().parent; OUT = HERE.parents[1] / "assets/cafe"; OUT.mkdir(exist_ok=True)
RAW = Path.home() / "Library/Caches/cafe" / ("draft" if a.draft else "full"); RAW.mkdir(parents=True, exist_ok=True)
EV = {"rest": 1.6, "rest-tall": 1.45, "street": -.6, "street-tall": -.6}; HIGH = {"rest": 1400, "rest-tall": 1700, "street": 1300, "street-tall": 1500}
def render(name, view, only="all", h=0, s=80, *more):
    f = RAW / f"{name}.exr"
    if f.exists() and name not in a.again: return
    if a.draft: h, s = h // 3, 16
    t = time.time(); r = subprocess.run([sys.executable, HERE / "cafe.py", f, "--view", view, "--only", only, "--h", str(h), "--s", str(s), *more], capture_output=True, text=True)
    if not f.exists(): sys.exit(r.stdout[-800:] + r.stderr[-2000:])
    print(f"{name}: {time.time() - t:.0f} s", flush=True)
if a.develop is None:
    for v in ("rest", "rest-tall"):
        for only, s in (("garden", 96), ("room", 80), ("things", 80), ("bare", 80)): render(f"{v}-{only}", v, only, HIGH[v], s)
    for v in ("street", "street-tall"): render(v, v, "all", HIGH[v], 80)
    render("menu", "menu", "all", 1200, 64); render("menu-shade", "menu", "all", 1200, 64, "--nosun")

raw = lambda n: load(RAW / f"{n}.exr")
def over(top, under): return top[:, :, :3] + under * (1 - top[:, :, 3:])
def layer(px, light, gain, corner, path):
    al = np.clip(px[:, :, 3:], 0, 1); body = px[:, :, :3] * gain; wide = blur(np.concatenate([body, al], 2), 3); body = np.where(al > .02, body / np.maximum(al, .02), wide[:, :, :3] / np.maximum(wide[:, :, 3:], 1e-3))
    save(film(body, light) * corner, path, al)
want = lambda *v: [q for q in v if a.develop is None or q in a.develop]
for v in want("rest", "rest-tall"):
    k = 2 ** EV[v]; g, r, t = raw(f"{v}-garden")[:, :, :3] * k * OUTSIDE, raw(f"{v}-room"), raw(f"{v}-things"); h, w = g.shape[:2]
    K = np.array([k, k, k, 1], np.float32); whole = over(t * K, over(r * K, g)); light = bloom_of(whole, h * 16 / 9 if v == "rest" else h); c = vignette(h, w, 16 / 9 if v == "rest" else .6)
    save(film(g, light) * c, OUT / f"{v}-garden.webp", quality=88); layer(r, light, k, c, OUT / f"{v}-room.webp"); layer(t, light, k, c, OUT / f"{v}-things.webp")
    x0, x1, y0, y1 = map(float, (RAW / f"{v}-bare.crop").read_text().split()); b = raw(f"{v}-bare"); X, Y = round(x0 * w), round(y0 * h); hh, ww = b.shape[:2]; cut = (slice(Y, Y + hh), slice(X, X + ww))
    layer(b, light[cut], k, c[cut], OUT / f"{v}-bare.webp"); print(v, "bare patch:", x0, x1, y0, y1)
    if v == "rest" and (RAW / "menu-shade.exr").exists():
        glow = light[cut].mean((0, 1)); [save(film(raw(n)[:, :, :3] * k * e, glow[None, None]), OUT / f"{n}.webp") for n, e in (("menu", 1), ("menu-shade", 5))]
for v in want("street", "street-tall"): c = raw(v)[:, :, :3] * 2 ** EV[v]; h, w = c.shape[:2]; save(film(c, bloom_of(c, h * (16 / 9 if v == "street" else 1))) * vignette(h, w, 16 / 9 if v == "street" else .6), OUT / f"{v}.webp", quality=92)
