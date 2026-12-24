"""The K line's map, as printed: a small network in which the K line happens to be a sitting cat. Never pointed out on the site.

    ~/.venvs/blender/bin/python linemap.py     writes linemap.jpg, which station.py puts in the case on the wall
"""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
K, W, H = 3, 1600, 640
INK, CAL, GOLD, PAPER = "#1f2322", "#002676", "#fdb515", "#ece7d9"
im = Image.new("RGB", (W * K, H * K), PAPER); d = ImageDraw.Draw(im)
def path(pts, r):  # straight runs, their corners rounded
    out = [pts[0]]
    for a, b, e in zip(pts, pts[1:], pts[2:]):
        la, le = math.dist(a, b), math.dist(b, e); q = min(r, la / 2.05, le / 2.05); p, s = ([b[i] + (o[i] - b[i]) * q / l for i in (0, 1)] for o, l in ((a, la), (e, le)))
        out += [tuple((1 - t) ** 2 * p[i] + 2 * t * (1 - t) * b[i] + t * t * s[i] for i in (0, 1)) for t in (k / 24 for k in range(25))]
    return out + [pts[-1]]
def line(pts, w, c, r=30):
    p = path(pts, r)
    for a, b in zip(p, p[1:]):
        n = max(1, int(math.dist(a, b) * K / 2))
        for k in range(n + 1): x, y = ((a[i] + (b[i] - a[i]) * k / n) * K for i in (0, 1)); q = w * K / 2; d.ellipse((x - q, y - q, x + q, y + q), fill=c)
def stop(x, y, r=11, c=INK, w=4.5): d.ellipse([v * K for v in (x - r, y - r, x + r, y + r)], fill="#fbf8ef", outline=c, width=round(w * K))
def ground(pts, c): d.polygon([(x * K, y * K) for x, y in path(pts + pts[:2], 40)[1:]], fill=c)
# the bay and a park, barely tinted
ground([(-60, 500), (90, 500), (300, 700), (-60, 700)], "#d3dcda"); ground([(1220, 60), (1700, 60), (1700, 330), (1470, 330)], "#d3dcda"); ground([(1190, 520), (1320, 520), (1320, 600), (1190, 600)], "#d9ddc6")
ROSE, SAND, GREEN = "#cfa99a", "#cdb98a", "#abb8a4"
line([(60, 272), (1090, 272), (1190, 172), (1540, 172)], 9, ROSE); line([(60, 430), (200, 430), (330, 300), (330, 220), (400, 150), (560, 150)], 9, SAND); line([(1040, 150), (1040, 330), (1190, 480), (1540, 480)], 9, SAND)
line([(190, 600), (190, 360), (110, 280), (110, 150)], 9, GREEN); line([(1390, 150), (1390, 390), (1280, 500), (1280, 600)], 9, GREEN)
for x, y in [(240, 272), (500, 272), (1040, 272), (1300, 172), (1470, 172), (480, 150), (190, 510), (1110, 400), (1450, 480), (1390, 290)]: stop(x, y, 8, "#8b8f86", 3)
# the K line: the tail, the back, the ears, the chest, and off along the ground
line([(400, 472), (400, 512), (478, 590), (628, 590), (628, 474), (716, 386), (716, 348), (692, 324), (692, 172), (748, 228), (836, 228), (892, 172), (892, 324), (868, 348), (868, 396), (890, 418), (890, 590), (1120, 590)], 18, CAL, 26)
for x, y in [(400, 472), (550, 590), (628, 502), (672, 430), (890, 482), (1000, 590), (1120, 590)]: stop(x, y)
stop(752, 272, 12); stop(832, 272, 12)
# the heading: the line's badge and name, a rule under them
f = lambda s: ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", round(s * K), index=1)
d.rectangle((0, 0, W * K, 104 * K), fill=CAL); d.rectangle((0, 104 * K, W * K, 110 * K), fill=GOLD)
d.ellipse([v * K for v in (56, 20, 120, 84)], fill="#fbf8ef"); d.text((88 * K, 52 * K), "K", font=f(42), fill=CAL, anchor="mm"); d.text((142 * K, 53 * K), "K Line", font=f(40), fill=PAPER, anchor="lm")
im = im.resize((W * 3 // 2, H * 3 // 2), Image.LANCZOS)
a = np.asarray(im, np.float32); n = np.random.default_rng(3).normal(128, 40, a.shape[:2]).clip(0, 255).astype(np.uint8); soft = np.asarray(Image.fromarray(n).filter(ImageFilter.GaussianBlur(1.2)), np.float32) - 128
Image.fromarray(np.clip(a + soft[..., None] * .13, 0, 255).astype(np.uint8)).save(Path(__file__).with_name("linemap.jpg"), quality=93)
