class_name StationHangar
extends Node3D

const SCAR_SHADER := preload("res://shaders/impact_scar.gdshader")
const REPAIR_SLIPS := [
	{"pos": Vector3(34.0, -9.2, 192.0), "hull": "escort", "scale": 1.32, "cut": 1.65, "roll": 0.22, "yaw": 0.28, "weld": true},
	{"pos": Vector3(29.5, -8.2, 146.0), "hull": "strike", "scale": 1.65, "cut": 1.45, "roll": -0.25, "yaw": -0.32, "weld": true},
	{"pos": Vector3(34.5, -7.2, 102.0), "hull": "bastion", "scale": 1.85, "cut": 1.25, "roll": 0.19, "yaw": 0.24, "weld": false},
	{"pos": Vector3(28.5, -7.2, 58.0), "hull": "escort", "scale": 1.25, "cut": 1.55, "roll": -0.26, "yaw": 0.34, "weld": true},
	{"pos": Vector3(32.5, -7.2, 20.0), "hull": "titan", "scale": 1.80, "cut": 1.15, "roll": 0.20, "yaw": -0.26, "weld": false},
]

var parked_ships: Array[Node3D] = []
var repair_ships: Array[Node3D] = []
var hangar_lights: Array[OmniLight3D] = []
var weld_arcs: Array[Dictionary] = []
var radar_domes: Array[Node3D] = []
var marine_radars: Array[Node3D] = []
var gun_heads: Array[Node3D] = []
var lifts: Array[AnimationPlayer] = []
var age: float = 0.0
static var reduced_effects: bool = false
static var split_mesh_cache: Dictionary = {}

func _ready() -> void:
	add_child(EncounterArt.station())
	var factories: Array[Callable] = [EncounterArt.light_fighter, EncounterArt.strike_fighter, EncounterArt.delta_fighter, EncounterArt.escort_gunship]
	for side in [-1.0, 1.0]:
		for row in range(4):
			var design: int = (row + (1 if side > 0 else 0)) % factories.size()
			var ship: Node3D = factories[design].call()
			ship.get_child(0).set_instance_shader_parameter("parked", true)
			ship.name = "ParkedShip%d" % parked_ships.size()
			ship.set_meta("design", design)
			var bay: Vector3 = EncounterArt.PARKING_BAYS[row]
			ship.position = Vector3(side * bay.x, bay.y, bay.z)
			ship.rotation.y = side * PI * 0.1
			ship.add_child(FleetArt.model("landing_gear", "ground"))
			add_child(ship)
			parked_ships.append(ship)

		# Populate active drydock repair slips along the landing corridor (z = +192 down to +20)
		for idx in range(REPAIR_SLIPS.size()):
			_build_repair_slip(side, idx, REPAIR_SLIPS[idx])

		# Multi-bay overhead concourse OmniLight3D point lights + glowing lamp pods
		for z_bay: float in [192.0, 136.0, 80.0, 24.0, -38.0, -102.0]:
			var warm_side: bool = (side > 0.0) != (int(absf(z_bay)) % 2 == 1)
			var tint := Color("#ffae5c") if warm_side else Color("#72dcff")
			var y_lamp := 12.5 if z_bay > 154.0 else 25.5
			_add_point_light(Vector3(side * 42.0, y_lamp, z_bay), tint, 3.2, 68.0, true)

		# Overhead animated cargo gantries spanning both the forward repair bays and aft overhaul hall
		var gantry_zs: Array[float] = [132.0, 44.0, -56.0]
		for idx_g in range(3):
			var gz: float = gantry_zs[idx_g]
			var hoist := SurfaceRig.model("cargo_gantry")
			hoist.position = Vector3(side * 35.0, 24.5, gz + (8.0 if side < 0.0 else 0.0))
			add_child(hoist)
			lifts.append(SurfaceRig.start(hoist, &"Transfer", idx_g * 1.4 + (2.1 if side < 0.0 else 0.0)))

	# Outer 384 m docking ring defenses & rotating radar arrays at z = +226..+232
	for i in range(6):
		var angle: float = i * TAU / 6 + PI / 12
		var mount := Node3D.new()
		mount.position = Vector3(cos(angle) * 188.0, 6.0 + sin(angle) * 188.0, 232.0)
		mount.rotation.z = angle - PI / 2
		add_child(mount)
		var pedestal := FleetArt.model("radar_pedestal", "ground")
		pedestal.scale = Vector3(0.95, 0.34, 0.95)
		mount.add_child(pedestal)
		var scanner := FleetArt.model("survey_dish", "ground")
		scanner.position.y = 4.4
		mount.add_child(scanner)
		radar_domes.append(scanner)
	for i in range(4):
		var angle: float = i * TAU / 4
		var mount := Node3D.new()
		mount.position = Vector3(cos(angle) * 186.0, 6.0 + sin(angle) * 186.0, 226.0)
		mount.rotation.z = angle - PI / 2
		add_child(mount)
		mount.add_child(EncounterArt.radar_mast(15.0, false))
		for level in range(2):
			var scanner := FleetArt.model("fleet_dish", "ground")
			scanner.scale = Vector3.ONE * (0.61 if level == 0 else 0.78)
			scanner.position = Vector3(2.5 if level == 0 else 0.0, 8.0 if level == 0 else 15.0, 0)
			mount.add_child(scanner)
			marine_radars.append(scanner)
	for i in range(8):
		var angle: float = (i + 0.25) * TAU / 8
		var mount := Node3D.new()
		mount.position = Vector3(cos(angle) * 168.0, 6.0 + sin(angle) * 168.0, 226.0)
		mount.rotation.x = PI * 0.5
		add_child(mount)
		mount.add_child(VectorArt.turret_base())
		var head: Node3D = VectorArt.turret_head()
		head.position.y = 2
		mount.add_child(head)
		gun_heads.append(head)
	advance(0.0)

