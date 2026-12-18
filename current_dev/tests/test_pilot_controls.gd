extends SceneTree

const Bindings := preload("res://scripts/pilot_bindings.gd")
const Editor := preload("res://scripts/pilot_key_editor.gd")
var failures := 0

func _initialize() -> void:
	run.call_deferred()

func check(ok: bool, detail: String) -> void:
	if not ok:
		push_error(detail)
		failures += 1

func run() -> void:
	check_throttle()
	check_pursuit()
	await check_controls()
	print("PILOT_CONTROLS_FAILURES=", failures)
	quit(failures)

func check_throttle() -> void:
	var pilot := preload("res://tests/pilot_fixture.gd").docked()
	for stage: String in ["ground", "asteroids"]:
		pilot.phase = stage
		for direction in [-1, 1]:
			var ship := FlightState.new()
			ship.configure_campaign(pilot)
			ship.duration = FlightState.ASSAULT_DURATION if stage == "ground" else FlightDirector.ASTEROID_DURATION
			ship.change_throttle(direction)
			ship.hold_throttle(0.2, direction)
			check(ship.throttle_percent == 100 + direction * 10, "Single throttle tap advances one detent")
			ship.hold_throttle(2.0, direction)
			var multiplier := 1.5 if direction > 0 else 0.5
			check(ship.speed == ship.cruise_speed * multiplier, stage + " throttle clamps at either stop")
			ship.advance(ship.duration * 0.5 / multiplier, false)
			check(is_equal_approx(ship.course_progress(), 0.5), "Route progress follows metres flown")
			ship.advance(999.0, false)
			check(ship.complete() and ship.distance == ship.duration * ship.cruise_speed,
				stage + " reaches the same exact end point at any throttle")
			check(is_equal_approx(ship.elapsed, ship.duration / multiplier), "Elapsed time follows actual throttle")
	pilot.phase = "ground"
	var manual := FlightState.new()
	manual.configure_campaign(pilot)
	manual.duration = FlightState.ASSAULT_DURATION
	manual.change_throttle(-1)
	manual.advance(10.0, false)
	manual.change_throttle(1)
	manual.advance(80.0, false)
	check(not manual.complete() and is_equal_approx(manual.remaining_seconds(), 1.0), "Slowing down never skips late objectives")
	manual.advance(1.1, false)
	check(manual.complete() and manual.elapsed == 91.0, "Course handoff clips only the last tick")
	manual.toggle_autopilot()
	check(not manual.autopilot_active, "Unfitted autopilot cannot be engaged")

func check_pursuit() -> void:
	var pilot := preload("res://tests/pilot_fixture.gd").docked()
	pilot.reward(pilot.price("autopilot"))
	check(pilot.purchase("autopilot").is_empty(), "Pilot can buy a flight computer")
	pilot.phase = "orbit"
	var ship := FlightState.new()
	ship.configure_campaign(pilot)
	ship.duration = INF
	ship.advance(180.0, false)
	check(not ship.complete() and not ship.autopilot_active, "An orbital skirmish waits for kills, with manual steering by default")
	var fighter := EnemyFighter.new()
	fighter.dogfight = true
	root.add_child(fighter)
	fighter.global_position = Vector3(-65, 4, 22)
	var enemies: Array[RangeTarget] = [fighter]
	var director := FlightDirector.new()
	director.begin_phase("orbit", Transform3D.IDENTITY)
	ship.change_throttle(1)
	director.advance("orbit", 1.0, 0, 0, enemies, Vector2.ZERO, false, ship.autopilot_active, ship.speed)
	check(director.tracked == fighter and director.frame.basis.is_equal_approx(Basis.IDENTITY)
		and is_equal_approx(-director.frame.origin.z, ship.speed), "Manual throttle moves the actual cockpit and never turns it toward radar contacts")
	ship.toggle_autopilot()
	director.advance("orbit", 1.0, 0, 0, enemies, Vector2.ZERO, false, ship.autopilot_active, ship.speed)
	check(ship.autopilot_active and ship.throttle_percent == 100 and -director.frame.basis.z.x < -0.3,
		"Fitted autopilot returns to cruise and turns toward an off-axis hostile")
	ship.aim = Vector2.ONE
	check(ship.steering_target().is_zero_approx(), "Aiming the guns leaves the automatic course intact")
	ship.strafe = Vector2.RIGHT
	check(ship.steering_target().x > 8, "Manual thrusters still work on autopilot")
	ship.change_throttle(-1)
	check(not ship.autopilot_active and ship.throttle_percent == 90, "Manual throttle takes back control")
	fighter.free()
	for orbital in [false, true]:
		var boss := BossEncounter.new()
		boss.orbital = orbital
		root.add_child(boss)
		boss.configure_pursuit(Transform3D.IDENTITY)
		var travel := 0.0
		for speed in [21.0, 63.0, 42.0, 21.0]:
			for tick in 60:
				travel += speed / 60.0
				var eye := Vector3.FORWARD * travel if orbital else FlightState.rail_point(travel)
				boss.advance(1.0 / 60.0, eye, Vector3.FORWARD * speed, 0.6, speed)
			check(is_equal_approx(boss.pursuit_travel, travel), "Boss weapons and pursuit stay on the actual route after throttle changes")
		boss.free()

