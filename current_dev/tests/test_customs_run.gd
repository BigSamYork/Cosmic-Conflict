extends SceneTree

const Run := preload("res://scripts/customs_run.gd")
const Keys := preload("res://scripts/pilot_bindings.gd")
var cover: CanvasLayer
var failures := 0

func _initialize() -> void:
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
	trial.advance(20, Vector2.RIGHT)
	trial.advance(2, Vector2.ZERO)
	trial.advance(2, Vector2.ZERO)
	check(trial.detected == Run.LOCK and outcomes == [false] and trial.position_uv.x <= Run.LIMITS.end.x,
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
			trial.advance(2, Vector2.ZERO)
			trial.advance(2, Vector2.ZERO)
			if trial.results.size() == Run.SWEEPS and trial.detected == 0 and outcomes == [true]:
				cleared += 1
			count += 1
			trial.free()
	check(cleared == count, "All six sweeps can be cleared on every hull across 15, 30 and 60 Hz input")
	Keys.install()
	cover.queue_free()
	await process_frame
	print("CUSTOMS_RUN_FAILURES=", failures)
	quit(failures)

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
