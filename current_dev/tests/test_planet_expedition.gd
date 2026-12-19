extends SceneTree

const Expedition := preload("res://scripts/planet_expedition.gd")
const Keys := preload("res://scripts/pilot_bindings.gd")
const Sites := preload("res://scripts/planet_sites.gd")
const Atlas := preload("res://scripts/star_atlas.gd")
const STEP := 1.0 / 30.0
var failures := 0
var capture := ""
var last_save: Dictionary
var station: Dictionary
var title: Dictionary
var holds := 0
var chase := false

func _initialize() -> void:
	call_deferred("run")

func check(ok: bool, reason: String) -> void:
	if not ok:
		push_error(reason)
		failures += 1

func run() -> void:
	Keys.install()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-dir="):
			capture = arg.trim_prefix("--capture-dir=")
	root.size = Vector2i(1600, 900)
	root.content_scale_size = root.size
	root.unfocusable = true
	root.mouse_passthrough = true
	AudioServer.set_bus_mute(0, true)
	_check_sites()
	for i in range(6):
		var planet := Atlas.planet(Atlas.HOME, 0)
		if i != 4:
			planet = {"seed": 832+179*i, "name": "Arcturus V", "biome": Sites.BIOMES[i]}
		await _visit(planet, i)
	await _operation("recon")
	await _operation("strike")
	await _failures()
	await process_frame
	if DisplayServer.get_name() == "headless":
		await _campaign()
	else:
		await preload("res://tests/native_render.gd").wait_for_mix(self)
	print("PLANET_EXPEDITION_FAILURES=", failures)
	quit(mini(1, failures))

func _check_sites() -> void:
	for i in 512:
		var world := {"seed": i * 1371}
		var pads := Sites.waypoints(world)
		check(pads == Sites.waypoints(world) and pads.size() == 3, "Repeatable landing zones")
		for j in 3:
			check(pads[j].length() <= 661 and pads[j].distance_to(pads[(j+1)%3]) > 480, "Sites stay distinct and reachable")
			check(Sites.site_name(world, j) != Sites.site_name(world, (j+1)%3), "Named destinations")
	check(Sites.valid_state({}) and not Sites.valid_state({"mode": "flight"}), "Only a new expedition may omit pose data")

func _create(planet: Dictionary, index: int, state := {}) -> Expedition:
	var game := Expedition.new()
	root.add_child(game)
	game.checkpoint.connect(func(data: Dictionary) -> void:
		check(Sites.valid_state(data), "Each autosave must be independently restorable")
		last_save = JSON.parse_string(JSON.stringify(data)))
	game.returned.connect(func(data: Dictionary) -> void: station = data)
	game.exit_requested.connect(func(data: Dictionary) -> void: title = data)
	game.cargo_requested.connect(func() -> void: holds += 1)
	game.camera_changed.connect(func(active: bool) -> void: chase = active)
	game.setup(planet, state, index % 3 if index < 5 else -1, ["rook", "titan", "hawk", "bastion", "rook", "emergency"][index], index != 0)
	game.set_physics_process(false)
	return game

func _press(game: Expedition, action: String) -> void:
	var key := InputEventAction.new()
	key.action = action
	key.pressed = true
	game._input(key)

func _key(game: Expedition, code: Key) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.keycode = code
	event.pressed = true
	game._input(event)

func _walk_to(game: Expedition, distance: float) -> void:
	for n in 320:
		if game.foot.distance_to(game.walk_goal()) <= distance:
			return
		if n % 10 == 0:
			_press(game, "next_waypoint")
		game.advance(STEP, Vector2.UP, 0.0)
	check(false, "A walking route must be clear of obstacles")

