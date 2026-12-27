@tool
extends EditorPlugin
# Replays a job (JSON list of steps) as mouse events on the editor window and saves every frame.
# Start the editor with FILM_JOB=<abs path to job.json> FILM_OUT=<abs dir>.

var root: Window
var cur := Vector2(700, 500)
var mask := 0
var frame := 0
var out_dir := ""
var cursor: Control
var cyclops: Node

func _enter_tree() -> void:
	if OS.get_environment("FILM_JOB") == "":
		return
	_run.call_deferred()

func log_(s: String) -> void:
	print("[driver] ", s)

func _run() -> void:
	root = get_tree().root
	out_dir = OS.get_environment("FILM_OUT")
	DirAccess.make_dir_recursive_absolute(out_dir)
	OS.low_processor_usage_mode = false
	await get_tree().create_timer(4.0).timeout
	var tries := 0
	while EditorInterface.get_edited_scene_root() == null and tries < 120:
		await get_tree().create_timer(0.5).timeout
		tries += 1
	await get_tree().create_timer(2.0).timeout
	log_("scene root: %s after %d tries" % [EditorInterface.get_edited_scene_root(), tries])
	for n in get_parent().get_children():
		var sc = n.get_script()
		if sc and str(sc.resource_path).ends_with("cyclops_level_builder.gd"):
			cyclops = n
	log_("cyclops plugin: %s  window px: %s" % [cyclops, root.size])
	cursor = load("res://addons/film_driver/cursor.gd").new()
	cursor.mouse_filter = Control.MOUSE_FILTER_IGNORE
	cursor.z_index = 4000
	cursor.top_level = true
	EditorInterface.get_base_control().add_child(cursor)
	var steps: Array = JSON.parse_string(FileAccess.get_file_as_string(OS.get_environment("FILM_JOB")))
	for st in steps:
		await _step(st)
	log_("done, frames: %d" % frame)
	get_tree().quit()

func _world_to_screen(w: Vector3) -> Vector2:
	var vp := EditorInterface.get_editor_viewport_3d(0)
	var cam := vp.get_camera_3d()
	var cont: Control = vp.get_parent()
	var r := cont.get_global_rect()
	return r.position + cam.unproject_position(w) * (r.size / Vector2(vp.size))

func _motion(p: Vector2) -> void:
	# Godot ignores hover motion unless the OS pointer is inside the window; tell the window it is.
	root.notification(Node.NOTIFICATION_VP_MOUSE_ENTER)
	var ev := InputEventMouseMotion.new()
	ev.position = p
	ev.global_position = p
	ev.relative = p - cur
	ev.button_mask = mask
	cur = p
	root.push_input(ev)

func _button(pressed: bool) -> void:
	mask = MOUSE_BUTTON_MASK_LEFT if pressed else 0
	var ev := InputEventMouseButton.new()
	ev.button_index = MOUSE_BUTTON_LEFT
	ev.pressed = pressed
	ev.position = cur
	ev.global_position = cur
	ev.button_mask = mask
	root.push_input(ev)
	cursor.pressed = pressed

func _shot() -> void:
	cursor.position = cur
	cursor.queue_redraw()
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	if OS.get_environment("FILM_NOSAVE") == "":
		img.save_jpg("%s/%05d.jpg" % [out_dir, frame], 0.93)
	frame += 1

