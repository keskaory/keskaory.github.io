"""The black cat: an artist's cat (Ginger Cat by Pawel Walasiewicz, Blendkit, royalty free) made black, furred and posed.

The model stays in ~/Library/Caches/cat/model and is never published; only pictures of it are.
    ~/.venvs/blender/bin/python -W ignore kitty.py OUT view:pose,... HEIGHT
"""
import math, sys
from pathlib import Path
import bpy, numpy as np
EYE_R = .0122
BIG, TILT, LIDS = 1.13, 26, 27  # the eyes: how much bigger than the artist's, and how far the outer corners lift (degrees)
from mathutils import Matrix, Vector
MODEL = Path.home() / "Library/Caches/cat/model/ginger.blend"
R = math.radians
FLESH = [  # centre, radii (metres, the cat facing +x, y to its left): haunches, rump, back, chest
    ((-.080, .034, .060), (.064, .030, .060)), ((-.080, -.034, .060), (.064, .030, .060)), ((-.092, 0, .072), (.062, .048, .070)), ((-.052, 0, .122), (.058, .041, .062))]
FRONT = [.022, .004, .85, .86]  # where the breastbone stops, its slope, how firmly, how wide the ribs
SIT = [-.118, 0, -8, -16, .0]  # hips down, back up, two bends in the spine, front paws back
def turn(pitch=0, yaw=0, roll=0): return Matrix.Rotation(R(yaw), 3, "Z") @ Matrix.Rotation(R(-pitch), 3, "Y") @ Matrix.Rotation(R(roll), 3, "X")  # pitch + is nose up

