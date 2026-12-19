extends SceneTree
## Integration checks cross the real title, station, flight and file boundaries.
const Atlas := preload("res://scripts/star_atlas.gd")
const HOME := Atlas.HOME
const CAPH := HOME - 1
var game: Node3D
var path := "user://stage-two-%d.json" % OS.get_process_id()
var failures := 0
var out_dir := ""

class LockedStore extends CampaignStore:
	func save_game(_candidate: CampaignState) -> Error:
		message = "Test lock on automatic checkpoint"
		return ERR_FILE_CANT_WRITE

func _initialize() -> void:
	call_deferred("run")

func check(passed: bool, label: String) -> void:
	if not passed:
		failures += 1
		push_error(label)

func saved() -> CampaignState:
	var store := CampaignStore.new(path)
	check(store.load_game() == OK, "Checkpoint must reload: " + store.message)
	return store.state

func press(control: Node, caption: String) -> void:
	for button in control.find_children("*", "Button", true, false):
		if button.text == caption and not button.disabled and button.is_visible_in_tree():
			button.pressed.emit()
			return
	check(false, "No enabled control named " + caption)

func frames(n := 3, image := "") -> void:
	for i in n:
		await process_frame
	if not image.is_empty() and not out_dir.is_empty() and DisplayServer.get_name() != "headless":
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(out_dir.path_join(image + ".png"))

func order(action: String, arg: Variant = "", count := 0) -> void:
	game.hud.port_console.command.emit(action, arg, count)

func arrive() -> void:
	check(game.mode == game.Mode.JUMP and game.modal != null, "Transit after a valid jump")
	if game.modal != null:
		game.modal.get_child(0)._process(3.0)
	await frames()
	if game.campaign.voyage.ready(game.campaign):
		await skip_passage("port_return")

func skip_passage(leg: String) -> void:
	# Physics is advanced manually in this suite. Let the real port fade
	# finish first, then skip through the player's mapped command.
	for tick in 45:
		if game.passage != null:
			break
		await physics_frame
	check(game.sequence == leg and game.mode == game.Mode.TRANSITION, "Expected " + leg)
	var skip := InputEventAction.new()
	skip.action = "secondary"
	skip.pressed = true
	game._unhandled_input(skip)
	game._physics_process(1.0 / 60)

func run() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-dir="):
			out_dir = arg.trim_prefix("--capture-dir=")
	game = load("res://main.tscn").instantiate()
	game.normal_save_path = path
	game.automated_session = true
	root.content_scale_size = Vector2i(1920, 1080)
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
	root.size = Vector2i(1280, 720)
	root.add_child(game)
	game.set_process(false)
	game.set_physics_process(false)
	game.settings.reduced_effects = true
	game.settings.graphics_quality = 0
	await frames()
	game.hud.mission_requested.emit()
	await frames(4, "new-operation")
	check(game.mode == game.Mode.MARKET and game.hud.port_console.page == "work", "New Operation opens station work")
	check(saved().voyage.system_id == HOME and saved().ship.is_empty() and game.campaign.credits == 0, "New arrival at Astra")
	game._toggle_debug()
	var plus := InputEventKey.new()
	plus.pressed = true
	plus.keycode = KEY_KP_ADD
	for i in 5:
		game._unhandled_input(plus)
	check(saved().credits == 5000 and saved().earned == 0 and saved().assisted and saved().voyage.work.reputation == 24, "Worker grants save, cap at registration and never count as wages")
	game._toggle_debug()
	order("buy", "rook")
	game._toggle_debug()
	game._unhandled_input(plus)
	check(saved().voyage.reputation(HOME) == 5 and saved().credits == 5940, "Pilot grant affects local standing after the crew sale")
	game._toggle_debug()
	preload("res://tests/pilot_fixture.gd").load_into(game)
	await frames(4, "pilot")
	game.campaign.voyage.add_cargo("rook", "capsule", 1)
	press(game.hud.port_console, "Exchange")
	press(game.hud.port_console, "Salvage")
	press(game.hud.port_console, "Release to clinic")
	check(saved().voyage.hold_used() == 0 and saved().credits == 112 and saved().voyage.wanted == 0, "Release a rescued pilot at the clinic")
	press(game.hud.port_console, "General")
	press(game.hud.port_console, "Buy ×4")
	check(saved().voyage.cargo == {"grain": 4}, "Buy the first export through the station")
	press(game.hud.port_console, "Star chart")
	press(game.hud.port_console, "Jump     /     4 fuel")
	check(saved().voyage.system_id == CAPH and saved().voyage.fuel == 16, "Debit and arrival are durable before the visual transition")
	await arrive()
	press(game.hud.port_console, "Exchange")
	press(game.hud.port_console, "Sell ×4")
	var cash: int = game.campaign.credits
	check(cash > 112 and saved().voyage.cargo.is_empty(), "Interstellar exchange profits")
	order("fuel", 8)
	order("jump", HOME)
	await arrive()
	game.hud.port_console.map.zoom(0.5)
	var extent: float = game.hud.port_console.map.extent
	game._open_named_games()
	game._save_named_game("Trading")
	check(game.store.slot_names().has("Trading"), "Named slot from the chart")
	var trade_slot := CampaignStore.new(path).named_slot("Trading")
	check(trade_slot.load_game() == OK and is_equal_approx(trade_slot.state.voyage.chart_view.extent, extent), "Named saves include unsent chart adjustments")
	game._close_named_games()
	game.show_title()
	game.hud.mission_requested.emit()
	press(game.hud.menu, "CANCEL")
	game._continue_campaign()
	check(game.campaign.voyage.jumps == 2 and game.campaign.credits == cash - 24, "Cancelling replacement keeps the checkpoint")
	await port_jobs()
	await surface()
	await mining()
	await inspection()
	await siege()
	game._open_named_games()
	game._load_named_game("Trading")
	await frames()
	check(game.campaign.ship == "rook" and game.campaign.voyage.jumps == 2 and game.campaign.voyage.hold_used() == 0, "Revert to earlier named game without stale state")
	await commission()
	order("jump", HOME + 1)
	await arrive()
	press(game.hud.port_console, "Planets")
	press(game.hud.port_console, "Launch rescue")
	check(game.mode == game.Mode.TRANSITION and saved().phase == "launch" and game.campaign.sector == "ignis", "Ignis Prime launches the original rescue")
	game.queue_free()
	await frames()
	for file in [path, CampaignStore.new(path).named_slot("Trading").path, CampaignStore.new(path).named_slot("Belt").path]:
		if FileAccess.file_exists(file):
			DirAccess.remove_absolute(file)
	print("STAGE_TWO_FAILURES=", failures)
	quit(1 if failures else 0)

