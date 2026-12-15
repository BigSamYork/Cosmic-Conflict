class_name StationHangar
extends Node3D

const SCAR_SHADER := preload("res://shaders/impact_scar.gdshader")
const OIL_SHADER := preload("res://shaders/oil_slick.gdshader")
const PLUME_SHADER := preload("res://shaders/engine_plume.gdshader")
const OIL_TEX := preload("res://assets/textures/hangar_oil_pool.png")
# Item 10 & Platform Alignment: 4 repair slips per side (8 total), centered 1-to-1 on the
# widened 24.4m x 30.4m steel platforms in astra_terminal.glb (y = exact top deck surface!).
const REPAIR_SLIPS := [
	{"pos": Vector3(38.5, -8.80, 188.0), "hull": "escort", "scale": 1.32, "cut": 1.65, "roll": 0.14, "yaw": 0.22, "weld": true},
	{"pos": Vector3(37.5, -8.00, 136.0), "hull": "strike", "scale": 1.55, "cut": 1.45, "roll": -0.15, "yaw": -0.24, "weld": true},
	{"pos": Vector3(38.5, -7.20, 84.0), "hull": "delta", "scale": 1.50, "cut": 1.25, "roll": 0.14, "yaw": 0.20, "weld": false},
	{"pos": Vector3(37.5, -7.20, 34.0), "hull": "escort", "scale": 1.28, "cut": 1.55, "roll": -0.15, "yaw": 0.24, "weld": true},
]

var parked_ships: Array[Node3D] = []
var repair_ships: Array[Node3D] = []
var hangar_lights: Array[OmniLight3D] = []
var high_accent_lights: Array[OmniLight3D] = []
var high_detail_nodes: Array[Node3D] = []
var runway_beacons: Array[OmniLight3D] = []
var weld_arcs: Array[Dictionary] = []
var oil_leaks: Array[Dictionary] = []
var scissor_lifts: Array[Dictionary] = []
var radar_domes: Array[Node3D] = []
var marine_radars: Array[Node3D] = []
var gun_heads: Array[Node3D] = []
var lifts: Array[AnimationPlayer] = []
var bridge_cranes: Array[Dictionary] = []
var repair_robots: Array[Dictionary] = []
var repair_drones: Array[Dictionary] = []
var traffic_ships: Array[Dictionary] = []
var humanoid_robot: Node3D
var humanoid_arm: Node3D
var humanoid_sparks: Node3D
var crane_cam_mount: Node3D
var player_berth_ship: Node3D
var player_berth_key: String = ""
var player_berth_half_extents := Vector3.ZERO
var docked_view_active: bool = false
var docked_session_start: float = 0.0
var age: float = 0.0
static var reduced_effects: bool = false
static var graphics_quality: int = 1
static var split_mesh_cache: Dictionary = {}
static var plume_mesh_cache: ArrayMesh

func _ready() -> void:
	add_child(EncounterArt.station())
	var factories: Array[Callable] = [EncounterArt.light_fighter, EncounterArt.strike_fighter, EncounterArt.delta_fighter, EncounterArt.escort_gunship]
	for side in [-1.0, 1.0]:
		for row in range(4):
			var design: int = (row + (1 if side > 0 else 0)) % factories.size()
			var ship: Node3D = factories[design].call()
			ship.get_child(0).set_instance_shader_parameter("parked", true)
			if row % 2 == 0:
				FleetArt.set_pristine(ship, true)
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
			var crane_spot := _add_point_light(Vector3(side * 35.0, 17.5, gz), Color("#ffe0a6"), 2.35, 38.0, false)
			high_accent_lights.append(crane_spot)

		# High-detail runway apron approach lights pulsing smoothly along the 400 m guideway
		for idx_r in range(5):
			var rz: float = 196.0 - idx_r * 58.0
			var beacon := _add_point_light(Vector3(side * 13.5, -22.5, rz), Color("#6effc8") if idx_r % 2 == 0 else Color("#6be0ff"), 1.75, 28.0, false)
			high_accent_lights.append(beacon)
			runway_beacons.append(beacon)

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
	_build_bridge_cranes()
	_build_floor_oil_pools()
	_build_flight_traffic()
	apply_graphics_quality(graphics_quality)
	advance(0.0)

func apply_graphics_quality(level: int) -> void:
	graphics_quality = clampi(level, 0, 2)
	reduced_effects = graphics_quality == 0
	for i in range(hangar_lights.size()):
		var lamp := hangar_lights[i]
		if high_accent_lights.has(lamp):
			lamp.visible = graphics_quality >= 2
		elif graphics_quality == 0:
			lamp.visible = (i % 4) == 0
		else:
			lamp.visible = true
	for detail_node in high_detail_nodes:
		if is_instance_valid(detail_node):
			detail_node.visible = graphics_quality >= 2
	for entry in traffic_ships:
		var line_plume: Node3D = entry["line_plume"]
		var glow_plume: Node3D = entry["glow_plume"]
		var glow_light: OmniLight3D = entry["glow_light"]
		line_plume.visible = graphics_quality < 2
		glow_plume.visible = graphics_quality >= 2
		glow_light.visible = graphics_quality >= 2 and docked_view_active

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

