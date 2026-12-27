"""The room at dusk: my things, exactly as they are on the site, in a room lit by one low sun and a paper lamp.

    ~/.venvs/blender/bin/python room.py OUTFOLDER [--view rest,books-tall] [--h 400] [--s 32]

What's in the room (posters, covers, Polaroids, clothes, shoes, bottles, the ball...) comes from
~/Library/Caches/room/room.glb, exported from the site's own models. The walls, window, curtains and
light are made here. Metres: x to the right, y away from you, z up; the window wall is at y = 1.9.
"""
import argparse, sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cafe"))
from kit import *
A = argparse.ArgumentParser(); A.add_argument("out"); A.add_argument("--view", default="rest"); A.add_argument("--h", type=int, default=400); A.add_argument("--s", type=int, default=32); args = A.parse_args()

# ---------------------------------------------------------------- my things
bpy.ops.import_scene.gltf(filepath=str(Path.home() / "Library/Caches/room/room.glb"))
num = lambda o: int(o.name.split(".")[0].split("_")[-1]) if o.name.split(".")[0].split("_")[-1].isdigit() else -1
GONE = {*range(0, 9), *range(12, 21), 26, *range(54, 61), 62}  # the old walls, window and curtains; the duvet; the boxes of manga; the television
for o in [o for o in bpy.data.objects if o.parent is None and (num(o) in GONE or o.name.startswith("spine"))]: [bpy.data.objects.remove(q) for q in [*o.children_recursive, o]]
def bsdf(m): return next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
thing = {num(o): o for o in bpy.data.objects if o.parent is None and num(o) >= 0}
def mats(o): return {s.material for q in [o, *o.children_recursive] if q.type == "MESH" for s in q.material_slots if s.material}
bpy.context.view_layer.update()

# the perfumes: real glass with the pale perfume standing in it (on the site it's painted highlights)
def glass(name, color, ior):  # clear to the light, so it doesn't throw a black shadow
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); g = N.new("ShaderNodeBsdfGlass"); g.inputs["Color"].default_value = (*lin(color), 1); g.inputs["Roughness"].default_value = .01; g.inputs["IOR"].default_value = ior
    t = N.new("ShaderNodeBsdfTransparent"); t.inputs[0].default_value = (*lin(color), 1); p = N.new("ShaderNodeLightPath"); x = N.new("ShaderNodeMixShader"); o = N.new("ShaderNodeOutputMaterial"); L.new(p.outputs["Is Shadow Ray"], x.inputs[0]); L.new(g.outputs[0], x.inputs[1]); L.new(t.outputs[0], x.inputs[2]); L.new(x.outputs[0], o.inputs[0]); return m
clear = glass("bottle glass", "#fbfdfc", 1.5)
for k, tint in ((33, "#f6efdc"), (34, "#f7f0e2"), (35, "#e6e6b4")):
    shell, base, liquid, *_ = sorted((q for q in thing[k].children_recursive if q.type == "MESH"), key=lambda q: int(q.name.split(".")[0].split("_")[-1]))
    shell.data.materials[0] = clear; bpy.data.objects.remove(base); m = glass(f"perfume {k}", tint, 1.18); liquid.data.materials[0] = m

