extends Control
## The scanner pair crosses the ship's plane once. The same positions drive
## the collision test, the patrol craft, the gap markers and the red beams.
signal finished(escaped: bool)

const Keys := preload("res://scripts/pilot_bindings.gd")
const Console := preload("res://scripts/flight_console_theme.gd")
const SKY := preload("res://shaders/chart_sky.gdshader")
const PLANET := preload("res://shaders/chart_planet.gdshader")
const SIZE := Vector2(1440, 810)
const CORRIDOR := Rect2(207, 100, 1026, 602)
const SWEEPS := 6
const LIMITS := Rect2(0.055, 0.48, 0.89, 0.41)
const AQUA := Color("#79f4dc")
const SKY_BLUE := Color("#8dcfff")
const DANGER := Color("#ff705f")
const WHITE := Color("#e5f4fd")
const MUTED := Color("#a3becf")
const INK := Color("#050e19")
const GOLD := Color("#ffbe75")

var ship := "rook"
var reduced_effects := false
var travel := 0.0
var position_uv := Vector2(0.5, 0.77)
var velocity := Vector2.ZERO
var destination := Vector2.INF
var started := false
var resolved := false
var results: Array[bool] = []
var _centers := PackedFloat32Array()
var _phases := PackedFloat32Array()
var _feedback := 0.0
var _emitted := false
var _touch := -1
var _scale := 1.0
var _canvas_origin := Vector2.ZERO
var _face := Console.typeface(0.46)
var _sky := ShaderMaterial.new()
var _scene := SubViewport.new()
var _camera := Camera3D.new()
var _ship: Node3D
var _engines: Node3D
var _patrol: Array[Node3D] = []
var _hud := Control.new()

func setup(seed_value: int) -> void:
	name = "CustomsRun"
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_STOP
	# Keep activation and navigation keys away from the inspection choices
	# beneath this overlay, even when those keys also bind a thruster.
	focus_mode = FOCUS_ALL
	grab_focus()
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var left := rng.randf() < 0.5
	for i in SWEEPS:
		var side := rng.randf_range(0.19, 0.30)
		_centers.append(side if left else 1.0 - side)
		_phases.append(rng.randf_range(0, TAU))
		left = not left
	_build_view(rng.randf_range(0.0, TAU))
	resized.connect(_resize)
	_resize()
	_update_view()

func line_y(index: int) -> float:
	return 0.15 + travel * 0.36 - index * 0.74

func gap_center(index: int, at_time: float = travel) -> float:
	return _centers[index] + (0.022 + index * 0.011) * sin(_phases[index] + at_time * 1.65)

func half_gap(index: int) -> float:
	return 0.146 - index * 0.007

func _process(delta: float) -> void:
	var stick := Input.get_vector("strafe_left", "strafe_right", "strafe_up", "strafe_down")
	advance(minf(delta, 0.1), stick)
	if not _emitted:
		_update_view()

func advance(delta: float, stick: Vector2) -> void:
	if _emitted:
		return
	if resolved:
		_feedback -= delta
		if _feedback <= 0:
			_finish(true)
		return
	if not stick.is_zero_approx():
		started = true
		destination = Vector2.INF
	if not started:
		return
	# Limit integration steps so a slow frame cannot skip a narrow crossing.
	while delta > 0 and not resolved:
		var step := minf(delta, 1.0 / 120)
		delta -= step
		_feedback = maxf(0, _feedback - step)
		var input := stick
		if destination.is_finite():
			input = ((destination - position_uv) * 8.0).limit_length()
		var index := results.size()
		var before := position_uv
		var distance := before.y - line_y(index)
		var speed := Vector2(0.73, 0.51)
		velocity = velocity.move_toward(input * speed, 4.5 * step)
		var next := position_uv + velocity * step
		position_uv = next.clamp(LIMITS.position, LIMITS.end)
		if next.x != position_uv.x:
			velocity.x = 0
		if next.y != position_uv.y:
			velocity.y = 0
		travel += step
		var overshoot := line_y(index) - position_uv.y
		if overshoot >= 0:
			# Test both the moving posts and transponder at the instant they
			# cross, so a near miss at the edge never depends on a later pose.
			var fraction := clampf(distance / maxf(0.000001, distance + overshoot), 0.0, 1.0)
			var crossing := before.lerp(position_uv, fraction)
			var impact := travel - step * (1.0 - fraction)
			var clear := absf(gap_center(index, impact) - crossing.x) <= half_gap(index)
			results.append(clear)
			if not clear:
				# A hit is a checkpoint. Hand off to custody before another
				# frame can be processed or another input can reach the ship.
				travel = impact
				position_uv = crossing
				velocity = Vector2.ZERO
				SynthAudio.play_ui(get_tree(), "hazard_alert")
				_finish(false)
				return
			resolved = results.size() == SWEEPS
			_feedback = 1.15 if resolved else 0.68
			SynthAudio.play_ui(get_tree(), "tracking_jam" if resolved else "patrol_gate")

