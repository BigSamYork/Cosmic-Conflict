class_name VolatileBlast
extends Node3D

signal detonated(blast: VolatileBlast)

const Discharge := preload("res://scripts/discharge_art.gd")
const FUSE: float = 0.65
const ROCK_RADIUS: float = 28.0
const PILOT_RADIUS: float = 18.0
const DAMAGE: float = 28.0
const DURATION: float = 1.25

var age: float = 0.0
var fired: bool = false
var pilot_checked: bool = false
var ring: MeshInstance3D
var ignition: MeshInstance3D

func _ready() -> void:
	ring = Discharge.shock(Discharge.Wave.MINERAL)
	add_child(ring)
	ignition = Discharge.glow(Color("#d38cff"), 9.5, 0.19)
	add_child(ignition)
	_update_visual()

func advance(delta: float, _pilot: Vector3) -> void:
	age += delta
	if not fired and age >= FUSE:
		fired = true
		detonated.emit(self)
	_update_visual()

func _update_visual() -> void:
	var charge := clampf(age / FUSE, 0.0, 1.0)
	var t := clampf((age - FUSE) / DURATION, 0.0, 1.0)
	var radius := (2.0 + 3.0 * charge) if not fired else ROCK_RADIUS * t
	ring.scale = Vector3.ONE * maxf(0.01, radius)
	Discharge.shock_phase(ring, charge - 1.0 if not fired else t)
	ignition.visible = t < 0.46
	var heat := (0.47 + 2.11 * charge * charge) * (0.93 + 0.07 * sin(age * 41.0))
	Discharge.drive(ignition, age, heat * exp(-t * 13.5))

func complete() -> bool:
	return age >= FUSE + DURATION
