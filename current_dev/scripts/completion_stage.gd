class_name CompletionStage
extends Node3D

const DAWN_PANORAMA := preload("res://assets/textures/completion_dawn_panorama.png")
const DECK_PBR := preload("res://assets/textures/completion_deck_pbr.png")
const ORBIT_PANORAMA := preload("res://assets/textures/intro_orbit_panorama.png")
const Cine := preload("res://scripts/cinema_rig.gd")
const Reunion := preload("res://scripts/reunion_art.gd")
const GALLERY := 0.16
const DOCK_SPAN := {"rook": 13.0, "hawk": 15.0, "titan": 16.0, "bastion": 16.0, "emergency": 9.0}
const GEAR_SIZE := {"rook": 0.62, "hawk": 0.68, "titan": 1.0, "bastion": 0.76, "emergency": 0.57}

const LOCATIONS := {
	"armada": "Astra Safe-Harbor Ring  ·  All Six Colony Convoys Home",
	"flyby": "High Sunlit Orbit  ·  Vanguard Squadron Honor Flyby",
	"touchdown": "Astra Grand Concourse  ·  Bay 04 Reunion",
	"promenade": "Astra Observation Dome  ·  Dawn Over Thalassa",
}

var camera := Camera3D.new()
var sun_light := DirectionalLight3D.new()
var earthshine_light := DirectionalLight3D.new()
var sky_mat := ShaderMaterial.new()
var environment: Environment
var surface := Cine.finish(DECK_PBR, 0.48)
var cloth := Cine.finish(DECK_PBR, 0.12)
var set_pieces: Node3D
var hero_ship: Node3D
var gas_jets: Array[Node3D] = []
var flagship: Node3D
var wingmen: Array[Node3D] = []
var promenade_ships: Array[Node3D] = []
var humanoid_greeter: Node3D
var humanoid_wave_arm: Node3D
var forearm: Node3D
var palm: Node3D
var landing_height := 0.0
var landing_gear: Node3D
var landing_shadow: MeshInstance3D
var dock_guest: MeshInstance3D
var shot := ""
var elapsed := 0.0
var from := Vector3.ZERO
var to := Vector3.ZERO
var focus := Vector3.ZERO
var player_hull := "titan"
var player_primary := 2
var reduced := false

func _ready() -> void:
	environment = Cine.mount(self, sky_mat, sun_light, earthshine_light, reduced)
	surface.set_shader_parameter("lamp_power", 0.76)
	camera.fov = 43.0
	camera.far = 6000.0
	add_child(camera)
	camera.make_current()

func _model(id: String, folder: String, at: Vector3, span: float, yaw := 0.0, primary := 0) -> Node3D:
	var vessel := folder == "fleet" and CampaignState.SHIPS.has(id)
	var model := FrontierArt.player_ship(id, primary) if vessel else FleetArt.model(id, folder)
	var raw_span := FleetArt.mesh_for(id, folder).get_aabb().get_longest_axis_size()
	if span > 0.0:
		model.scale = Vector3.ONE * (span / raw_span)
	model.rotation.y = yaw
	model.position = at
	var finish := Cine.model_finish(DECK_PBR, 0.48, id, folder, raw_span)
	finish.set_shader_parameter("lamp_power", 0.76)
	Cine.skin(model, finish)
	set_pieces.add_child(model)
	return model

func _attach_plume(ship: Node3D, id: String, length: float, warm := false) -> void:
	if reduced:
		return
	var plume := StationHangar.engine_streams(id, length / ship.scale.z, warm)
	ship.add_child(plume)
	gas_jets.append(plume)

