extends "res://scripts/cantina_audio.gd"
## Keep the tap and wet sponge running independently. Contact pressure
## opens the sponge channel only when the hand is moving on the plate.

const Wash := preload("res://scripts/dish_wash.gd")
var tap: AudioStreamPlayer
var sponge: AudioStreamPlayer
var china: AudioStreamPlayer
var _stage := Wash.PICK
var _struck := false
var _rub := 0.0

func _touches_rack(job: Wash) -> bool:
	return (job.stage == Wash.LIFT and job.stage_time >= Wash.LIFT_TIME * 0.29) \
		or (job.stage == Wash.LOWER and job.stage_time >= Wash.LOWER_TIME * 0.68)

func open_sink(job: Wash, waiting: bool) -> void:
	if not ambience:
		return
	_stage = job.stage
	_struck = _touches_rack(job)
	tap = _player()
	tap.stream = loop_stream("tap")
	tap.volume_db = -18.0
	sponge = _player()
	sponge.stream = loop_stream("sponge")
	sponge.volume_db = -72.0
	china = _player()
	china.stream = SynthAudio.cue_stream("cantina_china")
	start(-24.0)
	tap.play()
	sponge.play()
	pause(waiting or job.stage == Wash.DONE)

func pause(active: bool) -> void:
	if active and sponge:
		_rub = 0.0
		sponge.volume_db = -72.0
	super.pause(active)

func advance(delta: float, job: Wash) -> void:
	if tap == null or paused:
		return
	if _stage != job.stage:
		_stage = job.stage
		_struck = false
		if _stage == Wash.RINSE:
			effect("rinse", -10.0)
	if not _struck and _touches_rack(job):
		_struck = true
		china.volume_db = -11.0 if _stage == Wash.LIFT else -8.0
		china.pitch_scale = (1.04 if _stage == Wash.LIFT else 0.92) + job.completed * 0.025
		china.play()
	tap.volume_db = move_toward(tap.volume_db, -22.0 if speaking else -18.0, 32.0 * delta)
	tap.pitch_scale = 1.0 + 0.021 * sin(job.elapsed * 2.1)
	_rub = move_toward(_rub, 1.0 if job.rubbing else 0.0, delta * (18 if job.rubbing else 8))
	sponge.volume_db = linear_to_db(0.00025 + (0.16 if speaking else 0.23) * _rub)
	sponge.pitch_scale = 1.0 + job.sponge.x * 1.37 - job.sponge.y * 0.87