func commission() -> void:
	var console: Control = game.hud.port_console
	press(console, "Naval office")
	press(console, "Enlist with Astra Union")
	check(saved().voyage.board.navy == 0, "Enlistment is saved")
	press(console, "Resign commission")
	press(console, "Cancel")
	check(saved().voyage.board.navy == 0, "Cancelling keeps the current commission")
	press(console, "Resign commission")
	press(console, "Confirm resignation")
	var record := saved().voyage.board
	check(record.navy == -1 and record.service[0] == 1, "Confirming resignation saves past service without authority")
	game.show_title()
	game._continue_campaign()
	await frames()
	press(game.hud.port_console, "Naval office")
	press(game.hud.port_console, "Reenlist with Astra Union")
	check(saved().voyage.board.navy == 0 and saved().voyage.board.service[0] == 1, "Reenlistment after Continue grants no extra service")

func port_jobs() -> void:
	game.settings.voice_volume = 31
	game.settings.crowd_volume = 45
	game._apply_settings()
	press(game.hud.port_console, "Cantina")
	await frames(6, "contacts")
	check(game.hud.port_console.sound.voice_level == 31 and game.hud.port_console.sound.crowd_level == 45 and game.hud.port_console.sound.suppressed,
		"Port dialogue respects live voice level and automated session mute")
	var cash: int = game.campaign.credits
	var clock: float = game.campaign.voyage.board.elapsed
	for kind in ["tables", "dishes"]:
		press(game.hud.port_console, "Bus tables" if kind == "tables" else "Wash dishes")
		await frames()
		check(game.mode == game.Mode.SHIFT, "Launch " + kind)
		var shift: Control = game.modal.get_child(0)
		check(shift.sound.voice_level == 31 and shift.sound.crowd_level == 45 and shift.sound.suppressed,"Sound settings carry into " + kind)
		shift.set_process(false)
		if kind == "tables":
			shift.job.advance(1.3, Vector2.UP)
			for action in 2:
				shift.job.position = shift.job.target() + Vector2.DOWN * 1.3
				shift.job.yaw = 0.
				shift._act()
			check(shift.job.pay() == 1, "First tray earns a tip")
		else:
			shift._take_or_stack()
			shift.advance(1.5)
		shift._checkpoint()
		var live := saved()
		check(live.voyage.run == kind and live.voyage.shift.elapsed > 0, "Save the active " + kind + " shift")
		clock += live.voyage.shift.elapsed
		var tampered := live.to_dict()
		tampered.voyage.shift.seed += 1
		check(not CampaignState.new().restore(tampered).is_empty(), "Reject another port's shift")
		game._close_overlay()
		game.hud.show()
		game.show_title()
		await frames()
		game._continue_campaign()
		await frames()
		check(game.mode == game.Mode.SHIFT, "Continue " + kind)
		shift = game.modal.get_child(0)
		check(is_equal_approx(shift.elapsed_seconds(), live.voyage.shift.elapsed), "Clock paused until input after reload")
		if kind == "tables":
			shift._clock_out()
		else:
			shift._finish()
		game._shift_paid(3)
		await frames()
		check(saved().voyage.shift.is_empty() and saved().voyage.run.is_empty(), "Close the active shift")
	check(game.mode == game.Mode.MARKET and saved().credits == cash + 1 and saved().voyage.shift_count == 2, "Pay each shift exactly once")
	check(is_equal_approx(saved().voyage.board.elapsed, clock), "Elapsed time applied exactly once")
	press(game.hud.port_console, "Dr. Sable")
	press(game.hud.port_console, "Take the job")
	check(saved().voyage.contract.get("kind") == "surface", "Sign a field assignment")
	order("trade", "grain", 2)