func _finish(escaped: bool) -> void:
	resolved = true
	_emitted = true
	set_process(false)
	finished.emit(escaped)

func show_lock() -> void:
	# By this point the arrest has committed. Hold the exact intersection
	# for a beat so the pilot sees which beam caught the transponder.
	destination = Vector2.INF
	_update_view()
	var veil := ColorRect.new()
	veil.color = Color("#04091000")
	_cover(veil)
	var fade := create_tween()
	fade.tween_interval(0.55)
	fade.tween_property(veil, "color:a", 1.0, 0.22)
	await fade.finished

func _gui_input(event: InputEvent) -> void:
	if event is InputEventKey or event is InputEventJoypadButton:
		accept_event()
		return
	if resolved:
		return
	if event is InputEventScreenTouch:
		if not event.pressed:
			if _touch == event.index:
				_touch = -1
			return
		if _touch >= 0:
			return
		_touch = event.index
	elif event is InputEventScreenDrag:
		if event.index != _touch:
			return
	elif event is InputEventMouseButton:
		if _touch >= 0 or event.button_index != MOUSE_BUTTON_LEFT or not event.pressed:
			return
	elif event is InputEventMouseMotion:
		if _touch >= 0 or not (event.button_mask & MOUSE_BUTTON_MASK_LEFT):
			return
	else:
		return
	var local: Vector2 = (event.position - _canvas_origin) / _scale
	destination = ((local - CORRIDOR.position) / CORRIDOR.size).clamp(LIMITS.position, LIMITS.end)
	started = true
	accept_event()

func _cover(node: Control) -> void:
	add_child(node)
	node.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	node.mouse_filter = MOUSE_FILTER_IGNORE

func _build_view(phase: float) -> void:
	_sky.shader = SKY
	var sky := ColorRect.new()
	sky.material = _sky
	_cover(sky)
	_scene.own_world_3d = true
	_scene.transparent_bg = true
	_scene.gui_disable_input = true
	_scene.msaa_3d = Viewport.MSAA_2X if not reduced_effects else Viewport.MSAA_DISABLED
	add_child(_scene)
	_camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	_camera.position.z = 240
	_camera.far = 2400
	_scene.add_child(_camera)
	_camera.make_current()
	var world := MeshInstance3D.new()
	var material := ShaderMaterial.new()
	material.shader = PLANET
	material.set_shader_parameter("ocean", Color("#14476d"))
	material.set_shader_parameter("land", Color("#5297aa"))
	material.set_shader_parameter("phase", phase)
	material.set_shader_parameter("clouds", 0.72)
	var globe := SphereMesh.new()
	globe.radius = 548
	globe.height = 1096
	globe.radial_segments = 96
	globe.rings = 48
	globe.material = material
	world.mesh = globe
	world.position = Vector3(-982, -436, -948)
	_scene.add_child(world)
	_ship = _model(ship, 110)
	var hull := _ship.get_child(0)
	var depth: float = hull.get_child(0).get_aabb().size.z
	var ports: Array[Vector3] = []
	ports.assign(FleetArt.engine_ports(ship))
	_engines = StationHangar.create_mach_plume_cluster(ports, Vector3.BACK, depth * 0.74, FleetArt.engine_radii(ship)[0] * 2.2)
	hull.add_child(_engines)
	# Pairs recycle behind the lower edge before the next patrol appears.
	for i in 4:
		_patrol.append(_model("strike", 124))
	var display := TextureRect.new()
	display.texture = _scene.get_texture()
	display.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_cover(display)
	_cover(_hud)
	_hud.draw.connect(_draw_overlay)

func _model(id: String, span: float) -> Node3D:
	var frame := Node3D.new()
	var hull := FleetArt.model(id)
	var bounds: AABB = hull.get_child(0).get_aabb()
	var ratio := span / maxf(bounds.size.x, bounds.size.z * 0.76)
	hull.scale = Vector3.ONE * ratio
	hull.position = -bounds.get_center() * ratio
	frame.add_child(hull)
	_scene.add_child(frame)
	return frame

func _resize() -> void:
	if size.x <= 1 or size.y <= 1:
		return
	_scale = minf(size.x / SIZE.x, size.y / SIZE.y)
	_canvas_origin = (size - SIZE * _scale) * 0.5
	_scene.size = Vector2i(size * minf(1.0, 1600.0 / size.x))
	_camera.size = size.y / _scale
	_hud.queue_redraw()

func _point(uv: Vector2) -> Vector2:
	return CORRIDOR.position + CORRIDOR.size * uv

