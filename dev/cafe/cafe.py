"""The coffee shop, built and rendered in Blender (Cycles).

    ~/.venvs/blender/bin/python cafe.py OUT.exr --view rest --only all [--h 400] [--s 24]

`--view` is where the camera stands (VIEWS, near the end; the site's js/scenes/cafe.js uses the same numbers).
`--only` renders one layer with everything else still lighting it: garden, room, things, bare (the things with
the menu gone, and its shadow with it), or all. build.py makes the whole set and develops it.

Metres. The window wall is y = 0 with the room at y < 0 and the garden at y > 0; z is up.
"""
import argparse, math, random, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector, Matrix

A = argparse.ArgumentParser(); A.add_argument("out"); A.add_argument("--h", type=int, default=400); A.add_argument("--s", type=int, default=24)
A.add_argument("--view", default="rest"); A.add_argument("--only", default="all"); A.add_argument("--nosun", action="store_true"); A.add_argument("--haze", type=float, default=.01); A.add_argument("--crop", help="x0,x1,y0,y1 as fractions, y up")
args = A.parse_args()
SCANS = Path(__file__).resolve().parents[2] / "assets/scans"
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene; COL = S.collection
R = random.Random(7)

# ---------------------------------------------------------------- materials
def lin(h): h = h.lstrip("#"); return tuple(((c / 12.92) if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)))
MATS = {}
def mat(name, color="#808080", rough=0.5, metal=0.0, scan=None, size=1.0, bump=0.0, tint=1.0, coat=0.0, wear=0.0, spec=0.5, rot=(0, 0, 0), stretch=(1, 1, 1), sheen=0.0):
    """A surface. `scan` is a photographed one laid on life-size, coloured toward `color` by `tint`;
    `wear` varies the shine in soft patches, the way handled and wiped things do."""
    if name in MATS: return MATS[name]
    m = MATS[name] = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*lin(color), 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = 0.12; b.inputs["Sheen Weight"].default_value = sheen; b.inputs["Specular IOR Level"].default_value = spec
    co = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = rot; L.new(co.outputs["Object"], mp.inputs[0])
    if scan:
        mp.inputs["Scale"].default_value = tuple(s / size for s in stretch)
        t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(SCANS / f"{scan}.webp"), check_existing=True); t.projection = "BOX"; t.projection_blend = 0.15; L.new(mp.outputs[0], t.inputs[0])
        px = np.empty(len(t.image.pixels), np.float32); t.image.pixels.foreach_get(px); mean = px.reshape(-1, 4)[:, :3].mean(0); mean = np.where(mean <= .04045, mean / 12.92, ((mean + .055) / 1.055) ** 2.4)
        k = N.new("ShaderNodeMix"); k.data_type = "RGBA"; k.blend_type = "MULTIPLY"; k.inputs[0].default_value = 1; L.new(t.outputs[0], k.inputs[6])
        k.inputs[7].default_value = (*[c / max(q, .01) * tint + (1 - tint) for c, q in zip(lin(color), mean)], 1); L.new(k.outputs[2], b.inputs["Base Color"])
        if bump: u = N.new("ShaderNodeBump"); u.inputs["Strength"].default_value = bump; u.inputs["Distance"].default_value = 0.004; L.new(t.outputs[0], u.inputs["Height"]); L.new(u.outputs[0], b.inputs["Normal"])
    if wear:
        n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 5; n.inputs["Detail"].default_value = 8; n.inputs["Roughness"].default_value = 0.65; L.new(co.outputs["Object"], n.inputs["Vector"])
        r = N.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = .3; r.inputs["From Max"].default_value = .7; r.inputs["To Min"].default_value = max(.03, rough - wear); r.inputs["To Max"].default_value = min(1, rough + wear); L.new(n.outputs[0], r.inputs[0]); L.new(r.outputs[0], b.inputs["Roughness"])
    return m
def glow(name, color, k):
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; e = N.new("ShaderNodeEmission"); e.inputs[0].default_value = (*lin(color), 1); e.inputs[1].default_value = k
    m.node_tree.links.new(e.outputs[0], next(n for n in N if n.type == "OUTPUT_MATERIAL").inputs[0]); return m

plaster = mat("plaster", "#8b9a93", 0.9, scan="plaster", size=2, bump=0.5)
ceil = mat("ceiling", "#a3a59a", 0.95, scan="plaster", size=2, bump=0.4)
oak = mat("panelling", "#3a2719", 0.42, scan="walnut", size=0.8, bump=0.25, wear=0.12)
oakdark = mat("chairs", "#24150d", 0.32, scan="walnut", size=0.5, bump=0.15, wear=0.1, coat=0.25)
tabletop = mat("table top", "#54301b", 0.5, scan="walnut", size=0.55, bump=0.06, wear=0.1, spec=0.22)
boards = mat("floor", "#4a3323", 0.38, scan="floor", size=1.7, bump=0.6, wear=0.16)
iron = mat("iron", "#15191a", 0.45, 0.6, wear=0.12); steel = mat("steel", "#b9bcba", 0.24, 1.0, wear=0.08); brass = mat("brass", "#a8792f", 0.3, 1.0, wear=0.12)
china = mat("china", "#e9e4d8", 0.16, coat=0.4); leather = mat("menu cover", "#46110f", 0.66, scan="leather", size=0.4, bump=0.5, wear=0.08, spec=0.15); foil = mat("foil", "#d9b36a", 0.28, 1.0); paper = mat("paper", "#e6dcc4", 0.9)
black = mat("black", "#0d0d0d", 0.4); marble = mat("counter top", "#8f8c84", 0.22, scan="concrete", size=2.2, tint=0.9, wear=0.08); linen = mat("cloth", "#cfc7b4", 0.95, scan="linen", size=0.27, bump=0.6, sheen=0.3)

# ---------------------------------------------------------------- shapes
LAYER = "room"
def layer(name): global LAYER; LAYER = name
def put(ob, m=None, smooth=False):
    ob["layer"] = LAYER
    COL.objects.link(ob)
    if m: ob.data.materials.append(m)
    if smooth and ob.type == "MESH": ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    return ob
