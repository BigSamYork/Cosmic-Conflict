extends Node
## Short, local mono effects. The tap and the sponge crossfade independently
## of the cantina music. All three players respect the game's master mute.

const Wash := preload("res://scripts/dish_wash.gd")
const RATE := 22050
var tap: AudioStreamPlayer
var sponge: AudioStreamPlayer
var china: AudioStreamPlayer
var _stage := Wash.PICK
var _struck := false
var _rub := 0.0
var _rinse := 0.0

func _ready() -> void:
	if DisplayServer.get_name() == "headless":
		return
	tap = _voice(_noise(true), -24.0)
	sponge = _voice(_noise(false), -72.0)
	china = _voice(clink(), -13.0)
	tap.play()
	sponge.play()

func _voice(stream: AudioStreamWAV, volume: float) -> AudioStreamPlayer:
	var player := AudioStreamPlayer.new()
	player.stream = stream
	player.volume_db = volume
	add_child(player)
	return player

func stop() -> void:
	if tap:
		for voice: AudioStreamPlayer in [tap,sponge,china]:
			voice.stop()

func pause(active: bool) -> void:
	if tap:
		_rub = 0
		sponge.volume_db = -72.0
		for voice: AudioStreamPlayer in [tap,sponge,china]:
			voice.stream_paused = active

func advance(delta: float, job: Wash) -> void:
	if tap == null:
		return
	if _stage != job.stage:
		_stage = job.stage
		_struck = false
	if not _struck and ((_stage == Wash.LIFT and job.stage_time >= Wash.LIFT_TIME * 0.29)
			or (_stage == Wash.LOWER and job.stage_time >= Wash.LOWER_TIME * 0.68)):
		_struck = true
		china.volume_db = -16.0 if _stage == Wash.LIFT else -12.0
		china.pitch_scale = (1.08 if _stage == Wash.LIFT else 0.94) + job.completed * 0.025
		china.play()
	_rinse = move_toward(_rinse,1.0 if job.stage == Wash.RINSE else 0.0,delta * 3.1)
	tap.volume_db = -24.0 + 10.0 * _rinse
	tap.pitch_scale = 1.0 + 0.021 * sin(job.elapsed * 2.1) + 0.23 * _rinse
	_rub = move_toward(_rub,1.0 if job.rubbing else 0.0,delta * (18 if job.rubbing else 8))
	sponge.volume_db = linear_to_db(0.00025 + 0.19 * _rub)
	sponge.pitch_scale = 1.0 + job.sponge.x * 1.37 - job.sponge.y * 0.87

static func _wave(samples: PackedByteArray, loop: bool) -> AudioStreamWAV:
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = RATE
	wav.data = samples
	if loop:
		wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
		wav.loop_end = samples.size() / 2
	return wav

static func clink() -> AudioStreamWAV:
	var samples := PackedByteArray()
	samples.resize(roundi(RATE * 0.39) * 2)
	for i in samples.size() / 2:
		var t := float(i) / RATE
		var contact := sin(529.0 * TAU * t) * exp(-65.0 * t)
		var rim := (sin(1829.0 * TAU * t) + 0.62 * sin(1871.0 * TAU * t)) * exp(-16.0 * t)
		var partial := sin(3172.0 * TAU * t) * exp(-24.0 * t)
		samples.encode_s16(i * 2,roundi(8750.0 * (contact + rim + partial)))
	return _wave(samples,false)

static func _noise(water: bool) -> AudioStreamWAV:
	var rng := RandomNumberGenerator.new()
	rng.seed = 873 if water else 54
	var samples := PackedByteArray()
	samples.resize(roundi(RATE * (2.1 if water else 0.77)) * 2)
	var low := 0.0
	var high := 0.0
	var pitch := 0.0
	var phase := 0.0
	var drip := 0.0
	for i in samples.size() / 2:
		var noise := rng.randf_range(-1.0,1.0)
		low += (noise - low) * (0.09 if water else 0.023)
		high += (noise - high) * (0.48 if water else 0.27)
		# Match the splash of the faucet with short, rising bubble tones.
		if water and rng.randf() < 0.0015:
			pitch = TAU * rng.randf_range(470.0,1800.0) / RATE
			phase = 0.0
			drip = rng.randf_range(0.05,0.27)
		pitch = minf(pitch * 1.00092,1.4)
		phase += pitch
		drip *= 0.996
		var sample := high - low + drip * sin(phase)
		samples.encode_s16(i * 2,roundi(clampf(sample,-1.0,1.0) * 26000.0))
	return _wave(samples,true)
