"""Film for the renders: exposure, bloom round the bright window, a soft shoulder, teal shade."""
import bpy, numpy as np
from pathlib import Path
OUTSIDE = .62  # the coffee shop's window is printed a little darker than its room, so there's something to see in the sun
def load(p): im = bpy.data.images.load(str(Path(p).resolve())); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)
def blur(x, s):
    P = int(s * 3) + 1; y = np.pad(x, ((P, P), (P, P), (0, 0)), "edge"); H, W = y.shape[:2]; k = np.exp(-2 * (np.pi * s) ** 2 * (np.fft.fftfreq(H)[:, None] ** 2 + np.fft.rfftfreq(W)[None] ** 2))
    return np.stack([np.fft.irfft2(np.fft.rfft2(y[:, :, i]) * k, (H, W)) for i in range(x.shape[2])], 2)[P:-P, P:-P].astype(np.float32)
def bloom_of(c, unit): b = np.minimum(c, 6); return (.5 * blur(b, unit * .006) + .3 * blur(b, unit * .025) + .2 * blur(b, unit * .08)) * np.array([1, .99, .95], np.float32)
def film(c, light, bloom=.1):
    x = (c * (1 - bloom) + light * bloom) * .8; t = np.clip((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0, 1); L = t.mean(2, keepdims=True)
    t = t + (1 - L) ** 3 * np.array([.004, .014, .018]); t = L + (t - L) * .92
    return np.where(t <= .0031308, t * 12.92, 1.055 * np.clip(t, 1e-6, 1) ** (1 / 2.4) - .055)
def vignette(h, w, aspect=16 / 9): v = np.hypot(*np.meshgrid(np.linspace(-1, 1, w) * (w / h) / aspect, np.linspace(-1, 1, h))); return (1 - .16 * np.clip(v - .45, 0, 1))[:, :, None]
def save(c, path, alpha=None, quality=92):
    h, w = c.shape[:2]; o = bpy.data.images.new("o", w, h, alpha=alpha is not None); q = np.ones((h, w, 4), np.float32); q[:, :, :3] = np.clip(c, 0, 1)
    if alpha is not None: q[:, :, 3:] = alpha; o.alpha_mode = "CHANNEL_PACKED"
    o.pixels.foreach_set(q.ravel()); s = bpy.context.scene.render.image_settings; s.file_format = "PNG" if str(path).endswith("png") else "WEBP"; s.color_mode = "RGBA" if alpha is not None else "RGB"; s.quality = quality
    bpy.context.scene.view_settings.view_transform = "Standard"; o.file_format = s.file_format; o.filepath_raw = str(path); o.save(filepath=str(path), quality=quality); bpy.data.images.remove(o)
