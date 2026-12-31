extends Control
## The station owns the wallet. Checkpoints preserve work in progress,
## and only the final clock-out settles the entire shift.

signal finished(credits: int)
signal pause_requested
signal checkpoint(state: Dictionary)

const Job := preload("res://scripts/cantina_shift_rules.gd")
const Audio := preload("res://scripts/cantina_floor_audio.gd")
const Room := preload("res://scripts/cantina_room.gd")
const Keys := preload("res://scripts/pilot_bindings.gd")
const Touch := preload("res://scripts/android_flight_controls.gd")
const ThemeKit := preload("res://scripts/flight_console_theme.gd")
const SIZE := Vector2(1920, 1080)
const EXIT := Rect2(1618, 36, 258, 58)
const MAP := Rect2(1534, 643, 342, 395)
const START_STICK := Vector2(184, 875)
const USE := Vector2(1397, 908)
const ACTION_PROMPT := Rect2(678, 208, 564, 62)
const GOLD := Color("#ffcb7c")
const ICE := Color("#82e5df")
const PALE := Color("#eaf3f5")
const DIM := Color("#aec9d1")
const HOT := Color("#ff896d")
const BED := Color("#0d1a23eb")
const DARK := Color("#07111ae0")
const LINE := Color("#52646e")
const PLAN := 18.4

var job: Job
var room: Room
var sound := Audio.new()
var _speaker := ""
var _quote := ""
var _quote_time := 0.0
var _quote_tint := ICE
var _talking_table := -1
var reduce := false
var world := SubViewport.new()
var _font := ThemeDB.fallback_font
var _bold := ThemeKit.typeface(0.77)
var _canvas := Transform2D.IDENTITY
var _mobile := OS.has_feature("mobile")
var _stick := Vector2.ZERO
var _move_id := -1
var _turn_id := -1
var _captured := false
var _sent := false
var _suspended := false
var _wait_for_release := false
var _clock := 0.0
var _next_checkpoint := 5.0
var _leave_after := 2.1
var _arrows := Vector4.ONE

func setup(_kind: String, seed_value: int, reduced_effects := false, state := {}, sector := "", seating_draw := 0, station_key := 0) -> void:
	reduce = reduce or reduced_effects
	job = Job.new(seed_value, state)
	_next_checkpoint = job.elapsed + 5.0
	# Arrow keys are extra keyboard-only navigation. A pilot's explicit
	# binding always wins, e.g. strafe left must not also turn the camera.
	for action in ["strafe_left", "strafe_right", "strafe_up", "strafe_down", "surface_use", "primary", "secondary", "pause"]:
		for event in InputMap.action_get_events(action):
			if event is InputEventKey:
				var index := [KEY_LEFT, KEY_RIGHT, KEY_UP, KEY_DOWN].find(event.physical_keycode)
				if index >= 0:
					_arrows[index] = 0
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	world.own_world_3d = true
	world.gui_disable_input = true
	world.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	if not _mobile and VectorArt.graphics_quality > 0:
		world.msaa_3d = Viewport.MSAA_2X
		world.positional_shadow_atlas_size = 2048
	add_child(world)
	_fit()
	resized.connect(_fit)
	room = Room.new()
	room.reduce = reduce
	world.add_child(room)
	room.setup(job, sector, seating_draw, station_key)
	sound.room = room
	add_child(sound)
	sound.open_floor(job)
	queue_redraw()
	_checkpoint()

func snapshot() -> Dictionary:
	return job.snapshot() if job else {}

func _checkpoint() -> void:
	if job and not _sent and is_inside_tree():
		checkpoint.emit(snapshot())

func elapsed_seconds() -> float:
	return job.elapsed if job else 0.0

func _fit() -> void:
	var area := Touch.safe_bounds(get_viewport(), size)
	var k := minf(area.size.x / SIZE.x, area.size.y / SIZE.y)
	_canvas = Transform2D(Vector2.RIGHT * k, Vector2.DOWN * k, area.get_center() - SIZE * k * 0.5)
	var render_scale := clampf(get_viewport().get_screen_transform().get_scale().x, 0.4, 1.0)
	if _mobile:
		render_scale = minf(render_scale, 0.72)
	world.size = Vector2i(size * render_scale)

