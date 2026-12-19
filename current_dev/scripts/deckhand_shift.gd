extends Control
## The station settles completed loads on clock-out. Neither the crane
## controls nor the room renderer owns a reference to the pilot's wallet.
signal checkpoint(state: Dictionary)
signal finished(credits: int)
signal pause_requested

const Job := preload("res://scripts/deckhand_rules.gd")
const Sound := preload("res://scripts/deckhand_audio.gd")
const Bay := preload("res://scripts/deckhand_bay.gd")
const Keys := preload("res://scripts/pilot_bindings.gd")
const Touch := preload("res://scripts/android_flight_controls.gd")
const ThemeKit := preload("res://scripts/flight_console_theme.gd")
const FRAME := Vector2(1920, 1080)
const EXIT := Rect2(1666, 32, 218, 65)
const STICK := Vector2(192, 894)
const USE := Vector2(1734, 914)
const PAPER := Color("#eff9ff")
const DIM := Color("#aac2d0")
const GOLD := Color("#ffbf5f")
const CYAN := Color("#73e4ff")
const GOOD := Color("#68f4ac")
const WARN := Color("#ff896d")
const INK := Color("#07131de8")
const EDGE := Color("#496875")

var job: Job
var room := Bay.new()
var sound := Sound.new()
var world := SubViewport.new()
var _canvas := Transform2D.IDENTITY
var _font := ThemeDB.fallback_font
var _bold := ThemeKit.typeface(0.82)
var _mobile := OS.has_feature("mobile")
var _stick := Vector2.ZERO
var _finger := -1
var _sent := false
var _suspended := false
var _wait_for_release := false
var _next_save := 5.0
var _leave_after := 2.6
var _last_lock := -1.0
var _arrows := Vector4.ONE
var _reduce := false

func setup(_kind: String, seed_value: int, reduced_effects := false, state := {}) -> void:
	_reduce = reduced_effects
	job = Job.new(seed_value, state)
	_next_save = job.elapsed + 5.0
	_arrows = Vector4(int(Keys.spare(KEY_LEFT)), int(Keys.spare(KEY_RIGHT)), int(Keys.spare(KEY_UP)), int(Keys.spare(KEY_DOWN)))
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	world.own_world_3d = true
	world.gui_disable_input = true
	world.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	var high_quality := not _mobile and VectorArt.graphics_quality > 0
	if high_quality:
		world.msaa_3d = Viewport.MSAA_2X
		world.positional_shadow_atlas_size = 2048
	add_child(world)
	_fit()
	resized.connect(_fit)
	world.add_child(room)
	room.setup(job, _reduce, high_quality)
	add_child(sound)
	sound.open(job)
	_wait_for_release = not _keys().is_zero_approx()
	queue_redraw()
	_checkpoint()

func snapshot() -> Dictionary:
	return job.snapshot() if job else {}

func elapsed_seconds() -> float:
	return job.elapsed if job else 0.0

func _fit() -> void:
	var area := Touch.safe_bounds(get_viewport(), size)
	var k := minf(area.size.x / FRAME.x, area.size.y / FRAME.y)
	_canvas = Transform2D(Vector2.RIGHT * k, Vector2.DOWN * k, area.get_center() - FRAME * k * 0.5)
	var scale_3d := clampf(get_viewport().get_screen_transform().get_scale().x, 0.4, 1.0)
	world.size = Vector2i(size * (minf(scale_3d, 0.72) if _mobile else scale_3d))

func _checkpoint() -> void:
	if job and not _sent and is_inside_tree():
		checkpoint.emit(job.snapshot())

func _clock_out() -> void:
	if _sent:
		return
	_sent = true
	sound.stop()
	finished.emit(job.pay())

func _keys() -> Vector2:
	var input := Input.get_vector("strafe_left", "strafe_right", "strafe_up", "strafe_down")
	var arrows := Vector2(Input.get_action_strength("ui_right") * _arrows.y - Input.get_action_strength("ui_left") * _arrows.x,
		Input.get_action_strength("ui_down") * _arrows.w - Input.get_action_strength("ui_up") * _arrows.z)
	return (input + arrows).limit_length()

