extends Node
## flicker_guard.gd: watches one Movie Maker shot and lists what is likely to flicker in it. Add it as an autoload, record the shot,
## read the FLICKER lines in the output. It changes nothing in the scene unless guard=apply is given (TAA on, 3D scale 2.0).
##   Godot --path . --write-movie out/f.png --fixed-fps 30 -- guard=apply
## Checks: light energy that jumps back and forth, meshes only a few pixels wide on screen, an orthogonal sun shadow under an
## orthographic camera, small Label3D text without mipmaps, materials imported as full metal. A line is a place to look, not a verdict.

const THIN_PX := 4.0          # bars 2-3 px wide kept blinking in every setting we tried
const ENERGY_JUMP := 0.05     # a frame-to-frame change over 5 % of the light's energy
const EVERY := 10             # look at mesh widths every 10th frame

var _lights := {}             # Light3D -> [last energy, last step sign, jumps, reversals, path]
var _thin := {}               # path -> [smallest px, frame]
var _frames := 0
var _static_done := false
var _notes: PackedStringArray = []
var _reported := false


func _ready() -> void:
	process_priority = 1000                                   # after the scene has moved its lights and camera
	if "guard=apply" in OS.get_cmdline_user_args():
		_apply.call_deferred()                                # after the scene's own _ready


func _apply() -> void:
	var vp := get_viewport()
	vp.use_taa = true
	vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	vp.scaling_3d_scale = maxf(vp.scaling_3d_scale, 2.0)


func _process(_delta: float) -> void:
	_frames += 1
	var root := get_tree().root
	for n in root.find_children("*", "Light3D", true, false):
		_light(n as Light3D)
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	if not _static_done:
		_static_done = true
		_static(root, cam)
	if _frames % EVERY == 1:
		for n in root.find_children("*", "MeshInstance3D", true, false):
			_width(n as MeshInstance3D, cam)


func _light(l: Light3D) -> void:
	if not l.is_visible_in_tree():
		return
	var e := l.light_energy
	if not _lights.has(l):
		_lights[l] = [e, 0, 0, 0, str(l.get_path())]
		return
	var r: Array = _lights[l]
	var step := e - float(r[0])
	if absf(step) > ENERGY_JUMP * maxf(absf(float(r[0])), 0.0001):
		var s := 1 if step > 0.0 else -1
		r[2] += 1
		if int(r[1]) == -s: r[3] += 1
		r[1] = s
	else:
		r[1] = 0
	r[0] = e


## The second-smallest side of the mesh's box is a bar's thickness; a flat plate or a big wall is left out on purpose.
func _width(m: MeshInstance3D, cam: Camera3D) -> void:
	if m.mesh == null or not m.is_visible_in_tree():
		return
	var box := m.global_transform * m.mesh.get_aabb()
	var b := m.mesh.get_aabb().size * m.global_transform.basis.get_scale().abs()
	var sides := [b.x, b.y, b.z]
	sides.sort()
	if sides[2] < 0.0001 or not cam.is_position_in_frustum(box.get_center()):
		return
	var h := float(get_viewport().get_visible_rect().size.y)
	var px := 0.0
	if cam.projection == Camera3D.PROJECTION_ORTHOGONAL:
		px = float(sides[1]) / cam.size * h
	else:
		var d := -(cam.global_transform.affine_inverse() * box.get_center()).z
		if d <= cam.near:
			return
		px = float(sides[1]) / (2.0 * d * tan(deg_to_rad(cam.fov) * 0.5)) * h
	if px < THIN_PX:
		var p := str(m.get_path())
		if not _thin.has(p) or px < float(_thin[p][0]):
			_thin[p] = [px, _frames]


func _static(root: Node, cam: Camera3D) -> void:
	var vp := get_viewport()
	_notes.append("settings: taa=%s scale=%.2f msaa=%d" % [vp.use_taa, vp.scaling_3d_scale, vp.msaa_3d])
	if not vp.use_taa or vp.scaling_3d_scale < 2.0:
		_notes.append("SETTINGS  turn on TAA and set 3D scale to 2.0 (scripts/settings.py --write, or guard=apply), then record with --blur 8")
	if cam.projection == Camera3D.PROJECTION_ORTHOGONAL:
		for n in root.find_children("*", "DirectionalLight3D", true, false):
			var sun := n as DirectionalLight3D
			if sun.shadow_enabled and sun.directional_shadow_mode == DirectionalLight3D.SHADOW_ORTHOGONAL:
				_notes.append("SHADOW    %s: one orthogonal shadow map under an orthographic camera; if the camera zooms, try a far spot light (references/shadows.md)" % sun.get_path())
	var labels := 0
	for n in root.find_children("*", "Label3D", true, false):
		var f := (n as Label3D).font
		if f == null or ("generate_mipmaps" in f and not f.get("generate_mipmaps")):
			labels += 1
	if labels > 0:
		_notes.append("TEXT      %d Label3D without font mipmaps: small text sparkles; set generate_mipmaps on the font" % labels)
	var metal := {}
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var m := n as MeshInstance3D
		if m.mesh == null: continue
		for i in m.mesh.get_surface_count():
			var mat := m.get_active_material(i)
			if mat is BaseMaterial3D and (mat as BaseMaterial3D).metallic >= 0.99 and (mat as BaseMaterial3D).metallic_texture == null:
				metal[mat] = true
	if metal.size() > 0:
		_notes.append("METAL     %d materials are fully metallic with no texture: right for metal, wrong for plants, cloth or wood (some kits import that way)" % metal.size())


func _exit_tree() -> void:
	if _reported: return
	_reported = true
	print("FLICKER report over %d frames" % _frames)
	for s in _notes: print("FLICKER ", s)
	for l in _lights:
		var r: Array = _lights[l]
		if int(r[3]) >= 3:
			print("FLICKER LIGHT     %s: energy jumped on %d frames and reversed on %d; keep it steady or change it smoothly" % [r[4], r[2], r[3]])
	var paths := _thin.keys()
	paths.sort_custom(func(a, b): return float(_thin[a][0]) < float(_thin[b][0]))
	for p in paths.slice(0, 12):
		print("FLICKER THIN      %s: %.1f px wide at frame %d; make it thicker, move closer or hide it at that distance" % [p, _thin[p][0], _thin[p][1]])
	if paths.size() > 12: print("FLICKER THIN      and %d more" % (paths.size() - 12))
