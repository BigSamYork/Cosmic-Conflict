extends SceneTree

const Station := preload("res://scripts/dish_station.gd")
const Wash := preload("res://scripts/dish_wash.gd")
const Keys := preload("res://scripts/pilot_bindings.gd")
const STEP := 1.0 / 60.0
var failures := 0
var capture := ""
var pay: Array[int] = []
var game: Station
var job: Wash
var saves: Array[Dictionary] = []

func _initialize() -> void:
	call_deferred("run")

func check(ok: bool, reason: String) -> void:
	if not ok:
		push_error(reason)
		failures += 1

func run() -> void:
	Keys.install()
	root.size = Vector2i(1600,900)
	root.content_scale_size = root.size
	root.unfocusable = true
	root.mouse_passthrough = true
	AudioServer.set_bus_mute(0,true)
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-dir="):
			capture = arg.trim_prefix("--capture-dir=")
	_rules()
	_station()
	await process_frame
	game.advance(1.6)
	check(job.elapsed == 0 and pay.is_empty(),"The clock waits for pickup")
	check(saves.size() == 1 and saves[0].stage == Wash.PICK and saves[0].seed == 2305,"New shift records its seed and initial state")
	if game.sound.tap:
		check(game.sound.tap.playing and game.sound.sponge.playing and game.sound.sponge.volume_db < -60,"Running water and an idle sponge")
		check(game.sound.tap.stream.get_length() > 2.0 and game.sound.china.stream.get_length() > 0.3,"Galley audio streams")
	await process_frame
	await _frame("start")
	_pointer(_target(true),true,false)
	check(job.stage == Wash.PICK,"Clicking the empty rack cannot start work")
	for i in Wash.ORDERS:
		await _wash(i)
		if failures > 0:
			break
	var elapsed := game.elapsed_seconds()
	check(saves.back().stage == Wash.DONE and saves.back().completed == Wash.ORDERS, "The last plate is checkpointed before clocking out")
	game.queue_free()
	await process_frame
	_station(saves.back())
	await process_frame
	await _frame("restored-result")
	game._notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	game.advance(4)
	_action(true)
	check(game.sound.paused and pay.is_empty(), "Suspend audio and clock-out during a backgrounded result")
	game._notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	check(not game.sound.paused, "Return to a completed shift without requiring another plate")
	game.advance(3)
	if game.sound.tap:
		check(not game.sound.tap.playing and not game.sound.sponge.playing,"Galley audio stops on shift exit")
	_action(true)
	check(pay == [6] and elapsed > 20 and elapsed < 75, "One payment after a real shift in the allotted time")
	print("DISH_STATION elapsed=",elapsed," paid=",pay," scratches=",job.strikes)
	game.queue_free()
	await process_frame
	if DisplayServer.get_name() == "headless":
		await _leave_early()
	else:
		var sound := root.get_node_or_null("InterfaceSound")
		if sound:
			sound.queue_free()
			await process_frame
		await preload("res://tests/native_render.gd").wait_for_mix(self)
	print("DISH_STATION_FAILURES=", failures)
	quit(mini(1,failures))

func _station(state := {}) -> void:
	game = Station.new()
	root.add_child(game)
	game.set_process(false)
	game.finished.connect(func(amount: int) -> void: pay.append(amount))
	game.checkpoint.connect(func(data: Dictionary) -> void:
		var copy: Dictionary = JSON.parse_string(JSON.stringify(data))
		check(Wash.valid_state(data) and Wash.valid_state(copy), "Valid dish checkpoint at stage %s" % data.stage)
		saves.append(copy))
	game.setup("dishes",2305,state)
	for role in game.house.names.size():
		var id := game.house.traveller(role)
		if id:
			check(game.visitor_portraits.has(role) and game.visitor_portraits[role].get_size() == Vector2(296,242),
				"Galley portrait available for " + game.house.names[role])
	job = game.job

