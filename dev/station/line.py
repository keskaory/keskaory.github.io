"""What goes by the train's windows: Berkeley, down to the bay, and back up to the park by the coffee shop. One real place.

    ~/.venvs/blender/bin/python line.py OUT.exr --at 0.0 [--w 2048] [--s 64]       one moment, seconds into the ride
    ~/.venvs/blender/bin/python line.py OUTDIR --film 0 147 [--half]              the ride, 24 frames a second; --half: the moments halfway between them, for 48

Life-size, in metres. x is away from the train, z is up, and `s` runs along the line the way it goes, left to right in the
window (y = -s). The eye is at x = 0, z = 1.2, the same as in the carriage picture (station.py --view ride).
The houses are the ones across from my window (room/houses.py); the park is the coffee shop's (cafe/park.py).
"""
import argparse, sys, time; from pathlib import Path
[sys.path.insert(0, str(Path(__file__).resolve().parents[1] / d)) for d in ("room", "cafe", "station")]
from kit import *
import kit, houses
from houses import window, shingles, boards, chimney, paint, brick
A = argparse.ArgumentParser(); A.add_argument("out"); A.add_argument("--at", type=float, default=0); A.add_argument("--w", type=int, default=2048); A.add_argument("--s", type=int, default=64); A.add_argument("--film", type=int, nargs=2); A.add_argument("--half", action="store_true"); args = A.parse_args()
T0 = time.time(); r = random.Random(6); n_ = np.random.default_rng(8); WATER = -92; X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
# the window as the eye sees it, as slopes: repeated in js/scenes/station.js. SINK looks a touch lower, for more of the bay
WIDE, LOW, HIGH, SINK = .80, -.11, .295, .05
ease = lambda k: (lambda q: q * q * (3 - 2 * q))(min(1, max(0, k)))
START = -0.292  # so that it falls in with the frames filmed first
def travelled(t, dt=1 / 240):  # the train's pace, as in js/scenes/station.js: gathering from a standstill, running, braking
    s = START
    for i in range(round(t / dt)): q = i * dt; s += ease(q / 2.5) * (1 - .94 * ease((q - 106 / 24) / 1.5)) * 18.2 * dt
    return s

# ---------------------------------------------------------------- the lie of the land
step = lambda a, b, v: (lambda q: q * q * (3 - 2 * q))(np.clip((np.asarray(v, float) - a) / (b - a), 0, 1))
def ground(x, s):
    x, s = np.asarray(x, float), np.asarray(s, float); near = -1.1 - 8.4 * step(8, 46, x); down = near - 82.5 * np.clip((x - 40) / 1060, 0, 1) ** .8
    first, last = 1 - step(21, 36, s), step(49, 58, s); shelf = np.where(s < 45, -.75, .25); shelf = -1.1 + (shelf + 1.1) * step(4.2, 6.4, x)
    k = np.maximum(first, last) * (1 - step(27, 46, x)); return down * (1 - k) + shelf * k + .12 * np.sin(x * .31 + 1) * np.sin(s * .27) * step(24, 40, x)
G = lambda x, s: float(ground(x, s))

