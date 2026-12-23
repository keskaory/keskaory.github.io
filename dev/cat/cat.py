"""The black cat: one skin over a jointed skeleton, with combed fur. It's the same cat in every scene.

    from cat import Cat; c = Cat(); c.pose(sit(look=(20, 5))); c.place((x, y, z), turn)

Metres. At rest it stands facing +x, feet at z = 0, y to its left. A pose is a dict of joint positions
(see STAND); the bones, the skin and every hair follow.
"""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cafe"))
import bpy, numpy as np
from mathutils import Matrix, Vector

A = lambda *p: np.array(p, float)
# ---------------------------------------------------------------- the skeleton, standing
STAND = {
    "rump": A(-.165, 0, .218), "loin": A(-.075, 0, .224), "back": A(.02, 0, .216), "withers": A(.108, 0, .212), "nape": A(.160, 0, .243), "skull": A(.192, 0, .268), "nose": A(.252, 0, .262),
    **{f"{k}{s}": A(p[0], p[1] * (1 if s == "L" else -1), p[2]) for s in "LR" for k, p in {
        "shoulder": (.112, .034, .188), "elbow": (.082, .038, .122), "wrist": (.098, .034, .050), "palm": (.101, .033, .016), "toe": (.132, .033, .010),
        "hip": (-.142, .032, .196), "knee": (-.104, .042, .132), "hock": (-.180, .036, .082), "sole": (-.168, .035, .016), "hindtoe": (-.130, .035, .010)}.items()},
    **{f"tail{i}": p for i, p in enumerate([A(-.198, 0, .228), A(-.226, 0, .222), A(-.253, 0, .210), A(-.279, 0, .196), A(-.305, 0, .182), A(-.332, 0, .170), A(-.360, 0, .160), A(-.389, 0, .154), A(-.418, 0, .152), A(-.447, 0, .154), A(-.475, 0, .160)])},
}
BONES = [("pelvis", "rump", "loin", None), ("waist", "loin", "back", "pelvis"), ("chest", "back", "withers", "waist"), ("neck", "withers", "nape", "chest"), ("occiput", "nape", "skull", "neck"), ("head", "skull", "nose", "occiput")]
for s in "LR":
    BONES += [(f"upper{s}", f"shoulder{s}", f"elbow{s}", "chest"), (f"fore{s}", f"elbow{s}", f"wrist{s}", f"upper{s}"), (f"palm{s}", f"wrist{s}", f"palm{s}", f"fore{s}"), (f"paw{s}", f"palm{s}", f"toe{s}", f"palm{s}"),
              (f"thigh{s}", f"hip{s}", f"knee{s}", "pelvis"), (f"shin{s}", f"knee{s}", f"hock{s}", f"thigh{s}"), (f"meta{s}", f"hock{s}", f"sole{s}", f"shin{s}"), (f"foot{s}", f"sole{s}", f"hindtoe{s}", f"meta{s}")]
BONES += [(f"tail{i}", f"tail{i}", f"tail{i + 1}", f"tail{i - 1}" if i else "pelvis") for i in range(10)]
NAMES = [b[0] for b in BONES]

# ---------------------------------------------------------------- the skin, as soft volumes
def cone(p, a, b, ra, rb, flat=1.0):  # a rounded taper from a to b; flat < 1 is narrower side to side
    k = np.array([1, 1 / flat, 1], np.float32); q = (p - a) * k; d = (np.asarray(b) - a) * k; h = np.clip((q @ d.astype(np.float32)) / (d @ d), 0, 1)
    return (np.linalg.norm(q - h[:, None] * d.astype(np.float32), axis=1) - (ra + (rb - ra) * h)) * min(1, flat ** .5)
def egg(p, c, r, turn=None):
    q = p - np.asarray(c, np.float32)
    if turn is not None: q = q @ turn.astype(np.float32)
    r = np.asarray(r, np.float32); k0 = np.linalg.norm(q / r, axis=1); k1 = np.linalg.norm(q / (r * r), axis=1); return k0 * (k0 - 1) / np.maximum(k1, 1e-9)
def smin(a, b, k): h = np.clip(k - np.abs(a - b), 0, None) / k; return np.minimum(a, b) - h * h * k * .25
def rot(axis, deg): return np.array(Matrix.Rotation(math.radians(deg), 3, axis))
J = {k: v.astype(np.float32) for k, v in STAND.items()}
EYE = {"L": A(.2270, .0196, .2785), "R": A(.2270, -.0196, .2785)}; EYE_R = .0122
EAR = .043
def ear(p, w):  # where p is in the ear's own measure: in front of its sheet (+) or behind, across, up (0 to 1)
    q = (p - A(.1900, w * .0292, .2965)) @ (rot("Z", w * 32) @ rot("X", w * -30) @ rot("Y", -6)); t = q[:, 2] / EAR; return q[:, 0] + 15 * q[:, 1] ** 2 + .004 * t, q[:, 1], t
