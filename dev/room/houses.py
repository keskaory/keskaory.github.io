"""The houses straight across the street, the ones my window looks at: shingled roofs, lapped boards, sash windows,
gutters, brick chimneys. Built at life size; the camera is some 23 m away, so nothing finer than a couple of centimetres."""
from kit import *

def brick(name, a, b, mortar):  # courses laid in the wall's own metres
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; p = next(n for n in N if n.type == "BSDF_PRINCIPLED"); p.inputs["Roughness"].default_value = .92
    g = N.new("ShaderNodeNewGeometry"); s = N.new("ShaderNodeSeparateXYZ"); k = N.new("ShaderNodeMath"); c = N.new("ShaderNodeCombineXYZ"); t = N.new("ShaderNodeTexBrick"); L.new(g.outputs["Position"], s.inputs[0]); L.new(s.outputs[0], k.inputs[0]); L.new(s.outputs[1], k.inputs[1]); L.new(k.outputs[0], c.inputs[0]); L.new(s.outputs[2], c.inputs[1]); L.new(c.outputs[0], t.inputs["Vector"])
    for key, v in (("Color1", a), ("Color2", b), ("Mortar", mortar)): t.inputs[key].default_value = (*lin(v), 1)
    for key, v in (("Scale", 1), ("Brick Width", .22), ("Row Height", .075), ("Mortar Size", .007)): t.inputs[key].default_value = v
    L.new(t.outputs[0], p.inputs["Base Color"]); return m

def paint(name, color):  # house paint that's been out in the weather: a little uneven, streaked downwards
    m = mat(name, color, .7); N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == "BSDF_PRINCIPLED"); g = N.new("ShaderNodeNewGeometry"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2.2, 2.2, .5); n = N.new("ShaderNodeTexNoise"); n.inputs["Detail"].default_value = 6; r = N.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = .3; r.inputs["From Max"].default_value = .7; r.inputs["To Min"].default_value = .8; r.inputs["To Max"].default_value = 1.06
    x = N.new("ShaderNodeVectorMath"); x.operation = "SCALE"; x.inputs[0].default_value = lin(color); L.new(g.outputs["Position"], mp.inputs[0]); L.new(mp.outputs[0], n.inputs["Vector"]); L.new(n.outputs[0], r.inputs[0]); L.new(r.outputs[0], x.inputs["Scale"]); L.new(x.outputs[0], b.inputs["Base Color"]); return m

def shingles(p, u, s, width, length, tones, r, course=.17, tab=.24):
    """One slope: from the eave corner p, `u` along the eave, `s` up the roof. Each shingle lies on the one below it."""
    n = u.cross(s).normalized(); n = n if n.z > 0 else -n; v, f, which = [], [], []
    for j in range(int(length / course) + 1):
        a, b = j * course, min(length, (j + 1.25) * course); x = -r.uniform(0, tab); k0 = r.random()
        while x < width:
            e = x + tab * r.uniform(.75, 1.25); x0, x1 = max(0, x), min(width, e - .008); x = e
            if x1 - x0 < .02: continue
            low = a - r.uniform(0, .014); i = len(v); lift = .02 + r.uniform(0, .008)
            v += [p + u * q + s * w + n * h for q, w, h in ((x0, low, lift), (x1, low, lift), (x1, b, .004), (x0, b, .004), (x0, low, 0), (x1, low, 0))]
            f += [(i, i + 1, i + 2, i + 3), (i + 4, i + 5, i + 1, i)]; which += [min(len(tones) - 1, int((r.random() * .75 + k0 * .25) * len(tones)))] * 2
    o = mesh("shingles", v, f, tones[0]); [o.data.materials.append(t) for t in tones[1:]]; o.data.polygons.foreach_set("material_index", which); return o

def boards(p, u, out, z0, z1, span, m, high=.17):
    """Lapped boards from z0 to z1; span(z) says how far along `u` the wall runs at that height."""
    v, f = [], []; z = z0
    while z < z1:
        t = min(z1, z + high); (a, b), (c, d) = span(z), span(t); i = len(v); Z = Vector((0, 0, 1))
        v += [p + u * a + Z * z + out * .024, p + u * b + Z * z + out * .024, p + u * d + Z * t + out * .004, p + u * c + Z * t + out * .004, p + u * a + Z * z, p + u * b + Z * z]; f += [(i, i + 1, i + 2, i + 3), (i + 4, i + 5, i + 1, i)]; z = t
    return mesh("boards", v, f, m)

