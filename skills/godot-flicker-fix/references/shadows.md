# When the sun's shadow is the cause

Only one of our scenes had this: an **orthographic** camera zooming out over a board, lit by a `DirectionalLight3D` with `SHADOW_ORTHOGONAL` over 140 units. Godot refits that shadow map to the camera every frame, so its edges crawl. Check it first: record the shot with shadows on and with shadows off. If the two counts are close, leave the light alone.

The fix there: a spot light far away along the sun's direction casts the shadow, so the shadow map stays fixed to the scene. Pixels that blinked only because of shadows fell from 17,859 to 6,642.

On three models under a perspective camera with the default sun (four splits) the spot light was no better, and sometimes worse. Use it for a board, a table, a room or a product, never for a landscape or a city.

```gdscript
var dist := 60.0                                # farther is worse: at 160 the shadow lost a third of its area
var cover := 9.0                                # radius of the scene that must be lit
var dir := -sun.global_basis.z
sun.shadow_enabled = false                      # and lower sun.light_energy by what the spot adds, or hide the sun
var spot := SpotLight3D.new()
add_child(spot)
spot.look_at_from_position(-dir * dist, Vector3.ZERO, Vector3.UP)
spot.spot_range = dist * 2.0
spot.spot_angle = rad_to_deg(atan(cover / dist))
spot.spot_attenuation = 0.0                     # even light, like the sun
spot.spot_angle_attenuation = 0.05
spot.light_energy = sun.light_energy
spot.light_color = sun.light_color
spot.shadow_enabled = true
spot.shadow_bias = 0.002
spot.shadow_normal_bias = 1.0
var vp := get_viewport()
vp.positional_shadow_atlas_size = 8192
vp.positional_shadow_atlas_16_bits = false      # 32-bit depth: with 16 bits this bias draws dark bands on flat ground
vp.set_positional_shadow_atlas_quadrant_subdiv(0, Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_1)
```

Bias and depth go together. On one model, 16-bit with bias 0.04 drew only part of the shadow and showed bands; 32-bit with 0.04 drew none; 32-bit with 0.002 covered 91 % of the sun's shadow with no bands. Tune the bias on your own scene, with a still frame of the light on and off.

An `OmniLight3D` in the same far place was the worst choice: about four times the sun's shadow blinking and nearly twice the recording time. Keep it for things that glow in the picture, such as a lamp or a fire.