func _visit(planet: Dictionary, i: int) -> void:
	last_save.clear()
	station.clear()
	holds = 0
	var game := _create(planet, i)
	await process_frame
	check(game.modal.is_empty(), "Flight starts unpaused")
	if i == 0:
		var legacy := game.snapshot()
		legacy.erase("flight_pose")
		check(Sites.valid_state(legacy), "Older saved flights without attitude still load")
		for pose: Variant in [false, [1,0], [NAN,0,0], [1,4,0], [42,0,-1]]:
			var malformed := legacy.duplicate()
			malformed.flight_pose = pose
			check(not Sites.valid_state(malformed), "Reject invalid flight attitudes")
	var site := game.selected
	for j in game.pads.size():
		var pad: Vector2 = game.basin.pads[j]
		check(is_equal_approx(game.basin.terrain(pad + Vector2(27, -29)), game.pads[j].position.y), "Flat apron and walking area")
	_press(game, "surface_use")
	check(game.mode == "flight", "Landing outside the marked zone is refused")
	_press(game, "cargo_hold")
	game.advance(STEP, Vector2.RIGHT, 1.0)
	check(game.modal == "cargo" and holds == 1 and game.elapsed == 0, "Jettison screen suspends free flight")
	game.resume_cockpit()
	_press(game, "autopilot")
	check(game.autopilot == (i != 0), "Only fitted autopilots engage")
	if i == 0:
		for tap in 3:
			_press(game, "throttle_up")
	for n in 1200:
		game.advance(STEP, Vector2.ZERO, 0)
		if n == 98:
			check(game.cockpit.visible and not game.hull.visible, "Surface flight starts inside the fitted cockpit")
			await _capture("cockpit-%d" % i)
			var pose := game.snapshot()
			_press(game, "camera_view")
			check(chase and game.hull.visible and not game.cockpit.visible and game.snapshot() == pose, "Camera toggle leaves ship position, course and contract unchanged")
			await _capture("approach-%d" % i)
		if game.near_pad() == site and game.speed <= Expedition.LAND_SPEED and not game.autopilot:
			break
	check(game.near_pad() == site, "Both manual and assisted flight can reach the selected pad")
	_press(game, "surface_use")
	check(game.mode == "landed" and game.speed == 0 and game.transition > 0, "Descent is committed once")
	for n in 122:
		game.advance(STEP, Vector2.ZERO, 0)
	check(game.gear.visible and game.shadow.visible and not game.exhaust.visible, "Landing gear supports the parked ship")
	await _capture("landed-%d" % i)
	_press(game, "surface_use")
	check(game.mode == "walk", "Disembark at the landing pad")
	_press(game, "cargo_hold")
	game.command("orbit")
	check(game.modal.is_empty() and holds == 1, "Cannot jettison or leave a ship behind while on foot")
	_walk_to(game, 2.25)
	await _capture("breaker-%d" % i)
	_press(game, "surface_use")
	check(game.has_stage(game.prepared, site) and game.completed_site == -1, "Preparation is required before finishing")
	var saved := last_save.duplicate()
	if i == 0:
		for key in ["x", "speed", "walk_yaw", "prepared", "completed_site", "mode", "auto"]:
			var bad := saved.duplicate()
			bad[key] = 9999.1
			check(not Sites.valid_state(bad), "Reject invalid " + key)
		var invalid := saved.duplicate()
		invalid.completed_site = site
		check(not Sites.valid_state(invalid), "No contract payout before a survey")
		invalid = saved.duplicate()
		invalid.yaw = NAN
		check(not Sites.valid_state(invalid), "Reject nonfinite pose")
		_press(game, "pause")
		await _capture("pause")
		game.command("title")
		check(Sites.valid_state(title) and title.mode == "walk", "Save and quit preserves a field operation")
	game.queue_free()
	await process_frame
	check(Sites.valid_state(saved), "JSON round trip")
	game = _create(planet, i, saved)
	await process_frame
	check(game.mode == "walk" and game.has_stage(game.prepared, site), "Resume on foot at the right objective")
	_walk_to(game, 2.48)
	await _capture("task-%d" % i)
	_press(game, "surface_use")
	check(game.has_stage(game.surveyed, site) and game.completed_site == game.target_site, "Contract credit is limited to the requested site")
	_walk_to(game, 8.1)
	_press(game, "surface_use")
	check(game.mode == "landed", "Reboard after a successful field operation")
	_press(game, "throttle_up")
	for n in 70:
		game.advance(STEP, Vector2.ZERO, 0)
	_press(game, "next_waypoint")
	check(game.mode == "flight" and game.selected != site, "Fly on to another site")
	if i == 1:
		_press(game, "autopilot")
		for n in 1200:
			game.advance(STEP, Vector2.ZERO, 0)
			if not game.autopilot:
				break
		check(game.near_pad() == game.selected, "Autopilot turns through the full bearing to the second destination")
	game.command("orbit")
	check(station.is_empty() and game.modal == "orbit", "Confirm before leaving the surface")
	if i == 0:
		Keys.install({"pause": KEY_ENTER, "surface_use": KEY_UP})
		_key(game, KEY_ENTER)
		check(game.modal.is_empty() and station.is_empty(), "A pilot's cancel key takes priority over menu defaults")
		game.command("orbit")
		_key(game, KEY_UP)
	elif i == 1:
		Keys.install({"secondary": KEY_DOWN, "strafe_up": KEY_SPACE})
		_key(game, KEY_SPACE)
		check(game.dialog_focus == "pause" and station.is_empty(), "Remapped movement selects cancel without accepting it")
		_key(game, KEY_SPACE)
		_key(game, KEY_DOWN)
	elif i == 2:
		_key(game, KEY_ENTER)
	else:
		game.command("confirm")
	Keys.install()
	check(Sites.valid_state(station) and station.get("completed_site", -2) == game.target_site, "Station receives the completed objective")
	game.queue_free()
	await process_frame

