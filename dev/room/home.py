"""Home from across the street, at the end of the day: my window dark, then with the lamp on.

    ~/.venvs/blender/bin/python home.py OUTFOLDER [--view alley-off,alley-on,alley-off-tall] [--h 400] [--s 32]

A small two-storey building, brick and cream, balconies with plants, a maple by the wall. My window is the one in
room.py, seen from outside (y grows toward the street, and +x is on the left of the picture). The camera stays level
and the lens is shifted up, so upright things stay upright.
"""
import argparse, sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cafe"))
import kit; from kit import *; from street import *
A = argparse.ArgumentParser(); A.add_argument("out"); A.add_argument("--view", default="alley-on"); A.add_argument("--h", type=int, default=400); A.add_argument("--s", type=int, default=32); args = A.parse_args()
r = random.Random(12)
cream = mat("render", "#d9cdb6", .93, scan="plaster", size=3.2, bump=.25); stone = mat("stone", "#c9bda8", .85, scan="concrete", size=1.6, bump=.25)
wood = mat("wood", "#5a3a26", .5, scan="walnut", size=.8, bump=.15); soffit = mat("soffit", "#9a6a43", .6, scan="walnut", size=1.2, bump=.15); door = mat("door", "#7a4528", .45, scan="walnut", size=.7, bump=.2)
iron = mat("iron", "#22282a", .45, .4); roof = mat("roof", "#2d3033", .55, .3); clay = mat("clay", "#a9603f", .85); white = mat("glazed", "#d8d5cc", .35); char = mat("charcoal pot", "#34363a", .6); soil = mat("soil", "#2a211a", 1)
dark = mat("dark room", "#16181b", .95); walls = mat("room walls", "#d6ccb6", .92); cloth = [mat(f"curtain {i}", c, .95, scan="linen", size=.4, bump=.3) for i, c in enumerate(("#8f9ba0", "#cfc4ae", "#b9b4a6"))]
pane = bpy.data.materials.new("pane"); pane.use_nodes = True; N, L = pane.node_tree.nodes, pane.node_tree.links; N.clear(); t = N.new("ShaderNodeBsdfTransparent"); g = N.new("ShaderNodeBsdfGlossy"); g.inputs["Roughness"].default_value = .02; f = N.new("ShaderNodeFresnel"); f.inputs[0].default_value = 1.35; x = N.new("ShaderNodeMixShader"); o = N.new("ShaderNodeOutputMaterial"); L.new(f.outputs[0], x.inputs[0]); L.new(t.outputs[0], x.inputs[1]); L.new(g.outputs[0], x.inputs[2]); L.new(x.outputs[0], o.inputs[0])
# brick, laid out in the wall's own metres so the courses run on across every piece
brick = mat("brick", "#9a5a42", .88); N, L = brick.node_tree.nodes, brick.node_tree.links; b = next(n for n in N if n.type == "BSDF_PRINCIPLED"); ge = N.new("ShaderNodeNewGeometry"); sp = N.new("ShaderNodeSeparateXYZ"); co = N.new("ShaderNodeCombineXYZ"); ad = N.new("ShaderNodeMath"); bt = N.new("ShaderNodeTexBrick"); no = N.new("ShaderNodeTexNoise"); mx = N.new("ShaderNodeMix"); bu = N.new("ShaderNodeBump")
L.new(ge.outputs["Position"], sp.inputs[0]); L.new(sp.outputs[0], ad.inputs[0]); L.new(sp.outputs[1], ad.inputs[1]); L.new(ad.outputs[0], co.inputs[0]); L.new(sp.outputs[2], co.inputs[1]); L.new(co.outputs[0], bt.inputs["Vector"]); bt.inputs["Color1"].default_value = (*lin("#a5725a"), 1); bt.inputs["Color2"].default_value = (*lin("#83523f"), 1); bt.inputs["Mortar"].default_value = (*lin("#b5a48d"), 1); bt.inputs["Scale"].default_value = 1; bt.inputs["Brick Width"].default_value = .215; bt.inputs["Row Height"].default_value = .075; bt.inputs["Mortar Size"].default_value = .005; bt.inputs["Mortar Smooth"].default_value = .2
no.inputs["Scale"].default_value = 3; no.inputs["Detail"].default_value = 6; L.new(ge.outputs["Position"], no.inputs["Vector"]); mx.data_type = "RGBA"; mx.blend_type = "SOFT_LIGHT"; mx.inputs[0].default_value = .35; L.new(bt.outputs[0], mx.inputs[6]); L.new(no.outputs[0], mx.inputs[7]); L.new(mx.outputs[2], b.inputs["Base Color"]); bu.invert = True; bu.inputs["Strength"].default_value = .5; bu.inputs["Distance"].default_value = .006; L.new(bt.outputs["Fac"], bu.inputs["Height"]); L.new(bu.outputs[0], b.inputs["Normal"])

