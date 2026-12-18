extends Control
## The projection, compass, direct-click commands and touch stick share a
## single logical frame, including phones with an inset display.

const Keys := preload("res://scripts/pilot_bindings.gd")
const Sites := preload("res://scripts/planet_sites.gd")
const Pad := preload("res://scripts/planet_outpost.gd")
const Operation := preload("res://scripts/planet_operation.gd")
const Console := preload("res://scripts/flight_console_theme.gd")
const Mobile := preload("res://scripts/android_flight_controls.gd")
const PAPER := Console.PAPER
const ICE := Console.ICE
const GOLD := Console.GOLD
const MINT := Color("#85ecc4")
const MUTED := Color("#b1c6ce")
const NIGHT := Color("#06121eee")
const EDGE := Color("#668397a8")
const ALERT := Color("#ff9971")

var game
var stick := Vector2.ZERO
var power := 0.0
var firing := false
var touch := OS.has_feature("mobile")
var commands: Dictionary = {}
var _disabled: Array[Rect2] = []
var _origin := Vector2.ZERO
var _scale := 1.0
var _extent := Vector2(1600, 900)
var _knob := Vector2.ZERO
var _mouse := Vector2(-100, -100)
var _stick_id := -1
var _turn_id := -1
var _power_id := -1
var _fire_id := -1
var _face := Console.typeface(0.44)

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

func release_controls() -> void:
	_stick_id = -1
	_turn_id = -1
	_power_id = -1
	_fire_id = -1
	firing = false
	stick = Vector2.ZERO
	power = 0.0
	commands.clear()
	_disabled.clear()

func handle_pointer(event: InputEvent) -> bool:
	const MOUSE := 101
	if event is InputEventScreenTouch:
		touch = true
		_tap(event.index, event.pressed, (event.position - _origin) / _scale)
	elif event is InputEventScreenDrag:
		_drag(event.index, (event.position - _origin) / _scale, event.relative / _scale)
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if event.device != InputEvent.DEVICE_ID_EMULATION:
			_tap(MOUSE, event.pressed, (event.position - _origin) / _scale)
	elif event is InputEventMouseMotion:
		_mouse = (event.position - _origin) / _scale
		_drag(MOUSE, _mouse, event.relative / _scale)
		queue_redraw()
	else:
		return false
	return true

func _tap(id: int, down: bool, p: Vector2) -> void:
	if not down:
		if id == _fire_id:
			_fire_id = -1
			firing = false
		if id == _power_id:
			_power_id = -1
			power = 0.0
		if id == _turn_id:
			_turn_id = -1
		if id == _stick_id:
			_stick_id = -1
			stick = Vector2.ZERO
		return
	for key: String in commands:
		var area: Rect2 = commands[key]
		if area.has_point(p):
			if key == "primary":
				_fire_id = id
				firing = true
			if key in ["throttle_up", "throttle_down"] and game.mode == "flight":
				_power_id = id
				power = 1.0 if key == "throttle_up" else -1.0
			game.command(key)
			return
	if not game.modal.is_empty():
		return
	for area in _disabled:
		if area.has_point(p):
			return # A disabled control must never fire the ship's guns.
	if touch and p.distance_to(_knob) < 121:
		_stick_id = id
		stick = ((p - _knob) / 83.0).limit_length()
	else:
		_turn_id = id
		if id == 101 and game.operation:
			_fire_id = id
			firing = true
			game.command("primary")

func _drag(id: int, p: Vector2, drag: Vector2) -> void:
	if id == _turn_id:
		game.steer(drag * 0.005)
	if id == _stick_id:
		stick = ((p - _knob) / 83.0).limit_length()

func _plate(area: Rect2, fill := NIGHT, edge := EDGE) -> void:
	var a := area.position
	var b := area.end
	var polygon := PackedVector2Array([a, Vector2(b.x - 10, a.y), Vector2(b.x, a.y + 10), b,
		Vector2(a.x + 10, b.y), Vector2(a.x, b.y - 10)])
	draw_colored_polygon(polygon, fill)
	polygon.append(a)
	draw_polyline(polygon, edge, 1.5, true)

func _text(s: String, baseline: Vector2, px: int, ink := PAPER, length := 0.0, align := HORIZONTAL_ALIGNMENT_LEFT) -> void:
	var width := _face.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
	if length > 0 and width > length:
		px = maxi(11, floori(px * length / width))
	draw_string(_face, baseline, s, align, length if length > 0 else -1.0, px, ink)