func _sortie(orders: Dictionary, state := {}) -> Expedition:
	var game := Expedition.new()
	root.add_child(game)
	game.checkpoint.connect(func(data: Dictionary) -> void:
		check(Sites.valid_state(data) and Sites.valid_state(JSON.parse_string(JSON.stringify(data))), "Military checkpoint survives JSON")
		last_save = data.duplicate(true))
	game.returned.connect(func(data: Dictionary) -> void: station = data)
	game.setup(Atlas.planet(Atlas.HOME, 0), state, 0, "rook", true, 1, true, {}, orders)
	game.set_physics_process(false)
	return game

func _operation(kind: String) -> void:
	station.clear()
	var orders := {"kind": kind, "remaining": 120, "hull": 100, "shields": 50, "max_hull": 100, "max_shields": 100}
	var game := _sortie(orders)
	await process_frame
	_press(game, "secondary")
	check(game.completed_site == -1 and not game.operation.launch, "No release at long range")
	_press(game, "autopilot")
	var before := game.operation.remaining
	_press(game, "pause")
	game.advance(2, Vector2.ZERO, 0)
	check(game.operation.remaining == before, "Pause freezes the deadline")
	_press(game, "pause")
	var defender_hit := false
	for i in 1650:
		game.advance(STEP, Vector2.ZERO, 0)
		if game.operation.aim != null and not defender_hit:
			_press(game, "primary")
			defender_hit = true
		if game.operation.locked:
			break
	check(defender_hit and game.operation.locked, "Track guards and acquire a close-range lock")
	game.command("orbit")
	check(game.modal.is_empty(), "Clear the restricted zone to make orbit")
	await _capture(kind + "-lock")
	_press(game, "secondary")
	if kind == "strike":
		check(game.operation.launch and game.completed_site == -1, "Launch precedes installation impact")
		check(game.operation.origin.y < game.hull.position.y - 1.6, "Payload releases clear of the fuselage")
		_press(game,"autopilot")
		check(not game.autopilot,"Autopilot cannot pull the pilot back into an outgoing strike")
		game.advance(STEP, Vector2.ZERO, 0)
	else:
		check(game.completed_site == 0 and not game.operation.launch, "Shutter records one close-range exposure")
	await _capture(kind + "-release")
	var save: Dictionary = JSON.parse_string(JSON.stringify(game.snapshot()))
	check(Sites.valid_state(save), "An armed payload or completed photo survives save")
	var bad := save.duplicate(true)
	bad.operation.guards[1] = -1
	check(not Sites.valid_state(bad), "Reject invalid defenses")
	bad = save.duplicate(true)
	bad.operation.remaining = -45
	check(not Sites.valid_state(bad), "Reject an invalid deadline")
	game.queue_free()
	await process_frame
	game = _sortie(orders, save)
	await process_frame
	check(PackedInt32Array(game.operation.guards) == PackedInt32Array(save.operation.guards) \
		and is_equal_approx(game.operation.remaining, save.operation.remaining), "Restored defenses and clock")
	for i in 52:
		game.advance(STEP, Vector2.ZERO, 0)
	check(game.completed_site == 0 and not game.operation.failed, "Hostile objective completed")
	if kind == "strike":
		check(game.operation.flight == 1 and game.operation.guards[0] == 0 and game.operation.guards[1] == 0, "Direct strike disables both ground batteries")
	await _capture(kind + "-complete")
	for i in 280:
		game.advance(STEP, Vector2.ZERO, 1)
		if game.operation.can_leave():
			break
	check(game.operation.can_leave(), "Fly clear of the base under fire")
	game.command("orbit")
	game.command("confirm")
	check(station.get("completed_site", -1) == 0 and Sites.valid_state(station) and station.operation.remaining > 0, "Return with the report before time runs out")
	game.queue_free()
	await process_frame