def parts(p):
    """(bone, distance, how softly it joins) for every volume."""
    o = []
    add = lambda bone, d, k=.03: o.append((bone, d, k))
    add("pelvis", cone(p, A(-.158, 0, .202), A(-.085, 0, .205), .053, .055, .92), .04); add("waist", cone(p, A(-.085, 0, .205), A(.01, 0, .199), .055, .058, .92), .05)
    add("chest", cone(p, A(.01, 0, .199), A(.098, 0, .194), .059, .057, .88), .05); add("chest", egg(p, (.122, 0, .186), (.040, .041, .050)), .04)
    add("neck", cone(p, A(.108, 0, .206), A(.158, 0, .243), .047, .038, .90), .04); add("occiput", cone(p, A(.158, 0, .243), A(.190, 0, .270), .038, .036, .95), .03)
    add("head", egg(p, (.2010, 0, .2800), (.0385, .0415, .0335)), .02); add("head", cone(p, A(.2150, 0, .2790), A(.2455, 0, .2675), .0180, .0082), .012)  # skull, bridge of the nose
    for s, w in (("L", 1), ("R", -1)):
        add("head", egg(p, (.2090, w * .0225, .2640), (.0270, .0225, .0215)), .018); add("head", egg(p, (.2425, w * .0088, .2580), (.0135, .0122, .0100)), .0045)  # cheek, whisker pad
        d, y, t = ear(p, w); u = np.clip(t, 0, 1); wide = .0240 * (1 - u ** 1.35) ** .9 + .0004  # the ear: a bent triangle, hollow in front
        add("head", (np.maximum(np.maximum(np.abs(d) - .0016 - .0030 * np.clip(.4 - t, 0, 1), np.abs(y) - wide), np.maximum(t - 1, -t - .35) * EAR) * .8).astype(np.float32), .008)
        add(f"upper{s}", cone(p, A(.108, w * .030, .194), J[f"elbow{s}"], .038, .0245, .78), .03); add(f"fore{s}", cone(p, J[f"elbow{s}"], J[f"wrist{s}"], .0230, .0142, .95), .016)
        add(f"palm{s}", cone(p, J[f"wrist{s}"], J[f"palm{s}"], .0142, .0140), .012)
        add(f"thigh{s}", cone(p, A(-.136, w * .029, .186), J[f"knee{s}"], .053, .034, .72), .035); add(f"shin{s}", cone(p, J[f"knee{s}"], J[f"hock{s}"], .0300, .0140, .88), .02); add(f"meta{s}", cone(p, J[f"hock{s}"], J[f"sole{s}"], .0135, .0128), .012)
        for bone, a, r in ((f"paw{s}", J[f"palm{s}"], .0148), (f"foot{s}", J[f"sole{s}"], .0138)):
            add(bone, egg(p, a + A(.009, 0, -.002), (.0215, r * 1.10, .0135)), .010)
            for i in range(4): add(bone, egg(p, a + A(.0235 - .0035 * abs(i - 1.5) ** 1.4, (i - 1.5) * r * .54, -.0050), (.0098, .0060, .0090)), .004)
    add("head", egg(p, (.2385, 0, .2487), (.0110, .0100, .0065)), .006); add("head", egg(p, (.2520, 0, .2668), (.0036, .0056, .0032)), .0035)  # chin, nose
    for i in range(10): r = np.interp([i, i + 1], [0, 2, 8, 10], [.0125, .0100, .0088, .0062]); add(f"tail{i}", cone(p, J[f"tail{i}"], J[f"tail{i + 1}"], *r), .0012)
    return o
def field(p):
    d = None
    for _, q, k in parts(p): d = q if d is None else smin(d, q, k)
    for s, w in (("L", 1), ("R", -1)):  # the eye's opening: an almond, its outer corner a little higher
        t = rot("Z", w * 30) @ rot("X", w * 9); d = np.maximum(d, -egg(p, EYE[s] + A(.0098, w * .0052, 0), (.0112, .0114, .0072), t))
    return d
