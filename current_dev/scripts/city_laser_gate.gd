class_name CityLaserGate
extends Node3D

const Discharge := preload("res://scripts/discharge_art.gd")
const COLORS := [VesperaArt.NEON, VesperaArt.SIGNAL]
const CYCLE: float = 8.0
const WARNING: float = 2.0
const ACTIVE: float = 3.0
const SAFE_HALF_WIDTH: float = 5.5
const OUTER: float = 17.3
const BEAM_RADIUS: float = 0.22
const DAMAGE: float = 18.0
var emitters: Array[GateEmitter] = []
var beams: Array[MeshInstance3D] = []
var warnings: Array[MeshInstance3D] = []
var age: float = 0
var phase: float = 0
var struck: bool = false

func _ready() -> void:
	for side: float in [-1.0, 1.0]:
		var emitter := GateEmitter.new()
		emitter.position.x = side * 18.2
		emitter.disabled.connect(_refresh)
		emitter.jammed.connect(_refresh)
		add_child(emitter)
		emitters.append(emitter)
		var beam := Discharge.gate_bank(COLORS[beams.size()], BEAM_RADIUS * 1.32, false)
		var warning := Discharge.gate_bank(Color("#ffad44"), BEAM_RADIUS * 1.32, true)
		for bank in [beam, warning]:
			Discharge.align(bank, Vector3.RIGHT * side * OUTER, Vector3.RIGHT * side * SAFE_HALF_WIDTH)
			add_child(bank)
		beams.append(beam)
		warnings.append(warning)
	_refresh()

func active_at(time: float, side_index: int) -> bool:
	var cycle: float = fposmod(time + phase + side_index * 4, CYCLE)
	return cycle >= WARNING and cycle < WARNING + ACTIVE

func advance(delta: float, previous_pilot: Vector3, pilot: Vector3, radius: float, harmful: bool = true) -> bool:
	var before: float = age
	age += delta
	var from: Vector3 = to_local(previous_pilot)
	var to: Vector3 = to_local(pilot)
	var hit: bool = false
	for side_index in range(2):
		var jam_before: float = emitters[side_index].jam_remaining
		emitters[side_index].jam_remaining = maxf(0, jam_before - delta)
		if not harmful or struck or emitters[side_index].destroyed or delta == 0:
			continue
		if minf(from.z, to.z) > radius + BEAM_RADIUS or maxf(from.z, to.z) < -radius - BEAM_RADIUS:
			continue
		var samples: int = maxi(1, ceili(delta * 240))
		for i in range(samples):
			var fraction: float = (i + 0.5) / samples
			var time: float = before + fraction * delta
			if fraction * delta < jam_before or not active_at(time, side_index):
				continue
			var at: Vector3 = from.lerp(to, fraction)
			var x: float = at.x * (-1 if side_index == 0 else 1)
			var y: float = at.y - sin(time * 1.5 + side_index) * 0.45
			var row: int = clampi(roundi((y + 8) / 2), 0, 10)
			if x >= SAFE_HALF_WIDTH - radius and x <= OUTER + radius and absf(at.z) <= radius + BEAM_RADIUS and absf(y - (-8 + row * 2)) <= radius + BEAM_RADIUS:
				struck = true
				hit = true
				break
	_refresh()
	return hit

func _refresh() -> void:
	for i in range(beams.size()):
		var available := not emitters[i].destroyed and emitters[i].jam_remaining <= 0.0
		var cycle := fposmod(age + phase + i * 4, CYCLE)
		beams[i].visible = available and active_at(age, i)
		warnings[i].visible = available and cycle < WARNING
		var shift := sin(age * 1.5 + i) * 0.45
		beams[i].position.y = shift
		warnings[i].position.y = shift
		if beams[i].visible:
			Discharge.drive(beams[i], cycle, 1.38)
		elif warnings[i].visible:
			Discharge.drive(warnings[i], cycle, 1.09)
		emitters[i].illuminate(cycle, beams[i].visible, warnings[i].visible, COLORS[i], shift)
