extends SceneTree

const Audio := preload("res://scripts/cantina_audio.gd")
const FloorAudio := preload("res://scripts/cantina_floor_audio.gd")
const Tables := preload("res://scripts/cantina_shift.gd")
const Job := preload("res://scripts/cantina_shift_rules.gd")
const Dishes := preload("res://scripts/dish_station.gd")
const Wash := preload("res://scripts/dish_wash.gd")
const Regulars := preload("res://scripts/cantina_jobs.gd")
const Keys := preload("res://scripts/pilot_bindings.gd")
var failures := 0
var native := false

func _initialize() -> void:
	run.call_deferred()

func check(ok: bool, reason: String) -> void:
	if not ok:
		failures += 1
		push_error(reason)

func run() -> void:
	root.unfocusable = true
	root.mouse_passthrough = true
	AudioServer.set_bus_mute(0,true)
	native = DisplayServer.get_name() != "headless"
	Keys.install()
	catalog()
	await floor_mix()
	await galley()
	if native:
		await preload("res://tests/native_render.gd").wait_for_mix(self)
	print("CANTINA_AUDIO_FAILURES=",failures)
	quit(mini(failures,1))

func catalog() -> void:
	var count := 0
	var receipt: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/voice/generated-cantina.json")).clips
	var cases := FloorAudio.DROPS + ["again"]
	check(FloorAudio.GUESTS.size() == Job.GUEST_COUNT,"Each walker has a name")
	for event in cases:
		check(Audio.lines.has(event),"Missing walker reaction " + event)
	for event: String in Audio.lines:
		var cast := Job.GUEST_COUNT if event in cases else Regulars.VOICE_CREDITS.size()
		check(Audio.lines[event].size() == cast,"Every patron has a line for " + event)
		for role in cast:
			var id := Audio.recording(event,role)
			var path := Audio.VOICES + id + ".ogg"
			var voice := load(path) as AudioStreamOggVorbis
			check(voice != null and not voice.loop and voice.get_length() > 0.22,"Valid spoken take " + id)
			if voice == null:
				continue
			var frames := Audio.mouth(event,role)
			check(absi(frames.size() - ceili(voice.get_length()*25)) <= 1 and not frames.is_empty() and Array(frames).max() > 120,
				"Articulation follows the recording " + id)
			check(receipt[id].text == Audio.caption(event,role).sha256_text(),"Subtitle matches the recorded script " + id)
			if FileAccess.file_exists(path):
				check(receipt[id].audio == FileAccess.get_sha256(path),"Recording checksum " + id)
			count += 1
	check(count == receipt.size(),"No stale cantina recordings in the index")
	for cue in ["tap","sponge","room"]:
		var cached := SynthAudio.cue_stream("cantina_" + cue)
		var old_loop: bool = cached.loop
		var loop := Audio.loop_stream(cue)
		check(loop != cached and loop.loop and loop.get_length() > 1.0 and cached.loop == old_loop,"Private ambience loop " + cue)
	print("Checked ",count," captioned cantina recordings")
	var spoken := Audio.new()
	root.add_child(spoken)
	spoken.set_level(0, true)
	var voices := {}
	var locals: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/voice/generated-cantina-locals.json"))
	for sector in SectorCatalog.AVAILABLE:
		for role in 4:
			var voice_id: String = locals[sector + "/" + Audio.recording("greet", role)].voice
			check(not voices.has(voice_id), "Distinct speaker: " + voice_id)
			voices[voice_id] = true
			for event: String in Audio.lines:
				if event in cases:
					continue
				var seconds := spoken.say(event, role, 0., 0., sector)
				var key := spoken.last_line
				check(locals[key].voice == voice_id and not spoken.last_caption.is_empty()
					and absi(ceili(seconds * 25) - spoken.last_mouth.size()) <= 1
					and spoken.last_shape.size() == spoken.last_mouth.size(), "Consistent performance: " + key)
	for event in ["greet", "inspect", "details"]:
		var seconds := spoken.say(event, 4, 0., 0., "vespera")
		var take: Dictionary = locals[spoken.last_line]
		check(not voices.has(take.voice) and absi(ceili(seconds * 25) - spoken.last_mouth.size()) <= 1,
			"The conductor uses a distinct voice with a synchronized jaw: " + event)
	var conductor: String = locals["vespera/greet_4"].voice
	voices[conductor] = true
	for role in 4:
		for event: String in Audio.lines:
			if event in cases:
				continue
			var length := spoken.say(event, role, 0., 0., "ilex")
			check(locals[spoken.last_line].voice == conductor and absi(ceili(length * 25.) - spoken.last_mouth.size()) <= 1,
				"Ilex can voice every job and service slot: " + spoken.last_line)
	spoken.free()
	print("Checked ", locals.size(), " mission takes and ", voices.size(), " voice identities")

