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
	check(saved().voyage.system_id == HOME and saved().ship == "rook" and saved().hull == 88 and saved().voyage.work.grounded and game.campaign.credits == 0, "New arrival at Astra")
	game._toggle_debug()
	var plus := InputEventKey.new()
	plus.pressed = true
	plus.keycode = KEY_KP_ADD
	for i in 5:
		game._unhandled_input(plus)
	check(saved().credits == 5000 and saved().earned == 0 and saved().assisted and saved().voyage.work.reputation == 24, "Worker grants save, cap at registration and never count as wages")
	game._toggle_debug()
	order("buy", "repair")
	game._toggle_debug()
	game._unhandled_input(plus)
	check(saved().voyage.reputation(HOME) == 5 and saved().credits == 5940, "Pilot grant affects local standing after mount repair")
	game._toggle_debug()
	preload("res://tests/pilot_fixture.gd").load_into(game)
	await station_navigation()
	preload("res://tests/pilot_fixture.gd").load_into(game)
	await frames(4, "pilot")
	game.campaign.voyage.add_cargo("rook", "capsule", 1)
	press(game.hud, "TRADE")
	press(game.hud.port_console, "Escape pod")
	press(game.hud.port_console, "Release to clinic")
	check(saved().voyage.hold_used() == 0 and saved().credits == 112 and saved().voyage.wanted == 0, "Release a rescued pilot at the clinic")
	press(game.hud.port_console, "Grain")
	game.hud.port_console.find_child("TradeQuantity", true, false).item_selected.emit(0)
	press(game.hud.port_console, "Buy 4 t / %d CR" % game.campaign.voyage.quote(HOME, "grain", 4))
	check(saved().voyage.cargo == {"grain": 4}, "Buy the first export through the station")
	press(game.hud, "TRAVEL")
	press(game.hud.port_console, "Jump to Caph   /   4 fuel")
	check(saved().voyage.system_id == CAPH and saved().voyage.fuel == 16, "Debit and arrival are durable before the visual transition")
	await arrive()
	press(game.hud, "TRADE")
	game.hud.port_console.find_child("TradeQuantity", true, false).item_selected.emit(0)
	press(game.hud.port_console, "Sell 4 t / %d CR" % game.campaign.voyage.quote(CAPH, "grain", -4))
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
	order("visit", 1)
	await skip_passage("port_return")
	press(game.hud, "DISTRESS SIGNAL")
	check(game.campaign.voyage.orbit == 1 and game.hud.port_console.selection == 0, "Distress selects the rescue world without skipping the local transfer")
	press(game.hud, "Transfer to orbit")
	await skip_passage("port_return")
	var arrival: Dictionary = game.campaign.to_dict()
	press(game.hud, "DISTRESS SIGNAL")
	await frames(3, "distress")
	check(game.mode == game.Mode.MARKET and game.hud.port_console.page == "system" and game.hud.port_console.selection == 0
		and game.campaign.to_dict() == arrival, "Distress opens the local rescue without launching or spending")
	press(game.hud.port_console, "Launch rescue")
	check(game.mode == game.Mode.TRANSITION and saved().phase == "launch" and game.campaign.sector == "ignis", "Ignis Prime launches the original rescue")
	game.queue_free()
	await frames()
	for file in [path, CampaignStore.new(path).named_slot("Trading").path, CampaignStore.new(path).named_slot("Belt").path]:
		if FileAccess.file_exists(file):
			DirAccess.remove_absolute(file)
	print("STAGE_TWO_FAILURES=", failures)
	quit(1 if failures else 0)

func escape() -> void:
	var key := InputEventKey.new()
	key.physical_keycode = KEY_ESCAPE
	key.keycode = KEY_ESCAPE
	key.pressed = true
	game.automated_session = false
	root.push_input(key, true)
	key.pressed = false
	root.push_input(key, true)
	game.automated_session = true

func mouse_press(caption: String) -> void:
	await frames()
	for button: Button in game.hud.find_children("*", "Button", true, false):
		if button.text == caption and button.is_visible_in_tree() and not button.disabled:
			var center := button.get_global_rect().get_center()
			game.automated_session = false
			for down: bool in [true, false]:
				var event := InputEventMouseButton.new()
				event.button_index = MOUSE_BUTTON_LEFT
				event.position = center
				event.pressed = down
				root.push_input(event, true)
			game.automated_session = true
			return
	check(false, "Missing pointer target " + caption)

