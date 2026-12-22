"""Cut a garment as flat front and back pieces, sew them, and let gravity hang it on its hanger.
    ~/.venvs/blender/bin/python dev/clothes/drape.py <name> <outdir> [--preview]
Writes <outdir>/<name>.npz: the draped mesh with its flat-pattern coordinates and regions.
Units are metres. x across the garment, y front(-)/back(+), z up; the rail is z = 0."""
import sys, math, time, numpy as np, bpy, mathutils
from mathutils import Vector, geometry
from pieces import PIECES, tube

NECK_Z = -0.105                       # where the collar's shoulder point hangs below the rail
name, out = sys.argv[1], sys.argv[2]
P = PIECES[name]
H = P.get("h", 0.0125)                # the mesh's spacing

def line(a, b, bow=0.0):
    a, b = np.array(a, float), np.array(b, float); n = max(1, round(np.linalg.norm(b - a) / H))
    t = np.linspace(0, 1, n + 1)[:, None]; d = b - a; nrm = np.array([-d[1], d[0]])
    return a + d * t + nrm * bow * 4 * t * (1 - t)
def curve(f, n): return np.array([f(t) for t in np.linspace(0, 1, n + 1)])

# ---- the outline: a list of (points, kind) for the right half, from the neck round to the hem's middle
def top_outline(front):
    nw, sw, drop = P["nw"], P["sw"], P.get("drop", 0.045)
    dip = P["dip"] if front else 0.018
    n = max(6, round((nw + dip) / H * 0.95))
    neck = curve(lambda t: (nw * math.sin(t * math.pi / 2), -dip * math.cos(t * math.pi / 2) ** 1.0), n)
    S = (sw, -drop); th = math.radians(P.get("angle", 62)); a = np.array([math.cos(th), -math.sin(th)]); q = np.array([-math.sin(th), -math.cos(th)])
    c0 = np.array(S) + a * P["sleeve"]; c1 = c0 + q * P["cuff"]; pit = (P["chest"], -drop - P["arm"])
    return [(neck, "neck"), (line((nw, 0), S, 0.02), "seam"), (line(S, c0, 0.03), "seam"), (line(c0, c1), "cuff"), (line(c1, pit, 0.02), "seam"), (line(pit, (P["hem"], -P["len"])), "seam"), (line((P["hem"], -P["len"]), (0, -P["len"])), "hem")]
def leg_outline(front):
    w, hip, th, kn, ank = P["waist"], P["hip"], P["thigh"], P["knee"], P["ankle"]; rise, ln = P["rise"], P["len"]
    gap = 0.004
    crotch = (gap, -rise); out_k = (gap + kn, -rise - (ln - rise) * 0.45); out_a = (gap + 0.012 + ank, -ln)
    return [(line((0, 0), (w, 0)), "waist"), (line((w, 0), (hip, -rise * 0.62), 0.03), "seam"), (line((hip, -rise * 0.62), out_k, 0.01), "seam"), (line(out_k, out_a), "seam"), (line(out_a, (gap + 0.012, -ln)), "cuff"), (line((gap + 0.012, -ln), crotch, 0.0), "seam")]

def panel(front):
    segs = (leg_outline if P["kind"] == "legs" else top_outline)(front)
    pts, kinds = [], []
    for s, k in segs:
        for i, p in enumerate(s[:-1]): pts.append(tuple(p)); kinds.append(k if i else "corner:" + k)
    if P["kind"] == "legs": pts.append(tuple(segs[-1][0][-1])); kinds.append("crotch"); right = pts
    else: pts.append(tuple(segs[-1][0][-1])); kinds.append("hem"); right = pts
    n = len(right)
    # mirror: skip the points on the middle line
    left = [((-x, y), k) for (x, y), k in list(zip(right, kinds))[::-1] if x > 1e-9]
    allp = list(right) + [p for p, _ in left]; allk = kinds + [k for _, k in left]
    B = np.array(allp); m = len(B)
    lo, hi = B.min(0), B.max(0); inner = []; row = 0; y = lo[1]
    poly = [Vector(p) for p in allp]
    A, C = B, np.roll(B, -1, 0); d = C - A; L = (d ** 2).sum(1)
    while y < hi[1]:
        x = lo[0] + (H / 2 if row % 2 else 0)
        while x < hi[0]:
            q = np.array([x, y]); t = np.clip(((q - A) * d).sum(1) / L, 0, 1); near = np.sqrt((((A + d * t[:, None]) - q) ** 2).sum(1)).min()
            if near > H * 0.6:
                yi = (A[:, 1] > y) != (C[:, 1] > y)
                xs = A[yi, 0] + (y - A[yi, 1]) / (C[yi, 1] - A[yi, 1]) * (C[yi, 0] - A[yi, 0])
                if (xs > x).sum() % 2: inner.append((x, y))
            x += H
        y += H * 0.866; row += 1
    v, _, f, orig, *_ = geometry.delaunay_2d_cdt([Vector(p) for p in allp + inner], [], [list(range(m))], 1, 1e-6)
    src = [o[0] if o else -1 for o in orig]
    return np.array([tuple(p) for p in v]), f, [allk[s] if 0 <= s < m else "in" for s in src], np.array(allp)