func _process(delta: float) -> void:
	if job == null or _sent or _suspended:
		return
	_clock += delta
	if not job.awaiting_input:
		_quote_time = maxf(0.0, _quote_time - delta)
	if job.done():
		_release_mouse()
		_leave_after -= delta
		if _leave_after <= 0 and _quote_time <= 0:
			_clock_out()
			return
	else:
		var contacts := job.contact_count
		var previous := job.contact_index
		var waiting := job.impatient
		var axis := Input.get_vector("strafe_left", "strafe_right", "strafe_up", "strafe_down")
		var arrows := Vector2(Input.get_action_strength("ui_right") * _arrows.y - Input.get_action_strength("ui_left") * _arrows.x,
			Input.get_action_strength("ui_down") * _arrows.w - Input.get_action_strength("ui_up") * _arrows.z)
		if _wait_for_release:
			_wait_for_release = not axis.is_zero_approx() or not arrows.is_zero_approx()
			axis = Vector2.ZERO
			arrows = Vector2.ZERO
		job.look(Vector2(arrows.x * delta * 2.4, 0))
		job.advance(delta, axis + _stick + Vector2(0, arrows.y))
		sound.pause(job.awaiting_input)
		if not job.awaiting_input:
			sound.walk(job)
		if job.contact_count != contacts:
			_collision(previous)
		elif not waiting and job.impatient and not job.done():
			_table_reply("late", job.booth(), "late")
		if job.done() or job.contact_count != contacts or job.elapsed >= _next_checkpoint - 0.00001:
			_next_checkpoint = job.elapsed + 5.0
			_checkpoint()
	room.refresh(job, delta)
	queue_redraw()

func _collision(previous: int) -> void:
	var index := job.contact_index
	room.contact(index, job.contact_load)
	if _talking_table >= 0:
		room.patrons[_talking_table].listen()
		_talking_table = -1
	sound.collision(job, index == previous)
	room.speak(index, sound.last_mouth)
	_speaker = room.guest_name(index)
	if _speaker.is_empty():
		_speaker = Audio.GUESTS[index]
	_quote = sound.last_caption
	_quote_time = maxf(1.65, sound.duration + 0.26)
	_quote_tint = HOT if job.contact_load else GOLD

func _table_reply(event: String, table: int, gesture: String) -> void:
	# Never interrupt the guest whose clothes are still dripping.
	if _quote_time > 0 and _talking_table < 0:
		room.react(table, gesture)
		return
	if _talking_table >= 0 and _talking_table != table:
		room.patrons[_talking_table].listen()
	room.speak(-1, PackedByteArray())
	_talking_table = table
	var length := sound.at_table(event, table)
	_speaker = room.house.names[table]
	_quote = sound.last_caption
	_quote_time = maxf(1.65, length + 0.26)
	_quote_tint = GOLD if event == "late" else ICE
	room.patrons[table].react(gesture, length, _quote, sound.last_mouth, sound.last_shape)

func _act() -> void:
	var action := job.task
	var table := job.clear_booth() if action == Job.Task.CLEAR else job.booth()
	if not job.interact():
		return
	sound.pause(false)
	sound.effect(Audio.SERVICE[action], -8.0, 1.0 + 0.024 * (table - 1.5))
	if action == Job.Task.SERVE:
		_table_reply("serve", table, "serve")
	elif action == Job.Task.CLEAR:
		_table_reply("clear", table, "accept")
	elif action == Job.Task.WASH and not job.done():
		room.react(job.booth(), "greet")
	room.refresh(job, 0.0)
	_checkpoint()

func _release_mouse() -> void:
	if _captured:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		_captured = false

