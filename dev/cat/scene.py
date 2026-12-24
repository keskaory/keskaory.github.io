"""Put the cat in a scene, in that scene's own light and lens, without touching the scene's file.

    ~/.venvs/blender/bin/python scene.py cafe rest --try [--h 700] [--s 32]     one look at it: the whole frame
Spots are in SPOTS, in each scene's Blender metres.
"""
import argparse, math, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; [sys.path.insert(0, str(HERE.parent / d)) for d in ("station", "cafe", "room", "cat")]
A = argparse.ArgumentParser(); A.add_argument("scene"); A.add_argument("view"); A.add_argument("--try", dest="look", action="store_true"); A.add_argument("--h", type=int, default=700); A.add_argument("--s", type=int, default=32); A.add_argument("--hairs", type=int, default=260000); A.add_argument("--looks", action="store_true", help="every way it can look, for the site"); A.add_argument("--part", default="base,head,tail"); A.add_argument("--only", help="just these frames, for a look"); A.add_argument("--clip", action="store_true", help="five seconds of it alive"); A.add_argument("--crop", help="x0,x1,y0,y1 as fractions, y up"); a = A.parse_args()
RAW = Path.home() / "Library/Caches/cat" / a.scene; RAW.mkdir(parents=True, exist_ok=True)
R = math.radians
SPOTS = {  # where it sits, which way it faces (0 is +x, 90 is +y), how it sits
    ("cafe", "rest"): ((.03, -.018, .892), 188, dict(yaw=70, pitch=2, curl=-1, hang=True)), ("cafe", "rest-tall"): ((.20, -.018, .892), 188, dict(yaw=66, pitch=2, curl=-1, hang=True)),
    ("cafe", "street"): ((.03, -.018, .892), 188, dict(yaw=-84, pitch=2, curl=-1, hang=True)), ("cafe", "street-tall"): ((.20, -.018, .892), 188, dict(yaw=-84, pitch=2, curl=-1, hang=True)),  # from outside: the same cat, looking out
    ("station", "rest"): ((-3.07, -1.3, 1.3), 246, dict(yaw=45, pitch=2, tilt=4, curl=-1)), ("station", "rest-tall"): ((-.30, -.35, 0), 212, dict(yaw=46, pitch=10, tilt=4, curl=-1)),
    ("room", "rest"): ((1.36, -.05, None), 228, dict(yaw=48, pitch=9, curl=-1)), ("room", "rest-tall"): ((1.20, .22, None), 228, dict(yaw=48, pitch=9, curl=-1)),
}
import bpy
def add():
    from kitty import Kitty
    from mathutils import Vector
    at, turn, how = SPOTS[a.scene, a.view]; at = list(at)
    if at[2] is None:
        bpy.context.view_layer.update(); hit = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((at[0], at[1], 1.5)), Vector((0, 0, -1))); at[2] = hit[1].z; print("rests on", hit[4].name, round(at[2], 3))
    how["roll"] = how.pop("tilt", how.get("roll", 5)); c = Kitty(a.hairs); c.sit(**how); c.place(at, turn); c.dress()
    if a.scene != "room": next(n for n in c.hairmat.node_tree.nodes if n.type == "BSDF_HAIR_PRINCIPLED").inputs["IOR"].default_value = 1.22  # the sun would grey it
    if a.scene == "cafe": bpy.context.scene.camera.data.dof.aperture_fstop = 10  # the lens is on the table
    return c
YAWS = [-60, -52, -44, -36, -28, -21, -14, -7, 0, 7, 14, 21, 28]; PITCHES = [-20, -8, 4, 16]; STATES = [(.10, 0), (.95, 0), (.12, 26)]  # head turned from facing you, tipped, (lids, ear)
GROW = {"room": (.15, .5, .3, 0), "station": (.1, 1.5, .25, 0), "cafe": (.6, .3, .15, 0)}  # left, right, below, above, in cat heights
FLICKS = [0, .5, 1, .5, 0, -.35, -.7, -.35]
def boxes(c, how):  # what the head sweeps over, and the tail, in the frame (fractions, y up)
    import numpy as np; from bpy_extras.object_utils import world_to_camera_view as see; from mathutils import Vector
    S = bpy.context.scene; W = c.W; H = sum(W[n] for n in W if n.startswith(("head", "ear"))); N = W["Bone.004"]; Tl = c.tailed; out = {"head": [], "tail": [], "all": []}
    def note(k, m, pad): V = c.shape[m][::7]; q = np.array([see(S, S.camera, Vector(v))[:2] for v in V]); out[k].append((*(q.min(0) - pad), *(q.max(0) + pad)))
    px = 1 / S.render.resolution_y
    for y in (YAWS[0], 0, YAWS[-1]):
        for p in (PITCHES[0], PITCHES[-1]): look(c, how, y, p, 0, 0); note("head", (H > .3) | (N > .6), 7 * px); note("all", H > -1, 16 * px)
    for f in (-.7, 0, 1): look(c, how, 0, 0, 0, 0, f); note("tail", Tl > .5, 7 * px); note("all", H > -1, 16 * px)
    B = {k: (min(b[0] for b in v), max(b[2] for b in v), min(b[1] for b in v), max(b[3] for b in v)) for k, v in out.items()}
    x0, x1, y0, y1 = B["all"]; t = y1 - y0; u = t * S.render.resolution_y / S.render.resolution_x; l, r_, b, tt = GROW[a.scene]; B["all"] = (x0 - l * u, x1 + r_ * u, y0 - b * t, y1 + tt * t); return B  # room for its shadow