func _center(s: String, point: Vector2, px: int, ink := PAPER, width := 220.0) -> void:
	_text(s, point + Vector2(-width * 0.5, px * 0.35), px, ink, width, HORIZONTAL_ALIGNMENT_CENTER)

func _button(id: String, label: String, area: Rect2, hot := false, enabled := true) -> void:
	var ink := GOLD if hot else ICE
	var fill := Color("#403222f7") if hot else Color("#112736f7")
	if not enabled:
		ink = Color("#94a4b2")
		fill = NIGHT
	elif area.has_point(_mouse):
		fill = fill.lightened(0.14)
		ink = Color.WHITE
	if enabled:
		commands[id] = area
	else:
		_disabled.append(area)
	_plate(area, fill, ink if enabled else EDGE)
	var orbit_key: bool = id == "orbit" and not game.operation and game.modal.is_empty()
	if not touch and (orbit_key or id not in ["title", "orbit", "confirm"]):
		var key := Keys.caption("secondary" if orbit_key else id)
		if id == "primary":
			key = "LMB"
		var width := clampf(15 + 13.0 * key.length(), 34, area.size.x * 0.43)
		var chip := Rect2(area.position.x + 12, area.get_center().y - 16, width, 32)
		draw_rect(chip, ink)
		_center(key, chip.get_center(), 19, NIGHT, width - 7)
		area.position.x += width + 10
		area.size.x -= width + 10
	_center(label, area.get_center(), 22, ink, area.size.x - 17)

func _draw() -> void:
	commands.clear()
	_disabled.clear()
	if game == null or size.x < 1 or size.y < 1:
		return
	var safe := Mobile.safe_bounds(get_viewport(), size)
	_origin = safe.position
	_scale = minf(safe.size.x / 1600.0, safe.size.y / 900.0)
	_extent = safe.size / _scale
	draw_set_transform(_origin, 0, Vector2.ONE * _scale)
	var w := _extent.x
	var h := _extent.y
	_plate(Rect2(28, 26, 391, 90))
	draw_rect(Rect2(28, 26, 5, 78), ICE)
	_text(game.planet.name, Vector2(51, 65), 31, PAPER, 346)
	var district: String = game.planet.get("type", Sites.DISTRICTS[game.basin.biome])
	var label := "ON FOOT" if game.mode == "walk" else ("LANDED" if game.mode == "landed" else "FLIGHT")
	_text("%s    /    %s" % [label, district.to_upper()], Vector2(51, 97), 18, ICE, 350)
	var walking: bool = game.mode == "walk"
	var heading: float = game.pads[game.selected].heading + game.foot_yaw if walking else game.yaw
	_compass(heading)
	if game.cockpit.visible and game.message.is_empty():
		_combiner()
	if not walking:
		_button("cargo_hold", "Cargo", Rect2(w - 539, 26, 145, 62))
		_button("orbit", "To orbit", Rect2(w - 382, 26, 182, 62), game.completed_site >= 0, game.can_leave())
		_button("camera_view", "View", Rect2(w - 188, 101, 160, 58), false, game.transition <= 0)
	_button("pause", "Pause", Rect2(w - 188, 26, 160, 62))
	_knob = Vector2(142, h - 144)
	_radar(heading)
	if game.mode == "flight":
		_telemetry()
	if game.transition <= 0 and game.mode != "landed" and (not game.operation or (game.completed_site < 0 and not game.operation.locked and not game.operation.launch)):
		_marker(heading)
	_guidance()
	if game.operation:
		_operation(game.operation)
	if game.message != "":
		_plate(Rect2(w * 0.5 - 298, 116, 596, 49))
		_center(game.message, Vector2(w * 0.5, 140), 21, GOLD, 564)
	if game.modal in ["pause", "orbit"]:
		_dialog()

func _compass(heading: float) -> void:
	var mid := _extent.x / 2.0
	_plate(Rect2(mid - 221, 26, 442, 62), Color("#06121ed9"))
	var course := roundi(rad_to_deg(heading))
	var letters := ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
	for tick in range(course - 44, course + 45):
		if tick % 5 != 0:
			continue
		var x := mid + (tick - course) * 4.65
		if absf(x - mid) < 68:
			continue
		draw_line(Vector2(x, 78), Vector2(x, 62 if tick % 15 == 0 else 70), MUTED, 2)
		if tick % 15 == 0:
			var mark: String = letters[posmod(tick, 360) / 45] if tick % 45 == 0 else str(posmod(tick, 360))
			_center(mark, Vector2(x, 47), 17, MUTED, 38)
	draw_rect(Rect2(mid - 47, 30, 94, 54), Color("#284457"))
	_center("%03d°" % posmod(course, 360), Vector2(mid, 56), 29, ICE)

