extends StaticBody3D

## Civilian hulls block player fire, but are never offered to guided locks.
const Service := preload("res://scripts/service_art.gd")
const Tags := preload("res://scripts/flight_tags.gd")
const ROLES := {"ignis":"foundry", "cryo":"ward", "xylo":"clinic", "thalassa":"tow", "station":"foundry"}
const NAMES := {"xylo":"CLINIC BOAT", "thalassa":"AEGIS-4 / MAINTENANCE TOW",
	"ignis":"FOUNDRY TUG", "cryo":"WARD TRANSPORT", "station":"STATION TENDER"}
var boat: Node3D
var section: Node3D
var section_bounds := AABB()
var label: Label3D
var clinic_lamp: Node3D
var cable: Node3D
var outside := 0.0
var sector := ""
var callsign := ""
const FORMATION := Vector3(-20, 4, -69)
const ORBIT_SECTORS := ["ignis", "cryo", "thalassa"]
const ESCORT_OFFSET := Vector2(-1.8, 0.5)
const ESCORT_RADIUS := 1.1
const ESCORT_DURATION := 2.0
const HULL := 12
const STATION_HULL := 100
const GUARD_PORT := Vector3(2.169, 0.65, -1.88)
const DEFENSE_RANGE := 108.0
var wing_light: Marker3D
var formation_time := 0.0
var escorted := false
var damage := 0
var max_damage := HULL
var destroyed := false
var age := 0.0
var guard_cooldown := 1.0
var defense_lamp: Node3D
var engines: Node3D

func configure(destination: String) -> void:
	sector = destination
	max_damage = STATION_HULL if sector == "station" else HULL
	collision_layer = 2
	collision_mask = 0
	boat = FleetArt.model("traffic")
	Service.attach(boat, ROLES[sector])
	add_child(boat)
	_add_hull(boat)
	if sector == "station":
		engines = StationHangar.engine_streams("traffic", 5.5)
		boat.add_child(engines)
	defense_lamp = Service.beacon(GUARD_PORT, Vector3(0.84, 0.38, -0.35), 0.31)
	boat.add_child(defense_lamp)
	if sector == "xylo":
		clinic_lamp = Service.beacon(Service.CLINIC_PORT, Vector3(0.47, 0.023, 0.88), 0.273)
		boat.add_child(clinic_lamp)
		clinic_lamp.hide()
	if sector == "thalassa":
		section = FleetArt.model("traffic")
		section.get_child(0).set_instance_shader_parameter(&"parked", true)
		Service.attach(section, "trailer")
		section.scale *= 1.5
		section.position = Vector3(0, -1.5, 23)
		add_child(section)
		section_bounds = _add_hull(section)
		# Both endpoints are defined on their own fittings. Transform the
		# trailer's connection through its actual scale and vertical offset.
		cable = Service.tow_line(boat.transform * Service.WINCH, section.transform * Service.HITCH)
		add_child(cable)
	if callsign.is_empty():
		callsign = NAMES[sector]
	label = Tags.make(callsign)
	add_child(label)

func _add_hull(transport: Node3D) -> AABB:
	# Give the occupied deck its own volume. Shots through the empty space
	# between the module and the fuselage should miss both.
	var combined := AABB()
	for part: MeshInstance3D in transport.find_children("*", "MeshInstance3D", true, false):
		var bounds: AABB = (global_transform.affine_inverse() * part.global_transform) * part.get_aabb()
		var contact := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = bounds.size
		contact.position = bounds.get_center()
		contact.shape = box
		add_child(contact)
		combined = combined.merge(bounds) if combined.has_volume() else bounds
	return combined

func tow_screen_bounds(view: Camera3D) -> Rect2:
	var rect := Rect2(view.unproject_position(section.global_position), Vector2.ZERO)
	for i in 8:
		rect = rect.expand(view.unproject_position(to_global(section_bounds.get_endpoint(i))))
	return rect

