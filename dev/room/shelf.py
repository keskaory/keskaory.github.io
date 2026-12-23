"""The bookcase of manga under the posters: five series in volume order, the way they'd stand if they were read.

The spines are cut from photos by spines.py. In room.py's numbers: the back is to the wall at x = -2.1, the shelves run
along y. A volume that stands on top with its cover out is missing from its row.
"""
from kit import *
Y0, Y1, BACK, FRONT, TOP = .74, 1.79, -2.095, -1.862, .73  # it stops short of the curtain
T, FOOT, ROWS = .02, .035, 3; ROOM = (TOP - FOOT - T * (ROWS + 1)) / ROWS; MID = (Y0 + Y1) / 2
ROOT = Path(__file__).resolve().parents[2]; STRIPS = ROOT / "dev/ref/manga"
SERIES = {  # which volumes the strip holds, how tall they are, how thick, how deep
    "vagabond": ([*range(1, 13)], .190, .0325, .130), "vinland": ([*range(2, 28)], .181, .0147, .114), "climber": ([*range(1, 15), 16, 17], .181, .0146, .114),
    "steel": ([*range(2, 24)], .176, .0130, .113), "piece": ([*range(1, 89)], .176, .0145, .113)}

def paper():  # the cut edge of the pages: gone a little yellow, with the leaves just showing
    m = mat("page edges", "#cfc2a4", .95); N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == "BSDF_PRINCIPLED"); c = N.new("ShaderNodeTexCoord"); p = N.new("ShaderNodeMapping"); p.inputs["Scale"].default_value = (6, 1400, 6); n = N.new("ShaderNodeTexNoise"); r = N.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position = .35; r.color_ramp.elements[0].color = (*lin("#a8997a"), 1); r.color_ramp.elements[1].position = .62; r.color_ramp.elements[1].color = (*lin("#d3c6a8"), 1)
    L.new(c.outputs["Object"], p.inputs[0]); L.new(p.outputs[0], n.inputs["Vector"]); L.new(n.outputs[0], r.inputs[0]); L.new(r.outputs[0], b.inputs["Base Color"]); return m

