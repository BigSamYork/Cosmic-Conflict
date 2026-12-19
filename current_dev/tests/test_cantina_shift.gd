extends SceneTree

const Shift := preload("res://scripts/cantina_shift.gd")
const Job := preload("res://scripts/cantina_shift_rules.gd")
const SERVICE_SEED := 5162
var failures := 0

func _initialize() -> void:
	run.call_deferred()

func check(ok: bool, detail: String) -> void:
	if not ok:
		failures += 1
		push_error(detail)

func run() -> void:
	preload("res://scripts/pilot_bindings.gd").install()
	check_tables()
	check_traffic()
	check_contacts()
	check_restore()
	check_checkpoints()
	await check_shift()
	await check_touch_route()
	await check_wallet()
	print("CANTINA_SHIFT_FAILURES=", failures)
	quit(failures)

func check_tables() -> void:
	var job := Job.new(123)
	var repeat := Job.new(123)
	check(job.order == repeat.order and job.guests == repeat.guests, "The same shift seed reproduces the room")
	check(job.target() == Job.GALLEY and job.dropoff() == Job.TABLES[job.booth()], "The job starts with both ends of a food delivery")
	job.advance(90.0, Vector2.ZERO)
	check(not job.started and job.elapsed == 0, "Reading the instructions costs no time")
	check(not job.interact() and job.pay() == 0, "Cannot collect orders from across the room")
	job.advance(0.1, Vector2.UP)
	job.advance(90.0, Vector2.ZERO)
	check(job.done() and job.pay() == 0, "Waiting out a shift earns nothing")

	var route := Job.new(SERVICE_SEED)
	for i in Job.ORDERS.size():
		var booth := route.booth()
		if route.dish() == (Job.SOUP | Job.ALE):
			check(route.dropoff() == Job.BAR, "Map routes combined orders to the bar before the table")
		check(walk_to_goal(route), "Reach the first pickup")
		if route.dish() == (Job.SOUP | Job.ALE):
			check(route.loadout == Job.SOUP and route.target() == Job.BAR, "Combined orders require a second stop")
			check(walk_to_goal(route), "Reach the second pickup")
		check(route.loadout == route.dish() and route.target() == Job.TABLES[booth], "Carry the order to the right booth")
		check(walk_to_goal(route) and route.pay() == i * 2 + 1, "Delivery pays one credit")
		check(route.target() != Job.TABLES[booth] and route.dropoff() == Job.HATCH, "Bus another table to the dish return")
		check(walk_to_goal(route) and route.loadout == Job.EMPTIES, "Carry the dirty dishes")
		check(walk_to_goal(route) and route.pay() == (i + 1) * 2, "Only intact dishes earn the second credit")
	check(route.done() and route.contact_count == 0 and route.strikes == 0 and route.pay() == 6 and route.elapsed < Job.SEC, "A safe full shift is possible")
	check(not route.interact() and route.pay() == 6, "A settled order cannot pay twice")

	var spill := Job.new(23)
	for i in Job.STRIKES:
		stand_at_goal(spill)
		spill.yaw += PI
		check(not spill.can_use(), "Must face a pickup")
		spill.yaw -= PI
		check(spill.interact(), "Recollect a spilled tray")
		spill.position = spill.guests[0] + Vector2.DOWN * 0.15
		spill.advance(0.05, Vector2.ZERO)
		check(spill.strikes == i + 1 and not spill.loadout and spill.target() == Job.GALLEY, "Patrons knock full trays out of your hands")
		spill.advance(2.0, Vector2.ZERO)
	check(spill.done() and spill.elapsed < Job.SEC and spill.pay() == 0, "Three spills end a shift")

func approach(target: Vector2) -> Vector2:
	return target + Vector2.DOWN * 1.25 if target.y < -5.0 else target - Vector2.RIGHT * signf(target.x) * 1.47

