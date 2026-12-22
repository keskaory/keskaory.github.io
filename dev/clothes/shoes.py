"""The three pairs on the shelf under the rail, each built on a last from its photos.
    ~/.venvs/blender/bin/python dev/clothes/shoes.py assets/clothes
Writes shoes.bin and, for each pair's upper, a colour map, a relief map (-n) and a shine map (-m).
Metres. x from heel to toe, y up from the ground, z out toward the little toe (a right shoe).
The upper is a skin from the sole's edge (s = 0) to the topline (s = 1): the collar round the
opening, then the ridge down to the toe. u runs round the sole from the back of the heel."""
import sys, json, math, numpy as np
from PIL import Image
import bpy  # brings mathutils
from mathutils import Vector
from mathutils.bvhtree import BVHTree
out = sys.argv[1]
TW, TH, NU, NS = 1536, 256, 92, 11
rng = np.random.default_rng(3)

def cur(pts):
    """a smooth curve through (x, y) points that never overshoots"""
    x, y = np.array(pts, float).T; d = np.diff(y) / np.diff(x); m = np.zeros(len(x)); m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(x) - 1): m[i] = 0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i])
    def f(q):
        q = np.clip(q, x[0], x[-1]); i = np.clip(np.searchsorted(x, q) - 1, 0, len(x) - 2); h = x[i + 1] - x[i]; t = (q - x[i]) / h
        return y[i] * (1 + 2 * t) * (1 - t) ** 2 + m[i] * h * t * (1 - t) ** 2 + y[i + 1] * t * t * (3 - 2 * t) + m[i + 1] * h * t * t * (t - 1)
    return f
def spline(p, n=12, closed=False):
    p = np.array(p, float); k = len(p); o = []; g = (lambda i: p[i % k]) if closed else (lambda i: p[min(max(i, 0), k - 1)])
    for i in range(k if closed else k - 1):
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        for t in np.arange(n) / n: o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(o if closed else o + [p[-1]])
step = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def normals(v, f):
    n = np.zeros_like(v); c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], c)
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]