def mesh(name, v, f, m, smooth=False): d = bpy.data.meshes.new(name); d.from_pydata([tuple(p) for p in v], [], f); d.update(); return put(bpy.data.objects.new(name, d), m, smooth)
def box(x0, x1, y0, y1, z0, z1, m, r=0.004, name="box"):
    cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2; a, b, c = (x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2
    v = [(sx * a, sy * b, sz * c) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    o = mesh(name, v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m); o.location = (cx, cy, cz)
    if r: e = o.modifiers.new("edge", "BEVEL"); e.width = min(r, a * .9, b * .9, c * .9); e.segments = 3; e.harden_normals = True; o.data.polygons.foreach_set("use_smooth", [True] * 6)
    return o
def lathe(profile, m, at=(0, 0, 0), n=72, name="turned"):
    v = [(r * math.cos(k / n * math.tau), r * math.sin(k / n * math.tau), z) for r, z in profile for k in range(n)]
    f = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(profile) - 1) for k in range(n)]
    o = mesh(name, v, f, m, True); o.location = at; e = o.modifiers.new("split", "EDGE_SPLIT"); e.split_angle = math.radians(38); return o
def tube(pts, r, m, closed=False, radii=None, name="tube", res=6):
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = res; c.resolution_u = 10; c.use_fill_caps = True
    s = c.splines.new("NURBS" if len(pts) > 3 else "POLY"); s.points.add(len(pts) - 1)
    for i, p in enumerate(pts): s.points[i].co = (*p, 1); s.points[i].radius = radii[i] if radii else 1
    if s.type == "NURBS": s.order_u = 4; s.use_endpoint_u = not closed
    s.use_cyclic_u = closed; return put(bpy.data.objects.new(name, c), m)
def group(objs, at, turn=0, tilt=(0, 0)):
    e = bpy.data.objects.new("group", None); COL.objects.link(e); [setattr(o, "parent", e) for o in objs]; e.location = at; e.rotation_euler = (tilt[0], tilt[1], turn); return e

# ---------------------------------------------------------------- the room
X0, X1, Y1, H = -2.9, 2.3, -5.6, 3.35          # side walls, back wall, ceiling
W0, W1, SILL, HEAD, DEEP = -1.72, 0.72, 0.86, 3.0, 0.34  # the window, and how thick the wall is
box(X0 - .2, X1 + .2, Y1 - .2, DEEP, -0.1, 0, boards, 0); box(X0 - .2, X1 + .2, Y1 - .2, DEEP, H, H + .1, ceil, 0)
for a, b, c, d in [(X0 - .2, W0, 0, H), (W1, X1 + .2, 0, H), (W0, W1, 0, SILL), (W0, W1, HEAD, H)]: box(a, b, 0, DEEP, c, d, plaster, 0)
box(X0 - .2, X0, Y1, 0, 0, H, plaster, 0); box(X1, X1 + .2, Y1, 0, 0, H, plaster, 0); box(X0, X1, Y1 - .2, Y1, 0, H, plaster, 0)
for y in (-1.5, -3.3): box(X0, X1, y - .09, y + .09, H - .2, H, oak, .008)  # beams
# tongue-and-groove to sill height, a rail over it, skirting under
RAIL = 0.9
def panel(x0, x1, along="x", at=0.0, out=-1):
    n = max(1, round((x1 - x0) / 0.094)); w = (x1 - x0) / n
    for i in range(n):
        a, b = x0 + i * w + .0012, x0 + (i + 1) * w - .0012; k = at + out * (.017 + R.uniform(0, .0012)); lo, hi = sorted((at, k))
        box(a, b, lo, hi, .1, RAIL, oak, .004) if along == "x" else box(lo, hi, a, b, .1, RAIL, oak, .004)
    for z0, z1, t in [(0, .13, .028), (RAIL, RAIL + .035, .045)]:
        lo, hi = sorted((at, at + out * t)); box(x0, x1, lo, hi, z0, z1, oak, .006) if along == "x" else box(lo, hi, x0, x1, z0, z1, oak, .006)
panel(X0, W0 - .1); panel(W1 + .1, X1); panel(W0 - .1, W1 + .1); panel(Y1, 0, "y", X0, 1); panel(Y1, 0, "y", X1, -1)
box(W0 - .1, W1 + .1, -.075, DEEP - .06, SILL - .005, SILL + .032, oak, .008, "sill")
# painted steel window: a fixed grid, heavier posts at the thirds, a transom
FY = DEEP - .1
def bar(x0, x1, z0, z1, t=.02): return box(x0, x1, FY - t, FY + t, z0, z1, iron, .003)
z0, z1, P = SILL + .03, HEAD, .05
bar(W0, W0 + P, z0, z1, .03); bar(W1 - P, W1, z0, z1, .03); bar(W0, W1, z0, z0 + P, .03); bar(W0, W1, z1 - P, z1, .03)
third = (W1 - W0) / 3; TR = 2.36
for i in (1, 2): bar(W0 + third * i - .028, W0 + third * i + .028, z0, z1, .03)
bar(W0, W1, TR - .025, TR + .025, .03)
for i in range(3): x = W0 + third * (i + .5); bar(x - .011, x + .011, z0, z1)
for z in (z0 + (TR - z0) / 3, z0 + (TR - z0) * 2 / 3): bar(W0, W1, z - .011, z + .011)
for i in (1, 2):  # a handle on each post, the same both sides: plate, spindle, lever hanging straight down the middle of it
    x, y = W0 + third * i, FY - .03; box(x - .013, x + .013, y - .005, y + .002, 1.425, 1.545, brass, .002, "handle plate")
    for z in (1.437, 1.533): tube([(x, y - .003, z), (x, y - .0075, z)], .0042, brass, name="handle screw")
    tube([(x, y - .004, 1.507), (x, y - .034, 1.507)], .0085, brass, name="handle spindle"); tube([(x, y - .03, 1.514), (x, y - .033, 1.49), (x, y - .035, 1.45), (x, y - .037, 1.4), (x, y - .043, 1.375)], .0078, brass, radii=[1.15, 1.05, .85, .95, 1.1], name="handle lever")
