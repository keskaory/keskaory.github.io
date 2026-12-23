"""The street outside my window, shared by room.py (seen from the bed) and home.py (seen from across the way), so what
one shows is what the other is standing in. y grows away from the building; the street is one floor down.
"""
import kit
from kit import *
from houses import across
FLOOR = -3.3
SUN = Vector((-.40, .80, .40))  # toward the sun: low, over the houses opposite

def greens(): return [leafmat("green a", "#5d6f3c", "#a3ac50"), leafmat("green b", "#40573a", "#7d9a4c"), leafmat("green c", "#75853f", "#c2ba55")]
def reds(): return [leafmat("maple a", "#96482f", "#d9743a"), leafmat("maple b", "#7d3428", "#c2522f"), leafmat("amber", "#a9682e", "#e09a3c")]
def plant(x, y, h, seed, m, per, wide=1.0, leaf=.05):  # kit's trees stand a little under zero: set them on this ground, and spread them
    had = set(bpy.data.objects); kit.leaves = lambda t, spread, n, size, mm: leaves(t, .13, n, leaf, mm); tree(0, 0, h, seed, m, per); group([o for o in bpy.data.objects if o not in had], (x, y, FLOOR + .25)).scale = (wide, wide, 1)

def street():
    gr, red = greens(), reds(); r = random.Random(4)
    plant(-4.45, 2.75, 7.6, 9, red[0], 44, 1.15, .042); plant(-4.75, 2.45, 6.6, 23, red[1], 26, 1.1, .042); plant(-4.35, 2.95, 7.2, 41, red[2], 14, 1.15, .042)  # the maple by the wall
    for x, y, h, s, m in ((-8.5, 17.0, 5.3, 6, gr[2]), (-4.6, 17.4, 5.4, 17, gr[0]), (-12.5, 17.2, 6.8, 28, gr[0])): plant(x, y, h, s, m, 34, 1.15, .06)  # street trees on the far side
    plant(-1.5, 19, 12.0, 14, gr[0], 26); plant(2.6, 20, 12.5, 31, gr[0], 24)  # two tall ones: their shade falls on the front
    # the houses opposite, then roofs going down to the water, paler and warmer the further off they are
    haze = lambda c, k: "#%02x%02x%02x" % tuple(round(a + (b - a) * k) for a, b in zip((int(c[i:i + 2], 16) for i in (1, 3, 5)), (214, 184, 158)))
    walls = [[mat(f"far wall {i} {k}", haze(c, .12 + .2 * k), .92) for k in range(5)] for i, c in enumerate(("#b9a88f", "#8d5f4a", "#a59c90", "#75706a"))]; tiles = [[mat(f"far roof {i} {k}", haze(c, .08 + .2 * k), .85) for k in range(5)] for i, c in enumerate(("#4a4442", "#6b4a3c", "#454b50"))]
    pane = mat("far glass", "#3c4348", .15); frame = mat("far frame", "#5b4a3d", .7)
    def house(x0, x1, y, top, rise, k, front, i):
        w, t = walls[i % 4][k], tiles[i % 3][k]; d = 6.5; box(x0, x1, y, y + d, FLOOR - 5 * (k > 0), top, w, 0); e = .35; a, b, c, g = x0 - e, x1 + e, y - e, y + d + e
        if front: m = (a + b) / 2; mesh("roof", [(a, c, top - .1), (m, c, top + rise), (b, c, top - .1), (a, g, top - .1), (m, g, top + rise), (b, g, top - .1)], [(0, 1, 4, 3), (1, 2, 5, 4)], t).modifiers.new("t", "SOLIDIFY").thickness = .12; mesh("gable", [(x0, y, top), (x1, y, top), (m, y, top + rise * .9)], [(0, 1, 2)], w)
        else: m = (c + g) / 2; mesh("roof", [(a, c, top - .1), (b, c, top - .1), (b, m, top + rise), (a, m, top + rise), (a, g, top - .1), (b, g, top - .1)], [(0, 1, 2, 3), (3, 2, 5, 4)], t).modifiers.new("t", "SOLIDIFY").thickness = .12; [mesh("gable", [(x, y, top), (x, y + d, top), (x, m, top + rise * .9)], [(0, 1, 2)], w) for x in (x0, x1)]
        if k < 2:
            n = max(1, int((x1 - x0) / 1.9))
            for z in (top - 1.75, top - 4.4):
                for j in range(n): x = x0 + (x1 - x0) * (j + .5) / n; box(x - .5, x + .5, y - .05, y + .02, z - .06, z + 1.16, frame, 0); [box(q, q + .43, y - .065, y - .04, z, z + 1.1, (r.random(), pane)[1], 0) for q in (x - .45, x + .02)]
        if i % 2: x = x0 + (x1 - x0) * .72; box(x - .25, x + .25, y + d * .45, y + d * .45 + .5, top, top + rise + .55, walls[1][k], 0)
    for i, (x0, x1, top, rise, front) in enumerate(((-24, -18.2, 1.2, 1.5, False), (-17.4, -12.6, .5, 1.7, True), (-11.9, -6.6, 1.3, 1.3, False), (-5.9, -1.6, .4, 1.8, True), (-.8, 5.0, 1.1, 1.4, False), (5.8, 11, .6, 1.7, True), (12, 19, 1.2, 1.4, False))): i in (1, 2, 3) or house(x0, x1, 21, top, rise, 0, front, i)
    across(21, FLOOR)  # the three my window looks at
    for q in range(46): y = 31 + q * 2.1; x = r.uniform(-.85, .45) * y; w = r.uniform(2.2, 4.2); house(x - w, x + w, y, r.uniform(-1.2, 1.0) - q * .02, r.uniform(1.0, 1.9), min(4, 1 + q // 11), r.random() < .45, r.randrange(12))
    for y, n, k in ((29.5, 700, 0), (46, 900, 1)): leaves([(r.uniform(-34, 12), y + r.gauss(0, .8), FLOOR + r.uniform(1.5, 4.6)) for _ in range(n)], .35, 24, .12, gr[k])
    # the pole across the street, its wires running along it
    wood, wire = mat("pole", "#4b4039", .85), mat("wire", "#2c2a29", .6); px, py = -6.7, 16.4; tube([(px, py, FLOOR), (px, py, 3.75)], .105, wood)
    for z, w in ((3.25, 1.05), (2.7, .8)): box(px - .06, px + .06, py - w, py + w, z, z + .1, wood, .01); [lathe([(0, 0), (.035, 0), (.045, .06), (.02, .12), (0, .12)], mat("insulator", "#8d8a83", .3), (px, py + s * w * .88, z + .1), 16) for s in (-1, 1)]
    for z, w in ((3.25, 1.05), (2.7, .8)):
        for s in (-1, 1): y = py + s * w * .88; [tube([(px, y, z + .2), (px + e * 7, y, z - .25), (px + e * 15, y, z - .42), (px + e * 23, y, z - .25), (px + e * 30, y, z + .2)], .013, wire) for e in (-1, 1)]