func _reopen() -> void:
	var progress := job.progress()
	var grease := job.plates[1].residue_map()
	var patron := job.patron
	var at := job.sponge
	game._notification(Node.NOTIFICATION_WM_CLOSE_REQUEST)
	var saved := saves.back() as Dictionary
	check(saved.completed == 1 and saved.residue == grease.hex_encode() and saved.stage == Wash.SCRUB, "Window close saves even a contact in mid-stroke")
	game.queue_free()
	await process_frame
	Wash.new(90)
	check(Wash.valid_state(saved), "Load a saved shift before its original plates have been generated")
	for bad in [{"stage":Wash.DONE}, {"elapsed":77}, {"wear":NAN}, {"strikes":3}, {"completed":3}, {"completed":0.5},
			{"x":0.32}, {"residue":"deadbeef"}, {"residue":"0".repeat(saved.residue.length())},
			{"residue":"f".repeat(saved.residue.length())}, {"residue":"!".repeat(saved.residue.length())}]:
		var copy := saved.duplicate()
		copy.merge(bad,true)
		check(not Wash.valid_state(copy), "Reject corrupted dish field " + bad.keys()[0])
	_station(saved)
	await process_frame
	check(job.plates[0].remaining == 0 and job.plates[1].residue_map() == grease and is_equal_approx(job.progress(),progress),
		"Clean plates stay clean and every remaining stain is in its original position")
	check(job.sponge.is_equal_approx(at) and job.patron == patron and job.pay() == 2 and pay.is_empty(),
		"Glove, waiting customer and pending tip restored without settlement")
	_drag(Vector2(100,50),false)
	game.advance(30,Vector2.RIGHT)
	check(is_equal_approx(job.elapsed,saved.elapsed) and job.sponge.is_equal_approx(at),"Cursor hover and held movement cannot spend paused time")
	await _frame("restored-pause")
	_pointer(game.size*0.5,true,true)
	_pointer(game.size*0.5,false,true)
	var count := saves.size()
	game.advance(5.01)
	check(saves.size() == count+1 and is_equal_approx(saves.back().elapsed,saved.elapsed+5.01) and is_equal_approx(job.progress(),progress),
		"Deliberate touch resumes the clock and five active seconds trigger a checkpoint")
	await _frame("restored-plate")

func _leave_early() -> void:
	var partial: Array[int] = []
	var path := "user://dish-shift-%d.json" % OS.get_process_id()
	var main := preload("res://main.tscn").instantiate()
	main.normal_save_path = path
	main.settings_path = ""
	root.add_child(main)
	main.set_process(false)
	main.set_physics_process(false)
	main._start_voyage()
	main.hud.port_console.open("cantina")
	var credits: int = main.campaign.credits
	var clock: float = main.campaign.voyage.board.elapsed
	main._port_order("shift","dishes",0)
	check(main.mode == main.Mode.SHIFT and main.modal != null,"Dish work is available at the cantina")
	game = main.modal.get_child(0)
	game.set_process(false)
	game.finished.connect(func(amount: int) -> void: partial.append(amount))
	job = game.job
	await process_frame
	# Only the plate on the clean rack belongs in this shift's pay.
	await _wash(0)
	var start := InputEventAction.new()
	start.action = "secondary"
	start.pressed = true
	root.push_input(start)
	game.advance(2.0)
	check(job.stage == Wash.SCRUB,"Start another plate through the live overlay")
	var elapsed := game.elapsed_seconds()
	var leave := InputEventAction.new()
	leave.action = "pause"
	leave.pressed = true
	root.push_input(leave)
	check(main.modal.has_node("ShiftPause") and partial.is_empty() and main.campaign.credits == credits, "Pause does not pay or end a shift")
	var clock_out: Button
	for b: Button in main.modal.find_children("*", "Button", true, false):
		if b.text == "CLOCK OUT":
			clock_out = b
	clock_out.pressed.emit()
	clock_out.pressed.emit()
	check(main.mode == main.Mode.MARKET and main.modal == null and partial == [2],"Leaving mid-shift pays only stacked plates once")
	await process_frame
	var stored := CampaignStore.new(path)
	check(stored.load_game() == OK and stored.state.voyage.shift_count == 1 and stored.state.credits == credits + 2,"Dish pay and shift count survive a checkpoint")
	check(is_equal_approx(stored.state.voyage.board.elapsed,clock + elapsed),"Only time worked is committed to the mission clock")
	main.free()
	await process_frame
	DirAccess.remove_absolute(path)