static func _make_weld_torch_cluster() -> Node3D:
	var cluster := Node3D.new()
	var core := MeshInstance3D.new()
	var sphere := SphereMesh.new()
	sphere.radius = 0.22
	sphere.height = 0.44
	var core_mat := StandardMaterial3D.new()
	core_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	core_mat.albedo_color = Color(0.88, 0.98, 1.0)
	sphere.material = core_mat
	core.mesh = sphere
	core.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	cluster.add_child(core)

	var cyan_rays := PackedVector3Array()
	var gold_slag := PackedVector3Array()
	for s_i in range(14):
		var ang := s_i * TAU / 14.0
		var dir_xz := Vector2(cos(ang), sin(ang)) * (0.45 + 0.35 * float(s_i % 3))
		cyan_rays.append(Vector3.ZERO)
		cyan_rays.append(Vector3(dir_xz.x * 0.85, 0.35 * sin(ang * 2.3), dir_xz.y * 0.85))
		var p1 := Vector3(dir_xz.x * 0.75, 0.22, dir_xz.y * 0.75)
		var p2 := Vector3(dir_xz.x * 1.55, -0.55, dir_xz.y * 1.55)
		var p3 := Vector3(dir_xz.x * 2.25, -1.85, dir_xz.y * 2.25)
		gold_slag.append_array([Vector3.ZERO, p1, p1, p2, p2, p3])
	cluster.add_child(VectorArt.lines(cyan_rays, Color("#c8f8ff")))
	cluster.add_child(VectorArt.lines(gold_slag, Color("#ffb84d")))
	return cluster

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

	# 1. Broken & battle-damaged ship seated centered & flush on the 24.4m x 30.4m platform top deck (y_local = 0.0)
	var hull_scale: float = float(spec.get("scale", 1.0))
	var gear_bottom_y: float = FleetArt.mesh_for("landing_gear", "ground").get_aabb().position.y
	var hull_bottom_y: float = meshes[0].get_aabb().position.y
	var seat_y: float = -minf(gear_bottom_y, hull_bottom_y) * hull_scale + 0.08
	var craft := Node3D.new()
	craft.name = "DamagedShip_%s_%d" % [hull_id, repair_ships.size()]
	craft.position = Vector3(0.0, seat_y, 0.0)
	craft.scale = Vector3.ONE * hull_scale
	craft.rotation = Vector3(0.04 if idx % 2 == 0 else -0.03, side * float(spec["yaw"]), side * float(spec["roll"]))
	var body_inst := MeshInstance3D.new()
	body_inst.mesh = meshes[0]
	body_inst.material_override = FleetArt.hull_material
	body_inst.set_instance_shader_parameter(&"parked", true)
	body_inst.set_instance_shader_parameter(&"weathered", true)
	body_inst.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_apply_battle_scars(body_inst, idx * 3.7 + side)
	craft.add_child(body_inst)
	craft.add_child(FleetArt.model("landing_gear", "ground"))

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

	# 2. Severed wing / nacelle section resting flush on an inboard deck repair dolly (y_local = 0.0..0.56, z = +7.2)
	if meshes[1].get_surface_count() > 0:
		var dolly := GeometryBatch.new()
		var dolly_x := -side * 5.0
		dolly.box(Vector3(dolly_x, 0.28, 7.2), Vector3(4.2, 0.56, 5.2), Color("#2d3c47"), Color("#f0aa48"))
		slip.add_child(dolly.build())
		var severed := MeshInstance3D.new()
		severed.mesh = meshes[1]
		severed.material_override = FleetArt.hull_material
		severed.set_instance_shader_parameter(&"parked", true)
		severed.set_instance_shader_parameter(&"weathered", true)
		severed.scale = Vector3.ONE * hull_scale
		var wing_min_y := meshes[1].get_aabb().position.y * hull_scale
		severed.position = Vector3(dolly_x - cut_side * cut_x * hull_scale, 0.62 - minf(0.0, wing_min_y), 7.2)
		severed.rotation = Vector3(0.06, 0.30 * side, -0.14 * cut_side)
		severed.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		slip.add_child(severed)

	# 3. Outboard work stand (z = -4.2) + FreeCAD pantograph hydraulic scissor lift (z = +3.2), both flush on y_local = 0.0!
	var scaffold := GeometryBatch.new()
	var sc_x := side * 7.2
	scaffold.box(Vector3(sc_x, 2.4, -4.2), Vector3(2.2, 4.8, 5.6), Color("#324452"), Color("#638294"))
	scaffold.box(Vector3(sc_x, 4.85, -4.2), Vector3(2.8, 0.25, 6.0), Color("#e69c45"))
	slip.add_child(scaffold.build())

	var s_lift := FleetArt.model("hangar_scissor_lift", "ground")
	s_lift.name = "ScissorLift"
	s_lift.position = Vector3(side * 7.2, 0.0, 3.2)
	slip.add_child(s_lift)
	scissor_lifts.append({"node": s_lift, "phase": idx * 1.3 + (0.9 if side > 0 else 0.0)})

	# 4. Dedicated deck-level flood OmniLight3D
	_add_point_light(
		slip.position + Vector3(-side * 6.5, 4.8, 4.2),
		Color("#ffbe78") if side > 0 else Color("#8ae0ff"),
		2.85,
		42.0,
		true
	)

	# 5. Multi-layer arc-welding point light & cascading molten slag sparks
	if bool(spec["weld"]):
		var weld_local := Vector3(cut_side * (cut_x + 0.15), 0.35, -0.3)
		var weld_world := slip.position + craft.position + craft.basis * weld_local
		var arc_light := _add_point_light(weld_world, Color("#96ecff"), 2.6, 30.0, false)
		var spark_burst := _make_weld_torch_cluster()
		spark_burst.position = weld_world
		add_child(spark_burst)
		weld_arcs.append({"light": arc_light, "sparks": spark_burst, "phase": idx * 2.3 + (0.0 if side < 0 else 1.7)})

	# 6. Detailed FreeCAD tracked welding robot + hovering drone (+ 1 bipedal humanoid robot on Port Slip 3!)
	_build_repair_crew(slip, side, idx, cut_side)

