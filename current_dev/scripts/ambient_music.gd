class_name AmbientMusic
extends Node

signal fault(message: String)
const Band := preload("res://scripts/cantina_music.gd")
const CANTINA := "cantina"
const SET_FADE := 1.35
const BOSS_BATTLE := "boss_battle"
const ENRAGED := "boss_enraged"
const TRACKS := {
	"title": "Evening Melodrama", "station": "Fanfare for Space",
	BOSS_BATTLE: "Final Count", ENRAGED: "Failing Defense",
	"ignis": "Five Armies", "cryo": "Constancy Part Three", "vespera": "Clenched Teeth",
	"xylo": "Grave Matters", "thalassa": "Mighty and Meek", "kharon": "Americana",
}
const MIX_GAIN := 0.16
const SHIP_LOSS := "ship_loss"
const LOSS_TRACK := "Grave Matters"
const CROSSFADE: float = 4.0
const DEFAULT_VOLUME: int = 60
var players: Array[AudioStreamPlayer] = []
var bus_name: String = ""
var failure_message: String = ""
var requested: String = "title"
var current: String = ""
var active: int = 0
var fade_time: float = CROSSFADE
var fade_duration: float = CROSSFADE
var outgoing_scene := ""
var outgoing_gain := 0.0
var incoming_gain := 0.0
var volume_percent: int = DEFAULT_VOLUME
var suppressed: bool = true
var paused: bool = false
var ducked: bool = false
var duck_gain: float = 1.0
var interruption_gain := 1.0
var applied_gain: float = -1.0
var band := Band.new()
var skip := false

func _ready() -> void:
	bus_name = "AmbientMusic-%d" % get_instance_id()
	var index: int = AudioServer.bus_count
	AudioServer.add_bus()
	AudioServer.set_bus_name(index, bus_name)
	AudioServer.set_bus_send(index, "Master")
	for _i in range(2):
		var player := AudioStreamPlayer.new()
		player.bus = bus_name
		player.volume_db = -80
		add_child(player)
		players.append(player)
	set_level(volume_percent, suppressed)

func enabled() -> bool:
	return DisplayServer.get_name() != "headless" and not suppressed and volume_percent > 0 and failure_message.is_empty()

func set_level(percent: int, suppress: bool) -> void:
	assert(percent >= 0 and percent <= 100)
	volume_percent = percent
	suppressed = suppress
	if not enabled():
		for player in players:
			player.stop()
			player.stream = null
		current = ""
		outgoing_scene = ""
		skip = false
		fade_time = fade_duration
	_apply_gain()

func request_scene(scene: String) -> void:
	if scene not in [SHIP_LOSS, CANTINA] and not TRACKS.has(scene):
		_fail("Unknown ambient scene: " + scene)
		return
	requested = scene
	if requested != CANTINA:
		skip = false

func next_tune() -> void:
	if enabled() and current == CANTINA and requested == current:
		skip = true

func set_paused(value: bool) -> void:
	if value == paused:
		return
	paused = value
	for player in players:
		player.stream_paused = value

func set_ducked(value: bool) -> void:
	ducked = value

func _source_gain() -> float:
	# Keep the shared bus level steady while the players crossfade.
	if current == SHIP_LOSS:
		return 0.38 / MIX_GAIN
	return 0.255 / MIX_GAIN if current == CANTINA else 1.

func _process(delta: float) -> void:
	if paused or not enabled():
		return
	var death_cue := requested == SHIP_LOSS
	var live := current == CANTINA
	var bar := requested == CANTINA
	var other := players[1 - active]
	if live or outgoing_scene == CANTINA:
		var player := players[active] if live else other
		if player.playing:
			band.mix(player.stream, player.get_playback_position())
		if not player.playing or band.offset >= band.length - SET_FADE * band.rate:
			# Leaving at the last bar must not replay this number on return.
			band.offset = band.length
			skip = bar and live
	# Reversing through a doorway keeps both playheads, even if the last
	# transition is only a few frames old. Never evict an audible player.
	var reverse := (bar or live) and current != requested and outgoing_scene == requested and other.playing
	if (current != requested or skip) and (death_cue or fade_time >= fade_duration or reverse or (bar and not other.playing)):
		var stream: AudioStream
		if reverse:
			incoming_gain = db_to_linear(other.volume_db)
		elif bar:
			if band.title.is_empty() or skip or band.offset >= band.length - SET_FADE * band.rate:
				band.next_number()
			stream = band.performance()
			if stream == null:
				_fail("Missing or mismatched cantina parts for " + band.title)
				return
		else:
			var path := "res://assets/music/licensed/%s.ogg" % (LOSS_TRACK if death_cue else TRACKS[requested])
			stream = load(path) as AudioStreamOggVorbis
			if stream == null:
				_fail("Soundtrack recording is missing: " + path)
				return
			(stream as AudioStreamOggVorbis).loop = true
		skip = false
		# A quick visit may interrupt a fade. Start from the mix actually
		# playing instead of suddenly bringing the outgoing track up to full.
		outgoing_gain = db_to_linear(players[active].volume_db)
		outgoing_scene = current
		active = 1 - active
		if not reverse:
			incoming_gain = 0.
			other.stop()
			other.stream = stream
			other.volume_db = -80
			other.pitch_scale = band.rate if bar else 1.
			other.play(band.offset if bar else 0.)
		current = requested
		fade_duration = SET_FADE if bar or live else (1.25 if current == ENRAGED else CROSSFADE)
		fade_time = 0
		if death_cue:
			# The ejection is a hard musical cut, even during a world crossfade.
			players[1 - active].stop()
			players[1 - active].stream = null
			outgoing_scene = ""
			players[active].volume_db = linear_to_db(_source_gain())
			fade_time = fade_duration
	if fade_time < fade_duration:
		fade_time = minf(fade_duration, fade_time + delta)
		var amount: float = smoothstep(0, fade_duration, fade_time)
		players[active].volume_db = linear_to_db(maxf(0.0001, lerpf(incoming_gain, _source_gain(), amount)))
		players[1 - active].volume_db = linear_to_db(maxf(0.0001, outgoing_gain * (1.0 - amount)))
		if fade_time >= fade_duration:
			outgoing_scene = ""
			players[1 - active].stop()
			players[1 - active].stream = null
	var dialogue_gain := 0.65 if death_cue else 0.28
	duck_gain = lerpf(duck_gain, dialogue_gain if ducked else 1.0, 1 - exp(-delta * (12.0 if ducked else 2.0)))
	_apply_gain()

func _apply_gain() -> void:
	if bus_name.is_empty():
		return
	var gain: float = maxf(0.0001, MIX_GAIN * volume_percent / 100.0 * duck_gain * interruption_gain)
	if is_equal_approx(gain, applied_gain):
		return
	var index: int = AudioServer.get_bus_index(bus_name)
	if index >= 0:
		AudioServer.set_bus_volume_db(index, linear_to_db(gain))
		applied_gain = gain

func _fail(message: String) -> void:
	failure_message = message
	push_error(message)
	set_level(0, true)
	fault.emit(message)

func _exit_tree() -> void:
	for player in players:
		player.stop()
	if not bus_name.is_empty():
		var index: int = AudioServer.get_bus_index(bus_name)
		if index >= 0:
			AudioServer.remove_bus(index)