F, G = 2.06, 1.61  # the brick front, and the cream wall set back behind the balconies
TOP = 2.75; EAVE = 2.98; BX0, BX1, END = -2.75, 2.35, 19.0
W, H = 1.8, 1.37; HX, HZ = -.3, .85  # my window

def wall(x0, x1, y, m, holes):
    xs = sorted({x0, x1, *(v for h in holes for v in h[:2])}); zs = sorted({FLOOR, TOP, *(v for h in holes for v in h[2:])})
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(zs, zs[1:]):
            if not any(h[0] < (a + b) / 2 < h[1] and h[2] < (c + d) / 2 < h[3] for h in holes): box(a, b, y - .2, y, c, d, m, 0)
def curtains(a, b, z0, z1, y, drawn, m):
    for side, k in zip((0, 1), drawn):
        w = (b - a) * k + .06; x0 = a - .05 if side == 0 else b + .05 - w; n = 110; pts = [(x0 + w * i / (n - 1), y - .2 + .026 * math.sin(i / (n - 1) * w * 46 + side + .3 * math.sin(i * .21)), zz) for zz in (z0 - .03, z1 + .1) for i in range(n)]
        mesh("curtain", pts, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], m, True)
def opening(a, b, z0, z1, y, drawn, m, bars=(), rows=(), home=False, frame=.05):
    """A framed window or glass door, with the room behind it."""
    yy = y - .09
    for q in [(a, a + frame, z0, z1), (b - frame, b, z0, z1), (a, b, z0, z0 + frame), (a, b, z1 - frame, z1)]: box(q[0], q[1], yy - .035, yy + .035, q[2], q[3], wood, .005)
    for k, w in bars: c = a + (b - a) * k; box(c - w / 2, c + w / 2, yy - .025, yy + .025, z0, z1, wood, .003)
    for k in rows: c = z0 + (z1 - z0) * k; box(a, b, yy - .02, yy + .02, c - .011, c + .011, wood, .003)
    mesh("glass", [(a, yy, z0), (b, yy, z0), (b, yy, z1), (a, yy, z1)], [(3, 2, 1, 0)], pane)
    if drawn is None: return
    n = walls if home else dark; ya = y - 2.4; p, q = z0 - .85 if home else z0 - .05, z1 + .3
    box(a - .6, b + .6, ya - .05, ya, p, q, n, 0); box(a - .6, b + .6, ya, y - .21, q, q + .05, n, 0); box(a - .65, a - .6, ya, y - .21, p, q, n, 0); box(b + .6, b + .65, ya, y - .21, p, q, n, 0); box(a - .6, b + .6, ya, y - .21, p - .05, p, n, 0)
    curtains(a, b, z0 - (.3 if home else 0), z1, y - .06, drawn, m)

