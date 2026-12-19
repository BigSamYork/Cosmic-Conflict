extends Node3D

## High-tier fittings live in station coordinates, never on the shared
## cinematic terminal or the gameplay fleet materials.
const APRON := preload("res://assets/textures/intro_apron_pbr.png")
const DECK := preload("res://shaders/workshop_deck.gdshader")
const FILM := preload("res://shaders/hangar_film.gdshader")
const IRON := IndustrialArt.IRON
const STEEL := IndustrialArt.STEEL
const ALLOY := IndustrialArt.ALLOY
const DARK := IndustrialArt.SEAL
const AMBER := IndustrialArt.SAFETY
const Nightbloom := preload("res://scripts/nightbloom.gd")
const RescueYard := preload("res://scripts/rescue_yard.gd")
const Interior := preload("res://scripts/port_interior.gd")

var lamps: Array[SpotLight3D] = []
var casters: Array[MeshInstance3D] = []
var metal := ShaderMaterial.new()
var runway_film: ShaderMaterial
var bloom: Nightbloom
var district: RescueYard
var interior: Interior

func build(station: StationHangar) -> void:
	name = "AstraWorkshop"
	bloom = station.bloom
	district = station.architecture.district
	interior = station.architecture.interior
	if bloom != null:
		metal = bloom.lining
	elif interior != null:
		metal = interior.lining
	else:
		metal.shader = preload("res://shaders/workshop_metal.gdshader")
		metal.set_shader_parameter("wear_map", FleetArt.HULL_GRIME)
	runway_film = _surface(FILM)
	var lamp_y := 32.53 if interior != null else 40.70
	for side: float in [-1, 1]:
		var tint := (station.architecture.port_light if side < 0 else station.architecture.starboard_light).lerp(Color.WHITE, 0.38)
		for i in StationHangar.REPAIR_SLIPS.size():
			var pad: Vector3 = StationHangar.REPAIR_SLIPS[i].pos
			pad.x *= side
			_deck(pad, Vector2(26.96, 33.94))
			var ceiling_z: float = [190.5, 125.5, 76.0, 26.5][i]
			var mount := Vector3(68 * side, 13.87, ceiling_z) if i == 0 else Vector3(52 * side, lamp_y, ceiling_z)
			_flood(mount, pad, tint)
			_gallery(side, pad.z, i + 1, tint)
		for rack: Vector3 in StationHangar.AFT_RACKS:
			_deck(Vector3(side * rack.x, rack.y, rack.z), Vector2(16.58, 26.5))
		_flood(Vector3(52 * side, lamp_y, -56), Vector3(29 * side, -6, -56), tint)
		_gallery(side, -60.0, 5, tint)
		_gallery(side, -111.0, 6, tint)
		_pipe_runs(side)
	if interior == null:
		_ceiling()
	for mi: MeshInstance3D in station.find_children("*", "MeshInstance3D", true, false):
		if mi.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF or mi.mesh == null:
			continue
		if mi.material_override not in [FleetArt.scenery, FleetArt.hull_material, station.bay_clean, station.bay_worn]:
			continue
		# Avoid redrawing the whole ring and hundreds of tiny fasteners per shadow map.
		if mi.name not in [&"astra_terminal", &"SteelPiers", &"PortSuperstructure"] and mi.get_aabb().get_longest_axis_size() > 0.54:
			casters.append(mi)

func set_active(active: bool, runway: ShaderMaterial) -> void:
	visible = active
	runway.next_pass = runway_film if active else null
	for spot in lamps:
		spot.shadow_enabled = active
	for mi in casters:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if active else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func _surface(shader: Shader) -> ShaderMaterial:
	var mat := ShaderMaterial.new()
	mat.shader = shader
	mat.set_shader_parameter("apron", APRON)
	mat.set_shader_parameter("wear_map", FleetArt.HULL_GRIME)
	return mat

