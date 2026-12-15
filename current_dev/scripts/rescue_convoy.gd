extends Node3D

## Render-only civilians: they are never offered to weapon locks or combat AI.
const Service := preload("res://scripts/service_art.gd")
const Tags := preload("res://scripts/flight_tags.gd")
const ROLES := {"ignis":"foundry", "cryo":"ward", "xylo":"clinic", "thalassa":"tow"}
const NAMES := {"xylo":"CLINIC BOAT", "thalassa":"AEGIS-4 / MAINTENANCE TOW",
	"ignis":"FOUNDRY TUG", "cryo":"WARD TRANSPORT"}
var boat: Node3D
var section: Node3D
var label: Label3D
var clinic_lamp: Node3D
var cable: Node3D
var outside := 0.0
var sector := ""
const FORMATION := Vector3(-20, 4, -69)
const ORBIT_SECTORS := ["ignis", "cryo", "thalassa"]
const ESCORT_OFFSET := Vector2(-1.8, 0.5)
const ESCORT_RADIUS := 1.1
const ESCORT_DURATION := 2.0
var wing_light: Marker3D
var formation_time := 0.0
var escorted := false

func configure(destination: String) -> void:
	sector = destination
	boat = FleetArt.model("traffic")
	Service.attach(boat, ROLES[sector])
	add_child(boat)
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
		# Both endpoints are defined on their own fittings. Transform the
		# trailer's connection through its actual scale and vertical offset.
		cable = Service.tow_line(boat.transform * Service.WINCH, section.transform * Service.HITCH)
		add_child(cable)
	label = Tags.make(NAMES[sector])
	add_child(label)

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

func advance(delta: float, pilot: Transform3D, detour: bool) -> void:
	outside = move_toward(outside, 1 if detour else 0, delta * 0.35)
	global_transform = pilot.translated_local(FORMATION + Vector3(-26, 8, 0) * outside)
	label.text = "CLINIC BOAT / OUTSIDE PASSAGE" if detour and sector == "xylo" else NAMES[sector]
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
	if sector != "xylo" or escorted:
		return false
	if not clear_view or flight.elapsed < 20.0 or flight.duration - flight.elapsed < ESCORT_DURATION - formation_time:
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
