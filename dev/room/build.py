"""Render the room and develop it for the site.

    ~/.venvs/blender/bin/python build.py [--draft] [--again rest rail ...]   render what's missing, then develop it
    ~/.venvs/blender/bin/python build.py --develop rest rail                 only develop these again
Raw renders go to ~/Library/Caches/room; the site's files to assets/room.
"""
import argparse, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "cafe"))
A = argparse.ArgumentParser(); A.add_argument("--draft", action="store_true"); A.add_argument("--again", nargs="*", default=[]); A.add_argument("--develop", nargs="*"); a = A.parse_args()
RAW = Path.home() / "Library/Caches/room" / ("draft" if a.draft else "raw"); OUT = HERE.parents[1] / "assets/room"; RAW.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
EV = {"rest": 1.1, "books": 1.65, "laptop": 1.1, "record": 1.25, "jewelry": .9, "photos": 2.4, **{f"poster{i}": 1.6 for i in range(4)}, **{f"vinyl{i}": 1.6 for i in range(4)}, "ball": 1.0, "rail": 1.2, **{f"bottle{i}": 1.0 for i in range(3)}, "alley-off": -.9}
SIZE = lambda n: ((480, 24) if a.draft else (2500 if n.endswith("-tall") else 2000, 96) if n.startswith("photos") else ((1700, 128) if n.endswith("-tall") else (1400, 128)) if n.startswith("rest") else ((1900, 96) if n.endswith("-tall") else (1500, 96)) if n.startswith(("books", "laptop")) else ((1500, 96) if n.endswith("-tall") else (1100, 96)))
names = [n + t for n in EV for t in ("", "-tall")]
if a.develop is None:
    groups = {}
    for n in names:
        if n in a.again or not (RAW / f"{n}.exr").exists(): groups.setdefault(("home.py" if n.startswith("alley") else "room.py", *SIZE(n)), []).append(n)
    for (script, h, s), g in groups.items():
        t = time.time(); r = subprocess.run([sys.executable, str(HERE / script), str(RAW), "--view", ",".join(g), "--h", str(h), "--s", str(s)], capture_output=True, text=True)
        missing = [n for n in g if not (RAW / f"{n}.exr").exists()]
        if r.returncode or missing: sys.exit(f"FAILED {script} {missing}\n{r.stderr[-2000:]}")
        print(f"{len(g)} from {script} at {h}: {time.time() - t:.0f} s", flush=True)
from develop import *
for n in names:
    if a.develop is not None and n not in a.develop: continue
    raw = load(RAW / f"{n}.exr"); c = raw[:, :, :3] * 2 ** EV[n.removesuffix("-tall")]; h, w = c.shape[:2]
    save(film(c, bloom_of(c, h * 16 / 9)) * vignette(h, w), OUT / f"{n}.webp", quality=90)
print("developed", flush=True)