def look(c, how, y, p, lid, ear, flick=0):
    h = min(how["yaw"] + y * .86, 84); c.sit(**{**how, "yaw": h, "pitch": how["pitch"] + p * .9, "roll": how["roll"] * max(0, 1 - abs(y) / 40)}, flick=flick, ears=(0, ear)); c.dress(gaze=(min(how["yaw"] + y - h + y * .08, 24), p * .2), lid=lid or .10)
def looks():
    import json, numpy as np; c = add(); how = SPOTS[a.scene, a.view][2]; S = bpy.context.scene; r = S.render; B = boxes(c, how); r.use_border = r.use_crop_to_border = True; r.use_persistent_data = True; D = RAW / a.view; D.mkdir(exist_ok=True); W, Hh = r.resolution_x, r.resolution_y
    snap = lambda b: [max(0, math.floor(b[0] * W)), min(W, math.ceil(b[1] * W)), max(0, math.floor(b[2] * Hh)), min(Hh, math.ceil(b[3] * Hh))]; B = {k: snap(v) for k, v in B.items()}; (D / "boxes.json").write_text(json.dumps(dict(size=[W, Hh], yaws=YAWS, pitches=PITCHES, states=len(STATES), flicks=len(FLICKS), **B))); print("boxes", W, Hh, B, flush=True)
    full = bpy.data.images.get("window distance"); near = np.array(full.pixels[:], np.float32).reshape(Hh, W, 4)[0] if full else None
    def air(x0, x1, tall):  # the station's haze is laid over the whole frame, so give each cut-out its own piece of it
        if full is None: return
        im = bpy.data.images.new("air here", x1 - x0, tall, float_buffer=True); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(np.repeat(near[None, x0:x1], tall, 0).ravel()); im.pack(); n = next(n for n in S.compositing_node_group.nodes if n.type == "IMAGE"); was = n.image; n.image = im
        if was != full: bpy.data.images.remove(was)
    def shoot(k, name):
        f = D / f"{name}.exr"
        if f.exists(): return
        x0, x1, y0, y1 = B[k]; air(x0, x1, y1 - y0); r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = (x0 + .01) / W, (x1 + .01) / W, (y0 + .01) / Hh, (y1 + .01) / Hh; r.filepath = str(f); t = time.time(); bpy.ops.render.render(write_still=True); print(a.scene, a.view, name, round(time.time() - t, 1), flush=True)
    if "base" in a.part: look(c, how, 0, 0, 0, 0); shoot("all", "base")
    if "tail" in a.part:
        for i, f in enumerate(FLICKS[1:4] + FLICKS[5:7], 0): look(c, how, 0, 0, 0, 0, f); shoot("tail", f"tail{[1, 2, 3, 5, 6][i]}")
    if "head" in a.part:
        for s, (lid, ear) in enumerate(STATES):
            for j, p in enumerate(PITCHES):
                for i, y in enumerate(YAWS):
                    if not (D / f"head{s}-{j}-{i}.exr").exists(): look(c, how, y, p, lid, ear); shoot("head", f"head{s}-{j}-{i}")
def ease(t, *ks):  # a value through keys (frame, value), slow at both ends of each move
    for (a, x), (b, y) in zip(ks, ks[1:]):
        if t <= b: q = max(0, min(1, (t - a) / (b - a))); return x + (y - x) * q * q * (3 - 2 * q)
    return ks[-1][1]
def alive(c, how, t):  # frame 0 to 119, and round again
    at = lambda *k: ease(t, *k); y = at((34, 0), (52, -46), (88, -46), (108, 0)); p = at((36, 0), (54, -7), (90, -7), (108, 0)); eye = at((29, 0), (33, -20), (36, -20), (52, 0), (83, 0), (87, 20), (91, 20), (108, 0))
    lid = at((8, .10), (17, .80), (21, .80), (31, .12), (46, .12), (49, .95), (52, .12), (98, .12), (101, .95), (104, .10)); ear = at((58, 0), (60, 30), (62, 4), (64, 26), (68, 0)); fl = at((18, 0), (25, 1), (33, -.5), (40, 0), (70, 0), (76, 1), (83, -.7), (90, .4), (96, 0))
    c.sit(**{**how, "yaw": how["yaw"] + y, "pitch": how["pitch"] + p, "roll": how["roll"] * (1 + y / 46)}, flick=fl, breath=math.sin(t / 60 * math.tau), ears=(at((36, 0), (46, 10), (90, 10), (104, 0)), ear)); c.dress(gaze=(eye, 0), lid=lid)
