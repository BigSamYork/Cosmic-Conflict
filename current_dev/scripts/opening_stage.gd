extends Node3D

const LOCATIONS := {
	"aegis": "USV Aegis-4  ·  Low Orbit, Thalassa",
	"blockade": "Astra Relay  ·  Orbital Blockade",
	"ignis": "Ignis Prime  ·  Orbital Shipyards",
	"cryo": "Cryo-Vex  ·  Sub-Surface Habitat",
	"vespera": "Vespera-9  ·  Transit Hub",
	"kharon": "Kharon  ·  Relay Station",
	"departure": "Astra Station  ·  Cruiser Berth 04",
	"answer": "Astra Station  ·  Vanguard departure",
}
const FEEDS := ["ignis", "cryo", "vespera", "kharon"]
const SKY_MIX := {"cryo": "icy_mix", "vespera": "city_mix", "kharon": "desert_mix"}
const Berth := preload("res://scripts/launch_berth.gd")
const Cine := preload("res://scripts/cinema_rig.gd")
const Feeds := preload("res://scripts/colony_feeds.gd")
const Service := preload("res://scripts/service_tools.gd")
const ORBIT_PANORAMA := preload("res://assets/textures/intro_orbit_panorama.png")
const ASCENT_PANORAMA := preload("res://assets/textures/intro_ascent_panorama.png")
const APRON_PBR := preload("res://assets/textures/intro_apron_pbr.png")

var camera := Camera3D.new()
var gas_jets: Array[Node3D] = []
var weather := SurfaceWeather.new()
var sky_ink := ShaderMaterial.new()
var pano_sky := ShaderMaterial.new()
var env: Environment
var formation: Array[Node3D] = []
var display_table: Node3D
var vents: Array[MultiMeshInstance3D] = []
var key_light := DirectionalLight3D.new()
var fill_light := DirectionalLight3D.new()
var set_pieces: Node3D
var subject: Node3D
var aux_beacon: OmniLight3D
var railgun_lamp: OmniLight3D
var welding: MultiMeshInstance3D
var arc: OmniLight3D
var data_lights: Array[MeshInstance3D] = []
var hardlines: Array[Curve3D] = []
var shot := ""
var elapsed := 0.0
var from: Vector3
var to: Vector3
var focus: Vector3
var reduced := false
var miniature := false

func _ready() -> void:
	env = Cine.mount(self, pano_sky, key_light, fill_light, reduced, miniature)
	sky_ink.shader = preload("res://shaders/sky.gdshader")
	sky_ink.set_shader_parameter("cloud_atlas", Cine.ATLAS)
	camera.fov = 45
	camera.far = 5500
	add_child(camera)
	camera.add_child(weather)
	camera.make_current()

func stage(id: String) -> void:
	shot = id
	elapsed = 0
	welding = null
	aux_beacon = null
	railgun_lamp = null
	gas_jets.clear()
	arc = null
	data_lights.clear()
	hardlines.clear()
	if set_pieces != null:
		set_pieces.free()
	set_pieces = Node3D.new()
	add_child(set_pieces)
	var surface := id in ["cryo", "vespera", "kharon", "departure", "answer"]
	weather.configure(id, id == "kharon" and not miniature, reduced)
	formation.clear()
	vents.clear()
	display_table = null
	env.glow_enabled = not reduced and not miniature
	var layer := Cine.ORBIT if id == "answer" or not surface else Cine.PAD
	var panorama := ORBIT_PANORAMA if layer == Cine.ORBIT else ASCENT_PANORAMA
	var orientation := Vector3(-36, -31, 0)
	var warmth := Color("#fff0d9")
	var power := 1.8
	match id:
		"blockade":
			orientation = Vector3(-32, 34, 0)
			warmth = Color("#e6eeff")
		"answer":
			orientation = Vector3(-23, -22, 0)
			warmth = Color("#ffe3c4")
		"departure":
			orientation = Vector3(-31, -42, 0)
			warmth = Color("#ffe0bf")
			power = 1.44
	Cine.illuminate(env, pano_sky, panorama, layer, key_light, fill_light, orientation, power, warmth)
	if id in ["cryo", "vespera", "kharon"]:
		env.sky.sky_material = sky_ink
		sky_ink.set_shader_parameter("atmosphere_mix", 0.92 if surface else 0.0)
		sky_ink.set_shader_parameter("planet_visibility", 0.0)
		for sector: String in SKY_MIX:
			sky_ink.set_shader_parameter(SKY_MIX[sector], 1.0 if sector == id else 0.0)
		env.fog_density = 0.0028
		env.fog_light_color = Color("#263749").lerp(SectorCatalog.ACCENTS.get(id, Color("#5b9fb7")), 0.14)
	match id:
		"aegis": _aegis()
		"blockade": _blockade()
		"ignis": _drydock()
		"cryo": _greenhouse()
		"vespera": _concourse()
		"kharon": _hardline_station()
		"departure": _hangar()
		"answer": _answer_ascent()
	advance(0)

