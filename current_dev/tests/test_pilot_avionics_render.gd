extends SceneTree

var failures := 0
var captures := ""

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	if DisplayServer.get_name() == "headless":
		push_error("Avionics compositing requires a native renderer.")
		quit(1)
		return
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-dir="):
			captures = arg.trim_prefix("--capture-dir=")
	root.size = Vector2i(1920, 1080)
	root.unfocusable = true
	root.mouse_passthrough = true
	AudioServer.set_bus_mute(0, true)
	var game := preload("res://main.tscn").instantiate()
	game.automation = "--native-fixture"
	root.add_child(game)
	await process_frame
	game.set_process(false)
	game.set_physics_process(false)
	game.campaign = CampaignState.new()
	game.campaign.phase = "orbit"
	await game._load_phase()
	game.cursor = root.get_visible_rect().get_center()
	game.hud.cursor = game.cursor
	game.settings["reduced_effects"] = false
	game.settings["shake"] = true
	game.flight.primary_level = 1
	game._set_cockpit("rook", 1)
	game._update_camera()
	game._update_contacts()
	var at_rest := await capture("avionics-cruise.png")
	game.flight.shields = 32
	game.flight.request_shield_surge()
	game.flight.fire_cooldown = 0.23
	game.flight.heat = 80
	game.flight.hull = 24
	game.hud.gate_warning = true
	press(game, "radar_range")
	press(game, "heat_governor")
	game._update_contacts()
	check(game.hud.sensors.range_m == 720.0 and game.flight.heat_governor, "Scope and governor are available through the real flight input handler")
	var active := await capture("avionics-damage.png")
	var placement := CockpitInstruments.artwork_transform(root.get_visible_rect().size)
	var rail := Rect2i(Vector2i(placement * Vector2(126, 574)), Vector2i(Vector2(188, 88) * placement.get_scale()))
	check(at_rest.get_region(rail).get_data() != active.get_region(rail).get_data(), "Weapon light reaches the inner cockpit sill")
	var plate := Rect2i(Vector2i(placement * Vector2(440, 718)), Vector2i(Vector2(115, 32) * placement.get_scale()))
	check(at_rest.get_region(plate).get_data() != active.get_region(plate).get_data(), "The physical annunciator responds to shield condition")
	var normal: Basis = game.camera.global_basis
	press(game, "barrel_roll")
	game.flight.advance(FlightState.ROLL_DURATION * 0.5, false)
	game._update_camera()
	check(normal.y.dot(game.camera.global_basis.y) < -0.98, "The roll key inverts the actual camera")
	await capture("avionics-barrel-roll.png")
	game.settings["reduced_effects"] = true
	game._update_camera()
	check(normal.y.dot(game.camera.global_basis.y) > 0.98 and game.flight.deflect_projectile(), "Reduced motion keeps the canopy level and preserves roll protection")
	await check_instruments(game)
	await check_chase(game)
	await preload("res://tests/native_render.gd").close_game(game)
	print("PILOT_AVIONICS_RENDER_FAILURES=", failures)
	quit(failures)

func read_atlas(hud: FlightHUD, force: bool = true) -> Image:
	hud.next_instrument_update = 0 if force else Time.get_ticks_usec() + 10000000
	hud._process(0.0)
	await process_frame
	await RenderingServer.frame_post_draw
	return hud.instrument_viewport.get_texture().get_image()