def skin(step=.0021):
    """Surface nets: one vertex in every cell the surface passes through, at the middle of its crossings."""
    lo, hi = A(-.50, -.075, -.010), A(.285, .075, .355); n = np.ceil((hi - lo) / step).astype(int) + 1
    g = np.empty(n, np.float32); ys, zs = np.meshgrid(np.arange(n[1]), np.arange(n[2]), indexing="ij")
    for i0 in range(0, n[0], 24):
        xs = np.arange(i0, min(i0 + 24, n[0])); p = np.empty((len(xs), n[1], n[2], 3), np.float32); p[..., 0] = xs[:, None, None]; p[..., 1] = ys; p[..., 2] = zs; g[xs] = field(p.reshape(-1, 3) * step + lo.astype(np.float32)).reshape(len(xs), n[1], n[2])
    c = np.array([(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]); m = n - 1; val = np.stack([g[i:i + m[0], j:j + m[1], k:k + m[2]] for i, j, k in c], -1); neg = val < 0; on = neg.any(-1) & ~neg.all(-1)
    cell = np.argwhere(on); v = val[on]; total = np.zeros((len(cell), 3)); count = np.zeros(len(cell))
    for a in range(8):
        for b in range(a + 1, 8):
            if np.abs(c[a] - c[b]).sum() != 1: continue
            x = (v[:, a] < 0) != (v[:, b] < 0); t = np.where(x, v[:, a] / np.where(x, v[:, a] - v[:, b], 1), 0); total += np.where(x[:, None], c[a] + t[:, None] * (c[b] - c[a]), 0); count += x
    V = (cell + total / count[:, None]) * step + lo; idx = -np.ones(m, int); idx[tuple(cell.T)] = np.arange(len(cell)); F = []
    for ax in range(3):
        u, w = (ax + 1) % 3, (ax + 2) % 3; e = np.eye(3, dtype=int); sl = [slice(1, -1)] * 3; sl[ax] = slice(0, -1); s2 = list(sl); s2[ax] = slice(1, None); a, b = g[tuple(sl)] < 0, g[tuple(s2)] < 0
        q = np.argwhere(a != b) + 1; q[:, ax] -= 1; inside = a[tuple((q - (e[u] + e[w])).T)]
        quad = np.stack([idx[tuple((q - o).T)] for o in (e[u] + e[w], e[w], 0 * e[u], e[u])], 1); quad[~inside] = quad[~inside][:, ::-1]; F.append(quad)
    F = np.concatenate(F); F = F[(F >= 0).all(1)]
    # keep the one body (drops specks)
    return V, F

# ---------------------------------------------------------------- materials
def lin(h): h = h.lstrip("#"); return tuple(((c / 12.92) if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)))
def new(name): m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); return m, m.node_tree.nodes, m.node_tree.links
def plain(name, color, rough, coat=0):
    m, N, L = new(name); o = N.new("ShaderNodeOutputMaterial"); b = N.new("ShaderNodeBsdfPrincipled"); b.inputs["Base Color"].default_value = (*lin(color), 1); b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat; L.new(b.outputs[0], o.inputs[0]); return m
def fur():
    m, N, L = new("fur"); o = N.new("ShaderNodeOutputMaterial"); h = N.new("ShaderNodeBsdfHairPrincipled"); h.parametrization = "COLOR"; h.inputs["Color"].default_value = (.0042, .0035, .0033, 1); h.inputs["Roughness"].default_value = .28; h.inputs["Radial Roughness"].default_value = .45; h.inputs["Random Roughness"].default_value = .25; L.new(h.outputs[0], o.inputs[0]); return m
def iris():
    """Yellow-green, darker at the rim, with an upright slit; +x of the eyeball looks out."""
    m, N, L = new("eye"); o = N.new("ShaderNodeOutputMaterial"); b = N.new("ShaderNodeBsdfPrincipled"); c = N.new("ShaderNodeTexCoord"); s = N.new("ShaderNodeSeparateXYZ"); L.new(c.outputs["Object"], s.inputs[0])
    def math_(op, *v): n = N.new("ShaderNodeMath"); n.operation = op; [L.new(q, n.inputs[i]) if hasattr(q, "links") else setattr(n.inputs[i], "default_value", q) for i, q in enumerate(v)]; return n.outputs[0]
    y, z = math_("DIVIDE", s.outputs[1], EYE_R), math_("DIVIDE", s.outputs[2], EYE_R); r = math_("SQRT", math_("ADD", math_("MULTIPLY", y, y), math_("MULTIPLY", z, z)))
    slit = math_("ADD", math_("POWER", math_("ABSOLUTE", math_("DIVIDE", y, .30)), 1.6), math_("POWER", math_("ABSOLUTE", math_("DIVIDE", z, .70)), 2.2))
    ramp = N.new("ShaderNodeValToRGB"); e = ramp.color_ramp.elements; e[0].position, e[0].color = .2, (*lin("#b4c044"), 1); e[1].position, e[1].color = .74, (*lin("#c2b545"), 1); q = e.new(.86); q.color = (*lin("#5e5218"), 1); q = e.new(.93); q.color = (*lin("#090806"), 1); L.new(r, ramp.inputs[0])
    n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 900; L.new(c.outputs["Object"], n.inputs["Vector"]); k = N.new("ShaderNodeMix"); k.data_type = "RGBA"; k.blend_type = "MULTIPLY"; k.inputs[0].default_value = .35; L.new(ramp.outputs[0], k.inputs[6]); L.new(n.outputs[0], k.inputs[7])
    p = N.new("ShaderNodeMix"); p.data_type = "RGBA"; w = N.new("ShaderNodeMapRange"); w.inputs[1].default_value = .85; w.inputs[2].default_value = 1.1; L.new(slit, w.inputs[0]); L.new(w.outputs[0], p.inputs[0]); p.inputs[6].default_value = (.002, .002, .002, 1); L.new(k.outputs[2], p.inputs[7])
    L.new(p.outputs[2], b.inputs["Base Color"]); L.new(p.outputs[2], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = .10; b.inputs["Roughness"].default_value = .4; b.inputs["Coat Weight"].default_value = 1; b.inputs["Coat Roughness"].default_value = .02; L.new(b.outputs[0], o.inputs[0]); return m

# ---------------------------------------------------------------- how it moves
def way(yaw, pitch): a, b = math.radians(yaw), math.radians(pitch); return A(math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))
def bend(a, c, l1, l2, toward):  # where the middle joint goes between a and c
    d = c - a; n = np.linalg.norm(d); d = d / n; n = min(n, (l1 + l2) * .999); k = (l1 * l1 - l2 * l2 + n * n) / (2 * n); t = toward - (toward @ d) * d; return a + d * k + t / np.linalg.norm(t) * math.sqrt(max(l1 * l1 - k * k, 0))
