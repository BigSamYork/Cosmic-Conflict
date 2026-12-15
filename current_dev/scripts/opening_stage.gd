extends Node3D

const LOCATIONS := {
	"aegis": "USV Aegis-4  ·  Low Orbit, Thalassa",
	"blockade": "Astra Relay  ·  Orbital Blockade",
	"ignis": "Ignis Prime  ·  Orbital Shipyards",
	"cryo": "Cryo-Vex  ·  Sub-Surface Habitat",
	"vespera": "Vespera-9  ·  Transit Hub",
	"kharon": "Kharon  ·  Relay Station",
	"departure": "Astra Surface Base  ·  Cruiser Berth 04",
	"answer": "UESS Vanguard  ·  Ascent Vector",
}
const FEEDS := ["ignis", "cryo", "vespera", "kharon"]
const SKY_MIX := {"cryo": "icy_mix", "vespera": "city_mix", "kharon": "desert_mix"}
const IMPACT := preload("res://scripts/impact_spray.gd")
const ORBIT_PANORAMA := preload("res://assets/textures/intro_orbit_panorama.png")
const ASCENT_PANORAMA := preload("res://assets/textures/intro_ascent_panorama.png")
const APRON_PBR := preload("res://assets/textures/intro_apron_pbr.png")
const HULL_HIGH_DETAIL := preload("res://assets/textures/hull_high_detail.png")
const APRON_SHADER := preload("res://shaders/completion_pbr.gdshader")