func _model(id: String, folder: String, at: Vector3, span: float, yaw: float = 0, refl := 0.54) -> Node3D:
	var model := FrontierArt.player_ship(id) if folder == "fleet" and CampaignState.SHIPS.has(id) else FleetArt.model(id, folder)
	var raw_span := FleetArt.mesh_for(id, folder).get_aabb().get_longest_axis_size()
	model.scale = Vector3.ONE * span / raw_span
	model.rotation.y = yaw
	model.position = at
	if id == "hangar_humanoid_bot":
		StageArt.robot_arm(model, false, true)
	Cine.skin(model, Cine.model_finish(APRON_PBR, refl, id, folder, raw_span))
	set_pieces.add_child(model)
	return model

func _park(ship: Node3D) -> void:
	ship.get_child(0).material_override.set_shader_parameter("berthed", true)

func _planet(sector: String, at: Vector3, span: float) -> void:
	if not miniature or sector == "ignis":
		Cine.planet(set_pieces, sector, at, span, key_light.basis.z)

func _aegis() -> void:
	_planet("thalassa", Vector3(-164, -445, -696), 467)
	subject = _model("usv_aegis_colony_ship", "fleet", Vector3.ZERO, 40, PI - 0.19, 0.67)
	aux_beacon = OmniLight3D.new()
	aux_beacon.position = Vector3(0, 2.8, -17.5)
	aux_beacon.light_color = Color("#ffc689")
	aux_beacon.omni_range = 5.8
	subject.add_child(aux_beacon)
	from = Vector3(29, 14, 28)
	to = Vector3(15.5, 8.6, 31)
	focus = Vector3(-1, 0.1, 1.8)