def printed(path, dim=.8, lift=0):  # a printed, laminated jacket: ink on paper is never as white as a screen
    m = mat(f"print {path.parent.name} {path.stem}", "#ffffff", .36, coat=.12); N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == "BSDF_PRINCIPLED"); t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(path), check_existing=True); t.interpolation = "Cubic"; t.extension = "EXTEND"
    x = N.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; x.inputs[0].default_value = 1; x.inputs[7].default_value = (dim, dim * .975, dim * .93, 1); L.new(t.outputs[0], x.inputs[6]); L.new(x.outputs[2], b.inputs["Base Color"])
    if lift: L.new(x.outputs[2], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = lift
    return m

def sheet(corners, uv, m):  # one flat printed face; corners and uv run bottom left, bottom right, top right, top left
    o = mesh("print", corners, [(0, 1, 2, 3)], m); u = o.data.uv_layers.new(); [setattr(u.data[i], "uv", uv[i]) for i in range(4)]; return o

def block(t, h, d, jacket, pages):
    """Standing on its lower edge: the spine at x = 0 looking along +x, t wide along y, h high."""
    k = .0007; return [box(-d + .001, -.001, k, t - k, .0012, h - .0012, pages, 0), box(-.0016, 0, 0, t, 0, h, jacket, .0011), box(-d, -.001, 0, k, 0, h, jacket, 0), box(-d, -.001, t - k, t, 0, h, jacket, 0)]

def cover(name, y, h, lean, turn, pages, t=.016):
    """Standing on top with its cover out, leaning back until its top edge rests on the wall."""
    path = ROOT / f"assets/books/{name}.jpg"; m = printed(path, .9, .05); w, k = m.node_tree.nodes["Image Texture"].image.size; w = h * w / k; a = math.radians(lean)
    o = [box(-t + .001, -.001, -w / 2 + .001, w / 2 - .001, .0012, h - .0012, pages, 0), box(-.001, 0, -w / 2, w / 2, 0, h, PLAIN, .0004), box(-t, -t + .001, -w / 2, w / 2, 0, h, PLAIN, .0004), box(-t, 0, -w / 2 - .0008, -w / 2, 0, h, PLAIN, .0004)]
    o.append(sheet([(.0002, -w / 2, 0), (.0002, w / 2, 0), (.0002, w / 2, h), (.0002, -w / 2, h)], [(0, 0), (1, 0), (1, 1), (0, 1)], m)); e = group(o, (0, 0, 0)); b = math.radians(turn)
    # the farthest back corner of the top edge touches the wall; the lower back edge stands on the wood
    e.matrix_world = Matrix.Translation((-2.1 + .002 + h * math.sin(a) + t * math.cos(a) + w / 2 * abs(math.sin(b)), y, TOP + t * math.sin(a))) @ Matrix.Rotation(b, 4, "Z") @ Matrix.Rotation(-a, 4, "Y")

def shelf():
    global PLAIN
    r = random.Random(21); wood = mat("bookcase", "#80603f", .5, scan="walnut", size=.7, bump=.14, wear=.12, rot=(0, 0, math.pi / 2)); up = mat("bookcase sides", "#80603f", .5, scan="walnut", size=.7, bump=.14, wear=.12, rot=(math.pi / 2, 0, 0)); back = mat("bookcase back", "#5d4530", .7, scan="walnut", size=.9, bump=.1)
    box(BACK, FRONT, Y0, Y1, TOP - T, TOP, wood, .003); box(BACK, BACK + .008, Y0 + T, Y1 - T, FOOT, TOP - T, back, 0); box(BACK + .02, FRONT - .02, Y0 + .01, Y1 - .01, 0, FOOT, back, .002)
    for y in (Y0, Y1 - T): box(BACK, FRONT, y, y + T, FOOT, TOP - T, up, .002)
    levels = [FOOT + T + i * (ROOM + T) for i in range(ROWS)]; [box(BACK + .008, FRONT - .003, Y0 + T, Y1 - T, z - T, z, wood, .002) for z in levels]
    box(BACK + .008, FRONT - .004, MID - T / 2, MID + T / 2, FOOT + T, TOP - T, up, .002)
    pages = paper(); PLAIN = mat("jacket paper", "#cdc6b8", .5); ink = {}; edge = {}
    for s, (volumes, *_) in SERIES.items():  # each jacket's own colour, for the sides and the turned edges
        ink[s] = printed(STRIPS / f"{s}.png"); im = ink[s].node_tree.nodes["Image Texture"].image; w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[:, :, :3]; c = w // len(volumes)
        for i, n in enumerate(volumes): v = np.median(np.r_[a[60:-60, i * c + 2:i * c + 6].reshape(-1, 3), a[60:-60, (i + 1) * c - 6:(i + 1) * c - 2].reshape(-1, 3)], 0); edge[s, n] = mat(f"{s} {n} jacket", "#%02x%02x%02x" % tuple(int(x * 215) for x in v), .4, coat=.1)
    def volume(s, n):
        volumes, h, t, d = SERIES[s]; i, m = volumes.index(n), len(volumes); t *= r.uniform(.97, 1.03); o = block(t, h, d, edge[s, n], pages); e = .0003
        return t, h, [*o, sheet([(.0002, e, e), (.0002, t - e, e), (.0002, t - e, h - e), (.0002, e, h - e)], [(i / m, 0), ((i + 1) / m, 0), ((i + 1) / m, 1), (i / m, 1)], ink[s])]
    face = FRONT - .02
    def bay(row, side, run, lean=0, angle=11, flat=()):
        """Volumes side by side from the left; the last `lean` of them tipped against the rest; `flat` ones lying in what's left."""
        y = (Y0 + T, MID + T / 2)[side] + .002; end = (MID - T / 2, Y1 - T)[side]; z = levels[row]; a = math.radians(angle)
        for i, (s, n) in enumerate(run):
            t, h, o = volume(s, n); x = face + r.gauss(0, .0015) + (r.uniform(.005, .011) if r.random() < .06 else 0); tip = i >= len(run) - lean
            if tip and i == len(run) - lean: y += h * math.sin(a) + .0005
            e = group(o, (x, y, z)); e.rotation_euler = (a if tip else 0, 0, r.gauss(0, .004)); y += t / math.cos(a) + .0003 if tip else t + r.uniform(.0001, .0005)
        for s, n in flat: t, h, o = volume(s, n); e = group(o, (face + r.gauss(0, .003), end - .008 + r.gauss(0, .002), z)); e.rotation_euler = (math.pi / 2, 0, r.gauss(0, .02)); z += t + .0004
        print("bay", row, side, "ends", round(y, 3), "of", round(end - (.19 if flat else 0), 3), "pile", round(z - levels[row], 3), "of", round(ROOM, 3))
    P = lambda a, b: [("piece", n) for n in range(a, b + 1) if n != 62]; all_of = lambda s: [(s, n) for n in SERIES[s][0]]
    bay(2, 0, all_of("vagabond"), 1, 10); bay(2, 1, all_of("climber"), 0, 0, P(78, 88)[::-1])
    bay(1, 0, all_of("steel") + P(66, 77)); bay(1, 1, all_of("vinland"), 2, 9)
    bay(0, 0, P(1, 33)); bay(0, 1, P(34, 65))
    for a in (("steel-ball-run", .945, .184, 14, 2), ("vinland-saga", 1.096, .182, 15.5, -3), ("one-piece", 1.243, .176, 13, 2), ("the-climber", 1.385, .181, 15, -2), ("vagabond", 1.545, .182, 13.5, 4)): cover(*a, pages)
