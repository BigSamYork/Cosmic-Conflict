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
var high_accent_lights: Array[OmniLight3D] = []
var runway_beacons: Array[OmniLight3D] = []
var weld_arcs: Array[Dictionary] = []
var radar_domes: Array[Node3D] = []
var marine_radars: Array[Node3D] = []
var gun_heads: Array[Node3D] = []
var lifts: Array[AnimationPlayer] = []
var bridge_cranes: Array[Dictionary] = []
var repair_robots: Array[Dictionary] = []
var repair_drones: Array[Dictionary] = []
var traffic_ships: Array[Dictionary] = []
var player_berth_ship: Node3D
var player_berth_key: String = ""
var docked_view_active: bool = false
var age: float = 0.0
static var reduced_effects: bool = false
static var graphics_quality: int = 1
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

	# 6. Articulated deck repair robot + hovering diagnostic/welding drone actively fixing this ship!
	_build_repair_crew(slip, side, idx, cut_side)

func _build_repair_crew(slip: Node3D, side: float, idx: int, cut_side: float) -> void:
	# Tracked industrial repair robot patrolling beside the hull with swiveling turret & welding arm
	var bot_root := Node3D.new()
	var work_x: float = -side * 3.4
	bot_root.position = Vector3(work_x, -0.55, -1.8)
	slip.add_child(bot_root)

	var chassis := GeometryBatch.new()
	chassis.box(Vector3(0, 0.32, 0), Vector3(1.85, 0.58, 2.35), Color("#263540"), Color("#688799"))
	chassis.box(Vector3(-0.98, 0.24, 0), Vector3(0.36, 0.46, 2.55), Color("#192229"), Color("#4b616e"))
	chassis.box(Vector3(0.98, 0.24, 0), Vector3(0.36, 0.46, 2.55), Color("#192229"), Color("#4b616e"))
	chassis.box(Vector3(0, 0.68, 0), Vector3(1.42, 0.22, 1.75), Color("#e39b3b"), Color("#ffd27d"))
	bot_root.add_child(chassis.build())

	var turret := Node3D.new()
	turret.position = Vector3(0, 0.82, 0.1)
	bot_root.add_child(turret)
	var head_geo := GeometryBatch.new()
	head_geo.box(Vector3(0, 0.42, 0), Vector3(1.12, 0.78, 1.16), Color("#d98f32"), Color("#ffc86b"))
	head_geo.box(Vector3(0, 0.54, -0.58), Vector3(0.84, 0.24, 0.12), Color("#63e6ff"), Color("#c8f8ff"))
	turret.add_child(head_geo.build())

	var arm_pivot := Node3D.new()
	arm_pivot.position = Vector3(0.38 * side, 0.55, -0.32)
	turret.add_child(arm_pivot)
	var boom := GeometryBatch.new()
	boom.box(Vector3(0, 0.55, -0.65), Vector3(0.24, 0.24, 1.65), Color("#3c5260"), Color("#8fb2c4"))
	boom.box(Vector3(0, 0.85, -1.55), Vector3(0.20, 0.20, 1.25), Color("#e39b3b"), Color("#ffd27d"))
	boom.line(Vector3(0, 0.88, -2.15), Vector3(0, 0.88, -2.65), Color("#8cf0ff"))
	arm_pivot.add_child(boom.build())

	var torch_tip := Node3D.new()
	torch_tip.position = Vector3(0, 0.88, -2.55)
	arm_pivot.add_child(torch_tip)
	var spark_rays := PackedVector3Array()
	for r_i in range(8):
		var a := r_i * TAU / 8.0
		spark_rays.append(Vector3.ZERO)
		spark_rays.append(Vector3(cos(a) * 0.85, sin(a * 1.5) * 0.65, sin(a) * 0.85))
	torch_tip.add_child(VectorArt.lines(spark_rays, Color("#aef5ff")))

	var base_yaw: float = -PI * 0.45 * side
	turret.rotation.y = base_yaw
	repair_robots.append({
		"root": bot_root,
		"turret": turret,
		"arm": arm_pivot,
		"sparks": torch_tip,
		"base_pos": bot_root.position,
		"base_yaw": base_yaw,
		"phase": idx * 1.65 + (0.0 if side < 0.0 else 2.2)
	})

	# Hovering quad-thruster maintenance drone scanning & spot-welding upper hull plating
	var drone := Node3D.new()
	var hover_base := Vector3(cut_side * 1.2, 5.8, 0.6)
	drone.position = hover_base
	slip.add_child(drone)
	var drone_geo := GeometryBatch.new()
	drone_geo.box(Vector3.ZERO, Vector3(1.45, 0.42, 1.45), Color("#243845"), Color("#6de2ff"))
	drone_geo.box(Vector3(0, 0.26, 0), Vector3(0.88, 0.22, 0.88), Color("#eb9f3f"), Color("#ffd584"))
	for dx in [-0.88, 0.88]:
		for dz in [-0.88, 0.88]:
			drone_geo.box(Vector3(dx, -0.05, dz), Vector3(0.46, 0.16, 0.46), Color("#182630"), Color("#6cf0ff"))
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

