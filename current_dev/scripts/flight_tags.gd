extends RefCounted

# World-space dispatch labels use the same physical anchor as their service
# hardware. Bound the projected text rather than scaling it with hull size.
const GREEN := Color("#b3f3d4ed")
const AMBER := Color("#ffd09ff2")
const GROUP := &"flight_dispatch_signs"
# Keep target lettering separate from the models, including newly spawned objectives.
const TEXT_LAYER := 20
const TEXT_MASK := 1 << (TEXT_LAYER - 1)

class Sign extends Label3D:
	var bounds := Rect2()

static func make(text: String, tint := GREEN) -> Label3D:
	var label := Sign.new()
	label.layers = TEXT_MASK
	label.add_to_group(GROUP)
	label.text = text
	label.font = ThemeDB.fallback_font
	label.font_size = 52
	label.outline_size = 10
	label.outline_modulate = Color("#031018e2")
	label.modulate = tint
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.pixel_size = 0.024
	return label

# Reuse the text measurement made during placement. Normal flight without
# a service tag needs neither a scene traversal nor a new text measurement.
static func reserve(viewport: Viewport, blocked: Array[Rect2], origin: Vector2, scale: float) -> void:
	var tree := viewport.get_tree()
	if not tree.has_group(GROUP):
		return
	for sign: Sign in tree.get_nodes_in_group(GROUP):
		if sign.is_visible_in_tree() and sign.get_viewport() == viewport and sign.bounds.has_area():
			blocked.append(Rect2((sign.bounds.position - origin) / scale, sign.bounds.size / scale))

static func place(label: Sign, anchor: Vector3, ahead: float, occupied := Rect2(), beside := false) -> Rect2:
	label.bounds = Rect2()
	label.position = anchor
	label.visible = ahead > 4.5
	if not label.visible:
		return Rect2()
	var camera := label.get_viewport().get_camera_3d()
	if camera == null:
		label.pixel_size = clampf(0.00041 * ahead, 0.0001, 0.097)
		return Rect2()
	var world := label.global_position
	var depth := -camera.to_local(world).z
	if depth <= 0.12:
		label.hide()
		return Rect2()
	var point := camera.unproject_position(world)
	var viewport := camera.get_viewport().get_visible_rect().size
	var mpp := camera.project_position(point + Vector2.RIGHT, depth).distance_to(world)
	var glyphs := label.font.get_string_size(label.text, HORIZONTAL_ALIGNMENT_LEFT, -1, label.font_size)
	var box := glyphs + Vector2.ONE * label.outline_size * 2.0
	var size := minf(0.405, viewport.x * 0.189 / maxf(box.x, 1.0))
	label.pixel_size = clampf(size * mpp, 0.0001, 0.105)
	box *= label.pixel_size / maxf(mpp, 0.0001)
	var focus := viewport * 0.5
	var center := point - Vector2(0, box.y * 0.5 + 3.0)
	if absf(center.x - focus.x) < 43.0 + box.x * 0.5:
		center.y = minf(center.y, focus.y - 43.0 - box.y * 0.5)
	# Long-range objectives often project on the same few pixels. Keep
	# both labels anchored horizontally and separate their baselines.
	if occupied.has_area() and occupied.grow(5.0).intersects(Rect2(center - box * 0.5, box)):
		var left := occupied.position.x - box.x * 0.5 - 8.0
		var right := occupied.end.x + box.x * 0.5 + 8.0
		if beside and center.x < occupied.get_center().x and left > box.x * 0.5 + 12.0:
			center.x = left
		elif beside and center.x > occupied.get_center().x and right < viewport.x - box.x * 0.5 - 12.0:
			center.x = right
		else:
			center.y = occupied.position.y - box.y * 0.5 - 6.0
	center.x = clampf(center.x, 12.0 + box.x * 0.5, viewport.x - 12.0 - box.x * 0.5)
	var bounds := Rect2(center - box * 0.5, box)
	if not Rect2(Vector2.ZERO, viewport).has_point(point) or center.y < box.y * 0.5 + 8.0:
		label.hide()
		return Rect2()
	label.global_position = camera.project_position(center, depth)
	label.bounds = bounds
	return bounds

static func guide(camera: Camera3D, at: Vector3, radius: float, hold := true) -> Rect2:
	if camera == null:
		return Rect2()
	var depth := -camera.to_local(at).z
	if depth < 4.0 or depth > 180.0:
		return Rect2()
	var center := camera.unproject_position(at)
	var edge := camera.unproject_position(at + camera.global_basis.x * radius)
	var half := clampf(center.distance_to(edge), 22.0, 134.0) + 11.0
	var rect := Rect2(center - Vector2.ONE * half, Vector2.ONE * half * 2.0)
	return rect.grow_side(SIDE_TOP, 91.0) if hold else rect
