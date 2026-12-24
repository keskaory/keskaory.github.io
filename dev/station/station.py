"""The station, early morning: an old platform hall, sun through tall windows on the left, the K train standing on the right.

    ~/.venvs/blender/bin/python station.py OUT.exr [--view rest] [--h 400] [--s 24]       one picture
    ~/.venvs/blender/bin/python station.py DIR --view rest --film 0 176                   frames of the train coming in

Metres. You look along +y; the platform is x -3 .. 0.9 with its top at z = 0; the train's side stands at x = 1.
"""
import argparse, sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cafe"))
from kit import *
import kit
A = argparse.ArgumentParser(); A.add_argument("out"); A.add_argument("--view", default="rest"); A.add_argument("--h", type=int, default=400); A.add_argument("--s", type=int, default=24); A.add_argument("--haze", type=float, default=0); A.add_argument("--film", type=int, nargs="*"); args = A.parse_args()

WALL, EDGE, SIDE = -3.0, .9, 1.0
Y0, END, H = -11, 27, 3.75  # the hall: where it starts (behind you), where it opens out, the roof
def blocks(name, c1, c2, w, h, offset=.5, gap=.004, rough=.3, wear=.05, bump=.3, coat=0, mortar="#2a2c29"):
    """Tiles or paving: every block a little different, the joints sunk. Laid by position, on whichever face it is."""
    m = mat(name, c1, rough, coat=coat, wear=wear); N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    g = N.new("ShaderNodeNewGeometry"); s = N.new("ShaderNodeSeparateXYZ"); L.new(g.outputs["Position"], s.inputs[0]); c = N.new("ShaderNodeCombineXYZ"); L.new(s.outputs[1], c.inputs[0]); L.new(s.outputs[0 if name.startswith("paving") else 2], c.inputs[1])
    t = N.new("ShaderNodeTexBrick"); t.offset = offset; L.new(c.outputs[0], t.inputs["Vector"])
    for k, v in {"Color1": (*lin(c1), 1), "Color2": (*lin(c2), 1), "Mortar": (*lin(mortar), 1), "Scale": 1, "Mortar Size": gap, "Mortar Smooth": .3, "Brick Width": w, "Row Height": h}.items(): t.inputs[k].default_value = v
    L.new(t.outputs[0], b.inputs["Base Color"]); u = N.new("ShaderNodeBump"); u.invert = True; u.inputs["Strength"].default_value = bump; u.inputs["Distance"].default_value = .003; L.new(t.outputs["Fac"], u.inputs["Height"]); L.new(u.outputs[0], b.inputs["Normal"]); return m
