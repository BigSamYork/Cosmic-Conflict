extends SceneTree
## -- --sunday-pay [--with-repair-takes] tests isolated clips and optionally the read-only studio pack.
const Audio := preload("res://scripts/cantina_audio.gd")
const Cast := preload("res://scripts/cantina_jobs.gd")
const IDS := ["unknown_1", "rigger_3", "dealer_0", "dealer_1"]
var folder := ProjectSettings.globalize_path("res://.godot/sunday-counter-%d" % OS.get_process_id())
var audio := Audio.new()
var failures := 0

func _initialize() -> void:
	run.call_deferred()

func check(ok: bool, why: String) -> void:
	if not ok:
		failures += 1
		push_error(why)

func actor(id: String) -> String:
	return Cast.VOICE_CREDITS[int(id.get_slice("_", 1))]

func check_takes(synthetic: bool) -> void:
	for i in IDS.size():
		var id: String = IDS[i]
		audio.set_level(65, false)
		var length := audio.say_repair(id, actor(id))
		var frames := audio.last_mouth
		check(audio.last_line == "sunday_%03d" % (77 + i) and audio.last_caption == Audio.REPAIR_LINES[id].text, "Correct actor and line for " + id)
		check(audio.speaking and audio.speaker.playing and audio.speaker.stream.get_length() == length, "Play the full recording for " + id)
		check(not frames.is_empty() and absi(frames.size() - ceili(length * 25)) <= 1, "25 Hz articulation for " + id)
		if synthetic:
			check(frames == PackedByteArray([0, 255, 255, 0]), "Jaw rests at both ends")
		audio.set_level(65, true)
		check(audio.say_repair(id, actor(id)) == length and audio.last_mouth == frames and not audio.speaking and not audio.speaker.playing, "Muting preserves timing for " + id)

func run() -> void:
	AudioServer.set_bus_mute(0, true)
	root.add_child(audio)
	if not audio.speaker:
		audio.speaker = audio._make_speaker()
	OS.unset_environment("SUNDAY_PAY_CINEMA")
	if "--with-repair-takes" in OS.get_cmdline_user_args() or FileAccess.file_exists(ProjectSettings.globalize_path("res://../SundayPay/Voice/Takes.json")):
		check_takes(false)
	var voice := folder.path_join("Voice")
	var takes := voice.path_join("Takes")
	if DirAccess.make_dir_recursive_absolute(takes) != OK:
		quit(1)
		return
	OS.set_environment("SUNDAY_PAY_CINEMA", folder.path_join("Playback"))
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = 24000
	var pcm := PackedByteArray()
	pcm.resize(960 * 4 * 2)
	for sample in range(960, 2880):
		pcm.encode_s16(2 * sample, 12000 if sample % 24 < 12 else -12000)
	wav.data = pcm
	var rows := []
	for i in IDS.size():
		var id: String = IDS[i]
		var name := "Takes\\%03d_%s.wav" % [77 + i, actor(id).replace(".", "").replace(" ", "_")]
		var path := voice.path_join(name.replace("\\", "/"))
		check(wav.save_to_wav(path) == OK, "Private WAV for " + id)
		var text: String = Audio.REPAIR_LINES[id].text
		rows.append({"file": name, "number": 77 + i, "character": actor(id), "spoken": text, "subtitle": text,
			"language": "English", "sha256": FileAccess.get_sha256(path)})
	write_manifest(rows)
	check_takes(true)
	audio.say_repair("dealer_0", "Nine Knives")
	check(audio.last_line.is_empty(), "Never assign Mara's recording to another patron")
	for bad in [{"character":"Old Fen"}, {"spoken":"Wrong line"}, {"subtitle":"Wrong caption"}, {"sha256":"0".repeat(64)}, {"file":"..\\079_Mara_Quill.wav"}]:
		var changed := rows.duplicate(true)
		changed[2].merge(bad, true)
		write_manifest(changed)
		audio.say_repair("dealer_0", "Mara Quill")
		check(audio.last_line.is_empty() and audio.last_caption.contains("job card") and audio.last_mouth.is_empty(), "Caption only for " + str(bad))
	OS.set_environment("SUNDAY_PAY_CINEMA", "__none__")
	audio.say_repair("dealer_0", "Mara Quill")
	check(audio.last_line.is_empty() and audio.last_mouth.is_empty(), "Explicit missing cinema path returns caption-only fallback")
	OS.unset_environment("SUNDAY_PAY_CINEMA")
	audio.say("dealer", 0)
	check(audio.last_line == "dealer_0" and audio.last_caption == Audio.caption("dealer", 0), "Stock counter clip remains available")
	audio.free()
	for row in rows:
		DirAccess.remove_absolute(voice.path_join(row.file.replace("\\", "/")))
	DirAccess.remove_absolute(voice.path_join("Takes.json"))
	for dir in [takes, voice, folder]:
		check(DirAccess.remove_absolute(dir) == OK, "Remove private fixture " + dir)
	print("SUNDAY_REPAIR_AUDIO_FAILURES=", failures)
	quit(mini(1, failures))

func write_manifest(rows: Array) -> void:
	var file := FileAccess.open(folder.path_join("Voice/Takes.json"), FileAccess.WRITE)
	file.store_string(JSON.stringify(rows))
	file.close()