LEN = {(a, b): float(np.linalg.norm(STAND[b] - STAND[a])) for _, a, b, _ in BONES}
def look(J, yaw=0, pitch=0, tilt=0):
    """Turn the head to face yaw (left is +) and pitch (up is +), in the cat's own directions; the neck goes part of the way."""
    k = J["skull"] - J["nape"]; up = math.degrees(math.asin(k[2] / np.linalg.norm(k))); J["skull"] = J["nape"] + way(yaw * .55, up + pitch * .25) * LEN["nape", "skull"]; J["nose"] = J["skull"] + way(yaw, pitch - 6) * LEN["skull", "nose"]; J["roll"] = math.radians(tilt); return J
def tail(J, start, dirs):  # dirs: ten (yaw, pitch), from the root to the tip
    q = J["tail0"] = np.asarray(start, float)
    for i, (a, b) in enumerate(dirs): q = q + way(a, b) * LEN[f"tail{i}", f"tail{i + 1}"]; J[f"tail{i + 1}"] = q
    return J
def sit(yaw=0, pitch=0, tilt=0, breath=0, flick=0, hang=False):
    J = {k: v.copy() for k, v in STAND.items()}; b = breath * .0016
    J.update(rump=A(-.112, 0, .068), loin=A(-.074, 0, .148 + b * .5), back=A(-.012, 0, .212 + b), withers=A(.062, 0, .246 + b), nape=A(.094, 0, .292 + b), skull=A(.118, 0, .322 + b))
    for s, w in (("L", 1), ("R", -1)):
        J.update({f"shoulder{s}": A(.066, w * .036, .198 + b * .5), f"palm{s}": A(.082, w * .023, .017), f"wrist{s}": A(.076, w * .026, .051), f"toe{s}": A(.114, w * .024, .011)}); J[f"elbow{s}"] = bend(J[f"shoulder{s}"], J[f"wrist{s}"], .0715, .0745, A(-1, w * .1, 0))
        J.update({f"hip{s}": A(-.096, w * .040, .086), f"knee{s}": A(-.026, w * .064, .100), f"hock{s}": A(-.098, w * .058, .034), f"sole{s}": A(-.034, w * .058, .016), f"hindtoe{s}": A(.004, w * .060, .011)})
    if hang: tail(J, (-.144, 0, .050), [(180, -35), (180, -62), (180, -80), (180 + flick * 2, -88), (180 + flick * 4, -88), (180, -80 + flick), (180, -66 + flick * 2), (180, -45 + flick * 3), (180, -15 + flick * 4), (180, 20 + flick * 5)])
    else: tail(J, (-.142, 0, .046), [(172, -30), (150, -22), (122, -4), (95, 0), (68, 0), (45, 0), (28, 0), (14, 1 + flick), (6, 2 + flick * 2.5), (0, 3 + flick * 4)])
    return look(J, yaw, pitch, tilt)
