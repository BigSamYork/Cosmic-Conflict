extends SceneTree
## Exercise the same physical brush and lane rules as a continuous shift,
## including a deterministic route with no direct edits to job progress.
const Rules := preload("res://scripts/hallway_rules.gd")
const Shift := preload("res://scripts/hallway_shift.gd")
const Keys := preload("res://scripts/pilot_bindings.gd")
var failures := 0
var saves: Array[Dictionary] = []
var earnings: Array[int] = []

func _initialize() -> void:
	root.unfocusable = true
	root.mouse_passthrough = true
	AudioServer.set_bus_mute(0, true)
	run.call_deferred()

func check(ok: bool, title: String) -> void:
	if not ok:
		failures += 1
		print("FAIL ", title)

func run() -> void:
	Keys.install()
	check_route()
	check_safety()
	check_restore()
	await check_scene()
	await check_pilot()
	await check_touch()
	await preload("res://tests/native_render.gd").wait_for_mix(self)
	print("HALLWAY_SHIFT_FAILURES=", failures)
	quit(1 if failures else 0)

static func drive(job: Rules, goal: Vector2, run: bool) -> void:
	var delta := goal - job.position
	var pace := Rules.SCRUB if run else Rules.WALK
	job.advance(delta.length() / pace, delta.normalized(), run)

static func complete_bay(job: Rules) -> void:
	var bay := job.completed
	var center := job.target() + Vector2.DOWN * Rules.BOOM
	if bay > 0:
		var lane := bay - 1
		var stop := Vector2(0, Rules.LANES[lane] + 2.6)
		drive(job, stop, false)
		while not job.done() and not job.safe_to_cross(lane, 0.0):
			job.advance(0.10, Vector2.ZERO, false)
		drive(job, stop - Vector2.DOWN * 3.69, false)
	for n in 4:
		var entry := center + Vector2(-1.2 + 0.8 * n, 1.24 if n % 2 == 0 else -1.24)
		drive(job, entry, false)
		if job.heat > 0.36:
			job.advance((job.heat - 0.36) / 0.42, Vector2.ZERO, false)
		drive(job, Vector2(entry.x, center.y * 2 - entry.y), true)
		if job.completed != bay or job.done():
			return

func check_route() -> void:
	var first := Rules.new(94)
	var same := Rules.new(94)
	var other := Rules.new(92)
	check(first.bays == same.bays and first.dirt == same.dirt and first.cart(0) == same.cart(0), "Stable layout")
	check(first.bays != other.bays and first.dirt != other.dirt and first.cart(0) != other.cart(0), "Seed variation")
	for number in [0, 1, 19, 210, 471, 52645, 2147483647]:
		var job := Rules.new(number)
		job.advance(300.0, Vector2.ZERO, false)
		check(job.elapsed == 0 and job.awaiting_input, "Wait for input")
		for bay in Rules.BAYS:
			complete_bay(job)
			check(job.completed == bay + 1 and job.pay() == (bay + 1) * 3, "Payment follows actual coverage")
			check(Rules.valid_state(job.snapshot()), "Bay checkpoint")
		check(job.done() and job.strikes == 0 and job.elapsed < Rules.SEC, "A clean route is possible")
		check(not job.running and not job.cleaning, "Pads disengage at clock-out")
		var final := job.snapshot()
		job.advance(5.0, Vector2.UP, true)
		check(job.snapshot() == final, "Finished job stops")

func check_safety() -> void:
	var job := Rules.new(21)
	job.advance(0.9, Vector2.UP, false)
	check(job.progress() == 0 and job.heat == 0, "Rolling does not remove dirt")
	job.advance(1.0, Vector2.ZERO, true)
	var local := job.progress()
	job.advance(3.0, Vector2.ZERO, true)
	check(local > 0 and local < 0.5 and is_equal_approx(local, job.progress()), "Stationary heads only clear their footprint")
	job.advance(2.0, Vector2.ZERO, false)
	check(job.heat == 0 and job.strikes == 0, "Release cools the motor")
	job.advance(8.6, Vector2.ZERO, true)
	check(job.strikes == 1 and job.lockout > 0 and not job.running, "Thermal trip")
	job.advance(65.0, Vector2.ZERO, true)
	check(job.strikes == 3 and job.done() and job.pay() == 0, "Three incidents end the shift")
	var crossing := Rules.new(1)
	drive(crossing, Vector2(0, -3.0), false)
	crossing.advance(10, Vector2.ZERO, false)
	check(crossing.strikes > 0 and crossing.position.y > -2, "Cart crosses the brush and triggers the brake")
	crossing.advance(1.1, Vector2.RIGHT, false)
	for n in 60:
		crossing.look(Vector2(PI / 30, 0))
		check(absf(crossing.head().x) <= Rules.EDGE + 0.001, "Pad clears the railing through a turn")
	var late := Rules.new(97)
	complete_bay(late)
	late.advance(180, Vector2.ZERO, false)
	check(late.done() and late.pay() == 3 and is_equal_approx(late.elapsed, Rules.SEC), "Keep earned pay at timeout")