paving = blocks("paving", "#77736a", "#858075", .6, .6, 0, .006, .38, .04, .5); tile = blocks("wall tile", "#1f4a40", "#2b5c50", .2, .1, .5, .004, .2, .02, .5, .5, "#131d1b")
plaster = mat("plaster", "#8f9a90", .9, scan="plaster", size=2, bump=.5); iron = mat("iron", "#1b2422", .45, .3, wear=.1); beam = mat("beams", "#23302d", .5, .2, wear=.1); planks = mat("roof boards", "#4a3323", .6, scan="walnut", size=1.1, bump=.3, wear=.1)
steel = mat("steel", "#b4b6b2", .3, 1, wear=.06); brushed = mat("train steel", "#b4b7b3", .3, 1, wear=.015); dark = mat("dark", "#0f1212", .5); rubber = mat("rubber", "#0b0c0c", .7); blue = mat("berkeley blue", "#0a3585", .35, coat=.4); stone = mat("kerb", "#8f897c", .8, scan="concrete", size=1.6, bump=.5)
ochre = mat("warning strip", "#a8761f", .7, scan="concrete", size=1.2, bump=.4, tint=1); cream = mat("laminate", "#b9b2a0", .45, coat=.2); seat = mat("seats", "#a2431a", .55, scan="wool", size=.27, bump=.5, sheen=.3); lino = mat("train floor", "#3a3c3b", .5, wear=.1); wood = mat("bench wood", "#6b4326", .45, scan="walnut", size=.6, bump=.2, wear=.1, spec=.35); brass = mat("brass", "#a8792f", .3, 1, wear=.1); ballast = mat("ballast", "#5d574d", .95, scan="concrete", size=.8, bump=1); white = mat("enamel", "#d9d6ca", .25, coat=.5)
pane = bpy.data.materials.new("pane"); pane.use_nodes = True; N, L = pane.node_tree.nodes, pane.node_tree.links; N.clear(); o = N.new("ShaderNodeOutputMaterial"); mx = N.new("ShaderNodeMixShader"); fr = N.new("ShaderNodeFresnel"); fr.inputs[0].default_value = 1.4; tr = N.new("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = (.93, .96, .94, 1); gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = .015
L.new(fr.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(gl.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0])
FONT = bpy.data.fonts.load("/System/Library/Fonts/Helvetica.ttc")
def words(text, size, m, at, turn, align="CENTER", depth=.0004):
    t = bpy.data.curves.new(text, "FONT"); t.body = text; t.size = size; t.align_x = align; t.align_y = "CENTER"; t.extrude = depth; t.font = FONT; q = put(bpy.data.objects.new(text, t), m); q.location = at; q.rotation_euler = turn; return q
AHEAD, ACROSS = (math.pi / 2, 0, 0), (math.pi / 2, 0, math.pi / 2)  # reading toward you down the platform; reading off the left wall

# ---------------------------------------------------------------- the platform
box(WALL - .3, EDGE - .2, Y0, 60, -.12, 0, paving, 0); box(EDGE - .2, EDGE, Y0, 60, -.16, .006, stone, .012); box(WALL, EDGE - .04, Y0, 60, -1.3, -.1, stone, 0)
box(.06, .66, Y0, 60, -.02, .005, ochre, .002)
dome = lathe([(.0135, 0), (.012, .004), (.008, .006), (0, .006)], ochre, (0, 0, -5), 10); far = dome.data; bpy.data.objects.remove(dome)
v, f, n0 = [], [], len(far.vertices); dv = [tuple(p.co) for p in far.vertices]; df = [tuple(p.vertices) for p in far.polygons]
for i in range(int((16 + 7) / .06)):
    for j in range(9): k = len(v); v += [(x + .12 + j * .06, y - 7 + i * .06, z + .005) for x, y, z in dv]; f += [tuple(q + k for q in p) for p in df]
mesh("domes", v, f, ochre, True)
box(EDGE, 60, Y0 - 20, 190, -1.45, -1.25, ballast, 0)
# the track, the whole length: a gravel bed with sloped shoulders, concrete ties set in it, two rails on the ties
TX, T0, T1 = 1.0 + 1.45, Y0 - 20, 190; bed = [(-1.75, -1.26), (-1.35, -1.15), (1.35, -1.15), (1.95, -1.26)]
mesh("track bed", [(TX + x, y, z) for y in (T0, T1) for x, z in bed], [(i, i + 1, i + 5, i + 4) for i in range(3)], mat("track gravel", "#5b554b", .95, scan="concrete", size=.5, bump=1.6))
v, f = [], []
for i in range(int((T1 - T0) / .62)):
    k, y = len(v), T0 + .3 + i * .62; v += [(TX + x, y + d, z) for x, d, z in ((-1.2, 0, -1.2), (1.2, 0, -1.2), (1.2, .22, -1.2), (-1.2, .22, -1.2), (-1.18, .02, -1.12), (1.18, .02, -1.12), (1.18, .2, -1.12), (-1.18, .2, -1.12))]
    f += [tuple(k + a for a in q) for q in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
mesh("ties", v, f, mat("ties", "#8a8478", .9, scan="concrete", size=.6, bump=.6))
for x in (TX - .72, TX + .72): box(x - .035, x + .035, T0, T1, -1.0, -.98, steel, .006); box(x - .01, x + .01, T0, T1, -1.1, -1.0, iron, 0); box(x - .07, x + .07, T0, T1, -1.121, -1.1, iron, 0)

# ---------------------------------------------------------------- the wall: green tile to shoulder height, plaster, tall windows
BAY, SILL, HEAD, WW, T = 3.5, 1.3, 3.2, 2.3, .32; TILE = 1.12
bays = [Y0 + .6 + i * BAY for i in range(11)]; BLANK = 3; ACROSS_X = 2.9  # the bay with the map and the bench has no window
def side(flip):  # the wall by the platform, or the wall facing it across the track
    def box(a, b, *k): return kit.box(*((ACROSS_X - b, ACROSS_X - a) if flip else (a, b)), *k)
    def mesh(n, v, f, m): return kit.mesh(n, [(ACROSS_X - x, y, z) for x, y, z in v] if flip else v, f, m)
    lo = -1.3 if flip else 0
    box(WALL - T, WALL, Y0, END, lo, SILL, plaster, 0); box(WALL - T, WALL, Y0, END, HEAD, H + .3, plaster, 0); prev = Y0
    for i, b in enumerate(bays):
        if i == BLANK or flip: continue  # no windows across the track: the sun is the only light
        w0, w1 = b + (BAY - WW) / 2, b + (BAY + WW) / 2; box(WALL - T, WALL, prev, w0, SILL, HEAD, plaster, 0); prev = w1; x = WALL - T + .08
        for a, c, d, e, t in [(w0, w0 + .05, SILL, HEAD, .03), (w1 - .05, w1, SILL, HEAD, .03), (w0, w1, SILL, SILL + .05, .03), (w0, w1, HEAD - .05, HEAD, .03), (w0, w1, 2.62, 2.67, .03)] + [(w0 + WW * k / 3 - .025, w0 + WW * k / 3 + .025, SILL, HEAD, .03) for k in (1, 2)] + [(w0 + WW * (k + .5) / 3 - .011, w0 + WW * (k + .5) / 3 + .011, SILL, HEAD, .02) for k in range(3)] + [(w0, w1, z - .011, z + .011, .02) for z in (1.75, 2.19)]: box(x - t, x + t, a, c, d, e, iron, .003)
        mesh("glass", [(x, w0, SILL), (x, w1, SILL), (x, w1, HEAD), (x, w0, HEAD)], [(0, 1, 2, 3)], pane); box(WALL - T + .05, WALL + .05, w0 - .06, w1 + .06, SILL - .045, SILL, stone, .008)
    box(WALL - T, WALL, prev, END, SILL, HEAD, plaster, 0)
    if not flip: box(WALL, WALL + .016, Y0, END, lo + .14, TILE, tile, 0); box(WALL, WALL + .035, Y0, END, TILE, TILE + .05, beam, .01); box(WALL, WALL + .03, Y0, END, lo, lo + .14, dark, .006)
side(False); side(True)
box(EDGE + .86, ACROSS_X - WALL, Y0, END, H + .16, H + .2, planks, 0); box(EDGE + .8, EDGE + .9, Y0, END, H - .1, H + .2, beam, .006); [box(EDGE + .85, ACROSS_X - WALL, Y0 + .55 + k * BAY, Y0 + .65 + k * BAY, H - .02, H + .16, beam, .004) for k in range(11)]
# the roof: boards on steel ribs, each carried by a curved bracket off the wall, a gutter beam along the edge
box(WALL - .4, EDGE + .5, Y0, END, H + .16, H + .2, planks, 0); box(EDGE + .34, EDGE + .46, Y0, END, H - .24, H + .2, beam, .006)
for i in range(11):
    y = Y0 + .6 + i * BAY; box(WALL, EDGE + .36, y - .05, y + .05, H + .0, H + .16, beam, .004); box(WALL, EDGE + .36, y - .09, y + .09, H - .015, H, beam, .003)
    box(WALL, WALL + .05, y - .07, y + .07, 2.2, H, beam, .004); tube([(WALL + .04, y, 2.35), (WALL + .3, y, 2.85), (WALL + .75, y, 3.4), (WALL + 1.4, y, H - .02)], .028, beam)
for x in (-2.2, -1.1, 0): box(x - .035, x + .035, Y0, END, H + .1, H + .16, beam, 0)
box(WALL - .4, EDGE + 4, Y0 - .3, Y0, -1.3, H + .3, dark, 0)

# ---------------------------------------------------------------- what's on it: a bench under the line map, the name, the board, a clock
by = bays[BLANK] + BAY / 2
def bench(y, L=1.9):
    x = WALL + .1
    for i, (dx, z) in enumerate([(.12, .44), (.21, .435), (.30, .432), (.39, .434), (.47, .44)]): box(x + dx - .037, x + dx + .037, y - L / 2, y + L / 2, z, z + .028, wood, .008)
    for i, (dx, z) in enumerate([(.045, .58), (.03, .68), (.015, .78)]): e = box(x + dx - .012, x + dx + .012, y - L / 2, y + L / 2, z - .038, z + .038, wood, .007); e.rotation_euler = (0, -.14, 0)
    for q in (y - L / 2 + .22, y + L / 2 - .22):
        tube([(x + .44, q, 0), (x + .4, q, .12), (x + .42, q, .3), (x + .46, q, .425)], .016, iron); tube([(x + .06, q, 0), (x + .11, q, .15), (x + .1, q, .4), (x + .045, q, .6), (x + .0, q, .84)], .016, iron); tube([(x + .06, q, .418), (x + .48, q, .418)], .014, iron)
        tube([(x + .03, q, .66), (x + .2, q, .69), (x + .42, q, .67), (x + .47, q, .58), (x + .45, q, .43)], .013, iron)
bench(by); bench(by + 2 * BAY)
ink = mat("ink", "#1b1d1d", .6)
# the line map in its case: a print lit from behind by two tubes, sunk behind glass in a steel frame
case = mat("map case", "#8f958c", .34, .25, wear=.12, coat=.3); gasket = mat("gasket", "#0a0b0b", .8); MW, MH, MZ = 1.62, .648, 1.71
def printed():
    m = bpy.data.materials.new("map print"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = .6
    t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(Path(__file__).with_name("linemap.jpg"))); L.new(t.outputs[0], b.inputs["Base Color"]); L.new(t.outputs[0], b.inputs["Emission Color"])
    uv = N.new("ShaderNodeTexCoord"); x = N.new("ShaderNodeSeparateXYZ"); L.new(uv.outputs["UV"], x.inputs[0])
    def curve(src, pts, out=None): r = N.new("ShaderNodeValToRGB"); r.color_ramp.interpolation = "EASE"; [(e := r.color_ramp.elements.new(q)) and setattr(e, "color", (v, v, v, 1)) for q, v in pts[1:-1]]; r.color_ramp.elements[0].color = (pts[0][1],) * 3 + (1,); r.color_ramp.elements[-1].color = (pts[-1][1],) * 3 + (1,); L.new(src, r.inputs[0]); return r.outputs[0]
    k = N.new("ShaderNodeMath"); k.operation = "MULTIPLY"; L.new(curve(x.outputs[1], [(0, .5), (.24, 1), (.5, .74), (.76, 1), (1, .55)]), k.inputs[0]); L.new(curve(x.outputs[0], [(0, .45), (.1, .9), (.5, 1), (.9, .88), (1, .4)]), k.inputs[1])
    g = N.new("ShaderNodeMath"); g.operation = "MULTIPLY"; g.inputs[1].default_value = MAPLIGHT; L.new(k.outputs[0], g.inputs[0]); L.new(g.outputs[0], b.inputs["Emission Strength"]); return m
MAPLIGHT = .24
clear = pane.copy(); next(n for n in clear.node_tree.nodes if n.type == "FRESNEL").inputs[0].default_value = 1.13  # treated against glare
def sheet(x, w, h, m): q = mesh("sheet", [(x, by - w / 2, MZ - h / 2), (x, by + w / 2, MZ - h / 2), (x, by + w / 2, MZ + h / 2), (x, by - w / 2, MZ + h / 2)], [(0, 1, 2, 3)], m); u = q.data.uv_layers.new(); [setattr(u.data[i], "uv", c) for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; return q
sheet(WALL + .062, MW, MH, printed()); sheet(WALL + .082, MW + .02, MH + .02, clear); box(WALL, WALL + .058, by - MW / 2 - .05, by + MW / 2 + .05, MZ - MH / 2 - .05, MZ + MH / 2 + .05, gasket, 0)
for s0, m, w, x in ((0, gasket, .014, .088), (.012, case, .048, .104)):  # the gasket, then the frame round it
    a, b = MW / 2 + s0, MH / 2 + s0; [box(WALL, WALL + x, by - a - w, by + a + w, *z, m, .006) for z in ((MZ - b - w, MZ - b), (MZ + b, MZ + b + w))]; [box(WALL, WALL + x, *y, MZ - b, MZ + b, m, .006) for y in ((by - a - w, by - a), (by + a, by + a + w))]
for dy in (-.5, .5): q = lathe([(0, .004), (.009, .004), (.011, 0)], steel, (WALL + .104, by + dy, MZ - MH / 2 - .036), 24); q.rotation_euler = (0, math.pi / 2, 0)  # its two locks
def sign(y, z=2.38):
    box(WALL + .02, WALL + .045, y - .62, y + .62, z - .13, z + .13, white, .006); [box(WALL, WALL + .022, y + a - .02, y + a + .02, z - .05, z + .05, iron, 0) for a in (-.45, .45)]
    q = lathe([(0, 0), (.08, 0)], blue, (WALL + .046, y - .48, z), 48); q.rotation_euler = (0, math.pi / 2, 0); words("K", .115, white, (WALL + .0468, y - .48, z), ACROSS); words("Berkeley", .15, ink, (WALL + .0462, y - .34, z), ACROSS, "LEFT")
sign(by, 2.42)
def board(x, y, z):  # the site lights the letters behind the glass, 1.714 by .358
    w, h = 1.86, .46; shell = mat("board shell", "#4a524f", .42, .6, wear=.12); a, b = .872, .194
    box(x - w / 2, x + w / 2, y + .006, y + .15, z - h / 2, z + h / 2, shell, .014); box(x - a, x + a, y + .003, y + .03, z - b, z + b, mat("board glass", "#050606", .12, coat=.6), 0)
    for k in ((x - w / 2, x + w / 2, z + b, z + h / 2), (x - w / 2, x + w / 2, z - h / 2, z - b)): box(k[0], k[1], y - .012, y + .02, k[2], k[3], shell, .006)
    for k in ((x - w / 2, x - a), (x + a, x + w / 2)): box(k[0], k[1], y - .012, y + .02, z - b, z + b, shell, .006)
    box(x - w / 2 - .006, x + w / 2 + .006, y - .1, y + .155, z + h / 2, z + h / 2 + .012, shell, .004)  # a hood against the sun
    for dx in (-.7, .7): tube([(x + dx, y + .07, z + h / 2), (x + dx, y + .07, H + .1)], .014, iron); q = lathe([(0, .012), (.034, .012), (.036, 0)], iron, (x + dx, y + .07, z + h / 2 + .012), 32)
board(-1.35, 1.0, 2.86)

# ---------------------------------------------------------------- the train: stainless, ribbed, a red band; a real room inside
def rrect(cy, cz, w, h, r, n=8): return [(cy + sx * (w / 2 - r) + r * math.cos(a), cz + sz * (h / 2 - r) + r * math.sin(a)) for sx, sz, a0 in [(1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)] for a in [math.radians(a0 + 90 * i / n) for i in range(n + 1)]]
def plate(outlines, x, m, thick=.012, bevel=.003):  # a sheet standing in the yz plane with holes cut in it
    c = bpy.data.curves.new("plate", "CURVE"); c.dimensions = "2D"; c.fill_mode = "BOTH"; c.extrude = thick / 2; c.bevel_depth = bevel; c.bevel_resolution = 1
    for pts in outlines:
        s = c.splines.new("POLY"); s.points.add(len(pts) - 1); s.use_cyclic_u = True
        for i, (y, z) in enumerate(pts): s.points[i].co = (y, z, 0, 1)
    o = put(bpy.data.objects.new("plate", c), m); o.matrix_world = Matrix(((0, 0, 1, x), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))); return o
rect = lambda y0, y1, z0, z1: [(y0, z0), (y1, z0), (y1, z1), (y0, z1)]
WD, DZ, SEG = 1.36, 2.06, 4.4; WINS = [(1.52, 1.18), (2.88, 1.18)]; WZ, WH = 1.42, .92; W2 = 2.9  # doorway, bay, windows, the car's width
LEAVES = []
def bay(opened, name):
    """One bay of a car: a doorway at y = 0 and the two windows after it, both sides, and the room between."""
    keep = kit.COL; col = bpy.data.collections.new(name); kit.COL = col; x = SIDE
    edge = [(-WD / 2, .0), (WD / 2, .0)]
    skin = rect(-WD / 2 - .06, SEG - WD / 2 - .06, -.55, 2.98); doorway = rrect(0, DZ / 2 - .02, WD, DZ + .04, .1); holes = [rrect(c, WZ, w, WH, .11) for c, w in WINS]
    plate([skin, doorway] + holes, x, brushed)
    for k in range(9): box(x - .02, x - .002, WD / 2 + .1, SEG - WD / 2 - .1, .06 + k * .085, .1 + k * .085, brushed, .008)
    box(x - .012, x - .005, -WD / 2 - .06, SEG - WD / 2 - .06, 2.36, 2.66, blue, .002)
    for c, w in WINS + [(None, None)]:
        r = rrect(0, DZ / 2 - .02, WD + .03, DZ + .07, .11) if c is None else rrect(c, WZ, w + .03, WH + .03, .12); s = tube([(x - .004, a, b) for a, b in r], .017, rubber, True, res=3)
    for c, w in WINS: mesh("win", [(x + .01, c - w / 2, WZ - WH / 2), (x + .01, c + w / 2, WZ - WH / 2), (x + .01, c + w / 2, WZ + WH / 2), (x + .01, c - w / 2, WZ + WH / 2)], [(0, 1, 2, 3)], pane)
    for s in (-1, 1):  # the door's two leaves, slid back into the sides when it's open
        c = s * WD / 4; w = WD / 2 - .012; parts = [plate([rect(c - w / 2, c + w / 2, .02, DZ - .02), rrect(c, 1.32, w - .22, 1.1, .07)], x + .045, brushed, .02), tube([(x + .034, a, b) for a, b in rrect(c, 1.32, w - .2, 1.12, .075)], .011, rubber, True, res=3)]
        parts.append(mesh("dw", [(x + .045, c - .24, .76), (x + .045, c + .24, .76), (x + .045, c + .24, 1.88), (x + .045, c - .24, 1.88)], [(0, 1, 2, 3)], pane))
        if opened: LEAVES.extend((q, s, q.location.y) for q in parts)
    box(x - .05, x + .06, -WD / 2, WD / 2, -.04, .012, steel, .004)
    # the roof's shoulder, the underside, the far side
    prof = [(x - .006, 2.96), (x + .01, 3.1), (x + .08, 3.24), (x + .25, 3.36), (x + .7, 3.45), (x + W2 / 2, 3.47), (x + W2 - .7, 3.45), (x + W2 - .25, 3.36), (x + W2 - .01, 3.1), (x + W2, 2.96)]; a, b = -WD / 2 - .06, SEG - WD / 2 - .06
    mesh("roof", [(px, q, pz) for q in (a, b) for px, pz in prof], [(i, i + 1, i + 11, i + 10) for i in range(9)], brushed, True); box(x + .1, x + W2 - .1, a, b, -1.05, -.5, dark, .02); box(x + .02, x + .05, a, b, -.5, -.05, dark, 0)
    plate([skin, doorway] + holes, x + W2, brushed); plate([rect(-WD / 2, WD / 2, 0, DZ), rrect(-WD / 4, 1.32, .44, 1.1, .07), rrect(WD / 4, 1.32, .44, 1.1, .07)], x + W2 - .04, brushed)
    # inside: laminate linings, a ceiling with a light strip either side of the middle, benches along the walls, poles
    for q, s in ((x + .07, 1), (x + W2 - .07, -1)): plate([rect(a, b, 0, 2.5), doorway] + holes, q, cream, .02)
    box(x + .03, x + W2 - .03, a, b, -.03, .004, lino, 0); box(x + .03, x + W2 - .03, a, b, 2.42, 2.46, cream, 0)
    for q in (x + .85, x + W2 - .85): box(q - .09, q + .09, a + .1, b - .1, 2.385, 2.42, glow("tubes", "#ffe2b8", 5.5), .01)
    for q, s in ((x + .1, 1), (x + W2 - .1, -1)):
        y0, y1 = WD / 2 + .16, SEG - WD / 2 - .28; lo, hi = sorted((q, q + s * .46)); box(lo, hi, y0, y1, .36, .46, seat, .035); lo, hi = sorted((q - s * .01, q + s * .07)); box(lo, hi, y0, y1, .46, .88, seat, .03); lo, hi = sorted((q, q + s * .38)); box(lo, hi, y0 + .05, y1 - .05, .02, .36, dark, .01)
        for yy in (y0 - .06, y1 + .06): tube([(q + s * .46, yy, .02), (q + s * .46, yy, 2.42)], .016, steel)
        tube([(q + s * .5, a, 2.08), (q + s * .5, b, 2.08)], .014, steel)
        for i in range(7): yy = y0 + .2 + i * .42; tube([(q + s * .5, yy, 2.08), (q + s * .5, yy, 1.9)], .008, rubber); tube([(q + s * .5, yy + dy, zz) for dy, zz in [(0, 1.91), (-.05, 1.86), (-.055, 1.8), (0, 1.785), (.055, 1.8), (.05, 1.86)]], .008, cream, True, res=3)
    tube([(x + W2 / 2, 0, 0), (x + W2 / 2, 0, 2.42)], .018, steel)
    kit.COL = keep; return col
shut, opened = bay(False, "bay shut"), bay(True, "bay open")
FIRST = -8.6; TRAIN = bpy.data.objects.new("train", None); COL.objects.link(TRAIN); before = set(COL.objects)
for car in range(4):
    for i in range(4):
        e = bpy.data.objects.new("bay", None); COL.objects.link(e); e.instance_type = "COLLECTION"; e.instance_collection = opened if car < 2 else shut; e.location = (0, FIRST + car * 18.3 + i * SEG, 0)
    y = FIRST + car * 18.3 + 4 * SEG - WD / 2 - .06; box(SIDE + .12, SIDE + W2 - .12, y, y + .7, -.4, 3.2, rubber, .02)

# the cab, facing you as it comes in: a dark screen in a steel face, two lamps, the line's red under the glass
y = FIRST - WD / 2 - .06; x0, x1 = SIDE, SIDE + W2; xc = (x0 + x1) / 2; box(x0, x1, y - .55, y + .02, -.5, 3.4, brushed, .16); box(x0 + .2, x1 - .2, y - .562, y - .5, 1.28, 2.5, rubber, .06); glassy = mat("screen", "#07090a", .05, coat=1); box(x0 + .26, x1 - .26, y - .57, y - .5, 1.34, 2.44, glassy, .05); box(xc - .02, xc + .02, y - .575, y - .5, 1.3, 2.48, rubber, .004)
box(x0 + .16, x1 - .16, y - .558, y - .5, .98, 1.2, blue, .01); box(x0 + .5, x1 - .5, y - .56, y - .5, 2.66, 2.92, dark, .02); words("K", .19, glow("cab k", "#5f9dff", 3), (xc - .3, y - .564, 2.79), AHEAD); words("TRAIN", .16, glow("cab sign", "#ffae42", 3), (xc + .1, y - .564, 2.79), AHEAD)
for q in (x0 + .42, x1 - .42):
    e = lathe([(0, 0), (.095, 0)], glow("lamp", "#ffe9c4", 60), (q, y - .566, .7), 40); e.rotation_euler = (math.pi / 2, 0, 0); e = lathe([(.095, 0), (.125, .012), (.13, 0)], steel, (q, y - .562, .7), 40); e.rotation_euler = (math.pi / 2, 0, 0); e = lathe([(0, 0), (.05, 0)], glow("tail", "#3a0a08", .3), (q, y - .566, .44), 32); e.rotation_euler = (math.pi / 2, 0, 0)
box(x0 + .1, x1 - .1, y - .5, y, -1.05, -.45, dark, .03); box(xc - .14, xc + .14, y - .8, y - .4, -.62, -.4, dark, .03)
for e in set(COL.objects) - before - {TRAIN}: e.parent = TRAIN

# ---------------------------------------------------------------- outside: trees past the windows, the line running out into mist
# past the hall it lets go little by little: the ribs go on, on posts, under slats that thin out; the wall drops to a parapet
for i in range(3):
    y = END + .9 + i * 2.7; box(WALL - .06, WALL + .06, y - .06, y + .06, 0, H, beam, .006); box(WALL, EDGE + .4, y - .05, y + .05, H, H + .13, beam, .004); tube([(WALL + .05, y, 2.35), (WALL + .3, y, 2.85), (WALL + .75, y, 3.4), (WALL + 1.4, y, H)], .028, beam)
box(EDGE + .34, EDGE + .46, END, END + 6.4, H - .02, H + .13, beam, .006); box(WALL - .06, WALL + .06, END, END + 6.4, H, H + .13, beam, .006)
q = END + .04
while q < END + 6.3: k = (q - END) / 6.3; w = .3 * (1 - k) ** 1.2 + .035; box(WALL - .3, EDGE + .5, q, q + w, H + .13, H + .16, planks, 0); q += w + .02 + .3 * k
box(WALL - .22, WALL, END, END + 9, 0, .92, plaster, .01); box(WALL - .26, WALL + .03, END, END + 9.03, .92, .98, stone, .01); box(WALL, WALL + .016, END, END + 9, .14, .92, tile, 0)
leaf = [leafmat("leaf a", "#75804f", "#a5a866"), leafmat("leaf b", "#5a6e4a", "#808f5c")]
for i, (x, y, h) in enumerate([(-8, -2, 6), (-9.5, 6, 7), (-8.5, 13, 6.5), (-10, 21, 7), (-6.4, 28.5, 6), (-6.9, 32.5, 6), (-6.3, 37, 5.6), (-7.2, 42, 6.4), (-6.8, 49, 6), (8.5, 6, 6), (9, 20, 7), (9, 40, 8), (9, 60, 9), (11, 74, 9), (-6, 78, 10)]): tree(x, y, h, 40 + i, leaf[i % 2], 16)
box(-60, WALL - T, -40, 60, -1.3, -.6, mat("grass", "#68744a", .95), 0); leaves([(rng.uniform(-13, -11), rng.uniform(-12, 60), rng.uniform(-.6, 1.4)) for _ in range(900)], .3, 14, .09, leaf[1])

w = bpy.data.worlds.new("sky"); S.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (*lin("#e2ddd0"), 1); bg.inputs[1].default_value = 2.1
if args.view != "passing" and not args.view.startswith("ride"): import outside; outside.sky(w, bg); outside.build(blocks, mat)
to = Vector((-.86, .27, .44)).normalized(); sun = lamp("SUN", "sun", energy=17, angle=math.radians(.6), color=lin("#ffd9a2")); sun.rotation_euler = to.to_track_quat("Z", "Y").to_euler()
fill = lamp("AREA", "behind", shape="RECTANGLE", size=4, size_y=2, energy=14, color=lin("#b9d0d2")); fill.location = (-1, Y0 + .2, 2.4); fill.rotation_euler = (math.pi / 2, 0, 0); fill.visible_glossy = False
if args.haze:
    m = bpy.data.materials.new("air"); m.use_nodes = True; N = m.node_tree.nodes; N.clear(); v = N.new("ShaderNodeVolumeScatter"); v.inputs["Density"].default_value = args.haze; v.inputs["Anisotropy"].default_value = .5; o = N.new("ShaderNodeOutputMaterial"); m.node_tree.links.new(v.outputs[0], o.inputs["Volume"]); box(WALL + .02, EDGE + .02, Y0 + .02, 70, .012, H - .02, m, 0, "air")
DOOR = FIRST + 2 * SEG; SEAT = FIRST + SEG + 2.2; MARGIN = 1.05  # the pictures reach a little past the frame, for the camera to drift in
VIEWS = {  # from, to, degrees seen up and down, width to height: repeated in js/scenes/station.js
    "rest": ((-1.0, -6.6, 1.58), (-.62, 6, 1.6), 42, 2.0), "rest-tall": ((-1.2, -6.6, 1.6), (-.55, 6, 1.75), 58, .64),
    "map": ((.3, by + .8, 1.66), (WALL, by + .8, 1.66), 39, 2.0), "map-tall": ((.1, by, .98), (WALL, by, .92), 64, .64),
    "door": ((-1.48, DOOR - 2.3, 1.4), (1.0, DOOR + .2, 1.05), 38, 2.0), "door-tall": ((-1.48, DOOR - 2.3, 1.4), (1.0, DOOR + .1, .85), 54, .64),
    "ride": ((SIDE + .5, SEAT, 1.2), (SIDE + W2, SEAT, 1.33), 40, 2.0), "ride-tall": ((SIDE + .5, SEAT, 1.2), (SIDE + W2, SEAT, 1.33), 56, .64),
    "passing": ((SIDE + W2 + 1, 0, 3.0), (60, 0, 3.0), None, 8)}
RIDING, PASSING = args.view.startswith("ride"), args.view == "passing"
FPS, IN, SWING, FAR = 24, 144, 32, 62  # frames spent coming in, frames the doors take, and how far off it starts
def at(f): return FAR * (1 - min(1, f / IN)) ** 2
def ajar(f): k = max(0, min(1, (f - IN) / SWING)); return k * k * (3 - 2 * k)
def pose(f, key=False):
    TRAIN.location.y = at(f)
    if key: TRAIN.keyframe_insert("location", index=1, frame=f)
    for q, s, y in LEAVES:
        q.location.y = y + s * (WD / 2 - .05) * (0 if RIDING else ajar(f))
        if key and f >= IN - 1: q.keyframe_insert("location", index=1, frame=f)
pose(10 ** 6)
if RIDING or PASSING:  # out on the line: no hall round it
    train = {q.name for q in TRAIN.children}
    for q in COL.objects:
        if q.type != "LIGHT" and q.name not in train and q is not TRAIN and (RIDING or q.location.x < SIDE + 6.5 and not q.name.startswith(("lea", "tr"))): q.hide_render = True
if RIDING:  # low sun through the windows behind you, the ceiling lights hardly telling
    sun.rotation_euler = Vector((-.9, .36, .27)).to_track_quat("Z", "Y").to_euler(); bg.inputs[1].default_value = 1.2
    for m in bpy.data.materials:
        if m.name.startswith("tubes"): next(n for n in m.node_tree.nodes if n.type == "EMISSION").inputs[1].default_value = .9
if PASSING:
    for q in TRAIN.children: q.hide_render = True
    sun.data.energy = 6.5; green = [leafmat(f"far leaf {i}", a, b) for i, (a, b) in enumerate((("#5d6b3f", "#8d9450"), ("#6f7a48", "#a0a35c"), ("#4c5f3f", "#74854c")))]
    for i in range(16): tree(12 + 4 * R.random(), -46 + i * 6.1 + R.uniform(-2, 2), R.uniform(5, 7.5), 200 + i, green[i % 3], 30)
    def bank(n, x0, x1, z0, z1, size, m, seed):  # foliage in rounded masses, the far ones paler with distance
        r = np.random.default_rng(seed); at = []
        for _ in range(n): c, k = (r.uniform(x0, x1), r.uniform(-50, 50), 0), r.uniform(1.2, 3); q = r.normal(size=(60, 3)); q /= np.linalg.norm(q, axis=1)[:, None]; at.append(q * (k, k * 1.3, (z1 - z0) * r.uniform(.5, 1) / 2) + (c[0], c[1], (z0 + z1) / 2 - .3))
        leaves(np.concatenate(at), .22, 9, size, m)
    bank(110, 17, 21, -1.2, 1.7, .13, green[2], 1); bank(110, 27, 34, -1.2, 2.6, .17, leafmat("mid", "#7f8a63", "#a3a878"), 2); bank(120, 50, 60, -1, 4.2, .24, leafmat("distant", "#a3a88f", "#bcbea2"), 3)
    box(5, 200, -80, 80, -1.4, -1.2, mat("meadow", "#7d7f55", .95), 0)
    walls = [mat(f"house {i}", c, .9, scan="plaster", size=2) for i, c in enumerate(("#b9ad93", "#a8998a", "#c4bba6"))]; tiles = [mat(f"roofs {i}", c, .85, scan="concrete", size=1) for i, c in enumerate(("#6f4a3c", "#5b5550"))]
    for i in range(24):
        y, x, a, h = -48 + i * 4.2 + R.uniform(-1.6, 1.6), R.uniform(36, 46), R.uniform(1.1, 1.7), R.uniform(1.5, 3); box(x, x + 6, y - a, y + a, -1.3, h, walls[i % 3], 0); mesh("gable", [(x - .4, y - a - .3, h), (x - .4, y + a + .3, h), (x + 3, y + a * .8, h + .8), (x + 3, y - a * .8, h + .8)], [(0, 1, 2, 3)], tiles[i % 2])
        for d in (-.5, .5): box(x - .03, x, y + a * d - .16, y + a * d + .16, h - .9, h - .35, iron, 0)
    for k, (x, top, c) in enumerate(((95, 6.4, "#a9b1a6"), (130, 8.0, "#bcc3bd"))):  # hills, going pale
        ys = np.linspace(-60, 60, 160); zs = top * (.62 + .2 * np.sin(ys * .07 + k * 2) + .12 * np.sin(ys * .17 + k) + .04 * np.sin(ys * .5)); mesh("hill", [(x, y, -2) for y in ys] + [(x, y, z) for y, z in zip(ys, zs)], [(i, i + 1, 161 + i, 160 + i) for i in range(159)], glow(f"hill {k}", c, .75))
p, t, up, aspect = VIEWS[args.view]; cd = bpy.data.cameras.new("cam"); cam = put(bpy.data.objects.new("cam", cd)); cam.location = p; S.camera = cam; cam.rotation_euler = (Vector(p) - Vector(t)).to_track_quat("Z", "Y").to_euler(); cd.clip_end = 20000; cd.sensor_fit = "VERTICAL"
if PASSING: cd.type = "ORTHO"; cd.sensor_fit = "HORIZONTAL"; cd.ortho_scale = 72
else: cd.angle_y = 2 * math.atan(math.tan(math.radians(up) / 2) * MARGIN)
if args.view.startswith("rest"): cd.dof.use_dof = True; cd.dof.focus_distance = 7.5; cd.dof.aperture_fstop = 8; bpy.context.view_layer.update(); outside.haze(S, cam, round(args.h * aspect), args.h, WALL, END)
if args.film is None: render(args.out, args.h, aspect, args.s, transparent=RIDING)
else:
    a, b = args.film; out = Path(args.out); out.mkdir(parents=True, exist_ok=True); [pose(f, True) for f in range(0, IN + SWING + 2)]
    S.render.use_motion_blur = True; S.render.motion_blur_shutter = .5; S.render.use_persistent_data = True
    for f in range(a, b + 1):
        if (out / f"{f:03d}.exr").exists(): continue
        S.frame_set(f); render(out / f"{f:03d}.exr", args.h, aspect, args.s)