func _build_repair_crew(slip: Node3D, side: float, idx: int, cut_side: float) -> void:
	var bot_root := FleetArt.model("hangar_tracked_robot", "ground")
	var work_x: float = -side * 5.6
	bot_root.position = Vector3(work_x, 0.0, -3.4)
	slip.add_child(bot_root)

	var turret := Node3D.new()
	turret.position = Vector3(0, 1.02, 0.05)
	bot_root.add_child(turret)
	var head_geo := GeometryBatch.new()
	head_geo.box(Vector3(0, 0.38, 0), Vector3(1.06, 0.72, 1.12), Color("#d98f32"), Color("#ffc86b"))
	head_geo.box(Vector3(0, 0.52, -0.56), Vector3(0.78, 0.22, 0.14), Color("#63e6ff"), Color("#c8f8ff"))
	head_geo.box(Vector3(-0.34, 0.84, -0.22), Vector3(0.32, 0.20, 0.34), Color("#263844"), Color("#7df2ff"))
	turret.add_child(head_geo.build())

	var arm_pivot := Node3D.new()
	arm_pivot.position = Vector3(0.28 * side, 0.52, -0.28)
	turret.add_child(arm_pivot)
	var boom := GeometryBatch.new()
	boom.box(Vector3(0, 0.52, -0.68), Vector3(0.22, 0.22, 1.68), Color("#3c5260"), Color("#8fb2c4"))
	boom.box(Vector3(0, 0.86, -1.58), Vector3(0.18, 0.18, 1.28), Color("#e39b3b"), Color("#ffd27d"))
	boom.line(Vector3(0, 0.22, -0.35), Vector3(0, 0.72, -1.15), Color("#c99255"))
	boom.line(Vector3(0, 0.88, -2.18), Vector3(0, 0.88, -2.68), Color("#8cf0ff"))
	arm_pivot.add_child(boom.build())

	var torch_tip := _make_weld_torch_cluster()
	torch_tip.position = Vector3(0, 0.88, -2.62)
	torch_tip.scale = Vector3.ONE * 0.65
	arm_pivot.add_child(torch_tip)

	var base_yaw: float = -PI * 0.45 * side
	turret.rotation.y = base_yaw
	repair_robots.append({
		"root": bot_root,
		"turret": turret,
		"arm": arm_pivot,
		"sparks": torch_tip,
		"slip": slip,
		"base_pos": bot_root.position,
		"base_yaw": base_yaw,
		"phase": idx * 1.65 + (0.0 if side < 0.0 else 2.2)
	})

	if side < 0.0 and idx == 3 and humanoid_robot == null:
		humanoid_robot = FleetArt.model("hangar_humanoid_bot", "ground")
		humanoid_robot.name = "HumanoidRepairBot"
		humanoid_robot.position = Vector3(4.4, 0.0, 1.8)
		humanoid_robot.rotation.y = PI * 0.58
		slip.add_child(humanoid_robot)

		humanoid_arm = Node3D.new()
		humanoid_arm.position = Vector3(0.60, 2.06, 0.0)
		humanoid_robot.add_child(humanoid_arm)
		var r_arm := GeometryBatch.new()
		r_arm.limb(Vector3.ZERO, Vector3(0.06, -0.28, -0.46), 0.095, 0.085, Color("#5c7485"))
		r_arm.limb(Vector3(0.06, -0.28, -0.46), Vector3(-0.04, -0.14, -0.96), 0.082, 0.070, Color("#eba03f"))
		r_arm.line(Vector3(-0.04, -0.14, -0.96), Vector3(-0.04, -0.14, -1.32), Color("#8cf4ff"))
		humanoid_arm.add_child(r_arm.build())

		humanoid_sparks = _make_weld_torch_cluster()
		humanoid_sparks.position = Vector3(-0.04, -0.14, -1.32)
		humanoid_sparks.scale = Vector3.ONE * 0.52
		humanoid_arm.add_child(humanoid_sparks)

	var drone := Node3D.new()
	var hover_base := Vector3(cut_side * 1.2, 6.6, 0.6)
	drone.position = hover_base
	slip.add_child(drone)
	var drone_geo := GeometryBatch.new()
	drone_geo.box(Vector3.ZERO, Vector3(1.55, 0.44, 1.55), Color("#243845"), Color("#6de2ff"))
	drone_geo.box(Vector3(0, 0.28, 0), Vector3(0.92, 0.24, 0.92), Color("#eb9f3f"), Color("#ffd584"))
	for dx in [-0.92, 0.92]:
		for dz in [-0.92, 0.92]:
			drone_geo.box(Vector3(dx, -0.05, dz), Vector3(0.50, 0.18, 0.50), Color("#182630"), Color("#6cf0ff"))
	drone.add_child(drone_geo.build())

	var scan_beam := Node3D.new()
	var scan_lines := PackedVector3Array([
		Vector3.ZERO, Vector3(-1.1, -3.4, -0.6),
		Vector3.ZERO, Vector3(1.1, -3.4, -0.6),
		Vector3(-1.1, -3.4, -0.6), Vector3(1.1, -3.4, -0.6),
		Vector3.ZERO, Vector3(0.0, -3.5, 0.5)
	])
	scan_beam.add_child(VectorArt.lines(scan_lines, Color("#5ef2c8")))
	drone.add_child(scan_beam)
	repair_drones.append({
		"node": drone,
		"beam": scan_beam,
		"base": hover_base,
		"phase": idx * 2.1 + (1.3 if side > 0.0 else 0.0)
	})

