"""Tailor the draped pieces (bands, collars, pockets, stitching, buttons, hangers), hang them side by
side, work out how much light reaches into the folds, and pack it all for the site.
    ~/.venvs/blender/bin/python dev/clothes/dress.py <drapedir> assets/clothes/rail.bin [--preview]"""
import sys, math, json, numpy as np, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pieces import PIECES, tube
src, dst = sys.argv[1], sys.argv[2]
NECK_Z = -0.105
KINDS = ["in", "seam", "neck", "cuff", "hem", "waist", "crotch"]

def normals(v, f):
    n = np.zeros_like(v); c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], c)
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]

def lighter(v, f, uv, c, n, ratio=0.3):
    """fewer triangles where the cloth is smooth; the edges, where pieces meet, stay exactly put"""
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); q, m = np.unique(e, axis=0, return_counts=True); rim = np.unique(q[m == 1])
    me = bpy.data.meshes.new("l"); me.from_pydata([tuple(p) for p in v], [], [tuple(t) for t in f]); o = bpy.data.objects.new("l", me); bpy.context.scene.collection.objects.link(o)
    g = o.vertex_groups.new(name="keep"); g.add([int(i) for i in rim], 1, "REPLACE")
    d = o.modifiers.new("d", "DECIMATE"); d.ratio = ratio; d.vertex_group = "keep"; d.vertex_group_factor = 1; d.invert_vertex_group = True; d.use_collapse_triangulate = True
    r = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); V = np.array([p.co[:] for p in r.vertices]); F = np.array([p.vertices[:] for p in r.polygons])
    gap = np.array([np.abs(V - p).max(1).min() for p in v[rim]]); assert (gap > 1e-4).sum() < 3, f"{(gap > 1e-4).sum()} of {len(rim)} edge points moved"
    tree = BVHTree.FromPolygons([tuple(p) for p in v], [tuple(t) for t in f]); W = np.zeros((len(V), 3)); T = np.zeros((len(V), 3), int)
    G = normals(V, F); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]
    for i, p in enumerate(V):
        # the nearest bit of the original facing the same way: a tight fold has another layer right behind it
        near = [q for q in tree.find_nearest_range(tuple(p), .008) if fn[q[2]] @ G[i] > .3] or [tree.find_nearest(tuple(p))]
        h, _, t, _ = min(near, key=lambda q: q[3]); T[i] = f[t]; a, b, cc = v[f[t]]; W[i] = np.linalg.lstsq(np.vstack([np.stack([a, b, cc], 1), [1, 1, 1]]), np.append(np.array(h), 1), rcond=None)[0]
    mix = lambda a: np.einsum("ij,ij...->i...", W, a[T]); N = mix(n); bpy.data.objects.remove(o)
    N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]; off = (N * G).sum(1) < .5; N[off] = G[off]
    return V, F, mix(uv), mix(c), N