g = bpy.data.materials.new("pane"); g.use_nodes = True; N, L = g.node_tree.nodes, g.node_tree.links; N.clear(); o = N.new("ShaderNodeOutputMaterial"); mx = N.new("ShaderNodeMixShader"); fr = N.new("ShaderNodeFresnel"); fr.inputs[0].default_value = 1.35; tr = N.new("ShaderNodeBsdfTransparent"); gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = .01; tr.inputs[0].default_value = (.96, .985, .97, 1)
L.new(fr.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(gl.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0])
layer("glass"); mesh("glass", [(W0, FY, z0), (W1, FY, z0), (W1, FY, z1), (W0, FY, z1)], [(0, 1, 2, 3)], g)

# ---------------------------------------------------------------- furniture
layer("things")
def table(x, y, r=.38, h=.745):
    lathe([(0, h - .03), (r - .012, h - .03), (r - .003, h - .024), (r, h - .015), (r - .003, h - .006), (r - .012, h), (0, h)], tabletop, (x, y, 0), 128)
    lathe([(0, h - .03), (.13, h - .032), (.12, h - .045), (.035, h - .07), (.024, h - .12), (.024, .5), (.036, .47), (.024, .44), (.026, .2), (.045, .12), (.07, .1), (0, .09)], iron, (x, y, 0))
    for k in range(4): a = k * math.pi / 2 + .5; c, s = math.cos(a), math.sin(a); tube([(x + c * q, y + s * q, z) for q, z in [(.03, .16), (.1, .15), (.18, .1), (.24, .035), (.28, .014), (.3, .014)]], .017, iron, radii=[1.3, 1.2, 1, .9, .9, 1])
def bentwood(x, y, turn, tilt=0):
    """A bentwood café chair: a hoop back in one piece with the rear legs, a smaller hoop inside it, a cane seat."""
    o, SH, sr = [], .455, .2
    ring = lambda r, z, k=24: [(r * math.cos(i / k * math.tau), r * math.sin(i / k * math.tau) * 1.02, z) for i in range(k)]
    o.append(tube(ring(sr, SH), .0165, oakdark, True)); o.append(tube(ring(sr - .045, .225), .0095, oakdark, True))
    cane = mat("cane", "#3d2414", .5, scan="walnut", size=.5, bump=.3, wear=.1, spec=.25); o.append(lathe([(0, SH + .001), (.1, SH + .003), (sr - .008, SH + .007)], cane))
    back = [(-.17, .225, 0), (-.168, .2, .2), (-.165, .175, .44), (-.172, .19, .6), (-.178, .222, .75), (-.13, .248, .885), (0, .254, .925), (.13, .248, .885), (.178, .222, .75), (.172, .19, .6), (.165, .175, .44), (.168, .2, .2), (.17, .225, 0)]
    o.append(tube(back, .0145, oakdark, radii=[.85, 1, 1.12, 1.1, 1, 1, 1, 1, 1, 1.1, 1.12, 1, .85]))
    o.append(tube([(-.1, .172, SH), (-.104, .192, .6), (-.1, .218, .72), (-.055, .234, .805), (0, .238, .825), (.055, .234, .805), (.1, .218, .72), (.104, .192, .6), (.1, .172, SH)], .0095, oakdark))
    for sx in (-1, 1): o.append(tube([(sx * .135, -.135, SH - .01), (sx * .146, -.15, .3), (sx * .158, -.172, .12), (sx * .168, -.192, 0)], .0155, oakdark, radii=[1.1, 1, .9, .72]))
    return group(o, (x, y, 0), turn, (tilt, 0))
TX, TY, TH = -.3, -1.12, .745
table(TX, TY)
bentwood(TX - .62, TY + .1, math.radians(72)); bentwood(TX + .66, TY - .06, math.radians(-104))
# further in, another table nobody is at
table(-2.25, -1.75); bentwood(-2.3, -1.1, math.radians(8))

# the counter along the right wall: panelled front, stone top, the machine and what goes with it
CX, CY0, CY1, CT = 1.2, -3.0, -.62, 1.06
box(CX + .05, X1, CY0 + .04, CY1 - .04, 0, CT - .04, oak, .003); n = 10
for i in range(n): a = CY0 + .05 + i * (CY1 - CY0 - .1) / n; box(CX + .032, CX + .055, a + .002, a + (CY1 - CY0 - .1) / n - .002, .1, CT - .1, oak, .006)
for i in range(6): a = CX + .06 + i * .16; box(a + .002, a + .158, CY1 - .045, CY1 - .024, .1, CT - .1, oak, .006)
box(CX, X1, CY0, CY1, CT - .04, CT, marble, .008, "counter")
def machine(x, y):
    """A two-group lever-era espresso machine: steel body, cup rail, portafilters, steam wands."""
    z = CT; o = [box(-.25, .25, -.36, .36, .07, .13, steel, .02), box(-.05, .25, -.36, .36, .13, .4, steel, .03), box(-.23, .25, -.37, .37, .37, .47, steel, .035), box(-.235, -.06, -.33, .33, .128, .138, iron, .003)]
    o += [lathe([(.024, 0), (.024, .07)], iron, (sx * .19, sy * .3, 0), 20) for sx in (-1, 1) for sy in (-1, 1)]
    for s in (-.16, .16):
        o += [lathe([(0, .29), (.036, .29), (.04, .3), (.04, .38), (0, .38)], steel, (-.13, s, 0), 40), lathe([(0, .245), (.03, .248), (.037, .262), (.037, .29), (0, .29)], steel, (-.13, s, 0), 40)]
        o += [tube([(-.16, s, .275), (-.24, s, .268), (-.32, s, .255)], .011, black, radii=[.8, 1.1, 1.3]), tube([(-.13, s, .46), (-.135, s, .53), (-.16, s, .6), (-.19, s, .66)], .008, steel), lathe([(0, .66), (.014, .663), (.018, .69), (.012, .715), (0, .72)], black, (-.195, s, 0), 24)]
    for s in (-.33, .33): o.append(tube([(-.2, s, .38), (-.27, s, .33), (-.28, s, .22), (-.26, s, .15)], .005, steel))
    o += [tube([(-.21, -.34, .5), (-.21, .34, .5), (.23, .34, .5), (.23, -.34, .5), (-.21, -.34, .5)][:2], .005, steel), lathe([(0, 0), (.032, 0), (.034, .008), (.03, .012), (0, .012)], china, (-.236, 0, .42), 32)]
    o[-1].rotation_euler = (0, -math.pi / 2, 0)
    o += [tube([(-.21, q, .46), (-.21, q, .5)], .004, steel) for q in (-.335, 0, .335)]  # the cup rail stands on three posts
    for i in range(3):
        for j in range(6): o.append(cup(-.13 + i * .1, -.27 + j * .105, .472, over=True))
    return group(o, (x, y, z), 0)