var camera := Camera3D.new()
var weather := SurfaceWeather.new()
var sky_ink := ShaderMaterial.new()
var pano_sky := PanoramaSkyMaterial.new()
var key_light := DirectionalLight3D.new()
var fill_light := DirectionalLight3D.new()
var set_pieces: Node3D
var subject: Node3D
var aux_beacon: OmniLight3D
var railgun_lamp: OmniLight3D
var welding: MultiMeshInstance3D
var streaks: Array[Node3D] = []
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
	var environment := Environment.new()
	sky_ink.shader = preload("res://shaders/sky.gdshader")
	pano_sky.panorama = ORBIT_PANORAMA
	environment.background_mode = Environment.BG_SKY
	environment.sky = Sky.new()
	environment.sky.radiance_size = Sky.RADIANCE_SIZE_128 if miniature else Sky.RADIANCE_SIZE_256
	environment.sky.sky_material = sky_ink if miniature else pano_sky
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	environment.ambient_light_sky_contribution = 0.85
	environment.ambient_light_energy = 1.12
	environment.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	environment.tonemap_mode = Environment.TONE_MAPPER_ACES
	environment.tonemap_exposure = 1.06
	environment.glow_enabled = not reduced and not miniature
	environment.glow_intensity = 1.18
	environment.glow_bloom = 0.14
	environment.glow_hdr_threshold = 0.94
	environment.fog_sky_affect = 0.06
	var surroundings := WorldEnvironment.new()
	surroundings.environment = environment
	add_child(surroundings)

	key_light.light_color = Color("#fff0d8")
	key_light.light_energy = 2.15
	key_light.rotation_degrees = Vector3(-24.0, 42.0, 0.0)
	add_child(key_light)

	fill_light.light_color = Color("#5ec4f2")
	fill_light.light_energy = 0.78
	fill_light.rotation_degrees = Vector3(28.0, -138.0, 0.0)
	add_child(fill_light)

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
	streaks.clear()
	data_lights.clear()
	hardlines.clear()
	if set_pieces != null:
		set_pieces.free()
	set_pieces = Node3D.new()
	add_child(set_pieces)
	var surface := id in ["cryo", "vespera", "kharon", "departure", "answer"]
	weather.configure(id, id == "kharon" and not miniature, reduced)
	var env := get_world_3d().environment
	env.background_mode = Environment.BG_SKY
	if miniature or id in FEEDS:
		env.sky.sky_material = sky_ink
		sky_ink.set_shader_parameter("atmosphere_mix", 0.76 if id == "answer" else 0.92 if surface else 0.0)
		sky_ink.set_shader_parameter("planet_visibility", 0.0)
		for sector: String in SKY_MIX:
			sky_ink.set_shader_parameter(SKY_MIX[sector], 1.0 if sector == id else 0.0)
		env.fog_enabled = surface
		env.fog_density = 0.0028
		env.fog_light_color = Color("#263749").lerp(SectorCatalog.ACCENTS.get(id, Color("#5b9fb7")), 0.14)
	else:
		pano_sky.panorama = ASCENT_PANORAMA if id in ["departure", "answer"] else ORBIT_PANORAMA
		env.sky.sky_material = pano_sky
		env.sky_rotation = Vector3(-0.08, 0.18, 0.0) if id in ["departure", "answer"] else Vector3(0.10, -0.35, 0.0)
		env.fog_enabled = id in ["departure", "answer"]
		env.fog_density = 0.0009 if id == "answer" else 0.0014
		env.fog_light_color = Color("#3a4e66")

	key_light.light_color = Color("#fff0d8")
	key_light.light_energy = 2.15
	key_light.rotation_degrees = Vector3(-24.0, 42.0, 0.0)
	fill_light.light_color = Color("#5ec4f2")
	fill_light.light_energy = 0.78
	fill_light.rotation_degrees = Vector3(28.0, -138.0, 0.0)

	match id:
		"aegis":
			key_light.light_color = Color("#fff2dc")
			key_light.light_energy = 2.45
			key_light.rotation_degrees = Vector3(-24.0, 38.0, 0.0)
			fill_light.light_color = Color("#58c6f5")
			fill_light.light_energy = 0.95
			_planet("thalassa", Vector3(185, -235, -520), 395)
			# Photorealistic FreeCAD USV Aegis-4 Deep-Space Colony Transport (three-quarter bow view showing ring + 6 sleeper pods)
			subject = _pbr_model("usv_aegis_colony_ship", "fleet", Vector3(-1.5, 0.6, -2.0), 40.0, PI - 0.62, ORBIT_PANORAMA, 0.68)
			aux_beacon = OmniLight3D.new()
			aux_beacon.position = Vector3(7.5, 3.2, 9.0)
			aux_beacon.light_color = Color("#ffac54")
			aux_beacon.light_energy = 2.6
			aux_beacon.omni_range = 36.0
			set_pieces.add_child(aux_beacon)
			from = Vector3(17.5, 6.2, 34.0)
			to = Vector3(-3.5, 3.2, 25.5)
			focus = Vector3(-1.0, 0.5, -1.5)
		"blockade":
			key_light.light_color = Color("#e8f0ff")
			key_light.light_energy = 2.45
			key_light.rotation_degrees = Vector3(-24.0, -28.0, 0.0)
			fill_light.light_color = Color("#72b8eb")
			fill_light.light_energy = 1.05
			fill_light.rotation_degrees = Vector3(22.0, 138.0, 0.0)
			_planet("thalassa", Vector3(-255, -245, -680), 275)
			# Photorealistic FreeCAD Blockade Railgun Dreadnought (three-quarter bow view of twin 36m railguns + glowing coils!)
			subject = _pbr_model("blockade_dreadnought", "fleet", Vector3(-18.0, 5.5, -26.0), 96.0, PI - 0.54, ORBIT_PANORAMA, 0.64)
			railgun_lamp = OmniLight3D.new()
			railgun_lamp.position = Vector3(2.0, 5.8, -6.0)
			railgun_lamp.light_color = Color("#ff4c3b")
			railgun_lamp.light_energy = 3.8
			railgun_lamp.omni_range = 62.0
			set_pieces.add_child(railgun_lamp)
			for i in 3:
				var esc := _model("escort", "fleet", Vector3(-2.0 + 13.0 * i, -5.5 + i * 2.0, 12.0 - 11.0 * i), 11.5, PI - 0.54)
				if not reduced:
					esc.add_child(StationHangar.create_glowing_exhaust_plume([Vector3(-1.0, 0.1, 3.5), Vector3(1.0, 0.1, 3.5)], 5.5, 1.1, true))
			for i in 3:
				var gate := _pbr_model("orbital_jump_gate", "ground", Vector3(30.0 + i * 9.5, 6.5 - i * 1.4, -46.0 - i * 18.0), 36.0, 0.36, ORBIT_PANORAMA, 0.70)
				gate.rotation.z = i * 0.35
			var corridor := GeometryBatch.new()
			for side in [-1.0, 1.0]:
				corridor.line(Vector3(1.0 + side * 2.6, 5.5, -4.0), Vector3(46.0 + side * 2.4, 4.0, -82.0), Color("#ff5247"))
			set_pieces.add_child(corridor.build())
			from = Vector3(22.0, -4.5, 58.0)
			to = Vector3(-8.0, -1.2, 46.0)
			focus = Vector3(2.0, 4.2, -24.0)
		"ignis": _drydock()
		"cryo": _greenhouse()
		"vespera": _concourse()
		"kharon": _hardline_station()
		"departure": _hangar()
		"answer": _answer_ascent()
	advance(0)