func _project(p: Vector2) -> Vector3:
	return Vector3(p.x - SIZE.x * 0.5, SIZE.y * 0.5 - p.y, 0)

func _update_view() -> void:
	var bank := 0.0 if reduced_effects else velocity.x * 0.56
	_ship.position = _project(_point(position_uv))
	_ship.basis = Basis(Vector3.FORWARD, bank * 0.55) * Basis(Vector3.RIGHT, 1.02 - velocity.y * 0.2) * Basis(Vector3.FORWARD, bank)
	StationHangar.set_exhaust(_engines, 0.85 - velocity.y * 0.46, travel)
	for craft in _patrol:
		craft.hide()
	for i in SWEEPS:
		var y := line_y(i)
		if y < -0.21 or y > 1.22:
			continue
		for index in 2:
			var side := -1 if index == 0 else 1
			var cop := _patrol[(i % 2) * 2 + index]
			cop.show()
			cop.position = _project(_sentry(side, y))
			cop.basis = Basis(Vector3.BACK, PI - side * 0.34) * Basis(Vector3.RIGHT, 1.16)
	if not reduced_effects:
		_sky.set_shader_parameter("bearing", Vector2(position_uv.x * 0.13, -travel * 0.115))
	_hud.queue_redraw()

func _sentry(side: int, y: float) -> Vector2:
	# The emitters sit seven pixels below each patrol craft's centre.
	return Vector2(SIZE.x * 0.5 + side * (CORRIDOR.size.x * 0.5 + 62), CORRIDOR.position.y + y * CORRIDOR.size.y - 7)

func _draw_overlay() -> void:
	_hud.draw_set_transform(_canvas_origin, 0, Vector2.ONE * _scale)
	var top := CORRIDOR.position.y
	for side: int in [-1, 1]:
		var x := CORRIDOR.position.x if side == -1 else CORRIDOR.end.x
		_line(Vector2(x, top), Vector2(x, CORRIDOR.end.y), Color(SKY_BLUE, 0.35))
		for j in 19:
			var y := top + fposmod(j * 34.0 + travel * 131, CORRIDOR.size.y)
			_line(Vector2(x, y), Vector2(x + side * (16 if j % 3 == 0 else 6), y), Color(SKY_BLUE, 0.65))
	if not reduced_effects:
		for i in 65:
			var y := fposmod(63.1 * i + travel * (148 + i % 6 * 32), SIZE.y)
			var p := Vector2(fposmod(i * 341.7, SIZE.x), y)
			_line(p, p + Vector2.DOWN * (2 + i % 5), Color(SKY_BLUE, 0.45))
	for i in SWEEPS:
		if line_y(i) >= -0.12 and line_y(i) <= 1.13:
			_scan(i)
	_reticle()
	_instruments()

func _line(a: Vector2, b: Vector2, ink: Color, width := 1.5) -> void:
	_hud.draw_line(a, b, ink, width, true)