def cup(x, y, z, over=False, k=1.0, handle=True, turn=0.0):
    p = [(0, .003), (.02, .003), (.0215, 0), (.024, .001), (.0245, .005), (.033, .014), (.0385, .03), (.0405, .05), (.041, .058), (.0395, .0592), (.0382, .058), (.0375, .045), (.034, .025), (.024, .0115), (0, .008)]
    o = [lathe([(r * k, h * k) for r, h in p], china, n=56)]
    if handle: o.append(tube([(.036 * k, 0, .049 * k), (.052 * k, 0, .052 * k), (.062 * k, 0, .042 * k), (.058 * k, 0, .028 * k), (.046 * k, 0, .02 * k), (.034 * k, 0, .021 * k)], .0036 * k, china))
    e = group(o, (x, y, z + (.0592 * k if over else 0)), turn or R.uniform(0, 6)); 
    if over: e.rotation_euler = (math.pi, 0, R.uniform(0, 6))
    return e
machine(1.64, -1.06)
# the grinder, its hopper half full
gx, gy = 1.66, -1.66; box(gx - .1, gx + .12, gy - .09, gy + .09, CT, CT + .34, iron, .02); lathe([(.045, .34), (.05, .37), (.085, .44), (.09, .55), (.088, .55), (.082, .44), (.04, .37)], g, (gx, gy, CT), 48); lathe([(0, .55), (.092, .55), (.092, .565), (0, .57)], black, (gx, gy, CT), 48); lathe([(0, .36), (.045, .37), (.078, .44), (0, .455)], mat("beans", "#21120a", .5), (gx, gy, CT), 40)
# two shelves on the wall behind, jars and cups
for z in (1.62, 2.02):
    box(X1 - .24, X1, -2.7, -.5, z, z + .03, oak, .004)
    for y in (-2.5, -1.6, -.7): tube([(X1 - .005, y, z - .16), (X1 - .06, y, z - .05), (X1 - .2, y, z - .008), (X1 - .23, y, z - .004)], .006, iron)
    y = -2.6
    while y < -.62:
        k = R.random(); r = R.uniform(.045, .062); h = R.uniform(.13, .22)
        if k < .45: lathe([(0, .002), (r, .002), (r, h * .82), (r * .8, h * .9), (r * .8, h), (0, h)], mat(f"jar{int(k * 9)}", ["#4a3a2a", "#6e6653", "#33413d", "#7d5a33", "#2b2320"][int(k * 9)], .25, coat=.6), (X1 - .12, y, z + .03), 40); y += r * 2 + R.uniform(.02, .07)
        elif k < .85:
            for q in range(R.randint(2, 4)): cup(X1 - .12, y, z + .03 + q * .034, k=1.05, handle=False)
            y += R.uniform(.1, .15)
        else: y += R.uniform(.1, .22)
# a shaded lamp over the counter, the one warm light in the room
lx, ly, lz = 1.5, -1.0, 1.93
lathe([(.03, .15), (.045, .14), (.06, .1), (.13, .03), (.15, 0), (.148, 0), (.127, .03), (.055, .1), (.03, .14)], mat("shade", "#1d3a33", .3, coat=.5), (lx, ly, lz), 64); tube([(lx, ly, lz + .14), (lx, ly, H)], .003, black); lathe([(0, -.03), (.02, -.022), (.029, 0), (.02, .03), (.012, .05), (0, .05)], glow("bulb", "#ffa650", 130), (lx, ly, lz + .035), 32)