func _failures() -> void:
	for lethal in [false, true]:
		station.clear()
		var orders := {"kind":"strike", "remaining": 120 if lethal else 0.6, "hull": 28.0,
			"shields":0.0, "max_hull": 100.0, "max_shields": 0.0}
		var game := _sortie(orders)
		await process_frame
		_press(game, "autopilot")
		var missile := false
		var laser := false
		for n in 1600:
			game.advance(STEP, Vector2.ZERO, 0)
			if not game.operation.seekers.is_empty():
				missile = true
			if game.operation.warning == "LASER LOCK":
				laser = true
			if not station.is_empty():
				break
		check(not station.is_empty() and station.operation.failed and station.completed_site == -1 and Sites.valid_state(station), "No reward on failure")
		if lethal:
			check(missile and laser and game.operation.hull == 0 and game.operation.damage == 28.0, "Defenses launch missiles, track the pilot and inflict persistent damage")
		else:
			check(game.operation.remaining == 0 and game.operation.hull == 28.0, "Timeout preserves hull and denies payout")
		game.queue_free()
		await process_frame

func _approach(game: Expedition, site: int) -> void:
	for i in 3:
		if game.selected == site:
			break
		_press(game, "next_waypoint")
	var bearing := Vector2.UP.angle_to(game.basin.pads[site] - game.position_xz)
	for n in 64:
		var error := angle_difference(game.yaw, bearing)
		if absf(error) < 0.029:
			break
		game.advance(STEP, Vector2.RIGHT * signf(error), 0)
	for tap in 3:
		_press(game, "throttle_up")
	for i in 1200:
		game.advance(STEP, Vector2.ZERO, 0)
		if game.near_pad() == site:
			break
	_press(game, "surface_use")
	game.advance(4.0, Vector2.ZERO, 0)
	_press(game, "surface_use")
	check(game.mode == "walk" and game.selected == site, "Unassisted turn and landing at a chosen site")
	_walk_to(game, 2.25)
	_press(game, "surface_use")

func _finish_task(game: Expedition) -> void:
	_walk_to(game, 2.48)
	_press(game, "surface_use")
	_walk_to(game, 8.1)
	_press(game, "surface_use")
	check(game.mode == "landed" and game.has_stage(game.surveyed,game.selected), "Complete a survey and reboard")

func _dock(main: Node) -> void:
	check(main.sequence == "port_return", "Planet transfers and returns show the station approach")
	main._physics_process(16.0)
	check(main.mode == main.Mode.MARKET and main.hud.port_console.page == "system", "Dock at the selected orbit")