# ---------------------------------------------------------------- the room
plaster = mat("wall paint", "#d6ccb6", .92, scan="plaster", size=1.6, bump=.3)
for n in [n for n in plaster.node_tree.nodes if n.type == "MIX"]: h = plaster.node_tree.nodes.new("ShaderNodeMix"); h.data_type = "RGBA"; h.inputs[0].default_value = .3; h.inputs[6].default_value = (*lin("#d6ccb6"), 1); plaster.node_tree.links.new(n.outputs[2], h.inputs[7]); plaster.node_tree.links.new(h.outputs[2], next(b for b in plaster.node_tree.nodes if b.type == "BSDF_PRINCIPLED").inputs["Base Color"])  # painted: the scan only tells a little
boards = mat("floor boards", "#6a5240", .42, scan="floor", size=1.7, bump=.25, wear=.12); paint = mat("window paint", "#2a2622", .45, scan="walnut", size=.6, bump=.15); trim = mat("skirting", "#4b3a2d", .5, scan="walnut", size=.8, bump=.15); sillw = mat("sill", "#6b4c36", .4, scan="walnut", size=.7, bump=.15, wear=.1); iron = mat("iron", "#1c1a18", .4, .6)
X0, X1, Y0, Y1, H = -2.1, 2.1, -2.6, 1.9, 2.6; WX0, WX1, WZ0, WZ1 = -1.2, .6, .85, 2.22; T = .16
box(X0 - .2, X1 + .2, Y0 - .2, Y1 + T, -.12, 0, boards, 0); box(X0 - .2, X1 + .2, Y0 - .2, Y1 + T, H, H + .12, plaster, 0)
box(X0 - .2, X0, Y0 - .2, Y1 + T, 0, H, plaster, 0); box(X1, X1 + .2, Y0 - .2, Y1 + T, 0, H, plaster, 0); box(X0, X1, Y0 - .2, Y0, 0, H, plaster, 0)
box(X0, WX0, Y1, Y1 + T, 0, H, plaster, 0); box(WX1, X1, Y1, Y1 + T, 0, H, plaster, 0); box(WX0, WX1, Y1, Y1 + T, 0, WZ0, plaster, 0); box(WX0, WX1, Y1, Y1 + T, WZ1, H, plaster, 0)
W = WX1 - WX0; y = Y1 + .1
for a, b, c, d in [(WX0, WX0 + .045, WZ0, WZ1), (WX1 - .045, WX1, WZ0, WZ1), (WX0, WX1, WZ0, WZ0 + .045), (WX0, WX1, WZ1 - .045, WZ1), (WX0 + W / 2 - .03, WX0 + W / 2 + .03, WZ0, WZ1)]: box(a, b, y - .03, y + .03, c, d, paint, .005)
for k in (1, 3): box(WX0 + W * k / 4 - .011, WX0 + W * k / 4 + .011, y - .02, y + .02, WZ0, WZ1, paint, .003)
for k in (1, 2): z = WZ0 + (WZ1 - WZ0) * k / 3; box(WX0, WX1, y - .02, y + .02, z - .011, z + .011, paint, .003)
box(-1.22, .62, Y1 - .26, Y1 + .1, .81, .85, sillw, .008)
tube([(-1.95, 1.8, 2.36), (1.2, 1.8, 2.36)], .011, iron); [tube([(x, 1.8, 2.36), (x, 1.9, 2.36)], .008, iron) for x in (-1.9, -.3, 1.15)]
# curtains: linen, drawn back either side of the sill, the sun just coming through their edges
linen = mat("curtain", "#8f9ba0", .95, scan="linen", size=.35, bump=.4); b = bsdf(linen); N, L = linen.node_tree.nodes, linen.node_tree.links; tr = N.new("ShaderNodeBsdfTranslucent"); tr.inputs[0].default_value = (*lin("#b9b7a8"), 1); mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = .35; o = next(n for n in N if n.type == "OUTPUT_MATERIAL"); L.new(b.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0])
def curtain(x0, x1, seed):
    r = np.random.default_rng(seed); nu, nv = 220, 60; u = np.linspace(0, 1, nu); v = np.linspace(0, 1, nv); U, V = np.meshgrid(u, v); f = 7 + r.uniform(-.3, .3)
    warp = U + .018 * np.sin(U * 9 + seed) + .012 * np.sin(V * 2.2 + U * 5); fold = np.sin(warp * f * math.tau); fold = np.sign(fold) * np.abs(fold) ** .8
    X = x0 + (x1 - x0) * (U + .02 * np.sin(V * 3 + seed) * V); Yy = 1.8 + fold * (.022 + .016 * V) + .008 * np.sin(U * 31 + V * 4); Z = 2.35 - V * 2.31
    pts = np.stack([X, Yy, Z], 2).reshape(-1, 3); mesh("curtain", pts, [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)], linen, True)
curtain(-1.86, -1.27, 1); curtain(.66, 1.1, 2)
box(X0, X1, Y1 - .018, Y1, 0, .09, trim, .004); box(X0, X0 + .018, Y0, Y1, 0, .09, trim, .004); box(X1 - .018, X1, Y0, Y1, 0, .09, trim, .004)

z = np.load(Path(__file__).with_name("duvet.npz")); d = mesh("duvet", z["v"], z["f"].tolist(), mat("duvet", "#b9bfbe", .95, scan="linen", size=.4, bump=.25), True); k = d.modifiers.new("fill", "SOLIDIFY"); k.thickness = .022; k.offset = 1; k = d.modifiers.new("soft", "SUBSURF"); k.levels = k.render_levels = 1

# the manga: a full bookcase, with five covers leaning on the wall on top
from shelf import shelf; shelf()