func press_key(code: Key) -> void:
	for down in [true, false]:
		var key := InputEventKey.new()
		key.physical_keycode = code
		key.keycode = code
		key.pressed = down
		root.push_input(key)

func check_controls() -> void:
	var path := "user://pilot-keys-%d.cfg" % OS.get_process_id()
	var game := preload("res://main.tscn").instantiate()
	game.settings_path = path
	game.normal_save_path = "user://pilot-keys-%d.json" % OS.get_process_id()
	root.add_child(game)
	game.set_physics_process(false)
	game.set_process(false)
	var hud: FlightHUD = game.hud
	hud.show_menu("title_settings", game.settings)
	var crowd := hud.menu.find_child("crowd_volume", true, false) as HSlider
	check(crowd != null and crowd.value == 75, "Independent crowd control in audio settings")
	if crowd:
		crowd.value = 25
	hud.menu.find_child("RemapKeyboard", true, false).pressed.emit()
	await process_frame
	await process_frame
	var editor: Editor = hud.menu.find_child("PilotKeyEditor", true, false)
	check(editor != null and root.get_visible_rect().encloses(hud.menu.get_global_rect()), "Keyboard settings fit the viewport")
	check(Bindings.validated({"throttle_up": KEY_Q}).is_empty() and Bindings.validated({"pause": -1}).is_empty(), "Conflicting and invalid saved keys are rejected")
	editor.listen("throttle_up")
	press_key(KEY_Q)
	check(editor.keys.throttle_up == KEY_E and editor.keys.throttle_down == KEY_Q, "Conflicting input asks before swapping")
	press_key(KEY_Q)
	check(editor.keys.throttle_up == KEY_Q and editor.keys.throttle_down == KEY_E, "Confirmed swap never leaves an action unbound")
	editor.listen("autopilot")
	press_key(KEY_ESCAPE)
	check(editor.keys.autopilot == KEY_P and hud.mode == "pilot_keys", "Escape cancels only the capture")
	editor.listen("cargo_hold")
	press_key(KEY_H)
	editor.listen("graphics_cycle")
	press_key(KEY_Y)
	editor.listen("hangar_2")
	press_key(KEY_F7)
	editor._apply.pressed.emit()
	check(hud.mode == "title_settings" and FileAccess.file_exists(path), "Applying controls writes preferences and returns to settings")
	Bindings.install()
	game.settings.pilot_keys = {}
	game.settings.crowd_volume = 0
	game._load_settings()
	check(game.settings.crowd_volume == 25 and game.settings.voice_volume == 70 and game.settings.music_volume == AmbientMusic.DEFAULT_VOLUME, "Crowd volume survives a restart independently of voice and music")
	check(Bindings.caption("cargo_hold") == "H" and Bindings.caption("throttle_up") == "Q", "Key captions survive a fresh settings load")
	check(InputMap.action_get_events("primary").size() == 2 and InputMap.action_get_events("pause").size() == 2,
		"Reapplying bindings preserves mouse buttons once")
	hud.show_station_hangar(null)
	press_key(KEY_F7)
	check(game.hangar_cam_preset == 1, "Hangar cameras follow remapped keys")
	game.start_flight()
	press_key(KEY_Q)
	check(game.flight.throttle_percent == 110, "Swapped throttle actually changes flight speed")
	var quality: int = game.settings.graphics_quality
	press_key(KEY_G)
	check(game.settings.graphics_quality == quality, "Original graphics key is no longer active")
	press_key(KEY_Y)
	check(game.settings.graphics_quality == (quality + 1) % 3, "New graphics key dispatches the old command")
	await check_chase(game)
	game.is_campaign = true
	game.campaign = preload("res://tests/pilot_fixture.gd").docked()
	game.campaign.phase = "ground"
	hud.campaign = game.campaign
	game.flight.configure_campaign(game.campaign)
	press_key(KEY_2)
	press_key(KEY_X)
	check(game.flight.power_mode == "balanced" and game.flight.shield_fraction() == 0 and game.flight.surge_remaining == 0,
		"Unshielded hulls cannot redirect power to an empty slot or surge")
	game.flight.impact("UNSHIELDED", 10)
	game.flight.advance(12.0, false)
	check(game.flight.shields == 0 and game.flight.hull == 90, "Hull takes damage and no shield regenerates before purchase")
	game.pause_flight()
	hud._show_pilot_keys()
	editor = hud.menu.find_child("PilotKeyEditor", true, false)
	editor._defaults()
	editor._apply.pressed.emit()
	check(hud.mode == "pause" and Bindings.caption("throttle_up") == "E", "Defaults restore the paused controls without resuming")
	game.queue_free()
	await process_frame
	DirAccess.remove_absolute(path)