func _label(at: Vector2, value: String, color: Color, px: int, centered := false) -> void:
	_hud.draw_set_transform(_canvas_origin)
	var font_size := roundi(px * _scale)
	var width := _face.get_string_size(value, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x if centered else 0.0
	_hud.draw_string(_face, (at * _scale - Vector2(width * 0.5, 0)).round(), value, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, color)
	_hud.draw_set_transform(_canvas_origin, 0, Vector2.ONE * _scale)

func _scan(i: int) -> void:
	var y := line_y(i)
	var center := _point(Vector2(gap_center(i), y))
	var extent := half_gap(i) * CORRIDOR.size.x
	var live := i >= results.size() or not results[i]
	var danger := DANGER if live else Color(DANGER, 0.27)
	var clear := AQUA if live else Color(AQUA, 0.3)
	var step := 1.0 if reduced_effects else 0.86 + 0.14 * cos(travel * 5.0)
	for side: int in [-1, 1]:
		var hull := _sentry(side, y)
		var lamp := hull - Vector2(side * 12.0, -7)
		for d in [-1, 1]:
			var color := DANGER if d == side else SKY_BLUE
			var bulb := lamp + Vector2(d * 17, 0)
			_hud.draw_circle(bulb, 12 * step, Color(color, 0.32), true, -1, true)
			_hud.draw_circle(bulb, 4.6, color, true, -1, true)
			_hud.draw_circle(bulb, 2.3, WHITE, true, -1, true)
		var source := hull - Vector2(side * 29, -7)
		var edge := center + Vector2.RIGHT * side * extent
		var cone := PackedVector2Array([source, edge + Vector2.UP * 35, edge + Vector2.DOWN * 35])
		_hud.draw_colored_polygon(cone, Color(danger, danger.a * 0.14))
		for k in [-1, 1]:
			_line(source, edge + Vector2.DOWN * k * 35, Color(danger, danger.a * 0.63))
			_line(edge + Vector2.DOWN * k * 35, edge + Vector2(-side * 21, k * 35), clear, 3)
		_line(source, edge, Color(danger, danger.a * 0.13), 16 * step)
		_line(source, edge, danger, 4)
		_line(source, edge, Color(WHITE, danger.a * 0.9), 1.6)
		_line(edge + Vector2.UP * 35, edge + Vector2.DOWN * 35, clear, 3)
		for k in 2:
			var point := edge - Vector2.RIGHT * side * (21 + k * 13)
			for d in [-1, 1]:
				_line(point, point + Vector2(9 * side, 11 * d), clear, 3)
		if live:
			for k in 5:
				var t := fposmod(k * 0.2 + travel * 0.45, 1.0)
				var node := edge + Vector2.DOWN * 50 * t
				_line(node, node + Vector2.DOWN * 5, Color(clear, 0.64 - t * 0.6), 2)
	if not started:
		_label(center + Vector2.DOWN * 7, "GAP", AQUA, 18, true)

func _reticle() -> void:
	var center := _point(position_uv)
	if results.has(false):
		_hud.draw_circle(center, 11, Color(DANGER, 0.5), true, -1, true)
		_hud.draw_circle(center, 5, WHITE, true, -1, true)
		for i in 4:
			_hud.draw_arc(center, 66, PI * 0.5 * i - 0.48, PI * 0.5 * i + 0.48, 24, DANGER, 4, true)
		return
	# The transponder, not the span of the wings, has to clear both posts.
	_hud.draw_circle(center, 6, INK, true, -1, true)
	_hud.draw_circle(center, 3.5, AQUA, true, -1, true)
	if destination.is_finite():
		var p := _point(destination)
		if p.distance_to(center) > 78:
			_hud.draw_arc(p, 15, 0, TAU, 32, Color(SKY_BLUE, 0.8), 2, true)
			_line(p + p.direction_to(center) * 18, center + center.direction_to(p) * 66, Color(SKY_BLUE, 0.45))
	for side: int in [-1, 1]:
		var p := center + Vector2.RIGHT * 59 * side
		_line(p, p + Vector2.RIGHT * 15 * side, AQUA, 2.2)
		for d in [-1, 1]:
			_line(p + Vector2(8 * side, d * 16), p + Vector2(8 * side, d * 7), AQUA, 2)
	if _feedback > 0 and not resolved:
		var box := Rect2(center - Vector2(63, 84), Vector2(126, 29))
		_hud.draw_rect(box, Color(INK, 0.95))
		_label(box.position + Vector2(63, 21), "CLEAR", AQUA, 17, true)
		if not reduced_effects:
			_hud.draw_arc(center, 65 + (0.68 - _feedback) * 58, -PI * 0.25, PI * 1.25, 72, Color(AQUA, _feedback), 2.0, true)

func _instruments() -> void:
	var margin := _canvas_origin / _scale
	_hud.draw_rect(Rect2(-margin, Vector2(SIZE.x + 2 * margin.x, 88 + margin.y)), Color(INK, 0.94))
	_hud.draw_rect(Rect2(-margin.x, 719, SIZE.x + 2 * margin.x, 91 + margin.y), Color(INK, 0.95))
	for y in [88, 719]:
		_line(Vector2(0, y), Vector2(SIZE.x, y), Color(SKY_BLUE, 0.35))
	_label(Vector2(44, 32), "CUSTOMS PATROL", GOLD, 16)
	_label(Vector2(43, 66), "Silent approach", WHITE, 29)
	_label(Vector2(720, 34), "SCAN SWEEPS", MUTED, 16, true)
	for i in SWEEPS:
		var c := Vector2(570 + 60 * i, 58)
		var tint := SKY_BLUE if i == results.size() else Color("#486780")
		if i < results.size():
			tint = AQUA if results[i] else DANGER
		var current := not resolved and i == results.size()
		_hud.draw_rect(Rect2(c - Vector2(25, 4), Vector2(50, 8)), tint, not current, 1.5 if current else -1)
	_label(Vector2(1162, 32), "TRANSPONDER", MUTED, 16)
	var caught := results.has(false)
	_label(Vector2(1162, 66), "Detected" if caught else "Undetected", DANGER if caught else AQUA, 26)
	if resolved:
		_label(Vector2(720, 775), "Cargo detected   /   Under arrest" if caught else "Patrol evaded", DANGER if caught else AQUA, 32, true)
	else:
		_label(Vector2(720, 756), "Guide the green dot through all six gaps. One beam hit means arrest.", WHITE, 23, true)
		var steer := "Steer with %s or tap and drag" % Keys.movement_caption()
		_label(Vector2(720, 788), steer if started else steer + " to start", MUTED if started else AQUA, 20, true)