func stage(id: String) -> void:
	shot = id
	elapsed = 0.0
	hero_ship = null
	flagship = null
	humanoid_greeter = null
	humanoid_wave_arm = null
	forearm = null
	palm = null
	landing_gear = null
	landing_shadow = null
	dock_guest = null
	wingmen.clear()
	gas_jets.clear()
	promenade_ships.clear()
	if set_pieces != null:
		set_pieces.free()
	set_pieces = Node3D.new()
	add_child(set_pieces)
	var selected := player_hull if CampaignState.SHIPS.has(player_hull) else "titan"
	var dawn := id == "promenade"
	var rotation := Vector3(-44, 56, 0)
	if dawn:
		rotation = Vector3(-3.3, 165, 0)
	elif id == "touchdown":
		rotation = Vector3(-33, 20, 0)
	Cine.illuminate(environment, sky_mat, DAWN_PANORAMA if dawn else ORBIT_PANORAMA,
			Cine.DAWN if dawn else Cine.ORBIT, sun_light, earthshine_light, rotation,
			1.43 if dawn else 1.76, Color("#ffd599") if dawn else Color("#ffedd4"))
	environment.glow_enabled = not reduced
	match id:
		"armada":
			_stage_armada(selected)
		"flyby":
			_stage_flyby(selected)
		"touchdown":
			_stage_touchdown(selected)
		"promenade":
			_stage_promenade(selected)
	advance(0.0)

func _stage_armada(selected: String) -> void:
	Cine.planet(set_pieces, "thalassa", Vector3(210, -656, -650), 578, sun_light.basis.z)
	flagship = _model("intro_cruiser", "fleet", Vector3(-18.5, 4, -5), 38)
	_attach_plume(flagship, "intro_cruiser", 12)
	var convoy := [
		Vector3(-9, 5, -43), Vector3(12, 5, -58), Vector3(50, -0.5, -69),
		Vector3(-65, 10, -75), Vector3(-24, 11, -92), Vector3(29, 8, -106),
	]
	for at: Vector3 in convoy:
		var transport := _model("traffic", "fleet", at, 21)
		_attach_plume(transport, "traffic", 7.2, true)
		wingmen.append(transport)
	hero_ship = _model(selected, "fleet", Vector3(25, 10.8, 8), 12.9, 0, player_primary)
	_attach_plume(hero_ship, selected, 6.8)
	from = Vector3(36, 32, 59)
	to = Vector3(29.5, 31, 57)
	focus = Vector3(0, 0.3, -35)

func _stage_flyby(selected: String) -> void:
	# Stay outside the terminal's complete swept silhouette, including the
	# approach tubes projecting over 250 metres beyond the ring origin.
	_model("astra_terminal", "ground", Vector3(-382, -96, -690), 175, 0.59)
	Cine.planet(set_pieces, "thalassa", Vector3(50, -905, -790), 642, sun_light.basis.z)
	hero_ship = _model(selected, "fleet", Vector3(0, 2.1, -10), 13.5, 0, player_primary)
	_attach_plume(hero_ship, selected, 7.2)
	var specs := [
		["titan" if selected != "titan" else "rook", Vector3(-14.8, 0, 3.0), 12.7],
		["bastion", Vector3(14.8, 0, 3.0), 13.5],
		["hawk", Vector3(0, 1.2, 16.7), 10.5],
	]
	for spec in specs:
		var wing := _model(spec[0], "fleet", spec[1], spec[2], 0, 1)
		_attach_plume(wing, spec[0], 6.7)
		wingmen.append(wing)
	from = Vector3(13, 17.8, 46)
	to = Vector3(-10.5, 16.5, 46)
	focus = Vector3(0, 0.8, 3.0)