func _notification(what: int) -> void:
	if what in [NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_DISABLED]:
		_suspended = true
		sound.pause(true)
		if job and job.started and not job.done():
			job.awaiting_input = true
			job.moving = false
			queue_redraw()
	elif _suspended and can_process() and what in [NOTIFICATION_APPLICATION_FOCUS_IN, NOTIFICATION_APPLICATION_RESUMED, NOTIFICATION_ENABLED]:
		_suspended = false
		if job:
			sound.pause(job.awaiting_input)
		# A key held across an app switch is not a request to resume.
		_wait_for_release = not Input.get_vector("strafe_left", "strafe_right", "strafe_up", "strafe_down").is_zero_approx() \
			or not Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down").is_zero_approx()
	if what in [NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_WM_CLOSE_REQUEST, NOTIFICATION_EXIT_TREE, NOTIFICATION_DISABLED]:
		_release_mouse()
		_move_id = -1
		_turn_id = -1
		_stick = Vector2.ZERO
		if what != NOTIFICATION_EXIT_TREE:
			_checkpoint()

func _clock_out() -> void:
	if _sent:
		return
	_release_mouse()
	_sent = true
	sound.stop()
	finished.emit(job.pay())

func _input(event: InputEvent) -> void:
	if _sent or _suspended or job == null or not is_visible_in_tree():
		return
	get_viewport().set_input_as_handled()
	if event is InputEventKey or event is InputEventAction or event is InputEventJoypadButton:
		if Keys.menu_cancel(event):
			pause_requested.emit()
		elif job.done() and event.is_action_pressed("ui_accept"):
			_clock_out()
		elif event.is_action_pressed("surface_use") or event.is_action_pressed("primary") or event.is_action_pressed("secondary"):
			_act()
	elif event is InputEventScreenTouch:
		_release_mouse()
		_mobile = true
		var at: Vector2 = _canvas.affine_inverse() * event.position
		if not event.pressed or event.canceled:
			if _move_id == event.index:
				_move_id = -1
				_stick = Vector2.ZERO
			if _turn_id == event.index:
				_turn_id = -1
		elif EXIT.has_point(at):
			pause_requested.emit()
		elif at.distance_to(USE) <= 97.0 or (ACTION_PROMPT.has_point(at) and job.can_use()):
			_act()
		elif at.distance_to(START_STICK) <= 170.0 and _move_id == -1:
			_move_id = event.index
			_stick = ((at - START_STICK) / 102.0).limit_length()
		elif _turn_id == -1:
			_turn_id = event.index
	elif event is InputEventScreenDrag:
		if event.index == _move_id:
			_stick = ((_canvas.affine_inverse() * event.position - START_STICK) / 102.0).limit_length()
		elif event.index == _turn_id:
			job.look(event.relative * 0.0046)
	elif event is InputEventMouseButton and event.pressed and event.device != InputEvent.DEVICE_ID_EMULATION and not OS.has_feature("mobile"):
		_mobile = false
		if event.button_index == MOUSE_BUTTON_RIGHT:
			_release_mouse()
		elif event.button_index == MOUSE_BUTTON_LEFT:
			if not _captured and EXIT.has_point(_canvas.affine_inverse() * event.position):
				pause_requested.emit()
			elif not job.done():
				if not _captured and get_window().has_focus() and DisplayServer.get_name() != "headless":
					Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
					_captured = true
				if job.can_use():
					_act()
	elif event is InputEventMouseMotion and _captured:
		job.look(event.screen_relative * 0.0028)

func _fit_text(font: Font, value: String, pixels: int, width: float) -> int:
	var extent := font.get_string_size(value, HORIZONTAL_ALIGNMENT_LEFT, -1, pixels).x
	return maxi(1, floori(pixels * width / extent)) if extent > width else pixels

func _line(x: float, y: float, value: String, pixels: int, color := PALE, strong := false, width := 0) -> void:
	var font := _bold if strong else _font
	draw_string(font, Vector2(x, y), value, HORIZONTAL_ALIGNMENT_LEFT, -1, _fit_text(font, value, pixels, width) if width else pixels, color)