func _campaign() -> void:
	# The initial field assignment is always in the home system. Survey its
	# pad first without a contract, then return on a paid job at that site.
	var path := "user://expedition-%d.json" % OS.get_process_id()
	var main := preload("res://main.tscn").instantiate()
	main.normal_save_path = path
	main.settings_path = ""
	root.add_child(main)
	main.set_process(false)
	main.set_physics_process(false)
	preload("res://tests/pilot_fixture.gd").load_into(main)
	var job := preload("res://scripts/cantina_jobs.gd").offer(Atlas.HOME,0,"surface")
	var key := str(job.target * 10 + job.planet)
	var other: int = (job.site + 1) % 3
	var both: int = (1 << job.site) | (1 << other)
	main._port_order("trade", "grain", 1)
	var initial: int = main.campaign.credits
	main._port_order("visit", job.planet, 0)
	_dock(main)
	main._port_order("surface", "", 0)
	var game: Expedition = main.expedition
	game.set_physics_process(false)
	check(game.target_site == -1 and not game.fitted, "Rook can explore without autopilot or orders")
	game.advance(12.2,Vector2.ZERO,0)
	game.advance(12.3,Vector2.ZERO,0)
	check(is_equal_approx(main.campaign.voyage.board.elapsed,24.5), "Stationary checkpoints keep the mission clock running")
	_press(game, "cargo_hold")
	main._discard("grain",1,main.modal.get_child(0))
	main._close_hold()
	check(game.modal.is_empty() and main.campaign.voyage.cargo.is_empty(), "Jettison persists in the active expedition")
	_press(game,"camera_view")
	_press(game,"throttle_up")
	game.steer(Vector2(0,-0.75))
	game.advance(0.25, Vector2.RIGHT, 0)
	var turn := game.hull.transform
	var speed := game.speed
	_press(game,"pause")
	_press(game,"ui_up")
	_press(game,"ui_accept")
	await process_frame
	main._continue_campaign()
	game = main.expedition
	game.set_physics_process(false)
	check(game.hull.transform.is_equal_approx(turn) and is_equal_approx(game.speed,speed) and game.chase_camera,
		"Continue preserves actual height, bank, throttle and camera during a manual climb")
	_press(game,"throttle_down")
	_approach(game,job.site)
	_finish_task(game)
	_press(game,"throttle_up")
	game.advance(2.4,Vector2.ZERO,0)
	_approach(game,other)
	_finish_task(game)
	_press(game,"secondary")
	_press(game,"ui_accept")
	_dock(main)
	check(main.mode == main.Mode.MARKET and main.campaign.credits == initial and main.campaign.voyage.surveys.get(key) == both,
		"Returning to orbit records both surveys without paying a job")
	await process_frame
	main._port_order("accept","surface",0)
	check(main.campaign.voyage.surface_target() == job.site,"Cantina assignment points to the selected planet")
	main._port_order("visit",1 if job.planet == 0 else 0,0)
	_dock(main)
	check(main.campaign.voyage.surface_target() == -1,"A different planet never inherits the assignment")
	main._port_order("visit",job.planet,0)
	_dock(main)
	main._port_order("surface","",0)
	game = main.expedition
	game.set_physics_process(false)
	check(game.selected == job.site and game.surveyed == (1 << other) and game.prepared == game.surveyed,
		"Only the requested pad reopens for new work")
	_approach(game,job.site)
	var walk := game.foot
	var first_half := game.elapsed
	_press(game,"pause")
	_press(game,"ui_down")
	_press(game,"ui_accept")
	check(main.mode == main.Mode.TITLE and main.expedition == null,"Keyboard navigation skips unavailable orbital departure on foot")
	await process_frame
	main._continue_campaign()
	game = main.expedition
	game.set_physics_process(false)
	check(game.mode == "walk" and game.foot.is_equal_approx(walk) and game.prepared == both and game.surveyed == (1 << other)
		and game.target_site == job.site and game.completed_site == -1, "Continue restores the requested task at the right terminal")
	check(main.campaign.voyage.cargo.is_empty() and main.campaign.voyage.board.elapsed > first_half, "Cargo and elapsed time survive a reload")
	_finish_task(game)
	check(game.completed_site == job.site and main.campaign.credits == initial, "On-foot completion defers payment to orbit")
	_press(game,"secondary")
	_press(game,"ui_accept")
	_dock(main)
	var loaded := CampaignStore.new(path)
	check(loaded.load_game() == OK and loaded.state.credits == initial + job.pay and loaded.state.voyage.jobs_done == 1
		and loaded.state.voyage.surveys.get(key) == both and loaded.state.voyage.expedition.is_empty()
		and loaded.state.voyage.contract.is_empty(), "One saved payout for one completed contract")
	await _campaign_strike(main)
	main.free()
	await process_frame
	DirAccess.remove_absolute(path)

