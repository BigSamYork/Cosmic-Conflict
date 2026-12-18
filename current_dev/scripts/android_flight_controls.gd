extends Control

signal aimed(point: Vector2)
signal commanded(action: StringName)

const BUTTONS := {
	&"primary": "FIRE", &"secondary": "ORD", &"countermeasures": "FLARE",
	&"barrel_roll": "ROLL", &"evade": "DASH", &"pause": "PAUSE",
	&"throttle_down": "SLOW", &"throttle_up": "FAST", &"autopilot": "AUTO", &"camera_view": "VIEW",
	&"precision_hold": "LINE", &"systems": "SYS"
}
const SYSTEMS := {
	&"power_balanced": "Balanced", &"shield_surge": "Surge",
	&"power_weapons": "Weapons", &"heat_governor": "Auto burst",
	&"power_shields": "Shields", &"radar_range": "Radar range",
	&"power_engines": "Engines", &"boss_intel": "Boss recon"
}
const INK := Color("#d4e3e7")
const AMBER := Color("#ffcd80")
const RUBBER := Color("#08131cd9")
const BEVEL := 0.063
const ChaseCamera := preload("res://scripts/chase_camera.gd")
# CockpitInstruments._left_mfd reserves rows 85 to 111 around this rule.
const SHIELD_DIVIDER := 98.0 / 224.0
const SIZES := {
	&"secondary": Vector2(0.62, 0.35), &"countermeasures": Vector2(0.76, 0.35),
	&"barrel_roll": Vector2(0.50, 0.27), &"evade": Vector2(0.70, 0.35),
	&"pause": Vector2(0.91, 0.36),
	&"throttle_down": Vector2(0.84, 0.36), &"throttle_up": Vector2(0.84, 0.36),
	&"autopilot": Vector2(0.84, 0.36), &"camera_view": Vector2(0.84, 0.36),
	&"precision_hold": Vector2(0.84, 0.36), &"systems": Vector2(0.84, 0.36)
}
var fingers: Dictionary[int, StringName] = {}
var aim_finger := -1
var stick_finger := -1
var stick := Vector2.ZERO
var systems_open := false
var _flight: FlightState
var _boss_active := false

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visibility_changed.connect(_visibility_changed)
	hide()

func _visibility_changed() -> void:
	fingers.clear()
	systems_open = false
	aim_finger = -1
	stick_finger = -1
	stick = Vector2.ZERO
	queue_redraw()

static func safe_bounds(viewport: Viewport, extent: Vector2) -> Rect2:
	var area := Rect2(Vector2.ZERO, extent)
	if OS.has_feature("android"):
		var safe := viewport.get_screen_transform().affine_inverse() * Rect2(DisplayServer.get_display_safe_area())
		if area.intersects(safe):
			return area.intersection(safe)
	return area

func safe_rect() -> Rect2:
	return safe_bounds(get_viewport(), size)

func unit(area: Rect2) -> float:
	return minf(area.size.x / 16.0, area.size.y / 9.0)

func center(action: StringName, area: Rect2) -> Vector2:
	var u := unit(area)
	var left := Vector2(area.position.x, area.end.y)
	match action:
		&"stick": return left + Vector2(1.55, -1.52) * u
		&"barrel_roll": return left + Vector2(3.42, -0.88) * u
		&"evade": return left + Vector2(3.42, -2.17) * u
		&"throttle_down": return left + Vector2(0.75, -3.23) * u
		&"throttle_up": return left + Vector2(2.02, -3.23) * u
		&"autopilot": return left + Vector2(3.29, -3.43) * u
		&"camera_view": return Vector2(area.end.x - 4.78 * u, area.position.y + 0.68 * u)
		&"primary": return area.end - Vector2(1.17, 1.52) * u
		&"secondary": return area.end - Vector2(2.76, 0.88) * u
		&"countermeasures": return area.end - Vector2(2.76, 2.17) * u
		&"precision_hold": return area.end - Vector2(2.76, 3.43) * u
		&"systems": return area.end - Vector2(1.17, 3.23) * u
		_: return Vector2(area.end.x - 3.5 * u, area.position.y + 0.68 * u)

func radius(action: StringName) -> float:
	match action:
		&"stick": return 1.08
		&"primary": return 0.78
		_: return 0.59

func _glass(panel: String) -> PackedVector2Array:
	return CockpitInstruments.artwork_transform(size) * PackedVector2Array(CockpitInstruments.PANELS[panel].corners)

func _face_size(action: StringName, angled: bool) -> Vector2:
	return Vector2(0.56, 0.22) if angled else SIZES[action]