func _center(at: Vector2, value: String, pixels: int, color := PALE, strong := false, width := 0) -> void:
	var font := _bold if strong else _font
	draw_string(font, at - Vector2(340, 0), value, HORIZONTAL_ALIGNMENT_CENTER, 680, _fit_text(font, value, pixels, width) if width else pixels, color)

func _box(rect: Rect2, fill := BED, trim := LINE) -> void:
	draw_rect(rect, fill)
	draw_rect(rect, trim, false, 1.5)
	draw_line(rect.position, rect.position + Vector2(rect.size.x, 0), trim.lightened(0.18), 2.0)

func _ring(at: Vector2, radius: float, color: Color, width: float = 2) -> void:
	draw_circle(at, radius, color, false, width, true)

func _draw() -> void:
	if room == null:
		return
	draw_texture_rect(world.get_texture(), Rect2(Vector2.ZERO, size), false)
	draw_set_transform_matrix(_canvas)
	_ticket()
	_map()
	if not job.done():
		_sight()
		if _mobile:
			_thumbsticks()
		else:
			_instructions()
	else:
		_result()
	if _quote_time > 0 and not job.awaiting_input:
		_box(Rect2(615, 28, 630, 85), BED, _quote_tint)
		draw_rect(Rect2(615, 28, 5, 85), _quote_tint)
		_line(641, 57, _speaker.to_upper(), 17, _quote_tint, true)
		_line(641, 94, "“%s”" % _quote, 26, PALE, true, 581)
	draw_set_transform_matrix(Transform2D.IDENTITY)

func _ticket() -> void:
	_box(Rect2(44, 36, 454, 149))
	draw_rect(Rect2(44, 36, 6, 149), GOLD)
	_line(72, 71, "CANTINA    /    ORDER   %02d / 03" % mini(job.completed + 1, 3), 19, GOLD, true)
	_line(72, 119, job.objective() if not job.done() else "Shift ended", 35, PALE, true)
	var destination := "Table %02d" % (job.booth() + 1)
	var goods := "Stew" if job.dish() == Job.SOUP else "Ale" if job.dish() == Job.ALE else "Stew + ale"
	if job.task in [Job.Task.CLEAR, Job.Task.WASH]:
		goods = "Empties"
		destination = "Dish return"
	var route := "%s    /    %s" % [goods, destination]
	if job.done():
		route = "%d served    /    %d cleared" % [job.served, job.completed]
	_line(72, 158, route, 22, DIM)
	_box(Rect2(1272, 36, 328, 92))
	var left := ceili(Job.SEC - job.elapsed)
	_line(1293, 78, "%02d:%02d" % [left / 60, left % 60], 32, HOT if left <= 12 else PALE, true)
	_line(1294, 109, "TIME LEFT", 16, DIM, true)
	_line(1423, 76, "%d CR" % job.pay(), 25, GOLD, true)
	_line(1423, 106, "SPILLS   %d / 3" % job.strikes, 18, HOT if job.strikes > 0 else DIM, true)
	_box(EXIT)
	var leave := "PAUSE SHIFT" if _mobile else "PAUSE SHIFT    /    " + Keys.caption("pause")
	_center(EXIT.get_center() + Vector2(0, 8), leave, 20, PALE, true, 231)

func _point(at: Vector2) -> Vector2:
	return Vector2(1705, 862) + at * PLAN

