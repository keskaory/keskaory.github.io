"""The picture each place opens on while the site loads: site size and thumbnail, from full-size shots of the canvas.
    python dev/opening.py SHOTS_DIR     (station, coffee, apartment, each also -tall, as .png)
Retake them whenever a place's first view changes."""
import base64, io, re, sys; from pathlib import Path
from PIL import Image, ImageFilter
ROOT = Path(__file__).resolve().parents[1]; OUT = ROOT / "assets/opening"; OUT.mkdir(exist_ok=True); rules = {"": [], "-tall": []}
for k in rules:
    for n in ("station", "coffee", "apartment"):
        im = Image.open(Path(sys.argv[1]) / f"{n}{k}.png").convert("RGB")
        if n == "station": # only the hall's light, low and soft: the train hasn't come yet, so it isn't here to be seen standing still
            im = im.resize((im.width * 480 // im.height, 480), Image.LANCZOS).filter(ImageFilter.GaussianBlur(26)).point(lambda v: v * .5)
        im.filter(ImageFilter.GaussianBlur(.6)).save(OUT / f"{n}{k}.webp", quality=95 if n == "station" else 68, method=6)
        b = io.BytesIO(); im.resize((13, 28) if k else (28, 18), Image.LANCZOS).save(b, "WEBP", quality=40)
        rules[k].append(f'[data-open="{n}"] .opening {{ background-image: url(assets/opening/{n}{k}.webp), url(data:image/webp;base64,{base64.b64encode(b.getvalue()).decode()}); }}')
        print(n + k, im.size, (OUT / f"{n}{k}.webp").stat().st_size // 1024, "KB")
css = "\n".join(f"    {r}" for r in rules[""]) + "\n    @media (max-aspect-ratio: 85/100) {\n" + "\n".join(f"      {r}" for r in rules["-tall"]) + "\n    }"
p = ROOT / "index.html"; s = p.read_text(); s = re.sub(r"(/\* opening pictures[^\n]*\n).*?(\n    /\* end \*/)", lambda m: m[1] + css + m[2], s, flags=re.S); p.write_text(s)
