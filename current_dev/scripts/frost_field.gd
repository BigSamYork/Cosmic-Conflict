class_name FrostField
extends Node3D

const Deposit := preload("res://scripts/field_deposit.gd")
const Bed := preload("res://scripts/vent_bed.gd")
const CYCLE: float = 7.0
const WARNING: float = 1.5
const ACTIVE: float = 2.0
const RADIUS: float = 5.0
const HEIGHT: float = 15.0
const DAMAGE: float = 12.0
var age: float = 0.0
var phase: float = 0.0
var struck_cycle: int = -1
var plume: Node3D
var ring: Node3D
var terrain_mounted := false
var contact_height: float = HEIGHT

func _ready() -> void:
	_install(Deposit.Kind.FROST, CryoArt.frost_plume())

func _install(kind: int, source: Node3D) -> void:
	rotation.y = phase * 1.21
	add_child(Bed.formation(kind, RADIUS, phase, _floor_at))
	ring = Deposit.footprint(RADIUS, _floor_at, kind, phase)
	add_child(ring)
	plume = source
	plume.position.y = _floor_at(Vector3.ZERO)
	plume.scale.y = maxf(1.0, contact_height - plume.position.y)
	add_child(plume)
	_update_visual()

func _floor_at(local: Vector3) -> float:
	if not terrain_mounted:
		return 0.0
	var world := transform * local
	return GroundArt.surface_height(world, GroundArt.surface_plane(world, "cryo", true)) - position.y

func active(at: float) -> bool:
	var cycle: float = fposmod(at + phase, CYCLE)
	return cycle >= WARNING and cycle < WARNING + ACTIVE

func warning() -> bool:
	return fposmod(age + phase, CYCLE) < WARNING

func advance(delta: float, previous_pilot: Vector3, pilot: Vector3) -> bool:
	assert(delta >= 0)
	var before: float = age
	age += delta
	_update_visual()
	if delta == 0:
		return false
	var from: Vector3 = to_local(previous_pilot)
	var to: Vector3 = to_local(pilot)
	if minf(from.z, to.z) > RADIUS or maxf(from.z, to.z) < -RADIUS:
		return false
	var samples: int = maxi(1, ceili(delta * 240))
	for i in range(samples):
		var fraction: float = (i + 0.5) / samples
		var time: float = before + fraction * delta
		var cycle: int = floori((time + phase) / CYCLE)
		var at: Vector3 = from.lerp(to, fraction)
		if cycle != struck_cycle and active(time) and at.y >= 0 and at.y <= contact_height and Vector2(at.x, at.z).length() <= RADIUS:
			struck_cycle = cycle
			return true
	return false

func _update_visual() -> void:
	plume.visible = active(age)
	if plume.visible:
		plume.advance(age + phase)
	if warning() or plume.visible:
		var cycle := fposmod(age + phase, CYCLE)
		var pulse := 0.091 * sin(cycle * 10.6) + 0.046 * sin(cycle * 16.1)
		Deposit.illuminate(ring as MeshInstance3D, 1.02 + pulse + 0.084 * smoothstep(0.0, WARNING, cycle))
	else:
		Deposit.illuminate(ring as MeshInstance3D, 0.0)