# Walk the floor continuously using the same movement and heading the
# keyboard controls use. Stop short of the counter or table, then serve.
func walk_to_goal(job: Job) -> bool:
	var target := job.target()
	var stop := approach(target)
	for step in 180:
		if job.done() or job.strikes:
			return false
		job.look(Vector2(Vector2.UP.angle_to(stop - job.position) - job.yaw, 0))
		if job.position.distance_to(stop) < 0.1:
			job.look(Vector2(Vector2.UP.angle_to(target - job.position) - job.yaw, 0))
			return job.interact()
		job.advance(0.04, Vector2.UP)
	return false

func stand_at_goal(job: Job) -> void:
	var target := job.target()
	job.position = approach(target)
	job.yaw = Vector2.UP.angle_to(target - job.position)

func check_traffic() -> void:
	var job := Job.new(32)
	var spawn := job.position
	var stops := [approach(Job.GALLEY), approach(Job.BAR), approach(Job.HATCH)]
	for table in Job.TABLES:
		stops.append(approach(table))
	check(job.guests.size() == 7, "Seven moving patrons share the floor with the diners")
	var aisle := INF
	var room := INF
	var clear := true
	# Circulate for a full shift before first input. No matter how long
	# the pilot reads the instructions they must have a clear first step.
	for frame in 1500:
		job.advance(0.05, Vector2.ZERO)
		for i in job.guests.size():
			var at := job.guests[i]
			clear = clear and Job.WALKABLE.has_point(at) and at.distance_to(spawn) > Job.GUEST_CLEARANCE
			for table: Vector2 in Job.TABLES:
				clear = clear and at.distance_to(table) > Job.TABLE_CLEARANCE and (absf(at.x) < 4.92 or absf(at.y - table.y) > 1.56)
			for stop in stops:
				aisle = minf(aisle, at.distance_to(stop))
			for j in i:
				room = minf(room, at.distance_to(job.guests[j]))
	check(clear and room > 1.0 and aisle > 0.95, "Walkers clear one another, booths, walls, spawn and all seven service positions")

func check_contacts() -> void:
	# Work through real orders to put each possible load on the tray.
	var loads := {0: 0, 1: Job.SOUP, 5: Job.ALE, 10: Job.SOUP | Job.ALE, 3: Job.EMPTIES}
	for actions in loads:
		var job := Job.new(23)
		for action in actions:
			stand_at_goal(job)
			check(job.interact(), "Collect a tray before testing contact")
		var index: int = 4 + actions % 3
		var pay := job.pay()
		job.position = job.guests[index] + Vector2.DOWN * 0.15
		job.advance(0.05, Vector2.UP)
		check(job.contact_index == index and job.contact_load == loads[actions] and job.contact_count == 1,
			"The contact identifies the offended walker and contents before the spill")
		check(job.pay() == pay and job.loadout == 0 and job.strikes == int(actions > 0),
			"A bump costs a strike only when carrying something and never changes tips")
		if loads[actions] == Job.EMPTIES:
			check(job.task == Job.Task.CLEAR, "Broken plates must be collected again")
		var pause := Job.SPILL_PAUSE if actions else Job.BUMP_PAUSE
		var left := job.contact_remaining(index)
		check(left <= pause and left >= pause - 0.05 and job.contact_remaining(0) == 0, "Only the offended walker stops")
		var restored := Job.new(23, JSON.parse_string(JSON.stringify(job.snapshot())))
		restored.advance(20, Vector2.ZERO)
		check(restored.guests == job.guests and restored.headings == job.headings and restored.distances == job.distances \
				and restored.contact_count == 1 and restored.contact_load == job.contact_load and is_equal_approx(restored.contact_remaining(index), left),
			"Reloading preserves the gesture, stride and exact contact location while awaiting input")
		restored.look(Vector2(0.1, 0))
		restored.advance(left - 0.01, Vector2.ZERO)
		check(restored.guests[index] == job.guests[index] and restored.distances[index] == job.distances[index] \
				and restored.guests[0] != job.guests[0], "The offended walker gestures in place while others pass")
		restored.advance(0.04, Vector2.ZERO)
		check(restored.contact_remaining(index) == 0 and restored.guests[index] != job.guests[index], "Walking resumes after the gesture")

	var pushing := Job.new(23)
	pushing.position = pushing.guests[4] + Vector2.DOWN * 0.15
	for frame in 240:
		pushing.advance(1.0 / 60.0, pushing.position.direction_to(pushing.guests[4]))
		if frame == 135:
			pushing = Job.new(23, pushing.snapshot())
	check(pushing.contact_count == 1 and pushing.recovery == 0, "Pushing continuously into one patron across a reload remains one incident")
	stand_at_goal(pushing)
	pushing.advance(0.1, Vector2.ZERO)
	pushing.interact()
	pushing.position = pushing.guests[4]
	pushing.advance(0.05, Vector2.ZERO)
	check(pushing.contact_count == 2 and pushing.strikes == 1, "Making space then hitting the same patron again counts a new spill")
	stand_at_goal(pushing)
	pushing.interact()
	pushing.position = pushing.guests[6]
	pushing.advance(0.05, Vector2.ZERO)
	check(pushing.contact_count == 2 and pushing.loadout == Job.SOUP, "The recovery interval protects a fresh order against a second patron")