if True:
    # ------------------------------------------------ making one of something, then setting it down many times
    def made(build, name):
        """Everything `build` makes, as one mesh, out of sight until it's set down with `put_`."""
        was = set(COL.objects); build(); new = [o for o in COL.objects if o not in was]; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); V, F, C, M, SM, mats, nv = [], [], [], [], [], [], 0
        for o in new:
            if o.type not in ("MESH", "CURVE"): continue
            e = o.evaluated_get(dg); m = e.to_mesh(); n, p, l = len(m.vertices), len(m.polygons), len(m.loops)
            if p:
                co = np.empty(n * 3, np.float32); m.vertices.foreach_get("co", co); W = np.array(o.matrix_world); V.append(co.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]); li = np.empty(l, np.int32); m.loops.foreach_get("vertex_index", li); F.append(li + nv); nv += n
                ct = np.empty(p, np.int32); m.polygons.foreach_get("loop_total", ct); C.append(ct); mi = np.empty(p, np.int32); m.polygons.foreach_get("material_index", mi); sm = np.empty(p, bool); m.polygons.foreach_get("use_smooth", sm); SM.append(sm & (not o.name.startswith("box")))
                slots = [q for q in o.data.materials] or [None]; ix = []
                for q in slots:
                    if q not in mats: mats.append(q)
                    ix.append(mats.index(q))
                M.append(np.array(ix, np.int32)[np.clip(mi, 0, len(ix) - 1)])
            e.to_mesh_clear()
        d = bpy.data.meshes.new(name); V, F, C, M, SM = map(np.concatenate, (V, F, C, M, SM)); d.vertices.add(len(V)); d.vertices.foreach_set("co", V.astype(np.float32).ravel()); d.loops.add(len(F)); d.loops.foreach_set("vertex_index", F); d.polygons.add(len(C)); d.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(C)[:-1]]).astype(np.int32))
        [d.materials.append(q) for q in mats]; d.polygons.foreach_set("material_index", M); d.polygons.foreach_set("use_smooth", SM); d.update(calc_edges=True); [bpy.data.objects.remove(o) for o in new]; return d
    def put_(d, x, s, z=None, turn=0.0, k=1.0, kz=None, lean=(0, 0)): o = bpy.data.objects.new(d.name, d); COL.objects.link(o); o.location = (x, -s, G(x, s) if z is None else z); o.rotation_euler = (*lean, turn); o.scale = (k, k, kz or k); return o
    FACE = -math.pi / 2  # a house built facing -y turns to face the train

    green = [leafmat("g a", "#5f7040", "#99a658"), leafmat("g b", "#4c6038", "#7f9148"), leafmat("g c", "#768044", "#b3b262"), leafmat("g d", "#3e5436", "#64793f"), leafmat("g e", "#5d6f55", "#8ea07a")]
    blades = [leafmat("grass a", "#56663a", "#83944e"), leafmat("grass b", "#475834", "#6f8145"), leafmat("grass c", "#8a8250", "#b7a96a")]
    soil = mat("line soil", "#5a4a36", 1, scan="concrete", size=.5, bump=1); trunkish = mat("line bark", "#43372c", .95, scan="concrete", size=.3, bump=1, stretch=(1, 1, .3))
    def scatter(points, spread, per, size, mats):
        pts = np.asarray(points, float); pick = n_.integers(0, len(mats), len(pts)); [leaves(pts[pick == i], spread, per, size, m) for i, m in enumerate(mats) if (pick == i).any()]
    def tufts(cx, cy, w, d, n, tall, hgt, mats=blades):  # grass, a blade at a time
        p = np.column_stack([cx + n_.uniform(-w / 2, w / 2, n), cy + n_.uniform(-d / 2, d / 2, n)]); a = n_.uniform(0, 6.28, n); h = tall * n_.uniform(.45, 1.15, n) * (1 + .35 * np.sin(p[:, 0] * 2.1) * np.sin(p[:, 1] * 1.7 + 1)); ln = n_.normal(0, .4, (n, 2)) * h[:, None]; q = .0065 * n_.uniform(.8, 1.6, n)
        b = np.column_stack([p, hgt(p) - .01]); e = np.column_stack([np.cos(a) * q, np.sin(a) * q, np.zeros(n)]); t = b + np.column_stack([ln, h]); which = n_.choice(3, n, p=(.45, .35, .2))
        for m in range(3): f = which == m; c = int(f.sum()); d_ = bpy.data.meshes.new("grass"); v = np.stack([b[f] - e[f], b[f] + e[f], t[f]], 1).reshape(-1, 3); d_.vertices.add(c * 3); d_.vertices.foreach_set("co", v.astype(np.float32).ravel()); d_.loops.add(c * 3); d_.loops.foreach_set("vertex_index", np.arange(c * 3)); d_.polygons.add(c); d_.polygons.foreach_set("loop_start", np.arange(0, c * 3, 3)); d_.update(calc_edges=True); put(bpy.data.objects.new("grass", d_), mats[m])

    # ------------------------------------------------ trees and shrubs, each grown once
    def oak(h, seed, mats, per, size=.07):
        def go():
            rr = random.Random(seed); tips = []
            def grow(p, d, l, rad, depth):
                pts = [p]; q = Vector(p); d = Vector(d).normalized()
                for _ in range(4): d = (d + Vector((rr.gauss(0, .13), rr.gauss(0, .13), .05))).normalized(); q = q + d * l / 4; pts.append(tuple(q))
                tube(pts, rad, trunkish, radii=[1, .92, .84, .76, .66], res=2 if depth else 5)
                if depth >= 2: tips.extend(pts[1:])
                if depth < 4:
                    for i in range(3 if depth else 4): a = rr.uniform(0, 6.28); w = rr.uniform(.55, 1.0); grow(pts[-1 if i else -2], (d + Vector((math.cos(a) * w, math.sin(a) * w, rr.uniform(-.1, .35)))).normalized(), l * rr.uniform(.6, .8), rad * .58, depth + 1)
            rad = h * .019; grow((0, 0, -.3), (rr.gauss(0, .07), rr.gauss(0, .07), 1), h * .24, rad, 0); scatter(tips, .3, per, size, mats)
            for i in range(6): a = i * 1.047 + rr.uniform(-.2, .2); c, q = math.cos(a), math.sin(a); tube([(c * rad * .5, q * rad * .5, rad * 2.2), (c * rad * 1.3, q * rad * 1.3, rad * .7), (c * rad * 2.4, q * rad * 2.4, rad * .1), (c * rad * 4, q * rad * 4, -rad * .5)], rad * .36, trunkish, radii=[1.1, 1, .7, .3], res=3)  # roots
            lathe([(rad * 5, -.03), (rad * 3.5, .015), (0, .03)], soil, (0, 0, 0), 28)
        return made(go, f"oak {seed}")
    def cypress(h, seed):  # tall and dark, a little ragged
        def go(): n = 1500; z = n_.beta(1.2, 1.5, n); a = n_.uniform(0, 6.28, n); k = np.sin(np.clip(z * 1.02 + .05, 0, 1) * math.pi) ** .55 * h * .115 * n_.uniform(.55, 1.05, n) * (1 + .15 * np.sin(z * 19 + a)); scatter(np.column_stack([k * np.cos(a), k * np.sin(a), .5 + z * h]), .13, 26, .07, [green[3], green[1]]); tube([(0, 0, -.3), (.05, 0, h * .5), (0, 0, h * .9)], h * .018, trunkish, res=3)
        return made(go, f"cypress {seed}")
    def bush(w, h, seed, mats, flower=None):
        def go():
            n = 420; v = n_.normal(size=(n, 3)); v /= np.linalg.norm(v, axis=1)[:, None]; v[:, 2] = abs(v[:, 2]); lump = 1 + .16 * np.sin(v[:, 0] * 5 + seed) + .13 * np.sin(v[:, 1] * 6 + 2 * seed) + .1 * np.sin(v[:, 2] * 9); v = v * lump[:, None] * (w, w, h) * n_.uniform(.7, 1.04, (n, 1)); scatter(v, .06, 22, .04, mats)
            for _ in range(9): a = r.uniform(0, 6.28); tube([(0, 0, -.05), (.3 * w * math.cos(a), .3 * w * math.sin(a), h * .4), (.7 * w * math.cos(a), .7 * w * math.sin(a), h * .75)], .012, trunkish, res=1)
            lathe([(w * .5 * math.cos(q), h * .55 * math.sin(q)) for q in np.linspace(0, math.pi / 2, 8)], mat("shrub heart", "#26331f", 1), (0, 0, 0), 14)
            if flower: scatter(v[::2] * 1.03, .05, 7, .022, [flower])
        return made(go, f"bush {seed}")
    lilac, cream_f, rose = mat("ceanothus", "#7f86ad", .8), mat("white flower", "#efe8d8", .8), mat("rose", "#b86f66", .8)
    OAKS = [oak(8.5, 3, green[:2], 60), oak(9.5, 21, [green[1], green[3]], 60), oak(8, 11, [green[0], green[2]], 56), oak(9, 5, [green[4], green[1]], 52), oak(7, 31, [green[2], green[0]], 52)]; CYP = [cypress(10, 1), cypress(8, 2)]
    BUSH = [bush(.9, 1.3, 1, green[:2]), bush(1.1, 1.1, 2, [green[1], green[3]], lilac), bush(.8, 1.0, 3, [green[0], green[2]], cream_f), bush(.7, 1.15, 4, [green[1], green[0]], rose), bush(1.3, 1.6, 5, [green[3], green[4]])]
    FAR = [oak(8, 40 + i, m, 15, .15) for i, m in enumerate(([green[0]], [green[1]], [green[2], green[0]], [green[3]], [green[4]]))]  # fewer, bigger leaves, for the town
    print(f"trees {time.time() - T0:.0f} s", flush=True)

    # ------------------------------------------------ houses
    tone = lambda n, cs: [mat(f"{n} {i}", c, .9, scan="concrete", size=.6, bump=.6) for i, c in enumerate(cs)]
    slate, umber, clay, moss = tone("slate", ("#574f48", "#504943", "#5d554d", "#4a433e")), tone("umber", ("#5f5047", "#574941", "#655750", "#4f433c")), tone("clay", ("#84604e", "#8b6855", "#7b5949", "#90705e")), tone("moss", ("#5b5a50", "#525148", "#656357", "#4c4a42"))
    shakes_ = [mat(f"shake {i}", c, .9, scan="walnut", size=.5, bump=.8) for i, c in enumerate(("#5c4a3c", "#574537", "#614e40", "#524135", "#665345"))]
    white, ivory, bottle, rust = paint("line trim", "#cfc8b9"), paint("line ivory", "#d9d0bb"), paint("line bottle", "#3f4f45"), paint("line rust", "#75463a"); footing = mat("footing", "#8d8475", .95, scan="concrete", size=1.2, bump=1); deck_ = mat("line deck", "#7b6450", .85, scan="walnut", size=.6, bump=.5)
    glassy = bpy.data.materials.new("far pane"); glassy.use_nodes = True; N, L = glassy.node_tree.nodes, glassy.node_tree.links; N.clear(); L.new(N.new("ShaderNodeBsdfTransparent").outputs[0], N.new("ShaderNodeOutputMaterial").inputs[0])  # the shine is on what's behind it, which the denoiser can follow
    dark, cloth, sash = mat("indoors", "#191a1b", .07, spec=.8), mat("their curtains", "#b5ae9f", .8, coat=.8), mat("sash", "#ded8ca", .5)
    def shakes(p, u, out, z0, z1, span, rr, course=.17, tab=.13):  # a wall of split shingles, no two alike
        v, f, w_ = [], [], []; z = z0
        while z < z1:
            t = min(z1, z + course * 1.15); (a, b), (c, d) = span(z), span(min(z1, z + course)); x = a - rr.uniform(0, tab); k0 = rr.random()
            while x < b:
                e = x + tab * rr.uniform(.6, 1.45); x0, x1 = max(a, x), min(b, e - .007); x = e
                if x1 - x0 < .02: continue
                lo = z - rr.uniform(0, .016); q = .036 + rr.uniform(0, .01); i = len(v); cl = lambda g: min(max(g, c), d)
                v += [p + u * x0 + Z * lo + out * q, p + u * x1 + Z * lo + out * q, p + u * cl(x1) + Z * t + out * .012, p + u * cl(x0) + Z * t + out * .012, p + u * x0 + Z * lo, p + u * x1 + Z * lo]; f += [(i, i + 1, i + 2, i + 3), (i + 4, i + 5, i + 1, i)]; w_ += [min(4, int((rr.random() * .75 + k0 * .25) * 5))] * 2
            z += course
        o = mesh("shakes", v, f, shakes_[0]); [o.data.materials.append(t) for t in shakes_[1:]]; o.data.polygons.foreach_set("material_index", w_)
    def home(name, W, deep, top, rise, front, wall, trim, tones, seed, shake=False, porch=None, bay=False):
        def go():
            rr = random.Random(seed); houses.house(-W / 2, W / 2, 0, -.2, top, rise, front, wall, trim, tones, rr, (W * .27, deep * .55), deep, both=True)
            box(-W / 2 - .05, W / 2 + .05, -.05, deep + .05, -2.5, .32, footing, .02)
            if shake:
                sp = lambda w, g: lambda z: (0, w) if z <= top or not g else ((z - top) / rise * w / 2, w - (z - top) / rise * w / 2)
                shakes(Vector((-W / 2, 0, 0)), X, -Y, .34, top + (rise if front else 0) - .12, sp(W, front), rr); shakes(Vector((W / 2, 0, 0)), Y, X, .34, top + (0 if front else rise) - .12, sp(deep, not front), rr); shakes(Vector((-W / 2, deep, 0)), -Y, -X, .34, top + (0 if front else rise) - .12, sp(deep, not front), rr)
            glass = lambda p, u, o, w, h: window(p, u, o, w, h, trim, sash, glassy, dark, cloth, rr)
            if top > 4.4:  # downstairs
                n = 3 if W >= 5 else 2
                for j in range(n):
                    if porch and j == porch - 1: continue
                    glass(Vector((-W / 2 + W * (j + .5) / n, 0, .95)), X, -Y, 1.05, 1.45)
                for q, u, o in ((W / 2, Y, X), (-W / 2, -Y, -X)): [glass(Vector((q, deep * (j + .5) / 2, .95)), u, o, 1.0, 1.45) for j in range(2)]
            if porch:  # steps, posts, rail, a door
                c = -W / 2 + W * (porch - .5) / 3; w = W / 3 + .5; e = 1.75; box(c - w / 2, c + w / 2, -e, 0, .18, .34, deck_, .01); [box(c - w / 2 + i * .125, c - w / 2 + i * .125 + .006, -e - .002, 0, .335, .342, dark, 0) for i in range(1, int(w / .125))]
                [box(c - .6, c + .6, -e - .3 * (i + 1), -e - .3 * i, -.4, .34 - .17 * (i + 1), deck_, .012) for i in range(3)]; H = 2.75
                for q in (-w / 2 + .1, w / 2 - .1): box(c + q - .11, c + q + .11, -e + .02, -e + .24, .34, 1.0, footing, .01); box(c + q - .075, c + q + .075, -e + .055, -e + .205, 1.0, H, trim, .006); box(c + q - .12, c + q + .12, -e + .01, -e + .25, H - .12, H, trim, .006)
                box(c - w / 2, c + w / 2, -e + .04, -e + .2, H, H + .2, trim, .006); shingles(Vector((c - w / 2 - .22, -e - .25, H + .2)), X, Vector((0, e + .25, .72)).normalized(), w + .44, 2.12, tones, rr); mesh("lid", [(c - w / 2 - .2, -e - .22, H + .17), (c + w / 2 + .2, -e - .22, H + .17), (c + w / 2 + .2, 0, H + .87), (c - w / 2 - .2, 0, H + .87)], [(0, 1, 2, 3)], trim)
                for q in np.arange(-w / 2 + .3, w / 2 - .25, .12):
                    if abs(q) > .62: box(c + q - .017, c + q + .017, -e + .11, -e + .145, .42, 1.18, trim, 0)
                for a_, b_ in ((-w / 2 + .1, -.62), (.62, w / 2 - .1)):
                    if b_ - a_ > .1: box(c + a_, c + b_, -e + .09, -e + .165, 1.18, 1.24, trim, .004); box(c + a_, c + b_, -e + .1, -e + .155, .4, .45, trim, .004)
                door = rust if trim is not rust else bottle; box(c - .5, c + .5, -.07, .03, .34, 2.5, door, .006); [box(c + q - .02, c + q + .3, -.09, -.06, z0, z1, dark if z0 > 1.5 else door, .006) for q in (-.36, .06) for z0, z1 in ((.55, 1.35), (1.6, 2.3))]; [box(c + a_, c + b_, -.1, .0, .34, 2.62, trim, .006) for a_, b_ in ((-.62, -.5), (.5, .62))]; box(c - .66, c + .66, -.11, 0, 2.5, 2.66, trim, .006)
            if bay:  # a window that stands out from the front
                b0, b1 = W * .02, W * .42; box(b0, b1, -.7, 0, -.2, 3.05, wall, .01); box(b0 - .12, b1 + .12, -.84, 0, 3.05, 3.2, trim, .01); shingles(Vector((b0 - .16, -.88, 3.2)), X, Vector((0, .88, .5)).normalized(), b1 - b0 + .32, 1.0, tones, rr)
                for q in (.28, .72): glass(Vector((b0 + (b1 - b0) * q, -.7, .95)), X, -Y, .95, 1.5)
        return made(go, name)
    HOMES = [home("shingle gable", 7.4, 8, 5.3, 2.9, True, shakes_[1], bottle, moss, 1, shake=True, porch=1), home("cream", 7.0, 7.5, 5.5, 2.3, True, paint("line cream", "#c2b69e"), white, slate, 2, porch=3), home("sage", 8.6, 7.5, 3.3, 2.2, False, paint("line sage", "#7f8b78"), ivory, umber, 3, porch=2),
             home("shingle long", 8.8, 7, 5.2, 2.2, False, shakes_[0], ivory, umber, 4, shake=True, porch=3), home("grey", 6.4, 7, 5.4, 2.1, True, paint("line grey", "#83898a"), white, slate, 5, bay=True), home("ochre", 7.2, 7, 5.2, 2.0, False, paint("line ochre", "#b0936a"), white, clay, 6, porch=1), home("stucco", 7.8, 8, 5.4, 1.6, False, paint("line stucco", "#cdbfa6"), ivory, clay, 7, porch=2), home("blue", 6.6, 7, 5.3, 2.5, True, paint("line blue", "#6c7f88"), ivory, moss, 8, porch=3)]
    def flats(name, w, d, floors, c, seed):  # the taller ones downtown, and the works by the water
        def go():
            wall = paint(f"flats {seed}", c); h = floors * 3.3; box(-w / 2, w / 2, 0, d, -3, h, wall, .02); box(-w / 2 - .15, w / 2 + .15, -.15, d + .15, h, h + .5, white, .02); box(-w * .2, w * .1, d * .4, d * .7, h, h + 2.6, wall, .02); tube([(w * .3, d * .3, h), (w * .3, d * .3, h + 2)], .3, footing, res=3)
            for z in range(floors):
                for i in range(int(w / 2.6)): q = -w / 2 + 1.3 + i * 2.6; box(q - .7, q + .7, -.03, .1, z * 3.3 + 1, z * 3.3 + 2.6, dark, 0); box(q - .78, q + .78, -.1, .0, z * 3.3 + .88, z * 3.3 + 1, white, 0); box(q - .03, q + .03, -.06, .02, z * 3.3 + 1, z * 3.3 + 2.6, white, 0)
        return made(go, name)
    BLOCKS = [flats("flats a", 26, 14, 5, "#b8a78c", 1), flats("flats b", 18, 16, 7, "#a58a74", 2), flats("flats c", 34, 18, 3, "#c4bdae", 3), flats("works", 48, 26, 2, "#a9a79f", 4)]
    print(f"houses {time.time() - T0:.0f} s", flush=True)

    # ------------------------------------------------ the ground, sown and planted
    xs = np.concatenate([np.linspace(3, 60, 90), np.geomspace(61.5, 1120, 90)]); ss = np.concatenate([np.linspace(-950, -42, 60), np.linspace(-40, 110, 150), np.linspace(113, 1050, 60)]); gx, gs = np.meshgrid(xs, ss, indexing="ij"); gz = ground(gx, gs); nx, ns = gx.shape
    turf = mat("turf", "#66683f", 1); N, L = turf.node_tree.nodes, turf.node_tree.links; b_ = next(n for n in N if n.type == "BSDF_PRINCIPLED"); g_ = N.new("ShaderNodeNewGeometry"); a_ = N.new("ShaderNodeTexNoise"); a_.inputs["Scale"].default_value = .22; a_.inputs["Detail"].default_value = 9; q_ = N.new("ShaderNodeValToRGB"); L.new(g_.outputs["Position"], a_.inputs["Vector"]); L.new(a_.outputs[0], q_.inputs[0]); L.new(q_.outputs[0], b_.inputs["Base Color"]); q_.color_ramp.elements[0].position, q_.color_ramp.elements[0].color = .36, (*lin("#4c5633"), 1); q_.color_ramp.elements[1].position, q_.color_ramp.elements[1].color = .66, (*lin("#8d8152"), 1)
    mesh("land", np.stack([gx, -gs, gz], 2).reshape(-1, 3), [(i * ns + j, i * ns + j + 1, (i + 1) * ns + j + 1, (i + 1) * ns + j) for i in range(nx - 1) for j in range(ns - 1)], turf, True)
    gnd = lambda p: ground(p[:, 0], -p[:, 1])
    tufts(16.5, 5, 9, 46, 90000, .1, gnd); tufts(26, -30, 26, 30, 60000, .32, gnd); 
    def lawn(p): x, s = p[:, 0], -p[:, 1]; return ground(x, s) - 9 * ((np.abs(x - 6.2 - 7.9) < 8.2) & (np.abs(s - 66.5) < 9.4) & (x > 9.75) | (np.abs(x - trail(s)) < .66) & (s > 75.7))  # not over the park's own grass, nor the path
    tufts(16, -60, 20, 18, 110000, .16, lambda p: gnd(p) - 9 * ((-p[:, 1] > 57.1) & (p[:, 0] > 9.75) & (-p[:, 1] > 66.5 - 9.4) & (p[:, 0] < 22.3) & (-p[:, 1] > 64)))
    trail = lambda s: 9.4 - 1.9 * step(75.6, 84, s) - .3 * step(84, 98, s)
    tufts(8.6, -80, 7.2, 40, 150000, .075, lawn); tufts(16, -87, 8, 22, 80000, .075, lawn)

    # the street by the campus: five houses, their gardens, a fence along the bottom of them
    for d, x, s, t in ((HOMES[1], 19.5, -14.2, .02), (HOMES[0], 18.8, -4.6, -.015), (HOMES[2], 20.2, 5.4, .01), (HOMES[3], 19.2, 15.6, .02), (HOMES[4], 21, 25.4, -.05)): put_(d, x, s, G(x, min(s, 21)) - .05 if s < 24 else G(x, s) + .9, FACE + t)
    picket = mat("pickets", "#b9b09c", .85, scan="walnut", size=.7, bump=.5)
    def fence(x, s0, s1, h):
        def go():
            for q in np.arange(0, 2.4, .13): t = h + r.gauss(0, .01); mesh("picket", [(-.012, -q - .045, .05), (-.012, -q + .045, .05), (-.012, -q + .045, t - .06), (-.012, -q, t), (-.012, -q - .045, t - .06)], [(4, 3, 2, 1, 0)], picket).modifiers.new("t", "SOLIDIFY").thickness = .022
            for z in (.28, h - .28): box(.012, .055, -2.4, 0, z - .045, z + .045, picket, .004)
            box(.0, .1, -.06, .05, -.5, h + .06, picket, .008); lathe([(.075, 0), (.085, .02), (.0, .1)], picket, (.05, -.005, h + .06), 4)
        d = made(go, "fence")
        for s in np.arange(s0, s1, 2.4): put_(d, x, s)
    fence(15.4, -19.2, 21.6, 1.15)
    for i in range(46):  # roses and shrubs along it and against the houses
        s = -18 + i * .9 + r.uniform(-.3, .3)
        if r.random() < .8: put_(BUSH[r.choice((2, 3, 3, 0, 1))], 16.2 + r.uniform(0, .5), s, None, r.uniform(0, 6.28), r.uniform(.65, 1.0))
    for h, x in ((-14.2, 19), (-4.6, 18.3), (5.4, 19.7), (15.6, 18.7)):
        for o in (-3.4, -2.3, 2.5, 3.6): put_(BUSH[r.choice((0, 1, 4))], x - r.uniform(0, .35), h + o + r.uniform(-.3, .3), None, r.uniform(0, 6.28), r.uniform(.6, .95))
    for x, s, d, k, t in ((12.2, -9.6, 0, 1.05, 0), (17.6, .4, 1, .95, 2), (12.6, 10.4, 2, 1.0, 1), (17.4, 20.8, 4, .95, 3), (27.5, -9.4, 3, 1.25, 4), (29, 10.4, 1, 1.2, 5), (28, 20.6, 0, 1.1, 1.4), (26.5, -20, 1, 1.2, .3)): put_(OAKS[d], x, s, None, t, k)
    put_(CYP[0], 27, .6, None, 0, 1.05); put_(CYP[1], 27.6, 2.4, None, 1, 1.1)
    for i in range(46):  # then the bank falls away, with ceanothus and coyote brush holding it
        s = 21 + i * .85 + r.uniform(-.5, .5); x = 8.6 + r.uniform(0, 7); put_(BUSH[r.choice((1, 1, 4, 0))], x, s, None, r.uniform(0, 6.28), r.uniform(.8, 1.2) * (1.25 if s < 29 else .8 if s < 54 else 1.1))
    for i in range(26): put_(BUSH[r.choice((0, 1, 4, 4))], 20.2 - r.uniform(0, 1.6) + (i > 14) * r.uniform(0, 4), 21.5 + (i % 15) * .62, None, r.uniform(0, 6.28), r.uniform(1.0, 1.5))  # up against the last house
    for i in range(9): put_(BUSH[(4, 0, 1)[i % 3]], 21.2 + i * .85, 29.5 + r.uniform(-.1, .5), None, i * 1.3, r.uniform(1.7, 2.3))
    for i in range(30): q = 57 + r.uniform(0, 8); put_(BUSH[r.choice((0, 1, 4, 2))], r.uniform(9, 21), q, None, r.uniform(0, 6.28), r.uniform(.7, 1.25))  # and over the bank up to the park
    put_(OAKS[3], 36, 33, None, 2, 1.0); put_(CYP[0], 47, 62, None, 1, 1.0)

    # the coffee shop's park, where the train pulls up
    import park
    was = set(COL.objects); K = dict(vars(kit)); K["mat"] = lambda n, *a, **k: kit.mat("park " + n, *a, **k); K["mat"]("iron", "#1f2624", .5, .5); park.build(K); e = bpy.data.objects.new("park", None); COL.objects.link(e)
    for o in COL.objects:
        if o not in was and o is not e and o.parent is None: o.parent = e
    e.rotation_euler = (0, 0, FACE); e.location = (6.2, -72.6, .25 - park.G)
    print(f"park {time.time() - T0:.0f} s", flush=True)
    box(20.9, 21.5, -96, -77.4, .2, 1.05, mat("hedge inside", "#1d2a1a", 1), 0); p = n_.random((9000, 3)); scatter(np.column_stack([20.85 - .03 * np.sin(p[:, 0] * 40) + .6 * (p[:, 2] > .8) * p[:, 1], -(77.4 + p[:, 0] * 18.6), .25 + 1.05 * np.minimum(p[:, 2] * 1.25, 1)]), .035, 9, .024, [green[3], green[1]])
    put_(HOMES[1], 25, 84.5, .25, FACE + .03); put_(OAKS[1], 27, 60.5, None, 1, 1.0)
    for x, s, d, k, t in ((14.6, 80.5, 0, 1.0, 2), (18.6, 87, 1, 1.1, 1), (12.4, 67.6, 2, .95, 3), (24, 77.6, 3, 1.1, 4), (24, 67, 4, 1.2, .5), (11.6, 90, 1, 1, .2)): put_(OAKS[d], x, s, None, t, k)
    for i in range(26): s = 59.5 + i * .27; put_(BUSH[r.choice((0, 1, 2, 4))], 9.4 + r.uniform(0, 1.8), s, None, r.uniform(0, 6.28), r.uniform(.45, .8))
    for i in range(12): put_(BUSH[r.choice((0, 3, 2))], 20.4 + r.uniform(-.2, .2), 78 + i * 1.3, None, r.uniform(0, 6.28), r.uniform(.5, .75))

    # the park's path, going on along the line the way the train goes
    q = np.linspace(75.75, 99, 130); c = trail(q); prof = [(-.52, 0), (-.26, .014), (0, .02), (.26, .014), (.52, 0)]
    mesh("path on", [(c[i] + o, -q[i], G(c[i], q[i]) + .006 + z) for i in range(130) for o, z in prof], [(i * 5 + k, i * 5 + k + 5, i * 5 + k + 6, i * 5 + k + 1) for i in range(129) for k in range(4)], K["mat"]("gravel"), True)
    for side in (-1, 1):
        for v in np.arange(75.8, 98.5, .215): x_ = float(trail(v)); t_ = math.atan2(float(trail(v + .1)) - x_, .1); b = box(-.045, .045, -.102, .102, -.05, .028 + r.uniform(-.004, .004), K["mat"]("edging"), .006); b.location = (x_ + side * .565, -v, G(x_, v) + .004); b.rotation_euler = (0, 0, t_ + r.gauss(0, .015))
    # poles and wires beside the track
    wood = mat("pole", "#4a3b2d", .95, scan="walnut", size=.6, bump=1); iron = mat("fittings", "#20262a", .5, .4); china = mat("insulator", "#8fa39a", .2, coat=.5)
    def pole(can=True):
        lathe([(.17, -3), (.15, 0), (.12, 3.75), (.05, 3.8), (0, 3.8)], wood, (0, 0, 0), 28); box(-.16, -.06, -1.2, 1.2, 3.25, 3.37, wood, .008); box(-.17, -.05, -.16, .16, 3.28, 3.34, iron, .004)
        for q in (-1.08, -.45, .45, 1.08): tube([(-.11, q, 3.36), (-.11, q, 3.44)], .012, iron); lathe([(0, 0), (.04, 0), (.055, .045), (.03, .065), (.045, .1), (.022, .13), (0, .14)], china, (-.11, q, 3.42), 20)
        for q in (-1, 1): tube([(-.11, q * .75, 3.26), (-.12, q * .1, 2.72)], .014, iron)
        if can: lathe([(0, -.36), (.19, -.36), (.2, -.33), (.2, .3), (.21, .33), (.19, .37), (0, .4)], mat("transformer", "#7c807c", .5, .3), (-.34, .1, 2.2), 28); [tube([(-.34 + a, .1, 2.58), (-.34 + a, .1, 2.72), (-.2, .3, 3.1), (-.11, .45, 3.5)], .008, iron) for a in (-.08, .08)]; [lathe([(.04, 0), (.05, .03), (.03, .05), (.045, .08), (0, .12)], china, (-.34 + a, .1, 2.56), 14) for a in (-.08, .08)]
        for i in range(5): tube([(-.12, .13 * (-1) ** i, .2 + i * .42), (-.12 - .02, .2 * (-1) ** i, .2 + i * .42)], .011, iron)
    P_, P2 = made(pole, "pole"), made(lambda: pole(False), "pole 2"); AT = [-36 + 24 * i for i in range(7)]
    for i, s in enumerate(AT): put_(P_ if i % 2 else P2, 7.5, s, -.75)
    for q, z, sag, w in ((-1.08, 2.81, .55, .008), (-.45, 2.81, .62, .008), (.45, 2.81, .5, .008), (1.08, 2.81, .58, .008), (0, 1.25, .42, .017)):
        for s0, s1 in zip(AT, AT[1:]): tube([(7.39, -(s0 + (s1 - s0) * t) + q, z - sag * 4 * t * (1 - t)) for t in np.linspace(0, 1, 25)], w, iron, res=2)

    # ------------------------------------------------ the town, down to the shore: streets of houses, trees between
    x = 47.0; count = 0
    while x < 1010:
        reach = .84 * x + 6; s = -reach + r.uniform(0, 9); gap = 21 if x < 300 else 25
        while s < reach + 72:
            d = r.choice(HOMES); big = 380 < x < 640 and r.random() < .012; works = x > 820 and r.random() < .16
            open_ = 29 < s - (x - 47) * 0 < 62 and x < 70  # keep the first roofs out of the middle of the view
            if big or works: b = BLOCKS[3] if works else r.choice(BLOCKS[:3]); put_(b, x, s + 14, None, FACE + r.gauss(0, .02)); s += 52 if works else 34; count += 1; continue
            if not open_: put_(d, x + r.uniform(-1.2, 1.2), s, G(x + 3, s) + .1, FACE + (math.pi if r.random() < .3 else 0) + r.gauss(0, .025), r.uniform(.94, 1.06)); count += 1
            for _ in range(3 if x < 600 else 2):
                tx, ts = x + r.uniform(-9, 13), s + r.uniform(4.6, 7.4)
                if not (open_ and r.random() < .6): put_(r.choice(FAR), tx, ts, None, r.uniform(0, 6.28), r.uniform(.6, 1.05) * (1 if x > 90 else .85)); count += 1
            if r.random() < .05: put_(r.choice(CYP), x + 9, s + 5, None, 0, r.uniform(.8, 1.3))
            s += r.uniform(9.6, 13.5)
        x += gap
    for i in range(420): x = 1030 + r.uniform(-14, 45); s = r.uniform(-900, 960); put_(r.choice(FAR), x, s, None, r.uniform(0, 6.28), r.uniform(.7, 1.3))
    print(f"town: {count} things, {time.time() - T0:.0f} s", flush=True)

    # ------------------------------------------------ the bay, the city, the bridge
    sea = mat("bay water", "#2f5560", .2, spec=.22); N, L = sea.node_tree.nodes, sea.node_tree.links; b_ = next(n for n in N if n.type == "BSDF_PRINCIPLED"); g_ = N.new("ShaderNodeNewGeometry"); last = None
    for k_, (sc, str_, dist) in enumerate((((.02, .05, 1), .5, 3), ((.12, .3, 1), .5, .6), ((.0025, .006, 1), .3, 12))): mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = sc; L.new(g_.outputs["Position"], mp.inputs[0]); q_ = N.new("ShaderNodeTexNoise"); q_.inputs["Scale"].default_value = 1; q_.inputs["Detail"].default_value = 5; L.new(mp.outputs[0], q_.inputs["Vector"]); u_ = N.new("ShaderNodeBump"); u_.inputs["Strength"].default_value = str_; u_.inputs["Distance"].default_value = dist; L.new(q_.outputs[0], u_.inputs["Height"]); last and L.new(last.outputs[0], u_.inputs["Normal"]); last = u_
    L.new(last.outputs[0], b_.inputs["Normal"]); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (.0045, .0009, 1); L.new(g_.outputs["Position"], mp.inputs[0]); q_ = N.new("ShaderNodeTexNoise"); q_.inputs["Scale"].default_value = 1; q_.inputs["Detail"].default_value = 6; L.new(mp.outputs[0], q_.inputs["Vector"]); c_ = N.new("ShaderNodeValToRGB"); L.new(q_.outputs[0], c_.inputs[0]); L.new(c_.outputs[0], b_.inputs["Base Color"]); c_.color_ramp.elements[0].position, c_.color_ramp.elements[0].color = .38, (*lin("#1d4350"), 1); c_.color_ramp.elements[1].position, c_.color_ramp.elements[1].color = .66, (*lin("#44707a"), 1)  # currents and cat's-paws
    mesh("bay", [(1040, 16000, WATER), (30000, 30000, WATER), (30000, -30000, WATER), (1040, -16000, WATER)], [(3, 2, 1, 0)], sea)
    rock = mat("riprap", "#7d776c", .95, scan="concrete", size=2, bump=1)
    def stones(): [mesh("stone", [(q.x * k + a, q.y * k + b, q.z * k * .7 + c) for q in vs], fs, rock) for a, b, c, k in [(r.uniform(-2, 3), r.uniform(-9, 9), r.uniform(-.6, 1.2), r.uniform(.5, 1.3)) for _ in range(90)] for vs, fs in [([Vector((r.gauss(0, .1) + x_, r.gauss(0, .1) + y_, r.gauss(0, .1) + z_)) for x_, y_, z_ in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)])]]
    st = made(stones, "stones"); [put_(st, 1078 + 6 * math.sin(s * .01), s, WATER + .4, r.choice((0, math.pi)), 1.4) for s in np.arange(-940, 1000, 22)]
    planks = mat("pier", "#8b8071", .9, scan="walnut", size=2, bump=.5); box(1070, 2050, -154, -149, WATER + 4.2, WATER + 4.8, planks, 0); [box(q, q + .7, y, y + .7, WATER - 2, WATER + 4.3, planks, 0) for q in np.arange(1080, 2050, 9) for y in (-153.6, -150)]; [box(1070, 2050, y, y + .15, WATER + 5.6, WATER + 5.75, planks, 0) for y in (-154, -149)]
    sail, hull, spar = mat("sail", "#efe9da", .9), mat("hull", "#e8e4da", .4), mat("spar", "#b9b4a8", .4)
    def boat():
        n = 12; mesh("sail", [(0, 0, 1.4)] + [(.5 * math.sin(t * math.pi) * .8, -.2 - 4.2 * (1 - t), 1.4 + 11 * t) for t in np.linspace(0, 1, n)], [(0, i, i + 1) for i in range(1, n)], sail, True); mesh("jib", [(0, .25, 1.2)] + [(.5 * math.sin(t * math.pi) * .8, .3 + 3.6 * (1 - t), 1.1 + 9 * t) for t in np.linspace(0, 1, n)], [(0, i, i + 1) for i in range(1, n)], sail, True); tube([(0, 0, .5), (0, 0, 12.8)], .07, spar, res=2); tube([(0, 0, 1.3), (0, -4.6, 1.35)], .06, spar, res=2)
        ks = [(-5, .9), (-3, 1.35), (0, 1.55), (3, 1.0), (5.4, .06)]; mesh("hull", [(q * w, y, z) for y, w in ks for q, z in ((-1, 1.0), (-.6, -.2), (.6, -.2), (1, 1.0))], [(i * 4 + k_, i * 4 + k_ + 1, i * 4 + k_ + 5, i * 4 + k_ + 4) for i in range(4) for k_ in range(3)] + [(i * 4 + 3, i * 4, i * 4 + 4, i * 4 + 7) for i in range(4)] + [(0, 1, 2, 3)], hull)
    bt = made(boat, "boat")
    for x, s, k, t in ((1500, -190, 1.5, .3), (1750, 250, 1.6, -.2), (2300, 95, 1.7, 2.9), (2500, -760, 1.8, .2), (1900, 640, 1.6, 3.2), (2900, 420, 1.8, .1), (3200, -330, 1.8, 3.0), (1350, 470, 1.4, .4)): put_(bt, x, s, WATER, t, k, lean=(.0, .09))
    import outside; outside.EYE = (0, 0); outside.far = lambda name, color, air, dim=0: mat("international orange", "#c03a1c", .7)
    was = set(COL.objects); outside.golden_gate((5000.0, -230.0), 80, WATER)
    def land(name, x, s0, s1, top, c, seed, deep=900, taper=(.12, .12)):  # folded hills with real slopes
        g2 = np.random.default_rng(seed); nu, nv = 520, 70; u = np.linspace(0, 1, nu); ph = g2.uniform(0, 6.28, 12); ridge = .58 + .2 * np.sin(u * 7 + ph[0]) + .13 * np.sin(u * 17 + ph[1]) + .06 * np.sin(u * 41 + ph[2]) + .03 * np.sin(u * 97 + ph[3]); edge = np.clip(u / taper[0], 0, 1) ** .7 * np.clip((1 - u) / taper[1], 0, 1) ** .7; v = []
        for j in range(nv):
            t = j / (nv - 1); f_ = t * (1 - t) * 4 * top * .33 * (np.abs(np.sin(u * 34 + 3 * t + ph[4])) + .6 * np.abs(np.sin(u * 79 - 5 * t + ph[5])) + .3 * np.sin(u * 180 + 9 * t + ph[6]) + .15 * np.sin(u * 390 + ph[7] + 13 * t)); v += list(zip(x + deep * t + f_, -(s0 + (s1 - s0) * u), WATER - 4 + top * ridge * edge * t ** .8))
        hill = mat(name, c, 1); N, L = hill.node_tree.nodes, hill.node_tree.links; b_ = next(n for n in N if n.type == "BSDF_PRINCIPLED"); g_ = N.new("ShaderNodeNewGeometry"); q_ = N.new("ShaderNodeTexNoise"); q_.inputs["Scale"].default_value = .0045; q_.inputs["Detail"].default_value = 10; q_.inputs["Roughness"].default_value = .62; c_ = N.new("ShaderNodeValToRGB"); L.new(g_.outputs["Position"], q_.inputs["Vector"]); L.new(q_.outputs[0], c_.inputs[0]); L.new(c_.outputs[0], b_.inputs["Base Color"]); c_.color_ramp.elements[0].position, c_.color_ramp.elements[0].color = .45, (*lin("#35452c"), 1); c_.color_ramp.elements[1].position, c_.color_ramp.elements[1].color = .56, (*lin(c), 1)  # woods in the folds, dry grass on the backs
        mesh(name, v, [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)], hill, True)
    land("marin", 5150, 1620, 6800, 330, "#8f8257", 3, 1500, (.1, .1)); land("tamalpais", 13500, 2500, 11500, 1150, "#7d7a5c", 5, 3000, (.35, .3)); land("the city's hills", 8200, -6800, 160, 200, "#8c8468", 8, 1500, (.1, .22)); land("the peninsula", 14000, -12000, -1500, 560, "#7b775f", 4, 2500, (.1, .35)); land("angel island", 4300, 2700, 4300, 190, "#85794f", 6, 700, (.35, .35))
    stone_ = [mat(f"city {i}", q, .8) for i, q in enumerate(("#d5ccba", "#a3a6a4", "#bda98f", "#8d9698", "#c9bda7"))]; r3 = random.Random(12)
    for i in range(1150):  # the city: low houses over the hills, the tall ones together by the water
        tall = i < 210; s = r3.gauss(-1250, 330) if tall else r3.uniform(-5200, -80); x = 7450 + abs(r3.gauss(0, 260)) if tall else 7900 + r3.uniform(0, 900); near = math.exp(-((s + 1250) / 330) ** 2); base = WATER + (4 if tall else 12 + 85 * (x - 7900) / 900 * r3.uniform(.5, 1.1)); h = (28 + 190 * near * r3.random() ** 1.7) if tall else r3.uniform(10, 26); w, d = r3.uniform(24, 52), r3.uniform(24, 50); m = r3.choice(stone_)
        box(x, x + d, -s - w / 2, -s + w / 2, base - 14, base + h, m, 0)
        if tall and h > 90: box(x + 5, x + d - 5, -s - w / 2 + 6, -s + w / 2 - 6, base + h, base + h * 1.08, m, 0)
    mesh("pyramid", [(7480 + a * 26, 1060 + b * 26, WATER) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(7480, 1060, WATER + 262)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], stone_[0]); lathe([(27, 0), (27, 190), (24, 250), (17, 296), (8, 318), (0, 322)], stone_[3], (7620, 1490, WATER), 32)
    print(f"bay {time.time() - T0:.0f} s", flush=True)

    # last of all, so nothing above moves: the ends of the park's hedge in leaf, and planting down the bank beside it
    q = n_.random((11000, 3)); q[:, 0] = np.where(q[:, 0] < .55, 58.5 + q[:, 0] / .55 * 3.4, 77.2 + (q[:, 0] - .55) / .45 * 2.5); front = q[:, 1] < .62; end = (q[:, 1] > .9); x_ = np.where(front, 15.56, 15.6 + .62 * n_.random(11000)); s_ = np.where(end, np.where(q[:, 0] < 70, 58.55, 79.65), q[:, 0]); z_ = np.where(front | end, .22 + 1.04 * q[:, 2], 1.26); scatter(np.column_stack([x_, -s_, z_]), .035, 9, .024, [green[3], green[1]])
    r4 = random.Random(77)
    for i in range(44): put_(BUSH[r4.choice((0, 1, 4, 2))], r4.uniform(9, 24), 48.5 + r4.uniform(0, 9.5), None, r4.uniform(0, 6.28), r4.uniform(.7, 1.2))