def lin(h): return tuple(c / 12.92 if c < .04045 else ((c + .055) / 1.055) ** 2.4 for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))) + (1,)
def iris():  # +x looks out. Big soft pupil, light pooling low in the iris, a large and a small highlight
    m = bpy.data.materials.new("eye"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = N["Principled BSDF"]; c = N.new("ShaderNodeTexCoord"); x = N.new("ShaderNodeSeparateXYZ"); L.new(c.outputs["Object"], x.inputs[0])
    def f(op, *v): n = N.new("ShaderNodeMath"); n.operation = op; [L.new(q, n.inputs[i]) if hasattr(q, "links") else setattr(n.inputs[i], "default_value", q) for i, q in enumerate(v)]; return n.outputs[0]
    y, z = f("DIVIDE", x.outputs[1], EYE_R), f("DIVIDE", x.outputs[2], EYE_R)
    def spot(cy, cz, ry, rz, soft): d = f("SQRT", f("ADD", f("POWER", f("DIVIDE", f("SUBTRACT", y, cy), ry), 2), f("POWER", f("DIVIDE", f("SUBTRACT", z, cz), rz), 2))); n = N.new("ShaderNodeMapRange"); n.inputs[1].default_value = 1 + soft; n.inputs[2].default_value = 1 - soft; L.new(d, n.inputs[0]); return n.outputs[0]
    def mix(k, a, b_): n = N.new("ShaderNodeMix"); n.data_type = "RGBA"; L.new(k, n.inputs[0]); [L.new(q, n.inputs[i]) if hasattr(q, "links") else setattr(n.inputs[i], "default_value", q) for i, q in ((6, a), (7, b_))]; return n.outputs[2]
    g = N.new("ShaderNodeMapRange"); g.inputs[1].default_value = .55; g.inputs[2].default_value = -.7; L.new(z, g.inputs[0]); col = mix(g.outputs[0], lin("#7d9a35"), lin("#e6dc62")); col = mix(spot(0, 0, .90, .90, .07), lin("#0b0a07"), col); col = mix(spot(0, .02, .43, .62, .07), col, (.002, .002, .002, 1)); w = f("MAXIMUM", spot(.22, .32, .17, .19, .15), f("MULTIPLY", spot(-.26, -.34, .10, .10, .25), .7)); e = mix(w, col, (1, 1, 1, 1))
    L.new(col, b.inputs["Base Color"]); L.new(e, b.inputs["Emission Color"]); L.new(f("ADD", f("MULTIPLY", w, .34), .14), b.inputs["Emission Strength"]); b.inputs["Roughness"].default_value = .5; b.inputs["Specular IOR Level"].default_value = .1; b.inputs["Coat Weight"].default_value = .22; b.inputs["Coat Roughness"].default_value = .03; return m
class Kitty:
    def __init__(self, hairs=260000):
        self.thick = math.sqrt(260000 / hairs) ** .8
        with bpy.data.libraries.load(str(MODEL)) as (a, b): b.objects = [n for n in a.objects]
        self.top = next(o for o in b.objects if o.type == "EMPTY"); self.rig = next(o for o in b.objects if o.type == "ARMATURE"); self.body = next(o for o in b.objects if o.type == "MESH")
        for o in b.objects: bpy.context.scene.collection.objects.link(o)
        self.rig.hide_render = True; self.neck(); self.reset(); bpy.context.view_layer.update(); self.rig0 = self.rig.matrix_world.copy(); self.black(); self.eyes(); self.mute(True); self.groom(hairs); self.mute(False)
    def neck(self):  # the model turns head and neck as one: give the head a joint of its own
        bpy.context.view_layer.objects.active = self.rig; bpy.ops.object.mode_set(mode="EDIT"); e = self.rig.data.edit_bones; k = e.new("head"); k.head = (.112, 0, .262); k.tail = (.150, 0, .262); k.parent = e["Bone.004"]; k.use_deform = True; Z = np.array([self.rig.matrix_world.inverted() @ self.body.matrix_world @ v.co for v in self.body.data.vertices]); tip = {s: Z[[i for i in np.argsort(-Z[:, 2]) if Z[i, 1] * w > .01][0]] for s, w in (("L", 1), ("R", -1))}; print("ear tips", tip); self.tip = tip
        for s in "LR": q = e.new(f"ear_{s}"); t = Vector(tip[s]); q.head = t - Vector((0, 0, .036)); q.tail = t; q.parent = k; q.use_deform = True
        [setattr(e[f"{n}_{s}"], "parent", e["Bone.002"]) for n in ("paw1", "paw_pole") for s in "LR"]; bpy.ops.object.mode_set(mode="OBJECT")
        g = self.body.vertex_groups; n = g["Bone.004"].index; h = g.new(name="head"); ears = {s: g.new(name=f"ear_{s}") for s in "LR"}
        for v in self.body.data.vertices:
            w = next((q.weight for q in v.groups if q.group == n), 0)
            if w:
                c = Z[v.index]; s = "L" if c[1] > 0 else "R"; u = min(1, max(0, (c[2] - tip[s][2] + .034) / .014)) if abs(c[1]) > .010 else 0; u = u * u * (3 - 2 * u)
                t = min(1, max(0, ((v.co.x - .100) * .55 + (v.co.z - .250) * .84 + .020) / .046)); t = t * t * (3 - 2 * t); g[n].add([v.index], w * (1 - t), "REPLACE"); h.add([v.index], w * t * (1 - u), "REPLACE"); u and ears[s].add([v.index], w * t * u, "REPLACE")
    def black(self):
        fur, eye = self.body.data.materials[0], self.body.data.materials[1]; t = fur.node_tree; p = t.nodes["Principled BSDF"]; pic = t.nodes["Image Texture"].outputs[0]
        def mapped(tree, src, stops, out):
            b = tree.nodes.new("ShaderNodeRGBToBW"); r = tree.nodes.new("ShaderNodeValToRGB"); tree.links.new(src, b.inputs[0]); tree.links.new(b.outputs[0], r.inputs[0]); c = r.color_ramp
            while len(c.elements) < len(stops): c.elements.new(.5)
            for q, (at, col) in zip(c.elements, stops): q.position = at; q.color = lin(col)
            tree.links.new(r.outputs[0], out)
        mapped(t, pic, [(0, "#070606"), (.45, "#0d0b0a"), (1, "#1b1615")], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = .55; p.inputs["Specular IOR Level"].default_value = .3
        m = bpy.data.materials.new("black hair"); m.use_nodes = True; h = m.node_tree; h.nodes.clear(); q = h.nodes.new("ShaderNodeBsdfHairPrincipled"); q.parametrization = "COLOR"; q.inputs["Color"].default_value = (.0060, .0048, .0044, 1); q.inputs["Roughness"].default_value = .22; q.inputs["Radial Roughness"].default_value = .4; q.inputs["Random Roughness"].default_value = .3; h.links.new(q.outputs[0], h.nodes.new("ShaderNodeOutputMaterial").inputs[0]); self.hairmat = m
        w = bpy.data.materials.new("whisker"); w.use_nodes = True; w.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.40, .38, .35, 1); self.whiskmat = w
        n = eye.node_tree; n.links.clear(); d = n.nodes["Principled BSDF"]; d.inputs["Base Color"].default_value = (.004, .003, .003, 1); d.inputs["Roughness"].default_value = .25; n.links.new(d.outputs[0], n.nodes["Material Output"].inputs[0])
    def eyes(self):  # eyeballs of our own in the artist's sockets, so they can look about
        me, M = self.body.data, self.body.matrix_world; V = np.array([M @ v.co for v in me.vertices]); self.eye = {}; self.lids = {}; mat = iris(); self.lidmat = bpy.data.materials.new("lid"); self.lidmat.use_nodes = True; q = self.lidmat.node_tree.nodes["Principled BSDF"]; q.inputs["Base Color"].default_value = (.006, .005, .005, 1); q.inputs["Roughness"].default_value = .6
        for s, w in (("L", 1), ("R", -1)):
            f = [p for p in me.polygons if p.material_index == 1 and w * V[list(p.vertices)][:, 1].mean() > 0]; P = V[sorted({v for p in f for v in p.vertices})]; x = np.linalg.lstsq(np.c_[2 * P, np.ones(len(P))], (P ** 2).sum(1), rcond=None)[0]; rad = float(np.sqrt(x[3] + (x[:3] ** 2).sum()))
            # open the lids wider about the eye and lift their outer corners; it fades out across the cheek and brow
            C, ax = Vector(x[:3]), Vector((.97, w * .13, .18)).normalized(); I = M.inverted()
            for v, q in zip(me.vertices, V):
                d = Vector(q) - C; along = d.dot(ax); flat = d - ax * along; far = flat.length / rad
                if far < 2.7 and along > -rad * 1.6: k = 1 if far < 1.05 else (1 - (far - 1.05) / 1.65); k = k * k * (3 - 2 * k); v.co = I @ (C + Matrix.Rotation(R(TILT) * w * k, 3, ax) @ (flat * (1 + (BIG - 1) * k)) + ax * along)
            x[:3] -= np.array(ax) * rad * (BIG - 1) * .72; rad *= BIG
            bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=48, radius=EYE_R, location=(0, 0, 0)); o = bpy.context.object; o.name = f"eye{s}"; o.data.materials.append(mat); [setattr(q, "use_smooth", True) for q in o.data.polygons]
            bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=EYE_R * 1.05); d = bpy.context.object; d.name = f"lid{s}"; [setattr(q, "use_smooth", True) for q in d.data.polygons]; import bmesh; g = bmesh.new(); g.from_mesh(d.data); bmesh.ops.delete(g, geom=[v for v in g.verts if v.co.z < -1e-5], context="VERTS"); g.to_mesh(d.data); d.data.materials.append(me.materials[0] if False else self.lidmat); self.lids[s] = d
            self.eye[s] = (o, Vector(x[:3]), rad * 1.03 / EYE_R, math.atan2(w * .11, .98))
    def groom(self, count, seed=4):  # where each hair grows and lies, measured against the skin so it follows any pose
        rng = np.random.default_rng(seed); dg = bpy.context.evaluated_depsgraph_get(); ev = self.body.evaluated_get(dg); M = np.array(self.body.matrix_world); at = lambda c: (np.asarray(c) @ M[:3, :3].T + M[:3, 3])
        G = []; D = []; K = []  # the artist's combing
        for x in ev.particle_systems:
            g = x.vertex_group_density if hasattr(x, "vertex_group_density") else ""
            if g == "whiskers" or "hair" not in x.name: continue
            q = np.array([[h.co for h in (y.hair_keys[0], y.hair_keys[len(y.hair_keys) - 1])] for y in x.particles]); a, b = at(q[:, 0]), at(q[:, 1]); G.append(a); D.append(b - a); K += [x.name] * len(a)
        G, D, K = np.concatenate(G), np.concatenate(D), np.array(K); print("guides", len(G), "mean length", {k: round(float(np.linalg.norm(D[K == k], axis=1).mean()), 4) for k in set(K)}); L = np.array([{"hair_body": .0165, "hair_legs": .0085, "hair_head": .0062}[k] for k in K])
        names = {g.index: g.name for g in self.body.vertex_groups}
        for x in list(self.body.modifiers):
            if x.type == "PARTICLE_SYSTEM": self.body.modifiers.remove(x)
        self.sub = next(x for x in self.body.modifiers if x.type == "SUBSURF"); self.sub.levels = self.sub.render_levels = 2; bpy.context.view_layer.update(); me = self.skin(); V = self.points(me); me.calc_loop_triangles(); T = np.zeros(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3)
        furry = np.array([max([g.weight for g in v.groups if names.get(g.group, "").startswith("hair_")], default=0) for v in me.vertices]); whisk = np.array([max([g.weight for g in v.groups if names.get(g.group) == "whiskers"], default=0) for v in me.vertices]); mat = np.array([me.polygons[t.polygon_index].material_index for t in me.loop_triangles])
        area = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1); face = V[T].mean(1)[:, 0] > .085; w = area * (.05 + np.clip(furry[T].mean(1), 0, 1)) * (mat == 0) * (np.linalg.norm(V[T].mean(1) - (V[np.argmax(V[:, 0])] - np.array([.002, 0, -.001])), axis=1) > .0068) * np.where(face, 3.2, 1); t = rng.choice(len(T), count, p=w / w.sum()); u = rng.random((count, 2)); u = np.where((u.sum(1) > 1)[:, None], 1 - u, u); B = np.c_[1 - u.sum(1), u]
        P = np.einsum("nk,nkj->nj", B, V[T[t]]); from mathutils.kdtree import KDTree; kd = KDTree(len(G)); [kd.insert(g, i) for i, g in enumerate(G)]; kd.balance(); near = np.array([[i for _, i, _ in kd.find_n(q, 6)] for q in P[::4]]); near = np.repeat(near, 4, 0)[:count] if False else np.array([[i for _, i, _ in kd.find_n(q, 5)] for q in P])
        unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9); d = unit(unit(D[near]).mean(1)); far = np.linalg.norm(G[near[:, 0]] - P, axis=1); ln = L[near].mean(1) * rng.normal(1, .13, count).clip(.6, 1.4) * np.clip(1.25 - far / .02, .25, 1)
        paw = np.zeros(len(V)); [np.maximum.at(paw, [v.index for v in me.vertices if any(names.get(g.group, "").startswith(("paw3", "feet")) and g.weight > .4 for g in v.groups)], 1)]; ln *= 1 - .55 * paw[T[t]].mean(1)
        F = self.frame(V, T[t]); N = F[:, 2]; d = unit(d - (d * N).sum(1, keepdims=True) * N); d = unit(d + rng.normal(0, .10, (count, 3))); steps = np.linspace(0, 1, 5); lift = rng.normal(.42, .08, count).clip(.2, .7)
        H = np.stack([(d * s + N * (lift * s * (1 - .45 * s))[:, None]) * ln[:, None] for s in steps], 1); self.tri, self.bar, self.hair = T[t], B.astype(np.float32), np.einsum("nsj,nkj->nsk", H, F).astype(np.float32); self.fur = self.strands("fur", self.hair, .000052 * self.thick, self.hairmat)
        self.coat(me, V, names); i = np.flatnonzero(whisk > .5); q = []; [q.append(i[(V[i, 1] * w > 0)][np.argsort(rng.random((V[i, 1] * w > 0).sum()))[:9]]) for w in (1, -1)]; i = np.concatenate(q); tt = np.array([T[np.flatnonzero((T == k).any(1))[0]] for k in i]); b = (tt == i[:, None]).astype(np.float32); F = self.frame(V, tt); s = np.linspace(0, 1, 9)
        out = np.array([(-.25 + rng.normal(0, .18), np.sign(V[k, 1]) * 1.0, rng.normal(.05, .16)) for k in i]); out = unit(out); H = np.stack([(out * x + np.array([-.10, 0, -.16]) * x * x) * rng.uniform(.030, .046, len(i))[:, None] for x in s], 1); self.wt, self.wb, self.wh = tt, b, np.einsum("nsj,nkj->nsk", H, F).astype(np.float32); self.whisk = self.strands("whiskers", self.wh, .000075, self.whiskmat)
    def coat(self, me, V, names):  # the skin that's rendered: ours to reshape after the skeleton has moved it
        self.W = {n: np.zeros(len(V), np.float32) for n in names.values()}
        for i, v in enumerate(me.vertices):
            for g in v.groups:
                if g.group in names: self.W[names[g.group]][i] = g.weight
        new = bpy.data.meshes.new_from_object(self.body.evaluated_get(bpy.context.evaluated_depsgraph_get())); self.cover = bpy.data.objects.new("coat", new); bpy.context.scene.collection.objects.link(self.cover); new.polygons.foreach_set("use_smooth", np.ones(len(new.polygons), bool)); self.body.hide_render = True
        e = np.zeros(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", e); e = e.reshape(-1, 2); self.edge = np.r_[e, e[:, ::-1]]; self.deg = np.bincount(self.edge[:, 0], minlength=len(V)).astype(np.float32)[:, None]; self.top0 = np.array(self.top.matrix_world)
        G = lambda *k: sum(self.W[n] for n in self.W if n.startswith(k)); limbs = np.clip(G("paw2", "paw3", "paw_control") * 1.5 + G("leg3", "feet") * 1.3 + G("tail") * 1.2 + G("head", "ear") + G("Bone.004") * .55, 0, 1); self.soft = (1 - limbs)[:, None]; self.soft = self.ease(self.soft, 4, 1); self.tailed = G("tail"); self.fore = self.ease((np.clip(G("Bone.002") * 1.2 + G("paw1") + G("Bone.004") * .6 + G("Bone.001") * .4, 0, 1) * self.soft[:, 0])[:, None], 6, 1)[:, 0]
    def ease(self, X, n, m):
        for _ in range(n): a = np.stack([np.bincount(self.edge[:, 0], X[self.edge[:, 1], c], len(X)) for c in range(X.shape[1])], 1) / self.deg; X = X + (a - X) * .5 * m
        return X.astype(np.float32)
    def flesh(self, V):
        if self.seated:
            M = np.array(self.top.matrix_world) @ np.linalg.inv(self.top0); X = (V - M[:3, 3]) @ np.linalg.inv(M[:3, :3]).T
            for i, (c, rad) in enumerate(FLESH): rad = tuple(q * (1 + self.breath * (.022 if i == 3 else .010)) for q in rad); d = (X - np.array(c)) / np.array(rad); f = np.maximum(np.linalg.norm(d, axis=1, keepdims=True), .2); k = 9; g = np.log(np.exp(k * f) + np.exp(k)) / k; X = X + (X - np.array(c)) * (g / f - 1) * self.soft * (f < 1.5)
            fore = self.fore; lim = FRONT[0] + FRONT[1] * np.clip((X[:, 2] - .150) / .06, -1, 1); over = np.maximum(X[:, 0] - lim, 0); X[:, 0] -= over * FRONT[2] * fore; X[:, 1] *= 1 - (1 - FRONT[3]) * fore  # the breast: nearly upright, ribs narrow
            X = self.ease(X, 14, self.soft * .9); X[:, 2] = np.where(self.tailed > .3, X[:, 2], np.maximum(X[:, 2], .0015)); V = (X @ M[:3, :3].T + M[:3, 3]).astype(np.float32)
        return V
    def skin(self): return self.body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    def points(self, me): V = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); M = np.array(self.body.matrix_world, np.float32); return V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    @staticmethod
    def frame(V, t): a = V[t[:, 1]] - V[t[:, 0]]; n = np.cross(a, V[t[:, 2]] - V[t[:, 0]]); a = a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9); n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); return np.stack([a, np.cross(n, a), n], 1)
    def strands(self, name, H, rad, mat):
        c = bpy.data.hair_curves.new(name); n, k = H.shape[:2]; c.add_curves([k] * n); q = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT"); q.data.foreach_set("value", np.tile(rad * (1 - np.linspace(0, 1, k) ** 1.5 * .9), n).astype(np.float32)); c.materials.append(mat); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); return o
    def dress(self, gaze=(0, 0), lid=.08):  # call after every pose and move: puts the fur, whiskers and eyes where the skin now is
        bpy.context.view_layer.update(); V = self.flesh(self.points(self.skin())); self.shape = V; self.cover.data.vertices.foreach_set("co", V.astype(np.float32).ravel()); self.cover.data.update()
        for o, t, b, H in ((self.fur, self.tri, self.bar, self.hair), (self.whisk, self.wt, self.wb, self.wh)): P = np.einsum("nk,nkj->nj", b, V[t])[:, None] + np.einsum("nsk,nkj->nsj", H, self.frame(V, t)); o.data.attributes["position"].data.foreach_set("vector", P.astype(np.float32).ravel()); o.data.update_tag()
        b = self.rig.pose.bones["head"]; M = self.rig.matrix_world @ b.matrix @ b.bone.matrix_local.inverted() @ self.rig.matrix_world.inverted() if False else self.rig.matrix_world @ b.matrix @ b.bone.matrix_local.inverted() @ self.rig0.inverted()
        for s, (o, c, k, out) in self.eye.items(): o.matrix_world = M @ Matrix.Translation(c) @ turn(yaw=math.degrees(out) * 1.25 + gaze[0], pitch=gaze[1]).to_4x4() @ Matrix.Scale(k, 4); self.lids[s].matrix_world = M @ Matrix.Translation(c) @ turn(yaw=math.degrees(out)).to_4x4() @ turn(roll=(LIDS if s == "L" else -LIDS) * (1 - lid)).to_4x4() @ turn(pitch=50 - 105 * lid).to_4x4() @ Matrix.Scale(k, 4)
        bpy.context.view_layer.update()
    seated = False; breath = 0
    def reset(self):
        self.seated = False
        for b in self.rig.pose.bones: b.matrix_basis = Matrix()
    def turn(self, name, **k): b = self.rig.pose.bones[name]; L = b.bone.matrix_local.to_3x3(); b.matrix_basis = (L.inverted() @ turn(**k) @ L).to_4x4()
    def keep(self, name, **k): z = self.rig.pose.bones[name].scale.copy(); self.turn(name, **k); self.rig.pose.bones[name].scale = z
    def move(self, name, d, **k): self.turn(name, **k); b = self.rig.pose.bones[name]; b.matrix_basis = Matrix.Translation(b.bone.matrix_local.to_3x3().inverted() @ Vector(d)) @ b.matrix_basis
    def stand(self, yaw=0, pitch=0, roll=0): self.reset(); [self.turn(f"tail{i}", pitch=a) for i, a in zip(range(1, 6), (-10, -30, -35, -30, 15))]; self.look(yaw, pitch, roll)
    def look(self, yaw, pitch, roll): self.turn("Bone.004", yaw=yaw * .35, pitch=pitch * .3); self.turn("head", yaw=yaw * .65, pitch=pitch * .7, roll=roll)
    def mute(self, on, names=None):
        for b in self.rig.pose.bones:
            for c in b.constraints:
                if c.type == "IK": c.mute = on or not c.subtarget or b.name in (names or ())
    def aim(self, name, to):  # point a bone from where it starts toward a spot, in the model's own metres
        bpy.context.view_layer.update(); b = self.rig.pose.bones[name]; W = self.rig.matrix_world; m = W @ b.matrix; y = m.to_3x3().col[1].normalized(); q = y.rotation_difference((Vector(to) - m.translation).normalized()); n = q.to_matrix().to_4x4() @ m.to_3x3().to_4x4(); n.translation = m.translation; b.matrix = W.inverted() @ n
    def sit(self, yaw=0, pitch=0, roll=0, curl=1, flick=0, breath=0, ears=(0, 0), hang=False):
        home = self.top.location.copy(), self.top.rotation_euler.copy(); self.top.location = (0, 0, 0); self.top.rotation_euler = (0, 0, 0); bpy.context.view_layer.update()  # posed at the origin, then put back
        self.reset(); self.seated = True; self.mute(True); W = self.rig.matrix_world; P = self.rig.pose.bones; lo, hi = 30, 85
        for n in ("Bone.001", "Bone.002"): P[n].scale = (1, .88, 1)
        for s in "LR": P[f"paw1_{s}"].scale = (1.0, 1, 1.0); self.rig.data.bones[f"paw2_{s}"].inherit_scale = "NONE"
        for _ in range(9):
            up = (lo + hi) / 2; self.move("CONTROLLER", (SIT[4], 0, SIT[0])); self.turn("pelvis", pitch=up); self.keep("Bone.001", pitch=SIT[2]); self.keep("Bone.002", pitch=SIT[3]); bpy.context.view_layer.update(); S = W @ P["paw1_L"].head; lo, hi = (lo, up) if S.z > .1335 else (up, hi)
        self.up = up
        for s, w in (("L", 1), ("R", -1)):
            S = W @ P[f"paw1_{s}"].head; self.aim(f"paw1_{s}", (S.x - .012, w * .026, S.z - .063)); self.aim(f"paw2_{s}", (S.x + .004, w * .019 - .002, .009)); bpy.context.view_layer.update(); e = W @ P[f"paw2_{s}"].tail; h = W @ self.rig.data.bones[f"paw_control_{s}"].head_local; self.move(f"paw_control_{s}", e - h, yaw=w * 6); y = w * .045
            self.rig.data.bones[f"leg2_{s}"].inherit_scale = "NONE"; self.aim(f"leg1_{s}", (-.045, y, .085)); self.aim(f"leg2_{s}", (-.075, y, .022)); self.aim(f"leg3_{s}", (-.020, y + w * .002, .012)); bpy.context.view_layer.update()
            t = self.rig.pose.bones[f"leg1_{s}"]; t.scale = (1.45, 1, 1.6); bpy.context.view_layer.update()
            e = self.rig.matrix_world @ self.rig.pose.bones[f"leg3_{s}"].tail; h = self.rig.matrix_world @ self.rig.data.bones[f"leg3_control_{s}"].head_local; self.move(f"leg3_control_{s}", e - h, yaw=w * 8)
        way = ((-.172, -.022, .020), (-.176, -.075, .017), (-.138, -.106, .016), (-.092, -.114, .016), (-.044, -.106 - flick * .024, .016 + max(flick, 0) * .020))
        if hang: way = ((-.172, -.030, .026), (-.178, -.090, .021), (-.174 + flick * .003, -.106, -.022), (-.166 + flick * .010, -.107, -.062), (-.146 + flick * .030, -.110, -.105 + abs(flick) * .006))  # over the edge of a sill
        for i, (x, y, z) in enumerate(way, 1): self.aim(f"tail{i}", (x, y * curl, z))
        up += SIT[2] + SIT[3]; self.rig.data.bones["head"].inherit_scale = "NONE"; self.turn("Bone.004", pitch=-up * .55 + pitch * .3, yaw=yaw * .35); self.rig.pose.bones["Bone.004"].scale = (1.22, .80, 1.22); self.turn("head", pitch=-up * .45 + pitch * .7, yaw=yaw * .65, roll=roll); self.breath = breath
        for (s, w), e in zip((("L", 1), ("R", -1)), ears): self.turn(f"ear_{s}", yaw=w * e, roll=-w * abs(e) * .25)
        self.top.location, self.top.rotation_euler = home
    def place(self, at, deg): self.top.location = at; self.top.rotation_euler = (0, 0, R(deg)); bpy.context.view_layer.update()