def sew():
    """both panels, sharing their points along the seams"""
    V, F, U, K, side, key = [], [], [], [], [], {}
    for front in (True, False):
        v, f, k, _ = panel(front); idx = []
        openk = ("neck", "cuff", "hem", "waist")
        seam = np.array([p for p, kk in zip(v, k) if not (kk == "in" or kk in openk)])
        for p, kk in zip(v, k):
            shared = not (kk == "in" or kk in openk)
            q = (round(p[0], 5), round(p[1], 5))
            if shared and not front and q in key: idx.append(key[q]); continue
            off = min(0.011, 0.9 * np.sqrt(((seam - p) ** 2).sum(1)).min())
            if shared: key[q] = len(V)
            idx.append(len(V)); V.append((p[0], -off if front else off, p[1] + NECK_Z)); U.append(p); K.append(kk); side.append(0 if front else 1)
        for t in f:
            t = [idx[i] for i in t]
            a, b, c = (np.array(U[i]) for i in t); ab, ac = b - a, c - a; ccw = ab[0] * ac[1] - ab[1] * ac[0] > 0
            F.append(t if ccw == front else t[::-1])
    return np.array(V), F, np.array(U), K, np.array(side)

V, F, U, K, side = sew()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = 24
def obj(nm, v, f):
    m = bpy.data.meshes.new(nm); m.from_pydata([tuple(p) for p in v], [], f); m.update(); o = bpy.data.objects.new(nm, m); sc.collection.objects.link(o); return o
def solid(o, thick=0.004, fr=8):
    o.modifiers.new("c", "COLLISION"); o.collision.thickness_outer = thick; o.collision.thickness_inner = 0.01; o.collision.cloth_friction = fr; o.collision.use_culling = False

g = obj("garment", V, F)
if P["kind"] == "legs": # worn cloth isn't flat: it starts a little narrower than it was cut, bowed front to back
    g.shape_key_add(name="Basis"); cut = g.shape_key_add(name="cut"); cut.value = 0; seat = np.clip(-U[:, 1] / 0.3, 0, 1); f0 = 0.915
    for i, v in enumerate(g.data.vertices):
        x, y, z = V[i]; phase = 1 if x > 0 else 2.2
        v.co = (x * f0, y * 1.1 + 0.012 * math.cos(x * 9) - 0.008 + 0.016 * seat[i] * math.sin(abs(x) * 27 + phase + z * 1.5), z)
        g.data.shape_keys.key_blocks["Basis"].data[i].co = v.co; cut.data[i].co = V[i]
fld = bpy.data.objects.new("air", None); sc.collection.objects.link(fld); bpy.context.view_layer.objects.active = fld; fld.select_set(True) # a stir of air, so no two hang alike
bpy.ops.object.forcefield_toggle(); fld.field.type = "TURBULENCE"; fld.field.size = 0.22; fld.field.seed = sum(map(ord, name)) % 120
fld.field.strength = P.get("stir", 0.9); fld.field.keyframe_insert("strength", frame=45); fld.field.strength = 0; fld.field.keyframe_insert("strength", frame=70)
def group(nm, w):
    vg = g.vertex_groups.new(name=nm)
    for i, x in enumerate(w):
        if x > 0: vg.add([i], float(x), "REPLACE")
    return nm

if P["kind"] == "top":
    hl = P.get("hang", 0.205); xs = np.linspace(-hl, hl, 41); d = P.get("drop", 0.045)
    zs = [NECK_Z - 0.013 - (d + 0.012) * (max(0, abs(x) - 0.05) / (hl - 0.05)) ** 1.15 for x in xs]
    wide = [0.007 + 0.008 * min(1, abs(x) / hl) ** 1.5 for x in xs]
    h = obj("hanger", *tube([(x, 0, z) for x, z in zip(xs, zs)], wide, 0.007)); solid(h, 0.003, 12)
    # it goes in slim, from below, then takes its full width
    h.scale.y = 0.35; h.location.z = -0.022; h.keyframe_insert("scale", frame=1); h.keyframe_insert("location", frame=1); h.keyframe_insert("scale", frame=8)
    h.location.z = 0; h.keyframe_insert("location", frame=12); h.scale.y = 1; h.keyframe_insert("scale", frame=30)