func _process(delta: float) -> void:
	if _sent or _suspended or not job:
		return
	if job.done():
		sound.drive(job, delta)
		_leave_after -= delta
		if _leave_after <= 0:
			_clock_out()
		return
	var axis := _keys()
	if _wait_for_release:
		_wait_for_release = not axis.is_zero_approx()
		axis = Vector2.ZERO
	var attached := job.attached()
	var carrying := job.carrying
	var locked := job.ready()
	job.advance(delta, axis + _stick)
	sound.pause(job.awaiting_input)
	sound.drive(job, delta)
	if attached != job.attached():
		sound.cue("docking_latch" if job.attached() else "station_departure", -9.5, 1.05, true)
	if carrying and not job.carrying:
		sound.cue("ground_victory" if job.done() else "market_purchase", -11.0)
	elif job.ready() and not locked and job.elapsed - _last_lock > 0.72:
		_last_lock = job.elapsed
		sound.cue("blockade_exit", -15.0, 1.32)
	if job.done() or attached != job.attached() or carrying != job.carrying or job.elapsed >= _next_save - 0.00001:
		_next_save = job.elapsed + 5.0
		_checkpoint()
	room.refresh(job)
	queue_redraw()

func _act() -> void:
	if job.done():
		_clock_out()
		return
	sound.pause(false)
	var active := job.cycle > 0 or job.lockout > 0 or job.awaiting_input
	var starting := not job.started or job.awaiting_input
	var faults := job.strikes
	var engaged := job.interact()
	if engaged:
		sound.cue("ui_click", -10.0)
	elif job.strikes != faults:
		sound.cue("systems_denied", -11.0)
	elif not active:
		sound.cue("ui_denied", -16.0)
	room.refresh(job)
	queue_redraw()
	if starting or engaged or job.strikes != faults:
		_checkpoint()

func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		_checkpoint()
	elif what in [NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_DISABLED]:
		_suspended = true
		_finger = -1
		_stick = Vector2.ZERO
		if job:
			sound.pause(true)
			job.awaiting_input = job.started and not job.done()
			_checkpoint()
			queue_redraw()
	elif _suspended and can_process() and what in [NOTIFICATION_APPLICATION_RESUMED, NOTIFICATION_APPLICATION_FOCUS_IN, NOTIFICATION_ENABLED]:
		_suspended = false
		_wait_for_release = not _keys().is_zero_approx()
		if job:
			sound.pause(job.awaiting_input)

func _pointer(id: int, screen: Vector2, pressed: bool) -> void:
	var at := _canvas.affine_inverse() * screen
	if not pressed:
		if id == _finger:
			_finger = -1
			_stick = Vector2.ZERO
	elif EXIT.has_point(at):
		pause_requested.emit()
	elif job.done():
		_clock_out()
	elif at.distance_to(STICK) < 166 and _finger == -1:
		_finger = id
		_drag(id, screen)
	elif at.distance_to(USE) < 119 or id == -2:
		_act()

func _drag(id: int, screen: Vector2) -> void:
	if id == _finger:
		var displacement := _canvas.affine_inverse() * screen - STICK
		_stick = (displacement / 95.0).limit_length() if displacement.length() > 12 else Vector2.ZERO

func _input(event: InputEvent) -> void:
	if not job or _suspended or _sent or not is_visible_in_tree():
		return
	get_viewport().set_input_as_handled()
	if event is InputEventKey or event is InputEventAction or event is InputEventJoypadButton:
		if Keys.menu_cancel(event):
			pause_requested.emit()
		elif job.done() and event.is_action_pressed("ui_accept"):
			_clock_out()
		elif event.is_action_pressed("secondary") or event.is_action_pressed("surface_use") or event.is_action_pressed("primary"):
			_act()
	elif event is InputEventScreenTouch:
		_mobile = true
		_pointer(event.index, event.position, event.pressed and not event.canceled)
	elif event is InputEventScreenDrag:
		_drag(event.index, event.position)
	elif event is InputEventMouseButton and event.device != InputEvent.DEVICE_ID_EMULATION and event.button_index == MOUSE_BUTTON_LEFT:
		_pointer(-2, event.position, event.pressed)
	elif event is InputEventMouseMotion and _finger == -2:
		_drag(-2, event.position)

func _text(at: Vector2, value: String, pixels: int, tint: Color, width: float, center := false, heavy := true) -> void:
	var face := _bold if heavy else _font
	var length := face.get_string_size(value, HORIZONTAL_ALIGNMENT_LEFT, -1, pixels).x
	if length > width:
		pixels = maxi(1, floori(pixels * width / length))
	if center:
		at.x -= width * 0.5
	draw_string(face, at, value, HORIZONTAL_ALIGNMENT_CENTER if center else HORIZONTAL_ALIGNMENT_LEFT, width, pixels, tint)

