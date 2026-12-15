class_name EMPPulse
extends Node3D

const Discharge := preload("res://scripts/discharge_art.gd")
const RANGE: float = 220.0
const DURATION: float = 0.9
var age: float = 0.0
var front: MeshInstance3D

func _ready() -> void:
	front = Discharge.shock(Discharge.Wave.EMP)
	add_child(front)
	advance(0.0)

func advance(delta: float) -> void:
	age += delta
	var progress := clampf(age / DURATION, 0.0, 1.0)
	scale = Vector3.ONE * maxf(0.1, progress * RANGE)
	front.set_instance_shader_parameter(&"elapsed", progress)

func complete() -> bool:
	return age >= DURATION