T0, T1 = 0.13, P.get("press", 0.055)
for s in (-1, 1): # its neighbours on the rail, closing in
    w = obj("wall", [(-0.9, 0, -1.6), (0.9, 0, -1.6), (0.9, 0, 0.1), (-0.9, 0, 0.1)], [(0, 1, 2, 3)]); solid(w, 0.003, 1)
    w.location.y = s * T0; w.keyframe_insert("location", frame=8); w.location.y = s * T1; w.keyframe_insert("location", frame=45); w.hide_render = True

c = g.modifiers.new("cloth", "CLOTH"); s = c.settings; k = c.collision_settings
f = P["cloth"]
s.quality = P.get("steps", 9); s.rest_shape_key = g.data.shape_keys.key_blocks["cut"] if P["kind"] == "legs" else None; s.mass = f["mass"]; s.air_damping = 1.2
s.tension_stiffness = s.compression_stiffness = f["stretch"]; s.shear_stiffness = f["shear"]; s.bending_stiffness = f["bend"]; s.bending_damping = 0.5; s.tension_damping = s.compression_damping = 8; s.shear_damping = 5
for fr, gr in ((1, 0.02), (12, 0.04), (30, 1)): s.effector_weights.gravity = gr; s.effector_weights.keyframe_insert("gravity", frame=fr)
k.distance_min = 0.003; k.collision_quality = 4; k.use_self_collision = True; k.self_distance_min = 0.0025; k.self_friction = 4
FR = P.get("frames", 110)
s.use_pressure = True; s.uniform_pressure_force = P.get("puff", 0.25)
s.keyframe_insert("uniform_pressure_force", frame=50); s.uniform_pressure_force = P.get("puff_end", 0.05); s.keyframe_insert("uniform_pressure_force", frame=80)
# ribbed hems pull in and gather what's above them
if P.get("rib"):
    r, w = P["rib"], np.zeros(len(U))
    if P["kind"] == "top":
        th = math.radians(P.get("angle", 62)); a = np.array([math.cos(th), -math.sin(th)]); S = np.array([P["sw"], -P.get("drop", 0.045)])
        along = (np.abs(U[:, 0]) - S[0]) * a[0] + (U[:, 1] - S[1]) * a[1]
        arm = np.abs(U[:, 0]) > P["chest"] * 0.97
        w[(P["len"] + U[:, 1] < r) & ~arm] = 1; w[(P["sleeve"] - along < r) & arm] = 1
    s.vertex_group_shrink = group("rib", w); s.shrink_min = 0; s.shrink_max = P.get("pull", 0.22)
if P["kind"] == "legs": # held by the clips
    w = np.zeros(len(U)); w[U[:, 1] > -0.036] = 1 # the waistband, held flat
    s.vertex_group_mass = group("pin", w); s.pin_stiffness = 1
g.modifiers["cloth"].point_cache.frame_end = FR
t0 = time.time()
for fr in range(1, FR + 1): sc.frame_set(fr)
dg = bpy.context.evaluated_depsgraph_get(); me = g.evaluated_get(dg).to_mesh()
Q = np.array([v.co[:] for v in me.vertices])
# iron out the zigzag a coarse mesh leaves along its seams
E = np.unique(np.sort(np.concatenate([np.array(F)[:, [0, 1]], np.array(F)[:, [1, 2]], np.array(F)[:, [2, 0]]]), 1), axis=0)
use = np.array([":" not in x and x.split(":")[-1] in ("in", "seam") for x in K]); on_seam = np.array([x.endswith("seam") for x in K])
for it in range(6):
    acc, n = np.zeros_like(Q), np.zeros(len(Q)); m = on_seam[E].all(1) if it % 2 == 0 else ~on_seam[E].any(1)
    for a, b in ((0, 1), (1, 0)): np.add.at(acc, E[m][:, a], Q[E[m][:, b]]); np.add.at(n, E[m][:, a], 1)
    ok = use & (n > 1) & (on_seam if it % 2 == 0 else ~on_seam); Q[ok] += 0.5 * (acc[ok] / n[ok][:, None] - Q[ok]) * (1 if it % 2 == 0 else 0.5)
print(name, len(V), "verts", round(time.time() - t0, 1), "s; bounds", Q.min(0).round(3), Q.max(0).round(3))
kinds = {k: i for i, k in enumerate(["in", "seam", "neck", "cuff", "hem", "waist", "crotch"])}
np.savez(f"{out}/{name}.npz", v=Q, f=np.array(F), u=U, side=side, k=np.array([kinds[x.split(":")[-1]] for x in K]), corner=np.array([":" in x for x in K]))
if "--preview" in sys.argv:
    from preview import shoot
    m = bpy.data.meshes.new("done"); m.from_pydata([tuple(p) for p in Q], [], F); shoot([m], f"{out}/{name}.png", bpy.data.objects.get("hanger"))