func _panel(box: Rect2, edge := EDGE, fill := INK) -> void:
	var a := box.position
	var b := box.end
	var points := PackedVector2Array([a + Vector2(10, 0), Vector2(b.x, a.y), b - Vector2(0, 11),
		b - Vector2(11, 0), Vector2(a.x, b.y), a + Vector2(0, 10), a + Vector2(10, 0)])
	draw_colored_polygon(points, fill)
	draw_polyline(points, edge, 1.8, true)

func _draw() -> void:
	if not job or not is_instance_valid(room):
		return
	draw_texture_rect(world.get_texture(), Rect2(Vector2.ZERO, size), false)
	draw_set_transform_matrix(_canvas)
	_status()
	if job.done():
		_result()
	else:
		_alignment()
		_dashboard()
	draw_set_transform_matrix(Transform2D.IDENTITY)

func _status() -> void:
	var tint: Color = Job.TINT[job.cargo()]
	_panel(Rect2(36, 32, 457, 117))
	draw_rect(Rect2(36, 47, 6, 87), tint)
	_text(Vector2(66, 70), "GANTRY   07     /     LOAD   %02d   OF   03" % mini(job.completed + 1, 3), 21, tint, 405)
	var verb := "Lower" if job.carrying else "Lift"
	var task := "%s %s   •   %s" % [verb, Job.LABELS[job.cargo()], Job.FREIGHT[job.cargo()]]
	_text(Vector2(65, 122), "Shift ended" if job.done() else task, 36, PAPER, 404)
	_panel(Rect2(1277, 32, 368, 117))
	var seconds := ceili(Job.SEC - job.elapsed)
	_text(Vector2(1303, 84), "%d:%02d" % [seconds / 60, seconds % 60], 42, WARN if seconds < 16 else PAPER, 143)
	_text(Vector2(1489, 84), "%02d CR" % job.pay(), 34, GOLD, 139)
	_text(Vector2(1303, 127), "FAULTS", 20, DIM, 98)
	for i in Job.STRIKES:
		draw_rect(Rect2(1406 + i * 70, 111, 57, 14), WARN if job.strikes > i else EDGE)
	_panel(EXIT, EDGE)
	_text(Vector2(EXIT.get_center().x, 74), "Pause shift", 26, PAPER, EXIT.size.x - 26, true)

func _point(point: Vector2, height: float) -> Vector2:
	var projection := room.camera.unproject_position(Vector3(point.x, height, point.y))
	return _canvas.affine_inverse() * (projection * size / Vector2(world.size))

func _alignment() -> void:
	var goal := job.target()
	var kit_height := Bay.Kit.DOCK if job.carrying else Bay.Kit.RACK + Bay.Kit.HEIGHT
	var target := _point(goal, kit_height)
	var hook := _point(job.hook(), kit_height)
	var top := _point(job.hook(), Bay.TRAVEL_HEIGHT - (Bay.Kit.HEIGHT if job.carrying else 0.0))
	var tint := GOOD if job.ready() or job.cycle else GOLD
	var pad := Vector2(1.28, 1.02)
	# A nearby cargo box can pass in front of a more distant berth.
	# Never paint that berth's letter over the suspended container.
	var offset := (target - top).abs()
	var show_letter := job.carrying and job.cycle == 0 and target.distance_to(hook) > 56 \
		and (offset.x > 149 or offset.y > 120)
	if show_letter:
		draw_circle(target, 22, INK)
		_text(target + Vector2(0, 10), Job.LABELS[job.cargo()], 28, Job.TINT[job.cargo()], 40, true)
	for sign_x: float in [-1, 1]:
		for sign_y: float in [-1, 1]:
			var corner := _point(goal + pad * Vector2(sign_x, sign_y), kit_height)
			var across := _point(goal + pad * Vector2(sign_x * 0.69, sign_y), kit_height)
			var along := _point(goal + pad * Vector2(sign_x, sign_y * 0.51), kit_height)
			var points := PackedVector2Array([across, corner, along])
			draw_polyline(points, INK, 10, true)
			draw_polyline(points, tint, 5, true)
	if job.cycle > 0:
		draw_arc(target, 34, -PI * 0.5, -PI * 0.5 + TAU, 56, INK, 11, true)
		draw_arc(target, 34, -PI * 0.5, -PI * 0.5 + TAU * job.progress(), 56, GOOD, 6, true)
		return
	if hook.distance_to(target) > (70.0 if show_letter else 42.0):
		var dir := hook.direction_to(target)
		var tip := target - dir * (26.0 if show_letter else 0.0)
		var end := tip - dir * 17
		draw_dashed_line(hook + dir * 17, end, INK, 6.0, 10)
		draw_dashed_line(hook + dir * 17, end, GOLD, 3.0, 10)
		draw_colored_polygon(PackedVector2Array([tip, end + dir.orthogonal() * 9, end - dir.orthogonal() * 9]), GOLD)
	draw_line(top, hook, INK, 5.0, true)
	draw_line(top, hook, CYAN, 2.5, true)
	draw_circle(hook, 19, INK)
	draw_circle(hook, 15, GOOD if job.ready() else CYAN, false, 3.0, true)
	draw_circle(hook, 5, PAPER, true, -1, true)