func _build_floor_oil_pools() -> void:
	var pool_spots := [
		{"pos": Vector3(-24.5, -20.13, 33.0), "size": Vector2(8.6, 6.8), "drip_h": 12.2, "phase": 0.4},
		{"pos": Vector3(24.2, -20.13, 83.0), "size": Vector2(9.4, 7.2), "drip_h": 12.2, "phase": 1.9},
		{"pos": Vector3(-24.8, -20.13, 135.0), "size": Vector2(8.8, 6.5), "drip_h": 11.4, "phase": 3.1},
		{"pos": Vector3(25.0, -20.13, 187.0), "size": Vector2(9.2, 7.4), "drip_h": 10.6, "phase": 4.5},
		{"pos": Vector3(-8.5, -20.13, -16.0), "size": Vector2(7.6, 5.8), "drip_h": 6.4, "phase": 2.6},
	]
	var drop_sphere := SphereMesh.new()
	drop_sphere.radius = 0.09
	drop_sphere.height = 0.28
	var drop_mat := StandardMaterial3D.new()
	drop_mat.albedo_color = Color(0.04, 0.05, 0.07)
	drop_mat.metallic = 0.25
	drop_mat.roughness = 0.05
	drop_sphere.material = drop_mat

	for sp in pool_spots:
		var holder := Node3D.new()
		holder.position = sp["pos"]
		add_child(holder)
		high_detail_nodes.append(holder)

		var quad := QuadMesh.new()
		quad.size = sp["size"]
		quad.orientation = PlaneMesh.FACE_Y
		var mat := ShaderMaterial.new()
		mat.shader = OIL_SHADER
		mat.set_shader_parameter(&"oil_tex", OIL_TEX)
		var puddle := MeshInstance3D.new()
		puddle.mesh = quad
		puddle.material_override = mat
		puddle.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		holder.add_child(puddle)

		var drop := MeshInstance3D.new()
		drop.mesh = drop_sphere
		drop.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		holder.add_child(drop)

		oil_leaks.append({
			"holder": holder,
			"material": mat,
			"drop": drop,
			"drip_h": float(sp["drip_h"]),
			"phase": float(sp["phase"])
		})

func _build_bridge_cranes() -> void:
	var crane_bases: Array[float] = [96.0, 14.0, 174.0]
	for i in range(crane_bases.size()):
		var bridge := Node3D.new()
		bridge.name = "TravelingBridgeCrane_%d" % i
		bridge.position = Vector3(0.0, 23.4, crane_bases[i])
		add_child(bridge)

		var girder := GeometryBatch.new()
		girder.box(Vector3(0, 0.55, -1.45), Vector3(82.0, 1.20, 0.95), Color("#2d3e4a"), Color("#e39b3b"))
		girder.box(Vector3(0, 0.55, 1.45), Vector3(82.0, 1.20, 0.95), Color("#2d3e4a"), Color("#e39b3b"))
		for side in [-1.0, 1.0]:
			girder.box(Vector3(side * 40.5, 0.35, 0), Vector3(2.4, 1.75, 5.8), Color("#3b4f5e"), Color("#ffba5c"))
		for brace_i in range(-8, 9):
			var bx := float(brace_i) * 4.8
			girder.line(Vector3(bx - 2.4, 1.18, -1.45), Vector3(bx + 2.4, 1.18, 1.45), Color("#7fa2b5"))
			girder.line(Vector3(bx - 2.4, -0.05, -1.45), Vector3(bx + 2.4, -0.05, 1.45), Color("#597687"))
		bridge.add_child(girder.build())

		var hi_girder := GeometryBatch.new()
		hi_girder.line(Vector3(-39.5, 2.05, -1.85), Vector3(39.5, 2.05, -1.85), Color("#ffc46b"))
		for post_i in range(-10, 11):
			var px := float(post_i) * 3.9
			hi_girder.line(Vector3(px, 1.15, -1.85), Vector3(px, 2.05, -1.85), Color("#d98f32"))
			if post_i < 10:
				var mid_x := px + 1.95
				hi_girder.line(Vector3(px, -0.1, 1.85), Vector3(mid_x, -1.05, 1.85), Color("#455d6b"))
				hi_girder.line(Vector3(mid_x, -1.05, 1.85), Vector3(px + 3.9, -0.1, 1.85), Color("#455d6b"))
		var hi_girder_node := hi_girder.build()
		bridge.add_child(hi_girder_node)
		high_detail_nodes.append(hi_girder_node)

		var trolley := FleetArt.model("hangar_crane_trolley", "ground")
		trolley.position = Vector3(0.0, 0.65, 0.0)
		bridge.add_child(trolley)

		var hook := Node3D.new()
		hook.position = Vector3(0.0, -5.2, 0.0)
		trolley.add_child(hook)
		var payload_geo := GeometryBatch.new()
		for cx_rope in [-1.15, 1.15]:
			for cz_rope in [-0.45, 0.45]:
				payload_geo.line(Vector3(cx_rope, 5.0, cz_rope), Vector3(cx_rope, 0.6, cz_rope), Color("#9bc0d1"))
		payload_geo.box(Vector3(0, 0.38, 0), Vector3(3.6, 0.58, 2.1), Color("#e39b3b"), Color("#ffdf96"))
		payload_geo.tube(Vector3(0, -0.82, 0), 0.78, 4.8, Color("#2b4250"), 16)
		payload_geo.box(Vector3(0, -0.82, 0), Vector3(5.0, 0.42, 2.2), Color("#3c5666"), Color("#6ce2ff"))
		hook.add_child(payload_geo.build())

		if i == 0 and crane_cam_mount == null:
			crane_cam_mount = Node3D.new()
			crane_cam_mount.name = "CraneLoadCamMount"
			crane_cam_mount.position = Vector3(0.0, -1.35, -2.65)
			crane_cam_mount.rotation = Vector3(-0.34, 0.0, 0.0)
			hook.add_child(crane_cam_mount)

		bridge_cranes.append({
			"bridge": bridge,
			"trolley": trolley,
			"hook": hook,
			"base_z": crane_bases[i],
			"phase": float(i) * 2.05
		})

