"""The record player on the low cabinet: a walnut deck, a clear lid held open, a record playing.

Built facing -y (its lid at the back, +y), then stood on the cabinet by room.py. The paper label is left blank:
js/scenes/apartment.js prints it live, which is what makes the record turn, so CENTRE, LABEL and TOP are repeated there.
"""
from kit import *
W, D, FRONT = .44, .345, -.2; BACK = FRONT + D; DECK = .072  # top of the wood, above the cabinet
CENTRE, LABEL, TOP = (-.045, -.028), .05, DECK + .0235        # the spindle, the label's radius, the face of the record
PIVOT, ARM = (.158, .078), .232

def vinyl():
    """Black, its grooves drawing the light out into two wedges; a few glossier rings between the tracks."""
    m = bpy.data.materials.new("vinyl"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (.006, .006, .0065, 1); b.inputs["Anisotropic"].default_value = .85
    t = N.new("ShaderNodeTangent"); t.direction_type = "RADIAL"; t.axis = "Z"; L.new(t.outputs[0], b.inputs["Tangent"])
    co = N.new("ShaderNodeTexCoord"); ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; r = N.new("ShaderNodeValToRGB"); r.color_ramp.interpolation = "CONSTANT"; k = N.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = 1 / .16; L.new(co.outputs["Object"], ln.inputs[0]); L.new(ln.outputs["Value"], k.inputs[0]); L.new(k.outputs[0], r.inputs[0])
    e = r.color_ramp.elements; e[0].position = 0; e[0].color = (.12,) * 3 + (1,); e[1].position = .39; e[1].color = (.34,) * 3 + (1,)
    for at in (.50, .60, .675, .775, .85): q = e.new(at); q.color = (.14,) * 3 + (1,); q = e.new(at + .009); q.color = (.31 + .05 * (at * 7 % 1),) * 3 + (1,)
    q = e.new(.925); q.color = (.12,) * 3 + (1,); L.new(r.outputs[0], b.inputs["Roughness"]); return m

def clear():
    m = bpy.data.materials.new("acrylic"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); t = N.new("ShaderNodeBsdfTransparent"); t.inputs[0].default_value = (.925, .925, .915, 1); g = N.new("ShaderNodeBsdfGlossy"); g.inputs["Roughness"].default_value = .03; f = N.new("ShaderNodeFresnel"); f.inputs[0].default_value = 1.4; x = N.new("ShaderNodeMixShader"); o = N.new("ShaderNodeOutputMaterial"); k = N.new("ShaderNodeMath"); k.operation = "MULTIPLY_ADD"; k.inputs[1].default_value = -1; k.inputs[2].default_value = 1; ge = N.new("ShaderNodeNewGeometry"); L.new(ge.outputs["Backfacing"], k.inputs[0]); q = N.new("ShaderNodeMath"); q.operation = "MULTIPLY"; L.new(f.outputs[0], q.inputs[0]); L.new(k.outputs[0], q.inputs[1]); L.new(q.outputs[0], x.inputs[0]); L.new(t.outputs[0], x.inputs[1]); L.new(g.outputs[0], x.inputs[2]); L.new(x.outputs[0], o.inputs[0]); return m

def record_player():
    acrylic, edge = clear(), mat("acrylic edge", "#aab0ac", .25)
    walnut = mat("deck walnut", "#8c5c3e", .4, scan="walnut", size=.5, bump=.1, wear=.08, rot=(0, 0, math.pi / 2)); steel = mat("arm steel", "#d3d2cd", .2, 1); alu = mat("platter", "#b9b8b3", .3, 1); black = mat("deck black", "#171717", .45); rubber = mat("rubber", "#1d1c1b", .85); paper = mat("record label", "#efe8d8", .75)
    o = []; a = o.append; cx, cy = CENTRE
    a(box(-W / 2, W / 2, FRONT, BACK, .014, DECK, walnut, .005))
    for x in (-W / 2 + .045, W / 2 - .045):
        for y in (FRONT + .045, BACK - .045): a(lathe([(0, 0), (.02, 0), (.022, .004), (.022, .015), (0, .015)], rubber, (x, y, 0)))
    a(lathe([(0, 0), (.15, 0), (.156, .003), (.156, .015), (.154, .018), (0, .018)], alu, (cx, cy, DECK + .001), 128)); a(lathe([(0, 0), (.148, 0), (.148, .0025), (0, .0025)], rubber, (cx, cy, DECK + .019), 96))
    a(lathe([(0, 0), (.1495, 0), (.1505, .0008), (.1495, .0018), (.148, .0016), (.0525, .0016), (.0515, .002), (0, .002)], vinyl(), (cx, cy, TOP - .002), 160))
    a(lathe([(0, 0), (LABEL, 0), (LABEL, .0002), (0, .0002)], paper, (cx, cy, TOP), 96)); a(lathe([(.0036, 0), (.0036, .008), (.0022, .0115), (0, .012)], steel, (cx, cy, TOP), 24))
    # the arm: the needle set down in the outer tracks, its weight behind the pivot
    px, py = PIVOT; to = math.atan2(cy - py, cx - px); far = math.hypot(cx - px, cy - py); play = .118; turn = to + math.acos((far ** 2 + ARM ** 2 - play ** 2) / (2 * far * ARM)); h = TOP + .017
    a(lathe([(0, 0), (.036, 0), (.037, .003), (.036, .008), (.02, .009), (.019, .02), (0, .02)], black, (px, py, DECK))); a(lathe([(0, 0), (.0125, 0), (.0125, .028), (.0105, .031), (0, .031)], steel, (px, py, DECK + .018)))
    def out(d, s=0, z=h): return (px + math.cos(turn) * d - math.sin(turn) * s, py + math.sin(turn) * d + math.cos(turn) * s, z)
    a(tube([out(-.03), out(.0), out(.05), out(.09, .004), out(.125, .016), out(.155, .018), out(.18, .009), out(.20, 0, h - .001)], .0042, steel))
    w = lathe([(0, 0), (.014, 0), (.0155, .002), (.0155, .026), (.014, .028), (0, .028)], steel); w.location = out(-.066); w.rotation_euler = Vector((math.cos(turn), math.sin(turn), 0)).to_track_quat("Z", "Y").to_euler(); a(w)
    s = turn - math.radians(20); shell = box(-.008, .036, -.0095, .0095, -.004, .004, steel, .003); shell.location = out(.202, 0, h - .001); shell.rotation_euler = (0, math.radians(5), s); a(shell)
    tip = lambda d, z: tuple(p + q for p, q in zip(out(.202, 0, z), (math.cos(s) * d, math.sin(s) * d, 0)))
    c = box(-.009, .009, -.0065, .0065, 0, .0085, steel, .0015); c.location = tip(.02, TOP + .0085); c.rotation_euler = (0, 0, s); a(c); a(tube([tip(.024, TOP + .005), tip(.03, TOP)], .0009, steel)); a(tube([tip(.024, h), (tip(.024, h)[0] - math.sin(s) * -.02, tip(.024, h)[1] + math.cos(s) * -.02, h + .003)], .0011, steel))
    # its rest, and the lift beside it
    a(tube([(px + .012, py - .062, DECK), (px + .012, py - .062, DECK + .03)], .0032, black)); a(box(px + .004, px + .02, py - .0655, py - .0585, DECK + .03, DECK + .034, black, .001))
    for x, y, r in ((.19, FRONT + .03, .011), (.158, FRONT + .03, .0085), (.13, FRONT + .03, .0085)): a(lathe([(0, 0), (r + .0018, 0), (r + .0018, .0012), (r, .0014), (r, .0085), (r - .001, .0095), (0, .0095)], steel, (x, y, DECK), 48))
    a(lathe([(0, 0), (.009, 0), (.009, .013), (.008, .014), (0, .014)], black, (-W / 2 + .02, FRONT + .025, DECK), 40)); lit = glow("power light", "#ff8a4a", 3); a(lathe([(0, 0), (.0022, 0), (.0018, .0012), (0, .0014)], lit, (.205, FRONT + .058, DECK), 20))
    # the lid: five panes of clear acrylic, hinged along the back edge
    t, g, H = .003, .001, .052; lid = [box(-W / 2, W / 2, -D, 0, H - t, H, acrylic, 0), box(-W / 2, W / 2, -D, -D + t, 0, H - t - 2e-4, acrylic, 0), box(-W / 2, W / 2, -t, 0, 0, H - t - 2e-4, acrylic, 0), *(box(x, x + t, -D + t + 2e-4, -t - 2e-4, 0, H - t - 2e-4, acrylic, 0) for x in (-W / 2, W / 2 - t))]
    lid += [tube([(p[0] * W / 2, -D * p[1], H * p[2]) for p in q], .0011, edge) for q in (((-1, 1, 1), (1, 1, 1)), ((-1, 0, 1), (1, 0, 1)), ((-1, 1, 0), (1, 1, 0)), ((-1, 0, 1), (-1, 1, 1)), ((1, 0, 1), (1, 1, 1)), ((-1, 0, 0), (-1, 1, 0)), ((1, 0, 0), (1, 1, 0)), ((-1, 1, 0), (-1, 1, 1)), ((1, 1, 0), (1, 1, 1)))]  # its polished edges catch the light
    lid = group(lid, (0, BACK - .004, DECK + .012), 0, (math.radians(-68), 0)); a(lid)
    for x in (-.13, .13): a(box(x - .017, x + .017, BACK - .02, BACK + .003, DECK, DECK + .012, black, .002)); k = box(-.017, .017, -.03, .003, -.0035, -.0005, black, .001); k.parent = lid; k.location.x = x
    return o