func check_restore() -> void:
	# Cross a JSON boundary after every step, including the combined order.
	var route := Job.new(SERVICE_SEED)
	for i in 13:
		check(walk_to_goal(route), "Resumed route reaches step %d" % (i + 1))
		var state: Dictionary = JSON.parse_string(JSON.stringify(route.snapshot()))
		check(Job.valid_state(state), "Shift save survives JSON at step %d" % (i + 1))
		var resumed := Job.new(SERVICE_SEED, state)
		resumed.advance(80, Vector2.ZERO)
		check(resumed.awaiting_input or resumed.done(), "A restored shift waits for input")
		check(resumed.order == route.order and resumed.guests == route.guests and resumed.headings == route.headings,
			"Table order and moving traffic are restored exactly")
		check(resumed.position.is_equal_approx(route.position) and resumed.forward().is_equal_approx(route.forward()) \
				and is_equal_approx(resumed.elapsed, route.elapsed), "Position, camera and clock survive loading")
		check(resumed.task == route.task and resumed.loadout == route.loadout and resumed.pay() == route.pay(),
			"Tray contents and earnings are derived from work already completed")
		route = resumed
	check(route.done() and route.pay() == 6, "A shift restarted at each service step pays normally")
	var invalid := {"task": 20, "completed": 0.5, "strikes": 7, "distances": [1, 2, 3, 4, 5, 6, -1],
		"yaw": NAN, "elapsed": 76, "seed": "12", "pitch": -4, "x": 99, "recovery": 10, "impatient": 1,
		"contact_index": 7, "contact_count": 0.5, "contact_load": 5, "contact_latched": 1}
	for field in invalid:
		var data := route.snapshot()
		data[field] = invalid[field]
		check(not Job.valid_state(data), "Reject corrupt shift field " + field)
	var corrupt := route.snapshot()
	corrupt.task = Job.Task.SERVE
	check(not Job.valid_state(corrupt), "A completed round cannot be served twice")
	var other := Job.new(13, route.snapshot())
	check(other.pay() == 0 and not other.awaiting_input, "A stale shift seed cannot carry its tips to a new room")
	var old := Job.new(23)
	old.advance(1.2, Vector2.UP)
	for action in 5:
		stand_at_goal(old)
		old.interact()
	var legacy := old.snapshot()
	legacy.distances.resize(4)
	check(not Job.valid_state(legacy), "Truncated traffic in a new save cannot masquerade as a four-patron save")
	for field in ["contact_index", "contact_load", "contact_count", "contact_latched"]:
		legacy.erase(field)
	var new_guest := Job.new(23).guests[4]
	legacy.x = new_guest.x
	legacy.z = new_guest.y
	var upgraded := Job.new(23, legacy)
	check(Job.valid_state(legacy) and upgraded.pay() == 2 and upgraded.loadout == Job.ALE and upgraded.elapsed == old.elapsed,
		"A four-patron save keeps its earned tips, order and clock")
	check(upgraded.guests.slice(0, 4) == old.guests.slice(0, 4) and upgraded.position.distance_to(upgraded.guests[4]) > Job.GUEST_CLEARANCE,
		"The original walkers resume in place and new arrivals give a returning pilot space")
	check(Job.valid_state(upgraded.snapshot()) and Job.new(23, upgraded.snapshot()).guests == upgraded.guests,
		"A migrated room round-trips with seven walkers")

