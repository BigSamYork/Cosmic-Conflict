class_name CompletionStage
extends Node3D

const DAWN_PANORAMA := preload("res://assets/textures/completion_dawn_panorama.png")
const DECK_PBR := preload("res://assets/textures/completion_deck_pbr.png")
const PROMENADE_SHADER := preload("res://shaders/completion_pbr.gdshader")

const LOCATIONS := {
	"armada": "Astra Safe-Harbor Ring  ·  All Six Colony Convoys Home",
	"flyby": "High Sunlit Orbit  ·  Vanguard Squadron Honor Flyby",
	"touchdown": "Astra Grand Concourse  ·  Bay 04 Reunion",
	"promenade": "Astra Observation Dome  ·  Dawn Over Thalassa",
}

var camera := Camera3D.new()
var sun_light := DirectionalLight3D.new()
var earthshine_light := DirectionalLight3D.new()
var sky_mat := PanoramaSkyMaterial.new()
var set_pieces: Node3D
var hero_ship: Node3D
var flagship: Node3D
var wingmen: Array[Node3D] = []
var promenade_ships: Array[Node3D] = []
var humanoid_greeter: Node3D
var humanoid_wave_arm: Node3D
var shot: String = ""
var elapsed: float = 0.0
var from := Vector3.ZERO
var to := Vector3.ZERO
var focus := Vector3.ZERO
var player_hull: String = "titan"
var player_primary: int = 2
var reduced: bool = false

func _ready() -> void:
	var env := Environment.new()
	sky_mat.panorama = DAWN_PANORAMA
	var sky := Sky.new()
	sky.sky_material = sky_mat
	sky.radiance_size = Sky.RADIANCE_SIZE_256
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_sky_contribution = 0.85
	env.ambient_light_energy = 1.18
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.08
	env.glow_enabled = not reduced
	env.glow_intensity = 1.18
	env.glow_bloom = 0.16
	env.glow_hdr_threshold = 0.92

	var world_env := WorldEnvironment.new()
	world_env.environment = env
	add_child(world_env)

	# Warm golden sunrise key light + cool orbital Rayleigh earthshine fill light
	sun_light.light_color = Color("#ffe4b8")
	sun_light.light_energy = 2.25
	sun_light.rotation_degrees = Vector3(-18.0, 152.0, 0.0)
	add_child(sun_light)

	earthshine_light.light_color = Color("#6ec2f0")
	earthshine_light.light_energy = 0.72
	earthshine_light.rotation_degrees = Vector3(32.0, -34.0, 0.0)
	add_child(earthshine_light)

	camera.fov = 44.0
	camera.far = 6000.0
	add_child(camera)
	camera.make_current()

func _clean_ship(id: String, folder: String, at: Vector3, span: float, yaw: float = 0.0, primary: int = 0) -> Node3D:
	var model: Node3D
	if folder == "fleet" and CampaignState.SHIPS.has(id):
		model = FrontierArt.player_ship(id, primary)
	else:
		model = FleetArt.model(id, folder)
	FleetArt.set_pristine(model, true)
	var size := FleetArt.mesh_for(id, folder).get_aabb().size
	model.scale = Vector3.ONE * (span / maxf(0.01, size[size.max_axis_index()]))
	model.rotation.y = yaw
	model.position = at
	set_pieces.add_child(model)
	return model

func _attach_plume(ship: Node3D, nozzles: Array[Vector3], length: float, width_s: float, warm: bool = false) -> void:
	if reduced:
		return
	var plume := StationHangar.create_glowing_exhaust_plume(nozzles, length, width_s, warm)
	ship.add_child(plume)

func stage(id: String) -> void:
	shot = id
	elapsed = 0.0
	hero_ship = null
	flagship = null
	humanoid_greeter = null
	humanoid_wave_arm = null
	wingmen.clear()
	promenade_ships.clear()
	if set_pieces != null:
		set_pieces.free()
	set_pieces = Node3D.new()
	add_child(set_pieces)

	var env := get_world_3d().environment
	env.sky_rotation = Vector3(-0.30, 0.08, 0.0) if id == "promenade" else Vector3(-0.14, 0.0, 0.0)
	env.fog_enabled = id in ["touchdown", "promenade"]
	env.fog_density = 0.0009 if id == "promenade" else 0.0014
	env.fog_light_color = Color("#f5c78e") if id == "promenade" else Color("#6eb4d1")
	env.fog_sky_affect = 0.08

	var chosen_hull := player_hull if CampaignState.SHIPS.has(player_hull) else "titan"

	match id:
		"armada":
			_stage_armada(chosen_hull)
		"flyby":
			_stage_flyby(chosen_hull)
		"touchdown":
			_stage_touchdown(chosen_hull)
		"promenade":
			_stage_promenade(chosen_hull)
	advance(0.0)

