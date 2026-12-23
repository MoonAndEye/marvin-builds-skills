#!/usr/bin/env python3
"""Where and when the flicker is densest: the small window and the stretch of frames with the most blinking pixels.

  hot.py <frames folder | video> [--window 160x180] [--seconds 2.5] [--fps 30] [--minus <other source>] [--threshold 12]

With --minus (the same shot with one thing changed), a pixel counts only when it blinks here and not there in that
frame: the window where the change matters most. Prints JSON: x, y, w, h, start (first frame), count (frames),
blinking pixels per frame inside the window and in the whole picture. The window is found on an 8-pixel grid.
"""
import argparse, json
import numpy as np
import flickerlib as fl

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('src')
ap.add_argument('--window', default='160x180', help='window size in source pixels (default 160x180: half of 1920x1080 at 6x)')
ap.add_argument('--seconds', type=float, default=2.5)
ap.add_argument('--fps', type=float, default=30)
ap.add_argument('--minus')
ap.add_argument('--threshold', type=int, default=12)
a = ap.parse_args()

C = 8
ww, wh = map(int, a.window.split('x'))
fs = fl.frames(a.src)
other = None
if a.minus:
    gs = fl.frames(a.minus)
    fs = fs[:min(len(fs), len(gs))]
    other = fl.blink_masks(gs, 3, len(fs) - 1, a.threshold)
cells = []
for n, m in fl.blink_masks(fs, 3, len(fs) - 1, a.threshold):
    if other:
        m = m & ~next(other)[1]
    H, W = m.shape
    cells.append(m[:H // C * C, :W // C * C].reshape(H // C, C, W // C, C).sum((1, 3)).astype(np.float32))
v = np.stack(cells)
nt, cw, ch = min(max(1, int(a.seconds * a.fps)), len(v)), max(1, ww // C), max(1, wh // C)
ii = np.pad(v, ((1, 0), (1, 0), (1, 0))).cumsum(0).cumsum(1).cumsum(2)
s = (ii[nt:, ch:, cw:] - ii[:-nt, ch:, cw:] - ii[nt:, :-ch, cw:] - ii[nt:, ch:, :-cw]
     + ii[:-nt, :-ch, cw:] + ii[:-nt, ch:, :-cw] + ii[nt:, :-ch, :-cw] - ii[:-nt, :-ch, :-cw])
t, y, x = np.unravel_index(int(s.argmax()), s.shape)
print(json.dumps({'frames': len(fs), 'x': int(x * C), 'y': int(y * C), 'w': ww, 'h': wh, 'start': int(t + 3), 'count': nt,
                  'window_per_frame': round(float(s.max()) / nt, 1), 'window_percent': round(100 * float(s.max()) / nt / (ww * wh), 3),
                  'full_per_frame': round(float(v.sum()) / len(v), 1)}))
