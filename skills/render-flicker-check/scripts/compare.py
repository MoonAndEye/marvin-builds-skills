#!/usr/bin/env python3
"""A magnified side-by-side clip of one small window in two renders of the same shot, so flicker that is too small
to see at viewing size becomes visible: every source pixel is drawn as a square (no smoothing), each blinking pixel
gets a red ring, and each side shows a live count.

  compare.py <out.mp4> --a <source> --b <source> --x X --y Y --start N --count N
             [--label-a "Before"] [--label-b "After"] [--title "..."] [--window 160x180] [--mag 6]
             [--mode rings|luma] [--loops 2] [--follow track.json] [--freeze 5] [--fps 30] [--font file.ttf]

The clip: the whole picture of A with the window boxed, then the window of A and B side by side. Without --follow it
plays --loops times: plain first, the last time with rings and counts. --mode luma draws each side's brightness as a
trace instead (for a light whose strength changes, where the whole window changes at once).

For a fast camera move a fixed magnified window swings across the screen and is hard to watch. Use --follow with a
track from track.py: the window follows one object, plays once with rings, and --freeze holds a still afterwards with
the averages. Output is (2 x window width x mag) wide; the default is 1920x1080.
Both sources must be the same shot, frame for frame. Prints the mean blinking pixels per frame of each side.
"""
import argparse, json
import numpy as np
from PIL import Image, ImageDraw
import flickerlib as fl

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('out')
ap.add_argument('--a', required=True)
ap.add_argument('--b', required=True)
ap.add_argument('--x', type=int, default=0)
ap.add_argument('--y', type=int, default=0)
ap.add_argument('--start', type=int, required=True)
ap.add_argument('--count', type=int, required=True)
ap.add_argument('--label-a', default='A')
ap.add_argument('--label-b', default='B')
ap.add_argument('--title', default='')
ap.add_argument('--window', default='160x180')
ap.add_argument('--mag', type=int, default=6)
ap.add_argument('--mode', choices=('rings', 'luma'), default='rings')
ap.add_argument('--loops', type=int, default=2)
ap.add_argument('--follow', help='track.json from track.py: the window follows that point')
ap.add_argument('--anchor', default='0.5,0.4', help='where the followed point sits in the window (default 0.5,0.4)')
ap.add_argument('--freeze', type=float, default=0.0, help='seconds of still picture after the pass (with --follow)')
ap.add_argument('--fps', type=float, default=30)
ap.add_argument('--threshold', type=int, default=12)
ap.add_argument('--font')
a = ap.parse_args()

pw, ph = map(int, a.window.split('x'))
mag = a.mag
W, H = 2 * pw * mag, ph * mag
W += W % 2
H += H % 2
U = H / 1080                                    # label sizes follow the output height
fa, fb = fl.frames(a.a), fl.frames(a.b)
start = max(a.start, 3)
last = min(start + a.count - 1, len(fa) - 1, len(fb) - 1)
ns = list(range(start, last + 1))
sw, sh = Image.open(fa[start]).size
track = {int(k): v for k, v in json.load(open(a.follow)).items()} if a.follow else None
ax, ay = map(float, a.anchor.split(','))


def origin(n):
    if track:
        x, y = track[n][0] - pw * ax, track[n][1] - ph * ay
    else:
        x, y = a.x, a.y
    return max(0, min(int(round(x)), sw - pw)), max(0, min(int(round(y)), sh - ph))


def side(fs):
    masks = dict(fl.blink_masks(fs, start, last, a.threshold))
    crops, ms, lum = {}, {}, {}
    for n in ns:
        x, y = origin(n)
        crops[n] = Image.open(fs[n]).convert('RGB').crop((x, y, x + pw, y + ph))
        ms[n] = masks[n][y:y + ph, x:x + pw]
        lum[n] = float(np.asarray(crops[n].convert('L')).mean()) / 2.55
    return crops, ms, lum


A, B = side(fa), side(fb)
mean = [float(np.mean([int(s[1][n].sum()) for n in ns])) for s in (A, B)]
lo = min(min(s[2].values()) for s in (A, B)) - 2
hi = max(max(s[2].values()) for s in (A, B)) + 2
ff = fl.video_writer(a.out, W, H, a.fps)
P = lambda d, x, y, t, px, col, anchor='l': fl.pill(d, x, y, t, max(12, int(px * U)), col, anchor, a.font)


