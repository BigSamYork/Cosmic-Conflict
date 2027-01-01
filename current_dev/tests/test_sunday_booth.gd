extends SceneTree
## -- --sunday-pay [--with-booth-takes] [--with-booth-actors] [--with-booth-films]
## Optional integration checks use only the real external pack, actors and player.
const Booth := preload("res://scripts/sunday_booth.gd")
const Port := preload("res://scripts/port_console.gd")
const Fixture := preload("res://tests/pilot_fixture.gd")
const Atlas := preload("res://scripts/star_atlas.gd")
var hud := FlightHUD.new()
var faults := 0
var options := OS.get_cmdline_user_args()

func _initialize() -> void:
	run.call_deferred()

func check(ok: bool, what: String) -> void:
	if not ok:
		faults += 1
		push_error(what)

func press(parent: Node, id: String) -> void:
	var key := parent.find_child(id, true, false) as Button
	check(key != null and key.is_visible_in_tree() and not key.disabled, "Action available: " + id)
	if key:
		key.pressed.emit()

func layout(booth: Booth) -> void:
	for i in 4:
		await process_frame
	var bounds := root.get_visible_rect().grow(2)
	for item: Control in booth.find_children("*", "Control", true, false):
		if item.is_visible_in_tree() and (item is Button or item is Label):
			check(bounds.encloses(item.get_global_rect()), "Booth overflow: " + item.text)
			if item is Label:
				check(item.get_visible_line_count() >= item.get_line_count(), "Clipped: " + item.text)

func voices(port: Port) -> void:
	var booth := port.booth
	var audio := port.sound
	if not audio.speaker:
		audio.speaker = audio._make_speaker()
	var actors := ResourceLoader.exists(Booth.ACTOR_PATH)
	if "--with-booth-actors" in options:
		check(actors, "Production actor script required")
	for key: String in Booth.CREW:
		press(booth.crew, key)
		check(booth.selected == key and audio.last_line.is_empty(), "No unsolicited story line for " + key)
		if actors:
			check(is_instance_valid(booth.actor) and booth.actor.get_parent() == booth.stage, "Live 3D cast: " + key)
		for n: int in Booth.CREW[key][2]:
			audio.set_level(45, false)
			press(booth, "Ask%d" % n)
			var line: String = Booth.TOPICS[n][1]
			check(booth.caption.text.begins_with(Booth.CREW[key][0] + ": " + line), "Speaker caption: %d" % n)
			if "--with-booth-takes" in options:
				check(audio.speaking and audio.speaker.playing and audio.last_line == "sunday_%03d" % n, "Verified recording: %d" % n)
				check(audio.last_mouth.size() == ceili(audio.duration * 25), "Mouth track: %d" % n)
				check(is_equal_approx(audio.speaker.volume_db, linear_to_db(.45) - 6.), "Voice level applied")
				port._pause_dialogue(true)
				check(audio.speaker.stream_paused and booth.stage.process_mode == Node.PROCESS_MODE_DISABLED, "Voice and portrait pause together")
				port._pause_dialogue(false)
				check(not audio.speaker.stream_paused, "Resume after focus returns")
			audio.set_level(70, true)
			press(booth, "Ask%d" % n)
			check(not audio.speaker.playing and not audio.speaking and audio.last_caption == line, "Mute keeps the reply: %d" % n)
	check(Booth.Takes.recording(16, "Sol", Booth.TOPICS[16][1]) == null, "Reject wrong actor")
	check(Booth.Takes.recording(16, "Ilex-7", "Different caption") == null, "Reject wrong line")
	var cinema := OS.get_environment("SUNDAY_PAY_CINEMA")
	OS.set_environment("SUNDAY_PAY_CINEMA", "__none__")
	press(booth, "Ask16")
	check(audio.last_line.is_empty() and booth.caption.text.contains("missing or invalid"), "Explicit missing take; no substitute")
	if cinema.is_empty():
		OS.unset_environment("SUNDAY_PAY_CINEMA")
	else:
		OS.set_environment("SUNDAY_PAY_CINEMA", cinema)

func portraits(booth: Booth, folder: String) -> void:
	for key: String in Booth.CREW:
		press(booth.crew, key)
		var actor := booth.actor
		var head := actor.get_node("%s/Head" % key) as MeshInstance3D
		var initial := head.transform
		actor.set_process(false)
		actor.call("speak", .7)
		for i in 36:
			actor.call("_process", 1. / 24.)
		check(initial != head.transform, "Speaking posture: " + key)
		if key == "sol":
			var trunk := head.get_node("Trunk") as MeshInstance3D
			var weight := 0.
			for i in trunk.get_blend_shape_count():
				weight += trunk.get_blend_shape_value(i)
			check(is_equal_approx(weight, 1.), "Sol curls with normalized pose weights")
			check(head.get_blend_shape_count() == 0, "The ivory stays rigid")
		if folder.is_empty():
			continue
		await process_frame
		await RenderingServer.frame_post_draw
		var image := booth.stage.get_texture().get_image()
		check(image.save_png(folder.path_join(key + ".png")) == OK, "Save " + key)
		if key == "sol":
			check(root.get_texture().get_image().save_png(folder.path_join("booth.png")) == OK, "Save booth layout")

func verify_hull(pilot: CampaignState, expected: String) -> void:
	var before := pilot.to_dict().duplicate(true)
	hud.show_sector_map(pilot, "cantina")
	var port: Port = hud.port_console
	press(port, "SundayCrew")
	var booth := port.booth
	booth.watch.pressed.emit()
	press(booth.films, "B2")
	var movie := booth.get_child(-1) as Booth.Cinema
	check(movie != null and movie.player.is_playing(), "Start actual hull replay: " + expected)
	if movie:
		check(movie.player.stream != null and movie.player.stream.file.ends_with("Theater/%s/B2.ogv" % expected),
			"Booth uses active hull: " + expected)
		movie.skip.pressed.emit()
		await process_frame
	check(not booth.watching and pilot.to_dict() == before, "Hull replay is read-only")
	port._close_booth()

