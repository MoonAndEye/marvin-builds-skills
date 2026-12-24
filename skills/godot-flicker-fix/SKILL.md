---
name: godot-flicker-fix
description: Fix flicker, shimmer, strobing or crawling edges in videos made with Godot 4 (Movie Maker mode, --write-movie). Finds the cause (random light energy, sub-pixel detail, thin bars, a fast camera, a zooming orthographic sun, small text, wrongly metallic imports), applies the matching setting or code change, records with frame blending, and proves it by counting blinking pixels before and after. Use when a Godot render flickers, edges sparkle or crawl when the camera moves, TAA or MSAA did not help or made it worse, or when starting a Godot film project that should not flicker. Also for 「Godot 影片閃爍」「畫面在閃」「邊緣在跳」「修正閃爍」「抗鋸齒沒用」. To only measure flicker in any video, use render-flicker-check.
---

# Godot flicker fix

Godot draws each frame for a game: one sample per pixel, one sharp instant, no motion blur. Movie Maker saves exactly that. Detail smaller than a pixel then lands on a pixel in one frame and misses it in the next, and a light with a new random value every frame changes the whole picture 30 times a second.

**Measure, change one thing, measure again.** The same setting helped one scene and hurt another in our tests, so no fix here counts until the numbers on your own shot say so.

Needs Godot 4 (tested on 4.8 stable, Forward+, Metal), Python 3 and ffmpeg. `GODOT=<path>` names the binary if `godot` is not on the PATH. Measuring uses the `render-flicker-check` skill (https://github.com/MoonAndEye/marvin-builds-skills), written below as `$CHECK`, its `scripts` folder.

## Steps

1. **Copy the project** (or work on a branch). Add the scanner to the copy: `scripts/flicker_guard.gd` into the project, and in `project.godot`:

   ```ini
   [autoload]
   FlickerGuard="*res://flicker_guard.gd"
   ```

2. **Record the shot as it is** and count. Use the real camera move; a still camera hides most of it.

   ```bash
   scripts/record.sh <project> out/before 4 -- <the scene's own arguments>
   python3 $CHECK/measure.py out/before --sizes 480x270 --first 10 --heat before-heat.png
   ```

   `record.sh` checks the frame count (Movie Maker can stop early and still exit 0) and prints the scanner's `FLICKER` lines: places to look, not verdicts.
3. **Fix the lights first** (table below). It is free and it is the flicker people see at any size.
4. **Turn on TAA and 3D scale 2.0:** `scripts/settings.py <project> --write` (keeps `project.godot.bak-flicker`). It names any script that sets the same values at run time, since that script wins.
5. **Record with frame blending:** `scripts/record.sh <project> out/after 4 --blur 8 -- <arguments>` records at 240 fps and averages every 8 frames into one.
6. **Fix what the heat map still shows** (thin parts, text, shadows), one change per recording.
7. **Compare the same frames at the same size** (`$CHECK/compare.py` makes a magnified side-by-side clip), look at a full-size frame of each for softness and ghosting, and watch the result. Report both numbers, the frame size and what got worse.

## Which cause, which fix

| What you see | Cause | Fix |
|---|---|---|
| The whole picture, or the ground round a fire, pulses | Light energy set with `randf()` each frame | Steady energy, or smooth noise driven by time: `light.light_energy = 1.4 + 0.4 * noise.get_noise_1d(t)` |
| Sparkling roofs, tiles, gear teeth, railings on a slow move | Detail smaller than a pixel | TAA + 3D scale 2.0 + `--blur 8` |
| Edges still tremble in a short repeating cycle with TAA on | TAA shifts the camera a little each frame, on a 16-frame cycle; under a sideways move strong edges follow it | `--blur 8`: averaging 8 frames takes the cycle out |
| Everything blinks in a fast pan or pull-back | Each frame is a sharp instant | `--blur 8`, and slow the move down |
| Rows of thin bars, wires, thin grass | 2-3 pixels wide on screen | Thicker and fewer, closer camera, or hide them at that distance (`visibility_range_end`) |
| Small `Label3D` text sparkles | No mipmaps in the font | `generate_mipmaps = true` on the font |
| Plants or cloth glint or go black | The kit imported them with `metallic = 1` | `metallic = 0` on those materials; leave real metal alone |
| Shadow edges crawl while an orthographic camera zooms | One orthogonal sun shadow map, refitted to the camera each frame | A far spot light casts the shadow: `references/shadows.md` |
| Two surfaces swap in patches | Z-fighting: a flat decal lying on the ground | Raise it, or use a `Decal` node |

## Traps

- **TAA or scale 2.0 alone can make it worse.** Scale 2.0 alone took one model from 134 to 418 blinking pixels a frame. TAA + 2.0 took our demo from 2.5 to 120.6; with `--blur 8` added it was 0.0. Numbers in `references/measurements.md`.
- **MSAA is not the fix.** It smooths the outlines of triangles only; 2x alone made two scenes blink more. The settings script reports it and leaves it as it is.
- **`--blur` needs a scene that moves by time.** Use `delta`, not a frame counter, or the shot plays 8 times too fast. A scene that counts frames needs its length multiplied by 8. A random value picked per frame is averaged, not fixed.
- **TAA works only in Forward+**, and it can leave a ghost of the last shot for a frame or two after a hard cut.
- **Do not blame shadows, glow or ambient occlusion first.** With perspective cameras they made almost no difference in our scenes.
- **It costs time.** A 4.5 s shot took 2 s to record at the defaults, 3 s with TAA + 2.0 and 26 s with `--blur 8` as well, on an Apple M4. The raw 240 fps frames stay in `out/raw`; 300-600 MB for a 4.5 s shot.
- **Ask how it will be watched.** Edge flicker of 100 pixels a frame at 1920x1080 can be near 0 at phone size (`--sizes 480x270`). Lights and fast moves show at every size.

## Files

| File | Does |
|---|---|
| `scripts/settings.py` | reports, or with `--write` sets, TAA and 3D scale in `project.godot` |
| `scripts/flicker_guard.gd` | an autoload that watches one recording and lists likely causes; `-- guard=apply` turns the two settings on for that run only |
| `scripts/record.sh` | records a shot, checks every frame is there, `--blur 8` blends |
| `references/measurements.md` | what each setting did in each scene |
| `references/shadows.md` | the far spot light, with bias and shadow depth |
| `examples/demo/` | a scene made in code with the causes built in: `fire=random`, `bars=thin`, `move=fast` |

Try it on the demo first: `scripts/record.sh examples/demo out/demo 4 -- fire=random bars=thin`.