# ---------------------------------------------------------------- the brick part: my window, and the one below it
low = (HX - W / 2, HX + W / 2, FLOOR + .95, FLOOR + .95 + H); mine = (HX - W / 2, HX + W / 2, HZ, HZ + H)
wall(BX0, BX1, F, brick, [mine, low]); box(BX0, BX0 + .2, -4, F - .2, FLOOR, TOP, brick, 0); box(BX1 - .2, BX1, G - .2, F - .2, FLOOR, TOP, brick, 0)
opening(*mine, F, None, None, [(.25, .022), (.5, .06), (.75, .022)], (1 / 3, 2 / 3)); opening(*low, F, (.5, .47), cloth[1], [(.25, .022), (.5, .06), (.75, .022)], (1 / 3, 2 / 3))
for q in ((-2.15, -2.1, -2.6, 1.86, 0, 2.6), (2.1, 2.15, -2.6, 1.86, 0, 2.6), (-2.1, 2.1, -2.65, -2.6, 0, 2.6), (-2.1, 2.1, -2.6, 1.86, 2.6, 2.65), (-2.1, 2.1, -2.6, 1.86, -.05, 0)): box(*q, walls if q[4] == 0 or q[4] > 0 else mat("my floor", "#6a5240", .5), 0)
for x0, x1 in ((-1.86, -1.25), (.62, 1.1)): n = 140; pts = [(x0 + (x1 - x0) * i / (n - 1), 1.8 + .03 * math.sin(i / (n - 1) * 7 * math.tau), z) for z in (.04, 2.35) for i in range(n)]; mesh("my curtain", pts, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], cloth[0], True)
for a, b, c, d in (mine, low): box(a - .1, b + .1, F - .05, F + .09, c - .08, c, stone, .008); box(a - .14, b + .14, F - .05, F + .025, d, d + .19, stone, .006)
box(BX0 - .01, BX1 + .01, F - .1, F + .03, -.38, -.24, stone, .006); box(BX0 - .02, BX1 + .02, F - .1, F + .05, FLOOR, FLOOR + .4, stone, .008)
# ---------------------------------------------------------------- the cream part: two balconies wide, glass doors, the way in below
SL = -.2; ups = [(2.9, 5.1, SL + .06, SL + 2.25), (6.9, 9.1, SL + .06, SL + 2.25)]; entry = (3.15, 4.2, FLOOR + .15, FLOOR + 2.35); entry2 = (10.15, 11.2, FLOOR + .15, FLOOR + 2.35); win = (5.5, 7.1, FLOOR + .95, FLOOR + 2.3)
wall(BX1, END, G, cream, [*ups, entry, entry2, win])
opening(*ups[0], G, (.3, .14), cloth[1], [(.5, .07)]); opening(*ups[1], G, (.5, .5), cloth[2], [(.5, .07)]); opening(*win, G, (.3, .34), cloth[1], [(.5, .06)], (.5,), True)
neighbour = lamp("POINT", "neighbour", energy=34, color=lin("#ff9a4c"), shadow_soft_size=.15); neighbour.location = (6.3, G - 1.3, FLOOR + 2.1)
for a, b, c, d in (entry, entry2):
    box(a, b, G - .16, G - .1, c, d, door, .004); [box(q[0], q[1], G - .2, G + .02, q[2], q[3], wood, .006) for q in ((a - .07, a, c, d + .07), (b, b + .07, c, d + .07), (a, b, d, d + .07))]
    for i in range(1, 6): box(a + (b - a) * i / 6 - .006, a + (b - a) * i / 6 + .006, G - .101, G - .096, c, d, wood, 0)
    tube([(b - .12, G - .04, c + .85), (b - .12, G - .04, c + 1.35)], .014, iron); [tube([(b - .12, G - .1, z), (b - .12, G - .04, z)], .009, iron) for z in (c + .9, c + 1.3)]
    box(a - .35, b + .35, G, F + .55, FLOOR, FLOOR + .15, stone, .012)
    # a small lamp beside the door
    lx = b + .34; lz = FLOOR + 1.95; box(lx - .05, lx + .05, G, G + .03, lz - .1, lz + .1, iron, .004); tube([(lx, G + .02, lz + .06), (lx, G + .12, lz + .06)], .01, iron); lathe([(0, .11), (.075, .1), (.08, .085)], iron, (lx, G + .12, lz)); lathe([(0, -.1), (.05, -.09), (.062, 0), (.055, .085)], glow("porch", "#ffc27a", 5), (lx, G + .12, lz))
    porch = lamp("POINT", "porch", energy=9, color=lin("#ffb468"), shadow_soft_size=.07); porch.location = (lx, G + .28, lz - .02)