func _stage_touchdown(selected: String) -> void:
	Cine.planet(set_pieces, "thalassa", Vector3(180, -394, -820), 486, sun_light.basis.z)
	Cine.floor_slab(set_pieces, Vector3.ZERO, Vector2(50, 62), DECK_PBR, 1.24)
	Reunion.hall(set_pieces, surface)
	Reunion.stairs(set_pieces, surface)
	for x: float in [-16.0, 16.0]:
		var gallery := OmniLight3D.new()
		gallery.position = Vector3(x, 8, -1.5)
		gallery.light_color = Color("#c8dcf8")
		gallery.light_energy = 1.64
		gallery.omni_range = 23
		set_pieces.add_child(gallery)
	var trolley_bottom := FleetArt.mesh_for("hangar_crane_trolley", "ground").get_aabb().position.y
	var rail := Vector3(9.8, Reunion.BRIDGE_Y + 0.87 - trolley_bottom, Reunion.BRIDGE_Z)
	_model("hangar_crane_trolley", "ground", rail, 0)
	var lift := _model("hangar_scissor_lift", "ground", Vector3(-16.1, 0, -10), 0, 0.35)
	StageArt.shadow(set_pieces, lift.position, Vector2(2.75, 3.87)).rotation.y = lift.rotation.y

	# A scale adapter sizes the same four-point carriage to the width of each
	# hull. The contact plane is derived from the actual lowest tread.
	var pad := Vector3(-3.45, 0, -6.4)
	var width: float = DOCK_SPAN[selected]
	hero_ship = _model(selected, "fleet", pad, width, PI + 0.56, player_primary)
	var adapter := Node3D.new()
	adapter.scale = Vector3.ONE * float(GEAR_SIZE[selected])
	hero_ship.add_child(adapter)
	landing_gear = StageArt.landing_gear(adapter, selected)
	landing_height = float(landing_gear.get_meta("height")) * adapter.global_basis.y.length()
	var parked := hero_ship.get_child(0).material_override as ShaderMaterial
	parked.set_shader_parameter("berthed", true)
	parked.set_shader_parameter("lamp_power", 0.46)
	Cine.skin(landing_gear, surface)
	landing_shadow = StageArt.shadow(set_pieces, pad, Vector2(1, 1))
	landing_shadow.material_override = landing_shadow.material_override.duplicate()
	landing_shadow.rotation.y = hero_ship.rotation.y

	dock_guest = StageCrew.actor(set_pieces, cloth, 0, StageCrew.Pose.GREET, Vector3(4.21, 0, 8.19), 0.59, 0.96)
	StageCrew.actor(set_pieces, cloth, 3, StageCrew.Pose.WAIT, Vector3(6.38, 0, 8.62), 0.76, 1.03)
	StageCrew.actor(set_pieces, cloth, 2, StageCrew.Pose.LOOK_UP, Vector3(7.24, 0, 8.21), 0.66, 0.89)
	StageCrew.actor(set_pieces, cloth, 7, StageCrew.Pose.WAIT, Vector3(7.8, 0, 8.83), 0.52)
	StageCrew.actor(set_pieces, cloth, 4, StageCrew.Pose.GREET, Vector3(8.59, 0, 8.08), 0.91, 0.94)
	humanoid_greeter = _model("hangar_humanoid_bot", "ground", Vector3(10.11, 0, 8.72), 0, 0.64)
	humanoid_wave_arm = StageArt.robot_arm(humanoid_greeter, true)
	forearm = humanoid_wave_arm.get_node("Forearm")
	palm = forearm.get_node("Palm")
	Cine.skin(humanoid_wave_arm, surface)
	StageArt.shadow(set_pieces, humanoid_greeter.position, Vector2(1.23, 1.15))
	from = Vector3(7.6, 5.2, 28)
	to = Vector3(2.8, 3.6, 22)
	focus = Vector3(1.55, 2.9, -0.3)

