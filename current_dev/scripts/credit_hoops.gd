extends Node3D

const Recovery := preload("res://scripts/recovery_art.gd")
const RADIUS := 4.8
const RIM := 0.34
var rng := RandomNumberGenerator.new()
var cooldown := 0.0
var hoop: Node3D
var symbol: Label3D
var value := 0
var age := 0.0
var pending_fork: GroundRoute
var hazard_pose: Transform3D

func clear() -> void:
	cooldown = 0
	_remove_hoop()

func _remove_hoop() -> void:
	pending_fork = null
	if hoop != null:
		hoop.hide()
		hoop.queue_free()
		hoop = null

static func prize(roll: int) -> int:
	if roll < 60: return 100
	if roll < 83: return 200
	if roll < 94: return 350
	if roll < 99: return 500
	return 1000

static func crossed(previous: Vector3, current: Vector3, clearance: float) -> bool:
	if (previous.z > 0) == (current.z > 0) or is_equal_approx(previous.z, current.z):
		return false
	var point := previous.lerp(current, previous.z / (previous.z - current.z))
	return Vector2(point.x, point.y).length() <= RADIUS - clearance

func drop_from_hit(at: Vector3, heading: Basis, director: FlightDirector = null, flight: FlightState = null, sector: String = "") -> void:
	if hoop != null or cooldown > 0:
		return
	if director == null:
		_spawn(Transform3D(heading.orthonormalized(), at))
	else:
		# A surface hit can be underground, behind the ship or beyond the boss
		# handoff. Place the opening in the flight frame where it will be crossed.
		var hit := director.ground_course.affine_inverse() * at
		var first := flight.distance + flight.speed * 0.5
		var last := FlightState.GROUND_DISTANCE - 1.0
		if first > last:
			return
		var distance := clampf(-hit.z, first, last)
		var route := director.ground_route
		var hazard := route != null and route.selected
		var frame := GroundRoute.frame(distance) if hazard else FlightState.rail_frame(distance)
		var offset := frame.affine_inverse() * hit
		var pose := surface_pose(frame, offset, sector)
		_spawn(director.ground_course * pose)
		if route != null and not route.locked and distance > GroundRoute.FORK:
			# A long shot can score before the pilot has chosen a lane.
			pending_fork = route
			hazard_pose = director.ground_course * surface_pose(GroundRoute.frame(distance), offset, sector)
	cooldown = rng.randf_range(10, 18)

static func surface_pose(frame: Transform3D, offset: Vector3, sector: String) -> Transform3D:
	# Keep the hoop between the roadside batteries, with steering room above
	# and below. The canyon shoulders can rise into this band on either route.
	var lift := FlightState.CORRIDOR.y - 1.5
	offset = Vector3(clampf(offset.x, -18, 18), clampf(offset.y, -lift, lift), 0)
	if sector in ["ignis", "cryo"]:
		var clearance := VectorArt.canyon_clearance(frame * offset, true, sector == "cryo", RADIUS + RIM)
		offset.y = minf(lift, offset.y - minf(0, clearance))
	return frame.translated_local(offset)

func advance(delta: float, previous: Vector3, current: Vector3, campaign: CampaignState, flight: FlightState) -> int:
	if not campaign.phase in ["ground", "orbit", "asteroids"] or flight.hull <= 0:
		return 0
	cooldown = maxf(0, cooldown - delta)
	if hoop != null:
		if pending_fork != null and pending_fork.locked:
			if pending_fork.selected:
				hoop.global_transform = hazard_pose
			pending_fork = null
		age += delta
		# Keep the opening clear, even on a close pass through the ring.
		var distance := absf(hoop.to_local(current).z)
		symbol.visible = distance >= 8.0 and distance <= 230.0
		symbol.pixel_size = minf(0.064, distance * 0.00048)
		symbol.position.y = RADIUS + RIM + maxf(0.82, 41.0 * symbol.pixel_size)
		if crossed(hoop.to_local(previous), hoop.to_local(current), flight.collision_radius):
			_remove_hoop()
			if campaign.voyage.enabled:
				campaign.combat_score += value
			else:
				campaign.reward(value)
			return value
		if age > 15:
			_remove_hoop()
	return 0

func _spawn(pose: Transform3D) -> void:
	spawn_fixed(pose, prize(rng.randi_range(0, 99)))

func spawn_fixed(pose: Transform3D, amount: int, score_only := false) -> void:
	_remove_hoop()
	age = 0
	value = amount
	hoop = Node3D.new()
	add_child(hoop)
	hoop.global_transform = pose
	hoop.add_child(Recovery.hoop(RADIUS, RIM, amount >= 500))
	var accent := Color("#ffd08c") if amount >= 500 else Color("#cbffea")
	symbol = Label3D.new()
	symbol.layers = preload("res://scripts/flight_tags.gd").TEXT_MASK
	symbol.text = ("%d PTS" if score_only else "%d CR") % amount
	symbol.font_size = 54
	symbol.outline_size = 10
	symbol.pixel_size = 0.042
	symbol.position.y = RADIUS + 1.28
	symbol.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	symbol.modulate = accent
	hoop.add_child(symbol)
