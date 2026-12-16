extends Node3D

## Middle surface encounter on a colony's first rescue. Its result travels
## with the sortie; only a successful docking adds it to Astra's manifest.
signal cue(id: String)
signal sound_requested(id: String)
const Service := preload("res://scripts/service_art.gd")
const Tags := preload("res://scripts/flight_tags.gd")
const ROLES := {"ignis":"mold", "cryo":"tender", "xylo":"reeds", "thalassa":"cradle", "kharon":"courier"}
const OUTCOME_SOUNDS := {
	"mold": "rescue_mold", "converter": "rescue_converter", "pallet": "rescue_reeds",
	"cradle": "rescue_tow", "relay": "rescue_relay", "courier": "patrol_freight",
	"backup": "patrol_failed",
}
const ENTRY := 1940.0
const END := ENTRY + 260.0
const WING := Vector3(-5, 0, 0)
const WING_RADIUS := 1.7
const HOLD_SECONDS := 2.0
const REED_RADIUS := 4.2
const INTRO := {
	"ignis": ["ignis_ready", "ignis_short", "ignis_mold"],
	"cryo": ["cryo_transport", "cryo_socket", "cryo_tender"],
	"xylo": ["xylo_plants", "xylo_reeds", "xylo_pods"],
	"thalassa": ["thalassa_tug", "thalassa_empty", "thalassa_listen", "thalassa_line"],
	"kharon": ["kharon_wire", "kharon_stay", "kharon_fork"],
}
const OBJECTIVES := {
	"ignis": "APPRENTICE'S CARRIER / CLEAR THE MARKED BATTERY",
	"cryo": "HOLD AT TENDER LIGHT / TRANSFER POWER UNIT",
	"xylo": "SCOOP THE GREEN REED PALLET",
	"thalassa": "HOLD TUG WING LIGHT / GUIDE THE TOW CRADLE",
	"kharon": "FLY COVER AT THE COURIER'S WING LIGHT"
}
var beat := 0
var prompt := ""
var cargo: Node3D
var marker: Label3D
var battery: GroundTurret
var battery_tag: Label3D
var port: Node3D
var walker_effect: Node3D
var formation := 0.0
var wing_light: Marker3D
var in_formation := false
var knock_count := 0
signal knock

func _equipment(role: String) -> void:
	cargo = Node3D.new()
	add_child(cargo)
	if role != "relay":
		cargo.add_child(FleetArt.model("survival_pod", "ground") if role == "reeds" else FleetArt.model("traffic"))
	Service.attach(cargo, role)
	marker = Tags.make({"mold":"MOLD CARRIER", "tender":"POWER TENDER", "reeds":"AIR REEDS",
		"cradle":"TOW CRADLE", "courier":"PAD COURIER", "relay":"HARDWIRE RELAY"}[role])
	cargo.add_child(marker)
	if role in ["tender", "cradle", "courier"]:
		wing_light = Marker3D.new()
		cargo.add_child(wing_light)
		wing_light.position = WING
		port = Service.beacon(Service.PORT, Service.PORT_AXIS, 0.27)
		cargo.add_child(port)

func _base(rail: Transform3D) -> void:
	# The walker sweeps laterally across the rail at ENTRY. The service
	# station stays on the near verge, outside the depth of its footfall.
	var pad := rail * Vector3(-9.0, 0.0, 21.0)
	var terrain := GroundArt.surface_plane(pad, "kharon", true)
	pad.y = GroundArt.surface_height(pad, terrain)
	var ahead := -rail.basis.z
	ahead.y = 0.0
	cargo.transform = Transform3D(Basis.looking_at(ahead.normalized()), pad)
	var contact := StageArt.contacts(cargo, PackedVector3Array([Vector3.ZERO]), Vector2(3.86, 3.39), 0.75)
	contact.basis = Basis(Quaternion(Vector3.UP, cargo.basis.inverse() * terrain.normal))

func _labels(sector: String, ahead: float, pilot: Vector3) -> void:
	var camera := get_viewport().get_camera_3d()
	var occupied := Rect2()
	var height := 2.84 if sector == "cryo" else 2.31
	if wing_light != null:
		occupied = Tags.guide(camera, wing_light.global_position, WING_RADIUS)
	elif battery_tag != null:
		occupied = Tags.place(battery_tag, Vector3.UP * 5.46, battery.to_local(pilot).z)
	elif sector == "xylo":
		occupied = Tags.guide(camera, cargo.global_position, REED_RADIUS, false)
	elif walker_effect != null:
		height = 6.761
	Tags.place(marker, Vector3.UP * height, ahead, occupied)