# the balcony: a slab carried out of the wall, a thin rail with a wooden top
Y1 = F + .75; box(BX1, END, G, Y1, SL - .14, SL, stone, .01)
for z in (SL + .1, SL + .93): box(BX1, END, Y1 - .075, Y1 - .045, z, z + .025, iron, .003)
box(BX1, END, Y1 - .095, Y1 - .025, SL + .955, SL + .995, wood, .008)
for i in range(int((END - BX1) / .115)): q = BX1 + .06 + i * .115; box(q - .006, q + .006, Y1 - .066, Y1 - .054, SL + .12, SL + .935, iron, 0)
for q in np.arange(BX1 + .02, END, 1.84): box(q - .018, q + .018, Y1 - .078, Y1 - .042, SL, SL + .96, iron, .003)
for z in (SL + .1, SL + .93): box(BX1, BX1 + .025, F, Y1 - .05, z, z + .025, iron, 0)
for y in np.arange(F + .1, Y1 - .08, .115): box(BX1 + .006, BX1 + .018, y - .006, y + .006, SL, SL + .935, iron, 0)
box(BX1, BX1 + .06, F, Y1 - .03, SL + .955, SL + .995, wood, .006)
box(5.92, 6.0, G, Y1 - .1, SL, SL + 1.9, wood, .006)  # between the two neighbours
# ---------------------------------------------------------------- the roof: a deep wooden eave, a dark edge
box(BX0 - .75, END, -5, F + 1.05, TOP, TOP + .05, soffit, 0); box(BX0 - .78, END, -5, F + 1.09, TOP + .05, EAVE + .03, roof, .012)
for q in np.arange(BX0 - .6, END, .62): box(q - .035, q + .035, G - .2, F + 1.02, TOP - .1, TOP, soffit, .004)
gut = tube([(BX0 - .78, F + 1.14, EAVE - .06), (END, F + 1.14, EAVE - .06)], .06, roof); q = BX1 + .13
tube([(q, F + 1.13, EAVE - .1), (q, F + 1.1, TOP - .1), (q, G + .3, TOP - .32), (q, G + .07, TOP - .5), (q, G + .07, TOP - .8), (q, G + .07, SL)], .036, roof)

# ---------------------------------------------------------------- green things
gr = greens(); red = reds(); amber = red[2]
def pot(x, y, z, rad, h, m): lathe([(0, 0), (rad * .72, 0), (rad * .96, h * .9), (rad, h * .9), (rad, h), (rad * .9, h), (rad * .88, h * .88)], m, (x, y, z), 40); lathe([(rad * .9, h * .9), (0, h * .92)], soil, (x, y, z), 24)
def bush(x, y, z, rad, h, m, n=60, size=.045): p = [(x + r.gauss(0, rad * .5), y + r.gauss(0, rad * .45), z + h * (.12 + .85 * r.random() ** .8)) for _ in range(n)]; [tube([(x, y, z - .02), (x + (q[0] - x) * .4, y + (q[1] - y) * .4, z + (q[2] - z) * .6), q], .004, bark, res=2) for q in p[::4]]; leaves(p, .035, 9, size, m)
def blades(x, y, z, h, m, n=13, wide=.02, lean=.35):
    for i in range(n):
        a = r.uniform(0, 6.28); l = h * r.uniform(.65, 1.05); s = lean * r.uniform(.3, 1); k = 7; u = (-math.sin(a), math.cos(a)); v = []
        for j in range(k): t = j / (k - 1); c = (x + math.cos(a) * s * l * t * t, y + math.sin(a) * s * l * t * t, z + l * t * (1 - .35 * s * t)); w = wide * (1 - t ** 2.2) + .001; v += [(c[0] + u[0] * w, c[1] + u[1] * w, c[2]), (c[0] - u[0] * w, c[1] - u[1] * w, c[2])]
        mesh("blade", v, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(k - 1)], m, True)
B = Y1 - .3
for x, rad, h, m, kind in ((2.75, .15, .27, clay, "bush"), (3.2, .12, .2, white, "blade"), (4.55, .19, .34, char, "tall"), (5.2, .13, .22, clay, "bush"), (5.6, .15, .26, white, "blade"), (6.4, .16, .28, clay, "bush"), (7.7, .2, .36, char, "tall"), (8.4, .13, .22, clay, "blade")):
    pot(x, B, SL, rad, h, m)
    if kind == "bush": bush(x, B, SL + h, rad * 1.7, .5, r.choice(gr), 70)
    elif kind == "blade": blades(x, B, SL + h * .9, .62, r.choice(gr[:2]))
    else: bush(x, B, SL + h + .35, .3, .95, gr[1], 120, .06); tube([(x, B, SL + h * .9), (x + .02, B, SL + h + .5), (x, B, SL + h + .9)], .014, bark)