func check_checkpoints() -> void:
	var scene := Shift.new()
	root.add_child(scene)
	var saves: Array[Dictionary] = []
	scene.checkpoint.connect(func(state: Dictionary) -> void: saves.append(state))
	scene.setup("tables", 32)
	scene.set_process(false)
	scene._process(9.0)
	check(saves.size() == 1 and saves[0].elapsed == 0, "Starting a shift saves once without charging idle time")
	Input.action_press("strafe_right")
	scene._process(0.1)
	Input.action_release("strafe_right")
	scene._process(4.9)
	check(saves.size() == 2 and is_equal_approx(saves[-1].elapsed, 5.0), "Five seconds of active work produces a checkpoint")
	stand_at_goal(scene.job)
	scene._act()
	check(saves[-1].task == Job.Task.SERVE, "Pickup is saved before delivery")
	scene.job.position = scene.job.guests[0] + Vector2.DOWN * 0.15
	scene._process(0.05)
	check(saves[-1].strikes == 1 and saves[-1].task == Job.Task.FOOD, "A spill is saved immediately")
	for what in [Node.NOTIFICATION_APPLICATION_FOCUS_OUT, Node.NOTIFICATION_APPLICATION_PAUSED, Node.NOTIFICATION_WM_CLOSE_REQUEST]:
		var count := saves.size()
		scene._notification(what)
		check(saves.size() == count + 1, "An interrupted shift checkpoints its current state")
	var saved: Dictionary = JSON.parse_string(JSON.stringify(saves[-1]))
	scene.free()
	var restored := Shift.new()
	root.add_child(restored)
	restored.setup("tables", 32, false, saved)
	restored.set_process(false)
	restored._process(90.0)
	check(restored.job.awaiting_input and is_equal_approx(restored.elapsed_seconds(), saved.elapsed) \
			and is_equal_approx(restored.job.recovery, saved.recovery), "A restored room holds the timer and spill protection until input")
	check(restored.room.camera.position.x == restored.job.position.x, "The first-person view resumes at the persisted position")
	Input.action_press("strafe_left")
	restored._process(0.25)
	Input.action_release("strafe_left")
	check(is_equal_approx(restored.elapsed_seconds(), saved.elapsed + 0.25), "Movement resumes the original service clock")
	for i in 5:
		stand_at_goal(restored.job)
		restored._act()
	var carrying := restored.snapshot()
	restored.free()
	var holding := Shift.new()
	root.add_child(holding)
	holding.setup("tables", 32, true, carrying)
	holding.set_process(false)
	check(holding.room._trays[Job.ALE].visible and holding.room._delivered[holding.job.clear_booth()].visible,
		"A reload shows the drink in hand and the previous table's dirty dishes")
	holding.checkpoint.connect(func(state: Dictionary) -> void: saves.append(state))
	stand_at_goal(holding.job)
	holding._act()
	holding._process(90)
	check(saves[-1].elapsed == Job.SEC and saves[-1].task == Job.Task.CLEAR,
		"The result is checkpointed before the end-of-shift card closes")
	holding.free()
	var result := Shift.new()
	root.add_child(result)
	var paid: Array[int] = []
	result.finished.connect(func(amount: int) -> void: paid.append(amount))
	result.setup("tables", 32, false, saves[-1])
	result.set_process(false)
	result._process(3.0)
	result._clock_out()
	check(paid == [3] and result.elapsed_seconds() == Job.SEC, "A restored result settles all earned pay exactly once")
	result.free()

func tap(scene: Shift, at: Vector2, down: bool, finger := 0) -> void:
	var touch := InputEventScreenTouch.new()
	touch.pressed = down
	touch.index = finger
	touch.position = scene._canvas * at
	root.push_input(touch, true)