func _map() -> void:
	_box(MAP, Color("#08161ef5"))
	var bussing := job.task in [Job.Task.CLEAR, Job.Task.WASH]
	var source := "GALLEY" if job.task == Job.Task.FOOD or (job.task == Job.Task.SERVE and job.loadout == Job.SOUP) else "BAR"
	if bussing:
		source = "TABLE %02d" % (job.clear_booth() + 1)
	_line(1554, 679, source if not job.done() else "PICK UP", 17, GOLD, true)
	var destination := "RETURN" if bussing else "BAR" if job.dropoff() == Job.BAR else "TABLE %02d" % (job.booth() + 1)
	_line(1744, 679, destination if not job.done() else "DELIVER", 17, ICE, true)
	draw_line(Vector2(1648, 672), Vector2(1720, 672), LINE, 2)
	draw_polyline(PackedVector2Array([Vector2(1712, 666), Vector2(1720, 672), Vector2(1712, 678)]), ICE, 2)
	_box(Rect2(1564, 702, 282, 320), Color("#162733"), Color("#496370"))
	for i in 3:
		var at := _point([Job.GALLEY, Job.HATCH, Job.BAR][i])
		_box(Rect2(at - Vector2(34, 36), Vector2(68, 27)), Color("#293d47"))
		_center(at - Vector2(0, 17), ["GALLEY", "DROP", "BAR"][i], 15, DIM, true)
	var goal := _point(job.target())
	var drop := _point(job.dropoff())
	if not job.done() and goal != drop:
		draw_dashed_line(goal, drop, Color("#68b9b8b6"), 1.7, 7)
	for i in Job.TABLES.size():
		var at := _point(Job.TABLES[i])
		var side := -1 if i % 2 == 0 else 1
		draw_rect(Rect2(at + Vector2(-45 if side < 0 else 22, -24), Vector2(23, 48)), Color("#5e514b"))
		draw_circle(at, 16, Color("#283c47"))
		_ring(at, 16, LINE)
		_center(at + Vector2(0, 6), str(i + 1), 17, PALE, true)
	if not job.done():
		if goal != drop:
			_ring(drop, 11 if bussing else 22, ICE, 3)
		var radius := 11.0 if job.target().y < -5.0 else 22.0
		_ring(goal, radius if reduce else radius + 2 * sin(_clock * 6), GOLD if goal != drop else ICE, 3)
		draw_dashed_line(_point(job.position), goal, Color("#ffcb7cbb") if goal != drop else Color("#82e5dfbb"), 2, 5)
	for i in job.guests.size():
		var at := _point(job.guests[i])
		draw_circle(at, 5.2, HOT)
		if job.contact_remaining(i) > 0:
			_ring(at, 10, HOT if job.contact_load else GOLD, 2.5)
		if job.loadout and job.guests[i].distance_to(job.position) < 1.65:
			_ring(at, PLAN * Job.GUEST_CLEARANCE, HOT, 2)
		draw_line(at, at - Vector2(sin(job.headings[i]), cos(job.headings[i])) * 11, HOT, 2)
	var player := _point(job.position)
	var dir := job.forward()
	var cone := PackedVector2Array([player, player + dir.rotated(-0.63) * 27, player + dir.rotated(0.63) * 27])
	draw_colored_polygon(cone, Color("#b3f0ff55"))
	draw_circle(player, 8, DARK)
	draw_colored_polygon(PackedVector2Array([player + dir * 14, player + dir.rotated(2.38) * 11, player + dir.rotated(-2.38) * 11]), Color.WHITE)

# A distant marker should never cover the face of a guest in the aisle.
func _blocked(goal: Vector2) -> bool:
	var dir := job.position.direction_to(goal)
	var reach := job.position.distance_to(goal)
	for guest in job.guests:
		var delta := guest - job.position
		var depth := delta.dot(dir)
		if depth > 0.0 and depth < minf(reach, 2.6) and absf(delta.cross(dir)) < 0.23 + depth * 0.14:
			return true
	return false