static func _exhaust_plume_mesh() -> ArrayMesh:
	if plume_mesh_cache != null:
		return plume_mesh_cache
	var verts := PackedVector3Array()
	var nrms := PackedVector3Array()
	var uvs := PackedVector2Array()
	var idx := PackedInt32Array()
	const RINGS := 8
	const SEGS := 16
	var stride := SEGS + 1
	for r in range(RINGS + 1):
		var v := float(r) / float(RINGS)
		var rad := lerpf(0.52, 0.05, pow(v, 0.85)) * (1.0 + 0.16 * sin(v * PI))
		for s in range(stride):
			var u := float(s) / float(SEGS)
			var ang := u * TAU
			var dir := Vector3(cos(ang), sin(ang), 0.18).normalized()
			verts.append(Vector3(cos(ang) * rad, sin(ang) * rad, v))
			nrms.append(dir)
			uvs.append(Vector2(u, v))
	for r in range(RINGS):
		for s in range(SEGS):
			var a := r * stride + s
			var b := a + 1
			var c := a + stride
			var d := c + 1
			idx.append_array(PackedInt32Array([a, b, d, a, d, c]))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = nrms
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = idx
	plume_mesh_cache = ArrayMesh.new()
	plume_mesh_cache.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return plume_mesh_cache

static func create_glowing_exhaust_plume(nozzles: Array[Vector3], length: float, width_scale: float, warm_tint: bool = false) -> Node3D:
	var holder := Node3D.new()
	var mat := ShaderMaterial.new()
	mat.shader = PLUME_SHADER
	if warm_tint:
		mat.set_shader_parameter(&"core_color", Color(1.0, 0.95, 0.84))
		mat.set_shader_parameter(&"plume_color", Color(1.0, 0.52, 0.16))
	else:
		mat.set_shader_parameter(&"core_color", Color(0.84, 0.98, 1.0))
		mat.set_shader_parameter(&"plume_color", Color(0.16, 0.72, 1.0))
	var mesh := _exhaust_plume_mesh()
	for noz in nozzles:
		for layer_s in [1.0, 0.56]:
			var cone := MeshInstance3D.new()
			cone.mesh = mesh
			cone.material_override = mat
			cone.position = noz
			cone.scale = Vector3(width_scale * layer_s, width_scale * layer_s, length * (1.0 if layer_s > 0.8 else 0.68))
			cone.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			holder.add_child(cone)
	return holder

func _build_flight_traffic() -> void:
	# Outbound ships enter from the enclosed aft hangar staging bay (z = -152m, completely off-screen
	# behind the camera) and fly out into deep space (z = +840m).
	# Inbound ships glide in from deep space (z = +580..+720m), touch down on dedicated port pads,
	# power down their engines, and STAY PARKED permanently (never disappearing after landing!).
	var specs := [
		{"mode": "launch", "hull": "strike", "lane_x": 7.2, "pad_z": 46.0, "period": 24.0, "offset": 2.0},
		{"mode": "dock", "hull": "delta", "lane_x": -6.8, "pad_z": 72.0, "period": 24.0, "offset": 0.0},
		{"mode": "launch", "hull": "light", "lane_x": 7.2, "pad_z": 108.0, "period": 24.0, "offset": 14.0},
		{"mode": "dock", "hull": "escort", "lane_x": -6.8, "pad_z": 134.0, "period": 24.0, "offset": 8.5},
	]
	var gear_min_y: float = FleetArt.mesh_for("landing_gear", "ground").get_aabb().position.y
	for i in range(specs.size()):
		var sp: Dictionary = specs[i]
		var hull_name := String(sp["hull"])
		var craft: Node3D
		match hull_name:
			"strike": craft = EncounterArt.strike_fighter()
			"delta": craft = EncounterArt.delta_fighter()
			"escort": craft = EncounterArt.escort_gunship()
			_: craft = EncounterArt.light_fighter()
		craft.name = "HangarTraffic_%d" % i
		if i % 2 == 0:
			FleetArt.set_pristine(craft, true)
		var gear := FleetArt.model("landing_gear", "ground")
		craft.add_child(gear)
		var deck_y: float = -20.2 - gear_min_y

		var plume_root := Node3D.new()
		craft.add_child(plume_root)

		var line_plume := Node3D.new()
		var flame_lines := PackedVector3Array([
			Vector3(-1.1, 0.1, 3.6), Vector3(-1.1, 0.1, 7.8),
			Vector3(1.1, 0.1, 3.6), Vector3(1.1, 0.1, 7.8),
			Vector3(0.0, 0.2, 3.8), Vector3(0.0, 0.2, 9.2)
		])
		line_plume.add_child(VectorArt.lines(flame_lines, Color("#76ebff") if sp["mode"] == "launch" else Color("#ffae63")))
		plume_root.add_child(line_plume)

		var glow_nozzles: Array[Vector3] = [Vector3(-1.05, 0.12, 3.35), Vector3(1.05, 0.12, 3.35)]
		var glow_plume := create_glowing_exhaust_plume(glow_nozzles, 8.2, 1.25, sp["mode"] != "launch")
		glow_plume.visible = graphics_quality >= 2
		line_plume.visible = graphics_quality < 2
		plume_root.add_child(glow_plume)

		var glow_light := OmniLight3D.new()
		glow_light.position = Vector3(0.0, 0.15, 5.2)
		glow_light.light_color = Color("#6be4ff") if sp["mode"] == "launch" else Color("#ffae62")
		glow_light.light_energy = 2.4
		glow_light.omni_range = 24.0
		glow_light.shadow_enabled = false
		glow_light.visible = graphics_quality >= 2
		plume_root.add_child(glow_light)

		craft.visible = false
		add_child(craft)
		traffic_ships.append({
			"node": craft,
			"gear": gear,
			"plume": plume_root,
			"line_plume": line_plume,
			"glow_plume": glow_plume,
			"glow_light": glow_light,
			"mode": sp["mode"],
			"lane_x": float(sp["lane_x"]),
			"pad_z": float(sp["pad_z"]),
			"deck_y": deck_y,
			"period": float(sp["period"]),
			"offset": float(sp["offset"]),
			"landed": false
		})