func check_shift() -> void:
	preload("res://scripts/pilot_bindings.gd").install({"strafe_right": KEY_RIGHT})
	var scene := Shift.new()
	root.add_child(scene)
	scene.setup("tables", 12, true, {}, "xylo", 2)
	scene.set_process(false)
	await process_frame
	var paid: Array[int] = []
	scene.finished.connect(func(credits: int) -> void: paid.append(credits))
	check(scene.world.own_world_3d and scene.world.get_camera_3d() == scene.room.camera, "An isolated 3D camera renders the room")
	check(scene.room.reduce and scene.room.patrons.size() == 4, "Four seated guests honor reduced motion")
	check(scene.room.patrons[1].android != null and scene.room.patrons[2].trunk != null
		and scene.room.patrons[3].face.has_fans, "Xylo's table shift seats the same drawn crew, including Ilex")
	check(scene.room.attendants.size() == 3, "Each counter has a service unit")
	var cook := scene.room.attendants[0]
	var rest: Vector3 = cook.arms[1].wrist_pt
	Input.action_press("strafe_right")
	Input.action_press("ui_right")
	scene._process(0.1)
	Input.action_release("strafe_right")
	Input.action_release("ui_right")
	check(is_zero_approx(scene.job.yaw), "Remapping an arrow key to move does not also turn the camera")
	preload("res://scripts/pilot_bindings.gd").install()
	check(scene.job.position.x > Job.HATCH.x and scene.room.camera.position.x == scene.job.position.x, "Pilot bindings move the first-person view")
	tap(scene, Shift.START_STICK + Vector2.UP * 102, true)
	tap(scene, Vector2(950, 410), true, 1)
	var drag := InputEventScreenDrag.new()
	drag.index = 1
	drag.relative = Vector2(64, -20)
	root.push_input(drag, true)
	scene._process(0.1)
	check(scene.job.position.y < 3.0 and scene.job.yaw > 0, "Touch walking and turning work at the same time")
	tap(scene, Shift.START_STICK, false)
	tap(scene, Vector2(950, 410), false, 1)
	stand_at_goal(scene.job)
	scene.room.refresh(scene.job, 0.1)
	var extended: Vector3 = cook.arms[1].wrist_pt
	check(extended.z < rest.z - 0.45 and extended.y > 1.1 and cook.head.rotation.x > -0.1,
		"The cook looks up and reaches over the worktop with the order")
	tap(scene, Shift.ACTION_PROMPT.get_center(), true)
	tap(scene, Shift.ACTION_PROMPT.get_center(), false)
	check(rest.is_equal_approx(cook.arms[1].wrist_pt), "Taking the order releases the gripper")
	check(scene.job.loadout == Job.SOUP and scene.room._trays[Job.SOUP].visible, "A first-person tray appears on collection")
	for i in 3:
		stand_at_goal(scene.job)
		scene._act()
	check(scene.job.pay() == 2, "The first order pays two credits with dishes")
	scene._process(90)
	scene._process(3)
	scene._clock_out()
	check(paid == [2] and scene.elapsed_seconds() == Job.SEC, "Timeout settles earned pay once with the actual service time")
	scene.free()

func check_touch_route() -> void:
	# One finger walks, one drags the camera and another taps the action.
	# Exercise the full view without setting any world coordinates directly.
	var scene := Shift.new()
	root.add_child(scene)
	scene.setup("tables", SERVICE_SEED)
	scene.set_process(false)
	var job := scene.job
	var payments: Array[int] = []
	scene.finished.connect(func(credits: int) -> void: payments.append(credits))
	await process_frame
	tap(scene, Vector2(915, 515), true, 1)
	tap(scene, Shift.START_STICK + Vector2.UP * 102, true)
	for action in 13:
		var target := job.target()
		var stop := approach(target)
		for step in 180:
			var arrived := job.position.distance_to(stop) < 0.1
			var turn := InputEventScreenDrag.new()
			turn.index = 1
			var angle := Vector2.UP.angle_to((target if arrived else stop) - job.position)
			turn.relative = Vector2(wrapf(angle - job.yaw, -PI, PI) / 0.0046, 0)
			root.push_input(turn, true)
			if arrived:
				break
			scene._process(0.04)
		check(job.can_use(), "Touch navigation reaches " + job.objective())
		if not job.can_use():
			break
		tap(scene, Shift.USE, true, 2)
		tap(scene, Shift.USE, false, 2)
		if action == 9:
			check(job.loadout == (Job.SOUP | Job.ALE), "The combined order shows both pickups on the tray")
	scene._process(3.0)
	check(payments == [6] and job.contact_count == 0 and job.elapsed < Job.SEC, "Touch can serve and clear three rounds before close")
	scene.free()

