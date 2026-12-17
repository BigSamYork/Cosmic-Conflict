extends Node3D

signal cue(id: String)
signal group_boarded

const Lantern := preload("res://scripts/route_lights.gd")
const ENTRY := 1940.0
const EXIT := ENTRY + 280
var flares: Array[Label3D] = []
var lenses: Array[Node3D] = []
var towers: Array[Node3D] = []
var pads: Array[Node3D] = []
var beat := 0
var boarded := 0
var shots_at_handoff := 0
var diverted := false
var entered := false
var divert_mark := 0.0
var prompt := ""

func _ready() -> void:
	for i in 3:
		var flare := Label3D.new()
		flare.layers = preload("res://scripts/flight_tags.gd").TEXT_MASK
		flare.text = "FLARE %d" % (i + 1)
		flare.font_size = 52
		flare.pixel_size = 0.022
		flare.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		flare.modulate = Color("#ffd58d")
		flare.outline_size = 11
		add_child(flare)
		flares.append(flare)
		var lens := Lantern.lens()
		add_child(lens)
		lenses.append(lens)
	hide()

func _place(terminal: Transform3D, distance: float) -> void:
	var camera := get_viewport().get_camera_3d()
	for i in 3:
		var at := terminal * Vector3((i - 1) * 9, 2.0, 0)
		var foot := Vector3(at.x, -1.0, at.z)
		if towers.size() <= i:
			var tower := Lantern.tower(at.y - foot.y, false, true)
			add_child(tower)
			towers.append(tower)
			pads.append(StageArt.contacts(self, PackedVector3Array([Vector3.ZERO]), Vector2.ONE * 1.48))
		towers[i].position = at
		pads[i].position = foot
		lenses[i].position = at
		var age := (distance - ENTRY) / FlightState.SPEED
		Lantern.drive(lenses[i], age, 1.37 + 0.44 * sin(age * 3.6 + i * 2.04))
		flares[i].position = at + Vector3.UP * 3.0
	if camera == null:
		return
	# Curved approaches foreshorten the measured nine metre spacing.
	# Fit the actual projected horizontal gap, including the outline on
	# each side. As the group recedes, keep only its individual number.
	for i in 3:
		var flare := flares[i]
		var world := flare.global_position
		var depth := -camera.to_local(world).z
		if depth < 0.1:
			flare.text = ""
			continue
		var location := camera.unproject_position(world)
		var metres_per_pixel := camera.project_position(location + Vector2.RIGHT, depth).distance_to(world)
		var gap := INF
		for j in 3:
			if j != i and not camera.is_position_behind(flares[j].global_position):
				var offset := camera.unproject_position(flares[j].global_position) - location
				gap = minf(gap, absf(offset.x))
		flare.text = ("FLARE %d" if gap > 94.0 else "%d") % (i + 1)
		var font := ThemeDB.fallback_font
		var width := font.get_string_size(flare.text, HORIZONTAL_ALIGNMENT_LEFT, -1, flare.font_size).x + 2 * flare.outline_size
		var size := minf(0.43, gap * 0.86 / maxf(width, 1.0))
		flare.pixel_size = clampf(metres_per_pixel * size, 0.0001, 0.151)
		# Clear the centre sight and all four limbs of its reticle. Lift
		# along camera up, keeping the measured horizontal gaps unchanged.
		var center := camera.get_viewport().get_visible_rect().size * 0.5
		var central := 1.0 - smoothstep(78.0, 188.0, absf(location.x - center.x))
		var rise := maxf(0.0, location.y - center.y + 49.0) * central * metres_per_pixel
		flare.global_position += camera.global_basis.y * maxf(rise, 37.0 * flare.pixel_size - 2.05)

func advance(distance: float, previous: Vector3, pilot: Vector3, route: GroundRoute, shots: int) -> String:
	if beat == 5 or distance < ENTRY - 510: return ""
	var rail := GroundRoute.frame(ENTRY) if route.selected else FlightState.rail_frame(ENTRY)
	var terminal := GroundRoute.frame(EXIT + 65) if route.selected else FlightState.rail_frame(EXIT + 65)
	_place(terminal, distance)
	show()
	if beat == 0:
		prompt = "VESPERA TERMINAL / THREE GROUPS WAITING"
		cue.emit("clearance")
		beat = 1
	if beat == 1 and distance >= ENTRY - 345:
		cue.emit("refusal")
		beat = 2
	if beat == 2 and distance >= ENTRY - 120:
		cue.emit("handoff")
		prompt = "QUIET LANE / CENTER YOUR SHIP AND HOLD FIRE"
		shots_at_handoff = shots
		beat = 3
	if beat < 3: return ""
	if not entered and distance >= ENTRY - 4:
		var lane := to_global(rail.origin)
		entered = Geometry3D.get_closest_point_to_segment(lane, previous, pilot).distance_to(lane) <= 6.0
	if not diverted and (shots > shots_at_handoff or (not entered and distance > ENTRY + 8)):
		diverted = true
		divert_mark = distance
		cue.emit("divert")
	elif entered and beat == 3 and not diverted:
		cue.emit("crossing")
	if entered or diverted: beat = 4
	if beat == 4:
		# Each group boards at its own progress mark. Diverting pauses groups still on the platform.
		while boarded < 3 and distance >= ENTRY + 65 + boarded * 96 and (not diverted or distance >= divert_mark + 62):
			flares[boarded].hide()
			lenses[boarded].hide()
			boarded += 1
			group_boarded.emit()
		prompt = "%s / %d OF 3 GROUPS ABOARD" % ["COVERED RAMP" if diverted else "HOLD FIRE", boarded]
		if boarded == 3:
			beat = 5
			prompt = ""
			return "covered" if diverted else "quiet"
	return ""
