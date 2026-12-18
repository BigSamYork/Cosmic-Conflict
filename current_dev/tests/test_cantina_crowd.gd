extends SceneTree

const Crowd := preload("res://scripts/cantina_crowd.gd")
const Audio := preload("res://scripts/cantina_audio.gd")
var failures := 0

func _initialize() -> void:
	run.call_deferred()

func check(ok: bool, reason: String) -> void:
	if not ok:
		failures += 1
		push_error(reason)

func run() -> void:
	root.unfocusable = true
	root.mouse_passthrough = true
	AudioServer.set_bus_mute(0, true)
	for id in Crowd.BEDS + Crowd.LAUGHS + Crowd.DETAILS:
		var stream := load(Crowd.PATH + id + ".ogg") as AudioStreamOggVorbis
		check(stream and not stream.loop and stream.get_length() > (24 if id in Crowd.BEDS else 1), "Missing crowd audio " + id)
	long_session()
	if DisplayServer.get_name() != "headless":
		await doors()
		await preload("res://tests/native_render.gd").wait_for_mix(self)
	print("CANTINA_CROWD_FAILURES=", failures)
	quit(mini(1, failures))

func long_session() -> void:
	var room := Crowd.Room.new(165)
	var seen := {}
	var previous: Crowd.Take
	var last := -100.0
	var laughs := 0
	var quiet := true
	var varied := true
	var steady := true
	# Two hours with frequent speech and pauses between remarks.
	for step in 36000:
		var talking := step % 51 < 16
		room.advance(0.2, talking)
		var energy := 0.0
		for i in 3:
			var take := room.tracks[i]
			energy += pow(db_to_linear(take.gain), 2)
			var neighbour := room.tracks[(i + 1) % 3]
			varied = varied and neighbour.name != take.name
		steady = steady and absf(energy - pow(db_to_linear(room.duck * -8.0), 2)) < 0.001
		for take in room.tracks:
			if take:
				seen[take.name] = true
		var laugh := room.tracks[Crowd.LAUGH]
		if laugh and laugh != previous:
			quiet = quiet and not talking and step * 0.2 - last >= 16.99
			varied = varied and (not previous or laugh.name != previous.name)
			previous = laugh
			last = step * 0.2
			laughs += 1
	check(quiet and steady, "No jumps in bed power or new laughter over dialogue")
	check(varied and seen.size() == Crowd.BEDS.size() + Crowd.LAUGHS.size() + Crowd.DETAILS.size(), "Rotate the full bank without duplicates")
	check(laughs in range(180, 405), "Occasional laughs across the session")
	print("Two hours of room tone, ", laughs, " laughs, ", seen.size(), " different sounds")

func doors() -> void:
	var counter := Audio.new()
	root.add_child(counter)
	var bus := AudioServer.bus_count
	AudioServer.add_bus()
	AudioServer.set_bus_name(bus, "CrowdProbe")
	for player in counter._crowd._players:
		player.bus = "CrowdProbe"
	counter.start(-20)
	var start := Time.get_ticks_msec()
	var peak := -200.0
	while Time.get_ticks_msec() - start < 1200:
		await process_frame
		peak = maxf(peak, AudioServer.get_bus_peak_volume_left_db(bus, 0))
		if peak > -56.0:
			break
	check(peak > -56 and peak < -6 and AudioServer.is_bus_mute(0), "Audible room mix below master mute")
	var room := counter._crowd.room
	var beds := room.tracks.slice(0, 3)
	counter.pause(true)
	var clock := room.laugh_in
	await process_frame
	await process_frame
	check(room.laugh_in == clock and counter.ambience.stream_paused, "Pausing stops the room clock")
	counter.stop()
	counter.free()
	AudioServer.remove_bus(bus)
	var kitchen := Audio.new()
	root.add_child(kitchen)
	kitchen.start(-24)
	check(kitchen._crowd.room == room and room.tracks.slice(0, 3) == beds and room.laugh_in == clock, "A doorway keeps the crowd and its schedule")
	room.laugh_in = 0
	kitchen._crowd.advance(0.2, true)
	check(not room.tracks[Crowd.LAUGH], "Wait for dialogue")
	kitchen._crowd.advance(1.0, false)
	check(kitchen._crowd._players[Crowd.LAUGH].playing, "Laughter returns after speech")
	kitchen.set_level(70, false, 0)
	kitchen.start(-24)
	check(kitchen._crowd.room == room and kitchen.voice_level == 70, "Muted room preserves voices and its schedule")
	for player in kitchen._crowd._players:
		check(not player.playing, "Crowd volume zero stops the room players")
	kitchen.set_level(0, false, 50)
	kitchen._crowd.advance(.01, false)
	check(kitchen.ambience.playing and kitchen._crowd._players[Crowd.LAUGH].playing, "Turning voices off does not mute the room")
	kitchen.stop()
	for player in kitchen._crowd._players:
		check(not player.playing, "No lingering sound after leaving")
	kitchen.free()
