# Develops the photos as instant film: python dev/polaroids.py dev/ref/polaroids assets/polaroids
# The clean photos stay in dev/ref (not published); the site only gets the developed ones.
import sys, glob, os, zlib
import numpy as np
from PIL import Image

src, out = sys.argv[1:3]
N = 560
yy, xx = np.mgrid[0:N, 0:N] / (N - 1) * 2 - 1

def blur(a, r):
    n = int(r * 3) + 1
    w = np.exp(-0.5 * (np.arange(-n, n + 1) / r) ** 2)
    w /= w.sum()
    for ax in (0, 1):
        p = np.pad(a, [(n, n) if d == ax else (0, 0) for d in range(3)], mode="reflect")
        a = sum(v * np.take(p, np.arange(N) + i, axis=ax) for i, v in enumerate(w))
    return a

def clouds(rng, cells):  # slow unevenness, the way the paste spreads
    return np.asarray(Image.fromarray(rng.normal(size=(cells, cells)).astype("f4")).resize((N, N), Image.BICUBIC))

for f in sorted(glob.glob(src + "/*.jpg")):
    name = os.path.basename(f)
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    a = np.asarray(Image.open(f).convert("RGB").resize((N, N), Image.LANCZOS)).astype("f4") / 255
    mono = np.abs(a - a.mean(-1, keepdims=True)).mean() < 0.012
    # a plastic lens: soft all over, softer toward the corners, bright things glow
    r2 = xx**2 + yy**2
    k = np.clip(r2 * 0.45, 0, 1)[..., None]
    a = blur(a, 0.9) * (1 - k) + blur(a, 2.4) * k
    glow = blur(np.clip(a - 0.62, 0, 1) * [1.0, 0.86, 0.7], 16)
    a = 1 - (1 - a) * (1 - np.clip(glow * 1.1, 0, 1))
    # muted dyes, reds holding on longest
    y = (a @ [0.3, 0.59, 0.11])[..., None]
    a = y + (a - y) * (0 if mono else np.array([0.84, 0.7, 0.66]))
    # low contrast: shadows never reach black, whites settle at cream
    a = np.clip(a, 0, 1)
    a = a ** 0.9
    a = a * 0.82 + (3 * a**2 - 2 * a**3) * 0.18
    shift = rng.normal(0, 0.012, 3)  # no two packs age alike
    lo = np.array([0.175, 0.16, 0.145] if mono else [0.165, 0.185, 0.195]) + shift
    hi = np.array([0.95, 0.93, 0.87] if mono else [0.965, 0.93, 0.815]) + shift
    a = lo + a * (hi - lo)
    # corners fall off; the paste is uneven, thin and warm along one edge
    a *= (1 - 0.2 * np.clip(r2 - 0.45, 0, None))[..., None]
    a += clouds(rng, 5)[..., None] * [0.010, 0.006, -0.008]
    side = [xx, -xx, yy][rng.integers(3)]
    edge = np.clip((side + clouds(rng, 9) * 0.03 - 0.8) / 0.2, 0, 1)[..., None] ** 2
    a += edge * [0.10, 0.055, 0.01]
    # grain, a little clumped
    g = blur(rng.normal(size=(N, N, 1)), 0.8)
    a += g / g.std() * 0.016
    Image.fromarray((np.clip(a, 0, 1) * 255).astype("u1")).save(f"{out}/{name}", quality=88)