func _offset_limit(reach: float, half: Vector2, bevel: float) -> float:
	# The far corners are clipped, so the longest radius ends at the bevel.
	return sqrt(reach * reach - pow(half.x - bevel, 2)) - half.y

# Move the key face along the nearest glass normal, keeping its entire rim
# inside the original hit circle. On tighter sills it follows the bevel.
func face_placement(action: StringName, area: Rect2) -> Transform2D:
	var at := center(action, area)
	# The angled faces tuck around the cockpit glass. Chase instruments sit
	# elsewhere, so their thumb keys can use the full horizontal face.
	var chase := is_inside_tree() and get_viewport().get_camera_3d() is ChaseCamera
	if chase or action in [&"pause", &"throttle_up", &"throttle_down", &"autopilot", &"camera_view", &"precision_hold", &"systems"]:
		return Transform2D(0.0, at)
	var u := unit(area)
	var port := action in [&"barrel_roll", &"evade"]
	var glass := _glass("left" if port else "right")
	var clearance := -INF
	var direction := Vector2.ZERO
	for i in glass.size():
		var normal := (glass[(i + 1) % glass.size()] - glass[i]).orthogonal().normalized()
		var distance := (at - glass[i]).dot(normal)
		if distance > clearance:
			clearance = distance
			direction = normal
	var half := _face_size(action, false) * u * 0.5
	var bevel := BEVEL * u * minf(absf(direction.x), absf(direction.y))
	var offset := maxf(0.0, direction.abs().dot(half) - bevel + 0.019 * u - clearance)
	var reach := (radius(action) - 0.016) * u
	if (direction.abs() * offset + half).length() <= reach:
		return Transform2D(0.0, at + direction * offset)
	half = _face_size(action, true) * u * 0.5
	if port and clearance < -0.455 * u:
		# Some cutouts put the entire target inside the port display. Seat
		# the legend on the divider between the shield and hull readouts.
		var across := glass[0].direction_to(glass[1])
		var divider := glass[0].lerp(glass[3], SHIELD_DIVIDER)
		var aligned := divider + across * (at - divider).dot(across)
		var far_corner := half * 0.74 + Vector2.DOWN * aligned.distance_to(at)
		if far_corner.length() <= reach:
			return Transform2D(across.angle(), aligned).scaled_local(Vector2.ONE * 0.74)
	var limit := _offset_limit(reach, half, BEVEL * u)
	var fit := 1.0
	if half.y + 0.019 * u - clearance > limit:
		fit = 0.8
		half *= fit
		limit = _offset_limit(reach, half, BEVEL * u * fit)
	offset = clampf(half.y + 0.019 * u - clearance, 0, limit)
	var angle := wrapf(direction.angle(), 0, PI) - PI * 0.5
	return Transform2D(angle, at + direction * offset).scaled_local(Vector2.ONE * fit)

func _legend(text: String, at: Vector2, pixels: int, ink: Color) -> void:
	var font := ThemeDB.fallback_font
	var baseline := (font.get_ascent(pixels) - font.get_descent(pixels)) * 0.5
	var span := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, pixels).x
	var origin := (at + Vector2(-span * 0.5, baseline)).round()
	draw_string(font, origin + Vector2.DOWN, text, HORIZONTAL_ALIGNMENT_LEFT, -1, pixels, Color.BLACK)
	draw_string(font, origin, text, HORIZONTAL_ALIGNMENT_LEFT, -1, pixels, ink)

func _thumb(thumb: Vector2, u: float) -> void:
	draw_circle(thumb, u * 0.31, Color("#0a141bac"), true, -1, true)
	draw_arc(thumb, u * 0.286, 0, TAU, 40, Color("#82979fda"), u * 0.036, true)
	draw_arc(thumb, u * 0.293, PI * 1.03, PI * 1.75, 16, INK, 0.019 * u, true)
	draw_arc(thumb, u * 0.257, 0, TAU, 40, Color("#091218a6"), 0.019 * u, true)
	for i in 6:
		var grip := thumb + Vector2.from_angle(i * TAU / 6.0) * u * 0.131
		draw_circle(grip + Vector2.DOWN * 0.012 * u, u * 0.035, Color("#9cb2bfbe"), true, -1, true)
		draw_circle(grip, u * 0.035, Color("#05131beb"), true, -1, true)
	if stick.length_squared() > 0.001:
		draw_arc(thumb, u * 0.32, stick.angle() - 0.52, stick.angle() + 0.52, 16, AMBER, u * 0.038, true)