func check_restore() -> void:
	var job := Rules.new(47)
	job.advance(0.82, Vector2.UP, false)
	job.look(Vector2(0.07, 0.016))
	job.advance(0.42, Vector2.UP, true)
	var state: Dictionary = JSON.parse_string(JSON.stringify(job.snapshot()))
	check(Rules.valid_state(state), "JSON replay")
	var saved := Rules.new(47, state)
	saved.advance(10.0, Vector2.ZERO, false)
	check(saved.awaiting_input and is_equal_approx(saved.elapsed, job.elapsed) and saved.position == job.position \
		and saved.dirt == job.dirt and saved.cart(1) == job.cart(1) and is_equal_approx(saved.heat, job.heat), "Paused replay with wet floor")
	saved.advance(0.33, Vector2.LEFT, true)
	job.advance(0.33, Vector2.LEFT, true)
	check(saved.dirt == job.dirt and saved.position == job.position, "Simulation stays in lockstep")
	for field in ["elapsed", "completed", "travel", "x", "yaw", "strikes", "heat", "lockout"]:
		var damaged := state.duplicate(true)
		damaged[field] = 999.0
		check(not Rules.valid_state(damaged), "Reject " + field)
	var bad := state.duplicate(true)
	bad.dirt[0] = 4
	check(not Rules.valid_state(bad), "Reject contaminated border")
	bad.dirt = []
	check(not Rules.valid_state(bad), "Reject missing floor samples")
	bad.dirt.resize(Rules.WIDTH * Rules.HEIGHT)
	bad.dirt.fill(0.0)
	check(not Rules.valid_state(bad), "Reject an empty floor in the middle of a shift")
	check(Rules.new(48, state).elapsed == 0, "Seed mismatch")

func draw_room() -> void:
	# Let the viewport initialize its sky textures before replacing it.
	# A shift opened and freed in one tick leaves pending uploads in GLES.
	await process_frame
	await process_frame

func check_scene() -> void:
	var shift := Shift.new()
	root.add_child(shift)
	shift.set_process(false)
	shift.checkpoint.connect(func(data: Dictionary): saves.append(data))
	shift.finished.connect(func(value: int): earnings.append(value))
	shift.setup("hallway", 152, true)
	await draw_room()
	check(saves.size() == 1 and Rules.valid_state(saves[0]), "Initial checkpoint")
	shift.advance(5.1, Vector2.RIGHT, false)
	check(saves.size() == 2 and shift.elapsed_seconds() >= 5.0, "Periodic checkpoint")
	shift.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	var t := shift.elapsed_seconds()
	shift.advance(10.0, Vector2.UP, true)
	shift.notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	shift.advance(10.0, Vector2.ZERO, false)
	check(saves.size() == 3 and shift.elapsed_seconds() == t and shift.job.awaiting_input, "Focus checkpoint and resume guard")
	shift._clock_out()
	shift._clock_out()
	check(earnings == [0], "One settlement")
	shift.free()
	await process_frame

func _press(shift: Shift, code: Key, down: bool) -> void:
	var key := InputEventKey.new()
	key.physical_keycode = code
	key.pressed = down
	shift._input(key)