# ---------------------------------------------------------------- on the table
cx, cy = TX + .17, TY + .05
lathe([(0, .004), (.03, .003), (.032, 0), (.036, 0), (.042, .004), (.066, .012), (.075, .0175), (.0755, .019), (.074, .0195), (.062, .0145), (.04, .008), (.026, .0075), (.025, .006), (0, .006)], china, (cx, cy, TH))
cup(cx, cy, TH + .0065, k=1.12, turn=-.5)
cof = mat("coffee", "#3a1c0b", .06, coat=1.0); N, L = cof.node_tree.nodes, cof.node_tree.links; b = next(n for n in N if n.type == "BSDF_PRINCIPLED"); co = N.new("ShaderNodeTexCoord"); gr = N.new("ShaderNodeVectorMath"); gr.operation = "LENGTH"; ra = N.new("ShaderNodeValToRGB"); L.new(co.outputs["Object"], gr.inputs[0]); L.new(gr.outputs["Value"], ra.inputs[0]); ra.color_ramp.elements[0].position = .034; ra.color_ramp.elements[0].color = (*lin("#321707"), 1); ra.color_ramp.elements[1].position = .0425; ra.color_ramp.elements[1].color = (*lin("#a26a34"), 1); L.new(ra.outputs[0], b.inputs["Base Color"])
lathe([(0, 0), (.034, 0), (.0415, .0002), (.0424, .0008)], cof, (cx, cy, TH + .0065 + .0525))
sp = [tube([(0, 0, .0035), (.03, 0, .0045), (.07, 0, .004), (.095, 0, .006)], .0022, steel, radii=[.8, .8, 1.2, 1.5])]
sv = [(.016 * math.cos(a) * q - .014, .0105 * math.sin(a) * q, .0012 + q * q * .0036) for q in (0.001, .35, .7, 1) for a in [i / 28 * math.tau for i in range(28)]]
sm = mesh("bowl", sv, [(i * 28 + k, i * 28 + (k + 1) % 28, (i + 1) * 28 + (k + 1) % 28, (i + 1) * 28 + k) for i in range(3) for k in range(28)], steel, True); e = sm.modifiers.new("t", "SOLIDIFY"); e.thickness = .0008; sp.append(sm); group(sp, (cx + .03, cy - .056, TH + .0135), math.radians(20), (0, 0))
# the menu, closed: board covers in worn leather, foil lettering, the pages a hair inside
def menu(x, y, z, turn, tilt=0):
    w, h = .21, .3; o = [box(-w / 2, w / 2, -h / 2, h / 2, 0, .0024, leather, .001), box(-w / 2, w / 2, -h / 2, h / 2, .0086, .011, leather, .001), box(-w / 2 + .001, w / 2 - .004, -h / 2 + .003, h / 2 - .003, .0024, .0086, paper, 0), tube([(-w / 2, -h / 2 + .001, .0055), (-w / 2, h / 2 - .001, .0055)], .0055, leather)]
    font = bpy.data.fonts.load("/System/Library/Fonts/Supplemental/Copperplate.ttc") if Path("/System/Library/Fonts/Supplemental/Copperplate.ttc").exists() else None
    for s, size, yy, sp_ in [("MENU", .046, .02, 1.1), ("PROJECTS · EXPERIENCE · RESUME", .0072, -.02, 1.12)]:
        t = bpy.data.curves.new(s, "FONT"); t.body = s; t.size = size; t.align_x = "CENTER"; t.extrude = .00012; t.space_character = sp_
        if font: t.font = font
        q = put(bpy.data.objects.new(s, t), foil); q.location = (.004, yy, .0111); o.append(q)
    f = [(-w / 2 + .016, -h / 2 + .012), (w / 2 - .01, -h / 2 + .012), (w / 2 - .01, h / 2 - .012), (-w / 2 + .016, h / 2 - .012)]
    for a, b in zip(f, f[1:] + f[:1]): o.append(tube([(*a, .0111), (*b, .0111)], .00035, foil, res=2))
    e = group(o, (x, y, z), turn); e.name = "menu"; return e
layer("menu"); MX, MY, MTURN = TX - .1, TY - .1, math.radians(-9); menu(MX, MY, TH, MTURN)

# ---------------------------------------------------------------- the garden across the way
layer("garden")
def leafmat(name, c, t):
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); o = N.new("ShaderNodeOutputMaterial"); mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = .5; d = N.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (*lin(c), 1); q = N.new("ShaderNodeBsdfTranslucent"); q.inputs[0].default_value = (*lin(t), 1)
    L.new(d.outputs[0], mx.inputs[1]); L.new(q.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0]); return m
leaf = [leafmat("leaf a", "#75804f", "#a5a866"), leafmat("leaf b", "#5a6e4a", "#808f5c")]; bark = mat("bark", "#40362c", .95, scan="concrete", size=.6, bump=1.0)
rng = np.random.default_rng(5)
def leaves(points, spread, per, size, m):
    c = np.repeat(np.asarray(points, float), per, 0); c = c + rng.normal(0, spread, c.shape) * (1, 1, .75); n = len(c)
    u = rng.normal(size=(n, 3)); u /= np.linalg.norm(u, axis=1)[:, None]; w = np.cross(u, rng.normal(size=(n, 3)) + (0, 0, 1.5)); w /= np.linalg.norm(w, axis=1)[:, None]; k = size * rng.uniform(.6, 1.2, (n, 1))
    v = np.stack([c - u * k, c + w * k * .42 - u * k * .1, c + u * k, c - w * k * .42 - u * k * .1], 1).reshape(-1, 3)
    d = bpy.data.meshes.new("leaves"); d.vertices.add(n * 4); d.vertices.foreach_set("co", v.ravel()); d.loops.add(n * 4); d.loops.foreach_set("vertex_index", np.arange(n * 4)); d.polygons.add(n); d.polygons.foreach_set("loop_start", np.arange(0, n * 4, 4)); d.update(calc_edges=True); put(bpy.data.objects.new("leaves", d), m)
def tree(x, y, h, seed, m, per=38):
    r = random.Random(seed); tips = []
    def grow(p, d, l, rad, depth):
        pts = [p]; q = Vector(p); d = Vector(d).normalized()
        for _ in range(4): d = (d + Vector((r.gauss(0, .13), r.gauss(0, .13), .05))).normalized(); q = q + d * l / 4; pts.append(tuple(q))
        tube(pts, rad, bark, radii=[1, .92, .84, .76, .66], res=3)
        if depth >= 2: tips.extend(pts[1:])
        if depth < 4:
            for i in range(3 if depth else 4): a = r.uniform(0, 6.28); s = r.uniform(.55, 1.0); nd = (d + Vector((math.cos(a) * s, math.sin(a) * s, r.uniform(-.1, .35)))).normalized(); grow(pts[-1 if i else -2], nd, l * r.uniform(.6, .8), rad * .58, depth + 1)
    grow((x, y, -.3), (r.gauss(0, .07), r.gauss(0, .07), 1), h * .24, h * .019, 0); leaves(tips, .3, per, .07, m)
