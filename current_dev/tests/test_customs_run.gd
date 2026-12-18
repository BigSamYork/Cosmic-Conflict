extends SceneTree

const Run := preload("res://scripts/customs_run.gd")
const Jail := preload("res://scripts/customs_jail.gd")
const Keys := preload("res://scripts/pilot_bindings.gd")
var cover: CanvasLayer
var failures := 0

func _initialize() -> void:
	AudioServer.set_bus_mute(0, true)
	call_deferred("run")

func run() -> void:
	Keys.install({"strafe_right": KEY_RIGHT})
	cover = CanvasLayer.new()
	cover.layer = 5
	root.add_child(cover)
	await process_frame
	var trial := launch(2576, "rook")
	var outcomes: Array[bool] = []
	trial.finished.connect(func(ok: bool) -> void: outcomes.append(ok))
	trial.advance(30, Vector2.ZERO)
	check(not trial.started and trial.results.is_empty(), "Patrol waits for deliberate steering")
	var key := InputEventKey.new()
	key.physical_keycode = KEY_RIGHT
	key.pressed = true
	Input.parse_input_event(key)
	Input.flush_buffered_events()
	trial._process(0.1)
	check(trial.started and trial.position_uv.x > 0.5 and Keys.caption("strafe_right") == "RIGHT",
		"Remapped steering drives the ship and its instructions")
	var release := key.duplicate() as InputEventKey
	release.pressed = false
	Input.parse_input_event(release)
	Input.flush_buffered_events()
	trial.advance(1.6, Vector2.RIGHT)
	check(outcomes.is_empty() and trial.results.is_empty(), "A nearby beam only counts once it reaches the transponder")
	trial.advance(0.04, Vector2.RIGHT)
	check(trial.resolved and trial.results == [false] and outcomes == [false], "First contact emits an arrest in the collision frame")
	var stopped_at := trial.travel
	trial.advance(2, Vector2.ZERO)
	trial.advance(2, Vector2.ZERO)
	check(trial.travel == stopped_at and outcomes == [false] and trial.position_uv.x <= Run.LIMITS.end.x,
		"Parking outside the corridor cannot bypass a patrol or report a second outcome")
	var first := trial.gap_center(0)
	trial.free()

	trial = launch(2576, "hawk")
	var click := InputEventMouseButton.new()
	click.position = trial.size * Vector2(0.2, 0.74)
	click.button_index = MOUSE_BUTTON_LEFT
	click.pressed = true
	root.push_input(click, true)
	trial.advance(0.3, Vector2.ZERO)
	check(trial.started and trial.position_uv.x < 0.45, "Mouse steering heads toward the selected lane")
	click.pressed = false
	root.push_input(click, true)
	var touch := InputEventScreenTouch.new()
	touch.pressed = true
	touch.position = trial.size * Vector2(0.85, 0.59)
	touch.index = 1
	root.push_input(touch, true)
	var drag := InputEventScreenDrag.new()
	drag.index = 1
	drag.position = trial.size * Vector2(0.67, 0.59)
	root.push_input(drag, true)
	touch.pressed = false
	root.push_input(touch, true)
	trial.advance(0.9, Vector2.ZERO)
	check(trial.position_uv.x > 0.68 and trial.position_uv.x < 0.81 and trial.position_uv.y < 0.69,
		"Touch drag updates both axes and follows through on release")
	trial.free()

	for missed in Run.SWEEPS:
		trial = launch(683 + 250 * missed, "hawk")
		outcomes.clear()
		trial.finished.connect(func(ok: bool) -> void: outcomes.append(ok))
		for tick in 300:
			if trial.resolved:
				break
			var index := trial.results.size()
			var gap := trial.gap_center(index)
			var dx := (1.0 - gap if index == missed else gap) - trial.position_uv.x
			trial.advance(1.0 / 15, Vector2(signf(dx) if absf(dx) > 0.06 else 0.0, 0))
		check(trial.results.count(true) == missed and trial.results.size() == missed + 1 and outcomes == [false]
			and is_equal_approx(trial.line_y(missed), trial.position_uv.y) and trial.velocity.is_zero_approx(),
			"First contact at gate %d stops the course immediately" % (missed + 1))
		trial.free()

	var cleared := 0
	var count := 0
	for id: String in ["emergency", "rook", "hawk", "titan", "bastion"]:
		for fps: int in [15, 30, 60]:
			var seed_value := 2576 + count * 613
			trial = launch(seed_value, id)
			if count == 0:
				var repeat := launch(seed_value, "hawk")
				trial.advance(0.5, Vector2.LEFT)
				repeat.advance(0.5, Vector2.LEFT)
				check(first != trial.gap_center(0) and is_equal_approx(trial.gap_center(0), repeat.gap_center(0)),
					"Scanner gaps drift identically for the same route across hulls")
				repeat.free()
			outcomes.clear()
			trial.finished.connect(func(ok: bool) -> void: outcomes.append(ok))
			for tick in 20 * fps:
				if trial.resolved:
					break
				# Follow the visible opening with digital left and right inputs.
				var dx := trial.gap_center(trial.results.size()) - trial.position_uv.x
				var x := signf(dx) if absf(dx) > 0.06 else 0.0
				trial.advance(1.0 / fps, Vector2(x, 0))
			var readout := trial.resolved and outcomes.is_empty()
			trial.advance(2, Vector2.ZERO)
			trial.advance(2, Vector2.ZERO)
			if readout and trial.results.count(true) == Run.SWEEPS and outcomes == [true]:
				cleared += 1
			count += 1
			trial.free()
	check(cleared == count, "All six sweeps can be cleared on every hull across 15, 30 and 60 Hz input")
	await custody()
	Keys.install()
	cover.queue_free()
	await process_frame
	var ui := root.get_node_or_null("InterfaceSound")
	if ui != null:
		ui.queue_free()
		await process_frame
	await preload("res://tests/native_render.gd").wait_for_mix(self)
	print("CUSTOMS_RUN_FAILURES=", failures)
	quit(failures)

