"""Render the station and develop it for the site: pictures, then the film of the train coming in.

    ~/.venvs/blender/bin/python build.py [--again rest map ...]     render what's missing, then develop everything
    ~/.venvs/blender/bin/python build.py --develop rest map film    only develop these
What goes by the windows is its own film: line.py, then line_develop.py.
Raw renders go to ~/Library/Caches/station; the site's files to assets/station.
"""
import argparse, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "cafe"))
RAW = Path.home() / "Library/Caches/station"; OUT = HERE.parents[1] / "assets/station"; RAW.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
A = argparse.ArgumentParser(); A.add_argument("--again", nargs="*", default=[]); A.add_argument("--develop", nargs="*"); a = A.parse_args()
#        height, samples, stops brighter
STILLS = {"ride": (1100, 128, .6), "map": (1100, 128, 1.7), "door": (1100, 128, 1.5), "rest": (1400, 160, 1.55), "ride-tall": (1500, 128, .6), "map-tall": (1500, 128, 1.7), "door-tall": (1500, 128, 1.5), "rest-tall": (1700, 160, 1.55)}
FILMS = {"film": ("rest", 720, 64), "film-tall": ("rest-tall", 720, 64)}; LAST = 176
def run(*k): r = subprocess.run([sys.executable, str(HERE / "station.py"), *map(str, k)], capture_output=True, text=True); (r.returncode and sys.exit(r.stderr[-2000:]))
if a.develop is None:
    for n, (h, s, _) in STILLS.items():
        if (RAW / f"{n}.exr").exists() and n not in a.again: continue
        t = time.time(); run(RAW / f"{n}.exr", "--view", n, "--h", h, "--s", s); print(f"{n}: {time.time() - t:.0f} s", flush=True)
    for n, (v, h, s) in FILMS.items():
        if n in a.again: [f.unlink() for f in (RAW / n).glob("*.exr")]
        t = time.time(); run(RAW / n, "--view", v, "--h", h, "--s", s, "--film", 0, LAST); print(f"{n}: {time.time() - t:.0f} s", flush=True)
from develop import *
want = lambda n: a.develop is None or n in a.develop
def print_of(raw, ev): c = raw[:, :, :3] * 2 ** ev; h, w = c.shape[:2]; return film(c, bloom_of(c, h * 16 / 9)) * vignette(h, w)
for n, (_, _, ev) in STILLS.items():
    if not want(n): continue
    raw = load(RAW / f"{n}.exr"); save(print_of(raw, ev), OUT / f"{n}.webp", alpha=raw[:, :, 3:] if n.startswith("ride") else None, quality=90)
def reel(frames, path, w, h):  # the developed frames, then the doors' part again backwards, for leaving
    S = bpy.data.scenes.new("reel"); S.sequence_editor_create(); q = S.sequence_editor.strips if hasattr(S.sequence_editor, "strips") else S.sequence_editor.sequences
    st = q.new_image("f", str(frames[0]), 1, 1); [st.elements.append(f.name) for f in frames[1:]]
    S.frame_start, S.frame_end = 1, len(frames); r = S.render; r.fps = 24; r.resolution_x, r.resolution_y = w, h; r.resolution_percentage = 100; S.view_settings.view_transform = "Standard"; r.use_sequencer = True
    if hasattr(r.image_settings, "media_type"): r.image_settings.media_type = "VIDEO"
    r.image_settings.file_format = "FFMPEG"; g = r.ffmpeg; g.format = "MPEG4"; g.codec = "H264"; g.constant_rate_factor = "HIGH"; g.ffmpeg_preset = "BEST"; g.gopsize = 24; g.audio_codec = "NONE"; r.filepath = str(path); r.use_file_extension = False
    bpy.ops.render.render(animation=True, scene=S.name)
for n, (v, h, _) in FILMS.items():
    if not want(n): continue
    png = RAW / f"{n}-developed"; png.mkdir(exist_ok=True); raws = sorted((RAW / n).glob("*.exr"))
    for f in raws:
        o = png / f"{f.stem}.png"
        if o.exists() and o.stat().st_mtime > f.stat().st_mtime: continue
        im = load(f); save(print_of(im, STILLS[v][2]), o)
    fr = [png / f"{f.stem}.png" for f in raws]; im = bpy.data.images.load(str(fr[0])); w, h = im.size; reel(fr + fr[143:][::-1], OUT / f"{n}.mp4", w // 2 * 2, h // 2 * 2)
