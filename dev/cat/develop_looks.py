"""Develop the cat's looks (looks.sh) for the site: cut from the same light as each picture, see-through but for the cat and its shadow.

    ~/.venvs/blender/bin/python dev/cat/develop_looks.py room:rest ...      into assets/cat, and js/objects/cat-looks.js
"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "cafe"))
from develop import *
C = Path.home() / "Library/Caches"; OUT = HERE.parents[1] / "assets/cat"; OUT.mkdir(exist_ok=True); JS = HERE.parents[1] / "js/objects/cat-looks.js"
EV = {"room": (1.1, 1.1), "station": (1.55, 1.55), "cafe": (1.6, 1.45)}
info = json.loads(JS.read_text().split("export const LOOKS = ")[1].rstrip(";\n ")) if JS.exists() else {}
def soft(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
for arg in sys.argv[1:]:
    scene, view = arg.split(":"); D = C / "cat" / scene / view; J = json.loads((D / "boxes.json").read_text()); w, h = J["size"]; k = 2 ** EV[scene][view.endswith("tall")]
    A, H, T = J["all"], J["head"], J["tail"]; at = (slice(A[2], A[3]), slice(A[0], A[1])); wide = view == "rest"; mine = load(D / "base.exr"); mine[:, :, :3] *= k
    if scene == "cafe":
        raw = lambda n: load(C / f"cafe/full/{view}-{n}.exr"); K = np.array([k, k, k, 1], np.float32); over = lambda t, u: t[:, :, :3] + u * (1 - t[:, :, 3:]); was = raw("room") * K; things, garden = raw("things") * K, raw("garden")[:, :, :3] * k * OUTSIDE
        whole = lambda room: over(things, over(room, garden)); glow = lambda c: bloom_of(c, h * 16 / 9 if wide else h); corner = vignette(h, w, 16 / 9 if wide else .6)
    else: was = load(C / ("room/raw" if scene == "room" else "station") / f"{view}.exr"); was[:, :, 3] = 1; was[:, :, :3] *= k; mine[:, :, 3] = 1; whole = lambda room: room[:, :, :3]; glow = lambda c: bloom_of(c, h * 16 / 9); corner = vignette(h, w)
    sat = was.copy(); sat[at] = mine; before, light = glow(whole(was)), glow(whole(sat))  # the glow with the cat in the way of it
    assert was.shape[:2] == (h, w), (was.shape, h, w)
    def dev(px, b, light=light):  # as the scene's own build.py does it
        x0, x1, y0, y1 = b; al = np.clip(px[:, :, 3:], 0, 1); return np.concatenate([np.clip(film(px[:, :, :3] / np.maximum(al, .02), light[y0:y1, x0:x1]) * corner[y0:y1, x0:x1], 0, 1), al], 2).astype(np.float32)
    def get(name, b): q = load(D / f"{name}.exr"); q[:, :, :3] *= k; q[:, :, 3] = q[:, :, 3] if scene == "cafe" else 1; return dev(q, b)
    cut = lambda b: (slice(b[2] - A[2], b[3] - A[2]), slice(b[0] - A[0], b[1] - A[0])); bare = dev(was[at], A, before); ny, np_, ns = len(J["yaws"]), len(J["pitches"]), J["states"]
    base = get("base", A); heads = [[[get(f"head{s}-{j}-{i}", H) for i in range(ny)] for j in range(np_)] for s in range(ns)]; tails = [get("tail6", T), get("tail5", T), base[cut(T)], get("tail1", T), get("tail2", T)]
    pm = lambda q: np.concatenate([q[:, :, :3] * q[:, :, 3:], q[:, :, 3:]], 2); dif = np.abs(pm(base) - pm(bare)).max(2)  # what the cat changes, in any of its poses
    for r in heads:
        for q in r:
            for t in q: dif[cut(H)] = np.maximum(dif[cut(H)], np.abs(pm(t) - pm(bare[cut(H)])).max(2))
    for t in tails: dif[cut(T)] = np.maximum(dif[cut(T)], np.abs(pm(t) - pm(bare[cut(T)])).max(2))
    m = soft(blur(dif[:, :, None], 1.2), .018, .05); m = np.clip(blur(m, 2.2) * 1.9 - .12, 0, 1); hh, ww = m.shape[:2]; e = np.minimum(np.minimum(np.arange(ww), np.arange(ww)[::-1])[None], np.minimum(np.arange(hh), np.arange(hh)[::-1])[:, None]); m *= soft(e, 1, 7)[:, :, None]
    name = f"{scene}-{'tall' if view.endswith('tall') else 'wide'}"; put = lambda q, b: q[:, :, 3:] * m[cut(b)]
    save(base[:, :, :3], OUT / f"{name}.webp", put(base, A), 92)
    grid = lambda f: np.concatenate([np.concatenate([np.concatenate([f(heads[s][j][i]) for i in range(ny)], 1) for j in range(np_)], 0) for s in range(ns)], 0)
    save(grid(lambda q: q[:, :, :3]), OUT / f"{name}-looks.webp", grid(lambda q: put(q, H)), 90); save(np.concatenate([t[:, :, :3] for t in tails], 1), OUT / f"{name}-tail.webp", np.concatenate([put(t, T) for t in tails], 1), 90)
    f = lambda b, o=(0, w, 0, h): [round(v, 5) for v in ((b[0] - o[0]) / (o[1] - o[0]), (b[1] - o[0]) / (o[1] - o[0]), (b[2] - o[2]) / (o[3] - o[2]), (b[3] - o[2]) / (o[3] - o[2]))]
    info[name] = dict(part=f(A), head=f(H, A), tail=f(T, A), tile=[H[1] - H[0], H[3] - H[2]], tailTile=[T[1] - T[0], T[3] - T[2]]); info["yaws"], info["pitches"] = J["yaws"], J["pitches"]
    P = bare[:, :, :3].copy(); a = put(base, A); save(np.concatenate([bare[:, :, :3], base[:, :, :3], P * (1 - a) + base[:, :, :3] * a, np.repeat(m, 3, 2)], 1), C / f"cat/{name}-check.png"); print(name, "edge difference", round(float(np.abs(base - bare)[:4].mean()), 4), "matte", round(float(m.mean()), 2), "tile", info[name]["tile"], flush=True)
JS.write_text("// Written by dev/cat/develop_looks.py: where the cat is in each picture, and which ways it was rendered looking.\nexport const LOOKS = " + json.dumps(info, indent=2) + ";\n")