func _model(id: String, folder: String, at: Vector3, span: float, yaw: float = 0) -> Node3D:
	var model := FrontierArt.player_ship(id) if folder == "fleet" and CampaignState.SHIPS.has(id) else FleetArt.model(id, folder)
	FleetArt.set_pristine(model, true)
	var size := FleetArt.mesh_for(id, folder).get_aabb().size
	model.scale = Vector3.ONE * span / size[size.max_axis_index()]
	model.rotation.y = yaw
	model.position = at
	set_pieces.add_child(model)
	return model

func _pbr_model(id: String, folder: String, at: Vector3, span: float, yaw: float, sky_tex: Texture2D, refl: float = 0.60) -> Node3D:
	var model := FleetArt.model(id, folder)
	var size := FleetArt.mesh_for(id, folder).get_aabb().size
	var raw_span := maxf(1.0, size[size.max_axis_index()])
	var pbr_mat := ShaderMaterial.new()
	pbr_mat.shader = APRON_SHADER
	pbr_mat.set_shader_parameter(&"deck_pbr_tex", APRON_PBR)
	pbr_mat.set_shader_parameter(&"hull_detail_tex", HULL_HIGH_DETAIL)
	pbr_mat.set_shader_parameter(&"is_ship_hull", true)
	pbr_mat.set_shader_parameter(&"hull_detail_scale", clampf(6.8 / raw_span, 0.09, 0.42))
	pbr_mat.set_shader_parameter(&"sky_panorama", sky_tex)
	pbr_mat.set_shader_parameter(&"reflection_strength", refl)
	for child in model.get_children():
		if child is MeshInstance3D:
			child.material_override = pbr_mat
	model.scale = Vector3.ONE * span / raw_span
	model.rotation.y = yaw
	model.position = at
	set_pieces.add_child(model)
	return model

func _park(ship: Node3D) -> void:
	ship.get_child(0).set_instance_shader_parameter("parked", true)

func _planet(sector: String, at: Vector3, span: float) -> void:
	if miniature:
		return
	var planet := LaunchApproach._planet_model(sector)
	planet.position = at
	planet.scale = Vector3.ONE * span
	set_pieces.add_child(planet)