class Shoe:
    def __init__(s, name, L, line, w, top, foot, ridge_end, boxy, bulge=.003, back=.006):
        s.name, s.L, s.parts = name, L, []
        p = spline(line, 24, True); d = np.linalg.norm(np.roll(p, -1, 0) - p, axis=1); a = np.concatenate([[0], np.cumsum(d)]); s.per = a[-1]
        p = np.vstack([p, p[:1]]); s.line = lambda u: np.stack([np.interp(np.mod(u, 1) * a[-1], a, p[:, i]) for i in (0, 1)], -1)
        s.w, s.top, s.foot, s.xe, s.boxy, s.bulge, s.back = cur(w), cur(top), cur(foot), ridge_end, cur(boxy), bulge, back
        s.throat = w[-1][0]
    def out(s, u):
        t = s.line(u + .002) - s.line(u - .002); t /= np.linalg.norm(t, axis=-1)[..., None]; n = np.stack([t[..., 1], -t[..., 0]], -1)
        c = s.line(u) - np.array([s.L * .5, 0]); flip = np.where((n * c).sum(-1).mean() < 0, -1, 1); return n * flip
    def skin(s, u, k, lift=0.0):
        p0 = s.line(u); x0 = p0[..., 0]; x1 = s.back + (s.xe - s.back) * np.clip(x0 / s.L, 0, 1); side = np.where(np.mod(u, 1) < .5, 1, -1)
        y0 = s.foot(x0); y1 = y0 + s.top(x1); z1 = s.w(x1) * side; m = step(x1, s.throat - .075, s.throat - .02); e = 2 / s.boxy(x1); ph = np.clip(k, 0, 1) * math.pi / 2
        H = m * (1 - np.cos(ph) ** e) + (1 - m) * k ** 1.2; Vv = m * np.sin(ph) ** e + (1 - m) * k; n = s.out(u); b = (s.bulge * np.sin(math.pi * k ** .8) * (1 - .6 * m))
        return np.stack([p0[..., 0] + (x1 - p0[..., 0]) * H + n[..., 0] * b, y0 + (y1 - y0) * Vv, p0[..., 1] + (z1 - p0[..., 1]) * H + n[..., 1] * b], -1)
    # ---- the upper, painted: colour, relief in metres, roughness, metalness, as functions of where each point is
    def canvas(s, color, rough):
        u, k = np.meshgrid((np.arange(TW) + .5) / TW, 1 - (np.arange(TH) + .5) / TH); s.P = s.skin(u, k); s.u, s.k = u, k
        s.X, s.Y, s.Z = (s.P[..., i] for i in range(3)); s.q = np.stack([s.X, k * .1], -1); s.t = np.stack([s.X, s.Z], -1)
        s.col = np.ones((TH, TW, 3)) * color; s.h = np.zeros((TH, TW)); s.r = np.full((TH, TW), rough); s.m = np.zeros((TH, TW))
    def near(s, pts, on=None, closed=False):
        """distance to a drawn line, and how far along it"""
        on = s.q if on is None else on; p = np.array(pts, float); p = np.vstack([p, p[:1]]) if closed else p; best = np.full(on.shape[:2], 9.); arc = np.zeros(on.shape[:2]); L = 0
        for a, b in zip(p, p[1:]):
            d = b - a; l = np.hypot(*d) + 1e-9; t = np.clip(((on - a) @ d) / l ** 2, 0, 1); e = np.hypot(on[..., 0] - a[0] - d[0] * t, on[..., 1] - a[1] - d[1] * t); n = e < best; best[n] = e[n]; arc[n] = (L + t * l)[n]; L += l
        return best, arc
    def inside(s, pts, on=None):
        on = s.q if on is None else on; p = np.array(pts, float); r = np.zeros(on.shape[:2], bool)
        for a, b in zip(p, np.roll(p, -1, 0)):
            c = (a[1] > on[..., 1]) != (b[1] > on[..., 1]); r ^= c & (on[..., 0] < (b[0] - a[0]) * (on[..., 1] - a[1]) / ((b[1] - a[1]) or 1e-9) + a[0])
        d, arc = s.near(pts, on, True); return np.where(r, d, -d), arc
    def sew(s, d, arc, color=None, gap=.0028, deep=.0004):
        g = np.exp(-(d / .0008) ** 2); s.h -= deep * g; dash = g * (np.sin(arc / gap * 2 * math.pi) > -.3); s.h += deep * 1.6 * dash
        if color is not None: s.col += (np.array(color) - s.col) * (dash * .8)[..., None]
    def panel(s, sd, arc, raise_=.001, color=None, rough=None, metal=None, stitch=None, inset=.0022, sewn=True, solid=False):
        a = step(sd, -.0005, .0006); s.h = s.h * (1 - a * solid) + raise_ * a; s.col *= 1 - .45 * np.exp(-((sd + .0006) / .0008) ** 2)[..., None]
        if color is not None: s.col += (np.array(color) - s.col) * a[..., None]
        if rough is not None: s.r += (rough - s.r) * a
        if metal is not None: s.m += (metal - s.m) * a
        if sewn: s.sew(sd - inset, arc, stitch)
    def save(s, grain=.00005):
        n = rng.normal(size=(TH, TW))
        for _ in range(2): n = (n + np.roll(n, 1, 0) + np.roll(n, 1, 1) + np.roll(n, (1, 1), (0, 1))) / 4
        h = s.h + n * grain * 6; du = np.linalg.norm(np.roll(s.P, -1, 1) - np.roll(s.P, 1, 1), axis=-1); dv = np.linalg.norm(np.gradient(s.P, axis=0), axis=-1) * 2
        gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / np.maximum(du, .0002); gy = -np.gradient(h, axis=0) * 2 / np.maximum(dv, .0002)
        N = np.stack([-gx, -gy, np.ones_like(h)], -1); N[..., :2] = np.clip(N[..., :2], -1.6, 1.6); N /= np.linalg.norm(N, axis=-1)[..., None]
        im = lambda a, f, q: Image.fromarray(np.uint8(np.clip(a, 0, 1) * 255 + .5)).save(f"{out}/{s.name}{f}.webp", quality=q, method=6)
        im(s.col, "", 84); im(N * .5 + .5, "-n", 88); im(np.stack([np.zeros_like(h), s.r, s.m], -1), "-m", 80)
    # ---- solids
    def add(s, part, v, f, color=(1, 1, 1), uv=None, flat=False, two=False):
        v, f = np.array(v, float), np.array(f, int); color = np.broadcast_to(np.array(color, float), (len(v), 3))
        if flat: i = f.reshape(-1); v, color = v[i], color[i]; f = np.arange(len(i)).reshape(-1, 3)
        s.parts.append((part, v, f, normals(v, f), color, np.zeros((len(v), 2)) if uv is None else uv))
    def upper(s, lining=(.05, .05, .055), sock=(.06, .06, .065), roll=.0022, rollc=(.04, .04, .045)):
        U = np.linspace(0, 1, NU + 1); U = U + .035 * np.sin(U * 4 * math.pi) / (2 * math.pi) # more of them at heel and toe
        K = np.linspace(0, 1, NS); u, k = np.meshgrid(U, K); v = s.skin(np.clip(u, 0, 1 - 1e-6), k); v[:, -1] = v[:, 0]; w = NU + 1
        f = [t for j in range(NS - 1) for i in range(NU) for t in ((j * w + i, (j + 1) * w + i, j * w + i + 1), (j * w + i + 1, (j + 1) * w + i, (j + 1) * w + i + 1))]
        V = v.reshape(-1, 3); f = np.array(f); n = normals(V, f)
        if n[w * 4 + w // 4][2] < 0: f = f[:, ::-1]; n = -n
        for j in range(NS): a = n[j * w] + n[j * w + NU]; n[j * w] = n[j * w + NU] = a / np.linalg.norm(a)
        s.parts.append(("upper", V, f, n, np.ones((len(V), 3)), np.stack([u.ravel(), k.ravel()], 1)))
        # the inside: the lining down from the collar, and the sock it stands on
        x1 = s.back + (s.xe - s.back) * np.clip(s.line(U)[:, 0] / s.L, 0, 1); ok = np.where(x1 < s.throat - .004)[0]; pick = np.concatenate([ok[ok > NU // 2], ok[ok < NU // 2 + 1]]); pick = pick[pick != NU]
        rows = []
        for kk, inn in ((1, .0), (.9, .003), (.45, .004), (.0, .004)):
            p = s.skin(U[pick], np.full(len(pick), kk)); c = np.stack([np.full(len(pick), .06), p[:, 1], 0 * p[:, 0]], 1); d = c - p; d /= np.linalg.norm(d, axis=1)[:, None]; rows.append(p + d * inn)
        m = len(pick); g = []
        for j in range(3):
            for i in range(m - 1): a = j * m + i; g += [(a, a + 1, a + m), (a + 1, a + m + 1, a + m)]
        v = np.concatenate(rows); g = np.array(g); nn = normals(v, g)
        if nn[m + m // 4] @ (np.array([.06, v[m][1], 0]) - v[m + m // 4]) < 0: g = g[:, ::-1]
        s.add("cloth", v, g, lining)
        u2 = np.linspace(0, .5, 26); a, b = s.line(u2), s.line(1 - u2); x = a[:, 0]; y = s.foot(x) + .006; v = np.concatenate([np.stack([p[:, 0] * .985 + .002, y, p[:, 1] * .97], 1) for p in (a, b)]); s.add("cloth", v, [t for i in range(25) for t in ((i, i + 26, i + 1), (i + 1, i + 26, i + 27))] , sock)
        p = s.skin(U[pick], np.ones(len(pick))); s.tube("cloth", p[::1], roll, rollc, 6)
    def ring(s, y, off, n=150, tooth=None):
        u = np.arange(n) / n; p = s.line(u) + s.out(u) * (off(u) if callable(off) else off)[..., None] if callable(off) else s.line(u) + s.out(u) * off
        x = np.clip(p[:, 0], 0, s.L); return np.stack([p[:, 0], y(x) if callable(y) else np.full(n, y), p[:, 1]], 1)
    def band(s, rows, color, part="rubber", flat=False, cap=None):
        """a strip of sole: rings from the bottom up. colour may depend on where it is"""
        n = len(rows[0]); v = np.concatenate(rows); f = []
        for j in range(len(rows) - 1):
            for i in range(n): a, b = j * n + i, j * n + (i + 1) % n; f += [(a, a + n, b), (b, a + n, b + n)]
        f = np.array(f)
        if normals(v, f)[n // 4][2] < 0: f = f[:, ::-1]
        if callable(color): # each facet all one colour, so the edges between colours stay crisp
            i = f.reshape(-1); g = np.arange(len(i)).reshape(-1, 3); q = np.arange(len(f)) // 2; mid = np.stack([np.bincount(q, v[f][..., k].mean(1)) / 2 for k in range(3)], 1)
            s.parts.append((part, v[i], g, normals(v, f)[i], np.repeat(color(mid)[q], 3, 0), np.zeros((len(i), 2))))
        else: s.add(part, v, f, color, flat=flat)
        for at, up in cap or []:
            r = rows[at]; h = n // 2; g = [t for i in range(h) for t in ((i, i + 1, (n - i) % n), (i + 1, (n - i - 1) % n, (n - i) % n)) if len(set(t)) == 3]; g = np.array(g); nn = np.cross(r[g[4][1]] - r[g[4][0]], r[g[4][2]] - r[g[4][0]])[1]
            s.add(part, r, g if (nn > 0) == up else g[:, ::-1], color if not callable(color) else color(r))
    def tube(s, part, path, r, color, n=6, squash=1.0):
        path = np.array(path, float); t = np.gradient(path, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-12; ref = np.array([0, 1., 0]); v, f = [], []
        for p, q in zip(path, t):
            a = np.cross(q, ref); a = a / np.linalg.norm(a) if np.linalg.norm(a) > .05 else np.array([0, 0, 1.]); b = np.cross(a, q)
            for j in range(n): g = j / n * 2 * math.pi; v.append(p + (a * math.cos(g) + b * math.sin(g) * squash) * r)
        for i in range(len(path) - 1):
            for j in range(n): a, b = i * n + j, i * n + (j + 1) % n; f += [(a, b, a + n), (b, b + n, a + n)]
        k = np.array(f); m = normals(np.array(v), k)
        if (m[:n] * (np.array(v[:n]) - path[0])).sum() < 0: f = [q[::-1] for q in f]
        e = len(v) - n; f += [(0, j + 1, j) for j in range(1, n - 1)] + [(e, e + j, e + j + 1) for j in range(1, n - 1)]
        s.add(part, v, f, color)
    def spot(s, x, k, side, lift=0.0):
        """a point on the upper, and which way is out"""
        h = (s.u < .5) == (side > 0); d = np.where(h, np.abs(s.X - x) + np.abs(s.k - k) * .1, 9); j, i = np.unravel_index(np.argmin(d), d.shape); j = np.clip(j, 2, TH - 3); a = s.P[j, (i + 3) % TW] - s.P[j, i - 3]; b = s.P[j - 2, i] - s.P[j + 2, i]; n = np.cross(a, b); n /= np.linalg.norm(n)
        if n[2] * side < 0 and abs(n[2]) > .1 or n[1] < -.2: n = -n
        return s.P[j, i] + n * lift, n
    def disc(s, part, p, n, r, color, r2=None, h=.0012, m=10):
        a = np.cross(n, [1., 0, 0]); a /= np.linalg.norm(a); b = np.cross(n, a); v = []; pro = [(r, 0), (r, h), ((r2 or r * .5), h), ((r2 or r * .5), 0)]
        for q, l in pro: v += [p + (a * math.cos(g) + b * math.sin(g)) * q + n * l for g in np.arange(m) / m * 2 * math.pi]
        f = [t for j in range(3) for i in range(m) for t in ((j * m + i, j * m + (i + 1) % m, (j + 1) * m + i), (j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i))]; s.add(part, v, f, color, flat=False)
    def box(s, part, c, ax, size, color):
        X, Y, Z = (np.array(a, float) for a in ax); v = [np.array(c) + X * size[0] * i + Y * size[1] * j + Z * size[2] * k for i in (-.5, .5) for j in (-.5, .5) for k in (-.5, .5)]
        f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]; f = np.array([t for q in f for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))])
        if np.dot(np.cross(X, Y), Z) < 0: f = f[:, ::-1]
        s.add(part, v, f, color, flat=True)
    def tongue(s, x0, x1, half, rise, color, back=.012):
        x = np.linspace(x0, x1, 14); z = np.linspace(-1, 1, 7); v = []
        for a in x:
            t = (a - x0) / (x1 - x0); y = s.foot(a) + s.top(a) - .0022 + rise * (1 - t) ** 3; hw = half * (1 - .35 * t)
            v += [(a - back * (1 - t) ** 3, y - (b * hw) ** 2 * 14 - .0015 * (abs(b) == 1), b * hw) for b in z]
        f = [t for i in range(13) for j in range(6) for t in ((i * 7 + j, i * 7 + j + 1, i * 7 + 7 + j), (i * 7 + j + 1, i * 7 + 8 + j, i * 7 + 7 + j))]; s.add("cloth", v, f, color)
        s.add("cloth", np.array(v) - [0, .002, 0], np.array(f)[:, ::-1], color)
    def lace(s, xs, k, r, color, squash=1.0, bow=None, lift=.0022, over=.004):
        P = {(i, sd): s.spot(x, k, sd, lift)[0] for i, x in enumerate(xs) for sd in (1, -1)}
        def across(a, b, up): m = (a + b) / 2; m[1] = s.foot(m[0]) + s.top(m[0]) + over + up; s.tube("cloth", spline([a, a * .55 + m * .45 + [0, .0015, 0], m, b * .55 + m * .45 + [0, .0015, 0], b], 2), r, color, 5, squash)
        across(P[0, 1], P[0, -1], 0)
        for i in range(len(xs) - 1): across(P[i, 1], P[i + 1, -1], 0); across(P[i, -1], P[i + 1, 1], r * 1.5)
        if bow:
            x = xs[-1] - .004; c = np.array([x, s.foot(x) + s.top(x) + over + r * 2.4, 0]); b = bow
            for sd in (1, -1):
                j = rng.normal(size=3) * .002
                s.tube("cloth", spline([c + np.array(q) * b * [1, 1, sd] + j * w for q, w in (((0, 0, 0), 0), ((.004, .008, .016), 1), ((.004, .002, .036), 1), ((-.008, -.012, .046), 1), ((-.018, -.006, .036), 1), ((-.01, .004, .016), 1), ((0, 0, 0), 0))], 4), r, color, 5, squash)
                s.tube("cloth", spline([c + np.array(q) * b * [1, 1, sd] + j * w for q, w in (((0, 0, 0), 0), ((.012, .005, .014), 1), ((.02, -.006, .034), 1), ((.022, -.026, .047), 1), ((.02, -.045, .051), 1))], 4), r * .95, color, 5, squash)
            s.box("cloth", c, np.eye(3), (r * 4, r * 3, r * 4.5), color)

BLACK = (.045, .043, .048); SILVER = (.78, .79, .8)
def outline(L, W, toe="round"):
    a = [(0, 0), (.004, .017), (.022, .0305), (.06, .0335), (.105, .035), (.155, .0425), (.2, .0465)] # little-toe side
    b = [(.2, -.043), (.155, -.037), (.105, -.029), (.06, -.0305), (.022, -.029), (.004, -.0165)]
    t = {"round": [(.245, .0405), (.272, .027), (.285, .008), (.284, -.013), (.27, -.029), (.243, -.039)], "slim": [(.24, .039), (.268, .0265), (.284, .009), (.2845, -.011), (.271, -.027), (.243, -.038)],
         "square": [(.24, .0445), (.268, .0385), (.281, .034), (.2855, .026), (.2875, .002), (.2875, -.02), (.284, -.028), (.272, -.0335), (.243, -.0385)]}[toe]
    return [(x * L / .287, z * W) for x, z in a + t + b]
tread = lambda per, n, a, b, duty=.58: (lambda u: np.where(np.mod(u * n, 1) < duty, a, b))
def spring(k, x0=.2, heel=0.0): return lambda x: k * np.maximum(0, x - x0) ** 2 + heel * np.maximum(0, .03 - x) ** 2

def derby():
    """black lug-soled derbies: toe cap, two eyelets between two D-rings, a zip up the heel"""
    s = Shoe("derby", .287, outline(.287, 1.02), [(.006, 0), (.0075, .009), (.014, .0185), (.035, .0265), (.065, .0285), (.092, .023), (.11, .011), (.118, .0075), (.168, .0065), (.176, 0), (.177, 0)],
             [(.006, .066), (.03, .058), (.06, .049), (.088, .055), (.112, .072), (.14, .066), (.176, .053), (.205, .045), (.232, .042)], [(0, .046), (.1, .042), (.2, .041), (.287, .048)], .232, [(0, 2.2), (.12, 1.9), (.18, 2.1), (.232, 2.5)], .004)
    s.canvas(BLACK, .3)
    s.panel(*s.inside(spline([(-.03, -.03), (.118, -.03), (.126, .012), (.14, .035), (.163, .055), (.177, .08), (.18, .115), (-.03, .115)], 8, True)[:], None), raise_=.0013)
    s.panel(*s.inside([(-.03, -.03), (.073, -.03), (.07, .02), (.06, .045), (.042, .062), (.02, .071), (-.03, .076)]), raise_=.0013)
    cap = s.X + 1.5 * s.Z ** 2 - .226; s.panel(cap, s.Z, raise_=.0012); s.sew(cap - .0042, s.Z)
    d = 1 - s.k; s.sew((d * .06 - .0045) * (s.X < .12) + 9 * (s.X >= .12), s.X)
    s.save(0)
    g = spring(1.1, .19); c = (.035, .034, .037)
    lug = tread(s.per, 46, .0085, -.0005); body = lambda y: (lambda x: y + g(x)); arch = lambda x: .012 * step(x, .088, .094) * (1 - step(x, .118, .128))
    s.band([s.ring(lambda x: g(x) + arch(x), lug, 368), s.ring(body(.0145), lug, 368)], (.045, .044, .047), flat=True, cap=[(0, False), (1, True)])
    s.band([s.ring(body(.0135), .0085), s.ring(body(.016), .0092), s.ring(body(.034), .0088), s.ring(lambda x: s.foot(x) - .004, .0082)], c, cap=[(0, False)])
    s.band([s.ring(lambda x: s.foot(x) - .004, .0082), s.ring(lambda x: s.foot(x) - .003, .0074), s.ring(lambda x: s.foot(x) - .003, -.002)], c)
    s.band([s.ring(lambda x: s.foot(x) - .003, .006), s.ring(lambda x: s.foot(x) + .0006, .0062), s.ring(lambda x: s.foot(x) + .001, .005), s.ring(lambda x: s.foot(x) + .001, -.002)], (.05, .048, .052))
    s.band([s.ring(lambda x: s.foot(x) + .001, lambda u: np.where(np.arange(len(u)) % 2, .0046, .0026), 300), s.ring(lambda x: s.foot(x) + .0024, lambda u: np.where(np.arange(len(u)) % 2, .0036, .0028), 300)], (.075, .073, .078)) # the welt's stitching
    s.upper(); s.tongue(.098, .19, .017, .012, BLACK)
    xs = [.166, .151, .137, .122]
    for sd in (1, -1):
        for i, x in enumerate(xs):
            p, n = s.spot(x, .9, sd, .0008)
            if i in (1, 2): s.disc("metal", p, n, .0032, SILVER, .0018)
            else:
                q, n = s.spot(x, .85, sd, .0014); a = np.array([1., 0, 0]); a -= n * (a @ n); a /= np.linalg.norm(a); b = np.cross(n, a); b *= -1 if b[1] < 0 else 1; s.box("metal", q, (a, b, n), (.0075, .011, .0014), SILVER); s.disc("metal", q - b * .002 + n * .0008, n, .0018, (.6, .61, .62), .0004)
                s.tube("metal", [q + b * (.004 + .0045 * math.sin(t)) + a * .0045 * math.cos(t) + n * (.002 + .0015 * math.sin(t)) for t in np.linspace(-.3, math.pi + .3, 9)], .0008, SILVER, 5)
    s.lace(xs, .95, .0015, (.04, .04, .045), bow=.72, over=.0042)
    for i in range(17): t = i / 16; y = s.foot(0) + .008 + t * .056; p = s.skin(np.array(1e-6), np.array((y - s.foot(0)) / .066)); s.box("metal", p - [.0006, 0, 0], np.eye(3), (.0014, .0018, .0034), SILVER)
    p = s.skin(np.array(1e-6), np.array(.97)); s.box("metal", p - [.0022, 0, 0], np.eye(3), (.003, .006, .006), SILVER); s.box("metal", p - [.0042, .0125, 0], np.eye(3), (.0014, .019, .0048), SILVER)
    return s

def trainer():
    """black leather German army trainers, thin ribbed soles, cord laces through a silver bead"""
    s = Shoe("trainer", .285, outline(.285, .96, "slim"), [(.004, 0), (.0055, .009), (.012, .018), (.035, .0255), (.065, .027), (.09, .021), (.105, .0125), (.118, .0075), (.172, .006), (.181, 0), (.182, 0)],
             [(.004, .062), (.02, .055), (.055, .044), (.085, .05), (.108, .064), (.14, .058), (.181, .046), (.21, .04), (.24, .034)], [(0, .024), (.1, .021), (.2, .017), (.285, .026)], .24, [(0, 2.1), (.12, 1.9), (.18, 2), (.24, 2.2)], .0035, .004)
    s.canvas((.055, .053, .057), .5)
    s.panel(*s.inside([(-.03, -.03), (.052, -.03), (.047, .03), (.034, .055), (.018, .075), (-.03, .083)]), raise_=.001)
    s.panel(*s.inside(spline([(.4, -.03), (.166, -.03), (.176, .02), (.2, .038), (.232, .05), (.4, .05)], 8, True)), raise_=.001, rough=.55) # the toe guard
    s.panel(*s.inside(spline([(.166, -.0145), (.19, -.0125), (.206, -.0085), (.262, -.0075), (.262, .0075), (.206, .0085), (.19, .0125), (.166, .0145), (.1, .0145), (.1, -.0145)], 4, True), s.t), raise_=.0009) # and the T over it
    for x in (.112, .12, .128): d, a = s.near(spline([(x + .012, -.005), (x + .004, .04), (x, .1)], 6)); s.sew(d, a)
    d, a = s.near(spline([(.17, .02), (.156, .045), (.16, .075), (.17, .1)], 6)); s.sew(d, a); s.h += .0006 * step(s.X, .158, .16)
    s.sew(((1 - s.k) * .06 - .009) * (s.X < .1) + 9 * (s.X >= .1), s.X)
    s.h += .0012 * np.exp(-(((1 - s.k) * .06 - .004) / .004) ** 2) * (s.X < .11); s.save(.000018)
    g = spring(1.5, .2); c = (.05, .049, .052); rib = lambda a, b: (lambda u: np.where(np.arange(len(u)) % 2, a, b))
    s.band([s.ring(lambda x: g(x), .001), s.ring(lambda x: g(x) + .002, .0038), s.ring(lambda x: g(x) + .0025, 0)], c, cap=[(0, False)])
    s.band([s.ring(lambda x: g(x) + .002, rib(.004, .0028), 300), s.ring(lambda x: g(x) + (s.foot(x) - g(x)) * .5, rib(.0042, .003), 300)], c, flat=False)
    s.band([s.ring(lambda x: g(x) + (s.foot(x) - g(x)) * .49, .001), s.ring(lambda x: g(x) + (s.foot(x) - g(x)) * .5, .0038), s.ring(lambda x: s.foot(x) - .001, .0032), s.ring(lambda x: s.foot(x) + .003, .0026), s.ring(lambda x: s.foot(x) + .0035, -.0025)], (.058, .057, .06))
    s.upper(roll=.0032, rollc=(.055, .053, .057)); s.tongue(.1, .19, .015, .006, (.06, .058, .062))
    xs = [.17, .158, .146, .134, .114]
    for sd in (1, -1): p, n = s.spot(.114, .88, sd, .0008); s.disc("metal", p, n, .003, (.12, .12, .13), .0017)
    s.lace(xs, .965, .0014, (.035, .035, .04), bow=1.05, over=.003)
    x = .117; s.tube("metal", [(x, s.foot(x) + s.top(x) + .0085, z) for z in np.linspace(-.008, .008, 5)], .0036, SILVER, 8)
    return s

def loafer():
    """black square-toed loafers, a raised seam round the vamp, a stepped sole"""
    s = Shoe("loafer", .29, outline(.29, 1.03, "square"), [(.004, 0), (.0055, .0095), (.012, .0195), (.035, .0275), (.07, .0305), (.095, .0305), (.115, .028), (.128, .021), (.136, .011), (.14, 0), (.141, 0)],
             [(.004, .056), (.02, .05), (.06, .037), (.1, .039), (.136, .052), (.165, .045), (.2, .034), (.23, .028), (.252, .024)], [(0, .036), (.1, .032), (.2, .029), (.29, .034)], .252, [(0, 2.2), (.13, 2.3), (.18, 2.7), (.252, 3.2)], .003, .004)
    s.canvas((.04, .042, .05), .24)
    apron = spline([(.13, .034), (.165, .0325), (.2, .034), (.235, .0325), (.262, .0275), (.27, .018), (.2715, 0), (.2705, -.014), (.262, -.0235), (.235, -.0285), (.2, -.0305), (.165, -.0275), (.13, -.029)], 8); on = s.X > .128
    d, a = s.near(apron, s.t); d = np.where(on, d, 9); s.h += .0021 * np.exp(-(d / .0021) ** 2); s.h -= .0008 * np.exp(-((d - .0042) / .0012) ** 2); s.h += .0005 * np.exp(-((d - .0024) / .001) ** 2) * (np.sin(a / .0042 * 6.283) > 0)
    s.col *= 1 - .5 * np.exp(-((d - .0035) / .001) ** 2)[..., None]
    d, a = s.near(spline([(.118, .1), (.112, .06), (.12, .03), (.14, .0)], 8)); s.sew(d, a) # the seam down from the opening
    for x, w in ((.182, .004), (.194, .003), (.171, .003)): s.h -= .0011 * np.exp(-((s.X - x - .18 * np.abs(s.Z) - .0025 * np.sin(s.Z * 160 + x * 900)) / w) ** 2) * np.exp(-(s.Z / .022) ** 2) * (s.X > .14) # where it bends
    s.sew(np.where(s.X < .13, (1 - s.k) * .05 - .003, 9), s.X); s.panel(*s.inside([(-.03, -.03), (.03, -.03), (.024, .04), (.02, .115), (-.03, .115)]), raise_=.0006); s.save(0)
    g = spring(1.0, .2); c = (.036, .036, .041); arch = lambda x: .012 * step(x, .082, .086) * (1 - step(x, .13, .17))
    s.band([s.ring(lambda x: g(x) + arch(x), .0055), s.ring(lambda x: g(x) + .0145, .006)], c, cap=[(0, False)])
    s.band([s.ring(lambda x: g(x) + .0145, .006), s.ring(lambda x: g(x) + .0155, .0042), s.ring(lambda x: g(x) + .017, .0042), s.ring(lambda x: g(x) + .018, .0085), s.ring(lambda x: s.foot(x) - .006, .0088), s.ring(lambda x: s.foot(x) - .005, .0078), s.ring(lambda x: s.foot(x) - .0045, .0045)], c)
    s.band([s.ring(lambda x: s.foot(x) - .0045, .0048), s.ring(lambda x: s.foot(x) - .001, .005), s.ring(lambda x: s.foot(x) + .0002, .004), s.ring(lambda x: s.foot(x) + .0004, -.001)], (.045, .045, .051))
    s.upper(lining=(.05, .05, .056), sock=(.045, .045, .05), roll=.0014, rollc=(.045, .046, .054))
    return s

ORDER = [trainer, derby, loafer] # from the window end of the shelf
if __name__ == "__main__":
    HALF, SHELF = .66, .121; allp = []
    for i, make in enumerate(ORDER):
        s = make(); print(s.name, sum(len(p[2]) for p in s.parts), "triangles a shoe")
        for sd in (1, -1):
            yaw = -sd * (.05 + rng.random() * .05); ox = .02 + rng.random() * .015
            for part, v, f, n, c, uv in s.parts:
                m = np.array([1, 1, sd]); v, n = (v - [s.L / 2, 0, 0]) * m, n * m; f = f if sd > 0 else f[:, ::-1]; R = lambda p: np.stack([p[:, 0] * math.cos(yaw) + p[:, 2] * math.sin(yaw), p[:, 1], -p[:, 0] * math.sin(yaw) + p[:, 2] * math.cos(yaw)], 1)
                allp.append((s.name if part == "upper" else part, R(v) + [ox, SHELF, -HALF + .2 + i * (2 * HALF - .4) / (len(ORDER) - 1) + sd * .061], f, R(n), c, uv))
    tv, tf, o = [], [], 0
    for p in allp: tv.append(p[1]); tf.append(p[2] + o); o += len(p[1])
    tv = np.concatenate(tv); tf = np.concatenate(tf); q = len(tv)
    tree = BVHTree.FromPolygons([tuple(p) for p in tv] + [(-.2, SHELF - .012, -.7), (.2, SHELF - .012, -.7), (.2, SHELF - .012, .7), (-.2, SHELF - .012, .7)], [tuple(t) for t in tf] + [(q, q + 1, q + 2), (q, q + 2, q + 3)])
    dirs = rng.normal(size=(28, 3)); dirs /= np.linalg.norm(dirs, axis=1)[:, None]; REACH = .12
    blob, head, total = bytearray(), {}, 0
    def push(a):
        while len(blob) % 4: blob.append(0)
        p = len(blob); blob.extend(a.tobytes()); return p
    for k in dict.fromkeys(p[0] for p in allp):
        g = [p for p in allp if p[0] == k]; o = np.cumsum([0] + [len(p[1]) for p in g]); v, n, c, uv = (np.concatenate([p[j] for p in g]) for j in (1, 3, 4, 5)); f = np.concatenate([p[2] + a for p, a in zip(g, o)]); ao = np.ones(len(v))
        for i in range(len(v)):
            a = b = 0.; P0 = Vector(v[i] + n[i] * .0025)
            for d in dirs:
                cs = d @ n[i]
                if cs < 0: d, cs = -d, -cs
                h = tree.ray_cast(P0, Vector(d), REACH)[3]; b += cs; a += cs * (1 if h is None else h / REACH)
            ao[i] = a / b if b > 0 else .5
        P4 = np.zeros((len(v), 4), "<i2"); P4[:, :3] = np.round(v * 20000); P4[:, 3] = np.round((.25 + .75 * ao) * 32767); N4 = np.zeros((len(v), 4), "i1"); N4[:, :3] = np.round(n * 127); C4 = np.full((len(v), 4), 255, "u1"); C4[:, :3] = np.round(np.clip(c, 0, 1) * 255)
        assert len(v) < 65536; head[k] = dict(n=len(v), i=len(f) * 3, p=push(P4), nr=push(N4), uv=push(np.round(uv * 20000).astype("<i2")), c=push(C4), ix=push(f.astype("<u2"))); total += len(f)
    h = json.dumps(head, separators=(",", ":")).encode(); h += b" " * (-len(h) % 4); open(f"{out}/shoes.bin", "wb").write(np.uint32(len(h)).tobytes() + h + blob); print("triangles", total, "bytes", len(blob))
