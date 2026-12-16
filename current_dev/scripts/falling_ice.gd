class_name FallingIce
extends RangeTarget

signal landed(ice: FallingIce)

const Deposit := preload("res://scripts/field_deposit.gd")
const Warning := preload("res://scripts/fall_warning.gd")
const WARNING_TIME: float = 2.0
const TRIGGER_DISTANCE: float = 140.0
const DROP_HEIGHT: float = 36.0
const GRAVITY: float = 28.0
const RADIUS: float = 2.8
const DAMAGE: float = 14.0
# The perimeter covers the 2.8 m strike and a 0.6 m pilot.
const MARKER_RADIUS := 3.4
var age: float = 0.0
var started: bool = false
var expired: bool = false
var contacted: bool = false
var marker: Warning
var branching := true

func support_model() -> Node3D:
	var side: float = signf(lane.x)
	var model := FleetArt.model("ice_cornice", "ground")
	model.scale.x = side
	var origin: Vector3 = FlightState.rail_point(travel)
	model.position = Vector3(origin.x + lane.x, 0, origin.z)
	return model

func falling_model() -> Node3D:
	return FleetArt.model("ice_calving", "ground")

func _ready() -> void:
	collision_layer = 2
	collision_mask = 0
	guided_lockable = false
	armor = 2
	var origin: Vector3 = FlightState.rail_point(travel)
	position = Vector3(origin.x + lane.x, DROP_HEIGHT, origin.z)
	var block := falling_model()
	add_child(block)
	var collider := CollisionShape3D.new()
	var sphere := SphereShape3D.new()
	sphere.radius = RADIUS
	collider.shape = sphere
	add_child(collider)
	marker = Warning.new(block, MARKER_RADIUS, _warning_kind(), roundi(travel), _floor_at)
	add_child(marker)
	_update_pose()

func _warning_kind() -> int:
	return Deposit.Kind.CALVING

func _floor_at(p: Vector3) -> float:
	var world := Vector3(position.x + p.x, 0, position.z + p.z)
	var sector := "cryo" if _warning_kind() == Deposit.Kind.CALVING else "kharon"
	return GroundArt.surface_height(world, GroundArt.surface_plane(world, sector, branching))

func receive_hit(damage: int = 1) -> bool:
	var removed := super.receive_hit(damage)
	if removed and marker != null:
		marker.hide()
	return removed

func animate(_time: float) -> void:
	pass

func warning() -> bool:
	return started and not destroyed and not expired and age < WARNING_TIME

func advance(delta: float, previous_pilot: Vector3, pilot: Vector3, pilot_radius: float) -> bool:
	assert(delta >= 0)
	if destroyed or expired or delta == 0:
		return false
	var local_from: Vector3 = get_parent_node_3d().to_local(previous_pilot)
	var local_to: Vector3 = get_parent_node_3d().to_local(pilot)
	var active_delta: float = delta
	if not started:
		var trigger: float = -travel + TRIGGER_DISTANCE
		if local_to.z > trigger:
			return false
		started = true
		if local_from.z > trigger:
			var fraction: float = (local_from.z - trigger) / (local_from.z - local_to.z)
			active_delta *= 1.0 - fraction
	var previous_age: float = age
	age += active_delta
	var hit: bool = false
	var steps: int = maxi(1, ceili(delta * 240))
	for i in range(steps):
		var fraction: float = (i + 0.5) / steps
		var at_time: float = previous_age + maxf(0, fraction * delta - (delta - active_delta))
		if at_time < WARNING_TIME:
			continue
		var height: float = DROP_HEIGHT - 0.5 * GRAVITY * pow(at_time - WARNING_TIME, 2)
		if height < RADIUS:
			continue
		var center := Vector3(position.x, height, position.z)
		if not contacted and center.distance_to(local_from.lerp(local_to, fraction)) <= RADIUS + pilot_radius:
			contacted = true
			hit = true
	_update_pose()
	if position.y <= RADIUS:
		expired = true
		collision_layer = 0
		marker.hide()
		landed.emit(self)
		hide()
	return hit

func _update_pose() -> void:
	position.y = maxf(RADIUS, DROP_HEIGHT - 0.5 * GRAVITY * pow(maxf(0, age - WARNING_TIME), 2))
	marker.position.y = -position.y
	marker.visible = started and not expired and not destroyed
	if marker.visible:
		marker.advance(age, position.y, DROP_HEIGHT, GRAVITY)
