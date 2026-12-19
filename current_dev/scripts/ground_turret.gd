class_name GroundTurret
extends RangeTarget

signal missile_requested(origin: Vector3, direction: Vector3)

const Discharge := preload("res://scripts/discharge_art.gd")
const ATTACK_RANGE: float = 360.0
const FIRE_INTERVAL: float = 2.8
const WARNING_TIME: float = 0.9

var head: Node3D
var beacon: Node3D
var cooldown: float = WARNING_TIME
var launches: int = 0
var fire_interval: float = FIRE_INTERVAL
var tracking_jammed: float = 0.0
var sector: String = "ignis"
var mount: Node3D
var mooring: Vector3
var boat_collider: CollisionShape3D

const SOCKET := Vector3(0, 1.298, 0)
const FREEBOARD := 1.72

func _ready() -> void:
	transform = FlightState.rail_frame(travel)
	position = (FrontierArt.floor_point(lane.x, travel, sector) if FrontierArt.is_frontier(sector) else XyloArt.floor_point(lane.x, travel) if sector == "xylo" else VesperaArt.floor_point(lane.x, travel) if sector == "vespera" else VectorArt.ground_point(lane.x, travel)) + Vector3.UP * 1.1
	collision_mask = 0
	mount = FrontierArt.turret_base(sector) if FrontierArt.is_frontier(sector) else XyloArt.spitter_base() if sector == "xylo" else VesperaArt.turret_base() if sector == "vespera" else CryoArt.tank_base() if sector == "cryo" else VectorArt.turret_base()
	add_child(mount)
	head = XyloArt.spitter_head() if sector == "xylo" else VectorArt.turret_head()
	head.position.y = 2.0
	add_child(head)
	beacon = Discharge.paired_ports(sector == "xylo")
	head.add_child(beacon)
	var collider := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(7.0, 4.2, 8.0 if sector == "cryo" else 7.0)
	collider.position.y = 1.0
	if sector == "thalassa":
		boat_collider = collider
		shape.size = Vector3(6.7, 5.1, 10.8)
	collider.shape = shape
	add_child(collider)
	reset()

func seat_mount(branching: bool) -> void:
	# The side route applies its transform after _ready. Sample the final
	# course position, including the triangle split of the active mesh tier.
	var half_span := Vector2(2.47, 2.4) if sector == "cryo" else Vector2(2.0, 2.0)
	if sector == "thalassa":
		mooring = position
		ride_swell(0.0)
		StageArt.contacts(mount, PackedVector3Array([Vector3(0, -FREEBOARD, 0)]), Vector2(3.64, 6.2), 0.52)
		return
	var plane := GroundArt.surface_plane(position, sector, branching)
	var corners := PackedVector3Array()
	if sector in ["ignis", "cryo", "kharon"]:
		var normal := plane.normal
		for x: float in [-half_span.x, half_span.x]:
			for z: float in [-half_span.y, half_span.y]:
				var foot := Vector3(x, -1.1, z)
				corners.append(foot)
				normal += GroundArt.surface_plane(transform * foot, sector, branching).normal
		# Tilt the chassis around the rounded bearing, leaving the head free
		# to traverse. Its socket center stays at the same local height.
		mount.basis = Basis(Quaternion(Vector3.UP, basis.inverse() * normal.normalized()))
		mount.position = SOCKET - mount.basis * SOCKET
		head.basis = mount.basis
		var support := INF
		for foot: Vector3 in corners:
			var offset := basis * (mount.transform * foot)
			var p := position + offset
			var height := GroundArt.surface_height(p, GroundArt.surface_plane(p, sector, branching))
			support = minf(support, height - offset.y)
		position.y = support
	# Project the load-bearing points separately so a bend in a slope never
	# leaves the outboard feet unshaded. Batch the whole footprint together.
	corners.append(Vector3(0, -1.1, 0))
	var shadows := StageArt.contacts(self, corners, Vector2.ONE, 0.65)
	for i in corners.size():
		var point := transform * (mount.transform * corners[i])
		plane = GroundArt.surface_plane(point, sector, branching)
		point.y = GroundArt.surface_height(point, plane)
		var radii := Vector2(1.47, 2.56) if sector == "cryo" else Vector2(1.84, 1.84)
		if i == corners.size() - 1:
			radii = Vector2(4.84, 5.16)
		var face := StageArt.contact_frame(transform.affine_inverse() * point, basis.inverse() * plane.normal, radii)
		shadows.multimesh.set_instance_transform(i, face)

func ride_swell(seconds: float, wake: BossEncounter.TempestWake = null) -> void:
	if sector != "thalassa" or destroyed:
		return
	var surface := FrontierArt.sea_frame(mooring, seconds)
	if wake != null:
		surface = wake.disturb(surface, seconds)
	# Stabilize the swivel above the moving deck. The hull collider rolls with the boat.
	mount.basis = Basis(Quaternion(Vector3.UP, basis.inverse() * surface.basis.y))
	mount.position = SOCKET - mount.basis * SOCKET
	boat_collider.transform = mount.transform.translated_local(Vector3(0, 0.48, 0.18))
	position = surface.origin + surface.basis.y * (FREEBOARD + SOCKET.y) - basis * SOCKET

func animate(_time: float) -> void:
	pass

func aim_point() -> Vector3:
	return head.global_position

func reset() -> void:
	clear_impact_marks()
	destroyed = false
	armor = ceili(4 * health_scale)
	collision_layer = 3
	cooldown = WARNING_TIME + phase
	launches = 0
	tracking_jammed = 0.0
	show()
	if beacon != null:
		beacon.hide()

func advance(delta: float, pilot: Vector3, pilot_velocity: Vector3 = Vector3.ZERO) -> void:
	if destroyed:
		return
	if tracking_jammed > 0.0:
		var blocked: float = minf(delta, tracking_jammed)
		tracking_jammed -= blocked
		delta -= blocked
		beacon.hide()
		if delta <= 0.0:
			return
	var ahead: float = to_local(pilot).z
	var in_range: bool = ahead > 50.0 and global_position.distance_to(pilot) <= ATTACK_RANGE
	if not in_range:
		beacon.hide()
		return
	var aim: Vector3 = EnemyMissile.aim_direction(head.global_position, pilot, pilot_velocity)
	# Roll around the sight line with the bearing. Keeping the head level
	# on a steep canyon wall would sweep its shoulder into the uphill track.
	head.look_at(head.global_position + aim * 100.0, mount.global_basis.y)
	cooldown -= delta
	beacon.visible = cooldown > 0.0 and cooldown <= WARNING_TIME
	if beacon.visible:
		Discharge.charge(beacon, 1.0 - cooldown / WARNING_TIME)
	if cooldown <= 0.0:
		var side: float = -1.0 if launches % 2 == 0 else 1.0
		var origin: Vector3 = head.to_global(Vector3(side * 0.95, 0, -4.6))
		missile_requested.emit(origin, EnemyMissile.aim_direction(origin, pilot, pilot_velocity))
		launches += 1
		cooldown += fire_interval

func jam_tracking(duration: float) -> void:
	tracking_jammed = maxf(tracking_jammed, duration)
	cooldown = maxf(cooldown, WARNING_TIME)
	beacon.hide()