func _track(action: StringName, at: Vector2, u: float, held: bool) -> void:
	# A cutout can bring the outer ring over an instrument. Trim the drawn
	# arc at the glass plane, retaining the entire input and steering range.
	var fire := action == &"primary"
	var glass := _glass("right" if fire else "left")
	var edge := 1 if fire else 3
	var normal := (glass[(edge + 1) % 4] - glass[edge]).orthogonal().normalized()
	var clearance := (at - glass[edge]).dot(normal)
	var reach := radius(action) * u
	var sweep := acos(clampf((0.018 * u - clearance) / reach, -1.0, 1.0))
	var a := normal.angle() - sweep
	var b := normal.angle() + sweep
	var rim := reach - 0.045 * u
	draw_arc(at, rim, a, b, 72, RUBBER if fire else Color("#08131c73"), 0.085 * u, true)
	draw_arc(at, reach, a, b, 72, Color("#cadae096"), 0.013 * u, true)
	draw_arc(at, reach - 0.083 * u, a, b, 72, Color("#051018cf"), 0.016 * u, true)
	if fire:
		if held:
			draw_arc(at, rim, a, b, 72, Color("#ac662c"), 0.065 * u, true)
		draw_arc(at, rim, a, b, 72, AMBER if held else Color("#ddac6aaa"), u * (0.036 if held else 0.019), true)
		var label := at + normal * clampf(u * 0.39 - clearance, 0.0, u * 0.39)
		draw_circle(label, u * 0.39, Color("#09151dd0"), true, -1, true)
		_legend(BUTTONS[action], label, maxi(11, roundi(u * 0.235)), AMBER)
		return
	for i in 4:
		var axis := Vector2.from_angle(i * PI / 2.0)
		if clearance + axis.dot(normal) * reach > 0.025 * u:
			draw_line(at + axis * (reach - 0.116 * u), at + axis * reach, Color("#deecedcf"), 0.029 * u, true)
	if stick.length_squared() > 0.001 and clearance + stick.normalized().dot(normal) * reach > 0.18 * u:
		draw_arc(at, rim, stick.angle() - 0.16, stick.angle() + 0.16, 12, Color(AMBER, stick.length()), u * 0.032, true)
	var thumb := stick * u * 0.72
	thumb += normal * maxf(0.0, u * 0.31 - clearance - thumb.dot(normal))
	_thumb(at + thumb.limit_length(u * 0.72), u)

func face_rim(action: StringName, u: float, angled: bool) -> PackedVector2Array:
	var half := _face_size(action, angled) * u * 0.5
	var d := u * BEVEL
	return PackedVector2Array([Vector2(d - half.x, -half.y), Vector2(half.x - d, -half.y),
		Vector2(half.x, d - half.y), Vector2(half.x, half.y - d), Vector2(half.x - d, half.y),
		Vector2(d - half.x, half.y), Vector2(-half.x, half.y - d), Vector2(-half.x, d - half.y)])

func _key(action: StringName, area: Rect2, u: float, held: bool) -> void:
	var placement := face_placement(action, area)
	var angled := not is_zero_approx(placement.get_rotation())
	var rim := face_rim(action, u, angled)
	draw_set_transform_matrix(placement)
	var upper := Color("#253742e4")
	var lower := Color("#071019ed")
	draw_polygon(rim, PackedColorArray([upper, upper, upper, lower, lower, lower, lower, upper]))
	rim.append(rim[0])
	draw_polyline(rim, AMBER if held else Color("#92adb7cb"), u * (0.021 if held else 0.013), true)
	draw_line(rim[0], rim[1], Color("#ffe0af") if held else Color("#d0dbdebe"), u * 0.013, true)
	var pixels := maxi(9, roundi(u * (0.146 if angled or action == &"barrel_roll" else 0.17)))
	_legend(BUTTONS[action], Vector2.ZERO, pixels, INK)
	draw_set_transform_matrix(Transform2D.IDENTITY)

func _draw() -> void:
	var area := safe_rect()
	var u := unit(area)
	if u <= 0.0:
		return
	var active := fingers.values()
	_track(&"stick", center(&"stick", area), u, false)
	_track(&"primary", center(&"primary", area), u, active.has(&"primary"))
	for action: StringName in SIZES:
		_key(action, area, u, active.has(action) or (action == &"systems" and systems_open))
	if systems_open:
		_draw_systems(area, u)

func set_avionics(flight: FlightState, boss_active: bool) -> void:
	if systems_open and (flight != _flight or boss_active != _boss_active):
		queue_redraw()
	_flight = flight
	_boss_active = boss_active

