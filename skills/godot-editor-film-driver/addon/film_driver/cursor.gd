@tool
extends Control
# A drawn mouse pointer (the real one is not in captured frames).
var pressed := false
func _draw() -> void:
	var s := 2.0
	var pts := PackedVector2Array([Vector2(0, 0), Vector2(0, 17), Vector2(4.2, 13.2), Vector2(7, 19.5), Vector2(9.6, 18.4), Vector2(6.9, 12.2), Vector2(12.2, 12.2)])
	for i in pts.size():
		pts[i] *= s
	if pressed:
		draw_circle(Vector2.ZERO, 22.0, Color(1, 0.84, 0.04, 0.45))
	draw_colored_polygon(pts, Color.WHITE)
	var line := pts.duplicate()
	line.append(pts[0])
	draw_polyline(line, Color.BLACK, 2.0, true)
