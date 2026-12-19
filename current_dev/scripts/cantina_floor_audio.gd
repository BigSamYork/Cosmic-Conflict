extends "res://scripts/cantina_audio.gd"
## A single foreground voice in the room's listening space, with quieter
## nearby footsteps tied to the strides of the actual walking patrons.

const Room := preload("res://scripts/cantina_room.gd")
const Job := preload("res://scripts/cantina_shift_rules.gd")
const Spill := preload("res://scripts/cantina_spill.gd")
const SERVICE := ["stew", "ale", "serve", "collect", "return"]
const DROPS := ["bump", "stew", "ale", "both", "broken"]
const GUESTS := ["Dockhand", "Reef courier", "Engineer", "Prospector", "Flight medic", "Mechanic", "Deck officer"]
const STEPS := ["boot_left", "boot_right"]

var room: Room
var walker := -1
var reaction_delay := 0.0
var _tray := 0
var _flight_time := 0.0
var _step := 0
var _heel := PackedInt32Array()
var _boots: Array[AudioStreamPlayer3D] = []

func _make_speaker() -> Node:
	var talk := AudioStreamPlayer3D.new()
	room.get_viewport().audio_listener_enable_3d = true
	talk.unit_size = 3.1
	talk.max_db = 0.0
	talk.panning_strength = 0.72
	room.add_child(talk)
	return talk

func open_floor(job: Job) -> void:
	_step = floori(job.travel / 1.12)
	_heel.resize(job.distances.size())
	if speaker:
		for i in job.guests.size():
			_heel[i] = _footfall(job, i)
			var boot := AudioStreamPlayer3D.new()
			boot.unit_size = 1.35
			boot.max_db = 0.0
			boot.max_distance = 4.8
			boot.volume_db = -14.0
			boot.pitch_scale = 0.88 + 0.04 * i
			room.add_child(boot)
			_boots.append(boot)
	pause(job.awaiting_input or job.done())
	start(-17.0)

func collision(job: Job, repeat: bool) -> String:
	walker = job.contact_index
	var loadout := job.contact_load
	var event: String = "again" if repeat and not loadout else DROPS[loadout]
	effect("bump", -3.0 if not loadout else -6.5, 1.04 - walker * 0.018)
	_tray = loadout
	_flight_time = 0.0
	reaction_delay = 0.40 if loadout else 0.12
	_position(job.guests[walker], 1.56)
	say(event, walker, 3.0 if loadout else 0.0, reaction_delay)
	return event

func _process(delta: float) -> void:
	super._process(delta)
	if paused or not _tray:
		return
	# Contact, splatter and the cup landing on the floor are three
	# separate events. Use the same clock as the simulated fragments.
	var before := _flight_time
	_flight_time += delta
	if before < Spill.IMPACT and _flight_time >= Spill.IMPACT:
		if _tray == Job.EMPTIES:
			effect("break", -5.0, 1.04)
		else:
			if _tray & Job.SOUP:
				effect("splash" if _tray & Job.ALE else "stew_spill", -5.0, 0.95)
			if _tray & Job.ALE:
				effect("slosh", -6.0, 1.03)
	if _flight_time >= 0.62:
		if _tray & Job.ALE or _tray == Job.EMPTIES:
			effect("tumble", -12.0, 0.945 + walker * 0.016)
		else:
			effect("china", -14.0, 0.78)
		_tray = 0

func at_table(event: String, index: int) -> float:
	walker = -1
	_position(Job.TABLES[index], 1.30)
	return say(event, index, 1.5 if event == "late" else 0.0, 0., room.house.voice_bank(index))

func _position(at: Vector2, height: float) -> void:
	if speaker:
		speaker.position = Vector3(at.x, height, at.y)

func _footfall(job: Job, index: int) -> int:
	return floori(2.0 * job.distances[index] / room._walkers[index].stride_length())

func walk(job: Job) -> void:
	if paused or not speaker:
		return
	if walker >= 0 and speaking:
		_position(job.guests[walker], 1.56)
	var step := floori(job.travel / 1.12)
	if step != _step:
		_step = step
		effect(STEPS[step % 2], -13.0, 0.94 + 0.03 * (step % 5))
	for i in _boots.size():
		# Alternate heels every half cycle of the legs in CantinaWalker.
		var heel := _footfall(job, i)
		if heel != _heel[i]:
			_heel[i] = heel
			if job.guests[i].distance_squared_to(job.position) < 4.8 * 4.8:
				var boot := _boots[i]
				boot.position = Vector3(job.guests[i].x, 0.07, job.guests[i].y)
				boot.stream = SynthAudio.cue_stream("cantina_" + STEPS[heel % 2])
				boot.play()

func pause(active: bool) -> void:
	super.pause(active)
	for boot in _boots:
		boot.stream_paused = active

func stop() -> void:
	_tray = 0
	super.stop()
	for boot in _boots:
		boot.stop()
