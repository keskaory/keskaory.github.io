"""What's outside the station: the morning sky over the bay, the Campanile through the first tall window,
and far off past the end of the platform, a glimpse of the Golden Gate Bridge.

Life-size, in metres, standing where they line up from the platform. Far things are lit by the same sun, but
as if through a dark glass (DIM): the hall is exposed for its shade, and they would burn out to white.
"""
import math, random
import numpy as np, bpy
from kit import lin, mesh, box, lathe, tube, leaves, group
EYE = (-1.0, -6.6); DIM = .15; AIR = (.52, .46, .37); PX = 912  # where the platform view stands; the air's colour near the horizon
def toward(angle, d): a = math.radians(angle); return EYE[0] - d * math.sin(a), EYE[1] + d * math.cos(a)  # degrees left of straight down the platform

def sky(world, bg):
    """What you see is a morning sky; what lights the hall stays as it was."""
    N, L = world.node_tree.nodes, world.node_tree.links; out = next(n for n in N if n.type == "OUTPUT_WORLD")
    co = N.new("ShaderNodeTexCoord"); s = N.new("ShaderNodeSeparateXYZ"); L.new(co.outputs["Generated"], s.inputs[0])
    r = N.new("ShaderNodeValToRGB"); L.new(s.outputs[2], r.inputs[0]); e = r.color_ramp.elements; e[0].position, e[0].color = 0, (*AIR, 1); e[1].position, e[1].color = .5, (.13, .21, .32, 1)
    for p, c in ((.06, (.5, .455, .39)), (.16, (.33, .37, .4)), (.3, (.2, .28, .37))): e.new(p).color = (*c, 1)
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2.2, 2.2, 13); mp.inputs["Rotation"].default_value = (.05, .08, 0); L.new(co.outputs["Generated"], mp.inputs[0])  # long low cloud
    n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.6; n.inputs["Detail"].default_value = 7; n.inputs["Roughness"].default_value = .55; L.new(mp.outputs[0], n.inputs[0])
    k = N.new("ShaderNodeValToRGB"); L.new(n.outputs[0], k.inputs[0]); k.color_ramp.elements[0].position = .47; k.color_ramp.elements[1].position = .72; k.color_ramp.elements[1].color = (.6, .6, .6, 1)
    m = N.new("ShaderNodeMix"); m.data_type = "RGBA"; L.new(k.outputs[0], m.inputs[0]); L.new(r.outputs[0], m.inputs[6]); m.inputs[7].default_value = (.62, .53, .43, 1)
    see = N.new("ShaderNodeBackground"); L.new(m.outputs[2], see.inputs[0]); lp = N.new("ShaderNodeLightPath"); mx = N.new("ShaderNodeMixShader"); L.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); L.new(bg.outputs[0], mx.inputs[1]); L.new(see.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])

def far(name, color, air, dim=DIM):
    """A distant surface, `air` of the way to the colour of the haze."""
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); o = N.new("ShaderNodeOutputMaterial"); d = N.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (*(c * dim for c in lin(color)), 1)
    e = N.new("ShaderNodeEmission"); e.inputs[0].default_value = (*AIR, 1); x = N.new("ShaderNodeMixShader"); x.inputs[0].default_value = air; L.new(d.outputs[0], x.inputs[1]); L.new(e.outputs[0], x.inputs[2]); L.new(x.outputs[0], o.inputs[0]); return m
def flat(name, c): m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; N.clear(); o = N.new("ShaderNodeOutputMaterial"); e = N.new("ShaderNodeEmission"); e.inputs[0].default_value = (*c, 1); m.node_tree.links.new(e.outputs[0], o.inputs[0]); return m