func ship_changes() -> void:
	var pilot := Fixture.docked()
	pilot.reward(pilot.price("hawk"))
	check(pilot.purchase("hawk").is_empty(), "Buy an upgraded ship")
	var saved := pilot.to_dict().duplicate(true)
	await verify_hull(pilot, "hawk")
	check(pilot.switch_hull("rook").is_empty(), "Return to the original hull")
	await verify_hull(pilot, "rook")
	var loaded := CampaignState.new()
	check(loaded.restore(saved).is_empty(), "Restore upgraded save")
	await verify_hull(loaded, "hawk")
	loaded.eject()
	check(loaded.purchase("emergency").is_empty(), "Obtain replacement after ejection")
	await verify_hull(loaded, "emergency")

func run() -> void:
	root.unfocusable = true
	root.mouse_passthrough = true
	AudioServer.set_bus_mute(0, true)
	root.content_scale_size = Vector2i(1920, 1080)
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
	root.size = Vector2i(1280, 720)
	hud.flight = FlightState.new()
	root.add_child(hud)
	var p := CampaignState.new()
	p.start_voyage(true)
	hud.sunday_pay = false
	hud.show_sector_map(p, "work")
	check(hud.port_console.find_child("SundayCrew", true, false) == null, "Explicit sunday_pay=false hides booth")
	hud.sunday_pay = true
	hud.show_sector_map(p, "work")
	var port: Port = hud.port_console
	var active := hud.sunday_pay
	check((port.find_child("SundayCrew", true, false) != null) == active, "Astra counter shows unified Sunday crew booth")
	check(port.patrons.get_child_count() == 4, "Four counter contacts retained")
	for i in 4:
		check(port.find_child("Duty%d" % i, true, false) != null, "Retain shift %d" % i)
	if active:
		var original := p.to_dict().duplicate(true)
		var bar := port.bar
		press(port, "SundayCrew")
		var booth := port.booth
		await layout(booth)
		check(booth.stage.own_world_3d and booth.stage.get_camera_3d().fov == 32, "Independent 3D close-up")
		check(not booth.films.visible and not booth.sound.speaking, "No automatic spoilers")
		booth.mission.pressed.emit()
		check(booth.caption.text.contains("0 of 24 REP"), "Current grounded work context")
		voices(port)
		if "--with-booth-actors" in options:
			var folder := ""
			for arg in options:
				if arg.begins_with("--capture-dir=") and DisplayServer.get_name() != "headless":
					folder = arg.trim_prefix("--capture-dir=")
			await portraits(booth, folder)
		booth.watch.pressed.emit()
		await layout(booth)
		check(booth.films.get_child_count() == 8 and booth.heading.text.contains("spoilers"), "Eight opt-in films after warning")
		if "--with-booth-films" in options:
			press(booth.films, "A1")
			check(booth.watching and port.sound.paused, "Cinema holds cantina audio")
			var esc := InputEventKey.new()
			esc.keycode = KEY_ESCAPE
			esc.pressed = true
			root.push_input(esc, true)
			await process_frame
			check(not booth.watching and not port.sound.paused and booth.films.visible, "Skip restores film picker")
		elif not Booth.has_player():
			press(booth.films, "A1")
			check(not booth.watching and booth.caption.text.contains("unavailable"), "Report a missing player without disabling navigation")
		check(port.cancel_detail() and not booth.films.visible and booth.is_inside_tree(), "Back returns to crew")
		check(port.cancel_detail() and port.booth == null and port.bar == bar and bar.visible, "Back restores the same counter")
		check(p.to_dict() == original, "No orders, funds or story flags changed")
		if "--with-booth-films" in options:
			await ship_changes()
	p = Fixture.docked()
	check(p.voyage.accept(p, "delivery").is_empty(), "Sign real delivery before visiting")
	hud.show_sector_map(p, "cantina")
	port = hud.port_console
	check((port.find_child("SundayCrew", true, false) != null) == active, "Open pub respects opt-in")
	if active:
		var before := p.to_dict().duplicate(true)
		port.reduced_effects = true
		press(port, "SundayCrew")
		check(port.booth.reduced and port.booth.stage.msaa_3d == Viewport.MSAA_DISABLED, "Reduced portrait")
		if "--with-booth-actors" in options:
			press(port.booth.crew, "sol")
			var trunk := port.booth.actor.get_node("sol/Head/Trunk") as MeshInstance3D
			port.booth.actor.call("_process", 2.)
			for i in trunk.get_blend_shape_count():
				check(trunk.get_blend_shape_value(i) == 0., "No trunk sweep with reduced effects")
		port.booth.mission.pressed.emit()
		check(port.booth.caption.text.contains("Caph"), "Current signed delivery, not a fictional mission")
		port.open("chart")
		check(port.booth == null and not port.sound.speaking and p.to_dict() == before, "Tab change closes cleanly and retains cargo")
		p.voyage.system_id = Atlas.RESCUES.find_key("xylo")
		port.open("cantina")
		check(port.patrons.get_child_count() == 4 and port.find_child("SundayCrew", true, false) != null, "Four locals plus booth")
	for id in Atlas.COUNT:
		if not Atlas.has_pub(id):
			p.voyage.system_id = id
			break
	port.open("cantina")
	check(port.find_child("SundayCrew", true, false) == null, "No booth at a closed service entrance")
	hud.free()
	print("SUNDAY_BOOTH_FAILURES=", faults)
	quit(mini(1, faults))
