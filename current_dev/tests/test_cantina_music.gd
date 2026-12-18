extends SceneTree
## Verify all source takes and a long-running set in headless CI. With an
## audio driver, also run the real mixer with master output muted.
const Band := preload("res://scripts/cantina_music.gd")
var failures := 0

func _initialize() -> void:
	root.unfocusable = true
	root.mouse_passthrough = true
	AudioServer.set_bus_mute(0, true)
	run.call_deferred()

func check(ok: bool, why: String) -> void:
	if not ok:
		push_error(why)
		failures += 1

func run() -> void:
	var credits := FileAccess.get_file_as_string("res://assets/music/credits.txt")
	var list := Band.new(364)
	var played := {}
	var recent: Array[String] = []
	var seconds := 0.
	var sets := 0
	for round_number in 24:
		var visited := {}
		for n in Band.TITLES.size():
			list.next_number()
			check(not visited.has(list.title) and not recent.has(list.title), "Full set before repeating a tune")
			recent.append(list.title)
			if recent.size() > Band.RECENT:
				recent.pop_front()
			visited[list.title] = true
			var parts := ""
			for i in 20:
				parts += str(list.solo(i))
			check("0" in parts and "1" in parts and "2" in parts, "Both players and a rhythm break")
			var assignment := list.title + parts
			check(not played.has(assignment), "Different soloists on a return engagement")
			played[assignment] = true
			sets += 1
			if round_number == 0:
				check(list.title in credits, "Credit " + list.title)
				var performance := list.performance()
				if not performance:
					check(false, "Three aligned recordings for " + list.title)
					continue
				check(performance.get_length() >= 99.9, "Full length recording for " + list.title)
				seconds += performance.get_length()
				for handoff in 20:
					list.mix(performance, list.length * (handoff + .5) / 20)
					for slot in [1, 2]:
						var gain := performance.get_sync_stream_volume(slot)
						check(gain > -1 if list.solo(handoff) == slot else gain < -70, "On stage at the right time")
	check(seconds > 1900, "More than half an hour per set")
	print("CANTINA_SET seconds=", seconds, " arrangements=", sets)
	if DisplayServer.get_name() != "headless":
		await playback()
	print("CANTINA_MUSIC_FAILURES=", failures)
	quit(mini(failures, 1))

func playback() -> void:
	var music := AmbientMusic.new()
	root.add_child(music)
	music.band = Band.new(316)
	await solo_channel(music.bus_name)
	music.set_level(65, false)
	music.request_scene("title")
	music._process(.2)
	var opening := music.players[music.active]
	var start_volume := opening.volume_db
	music.request_scene(AmbientMusic.CANTINA)
	music._process(.02)
	check(opening.volume_db <= start_volume, "Opening the bar during the title fade avoids a volume spike")
	await create_timer(2.1).timeout
	var player := music.players[music.active]
	var index := AudioServer.get_bus_index(music.bus_name)
	var loudest := -100.
	for frame in 22:
		await process_frame
		loudest = maxf(loudest, AudioServer.get_bus_peak_volume_left_db(index, 0))
	print("CANTINA_PEAK ", loudest, " dB")
	check(loudest > -55 and loudest < -10, "Real music reaches the native mix bus at background level")
	check(player.playing and player.stream is AudioStreamSynchronized, "Synchronized native player")
	var before := player.get_playback_position()
	var title := music.band.title
	music.set_paused(true)
	await create_timer(.23).timeout
	check(absf(player.get_playback_position() - before) < .08, "Pause freezes all stems")
	music.set_paused(false)
	var initial := AudioServer.get_bus_volume_db(index)
	music.set_ducked(true)
	await create_timer(.4).timeout
	check(AudioServer.get_bus_volume_db(index) < initial - 9., "Dialogue above live music")
	music.set_ducked(false)
	await create_timer(1.9).timeout
	var original := player.stream
	var level := player.volume_db + AudioServer.get_bus_volume_db(index)
	var cursor := player.get_playback_position()
	music.request_scene("station")
	music._process(.08)
	music.request_scene(AmbientMusic.CANTINA)
	music._process(.02)
	check(music.players[music.active] == player and player.stream == original and absf(player.get_playback_position() - cursor) < .09, "A quick trip through the door preserves the playhead")
	check(absf(player.volume_db + AudioServer.get_bus_volume_db(index) - level) < .6, "A reversed crossfade keeps the audible source level")
	await create_timer(1.5).timeout
	music.request_scene("station")
	await create_timer(1.75).timeout
	check(music.current == "station" and not player.playing and player.stream == null, "Unload the band on leaving")
	music.request_scene(AmbientMusic.CANTINA)
	await create_timer(1.85).timeout
	check(title == music.band.title and music.band.offset > before, "Re-enter without repeating the intro")
	music.next_tune()
	await create_timer(1.65).timeout
	check(title != music.band.title and not player.playing, "Jukebox switches tracks and releases all previous stems")
	title = music.band.title
	music.players[music.active].seek(music.band.length - .5)
	await create_timer(1.85).timeout
	check(music.band.title != title and music.players[music.active].playing, "Another number follows the last bar")
	title = music.band.title
	var finished := music.players[music.active]
	finished.stop()
	music.request_scene("station")
	await create_timer(1.6).timeout
	check(finished.stream == null, "Leaving as a song ends releases the band")
	music.request_scene(AmbientMusic.CANTINA)
	await create_timer(.2).timeout
	check(title != music.band.title, "A finished song stays finished when the player returns")
	music.set_level(0, false)
	check(not music.players[0].playing and not music.players[1].playing, "Silence releases both players")
	music.queue_free()
	await process_frame
	await preload("res://tests/native_render.gd").wait_for_mix(self)

func solo_channel(bus: String) -> void:
	# Isolate one part and measure the actual audio server while the
	# playhead runs. A property changing on the resource is insufficient.
	var band := Band.new(81)
	band.next_number()
	var track := band.performance()
	var speaker := AudioStreamPlayer.new()
	root.add_child(speaker)
	speaker.bus = bus
	speaker.stream = track
	var index := AudioServer.get_bus_index(bus)
	for i in 3:
		track.set_sync_stream_volume(i, -80)
	AudioServer.set_bus_volume_db(index, -10)
	speaker.play(track.get_length() * .15)
	var peaks: Array[float] = []
	for volume in [0., -80., 0.]:
		track.set_sync_stream_volume(1, volume)
		await create_timer(.28).timeout
		var peak := -100.
		for n in 16:
			await create_timer(.025).timeout
			peak = maxf(peak, AudioServer.get_bus_peak_volume_left_db(index, 0))
		peaks.append(peak)
	print("CANTINA_SOLO_PEAKS ", peaks)
	check(peaks[0] > -50 and peaks[1] < -68 and peaks[2] > -50, "Live solo channel fades in, out and back in")
	speaker.stop()
	speaker.queue_free()
	await process_frame
