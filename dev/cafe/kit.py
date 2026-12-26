"""What the Blender scenes share: scanned materials, turned and bent shapes, trees, the renderer's settings."""
import math, random
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector, Matrix

SCANS = Path(__file__).resolve().parents[2] / "assets/scans"
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene; COL = S.collection
R = random.Random(7); rng = np.random.default_rng(5)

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

def leafmat(name, c, t):
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); o = N.new("ShaderNodeOutputMaterial"); mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = .5; d = N.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (*lin(c), 1); q = N.new("ShaderNodeBsdfTranslucent"); q.inputs[0].default_value = (*lin(t), 1)
    L.new(d.outputs[0], mx.inputs[1]); L.new(q.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0]); return m
bark = mat("bark", "#40362c", .95, scan="concrete", size=.6, bump=1.0)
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
def lamp(kind, name, **k): d = bpy.data.lights.new(name, kind); [setattr(d, a, b) for a, b in k.items()]; return put(bpy.data.objects.new(name, d))

def render(out, h, aspect, samples, transparent=False, bounces=(10, 6, 16)):
    S.render.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "METAL"; pr.get_devices()
    for d in pr.devices: d.use = d.type == "METAL"
    C = S.cycles; C.device = "GPU"; C.samples = samples; C.use_adaptive_sampling = True; C.adaptive_threshold = .02; C.use_denoising = True; C.denoiser = "OPENIMAGEDENOISE"; C.max_bounces, C.diffuse_bounces, C.transparent_max_bounces = bounces; C.sample_clamp_indirect = 8; C.caustics_reflective = C.caustics_refractive = False
    S.render.resolution_x = round(h * aspect); S.render.resolution_y = h; S.render.film_transparent = transparent; i = S.render.image_settings; i.file_format = "OPEN_EXR"; i.color_depth = "16"; i.color_mode = "RGBA" if transparent else "RGB"
    S.render.filepath = str(Path(out).resolve()); bpy.ops.render.render(write_still=True)
