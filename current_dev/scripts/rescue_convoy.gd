extends Node3D

## Render-only civilians: they are never offered to weapon locks or combat AI.
var boat: Node3D
var section: Node3D
var label := Label3D.new()
var outside := 0.0
var sector := ""
const ESCORT_OFFSET := Vector2(-1.8, 0.5)
const ESCORT_RADIUS := 1.1
const ESCORT_DURATION := 2.0
var wing_light: MeshInstance3D
var formation_time := 0.0
var escorted := false

func configure(destination: String) -> void:
	sector = destination
	boat = FleetArt.model("traffic")
	add_child(boat)
	if sector == "thalassa":
		section = FleetArt.model("traffic")
		section.scale *= 1.5
		section.position = Vector3(0, -1.5, 23)
		add_child(section)
		add_child(VectorArt.lines(PackedVector3Array([Vector3.BACK * 4, Vector3.BACK * 18]), VectorArt.AMBER))
	label.font_size = 34
	label.pixel_size = 0.036
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.modulate = Color("#99f8ce")
	label.position.y = 5
	label.text = {"xylo":"CLINIC BOAT", "thalassa":"AEGIS-4 / MAINTENANCE TOW", "ignis":"FOUNDRY TUG", "cryo":"WARD TRANSPORT"}[sector]
	add_child(label)

func advance(delta: float, pilot: Transform3D, detour: bool) -> void:
	outside = move_toward(outside, 1 if detour else 0, delta * 0.35)
	global_transform = pilot.translated_local(Vector3(-20 - 26 * outside, 4 + 8 * outside, -69))
	if detour: label.text = "CLINIC BOAT / OUTSIDE PASSAGE"

# Guide alongside the clinic without requiring the pilot to fly into the
# outer swarm. The light marks a safe offset from the moving flight path.
func escort(delta: float, frame: Transform3D, flight: FlightState, clear_view: bool) -> bool:
	if sector != "xylo" or escorted:
		return false
	if not clear_view or flight.elapsed < 20.0 or flight.duration - flight.elapsed < ESCORT_DURATION - formation_time:
		if wing_light != null:
			wing_light.hide()
		formation_time = 0
		return false
	if wing_light == null:
		var circle := PackedVector3Array()
		for i in 32:
			for j in [i, i + 1]:
				var angle: float = j * TAU / 32
				circle.append(Vector3(cos(angle), sin(angle), 0) * ESCORT_RADIUS)
		wing_light = VectorArt.lines(circle, Color("#78ffb8"))
		add_child(wing_light)
	wing_light.show()
	wing_light.global_transform = frame.translated_local(Vector3(ESCORT_OFFSET.x, ESCORT_OFFSET.y, -12))
	if flight.offset.distance_to(ESCORT_OFFSET) > ESCORT_RADIUS:
		formation_time = 0
		return false
	formation_time += delta
	if formation_time < ESCORT_DURATION - 0.00001:
		return false
	escorted = true
	wing_light.hide()
	return true
