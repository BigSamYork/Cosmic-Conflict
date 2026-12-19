extends Control
## A first-person floor shift. The outer station owns settlement and the
## service clock. This scene reports only checkpoint data and one payout.
signal checkpoint(state: Dictionary)
signal finished(credits: int)
signal pause_requested

const Rules := preload("res://scripts/hallway_rules.gd")
const Room := preload("res://scripts/hallway_room.gd")
const Sound := preload("res://scripts/hallway_audio.gd")
const Keys := preload("res://scripts/pilot_bindings.gd")
const Touch := preload("res://scripts/android_flight_controls.gd")
const FontKit := preload("res://scripts/flight_console_theme.gd")
const FRAME := Vector2(1920, 1080)
const EXIT := Rect2(1655, 35, 230, 70)
const STICK := Vector2(198, 876)
const SCRUB := Vector2(1706, 866)
const CENTER := Rect2(1554, 599, 312, 73)
const PALE := Color("#f2f7fa")
const SOFT := Color("#abc3cf")
const MINT := Color("#72e8d6")
const GOLD := Color("#ffc374")
const HOT := Color("#ff8568")
const PANEL := Color("#091822ed")
const EDGE := Color("#57717c")

var job: Rules
var room := Room.new()
var world := SubViewport.new()
var sound := Sound.new()
var _canvas := Transform2D.IDENTITY
var _bold := FontKit.typeface(0.78)
var _font := ThemeDB.fallback_font
var _touch := OS.has_feature("mobile")
var _move_id := -1
var _turn_id := -1
var _stick := Vector2.ZERO
var _captured := false
var _key := false
var _mouse := false
var _latched := false
var _suspended := false
var _wait_release := false
var _sent := false
var _since_save := 0.0
var _leave_after := 2.45
var _receipt := 0.0
var _arrows := Vector4.ZERO

func setup(_kind: String, seed_value: int, reduced_effects := false, state := {}) -> void:
	job = Rules.new(seed_value, state)
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	for i in 4:
		var code: Key = [KEY_LEFT, KEY_RIGHT, KEY_UP, KEY_DOWN][i]
		_arrows[i] = 1.0 if Keys.spare(code) else 0.0
	world.own_world_3d = true
	world.gui_disable_input = true
	world.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	VectorArt.configure_viewport(world, VectorArt.graphics_quality)
	if VectorArt.graphics_quality > 0:
		world.scaling_3d_scale = 1.0
	add_child(world)
	_fit()
	resized.connect(_fit)
	get_viewport().size_changed.connect(_fit)
	world.add_child(room)
	room.setup(job, reduced_effects)
	add_child(sound)
	sound.open(job)
	_checkpoint()
	queue_redraw()

func _fit() -> void:
	var safe := Touch.safe_bounds(get_viewport(), size)
	var k := minf(safe.size.x / FRAME.x, safe.size.y / FRAME.y)
	_canvas = Transform2D(Vector2.RIGHT * k, Vector2.DOWN * k, safe.get_center() - FRAME * k * 0.5)
	var pixels := Vector2(get_viewport().get_texture().get_size())
	var maximum := 1280.0 if VectorArt.graphics_quality == 0 or OS.has_feature("mobile") else 1920.0
	if pixels.x > 0 and pixels.y > 0:
		world.size = Vector2i(pixels * minf(1.0, maximum / pixels.x))
	queue_redraw()

func elapsed_seconds() -> float:
	return job.elapsed if job else 0.0

func snapshot() -> Dictionary:
	return job.snapshot() if job else {}

func _checkpoint() -> void:
	if job and not _sent and is_inside_tree():
		_since_save = 0.0
		checkpoint.emit(snapshot())

func _clock_out() -> void:
	if _sent:
		return
	_sent = true
	_release_mouse()
	sound.stop()
	finished.emit(job.pay())

func _release_mouse() -> void:
	if _captured:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_captured = false
	_mouse = false

func _notification(what: int) -> void:
	if what in [NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_DISABLED]:
		_suspended = true
		sound.pause(true)
		if job and not job.done():
			job.awaiting_input = true
			job.running = false
			job.moving = false
	elif can_process() and what in [NOTIFICATION_APPLICATION_FOCUS_IN, NOTIFICATION_APPLICATION_RESUMED, NOTIFICATION_ENABLED]:
		if _suspended:
			_suspended = false
			_wait_release = _held()
	if what in [NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_APPLICATION_PAUSED,
			NOTIFICATION_WM_CLOSE_REQUEST, NOTIFICATION_EXIT_TREE, NOTIFICATION_DISABLED]:
		_release_mouse()
		_key = false
		_latched = false
		_stick = Vector2.ZERO
		_move_id = -1
		_turn_id = -1
		if what != NOTIFICATION_EXIT_TREE:
			_checkpoint()
			queue_redraw()