func _combiner() -> void:
	var frame := CockpitInstruments.artwork_transform(size)
	var at := (frame * Vector2(688, 143) - _origin) / _scale
	if at.y < 121:
		return
	var pad: int = game.selected
	var distance: float = game.position_xz.distance_to(game.basin.pads[pad])
	var relative: Vector2 = game.basin.pads[pad] - game.position_xz
	var bearing := posmod(roundi(rad_to_deg(Vector2.UP.angle_to(relative))), 360)
	_center(Sites.site_name(game.planet, pad).to_upper(), at + Vector2.UP * 18, 24, ICE, 318)
	var line := "%03d°    /    %d m" % [bearing, roundi(distance)] if distance > 1 else "ON PAD"
	_center(line, at + Vector2.DOWN * 16, 21, GOLD, 314)

func _radar(heading: float) -> void:
	draw_circle(_knob, 108.0, NIGHT, true, -1, true)
	for r in [49.0, 97.0, 105.0]:
		draw_arc(_knob, r, 0, TAU, 72, EDGE, 1.6, true)
	for i in 8:
		var d := Vector2.UP.rotated(i * TAU / 8)
		draw_line(_knob + d * 16, _knob + d * 96, Color("#42617693"), 1.3)
	if game.operation:
		_defense_radar(game.operation, heading)
	elif game.mode == "walk":
		var markers := [Vector2.ZERO, Pad.START, game.pads[game.selected].endpoint]
		for point: Vector2 in markers:
			var relative: Vector2 = (point - game.foot).rotated(-game.foot_yaw) * 2.0
			draw_circle(_knob + relative.limit_length(89), 7, GOLD if point == game.walk_goal() else MUTED)
	else:
		for i in game.pads.size():
			var delta: Vector2 = (game.basin.pads[i] - game.position_xz).rotated(-heading)
			var pos := _knob + (delta * 0.101).limit_length(86)
			var active: bool = i == game.selected
			var color := GOLD if i == game.target_site else ICE
			if game.has_stage(game.surveyed, i):
				color = MINT
			if active:
				draw_line(_knob, pos, color, 2.4)
				draw_arc(pos, 17, 0, TAU, 28, color, 1.5, true)
			draw_circle(pos, 13, color)
			_center(str(i + 1), pos, 17, NIGHT, 23)
	draw_colored_polygon(PackedVector2Array([_knob + Vector2(0,-13), _knob + Vector2(9,10), _knob + Vector2(0,6),
		_knob + Vector2(-9,10)]), Color.WHITE)
	if touch:
		draw_circle(_knob + stick * 83, 36, Color("#9be2f14b"))
		draw_arc(_knob + stick * 83, 36, 0, TAU, 44, ICE, 2)

func _defense_radar(op: Operation, heading: float) -> void:
	# Keep the restricted perimeter in view on approach and during escape.
	# The pilot is always the fixed white arrow at the centre.
	var zoom := 94.0 / maxf(340.0, op.distance + Operation.PERIMETER)
	var base: Vector2 = Vector2(op.target.x, op.target.z) - game.position_xz
	var offset := base.rotated(-heading) * zoom
	var color := MINT if op.complete() else GOLD
	draw_arc(_knob + offset, Operation.PERIMETER * zoom, 0, TAU, 60, ALERT if op.distance < Operation.PERIMETER else EDGE, 2.3, true)
	draw_line(_knob, _knob + offset, color, 1.8)
	draw_arc(_knob + offset, 9, 0, TAU, 24, color, 2, true)
	for unit: Node3D in op.contacts + op.seekers:
		if not unit.visible:
			continue
		var relative: Vector2 = Vector2(unit.position.x, unit.position.z) - game.position_xz
		var at := _knob + (relative.rotated(-heading) * zoom).limit_length(95)
		if unit is EnemyMissile:
			var path := Vector2(unit.direction.x, unit.direction.z).rotated(-heading).normalized()
			draw_line(at - path * 6, at + path * 6, ALERT, 4, true)
		else:
			draw_circle(at, 5.3, NIGHT)
			draw_circle(at, 3.8, MINT if unit == op.aim else ALERT)

