"""A short clip of the cat moving: it walks past, then sits and looks about.   clip.py OUTFOLDER PART(walk|look|join)"""
import math, sys; from pathlib import Path; out, part = Path(sys.argv[1]), sys.argv[2]; sys.argv = sys.argv[:1]
from cat import *; from kit import *; out.mkdir(parents=True, exist_ok=True)
W, H_ = 720, 405
if part != "join":
    c = Cat(hairs=110000); box(-6, 6, -6, 1.2, -.1, 0, mat("floor", "#7d786e", .7, scan="concrete", size=1.4, bump=.3), 0); box(-6, 6, 1.2, 1.3, 0, 4, mat("wall", "#a89f8d", .9, scan="plaster", size=2, bump=.4), 0)
    w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (.75, .85, 1, 1); bg.inputs[1].default_value = .5; k = lamp("SUN", "sun", energy=3.4, angle=.03, color=(1, .84, .62)); k.rotation_euler = (math.radians(52), 0, math.radians(35))
    cd = bpy.data.cameras.new("cam"); cam = put(bpy.data.objects.new("cam", cd)); S.camera = cam; cd.lens = 60
    def aim(p, q): p, q = Vector(p), Vector(q); cam.location = p; cam.rotation_euler = (p - q).to_track_quat("Z", "Y").to_euler()
    if part == "walk":
        aim((.55, -1.85, .42), (.05, 0, .19))
        for i in range(48): c.pose(walk(i / 26, yaw=-12 * math.sin(i / 48 * math.pi)), gaze=(0, 0), lid=.12); c.place((-.38 + STRIDE * i / 26, 0, 0)); render(out / f"walk{i:03d}.exr", H_, W / H_, 24)
    else:
        aim((.95, -.95, .44), (.02, 0, .20)); ks = [(0, -45, 6), (8, -45, 6), (18, 20, 0), (26, 20, 0), (38, -80, -8), (44, -80, -8), (56, -45, 6)]
        for i in range(56):
            a, b = next((a, b) for a, b in zip(ks, ks[1:]) if a[0] <= i <= b[0]); k = (i - a[0]) / (b[0] - a[0]); k = k * k * (3 - 2 * k); y, p = a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k
            c.pose(sit(yaw=y, pitch=p, breath=math.sin(i / 56 * math.tau * 1), flick=6 * math.sin(i / 56 * math.tau * 2)), lid=1 if i in (4, 5, 29, 30) else .12); render(out / f"look{i:03d}.exr", H_, W / H_, 24)
else:
    from develop import *
    fs = sorted(out.glob("walk*.exr")) + sorted(out.glob("look*.exr")); [save(film(x := load(f)[:, :, :3] * 1.25, x), f.with_suffix(".png")) for f in fs]; P = [f.with_suffix(".png") for f in fs]
    s = bpy.data.scenes.new("reel"); s.sequence_editor_create(); q = s.sequence_editor.strips; st = q.new_image("f", str(P[0]), 1, 1); [st.elements.append(f.name) for f in P[1:]]; s.frame_start, s.frame_end = 1, len(P); r = s.render; r.fps = 24; r.resolution_x, r.resolution_y = W, H_ // 2 * 2; s.view_settings.view_transform = "Standard"; r.use_sequencer = True; r.image_settings.media_type = "VIDEO"; r.image_settings.file_format = "FFMPEG"; g = r.ffmpeg; g.format = "MPEG4"; g.codec = "H264"; g.constant_rate_factor = "HIGH"; g.audio_codec = "NONE"; r.filepath = str(out / "cat.mp4"); r.use_file_extension = False; bpy.ops.render.render(animation=True, scene=s.name)
    n = [0, 8, 16, 24, 32, 40, 48, 60, 72, 78, 88, 100]; I = [load(P[i])[::2, ::2, :3] for i in n]; save(np.concatenate([np.concatenate(I[i:i + 4], 1) for i in (8, 4, 0)], 0), out / "strip.png"); print("joined")