static func hangar_scale_for(ship_id: String) -> float:
	if ship_id == "titan":
		return 3.0
	if ship_id == "bastion":
		return 3.2
	return 1.0

func set_docked_view(active: bool, ship_id: String = "", primary_level: int = 0) -> void:
	var became_active := active and not docked_view_active
	docked_view_active = active
	if became_active:
		docked_session_start = age
		for entry in traffic_ships:
			entry["landed"] = false
	for entry in traffic_ships:
		var n: Node3D = entry["node"]
		n.visible = active
	var desired_key := "%s:%d" % [ship_id, primary_level] if (active and not ship_id.is_empty()) else ""
	if desired_key != player_berth_key:
		if player_berth_ship != null:
			player_berth_ship.queue_free()
			player_berth_ship = null
		player_berth_key = desired_key
		player_berth_half_extents = Vector3.ZERO
		if not desired_key.is_empty():
			player_berth_ship = FrontierArt.player_ship(ship_id, primary_level)
			player_berth_ship.name = "PlayerDockedHull"
			player_berth_ship.get_child(0).set_instance_shader_parameter("parked", true)
			FleetArt.set_pristine(player_berth_ship, true)
			var h_scale := hangar_scale_for(ship_id)
			player_berth_ship.scale = Vector3.ONE * h_scale
			var gear := FleetArt.model("landing_gear", "ground")
			var hull_aabb := FleetArt.mesh_for(ship_id, "fleet").get_aabb()
			var gear_aabb := FleetArt.mesh_for("landing_gear", "ground").get_aabb()
			var lowest_local_y := minf(hull_aabb.position.y, gear_aabb.position.y)
			player_berth_ship.add_child(gear)
			var berth_z := 4.0 if h_scale > 1.5 else -18.0
			player_berth_ship.position = Vector3(0.0, -20.2 - lowest_local_y * h_scale, berth_z)
			player_berth_ship.rotation.y = PI
			player_berth_half_extents = hull_aabb.size * (0.5 * h_scale)
			add_child(player_berth_ship)
	if active:
		_advance_traffic()

func get_crane_load_camera_transform(look_offset: Vector2 = Vector2.ZERO) -> Transform3D:
	if crane_cam_mount == null:
		return global_transform
	var base := crane_cam_mount.global_transform
	base.basis = Basis(global_basis.y, look_offset.x) * base.basis
	base.basis = base.basis * Basis(Vector3.RIGHT, look_offset.y)
	return base