func _rules() -> void:
	var first := Wash.new(42)
	var other := Wash.new(42)
	check(first.plates[0].pixels == other.plates[0].pixels and first.plates[1].pixels != other.plates[2].pixels, "Deterministic food, distinct orders")
	first.take_or_stack()
	first.advance(1.3)
	for i in 100:
		first.point(first.plates[0].centers[i % 5],true,false)
		first.advance(0.09)
		first.release()
	check(first.progress() == 0 and first.pay() == 0, "Tap spam and repositioning never remove food")
	first.take_or_stack()
	check(first.stage == Wash.SCRUB,"Cannot stack a dirty plate")
	first.advance(80.0)
	check(first.stage == Wash.DONE and first.elapsed == 75.0 and first.pay() == 0 and Wash.valid_state(first.snapshot()),"Unfinished work times out without payment")
	other.take_or_stack()
	other.advance(1.2)
	for i in 2400:
		var angle := TAU * i / 168.0
		var goal := Vector2.from_angle(angle) * Wash.RIM
		var previous := other.strikes
		other.advance(STEP,other.sponge.direction_to(goal),true)
		if other.strikes > previous:
			var saved: Dictionary = JSON.parse_string(JSON.stringify(other.snapshot()))
			var restored := Wash.new(42,saved)
			check(Wash.valid_state(saved) and restored.strikes == other.strikes and is_equal_approx(restored.recovery,other.recovery),
				"Damage and recovery cannot be skipped by reloading")
		if other.stage == Wash.DONE:
			break
	check(other.strikes == 3 and other.stage == Wash.DONE and other.pay() == 0, "Scrubbing clean glaze costs the job (%d scratches, %.2f wear)" % [other.strikes,other.wear])

func _target(clean: bool) -> Vector2:
	return _project(game.room.stack_point(clean))

func _project(at: Vector3) -> Vector2:
	return game.room.camera.unproject_position(at) * game.size / Vector2(game.scene.size)

func _pointer(at: Vector2, down: bool, touch: bool) -> void:
	if touch:
		var event := InputEventScreenTouch.new()
		event.index = 2
		event.position = at
		event.pressed = down
		game._input(event)
	else:
		var event := InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_LEFT
		event.position = at
		event.pressed = down
		game._input(event)

func _drag(at: Vector2, touch: bool) -> void:
	if touch:
		var event := InputEventScreenDrag.new()
		event.index = 2
		event.position = at
		game._input(event)
	else:
		var event := InputEventMouseMotion.new()
		event.position = at
		game._input(event)

func _action(down: bool) -> void:
	var key := InputEventKey.new()
	key.physical_keycode = Keys.defaults().secondary
	key.pressed = down
	game._input(key)

func _physical(code: Key, down: bool) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.keycode = code
	event.pressed = down
	Input.parse_input_event(event)
	await process_frame

