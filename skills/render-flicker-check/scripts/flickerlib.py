"""Shared code for the render-flicker-check scripts: reading frames and the blink rule.

A source is either a folder of image frames (read in sorted name order) or a video file
(its frames are extracted once with ffmpeg into a cache folder under the system temp directory).
Frame numbers are always 0-based positions in that sorted list.
"""
import glob, hashlib, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageFont

IMAGE_EXT = ('.png', '.jpg', '.jpeg', '.bmp', '.tif', '.tiff', '.webp')
NAVY, WHITE, YELLOW, CORAL, TEAL, RED = (7, 19, 30), (244, 247, 248), (255, 214, 10), (255, 138, 122), (89, 217, 196), (255, 60, 60)


def frames(src):
    """Return the list of frame files of a frame folder or a video file."""
    if os.path.isdir(src):
        fs = sorted(f for f in glob.glob(os.path.join(src, '*')) if f.lower().endswith(IMAGE_EXT))
        if not fs:
            sys.exit(f'no image frames in {src}')
        return fs
    if not os.path.isfile(src):
        sys.exit(f'not a folder or a file: {src}')
    st = os.stat(src)
    key = hashlib.sha1(f'{os.path.abspath(src)}|{st.st_size}|{st.st_mtime_ns}'.encode()).hexdigest()[:16]
    out = os.path.join(tempfile.gettempdir(), 'render-flicker-check', key)
    if not os.path.exists(os.path.join(out, '.done')):
        os.makedirs(out, exist_ok=True)
        for sync in (['-fps_mode', 'passthrough'], ['-vsync', '0']):      # the second spelling is for ffmpeg before 5.1
            r = subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', src, *sync, os.path.join(out, 'f%08d.png')], stderr=subprocess.DEVNULL)
            if not r.returncode:
                break
        if r.returncode:
            sys.exit('ffmpeg could not read ' + src)
        open(os.path.join(out, '.done'), 'w').close()
    return sorted(glob.glob(os.path.join(out, 'f*.png')))


def gray(path, size=None):
    """One frame as signed 16-bit luma; size=(w, h) area-averages it down first (a smaller screen)."""
    im = Image.open(path).convert('L')
    if size:
        im = im.resize(size, Image.BOX)
    return np.asarray(im, dtype=np.int16)


def blink(g0, g1, g2, g3, threshold=12):
    """The blink rule. A pixel blinks at frame 3 when its brightness went up, down, up (or down, up, down)
    over the last three frame steps, each step by more than `threshold` levels out of 255."""
    d1, d2, d3 = g1 - g0, g2 - g1, g3 - g2
    t = threshold
    return ((d1 > t) & (d2 < -t) & (d3 > t)) | ((d1 < -t) & (d2 > t) & (d3 < -t))


def blink_masks(fs, first, last, threshold=12, size=None):
    """Yield (frame number, mask) for frames first..last (needs the three frames before `first`)."""
    first = max(first, 3)
    last = min(last, len(fs) - 1)
    prev = [gray(fs[n], size) for n in range(first - 3, first)]
    for n in range(first, last + 1):
        cur = gray(fs[n], size)
        yield n, blink(prev[0], prev[1], prev[2], cur, threshold)
        prev = [prev[1], prev[2], cur]


def font(px, path=None):
    """A bold font at px, from `path` or the first common system font that exists."""
    tries = [(path, 0)] if path else []
    tries += [('/System/Library/Fonts/Helvetica.ttc', 1), ('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 0),
              ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 0), ('/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf', 0),
              ('C:/Windows/Fonts/arialbd.ttf', 0), ('DejaVuSans-Bold.ttf', 0)]
    for p, i in tries:
        try:
            return ImageFont.truetype(p, px, index=i)
        except (OSError, TypeError):
            continue
    return ImageFont.load_default()


def pill(draw, x, y, text, px, colour, anchor='l', font_path=None):
    """A label in a rounded box. anchor: l (x is the left edge), c (centre), r (right edge). Returns the box."""
    f = font(px, font_path)
    w = draw.textlength(text, font=f)
    bw, bh = w + px * 0.9, px * 1.6
    if anchor == 'c':
        x -= bw / 2
    elif anchor == 'r':
        x -= bw
    draw.rounded_rectangle((x, y, x + bw, y + bh), px * 0.3, fill=NAVY, outline=colour, width=max(2, px // 15))
    draw.text((x + px * 0.45, y + px * 0.22), text, font=f, fill=colour)
    return x, y, x + bw, y + bh


def video_writer(path, width, height, fps=30, crf=16):
    """An ffmpeg process that takes raw RGB frames on stdin and writes H.264."""
    return subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{width}x{height}', '-r', str(fps),
                             '-i', '-', '-an', '-c:v', 'libx264', '-crf', str(crf), '-preset', 'medium', '-pix_fmt', 'yuv420p',
                             '-movflags', '+faststart', path], stdin=subprocess.PIPE)