func surface() -> void:
	var orbit: int = game.campaign.voyage.contract.planet
	order("visit", orbit)
	await skip_passage("port_return")
	order("surface")
	await frames(4, "field-mission")
	check(game.mode == game.Mode.EXPEDITION and game.expedition.target_site == game.campaign.voyage.contract.site, "Open a seeded world at the correct objective")
	game.expedition.command("cargo_hold")
	check(game.mode == game.Mode.HOLD, "Cargo menu during surface flight")
	press(game.modal, "Jettison 1 t")
	press(game.modal, "Close hold")
	game.expedition.command("pause")
	game.expedition.command("title")
	await frames()
	check(game.mode == game.Mode.TITLE and saved().voyage.expedition.size() > 0, "Checkpoint planet before leaving")
	game._continue_campaign()
	await frames()
	check(game.mode == game.Mode.EXPEDITION and game.campaign.voyage.hold_used() == 1, "Resume planet with jettisoned cargo gone")
	game.expedition.command("orbit")
	game.expedition.command("confirm")
	await frames()
	await skip_passage("port_return")
	check(game.mode == game.Mode.MARKET and not game.campaign.voyage.contract.is_empty(), "No credit for leaving before field work")
	order("abandon")
	order("visit", 0)
	await skip_passage("port_return")

func mining() -> void:
	order("mining")
	await skip_passage("belt_launch")
	check(game.mode == game.Mode.FLIGHT and game.campaign.voyage.run == "mining", "Launch asteroid mining")
	game.flight.distance = 183.0
	game.flight.hull = 68.0
	# Lock the auto slot with a fresh encounter on disk. A named save
	# must still capture the live belt, not the older phase boundary.
	game.store = LockedStore.new(path)
	game.pause_flight()
	game._open_named_games()
	game._save_named_game("Belt")
	var slot := CampaignStore.new(path).named_slot("Belt")
	check(slot.load_game() == OK and slot.state.hull == 68 and slot.state.voyage.belt_distance == 183, "Live save independent of locked autosave")
	game._close_named_games()
	game.store = CampaignStore.new(path)
	game.resume_flight()
	game._open_hold()
	await frames(3, "manifest")
	press(game.modal, "Jettison 1 t")
	press(game.modal, "Close hold")
	game.pause_flight()
	game.show_title()
	game._continue_campaign()
	await frames()
	check(game.campaign.voyage.hold_used() == 0 and game.flight.hull == 68 and game.flight.distance == 183, "Resume the correct belt with damage and cargo")
	game._finish_phase()
	await skip_passage("port_return")
	await frames()
	check(game.mode == game.Mode.MARKET and saved().hull == 68.0, "No free repairs")
	order("buy", "patch")
	check(saved().hull == 73.0, "Partial repair from ship services")

func inspection() -> void:
	# Put a banned shipment in the hold at the legal source.
	order("jump", CAPH)
	await arrive()
	game.campaign.voyage.add_cargo(game.campaign.ship, "narcotics", 1)
	order("jump", HOME)
	await arrive()
	check(saved().voyage.run == "customs", "Scan before granting access to the market")
	game.show_title()
	game._continue_campaign()
	await frames(4, "inspection")
	press(game.hud.menu, "EVADE THE SCAN")
	await frames()
	game.modal.get_child(0).finished.emit(true)
	await frames()
	await skip_passage("port_return")
	check(game.mode == game.Mode.MARKET and game.campaign.voyage.cargo.has("narcotics"), "Slip past customs with goods intact")
	order("trade", "narcotics", -1)
	check(saved().voyage.wanted_here(HOME), "Black-market activity is on file")

func siege() -> void:
	order("fuel", 12)
	order("jump", CAPH)
	await arrive()
	order("jump", HOME - 2)
	await arrive()
	await skip_passage("ambush")
	var flight: FlightState = game.flight
	check(game.mode == game.Mode.FLIGHT and game.campaign.voyage.threat == "Siege" and game.mission_world.remaining_enemies() == 12,
		"The hidden siege still intercepts a damaged scout")
	for tick in 90:
		game._physics_process(1.0 / 30)
	check(flight.hull == 73 and flight.impacts == 0 and game.mode == game.Mode.FLIGHT,
		"Skipping the approach gives the pilot control with the original hull intact")
	# Leave the Rook idle under fire to test actual combat and ejection.
	for tick in 900:
		game._physics_process(1.0 / 30)
		if game.mode != game.Mode.FLIGHT:
			break
		if tick % 6 == 0:
			await physics_frame
	check(flight.hull == 0 and flight.impacts > 1 and flight.missiles_launched > 0, "Siege weapons can destroy an undefended Rook")
	await frames()
	var state := saved()
	check(state.ship.is_empty() and state.voyage.system_id == CAPH and state.voyage.encounters.has(str(HOME - 2)), "Ejection returns to the departure port")
	game._end_ship_loss()
	game._clear_stage()
	game._show_market()
	await frames()