layer("ground"); box(-30, 30, DEEP, 2.4, -.25, -.12, mat("path", "#8f8672", .9, scan="concrete", size=3), 0); box(-40, 40, 2.4, 40, -.3, -.13, mat("grass", "#68744a", .95), 0); layer("garden")
PARK = args.only == "garden"  # what the window shows, in full; everything else is only lit through these plainer trees
if PARK: import park; park.build(globals())
else:
    tree(-2.5, 5.6, 6.5, 3, leaf[0], 30); tree(1.9, 7.2, 7.5, 11, leaf[1], 30); tree(-.5, 10.5, 9, 21, leaf[0], 24); tree(4.6, 10, 8, 31, leaf[1], 20)
    leaves([(rng.uniform(-9, 9), 9.4 + rng.uniform(-.35, .35), rng.uniform(0, 1.0)) for _ in range(700)], .16, 26, .05, leaf[1])  # a hedge
    for i, (yy, top, n, m) in enumerate([(14, 3.0, 700, leaf[1]), (18, 6.5, 1300, leaf[0])]):  # trees behind trees, thinning toward the top so the sky comes through
        q = rng.uniform(-13, 13, n); z = top * rng.beta(1.3, 1.6, n) * (.75 + .35 * np.sin(q * 1.1 + i * 2)); leaves(np.stack([q, yy + rng.uniform(-1, 1, n), z], 1), .3, 16, .11, m)
    box(-30, 30, 22, 22.3, 0, 3.2, mat("far wall", "#e6d9bd", .9), 0)

# ---------------------------------------------------------------- the front of the shop, seen from the garden
layer("front")
F = DEEP; stucco = mat("stucco", "#cfc4ae", .92, scan="plaster", size=2, bump=.9); paintwork = mat("shopfront paint", "#1b312f", .4, wear=.12); stone = mat("stone", "#8d8778", .85, scan="concrete", size=1.6, bump=.5)
D0, D1, DH = 2.86, 3.74, 2.5; TOP = 7.4
def wall(a, b, c, d, y=F + .03, m=stucco): box(a, b, y - .05, y, c, d, m, 0)
for a, b, c, d in [(-7, W0, .8, TOP), (W0, W1, HEAD, TOP), (W1, D0, .8, TOP), (D0, D1, DH, TOP), (D1, 8, .8, TOP)]: wall(a, b, c, d)
# a painted dado with raised panels, a stone plinth under it
def dado(a, b):
    box(a, b, F - .02, F + .05, .02, .86, paintwork, .004); box(a, b, F, F + .1, .84, .885, paintwork, .008); box(a, b, F, F + .09, -.14, .06, stone, .008); n = max(1, round((b - a) / .62)); w = (b - a) / n
    for i in range(n): box(a + i * w + .06, a + (i + 1) * w - .06, F + .04, F + .064, .16, .76, paintwork, .01)
dado(-7, D0); dado(D1, 8)
box(W0 - .12, W1 + .12, F - .02, F + .13, SILL - .05, SILL + .012, stone, .01)  # the outside sill
for a, b, c, d in [(W0 - .1, W0, SILL, HEAD), (W1, W1 + .1, SILL, HEAD), (W0 - .1, W1 + .1, HEAD, HEAD + .12)]: box(a, b, F, F + .06, c, d, paintwork, .006)
# a cornice over it, and what it says, cut out of brass and stood off the board
box(W0 - .3, D1 + .3, F, F + .07, 3.2, 3.62, paintwork, .006); box(W0 - .36, D1 + .36, F, F + .2, 3.62, 3.7, paintwork, .012); box(W0 - .33, D1 + .33, F, F + .12, 3.16, 3.2, paintwork, .01)
q = bpy.data.curves.new("sign", "FONT"); q.body = "COFFEE"; q.size = .3; q.align_x = "CENTER"; q.align_y = "CENTER"; q.extrude = .012; q.bevel_depth = .002; q.space_character = 1.5; ff = Path("/System/Library/Fonts/Supplemental/Copperplate.ttc")
if ff.exists(): q.font = bpy.data.fonts.load(str(ff))
o = put(bpy.data.objects.new("sign", q), brass); o.location = ((W0 + W1) / 2, F + .09, 3.41); o.rotation_euler = (math.pi / 2, 0, math.pi)
# the door: painted frame, one tall pane with a blind half down behind it, brass pull, a worn step
box(D0, D0 + .09, F - .08, F + .06, 0, DH, paintwork, .006); box(D1 - .09, D1, F - .08, F + .06, 0, DH, paintwork, .006); box(D0 + .088, D1 - .088, F - .08, F + .058, DH - .09, DH, paintwork, .006)
for a, b, c, d in [(D0 + .09, D0 + .2, .03, DH - .09), (D1 - .2, D1 - .09, .03, DH - .09), (D0 + .2, D1 - .2, .03, .62), (D0 + .2, D1 - .2, 2.27, DH - .09)]: box(a, b, F - .07, F - .02, c, d, paintwork, .005)
mesh("door glass", [(D0 + .2, F - .045, .62), (D1 - .2, F - .045, .62), (D1 - .2, F - .045, 2.27), (D0 + .2, F - .045, 2.27)], [(0, 1, 2, 3)], g)
box(D0 + .1, D1 - .1, F - .09, F - .08, 1.5, 2.4, linen, 0); box(D0 - .1, D1 + .1, F - .6, F - .5, 0, DH, black, 0); [box(a, a + .05, F - .55, F - .03, 0, DH, black, 0) for a in (D0 - .04, D1 - .01)]; box(D0, D1, F - .55, F - .03, DH - .04, DH + .05, black, 0); box(D0, D1, F - .55, F - .03, -.05, .03, black, 0)
tube([(D0 + .145, F - .02, 1.22), (D0 + .145, F + .05, 1.2), (D0 + .145, F + .05, .95), (D0 + .145, F - .02, .93)], .009, brass)
box(D0 - .12, D1 + .12, F, F + .36, -.14, .02, stone, .02)
# upstairs: shuttered windows
for x in (-3.2, -.5, 3.3):
    box(x - .55, x + .55, F + .02, F + .14, 4.38, 4.45, stone, .008); box(x - .5, x + .5, F - .02, F + .034, 4.45, 6.0, black, 0); mesh("up", [(x - .45, F + .04, 4.5), (x + .45, F + .04, 4.5), (x + .45, F + .04, 5.95), (x - .45, F + .04, 5.95)], [(0, 1, 2, 3)], g)
    for a, b, c, d in [(x - .5, x - .44, 4.45, 6), (x + .44, x + .5, 4.45, 6), (x - .5, x + .5, 5.94, 6), (x - .03, x + .03, 4.45, 6), (x - .5, x + .5, 5.4, 5.44), (x - .5, x + .5, 4.45, 4.51)]: box(a, b, F + .03, F + .06, c, d, paintwork, .004)
    for sx in (-1, 1):
        a = x + sx * .78; box(a - .26, a + .26, F + .03, F + .06, 4.45, 6, paintwork, .004)
        for i in range(22): e = box(a - .21, a + .21, F + .055, F + .066, 4.52 + i * .064, 4.57 + i * .064, paintwork, 0); e.rotation_euler = (math.radians(24), 0, 0)