def campanile(at, turn, base=-3):
    stone, pale, deep, spire = far("granite", "#d9d0bd", .08, .27), far("granite trim", "#e6dfce", .08, .3), far("belfry", "#33332f", .1), far("spire", "#a3c2b4", .08, .32); q = []
    def slab(w, z0, z1, m, w1=None): a, b = w / 2, (w1 or w) / 2; q.append(mesh("slab", [(sx * a, sy * a, z0) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(sx * b, sy * b, z1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], m))
    def face(poly, out, m):  # the same flat shape on each of the four sides, `out` metres from the middle
        for k in range(4): c, s = math.cos(k * math.pi / 2), math.sin(k * math.pi / 2); q.append(mesh("face", [(u * c + out * s, u * s - out * c, z) for u, z in poly], [tuple(range(len(poly)))], m))
    slab(11.4, 0, 61.5, stone, 10.5)
    for u in (-1, 1): face([(u * 5.5 - .75, 0), (u * 5.5 + .1, 0), (u * 5.12 + .1, 61.5), (u * 5.12 - .75, 61.5)][::1], 5.86, pale)
    for z in range(8, 52, 9): face([(-.28, z), (.28, z), (.28, z + 3.4), (-.28, z + 3.4)], 5.95 - z * .0075, deep)
    ring = [(1.0 * 2.5 * math.cos(a), 56.2 + 2.5 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)]; face(ring, 5.5, pale)
    def hand(a, l, w): d, n = (math.sin(a), math.cos(a)), (math.cos(a), -math.sin(a)); face([(n[0] * w * s - d[0] * .4 * (t == 0) + d[0] * l * t, 56.2 + n[1] * w * s - d[1] * .4 * (t == 0) + d[1] * l * t) for s, t in ((-1, 0), (1, 0), (1, 1), (-1, 1))], 5.54, deep)
    hand(math.radians(60), 2.2, .16); hand(math.radians(215), 1.5, .22)  # ten past seven
    slab(12, 61.5, 62.4, pale); slab(10.6, 62.4, 75, stone)
    for u in (-2.75, 0, 2.75): face([(u - .98, 63.6), (u + .98, 63.6), (u + .98, 71)] + [(u + .98 * math.cos(a), 71 + .98 * math.sin(a)) for a in np.linspace(0, math.pi, 12)[1:-1]] + [(u - .98, 71)], 5.34, deep)
    slab(11.4, 75, 75.7, pale); slab(12.4, 75.7, 76.4, pale); slab(11.2, 76.4, 78, stone)
    for sx in (-1, 1):
        for sy in (-1, 1): o = mesh("obelisk", [(sx * 5 + a * .8, sy * 5 + b * .8, 76.4) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(sx * 5 + a * .55, sy * 5 + b * .55, 80) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(sx * 5, sy * 5, 84)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 8), (5, 6, 8), (6, 7, 8), (7, 4, 8)], pale); q.append(o)
    slab(8.2, 78, 90.5, spire, 1.7); slab(1.9, 90.5, 91, pale); q.append(lathe([(.62, 91), (.62, 93), (.3, 93.4), (.12, 95.2), (0, 95.6)], deep, (0, 0, 0), 12))
    group(q, (*at, base), turn)

def conifer(p, h, m, r):  # a tall dark tree, wide at the foot
    n = int(h * 9); z = r.uniform(.08, 1, n); a = r.uniform(0, 6.28, n); k = (1 - z) ** .8 * h * .2 * r.uniform(.5, 1, n); return np.stack([p[0] + k * np.cos(a), p[1] + k * np.sin(a), -3 + z * h], 1)
def grove(r):
    deep, mid = far("conifers", "#3f6132", .07, .5), far("broad trees", "#7f9440", .07, .5); C, B = [], []
    for a in np.arange(16.5, 33, .62): d = r.uniform(290, 400); C.append(conifer(toward(a + r.uniform(-.3, .3), d), r.uniform(12, 25) * d / 340, deep, r))
    for a in np.arange(16, 33, .8):  # rounder ones in front of them
        d = r.uniform(180, 260); x, y = toward(a, d); v = r.normal(size=(70, 3)); v /= np.linalg.norm(v, axis=1)[:, None]; k = r.uniform(3.5, 6); B.append(v * (k, k, k * .7) + (x, y, -2 + k * .4))
    leaves(np.concatenate(C), .55, 7, .75, deep); leaves(np.concatenate(B), .5, 8, .55, mid)

