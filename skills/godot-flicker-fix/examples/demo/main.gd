extends Node3D
## Demo scene. Arguments after "--": fire=random|smooth|steady  bars=thin|thick  move=slow|fast  shadow=on|off  reach=<metres>  taa=1 scale=2 msaa=1
## Everything moves by time, not by frame count, so it can be recorded at 240 fps and blended.
const SECONDS := 4.0
var args := {"fire": "steady", "bars": "thick", "move": "slow", "shadow": "on", "reach": "100", "taa": "", "scale": "", "msaa": ""}
var cam := Camera3D.new()
var fire := OmniLight3D.new()
var rng := RandomNumberGenerator.new()
var noise := FastNoiseLite.new()
var t := 0.0


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.split("=", true, 1)
		if kv.size() == 2: args[kv[0]] = kv[1]
	if args["taa"] != "": get_viewport().use_taa = args["taa"] == "1"
	if args["scale"] != "": get_viewport().scaling_3d_scale = float(args["scale"])
	if args["msaa"] != "": get_viewport().msaa_3d = int(args["msaa"]) as Viewport.MSAA
	rng.seed = 1
	noise.seed = 1; noise.frequency = 1.0
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR; env.background_color = Color("#07131e")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.ambient_light_color = Color("#9fb4c8"); env.ambient_light_energy = 0.4
	var we := WorldEnvironment.new(); we.environment = env; add_child(we)
	var sun := DirectionalLight3D.new(); sun.rotation_degrees = Vector3(-50, 40, 0); sun.shadow_enabled = args["shadow"] == "on"; sun.directional_shadow_max_distance = float(args["reach"]); add_child(sun)
	fire.position = Vector3(3.2, 0.8, 2.4); fire.omni_range = 4.0; fire.light_color = Color(1.0, 0.55, 0.2); fire.light_energy = 1.4; add_child(fire)
	_box("Ground", Vector3(14, 0.2, 14), Vector3(0, -0.1, 0), Color("#35543c"))
	_box("House", Vector3(4, 2, 3), Vector3(-2, 1, 0), Color("#e8dcc0"))
	var roof := Node3D.new(); roof.name = "Roof"; roof.position = Vector3(-2, 2.0, 1.9); roof.rotation_degrees.x = 35.0; add_child(roof)
	for row in 26:
		for col in 40:
			_box("Tile", Vector3(0.1, 0.05, 0.1), Vector3(-2.2 + col * 0.113, 0.03 * (row % 2), -row * 0.1), Color("#c8553d") if (row + col) % 2 == 0 else Color("#e07a5f"), roof)
	var thin: bool = args["bars"] == "thin"
	var r := 0.024 if thin else 0.06
	for i in (15 if thin else 7):
		_box("Bar%d" % i, Vector3(r, 1.6, r), Vector3(1.6 + i * (0.12 if thin else 0.26), 0.8, -1.0), Color("#f4f7f8"))
	cam.fov = 35.0; add_child(cam); cam.current = true; _place(0.0)


func _box(n: String, size: Vector3, at: Vector3, c: Color, parent: Node3D = self) -> void:
	var m := MeshInstance3D.new(); var b := BoxMesh.new(); b.size = size; m.mesh = b; m.name = n; m.position = at
	var mat := StandardMaterial3D.new(); mat.albedo_color = c; mat.roughness = 0.9; m.material_override = mat; parent.add_child(m)


func _place(k: float) -> void:
	var a := deg_to_rad(20.0 + (60.0 * smoothstep(0.0, 1.0, k) if args["move"] == "fast" else 5.0 * k))
	var r := lerpf(9.0, 18.0, smoothstep(0.0, 1.0, k)) if args["move"] == "fast" else lerpf(15.0, 14.0, k)
	cam.position = Vector3(sin(a) * r, r * 0.45, cos(a) * r); cam.look_at(Vector3(0, 1.2, 0))


func _process(delta: float) -> void:
	t += delta
	_place(clampf(t / SECONDS, 0.0, 1.0))
	match args["fire"]:
		"random": fire.light_energy = 1.4 + rng.randf_range(-0.9, 0.9)
		"smooth": fire.light_energy = 1.4 + 0.4 * noise.get_noise_1d(t)