func _build_bridge_cranes() -> void:
	var crane_bases: Array[float] = [152.0, 74.0, -18.0]
	for i in range(crane_bases.size()):
		var bridge := Node3D.new()
		bridge.name = "TravelingBridgeCrane_%d" % i
		bridge.position = Vector3(0.0, 21.8, crane_bases[i])
		add_child(bridge)

		var girder := GeometryBatch.new()
		# Twin 82m cross-concourse steel box girders + end trucks riding the upper concourse rails
		girder.box(Vector3(0, 0.55, -1.3), Vector3(82.0, 1.15, 0.95), Color("#2d3e4a"), Color("#e39b3b"))
		girder.box(Vector3(0, 0.55, 1.3), Vector3(82.0, 1.15, 0.95), Color("#2d3e4a"), Color("#e39b3b"))
		for side in [-1.0, 1.0]:
			girder.box(Vector3(side * 40.5, 0.35, 0), Vector3(2.2, 1.65, 5.4), Color("#3b4f5e"), Color("#ffba5c"))
		for brace_i in range(-6, 7):
			var bx := float(brace_i) * 6.2
			girder.line(Vector3(bx - 3.0, 1.15, -1.3), Vector3(bx + 3.0, 1.15, 1.3), Color("#7393a6"))
		bridge.add_child(girder.build())

		var trolley := Node3D.new()
		trolley.position = Vector3(0.0, -0.35, 0.0)
		bridge.add_child(trolley)
		var car_geo := GeometryBatch.new()
		car_geo.box(Vector3.ZERO, Vector3(4.6, 1.05, 3.6), Color("#d98f32"), Color("#ffd27d"))
		trolley.add_child(car_geo.build())

		var hook := Node3D.new()
		hook.position = Vector3(0.0, -5.5, 0.0)
		trolley.add_child(hook)
		var payload_geo := GeometryBatch.new()
		payload_geo.line(Vector3(-1.1, 5.2, 0), Vector3(-1.1, 0.6, 0), Color("#9bc0d1"))
		payload_geo.line(Vector3(1.1, 5.2, 0), Vector3(1.1, 0.6, 0), Color("#9bc0d1"))
		payload_geo.box(Vector3(0, 0.35, 0), Vector3(3.2, 0.55, 1.8), Color("#e39b3b"), Color("#ffdf96"))
		# Salvaged starship engine pod / armor module suspended under the crane spreader!
		payload_geo.box(Vector3(0, -0.75, 0), Vector3(4.8, 1.35, 2.4), Color("#263c48"), Color("#6ce2ff"))
		hook.add_child(payload_geo.build())

		bridge_cranes.append({
			"bridge": bridge,
			"trolley": trolley,
			"hook": hook,
			"base_z": crane_bases[i],
			"phase": float(i) * 2.05
		})

func _build_flight_traffic() -> void:
	var specs := [
		{"mode": "launch", "hull": "strike", "lane_x": 5.8, "pad_z": -6.0, "period": 22.0, "offset": 3.5},
		{"mode": "dock", "hull": "delta", "lane_x": -5.8, "pad_z": 24.0, "period": 24.0, "offset": 9.0},
		{"mode": "launch", "hull": "light", "lane_x": 5.8, "pad_z": 68.0, "period": 22.0, "offset": 14.5},
		{"mode": "dock", "hull": "escort", "lane_x": -5.8, "pad_z": 104.0, "period": 24.0, "offset": 21.0},
	]
	for i in range(specs.size()):
		var sp: Dictionary = specs[i]
		var craft: Node3D
		match String(sp["hull"]):
			"strike": craft = EncounterArt.strike_fighter()
			"delta": craft = EncounterArt.delta_fighter()
			"escort": craft = EncounterArt.escort_gunship()
			_: craft = EncounterArt.light_fighter()
		craft.name = "HangarTraffic_%d" % i
		var gear := FleetArt.model("landing_gear", "ground")
		craft.add_child(gear)
		var plume := Node3D.new()
		var flame_lines := PackedVector3Array([
			Vector3(-1.1, 0.1, 3.6), Vector3(-1.1, 0.1, 7.8),
			Vector3(1.1, 0.1, 3.6), Vector3(1.1, 0.1, 7.8),
			Vector3(0.0, 0.2, 3.8), Vector3(0.0, 0.2, 9.2)
		])
		plume.add_child(VectorArt.lines(flame_lines, Color("#76ebff") if sp["mode"] == "launch" else Color("#ffae63")))
		craft.add_child(plume)
		craft.visible = false
		add_child(craft)
		traffic_ships.append({
			"node": craft,
			"gear": gear,
			"plume": plume,
			"mode": sp["mode"],
			"lane_x": float(sp["lane_x"]),
			"pad_z": float(sp["pad_z"]),
			"period": float(sp["period"]),
			"offset": float(sp["offset"])
		})