# the laptop: this site, open on its first scene (screen.jpg is a screenshot of it in a browser)
lcd = next(m for m in bpy.data.materials if m.use_nodes and any(n.type == "TEX_IMAGE" and n.image and n.image.name == "Image_75" for n in m.node_tree.nodes))
for n in lcd.node_tree.nodes:
    if n.type == "TEX_IMAGE": n.image = bpy.data.images.load(str(Path(__file__).with_name("screen.jpg"))); n.interpolation = "Cubic"
    if n.type == "MIX": [setattr(i, "default_value", (.8, .8, .8, 1)) for i in n.inputs if i.type == "RGBA" and not i.is_linked]
for o in S.objects:  # the model's pictures are stored top down
    if o.type == "MESH" and lcd.name in o.data.materials: [setattr(l, "uv", (l.uv[0], 1 - l.uv[1])) for l in o.data.uv_layers[0].data]

# the Polaroids, developed and written on by dev/polaroids.py (turned over: the model's pictures are stored top down)
old = sorted((q for q in bpy.data.images if tuple(q.size) == (640, 768)), key=lambda q: int(q.name.split("_")[-1])); assert len(old) == 13, len(old)
for q, f in zip(old, sorted((Path(__file__).parent / "cards").glob("*.jpg")), strict=True):
    c = bpy.data.images.load(str(f)); px = np.empty(len(c.pixels), np.float32); c.pixels.foreach_get(px); c.pixels.foreach_set(px.reshape(c.size[1], -1)[::-1].ravel()); c.update()
    for m in bpy.data.materials:
        for n in (m.node_tree.nodes if m.use_nodes else []):
            if n.type == "TEX_IMAGE" and n.image == q: n.image = c

