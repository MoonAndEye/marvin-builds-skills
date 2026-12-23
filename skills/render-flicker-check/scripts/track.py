#!/usr/bin/env python3
"""Follow one picture point through a camera move (pan and zoom), with no OpenCV.

  track.py <frames folder | video> --first N --last N --ref N --x X --y Y  >  track.json

Give the point's position (--x, --y, in source pixels) in one reference frame. Each pair of neighbouring frames is
registered by phase correlation at half size, trying a few zoom factors about the picture centre; the point is then
carried from the reference frame in both directions. Prints JSON {frame: [x, y, scale]} (scale is relative to the
reference frame). Works for a camera that pans and zooms over a mostly rigid scene; check the result by drawing it
(compare.py --follow shows the followed window boxed on the whole picture first).
"""
import argparse, json
import numpy as np
from PIL import Image, ImageFilter
import flickerlib as fl

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('src')
ap.add_argument('--first', type=int, required=True)
ap.add_argument('--last', type=int, required=True)
ap.add_argument('--ref', type=int, required=True)
ap.add_argument('--x', type=float, required=True)
ap.add_argument('--y', type=float, required=True)
ap.add_argument('--zoom-range', default='0.94,1.02', help='zoom factors tried between neighbouring frames (default 0.94,1.02)')
a = ap.parse_args()

fs = fl.frames(a.src)
w0, h0 = Image.open(fs[a.first]).size
SW, SH = w0 // 2, h0 // 2
lo, hi = map(float, a.zoom_range.split(','))


def load(n):
    return Image.open(fs[n]).convert('L').resize((SW, SH), Image.BOX)


def prep(im):                       # keep the edges, fade the borders
    g = np.asarray(im, dtype=np.float32)
    g = g - np.asarray(im.filter(ImageFilter.GaussianBlur(6)), dtype=np.float32)
    return g * np.outer(np.hanning(SH), np.hanning(SW))


def zoom(im, s):                    # scale the picture by s about its centre, on the same canvas
    w, h = round(SW * s), round(SH * s)
    out = Image.new('L', (SW, SH), int(np.asarray(im).mean()))
    out.paste(im.resize((w, h), Image.BILINEAR), ((SW - w) // 2, (SH - h) // 2))
    return out, w / SW


def shift(A, B):                    # the shift that moves A onto B, and how sure the match is
    F = np.fft.rfft2(B) * np.conj(np.fft.rfft2(A))
    F /= np.abs(F) + 1e-6
    r = np.fft.irfft2(F, s=A.shape)
    iy, ix = np.unravel_index(r.argmax(), r.shape)

    def sub(v, i, n):
        l, c, rr = v[(i - 1) % n], v[i], v[(i + 1) % n]
        den = l - 2 * c + rr
        return 0.0 if den == 0 else 0.5 * (l - rr) / den
    dy, dx = iy + sub(r[:, ix], iy, r.shape[0]), ix + sub(r[iy, :], ix, r.shape[1])
    return (dx - SW if dx > SW / 2 else dx), (dy - SH if dy > SH / 2 else dy), r[iy, ix]


ims = {n: load(n) for n in range(a.first, a.last + 1)}
step = {}
for n in range(a.first, a.last):
    B, best = prep(ims[n + 1]), None
    for s in np.linspace(lo, hi, 17):
        z, sr = zoom(ims[n], s)
        dx, dy, pk = shift(prep(z), B)
        if best is None or pk > best[0]:
            best = (pk, sr, dx, dy)
    step[n] = best[1:]              # frame n -> n + 1:  p' = c + s (p - c) + d   (half-size pixels)
c = np.array([SW / 2, SH / 2])
pos = {a.ref: (np.array([a.x, a.y]) / 2, 1.0)}
for n in range(a.ref, a.last):
    s, dx, dy = step[n]
    p, k = pos[n]
    pos[n + 1] = (c + s * (p - c) + np.array([dx, dy]), k * s)
for n in range(a.ref - 1, a.first - 1, -1):
    s, dx, dy = step[n]
    p, k = pos[n + 1]
    pos[n] = (c + (p - c - np.array([dx, dy])) / s, k / s)
print(json.dumps({n: [round(float(pos[n][0][0] * 2), 2), round(float(pos[n][0][1] * 2), 2), round(float(pos[n][1]), 4)] for n in sorted(pos)}))