box(-7, 8, F, F + .3, TOP - .1, TOP + .06, stone, .02)
# a downpipe, a meter, a bracket lamp: the things a building collects
px = 2.45; tube([(px, F + .1, 3.05), (px, F + .1, 0)], .042, iron); tube([(px, F + .1, TOP), (px, F + .1, 3.8), (px, F + .22, 3.66), (px, F + .27, 3.4), (px, F + .2, 3.12), (px, F + .1, 3.0)], .042, iron)
for z in (.5, 1.6, 2.7, 4.6, 6.2): box(px - .06, px + .06, F + .02, F + .15, z, z + .035, iron, .004)
box(1.1, 1.36, F + .03, F + .14, 1.25, 1.62, mat("meter", "#8b908a", .6, wear=.1), .012); tube([(1.23, F + .06, 1.25), (1.23, F + .06, .885)], .011, iron); tube([(1.23, F + .06, 1.62), (1.23, F + .06, 3.16)], .011, iron)
# a slatted bench under the window
for x in (-1.35, .35):
    tube([(x, F + .56, -.12), (x, F + .55, .2), (x, F + .55, .31)], .014, iron); tube([(x, F + .2, -.12), (x, F + .2, .3)], .014, iron); box(x - .02, x + .02, F + .17, F + .6, .3, .325, iron, .003)
for i in range(5): box(-1.6, .6, F + .175 + i * .086, F + .175 + i * .086 + .07, .325, .355, mat("bench", "#6b4a2d", .6, scan="walnut", size=.7, bump=.4, wear=.1), .006)
# two pots by the door
terra = mat("terracotta", "#9a5a3c", .85, scan="plaster", size=.8, bump=.4, wear=.08); soil = mat("soil", "#2a2019", 1)
for x, k, sd in [(2.05, 1.0, 1), (4.15, 1.2, 2)]:
    lathe([(0, 0), (.13 * k, 0), (.185 * k, .3 * k), (.2 * k, .3 * k), (.205 * k, .36 * k), (.185 * k, .36 * k), (.17 * k, .31 * k), (0, .31 * k)], terra, (x, F + .42, -.12)); lathe([(0, .325 * k), (.176 * k, .325 * k)], soil, (x, F + .42, -.12)); rr = random.Random(sd); tips = []
    for i in range(9):
        a = rr.uniform(0, 6.28); d = rr.uniform(.05, .2) * k; h = rr.uniform(.55, 1.0) * k; b0 = (x + .03 * math.cos(a), F + .42 + .03 * math.sin(a), .2 * k); pts = [b0, (x + d * .4 * math.cos(a), F + .42 + d * .4 * math.sin(a), .2 * k + h * .4), (x + d * math.cos(a), F + .42 + d * math.sin(a), .2 * k + h * .75), (x + d * 1.5 * math.cos(a), F + .42 + d * 1.5 * math.sin(a), .2 * k + h)]
        tube(pts, .006, bark, radii=[1.2, 1, .7, .4], res=2); tips += [tuple(Vector(pts[j]).lerp(Vector(pts[j + 1]), q)) for j in (1, 2) for q in (.2, .5, .8, 1)]
    leaves(tips, .05, 7, .036, leaf[1])
# leaves blown against the foot of the wall
n = 150; v = np.stack([rng.uniform(-6, 7, n), F + .12 + rng.exponential(.5, n), np.full(n, -.114)], 1); leaves(v, .004, 1, .032, mat("dry leaf", "#8a6a35", .8))

# ---------------------------------------------------------------- light and camera
w = bpy.data.worlds.new("sky"); S.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (*lin("#dbe2dd"), 1); bg.inputs[1].default_value = 3.4
def lamp(kind, name, **k): d = bpy.data.lights.new(name, kind); [setattr(d, a, b) for a, b in k.items()]; return put(bpy.data.objects.new(name, d))
sun = lamp("SUN", "sun", energy=11, angle=math.radians(.6), color=lin("#ffe2b4")); az, el = math.radians(24), math.radians(41)
to = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))); sun.rotation_euler = to.to_track_quat("Z", "Y").to_euler()
port = lamp("AREA", "portal", shape="RECTANGLE", size=W1 - W0, size_y=HEAD - SILL); port.location = ((W0 + W1) / 2, DEEP + .02, (SILL + HEAD) / 2); port.rotation_euler = (-math.pi / 2, 0, 0); port.data.cycles.is_portal = True
fill = lamp("AREA", "room behind", shape="RECTANGLE", size=3, size_y=1.8, energy=48, color=lin("#b9d0d2")); fill.location = (0, Y1 + .1, 2.1); fill.rotation_euler = (math.pi / 2, 0, 0); fill.visible_glossy = False  # what light there is from the rest of the shop
# view: where from, looking at what, how much it sees up and down (degrees), how wide against its height
VIEWS = {"rest": ((.14, -3.3, 1.78), (.24, 0, 1.0), 42.55, 2.2), "rest-tall": ((-.22, -3.15, 1.8), (-.3, 0, .93), 58, .8),
         "street": ((.75, 7.2, 1.5), (.75, .34, 1.98), 37, 2.2), "street-tall": ((-.1, 7.4, 1.6), (-.1, .34, 2.2), 50, .8), "menu": ((MX, MY, 3), None, 0, .7)}