func station_navigation() -> void:
	var hud: FlightHUD = game.hud
	check(hud.station_nav.find_child("Station_distress", true, false) == null, "Astra has no local rescue beacon")
	var slot := CampaignStore.new(path).named_slot("ReturnCheck")
	check(slot.save_game(game.campaign) == OK, "Create an isolated named checkpoint")
	game.campaign.hull = 78
	game.campaign.voyage.fuel = 10
	var routes := {
		"chart":["Select current system", "Intel"], "system":["Local planets"], "exchange":["TRADE", "Scrap"],
		"services":["SHIP"], "cantina":["JOBS", "Cantina"], "bbs":["Bulletin board", "Passenger charter"],
		"navy":["Naval office"], "stats":["MENU", "PILOT RECORDS"], "hangar":["HANGAR", "[4] MY SHIP"],
		"settings":["MENU", "SETTINGS & CONTROLS"], "fleet":["SHIP", "Ships & fleet"]
	}
	var passes := 0
	for page: String in routes:
		for label: String in routes[page]:
			press(hud, label)
		await frames(3, "return-" + page)
		check(hud.station_page() == page, "Reach " + page)
		check(root.get_visible_rect().encloses(hud.menu.get_global_rect()), "Panel fits: " + page)
		if hud.station_nav.visible:
			check(root.get_visible_rect().encloses(hud.station_nav.get_global_rect()) and not hud.station_nav.get_global_rect().intersects(hud.menu.get_global_rect()), "Header fits: " + page)
		if page == "stats":
			press(hud, "HALL OF FAME")
			press(hud, "BACK")
			check(hud.station_page() == "stats", "Records return to pilot statistics without looping")
		for use_key: bool in [false, true]:
			press(hud, "MENU")
			press(hud, "SAVE / LOAD")
			check(game.mode == game.Mode.NAMED_GAMES, "Open checkpoints from " + page)
			if use_key:
				escape()
			else:
				press(hud, "BACK")
			var ok: bool = hud.station_page() == page and game.mode == game.Mode.MARKET
			match page:
				"chart": ok = ok and hud.port_console.selection == HOME and hud.port_console.detail == "intel" and root.gui_get_focus_owner().name == "System_intel"
				"exchange": ok = ok and hud.port_console.good_selected == "scrap" and hud.port_console.compare == CAPH
				"bbs": ok = ok and hud.port_console.job_kind == "passenger"
				"hangar": ok = ok and game.hangar_observation and game.hangar_cam_preset == 3
			check(ok, "Restore %s via %s" % [page, "Escape" if use_key else "Back"])
			passes += int(ok)
			await frames(1)
	print("STATION_RETURNS=", passes, "/22")
	await mouse_press("TRADE")
	await mouse_press("Grain")
	await frames(3, "trade-empty")
	var buttons := hud.find_children("*", "BaseButton", true, false).filter(func(b: BaseButton) -> bool: return b.is_visible_in_tree())
	var disabled := buttons.filter(func(b: BaseButton) -> bool: return b.disabled)
	print("EMPTY_EXCHANGE_BUTTONS=", buttons.size(), " DISABLED=", disabled.size())
	check(buttons.size() <= 40 and disabled.size() < 4, "One selector per commodity without a wall of disabled controls")
	await mouse_press("Scrap")
	await mouse_press("MENU")
	await mouse_press("SAVE / LOAD")
	await mouse_press("BACK")
	check(hud.station_page() == "exchange" and hud.port_console.good_selected == "scrap" and root.gui_get_focus_owner().name == "Good_scrap", "Pointer round trip restores the focused commodity")
	press(hud, "TRAVEL")
	check(hud.port_console.selection == HOME and hud.port_console.detail == "intel", "Section changes preserve the chart subject")
	press(hud, "SHIP")
	press(hud, "Weapons & ammo")
	await frames(3, "weapons")
	check(root.get_visible_rect().encloses(hud.menu.get_global_rect()), "Weapon catalogue fits")
	press(hud, "HANGAR")
	press(hud, "SHIP")
	press(hud, "Patch +5 hull   /   25 CR")
	game._finish_installation()
	press(hud, "Buy 1 fuel / 2 CR")
	check(saved().hull == 83 and saved().voyage.fuel == 11 and saved().credits == 85, "Exact service quotes and balances")
	press(hud, "Fuel 11/42")
	check(root.gui_get_focus_owner().name == "Fuel1" and saved().credits == 85, "Fuel shortcut focuses the order without spending")
	press(hud, "Equipment")
	await frames(3, "equipment")
	check(hud.port_console.find_child("Fit_drive", true, false).disabled and hud.port_console.find_child("Fit_shield", true, false) != null and saved().credits == 85, "Drive and deflector together without auto-purchase")
	press(hud, "TRADE")
	press(hud, "Grain")
	var cost: int = game.campaign.voyage.quote(HOME, "grain", 2)
	hud.port_console.find_child("TradeQuantity", true, false).item_selected.emit(2)
	press(hud, "Buy 2 t / %d CR" % cost)
	check(saved().credits == 85 - cost and saved().voyage.hold_used() == 2, "Quantity uses actual multi-tonne quote")
	var affordable: int = saved().credits / 2
	var partial := hud.menu.find_child("Fuel%d" % affordable, true, false) as Button
	check(partial != null and partial.text == "Max +%d / %d CR" % [affordable, 2 * affordable], "Partial fuel purchase names the exact affordable amount")
	press(hud, "JOBS")
	press(hud, "Cantina")
	press(hud, "Mara Dun")
	press(hud, "Take the job")
	press(hud, "HANGAR")
	await frames(3, "active-job")
	press(hud, "Active job: Caph")
	press(hud, "Abandon contract")
	await frames(3, "keep-contract")
	check(root.gui_get_focus_owner().text == "Keep contract", "Keep is the default")
	escape()
	check(saved().voyage.contract.get("kind") == "delivery" and saved().voyage.cargo.freight == 2, "Escape keeps freight")
	press(hud, "Abandon contract")
	press(hud, "Confirm abandonment")
	check(saved().voyage.contract.is_empty() and not saved().voyage.cargo.has("freight") and saved().voyage.waypoint == -1, "Explicit abandonment clears matching freight and waypoint")
	press(hud, "Bulletin board")
	press(hud, "Express parcel")
	press(hud, "Sign contract")
	press(hud, "Abandon contract")
	escape()
	check(saved().voyage.board.active.get("kind") == "parcel", "Escape keeps a signed civilian posting")
	press(hud, "Abandon contract")
	press(hud, "Confirm abandonment")
	press(hud, "Naval office")
	press(hud, "Enlist with Astra Union")
	press(hud, "Station escort")
	press(hud, "Sign contract")
	press(hud, "Abandon contract")
	escape()
	check(saved().voyage.board.active.get("kind") == "defense", "Escape keeps a signed naval order")
	DirAccess.remove_absolute(path)
	game.show_title()
	await frames(3, "title-named")
	press(hud, "LOAD GAME")
	press(hud, "LOAD SELECTED GAME")
	var stale: Button
	for button: Button in hud.menu.find_children("*", "Button", true, false):
		if button.text == "LOAD GAME":
			stale = button
	escape()
	stale.pressed.emit()
	check(hud.mode == "named_games" and not FileAccess.file_exists(path), "Cancel named-only load without replacing autosave")
	press(hud, "LOAD SELECTED GAME")
	press(hud, "LOAD GAME")
	check(saved().credits == 112 and hud.station_history.is_empty() and hud.station_page() == "chart", "Title load starts a fresh navigation history")
	escape()
	check(hud.mode == "station_menu", "Escape at a station root opens Menu")
	escape()
	check(hud.station_page() == "chart", "Escape closes Menu without leaving port")
	game.campaign.eject()
	game._resume_checkpoint()
	await frames(3, "recovery")
	check(hud.station_page() == "fleet" and hud.station_nav.find_child("Station_chart", true, false).disabled and hud.menu.find_child("PatchHull", true, false) == null, "Ejection leads to fleet, not paid repairs")
	game._on_station_tab_requested("services")
	check(hud.station_page() == "fleet", "A missing hull cannot open service")
	game.show_title()
	await frames(3, "title-both")
	check(root.gui_get_focus_owner().text == "CONTINUE", "Automatic save has first focus")
	game.start_flight()
	game.pause_flight()
	await frames(3, "training-pause")
	press(hud, "LOAD GAME")
	escape()
	check(game.mode == game.Mode.PAUSE and hud.mode == "pause", "Training load returns to Pause")
	press(hud, "SETTINGS & CONTROLS")
	escape()
	check(game.mode == game.Mode.PAUSE and hud.mode == "pause", "Closing controls does not resume flight")
	game.show_title()
	DirAccess.remove_absolute(slot.path)