# the record player, on the low cabinet, both square to the wall
from record import record_player
CAB = (-1.868, -.02); thing[61].matrix_world = Matrix.Translation((*CAB, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z"); group(record_player(), (*CAB, .4175), math.pi / 2)

# my records, on a ledge above the posters
from records import records, RECORDS; records()

# ---------------------------------------------------------------- outside: the street, the houses opposite, dusk
from street import street, SUN; street()
import bmesh; bpy.context.view_layer.update()
for o in [o for o in S.objects if o.name.startswith("leaves")]:  # the maple grows against the wall: none of it comes through
    b = bmesh.new(); b.from_mesh(o.data); at = {v: o.matrix_world @ v.co for v in b.verts}; inside = {v for v, q in at.items() if q.y < Y1 + T + .02 and q.x > X0 - .3}; f = [q for q in b.faces if inside & set(q.verts)]
    if f: print("leaves in the wall", len(f)); bmesh.ops.delete(b, geom=f, context="FACES"); b.to_mesh(o.data)
    b.free()
w = bpy.data.worlds.new("dusk"); S.world = w; w.use_nodes = True; N, L = w.node_tree.nodes, w.node_tree.links; bg = next(n for n in N if n.type == "BACKGROUND"); co = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ"); cr = N.new("ShaderNodeValToRGB"); L.new(co.outputs["Generated"], sp.inputs[0]); L.new(sp.outputs[2], cr.inputs[0]); L.new(cr.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.5
e = cr.color_ramp.elements; e[0].position = 0; e[0].color = (*lin("#f0a873"), 1); e[1].position = .75; e[1].color = (*lin("#4a6a8c"), 1); q = e.new(.09); q.color = (*lin("#e8bd97"), 1); q = e.new(.25); q.color = (*lin("#9fb0ba"), 1)

# ---------------------------------------------------------------- light: the last sun, the paper lamp
to = SUN.normalized(); sun = lamp("SUN", "sun", energy=17, angle=math.radians(.9), color=lin("#ffbd80")); sun.rotation_euler = to.to_track_quat("Z", "Y").to_euler()
shade = next(iter(mats(thing[31]))); p = bsdf(shade); p.inputs["Emission Color"].default_value = (*lin("#ffb765"), 1); p.inputs["Emission Strength"].default_value = 1.6
bulb = lamp("POINT", "bulb", energy=5, color=lin("#ffb26a"), shadow_soft_size=.05); bulb.location = (.83, 1.60, .9)

cool = lamp("AREA", "dusk", shape="RECTANGLE", size=W, size_y=WZ1 - WZ0, energy=20, color=lin("#a9c9de")); cool.location = ((WX0 + WX1) / 2, Y1 - .02, (WZ0 + WZ1) / 2); cool.rotation_euler = (math.radians(-82), 0, 0); cool.visible_camera = False
fill = lamp("AREA", "from the door", shape="RECTANGLE", size=2.6, size_y=1.6, energy=2.6, color=lin("#b7cad3")); fill.location = (.6, Y0 + .1, 2.1); fill.rotation_euler = (math.radians(66), 0, math.radians(18)); fill.visible_camera = fill.visible_glossy = False

soft = lamp("AREA", "on the clothes", shape="RECTANGLE", size=1.4, size_y=1.0, energy=16, color=lin("#e9d9c4")); soft.location = (.2, -1.5, 2.3); soft.rotation_euler = (Vector((.2, -1.5, 2.3)) - Vector((-1.8, -1.36, .7))).to_track_quat("Z", "Y").to_euler(); soft.visible_camera = False  # only for looking at the clothes
shine = lamp("AREA", "on the record", shape="RECTANGLE", size=.9, size_y=.9, energy=5, color=lin("#ffe2bd")); shine.location = (-1.0, .95, 1.5); shine.rotation_euler = (shine.location - Vector((-1.86, -.05, .5))).to_track_quat("Z", "Y").to_euler(); shine.visible_camera = False  # and for looking at the record

MARGIN = 1.05
# Where the camera stands, in the site's own numbers (three.js: y up, z toward the door). js/scenes/apartment.js
# has the same list: change them together. Each has a wide framing and a tall one for phones.
def close(t, f, fov, tall=None): f2 = tall or f; return [(tuple(a + b for a, b in zip(t, f)), t, fov), (tuple(a + b * 1.45 + c for a, b, c in zip(t, f2, (0, .08, 0))), t, fov + 10)]
def bottle(x, y, z, dx=.02): c = (x, y, z); return [((x + dx, y + .035, z + .42), c, 25), ((x + dx, y + .06, z + .52), c, 30)]
VIEWS = {
    "rest": [((1.66, 1.45, 2.5), (-.5, .76, -1.0), 54), ((1.4, 1.6, 2.5), (.1, .72, -.95), 72)],
    "books": [close((-1.93, .62, -1.27), (.98, .15, .07), 36)[0], close((-1.93, .62, -1.24), (1.36, .14, .03), 36)[1]], "laptop": close((-.54, .515, -.37), (.32, .26, .5), 38), "record": close((-1.88, .62, .02), (.80, .50, .16), 36),
    "jewelry": close((.81, .58, -1.47), (-.16, .26, .26), 30), "photos": [((1.5, 1.48, -.9), (1.6, 1.5, -1.89), 34), ((1.6, 1.5, -.62), (1.6, 1.5, -1.89), 63)],
    **{f"poster{i}": close((-2.0985, 1.6 + (0, .015, -.01, .01)[i], -1.5 + i * .52), (1.15, 0, .12), 36) for i in range(4)},
    **{f"vinyl{i}": close((-2.075, 2.155, -at), (.86, -.04, .03), 36) for i, (_, at, *_) in enumerate(RECORDS)},
    "ball": close((.78, .12, .3), (-.25, .3, .55), 36), "rail": [close((-1.8, .93, 1.36), (1.95, .36, .42), 47)[0], close((-1.8, .86, 1.36), (1.5, .3, .2), 52)[1]],
    "bottle0": bottle(.99, .62, -1.68, -.14), "bottle1": bottle(1.02, .61, -1.55), "bottle2": bottle(1.07, .61, -1.44),
}
B = lambda p: Vector((p[0], -p[2], p[1])); cd = bpy.data.cameras.new("cam"); cam = put(bpy.data.objects.new("cam", cd)); S.camera = cam; cd.sensor_fit = "VERTICAL"; cd.clip_start = .01
for name in args.view.split(","):  # several views in one go: the room is only built once
    soft.hide_render = not name.startswith("rail"); shine.hide_render = not name.startswith("record"); base, tall = name.removesuffix("-tall"), name.endswith("-tall"); p, t, up = VIEWS[base][tall]; p, t = B(p), B(t); cam.location = p; cam.rotation_euler = (p - t).to_track_quat("Z", "Y").to_euler(); cd.angle_y = 2 * math.atan(math.tan(math.radians(up) / 2) * MARGIN)
    render(Path(args.out) / f"{name}.exr", args.h, .62 if tall else 2.0, args.s); print("done", name, flush=True)
