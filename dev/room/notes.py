"""What's written on the white of each Polaroid, in my handwriting.

    ~/.venvs/blender/bin/python notes.py      cuts the letters out of dev/ref/handwriting.jpg (not published) and writes notes.png

The ink is the pen's own, cut from a photo of my notebook a letter or a run of letters at a time, set down
again at the size of a marker. Only v, 3, 4, a tall 0 and & weren't on the page; they're drawn to match.
notes.png: thirteen strips, one a card. dev/polaroids.py lays them over the cards with write(card, i).
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps
HERE = Path(__file__).resolve().parent
W, H, BAND = 1280, 1536, (1204, 1536)  # twice the card's own picture, and the white under the photo
# where each is in the photo: left, right, top, bottom, and the line it stands on
P = {
 "g": (262,290,400,461,436), "ery": (364,453,408,461,431), "fro": (240,313.5,904,984,977), "z": (313,342,950,986,981), "z2": (1080,1128,328,363,360),
 "s": (1134,1173,826,858.5,857), "s2": (226,258,1247,1292,1288), "s3": (928,966,1234,1276,1272), "s4": (986,1021,556,588,585),
 "b": (497,524,525,574,570), "b2": (666,702,932,992,988), "b3": (1012,1050,802,856,853),
 "o": (801,837,546,585,582), "o2": (914,946,553,581,578), "o3": (320,351,802,838,835), "o4": (242,271,1427,1455,1452), "on": (269,321,664,695,691), 
 "e": (494,530,803,839,836), "e2": (686,732,808,837,835), "e3": (474,511,1099,1134,1131), "e4": (249,283,798,840,838),
 "r": (533,555,538,569,566), "r2": (294,329,398,439,437), "u": (605,637,813,839,836),
 "i": (897,912,538,578,575), "i2": (498,515,659,698,695), "i3": (300,312,1238,1281,1279),
 "c": (370,396,1100,1140,1138), "c2": (831,875,1245,1287,1284), "c3": (360,389,1403,1443,1440), "c4": (616,649,1412,1453,1451),
 "h": (274,311,521,562,558), "h2": (661,694,1076,1132,1128), "ach": (363,489,1245,1293,1286), "ch": (409,489,1245,1293,1288),
 "n": (425,457,541,561,557), "an": (647,718,1421,1450,1448), "an2": (705,766,956,986,981), "na": (803,885,960,992,986),
 "a": (352,386,682,697,693), "a2": (1050,1086,834,858,855), "a3": (363,412,1265,1289,1284),
 "t": (598,629,406,452,448), "t2": (668,693,526,570,566), "t3": (390,412,656,694,690), "t4": (576,606,790,842,839), "t5": (756,790,661,710,706), "t6": (866,904,670,712,708), "te": (718,783,1078,1135,1128),
 "m": (821,878,816,858,850), "f": (335,366,647,696,692), "f2": (1083,1133,673,720,715),
 "k": (543,589,654,704,699), "k2": (274,322,1401,1456,1451), "k3": (352,391,789,830,827), "k4": (877,936,1231,1282,1278),
 "l": (525,548,648,699,696), "l2": (476,489,792,842,839), "l3": (1115,1133,808,849,846), "w": (605,654,1107,1137,1133), "2": (1080,1128,328,363,360),
}
DRAWN = {  # x right, y up from the line
 "4": [[(15,46),(9,30),(3,17),(14,16),(30,19)], [(25,32),(22,14),(19,-5)]], "4b": [[(12,44),(7,29),(2,18),(15,18),(31,22)], [(28,38),(23,16),(21,-6)]],
 "4c": [[(13,45),(8,30),(2,17),(14,17),(31,20)], [(27,36),(24,16),(20,-5)]],
 "0": [[(20,40),(8,30),(3,12),(12,0),(25,10),(28,29),(17,41),(12,37)]], "v": [[(2,25),(7,13),(12,1)], [(12,1),(19,14),(29,29)]],
 "3": [[(4,39),(16,44),(25,37),(18,27),(9,23)], [(9,23),(23,20),(23,7),(11,-1),(0,4)]],
 "&": [[(37,-1),(25,11),(12,30),(16,42),(25,40),(22,28),(6,14),(4,3),(14,-2),(26,6),(35,19)]],
}
# each card: lines of words; each word the pieces it's made of. "d" is a bowl and a stem; a number after ":" is its size
D, D2, D3 = "o2+l3", "o3+l2", "o4+l"
NOTES = [
 [[[D2,"o2","t4","on","b","o4","r","i"]], [["w","i4","t","h2"], ["t5","h","e"], ["c","u","z","z2:.92"]]],
 [[["c","o2","m","b2","o3"], ["s2","h2","o4","t6"]]],
 [[["s","e","r","v","i2","c","e2"]]],
 [[["c3","u","t3","e2"], [D,"e","e3","r"]]],
 [[["t4","o2","m","f2","o:.82","o2:1.05","l3","ery"]], [["i","n"], ["s2",D2]]],
 [[["b2","a2","c","k2"], ["t4","o3"], ["o:.85","s4","a3","k","a2"]]],
 [[["o3","b","ach","an"]]],
 [[["u","n","f","o2","r","t2","u","na","t3","e"]], [["b3","l","i2","z","z2:.92","a2","r",D]]],
 [[["na","r:1.1","a2"]]],
 [[["4:.9","l2:.95","4b:.92"], ["&:.88"], ["3:.9","0:.86","4c:.93"]]],
 [[["b2","an2","g"], ["b","an","g:1.04"]]],
 [[["a2","u","g","u","s","t5"], ["l2:1.02","2","t","h2"]]],
 [[["fro","l","i","c","k2","i3","n","g"]]],
]
P["i4"] = (696,719,1087,1135,1132)
K = 4
def specks(m):  # drop the paper's grain: anything not joined to a real piece of ink
    m = m.copy(); on = m > .5; seen = np.zeros_like(on); keep = np.zeros_like(on)
    for y, x in zip(*np.nonzero(on)):
        if seen[y, x]: continue
        seen[y, x] = True; todo, blob = [(y, x)], []
        while todo:
            a, b = todo.pop(); blob.append((a, b))
            for c, d in ((a+1,b),(a-1,b),(a,b+1),(a,b-1)):
                if 0 <= c < on.shape[0] and 0 <= d < on.shape[1] and on[c, d] and not seen[c, d]: seen[c, d] = True; todo.append((c, d))
        if len(blob) >= 28: keep[tuple(np.array(blob).T)] = True
    near = np.asarray(Image.fromarray(keep).convert("L").filter(ImageFilter.MaxFilter(3))) > 0
    return m * near
def build(photo):
    i = ImageOps.exif_transpose(Image.open(photo)).convert("L"); g = np.asarray(i).astype("f4"); bg = np.asarray(i.filter(ImageFilter.MaxFilter(21)).filter(ImageFilter.GaussianBlur(14))).astype("f4")
    page = np.clip((.80 - g / bg) / .35, 0, 1); r = np.random.default_rng(4)
    UP, DN = 78, 34  # room above and below the line, in the photo's pixels
    def one(n):
        n, _, size = n.partition(":"); n = n.split("~")[0]; size = float(size or 1)
        if n in DRAWN:
            c = Image.new("L", (44 * K, (UP + DN) * K)); d = ImageDraw.Draw(c)
            for s in DRAWN[n]:
                q = np.array(s, float); q = np.vstack([2*q[0]-q[1], q, 2*q[-1]-q[-2]]); t = np.linspace(0, 1, 40)[:, None]
                for a, b, e, f in zip(q, q[1:], q[2:], q[3:]):
                    for x, y in .5*(2*b+(e-a)*t+(2*a-5*b+4*e-f)*t**2+(3*b-a-3*e+f)*t**3):
                        z = (4.1 + .5 * np.sin(x * .3 + y * .2)) * K; x, y = (x + 5) * K, (UP - y) * K; d.ellipse((x-z, y-z, x+z, y+z), fill=255)
        else:
            x0, x1, y0, y1, base = P[n]; x0, x1, y0, y1 = map(round, (x0, x1, y0, y1)); m = specks(page[y0:y1, x0:x1])
            f = np.zeros((UP + DN, x1 - x0 + 8), "f4"); top = UP - (base - y0); s = max(0, -top); f[top + s:top + len(m), 4:-4] = m[s:]
            c = Image.fromarray((f * 255).astype("u1")).resize((f.shape[1] * K, f.shape[0] * K), Image.BICUBIC)
        size *= 1 + r.normal(0, .025); th = np.radians(r.normal(0, 1.6)); w, h = c.size; W2 = round(w * size) + 60; cy = UP * K  # no two the same
        co, si = np.cos(th) / size, np.sin(th) / size; lift = r.normal(0, 1.0) * K
        return np.asarray(c.transform((W2, h), Image.AFFINE, (co, si, -30 * co - (cy + lift) * si, -si, co, 30 * si - (cy + lift) * co + cy), Image.BICUBIC)).astype("f4") / 255
    def beside(a, b, gap):  # slide b up to a until their ink is `gap` apart, each row looking a little up and down
        R = 5 * K; ha = a > .5; hb = b > .5; wa = a.shape[1]; right = np.where(ha.any(1), wa - 1 - ha[:, ::-1].argmax(1), -10**6); left = np.where(hb.any(1), hb.argmax(1), 10**6)
        right = np.array([right[max(0, y - R):y + R + 1].max() for y in range(len(right))]); x = int(np.max(right - left + gap * K)); first = np.nonzero(ha.any(0))[0][0]; x = max(x, first)
        out = np.zeros((len(a), max(wa, x + b.shape[1])), "f4"); out[:, :wa] = a; out[:, x:x + b.shape[1]] = np.maximum(out[:, x:x + b.shape[1]], b); return out
    def trim(a): q = np.nonzero((a > .3).any(0))[0]; return a[:, q[0]:q[-1] + 1]
    def letter(n):
        if "+" not in n: return one(n)
        a, b = map(trim, map(one, n.split("+"))); x = a.shape[1] - round(7.5 * K); o = np.zeros((len(a), max(a.shape[1], x + b.shape[1])), "f4"); o[:, :a.shape[1]] = a; o[:, x:x + b.shape[1]] = np.maximum(o[:, x:x + b.shape[1]], b); return o
    def word(w):
        a = trim(letter(w[0]))
        for n in w[1:]: a = trim(beside(a, trim(letter(n)), r.uniform(.5, 2.6) + 3 * (n[0] in "4l03" and w[0][0] in "43")))
        return a
    strips = []
    for card in NOTES:
        lines = []
        for l in card:
            ws = [word(w) for w in l]; a = ws[0]
            for b in ws[1:]: a = np.hstack([a, np.zeros((len(a), round(r.uniform(17, 22) * K)), "f4"), b])
            lines.append(a)
        two = len(lines) > 1; s = min(1120 / max(a.shape[1] for a in lines), (2.35 if two else 3.1) / K); big = np.zeros((BAND[1] - BAND[0], W), "f4")
        for j, a in enumerate(lines):
            im = Image.fromarray((np.clip(a, 0, 1) * 255).astype("u1")).resize((round(a.shape[1] * s), round(len(a) * s)), Image.LANCZOS); a = np.asarray(im).astype("f4") / 255
            rows = np.nonzero((a > .5).any(1))[0]; mid = (rows[0] + rows[-1]) / 2; w = a.shape[1]; x = int(np.clip((W - w) / 2 + r.normal(0, 24) + (0 if not two else (-34, 30)[j]), 70, W - 70 - w))
            y = round((104, 250)[j] - UP * K * s + 14 if two else 160 - mid)
            a = np.asarray(Image.fromarray((a * 255).astype("u1")).rotate(r.normal(.4, .5), Image.BICUBIC)).astype("f4") / 255
            t, b = max(0, y), min(len(big), y + len(a)); big[t:b, x:x + w] = np.maximum(big[t:b, x:x + w], a[t - y:b - y])
        m = np.asarray(Image.fromarray((big * 255).astype("u1")).filter(ImageFilter.GaussianBlur(3.6))).astype("f4") / 255; m = np.clip((m - .36) / .2, 0, 1); m = m * m * (3 - 2 * m)  # a felt tip: round, even, a touch fatter than the pen
        strips.append(m)
    Image.fromarray((np.vstack(strips) * 255).astype("u1")).save(HERE / "notes.png", optimize=True)
def ink(i):
    n = BAND[1] - BAND[0]; m = np.asarray(Image.open(HERE / "notes.png").crop((0, i * n, W, (i + 1) * n)).filter(ImageFilter.GaussianBlur(1.1))).astype("f4") / 255
    r = np.random.default_rng(i); slow = np.asarray(Image.fromarray(r.normal(size=(n // 24, W // 24)).astype("f4")).resize((W, n), Image.BICUBIC)); fibre = np.asarray(Image.fromarray(r.normal(size=(n // 3, W // 3)).astype("f4")).resize((W, n), Image.BICUBIC))
    k = np.ones((H, W), "f4"); k[BAND[0]:] = 1 - np.clip(m * (.93 + slow * .03 + fibre * .03), 0, .98); return k  # the ink takes unevenly
def write(card, i):  # card: H, W, 3, 0 to 1
    k = ink(i)[..., None]; return card * k + np.array([.030, .028, .036]) * (1 - k)
if __name__ == "__main__": build(sys.argv[1] if len(sys.argv) > 1 else HERE.parents[1] / "dev/ref/handwriting.jpg")