def trail(x, n=5):  # something hanging through the rail
    for _ in range(n): x0 = x + r.uniform(-.25, .25); l = r.uniform(.25, .7); p = [(x0 + r.gauss(0, .02), Y1 - .02 + .03 * math.sin(j), SL + .3 - l * j / 6 * 1.2) for j in range(7)]; tube([(x0, B, SL + .3), *p], .003, bark, res=2); leaves(p, .025, 9, .035, gr[2])
trail(2.75); trail(6.4, 6)
for x, rad, h, m, kind in ((2.75, .2, .36, char, "tall"), (4.95, .17, .3, clay, "bush")):
    pot(x, F + .28, FLOOR, rad, h, m); bush(x, F + .28, FLOOR + h, .26 if kind == "bush" else .3, .55 if kind == "bush" else 1.0, gr[0 if kind == "bush" else 1], 110, .05)
# the ivy: it starts at the ground on the outer corner and climbs, keeping off the glass
def clear(x, z): return BX0 < x < BX1 - .05 and FLOOR < z < TOP - .12 and not any(a - .13 < x < b + .13 and c - .1 < z < d + .2 for a, b, c, d in (mine, low))
pts = []
def climb(x, z, a, l, d):
    p = [(x, F + .012, z)]
    for _ in range(int(l / .07)):
        a += r.gauss(0, .22); a += (math.pi / 2 - a) * .07; x2, z2 = x + math.cos(a) * .07, z + math.sin(a) * .07
        if not clear(x2, z2): a = math.pi - a if r.random() < .5 else math.pi / 2 + r.uniform(-.5, .5); continue
        x, z = x2, z2; p.append((x, F + .012, z)); pts.append((x, z))
        if d < 3 and r.random() < .1: climb(x, z, a + r.choice((-1, 1)) * r.uniform(.5, 1.2), l * r.uniform(.3, .55), d + 1)
    if len(p) > 3: tube(p, .007 / (d + 1) + .002, bark, res=2)
for x in (-2.65, -2.5, -2.35, -2.15, -1.9, -1.6): climb(x, FLOOR + .3, 1.6 + r.uniform(-.1, .15), r.uniform(4.2, 6.8), 0)
P = np.asarray(pts); n = len(P) * 5; P = np.repeat(P, 5, 0) + rng.normal(0, .06, (n, 2)); keep = [clear(*p) for p in P]; P = P[keep]
star = np.array([(0, -.5), (.34, -.42), (.5, .02), (.27, .1), (0, .62), (-.27, .1), (-.5, .02), (-.34, -.42)])
for k, (m, lo, hi) in enumerate(((gr[1], 0, .42), (gr[0], .42, .7), (gr[2], .7, .86), (amber, .86, 1))):
    u = rng.random(len(P)); q = P[(u >= lo) & (u < hi)]; v = []; f = []
    for px, pz in q:
        s = r.uniform(.055, .1); a = r.gauss(math.pi, .5); tx, tz = r.gauss(0, .35), r.uniform(.1, .7); base = len(v); y = F + .02 + r.random() * .06; ca, sa = math.cos(a), math.sin(a)
        for i, j in star: i, j = i * s, j * s; i, j = i * ca - j * sa, i * sa + j * ca; v.append((px + i, y + i * tx - j * tz * .6 + .02, pz + j))
        f.append(tuple(range(base, base + 8)))
    mesh("ivy", v, f, m)
# ---------------------------------------------------------------- by the door: letterboxes, flowers under the window, a vine, a bicycle
tin = mat("letterbox", "#5d6f68", .4, .3); brass = mat("brass", "#b08a4a", .3, .9)
for i in range(2):
    for j in range(2): x, z = 4.82 + i * .29, FLOOR + 1.12 + j * .24; box(x, x + .27, G, G + .11, z, z + .22, tin, .006); box(x + .05, x + .22, G + .108, G + .114, z + .15, z + .165, iron, 0); box(x + .125, x + .145, G + .108, G + .118, z + .05, z + .075, brass, .002)