STRIDE, DUTY = .27, .64
def walk(t, yaw=0, pitch=0, sway=0):
    """One step cycle is t going 0 to 1, walking on the spot: the ground passes under it at STRIDE a cycle."""
    J = {k: v.copy() for k, v in STAND.items()}; c = lambda k, o=0: math.cos(math.tau * (k * t + o))
    for n, z, y in (("rump", c(2, .10) * .003, c(1, .0) * .005), ("loin", c(2, .18) * .003, c(1, .05) * .004), ("back", c(2, .3) * .003, 0), ("withers", c(2, .45) * .004, -c(1, .2) * .004), ("nape", .010 + c(2, .5) * .003, -c(1, .2) * .003), ("skull", .008 + c(2, .55) * .002, 0)): J[n] = J[n] + A(0, y, z)
    for s, w, o in (("L", 1, 0), ("R", -1, .5)):
        for front, off in ((True, .27), (False, .0)):
            u = (t + o + off) % 1; mid = (.108 if front else -.146); reach = STRIDE * DUTY / 2
            if u < DUTY: k = u / DUTY; x, z, roll = mid + reach * (1 - 2 * k), 0, max(0, (k - .72) / .28)
            else: k = (u - DUTY) / (1 - DUTY); e = k * k * (3 - 2 * k); x, z, roll = mid - reach + 2 * reach * e, math.sin(math.pi * k) * (.034 if front else .026), (1 - k) ** 2
            y = w * .020
            if front:
                hand = A(x, y, .016 + z + roll * .012); lean = 86 + roll * 62 - 14 * (1 if u < DUTY else 1 - roll) * (1 - 2 * min(1, u / DUTY)); J[f"palm{s}"] = hand; J[f"wrist{s}"] = hand + way(180, 180 - lean if lean > 90 else lean) * .034 * A(-1 if lean <= 90 and False else 1, 1, 1); J[f"toe{s}"] = hand + way(0, -8 - roll * 55) * .032
                sh = J["withers"] + A(.004 + .012 * math.cos(math.tau * u), w * .030, -.026 + .006 * math.sin(math.tau * u)); J[f"shoulder{s}"] = sh; J[f"elbow{s}"] = bend(sh, J[f"wrist{s}"], .0725, .0745, A(-1, w * .12, 0))
            else:
                hand = A(x, y, .016 + z + roll * .014); lean = 100 + (0 if u >= DUTY else (u / DUTY - .5) * -26) + roll * 34; J[f"sole{s}"] = hand; J[f"hock{s}"] = hand + A(math.cos(math.radians(lean)), 0, math.sin(math.radians(lean))) * .067; J[f"hindtoe{s}"] = hand + way(0, -8 - roll * 50) * .038
                hp = J["rump"] + A(.023, w * .030, -.022); J[f"hip{s}"] = hp; J[f"knee{s}"] = bend(hp, J[f"hock{s}"], .077, .091, A(1, w * .16, 0))
    q = sway + 7 * c(1, .1); tail(J, J["rump"] + A(-.033, 0, .010), [(180 + q * .3, 38), (180 + q * .5, 58), (180 + q * .7, 72), (180 + q, 80), (180 + q, 85), (180 + q, 84), (180 + q * 1.4, 72), (180 + q * 1.6, 44), (180 + q * 1.8, 8), (180 + q * 2, -28)])
    return look(J, yaw, pitch - 4)