# ---------------------------------------------------------------- light, air, camera
w = bpy.data.worlds.new("sky"); S.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (*lin("#c3d3e0"), 1); bg.inputs[1].default_value = .8
if True:  # what you see is a morning sky; what lights the street is an even one
    N, L = w.node_tree.nodes, w.node_tree.links; co = N.new("ShaderNodeTexCoord"); s_ = N.new("ShaderNodeSeparateXYZ"); L.new(co.outputs["Generated"], s_.inputs[0]); c = N.new("ShaderNodeValToRGB"); L.new(s_.outputs[2], c.inputs[0]); E = c.color_ramp.elements; E[0].position, E[0].color = 0, (.93, .83, .69, 1); E[1].position, E[1].color = .5, (.18, .32, .52, 1); [setattr(E.new(p), "color", (*q, 1)) for p, q in ((.035, (.86, .82, .73)), (.1, (.62, .70, .74)), (.24, (.33, .48, .64)))]
    v_ = N.new("ShaderNodeVectorMath"); v_.operation = "DIVIDE"; sm = N.new("ShaderNodeMath"); sm.operation = "ADD"; sm.inputs[1].default_value = .07; L.new(s_.outputs[2], sm.inputs[0]); cb = N.new("ShaderNodeCombineXYZ"); [L.new(sm.outputs[0], cb.inputs[i]) for i in range(3)]; L.new(co.outputs["Generated"], v_.inputs[0]); L.new(cb.outputs[0], v_.inputs[1])  # clouds on a flat ceiling, so they close up toward the horizon
    col = c.outputs[0]
    for sc, off, lo, hi, most, det, tint in (((.32, .16, 0), 3.1, .5, .78, .55, 12, (.98, .94, .87)), ((.9, .55, 0), 8.4, .54, .72, .75, 14, (1.04, .97, .87))):
        mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = sc; mp.inputs["Location"].default_value = (off, off * .7, 0); L.new(v_.outputs[0], mp.inputs[0]); n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1; n.inputs["Detail"].default_value = det; n.inputs["Roughness"].default_value = .58; n.inputs["Distortion"].default_value = .35; L.new(mp.outputs[0], n.inputs["Vector"]); q = N.new("ShaderNodeMapRange"); q.interpolation_type = "SMOOTHSTEP"; q.inputs["From Min"].default_value = lo; q.inputs["From Max"].default_value = hi; q.inputs["To Max"].default_value = most; L.new(n.outputs[0], q.inputs[0]); m = N.new("ShaderNodeMix"); m.data_type = "RGBA"; L.new(q.outputs[0], m.inputs[0]); L.new(col, m.inputs[6]); m.inputs[7].default_value = (*tint, 1); col = m.outputs[2]
    see = N.new("ShaderNodeBackground"); L.new(col, see.inputs[0]); lp = N.new("ShaderNodeLightPath"); mx = N.new("ShaderNodeMixShader"); L.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); L.new(bg.outputs[0], mx.inputs[1]); L.new(see.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], next(n for n in N if n.type == "OUTPUT_WORLD").inputs[0])