func custody() -> void:
	var directory := ""
	for option in OS.get_cmdline_user_args():
		if option.begins_with("--capture-dir=") and DisplayServer.get_name() != "headless":
			directory = option.trim_prefix("--capture-dir=")
	for reduced in [false, true]:
		var notices: Array[String] = []
		var jail := Jail.new()
		cover.add_child(jail)
		jail.booked.connect(func() -> void:
			notices.append("booked")
			jail.caption = "Pilot, you're under arrest.")
		jail.released.connect(func() -> void: notices.append("released"))
		var receipt := "Customs seized 3 t of Banned relics. 120 s added to station time."
		if reduced:
			receipt = "Customs seized 2 t of Banned relics, 1 t of Narcotics, 2 t of Slaves, 3 t of Nerve gas, 1 t of Radioactive waste and 12 t of Firearms. 120 s added to station time."
		jail.setup("Astra Anchorage", receipt, reduced)
		jail.set_process(false)
		var eye := jail._camera.global_transform
		jail.advance(0.44)
		check(notices.is_empty() and jail.seconds_left() == 120, "Two minutes are on the clock before booking")
		jail.advance(0.87)
		check(notices == ["booked"] and jail.seconds_left() < 120 and jail._gate.position.x == 0, "Booking once, with the gate sealed")
		var prefix := "low-" if reduced else ""
		await capture(directory, prefix + "booking")
		jail.advance(3.1)
		await capture(directory, prefix + "cell")
		jail.advance(1.76)
		check(jail.seconds_left() == 0 and jail._gate.position.x < 0 and notices == ["booked"], "Door opens only after serving the sentence")
		await capture(directory, prefix + "unlock")
		jail.advance(0.83)
		await capture(directory, prefix + "exit")
		check(jail._gate.position.x < -2 and notices == ["booked"], "Clear exit before release")
		if reduced:
			check(jail._camera.global_transform == eye, "Reduced motion keeps a stationary view")
		jail.advance(0.5)
		jail.advance(12)
		check(notices == ["booked", "released"] and not jail.is_processing(), "Release is automatic and emitted exactly once")
		jail.free()
	var rapid := Jail.new()
	cover.add_child(rapid)
	var log: Array[String] = []
	rapid.booked.connect(func() -> void: log.append("booked"))
	rapid.released.connect(func() -> void: log.append("released"))
	rapid.setup("Astra Anchorage", "Customs seized 1 t of Firearms.", true)
	rapid.advance(12)
	check(log == ["booked", "released"], "A long frame preserves event order")
	rapid.free()

func capture(directory: String, label: String) -> void:
	if directory.is_empty():
		return
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	check(root.get_texture().get_image().save_png(directory.path_join(label + ".png")) == OK, "Captured " + label)

func launch(seed_value: int, ship: String) -> Run:
	var trial := Run.new()
	cover.add_child(trial)
	trial.ship = ship
	trial.reduced_effects = ship in ["hawk", "emergency"]
	trial.setup(seed_value)
	trial.set_process(false)
	return trial

func check(condition: bool, label: String) -> void:
	if condition:
		print("PASS: ", label)
	else:
		failures += 1
		push_error("FAIL: " + label)