func _stage_armada(chosen_hull: String) -> void:
	var planet := LaunchApproach._planet_model("thalassa")
	planet.position = Vector3(110.0, -340.0, -640.0)
	planet.scale = Vector3.ONE * 410.0
	set_pieces.add_child(planet)

	# Gleaming FreeCAD Command Cruiser escorting the 6 rescued colony transports home!
	flagship = _clean_ship("intro_cruiser", "fleet", Vector3(-14.0, 3.5, -24.0), 42.0, 0.16)
	_attach_plume(
		flagship,
		[Vector3(-1.95, 1.42, 18.2), Vector3(1.95, 1.42, 18.2), Vector3(-1.95, -1.32, 18.2), Vector3(1.95, -1.32, 18.2)],
		10.5,
		2.2
	)
	for i in range(6):
		var row := i / 2
		var side := -1.0 if (i % 2 == 0) else 1.0
		var pos := Vector3(16.0 + side * (14.0 + row * 5.0), -4.5 + row * 4.2, -18.0 - row * 24.0)
		var transport := _clean_ship("traffic", "fleet", pos, 22.0, 0.14)
		_attach_plume(transport, [Vector3(-1.2, 0.0, 4.2), Vector3(1.2, 0.0, 4.2)], 6.5, 1.4, true)
		wingmen.append(transport)

	hero_ship = _clean_ship(chosen_hull, "fleet", Vector3(7.5, 1.2, 8.0), 12.5, 0.18, player_primary)
	_attach_plume(hero_ship, [Vector3(-1.1, 0.1, 3.6), Vector3(1.1, 0.1, 3.6)], 6.8, 1.2)

	from = Vector3(22.0, 6.5, 34.0)
	to = Vector3(9.5, 3.8, 21.0)
	focus = Vector3(2.0, 1.2, -16.0)

func _stage_flyby(chosen_hull: String) -> void:
	var station := _clean_ship("astra_terminal", "ground", Vector3(-48.0, -18.0, -185.0), 260.0, 0.35)
	station.get_child(0).set_instance_shader_parameter("terminal", true)

	# Heroic 4-ship diamond formation led by the player's ship & the new FreeCAD X-wing Aegis Titan!
	hero_ship = _clean_ship(chosen_hull, "fleet", Vector3(0.0, 0.6, 0.0), 13.5, 0.0, player_primary)
	var wing_specs := [
		["titan" if chosen_hull != "titan" else "rook", Vector3(-12.5, -1.8, 9.5), 13.0],
		["bastion", Vector3(12.8, -1.6, 10.2), 13.5],
		["hawk", Vector3(0.0, 4.6, 14.5), 10.5],
	]
	for ws in wing_specs:
		var w_ship := _clean_ship(String(ws[0]), "fleet", ws[1], float(ws[2]), 0.0, 1)
		_attach_plume(w_ship, [Vector3(-1.1, 0.1, 3.6), Vector3(1.1, 0.1, 3.6)], 7.2, 1.25)
		wingmen.append(w_ship)
	_attach_plume(hero_ship, [Vector3(-1.1, 0.1, 3.6), Vector3(1.1, 0.1, 3.6)], 8.0, 1.35)

	from = Vector3(15.5, 4.2, 22.0)
	to = Vector3(-11.5, 2.8, 16.5)
	focus = Vector3(0.0, 0.5, -14.0)

