#!/usr/bin/env python3
"""How much of a render flickers: blinking pixels per frame, at full size and at smaller viewing sizes.

  measure.py <frames folder | video> [--first N] [--last N] [--threshold 12] [--sizes 960x540,480x270] [--heat heat.png]

Prints one JSON object: for each size the mean and maximum number of blinking pixels per frame and their share of the
picture; at full size also how many pixels ever blinked and how many frames are identical to the frame before
(a stale-frame check). --heat saves a picture of where the blinking is (magenta over a dimmed middle frame).
"""
import argparse, json
import numpy as np
from PIL import Image
import flickerlib as fl

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('src')
ap.add_argument('--first', type=int, default=3, help='first frame to measure (default 3)')
ap.add_argument('--last', type=int, default=10**9, help='last frame to measure (default: the last one)')
ap.add_argument('--threshold', type=int, default=12, help='brightness step that counts, out of 255 (default 12)')
ap.add_argument('--sizes', default='', help='extra viewing sizes, e.g. 960x540,480x270 (area-averaged down)')
ap.add_argument('--heat', help='save a heat map of the blinking at full size')
a = ap.parse_args()

fs = fl.frames(a.src)
sizes = [('full', None)] + [(s, tuple(map(int, s.split('x')))) for s in a.sizes.split(',') if s]
out = {'frames': len(fs)}
for name, size in sizes:
    counts, acc, stale, prev = [], None, 0, (fl.gray(fs[max(a.first, 3) - 1]) if name == 'full' else None)
    for n, m in fl.blink_masks(fs, a.first, a.last, a.threshold, size):
        counts.append(int(m.sum()))
        acc = m.astype(np.uint16) if acc is None else acc + m
        if name == 'full':
            cur = fl.gray(fs[n])
            stale += int(not (cur - prev).any())
            prev = cur
    if not counts:
        raise SystemExit('no frames to measure in that range')
    r = {'mean': round(float(np.mean(counts)), 1), 'max': int(max(counts)), 'percent': round(100 * float(np.mean(counts)) / acc.size, 4)}
    if name == 'full':
        r.update(frames_measured=len(counts), first=max(a.first, 3), pixels_ever=int((acc > 0).sum()), identical_frames=stale)
        if a.heat:
            base = np.asarray(Image.open(fs[min(len(fs) - 1, (max(a.first, 3) + min(a.last, len(fs) - 1)) // 2)]).convert('RGB'), dtype=np.float32) * 0.45
            k = np.clip(acc.astype(np.float32) / 3.0, 0, 1)[..., None]
            Image.fromarray((base * (1 - k) + np.array([255, 0, 255], np.float32) * k).astype(np.uint8)).save(a.heat)
    out[name] = r
print(json.dumps(out))