func _held() -> bool:
	return not Input.get_vector("strafe_left", "strafe_right", "strafe_up", "strafe_down").is_zero_approx() \
		or not Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down").is_zero_approx() \
		or Input.is_action_pressed("primary") or Input.is_action_pressed("secondary")

func _process(delta: float) -> void:
	if not job or _sent or _suspended:
		return
	var axis := Input.get_vector("strafe_left", "strafe_right", "strafe_up", "strafe_down")
	var turn := Input.get_action_strength("ui_right") * _arrows.y - Input.get_action_strength("ui_left") * _arrows.x
	axis.y += Input.get_action_strength("ui_down") * _arrows.w - Input.get_action_strength("ui_up") * _arrows.z
	if _wait_release:
		_wait_release = _held()
		axis = Vector2.ZERO
		turn = 0.0
	job.look(Vector2(turn * delta * 2.07, 0.0))
	advance(delta, axis + _stick, _mouse or _key or _latched)

func advance(delta: float, axis := Vector2.ZERO, motor := false) -> void:
	if _sent or _suspended:
		return
	if job.done():
		_release_mouse()
		_leave_after -= delta
		if _leave_after <= 0:
			_clock_out()
			return
	else:
		var count := job.completed
		var strikes := job.strikes
		var before := job.elapsed
		job.advance(delta, axis, motor)
		var hit := job.strikes > strikes
		var paid := job.completed > count
		if hit or paid:
			_latched = false
		if not job.awaiting_input:
			_receipt = 1.5 if paid else maxf(0, _receipt - delta)
		_since_save += job.elapsed - before
		sound.advance(job, delta, paid, hit)
		if _since_save >= 4.99999 or paid or hit or job.done():
			_checkpoint()
	room.refresh(job, delta)
	queue_redraw()

func _forward() -> void:
	job.look(Vector2(-job.yaw, job.pitch + 0.394))

func _input(event: InputEvent) -> void:
	if _sent or _suspended or job == null or not is_visible_in_tree():
		return
	get_viewport().set_input_as_handled()
	if event is InputEventKey or event is InputEventAction or event is InputEventJoypadButton:
		if Keys.menu_cancel(event):
			pause_requested.emit()
		elif job.done() and event.is_action_pressed("ui_accept"):
			_clock_out()
		elif event.is_action_released("primary"):
			_key = false
		elif not _wait_release:
			if event.is_action_pressed("primary"):
				_key = true
				_latched = false
			elif event.is_action_pressed("secondary"):
				_latched = not _latched
			elif event.is_action_pressed("surface_use"):
				_forward()
	elif event is InputEventScreenTouch:
		_touch = true
		_release_mouse()
		var at: Vector2 = _canvas.affine_inverse() * event.position
		if not event.pressed or event.canceled:
			if event.index == _move_id:
				_move_id = -1
				_stick = Vector2.ZERO
			if event.index == _turn_id:
				_turn_id = -1
		elif EXIT.has_point(at):
			pause_requested.emit()
		elif at.distance_to(SCRUB) < 127:
			_latched = not _latched
		elif CENTER.has_point(at):
			_forward()
		elif at.distance_to(STICK) < 178 and _move_id < 0:
			_move_id = event.index
			_stick = ((at - STICK) / 104).limit_length()
		elif _turn_id < 0:
			_turn_id = event.index
	elif event is InputEventScreenDrag:
		if event.index == _move_id:
			_stick = ((_canvas.affine_inverse() * event.position - STICK) / 104).limit_length()
		elif event.index == _turn_id:
			job.look(event.relative * 0.004)
	elif event is InputEventMouseButton and event.device != InputEvent.DEVICE_ID_EMULATION and not OS.has_feature("mobile"):
		_touch = false
		if event.pressed and event.button_index == MOUSE_BUTTON_RIGHT:
			_release_mouse()
		elif event.button_index == MOUSE_BUTTON_LEFT:
			if event.pressed and not _captured and EXIT.has_point(_canvas.affine_inverse() * event.position):
				pause_requested.emit()
			elif not job.done():
				if event.pressed and not _captured and get_window().has_focus() and DisplayServer.get_name() != "headless":
					Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
					_captured = true
				_mouse = event.pressed
				_latched = false
	elif event is InputEventMouseMotion and _captured:
		job.look(event.screen_relative * 0.0025)