func _stage_touchdown(chosen_hull: String) -> void:
	var term := _clean_ship("astra_terminal", "ground", Vector3(0.0, 8.0, -60.0), 220.0, 0.0)
	term.get_child(0).set_instance_shader_parameter("terminal", true)

	# Polished sunlit hangar reception deck with FreeCAD scissor lift & humanoid robot greeting the pilot!
	var deck := MeshInstance3D.new()
	var plane := BoxMesh.new()
	plane.size = Vector3(58.0, 0.6, 76.0)
	var pbr_mat := ShaderMaterial.new()
	pbr_mat.shader = PROMENADE_SHADER
	pbr_mat.set_shader_parameter(&"deck_pbr_tex", DECK_PBR)
	pbr_mat.set_shader_parameter(&"sky_panorama", DAWN_PANORAMA)
	pbr_mat.set_shader_parameter(&"reflection_strength", 0.65)
	deck.mesh = plane
	deck.material_override = pbr_mat
	deck.position = Vector3(0.0, -4.1, -6.0)
	set_pieces.add_child(deck)

	_clean_ship("hangar_scissor_lift", "ground", Vector3(-13.5, -3.8, -8.5), 5.2, 0.35)
	_clean_ship("hangar_crane_trolley", "ground", Vector3(0.0, 14.5, -12.0), 7.5, 0.0)

	humanoid_greeter = _clean_ship("hangar_humanoid_bot", "ground", Vector3(8.2, -3.8, 4.8), 2.65, -0.55)
	humanoid_wave_arm = Node3D.new()
	humanoid_wave_arm.position = Vector3(0.60, 2.06, 0.0)
	humanoid_greeter.add_child(humanoid_wave_arm)
	var arm_geo := GeometryBatch.new()
	arm_geo.limb(Vector3.ZERO, Vector3(0.24, 0.45, -0.22), 0.095, 0.082, Color("#eba03f"))
	humanoid_wave_arm.add_child(arm_geo.build())

	# Reunited crew & sister standing near the boarding ramp in warm golden bay light
	var people := GeometryBatch.new()
	var coats := [Color("#e89c52"), Color("#6bc5d8"), Color("#d9d2c5"), Color("#78b894"), Color("#d47a6a")]
	for i in range(5):
		var at := Vector3(4.6 + i * 0.95, -3.8, 3.2 + (i % 2) * 0.85)
		people.limb(at + Vector3(0, 0.06, 0), at + Vector3(0, 1.24, 0), 0.20, 0.25, coats[i], 8)
		people.ellipsoid(at + Vector3(0, 1.50, 0), Vector3(0.16, 0.20, 0.16), Color("#f0d5be"), 5, 8)
	set_pieces.add_child(people.build())

	for lx: float in [-14.0, 14.0]:
		var lamp := OmniLight3D.new()
		lamp.position = Vector3(lx, 6.5, 2.0)
		lamp.light_color = Color("#ffd39b") if lx > 0 else Color("#8ce4ff")
		lamp.light_energy = 2.8
		lamp.omni_range = 38.0
		set_pieces.add_child(lamp)

	var ship_span := 19.5 if chosen_hull in ["titan", "bastion"] else 13.5
	hero_ship = _clean_ship(chosen_hull, "fleet", Vector3(-1.8, -1.6, -2.5), ship_span, PI - 0.36, player_primary)
	hero_ship.get_child(0).set_instance_shader_parameter("parked", true)
	hero_ship.add_child(FleetArt.model("landing_gear", "ground"))

	from = Vector3(14.5, 1.4, 16.5)
	to = Vector3(8.5, 0.3, 11.2)
	focus = Vector3(0.8, -1.2, 0.0)