func _campaign_strike(main) -> void:
	# A military objective on a fully surveyed planet must start separately
	# and resume the in-flight payload without a second launch or reward.
	var pilot: CampaignState = main.campaign
	var v := pilot.voyage
	v.board.enlist(v,0)
	v.board.service[0] = 4
	check(v.board.sign(pilot,"strike").is_empty(), "Sign a licensed naval deployment")
	var posting := v.board.active
	for i in 20:
		if v.system_id == posting.target:
			break
		var hop := Atlas.next_hop(v.system_id,posting.target,v.jump_range(),v.board.has_permit)
		v.fuel = v.TANK
		if hop < 0 or not v.jump(pilot,hop).is_empty():
			check(false,"Route to the deployment")
			return
		if v.run == "skirmish":
			v.finish_run(pilot)
	v.visit(pilot, posting.planet)
	var key := str(v.system_id * 10 + v.orbit)
	v.surveys[key] = 7
	var before := pilot.credits
	main._port_order("surface","",0)
	var game: Expedition = main.expedition
	game.set_physics_process(false)
	check(game.surveyed == 0 and game.target_site == posting.site and game.operation != null, "Military dispatch ignores old field surveys")
	for tap in 7:
		_press(game,"throttle_up")
	for i in 720:
		game.advance(STEP,Vector2.ZERO,0)
		if game.operation.locked:
			break
	check(game.operation.locked, "Manual aircraft can line up a strike")
	game.operation._hit(3.0)
	_press(game,"secondary")
	game.advance(0.41,Vector2.ZERO,0)
	var flight := game.operation.flight
	var remaining := game.operation.remaining
	var hull := game.operation.hull
	_press(game,"pause")
	_press(game,"ui_up")
	_press(game,"ui_accept")
	check(main.mode == main.Mode.TITLE and flight > 0 and flight < 1,"Save during the drop")
	await process_frame
	main._continue_campaign()
	game = main.expedition
	game.set_physics_process(false)
	check(game.operation.launch and is_equal_approx(game.operation.flight,flight) and game.operation.hull == hull
		and is_equal_approx(game.operation.remaining,remaining), "Resume the exact payload, damage and countdown")
	for i in 240:
		game.advance(STEP,Vector2.ZERO,0)
		if game.can_leave():
			break
	check(game.can_leave() and game.completed_site == posting.site, "Detonate once and clear hostile airspace")
	_press(game,"secondary")
	_press(game,"ui_accept")
	_dock(main)
	var stored := CampaignStore.new(main.normal_save_path)
	check(stored.load_game() == OK and stored.state.voyage.board.returning and stored.state.voyage.surface_target() == -1
		and stored.state.credits == before and stored.state.voyage.surveys.get(key) == 7,
		"Return orders persist without overwriting civilian surveys or paying early")

func _capture(id: String) -> void:
	if capture.is_empty() or DisplayServer.get_name() == "headless":
		return
	await process_frame
	await RenderingServer.frame_post_draw
	check(root.get_texture().get_image().save_png(capture.path_join(id + ".png")) == OK, "Save native frame")
