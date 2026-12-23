# What usually causes it, and what to try

Found while making a Marvin Builds film on why Godot Movie Maker videos flicker when the camera moves (December 2026): 134 recordings in Godot 4.8, 1920x1080 at 30 fps, measured with these scripts. The numbers are from those scenes and are examples, not laws; measure your own.

| Pattern in the heat map | Likely cause | What to try | What we measured |
|---|---|---|---|
| Thin lines along roof edges, tile rows, railings, text; worst on a slow pan | Geometry and texture detail smaller than a pixel, sampled once per pixel per frame | Temporal anti-aliasing plus rendering at 2x scale (supersampling) | A roof window went from 71 blinking pixels a frame to 0; a gearbox from 45 to 0 |
| The same, after turning on MSAA | MSAA only smooths triangle edges, not detail inside a surface | Do not rely on MSAA alone | MSAA 2x: 172 against 71 with MSAA off, same window |
| More blinking after raising the render scale alone | More detail resolved per frame, still no blending over time | Add temporal anti-aliasing with it | One model: 407 at scale 1.0, 486 at 2x alone, 20 with TAA + 2x |
| Thin bars or wires that break up | The object is thinner than a pixel at that distance | Make it thicker, move the camera closer, or fade it out with distance | A window went from 396 to 70 with thicker bars |
| The whole picture pulses in brightness | A light's energy set by random numbers each frame, or auto exposure | Drive the light from a smooth curve; fix the exposure | Brightness swung between 74 % and 81 % against a steady 78 % |
| Blinking in shadow edges only | Shadow map too small, or shadow settings changing with the camera | Raise the shadow map size, then re-measure with the fix above on | With TAA + 2x: 2.4, 0.6, 0.6 at 1024, 4096, 16384; without it the larger maps blinked more (3.5, 25.2, 17.6) |
| Everything blinks during a fast camera move | Each frame is a sharp picture of a different place (no motion blur) | Render at a multiple of the frame rate and blend (e.g. 240 fps, 8 frames into 1) | About 1,300 to 520 in the worst window |

Order that worked: fix the lights first (cheap, and it changes the whole picture), then temporal anti-aliasing with 2x scale, then thin objects, then motion blur for fast moves. Shadows were the first suspect and were not the cause.

At phone size the difference between the worst and the best settings was about 6 blinking pixels a frame. If the film is watched on phones, check there before spending render time.