lilac = [leafmat("lilac", "#a48fc4", "#c7b2e0"), leafmat("cream flower", "#e8e0cf", "#f3e6c8"), leafmat("blue flower", "#7f8fc0", "#a6b4dc")]
def heads(x, y, z, rad, h, n, size, ms):  # round flower heads, each one a ball of petals
    for _ in range(n):
        a = r.uniform(.1, 3.04); k = rad * r.uniform(.55, 1.15); c = np.array((x + math.cos(a) * k, y + math.sin(a) * k * .8, z + h * r.uniform(.5, 1.08))); d = rng.normal(size=(130, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; leaves(c + d * size, .004, 1, max(.024, size * .42), r.choice(ms))
a, b, c, d = win; box(a - .08, b + .08, G, G + .27, c - .26, c - .05, wood, .006); box(a - .05, b + .05, G + .03, G + .24, c - .07, c - .045, soil, 0)
for x in (a + .2, b - .2): box(x - .015, x + .015, G, G + .24, c - .29, c - .26, iron, 0); tube([(x, G, c - .5), (x, G + .22, c - .275)], .009, iron)
for i in range(9): x = a + .02 + i * (b - a - .04) / 8; bush(x, G + .15, c - .05, .13, .2, gr[i % 3], 30, .035); heads(x, G + .17, c - .05, .12, .26, 3, .042, lilac[:2] if i % 3 else lilac[2:])
for x, y, w, h, ms in ((5.15, G + .42, .34, .85, lilac[:1]), (5.85, G + .5, .3, .62, lilac[1:2]), (6.55, G + .45, .36, .78, lilac[2:]), (9.55, G + .5, .36, .9, lilac[1:2])): bush(x, y, FLOOR, w, h, gr[1], 190, .06); heads(x, y + .04, FLOOR, w * .8, h, 17, .078, ms)
# the vine: up the wall at the left, then along under the balcony and over its edge
vine = []
def run(p, a, l, d, y=G + .02):
    x, z = p; q = [(x, y, z)]
    for _ in range(int(l / .08)):
        a += r.gauss(0, .2); a += ((math.pi / 2 if z < SL - .55 else math.pi) - a) * .1; x += math.cos(a) * .08; z = min(z + math.sin(a) * .08, SL - .17)
        if a_in(x, z): break
        q.append((x, y + .02 * abs(math.sin(x * 9)), z)); vine.append((x, z))
        if d < 3 and r.random() < .11: run((x, z), a + r.choice((-1, 1)) * r.uniform(.4, 1.1), l * r.uniform(.3, .5), d + 1)
    if len(q) > 3: tube(q, .012 / (d + 1) + .003, bark, res=2)
def a_in(x, z): return any(a - .12 < x < b + .12 and c - .3 < z < d + .12 for a, b, c, d in (win, entry, entry2)) or x < 2.5
for x in (8.95, 9.1, 9.3, 9.5): run((x, FLOOR), 1.7, r.uniform(5.5, 8.5), 0)
V = np.asarray(vine); V = np.repeat(V, 4, 0) + rng.normal(0, .075, (len(V) * 4, 2)); V = np.array([v for v in V if not a_in(*v) and v[1] < SL - .12]); at = np.stack([V[:, 0], G + .05 + rng.random(len(V)) * .1, V[:, 1]], 1)
for k in range(3): leaves(at[k::3], .03, 2, .058, (gr[0], gr[1], gr[1])[k])
fl = at[rng.random(len(at)) < .1] + (0, .1, 0); leaves(fl, .035, 9, .03, lilac[1])
# the bicycle, leaning on its handlebar
sage = mat("bicycle", "#1f7a74", .35, .1, coat=.5); rubber = mat("tyre", "#1d1d1e", .8); steel = mat("steel", "#b9bcbd", .25, 1.0); hide = mat("saddle", "#7a4a2a", .55); cane = mat("basket", "#a5794a", .7)
had = set(bpy.data.objects); ring = lambda cx, cz, rr, t, m, y=0: tube([(cx + rr * math.cos(k / 24 * math.tau), y, cz + rr * math.sin(k / 24 * math.tau)) for k in range(24)], t, m, closed=True)
bb, rh, fh, st, ht, hb = (0, 0, .29), (-.45, 0, .345), (.62, 0, .345), (-.17, 0, .82), (.36, 0, .88), (.40, 0, .72)
for cx, _, cz in (rh, fh):
    ring(cx, cz, .328, .017, rubber); ring(cx, cz, .305, .009, steel); tube([(cx, -.05, cz), (cx, .05, cz)], .016, steel)
    for k in range(28): q = k / 28 * math.tau; tube([(cx, .03 * (-1) ** k, cz), (cx + .305 * math.cos(q), 0, cz + .305 * math.sin(q))], .0011, steel, res=1)
    tube([(cx + .358 * math.cos(q), 0, cz + .358 * math.sin(q)) for q in np.linspace(.15 if cx < 0 else .5, 3.0, 12)], .013, sage)
for p, q, w in ((bb, st, .016), (st, ht, .014), (hb, bb, .017), (ht, hb, .019)): tube([p, q], w, sage)
for y in (-.045, .045): tube([(bb[0], y * .6, bb[2]), (rh[0], y, rh[2])], .009, sage); tube([(st[0], y * .4, st[2] - .06), (rh[0], y, rh[2])], .008, sage); tube([(hb[0], y, hb[2] - .02), (hb[0] + .1, y, .5), (fh[0], y, fh[2])], .010, sage)
tube([st, (-.2, 0, .93)], .012, steel); sd = lathe([(0, .0), (.07, .005), (.085, .03), (.06, .055), (0, .06)], hide); sd.scale = (1.55, .95, 1); sd.location = (-.2, 0, .925)
tube([ht, (.345, 0, .99)], .012, steel); tube([(.22, -.27, 1.03), (.32, -.2, 1.04), (.36, -.06, .99), (.36, .06, .99), (.32, .2, 1.04), (.22, .27, 1.03)], .011, steel)
for y in (-.27, .27): tube([(.2, y, 1.03), (.3, y * .84, 1.04)], .016, hide)
ring(0, .29, .085, .006, steel, .06); tube([(0, .07, .29), (.1, .08, .16)], .009, steel); tube([(0, -.07, .29), (-.1, -.08, .42)], .009, steel); box(.06, .15, .08, .17, .145, .165, rubber, .004); box(-.15, -.06, -.17, -.08, .41, .43, rubber, .004)
for z, w in ((.76, .13), (.83, .14), (.90, .15), (.97, .16)): tube([(.60 - w * .9, -w, z), (.60 + w * .9, -w, z), (.60 + w * .9, w, z), (.60 - w * .9, w, z), (.60 - w * .9, -w, z)][:2], .007, cane); tube([(.60 + w * .9, -w, z), (.60 + w * .9, w, z)], .007, cane); tube([(.60 + w * .9, w, z), (.60 - w * .9, w, z)], .007, cane); tube([(.60 - w * .9, w, z), (.60 - w * .9, -w, z)], .007, cane)
for k in range(9):
    u = -1 + k / 4
    for y in (-1, 1): tube([(.60 + u * .117, y * .13, .76), (.60 + u * .144, y * .16, .97)], .004, cane, res=1); tube([(.60 + y * .117, u * .13, .76), (.60 + y * .144, u * .16, .97)], .004, cane, res=1)
box(.485, .715, -.128, .128, .752, .762, cane, 0); tube([(.42, 0, .80), (.5, 0, .765)], .008, steel); [tube([(.60, y, .755), (fh[0], y * .5, fh[2])], .005, steel) for y in (-.1, .1)]
bike = group([o for o in bpy.data.objects if o not in had], (8.0, G + .43, FLOOR + .002)); bike.rotation_euler = (math.radians(9), 0, math.pi)
# the bed along the wall, the pavement, the hedge that ends the garden
grass = mat("ground", "#4d4a40", .95, scan="concrete", size=2.5, bump=.3); box(-40, 40, -30, 40, FLOOR - .2, FLOOR - .001, grass, 0); box(BX0 - .3, BX1 + .1, F + .02, F + .62, FLOOR, FLOOR + .14, stone, .01); box(BX0 - .24, BX1 + .04, F + .06, F + .56, FLOOR + .1, FLOOR + .143, soil, 0)
slab = [mat(f'paving {i}', c, .8, scan='concrete', size=1.1, bump=.35) for i, c in enumerate(('#8d8474', '#7d766a', '#988c78'))]
for j in range(9):
    x = BX0 - 3 + (j % 2) * .4
    while x < 14: w = r.uniform(.6, 1.0); y = G + .02 + j * .52; (y > F + .62 or x > BX1 + .1) and box(x, x + w - .02, y, y + .5, FLOOR - .05, FLOOR + .012 + r.uniform(0, .006), r.choice(slab), .008); x += w
for i in range(13): x = BX0 - .1 + i * .34; [lambda: bush(x, F + .3, FLOOR + .14, .24, r.uniform(.4, .72), r.choice(gr), 60, .045), lambda: blades(x, F + .3, FLOOR + .14, r.uniform(.5, .8), r.choice(gr[:2]), 16, .014, .7)][i % 3 == 1]()
box(-14, BX0 - 1.5, .2, .4, FLOOR, FLOOR + 1.35, cream, 0); box(-14, BX0 - 1.45, .14, .46, FLOOR + 1.35, FLOOR + 1.42, roof, .01)
for i, (yy, top, n, m) in enumerate([(-4, 3.4, 2600, gr[1]), (-8, 5.0, 3400, gr[1])]): leaves([(rng.uniform(-24, BX0 + 1), yy + rng.normal(0, .8), FLOOR + top * rng.random() ** .7 * (.75 + .25 * math.sin(k * .37))) for k in range(n)], .3, 34, .085, m)
street()
plant(8.6, 7.4, 11.5, 5, gr[2], 60, 1.15, .05)  # a street tree on this side, its branches over the top of the picture
n = 260; v = np.stack([rng.uniform(-6.6, 2, n), F + .3 + rng.exponential(1.1, n), np.full(n, FLOOR + .01)], 1); leaves(v, .004, 1, .045, red[0])

# ---------------------------------------------------------------- light: a low sun through the leaves, a soft evening sky
to = SUN.normalized(); sun = lamp("SUN", "sun", energy=2.3, angle=math.radians(1.3), color=lin("#ff9c5c")); sun.rotation_euler = to.to_track_quat("Z", "Y").to_euler()
w = bpy.data.worlds.new("dusk"); S.world = w; w.use_nodes = True; N, L = w.node_tree.nodes, w.node_tree.links; bg = next(n for n in N if n.type == "BACKGROUND"); co = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ"); cr = N.new("ShaderNodeValToRGB"); L.new(co.outputs["Generated"], sp.inputs[0]); L.new(sp.outputs[2], cr.inputs[0]); L.new(cr.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .6
e = cr.color_ramp.elements; e[0].position = 0; e[0].color = (*lin("#d9ab94"), 1); e[1].position = .9; e[1].color = (*lin("#2f4a70"), 1); q = e.new(.2); q.color = (*lin("#a9a6b2"), 1); q = e.new(.45); q.color = (*lin("#5f7a9c"), 1)
bulb = lamp("POINT", "my lamp", energy=250, color=lin("#ff9a48"), shadow_soft_size=.1); bulb.location = (.83, 1.45, 1.25)
shade = lathe([(0, .42), (.085, .42), (.085, 0), (0, 0)], glow("paper", "#ffab58", 8)); shade.location = (.83, 1.6, .56)

VIEWS = {False: ((-4.6, 15.2, -1.5), (1.05, .05), 8.7), True: ((-3.6, 15.2, -1.5), (-.75, .35), 9.4)}  # where it stands, the point on the front it looks at (x, z), how much height it takes in there
cd = bpy.data.cameras.new("cam"); cam = put(bpy.data.objects.new("cam", cd)); S.camera = cam; cd.sensor_fit = "VERTICAL"
for name in args.view.split(","):
    tall = name.endswith("-tall"); p, (lx, lz), take = VIEWS[tall]; d = Vector((lx - p[0], F - p[1], 0)); cam.location = p; cam.rotation_euler = (math.radians(90), 0, math.atan2(-d.x, d.y)); cd.angle_y = 2 * math.atan(take / 2 / d.length); cd.shift_y = (lz - p[2]) / take; bulb.hide_render = shade.hide_render = "off" in name
    render(Path(args.out) / f"{name}.exr", args.h, .62 if tall else 2.0, args.s); print("done", name, flush=True)