func _stage_promenade(chosen_hull: String) -> void:
	# FreeCAD 26.3 curved Observation Promenade Dome with GIMP 3.2.8 PBR floor reflections!
	var dome := FleetArt.model("astra_promenade_dome", "ground")
	var dome_mesh := dome.get_child(0) as MeshInstance3D
	var pbr_mat := ShaderMaterial.new()
	pbr_mat.shader = PROMENADE_SHADER
	pbr_mat.set_shader_parameter(&"deck_pbr_tex", DECK_PBR)
	pbr_mat.set_shader_parameter(&"sky_panorama", DAWN_PANORAMA)
	pbr_mat.set_shader_parameter(&"reflection_strength", 0.72)
	dome_mesh.material_override = pbr_mat
	set_pieces.add_child(dome)

	# Warm golden interior promenade lights + Xylo emerald clinic reeds thriving beside the memorial plinth!
	for lx: float in [-16.0, 0.0, 16.0]:
		var warm_lamp := OmniLight3D.new()
		warm_lamp.position = Vector3(lx, 6.5, -8.0)
		warm_lamp.light_color = Color("#ffdca8")
		warm_lamp.light_energy = 2.4
		warm_lamp.omni_range = 34.0
		set_pieces.add_child(warm_lamp)

	var planters := GeometryBatch.new()
	for side: float in [-1.0, 1.0]:
		var px: float = side * 4.8
		planters.box(Vector3(px, 0.32, -12.0), Vector3(2.2, 0.52, 0.95), Color("#47707e"), Color("#d99a4e"))
		for r_i in range(11):
			var foot := Vector3(px + (r_i - 5) * 0.16, 0.58, -12.0 + sin(r_i * 2.1) * 0.25)
			planters.limb(foot, foot + Vector3(sin(r_i) * 0.18, 0.95 + fmod(r_i * 0.31, 0.65), 0.0), 0.035, 0.015, Color("#8ce37b"))
	# Captain Tomas Vale, his sister, and rescued colony families gazing out at the dawn sunrise!
	var silhouettes := GeometryBatch.new()
	var group_positions := [
		[Vector3(-0.55, 0.16, -17.2), Color("#466278"), 1.02],
		[Vector3(0.45, 0.16, -17.3), Color("#d98b54"), 0.96],
		[Vector3(-6.8, 0.16, -18.4), Color("#5d93a8"), 0.98],
		[Vector3(-5.9, 0.16, -18.5), Color("#e3be78"), 0.72],
		[Vector3(6.4, 0.16, -18.2), Color("#6fa88d"), 1.00],
		[Vector3(7.4, 0.16, -18.3), Color("#c98496"), 0.94],
	]
	for gp in group_positions:
		var pos: Vector3 = gp[0]
		var col: Color = gp[1]
		var h_s: float = gp[2]
		silhouettes.limb(pos, pos + Vector3(0, 1.24 * h_s, 0), 0.19 * h_s, 0.24 * h_s, col, 8)
		silhouettes.ellipsoid(pos + Vector3(0, 1.48 * h_s, 0), Vector3(0.15, 0.19, 0.15) * h_s, Color("#f2d8c2"), 5, 8)
	set_pieces.add_child(planters.build())
	set_pieces.add_child(silhouettes.build())

	# Victorious starships cruising gracefully past the panoramic dome window in the golden sunrise!
	for i in range(3):
		var hull_name: String = chosen_hull if i == 0 else ("titan" if i == 1 else "intro_cruiser")
		var span_v: float = 11.0 if i < 2 else 34.0
		var s_node := _clean_ship(hull_name, "fleet", Vector3(-42.0 - i * 26.0, 8.0 + i * 5.5, -58.0 - i * 22.0), span_v, -PI * 0.48, player_primary)
		promenade_ships.append(s_node)

	from = Vector3(-7.5, 3.2, -3.5)
	to = Vector3(3.8, 2.5, -8.2)
	focus = Vector3(0.0, 2.4, -22.0)

func advance(delta: float) -> void:
	elapsed += delta
	var rate := 0.08 if reduced else 0.135
	var t := 1.0 - exp(-elapsed * rate)
	camera.position = from.lerp(to, t)
	var aim := focus

	if shot == "armada":
		if hero_ship != null:
			hero_ship.position = Vector3(7.5, 1.2 + sin(elapsed * 0.9) * 0.35, 8.0 - elapsed * 2.6)
			hero_ship.rotation.z = -0.08 + sin(elapsed * 0.7) * 0.05
		if flagship != null:
			flagship.position.z = -24.0 - elapsed * 1.35
		for i in range(wingmen.size()):
			wingmen[i].position.z -= delta * 1.45
	elif shot == "flyby":
		if hero_ship != null:
			hero_ship.position = Vector3(0.0, 0.6 + sin(elapsed * 1.1) * 0.25, -elapsed * 5.2)
			hero_ship.rotation.z = sin(elapsed * 0.85) * 0.12
			aim = hero_ship.position + Vector3(0.0, 0.2, -8.0)
			camera.position += Vector3(0.0, 0.0, -elapsed * 4.4)
		for i in range(wingmen.size()):
			wingmen[i].position.z -= delta * 5.1
			wingmen[i].rotation.z = sin(elapsed * 0.9 + i) * 0.10
	elif shot == "touchdown":
		if hero_ship != null:
			var settle := smoothstep(0.0, 2.8, elapsed)
			hero_ship.position.y = lerpf(1.4, -2.55, settle)
			hero_ship.rotation.z = lerpf(0.08, 0.0, settle)
		if humanoid_wave_arm != null:
			humanoid_wave_arm.rotation.z = 0.35 + sin(elapsed * 4.2) * 0.28
	elif shot == "promenade":
		for i in range(promenade_ships.size()):
			promenade_ships[i].position.x += delta * (9.5 - i * 1.8)

	camera.look_at(aim)
