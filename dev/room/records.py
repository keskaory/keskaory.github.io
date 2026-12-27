"""My records: four sleeves standing on a slim walnut ledge above the posters, each with its record half out.

The covers (and what shows of the labels) are cut from pictures of the records, in dev/room/records (not in the repo).
Sleeves lean on the wall at x = -2.1; y runs along it, away from the door. js/scenes/apartment.js repeats RECORDS' places.
"""
from kit import *
from record import vinyl
HERE = Path(__file__).with_name("records"); WALL, LEDGE, SIDE, DISC = -2.1, 2.0, .315, .1505
#            cover         where the sleeve and record are centred, how far out the record's middle is, its turn, its colours
RECORDS = [("pirouette", -.075, .034, 1.5, "#a30a12"), ("cigarettes", .462, .008, -1, None), ("koi", .978, .010, 2, None), ("nebula", 1.502, .008, 0, ("#c4000c", "#06070a"))]

def print_of(name, f, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = rough
    t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(HERE / f"{f}.jpg")); t.interpolation = "Cubic"; t.extension = "EXTEND"; L.new(t.outputs[0], b.inputs["Base Color"]); return m
def flat(name, pts, uv, m):
    o = mesh(name, pts, [tuple(range(len(pts)))], m); u = o.data.uv_layers.new(); [setattr(u.data[i], "uv", uv[i]) for i in range(len(pts))]; return o

def records():
    wood = mat("ledge walnut", "#5a3f2e", .42, scan="walnut", size=.7, bump=.12, wear=.08, rot=(0, 0, math.pi / 2)); y0, y1 = RECORDS[0][1] - .285, RECORDS[-1][1] + .285
    box(WALL, WALL + .062, y0, y1, LEDGE - .016, LEDGE, wood, .002); box(WALL + .054, WALL + .062, y0, y1, LEDGE + .0005, LEDGE + .010, wood, .002)  # the shelf, and the lip that keeps them on it
    box(WALL, WALL + .010, y0, y1, LEDGE + .0005, LEDGE + .03, wood, .002)
    card, dark = mat("sleeve board", "#d9d2c4", .7), mat("spindle hole", "#0b0a0a", .8); black = mat("sleeve board black", "#121212", .6)
    for i, (name, at, out, turn, color) in enumerate(RECORDS):
        o = []; a = o.append; x0 = -(SIDE + out + DISC) / 2; x1 = x0 + SIDE; T = .0042  # sleeve's sides, along the wall; its thickness
        a(box(x0, x1, 0, SIDE, 0, T, card if name == "pirouette" else black, .0009)); q = .0004; a(flat("cover", [(x0 + q, q, T + 1e-4), (x1 - q, q, T + 1e-4), (x1 - q, SIDE - q, T + 1e-4), (x0 + q, SIDE - q, T + 1e-4)], [(0, 0), (1, 0), (1, 1), (0, 1)], print_of(f"{name} cover", name, .42)))
        v = vinyl()
        if isinstance(color, tuple):  # pressed half and half: the first colour above, the second below, not quite a ruled line
            N, L = v.node_tree.nodes, v.node_tree.links; b = next(n for n in N if n.type == "BSDF_PRINCIPLED"); co = N.new("ShaderNodeTexCoord"); no = N.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 45; L.new(co.outputs["Object"], no.inputs["Vector"]); d = N.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"; d.inputs[1].default_value = (-.03, 1, 0); L.new(co.outputs["Object"], d.inputs[0])
            w = N.new("ShaderNodeMath"); w.operation = "MULTIPLY_ADD"; w.inputs[1].default_value = .003; L.new(no.outputs[0], w.inputs[0]); L.new(d.outputs["Value"], w.inputs[2]); g = N.new("ShaderNodeMapRange"); g.inputs["From Min"].default_value = .0011; g.inputs["From Max"].default_value = .0019; L.new(w.outputs[0], g.inputs[0])
            k = N.new("ShaderNodeMix"); k.data_type = "RGBA"; k.inputs[6].default_value = (*lin(color[1]), 1); k.inputs[7].default_value = (*lin(color[0]), 1); L.new(g.outputs[0], k.inputs[0]); L.new(k.outputs[2], b.inputs["Base Color"])
        elif color: b = next(n for n in v.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*lin(color), 1); b.inputs["Subsurface Weight"].default_value = .15
        c = (x1 + out, DISC, .0012); a(lathe([(0, 0), (.1495, 0), (.1505, .0008), (.1495, .0018), (.148, .0016), (.0525, .0016), (.0515, .002), (0, .002)], v, c, 160))
        k = [(math.cos(t) * .05, math.sin(t) * .05) for t in np.linspace(0, math.tau, 97)[:-1]]; s = math.radians(turn); lab = print_of(f"{name} label", f"{name}-label", .6)
        l = flat("label", [(*p, 0) for p in k], [(.5 + (p * math.cos(s) + r * math.sin(s)) * 9.9, .5 + (r * math.cos(s) - p * math.sin(s)) * 9.9) for p, r in k], lab); l.location = (c[0], c[1], c[2] + .0021); a(l)
        a(lathe([(0, 0), (.0054, 0), (.0054, .0001), (0, .0001)], dark, (c[0], c[1], c[2] + .0022), 32))
        e = bpy.data.objects.new("record", None); COL.objects.link(e); [setattr(p, "parent", e) for p in o]
        foot = .030 + .002 * (i % 2); e.matrix_world = Matrix.Translation((WALL + foot, at, LEDGE + .0008)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))) @ Matrix.Rotation(-math.asin((foot - .002) / SIDE), 4, "X")  # its foot out from the wall, its top against it
