extends SceneTree

const Controls := preload("res://scripts/android_flight_controls.gd")
var controls := Controls.new()
var aim := Vector2.ZERO
var commands: Array[StringName] = []
var failures := 0

func _initialize() -> void:
	run.call_deferred()

func touch(id: int, point: Vector2, pressed: bool, canceled := false) -> bool:
	var event := InputEventScreenTouch.new()
	event.index = id
	event.position = point
	event.pressed = pressed
	event.canceled = canceled
	return controls.handle(event)

func check(ok: bool, label: String) -> void:
	if not ok:
		failures += 1
		printerr(label)

func check_faces(area: Rect2, clear_glass: bool) -> void:
	var u := controls.unit(area)
	var drawer := controls.panel_rect(area)
	check(area.encloses(drawer), "Systems panel fits the safe area")
	for action: StringName in Controls.SYSTEMS:
		var key := controls.system_rect(action, area)
		check(drawer.encloses(key), "%s fits the avionics panel" % action)
		for other: StringName in Controls.SYSTEMS:
			if other != action:
				check(not key.intersects(controls.system_rect(other, area)), "%s overlaps %s" % [action, other])
	for action: StringName in Controls.BUTTONS:
		var point := controls.center(action, area)
		check(point.distance_to(point.clamp(drawer.position, drawer.end)) > controls.radius(action) * u, "Open panel never steals %s" % action)
	for action: StringName in Controls.SIZES:
		var center := controls.center(action, area)
		var placement := controls.face_placement(action, area)
		var angled := not is_zero_approx(placement.get_rotation())
		var rim := placement * controls.face_rim(action, u, angled)
		for point: Vector2 in rim:
			check(area.has_point(point), "%s must stay inside the safe area" % action)
			check(point.distance_to(center) < controls.radius(action) * u, "%s visible key must fit its original hit target" % action)
		if clear_glass:
			for panel in ["left", "right"]:
				var glass := CockpitInstruments.artwork_transform(controls.size) * PackedVector2Array(CockpitInstruments.PANELS[panel].corners)
				check(Geometry2D.intersect_polygons(rim, glass).is_empty(), "%s covers the %s display" % [action, panel])

func check_inset_roll() -> void:
	controls.size = Vector2(1920, 1080)
	var area := Rect2(48, 0, 1872, 1056)
	var glass := CockpitInstruments.artwork_transform(controls.size) * PackedVector2Array(CockpitInstruments.PANELS["left"].corners)
	var normal := glass[0].direction_to(glass[1]).orthogonal()
	var height := (glass[3] - glass[0]).dot(normal)
	var place := controls.face_placement(&"barrel_roll", area)
	var rim := place * controls.face_rim(&"barrel_roll", controls.unit(area), not is_zero_approx(place.get_rotation()))
	for point: Vector2 in rim:
		var row := (point - glass[0]).dot(normal) * 224.0 / height
		check(row >= 85.0 and row <= 111.0, "Inset ROLL stays on the blank divider between shield and hull")

func tap(point: Vector2) -> void:
	touch(7, point, true)
	touch(7, point, false)

func check_systems(area: Rect2) -> void:
	var button := controls.center(&"systems", area)
	var flight := FlightState.new()
	controls.set_avionics(flight, false)
	commands.clear()
	tap(button)
	tap(controls.system_rect(&"power_engines", area).get_center())
	check(controls.systems_open and commands.is_empty(), "Training does not offer reactor routing")
	flight.training = false
	flight.max_shields = 0
	for action: StringName in [&"power_shields", &"shield_surge", &"boss_intel"]:
		tap(controls.system_rect(action, area).get_center())
	check(controls.systems_open and commands.is_empty(), "No shield shortcuts without a deflector, no repeat recon without a boss")
	tap(area.get_center())
	check(not controls.systems_open and controls.aim_finger == -1, "Tap outside to dismiss")
	flight.max_shields = 100
	controls.set_avionics(flight, true)
	touch(8, controls.center(&"precision_hold", area), true)
	for action: StringName in Controls.SYSTEMS:
		commands.clear()
		tap(button)
		tap(controls.system_rect(action, area).get_center())
		check(commands == [action] and not controls.systems_open, "%s is a single tap command" % action)
		check(controls.holding_line() and controls.firing() and controls.stick_finger == 1, "Avionics preserve aim, fire and line hold")
	touch(8, Vector2.ZERO, false, true)
	check(not controls.holding_line(), "Canceled LINE releases precision hold")

