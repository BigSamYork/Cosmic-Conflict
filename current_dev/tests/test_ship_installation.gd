extends SceneTree
const Fixture := preload("res://tests/pilot_fixture.gd")
var game: Node
var captures := ""
var failures := 0

func _initialize() -> void:
	call_deferred("run")

func check(ok: bool, message: String) -> void:
	if not ok:
		push_error(message)
		failures += 1

func snap(label: String) -> void:
	await process_frame
	await process_frame
	if not captures.is_empty() and DisplayServer.get_name() != "headless":
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(captures.path_join(label + ".png"))

func click(key: String) -> void:
	var node: Button = root.find_child(key, true, false)
	if not is_instance_valid(node) or not node.is_visible_in_tree():
		check(false, "Missing visible control " + key)
		return
	var center := node.get_global_rect().get_center()
	for down in [true, false]:
		var event := InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_LEFT
		event.position = center
		event.pressed = down
		root.push_input(event, true)
	await process_frame
	await process_frame

func run() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-dir="):
			captures = arg.trim_prefix("--capture-dir=")
	root.content_scale_size = Vector2i(1920, 1080)
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
	root.size = Vector2i(1280, 720)
	game = load("res://main.tscn").instantiate()
	game.normal_save_path = "user://fitting-test-%d.json" % OS.get_process_id()
	game.settings_path = ""
	root.add_child(game)
	game.set_process(false)
	game.set_physics_process(false)
	Fixture.load_into(game)
	game.campaign.reward(12000)
	game._on_station_tab_requested("exchange")
	await snap("trade")
	await click("Good_scrap")
	var before: int = game.campaign.credits
	var price: int = game.campaign.voyage.quote(game.campaign.voyage.system_id, "scrap", 1)
	await click("BuyOrder")
	check(game.campaign.credits == before - price and game.campaign.voyage.cargo.get("scrap") == 1, "Purchase one tonne from the salvage section")
	await snap("scrap")
	var bid: int = game.campaign.voyage.quote(game.campaign.voyage.system_id, "scrap", -1)
	await click("SellOrder")
	check(game.campaign.credits == before - price + bid and game.campaign.voyage.hold_used() == 0, "Sell scrap back at the new bid")
	await click("Good_firearms")
	check(game.hud.port_console.good_selected == "firearms" and not root.find_child("BuyOrder", true, false), "Banned purchases are not offered")
	await click("Good_grain")
	await click("BuyOrder")
	check(game.campaign.voyage.cargo.get("grain") == 1 and game.installation == null, "Normal goods share the same menu without triggering a fitting")
	await click("Station_jobs")
	check(game.hud.station_page() == "cantina" and not root.find_child("Duty0", true, false), "Registration opens the mission clients")
	await snap("clients")
	await click("ViewQuest")
	check(game.hud.station_page() == "bbs" and game.hud.port_console.job_kind == "relay", "Client link opens the next quest")
	await snap("quest")
	await click("SignContract")
	check(game.campaign.voyage.board.active.get("kind") == "relay", "Sign the displayed quest")
	await click("Station_exchange")
	await click("Station_active_job")
	check(game.hud.station_page() == "bbs", "Active job returns to the signed quest")
	await snap("signed")
	await click("Station_services")
	await click("Port_equipment")
	await snap("equipment")
	var cash: int = game.campaign.credits
	var cost: int = game.campaign.price("shield")
	await click("Fit_shield")
	if game.installation == null:
		check(false, "Equipment purchase starts installation")
		quit(1)
		return
	var scene = game.installation
	var saved := CampaignStore.new(game.normal_save_path)
	check(saved.load_game() == OK and saved.state.credits == cash - cost and saved.state.shield_level == 1, "Installation begins after the checkpoint")
	check(scene.DURATION >= 30 and scene.DURATION <= 60 and scene.camera.current and not game.hud.visible, "Fitting takes over the view")
	var time: float = game.campaign.voyage.board.elapsed
	for t in [0, 4, 8, 10, 13, 16, 19, 22, 24, 27, 30, 33, 35]:
		scene.advance(t - scene.elapsed)
		await snap("shield-%02d" % t)
		if t == 4:
			check(scene.crew.jetpack_plume.visible, "Droid arrives on the twin rockets")
		elif t == 22:
			check(scene.crew.weld_light.visible and scene.part.position.y < .1, "Droid welds the seated part")
	scene.advance(1.1)
	check(game.mode == game.Mode.MARKET and game.hud.visible and game.camera.current and game.hud.station_page() == "equipment", "Natural completion restores equipment")
	check(game.campaign.voyage.board.elapsed == time and game.campaign.credits == cash - cost, "No second charge or contract time")
	game._on_station_tab_requested("weapons")
	game._market_purchase("primary")
	await snap("primary")
	if game.installation != null:
		game.installation.advance(12)
		await snap("primary-12")
		await click("SkipInstallation")
	check(game.installation == null and game.hud.station_page() == "weapons" and game.campaign.primary_level == 1, "Pointer skip restores the weapon catalogue")
	game._on_station_tab_requested("equipment")
	game._port_order("buy", "scanner", 0)
	check(game.mode == game.Mode.INSTALL, "A new purchase triggers another scene")
	var esc := InputEventKey.new()
	esc.keycode = KEY_ESCAPE
	esc.pressed = true
	root.push_input(esc, true)
	await process_frame
	check(game.installation == null and game.mode == game.Mode.MARKET and game.campaign.voyage.scanner, "Keyboard skip preserves the installed part")
	game._port_order("buy", "scanner", 0)
	check(game.installation == null, "Refused order stays in the shop")
	game.hud.hide()
	game.get_node("CockpitArtworkLayer").hide()
	for hull: String in CampaignState.SHIPS:
		game.station.set_docked_view(true, hull, 0)
		var movie := preload("res://scripts/ship_installation.gd").new()
		movie.setup(game.station, "cooling", hull)
		movie.advance(19.5)
		check(movie.transform.is_finite() and movie.position.y < -5 and movie.camera.current, "Wing panel for " + hull)
		await snap("install-" + hull)
		movie.free()
	DirAccess.remove_absolute(game.normal_save_path)
	game.queue_free()
	await process_frame
	print("INSTALLATION_FAILURES=", failures)
	quit(failures)