def window(p, u, out, w, h, trim, sash, glassy, dark, cloth, r):
    """A sash window standing on p (the middle of its sill): two sashes, one behind the other, curtains drawn part way."""
    turn = math.atan2(u.y, u.x); o = []; a = o.append; B = lambda x0, x1, z0, z1, d0, d1, m, e=.004: a(box(x0, x1, -d1, -d0, z0, z1, m, e))  # x along the wall, d out of it
    B(-w / 2, w / 2, 0, h, .025, .028, dark, 0); q = r.uniform(.16, .3) * w
    for s in (-1, 1):
        n = 24; x = [s * (w / 2 - .02 - q * k / n) for k in range(n + 1)]; a(mesh("curtain", [(x[k], -.04 - .008 * math.sin(k * 1.9), z) for z in (.03, h - .02) for k in range(n + 1)], [(k, k + 1, n + 2 + k, n + 1 + k) for k in range(n)], cloth, True))
    for z0, z1, d in ((0, h * .5 + .02, .062), (h * .5 - .02, h, .052)):
        B(-w / 2, w / 2, z0, z1, d, d + .002, glassy, 0); [B(*q, d, d + .018, sash, .002) for q in ((-w / 2, -w / 2 + .045, z0, z1), (w / 2 - .045, w / 2, z0, z1), (-w / 2, w / 2, z0, z0 + .045), (-w / 2, w / 2, z1 - .045, z1), (-.011, .011, z0, z1))]
    for s in (-1, 1): B(*sorted((s * w / 2, s * (w / 2 + .11))), -.02, h + .02, 0, .1, trim)
    B(-w / 2 - .14, w / 2 + .14, h + .02, h + .16, 0, .11, trim); B(-w / 2 - .17, w / 2 + .17, h + .16, h + .19, 0, .15, trim); B(-w / 2 - .16, w / 2 + .16, -.07, -.02, 0, .16, trim)
    return group(o, p, turn)

def chimney(x, y, z0, z1, m, cap, pot):
    w = .3; box(x - w, x + w, y - w, y + w, z0, z1, m, 0); [box(x - w - e, x + w + e, y - w - e, y + w + e, z1 + a, z1 + a + .075, m, .004) for e, a in ((.035, -.15), (.07, -.075))]; box(x - w - .09, x + w + .09, y - w - .09, y + w + .09, z1, z1 + .06, cap, .01)
    for s in (-1, 1): lathe([(.0, 0), (.1, 0), (.105, .04), (.09, .06), (.08, .3), (.1, .32), (.1, .36), (.075, .36), (.07, .2)], pot, (x + s * .14, y, z1 + .06), 24)