func _add_point_light(at: Vector3, tint: Color, energy: float, radius: float, fixture: bool = false) -> OmniLight3D:
	var light := OmniLight3D.new()
	light.position = at
	light.light_color = tint
	light.light_energy = energy
	light.omni_range = radius
	light.omni_attenuation = 1.15
	light.shadow_enabled = false
	add_child(light)
	hangar_lights.append(light)
	if fixture:
		var pod := MeshInstance3D.new()
		var bulb := SphereMesh.new()
		bulb.radius = 0.85
		bulb.height = 1.25
		var mat := StandardMaterial3D.new()
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.albedo_color = tint.lightened(0.45)
		bulb.material = mat
		pod.mesh = bulb
		pod.position = at + Vector3(0, 0.35, 0)
		pod.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(pod)
	return light

static func _sever_hull_mesh(hull_id: String, cut_side: float, cut_x: float) -> Array[ArrayMesh]:
	var key := "%s:%.1f:%.2f" % [hull_id, cut_side, cut_x]
	if split_mesh_cache.has(key):
		return split_mesh_cache[key]
	var source := FleetArt.mesh_for(hull_id, "fleet")
	var arrays := source.surface_get_arrays(0)
	var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var body_idx := PackedInt32Array()
	var wing_idx := PackedInt32Array()
	for i in range(0, indices.size(), 3):
		var a := indices[i]
		var b := indices[i + 1]
		var c := indices[i + 2]
		var centroid := (vertices[a] + vertices[b] + vertices[c]) / 3.0
		var plane := cut_x + 0.22 * sin(centroid.z * 2.9) - 0.08 * centroid.z
		if centroid.x * cut_side > plane:
			wing_idx.append_array([a, b, c])
		else:
			body_idx.append_array([a, b, c])
	var body_mesh := ArrayMesh.new()
	var body_arrays := arrays.duplicate()
	body_arrays[Mesh.ARRAY_INDEX] = body_idx
	body_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, body_arrays)

	var wing_mesh := ArrayMesh.new()
	if wing_idx.size() >= 3:
		var wing_arrays := arrays.duplicate()
		wing_arrays[Mesh.ARRAY_INDEX] = wing_idx
		wing_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, wing_arrays)
	var pair: Array[ArrayMesh] = [body_mesh, wing_mesh]
	split_mesh_cache[key] = pair
	return pair