func check_chase(game: Node) -> void:
	var pilot: Camera3D = game.camera
	var chase: Camera3D = game.chase_camera
	var pose := pilot.global_transform
	check(pilot.current and not game.settings.chase_camera, "The cockpit is the default view")
	press_key(KEY_KP_0)
	await process_frame
	check(chase.current and game.hud.chase_active and not game.get_node("CockpitArtworkLayer").visible
		and not game.hud.instrument_panels.visible, "Numpad 0 gives a clean chase view")
	game.settings.chase_camera = false
	game._load_settings()
	check(game.settings.chase_camera and chase.current, "The camera preference survives a settings reload")
	for id: String in CampaignState.SHIPS:
		for level in 3:
			game._set_cockpit(id, level)
			game._update_camera()
			var hull: Node3D = game.display_ship
			var center := chase.unproject_position(pilot.global_position)
			check(hull.visible and hull.get_meta("player_hull") == id and hull.get_meta("primary_level") == level
				and hull.find_children("*", "CollisionObject3D", true, false).is_empty(),
				id + " uses the fitted exterior without colliding with itself")
			check(center.y > root.get_visible_rect().size.y * 0.6 and root.get_visible_rect().has_point(center)
				and pilot.global_transform.is_equal_approx(pose), "Chase camera frames the pilot beneath the reticle without moving the simulation")
			var tips: PackedVector3Array = game._primary_origins()
			check(tips.size() == (2 if level == 0 else 4) and tips[0].distance_to(tips[1]) > 0.1,
				"Chase view fires from visible gun mounts")
	game._set_cockpit("rook")
	var target := RangeTarget.new()
	game.add_child(target)
	for part in target.get_children():
		if part is CollisionShape3D:
			part.shape.size = Vector3.ONE * 0.35
	var point := root.get_visible_rect().size * Vector2(0.58, 0.46)
	target.global_position = chase.project_position(point, 29)
	game.targets.append(target)
	game.cursor = point
	await physics_frame
	game._update_contacts()
	var projected := false
	for item: Dictionary in game.hud.contacts:
		if item.screen.distance_to(point) < 1:
			projected = true
	check(projected, "World markers use the rendered camera")
	game.fire_primary()
	check(target.armor == 1, "An off-axis reticle hit converges on a narrow target despite chase-camera parallax")
	game.targets.erase(target)
	target.free()
	game.pause_flight()
	check(chase.current and game.hud.chase_active, "Pausing keeps the same view")
	game.resume_flight()
	game.mode = game.Mode.TRANSITION
	check(pilot.current and not game.display_ship.visible and game.get_node("CockpitArtworkLayer").visible,
		"Transit restores its authored camera")
	game.mode = game.Mode.FLIGHT
	check(chase.current and game.display_ship.visible, "The next playable phase restores the chase view")
	press_key(KEY_KP_0)
	check(pilot.current and not game.display_ship.visible and game.get_node("CockpitArtworkLayer").visible,
		"A second tap restores the cockpit")
