"""The clothes on the rail: their cut (half widths, metres, laid flat) and their cloth."""
import math
import numpy as np

def tube(path, ry, rz, n=14):
    """a rod along a path in the xz plane, ry deep (front to back) and rz tall"""
    v, f = [], []
    for i, p in enumerate(path):
        t = np.array(path[min(i + 1, len(path) - 1)]) - np.array(path[max(i - 1, 0)]); t = t / np.linalg.norm(t); up = np.array([-t[2], 0, t[0]])
        k = ry[i] if hasattr(ry, "__len__") else ry
        for j in range(n): a = j / n * 2 * math.pi; v.append(np.array(p) + up * rz * math.sin(a) + np.array([0, 1, 0]) * k * math.cos(a))
    for i in range(len(path) - 1):
        for j in range(n): a, b = i * n + j, i * n + (j + 1) % n; f.append((a, b, b + n, a + n))
    f += [tuple(range(n))[::-1], tuple(range(len(v) - n, len(v)))]
    return v, f

KNIT = dict(mass=0.32, stretch=12, shear=3, bend=1.2)
JERSEY = dict(mass=0.2, stretch=14, shear=4, bend=0.12)
WOOL = dict(mass=0.3, stretch=22, shear=10, bend=2.5)
LEATHER = dict(mass=0.6, stretch=40, shear=25, bend=9)
DENIM = dict(mass=0.45, stretch=30, shear=14, bend=1.6)
SUITING = dict(mass=0.28, stretch=20, shear=8, bend=0.3)
top = dict(kind="top", press=0.047, nw=0.088, sw=0.235, dip=0.075, chest=0.285, hem=0.275, len=0.66, arm=0.235, sleeve=0.57, cuff=0.105)
leg = dict(kind="legs", waist=0.208, hip=0.258, thigh=0.24, knee=0.212, ankle=0.195, rise=0.3, len=1.02, clip=0.13, press=0.044, stir=2.5, puff=0.12, puff_end=0.02)
PIECES = {
    # from the window end of the rail to the door
    "jeans-light": dict(leg, cloth=DENIM, knee=0.225, ankle=0.215),
    "jeans-indigo": dict(leg, cloth=DENIM, knee=0.215, ankle=0.2),
    "jeans-black": dict(leg, cloth=DENIM),
    "trousers": dict(leg, cloth=SUITING, hip=0.255, knee=0.212, ankle=0.18),
    "knit-black": dict(top, cloth=KNIT, rib=0.055, len=0.62),
    "knit-navy": dict(top, cloth=KNIT, rib=0.06, chest=0.28, hem=0.27, len=0.64),
    "tee-white": dict(top, cloth=JERSEY, sleeve=0.22, cuff=0.19, angle=50, chest=0.28, hem=0.28, len=0.7, arm=0.23),
    "henley": dict(top, cloth=JERSEY, rib=0.05, pull=0.16, chest=0.265, hem=0.262, len=0.68, cuff=0.095),
    "knit-grey": dict(top, cloth=KNIT, rib=0.055, len=0.63, chest=0.29),
    "tee-long": dict(top, cloth=JERSEY, chest=0.265, hem=0.265, len=0.71, cuff=0.09, sleeve=0.58),
    "jacket": dict(top, cloth=LEATHER, rib=0.05, pull=0.15, sw=0.24, chest=0.29, hem=0.27, len=0.6, cuff=0.115, dip=0.06, press=0.06),
    "coat": dict(top, steps=14, h=0.0145, cloth=WOOL, sw=0.24, chest=0.29, hem=0.33, len=1.06, sleeve=0.6, cuff=0.135, dip=0.09, press=0.056),
}
