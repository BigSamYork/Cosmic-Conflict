extends Camera3D
## The cockpit camera remains the simulation pose. This camera only changes
## the view, including the projection used by sights and world markers.

const WALL_MASK := 1 | FleetArt.PILOT_LAYER
const WEAPON_MASK := 7
var _hull: Node3D
var _engines: Node3D
var _scale := 1.0
var _width := 1.0
var _center := Vector3.ZERO
var _boom := 1.0
var _clearance := PhysicsRayQueryParameters3D.new()
var _sight := PhysicsRayQueryParameters3D.new()

func _init() -> void:
	name = "ChaseCamera"
	near = 0.08
	fov = 68.0
	_clearance.collision_mask = WALL_MASK
	_clearance.hit_from_inside = true
	_sight.collision_mask = WEAPON_MASK
	_sight.collide_with_areas = true

func _fit_hull(ship: Node3D) -> void:
	_hull = ship
	var id: String = ship.get_meta("player_hull")
	var bounds: AABB = ship.get_child(0).get_aabb()
	_center = bounds.get_center()
	# The hangar uses full-size models. Scale to the flight collision envelope
	# while preserving each hull's actual proportions and fitted gun mounts.
	_width = float(CampaignState.SHIPS[id].radius) * 2.75
	_scale = _width / maxf(bounds.size.x, bounds.size.z * 0.8)
	var nozzles: Array[Vector3] = []
	nozzles.assign(FleetArt.engine_ports(id))
	_engines = StationHangar.create_mach_plume_cluster(nozzles, Vector3.BACK, bounds.size.z * 0.48, FleetArt.engine_radii(id)[0] * 1.84)
	ship.add_child(_engines)
	_boom = 1.0

func follow(pilot: Camera3D, ship: Node3D, flight: FlightState, clock_offset := 0.0) -> void:
	if not is_instance_valid(_hull) or _hull != ship:
		_fit_hull(ship)
	cull_mask = pilot.cull_mask
	far = pilot.far + 8.0
	# An independent up vector lets the actual wings bank and roll in frame.
	var forward := -pilot.global_basis.z
	var level := Basis.looking_at(forward, Vector3.UP) if absf(forward.y) < 0.998 else pilot.global_basis
	var center := pilot.global_position
	var offset := level * Vector3(0, 0.64, 1.95) * _width
	if Engine.is_in_physics_frame():
		_clearance.from = center
		_clearance.to = center + offset
		var obstruction := get_world_3d().direct_space_state.intersect_ray(_clearance)
		var limit := 1.0
		if not obstruction.is_empty():
			limit = maxf(0, center.distance_to(obstruction.position) - 0.18) / offset.length()
		# Retract immediately at canyon walls. Ease out after the obstruction.
		_boom = minf(limit, _boom + get_physics_process_delta_time() * 3.0)
	else:
		_boom = 1.0
	var tilt := deg_to_rad(-2.3) * _boom
	global_transform = Transform3D(level * Basis(Vector3.RIGHT, tilt), center + offset * _boom)
	var attitude := pilot.global_basis
	attitude = attitude * Basis(Vector3.RIGHT, clampf(flight.offset_velocity.y * 0.002, -0.11, 0.11))
	attitude = attitude * Basis(Vector3.FORWARD, clampf(flight.offset_velocity.x * 0.002, -0.18, 0.18))
	var shell := attitude.scaled(Vector3.ONE * _scale)
	ship.global_transform = Transform3D(shell, center - shell * _center)
	ship.visible = _boom > 0.67
	var thrust := clampf(0.75 * flight.speed / flight.cruise_speed, 0, 1.2)
	StationHangar.set_exhaust(_engines, thrust, flight.elapsed + clock_offset)

func sight_direction(pilot: Camera3D, origin: Vector3, cursor: Vector2, reach: float) -> Vector3:
	# First identify what the player sees at the reticle. Fire from the
	# physical ship toward that point, so nearby cover still stops the shot.
	var direction := project_ray_normal(cursor)
	var forward := -pilot.global_basis.z
	var depth := (origin - global_position).dot(forward) + 0.1
	_sight.from = global_position + direction * (depth / maxf(0.01, direction.dot(forward)))
	_sight.to = _sight.from + direction * reach
	var hit := get_world_3d().direct_space_state.intersect_ray(_sight)
	return origin.direction_to(hit.get("position", _sight.to))

func muzzle_origins() -> PackedVector3Array:
	var points := PackedVector3Array()
	for mount: Node3D in _hull.get_node("PrimaryGuns").get_children():
		var part := mount.get_child(0) as MeshInstance3D
		var bounds := part.get_aabb()
		points.append(part.to_global(Vector3(0, 0, bounds.position.z)))
	return points