func _fit_colony_transport() -> void:
	var fittings := GeometryBatch.new()
	var alloy := Color("#506571")
	var panel := Color("#24313a")
	for side in [-1.0, 1.0]:
		fittings.tube(Vector3(side * 5.7, -1.1, 0.6), 2.1, 21, alloy, 24)
		for station in 5:
			fittings.tube(Vector3(side * 5.7, -1.1, -8.4 + station * 4.5), 2.16, 0.22, Color("#788086"), 24)
		# Two banks of cold radiator fins remain cantilevered off the cargo spine.
		for bank in 2:
			var z := -5.0 + bank * 7.2
			fittings.truss(Vector3(side * 4.5, 0, z), Vector3(side * 12, 0, z), 0.65, alloy, 5)
			fittings.box(Vector3(side * 10.3, 0.35, z), Vector3(4.8, 0.17, 5.9), panel, panel.darkened(0.25))
			for fin in 10:
				fittings.box(Vector3(side * 10.3, 0.48, z - 2.6 + fin * 0.58), Vector3(4.6, 0.18, 0.14), Color("#394754"), panel)
	var assembly := fittings.build()
	assembly.scale = Vector3.ONE / subject.scale.x
	subject.add_child(assembly)

func _drydock() -> void:
	_planet("ignis", Vector3(-115, -325, -590), 360)
	subject = _model("traffic", "fleet", Vector3(0, 4, -6), 24, -0.28)
	_park(subject)
	for i in 3:
		_model("cargo_gantry", "ground", Vector3(-9 + i * 0.4, -5, 4 - i * 9), 15, PI * 0.5)
	_model("ignis_kiln_battery", "ground", Vector3(12, -10, -15), 23)
	welding = IMPACT.new()
	set_pieces.add_child(welding)
	welding.build(Vector3(-5, 3.8, 1), Vector3(0.5, 0.6, 0.6), IMPACT.Surface.HULL, 0.76, reduced or miniature)
	for i in 3:
		var trail := GeometryBatch.new()
		trail.limb(Vector3.ZERO, Vector3(-5, 2.2, -1.3), 0.22, 0.015, Color("#ff8945"))
		trail.ellipsoid(Vector3.ZERO, Vector3(0.28, 0.13, 0.18), Color("#ffead2"), 5, 8)
		var debris := trail.build()
		set_pieces.add_child(debris)
		streaks.append(debris)
	from = Vector3(18, 9, 36)
	to = Vector3(-7, 7, 28)
	focus = Vector3(0, 2, -4)

func _greenhouse() -> void:
	subject = _model("cryo_greenhouse", "ground", Vector3(0, -2, -17), 33)
	var infrared := ShaderMaterial.new()
	infrared.shader = preload("res://shaders/opening_thermal.gdshader")
	subject.get_child(0).material_override = infrared
	var environment := get_world_3d().environment
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color("#101024")
	var ward := GeometryBatch.new()
	ward.box(Vector3(0, -0.38, 0), Vector3(26, 0.6, 22), Color("#397389"), Color("#152942"))
	for i in 4:
		var bed := Vector3(-6.0 + i * 3.8, 0, -2 + (i % 2) * 2)
		ward.box(bed + Vector3.UP * 0.8, Vector3(2, 1.25, 1), Color("#efac64"), Color("#675271"))
		ward.ellipsoid(bed + Vector3.UP * 1.4, Vector3(0.67, 0.32, 0.35), Color("#ffc868"))
		_crew(ward, bed + Vector3(-0.95, 0, 0.7), Color("#ffac5e"), i * 0.12)
	var image := ward.build()
	var warm := infrared.duplicate() as ShaderMaterial
	warm.set_shader_parameter("read_heat", true)
	image.get_child(0).material_override = warm
	image.get_child(1).hide()
	set_pieces.add_child(image)
	from = Vector3(-10, 4, 22)
	to = Vector3(5, 2.8, 14)
	focus = Vector3(0, 1.7, -2)

