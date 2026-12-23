"""Drop a duvet on the bed and keep the shape it settles into (duvet.npz). Run once: python duvet.py
The one in use is joined from two runs (the middle of the first, the corners of this one), so the cat's pictures still fit."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cafe"))
from kit import *
m = mat("x", "#888888")
def solid(*k, r=0): o = box(*k, m, r); o.modifiers.new("c", "COLLISION"); o.collision.thickness_outer = .008; o.collision.cloth_friction = 12; return o
solid(1.14, 2.06, -.11, 1.87, .25, .43, r=.05); solid(1.12, 2.08, -.14, 1.9, 0, .26, r=.01); solid(2.1, 2.3, -1, 2, 0, 1); solid(.9, 2.3, -1.2, 2, -.1, 0)
nu, nv = 84, 100; X0, X1, Y0, Y1 = .86, 2.07, -.44, 1.2; pts, r = [], np.random.default_rng(4)
bumps = [(r.uniform(.9, 2.1), r.uniform(-.3, 1.2), r.uniform(0, math.pi), r.uniform(.05, .13), r.uniform(.01, .035)) for _ in range(26)]
for j in range(nv):
    for i in range(nu):
        x, y = X0 + (X1 - X0) * i / (nu - 1), Y0 + (Y1 - Y0) * j / (nv - 1); hold = min(1, (nu - 1 - i) / 10) * min(1, (nv - 1 - j) / 6); z = .445 + .012 * hold + 1.5 * hold * sum(h * math.exp(-(((x - a) * math.cos(t) + (y - b) * math.sin(t)) / w) ** 2 - ((-(x - a) * math.sin(t) + (y - b) * math.cos(t)) / (w * 3)) ** 2) for a, b, t, w, h in bumps)
        pts.append((x, y, z))
f = [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)]
o = mesh("duvet", pts, f, m, True); g = o.vertex_groups.new(name="held"); g.add([j * nu + i for j in range(nv) for i in range(nu) if (i == nu - 1 and Y0 + (Y1 - Y0) * j / (nv - 1) > -.04) or (j == nv - 1 and X0 + (X1 - X0) * i / (nu - 1) > 1.2)], 1, "ADD")  # along the wall and under the pillows; past the side and the foot of the bed it hangs
c = o.modifiers.new("cloth", "CLOTH"); s = c.settings; s.vertex_group_mass = "held"; s.quality = 5; s.mass = .5; s.tension_stiffness = s.compression_stiffness = 14; s.shear_stiffness = 8; s.bending_stiffness = 2.2; s.air_damping = 3; s.shrink_min = -.03
c.collision_settings.distance_min = .008; c.collision_settings.friction = 40; c.collision_settings.use_self_collision = True; c.collision_settings.self_distance_min = .006; c.point_cache.frame_end = 45
for k in range(1, 46): S.frame_set(k)
e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; v = np.empty(len(e.vertices) * 3, np.float32); e.vertices.foreach_get("co", v); v = v.reshape(-1, 3); print("duvet", v.min(0), v.max(0)); np.savez_compressed(Path(__file__).with_name("duvet.npz"), v=v, f=np.array(f, np.int32))