func set_docked_view(active: bool, ship_id: String = "", primary_level: int = 0) -> void:
	docked_view_active = active
	for entry in traffic_ships:
		var n: Node3D = entry["node"]
		n.visible = active
	var desired_key := "%s:%d" % [ship_id, primary_level] if (active and not ship_id.is_empty()) else ""
	if desired_key != player_berth_key:
		if player_berth_ship != null:
			player_berth_ship.queue_free()
			player_berth_ship = null
		player_berth_key = desired_key
		if not desired_key.is_empty():
			player_berth_ship = FrontierArt.player_ship(ship_id, primary_level)
			player_berth_ship.name = "PlayerDockedHull"
			player_berth_ship.get_child(0).set_instance_shader_parameter("parked", true)
			player_berth_ship.add_child(FleetArt.model("landing_gear", "ground"))
			player_berth_ship.position = Vector3(0.0, -20.2, -32.0)
			player_berth_ship.rotation.y = PI
			add_child(player_berth_ship)
	if active:
		_advance_traffic()

func _advance_traffic() -> void:
	for entry in traffic_ships:
		var craft: Node3D = entry["node"]
		if not docked_view_active:
			craft.visible = false
			continue
		craft.visible = true
		var gear: Node3D = entry["gear"]
		var plume: Node3D = entry["plume"]
		var lane_x: float = entry["lane_x"]
		var pad_z: float = entry["pad_z"]
		var period: float = entry["period"]
		var t: float = fposmod(age + float(entry["offset"]), period) / period
		if entry["mode"] == "launch":
			# Outbound ship faces +Z (rotation.y = PI because model forward is -Z)
			if t < 0.16:
				# Pad pre-flight spool-up on the main illuminated runway floor
				var warm := t / 0.16
				craft.position = Vector3(lane_x, -20.2, pad_z)
				craft.rotation = Vector3(0.0, PI, 0.0)
				gear.visible = true
				plume.visible = warm > 0.45
				plume.scale = Vector3(1.0, 1.0, 0.4 + 0.6 * warm)
			elif t < 0.32:
				# Vertical lift-off & gear retraction up into the central flight lane
				var u := smoothstep(0.0, 1.0, (t - 0.16) / 0.16)
				craft.position = Vector3(lane_x, lerpf(-20.2, -3.5, u), pad_z + u * 8.0)
				craft.rotation = Vector3(lerpf(0.0, -0.06, u), PI, sin(u * PI) * 0.06)
				gear.visible = u < 0.65
				plume.visible = true
				plume.scale = Vector3(1.0, 1.0, 0.9 + 0.5 * u)
			else:
				# Full catapult thrust out the 384m hangar portal & banking climb into space!
				var u := (t - 0.32) / 0.68
				var accel := u * u
				var z_now := lerpf(pad_z + 8.0, 385.0, accel)
				var climb := smoothstep(0.45, 1.0, u)
				craft.position = Vector3(lane_x + climb * 26.0, -3.5 + climb * 28.0, z_now)
				craft.rotation = Vector3(-0.06 - climb * 0.16, PI - climb * 0.18, -climb * 0.42)
				gear.visible = false
				plume.visible = true
				plume.scale = Vector3(1.15, 1.15, 1.45 + 0.45 * sin(age * 24.0))
		else:
			# Inbound docking ship faces -Z (rotation.y = 0.0) gliding in from outer space (z = +375 -> pad_z)
			if t < 0.56:
				var u := t / 0.56
				var ease_in := 1.0 - pow(1.0 - u, 1.85)
				var bank_in := 1.0 - smoothstep(0.0, 0.55, u)
				craft.position = Vector3(lane_x - bank_in * 24.0, lerpf(20.0, -2.5, ease_in), lerpf(375.0, pad_z + 26.0, ease_in))
				craft.rotation = Vector3(lerpf(-0.08, 0.10, u), -bank_in * 0.20, bank_in * 0.38)
				gear.visible = u > 0.78
				plume.visible = true
				plume.scale = Vector3(0.9, 0.9, 0.85 * (1.0 - 0.35 * u))
			elif t < 0.82:
				# Braking flare & hover descent toward the illuminated runway deck
				var u := smoothstep(0.0, 1.0, (t - 0.56) / 0.26)
				craft.position = Vector3(lane_x, lerpf(-2.5, -17.5, u), lerpf(pad_z + 26.0, pad_z, u))
				craft.rotation = Vector3(lerpf(0.12, 0.02, u), 0.0, sin(u * PI) * 0.04)
				gear.visible = true
				plume.visible = true
				plume.scale = Vector3(0.75, 0.75, 0.55 * (1.0 - 0.5 * u))
			else:
				# Soft touchdown on runway floor & engine cooldown
				var u := smoothstep(0.0, 1.0, (t - 0.82) / 0.18)
				craft.position = Vector3(lane_x, lerpf(-17.5, -20.2, u), pad_z)
				craft.rotation = Vector3(lerpf(0.02, 0.0, u), 0.0, 0.0)
				gear.visible = true
				plume.visible = u < 0.45
				plume.scale = Vector3(0.5, 0.5, 0.3)