sun = lamp("SUN", "sun", energy=5.6, angle=math.radians(.6), color=lin("#ffe0b0")); sun.rotation_euler = Vector((-.66, .6, .46)).to_track_quat("Z", "Y").to_euler()
H = round(args.w * (HIGH - LOW) / (2 * WIDE) / 2) * 2; cd = bpy.data.cameras.new("cam"); cam = put(bpy.data.objects.new("cam", cd)); S.camera = cam; cd.sensor_fit = "HORIZONTAL"; cd.angle_x = 2 * math.atan(WIDE); cd.shift_y = ((LOW + HIGH) / 2 - SINK) / (2 * WIDE); cd.clip_start, cd.clip_end = .5, 60000; cam.rotation_euler = Vector((-1, 0, 0)).to_track_quat("Z", "Y").to_euler()
w.cycles.sampling_method = "NONE"
THICK, AIR = 15000, (.80, .77, .68)  # the air: everything goes a little paler with every kilometre, in the material itself
for m in bpy.data.materials:
    if not m.use_nodes or m.name == "far pane": continue
    N, L = m.node_tree.nodes, m.node_tree.links; o = next((n for n in N if n.type == "OUTPUT_MATERIAL"), None)
    if not o or not o.inputs[0].links: continue
    m.cycles.emission_sampling = "NONE"  # it's haze: without this, every leaf in town is taken for a lamp
    was = o.inputs[0].links[0].from_socket; cam_, lp, e, x = (N.new(f"ShaderNode{k}") for k in ("CameraData", "LightPath", "Emission", "MixShader")); e.inputs[0].default_value = (*AIR, 1)
    def M_(op, a, b): n = N.new("ShaderNodeMath"); n.operation = op; [L.new(v, n.inputs[i]) if hasattr(v, "links") else setattr(n.inputs[i], "default_value", v) for i, v in enumerate((a, b))]; return n.outputs[0]
    L.new(M_("MULTIPLY", M_("SUBTRACT", 1.0, M_("POWER", math.e, M_("MULTIPLY", cam_.outputs["View Distance"], -1 / THICK))), lp.outputs["Is Camera Ray"]), x.inputs[0]); L.new(was, x.inputs[1]); L.new(e.outputs[0], x.inputs[2]); L.new(x.outputs[0], o.inputs[0])
if args.film:
    a, b = args.film; out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    for f in range(-1, 160): cam.location = (0, -travelled(max(0, f) / 24), 1.2); cam.keyframe_insert("location", frame=f)
    act = cam.animation_data.action
    for fc in (act.fcurves if hasattr(act, "fcurves") else act.layers[0].strips[0].channelbags[0].fcurves):
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    S.render.use_motion_blur = True; S.render.motion_blur_shutter = .3; S.render.use_persistent_data = True
    for f in range(a, b + 1):
        if (out / f"{f:03d}{'h' if args.half else ''}.exr").exists(): continue
        t = time.time(); S.frame_set(f, subframe=.5 if args.half else 0); render(out / f"{f:03d}{'h' if args.half else ''}.exr", H, args.w / H, args.s, bounces=(3, 2, 6)); print(f"frame {f}: {time.time() - t:.0f} s", flush=True)
else: cam.location = (0, -travelled(args.at), 1.2); render(args.out, H, args.w / H, args.s, bounces=(3, 2, 6)); print(f"done {time.time() - T0:.0f} s", flush=True)
