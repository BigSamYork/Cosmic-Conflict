extends "res://scripts/cantina_audio.gd"
## Reuse the station mixer and pause behavior, with a separate motor and
## contact channel so a confirmation tone never cuts off the winch.

const Job := preload("res://scripts/deckhand_rules.gd")
var motor: AudioStreamPlayer
var clamp_sound: AudioStreamPlayer
var panel: AudioStreamPlayer
var _power := 0.0

func _loop(player: AudioStreamPlayer, cue: String, db: float) -> void:
	var source := SynthAudio.cue_stream(cue) as AudioStreamOggVorbis
	var stream := source.duplicate() as AudioStreamOggVorbis
	stream.loop = true
	player.stream = stream
	player.volume_db = db
	player.play()

func open(job: Job) -> void:
	if not ambience:
		return
	motor = _player()
	clamp_sound = _player()
	panel = _player()
	_loop(ambience, "engine_space", -23.0)
	_loop(motor, "engine_surface", -72.0)
	pause(job.awaiting_input)

func cue(id: String, db: float, pitch := 1.0, mechanical := false) -> void:
	if paused or not panel:
		return
	var voice := clamp_sound if mechanical else panel
	voice.stream = SynthAudio.cue_stream(id)
	voice.volume_db = db
	voice.pitch_scale = pitch
	voice.play()

func drive(job: Job, delta: float) -> void:
	if not motor or paused:
		return
	var requested := minf(1.0, job.velocity.length() * 0.49)
	if job.cycle > 0.0:
		requested = 0.82 * absf(sin(TAU * job.progress()))
	if job.done():
		requested = 0.0
	_power = move_toward(_power, requested, 5.0 * delta)
	motor.pitch_scale = (0.57 if job.attached() else 0.76) + 0.56 * _power
	motor.volume_db = linear_to_db(0.00025 + 0.21 * _power)
