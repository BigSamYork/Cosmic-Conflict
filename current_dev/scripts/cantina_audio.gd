extends Node
## One room, one foreground speaker. Plates, footsteps and conversation never
## compete for the single menu click player. Scene ownership stops all tails.
signal speaking_changed(active: bool)

const VOICES := "res://audio/cantina/"
const Crowd := preload("res://scripts/cantina_crowd.gd")
static var lines: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/voice/cantina.json"))
static var _takes: Dictionary = {}
static var _locals: Dictionary = {}

var voice_level := 70
var crowd_level := Crowd.DEFAULT_VOLUME
var suppressed := false
var paused := false
var speaking := false
var last_line := ""
var last_caption := ""
var last_mouth := PackedByteArray()
var last_shape := PackedByteArray()
var duration := 0.0
var ambience: AudioStreamPlayer
var _crowd: Crowd
var _voice_db := 0.0
var _voice_delay := 0.0
var _effects: Array[AudioStreamPlayer] = []
var _pool: Array[AudioStreamPlayer] = []
var _next := 0
# The floor uses an AudioStreamPlayer3D in its own viewport. The counter
# and sink use a conventional AudioStreamPlayer at the listening position.
var speaker

static func caption(event: String, role: int) -> String:
	return lines[event][role]

static func recording(event: String, role: int) -> String:
	return "%s_%d" % [event, role]

static func mouth(event: String, role: int, delay := 0.0) -> PackedByteArray:
	if _takes.is_empty():
		_takes = JSON.parse_string(FileAccess.get_file_as_string("res://assets/voice/generated-cantina.json")).clips
	var encoded: String = _takes[recording(event, role)].get("mouth", "")
	var frames := PackedByteArray()
	frames.resize(roundi(delay * 25.0))
	frames.append_array(Marshalls.base64_to_raw(encoded))
	return frames

func _ready() -> void:
	set_process(false)
	if DisplayServer.get_name() == "headless":
		return
	speaker = _make_speaker()
	speaker.finished.connect(_silence)
	ambience = _player()
	_crowd = Crowd.new([ambience, _player(), _player(), _player(), _player()])
	_crowd.set_volume(crowd_level)

func _player() -> AudioStreamPlayer:
	var player := AudioStreamPlayer.new()
	add_child(player)
	_effects.append(player)
	return player

func _make_speaker() -> Node:
	var talk := AudioStreamPlayer.new()
	add_child(talk)
	return talk

static func loop_stream(cue: String) -> AudioStreamOggVorbis:
	# Leave the cached one-shot resources unmodified for other scenes.
	var source := SynthAudio.cue_stream("cantina_" + cue) as AudioStreamOggVorbis
	var stream := source.duplicate() as AudioStreamOggVorbis
	stream.loop = true
	return stream

func start(room_db: float) -> void:
	if not _crowd or _crowd.room:
		return
	_crowd.start(room_db, paused)
	set_process(true)

func _process(delta: float) -> void:
	if not paused:
		if _voice_delay > 0:
			_voice_delay = maxf(0.0, _voice_delay - delta)
			if _voice_delay == 0.0:
				speaker.play()
		if _crowd:
			_crowd.advance(delta, speaking)

func effect(cue: String, db: float, pitch := 1.0) -> void:
	if not ambience or paused:
		return
	var player: AudioStreamPlayer
	for idle in _pool:
		if not idle.playing:
			player = idle
			break
	if not player:
		if _pool.size() < 8:
			player = _player()
			_pool.append(player)
		else:
			player = _pool[_next]
			_next = (_next + 1) % _pool.size()
	player.stream = SynthAudio.cue_stream("cantina_" + cue)
	player.volume_db = db
	player.pitch_scale = pitch
	player.play()

func set_level(percent: int, suppress: bool, room_percent := Crowd.DEFAULT_VOLUME) -> void:
	voice_level = clampi(percent, 0, 100)
	crowd_level = clampi(room_percent, 0, 100)
	if _crowd:
		_crowd.set_volume(crowd_level)
	suppressed = suppress
	if not speaker:
		return
	if voice_level == 0 or suppressed:
		speaker.stop()
		_silence()
	else:
		speaker.volume_db = linear_to_db(voice_level * 0.01) - 6.0 + _voice_db

func say(event: String, role: int, gain := 0.0, delay := 0.0, sector := "") -> float:
	last_line = recording(event, role)
	if sector.is_empty():
		last_caption = caption(event, role)
		last_mouth = mouth(event, role, delay)
		last_shape = PackedByteArray()
	else:
		if _locals.is_empty():
			_locals = JSON.parse_string(FileAccess.get_file_as_string("res://assets/voice/generated-cantina-locals.json"))
		if sector == "ilex" and event in ["greet", "inspect", "train"]:
			last_line = "vespera/" + recording("details" if event == "train" else event, 4)
		else:
			last_line = sector + "/" + last_line
		var take: Dictionary = _locals[last_line]
		last_caption = take.text
		last_mouth = Marshalls.base64_to_raw(take.mouth)
		last_shape = Marshalls.base64_to_raw(take.shape)
	var stream := load(VOICES + last_line + ".ogg") as AudioStreamOggVorbis
	duration = stream.get_length() + delay
	if speaker and not paused and voice_level > 0 and not suppressed:
		speaker.stop()
		speaker.stream = stream
		_voice_db = gain
		speaker.volume_db = linear_to_db(voice_level * 0.01) - 6.0 + gain
		_voice_delay = delay
		if delay <= 0.0:
			speaker.play()
		if not speaking:
			speaking = true
			speaking_changed.emit(true)
	return duration

func _silence() -> void:
	_voice_delay = 0.0
	if speaking:
		speaking = false
		speaking_changed.emit(false)

func pause(active: bool) -> void:
	if active == paused:
		return
	paused = active
	if speaker:
		speaker.stream_paused = active
	for player in _effects:
		player.stream_paused = active

func stop() -> void:
	if _crowd:
		_crowd.stop()
	if is_instance_valid(speaker):
		speaker.stop()
	for player in _effects:
		player.stop()
	_silence()
	set_process(false)

func _exit_tree() -> void:
	if _crowd:
		_crowd.stop()
	_silence()
