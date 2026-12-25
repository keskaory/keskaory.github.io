"""The front of the train: a stainless cab with a real room behind its glass, built the way the sides are.

Everything is laid out on the face: u across from its middle, z up, d out toward you. The face stands at y = F, the cab
runs back to y = J, where the first bay begins.
"""
from kit import *
import kit, bmesh
from PIL import Image, ImageDraw, ImageFont
LONG = 1.35  # the cab, front to back

def build(J, SIDE, W2, M, rrect, words, AHEAD):
    steel, brushed, dark, rubber, blue, iron, cream, white, pane, seat = (M[k] for k in "steel brushed dark rubber blue iron cream white pane seat".split())
    pane = pane.copy(); next(n for n in pane.node_tree.nodes if n.type == "BSDF_GLOSSY").inputs["Roughness"].default_value = 0  # a true mirror, so the unseen lamp that fills the hall doesn't show in it
    F, X = J - LONG, SIDE + W2 / 2; at = lambda u, d, z: (X + u, F - d, z)
    gloss = mat("cab mask", "#0b0d0e", .16, coat=.8, wear=.05); cast = mat("cast iron", "#2a2c2b", .6, .6, wear=.15, scan="concrete", size=.5, bump=.4); satin = mat("cab trim", "#8d918e", .38, 1, wear=.08); inside = mat("cab lining", "#1f2322", .8); panel = mat("desk", "#1d2121", .55); red = mat("air hose", "#7a1f17", .5)
    def solid(pts, y0, y1, m, name="solid"):  # an outline across the train, drawn out along it
        n = len(pts); return mesh(name, [(x, y, z) for y in (y0, y1) for x, z in pts], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], m)
    def tidy(o): b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free()
    def sheet(outlines, d, m, thick=.012, bevel=.003):  # a plate on the face with holes cut in it
        c = bpy.data.curves.new("sheet", "CURVE"); c.dimensions = "2D"; c.fill_mode = "BOTH"; c.extrude = thick / 2; c.bevel_depth = bevel; c.bevel_resolution = 2
        for pts in outlines:
            s = c.splines.new("POLY"); s.points.add(len(pts) - 1); s.use_cyclic_u = True
            for i, (u, z) in enumerate(pts): s.points[i].co = (u, z, 0, 1)
        o = put(bpy.data.objects.new("sheet", c), m); o.matrix_world = Matrix(((1, 0, 0, X), (0, 0, -1, F - d), (0, 1, 0, 0), (0, 0, 0, 1))); return o
    fb = lambda u0, u1, d0, d1, z0, z1, m, r=.004: box(X + u0, X + u1, F - d1, F - d0, z0, z1, m, r)
    ring = lambda pts, d, r, m: tube([at(u, d, z) for u, z in pts], r, m, True, res=4)
    def turned(profile, m, u, z, d=0, n=48): o = lathe(profile, m, at(u, d, z), n); o.rotation_euler = (math.pi / 2, 0, 0); return o  # a round thing facing you

    # ---- the shell: the car's own section, its front edge rolled over, hollow, the windows cut through
    x = SIDE; roof = [(x, 2.96), (x + .01, 3.1), (x + .08, 3.24), (x + .25, 3.36), (x + .7, 3.45), (x + W2 / 2, 3.47), (x + W2 - .7, 3.45), (x + W2 - .25, 3.36), (x + W2 - .08, 3.24), (x + W2 - .01, 3.1), (x + W2, 2.96)]
    section = [(x + W2, -.5), (x, -.5)] + roof; o = solid(section, F, J, brushed, "cab shell"); tidy(o); b = bmesh.new(); b.from_mesh(o.data)
    bmesh.ops.bevel(b, geom=[e for e in b.edges if all(abs(v.co.y - F) < 1e-5 for v in e.verts)], offset=.13, segments=10, profile=.5, affect="EDGES", clamp_overlap=True); b.to_mesh(o.data); b.free()
    mid = 1.45; shrink = [(X + (a - X) * .962, mid + (z - mid) * .965) for a, z in section]
    screens = [rrect(s * .83, 1.88, .82, 1.06, .1) for s in (-1, 1)]; port = rrect(0, 1.9, .42, .92, .09); sign = rrect(0, 2.78, 1.5, .27, .04)
    cut = [solid(shrink, F + .05, J + .3, brushed)] + [solid([(X + u, z) for u, z in h], F - .3, F + .3, brushed) for h in screens + [port, sign]]
    sy = J - .62; side = rrect(sy, 1.72, .56, .86, .08)  # the driver's side window, in the cab door
    n = len(side); q = mesh("side cut", [(a, y, z) for a in (x - .5, x + W2 + .5) for y, z in side], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], brushed); cut.append(q)
    for c in cut: tidy(c); k = o.modifiers.new("cut", "BOOLEAN"); k.operation = "DIFFERENCE"; k.solver = "EXACT"; k.object = c
    bpy.context.view_layer.update(); done = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = done
    done.polygons.foreach_set("use_smooth", [True] * len(done.polygons)); e = o.modifiers.new("split", "EDGE_SPLIT"); e.split_angle = math.radians(25)
    for c in cut: bpy.data.objects.remove(c)

    # ---- the black surround, the glass set back in rubber, the sign
    sheet([rrect(0, 2.08, 2.6, 1.76, .16)] + screens + [port, sign], .006, gloss, .014, .004); ring(rrect(0, 2.08, 2.61, 1.77, .165), .004, .011, rubber)
    for h, (u, w, z, t) in zip(screens + [port], [(-.83, .82, 1.88, 1.06), (.83, .82, 1.88, 1.06), (0, .42, 1.9, .92)]):
        ring(h, .012, .017, rubber); mesh("screen", [at(u - w / 2, -.014, z - t / 2), at(u + w / 2, -.014, z - t / 2), at(u + w / 2, -.014, z + t / 2), at(u - w / 2, -.014, z + t / 2)], [(0, 1, 2, 3)], pane)
    ring(sign, .012, .012, satin); fb(-.76, .76, -.05, -.036, 2.63, 2.93, mat("sign back", "#060707", .5), 0)
    mesh("sign glass", [at(-.75, -.008, 2.645), at(.75, -.008, 2.645), at(.75, -.008, 2.915), at(-.75, -.008, 2.915)], [(0, 1, 2, 3)], pane)
    def lights(text, u, c, k, size=17):  # letters in rows of little lamps, like the board over the platform
        im = Image.new("L", (160, 22)); ImageDraw.Draw(im).text((2, 0), text, 255, font=ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", size, index=1)); a = np.asarray(im) > 110; ys, xs = np.nonzero(a); xs -= xs.min(); ys -= ys.min(); p = .0125; top = 2.78 + (ys.max() + 1) * p / 2; v, f = [], []
        for a, b in zip(xs, ys): n = len(v); v += [at(u + a * p + .0052 * math.cos(t), -.03, top - b * p + .0052 * math.sin(t)) for t in np.linspace(0, math.tau, 6, endpoint=False)]; f.append(tuple(range(n, n + 6)))
        mesh("led", v, f, glow("cab " + text, c, k)); return u + (xs.max() + 1) * p
    lights("TRAIN", lights("K", -.42, "#5f9dff", 7) + .1, "#ffae42", 7)
    fb(-.82, .82, .0, .06, 2.955, 2.972, satin, .005)  # a lip that keeps the rain off it

    # ---- the door in the middle, with its hinges, handle and the line's mark
    fb(-.36, .36, .004, .022, .06, 1.17, brushed, .006); ring(rrect(0, 1.27, .76, 2.46, .06), .016, .009, rubber); fb(-.38, .38, .0, .075, .0, .035, satin, .006)
    for z in (.3, .95, 2.32): fb(-.405, -.345, .012, .04, z - .055, z + .055, satin, .008)
    tube([at(.27, .02, 1.02), at(.27, .06, 1.02), at(.27, .06, 1.02), at(.17, .062, 1.02), at(.15, .055, 1.02)], .009, steel); turned([(0, .012), (.026, .01), (.028, 0)], steel, .27, 1.02, .02)
    turned([(0, .003), (.15, .003), (.152, 0)], blue, 0, .62, .023, 64); words("K", .2, white, at(0, .0265, .62), AHEAD); ring([(.158 * math.cos(t), .62 + .158 * math.sin(t)) for t in np.linspace(0, math.tau, 40, endpoint=False)], .023, .005, satin)

    # ---- the steel below: ribs like the sides', a blue band, the lamps in their housings
    for s in (-1, 1):
        lo, hi = sorted((s * .41, s * 1.3)); fb(lo, hi, .002, .014, 1.0, 1.15, blue, .003)
        for k in range(10):
            z = .06 + k * .085
            for a, b in ([(lo, hi)] if not .49 < z + .02 < .89 else [sorted((s * .41, s * .5)), sorted((s * 1.24, s * 1.3))]): fb(a, b, .0, .017, z, z + .04, brushed, .008)
        c = s * .87; sheet([rrect(c, .69, .72, .36, .09), rrect(c, .69, .6, .25, .06)], .022, satin, .03, .008); fb(c - .31, c + .31, .0, .006, .56, .82, gloss, 0); ring(rrect(c, .69, .6, .25, .06), .038, .006, rubber)
        for du, big in ((s * .15, True), (-s * .15, False)):
            r = .108 if big else .084; u = c + du
            turned([(.026, .008), (r * .55, .012), (r * .8, .024), (r, .046), (r + .008, .048), (r + .01, .04)], mat("lamp bowl", "#d9dad6", .08, 1), u, .69)
            if big: turned([(0, .02), (.052, .016)], glow("lamp", "#ffe9c4", 190), u, .69); turned([(0, .062), (r * .5, .059), (r, .048)], pane, u, .69)
            else: turned([(0, .06), (r * .5, .057), (r, .047)], mat("tail lens", "#5c0d0a", .12, coat=1), u, .69); [turned([(0, .066), (.007, .064), (.009, .055)], mat("tail bead", "#8c1a13", .15, coat=1), u + p * .028, .69 + q * .028, 0, 10) for p in range(-2, 3) for q in range(-2, 3) if p * p + q * q < 6]
            turned([(r + .008, .034), (r + .012, .048), (r + .018, .05), (r + .022, .036)], steel, u, .69)
        # rails to hold on to, a wiper, a step, a seam where the corner post meets the face
        for u, z0, z1 in ((s * 1.33, .2, .95), (s * .47, 1.24, 1.24)):
            if z1 > z0: tube([at(u, .0, z0), at(u, .06, z0 + .01), at(u, .066, z0 + .05), at(u, .066, z1 - .05), at(u, .06, z1 - .01), at(u, 0, z1)], .012, steel); [turned([(0, .012), (.026, .01), (.028, 0)], steel, u, z, .0, 24) for z in (z0, z1)]
        p0 = (s * .83, 1.27); tip = (s * .83 - s * .3 + .0, 1.9); turned([(0, .05), (.022, .048), (.028, .04), (.03, 0)], dark, *p0, .012, 24)
        for g in (0, .025): tube([at(p0[0] + g, .05, p0[1]), at(tip[0] + g * .4, .055, tip[1])], .0055, dark)
        tube([at(tip[0] - .02, .03, tip[1] - .36), at(tip[0] + .01, .034, tip[1] + .36)], .009, rubber); fb(tip[0] - .012, tip[0] + .012, .03, .055, tip[1] - .02, tip[1] + .02, dark, .003)
        fb(*sorted((s * .98, s * 1.24)), .0, .1, -.06, -.03, satin, .006)
        if s < 0: words("1868", .085, white, at(s * 1.08, .0155, 1.075), AHEAD)
    v, f = [], []  # bolts, round the surround and down the corners
    for u, z in [(s * 1.27, 1.32 + i * .17) for s in (-1, 1) for i in range(10)] + [(s * (.12 + i * .16), 1.235) for s in (-1, 1) for i in range(2, 8)] + [(s * .39, .12 + i * .14) for s in (-1, 1) for i in range(7)] + [(s * (.45 + i * .1), -.02) for s in (-1, 1) for i in range(9)]:
        n = len(v); v += [at(u + r * math.cos(t), d, z + r * math.sin(t)) for r, d in ((.009, .012), (.008, .018), (.004, .021)) for t in np.linspace(0, math.tau, 10, endpoint=False)]; f += [(n + k * 10 + i, n + k * 10 + (i + 1) % 10, n + k * 10 + 10 + (i + 1) % 10, n + k * 10 + 10 + i) for k in range(2) for i in range(10)] + [tuple(range(n + 20, n + 30))]
    mesh("bolts", v, f, satin, True)

    # ---- the cab's sides: the ribs and band carried round, the driver's door, its window and rails
    for xx, s in ((x, -1), (x + W2, 1)):
        a, b = sorted((xx + s * .002, xx + s * .02)); y0, y1 = F + .17, J - .03
        for k in range(9): box(a, b, y0, y1, .06 + k * .085, .1 + k * .085, brushed, .008)
        box(*sorted((xx + s * .004, xx + s * .012)), F + .14, J, 2.36, 2.66, blue, .002)
        for pts, r in ((rrect(sy, 1.06, .76, 2.16, .08), .007), (side, .016)): tube([(xx + s * .006, p, z) for p, z in pts], r, rubber, True, res=3)
        mesh("side glass", [(xx - s * .012, p, z) for p, z in ((sy - .28, 1.29), (sy + .28, 1.29), (sy + .28, 2.15), (sy - .28, 2.15))], [(0, 1, 2, 3)], pane)
        for p in (sy - .45, sy + .45): tube([(xx, p, .5), (xx + s * .055, p, .52), (xx + s * .055, p, .6), (xx + s * .055, p, 1.5), (xx + s * .055, p, 1.58), (xx, p, 1.6)], .012, steel)
        box(*sorted((xx + s * .01, xx + s * .035)), sy + .2, sy + .32, 1.05, 1.09, steel, .006)

    # ---- the room behind the glass: a desk with its dials lit, the driver's seat, a door back into the car, a blind half down
    box(x + .07, x + W2 - .07, J - .06, J - .02, 0, 3.0, inside, 0); box(X - .36, X + .36, J - .075, J - .05, .02, 2.05, panel, .01); box(X - .22, X + .22, J - .085, J - .07, 1.2, 1.85, glow("car beyond", "#ffdca8", .008), 0); box(x + .07, x + W2 - .07, F + .06, J, -.02, .02, dark, 0)
    for c in (-.83, .83):
        q = fb(c - .45, c + .45, -.55, -.08, .86, 1.2, panel, .04); q.rotation_euler = (math.radians(-9), 0, 0)
        for i in range(3): e = fb(c - .33 + i * .24, c - .15 + i * .24, -.34, -.33, 1.22, 1.32, glow("dial", ("#8fb7c9", "#c9b98f", "#8fb7c9")[i], .5), .003); e.rotation_euler = (math.radians(-30), 0, 0)
        tube([at(c + .3, -.3, 1.18), at(c + .3, -.27, 1.36)], .012, steel); fb(c + .27, c + .33, -.3, -.24, 1.35, 1.4, rubber, .015)
        fb(c - .39, c + .39, -.075, -.065, 2.18, 2.42, mat("blind", "#2b302e", .8), .003)
    fb(.58, 1.02, -.98, -.88, 1.0, 1.72, seat, .05); fb(.58, 1.02, -.95, -.55, .62, .74, seat, .04); fb(.68, .92, -.96, -.88, 1.75, 1.95, seat, .04); fb(.76, .84, -.8, -.7, .02, .62, dark, .01)
    fb(-.25, .25, -.8, -.6, 2.9, 2.93, glow("cab lamp", "#ffe2b8", .8), .01)

    # ---- the roof: a ribbed cover and two horns; below: the buffer beam, the coupler with its hoses, a guard over the rails, the wheels
    for u in (-.6, -.4, -.2, 0, .2, .4, .6): fb(u - .03, u + .03, -LONG + .05, -.35, 3.46, 3.49, brushed, .01)
    for u in (-.06, .06): turned([(.012, -.2), (.014, 0), (.025, .06), (.05, .1), (.046, .1), (.01, .02)], steel, u + .95, 3.44, -.3, 32)
    fb(-1.34, 1.34, -.2, .02, -.5, -.08, cast, .03)
    for i in range(4): fb(-1.2, 1.2, .0, .1, -.16 - i * .055, -.135 - i * .055, satin, .008)
    fb(-.17, .17, -.3, .16, -.74, -.52, cast, .03); fb(-.2, .2, .14, .3, -.82, -.46, cast, .035); fb(-.13, .02, .29, .42, -.72, -.56, cast, .03); turned([(.02, -.02), (.075, .0), (.085, .02), (.06, .025), (.03, -.02)], iron, .1, -.64, .3, 32); fb(-.16, .16, .17, .28, -.455, -.42, iron, .01)
    for i in range(6): turned([(0, .012), (.012, .01), (.014, 0)], satin, -.15 + (i % 2) * .3, -.78 + (i // 2) * .14, .3, 6)
    for s, m in ((-1, rubber), (1, red)):
        for k in range(2): u = s * (.36 + k * .13); tube([at(u, .0, -.4), at(u, .11, -.42), at(u + s * .02, .15, -.62), at(u - s * .03, .13, -.78), at(u - s * .1, .1, -.72), at(u - s * .11, .06, -.6)], .019, m if k else rubber); turned([(0, .05), (.028, .05), (.032, .0)], satin, u, -.4, .0, 16)
        fb(*sorted((s * .62, s * .68)), -.25, -.18, -.95, -.5, iron, .01)
        u = s * .72
        for d in (-1.2,):  # wheels, treads bright from the rails
            e = lathe([(0, -.03), (.09, -.03), (.1, -.05), (.17, -.05), (.18, -.02), (.33, -.015), (.36, -.055), (.42, -.055), (.425, .05), (.455, .06), (.455, .085), (.3, .085)], steel, (X + u, F - d, -.555), 64); e.rotation_euler = (0, math.pi / 2 * -s, 0)
    q = [(-1.3, -.62), (1.3, -.62), (1.2, -.9), (.62, -.93), (.3, -.84), (-.3, -.84), (-.62, -.93), (-1.2, -.9)]; sheet([q], -.12, cast, .03, .008); tube([(X - .72, F + 1.2, -.555), (X + .72, F + 1.2, -.555)], .075, iron); fb(-1.15, 1.15, -LONG, -.5, -.62, -.45, dark, .02)
