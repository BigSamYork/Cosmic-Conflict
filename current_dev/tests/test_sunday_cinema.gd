extends SceneTree
## --film-fixtures=<directory> checks skip and clearance. Add --expect-intro-seconds=22
## or =34 to time both clips to their natural ends at real-time playback speed.
const Cinema := preload("res://scripts/sunday_cinema.gd")
var failures := 0
var host := Node.new()

func _initialize() -> void:
	run.call_deferred()

func check(ok: bool, why: String) -> void:
	if not ok:
		failures += 1
		push_error(why)

func check_markers() -> void:
	var directory := ProjectSettings.globalize_path("res://.godot/flight-marker-%d" % OS.get_process_id())
	if DirAccess.make_dir_absolute(directory) != OK:
		check(false, "Cannot create private marker fixture")
		return
	check(Cinema.FLIGHT_VERSION == "WIND_FALL_46_11", "Flight Cut v2 constant matches 46+11 master")
	var path := directory.path_join("FlightCut_v2.txt")
	check(Cinema.seconds_for(directory, Cinema.INTRO) == 22, "Unmarked original pack")
	for value in ["WIND_FALL_34_11", "\ufeffWIND_FALL_34_11\r\n", "WIND_FALL_46_11", "\ufeffWIND_FALL_46_11\r\n", "WIND_FALL_34_11-extra", "wind_fall_34_11", ""]:
		var marker := FileAccess.open(path, FileAccess.WRITE)
		marker.store_string(value)
		marker.close()
		var expected := 46 if value in ["WIND_FALL_46_11", "\ufeffWIND_FALL_46_11\r\n"] else (34 if value in ["WIND_FALL_34_11", "\ufeffWIND_FALL_34_11\r\n"] else 22)
		check(Cinema.seconds_for(directory, Cinema.INTRO) == expected, "Local marker must match the full version")
		check(Cinema.seconds_for(directory, Cinema.CLEARANCE) == 11, "Both packs keep the weld after payment")
	DirAccess.remove_absolute(path)
	check(DirAccess.remove_absolute(directory) == OK, "Clean up the private marker fixture")

func watch(clip: String, seconds: int, measure: bool) -> void:
	var film := Cinema.new()
	film.play(host, clip, false)
	check(film.player.is_playing() and film.player.volume > 0, "Begin " + clip)
	var start := Time.get_ticks_msec()
	var limit := start + (seconds + 4) * 1000
	while not host.can_process() and Time.get_ticks_msec() < limit:
		await process_frame
	var elapsed := (Time.get_ticks_msec() - start) / 1000.0
	print("SUNDAY_PLAYBACK ", clip, " seconds=", elapsed)
	check(host.can_process() and (not measure or elapsed >= seconds - 1.0), "Natural completion of %s (%d s)" % [clip, seconds])
	if not host.can_process():
		film._finish()
	await process_frame
	check(host.get_child_count() == 0, "No media layer left behind")

func run() -> void:
	root.unfocusable = true
	root.mouse_passthrough = true
	root.add_child(host)
	check_markers()
	check(Cinema.theater_clip("A1", "titan") == "Theater/A1.ogv", "The tow predates ship purchases")
	check(Cinema.theater_clip("D1", "../rook").is_empty(), "Do not fall back to a Rook for an unknown hull")
	check(Cinema.theater_clip("../A1", "rook").is_empty(), "Only named films may play")
	for hull in Cinema.HULLS:
		for code in ["B2", "C1", "C2", "D1", "D2"]:
			check(Cinema.theater_clip(code, hull) == "Theater/%s/%s.ogv" % [hull, code], "Current hull: " + hull)
	var fixtures := ""
	var expected_intro := 0
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--film-fixtures="):
			fixtures = arg.trim_prefix("--film-fixtures=")
		elif arg.begins_with("--expect-intro-seconds="):
			expected_intro = arg.trim_prefix("--expect-intro-seconds=").to_int()
			check(expected_intro in [22, 34, 46], "Expected 22, 34 or 46 seconds")
	check(expected_intro == 0 or not fixtures.is_empty(), "Timed checks require --film-fixtures")
	OS.unset_environment("SUNDAY_PAY_CINEMA")
	check(not Cinema._directory().is_empty() and Cinema.seconds_for(Cinema._directory(), Cinema.INTRO) == 46, "Auto-discover WIND_FALL_46_11 playback")
	OS.set_environment("SUNDAY_PAY_CINEMA", ProjectSettings.globalize_path("res://.godot/missing-sunday-cinema"))
	check(not Cinema.enabled(), "Missing cinema directory or headless mode disables films")
	var missing := Cinema.new()
	missing.play(host, Cinema.INTRO, true)
	check(missing.warning.contains(Cinema.INTRO) and missing.skip.is_visible_in_tree(), "Missing opening warns and can be skipped immediately")
	missing.deadline = 0
	await process_frame
	await process_frame
	check(host.can_process() and host.get_child_count() == 0, "Missing media returns to its host automatically")
	if not fixtures.is_empty():
		OS.set_environment("SUNDAY_PAY_CINEMA", fixtures)
		if "--with-theater" in OS.get_cmdline_user_args():
			for code: String in Cinema.FILM_SECONDS:
				for hull in Cinema.HULLS:
					var replay := Cinema.new()
					replay.play_film(host, code, hull, true)
					check(replay.warning.is_empty() and replay.player.is_playing() and replay.player.volume == 0, "Start %s on %s" % [code, hull])
					check(replay.player.stream != null and replay.player.stream.file.ends_with(Cinema.theater_clip(code, hull)), "Actual media path")
					replay.skip.pressed.emit()
					await process_frame
					check(host.can_process() and host.get_child_count() == 0, "Theater returns control")
		var intro := Cinema.new()
		intro.play(host, Cinema.INTRO, true)
		check(intro.warning.is_empty() and intro.player.is_playing() and intro.player.volume == 0, "Muted Theora begins playing")
		check(not host.can_process() and intro.can_process() and intro.skip.is_visible_in_tree(), "Only the overlay accepts input")
		var esc := InputEventKey.new()
		esc.keycode = KEY_ESCAPE
		esc.pressed = true
		root.push_input(esc, true)
		check(host.can_process() and not intro.player.is_playing(), "Escape immediately restores the game and stops playback")
		await process_frame
		var skipped := Cinema.new()
		skipped.play(host, Cinema.CLEARANCE, true)
		skipped.skip.pressed.emit()
		check(host.can_process() and not skipped.player.is_playing(), "Skip button stops the paid clip")
		await process_frame
		if expected_intro in [22, 34, 46]:
			await watch(Cinema.INTRO, expected_intro, true)
		await watch(Cinema.CLEARANCE, 11, expected_intro != 0)
	print("SUNDAY_CINEMA_FAILURES=", failures)
	quit(mini(1, failures))
