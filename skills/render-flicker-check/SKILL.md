---
name: render-flicker-check
description: Measure, locate and show flicker (temporal aliasing, shimmering, crawling edges, blinking pixels) in rendered video or frame sequences from a game engine or renderer, such as Godot Movie Maker, Unity Recorder, Unreal Movie Render Queue or Blender. Counts pixels that blink between frames, finds the small window and the stretch of frames where it is worst, compares two renders of the same shot (before and after an anti-aliasing, shadow, light or motion-blur change), and makes a magnified side-by-side clip that makes the flicker visible. Use when someone says a render flickers, shimmers, sparkles, crawls, strobes or "looks noisy when the camera moves", asks which setting fixed it, wants proof that a fix worked, or needs a before/after clip of it.
---

# Render flicker check

Flicker in a rendered video is usually small: a few dozen pixels along a roof edge or a thin bar, changing every frame. On a phone nobody can point at it, and "it looks better now" is not a measurement. These scripts turn it into a number, a place and a picture.

Needs Python 3 with `numpy` and `Pillow`, and `ffmpeg` on the PATH. Nothing else: no OpenCV, no GPU.

## The measure

A pixel **blinks** in a frame when its brightness went up, down, up (or down, up, down) over the last three frame steps, each step by more than 12 levels out of 255. One edge passing a pixel changes it once or twice, so ordinary motion does not count; a pixel that alternates does. The result is "blinking pixels per frame".

This is a count of what changes, not a verdict on what a viewer sees. Always report it with the size it was measured at (see "Reading the numbers").

## Steps

Scripts are in `scripts/`. A source is a folder of frames (PNG is best) or a video file.

1. **Render the same shot twice**, changing one setting, with the same camera path, frame count and frame rate. Write image frames if the renderer can; a compressed video adds and hides flicker of its own (a lossless H.264 file measured 103.5 where its PNG frames measured 106.6).

2. **Measure each render:**

   ```bash
   python3 scripts/measure.py <frames> --sizes 960x540,480x270 --heat heat.png
   ```

   JSON with the mean and maximum blinking pixels per frame at full size and at each smaller viewing size, how many pixels ever blinked, and how many frames are identical to the one before (a stale-frame check: a renderer that repeats frames hides flicker). `heat.png` shows where it happens. Skip the first frames of a shot with `--first` when effects are still settling.

3. **Find the worst place:**

   ```bash
   python3 scripts/hot.py <before> --minus <after> --window 160x180 --seconds 2.5
   ```

   The window and the first frame where the before render blinks most and the after render does not. Without `--minus` it is simply the densest window.

4. **Make the comparison clip** from that window:

   ```bash
   python3 scripts/compare.py out.mp4 --a <before> --b <after> --x 432 --y 512 --start 61 --count 75 \
       --label-a "Defaults" --label-b "TAA + 2x scale" --title "Slow pan over the roofs"
   ```

   The whole picture with the window boxed, then the window of both renders side by side, magnified with no smoothing; the last pass rings each blinking pixel in red with a live count. `--mode luma` draws each side's brightness as a trace instead, for a light whose strength changes (the whole window changes at once, so rings say little).

5. **Look at the clip yourself** before showing it to anyone: pull a few frames with ffmpeg and check that the window is the right place, the labels are on the right sides, and the counts match step 2.

## Fast camera moves

A fixed magnified window over a fast move swings across the screen; at 6x it is hard to watch and can make a viewer dizzy. Follow one object instead:

```bash
python3 scripts/track.py <frames> --first 24 --last 101 --ref 64 --x 402 --y 382 > track.json
python3 scripts/compare.py out.mp4 --a <before> --b <after> --start 27 --count 75 \
    --follow track.json --freeze 5 --label-a "No motion blur" --label-b "8 frames blended"
```

`track.py` carries the point you name in one frame through a pan and zoom by phase correlation. The clip then shows the whole picture once with the followed box, the followed window once with rings, and a still with the averages. Check the box sits on the object in the first pass; a track drifts when the scene is not rigid or the move is faster than the `--zoom-range` allows.

## Reading the numbers

- **Compare like with like:** same shot, same frames, same window. A number from one shot says nothing about another.
- **Size matters more than anything else.** Area-averaging to a phone's size removed 95 % of the blinking in our test (124 pixels a frame at 1920x1080, 6 at 480x270). State the size with every number, and say when a fix is only visible magnified.
- **A lower count is not always a better picture.** Temporal anti-aliasing and supersampling remove blinking and soften detail; motion blur removes it by smearing. Show the picture next to the number.
- **A count can go up after a "fix".** MSAA 2x and supersampling alone each made one of our scenes blink more. Measure every change; do not assume.
- **Moving lights, particles, water and screen noise blink by design.** Use `hot.py --minus` or a window away from them.
- The threshold (12) and the three-step rule are choices. Keep them fixed across everything you compare, and say what they are when you publish a number.

## What the scripts do not do

They do not judge colour banding, tearing, dropped frames (beyond identical neighbours), or flicker slower than three frames (a light pulsing over a second: use `compare.py --mode luma`). They do not change any render settings; `references/causes.md` lists what usually causes each pattern and what to try.