func _crew(batch: GeometryBatch, at: Vector3, tint: Color, lean: float) -> void:
	var chest := at + Vector3(lean, 1.22, -0.1)
	batch.ellipsoid(chest, Vector3(0.33, 0.46, 0.22), tint, 6)
	batch.ellipsoid(chest + Vector3(0, 0.53, -0.03), Vector3.ONE * 0.23, tint.lightened(0.25), 6)
	for side in [-1.0, 1.0]:
		batch.limb(chest + Vector3(side * 0.25, 0.15, 0), chest + Vector3(side * 0.38, -0.25, -0.33), 0.11, 0.075, tint)
		batch.limb(at + Vector3(side * 0.16, 1, 0), at + Vector3(side * 0.22, 0.08, 0.04), 0.14, 0.09, tint)

func _concourse() -> void:
	subject = _model("vespera_arcade", "ground", Vector3(0, -3.5, -28), 40, -0.12)
	_model("vespera_sky_exchange", "ground", Vector3(-29, -3.5, -52), 40)
	var queue := GeometryBatch.new()
	queue.box(Vector3(0, -0.55, -5), Vector3(42, 1, 64), Color("#364459"), Color("#121b2c"))
	set_pieces.add_child(queue.build())
	# The serpentine queue is one draw call, including every colored light stick.
	var stick := CapsuleMesh.new()
	stick.radius = 0.044
	stick.height = 0.38
	stick.radial_segments = 6
	stick.rings = 1
	var surface := StandardMaterial3D.new()
	surface.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	surface.vertex_color_use_as_albedo = true
	stick.material = surface
	var glow := MultiMesh.new()
	glow.transform_format = MultiMesh.TRANSFORM_3D
	glow.use_colors = true
	glow.mesh = stick
	glow.instance_count = 2160
	var person := GeometryBatch.new()
	var coat := Color("#505c6b")
	person.limb(Vector3(0, 0.06, 0), Vector3(0, 1.18, 0), 0.22, 0.28, coat, 7)
	person.ellipsoid(Vector3(0, 1.45, 0), Vector3(0.17, 0.21, 0.17), Color("#869099"), 4, 6)
	var figure := VectorArt.solid(person.vertices, person.indices, Color.WHITE, person.face_colors)
	var bodies := MultiMesh.new()
	bodies.transform_format = MultiMesh.TRANSFORM_3D
	bodies.mesh = figure.mesh
	bodies.mesh.surface_set_material(0, figure.material_override)
	figure.free()
	bodies.instance_count = glow.instance_count
	var rng := RandomNumberGenerator.new()
	rng.seed = 9214
	var colors := [Color("#e4b855"), Color("#62d6bb"), Color("#e78dbc"), Color("#69b5ff")]
	for i in glow.instance_count:
		var row := i / 60
		var at := Vector3((i % 60 - 29.5) * 0.60 + rng.randf_range(-0.10, 0.10), 0, 13.0 - row * 0.96 + sin(i % 60 * 0.13) * 0.4)
		var height := rng.randf_range(0.65, 0.87)
		bodies.set_instance_transform(i, Transform3D(Basis(Vector3.UP, rng.randf_range(-0.8, 0.8)).scaled(Vector3.ONE * height), at))
		glow.set_instance_transform(i, Transform3D(Basis(Vector3.FORWARD, rng.randf_range(-0.8, 0.8)), at + Vector3(0.26, height * 1.35, -0.18)))
		glow.set_instance_color(i, colors[rng.randi_range(0, colors.size() - 1)])
	var crowd := MultiMeshInstance3D.new()
	crowd.multimesh = glow
	set_pieces.add_child(crowd)
	var silhouettes := MultiMeshInstance3D.new()
	silhouettes.multimesh = bodies
	set_pieces.add_child(silhouettes)
	from = Vector3(-14, 10, 27)
	to = Vector3(3, 5.2, 19)
	focus = Vector3(0, 2.2, -4)

