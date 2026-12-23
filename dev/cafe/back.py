"""The back of the coffee shop: what you see through the window from the street.

The inside camera stands with its back to all this, so only the street pictures build it (cafe.py calls
furnish with its own names). A serving counter across the room with a pastry case, shelves behind it,
the day's board, a corner table and a plant, under three lamps like the one over the machine.
"""
import math, random
def furnish(k):
    globals().update({n: v for n, v in k.items() if not n.startswith("__")}); r = random.Random(4); layer("back")
    B = Y1; warm = lin("#ffb870")
    cream = mat("back wall", "#a8977a", .9, scan="plaster", size=2, bump=.5); box(X0, X1, B, B + .012, RAIL + .03, H, cream, 0)
    # the serving counter: small glazed tiles, no two quite alike, under an oak top
    F0, F1, L, T = -4.72, -4.12, -1.36, 1.04
    tiles = [mat(f"glazed {i}", c, .16, coat=.5, wear=.06) for i, c in enumerate(["#cfc4a9", "#d6ccb3", "#c5b999", "#cabda0"])]
    box(L + .02, X1, F0 + .03, F1 - .02, 0, T - .05, mat("grout", "#8d8470", .95), 0); w, h = .066, .132
    for i in range(int((X1 - L) / w)):
        for j in range(7): o = box(L + .02 + i * w + .001, L + .02 + (i + 1) * w - .001, F1 - .022, F1 - .01, .1 + j * h + .001, .1 + (j + 1) * h - .001, r.choice(tiles), .003); o.rotation_euler = (r.gauss(0, .006), 0, r.gauss(0, .008))
    box(L, X1, F1 - .03, F1 + .004, 0, .1, oak, .004); box(L - .03, X1, F0, F1 + .03, T - .05, T, tabletop, .008)
    # the pastry case: a glass box with a lit top, two shelves of what was baked this morning
    c0, c1, a0, a1 = -.62, .36, -4.62, -4.22; glass = lambda x0, x1, y0, y1, z0, z1: box(x0, x1, y0, y1, z0, z1, g, 0)
    box(c0, c1, a0, a1, T, T + .035, oakdark, .004); box(c0, c1, a0, a1, T + .43, T + .46, oakdark, .004)
    for x in (c0 + .008, c1 - .008):
        for y in (a0 + .008, a1 - .008): box(x - .007, x + .007, y - .007, y + .007, T + .03, T + .44, brass, .001)
    mesh("case glass", [(c0, a1, T + .03), (c1, a1, T + .03), (c1, a1, T + .43), (c0, a1, T + .43)], [(0, 1, 2, 3)], g); glass(c0 + .02, c1 - .02, a0 + .02, a1 - .02, T + .225, T + .231)
    e = lamp("AREA", "case light", shape="RECTANGLE", size=.9, size_y=.05, energy=16, color=warm); e.location = ((c0 + c1) / 2, a1 - .05, T + .42); e.rotation_euler = (math.radians(-20), 0, 0)
    crust = [mat(f"crust {i}", c, .42, coat=.3, wear=.1) for i, c in enumerate(["#a9642a", "#b87434", "#8f4f20"])]; plate = china
    def croissant(x, y, z, turn):
        n = 15; pts = [(.062 * math.cos(a), .05 * math.sin(a), .026) for a in [math.pi * (i / (n - 1)) for i in range(n)]]
        o = tube(pts, .026, r.choice(crust), radii=[(.35 + .65 * math.sin(math.pi * (.08 + .84 * i / (n - 1)))) * (1.08 if i % 2 else .86) for i in range(n)]); return group([o], (x, y, z), turn)
    def bun(x, y, z, q=.042): lathe([(0, 0), (q * .8, 0), (q, q * .35), (q * .92, q * .75), (q * .5, q * 1.08), (0, q * 1.15)], r.choice(crust), (x, y, z), 28)
    def loaf(x, y, z): o = box(-.05, .05, -.1, .1, 0, .075, crust[2], .022); o.location = (x, y, z + .0375); [setattr(q, "location", (x, y - .06 + i * .04, z + .077)) for i, q in enumerate([box(-.03, .03, -.004, .004, 0, .004, crust[1], .001) for _ in range(4)])]
    z = T + .036; tray = lambda x0, x1, z: box(x0, x1, a0 + .05, a1 - .04, z, z + .008, plate, .003)
    tray(c0 + .05, -.17, z); tray(-.12, c1 - .05, z)
    for i in range(3):
        for j in range(2): croissant(c0 + .13 + i * .125, a1 - .11 - j * .13, z + .008, r.gauss(0, .2))
    for i in range(4):
        for j in range(3): bun(-.06 + i * .105, a1 - .09 - j * .1, z + .008)
    z = T + .232; tray(c0 + .05, -.17, z); tray(-.12, c1 - .05, z)
    for i in range(3): loaf(c0 + .13 + i * .13, a1 - .16, z + .008)
    for i in range(3): croissant(-.05 + i * .14, a1 - .12, z + .008, r.gauss(0, .2))
    # beside it: a cake under a glass bell, pour-over coffee and its kettle, a stack of cups to go
    kx, ky = -.94, -4.4
    lathe([(0, 0), (.07, 0), (.06, .012), (.016, .03), (.014, .09), (.03, .1), (.15, .108), (.152, .116), (0, .116)], china, (kx, ky, T)); lathe([(0, .117), (.105, .117), (.108, .13), (.108, .19), (.1, .2), (0, .203)], mat("cake", "#7a4526", .7, scan="plaster", size=.3, bump=.6), (kx, ky, T)); lathe([(.135, .118), (.137, .24), (.12, .29), (.07, .325), (.012, .335), (.018, .35), (.012, .37), (0, .372)], g, (kx, ky, T))
    kx = .66; lathe([(0, 0), (.055, 0), (.066, .02), (.06, .07), (.03, .115), (.03, .125), (.052, .15), (.056, .15), (.03, .12)], g, (kx, ky, T), 40); lathe([(0, .012), (.056, .014), (.06, .03), (.057, .06), (0, .061)], mat("brewed", "#2a1208", .1, coat=1), (kx, ky, T), 40); lathe([(.012, .13), (.06, .205), (.063, .205), (.016, .128)], china, (kx, ky, T), 40)
    kx = .9; lathe([(0, 0), (.08, 0), (.082, .01), (.066, .11), (.058, .125), (.012, .135), (.012, .15), (0, .152)], steel, (kx, ky, T), 48); tube([(kx - .075, ky, T + .03), (kx - .12, ky, T + .05), (kx - .125, ky, T + .11), (kx - .16, ky, T + .14)], .007, steel); tube([(kx + .062, ky, T + .11), (kx + .13, ky, T + .125), (kx + .135, ky, T + .07), (kx + .12, ky, T + .03)], .008, black)
    for i, x in enumerate((1.1, 1.2)):
        for q in range(9 - 3 * i): lathe([(.031, 0), (.04, .1), (.042, .1), (.042, .104), (.039, .104), (.03, .002)], china, (x, ky, T + q * .012), 32)
    # shelves on the wall behind, stocked
    bag = [mat(f"bag {i}", c, .75, scan="linen", size=.4, bump=.2) for i, c in enumerate(["#8c6a45", "#23332e", "#b8ab92", "#6d3324"])]; label = mat("label", "#d8cfba", .8); jars = [mat(f"tin {i}", c, .3, coat=.5) for i, c in enumerate(["#3a2415", "#5b4a33", "#26372f"])]; amber = mat("amber", "#5a2a0c", .08, coat=1.0)
    s0, s1 = -1.3, 1.9
    for n, z in enumerate((1.46, 1.88, 2.3)):
        box(s0, s1, B, B + .27, z, z + .035, tabletop, .004)
        for x in (s0 + .15, .3, s1 - .15): box(x - .008, x + .008, B, B + .22, z - .012, z, brass, .001); box(x - .008, x + .008, B + .012, B + .024, z - .15, z, brass, .001)
        e = lamp("AREA", "shelf light", shape="RECTANGLE", size=s1 - s0 - .1, size_y=.03, energy=11, color=warm); e.location = ((s0 + s1) / 2, B + .25, z - .006); e.rotation_euler = (math.radians(-25), 0, 0)
        x = s0 + .1; y = B + .14; last = None
        while x < s1 - .12:
            what = r.choice([q for q in (["cups", "bags", "cups", "bowls"], ["bags", "jars", "bottles", "cups"], ["jars", "bottles", "gap", "bags"])[n] if q != last]); last = what; t = z + .035
            if what == "cups":
                for i in range(r.randint(2, 4)):
                    for q in range(r.randint(2, 4)): cup(x + .045, y + r.gauss(0, .008), t + q * .036, k=1.05, turn=r.uniform(0, 6), handle=q == 0)
                    x += .1
            elif what == "bowls":
                for q in range(5): lathe([(.03, 0), (.06, .02), (.075, .045), (.077, .045), (.06, .016), (0, .01)], china, (x + .08, y, t + q * .017), 40)
                x += .19
            elif what == "bags":
                m = r.choice(bag)
                for i in range(r.randint(2, 4)): h = .2 + r.gauss(0, .004); a = r.gauss(0, .05); o = [box(-.044, .044, -.032, .032, 0, h - .025, m, .008), box(-.044, .044, -.009, .009, h - .03, h, m, .004), box(-.028, .028, .032, .0335, .05, .115, label, 0)]; group(o, (x + .046, y, t), a); [q for q in ()]; x += .1
            elif what == "jars":
                for i in range(r.randint(2, 3)): q = r.uniform(.05, .058); h = r.uniform(.15, .2); lathe([(0, .002), (q - .004, .002), (q - .004, h * .72), (0, h * .74)], r.choice(jars), (x + q, y, t), 36); lathe([(q, 0), (q, h * .86), (q * .85, h * .92)], g, (x + q, y, t), 36); lathe([(0, h * .92), (q * .88, h * .92), (q * .88, h), (0, h * 1.01)], oak, (x + q, y, t), 36); x += q * 2 + .02
            elif what == "bottles":
                for i in range(r.randint(3, 4)): lathe([(0, 0), (.034, 0), (.036, .01), (.036, .15), (.014, .2), (.013, .25), (.016, .252), (.016, .265), (0, .266)], amber, (x + .038, y, t), 32); lathe([(.0365, .045), (.0365, .11)], label, (x + .038, y, t), 32); x += .084
            x += r.uniform(.03, .09)
    # a pothos on the top shelf, hanging down its end
    px, py, pz = s0 + .16, B + .15, 2.335; tips = []
    lathe([(0, 0), (.055, 0), (.075, .12), (.07, .12), (.06, .1), (0, .1)], mat("glazed pot", "#cfc6b2", .3, coat=.4), (px, py, pz), 40)
    for i in range(9):
        a = r.uniform(0, 6.28); d = r.uniform(.05, .12); fall = r.uniform(.1, .62); x = px - .1 - .1 * r.random() if i > 3 else px + d * math.cos(a); out = py + .13 + .05 * r.random()
        pts = [(px, py, pz + .1), ((px + x) / 2, (py + out) / 2, pz + .19), (x, out, pz + .1), (x + r.gauss(0, .015), out + .01, pz + .1 - fall / 2), (x + r.gauss(0, .025), out, pz + .1 - fall)]; tube(pts, .0025, leaf[1], res=2); tips += [tuple(Vector(pts[j]).lerp(Vector(pts[j + 1]), q / 5)) for j in range(1, 4) for q in range(5)]
    leaves(tips, .018, 2, .04, leaf[1])
    # the board: what there is today
    bx, bz, bw, bh = *((-1.95, 1.83) if args.view.endswith("tall") else (-1.86, 1.915)), .76, 1.02  # clear of the window bars from either camera
    box(bx - bw / 2, bx + bw / 2, B + .012, B + .035, bz - bh / 2, bz + bh / 2, oakdark, .006); box(bx - bw / 2 + .035, bx + bw / 2 - .035, B + .034, B + .039, bz - bh / 2 + .035, bz + bh / 2 - .035, mat("slate", "#1b2422", .9, wear=.05), 0)
    chalk = mat("chalk", "#d9d5c8", 1); f = Path("/System/Library/Fonts/Supplemental/Copperplate.ttc"); font = bpy.data.fonts.load(str(f), check_existing=True) if f.exists() else None
    def write(s, x, z, size, align="LEFT"):
        t = bpy.data.curves.new(s, "FONT"); t.body = s; t.size = size; t.align_x = align; t.extrude = .0004
        if font: t.font = font
        q = put(bpy.data.objects.new(s, t), chalk); q.location = (x, B + .0395, z); q.rotation_euler = (math.pi / 2, 0, math.pi)
    write("TODAY", bx, bz + .33, .1, "CENTER")
    for i, (s, p) in enumerate([("ESPRESSO", "3"), ("CORTADO", "4"), ("FLAT WHITE", "4.5"), ("POUR OVER", "5"), ("COLD BREW", "5")]): write(s, bx + .29, bz + .17 - i * .125, .066); write(p, bx - .29, bz + .17 - i * .125, .066, "RIGHT")
    # the corner: a table with flowers on it, a chair pulled out, a rubber plant behind
    tx, ty = -2.2, -3.75; table(tx, ty, .34); bentwood(tx + .52, ty - .02, math.radians(-96)); bentwood(tx - .05, ty - .58, math.radians(176))
    lathe([(0, 0), (.028, 0), (.034, .03), (.03, .08), (.016, .11), (.02, .13), (.018, .13), (.014, .11), (0, .1)], amber, (tx - .04, ty, .745), 32); tips = []
    for i in range(7): a = r.uniform(0, 6.28); d = r.uniform(.03, .1); p = (tx - .04 + d * math.cos(a), ty + d * math.sin(a), .745 + r.uniform(.24, .34)); tube([(tx - .04, ty, .84), (tx - .04 + d * .4 * math.cos(a), ty + d * .4 * math.sin(a), .95), p], .0018, leaf[1], res=2); tips.append(p)
    leaves(tips, .012, 16, .017, mat("petals", "#d9a441", .8)); cup(tx + .1, ty + .1, .752, k=1.1, turn=2.0); lathe([(0, 0), (.036, 0), (.074, .014), (.074, .016), (0, .006)], china, (tx + .1, ty + .1, .745), 40)
    qx, qy = -2.52, -5.12; lathe([(0, 0), (.13, 0), (.17, .3), (.16, .3), (.15, .27), (0, .27)], mat("floor pot", "#c2b69c", .7, scan="plaster", size=.6, bump=.3), (qx, qy, 0)); gloss = mat("rubber leaf", "#26402b", .3, coat=.3); v, fs = [], []
    for s in range(4):
        a0_ = r.uniform(0, 6.28); top = r.uniform(1.0, 1.55); lean = r.uniform(.05, .17); st = lambda q: Vector((qx + lean * q * q * math.cos(a0_), qy + lean * q * q * math.sin(a0_), .25 + (top - .25) * q)); tube([tuple(st(q / 4)) for q in range(5)], .008, bark, radii=[1.3, 1.1, 1, .8, .6], res=3)
        for i in range(10):
            q = .3 + .7 * i / 9; a = i * 2.4 + s; o = st(q); d = Vector((math.cos(a), math.sin(a), r.uniform(.15, .7))).normalized(); side = d.cross(Vector((0, 0, 1))).normalized(); up = side.cross(d); ln = r.uniform(.17, .24); b = len(v)
            for m_, wd, dr in [(.08, .1, 0), (.3, .8, .0), (.55, 1, -.02), (.8, .7, -.05), (1, .03, -.09)]: c = o + d * ln * m_ + Vector((0, 0, dr)); v.extend([c - side * .052 * wd + up * .012 * wd, c, c + side * .052 * wd + up * .012 * wd])
            fs.extend((b + j * 3 + e_, b + j * 3 + e_ + 1, b + j * 3 + e_ + 4, b + j * 3 + e_ + 3) for j in range(4) for e_ in (0, 1))
    mesh("rubber plant", v, fs, gloss, True)
    # three lamps over the counter and one over the corner table, hung from the ceiling, the same green enamel as the one at the machine
    shade = MATS["shade"]
    inner = mat("lamp white", "#e6dfcd", .5)
    for x, y, z, p in [(.38, -4.0, 2.08, 260), (-.34, -4.0, 2.08, 260), (-1.06, -4.0, 2.08, 260), (-2.2, -3.75, 1.86, 190)]:
        lathe([(.03, .17), (.045, .16), (.06, .115), (.14, .035), (.165, 0)], shade, (x, y, z), 64); lathe([(.163, .001), (.138, .034), (.058, .112), (.03, .15)], inner, (x, y, z), 64); lathe([(0, .17), (.03, .17), (.024, .2), (0, .205)], brass, (x, y, z), 32); tube([(x, y, z + .2), (x, y, H)], .0035, black); lathe([(0, 0), (.045, 0), (.045, -.02), (.02, -.03), (0, -.03)], brass, (x, y, H), 32)
        lathe([(0, -.045), (.022, -.038), (.036, -.01), (.027, .03), (.014, .06), (0, .06)], glow(f"bulb {x}", "#ffb066", 55), (x, y, z + .02), 32)
        e = lamp("SPOT", "pendant", energy=p, spot_size=math.radians(140), spot_blend=.7, shadow_soft_size=.04, color=warm); e.location = (x, y, z - .05)