MARGIN = 1.05  # a little more than the frame, for the camera to drift in
STREET = args.view.startswith("street")
p, t, up, aspect = VIEWS[args.view]; cd = bpy.data.cameras.new("cam"); cam = put(bpy.data.objects.new("cam", cd)); cam.location = p; S.camera = cam
if t: cd.sensor_fit = "VERTICAL"; cd.angle_y = 2 * math.atan(math.tan(math.radians(up) / 2) * MARGIN); cam.rotation_euler = (Vector(p) - Vector(t)).to_track_quat("Z", "Y").to_euler()
else: cd.type = "ORTHO"; cd.sensor_fit = "VERTICAL"; cd.ortho_scale = .3; cam.rotation_euler = (0, 0, MTURN)  # the menu's cover from straight above, to wear on the live one
if not STREET and t: cd.dof.use_dof = True; cd.dof.focus_distance = (Vector(p) - Vector((TX, TY, .8))).length; cd.dof.aperture_fstop = 9 if PARK else 3.5
if STREET:  # the light out here: a tree and the next building throw their shade over the front, and the lamps are on inside
    layer("shade"); at = lambda x, z, d: Vector((x, .4, z)) + to * d; tips = []
    for x, z, d, rad, k in [(-2.7, 3.2, 4.2, 1.5, 150), (-1.0, 4.6, 4.4, 1.1, 90), (-3.6, 1.6, 4.0, 1.0, 70), (.6, 5.6, 4.6, .9, 50)]: c = at(x, z, d); tips += [(c.x + rad * R.gauss(0, .5), c.y + rad * R.gauss(0, .4), c.z + rad * R.gauss(0, .45)) for _ in range(k)]
    leaves(tips, .16, 26, .075, leaf[0]); c = at(6.7, 4.2, 9); e = box(-3, 3, -.1, .1, -7, 7, black, 0); e.location = c; e.rotation_euler = (0, math.radians(-24), 0)
    # inside, the same room as in the other picture, and the half of it that picture has its back to; a little plain light to see the walls by from out here
    from back import furnish; furnish(globals())
    for x, y, e in [(-.4, -1.9, 70), (-.3, -3.6, 50)]: lt = lamp("AREA", "inside", energy=e, size=2.2, color=lin("#f1f0e2")); lt.location = (x, y, 3.1); lt.visible_glossy = False
if args.haze:  # dust in the air, so the sun shows as it comes in
    m = bpy.data.materials.new("air"); m.use_nodes = True; N = m.node_tree.nodes; N.clear(); v = N.new("ShaderNodeVolumeScatter"); v.inputs["Density"].default_value = args.haze; v.inputs["Anisotropy"].default_value = .55; o = N.new("ShaderNodeOutputMaterial"); m.node_tree.links.new(v.outputs[0], o.inputs["Volume"]); layer("air"); box(X0 + .01, X1 - .01, Y1 + .01, -.08, .01, H - .01, m, 0, "air")
S.render.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "METAL"; pr.get_devices()
for d in pr.devices: d.use = d.type == "METAL"
C = S.cycles; C.device = "GPU"; C.samples = args.s; C.use_adaptive_sampling = True; C.adaptive_threshold = .02; C.use_denoising = True; C.denoiser = "OPENIMAGEDENOISE"; C.max_bounces = 10; C.diffuse_bounces = 6; C.transparent_max_bounces = 12; C.sample_clamp_indirect = 8; C.caustics_reflective = C.caustics_refractive = False
S.render.resolution_x = round(args.h * aspect); S.render.resolution_y = args.h; S.render.image_settings.file_format = "OPEN_EXR"; S.render.image_settings.color_depth = "16"; S.render.use_persistent_data = False
if args.crop: a = [float(q) for q in args.crop.split(",")]; S.render.use_border = S.render.use_crop_to_border = True; S.render.border_min_x, S.render.border_max_x, S.render.border_min_y, S.render.border_max_y = a
if args.only == "bare":  # only the patch of table round the menu; where it is in the frame goes beside the picture
    from bpy_extras.object_utils import world_to_camera_view as see
    bpy.context.view_layer.update(); q = [see(S, cam, Vector((MX + a, MY + b, TH))) for a in (-.2, .2) for b in (-.24, .24)]
    c = [math.floor(min(v.x for v in q) * 100) / 100, math.ceil(max(v.x for v in q) * 100) / 100, math.floor(min(v.y for v in q) * 100) / 100, math.ceil(max(v.y for v in q) * 100) / 100]
    S.render.use_border = S.render.use_crop_to_border = True; S.render.border_min_x, S.render.border_max_x, S.render.border_min_y, S.render.border_max_y = c; Path(args.out).with_suffix(".crop").write_text(" ".join(map(str, c)))
S.render.filepath = str(Path(args.out).resolve())
if args.nosun: sun.hide_render = True
if args.view == "menu": b = next(n for n in foil.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Metallic"].default_value = 0; b.inputs["Base Color"].default_value = (*lin("#e8c27a"), 1)  # foil seen square on would only mirror the dark ceiling
SHOW = {"garden": {"garden", "ground"}, "room": {"room"}, "things": {"things"}, "bare": {"things"}}
for ob in COL.objects:
    k = ob.get("layer")
    if args.only == "bare" and k == "menu": ob.hide_render = True
    if args.only in SHOW: ob.visible_camera = k in SHOW[args.only]
    if STREET and k in ("garden", "air", "shade"): ob.visible_camera = False
S.render.film_transparent = args.only in ("room", "things", "bare")
S.render.image_settings.color_mode = "RGBA" if S.render.film_transparent else "RGB"
bpy.ops.render.render(write_still=True)