def golden_gate(near, across, water):
    """Its two towers, `near` the closer; the road and cables run on from it toward `across` degrees right of the line of sight."""
    m = far("international orange", "#c23f24", .04, .24); n = np.array(near); los = n - np.array(EYE); los /= np.linalg.norm(los); a = math.radians(across); al = np.array([los[0] * math.cos(a) + los[1] * math.sin(a), los[1] * math.cos(a) - los[0] * math.sin(a)]); sd = np.array([al[1], -al[0]])
    P = lambda s, t, z: (*(n + al * s + sd * t), water + z)
    def beam(s0, s1, t0, t1, z0, z1, k=1.0): mid = ((s0 + s1) / 2, (t0 + t1) / 2); v = [P(s, t, z) for z, q in ((z0, 1), (z1, k)) for s, t in ((mid[0] + (s0 - mid[0]) * q, mid[1] + (t0 - mid[1]) * q), (mid[0] + (s1 - mid[0]) * q, mid[1] + (t0 - mid[1]) * q), (mid[0] + (s1 - mid[0]) * q, mid[1] + (t1 - mid[1]) * q), (mid[0] + (s0 - mid[0]) * q, mid[1] + (t1 - mid[1]) * q))]; mesh("beam", v, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m)
    SPAN, SIDE, DECK, TOP = 1280, 343, 67, 227
    for s in (0, SPAN):
        for t in (-14, 14):
            for z0, z1, w in ((0, 67, 8), (67, 112, 7), (112, 150, 6.2), (150, 190, 5.4), (190, TOP, 4.6)): beam(s - w, s + w, t - w * .62, t + w * .62, z0, z1)  # stepping in as it goes up
        for z, h in ((104, 9), (143, 8), (183, 7), (218, 8)): beam(s - 5, s + 5, -14, 14, z, z + h)
        for z0, z1 in ((8, 34), (34, 60)):
            for q in (-1, 1): tube([P(s, -14 * q, z0), P(s, 14 * q, z1)], 1.6, m, res=2)
    beam(-SIDE - 500, SPAN + SIDE + 500, -14, 14, DECK - 7.5, DECK + 1)
    cable = lambda s: DECK + 5 + (TOP - DECK - 5) * ((s - SPAN / 2) / (SPAN / 2)) ** 2 if 0 <= s <= SPAN else DECK + 2 + (TOP - DECK - 2) * (1 - (-s if s < 0 else s - SPAN) / SIDE) ** 1.25
    ss = np.concatenate([np.linspace(-SIDE, 0, 16), np.linspace(0, SPAN, 50)[1:], np.linspace(SPAN, SPAN + SIDE, 16)[1:]])
    for t in (-14, 14): tube([P(s, t, cable(s)) for s in ss], 1.7, m, res=2); [tube([P(s, t, DECK), P(s, t, cable(s))], .35, m, res=1) for s in np.arange(-SIDE + 30, SPAN + SIDE, 30) if cable(s) > DECK + 8]

def haze(S, cam, w, h, wall, end, most=.36):
    """Morning air: everything pales a little more with every metre, from a few steps ahead of you out to the shore, and never past `most`.
    What shows through the side windows counts as being as far off as the window, so the Campanile stays clear."""
    S.view_layers[0].use_pass_mist = True; k = S.world.mist_settings; k.start, k.depth, k.falloff = 12, 130, "LINEAR"
    t = bpy.data.node_groups.new("air", "CompositorNodeTree"); S.compositing_node_group = t; S.render.use_compositing = True; t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    N, L = t.nodes, t.links; r = N.new("CompositorNodeRLayers"); o = N.new("NodeGroupOutput"); c = N.new("ShaderNodeFloatCurve"); x = N.new("ShaderNodeMix"); x.data_type = "RGBA"
    q = c.mapping.curves[0].points; q[0].location = (0, 0); q[1].location = (1, most); [q.new(a, b * most) for a, b in ((.06, .1), (.14, .28), (.3, .58), (.55, .85))]; c.mapping.update()
    m = cam.matrix_world.to_3x3(); across, ahead = m.col[0], -m.col[2]; wide = math.tan(cam.data.angle_y / 2) * w / h; near = np.ones(w, np.float32)
    for i in range(w):
        d = ahead + across * ((2 * (i + .5) / w - 1) * wide); far_off = (wall - cam.location.x) / d.x if d.x < 0 else 1e9; y = cam.location.y + far_off * d.y
        if y < end: near[i] = min(1, max(0, (far_off * d.length - k.start) / k.depth))
    px = np.ones((h, w, 4), np.float32); px[:, :, :3] = near[None, :, None]; im = bpy.data.images.new("window distance", w, h, float_buffer=True); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(px.ravel()); im.pack()
    g = N.new("CompositorNodeImage"); g.image = im; lo = N.new("ShaderNodeMath"); lo.operation = "MINIMUM"; dn = N.new("CompositorNodeDenoise"); L.new(r.outputs["Mist"], dn.inputs[0]); L.new(dn.outputs[0], lo.inputs[0]); L.new(g.outputs[0], lo.inputs[1]); L.new(lo.outputs[0], c.inputs["Value"]); L.new(c.outputs[0], x.inputs[0]); L.new(r.outputs["Image"], x.inputs[6]); x.inputs[7].default_value = (.56, .5, .41, 1); L.new(x.outputs[2], o.inputs[0])

