extends Node3D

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
		var last := flight.duration * flight.speed - 1.0
		if first > last:
			return
		var distance := clampf(-hit.z, first, last)
		var route := director.ground_route
		var hazard := route != null and route.selected
		var frame := GroundRoute.frame(distance) if hazard else FlightState.rail_frame(distance)
		var offset := frame.affine_inverse() * hit
		var pose := _surface_pose(frame, offset, sector)
		_spawn(director.ground_course * pose)
		if route != null and not route.locked and distance > GroundRoute.FORK:
			# A long shot can score before the pilot has chosen a lane.
			pending_fork = route
			hazard_pose = director.ground_course * _surface_pose(GroundRoute.frame(distance), offset, sector)
	cooldown = rng.randf_range(10, 18)

static func _surface_pose(frame: Transform3D, offset: Vector3, sector: String) -> Transform3D:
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
		symbol.visible = distance >= 6
		symbol.pixel_size = minf(0.042, distance * 0.0007)
		if crossed(hoop.to_local(previous), hoop.to_local(current), flight.collision_radius):
			_remove_hoop()
			campaign.reward(value)
			return value
		if age > 15:
			_remove_hoop()
	return 0

func _spawn(pose: Transform3D) -> void:
	spawn_fixed(pose, prize(rng.randi_range(0, 99)))

func spawn_fixed(pose: Transform3D, amount: int) -> void:
	_remove_hoop()
	age = 0
	value = amount
	hoop = Node3D.new()
	add_child(hoop)
	hoop.global_transform = pose
	var ring := MeshInstance3D.new()
	var torus := TorusMesh.new()
	torus.inner_radius = RADIUS
	torus.outer_radius = RADIUS + RIM
	ring.mesh = torus
	ring.rotation.x = PI / 2
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.albedo_color = Color("#4af7a0")
	ring.material_override = material
	hoop.add_child(ring)
	# Four inset pointers distinguish credit hoops from service lights.
	var tabs := GeometryBatch.new()
	var accent := VectorArt.AMBER if amount >= 500 else Color("#cbffea")
	for i in 4:
		var axis := Vector3.RIGHT.rotated(Vector3.BACK, i * PI / 2)
		var tangent := axis.cross(Vector3.BACK)
		var outer := axis * (RADIUS + RIM) + Vector3.BACK * RIM
		var tip := outer - axis * 0.85
		var vertices := PackedVector3Array([outer - tangent * 0.57, tip, outer + tangent * 0.57, outer - axis * 0.33])
		tabs.surface(vertices, PackedInt32Array([0, 1, 3, 1, 2, 3]), accent)
		tabs.outline(vertices, Color("#083228"))
	hoop.add_child(tabs.build())
	symbol = Label3D.new()
	symbol.text = "%d CR" % amount
	symbol.font_size = 52
	symbol.outline_size = 12
	symbol.pixel_size = 0.042
	symbol.position.y = RADIUS + 2
	symbol.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	symbol.modulate = accent
	hoop.add_child(symbol)