func _telemetry() -> void:
	var y := _extent.y - 219
	_plate(Rect2(264, y, 171, 156))
	_text("SPEED", Vector2(281, y + 29), 17, ICE)
	_text("%02d" % roundi(game.speed), Vector2(279, y + 76), 48)
	_text("m/s", Vector2(354, y + 73), 22, MUTED)
	draw_rect(Rect2(280, y + 89, 137, 8), EDGE)
	draw_rect(Rect2(280, y + 89, game.throttle / Sites.MAX_SPEED * 137, 8), GOLD)
	var agl: float = game.hull.position.y - game.basin.floor_height(game.position_xz)
	_text("%d m AGL" % maxi(0, roundi(agl)), Vector2(280, y + 134), 22, ICE, 137)

func _marker(heading: float) -> void:
	var pad: Pad = game.pads[game.selected]
	var walking: bool = game.mode == "walk"
	var target := pad.position + Vector3.UP * 5.0
	if walking:
		target = pad.local_point(game.walk_goal(), 2.54)
	var camera: Camera3D = game.camera
	var point := camera.unproject_position(target) / Vector2(game.scene.size) * size
	point = (point - _origin) / _scale
	var delta := target - camera.position
	var turn := angle_difference(heading, Vector2.UP.angle_to(Vector2(delta.x, delta.z)))
	var edge := camera.is_position_behind(target) or point.x < 108 or point.x > _extent.x - 108
	var ink := GOLD if game.selected == game.target_site else ICE
	if walking and game.has_stage(game.surveyed, game.selected):
		ink = MINT
	if edge:
		var side := 1 if turn >= 0 else -1
		point = Vector2(_extent.x - 113 if side == 1 else 113, _extent.y * 0.47)
		var shape := PackedVector2Array([point + Vector2(-7 * side, -17), point + Vector2(10 * side, 0), point + Vector2(-7 * side, 17)])
		draw_polyline(shape, NIGHT, 11.0, true)
		draw_polyline(shape, ink, 5.0, true)
	else:
		point.y = clampf(point.y, 239, _extent.y - 257)
		var diamond := PackedVector2Array()
		for i in 5:
			diamond.append(point + Vector2.UP.rotated(i * PI / 2) * 14)
		draw_polyline(diamond, NIGHT, 7, true)
		draw_polyline(diamond, ink, 3, true)
		draw_line(point + Vector2.UP * 14, point + Vector2.UP * 34, ink, 2)
	var distance: float = game.foot.distance_to(game.walk_goal()) if walking else game.position_xz.distance_to(game.basin.pads[game.selected])
	var range_text := "%.1f m" % distance if walking else "%d m" % roundi(distance)
	_plate(Rect2(point.x - 58, point.y - 69, 116, 37), NIGHT, ink)
	_center(range_text, point + Vector2.UP * 51, 22, ink, 103)