def build(blocks, mat):
    r = np.random.default_rng(12); W = -32
    ground = far("far ground", "#6d7650", .3, .3); box(-900, 500, 185, 420, -9, -2.2, ground, 0); box(-900, -60, -40, 420, -9, -2.2, ground, 0)
    mesh("bay", [(-9000, 400, W), (9000, 400, W), (9000, 16000, W), (-9000, 16000, W)], [(0, 1, 2, 3)], flat("bay", (.40, .385, .345)))
    for k, (d, top, c) in enumerate(((7600, 330, (.27, .285, .29)), (10500, 560, (.36, .355, .335)))):  # the headlands over the water
        xs = np.linspace(-6500, 5500, 220); h = top * (.42 + .26 * np.sin(xs * .0011 + 1.9 + k * 2.4) + .13 * np.sin(xs * .0037 + k) + .04 * np.sin(xs * .011)); mesh("headland", [(x, d, W - 5) for x in xs] + [(x, d + 300, W + max(z, 12)) for x, z in zip(xs, h)], [(i, i + 1, 221 + i, 220 + i) for i in range(219)], flat(f"headland {k}", c))
    # past the roof the platform lies in full sun: its paving and strip again, darker, so they hold their pattern
    mix = lambda c1, c2, k: "#" + "".join(f"{round(int(c1[i:i + 2], 16) * (1 - k) + int(c2[i:i + 2], 16) * k):02x}" for i in (1, 3, 5))
    for i in range(12):  # a course at a time, so there's no line where it starts
        k = min(1, (i + 1) / 11); y = 24 + i * 1.2; m = blocks(f"paving in the sun {i}", mix("#77736a", "#4a4841", k), mix("#858075", "#56534b", k), .6, .6, 0, .006 + .006 * k, .38 + .22 * k, .04, .5 - .2 * k, mortar=mix("#2a2c29", "#26251f", k)); box(-3 if y < 27 else -3.3, .7, y, y + 1.2 if i < 11 else 60, -.05, .001 + i * .0001, m, 0)
    box(.06, .66, 27.6, 60, -.02, .008, mat("strip in the sun", "#7a5514", .8), 0); box(.7, .9, 27.6, 60, -.05, .009, mat("kerb in the sun", "#54514a", .85), 0)
    # planting beside the platform and past its end, never on it; then rounder and paler masses, one behind another, down to the water
    r2 = np.random.default_rng(5); H = []; heart = far("hedge heart", "#4b6128", .08, .45)
    def bush(x, y, z, k, h, m=heart, to=H, n=90):  # leaves on a rounded mass, solid inside
        v = r2.normal(size=(n, 3)); v /= np.linalg.norm(v, axis=1)[:, None]; to.append(v * (k, k, h) + (x, y, z)); lathe([(k * .97 * math.cos(a), h * .97 * math.sin(a)) for a in np.linspace(-1.2, math.pi / 2, 9)], m, (x, y, z), 14)
    mat_edge = mat("edging in the sun", "#5e5a50", .85); box(-3.42, -3.24, 36, 60.18, -.3, .07, mat_edge, .02); box(-3.42, .9, 60, 60.18, -.3, .035, mat_edge, .015)  # a stone edge holds it back
    for y in np.arange(36.6, 60, .42):  # beside
        g = (y - 36) / 24
        for x in (-3.5, -4.1, -4.8, -5.6): k = (.24 + .3 * g) * r2.uniform(.75, 1.2); bush(x - k, y + r2.uniform(-.2, .2), -.25, k, (.4 + .5 * g) * r2.uniform(.75, 1.2), n=60)
    for y in np.arange(60.7, 67, .5):  # past the end, low at first
        g = (y - 60.7) / 6.3
        for x in np.arange(-6.5, .7, .5): k = (.28 + .35 * g) * r2.uniform(.8, 1.2); bush(min(x + r2.uniform(-.2, .2), .7 - k), y + r2.uniform(-.1, .2), -.45, k, (.62 + .65 * g) * r2.uniform(.78, 1.2), n=60)
    for y, x0, x1, top, k0, air, c in ((74, -16, .2, .95, 1.1, .04, "#6b8038"), (84, 5.2, 30, 1.0, 1.4, .05, "#6b8038"), (104, -26, -.4, 1.3, 2, .1, "#73853f"), (112, 6.5, 40, 1.4, 2.2, .12, "#73853f"), (150, -40, -.6, 1.5, 3, .2, "#7b8a4c"), (165, 7.5, 60, 1.6, 3.2, .22, "#7b8a4c"), (235, -60, 90, 1.5, 5, .36, "#83905a")):
        P, m = [], far(f"planting {y}", c, air, .42)
        for x in np.arange(x0, x1, k0 * .75): k = k0 * r2.uniform(.75, 1.25); t = top * r2.uniform(.7, 1.15); bush(min(x, x1 - k) if x1 < 1 else x + k * .5, y + r2.uniform(-3, 3), -1.2, k, t + 1.2, m, P, 80)
        leaves(np.concatenate(P), .06 * k0 + .04, 9, .06 * k0 + .03, m)
    box(.92, 60, 27.6, 190, -1.4, -1.243, mat("ballast in the sun", "#4d483e", .95, scan="concrete", size=.8, bump=1), 0)
    leaves(np.concatenate(H), .09, 12, .08, far("hedge", "#5c7a34", .06, .5)); box(-60, -3.33, 27.6, 62, -.62, -.59, far("grass in the sun", "#75883f", .06, .4), 0)
    grove(r); campanile(toward(25.2, 520), math.radians(-40)); golden_gate(toward(1.35, 5100), 24, W)