func _stage_promenade(selected: String) -> void:
	_model("astra_promenade_dome", "ground", Vector3.ZERO, 0)
	Reunion.pressure_wall(set_pieces)
	# The floor in station_equipment.py is centered on Blender Y=2 (Godot
	# Z=-2), extending to the spectators and rails inside the brass inlays.
	Cine.floor_slab(set_pieces, Vector3(0, GALLERY + 0.003, -2), Vector2(24.81, 41.92), DECK_PBR, 0.86)
	StageArt.shadow(set_pieces, Vector3(0, GALLERY, -12), Vector2(3.3, 3.3), 0.72)
	for at: Vector3 in [Vector3(-10.8, 0, -16.2), Vector3(-8.2, 0, -19.1), Vector3(-2.4, 0, -18.4),
			Vector3(4.1, 0, -16.6), Vector3(8.6, 0, -19.3)]:
		var box := StageArt.fitting(set_pieces, "herbarium", StageArt.planter)
		box.position = at + Vector3.UP * GALLERY
		box.scale = Vector3(1.26, 1.31 + 0.27 * sin(at.x), 1.68)
		box.rotation.y = PI if at.x < -4.0 else 0.0
		box.material_override = surface
		box.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		StageArt.shadow(set_pieces, box.position, Vector2(1.68, 1.01))
	StageCrew.actor(set_pieces, cloth, 1, StageCrew.Pose.LOOK_UP, Vector3(-5.3, GALLERY, -18.7), -0.14, 1.05)
	StageCrew.actor(set_pieces, cloth, 0, StageCrew.Pose.WAIT, Vector3(-4.56, GALLERY, -18.6), 0.12, 0.96)
	StageCrew.actor(set_pieces, cloth, 5, StageCrew.Pose.WAIT, Vector3(-11.78, GALLERY, -20.6), -0.5, 0.98)
	StageCrew.actor(set_pieces, cloth, 3, StageCrew.Pose.LOOK_UP, Vector3(-11.14, GALLERY, -20.3), -0.08, 0.90)
	StageCrew.actor(set_pieces, cloth, 2, StageCrew.Pose.GREET, Vector3(1.45, GALLERY, -20.7), 0.28)
	StageCrew.actor(set_pieces, cloth, 6, StageCrew.Pose.WAIT, Vector3(2.31, GALLERY, -20.4), 0.7, 0.91)

	var overhead := OmniLight3D.new()
	overhead.position = Vector3(-5.4, 5.4, -15)
	overhead.omni_range = 14.0
	overhead.light_color = Color("#ffdfc5")
	overhead.light_energy = 1.45
	set_pieces.add_child(overhead)
	for i in 3:
		var hull_name := selected if i == 0 else ("hawk" if i == 1 else "intro_cruiser")
		var ship := _model(hull_name, "fleet", Vector3(-36 - i * 35, 7.34 + i * 3.54, -90 - i * 37),
				32 if i == 2 else 10.5, -1.86, player_primary)
		ship.rotation.z = 0.25 if i < 2 else 0.06
		_attach_plume(ship, hull_name, 7.2 if i == 2 else 3.9)
		promenade_ships.append(ship)
	from = Vector3(-8.47, 2.17, -7.92)
	to = Vector3(-5.91, 2.22, -10.88)
	focus = Vector3(-3.4, 1.48, -23.54)

func _land() -> void:
	var settle := smoothstep(0, 3.35, elapsed)
	var clearance := 3.4 * (1.0 - settle)
	hero_ship.position.y = landing_height + clearance
	StageArt.gear_extension(landing_gear, 1.0, clearance)
	var radius: float = DOCK_SPAN[hero_ship.get_meta("player_hull")] * (0.62 - 0.15 * settle)
	landing_shadow.scale = Vector3(radius, 1, radius * 1.17)
	landing_shadow.material_override.set_shader_parameter("density", 0.23 + 0.46 * settle)

	# The palm punctuates the two knocks before the arm folds to rest.
	var wave := smoothstep(0.0, 0.32, elapsed) * (1.0 - smoothstep(1.16, 2.31, elapsed))
	var twist := sin(TAU * (elapsed - 0.04) / 0.72) * (1.0 - smoothstep(0.7, 1.53, elapsed))
	humanoid_wave_arm.rotation.z = -0.46 + 1.24 * wave
	forearm.rotation.x = -1.89 + 1.74 * wave
	forearm.rotation.z = -0.31 * wave
	palm.rotation.z = 0.51 * twist

func advance(delta: float) -> void:
	elapsed += delta
	for jets in gas_jets:
		StationHangar.set_exhaust(jets, 0.82 if shot == "flyby" else 0.53, elapsed)
	var duration := 11.18 if shot == "armada" else (7.89 if shot == "promenade" else 6.2)
	var t := smoothstep(0, duration, elapsed) * (0.62 if reduced else 1.0)
	camera.position = from.lerp(to, t)
	var aim := focus
	match shot:
		"armada":
			hero_ship.position.z -= delta * 1.68
			flagship.position.z -= delta * 1.24
			for ship in wingmen:
				ship.position.z -= delta * 1.28
			camera.position.z -= elapsed * 1.28
			aim.z -= elapsed * 1.28
		"flyby":
			hero_ship.position.z -= delta * 19.0
			for wing in wingmen:
				wing.position.z -= delta * 19.0
			camera.position.z -= elapsed * 19.0
			aim.z -= elapsed * 19.0
		"touchdown":
			_land()
			aim = focus.lerp(Vector3(2.05, 2.27, 1.4), t)
		"promenade":
			for i in promenade_ships.size():
				var ship := promenade_ships[i]
				ship.position -= ship.basis.z.normalized() * (13.4 + i * 1.27) * delta
	camera.look_at(aim)