func _guidance() -> void:
	var w := _extent.x
	var h := _extent.y
	var mid := w * 0.5
	var site: int = game.selected
	var title := Sites.site_name(game.planet, site)
	var contract: bool = site == game.target_site
	var accent := GOLD if contract else ICE
	var tag := "CONTRACT" if contract else "SURVEY"
	if game.has_stage(game.surveyed, site):
		tag = "COMPLETE"
		accent = MINT
	var detail := ""
	var action := "Land"
	var enabled := true
	var turn := "%s / %s turn" % [Keys.caption("strafe_left"), Keys.caption("strafe_right")]
	var axes := "%s / %s" % [Keys.caption("strafe_up"), Keys.caption("strafe_down")]
	var help := "Drag to steer" if touch else "%s    •    %s climb / descend    •    Drag to steer" % [turn, axes]
	if game.transition > 0:
		detail = "Lifting clear of pad" if game.mode == "flight" else "Landing thrusters engaged"
		help = ""
	elif game.operation:
		var op: Operation = game.operation
		tag = "RECON" if op.kind == "recon" else "STRIKE"
		accent = MINT if op.complete() else GOLD
		detail = op.objective()
		if op.complete():
			action = "To orbit" if op.can_leave() else "Leave perimeter"
			enabled = op.can_leave()
		elif op.launch:
			action = "Missile away"
			enabled = false
		else:
			action = "Take photo" if op.kind == "recon" else "Release nuclear missile"
			enabled = op.locked
		_button("primary", "Guns", Rect2(w - 422, h - 243, 193, 62))
		if game.fitted and not op.complete() and not op.launch:
			_button("autopilot", "Auto on" if game.autopilot else "Autopilot", Rect2(w - 218, h - 243, 190, 62), game.autopilot)
		_button("throttle_down", "Slower", Rect2(w - 422, h - 170, 193, 62))
		_button("throttle_up", "Faster", Rect2(w - 218, h - 170, 190, 62))
	elif game.mode == "flight":
		var nearest: int = game.near_pad()
		enabled = nearest >= 0 and game.speed <= game.LAND_SPEED
		if nearest >= 0:
			action = "Land at %s" % Sites.site_name(game.planet, nearest)
			detail = "Landing pad in range" if enabled else "Slow to %d m/s or less to land" % int(game.LAND_SPEED)
		else:
			detail = "Fly within %d m to land" % int(game.USE_RADIUS)
		if game.autopilot:
			detail = "Autopilot tracking the selected beacon"
		elif game.throttle == 0 and game.speed < 1 and nearest < 0:
			detail = "Increase throttle to leave hover"
		_button("next_waypoint", "Next site", Rect2(w - 422, h - 243, 193, 62))
		if game.fitted:
			_button("autopilot", "Auto on" if game.autopilot else "Autopilot", Rect2(w - 218, h - 243, 190, 62), game.autopilot)
		_button("throttle_down", "Slower", Rect2(w - 422, h - 170, 193, 62))
		_button("throttle_up", "Faster", Rect2(w - 218, h - 170, 190, 62))
	elif game.mode == "landed":
		detail = "Explore on foot or fly to another site"
		if game.completed_site >= 0:
			detail = "Return to orbit to report the completed job"
		action = "Exit ship"
		help = ""
		_button("throttle_up", "Lift off", Rect2(w - 422, h - 171, 394, 62))
	else:
		var done: bool = game.has_stage(game.surveyed, site)
		var ready: bool = game.has_stage(game.prepared, site)
		detail = "Return to the ship" if done else ("2 / 2    " + Sites.TASKS[site] if ready else "1 / 2    " + Sites.PREPARATIONS[site])
		var boarding: bool = game.foot.length() < 8.4
		action = "Board ship" if boarding else "Interact"
		enabled = boarding or (not done and game.foot.distance_to(game.walk_goal()) <= Pad.REACH)
		help = "Move with the stick, drag to look" if touch else "%s    •    %s walk    •    Drag to look" % [turn, axes]
		_button("next_waypoint", "Face marker", Rect2(w - 422, h - 171, 394, 62))
	if game.transition <= 0:
		_button("secondary" if game.operation else "surface_use", action, Rect2(w - 422, h - 98, 394, 69), true, enabled)
	_plate(Rect2(mid - 337, h - 163, 674, 132))
	draw_rect(Rect2(mid - 337, h - 163, 5, 122), accent)
	_text("%s    /    %02d" % [tag, site + 1], Vector2(mid - 314, h - 123), 20, accent, 184)
	_text(title, Vector2(mid - 113, h - 121), 30, PAPER, 421)
	_text(detail, Vector2(mid - 314, h - 82), 24, PAPER, 628)
	_text(help, Vector2(mid - 314, h - 51), 18, MUTED, 628)