def go():
    if a.looks: looks(); return
    if a.clip:
        c = add(); S = bpy.context.scene; S.render.use_border = S.render.use_crop_to_border = True; S.render.border_min_x, S.render.border_max_x, S.render.border_min_y, S.render.border_max_y = map(float, a.crop.split(",")); S.render.use_persistent_data = True; (RAW / "clip").mkdir(exist_ok=True)
        for t in ([int(q) for q in a.only.split(",")] if a.only else range(120)): t0 = time.time(); alive(c, SPOTS[a.scene, a.view][2], t); t1 = time.time(); S.render.filepath = str(RAW / f"clip/f{t:03d}.exr"); bpy.ops.render.render(write_still=True); (a.only or t % 10 == 0) and print("frame", t, round(t1 - t0, 1), "pose", round(time.time() - t1, 1), "render", flush=True)
    if a.look:
        add(); S = bpy.context.scene
        if a.crop: S.render.use_border = S.render.use_crop_to_border = True; S.render.border_min_x, S.render.border_max_x, S.render.border_min_y, S.render.border_max_y = map(float, a.crop.split(","))
        bpy.context.scene.render.filepath = str(RAW / f"{a.view}-try.exr"); bpy.ops.render.render(write_still=True)
script = HERE.parent / a.scene / f"{a.scene}.py"
if a.scene == "cafe":
    src = script.read_text().replace("bpy.ops.render.render(write_still=True)", "GO()"); sys.argv = [str(script), str(RAW / "x.exr"), "--view", a.view, "--h", str(a.h), "--s", str(a.s), *(["--only", "room"] if a.looks else [])]
else:
    import kit; settings = kit.render
    src = script.read_text(); k = Path(kit.__file__).read_text(); k = k[k.index("def render("):].replace("bpy.ops.render.render(write_still=True)", "GO()"); ns = kit.__dict__; ns["GO"] = go; exec(k, ns)
    sys.argv = [str(script), str(RAW / ("x.exr" if a.scene == "station" else "")), "--view", a.view, "--h", str(a.h), "--s", str(a.s)]
exec(compile(src, str(script), "exec"), {"__file__": str(script), "__name__": "__main__", "GO": go})
EV = {"cafe": (1.6, 1.45), "station": (1.55, 1.55), "room": (1.1, 1.1)}[a.scene][a.view.endswith("tall")] if not a.view.startswith("street") else -.6
if a.look:
    from develop import *
    c = load(RAW / f"{a.view}-try.exr")[:, :, :3] * 2 ** EV; h, w = c.shape[:2]; save(film(c, bloom_of(c, h * 16 / 9)) * vignette(h, w), RAW / f"{a.view}-try.png"); print("looked")
if a.clip and a.only:
    from develop import *
    I = [load(RAW / f"clip/f{int(t):03d}.exr")[:, :, :3] * 2 ** EV for t in a.only.split(",")]; save(np.concatenate([film(c, bloom_of(c, 1400 * 16 / 9)) for c in I], 1), RAW / "alive.png"); print("looked")
elif a.clip:
    from develop import *
    P = []
    for t in range(120): f = RAW / f"clip/f{t:03d}.exr"; c = load(f)[:, :, :3] * 2 ** EV; h, w = c.shape[0] // 2 * 2, c.shape[1] // 2 * 2; save(film(c[:h, :w], bloom_of(c[:h, :w], 1400 * 16 / 9)), f.with_suffix(".png")); P.append(f.with_suffix(".png"))
    q = bpy.data.scenes.new("reel"); q.sequence_editor_create(); st = q.sequence_editor.strips.new_image("f", str(P[0]), 1, 1); [st.elements.append(f.name) for f in P[1:]]; q.frame_start, q.frame_end = 1, 120; r = q.render; r.fps = 24; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; q.view_settings.view_transform = "Standard"; r.use_sequencer = True; r.image_settings.media_type = "VIDEO"; r.image_settings.file_format = "FFMPEG"; g = r.ffmpeg; g.format = "MPEG4"; g.codec = "H264"; g.constant_rate_factor = "HIGH"; g.audio_codec = "NONE"; r.filepath = str(RAW / "alive.mp4"); r.use_file_extension = False; bpy.ops.render.render(animation=True, scene=q.name)
    I = [load(P[i])[:, :, :3] for i in (0, 19, 35, 60, 76, 110)]; save(np.concatenate([np.concatenate(I[3:], 1), np.concatenate(I[:3], 1)], 0), RAW / "alive.png"); print("clip made")