func check_wallet() -> void:
	var path := "user://cantina-%d.json" % OS.get_process_id()
	var game := preload("res://main.tscn").instantiate()
	game.normal_save_path = path
	game.settings_path = ""
	root.add_child(game)
	game.set_process(false)
	game.set_physics_process(false)
	preload("res://tests/pilot_fixture.gd").load_into(game)
	game.hud.port_console.open("cantina")
	var initial: int = game.campaign.credits
	var elapsed: float = game.campaign.voyage.board.elapsed
	game._port_order("shift", "tables", 0)
	check(game.mode == game.Mode.SHIFT and game.modal != null, "A docked pilot can start a shift")
	var scene: Shift = game.modal.get_child(0)
	scene.set_process(false)
	await process_frame
	for i in 4:
		stand_at_goal(scene.job)
		var key := InputEventKey.new()
		key.physical_keycode = KEY_SPACE
		key.pressed = true
		root.push_input(key)
	scene._process(1.5)
	var before := scene.snapshot()
	for pair in [[Node.NOTIFICATION_APPLICATION_FOCUS_OUT, Node.NOTIFICATION_APPLICATION_FOCUS_IN],
			[Node.NOTIFICATION_APPLICATION_PAUSED, Node.NOTIFICATION_APPLICATION_RESUMED]]:
		Input.action_press("strafe_up")
		scene._notification(pair[0])
		scene._process(80)
		scene._process(3)
		scene._notification(pair[1])
		scene._process(1)
		Input.action_release("strafe_up")
		scene._process(2)
		check(scene.job.awaiting_input and scene.snapshot() == before,
			"Background time and a held movement key cannot advance service or move patrons")
		check(game.mode == game.Mode.SHIFT and game.campaign.credits == initial and game.campaign.voyage.board.elapsed == elapsed,
			"Suspending a shift preserves unpaid tips and the posting deadline")
	Input.action_press("strafe_left")
	scene._process(0.25)
	Input.action_release("strafe_left")
	check(is_equal_approx(scene.elapsed_seconds(), 1.75), "Fresh navigation resumes the interrupted service clock")
	var leave := InputEventKey.new()
	leave.physical_keycode = KEY_ESCAPE
	leave.pressed = true
	root.push_input(leave)
	check(game.modal.has_node("ShiftPause") and game.campaign.credits == initial and scene.sound.paused, "Pause freezes the shift with tips unpaid")
	root.push_input(leave)
	check(not game.modal.has_node("ShiftPause") and not scene._suspended and is_equal_approx(scene.elapsed_seconds(), 1.75), "Escape again resumes the same shift")
	root.push_input(leave)
	for button: Button in game.modal.find_children("*", "Button", true, false):
		if button.text == "CLOCK OUT":
			button.pressed.emit()
			break
	check(game.mode == game.Mode.MARKET and game.modal == null, "Clock out returns to the station")
	await process_frame
	var stored := CampaignStore.new(path)
	check(stored.load_game() == OK and stored.state.voyage.shift_count == 1 and stored.state.credits == initial + 2,
		"The wallet and shift survive a checkpoint load")
	check(is_equal_approx(stored.state.voyage.board.elapsed, elapsed + 1.75), "Only time worked is charged to the mission clock")
	game.free()
	await process_frame
	DirAccess.remove_absolute(path)