func _hardline_station() -> void:
	subject = _model("kharon_caravanserai", "ground", Vector3(-12, -2, -22), 28)
	_model("fleet_dish", "ground", Vector3(-15, -1, -12), 11)
	var deck := GeometryBatch.new()
	deck.box(Vector3(0, -0.55, -2), Vector3(45, 1, 36), Color("#575341"), Color("#353038"))
	var terminal := Vector3(-4, 0, 4)
	_crew(deck, terminal + Vector3(0.15, 0, 0.85), Color("#dbbf90"), 0.18)
	deck.box(terminal + Vector3(0, 0.75, 0), Vector3(1.6, 1.4, 0.8), Color("#669799"))
	for i in 3:
		var ship := Vector3(0.5 + 5.6 * i, 1.4, -3.0 - 2.9 * i)
		_park(_model("traffic", "fleet", ship, 8.2, -0.5))
		var path := Curve3D.new()
		path.add_point(terminal + Vector3(0, 1.3, 0))
		path.add_point(terminal + Vector3(1 + i * 0.5, 0.12, -0.8))
		path.add_point(ship + Vector3(0.5, -1.22, 3))
		path.add_point(ship + Vector3(0.25, 0.1, 1))
		for j in range(path.point_count - 1):
			deck.limb(path.get_point_position(j), path.get_point_position(j + 1), 0.075, 0.075, Color("#65c4c1"))
		hardlines.append(path)
		var pulse := MeshInstance3D.new()
		var lamp := SphereMesh.new()
		lamp.radius = 0.14
		lamp.height = 0.28
		var phosphor := StandardMaterial3D.new()
		phosphor.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		phosphor.albedo_color = Color("#affff0")
		lamp.material = phosphor
		pulse.mesh = lamp
		set_pieces.add_child(pulse)
		data_lights.append(pulse)
	set_pieces.add_child(deck.build())
	from = Vector3(-11, 7, 20)
	to = Vector3(-4, 3.3, 13)
	focus = Vector3(1, 1.1, 0)

func _hangar() -> void:
	key_light.light_color = Color("#ffd8b0")
	key_light.light_energy = 2.05
	key_light.rotation_degrees = Vector3(-22.0, 32.0, 0.0)
	fill_light.light_color = Color("#6ac4f0")
	fill_light.light_energy = 0.92

	# Photorealistic GIMP PBR wet-brushed spaceport concrete & steel apron reflecting twilight sky & floodlights!
	var apron := MeshInstance3D.new()
	var apron_box := BoxMesh.new()
	apron_box.size = Vector3(68.0, 0.8, 108.0)
	var apron_mat := ShaderMaterial.new()
	apron_mat.shader = APRON_SHADER
	apron_mat.set_shader_parameter(&"deck_pbr_tex", APRON_PBR)
	pbr_set_sky(apron_mat, ASCENT_PANORAMA, 0.65)
	apron.mesh = apron_box
	apron.material_override = apron_mat
	apron.position = Vector3(0.0, -4.45, -10.0)
	set_pieces.add_child(apron)

	# Clean PBR FreeCAD 26.3 Armored Launch Catapult Trench, Blast Ribs, Copper Induction Rails & Crew Robotics!
	_pbr_model("astra_launch_catapult", "ground", Vector3(0.0, -0.35, -10.0), 88.0, 0.0, ASCENT_PANORAMA, 0.58)
	_pbr_model("hangar_scissor_lift", "ground", Vector3(-13.5, -4.05, 9.5), 4.8, 0.38, ASCENT_PANORAMA, 0.52)
	_pbr_model("hangar_humanoid_bot", "ground", Vector3(-10.8, -4.05, 12.0), 2.55, 0.58, ASCENT_PANORAMA, 0.55)

	for lx: float in [-15.0, 15.0]:
		var bay_lamp := OmniLight3D.new()
		bay_lamp.position = Vector3(lx, 8.5, 8.0)
		bay_lamp.light_color = Color("#ffd39c") if lx < 0 else Color("#80e4ff")
		bay_lamp.light_energy = 2.8
		bay_lamp.omni_range = 46.0
		set_pieces.add_child(bay_lamp)

	# Three-quarter forward BOW reveal of UESS Vanguard poised nose-out on the electromagnetic catapult!
	subject = _pbr_model("intro_cruiser", "fleet", Vector3(0.0, 0.85, -3.5), 31.0, PI, ASCENT_PANORAMA, 0.68)
	for side: float in [-1.0, 1.0]:
		_vent(Vector3(side * 4.8, -1.4, 6.5))
	from = Vector3(12.2, 2.1, 22.5)
	to = Vector3(19.8, 4.8, 28.5)
	focus = Vector3(0.4, 1.0, 0.5)