class Garment:
    def __init__(s, name):
        s.name, s.P = name, PIECES[name]; d = np.load(f"{src}/{name}.npz")
        s.v, s.f, s.u, s.side, s.k = d["v"], d["f"], d["u"], d["side"], d["k"]; s.n = normals(s.v, s.f); s.parts = {}
        # which side each triangle is on, and a way to look points up by where they were on the flat pattern
        s.fs = np.array([1 if (s.k[t] != 1).any() and s.side[t[s.k[t] != 1]].max() == 1 else 0 for t in s.f])
        s.look = [BVHTree.FromPolygons([(*p, 0) for p in s.u], [tuple(t) for t in s.f[s.fs == q]]) for q in (0, 1)]; s.tri = [s.f[s.fs == q] for q in (0, 1)]
        s.body()
    def at(s, x, y, side=0, lift=0.0):
        p, _, i, _ = s.look[side].find_nearest((x, y, 0)); t = s.tri[side][i]; a, b, c = s.u[t]
        m = np.array([[a[0] - c[0], b[0] - c[0]], [a[1] - c[1], b[1] - c[1]]]); w = np.linalg.solve(m, np.array([p[0], p[1]]) - c); w = np.array([w[0], w[1], 1 - w.sum()])
        n = w @ s.n[t]; n /= np.linalg.norm(n); return w @ s.v[t] + n * lift, n
    def add(s, part, v, f, uv=None, shade=None, n=None):
        v = np.array(v, float); f = np.array(f, int); g = s.parts.setdefault(part, dict(v=[], f=[], uv=[], c=[], n=[], o=0))
        g["v"].append(v); g["f"].append(f + g["o"]); g["o"] += len(v); g["uv"].append(np.zeros((len(v), 2)) if uv is None else np.array(uv, float)); g["c"].append(np.ones(len(v)) if shade is None else np.array(shade, float)); g["n"].append(normals(v, f) if n is None else n)
    def strip(s, part, path, side, w, lift, thick=False, uv=None, shade=1.0, seg=1):
        """a ribbon along a line on the pattern, lying `lift` above the cloth; `thick` gives it an edge"""
        path = np.array(path, float); t = np.gradient(path, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; q = np.stack([-t[:, 1], t[:, 0]], 1)
        off = [(-.5, 0)] * bool(thick) + [(-.5 + i / seg, 1) for i in range(seg + 1)] + [(.5, 0)] * bool(thick)
        v, U, f, m = [], [], [], len(off)
        for p, qq in zip(path, q):
            for a, h in off: xy = p + qq * a * w; v.append(s.at(*xy, side, lift * h - (0 if h else 0.001))[0]); U.append(xy)
        for i in range(len(path) - 1):
            for j in range(m - 1): a = i * m + j; f += [(a, a + 1, a + m + 1), (a, a + m + 1, a + m)]
        v = np.array(v); f = np.array(f)
        if part == "thread": # a machine sews a steadier line than the mesh gives it
            g = v.reshape(len(path), m, 3)
            for _ in range(4): g[1:-1] = (g[:-2] + 2 * g[1:-1] + g[2:]) / 4
            v = g.reshape(-1, 3)
        n0 = normals(v, f); ref = s.at(*path[len(path) // 2], side)[1]
        if (n0[len(v) // 2 // m * m + m // 2] @ ref) < 0: f = f[:, ::-1]
        s.add(part, v, f, U, np.full(len(v), shade))
    def body(s):
        P, u = s.P, s.u; arm = np.zeros(len(u), int); rot = np.zeros((len(u), 2)); uv = u.copy(); shade = np.ones(len(u)); part = np.zeros(len(s.f), int)
        c = u[s.f].mean(1)
        if P["kind"] == "top":
            th = math.radians(P.get("angle", 62)); a = np.array([math.cos(th), -math.sin(th)]); S = np.array([P["sw"], -P.get("drop", .045)]); pit = np.array([P["chest"], S[1] - P["arm"]])
            def on_arm(p): d = pit - S; return (np.abs(p[:, 0]) - S[0]) * d[1] - (p[:, 1] - S[1]) * d[0] < 0
            armf = on_arm(c); rib = np.zeros(len(c), bool)
            if P.get("rib"):
                al = (np.abs(c[:, 0]) - S[0]) * a[0] + (c[:, 1] - S[1]) * a[1]; rib = np.where(armf, P["sleeve"] - al < P["rib"], P["len"] + c[:, 1] < P["rib"])
            s.arm_line = (S, pit)
            ax = np.where(armf, np.where(c[:, 0] > 0, 1, 2), 0); part = ax * 2 + rib
        else: ax = part
        if s.name.startswith("jeans"): # worn paler down the thigh, over the knee and the seat, dark along the seams
            x, y = np.abs(u[:, 0]), u[:, 1]; mid = 0.115
            wear = np.exp(-((x - mid) / .05) ** 2) * (np.exp(-((y + .42) / .2) ** 2) + .8 * np.exp(-((y + .62) / .1) ** 2)) * np.where(s.side == 0, 1, .55)
            fan = sum(np.exp(-(((y + .2 + .05 * i) - (x - .06) * .35) / .006) ** 2) * np.exp(-((x - .12) / .07) ** 2) for i in range(3)) * (s.side == 0)
            shade = np.clip(.72 + .26 * np.clip(wear, 0, 1) + .1 * fan, 0, 1); shade[s.k == 1] *= .9
        for q in np.unique(part):
            m = part == q; ids = np.unique(s.f[m]); re = -np.ones(len(u), int); re[ids] = np.arange(len(ids)); w = u[ids].copy()
            if q // 2: # the sleeve's grain runs down the arm
                sg = 1 if q // 2 == 1 else -1; d = np.array([a[0] * sg, a[1]]); w = np.stack([u[ids] @ np.array([-d[1], d[0]]), u[ids] @ d], 1)
            V, F, U, C, N = lighter(s.v[ids], re[s.f[m]], w, shade[ids], s.n[ids]); s.add("rib" if q % 2 else "cloth", V, F, U, C, N)
        s.edges()
    def loops(s):
        e = {}
        for t in s.f:
            for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): e[(a, b)] = 1
        nx = {a: b for (a, b) in e if (b, a) not in e}; out = []
        while nx:
            a, _ = next(iter(nx.items())); L = [a]
            while L[-1] in nx: L.append(nx.pop(L[-1]))
            out.append(L[:-1] if L[-1] == L[0] else L)
        return out
    def edges(s):
        """every open edge is turned under, so the cloth has a thickness; the neck's loop is kept for its band"""
        th = {"knit": .0035, "coat": .0045, "jack": .003, "jean": .002}.get(s.name[:4], .0014); s.rings = {}
        for L in (q for q in s.loops() if len(q) > 11):
            kk = [KINDS[i] for i in s.k[L]]; kind = max(set(kk) - {"seam"} or {"seam"}, key=kk.count); s.rings.setdefault(kind, []).append(L)
            V, N = s.v[L], s.n[L]; m = len(L); along = np.roll(V, -1, 0) - np.roll(V, 1, 0); along /= np.linalg.norm(along, axis=1)[:, None]; inn = np.cross(N, along)
            rows = [V, V - N * th - inn * th * .3, V - N * (th + .004) + inn * (.005 if s.name == "coat" else .016)]; f = []
            for r in range(2):
                for i in range(m): a, b = r * m + i, r * m + (i + 1) % m; f += [(a, b + m, b), (a, a + m, b + m)]
            U = np.concatenate([s.u[L]] * 3); s.add("rib" if s.P.get("rib") and kind in ("cuff", "hem") else "cloth", np.concatenate(rows), f, U, np.repeat([.95, .8, .75 if s.name == "coat" else .4], m))
    def ring(s, part, prof, closed=True, gap=0.0, tip=0.0):
        """something standing on the neckline. prof: (out, up) pairs from the edge of the cloth"""
        L = s.rings["neck"][0]; V = s.v[L]; c = V.mean(0); m = len(L)
        if not closed: # start and end at the middle of the front
            i0 = int(np.argmin(np.where(s.side[L] == 0, np.abs(s.u[L][:, 0]), 9))); L = L[i0:] + L[:i0 + 1]; V = s.v[L]; m = len(L)
        for _ in range(3): V = V.copy(); V[1:-1] = (V[:-2] + 2 * V[1:-1] + V[2:]) / 4
        r = V - c; r[:, 2] = 0; r /= np.linalg.norm(r, axis=1)[:, None]; d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(V, axis=0), axis=1))]); T = d / d[-1]
        rows = []
        for i, (o, up) in enumerate(prof):
            k = max(0, i - 2) / max(1, len(prof) - 3); pt = np.ones(m) + tip * k * (np.exp(-(T / .1) ** 2) + np.exp(-((1 - T) / .1) ** 2)); lie = np.ones(m) if closed or i < 4 else .42 + .58 * r[:, 0] ** 2; q = T + (0 if closed else .06) * k * (1 - 2 * T); at = lambda a: np.stack([np.interp(q, T, a[:, c]) for c in range(3)], 1); R = at(V) + at(r) * (o * lie)[:, None] + np.array([0, 0, 1]) * (up * pt if up < 0 else np.full(m, up))[:, None]
            rows.append(R)
        v = np.concatenate(rows); f = []; n = m if closed else m - 1
        for j in range(len(rows) - 1):
            for i in range(n): a, b = j * m + i, j * m + (i + 1) % m; f += [(a, b, b + m), (a, b + m, a + m)]
        f = np.array(f); lens = np.concatenate([[0], np.cumsum([math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(prof, prof[1:])])]); U = np.stack([np.tile(d, len(rows)), np.repeat(lens, m)], 1)
        nn = normals(v, f); 
        if (nn[: m] * r).sum() < 0: f = f[:, ::-1]
        return v, f, U
    def neckband(s, part, w, t):
        s.add(part, *s.ring(part, [(0.001, -.003), (t, w * .3), (t * .7, w * .75), (0, w), (-t * .7, w * .8), (-t, 0), (-t, -.012)])[:3])
    def collar(s, part, stand, fall, t):
        v, f, U = s.ring(part, [(.001, -.004), (-.002, stand * .6), (.001, stand), (.008, stand + .003), (.017, stand * .75), (.026 + fall * .25, stand - fall * .55), (.03 + fall * .5, stand - fall), (.028 + fall * .5, stand - fall - t), (.02 + fall * .3, stand - fall * .6 - t)], closed=False, tip=.22)
        # it rests on the shoulders, never through them
        tree = BVHTree.FromPolygons([tuple(p) for p in s.v], [tuple(q) for q in s.f])
        for i, p in enumerate(v):
            if i < 4 * (len(v) // 9): continue
            hit = tree.ray_cast(Vector((p[0], p[1], p[2] + .12)), Vector((0, 0, -1)), .2)[0]
            if hit is not None and p[2] < hit[2] + .004: v[i][2] = hit[2] + .004 + .002 * (i // (len(v) // 9) == 6)
        s.add(part, v, f, U)
    def button(s, x, y, side=0, r=.0075, part="button", lift=.004):
        p, n = s.at(x, y, side, lift); a = np.cross(n, [0, 0, 1]); a /= np.linalg.norm(a); b = np.cross(n, a); v, f = [], []; prof = [(1, 0), (1, .28), (.86, .42), (.7, .3), (0, .3)]
        for q, h in prof:
            for i in range(14): g = i / 14 * 2 * math.pi; v.append(p + (a * math.cos(g) + b * math.sin(g)) * r * q + n * h * r)
        for j in range(len(prof) - 1):
            for i in range(14): c, d = j * 14 + i, j * 14 + (i + 1) % 14; f += [(c, d, d + 14), (c, d + 14, c + 14)]
        f = np.array(f)
        if normals(np.array(v), f)[-1] @ n < 0: f = f[:, ::-1]
        s.add(part, v, f)
    def solid(s, part, v, f):
        tri = [(q[0], q[i], q[i + 1]) for q in f for i in range(1, len(q) - 1)]; s.add(part, v, tri)

ln = lambda a, b, n=24: np.linspace(a, b, max(4, round(n * .6)))
def tailor(g):
    P, nm = g.P, g.name; top = P["kind"] == "top"
    if top:
        S, pit = g.arm_line
        for sd in (0, 1):
            for sg in (1, -1): # where the sleeve is set in
                t = np.linspace(.09, .95, 26)[:, None]; L = (S * (1 - t) + pit * t) * [sg, 1] - np.stack([np.sin(t[:, 0] * math.pi) * .012 * sg, 0 * t[:, 0]], 1); g.strip("cloth", L, sd, .009, .0016, thick=True, shade=.93, seg=2)
        if not P.get("rib") and nm != "coat": # (a coat's hem is sewn blind)
            for sd in (0, 1): g.strip("tone", ln((-P["hem"] + .004, -P["len"] + .024), (P["hem"] - .004, -P["len"] + .024), 40), sd, .0016, .0008)
        if nm in ("knit-black", "knit-navy", "knit-grey"): g.neckband("rib", .024, .0045)
        elif nm in ("tee-white", "tee-long"): g.neckband("rib", .019, .002)
        elif nm == "henley":
            g.neckband("rib", .015, .002); y0 = -P["dip"]; g.strip("cloth", ln((0, y0 - .002), (0, y0 - .15)), 0, .03, .002, thick=True, seg=3)
            for x in (-.0125, .0125): g.strip("tone", ln((x, y0 - .004), (x, y0 - .146)), 0, .0014, .0032)
            for i in range(3): g.button(0, y0 - .022 - i * .05, r=.0062, lift=.002)
        elif nm == "jacket":
            g.collar("cloth", .028, .046, .003); y0 = -P["dip"]
            g.strip("cloth", ln((.012, y0), (.012, -P["len"] + .004), 40), 0, .05, .003, thick=True, seg=4); g.strip("metal", ln((-.0165, y0), (-.0165, -P["len"] + .004), 44), 0, .009, .0036, thick=True)
            for x in (-.008, .034): g.strip("tone", ln((x, y0 - .01), (x, -P["len"] + .01), 40), 0, .0016, .0042)
            for sg in (1, -1): # slanted welt pockets, and a seam across the chest
                g.strip("cloth", ln((sg * .13, -.36), (sg * .19, -.47), 12), 0, .018, .0032, thick=True, seg=2); g.strip("cloth", ln((sg * .045, -.2), (sg * .255, -.2), 22), 0, .008, .0018, thick=True, shade=.92, seg=2)
            g.strip("cloth", ln((-.25, -.17), (.25, -.17), 40), 1, .008, .0018, thick=True, shade=.92, seg=2)
        elif nm == "coat":
            g.collar("cloth", .036, .085, .005); y0 = -P["dip"]
            g.strip("cloth", ln((.018, y0), (.018, -P["len"] + .004), 60), 0, .06, .0035, thick=True, seg=4)
            for i in range(4): g.button(.018, y0 - .06 - i * .13, r=.0125, lift=.0035)
            for sg in (1, -1): g.strip("cloth", ln((sg * .15, -.52), (sg * .185, -.68), 14), 0, .036, .004, thick=True, seg=3)
            for sg in (1, -1): g.strip("cloth", ln((sg * .33, -.57), (sg * .43, -.52), 10), 0, .02, .003, thick=True, seg=2)
        hl = P.get("hang", .205) - .012; d = P.get("drop", .045); xs = np.linspace(-hl, hl, 41)
        zs = [NECK_Z - .015 - (d + .012) * (max(0, abs(x) - .05) / (hl - .038)) ** 1.15 + .034 * math.exp(-(x / .042) ** 2) for x in xs]
        g.solid("wood", *tube([(x, 0, z) for x, z in zip(xs, zs)], [.0055 + .006 * min(1, abs(x) / hl) ** 1.5 for x in xs], .0055, 10)); peak = zs[20]
    else:
        W = P["waist"]; jean = nm.startswith("jeans"); thr = "thread" if jean else "tone"
        for sd in (0, 1):
            g.strip("cloth", ln((-W + .001, -.019), (W - .001, -.019), 44), sd, .037, .0022, thick=True, seg=3) # waistband
            if jean:
                for y in (-.0045, -.0335): g.strip(thr, ln((-W + .004, y), (W - .004, y), 44), sd, .0018, .003)
            for x in ((-.1, .1) if sd == 0 else (-.13, 0, .13)): g.strip("cloth", ln((x, .003), (x, -.045), 6), sd, .012, .006, thick=True) # belt loops
        ys = np.linspace(-.05, -P["len"] + .02, 90)
        def edge(y): # the outer seam's x at a height
            q = P["rise"]; k = -q - (P["len"] - q) * .45; hy = -q * .62; ok, oa = .004 + P["knee"], .016 + P["ankle"]
            return np.interp(-y, [0, -hy, -k, P["len"]], [W, P["hip"], ok, oa]) 
        if jean:
            for sg in (1, -1):
                for sd in (0, 1):
                    g.strip(thr, [(sg * (edge(y) - .016), y) for y in ys], sd, .0018, .0016)
                    for y in (.018, .012): g.strip(thr, ln((sg * .02, -P["len"] + y), (sg * (P["ankle"] + .01), -P["len"] + y), 20), sd, .0017, .0009)
                t = np.linspace(0, math.pi / 2, 18) # the front pocket's curve
                for k in (0, .006): g.strip(thr, [(sg * (.105 + (W + .028 - .105) * math.sin(a) ** 1.3), -.04 - (.085 + k) * (1 - math.cos(a)) - k) for a in t], 0, .0018, .0012)
                x0, x1, y0, y1 = .045, .185, -.115, -.27; m = (x0 + x1) / 2 # back pocket: a patch, sewn round
                for i in range(12): g.strip("cloth", ln((sg * (x0 + (i + .5) / 12 * (x1 - x0)), y0), (sg * (x0 + (i + .5) / 12 * (x1 - x0)), y1 + .02 * abs((i + .5) / 6 - 1)), 14), 1, (x1 - x0) / 12 + .0004, .0022, thick=i in (0, 11), shade=.86)
                g.strip(thr, np.concatenate([ln((sg * x0, y0), (sg * x0, y1 + .02), 16), ln((sg * x0, y1 + .02), (sg * m, y1), 8)[1:], ln((sg * m, y1), (sg * x1, y1 + .02), 8)[1:], ln((sg * x1, y1 + .02), (sg * x1, y0), 16)[1:]]), 1, .0018, .003)
                g.strip(thr, ln((0, -.1), (sg * (W + .03), -.062), 20), 1, .0018, .001) # the yoke
            fly = np.concatenate([ln((.034, -.04), (.034, -.15), 14), [(.034 * math.cos(a), -.15 - .034 * math.sin(a)) for a in np.linspace(.15, 1.45, 8)]]); g.strip(thr, fly, 0, .0018, .001); g.button(.004, -.019, part="metal", r=.0085, lift=.002)
        else:
            for sg in (1, -1):
                for x in (.085, .118): g.strip("cloth", ln((sg * x, -.038), (sg * (x + .003), -.13), 12), 0, .007, .0028, thick=True, shade=.9) # pleats
                g.strip("tone", ln((sg * (W - .035), -.04), (sg * (W + .012), -.2), 18), 0, .0016, .001)
                for sd in (0, 1): g.strip("cloth", [(sg * .112, y) for y in np.linspace(-.14, -P["len"] + .004, 70)], sd, .004, .0024, shade=1) # the pressed crease
            g.strip("tone", ln((.03, -.04), (.03, -.17), 16), 0, .0016, .001); g.button(.004, -.019, r=.007, lift=.002)
        bar = [(x, 0, -.08) for x in np.linspace(-.19, .19, 21)]; g.solid("wood", *tube(bar[::4], .008, .0095)); peak = -.072
        for sg in (1, -1): # clips
            for y in (-1, 1): x = sg * P["clip"]; z0, z1 = -.072, -.137; w = .013; o = y * .0155; v = [(x + a * w, o * (1 if c > 0 else .95) + b * .0012, z) for z, c in ((z0, 1), (z1, 0)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; g.solid("metal", v, [(0, 1, 2, 3)[::-1], (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    # the hook, over the rail
    R = .019; hook = [(R * math.sin(a), 0, -.0045 + R * math.cos(a)) for a in np.linspace(-1.9, math.pi, 26)]; hook = hook[:-1] + [(.004, 0, -.026), (0, 0, -.034), (0, 0, peak)]
    g.solid("metal", *tube(hook, .0018, .0018, 5))

G = [Garment(n) for n in PIECES]
for g in G: tailor(g)
# ---- side by side on the rail, fronts turned a little to the room
rng = np.random.default_rng(5); LENGTH = 1.32
need = [.058 if g.P["kind"] == "legs" else {"jacket": .13, "coat": .125}.get(g.name, .094) for g in G]; room = (LENGTH - .17 - sum(need)) / (len(G) - 1); z = -LENGTH / 2 + .085
for g, w in zip(G, need): g.z = z + w / 2; z += w + room; g.turn = .34 + (rng.random() - .5) * .08
def place(g, v): # to the site's axes: x across, y up, z toward the door
    p = np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1); c, s = math.cos(g.turn), math.sin(g.turn); return np.stack([p[:, 0] * c + p[:, 2] * s, p[:, 1], -p[:, 0] * s + p[:, 2] * c + g.z], 1)
allv, allf, o = [], [], 0
for g in G: allv += [tuple(p) for p in place(g, g.v)]; allf += [tuple(t + o) for t in g.f]; o += len(g.v)
tree = BVHTree.FromPolygons(allv, allf); dirs = rng.normal(size=(40, 3)); dirs /= np.linalg.norm(dirs, axis=1)[:, None]
blob, head, tris, REACH = bytearray(), [], 0, .3
def push(a): 
    while len(blob) % 4: blob.append(0)
    p = len(blob); blob.extend(a.tobytes()); return p
for g in G:
    parts = {}
    for k, q in g.parts.items():
        v, f, uv, c, n = np.concatenate(q["v"]), np.concatenate(q["f"]), np.concatenate(q["uv"]), np.concatenate(q["c"]), np.concatenate(q["n"])
        w, wn = place(g, v), place(g, v + n) - place(g, v); ao = np.ones(len(v)); step = 1
        for i in range(len(v)):
            N = wn[i]; s = t = 0.0; P0 = Vector(w[i] + N * .006)
            for d in dirs:
                cs = d @ N
                if cs < 0: d, cs = -d, -cs
                h = tree.ray_cast(P0, Vector(d), REACH)[3]; t += cs; s += cs * (1 if h is None else h / REACH * .9)
            ao[i] = s / t
        # even it out along the cloth
        E = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
        for _ in range(2): a, m = ao.copy(), np.ones(len(v)); np.add.at(a, E[:, 0], ao[E[:, 1]]); np.add.at(m, E[:, 0], 1); np.add.at(a, E[:, 1], ao[E[:, 0]]); np.add.at(m, E[:, 1], 1); ao = a / m
        p = np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1); nn = np.stack([n[:, 0], n[:, 2], -n[:, 1]], 1); q["ao"] = ao
        assert np.abs(p).max() < 1.6 and np.abs(uv).max() < 1.6 and len(v) < 65536, (g.name, k, np.abs(p).max(), len(v))
        P4 = np.zeros((len(v), 4), "<i2"); P4[:, :3] = np.round(p * 20000); P4[:, 3] = np.round(np.clip(c * (.16 + .84 * ao ** 1.3), 0, 1) * 32767)
        N4 = np.zeros((len(v), 4), "i1"); N4[:, :3] = np.round(nn * 127)
        parts[k] = dict(n=len(v), i=len(f) * 3, p=push(P4), nr=push(N4), uv=push(np.round(uv * 20000).astype("<i2")), ix=push(f.astype("<u2"))); tris += len(f)
    head.append(dict(name=g.name, z=round(g.z, 4), turn=round(g.turn, 4), parts=parts))
h = json.dumps(head, separators=(",", ":")).encode(); h += b" " * (-len(h) % 4)
open(dst, "wb").write(np.uint32(len(h)).tobytes() + h + blob); print("triangles", tris, "bytes", len(blob) + len(h))
if "--preview" in sys.argv:
    from preview import shoot
    ms = []
    for g in G:
        for k, q in g.parts.items(): m = bpy.data.meshes.new(k); w = place(g, np.concatenate(q["v"])); m.from_pydata([(-p[2], p[0], p[1]) for p in w], [], [tuple(t) for t in np.concatenate(q["f"])]); ms.append(m)
    shoot(ms, src + "/rail.png", cam=((.1, 2.0, -.2), (0, 0, -.5)), res=(1300, 1000), lens=42)