if __name__ == "__main__":
    out, shots, H = Path(sys.argv[1]), [s.split(":") for s in sys.argv[2].split(",")], int(sys.argv[3]); out.mkdir(parents=True, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True)
    S = bpy.context.scene; S.render.engine = "CYCLES"; S.cycles.samples = 40; S.cycles.use_denoising = True; S.render.resolution_x = S.render.resolution_y = H; S.view_settings.view_transform = "AgX"; S.view_settings.exposure = 1.0 if any(v.startswith("leg") for v, _ in shots) else 0
    k = Kitty(); print([(b.name, [(c.type, getattr(c, "subtarget", ""), getattr(c, "chain_count", "")) for c in b.constraints]) for b in k.rig.pose.bones if b.constraints])
    bpy.ops.mesh.primitive_plane_add(size=9); w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; g = w.node_tree.nodes["Background"]; g.inputs[0].default_value = (.8, .87, 1, 1); g.inputs[1].default_value = .7
    l = bpy.data.lights.new("s", "SUN"); l.energy = 3.4; l.angle = .05; q = bpy.data.objects.new("s", l); S.collection.objects.link(q); q.rotation_euler = (.8, .2, .6)
    c = bpy.data.cameras.new("c"); c.lens = 85 if not any(v.startswith(("leg", "eyes")) for v, _ in shots) else 150; c.clip_start = .01; cam = bpy.data.objects.new("c", c); S.collection.objects.link(cam); S.camera = cam
    POSE = {"stand": k.stand, "sit": k.sit, "look": lambda: k.sit(yaw=-52, pitch=4, roll=8)}; pics = []
    VIEW = {"face": ((1.0, -.15, .36), (.09, 0, .29)), "sitface": ((.95, -.32, .34), (.02, 0, .25)), "three": ((.95, -1.25, .42), (-.05, 0, .17)), "side": ((-.08, -1.7, .28), (-.08, 0, .17)), "eyes": ((.80, -.22, .33), (.02, 0, .262)), "legs": ((.85, -1.1, .30), (-.03, 0, .085)), "bed": ((1.0, 1.0, .62), (-.05, 0, .14)), "legside": ((-.05, -1.35, .16), (-.03, 0, .085)), "legfront": ((1.35, -.1, .2), (0, 0, .085)), "back": ((-1.3, -.9, .5), (-.08, 0, .17))}
    for i, (v, n) in enumerate(shots):
        POSE[n](); k.dress(); p, t = map(Vector, VIEW[v]); cam.location = p; cam.rotation_euler = (p - t).to_track_quat("Z", "Y").to_euler(); f = str(out / f"k{i}.png"); S.render.filepath = f; bpy.ops.render.render(write_still=True); pics.append(np.array(bpy.data.images.load(f).pixels[:], np.float32).reshape(H, H, 4))
    x = np.concatenate(pics, 1); i = bpy.data.images.new("s", x.shape[1], H); i.pixels.foreach_set(x.ravel()); i.filepath_raw = str(out / "sheet.png"); i.file_format = "PNG"; i.save(); print("done")