func advance(delta: float) -> void:
	age += delta
	for lift in lifts:
		lift.advance(delta)
	for crane in bridge_cranes:
		var p: float = crane["phase"]
		var bridge: Node3D = crane["bridge"]
		var trolley: Node3D = crane["trolley"]
		var hook: Node3D = crane["hook"]
		bridge.position.z = float(crane["base_z"]) + sin(age * 0.22 + p) * 24.0
		trolley.position.x = sin(age * 0.37 + p * 1.3) * 29.0
		hook.position.y = -5.6 + sin(age * 0.62 + p * 0.8) * 2.4
	for bot in repair_robots:
		var bp: float = bot["phase"]
		var root_node: Node3D = bot["root"]
		var turret_node: Node3D = bot["turret"]
		var arm_node: Node3D = bot["arm"]
		var tip_sparks: Node3D = bot["sparks"]
		var base_p: Vector3 = bot["base_pos"]
		root_node.position = base_p + Vector3(0.0, 0.0, sin(age * 0.55 + bp) * 2.6)
		turret_node.rotation.y = float(bot["base_yaw"]) + sin(age * 1.35 + bp) * 0.38
		arm_node.rotation.x = -0.22 + sin(age * 2.6 + bp) * 0.24
		var welding_now := not reduced_effects and sin(age * 14.0 + bp * 2.1) > -0.15
		tip_sparks.visible = welding_now
		if welding_now:
			tip_sparks.rotation = Vector3(age * 9.0, age * 13.0 + bp, 0.0)
			tip_sparks.scale = Vector3.ONE * (0.65 + 0.55 * absf(sin(age * 21.0 + bp)))
	for dr in repair_drones:
		var dp: float = dr["phase"]
		var d_node: Node3D = dr["node"]
		var d_beam: Node3D = dr["beam"]
		var d_base: Vector3 = dr["base"]
		d_node.position = d_base + Vector3(cos(age * 0.85 + dp) * 2.2, sin(age * 1.7 + dp) * 0.65, sin(age * 0.72 + dp) * 2.8)
		d_node.rotation = Vector3(sin(age * 1.2 + dp) * 0.08, sin(age * 0.6 + dp) * 0.45, cos(age * 1.1 + dp) * 0.08)
		d_beam.visible = not reduced_effects and sin(age * 2.2 + dp) > -0.65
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
			lamp.light_energy = 0.35 + 2.85 * active_arc
			sparks.visible = active_arc > 0.28
			sparks.rotation = Vector3(age * 7.0 + p, age * 11.0, 0.0)
			sparks.scale = Vector3.ONE * (0.65 + 0.75 * active_arc)
	if graphics_quality >= 2:
		for b_i in range(runway_beacons.size()):
			var wave := 0.5 + 0.5 * sin(age * 4.2 - float(b_i % 5) * 0.85)
			runway_beacons[b_i].light_energy = 1.05 + 1.65 * wave * wave