func _panel(rect: Rect2, accent := EDGE) -> void:
	draw_rect(rect, PANEL)
	draw_rect(rect, EDGE, false, 1.5)
	draw_line(rect.position, rect.position + Vector2.RIGHT * rect.size.x, accent, 3)

func _text(x: float, y: float, value: String, pixels: int, color: Color, width: int, strong := true, center := false) -> void:
	var face := _bold if strong else _font
	var extent := face.get_string_size(value, HORIZONTAL_ALIGNMENT_LEFT, -1, pixels).x
	if extent > width:
		pixels = maxi(1, floori(pixels * width / extent))
	draw_string(face, Vector2(x, y), value, HORIZONTAL_ALIGNMENT_CENTER if center else HORIZONTAL_ALIGNMENT_LEFT, width, pixels, color)

func _draw() -> void:
	if not job:
		return
	draw_texture_rect(world.get_texture(), Rect2(Vector2.ZERO, size), false)
	draw_set_transform_matrix(_canvas)
	_dashboard()
	if job.done():
		_results()
	else:
		_map()
		if _touch:
			_controls()
		else:
			_help()
		_notice()
	draw_set_transform_matrix(Transform2D.IDENTITY)

func _dashboard() -> void:
	var bay := mini(job.completed, Rules.BAYS - 1)
	var status := "BAY  %02d / 03" % (bay + 1)
	_panel(Rect2(36, 35, 456, 155), GOLD)
	_text(59, 72, "CONCOURSE     /     " + status, 21, GOLD, 409)
	var order: String = "Scrub " + Rules.NAMES[job.kinds[bay]].to_lower() if not job.done() else "Shift ended"
	_text(59, 119, order, 34, PALE, 318)
	_text(391, 118, "%d%%" % floori(job.progress() * 100.0), 26, MINT, 82)
	draw_rect(Rect2(59, 144, 409, 16), Color("#24414d"))
	draw_rect(Rect2(59, 144, 409 * job.progress(), 16), MINT)
	_panel(Rect2(1321, 35, 314, 129))
	var t := ceili(Rules.SEC - job.elapsed)
	_text(1344, 84, "%02d:%02d" % [t / 60, t % 60], 35, HOT if t < 15 else PALE, 127)
	_text(1503, 82, "%d CR" % job.pay(), 29, GOLD, 106)
	_text(1345, 134, "INCIDENTS", 21, SOFT, 138)
	for i in Rules.STRIKES:
		draw_rect(Rect2(1499 + 38 * i, 116, 29, 16), HOT if i < job.strikes else EDGE)
	_panel(EXIT)
	_text(EXIT.position.x + 8, 78, "PAUSE SHIFT" if _touch else "PAUSE    " + Keys.caption("pause"), 21, PALE, 214, true, true)

func _map() -> void:
	var start := Vector2(1555, 235 if _touch else 734)
	var board := Rect2(start, Vector2(330, 307))
	_panel(board, MINT)
	var offset := job.head() - job.target()
	var contact := job.running and job.cleaning
	_text(start.x + 19, start.y + 37, "SCRUBBING" if contact else "COVERAGE", 21, MINT if contact else SOFT, 206)
	_text(start.x + 234, start.y + 37, "%.1f m" % offset.length(), 22, PALE, 84)
	var origin := board.get_center() + Vector2.DOWN * 19
	# Pull back just enough to show the pads before they touch the spill.
	# In the next aisle the arrow indicates approach instead of contact.
	var scale_factor := minf(71.0, minf(134.0 / (absf(offset.x) + 0.59), 99.0 / (absf(offset.y) + 0.59)))
	var distant := scale_factor < 22
	scale_factor = maxf(scale_factor, 22.0)
	draw_rect(Rect2(origin - Rules.AREA * scale_factor * 0.5, Rules.AREA * scale_factor), Color("#183340"))
	for i in job.dirt.size():
		var point := origin + (job.cell(i) - job.target()) * scale_factor
		if job.dirt[i] > 0.004:
			var span := Rules.STEP * scale_factor - 1.4
			draw_rect(Rect2(point - Vector2.ONE * (span * 0.5), Vector2.ONE * span), GOLD.darkened(0.27 * (1 - job.dirt[i])))
		elif i % Rules.WIDTH in [0, Rules.WIDTH - 1] or i < Rules.WIDTH or i >= Rules.WIDTH * (Rules.HEIGHT - 1):
			draw_circle(point, 1.8, EDGE)
	var pos := origin + offset * scale_factor
	if distant:
		pos = origin + offset.normalized() * 87
		draw_dashed_line(pos, origin, MINT, 2.0, 7.0)
		draw_circle(pos, 6.0, PALE)
		draw_line(pos, pos + job.forward() * 14, PALE, 3.0)
		_text(start.x + 17, start.y + 290, "MOVE TO THE MARKED BAY", 18, GOLD, 296, true, true)
		return
	var axle := Vector2.RIGHT.rotated(job.yaw) * Rules.HUB * scale_factor
	for side in [-1, 1]:
		draw_circle(pos + axle * side, Rules.PAD * scale_factor, Color("#54eddf52"))
		draw_circle(pos + axle * side, Rules.PAD * scale_factor, MINT if job.running else PALE, false, 3, true)
	draw_line(pos, pos + job.forward() * 31, PALE, 3.2)
	if offset.length() > 1.82:
		draw_dashed_line(pos, origin, MINT, 2.0, 7.0)
	_text(start.x + 17, start.y + 290, "GOLD   /   REMAINING DIRT", 18, GOLD, 296, true, true)