func _advance_traffic() -> void:
	for entry in traffic_ships:
		var craft: Node3D = entry["node"]
		if not docked_view_active:
			craft.visible = false
			continue
		craft.visible = true
		var gear: Node3D = entry["gear"]
		var plume: Node3D = entry["plume"]
		var glow_light: OmniLight3D = entry["glow_light"]
		var lane_x: float = entry["lane_x"]
		var pad_z: float = entry["pad_z"]
		var deck_y: float = entry["deck_y"]
		if entry["mode"] == "launch":
			# Continuous launch from deep inside the enclosed aft hangar bay (z = -152m, behind camera!)
			# out into deep space (z = +840m, beyond far horizon) — zero on-screen pop-in!
			var period: float = entry["period"]
			var t: float = fposmod(age - docked_session_start + float(entry["offset"]), period) / period
			if t < 0.36:
				# Glide forward from aft staging bay (z = -152 -> +56) along upper starboard transit lane (y = +6.2,
				# >9.5m above even a 3x Aegis Titan!), descending to y = -5.5 only after clearing z > +28m!
				var u := t / 0.36
				var z_now := lerpf(-152.0, 56.0, u)
				var descend := smoothstep(28.0, 56.0, z_now)
				var y_now := lerpf(6.2, -5.5, descend)
				craft.position = Vector3(lane_x, y_now, z_now)
				craft.rotation = Vector3(0.08 * sin(descend * PI), PI, 0.0)
				gear.visible = false
				plume.visible = true
				plume.scale = Vector3(0.85, 0.85, 0.72 + 0.38 * descend)
			else:
				# Full afterburner catapult acceleration down the starboard launch lane & out into deep space (z -> +840m)!
				var u := (t - 0.36) / 0.64
				var accel := u * (0.35 + 0.65 * u)
				var z_now := lerpf(56.0, 840.0, accel)
				var outside := smoothstep(235.0, 380.0, z_now)
				craft.position = Vector3(lane_x + outside * 34.0, -5.5 + outside * 36.0, z_now)
				craft.rotation = Vector3(-0.04 - outside * 0.16, PI - outside * 0.18, -outside * 0.42)
				gear.visible = false
				plume.visible = z_now < 780.0
				plume.scale = Vector3(1.18, 1.18, 1.48 + 0.35 * sin(age * 24.0))
		else:
			# Inbound docking ship arrives from deep space (z = +620m), flares onto its port landing pad,
			# shuts down engines, and STAYS PARKED PERMANENTLY (never disappearing after landing!).
			var local_t: float = (age - docked_session_start) - float(entry["offset"])
			if local_t < 0.0:
				# Waiting far out in deep space on approach vector before entering portal
				craft.position = Vector3(lane_x - 24.0, 22.0, 620.0 - local_t * 18.0)
				craft.rotation = Vector3(-0.06, -0.18, 0.32)
				gear.visible = false
				plume.visible = false
			elif local_t < 11.5:
				var u := local_t / 11.5
				var ease_in := 1.0 - pow(1.0 - u, 1.85)
				var z_now := lerpf(620.0, pad_z + 24.0, ease_in)
				var outside := smoothstep(235.0, 380.0, z_now)
				craft.position = Vector3(lane_x - outside * 24.0, -4.2 + outside * 26.0, z_now)
				craft.rotation = Vector3(lerpf(-0.06, 0.08, u), -outside * 0.18, outside * 0.34)
				gear.visible = u > 0.76
				plume.visible = true
				plume.scale = Vector3(0.9, 0.9, 0.85 * (1.0 - 0.30 * u))
			elif local_t < 16.0:
				var u := smoothstep(0.0, 1.0, (local_t - 11.5) / 4.5)
				craft.position = Vector3(lane_x, lerpf(-4.2, deck_y + 1.2, u), lerpf(pad_z + 24.0, pad_z, u))
				craft.rotation = Vector3(lerpf(0.10, 0.02, u), 0.0, sin(u * PI) * 0.04)
				gear.visible = true
				plume.visible = true
				plume.scale = Vector3(0.75, 0.75, 0.55 * (1.0 - 0.50 * u))
			elif local_t < 18.5:
				var u := smoothstep(0.0, 1.0, (local_t - 16.0) / 2.5)
				craft.position = Vector3(lane_x, lerpf(deck_y + 1.2, deck_y, u), pad_z)
				craft.rotation = Vector3(lerpf(0.02, 0.0, u), 0.0, 0.0)
				gear.visible = true
				plume.visible = u < 0.35
				plume.scale = Vector3(0.45, 0.45, 0.25 * (1.0 - u))
			else:
				entry["landed"] = true
				craft.position = Vector3(lane_x, deck_y, pad_z)
				craft.rotation = Vector3.ZERO
				gear.visible = true
				plume.visible = false
		glow_light.visible = graphics_quality >= 2 and plume.visible
		glow_light.light_energy = 2.6 * plume.scale.z

func check_motion_clearances() -> Dictionary:
	var min_crane_gap := INF
	for i in range(bridge_cranes.size()):
		for j in range(i + 1, bridge_cranes.size()):
			var zi := (bridge_cranes[i]["bridge"] as Node3D).position.z
			var zj := (bridge_cranes[j]["bridge"] as Node3D).position.z
			min_crane_gap = minf(min_crane_gap, absf(zi - zj) - 5.8)

	var min_hook_clearance := INF
	for crane in bridge_cranes:
		var bridge: Node3D = crane["bridge"]
		var trolley: Node3D = crane["trolley"]
		var hook: Node3D = crane["hook"]
		var load_pos := Vector3(trolley.position.x, bridge.position.y + trolley.position.y + hook.position.y - 0.8, bridge.position.z)
		for tr in traffic_ships:
			var ship_node: Node3D = tr["node"]
			if ship_node.visible:
				min_hook_clearance = minf(min_hook_clearance, load_pos.distance_to(ship_node.position) - 5.5)
		if player_berth_ship != null and player_berth_ship.visible:
			min_hook_clearance = minf(min_hook_clearance, (load_pos.y - 1.6) - (player_berth_ship.position.y + player_berth_half_extents.y))

	var min_berth_traffic_gap := INF
	var min_bay_wingtip_gap := INF
	if player_berth_ship != null and player_berth_ship.visible:
		# Repair platforms start at |x| = 36.5 - 13.0 = 23.5m
		min_bay_wingtip_gap = 23.5 - player_berth_half_extents.x
		var berth_top_y := player_berth_ship.position.y + player_berth_half_extents.y
		for tr in traffic_ships:
			var ship_node: Node3D = tr["node"]
			if ship_node.visible:
				var dy_sep := (ship_node.position.y - 1.5) - berth_top_y
				var dz_sep := absf(ship_node.position.z - player_berth_ship.position.z) - (player_berth_half_extents.z + 6.0)
				min_berth_traffic_gap = minf(min_berth_traffic_gap, maxf(dy_sep, dz_sep))

	var min_robot_clearance := INF
	var min_platform_margin := INF
	for broken in repair_ships:
		# Usable platform top deck is 27.4m x 34.4m (half-extents 13.7m x 17.2m)
		var hull_mesh := (broken.get_child(0) as MeshInstance3D).mesh
		var half_b := hull_mesh.get_aabb().size * (0.5 * broken.scale.x)
		min_platform_margin = minf(min_platform_margin, 13.7 - (absf(broken.position.x) + half_b.x))
		min_platform_margin = minf(min_platform_margin, 17.2 - (absf(broken.position.z) + half_b.z))
	for bot in repair_robots:
		var r_node: Node3D = bot["root"]
		min_robot_clearance = minf(min_robot_clearance, (7.2 - 2.6) - (r_node.position.z + 1.4))
		min_platform_margin = minf(min_platform_margin, 13.7 - (absf(r_node.position.x) + 1.4))
		min_platform_margin = minf(min_platform_margin, 17.2 - (absf(r_node.position.z) + 1.5))
		if humanoid_robot != null and bot["slip"] == humanoid_robot.get_parent():
			min_robot_clearance = minf(min_robot_clearance, r_node.position.distance_to(humanoid_robot.position) - 1.8)

	return {
		"min_crane_gap": min_crane_gap,
		"min_hook_clearance": min_hook_clearance,
		"min_berth_traffic_gap": min_berth_traffic_gap,
		"min_bay_wingtip_gap": min_bay_wingtip_gap,
		"min_robot_clearance": min_robot_clearance,
		"min_platform_margin": min_platform_margin
	}

