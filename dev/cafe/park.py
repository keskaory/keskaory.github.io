"""The little park across from the coffee shop, as the window sees it: lawn, path, bench, hedge, trees with roots, a house behind.

Only the picture through the window builds this (cafe.py --only garden). The light in the room still comes through
the plainer trees in cafe.py, so the shadows on the table stay where they are.
"""
import math, random
import bpy, numpy as np
from mathutils import Vector

G = -.13  # the ground
def build(K):
    mat, box, tube, mesh, put, leafmat, lin, layer = (K[k] for k in "mat box tube mesh put leafmat lin layer".split())
    rng = np.random.default_rng(41); R = random.Random(41); layer("garden")
    bark = mat("park bark", "#43372c", .95, scan="concrete", size=.22, bump=1.0, stretch=(1, 1, .3)); soil = mat("soil", "#4b3a2a", 1, scan="concrete", size=.5, bump=1.0)
    oak = [leafmat("oak a", "#66753f", "#a3ab5c"), leafmat("oak b", "#55683d", "#8c9c50"), leafmat("oak c", "#7b8446", "#bcb968")]
    box_ = [leafmat("box a", "#3f5534", "#5f7a42"), leafmat("box b", "#4e6439", "#7a9150")]; far = [leafmat("far a", "#6f8258", "#93a368"), leafmat("far b", "#5f7650", "#83975f")]
    dry = mat("fallen leaf", "#9a7138", .8)

    def faces(name, v, per, m):  # many small flat faces at once: v is (n * per, 3)
        n = len(v) // per; d = bpy.data.meshes.new(name); d.vertices.add(n * per); d.vertices.foreach_set("co", np.asarray(v, np.float32).ravel()); d.loops.add(n * per); d.loops.foreach_set("vertex_index", np.arange(n * per)); d.polygons.add(n); d.polygons.foreach_set("loop_start", np.arange(0, n * per, per)); d.update(calc_edges=True); put(bpy.data.objects.new(name, d), m)
    def leaves(points, spread, per, size, mats):
        c = np.repeat(np.asarray(points, float), per, 0); c = c + rng.normal(0, 1, c.shape) * spread * (1, 1, .75); pick = rng.integers(0, len(mats), len(c))
        for i, m in enumerate(mats):
            q = c[pick == i]; n = len(q); u = rng.normal(size=(n, 3)); u /= np.linalg.norm(u, axis=1)[:, None]; w = np.cross(u, rng.normal(size=(n, 3)) + (0, 0, 1.5)); w /= np.linalg.norm(w, axis=1)[:, None]; k = size * rng.uniform(.6, 1.25, (n, 1))
            faces("leaves", np.stack([q - u * k, q - u * k * .3 + w * k * .4, q + u * k * .35 + w * k * .36, q + u * k, q + u * k * .35 - w * k * .36, q - u * k * .3 - w * k * .4], 1).reshape(-1, 3), 6, m)

    # ------------------------------------------------ trees: the same ones as in cafe.py, grown from the same seeds
    feet = []
    def trunk(pts, rad, seed):  # ridged bark, widening into its roots where it meets the ground
        r = random.Random(seed); n, m = 200, 200; P = np.array(pts); s = np.linspace(0, 1, len(P)); t = np.linspace(0, 1, m) ** 1.5; C = np.stack([np.interp(t, s, P[:, i]) for i in range(3)], 1)
        for _ in range(12): C[1:-1] = (C[:-2] + 2 * C[1:-1] + C[2:]) / 4
        a = np.arange(n) / n * math.tau; lobes = [r.uniform(-.25, .25) + i * math.tau / 5 for i in range(5)]; big = [r.uniform(.6, 1.2) for _ in lobes]; ph = [r.uniform(0, 6.28) for _ in range(6)]; v = []
        lobe = sum(b * np.exp(-(((a - l + math.pi) % math.tau - math.pi) / .34) ** 2) for l, b in zip(lobes, big))
        for i, c in enumerate(C):
            up = max(0, c[2] - G); fl = math.exp(-up / .13); w = up * 5
            ridge = .10 * np.abs(np.sin(a * 9 + ph[0] + .7 * math.sin(w + ph[1]))) + .07 * np.abs(np.sin(a * 17 + ph[2] + .9 * math.sin(w * 1.7 + ph[3]))) + .02 * np.sin(a * 5 + w * .6 + ph[4])
            q = rad * (1 - .34 * t[i]) * (1 + ridge + fl * (.45 + 1.0 * lobe)); v += list(zip(c[0] + q * np.cos(a), c[1] + q * np.sin(a), np.full(n, c[2])))
        mesh("trunk", v, [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(m - 1) for k in range(n)], bark, True)
        x, y = float(np.interp(G, C[:, 2], C[:, 0])), float(np.interp(G, C[:, 2], C[:, 1])); feet.append((x, y, rad))
        for l, b in zip(lobes, big):  # roots, running out along the ground and under it
            bend = r.uniform(-.35, .35); at = lambda d, z: (x + rad * d * math.cos(l + bend * d / 5), y + rad * d * math.sin(l + bend * d / 5), G + z)
            tube([at(.7, rad * .9), at(1.6, rad * .38), at(2.6, rad * .1), at(3.7, rad * .02), at(4.8 * b + .6, -rad * .35)], rad * .34, bark, radii=[1.2, 1, .75, .55, .3], res=5)
        e = np.arange(48) / 48 * math.tau; rr = rad * (4.6 + .5 * np.sin(e * 3 + ph[0]) + .35 * np.sin(e * 7 + ph[1]))  # bare earth round the foot
        mesh("earth", [(x, y, G + .03)] + [(x + q * .55 * math.cos(b), y + q * .55 * math.sin(b), G + .022) for q, b in zip(rr, e)] + [(x + q * math.cos(b), y + q * math.sin(b), G - .004) for q, b in zip(rr, e)], [(0, 1 + k, 1 + (k + 1) % 48) for k in range(48)] + [(1 + k, 49 + k, 49 + (k + 1) % 48, 1 + (k + 1) % 48) for k in range(48)], soil, True)
    def tree(x, y, h, seed, mats, per, size=.05):
        r = random.Random(seed); tips = []
        def grow(p, d, l, rad, depth):
            pts = [p]; q = Vector(p); d = Vector(d).normalized()
            for _ in range(4): d = (d + Vector((r.gauss(0, .13), r.gauss(0, .13), .05))).normalized(); q = q + d * l / 4; pts.append(tuple(q))
            trunk(pts, rad, seed) if not depth else tube(pts, rad, bark, radii=[1, .92, .84, .76, .66], res=3)
            if depth >= 2: tips.extend(pts[1:])
            if depth < 4:
                for i in range(3 if depth else 4): a = r.uniform(0, 6.28); s = r.uniform(.55, 1.0); nd = (d + Vector((math.cos(a) * s, math.sin(a) * s, r.uniform(-.1, .35)))).normalized(); grow(pts[-1 if i else -2], nd, l * r.uniform(.6, .8), rad * .58, depth + 1)
        grow((x, y, -.3), (r.gauss(0, .07), r.gauss(0, .07), 1), h * .24, h * .019, 0); leaves(tips, .28, per, size, mats)
    tree(-2.5, 5.6, 6.5, 3, oak, 46); tree(1.9, 7.2, 7.5, 11, oak[:2], 46); tree(-.5, 10.5, 9, 21, oak, 34, .055); tree(4.6, 10, 8, 31, oak[:2], 20)
    for x, y, h, s in [(-9.5, 13, 8, 5), (-6.6, 20.5, 10, 8), (2.8, 15, 8.5, 9), (-1.5, 21, 10, 13), (-12.5, 17, 9, 14)]: tree(x, y, h, s, far, 16, .09)

    # ------------------------------------------------ the path, and the lawn either side of it
    way = np.array([(3.4, 3.2), (1.9, 4.7), (.3, 6.0), (-1.4, 6.95), (-3.6, 7.5), (-6.4, 7.8), (-10, 7.9)]); s = np.linspace(0, 1, len(way)); t = np.linspace(0, 1, 160); W = np.stack([np.interp(t, s, way[:, i]) for i in (0, 1)], 1)
    for _ in range(60): W[1:-1] = (W[:-2] + 2 * W[1:-1] + W[2:]) / 4
    T = np.gradient(W, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.stack([-T[:, 1], T[:, 0]], 1); half = .52
    prof = [(-half, .0), (-half * .5, .014), (0, .02), (half * .5, .014), (half, .0)]
    mesh("path", [(*(W[i] + N[i] * o), G + .004 + z) for i in range(160) for o, z in prof], [(i * 5 + k, i * 5 + k + 1, i * 5 + k + 6, i * 5 + k + 5) for i in range(159) for k in range(4)], mat("gravel", "#7f715c", .95, scan="concrete", size=.45, bump=1.0), True)
    brick = mat("edging", "#7d5140", .9, scan="concrete", size=.3, bump=.8); D = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(W, axis=0), axis=1))])
    for side in (-1, 1):
        for d in np.arange(0, D[-1], .215):  # bricks laid end to end
            c = np.array([np.interp(d, D, W[:, i]) for i in (0, 1)]); tt = np.array([np.interp(d, D, T[:, i]) for i in (0, 1)]); q = c + np.array([-tt[1], tt[0]]) * side * (half + .045)
            b = box(-.102, .102, -.045, .045, -.05, .028 + R.uniform(-.004, .004), brick, .006); b.location = (*q, G); b.rotation_euler = (R.gauss(0, .012), R.gauss(0, .012), math.atan2(tt[1], tt[0]) + R.gauss(0, .015))
    n = 5000; i = rng.integers(0, 160, n); o = rng.uniform(-half, half, n); q = W[i] + N[i] * o[:, None] + rng.normal(0, .02, (n, 2)); z = np.full(n, G + .022); k = rng.uniform(.004, .011, n)[:, None]
    p = np.column_stack([q, z]); faces("grit", np.stack([p + k * (1, 0, 0), p + k * (0, 1, .3), p + k * (-1, 0, 0), p + k * (0, -1, .3)], 1).reshape(-1, 3), 4, mat("grit", "#a3957c", .9))
    def onlawn(p, edge=.0):
        d = np.full(len(p), 9.0)
        for a in range(0, 160, 2): d = np.minimum(d, np.hypot(p[:, 0] - W[a, 0], p[:, 1] - W[a, 1]))
        ok = d > half + .07 + edge
        for x, y, r in feet: ok &= np.hypot(p[:, 0] - x, p[:, 1] - y) > r * rng.uniform(2.4, 5.2, len(p))
        return ok
    blade = [leafmat("grass a", "#56663a", "#83944e"), leafmat("grass b", "#475834", "#6f8145"), leafmat("grass c", "#767a45", "#a3a25e")]
    for y0, y1, each, tall in [(3.7, 6.2, 5200, .05), (6.2, 9.3, 3000, .055)]:
        xa, xb = .14 - .62 * (y1 + 3.3), .14 + .25 * (y1 + 3.3); n = int((xb - xa) * (y1 - y0) * each); p = np.column_stack([rng.uniform(xa, xb, n), rng.uniform(y0, y1, n)]); p = p[onlawn(p)]; n = len(p)
        clump = np.sin(p[:, 0] * 3.1 + np.sin(p[:, 1] * 2.3)) * np.sin(p[:, 1] * 2.7 + 1.3 * np.sin(p[:, 0] * 1.9)); a = rng.uniform(0, 6.28, n); h = tall * rng.uniform(.5, 1.15, n) * (1 + .3 * clump); lean = rng.normal(0, .45, (n, 2)) * h[:, None]; w = .0032 * rng.uniform(.8, 1.5, n)
        b = np.column_stack([p, np.full(n, G - .004)]); e = np.column_stack([np.cos(a) * w, np.sin(a) * w, np.zeros(n)]); top = b + np.column_stack([lean, h]); which = np.where(rng.random(n) < .5 + .35 * clump, 0, 1); which = np.where(rng.random(n) < .14, 2, which)
        for m in range(3): f = which == m; faces("grass", np.stack([b[f] - e[f], b[f] + e[f], top[f]], 1).reshape(-1, 3), 3, blade[m])
    n = 260; p = np.concatenate([np.array(feet[0][:2]) + rng.normal(0, .8, (n, 2)), np.array(feet[1][:2]) + rng.normal(0, .8, (n // 2, 2)), np.column_stack([rng.uniform(-6, 2, n), rng.uniform(4, 9, n)])]); leaves(np.column_stack([p, np.full(len(p), G + .04)]), .003, 1, .03, [dry])
    n = 240; p = np.column_stack([rng.uniform(-7, 2.5, n), rng.uniform(4.2, 9, n)]); p = p[onlawn(p, .1) & (np.sin(p[:, 0] * 1.7) * np.sin(p[:, 1] * 2.1 + 1) > .1)]; daisy = mat("daisy", "#f3efe2", .8)
    for x, y in p:
        a = np.arange(8) / 8 * math.tau; r = R.uniform(.009, .014); z = G + R.uniform(.05, .075); mesh("daisy", [(x + r * math.cos(q), y + r * math.sin(q), z + .003) for q in a], [tuple(range(8))], daisy)

    # ------------------------------------------------ a clipped hedge, white flowers along the foot of it
    box(-14, 7, 9.42, 9.98, G, .86, mat("hedge inside", "#1d2a1a", 1), 0); n = 15000; f = rng.random(n); x = rng.uniform(-11, 5, n); wob = lambda x: .03 * np.sin(x * 2.3) + .025 * np.sin(x * 5.1 + 1)
    front = np.column_stack([x, 9.4 - wob(x), G + 1.03 * f]); top = np.column_stack([x, rng.uniform(9.4, 10, n), .9 + wob(x * 1.3)]); leaves(np.concatenate([front, top[:n // 2]]), .035, 9, .021, box_)
    for x in np.arange(-8.5, 3.5, .3):
        if R.random() < .25: continue
        q = [(x + R.gauss(0, .12), 9.12 + R.gauss(0, .07)) for _ in range(5)]; leaves([(a, b, G + R.uniform(.03, .22)) for a, b in q], .05, 26, .035, box_[1:] + oak[:1])
        heads = [(a + R.gauss(0, .03), b - .03, G + R.uniform(.26, .46)) for a, b in q[:4]]
        for (a, b), c in zip(q, heads): tube([(a, b, G), c], .003, box_[1], res=1)
        leaves(heads, .02, 16, .014, [daisy, mat("mauve", "#b9a3b8", .8)] if R.random() < .4 else [daisy])

    # ------------------------------------------------ a bench by the path
    slat = mat("bench wood", "#6d4a30", .6, scan="walnut", size=.6, bump=.4, wear=.12); iron = mat("iron"); o = []; before = set(K["COL"].objects)
    for i in range(5): box(-.75, .75, -.2 + i * .088, -.125 + i * .088, .425 - .004 * i, .45 - .004 * i, slat, .006)
    for i in range(4): y = .215 + i * .022; b = box(-.75, .75, -.012, .012, -.036, .036, slat, .006); b.location = (0, y, .54 + i * .095); b.rotation_euler = (-.23, 0, 0)
    for sx in (-.62, .62):
        tube([(sx, -.2, 0), (sx, -.19, .2), (sx, -.17, .41)], .017, iron); tube([(sx, .29, 0), (sx, .2, .22), (sx, .2, .42), (sx, .25, .62), (sx, .315, .87)], .017, iron); tube([(sx, -.17, .41), (sx, .2, .4)], .017, iron)
        tube([(sx, -.17, .41), (sx, -.21, .56), (sx, -.14, .645), (sx, .05, .65), (sx, .265, .66)], .014, iron)
        for y in (-.2, .29): box(sx - .035, sx + .035, y - .04, y + .04, -.01, .012, iron, .003)
    K["group"]([b for b in K["COL"].objects if b not in before], (-2.3, 8.45, G + .01), math.radians(5))

    # ------------------------------------------------ a shingled house beyond, seen between the trees
    wall = mat("shingles", "#6e5a48", .92, scan="walnut", size=.9, bump=1.0); trim = mat("trim", "#cfc7b3", .7); pane = mat("house glass", "#39464a", .08, coat=.5); roof = mat("roof", "#5a5048", .95, scan="concrete", size=1, bump=1); x0, x1, y = -8.2, -1.6, 16.0; hi = 3.5; cx = (x0 + x1) / 2; ridge = 5.9
    mesh("house", [(x0, y, G), (x1, y, G), (x1, y, hi), (cx, y, ridge), (x0, y, hi), (x1, y + 6, G), (x1, y + 6, hi)], [(0, 1, 2, 3, 4), (1, 5, 6, 2)], wall)
    for i in range(int((ridge - G) / .17)):  # courses of shingles, each standing a little proud of the next
        z = G + i * .17; q = 0 if z < hi else (z - hi) / (ridge - hi) * (cx - x0); b = mesh("course", [(x0 + q, y - .028, z), (x1 - q, y - .028, z), (x1 - q, y - .004, z + .172), (x0 + q, y - .004, z + .172), (x0 + q, y, z), (x1 - q, y, z)], [(0, 1, 2, 3), (4, 5, 1, 0)], wall)
    for sx, e in ((-1, x0), (1, x1)): d = .35; dz = d * (ridge - hi) / (cx - x0); mesh("roof", [(e + sx * d, y - .4, hi - dz), (cx, y - .4, ridge), (cx, y + 6, ridge), (e + sx * d, y + 6, hi - dz), (e + sx * d, y - .4, hi - dz + .13), (cx, y - .4, ridge + .13), (cx, y + 6, ridge + .13), (e + sx * d, y + 6, hi - dz + .13)], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (0, 3, 7, 4)], roof); tube([(e + sx * d, y - .42, hi - dz + .03), (cx, y - .42, ridge + .03)], .075, trim)
    for wx, z0, z1, ww in [(-6.7, .75, 2.2, 1.1), (-4.9, .75, 2.2, 1.1), (-3.1, .75, 2.2, 1.1), (cx - .62, 3.3, 4.55, .95), (cx + .62, 3.3, 4.55, .95)]:
        a, b = wx - ww / 2, wx + ww / 2; box(a, b, y - .05, y - .035, z0, z1, pane, 0)
        for i, q in enumerate([(a - .09, a + .02, z0 - .09, z1 + .09), (b - .02, b + .09, z0 - .09, z1 + .09), (a - .09, b + .09, z1 - .02, z1 + .12), (a - .14, b + .14, z0 - .12, z0), (wx - .018, wx + .018, z0, z1), (a, b, (z0 + z1) / 2 - .025, (z0 + z1) / 2 + .025)]): box(q[0], q[1], y - .1 - .006 * i, y - .03, q[2], q[3], trim, .004)
    n = 260; x = rng.uniform(x0 - 1, x1 + 1, n); leaves(np.column_stack([x, 15.4 + rng.normal(0, .15, n), G + rng.uniform(0, 1, n) * (.5 + .3 * np.sin(x * 2))]), .14, 22, .05, box_)  # shrubs under its windows
    # ------------------------------------------------ and trees behind that, in the haze, so nothing ends at an empty field
    for yy, top, n, m, lo in [(19, 3.2, 1500, far, .0), (24, 5.2, 2200, far[:1], .0)]:
        q = rng.uniform(-22, 12, n); crown = top * (.62 + .22 * np.sin(q * .9 + yy) + .16 * np.sin(q * 2.3 + 1)); z = crown * rng.beta(1.6, 1.2, n); leaves(np.stack([q, yy + rng.uniform(-1.2, 1.2, n), z], 1), .3, 24, .1, m)
    ivy = [(x0 + .1 + abs(rng.normal(0, .8)), y - .06, G + 3.3 * rng.beta(1, 1.7)) for _ in range(420)] + [(x1 - .05 - abs(rng.normal(0, .45)), y - .06, G + 3.6 * rng.beta(1, 1.3)) for _ in range(420)]; leaves(ivy, .05, 12, .045, box_)  # ivy up its corners