func run() -> void:
	root.add_child(controls)
	controls.aimed.connect(func(point: Vector2) -> void: aim = point)
	controls.commanded.connect(func(action: StringName) -> void: commands.append(action))
	check(not touch(0, Vector2.ZERO, true), "Menus must receive touches")
	controls.show()
	var area := controls.safe_rect()
	var center := controls.center(&"stick", area)
	touch(1, center, true)
	var drag := InputEventScreenDrag.new()
	drag.index = 1
	drag.position = center + Vector2(controls.unit(area), 0)
	controls.handle(drag)
	check(controls.stick.is_equal_approx(Vector2.RIGHT) and is_equal_approx(aim.x, area.size.x), "Stick steers and aims")
	touch(2, controls.center(&"primary", area), true)
	touch(3, area.get_center(), true)
	touch(4, controls.center(&"secondary", area), true)
	check(controls.firing() and aim.is_equal_approx(area.get_center()) and controls.stick.x == 1.0, "Canopy aim, thrust and fire work simultaneously")
	check(commands == [&"secondary"], "Ordnance fires once on press")
	touch(3, Vector2.ZERO, false)
	check(is_equal_approx(aim.x, area.size.x), "Releasing canopy aim restores stick aim")
	touch(4, Vector2.ZERO, false)
	for action: StringName in Controls.SIZES:
		var place := controls.face_placement(action, area)
		var rim := controls.center(action, area) + Vector2.RIGHT * controls.radius(action) * controls.unit(area) * 0.99
		for point: Vector2 in [place.origin, rim]:
			commands.clear()
			touch(5, point, true)
			if action == &"precision_hold":
				check(controls.holding_line(), "LINE is active while pressed")
			touch(5, point, false, true)
			if action in [&"precision_hold", &"systems"]:
				check(commands.is_empty(), "Held and drawer keys do not issue instant flight commands")
			else:
				check(commands == [action], "%s emits once from the face and outer hit area" % action)
			check(controls.firing() and controls.stick.x == 1.0, "%s keeps steering and FIRE independent" % action)
	check_systems(area)
	touch(2, Vector2.ZERO, false, true)
	check(not controls.firing() and controls.stick.x == 1.0, "Canceled fire leaves thrust held")
	var outside := controls.center(&"barrel_roll", area) + Vector2.RIGHT * controls.radius(&"barrel_roll") * controls.unit(area) * 1.01
	touch(6, outside, true)
	check(controls.aim_finger == 6, "Aim begins immediately beyond the original ROLL hit circle")
	tap(controls.center(&"systems", area))
	controls.hide()
	check(controls.fingers.is_empty() and controls.stick.is_zero_approx() and not controls.systems_open, "Leaving flight releases every finger and closes avionics")
	controls.set_anchors_preset(Control.PRESET_TOP_LEFT)
	check_inset_roll()
	for extent in [Vector2(1920, 1080), Vector2(1280, 720), Vector2(2340, 1080), Vector2(1440, 1080)]:
		controls.size = extent
		check_faces(Rect2(Vector2.ZERO, extent), extent.x / extent.y >= 1.77)
		check_faces(Rect2(Vector2(96, 0), extent - Vector2(192, 24)), false)
	controls.queue_free()
	print("ANDROID_CONTROL_FAILURES=%d" % failures)
	quit(1 if failures else 0)