func _blockade() -> void:
	_planet("thalassa", Vector3(-277, -495, -664), 320)
	subject = _model("blockade_dreadnought", "fleet", Vector3(-15, 7, -9), 66, -1.01, 0.65)
	var origin := subject.transform * Vector3(0, 0.05, -24.4)
	var path := Vector3(0.686, 0.17, -0.714).normalized()
	railgun_lamp = OmniLight3D.new()
	railgun_lamp.position = Vector3(0, 0.05, -24.83)
	railgun_lamp.light_color = Color("#ff6747")
	railgun_lamp.omni_range = 7.0
	subject.add_child(railgun_lamp)
	for i in 3:
		var position_in_line: Vector3 = [Vector3(-15, -10.5, 9), Vector3(7, -8.5, -1), Vector3(28, -6.5, -8)][i]
		var escort := _model("escort", "fleet", position_in_line, 11.5, -1.91)
		escort.rotation.z = 0.16 - 0.11 * i
		if not reduced:
			_attach_plume(escort, "escort", 4.0, true)
	var exit := origin
	for distance: float in [35, 117, 244]:
		exit = origin + path * distance
		var gate := _model("orbital_jump_gate", "ground", exit, 30.2, -0.73, 0.65)
		gate.rotation.x = 0.12
		gate.get_child(0).material_override.set_shader_parameter("lamp_power", 1.13)
	var segments := PackedVector3Array()
	var colors := PackedColorArray()
	for side: float in [-1, 1]:
		var start := subject.transform * Vector3(side * 1.15, 0.05, -24.4)
		var end := exit + (start - origin) * 0.42
		for i in 32:
			var f := float(i) / 32
			segments.append(start.lerp(end, f))
			segments.append(start.lerp(end, f + 1.0 / 32))
			colors.append(Color(1.0, 0.41, 0.22, (1.0 - smoothstep(0.06, 1.0, f)) * 0.72))
	var beam := VectorArt.lines(segments, Color.WHITE, colors)
	beam.material_override = beam.material_override.duplicate()
	beam.material_override.set_shader_parameter("halo_strength", 0.47)
	beam.material_override.set_shader_parameter("stroke_width", 1.15)
	set_pieces.add_child(beam)
	from = Vector3(-9, 15, 94)
	to = Vector3(9, 9.5, 90)
	focus = Vector3(7, 3.0, -14)

func _seated(id: String, at: Vector3, span: float, yaw := 0.0) -> Node3D:
	var fixture := _model(id, "ground", at, span, yaw)
	var bounds := FleetArt.mesh_for(id, "ground").get_aabb()
	fixture.position.y -= bounds.position.y * fixture.scale.y
	return fixture

func _drydock() -> void:
	_planet("ignis", Vector3(-218, -312, -652), 361)
	key_light.light_energy = 1.26
	var deck := Vector3(0, -3.6, 0)
	subject = _model("traffic", "fleet", Vector3(0, 1.18, -4), 18.2, PI)
	_park(subject)
	var support := IndustrialArt.new()
	Feeds.slip(support, deck, subject)
	var port_rail := Feeds.bridge(support, deck + Vector3(-8.23, 0, 1.76), PI / 2)
	_model("cargo_gantry", "ground", port_rail, 18.21, PI / 2)
	var aft_rail := Feeds.bridge(support, deck + Vector3(0, 0, -16.2), 0)
	_model("cargo_gantry", "ground", aft_rail, 18.21)
	_seated("ignis_kiln_battery", deck + Vector3(-17.7, 0, -10.2), 16.2)
	var hull: TriangleMesh = subject.get_child(0).mesh.generate_triangle_mesh()
	var seam := Berth.contact(hull, subject, Vector3(12, 0.57, 1.71), Vector3.LEFT)
	Feeds.torch(support, deck + Vector3(7, 0, -0.79), seam)
	Feeds.fixture(set_pieces, support)
	StageArt.shadow(set_pieces, deck + Vector3(0, 0.069, -4), Vector2(5.4, 11.0))
	welding = Service.weld(1)
	welding.position = seam
	welding.scale = Vector3.ONE * 1.71
	set_pieces.add_child(welding)
	arc = OmniLight3D.new()
	arc.position = seam + Vector3.RIGHT * 0.092
	arc.omni_range = 3.1
	arc.light_color = Color("#bbdfff")
	set_pieces.add_child(arc)
	from = Vector3(16.3, 5.8, 18.0)
	to = Vector3(11.3, 4.1, 15.1)
	focus = Vector3(0.75, 1.3, -2.1)