def context(n):                                 # the whole picture of A, the window boxed
    im = Image.open(fa[n]).convert('RGB')
    d = ImageDraw.Draw(im)
    x, y = origin(n)
    d.rectangle((x - 8, y - 8, x + pw + 8, y + ph + 8), outline=fl.YELLOW, width=8)
    im = im.resize((W, H), Image.LANCZOS)
    if a.title:
        P(ImageDraw.Draw(im), W / 2, 36 * U, a.title, 56, fl.WHITE, 'c')
    return im


def pair(n, marked, trace_upto=None, texts=None, mid=None):
    im = Image.new('RGB', (W, H), fl.NAVY)
    d = ImageDraw.Draw(im)
    for k, (s, label, col) in enumerate(((A, a.label_a, fl.CORAL), (B, a.label_b, fl.TEAL))):
        ox = k * pw * mag
        im.paste(s[0][n].resize((pw * mag, ph * mag), Image.NEAREST), (ox, 0))
        P(d, ox + 36 * U, 30 * U, label, 56, col)
        if not marked:
            continue
        if a.mode == 'luma':
            gx0, gx1, gy0, gy1 = ox + 40 * U, ox + pw * mag - 40 * U, H - 330 * U, H - 130 * U
            d.rounded_rectangle((gx0 - 16, gy0 - 16, gx1 + 16, gy1 + 16), 18, fill=fl.NAVY, outline=col, width=4)
            upto = ns[:ns.index(trace_upto if trace_upto is not None else n) + 1]
            pts = [(gx0 + (gx1 - gx0) * i / max(1, len(ns) - 1), gy1 - (gy1 - gy0) * (s[2][q] - lo) / (hi - lo)) for i, q in enumerate(upto)]
            if len(pts) > 1:
                d.line(pts, fill=col, width=6, joint='curve')
            d.ellipse((pts[-1][0] - 10, pts[-1][1] - 10, pts[-1][0] + 10, pts[-1][1] + 10), fill=fl.WHITE)
            P(d, ox + 30 * U, H - 110 * U, texts[k] if texts else f'Brightness {s[2][n]:.0f}%', 46, col)
        else:
            t = max(2, mag // 2)
            for yy, xx in zip(*np.nonzero(s[1][n])):
                d.rectangle((ox + xx * mag - t, yy * mag - t, ox + (xx + 1) * mag + t - 1, (yy + 1) * mag + t - 1), outline=fl.RED, width=t)
            c = int(s[1][n].sum())
            P(d, ox + 30 * U, H - 110 * U, texts[k] if texts else f'{c:,} pixel{"" if c == 1 else "s"} blinking', 46, col)
    d.line((pw * mag, 0, pw * mag, H), fill=fl.NAVY, width=8)
    if mid:
        P(d, W / 2, H / 2 - 50 * U, mid, 64, fl.WHITE, 'c')
    return im


put = lambda im: ff.stdin.write(im.tobytes())
if track:
    for n in ns:
        put(context(n))
    for n in ns:
        put(pair(n, True))
    if a.freeze > 0:
        cnt = lambda s, n: int(s[1][n].sum())
        mid_ns = ns[len(ns) // 4: 3 * len(ns) // 4] or ns
        still = min(mid_ns, key=lambda n: abs(cnt(A, n) - mean[0]) + abs(cnt(B, n) - mean[1]))
        r = lambda v: f'{round(v, -1):,.0f}' if v >= 100 else f'{v:.0f}'
        unit = 'average {} a frame' if a.mode == 'rings' else None
        for i in range(int(a.freeze * a.fps)):
            put(pair(still, True, texts=[unit.format(r(mean[0])), unit.format(r(mean[1]))] if unit else None,
                     mid=f'about {r(mean[0])} to {r(mean[1])}' if unit and i > a.fps * 0.6 else None))
else:
    for i in range(int(1.5 * a.fps)):
        put(context(ns[i % len(ns)]))
    for lp in range(max(1, a.loops)):
        for n in ns:
            put(pair(n, lp == a.loops - 1))
ff.stdin.close()
ff.wait()
print(json.dumps({'frames': [ns[0], ns[-1]], 'a_per_frame': round(mean[0], 1), 'b_per_frame': round(mean[1], 1), 'size': [W, H]}))