func check_instruments(game: Node) -> void:
	var hud: FlightHUD = game.hud
	var flight: FlightState = game.flight
	flight.max_shields = 100
	flight.shields = 47
	flight.heat = 96
	flight.radar_static_remaining = 0
	hud.objective = "DODGE EGG SHIPS / GOLD CARGO / GUARDIANS RETALIATE IF ATTACKED"
	hud.boss_warning = "MAGAZINE BROADSIDE / CLIMB OR DIVE"
	hud.boss_fraction = 0.625
	var traffic: Array[Dictionary] = []
	for i in FlightDeckSensors.MAX_RETURNS:
		var point := Vector2.from_angle(i * 2.4) * (1.0 - i * 0.025)
		traffic.append({"point": point, "altitude": 30.0 if i % 2 else -35.0, "kind": &"objective", "selected": i == 7})
	hud.radar_contacts = traffic
	var image := await read_atlas(hud)
	for name: String in CockpitInstruments.PANELS:
		var cell := Rect2i(CockpitInstruments.PANELS[name].rect)
		var used := image.get_region(cell).get_used_rect()
		var bounds := Rect2i(Vector2i.ZERO, cell.size).grow(-2)
		check(used.has_area() and bounds.encloses(used), "All illuminated pixels stay inside the " + name + " cell")
	var objective_a := image.get_region(Rect2i(20, 29, 472, 17)).get_used_rect()
	var objective_b := image.get_region(Rect2i(20, 51, 472, 17)).get_used_rect()
	var notice := image.get_region(Rect2i(132, 78, 360, 23)).get_used_rect()
	check(objective_a.size.x > 145 and objective_b.size.x > 145 and notice.size.x > 195,
		"Two objective lines leave the alert clear at full traffic")
	var shield := image.get_region(Rect2i(CockpitInstruments.PANELS.shield_gauges.rect))
	var thermal := image.get_region(Rect2i(CockpitInstruments.PANELS.ammo_gauges.rect))
	for i in 5:
		var x := floori((i + 0.5) * 256 / 5.0)
		check((shield.get_pixel(x, 24).g > 0.35) == (i < 2) and (shield.get_pixel(x, 85).g > 0.35) == (i < 3),
			"Deflector gauge %d resolves a partial bank" % i)
		check((thermal.get_pixel(x, 15).r > 0.5) == (i < 4) and thermal.get_pixel(x, 60).r > 0.35,
			"Heat bank %d keeps its calibrated fill" % i)
	var scope := Rect2i(CockpitInstruments.PANELS.radar.rect)
	var contacts := image.get_region(scope).get_data()
	flight.radar_static_remaining = 1.28
	var masked := await read_atlas(hud, false)
	hud.radar_contacts = []
	var no_contacts := await read_atlas(hud)
	var blackout := masked.get_region(scope).get_data()
	check(blackout != contacts and blackout == no_contacts.get_region(scope).get_data(),
		"Interference masks all contacts, including the selected return")
	flight.radar_static_remaining = 0.0
	hud.radar_contacts = traffic
	var restored := await read_atlas(hud, false)
	check(restored.get_region(scope).get_data() == contacts, "The first clear frame restores the selected return")
	traffic[7].selected = false
	var deselected := await read_atlas(hud)
	check(contacts != deselected.get_region(scope).get_data(), "Selected return remains distinct on a full scope")

func check_chase(game: Node) -> void:
	game.flight.roll_remaining = 0
	game.flight.shields = 0
	game.flight.max_shields = 0
	game._update_camera()
	game._update_contacts()
	press(game, "camera_view")
	var seen := await capture("avionics-chase.png")
	check(game.chase_camera.current and not game.hud.instrument_panels.visible and not game.get_node("CockpitArtworkLayer").visible,
		"Chase view removes cockpit artwork and its perspective displays")
	game.display_ship.hide()
	game.flight.max_shields = 100
	game.flight.shields = 100
	var clear := await capture("avionics-chase-clear.png")
	var hull := Rect2i(785, 730, 350, 125)
	var defense := Rect2i(56, 885, 197, 45)
	check(seen.get_region(hull).get_data() != clear.get_region(hull).get_data(), "The exterior hull renders below the reticle")
	check(seen.get_region(defense).get_data() != clear.get_region(defense).get_data(), "The flat chase display reflects deflector installation")
	press(game, "camera_view")

func press(game: Node, action: StringName) -> void:
	var event := InputEventAction.new()
	event.action = action
	event.pressed = true
	game._unhandled_input(event)

func capture(filename: String) -> Image:
	await process_frame
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	if not captures.is_empty():
		check(image.save_png(captures.path_join(filename)) == OK, "Saved " + filename)
	return image

func check(ok: bool, description: String) -> void:
	if ok:
		print("PASS: ", description)
	else:
		failures += 1
		push_error(description)