func commission() -> void:
	press(game.hud, "JOBS")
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
	press(game.hud, "JOBS")
	press(game.hud.port_console, "Naval office")
	press(game.hud.port_console, "Reenlist with Astra Union")
	check(saved().voyage.board.navy == 0 and saved().voyage.board.service[0] == 1, "Reenlistment after Continue grants no extra service")

func port_jobs() -> void:
	game.settings.voice_volume = 31
	game.settings.crowd_volume = 45
	game._apply_settings()
	press(game.hud, "JOBS")
	check(game.hud.port_console.page == "cantina" and game.hud.port_console.sound.last_line.begins_with("greet"), "Registered pilots meet clients instead of receiving a kitchen briefing")
	await frames(6, "contacts")
	check(game.hud.port_console.sound.voice_level == 31 and game.hud.port_console.sound.crowd_level == 45 and game.hud.port_console.sound.suppressed,
		"Port dialogue respects live voice level and automated session mute")
	var cash: int = game.campaign.credits
	var clock: float = game.campaign.voyage.board.elapsed
	for kind in ["tables", "dishes"]:
		press(game.hud.port_console, "Station shifts")
		var index: int = game.campaign.voyage.Work.JOBS.find(kind)
		game.hud.port_console.find_child("Duty%d" % index, true, false).pressed.emit()
		press(game.hud.port_console, "Start shift    /    " + game.campaign.voyage.Work.LABELS[index])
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
	press(game.hud.port_console, "Dr. Mira Vance")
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
	game._finish_installation()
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