func _sight() -> void:
	var center := Vector2(960, 540)
	var goal := job.target()
	var at := Vector3(goal.x, 1.90 if absf(goal.x) > 4 else 1.22, goal.y)
	var camera := room.camera
	var shown := job.can_use() or _blocked(goal)
	var tint := ICE if job.target() == job.dropoff() else GOLD
	if not shown and not camera.is_position_behind(at):
		var point := _canvas.affine_inverse() * (camera.unproject_position(at) * size / Vector2(world.size))
		shown = Rect2(104, 221, 1700, 665).has_point(point) and not MAP.grow(90).has_point(point)
		if shown:
			var box := Rect2(point + Vector2(-96, 25), Vector2(192, 40))
			_box(box, DARK, tint)
			_center(point + Vector2(0, 52), "%s  /  %.1f m" % [job.landmark(), job.position.distance_to(goal)], 17, tint, true)
			var r := 13.0 if reduce else 13 + 2 * sin(_clock * 5)
			var shape := PackedVector2Array([point+Vector2.UP*r, point+Vector2.RIGHT*r, point+Vector2.DOWN*r, point+Vector2.LEFT*r, point+Vector2.UP*r])
			draw_polyline(shape, DARK, 7, true)
			draw_polyline(shape, tint, 3, true)
	if not shown:
		var side := 1 if job.forward().angle_to(job.position.direction_to(goal)) >= 0.0 else -1
		var arrow := center + Vector2(279 * side, 0)
		var points := PackedVector2Array([arrow+Vector2(-12 * side,-14), arrow, arrow+Vector2(-12 * side,14)])
		draw_polyline(points, DARK, 8, true)
		draw_polyline(points, tint, 4, true)
	if job.can_use():
		var button := "TAP" if _mobile else "LMB  /  " + Keys.caption("secondary")
		var label := button + "     " + job.objective()
		_box(ACTION_PROMPT, DARK, tint)
		_center(Vector2(960, 249), label, 23, tint, true, 536)
	elif job.recovery <= 0.0:
		draw_circle(center, 3, PALE)
		_ring(center, 9, Color("#102232c0"), 2.5)
		_ring(center, 9, Color("#f3ffffc4"), 1.3)
	if job.awaiting_input:
		_box(Rect2(678, 126, 564, 57), DARK, GOLD)
		_center(Vector2(960, 162), "Shift paused    /    Move or turn to resume", 21, GOLD, true)
	elif job.message_time > 0.0:
		var ink := HOT if job.recovery > 0.1 else ICE
		_box(Rect2(678, 126, 564, 57), DARK, ink)
		_center(Vector2(960, 162), job.message, 22, ink, true)

func _instructions() -> void:
	if job.loadout or (job.started and job.elapsed > 10.0):
		return
	_box(Rect2(44, 939, 615, 99))
	var look := "Aim with mouse   /   RMB to release" if _captured else "Click to look"
	if not _captured and _arrows.x and _arrows.y:
		look += "   /   ← → Turn"
	_line(66, 979, "%s   Move    /    %s" % [Keys.movement_caption(), look], 21, PALE, true, 571)
	_line(66, 1013, "Click or %s to serve. Watch red dots on the map." % Keys.caption("secondary"), 20, DIM, false, 571)

func _thumbsticks() -> void:
	draw_circle(START_STICK, 124, Color("#09182194"))
	_ring(START_STICK, 124, DIM)
	draw_circle(START_STICK + _stick * 91, 36, ICE)
	draw_circle(USE, 84, BED)
	_ring(USE, 84, ICE if job.can_use() else DIM, 3)
	var action: String = ["PICK UP", "PICK UP", "SERVE", "CLEAR", "RETURN"][job.task]
	_center(USE + Vector2(0, 8), action, 22, ICE, true)
	if not job.started:
		_box(Rect2(644, 930, 605, 72), DARK)
		_center(Vector2(946, 975), "Use the stick to walk. Drag to look around.", 23)

func _result() -> void:
	draw_rect(Rect2(Vector2.ZERO, SIZE), Color("#02091382"))
	_box(Rect2(593, 412, 734, 256), BED, GOLD)
	var reason := "All clear" if job.completed == 3 else ("Dismissed" if job.strikes >= Job.STRIKES else "Time’s up")
	_center(Vector2(960, 471), "END OF SHIFT", 20, DIM, true)
	_center(Vector2(960, 544), reason, 51, PALE, true)
	_center(Vector2(960, 612), "Take home   %d CR" % job.pay(), 32, GOLD, true)