func _wash(index: int) -> void:
	var touch := index == 1
	var keyboard := index == 2
	if keyboard:
		Keys.install({"secondary": KEY_W, "strafe_up": KEY_SPACE})
		await _physical(KEY_SPACE, true)
		await _physical(KEY_SPACE, false)
		check(job.stage == Wash.PICK, "Remapped movement cannot use the default menu accept key to take a plate")
		await _physical(KEY_W, true)
		await _physical(KEY_W, false)
		Keys.install()
	else:
		_pointer(_target(false),true,touch)
		_pointer(_target(false),false,touch)
	check(job.stage == Wash.LIFT, "Take a plate from the dirty stack")
	game.advance(0.73)
	if game.sound.china:
		check(game.sound.china.playing,"Lifting a plate rings the china")
	if index == 0:
		await _frame("carry")
	game.advance(0.47)
	check(job.stage == Wash.SCRUB, "Carry the plate to the sink")
	if keyboard:
		var start := job.sponge
		Keys.install({"secondary": KEY_RIGHT})
		await _physical(KEY_RIGHT, true)
		game._process(STEP)
		check(job.pressure > 0 and job.sponge.is_equal_approx(start), "Holding a remapped arrow scrubs without moving")
		await _physical(KEY_RIGHT, false)
		Input.action_press("ui_right")
		game._process(STEP)
		Input.action_release("ui_right")
		check(job.sponge.x > start.x, "Remapping an arrow does not disable non-keyboard navigation")
		start = job.sponge
		Keys.install()
		await _physical(KEY_RIGHT, true)
		game._process(STEP)
		check(job.sponge.x > start.x, "Unbound arrows still move the sponge")
		await _physical(KEY_RIGHT, false)
	await _frame("food-%d" % index)
	var dish := game.room.plates[index]
	for attempt in 3:
		for marker in job.plates[index].centers:
			if job.stage != Wash.SCRUB:
				break
			var start := marker + Vector2.LEFT * 0.019
			var at := _project(dish.transform * Vector3(start.x,0.011,start.y))
			if keyboard:
				for n in 46:
					var direction := start - job.sponge
					if direction.length() < 0.004:
						break
					game.advance(STEP,direction.normalized())
				_action(true)
			else:
				_pointer(at,true,touch)
				game.advance(0.37)
			for n in (100 if keyboard else 70):
				if job.stage != Wash.SCRUB:
					break
				var ring := Vector2.LEFT.rotated(TAU * n / (33.0 if keyboard else 23.0))
				var p := marker + ring * 0.019
				if keyboard:
					game.advance(STEP,job.sponge.direction_to(p))
				else:
					_drag(_project(dish.transform * Vector3(p.x,0.011,p.y)),touch)
					game.advance(STEP)
				if n == 37 and attempt == 0 and marker == job.plates[index].centers[0]:
					check(job.progress() > 0 and job.progress() < 1,"A real stroke lifts local food")
					if game.sound.sponge:
						check(game.sound.sponge.volume_db > -22,"Sponge swishes with pressure and travel")
					await _frame("scrub-%d" % index)
					if touch:
						await _reopen()
						dish = game.room.plates[index]
						_pointer(_project(dish.transform * Vector3(p.x,0.011,p.y)),true,true)
						game.advance(0.09)
			if keyboard:
				_action(false)
			else:
				_pointer(at,false,touch)
			game.advance(0.07)
			if attempt == 0 and marker == job.plates[index].centers[0]:
				game.advance(0.65)
				await _frame("lifted-%d" % index)
	check(job.stage == Wash.RINSE and job.pay() == index * 2, "Clean does not count until stacked")
	game.advance(0.55)
	await _frame("rinse-%d" % index)
	game.advance(0.86)
	check(job.stage == Wash.STACK,"Clean plate can be deposited")
	if index == 0:
		await _frame("ready")
	if keyboard:
		_action(true)
		_action(false)
	else:
		_pointer(_target(true),true,touch)
		_pointer(_target(true),false,touch)
	game.advance(0.42)
	if index == 0:
		await _frame("placing")
	game.advance(0.7)
	check(job.completed == index + 1 and job.pay() == 2 * (index + 1), "Exactly two credits per plate")
	await _frame("stack-%d" % index)

func _frame(label: String) -> void:
	if capture.is_empty() or DisplayServer.get_name() == "headless":
		return
	await process_frame
	await RenderingServer.frame_post_draw
	check(root.get_texture().get_image().save_png(capture.path_join(label+".png")) == OK, "Save native frame")
