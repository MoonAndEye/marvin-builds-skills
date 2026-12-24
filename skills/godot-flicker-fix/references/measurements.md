# What each setting did

Godot 4.8 stable, Forward+, Metal, Apple M4, 1920x1080, 30 fps, December 2026. The number is blinking pixels per frame: a pixel counts when its brightness goes up-down-up (or down-up-down) over three frame steps of more than 12 levels out of 255 each. One machine; a repeated recording gives the same frames. Examples, not laws.

## Anti-aliasing and frame blending, camera moving slowly sideways

MSAA off everywhere. "Blend" = recorded at 240 fps, 8 frames averaged into 1.

| Settings | City model (208k triangles) | Gearbox model (145k) | Demo scene |
|---|---|---|---|
| Godot defaults | 134.1 | 15.4 | 2.5 |
| 3D scale 2.0 | 418.2 | 42.5 | 16.3 |
| TAA | 114.7 | 33.0 | 162.9 |
| TAA + 2.0 | 38.9 | 11.8 | 120.6 |
| Blend | 72.4 | 3.2 | not measured |
| Blend + 2.0 | 72.0 | 14.5 | 3.0 |
| **TAA + 2.0 + blend** | **0.2** | **0.0** | **0.0** |

In the demo the blinking with TAA sits on the edges of the upright bars and comes in bursts that repeat every 16 frames. It is the same with shadows off, so shadows are not the cause.

Sharpness of one city frame (mean brightness step between neighbouring pixels): defaults 4.52, TAA + 2.0 3.63, TAA + 2.0 + blend 3.73. TAA makes the picture softer; the blend adds nothing to that on a slow move. On a fast move it is motion blur, as intended.

## Camera moving slowly straight in

| Settings | City model | Gearbox model |
|---|---|---|
| Godot defaults | 124.0 | 174.2 |
| MSAA 2x only | 471.8 | 340.9 |
| TAA + 2.0 | 5.2 | 0.7 |

Here the two settings are enough without blending. The direction of the camera decides it, so measure the real move.

## Fast camera move (demo, `move=fast`)

Defaults 6,840.6; TAA + 2.0 5,832.6; TAA + 2.0 + blend 3,134.6. Blending halves it and does not remove it: part of this count is ordinary motion.

## Lights (a camp fire, a 160x180 window at the fire)

New random energy every frame: 525 blinking pixels in the window, brightness swinging between 74 and 81 %. Steady energy: 0.1, at 78 %.

## Thin bars (a jail on a board-game scene, 160x180 window)

Five bars a side, 2-3 pixels wide: 433 with no fixes, 397 with TAA + 2.0. Three thicker bars: 70. Blending was not tried on this scene; on the demo's thin bars it took 235.0 to 0.0.

## Small effects

- Font mipmaps on small tile text: 901.7 to 625.8 with nothing else on, 336.8 to 314.6 with TAA + 2.0.
- `metallic` 1 to 0 on a plant kit: 48.9 to 30.7. No change on kits that already store 0.
- Shadow map size with a turning sun and a still camera: 0.6 to 2.4 with TAA + 2.0, 3.5 to 25.2 without; larger maps were not better without it.

## Not tested

Other GPUs, Vulkan and Direct3D drivers, the Mobile and Compatibility renderers, FSR 2, particles, and scenes with moving characters.