func _apply_battle_scars(surface: MeshInstance3D, seed_offset: float) -> void:
	var scar := ShaderMaterial.new()
	scar.shader = SCAR_SHADER
	var bounds := surface.mesh.get_aabb()
	var c := bounds.get_center()
	var s := bounds.size * 0.28
	var strikes := PackedVector4Array([
		Vector4(c.x - s.x * 0.5, c.y + s.y * 0.35, c.z - s.z * 0.3, maxf(1.4, s.length() * 0.34)),
		Vector4(c.x + s.x * 0.4, c.y + s.y * 0.25, c.z + s.z * 0.25, maxf(1.2, s.length() * 0.28)),
		Vector4(c.x + sin(seed_offset) * s.x * 0.3, c.y + s.y * 0.4, c.z, maxf(1.1, s.length() * 0.24)),
	])
	var axes := PackedVector3Array([
		Vector3(0.35, 0.82, -0.45).normalized(),
		Vector3(-0.42, 0.78, 0.46).normalized(),
		Vector3(0.15, 0.94, 0.31).normalized(),
	])
	scar.set_shader_parameter("strikes", strikes)
	scar.set_shader_parameter("axes", axes)
	surface.material_overlay = scar

func _build_repair_slip(side: float, idx: int, spec: Dictionary) -> void:
	var hull_id: String = spec["hull"]
	var cut_side := 1.0 if (idx % 2 == 0) else -1.0
	var cut_x: float = spec["cut"]
	var meshes := _sever_hull_mesh(hull_id, cut_side, cut_x)

	var bay_pos: Vector3 = spec["pos"]
	var slip := Node3D.new()
	slip.name = "RepairBay_%s_%d" % ["Port" if side < 0 else "Stbd", idx]
	slip.position = Vector3(side * bay_pos.x, bay_pos.y, bay_pos.z)
	add_child(slip)

	# 1. Broken & battle-damaged ship up on angled hydraulic repair jacks (unobstructed to landing pilot!)
	var hull_scale: float = float(spec.get("scale", 1.0))
	var craft := Node3D.new()
	craft.name = "DamagedShip_%s_%d" % [hull_id, repair_ships.size()]
	craft.position = Vector3(0, 2.1, 0)
	craft.scale = Vector3.ONE * hull_scale
	craft.rotation = Vector3(0.08 if idx % 2 == 0 else -0.05, side * float(spec["yaw"]), side * float(spec["roll"]))
	var body_inst := MeshInstance3D.new()
	body_inst.mesh = meshes[0]
	body_inst.material_override = FleetArt.hull_material
	body_inst.set_instance_shader_parameter(&"parked", true)
	body_inst.set_instance_shader_parameter(&"weathered", true)
	body_inst.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_apply_battle_scars(body_inst, idx * 3.7 + side)
	craft.add_child(body_inst)
	craft.add_child(FleetArt.model("landing_gear", "ground"))

	# Exposed internal structural spars & glowing severed conduits protruding from the torn wing root!
	var breach_rig := GeometryBatch.new()
	for r_i in range(4):
		var z_off := -1.2 + r_i * 0.82
		var root_pt := Vector3(cut_side * (cut_x - 0.35), 0.12 * (r_i % 2), z_off)
		var tip_pt := root_pt + Vector3(cut_side * (1.15 + 0.42 * (r_i % 2)), -0.18 + 0.16 * r_i, 0.18)
		breach_rig.box((root_pt + tip_pt) * 0.5, Vector3(1.05, 0.18, 0.20), Color("#26313a"), Color("#ff8a36") if r_i % 2 == 0 else Color("#6e818d"))
		breach_rig.line(root_pt, tip_pt + Vector3(cut_side * 0.35, -0.1, 0), Color("#ff9642") if r_i == 1 else Color("#7cd8f5"))
	craft.add_child(breach_rig.build())
	slip.add_child(craft)
	repair_ships.append(craft)

	# 2. Severed wing / nacelle section resting nearby on an inboard deck repair dolly!
	if meshes[1].get_surface_count() > 0:
		var dolly := GeometryBatch.new()
		var dolly_x := -side * 5.2
		dolly.box(Vector3(dolly_x, -0.65, 5.8), Vector3(4.6, 0.55, 5.8), Color("#2d3c47"), Color("#f0aa48"))
		slip.add_child(dolly.build())
		var severed := MeshInstance3D.new()
		severed.mesh = meshes[1]
		severed.material_override = FleetArt.hull_material
		severed.set_instance_shader_parameter(&"parked", true)
		severed.set_instance_shader_parameter(&"weathered", true)
		severed.scale = Vector3.ONE * hull_scale
		severed.position = Vector3(dolly_x - cut_side * cut_x * hull_scale, 0.05, 5.8)
		severed.rotation = Vector3(0.10, 0.35 * side, -0.22 * cut_side)
		severed.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		slip.add_child(severed)

	# 3. Repair scaffold frame & work stand on the OUTBOARD flank so pilot's sightline is 100% clear!
	var scaffold := GeometryBatch.new()
	var sc_x := side * 7.6
	scaffold.box(Vector3(sc_x, 1.4, -1.5), Vector3(2.2, 4.8, 8.2), Color("#324452"), Color("#638294"))
	scaffold.box(Vector3(sc_x, 3.9, -1.5), Vector3(2.8, 0.25, 8.6), Color("#e69c45"))
	slip.add_child(scaffold.build())

	# 4. Dedicated deck-level flood OmniLight3D illuminating every damaged hull along the landing path!
	_add_point_light(
		slip.position + Vector3(-side * 6.5, 4.8, 4.2),
		Color("#ffbe78") if side > 0 else Color("#8ae0ff"),
		2.85,
		42.0,
		true
	)

	# 5. Active blue-white arc-welding point light & spark shower on repair bays 1 & 3!
	if bool(spec["weld"]):
		var weld_local := Vector3(cut_side * (cut_x + 0.15), 0.35, -0.3)
		var weld_world := slip.position + craft.position + craft.basis * weld_local
		var arc_light := _add_point_light(weld_world, Color("#96ecff"), 2.4, 28.0, false)
		var spark_burst := Node3D.new()
		spark_burst.position = weld_world
		var rays := PackedVector3Array()
		for s_i in range(10):
			var ang_s := s_i * TAU / 10.0
			rays.append(Vector3.ZERO)
			rays.append(Vector3(cos(ang_s) * 1.15, sin(ang_s * 1.7) * 0.95 - 0.25, sin(ang_s) * 1.15))
		spark_burst.add_child(VectorArt.lines(rays, Color("#c8f6ff")))
		add_child(spark_burst)
		weld_arcs.append({"light": arc_light, "sparks": spark_burst, "phase": idx * 2.3 + (0.0 if side < 0 else 1.7)})