func check_pilot() -> void:
	Keys.install({"primary": KEY_LEFT, "secondary": KEY_M, "surface_use": KEY_U, "pause": KEY_Z})
	var shift := Shift.new()
	root.add_child(shift)
	shift.set_process(false)
	shift.setup("hallway", 296, false)
	await draw_room()
	_press(shift, KEY_CTRL, true)
	shift._process(0.03)
	check(shift.job.awaiting_input, "Old primary binding is inactive")
	Input.action_press("ui_left")
	_press(shift, KEY_LEFT, true)
	shift._process(0.05)
	Input.action_release("ui_left")
	check(shift.job.running and shift.job.yaw == 0.0, "Primary remapped to an arrow never turns the camera")
	_press(shift, KEY_LEFT, false)
	shift._process(0.05)
	check(not shift.job.running, "Release lifts the pads")
	_press(shift, KEY_M, true)
	shift._process(0.05)
	check(shift.job.running, "Toggle motor without holding")
	shift.job.look(Vector2(0.45, 0.14))
	_press(shift, KEY_U, true)
	check(is_zero_approx(shift.job.yaw) and is_equal_approx(shift.job.pitch, -0.394), "Recenter")
	Input.action_press("strafe_up")
	shift.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	shift.notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	shift._process(1.0)
	check(shift.job.awaiting_input and not shift.job.running, "Held input cannot restart a paused machine")
	Input.action_release("strafe_up")
	shift._process(0.01)
	var pauses := []
	shift.pause_requested.connect(func() -> void: pauses.append(true))
	_press(shift, KEY_ESCAPE, true)
	check(pauses.is_empty(), "Original pause key remapped away")
	_press(shift, KEY_Z, true)
	check(not shift._sent and pauses.size() == 1, "Remapped pause never settles the shift")
	shift.free()
	Keys.install()
	await process_frame

func _finger(shift: Shift, index: int, at: Vector2, pressed: bool) -> void:
	var touch := InputEventScreenTouch.new()
	touch.index = index
	touch.position = shift._canvas * at
	touch.pressed = pressed
	shift._input(touch)

func _tap(shift: Shift, at: Vector2) -> void:
	_finger(shift, 1, at, true)
	_finger(shift, 1, at, false)

func _steer(shift: Shift, goal: Vector2, scrub: bool) -> void:
	var d := goal - shift.job.position
	var lever := Shift.STICK + d.normalized() * 128.0
	_finger(shift, 0, lever, true)
	if scrub:
		_tap(shift, Shift.SCRUB)
	shift._process(d.length() / (Rules.SCRUB if scrub else Rules.WALK))
	if scrub and shift._latched:
		_tap(shift, Shift.SCRUB)
	_finger(shift, 0, lever, false)

func check_touch() -> void:
	var shift := Shift.new()
	root.add_child(shift)
	shift.set_process(false)
	shift.finished.connect(func(value: int): earnings.append(value))
	shift.checkpoint.connect(func(data: Dictionary): saves.append(data))
	shift.setup("hallway", 9351)
	await draw_room()
	var job := shift.job
	_finger(shift, 0, Shift.STICK, true)
	_finger(shift, 2, Vector2(923, 571), true)
	var drag := InputEventScreenDrag.new()
	drag.index = 2
	drag.relative = Vector2(110, 38)
	shift._input(drag)
	check(job.yaw > 0.2 and shift._move_id == 0, "Independent look finger")
	_finger(shift, 2, Vector2(923, 571), false)
	_finger(shift, 0, Shift.STICK, false)
	_tap(shift, Shift.CENTER.get_center())
	check(is_zero_approx(job.yaw), "Touch recenter")
	var center := job.target() + Vector2.DOWN * Rules.BOOM
	for n in 4:
		var entry := center + Vector2(-1.2 + 0.8 * n, 1.24 if n % 2 == 0 else -1.24)
		_steer(shift, entry, false)
		if job.heat > 0.36:
			shift._process((job.heat - 0.36) / 0.42)
		_steer(shift, Vector2(entry.x, center.y * 2 - entry.y), true)
		if job.completed > 0:
			break
	check(job.pay() == 3 and job.strikes == 0 and saves.back().completed == 1, "Touch-only bay and payment checkpoint")
	var resume: Dictionary = saves.back()
	shift.free()
	var again := Shift.new()
	root.add_child(again)
	again.set_process(false)
	again.finished.connect(func(value: int): earnings.append(value))
	again.setup("hallway", 9351, true, resume)
	await draw_room()
	again._process(20.0)
	check(again.job.awaiting_input and again.elapsed_seconds() == resume.elapsed, "Resume waits for new input")
	var pauses := []
	again.pause_requested.connect(func() -> void: pauses.append(true))
	_tap(again, Shift.EXIT.get_center())
	check(pauses.size() == 1 and earnings == [0], "Touch pause preserves unpaid work")
	again._clock_out()
	check(earnings == [0, 3], "Explicit clock out settles all prior work once")
	again.free()
	await process_frame