# ---------------------------------------------------------------- the cat
HEAD = 1.18  # a shade larger than it was modelled
class Cat:
    def __init__(self, hairs=230000, seed=3, step=.0021):
        self.r = np.random.default_rng(seed); col = bpy.context.scene.collection
        V, F = skin(step); self.V, self.F = V, F; me = bpy.data.meshes.new("cat"); me.from_pydata(V.tolist(), [], F.tolist()); me.update(); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); self.body = bpy.data.objects.new("cat", me); col.objects.link(self.body)
        # weights: each point belongs to the volumes nearest it
        W = np.zeros((len(V), len(NAMES))); best = np.full((len(V), len(NAMES)), 9.0); nxt = V.astype(np.float32)
        for b, d, _ in parts(nxt): i = NAMES.index(b); best[:, i] = np.minimum(best[:, i], d)
        W = np.exp(-(best - best.min(1, keepdims=True)) / .0065); W[W < .02] = 0; h = NAMES.index("head"); solid = (V[:, 0] > .212) | (V[:, 2] > .296) & (V[:, 0] > .15); W[solid] = 0; W[solid, h] = 1; W /= W.sum(1, keepdims=True)
        for i, n in enumerate(NAMES):
            g = self.body.vertex_groups.new(name=n); q = np.nonzero(W[:, i])[0]; w = np.round(W[q, i], 2)
            for u in np.unique(w[w > 0]): g.add(q[w == u].tolist(), float(u), "REPLACE")
        ad = bpy.data.armatures.new("bones"); self.rig = bpy.data.objects.new("cat rig", ad); col.objects.link(self.rig); bpy.context.view_layer.objects.active = self.rig; bpy.ops.object.mode_set(mode="EDIT")
        for n, a, b, up in BONES: e = ad.edit_bones.new(n); e.head, e.tail = STAND[a], STAND[b]; e.parent = ad.edit_bones[up] if up else None
        bpy.ops.object.mode_set(mode="OBJECT"); self.body.parent = self.rig; mod = self.body.modifiers.new("bones", "ARMATURE"); mod.object = self.rig; mod.use_deform_preserve_volume = True
        self.rest = {b.name: b.matrix_local.copy() for b in ad.bones}
        me.materials.append(plain("skin", "#0b0a0a", .75)); me.materials.append(plain("nose", "#1c1716", .42, .2)); c = V[F].mean(1); nose = (np.linalg.norm((c - A(.2545, 0, .2672)) / A(.0034, .0048, .0028), axis=1) < 1); kind = nose.astype(np.int32); me.materials.append(plain("inside the ear", "#2a1f1d", .75))
        for w in (1, -1): d, y, t = ear(c, w); kind[(d > .0004) & (np.abs(y) < .0172 * (1 - np.clip(t, 0, 1) ** 1.35)) & (t > -.02) & (t < .86) & (d < .01) & (c[:, 1] * w > 0)] = 2
        me.polygons.foreach_set("material_index", kind); self.kind = kind
        # eyes
        self.eyes, self.lids, self.lid = {}, {}, .30; im = iris()
        for s in "LR":
            q = bpy.data.meshes.new("eye"); import bmesh; bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=EYE_R); bm.to_mesh(q); bm.free(); q.polygons.foreach_set("use_smooth", [True] * len(q.polygons)); q.materials.append(im); o = bpy.data.objects.new("eye " + s, q); col.objects.link(o); o.parent = self.rig; self.eyes[s] = o
            v = [(EYE_R * 1.035 * math.cos(a) * math.cos(b), EYE_R * 1.035 * math.sin(a), EYE_R * 1.035 * math.cos(a) * math.sin(b)) for a in np.linspace(-1.5, 1.5, 25) for b in np.linspace(0, math.pi, 25)]; f = [(i * 25 + j, i * 25 + j + 1, i * 25 + j + 26, i * 25 + j + 25) for i in range(24) for j in range(24)]
            q = bpy.data.meshes.new("lid"); q.from_pydata(v, [], f); q.update(); q.polygons.foreach_set("use_smooth", [True] * len(f)); q.materials.append(me.materials[0]); o = bpy.data.objects.new("lid " + s, q); col.objects.link(o); o.parent = self.rig; self.lids[s] = o
        self._fur(hairs, col); self.gaze = (0, 0); self.pose(STAND)

    def _fur(self, n, col):
        V, F, r = self.V, self.F, self.r; T = np.concatenate([F[:, :3], F[:, [0, 2, 3]]]); a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; cr = np.cross(b - a, c - a); area = np.linalg.norm(cr, axis=1); mid = (a + b + c) / 3
        head = mid[:, 0] > .185; weight = area * np.where(head, 4.5, 1); weight[np.linalg.norm((mid - A(.2545, 0, .2672)) / A(.0036, .0052, .0031), axis=1) < 1] = 0
        weight[np.tile(self.kind, 2) == 2] *= .55
        for s in "LR": weight[np.linalg.norm(mid - EYE[s], axis=1) < EYE_R + .0012] = 0
        t = r.choice(len(T), n, p=weight / weight.sum()); u, v = r.random(n), r.random(n); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]; self.T, self.bary = T[t], np.stack([1 - u - v, u, v], 1)
        P = (V[self.T] * self.bary[:, :, None]).sum(1); vn = np.zeros_like(V); [np.add.at(vn, T[:, i], cr) for i in range(3)]; vn /= np.linalg.norm(vn, axis=1)[:, None] + 1e-12; N = (vn[self.T] * self.bary[:, :, None]).sum(1); N /= np.linalg.norm(N, axis=1)[:, None]
        d = np.stack([q for _, q, _ in parts(P.astype(np.float32))], 1); names = [q for q, _, _ in parts(P[:1].astype(np.float32))]; own = np.array(names)[d.argmin(1)]
        comb = np.zeros((n, 3)); length = np.full(n, .0125)
        def lay(m, way, l): comb[m] = way if np.ndim(way) == 1 else way[m]; length[m] = l
        from_nose = P - A(.256, 0, .267); from_nose /= np.linalg.norm(from_nose, axis=1)[:, None]
        for k in NAMES:
            m = own == k
            if not m.any(): continue
            a_, b_ = next((STAND[x], STAND[y]) for q, x, y, _ in BONES if q == k); way = (b_ - a_) / np.linalg.norm(b_ - a_)
            if k in ("pelvis", "waist", "chest"): lay(m, A(-1, 0, -.42), .0160)
            elif k in ("neck", "occiput"): lay(m, A(-.8, 0, -.62), .0145)
            elif k == "head": lay(m, from_nose, .0030 + .0150 * np.clip((.238 - P[m, 0]) / .055, 0, 1) ** 1.3 - .0012 * (P[m, 0] > .242))
            elif k.startswith("tail"): lay(m, way, .0190)
            elif k.startswith(("upper", "thigh")): lay(m, way + A(-.5, 0, 0), .0145)
            elif k.startswith(("paw", "foot")): lay(m, way, .0065)
            else: lay(m, way + A(-.15, 0, 0), .0095)
        e = (P[:, 2] > .310) & (own == "head") & (np.abs(P[:, 1]) > .012); comb[e] = np.stack([np.full(e.sum(), -.25), np.sign(P[e, 1]) * .45, np.ones(e.sum())], 1); length[e] = .0050
        belly = (N[:, 2] < -.5) & np.isin(own, ["pelvis", "waist", "chest"]); length[belly] = .021
        w = np.exp(-(d - d.min(1, keepdims=True)) / .006); by = {k: length[own == k].mean() if (own == k).any() else .01 for k in set(names)}; soft = (w * np.array([by[k] for k in names])).sum(1) / w.sum(1); m = (own != "head") & ~belly; length[m] = soft[m]
        comb -= (comb * N).sum(1, keepdims=True) * N; comb /= np.linalg.norm(comb, axis=1)[:, None] + 1e-9
        # neighbouring hairs fall together: a slow wander in the direction, and a few strays
        wave = np.sin(P @ A(210, 90, 130) + 1.3) * .16 + np.sin(P @ A(-120, 260, 190)) * .13; comb = comb + np.cross(N, comb) * (wave[:, None] + r.normal(0, .10, (n, 1))); lift = np.clip(r.normal(.30, .08, n), .10, .7); lift[e] = .18; lift[r.random(n) < .006] = .7
        self.length = length * r.uniform(.72, 1.12, n); self.N0, self.way0, self.lift = N, comb, lift; self.frame0 = self._frames(V)
        h = bpy.data.hair_curves.new("fur"); h.add_curves([5] * n); self.hair = bpy.data.objects.new("fur", h); col.objects.link(self.hair); h.materials.append(fur()); rad = h.attributes.new("radius", "FLOAT", "POINT"); k = np.array([1, .95, .8, .5, .06], np.float32); base = np.where(own == "head", .000042, .000066) * r.uniform(.8, 1.2, n); rad.data.foreach_set("value", (base[:, None] * k).astype(np.float32).ravel())
        # whiskers
        w = []; 
        for s in (1, -1):
            for i in range(9): row, q = i % 3, i // 3; w.append((A(.2470 - q * .0035, s * (.0165 + q * .0015), .2565 + row * .0032), A(.18 - .22 * q, s, .10 * (row - 1) + r.normal(0, .06)), r.uniform(.036, .052)))
            for i in range(3): w.append((A(.2230, s * .0150, .2960), A(.35, s * (.35 + .25 * i), .9), r.uniform(.018, .026)))
        self.whisk = w; q = bpy.data.hair_curves.new("whiskers"); q.add_curves([8] * len(w)); self.wh = bpy.data.objects.new("whiskers", q); col.objects.link(self.wh); q.materials.append(plain("whisker", "#a8a298", .35)); rad = q.attributes.new("radius", "FLOAT", "POINT"); rad.data.foreach_set("value", np.tile(np.linspace(.00011, .00002, 8), len(w)).astype(np.float32)); self.hair.parent = self.wh.parent = self.rig

    def _frames(self, V):
        a, b, c = (V[self.T[:, i]] for i in range(3)); x = b - a; x /= np.linalg.norm(x, axis=1)[:, None] + 1e-12; z = np.cross(b - a, c - a); z /= np.linalg.norm(z, axis=1)[:, None] + 1e-12; return np.stack([x, np.cross(z, x), z], 2)

    def bones(self, J):
        """Turn each bone from where it stood to where the pose puts it, the shortest way round, carried by its parent."""
        out = {}
        for n, a, b, up in BONES:
            R0 = self.rest[n].to_3x3(); carried = (out[up].to_3x3() @ self.rest[up].to_3x3().inverted() if up else Matrix.Identity(3)) @ R0; way = Vector(J[b] - J[a]).normalized(); turn = carried.col[1].normalized().rotation_difference(way).to_matrix(); M = (turn @ carried).to_4x4()
            if n == "head" and "roll" in J: M = (Matrix.Rotation(J["roll"], 3, way) @ M.to_3x3()).to_4x4()
            M.translation = Vector(J[a]); out[n] = M
        out["head"] = out["head"] @ Matrix.Scale(HEAD, 4)
        return out

    def pose(self, J, gaze=None, key=None, lid=None):  # gaze: the eyes' own turn; lid: 0 wide open, 1 shut
        if lid is not None: self.lid = lid
        J = {**STAND, **J}; M = self.bones(J); vl = bpy.context.view_layer
        for n, _, _, up in BONES:
            pb = self.rig.pose.bones[n]; pb.rotation_mode = "QUATERNION"; local = (M[up] @ self.rest[up].inverted() @ self.rest[n]).inverted() @ M[n] if up else self.rest[n].inverted() @ M[n]; pb.matrix_basis = local
            if key is not None: pb.keyframe_insert("rotation_quaternion", frame=key); pb.keyframe_insert("location", frame=key)
        vl.update(); ev = self.body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; V = np.empty(len(self.V) * 3, np.float32); ev.vertices.foreach_get("co", V); V = V.reshape(-1, 3).astype(float); self.now = V
        P = (V[self.T] * self.bary[:, :, None]).sum(1); turn = np.einsum("nij,nkj->nik", self._frames(V), self.frame0); N = np.einsum("nij,nj->ni", turn, self.N0); way = np.einsum("nij,nj->ni", turn, self.way0)
        s = np.linspace(0, 1, 5)[None, :, None]; L = self.length[:, None, None]; l = self.lift[:, None, None]; pts = P[:, None] + L * (way[:, None] * (s * (1 - .25 * l)) + N[:, None] * (l * (1.5 * s - .85 * s * s)))
        self.hair.data.attributes["position"].data.foreach_set("vector", pts.astype(np.float32).ravel()); self.hair.data.update_tag()
        H = np.array(M["head"] @ self.rest["head"].inverted()); at = lambda p: H[:3, :3] @ p + H[:3, 3]; q = np.linspace(0, 1, 8)[:, None]; w = [np.array([at(p + d / np.linalg.norm(d) * l * k + A(-.012, 0, -.010) * k * k) for k in q[:, 0]]) for p, d, l in self.whisk]
        self.wh.data.attributes["position"].data.foreach_set("vector", np.concatenate(w).astype(np.float32).ravel()); self.wh.data.update_tag()
        if gaze is not None: self.gaze = gaze
        for s, o in self.eyes.items(): o.matrix_local = M["head"] @ self.rest["head"].inverted() @ Matrix.Translation(EYE[s]) @ Matrix.Rotation(math.radians((17 if s == "L" else -17) + self.gaze[0]), 4, "Z") @ Matrix.Rotation(-math.radians(self.gaze[1]), 4, "Y")
        for s, o in self.lids.items(): w = 1 if s == "L" else -1; o.matrix_local = M["head"] @ self.rest["head"].inverted() @ Matrix.Translation(EYE[s]) @ Matrix.Rotation(math.radians(30 * w), 4, "Z") @ Matrix.Rotation(math.radians(5 * w), 4, "X") @ Matrix.Rotation(math.radians(-62 + 100 * self.lid), 4, "Y")
        vl.update()
    def place(self, at, turn=0): self.rig.location = at; self.rig.rotation_euler = (0, 0, turn); bpy.context.view_layer.update()
    def hide(self, v=True): [setattr(o, "hide_render", v) for o in (self.body, self.hair, self.wh, *self.eyes.values(), *self.lids.values())]