def house(x0, x1, y, ground, top, rise, front, wall, trim, tones, r, stack=None, deep=6.5, both=False):
    """`front`: its gable faces the street; otherwise the roof slopes down toward it."""
    X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)); y1 = y + deep; e = .38; W = x1 - x0
    glassy = bpy.data.materials.get("far pane") or thin(); dark = mat("indoors", "#1d1b19", .9); cloth = mat("their curtains", "#d8d0c0", .95); sash = mat("sash", "#ded8ca", .5); under = mat("soffit", "#a79f92", .85); iron = mat("vent pipe", "#6d6a66", .5)
    half = (W if front else deep) / 2; run = half + e; drop = rise * e / half; slope = math.hypot(run, rise + drop); up = (rise + drop) / slope; along = run / slope; low = top - drop
    # the solid of it, just inside the boards
    box(x0 + .01, x1 - .01, y + .01, y1 - .01, ground, top, dark, 0)
    prism = [(x0 + .01, y + .01, top), (x1 - .01, y + .01, top), ((x0 + x1) / 2, y + .01, top + rise - .03), (x0 + .01, y1 - .01, top), (x1 - .01, y1 - .01, top), ((x0 + x1) / 2, y1 - .01, top + rise - .03)] if front else [(x0 + .01, y + .01, top), (x0 + .01, y1 - .01, top), (x0 + .01, (y + y1) / 2, top + rise - .03), (x1 - .01, y + .01, top), (x1 - .01, y1 - .01, top), (x1 - .01, (y + y1) / 2, top + rise - .03)]
    mesh("loft", prism, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], dark)
    # boards: the street side, and the end that can be seen from my window
    gable = lambda w: lambda z: (0, w) if z <= top else ((z - top) / rise * w / 2, w - (z - top) / rise * w / 2)
    boards(Vector((x0, y, 0)), X, -Y, ground, top + (rise if front else 0), gable(W), wall); boards(Vector((x1, y, 0)), Y, X, ground, top + (0 if front else rise), gable(deep), wall)
    if both: boards(Vector((x0, y1, 0)), -Y, -X, ground, top + (0 if front else rise), gable(deep), wall)  # its other end too, for whoever goes past it
    for x, q in ((x0, y), (x1, y), (x1, y1)): box(x - .06, x + .06, q - .06, q + .06, ground, top, trim, .004)
    # the roof: a deck with shingles on it, boards along its edges, a ridge
    sides = [(Vector((x0 - e, y - e, low)), Y, Vector((along, 0, up))), (Vector((x1 + e, y - e, low)), Y, Vector((-along, 0, up)))] if front else [(Vector((x0 - e, y - e, low)), X, Vector((0, along, up))), (Vector((x0 - e, y1 + e, low)), X, Vector((0, -along, up)))]
    wide = (deep if front else W) + 2 * e
    for p, u, s in sides:
        p = p + Z * .1; shingles(p, u, s, wide, slope, tones, r); q = [p, p + u * wide, p + u * wide + s * slope, p + s * slope]; mesh("deck", [*q, *(k - Z * .1 for k in q)], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (3, 7, 4, 0)], under)
        for at in (0, wide): c = p + u * at; mesh("rake", [c + s * -.02 + Z * .03, c + s * slope + Z * .03, c + s * slope - Z * .17, c + s * -.02 - Z * .17], [(0, 1, 2, 3)], trim).modifiers.new("t", "SOLIDIFY").thickness = .05
    ridge = ((x0 + x1) / 2, y - e, X) if front else (x0 - e, (y + y1) / 2, Y); n = int(wide / .24)
    for i in range(n):  # half-round caps, each lapping the last
        t = i * wide / n; c = Vector((ridge[0], ridge[1] + t, top + rise + .12)) if front else Vector((ridge[0] + t, ridge[1], top + rise + .12)); a = Y if front else X; l = wide / n * 1.1; v = [c + a * q * l + ridge[2] * w + Z * (h + .012 * (1 - q)) for q in (0, 1) for w, h in ((-.13, -.045), (0, .02), (.13, -.045))]; mesh("ridge", v, [(0, 1, 4, 3), (1, 2, 5, 4)], r.choice(tones))
    if not front:  # gutter, brackets and the pipe down the corner
        gy, gz = y - e - .05, low + .03; tube([(x0 - e, gy, gz), (x1 + e, gy, gz)], .06, trim, res=4); box(x0 - e, x1 + e, y - e + .005, y - e + .03, low - .1, low + .1, trim, .003)
        px = x1 - .16; tube([(px, gy, gz), (px, gy + .02, gz - .12), (px, y - .1, gz - .42), (px, y - .07, gz - .6), (px, y - .07, ground)], .036, trim, res=4); tails = int(wide / .6); [box(x0 - e + (i + .5) * wide / tails - .025, x0 - e + (i + .5) * wide / tails + .025, y - e + .04, y, low - .02, low + .06, trim, 0) for i in range(tails)]
    # windows upstairs, and one or a slatted vent in the gable
    n = 2 if W < 5 else 3
    for j in range(n): window(Vector((x0 + W * (j + .5) / n, y, top - 1.95)), X, -Y, .92, 1.32, trim, sash, glassy, dark, cloth, r)
    for j in range(2): window(Vector((x1, y + deep * (j + .5) / 2, top - 1.95)), Y, X, .92, 1.32, trim, sash, glassy, dark, cloth, r)
    if both: [window(Vector((x0, y + deep * (j + .5) / 2, top - 1.95)), -Y, -X, .92, 1.32, trim, sash, glassy, dark, cloth, r) for j in range(2)]
    if front: window(Vector(((x0 + x1) / 2, y, top + .28)), X, -Y, .62, .8, trim, sash, glassy, dark, cloth, r)
    else:
        c = Vector((x1, (y + y1) / 2, top + rise * .42)); box(c.x, c.x + .06, c.y - .3, c.y + .3, c.z - .05, c.z + .62, trim, .003); [box(c.x + .03, c.x + .085, c.y - .24, c.y + .24, c.z + .02 + i * .07, c.z + .05 + i * .07, under, 0) for i in range(8)]
    if stack: chimney(*stack, top, top + rise + .75, brick(f"chimney {x0}", "#8a5644", "#6d4235", "#a39482"), mat("chimney cap", "#a59b8b", .9), mat("chimney pot", "#a0644a", .85))
    vx, vy = (x0 + W * .3, y + deep * .3) if front else (x0 + W * .62, y + deep * .3); tube([(vx, vy, top), (vx, vy, top + rise * .75 + .35)], .045, iron)

def thin():
    m = bpy.data.materials.new("far pane"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); t, g, f, x, o = (N.new(f"ShaderNode{k}") for k in ("BsdfTransparent", "BsdfGlossy", "Fresnel", "MixShader", "OutputMaterial")); g.inputs["Roughness"].default_value = .02; f.inputs[0].default_value = 1.55; L.new(f.outputs[0], x.inputs[0]); L.new(t.outputs[0], x.inputs[1]); L.new(g.outputs[0], x.inputs[2]); L.new(x.outputs[0], o.inputs[0]); return m

def across(y, ground):
    r = random.Random(8); tone = lambda n, cs: [mat(f"{n} {i}", c, .88) for i, c in enumerate(cs)]; white = paint("house trim", "#cfc8b9")
    slate, umber = tone("slate", ("#574f48", "#504943", "#5d554d", "#4a433e", "#564d45")), tone("umber", ("#664f41", "#5d483b", "#6d5647", "#554135", "#634e41"))
    house(-17.4, -12.6, y, ground, .5, 2.0, True, paint("ochre boards", "#a08a68"), white, umber, r, (-13.6, y + 3.6))
    house(-11.9, -6.6, y, ground, 1.0, 2.15, False, paint("cream boards", "#b9ad97"), white, slate, r, (-10.9, y + 3.0))
    house(-5.9, -1.6, y, ground, .3, 2.1, True, paint("grey boards", "#76827f"), white, umber, r)