func pbr_set_sky(mat: ShaderMaterial, sky_tex: Texture2D, strength: float) -> void:
	mat.set_shader_parameter(&"sky_panorama", sky_tex)
	mat.set_shader_parameter(&"reflection_strength", strength)

func _answer_ascent() -> void:
	# High-altitude stratospheric ascent above the sunlit curved limb of Thalassa Reach!
	key_light.light_color = Color("#ffe5bf")
	key_light.light_energy = 2.35
	key_light.rotation_degrees = Vector3(-18.0, 42.0, 0.0)
	fill_light.light_color = Color("#5ec8ff")
	fill_light.light_energy = 1.05
	_planet("thalassa", Vector3(65.0, -395.0, -470.0), 430.0)

	subject = _pbr_model("intro_cruiser", "fleet", Vector3(0.0, 0.0, 0.0), 31.0, PI - 0.82, ASCENT_PANORAMA, 0.72)
	if not reduced:
		# Note: in intro_cruiser local space, engines are at +Z (+15..+18) and bow is at -Z!
		var cruiser_plume := StationHangar.create_glowing_exhaust_plume(
			[Vector3(-1.95, 1.42, 18.0), Vector3(1.95, 1.42, 18.0), Vector3(-1.95, -1.32, 18.0), Vector3(1.95, -1.32, 18.0)],
			13.5,
			2.65
		)
		subject.add_child(cruiser_plume)
		var engine_wash := OmniLight3D.new()
		engine_wash.position = Vector3(0.0, 0.0, 21.0)
		engine_wash.light_color = Color("#7ae8ff")
		engine_wash.light_energy = 4.6
		engine_wash.omni_range = 52.0
		subject.add_child(engine_wash)
	for side: float in [-1.0, 1.0]:
		var wingman := _model("hawk", "fleet", Vector3(side * 15.5, -2.4 + side * 0.8, -8.5), 10.5, PI - 0.82)
		wingman.rotation.z = -side * 0.16
		if not reduced:
			wingman.add_child(StationHangar.create_glowing_exhaust_plume([Vector3(-0.9, 0.0, 3.6), Vector3(0.9, 0.0, 3.6)], 5.8, 1.15))
	from = Vector3(21.5, -1.8, 26.5)
	to = Vector3(14.0, 2.8, 21.5)
	focus = Vector3(1.5, 0.8, 1.0)

func mount_holo_table(feeds: Array[SubViewport]) -> void:
	# Foreground Tactical Briefing Console framing the 4 live colony feeds before revealing the cruiser!
	var table := Node3D.new()
	table.position = Vector3(6.6, 0.65, 13.5)
	table.rotation = Vector3(-0.22, 0.44, 0)
	set_pieces.add_child(table)
	var frame := GeometryBatch.new()
	frame.box(Vector3(0, 0, -0.08), Vector3(4.15, 2.35, 0.22), Color("#263946"), Color("#78dce8"))
	frame.box(Vector3(0, -1.35, 0.32), Vector3(3.95, 0.18, 0.72), Color("#344958"), Color("#efa654"))
	frame.box(Vector3(0, -2.45, 0.05), Vector3(0.75, 2.35, 0.48), Color("#465b6b"))
	table.add_child(frame.build())
	var holo_glow := OmniLight3D.new()
	holo_glow.position = Vector3(0.0, 0.2, 0.9)
	holo_glow.light_color = Color("#78e8ff")
	holo_glow.light_energy = 1.45
	holo_glow.omni_range = 6.5
	table.add_child(holo_glow)
	for i in feeds.size():
		var panel := MeshInstance3D.new()
		var screen := QuadMesh.new()
		screen.size = Vector2(1.82, 0.98)
		var material := StandardMaterial3D.new()
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		material.albedo_texture = feeds[i].get_texture()
		screen.material = material
		panel.mesh = screen
		panel.position = Vector3((i % 2 - 0.5) * 1.92, (0.5 - floori(i / 2.0)) * 1.05, 0.06)
		table.add_child(panel)