func _step(st: Dictionary) -> void:
	var op: String = st.get("op", "")
	match op:
		"select":
			var node := EditorInterface.get_edited_scene_root().get_node(st["node"])
			EditorInterface.get_selection().clear()
			EditorInterface.get_selection().add_node(node)
			await _shot()
		"tool":
			var t = cyclops.get_tool_by_id(st["id"])
			log_("tool %s -> %s" % [st["id"], t])
			cyclops.switch_to_tool(t)
			await _shot()
		"buttons":
			for b in EditorInterface.get_base_control().find_children("*", "Button", true, false):
				if b.is_visible_in_tree() and b.tooltip_text != "" and b.get_global_rect().position.y < 320:
					log_("button '%s' %s" % [b.tooltip_text.replace("\n", " / "), b.get_global_rect()])
		"view":
			var vp := EditorInterface.get_editor_viewport_3d(0)
			log_("viewport rect %s  size %s  cam %s" % [(vp.get_parent() as Control).get_global_rect(), vp.size, vp.get_camera_3d().global_transform])
		"move", "move_world":
			var to: Vector2
			if op == "move":
				to = Vector2(st["to"][0], st["to"][1])
			else:
				to = _world_to_screen(Vector3(st["to"][0], st["to"][1], st["to"][2]))
			var from := cur
			var n: int = st.get("frames", 20)
			for i in n:
				var k := float(i + 1) / n
				k = k * k * (3.0 - 2.0 * k)
				_motion(from.lerp(to, k))
				await _shot()
		"click_button":
			var hit: Control = null
			for b in EditorInterface.get_base_control().find_children("*", "Button", true, false):
				if b.is_visible_in_tree() and b.tooltip_text.begins_with(st["tip"]):
					hit = b
					break
			log_("click_button %s -> %s" % [st["tip"], hit])
			if hit:
				await _step({"op": "move", "to": [hit.get_global_rect().get_center().x, hit.get_global_rect().get_center().y], "frames": st.get("frames", 18)})
				# A hover tooltip can swallow a synthetic click, so the button's own pressed signal is fired
				# (the plugin's handler runs as it does on a real click); the pointer shows the press.
				cursor.pressed = true
				await _shot()
				hit.pressed.emit()
				await _shot()
				await _shot()
				cursor.pressed = false
				await _step({"op": "wait", "frames": 6})
		"set":
			cyclops.set(st["name"], st["value"])
			log_("plugin %s = %s" % [st["name"], cyclops.get(st["name"])])
		"delete_block":
			# What a person does with a click and the Delete key: the block under the point is removed.
			var pt := Vector3(st["at"][0], st["at"][1], st["at"][2])
			for c in EditorInterface.get_edited_scene_root().get_children():
				if c.get("mesh_vector_data") == null or c.get("control_mesh") == null: continue
				var bb: AABB = c.global_transform * c.control_mesh.bounds
				if bb.grow(0.01).has_point(pt):
					log_("delete %s %s" % [c.name, bb])
					EditorInterface.get_selection().clear()
					EditorInterface.get_selection().add_node(c)
					for i in int(st.get("frames", 10)): await _shot()
					EditorInterface.get_selection().clear()
					if st.has("then_select"): EditorInterface.get_selection().add_node(EditorInterface.get_edited_scene_root().get_node(st["then_select"]))
					c.get_parent().remove_child(c)
					c.queue_free()
					break
			await _shot()
		"tool_setting":
			cyclops.active_tool.settings.set(st["name"], st["value"])
			log_("tool setting %s = %s" % [st["name"], cyclops.active_tool.settings.get(st["name"])])
		"brush_material":
			# The Material Brush paints with the material chosen in the Materials dock; here it is set directly.
			var bt = cyclops.active_tool
			bt.settings.material_path = NodePath(st["path"])
			bt.settings.individual_faces = st.get("faces", false)
			log_("brush material %s faces %s" % [bt.settings.material_path, bt.settings.individual_faces])
		"blocks":
			for c in get_tree().edited_scene_root.get_children():
				if c.get("mesh_vector_data") != null:
					var mats = c.materials.map(func(m): return m.resource_path.get_file() if m else "-")
					log_("  block %s pos %s aabb %s mats %s" % [c.name, c.position, c.get("control_mesh").bounds if c.get("control_mesh") else "?", mats])
		"save":
			log_("save scene: %s" % EditorInterface.save_scene())
			await _shot()
		"key":
			var kev := InputEventKey.new()
			kev.keycode = OS.find_keycode_from_string(st["key"])
			kev.physical_keycode = kev.keycode
			kev.shift_pressed = st.get("shift", false)
			kev.ctrl_pressed = st.get("ctrl", false)
			kev.alt_pressed = st.get("alt", false)
			kev.pressed = true
			# Keys reach a tool only while the 3D view has keyboard focus, which synthetic clicks do not give it,
			# so the key goes to the plugin's own 3D input handler.
			var kcam := EditorInterface.get_editor_viewport_3d(0).get_camera_3d()
			log_("key %s handled %s" % [st["key"], cyclops._forward_3d_gui_input(kcam, kev)])
			await _shot()
			var kup := kev.duplicate()
			kup.pressed = false
			cyclops._forward_3d_gui_input(kcam, kup)
			await _shot()
		"wheel":
			for i in int(st.get("steps", 1)):
				for pr in [true, false]:
					var wev := InputEventMouseButton.new()
					wev.button_index = MOUSE_BUTTON_WHEEL_UP if st.get("up", true) else MOUSE_BUTTON_WHEEL_DOWN
					wev.pressed = pr
					wev.factor = 1.0
					wev.position = cur
					wev.global_position = cur
					wev.ctrl_pressed = st.get("ctrl", false)
					wev.shift_pressed = st.get("shift", false)
					root.push_input(wev)
				await _shot()
				await _shot()
		"state":
			var t = cyclops.active_tool
			var cam := EditorInterface.get_editor_viewport_3d(0).get_camera_3d()
			log_("  cam origin %s  forward %s" % [cam.global_position, -cam.global_transform.basis.z])
			log_("state: tool %s tool_state %s  children %d  cur %s  sel %s" % [t._get_tool_id() if t else "none", t.get("tool_state") if t else "-", EditorInterface.get_edited_scene_root().get_child_count(), cur, EditorInterface.get_selection().get_selected_nodes()])
		"down":
			_button(true)
			await _shot()
		"up":
			_button(false)
			await _shot()
		"wait":
			for i in int(st.get("frames", 10)):
				_motion(cur)
				await _shot()