func floor_mix() -> void:
	var scene := Tables.new()
	root.add_child(scene)
	scene.setup("tables",165)
	scene.set_process(false)
	if native:
		# Compile the room shaders before timing the first spoken reaction.
		await process_frame
		await process_frame
	var audio := scene.sound
	var job := scene.job
	var bus := AudioServer.bus_count
	if native:
		AudioServer.add_bus()
		AudioServer.set_bus_name(bus,"PatronProbe")
		audio.speaker.bus = "PatronProbe"
		check(audio.ambience.playing and audio._boots.size() == Job.GUEST_COUNT,"Room and spatial footsteps")
	job.started = true
	job.position = job.guests[1] + Vector2.DOWN*0.64
	job.task = Job.Task.SERVE
	job.loadout = Job.SOUP
	scene._process(1.0/60.0)
	check(job.contact_index == 1 and audio.last_line == "stew_1" and scene._quote == Audio.caption("stew",1),
		"The actual spill identifies its speaker, recording and caption")
	check(scene._quote_time > audio.duration,"Keep the subtitle on screen until the reaction finishes")
	var checkpoint := scene.snapshot()
	scene._table_reply("late",0,"late")
	check(audio.last_line == "stew_1","Table calls cannot cut off a spilled-on patron")
	if native:
		check(audio._pool[0].stream == SynthAudio.cue_stream("cantina_bump") and not audio.speaker.playing,
			"The shoulder bump comes before the liquid and the shout")
		check(scene.room._speaker == 1 and scene.room._articulation[0] == 0,"The mouth respects the reaction delay")
		await measure(audio,bus)
		check(audio._pool.size() >= 2,"Splash mixes separately with the contact")
		check(audio.speaker.position.distance_to(Vector3(job.guests[1].x,1.56,job.guests[1].y)) < 0.01,
			"The voice comes from the hit walker")
		audio.pause(true)
		check(audio.speaker.stream_paused and audio.ambience.stream_paused,"Pause room and complaint together")
		audio.pause(false)
		audio.set_level(0,false)
		check(not audio.speaking and not audio.speaker.playing and audio.ambience.playing,"Voice slider leaves room tone on")
		audio.set_level(100,true)
		audio.say("bump",1)
		check(not audio.speaking and audio.duration > 0,"Muted cast still provides timing")
		audio.set_level(70,false)
	job.contact_load = 0
	scene._collision(-1)
	check(audio.last_line == "bump_1","Unladen contact has a separate response")
	scene._collision(1)
	check(audio.last_line == "again_1","Repeat contact has a sharper response")
	for loadout in [Job.ALE,Job.ALE | Job.SOUP,Job.EMPTIES]:
		job.contact_load = loadout
		scene._collision(1)
		check(audio.last_line == FloorAudio.DROPS[loadout] + "_1","Spill takes priority over a repeat bump")
	# A long complaint that started just before the bell must be allowed
	# to finish, even if that collision wasn't the final strike.
	job.contact_load = Job.SOUP | Job.ALE
	job.elapsed = Job.SEC - 0.1
	scene._collision(1)
	scene._process(0.11)
	scene._process(2.12)
	check(job.done() and not scene._sent,"The bell lets the last complaint finish")
	scene._process(1.6)
	check(scene._sent,"The speaker does not hold the shift open forever")
	if native:
		check(not audio.speaking and not audio.speaker.playing and not audio.ambience.playing,"Clocking out silences the floor")
		AudioServer.remove_bus(bus)
	scene.free()
	scene = Tables.new()
	root.add_child(scene)
	scene.setup("tables",165,true,checkpoint)
	scene.set_process(false)
	# Let the renderer finish allocating the viewport before teardown.
	await process_frame
	scene._process(0.15)
	check(scene.job.awaiting_input and scene.sound.last_line.is_empty() and scene.room._speaker == -1,
		"Reloading an incident doesn't replay the shout")
	scene.free()
	await process_frame

func measure(audio: FloorAudio, bus: int) -> void:
	var begin := Time.get_ticks_msec()
	var peak := -200.0
	while Time.get_ticks_msec() - begin < 1400:
		await process_frame
		peak = maxf(peak,AudioServer.get_bus_peak_volume_left_db(bus,0))
		if audio.speaker.get_playback_position() >= 0.24 and peak > -58.0:
			break
	print("Spatial patron voice peak ",peak," dB")
	check(peak > -58.0 and peak < 0.0 and AudioServer.is_bus_mute(0),"Audible 3D speech before master mute")

func galley() -> void:
	var scene := Dishes.new()
	root.add_child(scene)
	scene.setup("dishes",2305)
	scene.set_process(false)
	await process_frame
	var patron := scene.job.patron
	scene.advance(0.5)
	check(scene.sound.last_line == Audio.recording("request",patron),"A regular calls for a plate")
	scene._take_or_stack()
	scene.advance(1.4)
	scene.job.stage = Wash.LOWER
	scene.advance(Wash.LOWER_TIME + 0.1)
	check(scene.sound.last_line == Audio.recording("clean",patron) and scene._feedback_role == patron \
		and scene.job.patron != patron,"Credit the guest whose plate was actually washed")
	scene._finish()
	scene.free()
	await process_frame
	var local := Dishes.new()
	root.add_child(local)
	local.setup("dishes", 2305, {}, "ignis", patron + 1)
	local.set_process(false)
	await process_frame
	local.advance(.5)
	check(local.sound.last_line == "ilex/request_%d" % local.job.patron
		and local.conductor_portrait.resource_path.ends_with("ignis/ilex.webp"), "The sink uses the visiting conductor's world-specific look and voice")
	local._finish()
	local.free()
	await process_frame