func _vent(at: Vector3) -> void:
	var gas := CPUParticles3D.new()
	gas.amount = 10 if reduced else 25
	gas.lifetime = 1.6
	gas.preprocess = gas.lifetime
	gas.direction = Vector3(0.04, 0.4, 1)
	gas.spread = 19
	gas.gravity = Vector3(0, 0.58, 0)
	gas.initial_velocity_min = 2.6
	gas.initial_velocity_max = 4.3
	gas.scale_amount_min = 0.55
	gas.scale_amount_max = 1.5
	var mist := StandardMaterial3D.new()
	mist.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mist.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mist.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	var gradient := Gradient.new()
	gradient.colors = PackedColorArray([Color(0.6, 0.75, 0.8, 0.18), Color(0.38, 0.53, 0.6, 0)])
	var plume := GradientTexture2D.new()
	plume.fill = GradientTexture2D.FILL_RADIAL
	plume.fill_from = Vector2(0.5, 0.5)
	plume.fill_to = Vector2(1, 0.5)
	plume.gradient = gradient
	mist.albedo_texture = plume
	var sprite := QuadMesh.new()
	sprite.material = mist
	gas.mesh = sprite
	gas.position = at
	set_pieces.add_child(gas)

func advance(delta: float) -> void:
	elapsed += delta
	var t := 1.0 - exp(-elapsed * (0.065 if reduced else 0.12))
	camera.position = from.lerp(to, t)
	var aim := focus
	if shot == "aegis":
		subject.rotation.z = -0.10 + sin(elapsed * 0.18) * 0.04
		subject.position.y = 0.4 - elapsed * 0.04
		if aux_beacon != null:
			aux_beacon.light_energy = 1.6 + 1.4 * (0.5 + 0.5 * sin(elapsed * 4.5))
	elif shot == "blockade":
		if railgun_lamp != null:
			railgun_lamp.light_energy = 2.4 + 1.6 * (0.5 + 0.5 * sin(elapsed * 5.2))
	elif shot == "departure":
		aim = Vector3(6.6, 0.65, 13.5).lerp(focus, smoothstep(0.0, 3.4, elapsed))
	elif shot == "answer":
		var climb := maxf(0.0, elapsed - 0.35)
		var fwd := Vector3(sin(PI - 0.82), 0.32, cos(PI - 0.82)).normalized()
		subject.position = -fwd * minf(climb * 9.5, 42.0) + Vector3(0.0, climb * 2.8, 0.0)
		subject.rotation.x = lerpf(-0.12, -0.26, smoothstep(0.2, 2.2, elapsed))
		camera.position += subject.position * (0.88 if reduced else 0.82)
		aim = focus + subject.position
	camera.look_at(aim)
	if welding != null:
		welding.age = fmod(elapsed, 0.95)
		welding.advance(0)
	for i in streaks.size():
		var travel := fmod(elapsed * (0.16 + i * 0.014) + 0.27 * i, 1.0)
		streaks[i].position = Vector3(-62.0 + 115.0 * travel, 34.0 - 41.0 * travel + i * 4, -61.0 - i * 6)
	for i in data_lights.size():
		var distance := hardlines[i].get_baked_length()
		data_lights[i].position = hardlines[i].sample_baked(fmod(elapsed * 4 + i * 2, distance))
	weather.advance(delta)