func apply_damage(amount: int) -> void:
	damage = clampi(damage + amount, 0, max_damage)
	destroyed = damage == max_damage
	if destroyed:
		collision_layer = 0
		if wing_light != null:
			wing_light.hide()
		hide()
	elif damage > 0:
		label.modulate = Tags.AMBER

func intercept(missiles: Array[EnemyMissile]) -> EnemyMissile:
	if destroyed or guard_cooldown > 0.0:
		return null
	var origin := to_global(GUARD_PORT)
	var closest: EnemyMissile
	var limit := DEFENSE_RANGE
	for missile in missiles:
		if not missile.active or missile.diverted:
			continue
		var distance := origin.distance_to(missile.global_position)
		if distance >= limit:
			continue
		var obstruction := PhysicsRayQueryParameters3D.create(origin, missile.global_position, 1)
		if not get_world_3d().direct_space_state.intersect_ray(obstruction).is_empty():
			continue
		limit = distance
		closest = missile
	if closest != null:
		closest.receive_hit()
		guard_cooldown = 6.5 + 6.0 * damage / max_damage
	return closest

func join_formation(finish: Transform3D, remaining: float) -> void:
	# Follow a quarter circle into the escort lane. Radius is set by the
	# turn duration and cruise speed so the tangent and velocity match
	# the first frame of the active pursuit.
	var rate := PI * 0.5 / FlightDirector.BOSS_TURN_DURATION
	var angle := clampf(remaining * rate, 0.0, PI * 0.5)
	var radius := FlightState.SPEED / rate
	var offset := Vector3(1.0 - cos(angle), 0.0, sin(angle)) * radius
	global_transform = finish.translated_local(FORMATION + offset).rotated_local(Vector3.UP, angle)
	_identifier()

# Follow the pilot's actual progress down the runway. Cross outside the
# station rim, accelerate down the channel, then ease into the guard slot.
# The last pose, engine phase and lamp match advance(0) exactly.
func rendezvous(pilot: Transform3D, distance: float, time: float, reduced: bool) -> void:
	var accelerate := clampf((distance - 200.0) / 100.0, 0, 1)
	var merge := clampf((distance - 300.0) / 150.0, 0, 1)
	var offset := FORMATION
	var heading := Vector3.FORWARD
	if distance < 300.0:
		offset.x = 10.0 + 0.6 * (300.0 - distance)
		offset.z = distance - 286.0 - 50.0 * accelerate * accelerate
		heading = Vector3(-0.6, 0, -accelerate)
	else:
		var start := Vector3(10, FORMATION.y, -36)
		var handle := Vector3(FORMATION.x, FORMATION.y, -36)
		offset = start.bezier_interpolate(handle, FORMATION, FORMATION, merge)
		heading += start.bezier_derivative(handle, FORMATION, FORMATION, merge) / 150.0
	var roll := -sin((accelerate + merge) * PI * 0.5) * (0.06 if reduced else 0.29)
	global_transform = pilot * Transform3D(Basis.looking_at(heading) * Basis(Vector3.FORWARD, roll), offset)
	StationHangar.set_exhaust(engines, 0.65 + 0.52 * sin(merge * PI), time)
	Service.pulse(defense_lamp, time, 0.3)
	if distance < 140:
		label.hide()
	else:
		_identifier()

func break_away(pilot: Transform3D, start: Transform3D, time: float, reduced: bool) -> void:
	# Keep station through the start of the bank, then split off to port
	# beyond the outer ring before the pilot enters the docking corridor.
	var peel := clampf((time - 1.55) / 2.8, 0, 1)
	var leave := Vector3(-365, 116, -90)
	var attitude := start.basis.slerp(Basis.looking_at(Vector3.FORWARD * 410.0 + leave), peel)
	var roll := sin(peel * PI) * (0.08 if reduced else 0.48)
	global_transform = pilot * Transform3D(attitude * Basis(Vector3.FORWARD, roll), start.origin + leave * peel * peel)
	StationHangar.set_exhaust(engines, 0.65 + 0.56 * peel, age + time)
	Service.pulse(defense_lamp, age + time, 0.3)
	_identifier()