func _help() -> void:
	var ready := job.awaiting_input
	var box := Rect2(36, 831 if ready else 881, 455, 210 if ready else 160)
	_panel(box, MINT if ready else EDGE)
	var base := box.position.y
	if ready:
		_text(58, base + 40, "MOVE TO RESUME" if job.elapsed > 0 else "MOVE TO START", 24, MINT, 409)
		base += 49
	_text(58, base + 34, Keys.movement_caption() + "   Move     /     Mouse   Look", 22, PALE, 408)
	_text(58, base + 68, "LMB or %s   Scrub     /     %s   Toggle" % [Keys.caption("primary"), Keys.caption("secondary")], 22, PALE, 408)
	_text(58, base + 102, "%s   Face forward     /     RMB   Cursor" % Keys.caption("surface_use"), 21, SOFT, 408, false)
	_text(58, base + 136, "Release the motor to cool it.", 21, SOFT, 408, false)

func _controls() -> void:
	draw_circle(STICK, 141, PANEL)
	draw_circle(STICK, 127, EDGE, false, 3.0, true)
	draw_circle(STICK + _stick * 88, 50, MINT if _move_id >= 0 else SOFT)
	draw_circle(SCRUB, 119, PANEL)
	draw_circle(SCRUB, 111, HOT if _latched else MINT, false, 4.0, true)
	_text(SCRUB.x - 100, SCRUB.y + 10, "STOP" if _latched else "SCRUB", 31, PALE, 200, true, true)
	_panel(CENTER)
	_text(CENTER.position.x, CENTER.position.y + 45, "FACE FORWARD", 23, PALE, 312, true, true)

func _notice() -> void:
	var message := ""
	var ink := MINT
	if job.awaiting_input and _touch:
		message = "Stick to move    /    Drag to look    /    Tap to scrub"
	elif job.lockout > 0.0:
		ink = HOT
		message = "%s    /    %.1f s" % [job.last_incident if job.last_incident else "Safety stop", job.lockout]
	elif job.heat > 0.76:
		ink = HOT
		message = "Motor hot    /    Stop scrubbing to cool"
	elif _receipt > 0:
		message = "Bay %02d clean    +3 CR" % job.completed
	else:
		for i in Rules.LANES.size():
			var gap: float = job.position.y - Rules.LANES[i]
			if absf(gap) > 3.86 or (absf(gap) > 0.83 and gap * (job.target().y - Rules.LANES[i]) > 0.0):
				continue
			var clear := job.safe_to_cross(i, job.position.x)
			ink = MINT if clear else HOT
			message = "Lane clear    /    Cross at walking speed" if clear else "Wait for the cart and escort"
			break
		if message.is_empty() and job.head().distance_to(job.target()) > 2.36 and not job.awaiting_input:
			var angle := job.forward().angle_to(job.head().direction_to(job.target()))
			message = "Bay %02d    /    %.1f m" % [job.completed + 1, job.head().distance_to(job.target())]
			if absf(angle) > 0.51:
				message = ("Turn left    /    " if angle < 0 else "Turn right    /    ") + message
	if not message.is_empty():
		_panel(Rect2(641, 205, 638, 61), ink)
		_text(654, 244, message, 24, ink, 612, true, true)

func _results() -> void:
	_panel(Rect2(603, 376, 714, 281), GOLD)
	var title := "All bays clean" if job.completed == 3 else "Safety stop" if job.strikes == 3 else "Time’s up"
	_text(633, 460, title, 43, PALE, 654, true, true)
	_text(633, 539, "Bays clean    %d / 3       Incidents    %d / 3" % [job.completed, job.strikes], 28, SOFT, 654, false, true)
	_text(633, 610, "+%d CR" % job.pay(), 38, GOLD, 654, true, true)
