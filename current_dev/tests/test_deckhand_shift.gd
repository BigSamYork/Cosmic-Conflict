extends SceneTree

const Job := preload("res://scripts/deckhand_rules.gd")
const Shift := preload("res://scripts/deckhand_shift.gd")
const Keys := preload("res://scripts/pilot_bindings.gd")
var failures := 0

func _initialize() -> void:
	root.unfocusable = true
	root.mouse_passthrough = true
	AudioServer.set_bus_mute(0, true)
	run.call_deferred()

func check(ok: bool, detail: String) -> void:
	if not ok:
		failures += 1
		push_error(detail)

func run() -> void:
	check_work()
	check_faults()
	check_resume()
	await check_controls()
	await check_touch()
	await preload("res://tests/native_render.gd").wait_for_mix(self)
	print("DECKHAND_SHIFT_FAILURES=", failures)
	quit(failures)

# A key can only be pressed or released. Steer with full deflection on
# each axis and let go to brake, without changing a single world coordinate.
func keys_to(displacement: Vector2) -> Vector2:
	return Vector2(signf(displacement.x) if absf(displacement.x) > 0.19 else 0.0,
		signf(displacement.y) if absf(displacement.y) > 0.19 else 0.0)

func approach(job: Job, destination: Vector2) -> void:
	for step in 500:
		var axis := keys_to(destination - job.position)
		job.advance(0.04, axis)
		if axis == Vector2.ZERO and job.velocity.is_zero_approx() and job.swing.length() < 0.05:
			break

func check_work() -> void:
	var first := Job.new(37)
	var repeat := Job.new(37)
	check(first.order == repeat.order and first.berths == repeat.berths and first.sources == repeat.sources,
		"The manifest, loading stands and ship ports are seeded together")
	check(first.sources != Job.new(38).sources, "A new assignment changes the deck")
	first.advance(200, Vector2.ZERO)
	check(not first.started and first.elapsed == 0, "Time starts with the controls")
	for seed_value in 32:
		var job := Job.new(seed_value)
		for movement in 6:
			approach(job, job.target())
			if not job.ready():
				check(false, "Digital controls cannot align on seed %d, stop %d" % [seed_value, movement])
				break
			var load_number := movement / 2
			check(job.interact() and not job.interact(), "The winch cannot be restarted during a stroke")
			job.advance(Job.CYCLE * 0.52, Vector2.RIGHT)
			check(job.attached() == (movement % 2 == 0) and job.pay() == load_number * 6,
				"The jaws change state halfway through the stroke and wages wait for a secured load")
			job.advance(Job.CYCLE * 0.48, Vector2.RIGHT)
			check(job.cycle == 0 and job.pay() == ((movement + 1) / 2) * 6, "Each full load earns six credits")
		check(job.done() and job.pay() == 18 and job.strikes == 0 and job.elapsed < Job.SEC,
			"A clean shift is possible with unassisted key movement on seed %d" % seed_value)
		check(not job.interact() and job.pay() == 18 and Job.valid_state(job.snapshot()), "No extra payment after success")

func check_faults() -> void:
	var job := Job.new(31)
	approach(job, job.sources[job.order[1]])
	for fault in Job.STRIKES:
		check(not job.interact() and job.strikes == fault + 1, "Picking a different crate costs a fault")
		check(not job.interact() and job.strikes == fault + 1, "Repeated input during lockout cannot add another fault")
		job.advance(Job.LOCKOUT + 0.1, Vector2.ZERO)
	check(job.done() and job.pay() == 0 and Job.valid_state(job.snapshot()), "Three faults cut the winch without pay for unfinished freight")
	job = Job.new(9)
	for movement in 3:
		approach(job, job.target())
		job.interact()
		job.advance(Job.CYCLE, Vector2.ZERO)
	check(job.pay() == 6 and not job.interact() and job.strikes == 1 and job.carrying, "The safety interlock blocks an unsafe release")
	job.advance(2.0, Vector2.ZERO)
	job = Job.new(9, job.snapshot())
	check(not job.interact() and job.strikes == 1 and not job.awaiting_input, "A resume key cannot issue a spurious release")
	job.advance(Job.SEC, Vector2.ZERO)
	check(job.done() and job.pay() == 6 and job.elapsed == Job.SEC, "Only secured loads pay on timeout")

func check_resume() -> void:
	var job := Job.new(24)
	var midway := false
	for i in 1200:
		if job.done():
			break
		if job.ready():
			job.interact()
		var axis := (job.target() - job.position).limit_length()
		job.advance(0.05, axis)
		if i % 19 != 0:
			continue
		var data: Dictionary = JSON.parse_string(JSON.stringify(job.snapshot()))
		check(Job.valid_state(data), "Valid checkpoint on both sides of the latches")
		var loaded := Job.new(24, data)
		loaded.advance(Job.SEC, Vector2.ZERO)
		check(loaded.awaiting_input or loaded.done(), "A stored crane waits for fresh input")
		check(loaded.position == job.position and loaded.velocity == job.velocity and loaded.swing == job.swing \
			and loaded.swing_speed == job.swing_speed and is_equal_approx(loaded.cycle, job.cycle) and loaded.pay() == job.pay(),
			"Position, momentum, sling and earnings round-trip exactly")
		if loaded.cycle:
			midway = true
			loaded.interact()
		job = loaded
	check(midway and job.pay() == 18 and job.done(), "An interrupted lift can finish the entire shift")
	var corrupt := {"elapsed": 1, "completed": 3.5, "x": 8.7, "vz": NAN, "wx": INF, "cycle": 1.0,
		"seed": "24", "strikes": 3, "lockout": 2, "started": false, "carrying": true}
	for field in corrupt:
		var data := job.snapshot()
		data[field] = corrupt[field]
		check(not Job.valid_state(data), "Reject invalid crane field " + field)
	check(Job.new(25, job.snapshot()).pay() == 0, "A different port cannot restore the same paycheck")

