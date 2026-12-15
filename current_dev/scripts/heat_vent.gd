class_name HeatVent
extends Node3D

const Deposit := preload("res://scripts/field_deposit.gd")
const CYCLE: float = 6.0
const WARNING: float = 1.5
const ERUPTION: float = 2.0
const RADIUS: float = 5.0
const HEIGHT: float = 19.0
const HEAT_PER_SECOND: float = 85.0

var age: float = 0.0
var phase: float = 0.0
var plume: Node3D
var warning_ring: MeshInstance3D
var volcano: VolcanoEruption
var cone_body: StaticBody3D
var terrain_mounted: bool = false

func _ready() -> void:
	rotation.y = phase * 0.9
	warning_ring = Deposit.footprint(RADIUS, _ground_height, Deposit.Kind.HEAT, phase)
	add_child(warning_ring)
	volcano = VolcanoEruption.new()
	volcano.terrain_height = _ground_height
	add_child(volcano)
	plume = volcano.jet
	cone_body = StaticBody3D.new()
	cone_body.collision_layer = 1
	cone_body.collision_mask = 0
	var collider := CollisionShape3D.new()
	var shape := ConvexPolygonShape3D.new()
	# The shoulders are now part of the same continuous surface.
	shape.points = volcano.collision_points()
	collider.shape = shape
	cone_body.add_child(collider)
	add_child(cone_body)
	_update_visual()

func erupting(at: float) -> bool:
	var cycle: float = fposmod(at + phase, CYCLE)
	return cycle >= WARNING and cycle < WARNING + ERUPTION

func warning() -> bool:
	return fposmod(age + phase, CYCLE) < WARNING

func advance(delta: float, previous_pilot: Vector3, pilot: Vector3) -> float:
	var before: float = age
	age += delta
	_update_visual()
	if delta <= 0.0:
		return 0.0
	var from: Vector3 = to_local(previous_pilot)
	var to: Vector3 = to_local(pilot)
	if minf(from.z, to.z) > RADIUS or maxf(from.z, to.z) < -RADIUS:
		return 0.0
	var samples: int = maxi(1, ceili(delta * 240.0))
	var exposure: float = 0.0
	for i in range(samples):
		var fraction: float = (i + 0.5) / samples
		var location: Vector3 = from.lerp(to, fraction)
		if location.y >= 0 and location.y <= HEIGHT and Vector2(location.x, location.z).length() <= RADIUS and erupting(before + fraction * delta):
			exposure += delta / samples
	return exposure * HEAT_PER_SECOND

func _update_visual() -> void:
	var cycle: float = fposmod(age + phase, CYCLE)
	var cooling: float = clampf((cycle - WARNING - ERUPTION) / (CYCLE - WARNING - ERUPTION), 0, 1)
	volcano.update_visual(age + phase, cycle - WARNING, erupting(age), cooling, HEIGHT)
	warning_ring.visible = cycle < WARNING + ERUPTION
	if warning_ring.visible:
		var flicker := 0.088 * sin(age * 8.6) + 0.041 * sin(age * 17.1)
		Deposit.illuminate(warning_ring, 1.02 + flicker + 0.08 * smoothstep(0.0, WARNING, cycle))

func _ground_height(point: Vector3) -> float:
	if not terrain_mounted:
		return 0.0
	var location := transform * point
	var surface := GroundArt.surface_plane(location, "ignis", true)
	return GroundArt.surface_height(location, surface) - position.y