func _greenhouse() -> void:
	subject = _seated("cryo_greenhouse", Vector3(1, 0, -17.4), 17.3)
	var infrared := ShaderMaterial.new()
	infrared.shader = preload("res://shaders/opening_thermal.gdshader")
	subject.get_child(0).material_override = infrared
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("#0f1820")
	var reading := infrared.duplicate() as ShaderMaterial
	reading.set_shader_parameter("occupancy", 1.0)
	var body := infrared.duplicate() as ShaderMaterial
	body.set_shader_parameter("occupancy", 2.0)
	var ward := IndustrialArt.new()
	ward.box(Vector3(0, -0.21, -7), Vector3(24, 0.42, 34), Color("#395062"))
	for i in 4:
		var side := 1.0 if i % 2 == 0 else -1.0
		var bed := Vector3(side * 1.67, 0, 0.94 - floorf(i / 2.0) * 3.59)
		Feeds.cot(ward, bed)
		var hands_on := i != 1
		var action := StageCrew.Pose.WORK if hands_on else StageCrew.Pose.WAIT
		var place := bed + Vector3(1.01 * side, 0.0, -0.12 if hands_on else 0.43)
		StageCrew.actor(set_pieces, body, 1 + i, action, place, side * 1.52, 0.976 + 0.034 * (i % 3), false)
	for side: float in [-1, 1]:
		ward.box(Vector3(4.1 * side, 0.59, -2.0), Vector3(0.47, 1.18, 15.6), IndustrialArt.IRON, 0.045)
		ward.rod(Vector3(side * 4.1, 1.23, 5.8), Vector3(side * 4.1, 1.23, -9.8), 0.071, IndustrialArt.ALLOY)
	Feeds.ward_room(ward)
	Feeds.fixture(set_pieces, ward, reading)
	from = Vector3(-1.62, 4.58, 7.86)
	to = Vector3(1.45, 3.71, 6.7)
	focus = Vector3(0, 0.94, -0.49)

func _concourse() -> void:
	subject = _seated("vespera_arcade", Vector3(0, 0, -27.8), 23.5)
	_seated("vespera_sky_exchange", Vector3(-26, 0, -38), 36)
	_seated("vespera_lantern_hotel", Vector3(21, 0, -33), 32)
	Cine.floor_slab(set_pieces, Vector3(0, 0, -21), Vector2(75, 78), APRON_PBR, 1.14)
	Feeds.edges(set_pieces, true)
	Feeds.concourse(set_pieces)
	key_light.light_color = Color("#eedace")
	key_light.light_energy = 1.08
	fill_light.light_energy = 0.43
	for side: float in [-1, 1]:
		var guide := OmniLight3D.new()
		guide.light_color = Color("#74bcdc") if side > 0 else Color("#ffd798")
		guide.position = Vector3(7.4 * side, 3.3, 2.2)
		guide.omni_range = 11
		guide.light_energy = 4.2
		set_pieces.add_child(guide)
	from = Vector3(-6.73, 4.81, 10.2)
	to = Vector3(-3.3, 2.42, 8.48)
	focus = Vector3(-0.26, 1.38, -1.55)

