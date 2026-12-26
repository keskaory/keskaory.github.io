"""Develops the ride (line.py --film) and makes the site's film of it: line_develop.py FRAMES_DIR [OUT_DIR]"""
import sys; from pathlib import Path; HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "cafe"))
from develop import *
RAW = Path(sys.argv[1]); OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parents[1] / "assets/station"; PNG = RAW.with_name(RAW.name + "-developed"); PNG.mkdir(exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
raws = sorted(RAW.glob("*.exr"))
# three rows off the top and bottom: a size in sixteens, and few frames leaning on each other, suit every video chip
def shot(f): c = load(f)[3:-3, :, :3] * 2 ** .35; return film(c, bloom_of(c, c.shape[1]))
for f in raws:
    o = PNG / f"{f.stem}.png"
    if not o.exists() or o.stat().st_mtime < f.stat().st_mtime: save(shot(f), o)
h, w = load(raws[0]).shape[:2]; h -= 6; save(shot(raws[0]), OUT / "view.webp", quality=88)
S = bpy.data.scenes.new("reel"); S.sequence_editor_create(); q = S.sequence_editor.strips if hasattr(S.sequence_editor, "strips") else S.sequence_editor.sequences; st = q.new_image("f", str(PNG / f"{raws[0].stem}.png"), 1, 1); reel = [*raws, *[raws[-1]] * 12, *raws[84::-1], *[raws[0]] * 6]; [st.elements.append(f"{f.stem}.png") for f in reel[1:]]  # out, held a moment; then the way home, held
S.frame_start, S.frame_end = 1, len(reel); r = S.render; r.fps = 24; r.resolution_x, r.resolution_y = w // 2 * 2, h // 2 * 2; r.resolution_percentage = 100; S.view_settings.view_transform = "Standard"; r.use_sequencer = True
if hasattr(r.image_settings, "media_type"): r.image_settings.media_type = "VIDEO"
r.image_settings.file_format = "FFMPEG"; g = r.ffmpeg; g.format = "MPEG4"; g.codec = "H264"; g.constant_rate_factor = "MEDIUM"; g.ffmpeg_preset = "GOOD"; g.gopsize = 12; g.use_max_b_frames = True; g.max_b_frames = 0; g.audio_codec = "NONE"; r.filepath = str(OUT / "view.mp4"); r.use_file_extension = False; bpy.ops.render.render(animation=True, scene=S.name)
print(len(reel), "frames", w, h, (OUT / "view.mp4").stat().st_size // 1024, "KB")