func station(saves: Array[Dictionary], state := {}) -> Shift:
	var scene := Shift.new()
	root.add_child(scene)
	scene.checkpoint.connect(func(saved: Dictionary) -> void: saves.append(saved))
	scene.setup("hangar", 1, true, state)
	scene.set_process(false)
	return scene

func press(code: Key) -> void:
	for down in [true, false]:
		var key := InputEventKey.new()
		key.physical_keycode = code
		key.pressed = down
		root.push_input(key, true)

func check_controls() -> void:
	Keys.install({"strafe_left": KEY_RIGHT, "secondary": KEY_ENTER})
	var saves: Array[Dictionary] = []
	var scene := station(saves)
	await process_frame
	scene._process(8.0)
	check(scene.world.own_world_3d and scene.world.get_camera_3d() == scene.room.camera,
		"Isolated crane cab camera")
	check(saves.size() == 1 and saves[0].elapsed == 0, "Opening saves once and reading costs no time")
	Input.action_press("strafe_left")
	Input.action_press("ui_right")
	scene._process(0.4)
	Input.action_release("ui_right")
	Input.action_release("strafe_left")
	check(scene.job.position.x < -0.1, "Remapped arrow keys work without a second opposing action")
	scene._process(4.6)
	check(saves.size() == 2 and is_equal_approx(saves[1].elapsed, 5.0), "Five active seconds trigger a save")
	approach(scene.job, scene.job.target())
	press(KEY_SPACE)
	check(scene.job.cycle == 0, "The old action key is no longer active")
	press(KEY_ENTER)
	check(saves[-1].cycle == Job.CYCLE and scene.job.cycle > 0, "A remapped action starts the winch and checkpoints")
	scene._process(Job.CYCLE * 0.57)
	check(scene.job.attached() and saves[-1].cycle < Job.CYCLE * 0.5, "A magnetic latch saves the load")
	for pair in [[Node.NOTIFICATION_APPLICATION_FOCUS_OUT, Node.NOTIFICATION_APPLICATION_FOCUS_IN],
			[Node.NOTIFICATION_APPLICATION_PAUSED, Node.NOTIFICATION_APPLICATION_RESUMED]]:
		var before := scene.snapshot()
		Input.action_press("strafe_up")
		scene._notification(pair[0])
		scene._process(100)
		scene._notification(pair[1])
		scene._process(10)
		Input.action_release("strafe_up")
		scene._process(1)
		check(scene.snapshot() == before and saves[-1] == before and scene.job.awaiting_input,
			"Neither background time nor a held control moves a suspended crane")
	var data: Dictionary = JSON.parse_string(JSON.stringify(scene.snapshot()))
	var at := scene.room._freight[scene.job.cargo()].position
	scene.free()
	scene = station(saves, data)
	await process_frame
	var paid: Array[int] = []
	scene.finished.connect(func(credits: int) -> void: paid.append(credits))
	scene._process(90.0)
	check(is_equal_approx(scene.elapsed_seconds(), data.elapsed) and scene.room._freight[scene.job.cargo()].position.is_equal_approx(at),
		"A reloaded load hangs at the correct height and waits for input")
	press(KEY_ENTER)
	scene._process(1.3)
	check(scene.job.carrying, "Resuming the stroke completes the pickup")
	press(KEY_ESCAPE)
	scene._clock_out()
	check(paid == [0], "Clocking out with an undelivered load settles once")
	scene.free()
	Keys.install()
	await process_frame

func touch(scene: Shift, id: int, point: Vector2, down: bool) -> void:
	var event := InputEventScreenTouch.new()
	event.index = id
	event.pressed = down
	event.position = scene._canvas * point
	root.push_input(event, true)

func check_touch() -> void:
	var saves: Array[Dictionary] = []
	var scene := station(saves)
	await process_frame
	var payments: Array[int] = []
	scene.finished.connect(func(credits: int) -> void: payments.append(credits))
	touch(scene, 0, Shift.STICK, true)
	for frame in 950:
		if scene.job.done():
			break
		var change := scene.job.target() - scene.job.position
		var drag := InputEventScreenDrag.new()
		drag.index = 0
		drag.position = scene._canvas * (Shift.STICK + change.limit_length() * 95.0)
		root.push_input(drag, true)
		if scene.job.ready():
			touch(scene, 1, Shift.USE, true)
			touch(scene, 1, Shift.USE, false)
		scene._process(0.1)
	touch(scene, 0, Shift.STICK, false)
	check(scene.job.pay() == 18 and scene.job.strikes == 0 and saves[-1].completed == 3,
		"Thumbstick and action button alone secure and save three loads")
	for i in Job.LOADS:
		check(scene.room._freight[i].position.z < scene.job.berths[i].y - 1.0,
			"After the jaws clear, each container travels down its own rollers toward the ship")
	check(payments.is_empty(), "The pending results card has not yet deposited wages")
	scene.free()
	var restored := station(saves, saves[-1])
	await process_frame
	restored.finished.connect(func(credits: int) -> void: payments.append(credits))
	restored._process(4)
	restored._clock_out()
	check(payments == [18], "A completed saved shift settles only once")
	restored.free()
	await process_frame