func _result() -> void:
	_panel(Rect2(550, 373, 820, 323))
	var heading := "All freight secured" if job.completed == 3 else "Safety cutoff" if job.strikes == 3 else "Time's up"
	_text(Vector2(960, 441), heading, 44, PAPER, 758, true)
	_text(Vector2(960, 531), "%02d  /  03    •    +%d CR" % [job.completed, job.pay()], 53, GOLD, 758, true)
	var summary := "%.1f s worked    /    %d %s" % [job.elapsed, job.strikes, "fault" if job.strikes == 1 else "faults"]
	_text(Vector2(960, 596), summary, 26, DIM, 758, true)
	_text(Vector2(960, 650), "Clocking out", 21, CYAN, 738, true)

func _guidance() -> String:
	if job.awaiting_input:
		return "Shift paused    •    Move the crane to resume"
	if job.cycle:
		return "Securing the load    •    +%d CR on delivery" % Job.PER_LOAD if job.carrying else "Clamping the freight"
	if job.ready():
		return "Aligned    •    Lower onto the berth" if job.carrying else "Aligned    •    Lift the crate"
	if job.notice_time > 0.0:
		return job.instructions
	if job.hook().distance_to(job.target()) < job.margin():
		return "Release the controls to steady the hook"
	if job.carrying:
		return "Center the hook on berth " + Job.LABELS[job.cargo()]
	return "Center the blue dot on crate " + Job.LABELS[job.cargo()]

func _dashboard() -> void:
	var aligned := job.ready()
	var tint := GOOD if aligned or job.cycle else WARN if job.lockout else CYAN
	_panel(Rect2(578, 910, 764, 139), tint)
	var gap := job.target() - job.hook()
	var readout := "OFFSET   %.2f m      /      SPEED   %.1f m/s" % [gap.length(), job.velocity.length()]
	if aligned:
		readout = "LOCKED      /      %s" % ("RELEASE" if job.carrying else "LIFT")
	if job.cycle > 0:
		readout = "WINCH   %03d%%" % roundi(job.progress() * 100)
	_text(Vector2(960, 957), readout, 24, tint, 690, true)
	_text(Vector2(960, 1012), _guidance(), 31, PAPER, 707, true)
	if _mobile:
		draw_circle(STICK, 135, INK)
		draw_circle(STICK, 124, EDGE, false, 4.0, true)
		for i in 4:
			var dir := Vector2.UP.rotated(i * PI * 0.5)
			var point := STICK + dir * 111
			draw_polyline(PackedVector2Array([point - dir * 15 + dir.orthogonal() * 13, point, point - dir * 15 - dir.orthogonal() * 13]), DIM, 4, true)
		draw_circle(STICK + _stick * 90.0, 46, CYAN.darkened(0.41))
		draw_circle(STICK + _stick * 90.0, 43, CYAN, false, 3, true)
		draw_circle(USE, 110, INK)
		draw_circle(USE, 99, tint, false, 5.0 if aligned else 2.0, true)
		_text(USE + Vector2(0, 10), "LOWER" if job.carrying else "LIFT", 34, tint, 160, true)
		return
	_panel(Rect2(62, 940, 350, 100))
	_text(Vector2(237, 980), Keys.movement_caption() + "    /    MOVE", 26, PAPER, 316, true)
	_text(Vector2(237, 1017), "Release to brake", 22, DIM, 300, true, false)
	_panel(Rect2(1508, 940, 350, 100), tint)
	_text(Vector2(1683, 980), Keys.caption("secondary") + "    /    CLICK", 25, PAPER, 313, true)
	_text(Vector2(1683, 1017), "Lower cargo" if job.carrying else "Lift cargo", 24, tint, 310, true)
