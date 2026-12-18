extends RefCounted
## The floor, service counter and kitchen hear the same room. Only the
## lightweight running order survives a doorway. Each scene owns its audio.

const PATH := "res://audio/crowd/"
const DEFAULT_VOLUME := 75
const BEDS := ["high_tables", "back_bar", "kitchen_door", "card_game", "diners", "low_ceiling", "lounge", "balcony", "floor"]
const LAUGHS := ["guffaw", "chortle", "booth", "regulars", "howler", "supper", "chuckle", "cackle"]
const DETAILS := ["rack", "toast", "pints", "pool_break", "counter", "stool", "rattle", "cutlery"]
const LAUGH := 3
const DETAIL := 4

class Take:
	var name: String
	var rate: float
	var position: float
	var gain: float

	func _init(id: String, speed: float, offset: float, db: float) -> void:
		name = id
		rate = speed
		position = offset
		gain = db

class Room:
	var rng := RandomNumberGenerator.new()
	var tracks: Array[Take] = [null, null, null, null, null]
	var beds: Array[String] = []
	var laughs: Array[String] = []
	var details: Array[String] = []
	var phase := 0.50
	var first := 0
	var interval: float
	var laugh_in: float
	var detail_in: float
	var duck := 0.0

	func _init(seed_value := -1) -> void:
		if seed_value < 0:
			rng.randomize()
		else:
			rng.seed = seed_value
		for i in 3:
			_change_bed(i)
		laugh_in = rng.randf_range(6.0, 15.0)
		detail_in = rng.randf_range(1.5, 4.8)

	func _pick(bank: Array, recent: Array[String]) -> String:
		var pool := bank.duplicate()
		for id in recent:
			pool.erase(id)
		var choice: String = pool[rng.randi_range(0, pool.size() - 1)]
		recent.append(choice)
		if recent.size() > bank.size() - 3:
			recent.pop_front()
		return choice

	func _change_bed(index: int) -> void:
		interval = rng.randf_range(7.5, 10.5)
		tracks[index] = Take.new(_pick(BEDS, beds), rng.randf_range(0.963, 1.036), rng.randf_range(0, 24), 0)

	func advance(delta: float, speaking: bool) -> void:
		for take in tracks:
			if take:
				take.position += delta * take.rate
		# Three staggered sine envelopes have constant total power. Change
		# only the silent recording while the other two carry the room.
		phase += delta / interval
		while phase >= 1.0:
			var overshoot := (phase - 1.0) * interval
			first = (first + 1) % 3
			_change_bed(first)
			phase = overshoot / interval
		duck = move_toward(duck, 1.0 if speaking else 0.0, delta * (8.0 if speaking else 1.3))
		for i in 3:
			var angle := (posmod(first - i, 3) + phase) * (PI / 3)
			tracks[i].gain = linear_to_db(maxf(0.0001, sin(angle) * sqrt(2.0 / 3.0))) - 8.0 * duck
		if delta == 0.0:
			return # Entering a room must not trigger a pending laugh before its greeting.
		detail_in -= delta
		laugh_in -= delta
		if laugh_in <= 0.0 and not speaking and duck < 0.05:
			tracks[LAUGH] = Take.new(_pick(LAUGHS, laughs), rng.randf_range(0.926, 1.052), 0, rng.randf_range(1.0, 4.5))
			laugh_in = rng.randf_range(17.0, 38.0)
			detail_in = maxf(detail_in, 4.0)
		elif detail_in <= 0.0:
			tracks[DETAIL] = Take.new(_pick(DETAILS, details), rng.randf_range(0.89, 1.11), 0, rng.randf_range(2.0, 6.0))
			detail_in = rng.randf_range(5.2, 12.0)

static var _saved_room: Room
static var _saved_ms: int
var room: Room
var _players: Array[AudioStreamPlayer]
var _current: Array[Take] = [null, null, null, null, null]
var _level: float
var _trim := 0.0
var _muted := false

func _init(players: Array[AudioStreamPlayer]) -> void:
	_players = players

func set_volume(percent: int) -> void:
	_muted = percent == 0
	if _muted:
		for player in _players:
			player.stop()
		_current.fill(null)
	else:
		_trim = linear_to_db(float(percent) / DEFAULT_VOLUME)

func start(level: float, paused: bool) -> void:
	_level = level
	room = _saved_room if _saved_room else Room.new()
	if _saved_room:
		_saved_room = null
		# A quick walk through the kitchen door can catch the end of a
		# laugh. A return from space must never restart an old punchline.
		var away := (Time.get_ticks_msec() - _saved_ms) * 0.001
		for take in room.tracks:
			if take:
				take.position += away * take.rate
	room.duck = 0.0
	advance(0, false)
	if paused:
		for player in _players:
			player.stream_paused = true

func advance(delta: float, speaking: bool) -> void:
	if room == null:
		return
	room.advance(delta, speaking)
	if _muted:
		return
	for i in _players.size():
		var take := room.tracks[i]
		if not take:
			continue
		var player := _players[i]
		player.volume_db = _level + _trim + take.gain - (room.duck * 13.0 if i >= LAUGH else 0.0)
		if _current[i] == take:
			continue
		_current[i] = take
		var stream := load(PATH + take.name + ".ogg") as AudioStreamOggVorbis
		if i < LAUGH:
			stream = stream.duplicate()
			stream.loop = true
			take.position = fposmod(take.position, stream.get_length())
		elif take.position >= stream.get_length():
			continue
		player.stream = stream
		player.pitch_scale = take.rate
		player.play(take.position)

func stop() -> void:
	if room:
		_saved_room = room
		_saved_ms = Time.get_ticks_msec()
		room = null
		_current.fill(null)
