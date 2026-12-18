extends "res://scripts/cantina_audio.gd"
## A quiet ventilation bed and separate motor, wet pad and passing truck
## channels. No conversation or music plays in the transit corridor.
const Rules := preload("res://scripts/hallway_rules.gd")
var _motor: AudioStreamPlayer
var _wash: AudioStreamPlayer
var _cart: AudioStreamPlayer
var _switch: AudioStreamPlayer
var _speed := 0.0
var _step := 0
var _on := false
var _warned := false

func _loop(player: AudioStreamPlayer, cue: String, pitch: float, gain: float) -> void:
	var stream := SynthAudio.cue_stream(cue).duplicate() as AudioStreamOggVorbis
	stream.loop = true
	player.stream = stream
	player.pitch_scale = pitch
	player.volume_db = gain
	player.play()

func open(job: Rules) -> void:
	if not ambience:
		return
	_loop(ambience, "engine_space", 0.69, -28.5)
	_motor = _player()
	_wash = _player()
	_cart = _player()
	_switch = _player()
	_loop(_motor, "engine_surface", 1.12, -74)
	_loop(_wash, "cantina_sponge", 0.83, -74)
	_loop(_cart, "engine_surface", 0.72, -74)
	_step = floori(job.travel / 0.87)
	pause(job.awaiting_input or job.done() or suppressed)

func _cue(id: String, db: float, pitch: float = 1.0) -> void:
	_switch.stream = SynthAudio.cue_stream(id)
	_switch.volume_db = db
	_switch.pitch_scale = pitch
	_switch.play()

func advance(job: Rules, delta: float, paid: bool, hit: bool) -> void:
	if not _motor:
		return
	pause(job.awaiting_input or suppressed)
	if paused:
		return
	if hit:
		if job.heat > 0.9:
			_cue("vent_overheat", -13)
		else:
			_cue("bulkhead_knock", -6)
			effect("bump", -8.0, 0.86)
	elif paid:
		_cue("market_purchase", -6)
	elif job.heat > 0.78 and not _warned:
		_cue("hazard_alert", -15, 1.24)
		_warned = true
	elif job.running != _on and not job.done():
		_cue("avionics_switch", -12.0, 1.18 if job.running else 0.80)
		if job.running:
			effect("slosh", -14.5, 1.24)
	_on = job.running
	if job.done():
		_motor.stop()
		_wash.stop()
		_cart.stop()
		return
	if job.heat < 0.51:
		_warned = false
	var step := floori(job.travel / 0.87)
	if _step != step and not job.done():
		_step = step
		effect("boot_left" if step % 2 else "boot_right", -17, 0.93 if job.running else 1.0)
	_speed = move_toward(_speed, 1.0 if job.running else 0.0, delta * 4.1)
	_motor.pitch_scale = 0.78 + 0.61 * _speed + 0.37 * job.heat
	_motor.volume_db = linear_to_db(0.0002 + 0.17 * _speed)
	var contact := 0.22 if job.cleaning else 0.10
	_wash.volume_db = linear_to_db(0.0002 + contact * _speed)
	_wash.pitch_scale = 0.83 + 0.102 * sin(job.elapsed * 5.1)
	var range_to_cart := minf(job.position.distance_to(job.cart(0)), job.position.distance_to(job.cart(1)))
	_cart.volume_db = linear_to_db(0.0002 + 0.19 * (1.0 - smoothstep(1.0, 6.2, range_to_cart)))
	_cart.pitch_scale = 0.8 + 0.04 * minf(8.0, range_to_cart)