func _hardline_station() -> void:
	subject = _seated("kharon_caravanserai", Vector3(-12, 0, -26), 19)
	_seated("fleet_dish", Vector3(-5.6, 0, -10.61), 7.68)
	Cine.floor_slab(set_pieces, Vector3(0, 0, -13), Vector2(61, 54), APRON_PBR, 2.1)
	Feeds.edges(set_pieces, false)
	key_light.light_energy = 1.26
	key_light.light_color = Color("#ffcf9b")
	env.fog_light_color = Color("#ac7d58")
	env.fog_density = 0.011
	env.fog_sky_affect = 0.91
	_seated("kharon_cistern", Vector3(6.5, 0, -25.2), 11.2)
	_seated("kharon_windcatcher", Vector3(18.5, 0, -28.1), 15)
	var wiring := IndustrialArt.new()
	var terminal := Vector3(-3.26, 0, 4.66)
	Feeds.panel(wiring, terminal)
	StageCrew.actor(set_pieces, Cine.finish(APRON_PBR, 0.17), 3, StageCrew.Pose.WORK, terminal + Vector3(0.12, 0, 0.828), 0.16)
	StageArt.shadow(set_pieces, terminal, Vector2(1.62, 0.79))
	for i in 3:
		var at := Vector3(0.3 + 5.79 * i, 0, -1.58 - 3.11 * i)
		var skiff := _model("traffic", "fleet", at, 8.1, PI - 0.248)
		_park(skiff)
		var gear := StageArt.landing_gear(skiff, "traffic")
		Cine.skin(gear, Cine.finish(APRON_PBR))
		skiff.position.y = float(gear.get_meta("height")) * skiff.scale.y
		StageArt.shadow(set_pieces, at, Vector2(3.11, 5.24)).rotation.y = skiff.rotation.y
		var hull: TriangleMesh = skiff.get_child(0).mesh.generate_triangle_mesh()
		var port := Berth.contact(hull, skiff, skiff.position + Vector3(-8, -0.33, 1.57), Vector3.RIGHT)
		var tap := terminal + Vector3(-0.43 + 0.429 * i, 0.634, -0.35)
		var lead := Curve3D.new()
		lead.bake_interval = 0.17
		lead.add_point(tap, Vector3.ZERO, Vector3(0, 0, -0.43))
		lead.add_point(tap + Vector3(0.19, -0.552, -0.91), Vector3(-0.43, 0, 0.17), Vector3(0.45, 0, -0.17))
		if i > 0:
			lead.add_point(Vector3(1.6, 0.084, 2.9 + i * 0.266), Vector3.LEFT * 1.64, Vector3.RIGHT * 1.75)
			lead.add_point(Vector3(at.x - 1.55, 0.086, 1.21), Vector3(0, 0, 1.4), Vector3(0, 0, -1.3))
		lead.add_point(Vector3(port.x - 0.73, 0.085, port.z + 0.56), Vector3(-0.24, 0, 0.38), Vector3(0.17, 0, -0.29))
		lead.add_point(port, Vector3(-0.69, 0.041, 0.0))
		wiring.cable(lead.get_baked_points(), 0.071, IndustrialArt.SEAL)
		wiring.rod(port + Vector3.RIGHT * 0.132, port + Vector3.LEFT * 0.23, 0.122, IndustrialArt.SAFETY)
		wiring.rod(tap, tap + Vector3.FORWARD * 0.177, 0.121, IndustrialArt.ALLOY)
		hardlines.append(lead)
		var indicator := IndustrialArt.new()
		indicator.rod(Vector3.FORWARD * 0.153, Vector3.BACK * 0.153, 0.085, Color("#79ddbf"), IndustrialArt.LIGHT)
		data_lights.append(Feeds.fixture(set_pieces, indicator))
	Feeds.fixture(set_pieces, wiring)
	from = Vector3(-4.85, 5.2, 13.7)
	to = Vector3(1.53, 3.7, 11.1)
	focus = Vector3(1.47, 0.97, 1.9)

func _hangar() -> void:
	Cine.floor_slab(set_pieces, Vector3(0, -4.05, -10), Vector2(72, 118), APRON_PBR, 2.4)
	_model("astra_launch_catapult", "ground", Vector3(0, -0.35, -10), 88)
	_model("hangar_scissor_lift", "ground", Vector3(-13.5, -4.05, 9.5), 4.8, 0.38)
	_model("hangar_humanoid_bot", "ground", Vector3(-10.8, -4.05, 12), 2.55, 0.58)

	StageArt.shadow(set_pieces, Vector3(-13.5, Berth.FLOOR_Y, 9.5), Vector2(2.3, 3.35)).rotation.y = 0.38
	StageArt.shadow(set_pieces, Vector3(-10.8, Berth.FLOOR_Y, 12), Vector2(0.78, 0.59))
	subject = _model("intro_cruiser", "fleet", Vector3(0, 0.85, -3.5), 31, PI, 0.67)
	_park(subject)
	vents = Berth.install(set_pieces, subject, reduced)
	from = Vector3(12.5, 1.35, 26.3)
	to = Vector3(16.6, 4.9, 29.8)
	focus = Vector3(0.53, 0.84, 0.91)