func _operation(op: Operation) -> void:
	var seconds := ceili(op.remaining)
	var shield := "OFF" if op.max_shields == 0 else "%d" % ceili(op.shields)
	_plate(Rect2(28, 128, 391, 59))
	_text("%02d:%02d" % [seconds / 60, seconds % 60], Vector2(45, 168), 30, ALERT if seconds < 45 else GOLD, 111)
	_text("HULL %d   SHD %s" % [ceili(op.hull), shield], Vector2(174, 166), 21, ICE, 228)
	if op.distance <= 350 or op.complete():
		var scope := Rect2(28, 199, 391, 243)
		draw_texture_rect(op.scope.get_texture(), scope, false)
		var aim := MINT if op.locked or op.complete() else GOLD
		draw_rect(scope, aim, false, 2)
		var mode := "ATMO CAM" if op.kind == "recon" else "STRIKE CAM"
		var label := "LOCK" if op.locked else "SEEK"
		if op.complete():
			label = "PHOTO" if op.kind == "recon" else "HIT"
		elif op.launch:
			label = "AWAY"
		draw_rect(Rect2(scope.position, Vector2(scope.size.x, 35)), NIGHT)
		_text(mode, scope.position + Vector2(14, 25), 18, ICE, 164)
		_text("%s    %d m" % [label, roundi(op.distance)], scope.position + Vector2(184, 25), 19, aim, 189, HORIZONTAL_ALIGNMENT_RIGHT)
		for i in 4:
			var d := Vector2.UP.rotated(i * TAU / 4)
			draw_line(scope.get_center() + d * 16, scope.get_center() + d * 48, aim, 2.5)
		draw_arc(scope.get_center(), 29, 0, TAU, 32, aim, 1.5, true)
		if op.shutter > 0:
			draw_rect(scope, Color(1, 1, 1, 2.2 * op.shutter))
	var targets: Array = op.contacts.duplicate()
	targets.append_array(op.seekers)
	for unit: Node3D in targets:
		if not unit.visible or game.camera.is_position_behind(unit.position):
			continue
		var projected: Vector2 = game.camera.unproject_position(unit.position) / Vector2(game.scene.size) * size
		var at := (projected - _origin) / _scale
		if at.y < 168 or at.y > _extent.y - 252 or at.x < 19 or at.x > _extent.x - 19 or (at.x < 440 and at.y < 464):
			continue
		var tint := MINT if unit == op.aim else ALERT
		for side in [-1, 1]:
			var x: float = at.x + 16.0 * side
			draw_line(Vector2(x, at.y - 11), Vector2(x, at.y + 11), tint, 2.5)
			for edge in [-1, 1]:
				var top: float = at.y + edge * 11.0
				draw_line(Vector2(x, top), Vector2(x - side * 7, top), tint, 2.5)
		if unit == op.aim:
			draw_rect(Rect2(at - Vector2(53, 47), Vector2(106, 27)), NIGHT)
			_center("GUN LOCK", at - Vector2(0, 34), 16, tint, 99)
	var mid := _extent * 0.5
	if not op.warning.is_empty():
		_plate(Rect2(mid.x - 137, 225, 274, 43), NIGHT, ALERT)
		_center(op.warning, Vector2(mid.x, 246), 19, ALERT, 250)
	if op.hit_flash > 0:
		draw_rect(Rect2(Vector2.ZERO, _extent), Color(1, 0.16, 0.08, op.hit_flash), false, 31)
	if op.failed:
		commands.clear()
		_plate(Rect2(mid - Vector2(280, 52), Vector2(560, 104)), NIGHT, ALERT)
		_center(op.objective().to_upper(), mid, 36, ALERT, 511)

func _dialog() -> void:
	commands.clear()
	_disabled.clear()
	draw_rect(Rect2(-_origin / _scale, size / _scale), Color("#010914bc"))
	var mid := _extent * 0.5
	var orbit: bool = game.modal == "orbit"
	_plate(Rect2(mid - Vector2(356, 232), Vector2(712, 464)), Color("#091521"), ICE)
	_center("RETURN TO ORBIT" if orbit else "EXPEDITION PAUSED", mid - Vector2(0, 168), 32, PAPER, 642)
	var body := "%s    /    %s" % [game.planet.name, Sites.site_name(game.planet, game.selected)]
	if orbit:
		body = "Leave the surface and dock at the orbital market?"
		if game.target_site >= 0 and game.completed_site < 0:
			body = "Your contract is unfinished. Leave this expedition?"
	elif game.mode == "walk":
		body = "Board your ship before returning to orbit."
	_center(body, mid - Vector2(0, 103), 22, MUTED, 645)
	var pos := mid - Vector2(245, 48)
	_button("pause", "Cancel" if orbit else "Resume", Rect2(pos, Vector2(490, 66)), game.dialog_focus == "pause")
	if orbit:
		_button("confirm", "Return to orbit", Rect2(pos + Vector2(0, 88), Vector2(490, 66)), game.dialog_focus == "confirm")
	else:
		_button("orbit", "Return to orbit", Rect2(pos + Vector2(0, 81), Vector2(490, 66)), game.dialog_focus == "orbit", game.can_leave())
		_button("title", "Save and return to title", Rect2(pos + Vector2(0, 162), Vector2(490, 66)), game.dialog_focus == "title")
	if not touch:
		var hint := "%s / %s to choose    •    %s to select" % [
			Keys.caption("strafe_up"), Keys.caption("strafe_down"), Keys.caption("surface_use")]
		_center(hint, mid + Vector2(0,203),17,MUTED,618)
