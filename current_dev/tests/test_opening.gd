extends SceneTree

var failures := 0
var native := false
var captures := ""

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	native = DisplayServer.get_name() != "headless"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-dir="):
			captures = arg.trim_prefix("--capture-dir=")
	if native:
		root.size = Vector2i(1280, 720)
		root.unfocusable = true
		root.mouse_passthrough = true
	change_scene_to_file("res://launch.tscn" if native else "res://opening.tscn")
	await scene_changed
	if native:
		await scene_changed
	var intro = current_scene
	check(intro.scene_file_path == "res://opening.tscn", "Player boot opens the prologue")
	check(intro.score.stream.resource_path.ends_with("/Come Play with Me.ogg"), "The prologue uses the supplied Kevin MacLeod recording")
	var score_length: float = intro.score.stream.get_length()
	var cutscene_length := 0.0
	intro.set_process(false)
	var seen := {}
	var voices_heard := {}
	for cue: Dictionary in intro.cues:
		cutscene_length += intro.duration
		if native and intro.sound_on and intro.music_gain > 0:
			check(intro.score.playing, "The score plays through " + cue.shot)
		check(intro.stage.shot == cue.shot and intro.dialogue.stream.get_length() > 1, "Recorded cue and live set for " + cue.id)
		intro._update_frame(intro.lead + 0.1)
		if cue.id == "knock":
			# Jumping time crosses both the hull taps and the first voice onset.
			check(intro.next_knock == 3, "The distress signal has three knocks")
		check(" ".join(intro.caption_pages) == cue.text and intro.get_node("Overlay/Caption").text == intro.caption_pages[0], "Legible subtitle pages preserve the entire line for " + cue.id)
		for page in intro.caption_pages:
			check(page.length() <= 84, "Subtitle page fits the cockpit view")
		var speaker: Label = intro.get_node("Overlay/Speaker")
		if cue.id == "beacon":
			check(intro.dialogue.bus == intro.radio_bus and speaker.text == "LARK" and speaker.modulate.is_equal_approx(intro.BLUE), "The false clearance initially passes for Lark")
			intro._update_frame(intro.duration - intro.clock - 0.61)
			check(speaker.text == "SPOOFED BEACON" and speaker.modulate.is_equal_approx(intro.AMBER), "The jump order exposes the false transmitter")
			check(not intro.has_node("Overlay/SignalInterference"), "The blockade stays in view during the order")
			if native:
				await capture("spoof")
		elif cue.id == "clearance":
			check(speaker.text == "LARK" and speaker.modulate.is_equal_approx(intro.BLUE), "Lark returns on her own channel")
		if cue.shot == "departure" and not seen.has(cue.shot):
			check(intro.get_node("Overlay/Location").text.begins_with("ASTRA STATION"), "The departure berth belongs to Astra")
			check(intro.feed_views.size() == 4 and intro.stage.table_visible(),
				"The launch console is present with all four live feeds")
			var moving := true
			for v: SubViewport in intro.feed_views:
				moving = moving and v.get_child(0).elapsed > 0.0
			check(moving, "The standby scenes advance while the console is in view")
			var monitors: Array = intro.stage.display_table.find_children("ColonyFeed*", "MeshInstance3D", true, false)
			check(monitors.size() == 4, "Every standby scene has a fitted screen")
		if cue.shot in intro.stage.FEEDS:
			check(intro.feed_views.size() == 4 and intro.get_node("Overlay/Feeds").visible, "Four live tactical feeds on the holo-table")
		if native and intro.voice_on and not voices_heard.has(cue.speaker):
			await create_timer(0.18).timeout
			check(intro.dialogue.playing and intro.dialogue.get_playback_position() > 0, "Audio device plays " + cue.speaker)
			voices_heard[cue.speaker] = true
		var start: Vector3 = intro.stage.camera.position
		intro.stage.advance(0.6)
		check(start.distance_to(intro.stage.camera.position) > 0, "Live camera moves in " + cue.shot)
		if not seen.has(cue.shot) and native:
			await capture(cue.shot)
		seen[cue.shot] = true
		intro.dialogue.stop()
		if cue.id == "home":
			check(intro.stage.set_pieces.has_node("AstraStation/AstraHarbour"), "Departure shows the full harbour behind the Vanguard")
			intro._update_frame(intro.duration - intro.clock - 0.45)
			check(intro.next_knock == 2 and intro.get_node("Overlay/Caption").text == "[Two metallic pings in reply]", "Vale answers the Aegis-4's signal")
		intro._process(intro.duration - intro.clock + 0.05)
	check(seen.keys() == ["aegis", "blockade", "departure", "answer"], "The short prologue leaves the six colony stories for the missions")
	check(score_length >= cutscene_length, "The recording covers the final reply without looping")
	await scene_changed
	check_hangar("Natural completion")
	if native:
		await capture("astra-overview")
	current_scene.hud.opening_requested.emit()
	await scene_changed
	check(current_scene.index == 0, "Replay starts aboard the Aegis-4")
	if native and current_scene.sound_on and current_scene.music_gain > 0:
		check(current_scene.score.playing and current_scene.score.get_playback_position() < 1, "Replay restarts the opening music")
	var esc := InputEventKey.new()
	esc.keycode = KEY_ESCAPE
	esc.pressed = true
	root.push_input(esc, true)
	await scene_changed
	check_hangar("Skipping the replay")
	current_scene._toggle_debug()
	var buttons: Array[Node] = current_scene.hud.menu.find_children("*", "Button", true, false)
	var starting := buttons.filter(func(button: Button) -> bool: return button.text == "PLAY STARTING SEQUENCE")
	check(starting.size() == 1, "Debug panel offers the starting sequence")
	if starting.size() == 1:
		starting[0].pressed.emit()
		await scene_changed
		check(current_scene.scene_file_path == "res://opening.tscn" and current_scene.index == 0, "Debug replay opens the startup prologue at the first cue")
		current_scene._skip()
		await scene_changed
		check(current_scene.hud.mode == "title", "Skipping a debug replay returns to the title")
	print("OPENING_FAILURES=", failures)
	quit(failures)

func check_hangar(entry: String) -> void:
	var game = current_scene
	check(game.scene_file_path == "res://main.tscn" and game.hud.mode == "title" and game.hangar_observation
			and game.hangar_cam_preset == 0 and game.station.docked_view_active and not game.is_campaign
			and not game.get_node("CockpitArtworkLayer").visible and not game.display_ship.visible,
		entry + " opens the live Astra overview without the cockpit or a running campaign")
	check(game.station.has_node("AstraHarbour") and game.camera.global_position.distance_to(game.station.global_position) > 1200,
		entry + " frames the exterior of Astra on the title screen")
	check(game.hud.menu.find_child("HangarUpperRightNav", true, false) != null
			and game.hud.menu.find_child("GraphicsQualitySelector", true, false) == null,
		entry + " shows compact navigation instead of the briefing panel")

func capture(id: String) -> void:
	if captures.is_empty():
		return
	await process_frame
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	check(image.save_png(captures.path_join(id + ".png")) == OK, "Captured " + id)

func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)