func _enabled(action: StringName) -> bool:
	if action == &"boss_intel":
		return _boss_active
	if action in [&"heat_governor", &"radar_range"]:
		return true
	if not _flight or _flight.training:
		return false
	return _flight.max_shields > 0 or action not in [&"power_shields", &"shield_surge"]

func panel_rect(area: Rect2) -> Rect2:
	var u := unit(area)
	return Rect2(area.end - Vector2(4.68, 7.63) * u, Vector2(4.50, 3.55) * u)

func system_rect(action: StringName, area: Rect2) -> Rect2:
	var index := SYSTEMS.keys().find(action)
	var u := unit(area)
	var offset := Vector2(0.12 + (index % 2) * 2.17, 0.47 + floorf(index * 0.5) * 0.75)
	return Rect2(panel_rect(area).position + offset * u, Vector2(2.09, 0.68) * u)

func _draw_systems(area: Rect2, u: float) -> void:
	var panel := panel_rect(area)
	draw_rect(panel, Color("#07151e"))
	draw_rect(panel, Color("#769bab"), false, 0.018 * u)
	for i in 2:
		var at := panel.position + Vector2(1.16 + i * 2.17, 0.24) * u
		_legend("REACTOR" if i == 0 else "AVIONICS", at, maxi(10, roundi(0.18 * u)), AMBER)
	for action: StringName in SYSTEMS:
		var rect := system_rect(action, area)
		var enabled := _enabled(action)
		var selected := enabled and _flight != null and (
			action == "power_" + _flight.power_mode or (action == &"heat_governor" and _flight.heat_governor))
		var fill := Color("#152a37") if enabled else Color("#0b1921")
		var ink := INK if enabled else Color("#748896")
		draw_rect(rect, Color("#275062") if selected else fill)
		draw_rect(rect, AMBER if selected else Color("#45606d"), false, 0.014 * u)
		_legend(SYSTEMS[action], rect.get_center(), maxi(10, roundi(0.218 * u)), AMBER if selected else ink)

func firing() -> bool:
	return fingers.values().has(&"primary")

func holding_line() -> bool:
	return fingers.values().has(&"precision_hold")

func throttle_axis() -> int:
	var held := fingers.values()
	return int(held.has(&"throttle_up")) - int(held.has(&"throttle_down"))

func handle(event: InputEvent) -> bool:
	if not visible:
		return false
	var area := safe_rect()
	if event is InputEventScreenTouch:
		if event.pressed and not event.canceled:
			if systems_open and panel_rect(area).has_point(event.position):
				for action: StringName in SYSTEMS:
					if system_rect(action, area).has_point(event.position) and _enabled(action):
						systems_open = false
						queue_redraw()
						commanded.emit(action)
						break
				return true
			for action: StringName in BUTTONS:
				if event.position.distance_to(center(action, area)) <= radius(action) * unit(area):
					fingers[event.index] = action
					systems_open = action == &"systems" and not systems_open
					queue_redraw()
					if action not in [&"primary", &"precision_hold", &"systems"]:
						commanded.emit(action)
					return true
			if systems_open:
				systems_open = false
				queue_redraw()
				return true
			if event.position.distance_to(center(&"stick", area)) <= radius(&"stick") * unit(area):
				if stick_finger == -1:
					stick_finger = event.index
					fingers[event.index] = &"stick"
					_move_stick(event.position, area)
			elif aim_finger == -1:
				aim_finger = event.index
				fingers[event.index] = &"aim"
				aimed.emit(event.position.clamp(Vector2.ZERO, size))
		else:
			fingers.erase(event.index)
			if event.index == stick_finger:
				stick_finger = -1
				stick = Vector2.ZERO
				if aim_finger == -1:
					aimed.emit(size * 0.5)
			elif event.index == aim_finger:
				aim_finger = -1
				aimed.emit((Vector2.ONE + stick) * size * 0.5)
			queue_redraw()
		return true
	if event is InputEventScreenDrag:
		if event.index == aim_finger:
			aimed.emit(event.position.clamp(Vector2.ZERO, size))
		elif event.index == stick_finger:
			_move_stick(event.position, area)
		return true
	return false

func _move_stick(point: Vector2, area: Rect2) -> void:
	stick = ((point - center(&"stick", area)) / (unit(area) * 0.85)).limit_length()
	if aim_finger == -1:
		aimed.emit((Vector2.ONE + stick) * size * 0.5)
	queue_redraw()