if __name__ == "__main__":
    import time; from kit import *; t = time.time(); sys.argv += [""] * 3; out, views = Path(sys.argv[1]), (sys.argv[2] or "side,front,quarter").split(","); h = int(sys.argv[3] or 420)
    c = Cat(); print("built", len(c.V), "points", round(time.time() - t, 1), "s", flush=True)
    box(-4, 4, -4, 4, -.1, 0, mat("floor", "#8c8c88", .8), 0); box(-4, 4, 1.6, 1.7, 0, 4, mat("wall", "#a8a49a", .9), 0)
    w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (.75, .85, 1, 1); bg.inputs[1].default_value = .9; k = lamp("SUN", "sun", energy=4.5, angle=.02, color=(1, .86, .66)); k.rotation_euler = (math.radians(48), 0, math.radians(28))
    cd = bpy.data.cameras.new("cam"); cam = put(bpy.data.objects.new("cam", cd)); S.camera = cam; cd.lens = 70
    V_ = {"side": ((-.02, -1.75, .30), (-.02, 0, .19)), "front": ((1.5, -.12, .34), (.05, 0, .19)), "quarter": ((1.05, -1.15, .42), (0, 0, .18)), "face": ((.86, -.10, .37), (.13, 0, .325)), "face3": ((.72, -.52, .40), (.12, 0, .32)), "faceside": ((.14, -.80, .34), (.14, 0, .32)), "back": ((-1.2, -1.0, .6), (-.02, 0, .18))}
    P_ = {"stand": STAND, "sit": sit(), "sitlook": sit(yaw=-48, pitch=4, tilt=5), "hang": sit(hang=True, yaw=-25, pitch=-22), **{f"walk{i}": walk(i / 8) for i in range(8)}}
    for v in views:
        v_, _, q_ = v.partition(":"); c.pose(P_[q_ or "stand"]); p, q = map(Vector, V_[v_]); cam.location = p; cam.rotation_euler = (p - q).to_track_quat("Z", "Y").to_euler(); render(out / f"{v.replace(':', '-')}.exr", h, 1.2, 40)
    from develop import *
    ims = [film(x := load(out / f"{v.replace(':', '-')}.exr")[:, :, :3] * 1.25, x) for v in views]; n = min(4, len(ims)); save(np.concatenate([np.concatenate(ims[i:i + n], 1) for i in range(len(ims) // n - 1, -1, -1) for i in [i * n]], 0), out / "sheet.png"); print("done", round(time.time() - t, 1), "s")