func advance(delta: float) -> void:
	age += delta
	for lift in lifts:
		lift.advance(delta)
	for s_lift in scissor_lifts:
		var sl_node: Node3D = s_lift["node"]
		var sl_p: float = s_lift["phase"]
		sl_node.scale.y = 0.78 + 0.28 * (0.5 + 0.5 * sin(age * 0.42 + sl_p))
	for crane in bridge_cranes:
		var p: float = crane["phase"]
		var bridge: Node3D = crane["bridge"]
		var trolley: Node3D = crane["trolley"]
		var hook: Node3D = crane["hook"]
		bridge.position.z = float(crane["base_z"]) + sin(age * 0.24 + p) * 21.0
		trolley.position.x = sin(age * 0.38 + p * 1.3) * 26.0
		hook.position.y = -4.6 + sin(age * 0.62 + p * 0.8) * 1.35
	for bot in repair_robots:
		var bp: float = bot["phase"]
		var root_node: Node3D = bot["root"]
		var turret_node: Node3D = bot["turret"]
		var arm_node: Node3D = bot["arm"]
		var tip_sparks: Node3D = bot["sparks"]
		var base_p: Vector3 = bot["base_pos"]
		root_node.position = base_p + Vector3(0.0, 0.0, sin(age * 0.55 + bp) * 1.75)
		turret_node.rotation.y = float(bot["base_yaw"]) + sin(age * 1.35 + bp) * 0.36
		arm_node.rotation.x = -0.22 + sin(age * 2.6 + bp) * 0.22
		var welding_now := not reduced_effects and sin(age * 14.0 + bp * 2.1) > -0.15
		tip_sparks.visible = welding_now
		if welding_now:
			tip_sparks.rotation = Vector3(0.0, age * 9.0 + bp, 0.0)
			tip_sparks.scale = Vector3.ONE * (0.52 + 0.35 * absf(sin(age * 21.0 + bp)))
	if humanoid_arm != null and humanoid_sparks != null:
		humanoid_arm.rotation = Vector3(-0.18 + sin(age * 3.1) * 0.16, sin(age * 1.9) * 0.22, 0.0)
		var h_weld := not reduced_effects and sin(age * 16.0 + 0.8) > -0.25
		humanoid_sparks.visible = h_weld
		if h_weld:
			humanoid_sparks.rotation.y = age * 11.0
			humanoid_sparks.scale = Vector3.ONE * (0.44 + 0.26 * absf(sin(age * 23.0)))
	for dr in repair_drones:
		var dp: float = dr["phase"]
		var d_node: Node3D = dr["node"]
		var d_beam: Node3D = dr["beam"]
		var d_base: Vector3 = dr["base"]
		d_node.position = d_base + Vector3(cos(age * 0.85 + dp) * 2.0, sin(age * 1.7 + dp) * 0.55, sin(age * 0.72 + dp) * 2.2)
		d_node.rotation = Vector3(sin(age * 1.2 + dp) * 0.08, sin(age * 0.6 + dp) * 0.45, cos(age * 1.1 + dp) * 0.08)
		d_beam.visible = not reduced_effects and sin(age * 2.2 + dp) > -0.65
	if graphics_quality >= 2:
		for leak in oil_leaks:
			var l_phase: float = leak["phase"]
			var drip_h: float = leak["drip_h"]
			var cycle := fposmod(age * 0.72 + l_phase, 1.0)
			var drop_mesh: MeshInstance3D = leak["drop"]
			var oil_mat: ShaderMaterial = leak["material"]
			if cycle < 0.38:
				var fall := (cycle / 0.38)
				drop_mesh.visible = true
				drop_mesh.position = Vector3(0.0, lerpf(drip_h, 0.05, fall * fall), 0.0)
				oil_mat.set_shader_parameter(&"ripple_phase", 1.8)
			else:
				drop_mesh.visible = false
				oil_mat.set_shader_parameter(&"ripple_phase", (cycle - 0.38) * 2.4)
	if docked_view_active:
		_advance_traffic()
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
			lamp.light_energy = 0.35 + 3.15 * active_arc
			sparks.visible = active_arc > 0.24
			sparks.rotation.y = age * 8.0 + p
			sparks.scale = Vector3.ONE * (0.68 + 0.65 * active_arc)
	if graphics_quality >= 2:
		for b_i in range(runway_beacons.size()):
			var wave := 0.5 + 0.5 * sin(age * 4.2 - float(b_i % 5) * 0.85)
			runway_beacons[b_i].light_energy = 1.05 + 1.65 * wave * wave