func _deck(p: Vector3, size: Vector2) -> void:
	var plate := MeshInstance3D.new()
	plate.name = "WorkDeck"
	var surface := PlaneMesh.new()
	surface.size = size
	plate.mesh = surface
	plate.position = p + Vector3.UP * 0.005
	plate.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var mat := _surface(DECK)
	if bloom != null:
		bloom.coat_deck(mat)
	elif district != null:
		district.coat_deck(mat)
	elif interior != null:
		interior.coat_deck(mat)
	if interior != null:
		mat.set_shader_parameter("hall_lights", interior.hall_lights)
	mat.set_shader_parameter("center", p)
	mat.set_shader_parameter("half_size", size * 0.5)
	var film := _surface(FILM)
	film.set_shader_parameter("offset", Vector2(p.x, p.z))
	mat.next_pass = film
	plate.material_override = mat
	add_child(plate)

func _flood(mount: Vector3, target: Vector3, tint: Color) -> void:
	var kit := IndustrialArt.new()
	var pivot := Vector3.DOWN * 1.1
	var direction := (mount + pivot).direction_to(target)
	var aim := Basis.looking_at(direction, Vector3.UP)
	kit.box(Vector3.ZERO, Vector3(1.18, 0.23, 3.36), IRON, 0.04)
	for z: float in [-1.36, 1.36]:
		kit.rail(Vector3(0, 0, z), pivot + Vector3.BACK * z, Vector2(0.19, 0.2), IRON)
	kit.rod(pivot + aim.x * 1.66, pivot - aim.x * 1.66, 0.13, ALLOY, STEEL, 12)
	kit.box(pivot, Vector3(3.08, 1.58, 0.54), DARK, 0.10, aim)
	for x: float in [-1.48, 1.48]:
		kit.box(pivot + aim.x * x, Vector3(0.17, 1.64, 0.61), AMBER, 0.04, aim)
	for i in 4:
		var seat := pivot + aim.y * ((i - 1.5) * 0.36)
		kit.box(seat + direction * 0.29, Vector3(2.78, 0.26, 0.075), tint, 0.015, aim, IndustrialArt.LIGHT)
		kit.box(seat - direction * 0.31, Vector3(2.77, 0.08, 0.16), IRON, 0.01, aim, STEEL)
	var bank := kit.instance(metal)
	bank.name = "FloodBank"
	bank.position = mount
	add_child(bank)
	var lamp := SpotLight3D.new()
	lamp.position = mount + pivot + direction * 0.38
	lamp.basis = aim
	lamp.light_color = tint
	lamp.light_energy = 4.6 if RenderingServer.get_current_rendering_method() == "gl_compatibility" else 10.0
	lamp.spot_range = lamp.position.distance_to(target) + 21.0
	lamp.spot_angle = 34.0 if mount.y < 20.0 else 28.0
	lamp.spot_angle_attenuation = 1.2
	lamp.spot_attenuation = 0.32
	lamp.shadow_bias = 0.045
	lamp.shadow_normal_bias = 0.8
	lamp.shadow_blur = 1.6
	lamp.distance_fade_enabled = true
	lamp.distance_fade_begin = 118.0
	lamp.distance_fade_shadow = 69.0
	lamp.distance_fade_length = 24.0
	add_child(lamp)
	lamps.append(lamp)