func _answer_ascent() -> void:
	var station := preload("res://scripts/port_architecture.gd").astra_model()
	station.position = Vector3(-1850, -310, -1270)
	station.rotation.y = 0.61
	set_pieces.add_child(station)
	subject = _model("intro_cruiser", "fleet", Vector3.ZERO, 31, 0.77, 0.66)
	subject.rotation.x = 0.28
	if not reduced:
		_attach_plume(subject, "intro_cruiser", 8.0)
	for side: float in [-1.0, 1.0]:
		var wingman := _model("hawk", "fleet", Vector3.ZERO, 8.6)
		formation.append(wingman)
		if not reduced:
			_attach_plume(wingman, "hawk", 3.5)
	from = Vector3(38, 6.6, 3)
	to = Vector3(32, 7.6, 23)
	focus = Vector3(0, -2.74, 1.7)

func mount_holo_table(feeds: Array[SubViewport]) -> void:
	display_table = Berth.console(set_pieces, feeds)
	advance(0.0)

func table_visible() -> bool:
	return display_table != null and elapsed <= 6.8

func _attach_plume(ship: Node3D, id: String, length: float, warm := false) -> void:
	var jets := StationHangar.engine_streams(id, length, warm)
	ship.add_child(jets)
	gas_jets.append(jets)

func advance(delta: float) -> void:
	elapsed += delta
	for jets in gas_jets:
		StationHangar.set_exhaust(jets, 0.64 + 0.26 * smoothstep(0.2, 1.95, elapsed), elapsed)
	var t := 1.0 - exp(-elapsed * (0.065 if reduced else 0.12))
	camera.position = from.lerp(to, t)
	var aim := focus
	if shot == "aegis":
		subject.rotation.z = -0.11
		subject.get_child(0).material_override.set_shader_parameter("ring_angle", elapsed * (0.044 if reduced else 0.123))
		if aux_beacon != null:
			aux_beacon.light_energy = 0.24 if reduced else 0.16 + 0.29 * smoothstep(0.65, 0.98, sin(elapsed * 3.1))
	elif shot == "blockade":
		if railgun_lamp != null:
			railgun_lamp.light_energy = 1.34 if reduced else 1.55 + 0.34 * sin(elapsed * 3.4)
	elif shot == "departure":
		for stream in vents:
			stream.material_override.set_shader_parameter("motion", elapsed * (0.52 if reduced else 1.0))
		if table_visible():
			var transition := smoothstep(1.3, 6.2, elapsed)
			var at := display_table.transform * (Berth.CENTER + Vector3(-0.063 + elapsed * 0.025, 0.625, 3.91 - elapsed * 0.073))
			camera.position = at.lerp(camera.position, transition)
			aim = (display_table.transform * Berth.CENTER).lerp(focus, smoothstep(1.58, 5.92, elapsed))
	elif shot == "answer":
		var axis := subject.basis.orthonormalized()
		subject.position = -axis.z * (8.6 * elapsed + 0.46 * elapsed * elapsed)
		for i in formation.size():
			var side := -1.0 if i == 0 else 1.0
			var escort := formation[i]
			escort.rotation = subject.rotation
			escort.rotation.z = -side * 0.095
			escort.position = subject.position + axis * Vector3(side * 13.5, -side * 1.15, 8.3 - side * 0.7)
		camera.position += subject.position
		aim = focus + subject.position
	camera.look_at(aim)
	if welding != null:
		Service.advance_weld(welding, arc, elapsed + 0.18, reduced)
		arc.light_energy *= 1.81
	for i in data_lights.size():
		var lead := hardlines[i]
		var distance := fmod(elapsed * (1.62 if reduced else 3.75) + i * 4.6, lead.get_baked_length())
		data_lights[i].transform = lead.sample_baked_with_rotation(distance)
	weather.advance(delta)