func advance(delta: float, pilot: Transform3D, detour: bool) -> void:
	if destroyed:
		return
	age += delta
	if engines != null:
		StationHangar.set_exhaust(engines, 0.65, age)
	guard_cooldown = maxf(0, guard_cooldown - delta)
	Service.pulse(defense_lamp, age, 0.3 if guard_cooldown > 0 else 1.1 + 0.55 * sin(age * 6))
	outside = move_toward(outside, 1 if detour else 0, delta * 0.35)
	var weave := Vector3(sin(age * 0.62) * 5.3, sin(age * 0.91) * 2.2, sin(age * 0.44) * 7.5)
	var station := FORMATION + Vector3(-26, 8, 0) * outside
	var blend := smoothstep(0, 1.5, age)
	# Climb clear of the cruiser's port battery after the intercept turn.
	# The low tow otherwise masks an entire bank of required boss modules.
	if sector in ORBIT_SECTORS:
		station += Vector3(-6, 10, 0) * blend
	global_transform = pilot.translated_local(station + weave * blend)
	rotate_object_local(Vector3.FORWARD, -0.13 * blend * sin(age * 0.62))
	label.text = "CLINIC BOAT / OUTSIDE PASSAGE" if detour and sector == "xylo" else callsign
	if damage > 0:
		label.text += " / %d%%" % roundi(100.0 * (max_damage - damage) / max_damage)
	_identifier()

func _identifier() -> void:
	var camera := get_viewport().get_camera_3d()
	var occupied := Rect2()
	if wing_light != null and wing_light.visible:
		occupied = Tags.guide(camera, wing_light.global_position, ESCORT_RADIUS)
	if section != null and camera != null:
		# The trailer is 23 metres closer and magnifies faster than the
		# winch. Project its outer deck corners so the caption clears both.
		for x: float in [-2.46, 2.46]:
			for z: float in [-2.23, 2.23]:
				var corner := section.to_global(Vector3(x, 2.53, z))
				if camera.is_position_behind(corner):
					continue
				var point := camera.unproject_position(corner)
				var edge := Rect2(point - Vector2(2, 4), Vector2(4, 96))
				occupied = occupied.merge(edge) if occupied.has_area() else edge
	Tags.place(label, Vector3.UP * (3.56 if section != null else 2.67), 69.0, occupied, section == null)

# Guide alongside the clinic without requiring the pilot to fly into the
# outer swarm. The light marks a safe offset from the moving flight path.
func escort(delta: float, frame: Transform3D, flight: FlightState, clear_view: bool) -> bool:
	if sector != "xylo" or escorted or destroyed:
		return false
	if not clear_view or flight.elapsed < 20.0 or flight.remaining_seconds() < ESCORT_DURATION - formation_time:
		if wing_light != null:
			wing_light.hide()
		clinic_lamp.hide()
		_identifier()
		formation_time = 0
		return false
	if wing_light == null:
		wing_light = Marker3D.new()
		add_child(wing_light)
	wing_light.show()
	clinic_lamp.show()
	var signal_age := flight.elapsed
	var flash := pow(0.5 + 0.5 * sin(signal_age * 4.71), 2.0)
	Service.pulse(clinic_lamp, signal_age, 0.69 + 1.21 * flash)
	wing_light.global_transform = frame.translated_local(Vector3(ESCORT_OFFSET.x, ESCORT_OFFSET.y, -12))
	_identifier()
	if flight.offset.distance_to(ESCORT_OFFSET) > ESCORT_RADIUS:
		formation_time = 0
		return false
	formation_time += delta
	if formation_time < ESCORT_DURATION - 0.00001:
		return false
	escorted = true
	wing_light.hide()
	clinic_lamp.hide()
	_identifier()
	return true