func advance(delta: float) -> void:
	age += delta
	for lift in lifts:
		lift.advance(delta)
	for i in range(radar_domes.size()):
		radar_domes[i].rotation.y = age * (0.55 + i * 0.07)
	for i in range(marine_radars.size()):
		marine_radars[i].rotation.y = age * (1.0 if i % 2 == 0 else -0.7) + i
	for i in range(gun_heads.size()):
		gun_heads[i].rotation = Vector3(0.85 + sin(age * 0.35 + i) * 0.25, sin(age * 0.25 + i) * 0.8, 0)
	for arc in weld_arcs:
		var lamp: OmniLight3D = arc["light"]
		var sparks: Node3D = arc["sparks"]
		var p: float = arc["phase"]
		if reduced_effects:
			lamp.light_energy = 1.1
			sparks.hide()
		else:
			var pulse := sin(age * 19.0 + p) * cos(age * 31.0 - p * 1.4)
			var active_arc := smoothstep(0.05, 0.55, pulse)
			lamp.light_energy = 0.35 + 2.85 * active_arc
			sparks.visible = active_arc > 0.28
			sparks.rotation = Vector3(age * 7.0 + p, age * 11.0, 0.0)
			sparks.scale = Vector3.ONE * (0.65 + 0.75 * active_arc)