func advance(delta: float, previous: Vector3, pilot: Vector3, state: CampaignState, flight: FlightState, route: GroundRoute) -> String:
	var sector := state.sector
	var distance := flight.distance
	if flight.hull <= 0 or delta <= 0: return ""
	var marks: Array = [ENTRY - 800, ENTRY - 570, ENTRY - 330, ENTRY - 95]
	if sector == "kharon": marks = [740.0, 960.0, 1170.0]
	while beat < INTRO[sector].size() and distance >= marks[beat]:
		cue.emit(INTRO[sector][beat])
		beat += 1
	if sector == "thalassa" and beat >= 3:
		while knock_count < 3 and distance >= ENTRY - 170 + knock_count * 18:
			knock.emit()
			knock_count += 1
	if distance < ENTRY - 330: return ""
	var rail := GroundRoute.frame(ENTRY) if route.selected else FlightState.rail_frame(ENTRY)
	var walker_route := sector == "kharon" and route.selected
	if cargo == null:
		prompt = OBJECTIVES[sector] if not walker_route else "RELAY / DISABLE THE SIEGE WALKER"
		_equipment("relay" if walker_route else ROLES[sector])
		if sector == "ignis":
			battery = GroundTurret.new()
			battery.sector = sector
			battery.travel = ENTRY
			add_child(battery)
			battery.transform = rail.translated_local(Vector3(-10, -2, 0))
			battery_tag = Tags.make("DISABLE", Tags.AMBER)
			battery.add_child(battery_tag)
			add_child(Service.insulated_pier(battery.transform))
		if walker_route:
			walker_effect = preload("res://scripts/igneous_hazard.gd").new()
			walker_effect.sector = sector
			walker_effect.walker_encounter = true
			add_child(walker_effect)
			var at := rail.translated_local(Vector3(9, 0, 0)).origin
			at.y = GroundArt.surface_height(at, GroundArt.surface_plane(at, sector, true))
			walker_effect.position = at
			_base(rail)
	var traveled := clampf(distance - ENTRY + 12, 0, 215)
	var along := ENTRY if sector == "xylo" or walker_route else ENTRY + traveled
	var frame := GroundRoute.frame(along) if route.selected else FlightState.rail_frame(along)
	if not walker_route:
		cargo.transform = frame.translated_local(Vector3(6, 2, 0))
	var local := cargo.to_local(pilot)
	_labels(sector, local.z, pilot)
	if walker_route:
		walker_effect.advance_event(clampf((distance - ENTRY + 330) / 90, 0, 5.5), false)
		if walker_effect.walker.destroyed and walker_effect.walker.last_age >= walker_effect.walker.disabled_at + 0.7:
			return _resolve("relay", "kharon_relay")
	elif sector == "ignis":
		if not battery.destroyed: battery.advance(delta, pilot, (pilot - previous) / delta)
		if battery.destroyed: return _resolve("mold", "ignis_clear")
	elif sector == "xylo":
		var contact := Geometry3D.get_closest_point_to_segment(cargo.global_position, previous, pilot)
		if contact.distance_to(cargo.global_position) < REED_RADIUS: return _resolve("pallet", "xylo_loaded")
	else:
		var offset := local - WING
		in_formation = Vector2(offset.x, offset.y).length() <= WING_RADIUS and absf(offset.z) < 20.0
		Service.pulse(port, flight.elapsed, 1.38 if in_formation else 0.93 + 0.21 * sin(flight.elapsed * 4.73))
		if in_formation:
			formation += delta
		else:
			formation = maxf(0, formation - delta * 0.5)
		# The last part of the transfer can finish after the wing passes
		# out of view. Keep the progress readable on the flight computer.
		if formation > 0 and local.z < 5.0:
			prompt = "WING TRANSFER / %d%%" % floori(100.0 * formation / HOLD_SECONDS)
		else:
			prompt = OBJECTIVES[sector]
		if formation >= HOLD_SECONDS - 0.00001:
			match sector:
				"cryo": return _resolve("converter", "cryo_test")
				"thalassa": return _resolve("cradle", "thalassa_coupled")
				"kharon": return _resolve("courier", "kharon_pad")
	if distance > END:
		return _resolve("backup", sector + "_backup")
	return ""

func _resolve(outcome: String, line: String) -> String:
	prompt = ""
	cue.emit(line)
	sound_requested.emit(OUTCOME_SOUNDS[outcome])
	hide()
	queue_free()
	return outcome