func _ceiling() -> void:
	var kit := IndustrialArt.new()
	for i in 18:
		var z := 142.0 - 16.5 * i
		for x: float in [-52, -26, 26, 52]:
			var p := Vector3(x, 40.65, z)
			for s: float in [-1, 1]:
				kit.box(p + Vector3.RIGHT * s * 0.58, Vector3(0.15, 0.53, 8.7), IRON, 0.025)
			var tint := Color("#bceaff") if x < 0 else Color("#ffdaab")
			for k in 4:
				kit.box(p + Vector3.BACK * (k - 1.5) * 2.1, Vector3(0.85, 0.12, 1.94), tint, 0, Basis.IDENTITY, IndustrialArt.LIGHT)
		if i % 3 == 1:
			for s: float in [-1, 1]:
				kit.rail(Vector3(6.5 * s, 41.5, z), Vector3(6.5 * s, 36.2, z), Vector2(0.23, 0.23), ALLOY)
				kit.rail(Vector3(6.5 * s, 36.2, z), Vector3(10.8 * s, 41.4, z), Vector2(0.19, 0.19), IRON)
			kit.box(Vector3(0, 36.2, z), Vector3(15.6, 0.62, 1.1), IRON, 0.05)
			for k in 6:
				var p := Vector3((k - 2.5) * 2.46, 35.87, z)
				kit.box(p, Vector3(2.21, 0.22, 1.12), Color("#d3f4ff"), 0.025, Basis.IDENTITY, IndustrialArt.LIGHT)
	var raft := kit.instance(metal)
	raft.name = "CeilingLouvres"
	add_child(raft)

func _pipe_runs(side: float) -> void:
	var kit := IndustrialArt.new()
	for i in 3:
		var x := side * (76.4 + 0.83 * i)
		var y := 10.55 + i * 0.71
		var color: Color = [Color("#884029"), ALLOY, IRON][i]
		var r := 0.46 if i == 0 else 0.29
		kit.rod(Vector3(x, y, -147), Vector3(x, y, 145), r, color, STEEL, 12)
		for j in 18:
			var joint := Vector3(x, y, 142.0 - j * 16.5)
			kit.rod(joint - Vector3.BACK * 0.19, joint + Vector3.BACK * 0.19, r + 0.087, DARK, STEEL, 12)
			kit.rod(joint, joint + Vector3.BACK * 0.094, r + 0.105, AMBER, STEEL, 12)
			if i == 0:
				kit.box(Vector3(78.5 * side, 9.94, joint.z), Vector3(5.0, 0.32, 0.41), IRON, 0.04)
				kit.rail(Vector3(x, 9.94, joint.z), Vector3(side * 81.4, 6.25, joint.z), Vector2(0.19, 0.27), IRON)
	var pipes := kit.instance(metal)
	pipes.name = "CoolantMains"
	add_child(pipes)

func _gallery(side: float, z: float, number: int, tint: Color) -> void:
	var kit := IndustrialArt.new()
	kit.box(Vector3.ZERO, Vector3(11.8, 5.75, 0.58), DARK, 0.11)
	kit.box(Vector3(0, 0, 0.32), Vector3(11.35, 5.3, 0.16), Color("#374e5b"), 0.035)
	for s: float in [-1, 1]:
		kit.box(Vector3(s * 5.42, 0, 0.47), Vector3(0.29, 5.22, 0.16), AMBER, 0.023)
		kit.box(Vector3(0, 2.72 * s, 0.59), Vector3(11.8, 0.32, 1.35), IRON, 0.036)
		kit.box(Vector3(0, 2.62 * s, 1.24), Vector3(10.9, 0.13, 0.11), tint, 0, Basis.IDENTITY, IndustrialArt.LIGHT)
		kit.box(Vector3(s * 4.8, 0, -1.95), Vector3(0.47, 5.4, 3.9), IRON, 0.035)
	var plaque := kit.instance(metal)
	plaque.name = "BaySign"
	plaque.rotation.y = -side * PI * 0.5
	plaque.position = Vector3(side * 77.8, 3.6, z)
	add_child(plaque)
	var id := Label3D.new()
	id.text = "%s 0%d" % ["P" if side < 0 else "S", number]
	id.font_size = 112
	id.pixel_size = 0.042
	id.outline_size = 0
	id.position = Vector3.BACK * 0.425
	id.modulate = tint
	id.alpha_cut = Label3D.ALPHA_CUT_DISCARD
	id.double_sided = false
	plaque.add_child(id)
