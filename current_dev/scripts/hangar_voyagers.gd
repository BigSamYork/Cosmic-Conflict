class_name HangarVoyagers
extends Node3D
## Populates a station hangar with 17 unique photorealistic Voyagers:
## - 8 on the aft parked-ship platforms, right next to each ship performing maintenance
## - 6 on the non-robot active repair slips (Port 0..2, Stbd 0..2), inspecting/servicing damaged hulls
## - 3 on the lower hangar apron, walking smooth closed patrol routes and working at deck diagnostic stanchions

const Voyager := preload("res://scripts/voyager_registry.gd")
const SCAN_SHADER := preload("res://shaders/inspection_sweep.gdshader")

const SHOULDER := Vector3(0.232, 0.445, 0.0)
const THIGH := 0.428
const SHIN := 0.407
const HIP_HEIGHT := 0.913
const ANKLE_HEIGHT := 0.101
const UPPER_ARM := 0.298
const FOREARM := 0.262
const STAFF_IDS := [33, 38, 46]
const TOOL_TIP_REACH := 0.245

# Free-legged / knee-high split-coat Voyagers with zero ankle-length skirts, veils, or sashes.
const FREE_STRIDE_IDS := [1, 2, 5, 7, 8, 9, 10, 12, 14, 22, 24, 25, 27, 28, 29, 30, 42, 43, 44, 47, 48, 49, 50]

enum TaskKind { WRENCH, SCANNER, CROUCH_INSPECT, DATAPAD }

static var _tool_mat_cache: StandardMaterial3D
static var _wrench_mesh_cache: ArrayMesh
static var _scanner_mesh_cache: ArrayMesh
static var _scanner_screen_mesh_cache: ArrayMesh
static var _stanchion_mesh_cache: ArrayMesh
static var _stanchion_screen_mesh_cache: ArrayMesh
static var _scan_fan_mesh_cache: QuadMesh
static var _scan_fan_mat_cache: ShaderMaterial
static var _tri_cache: Dictionary = {}

var platform_workers: Array[Dictionary] = []
var lower_walkers: Array[Dictionary] = []
var apron_stanchions: Array[Node3D] = []
var assigned_ids := PackedInt32Array()
var _quality: int = 1
var _reduced: bool = false

class CrewRig extends Node3D:
	var traveller_id: int = 0
	var visitor: Voyager
	var hips := Node3D.new()
	var chest := Node3D.new()
	var head := Node3D.new()
	var legs: Array[Node3D] = []
	var knees: Array[Node3D] = []
	var feet: Array[Node3D] = []
	var arms: Array[Node3D] = []
	var elbows: Array[Node3D] = []
	var palms: Array[Node3D] = []
	var fingers: Array[Node3D] = []
	var flaps: Array[Node3D] = []
	var jacket: MeshInstance3D
	var shadow: MeshInstance3D
	var wrench_prop: MeshInstance3D
	var scanner_prop: Node3D
	var scanner_beam: MeshInstance3D
	var scanner_glow: StandardMaterial3D
	var _foot_reach := 0.31
	var _hip_dip := 0.052
	var _has_staff := false
	var _meshes: Array[MeshInstance3D] = []

	func build(id: int, with_wrench: bool, with_scanner: bool) -> void:
		traveller_id = id
		name = "HangarVoyager_%02d" % id
		_has_staff = id in STAFF_IDS
		add_child(hips)
		hips.add_child(chest)
		chest.add_child(head)
		head.position = Vector3.UP * 0.57

		visitor = Voyager.new(id)
		jacket = visitor.mount("Chest", chest)
		visitor.mount("Head", head)
		visitor.mount_walker_hood(chest, head)

		for side: float in [-1.0, 1.0]:
			var suffix := "1" if side < 0.0 else "0"
			var leg := _joint(hips, legs, Vector3(0.095 * side, 0.0, 0.0))
			var knee := _joint(leg, knees, Vector3.DOWN * THIGH)
			var ankle := _joint(knee, feet, Vector3.DOWN * SHIN)
			if visitor.has_part("Flap" + suffix):
				flaps.append(visitor.mount("Flap" + suffix, leg))
			visitor.mount("Thigh" + suffix, leg)
			visitor.mount("Shin" + suffix, knee)
			visitor.mount("Foot" + suffix, ankle, Vector3.DOWN * 0.023)

			var shoulder := _joint(chest, arms, SHOULDER * Vector3(side, 1.0, 1.0))
			var elbow := _joint(chest, elbows)
			var palm := _joint(chest, palms)
			visitor.mount("Upper" + suffix, shoulder)
			visitor.mount("Fore" + suffix, elbow)
			visitor.mount("Palm" + suffix, palm)
			if visitor.has_part("Digits" + suffix):
				var knuckle := _joint(palm, fingers, Vector3.DOWN * 0.076)
				visitor.mount("Digits" + suffix, knuckle)
				if side < 0.0 and id in [5, 7]:
					var lead := Node3D.new()
					lead.position = knuckle.position
					palm.add_child(lead)
					visitor.mount("Index1" if visitor.chart else "Probe1", lead)

		visitor.finish(jacket)

		var tool_mat := HangarVoyagers._tool_material()
		if with_wrench:
			wrench_prop = MeshInstance3D.new()
			wrench_prop.name = "ServiceWrench"
			wrench_prop.mesh = HangarVoyagers._wrench_mesh()
			wrench_prop.material_override = tool_mat
			wrench_prop.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			wrench_prop.hide()
			palms[1].add_child(wrench_prop)

		if with_scanner:
			scanner_prop = Node3D.new()
			scanner_prop.name = "DiagnosticScanner"
			var body_mi := MeshInstance3D.new()
			body_mi.mesh = HangarVoyagers._scanner_mesh()
			body_mi.material_override = tool_mat
			body_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			scanner_prop.add_child(body_mi)
			var scr_mi := MeshInstance3D.new()
			scr_mi.mesh = HangarVoyagers._scanner_screen_mesh()
			scr_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			scanner_glow = StandardMaterial3D.new()
			scanner_glow.albedo_color = Color("#163844")
			scanner_glow.emission_enabled = true
			scanner_glow.emission = Color("#63f2e8") if (id % 2 == 0) else Color("#ffb866")
			scanner_glow.emission_energy_multiplier = 1.35
			scr_mi.material_override = scanner_glow
			scanner_prop.add_child(scr_mi)
			scanner_beam = MeshInstance3D.new()
			scanner_beam.name = "ScanFan"
			scanner_beam.mesh = HangarVoyagers._scan_fan_mesh()
			scanner_beam.material_override = HangarVoyagers._scan_fan_mat()
			scanner_beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			# Anchored directly at the twin sensor prong tips (y = -0.208), fanning forward along palm -Y.
			scanner_beam.transform = Transform3D(
				Basis(Vector3.RIGHT * 0.25, Vector3.DOWN * 0.34, Vector3.BACK),
				Vector3(0.0, -0.208, -0.016)
			)
			scanner_beam.hide()
			scanner_prop.add_child(scanner_beam)
			scanner_prop.hide()
			palms[1].add_child(scanner_prop)

		var extension := sqrt(maxf(0.01, pow(THIGH + SHIN, 2.0) - _foot_reach * _foot_reach))
		_hip_dip = maxf(0.048, HIP_HEIGHT - ANKLE_HEIGHT - extension + 0.003)
		shadow = StageArt.shadow(self, Vector3(0.0, 0.016, 0.0), Vector2(0.48, 0.52), 0.78)
		for ch in find_children("*", "MeshInstance3D", true, false):
			if ch != shadow and ch != scanner_beam:
				_meshes.append(ch as MeshInstance3D)

	func _joint(parent: Node3D, parts: Array[Node3D], at := Vector3.ZERO) -> Node3D:
		var node := Node3D.new()
		node.position = at
		parent.add_child(node)
		parts.append(node)
		return node

	func apply_quality(level: int, reduced: bool) -> void:
		var cast := GeometryInstance3D.SHADOW_CASTING_SETTING_ON if level >= 2 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for mi in _meshes:
			if is_instance_valid(mi) and mi != visitor.chart_panel:
				mi.cast_shadow = cast
		if scanner_glow != null:
			scanner_glow.emission_energy_multiplier = 0.55 if reduced else 1.45

	func stride_length() -> float:
		return 1.28

	func solve_legs(cycle: float, walk_blend: float, crouch: float, weight_shift: float) -> void:
		var walk_dip := _hip_dip * pow(cos(TAU * cycle), 2.0) * walk_blend
		hips.position.y = HIP_HEIGHT - walk_dip - crouch * 0.20
		hips.position.x = weight_shift * 0.032 * (1.0 - walk_blend)
		for i in 2:
			var phase := fposmod(cycle + float(i) * 0.5, 1.0)
			var passing := maxf(0.0, phase * 2.0 - 1.0)
			var stride_z := _foot_reach * (4.0 * phase - 1.0 if phase < 0.5 else 1.0 - 2.0 * smoothstep(0.0, 1.0, passing))
			var stance_z := (0.082 if i == 1 else -0.082) + crouch * (0.052 if i == 1 else -0.058)
			var z := lerpf(stance_z, stride_z, walk_blend)
			var lift := sin(PI * passing) * 0.110 * walk_blend
			var h := maxf(0.24, hips.position.y - ANKLE_HEIGHT - lift)
			var cosine := (h * h + z * z - THIGH * THIGH - SHIN * SHIN) / (2.0 * THIGH * SHIN)
			var bend := -acos(clampf(cosine, -1.0, 1.0))
			var thigh := atan2(-z, h) - atan2(SHIN * sin(bend), THIGH + SHIN * cos(bend))
			legs[i].rotation.x = thigh
			if i < flaps.size():
				flaps[i].rotation.x = 0.03 * sin(phase * TAU) * walk_blend - crouch * 0.07
			knees[i].rotation.x = bend
			feet[i].rotation = Vector3(-thigh - bend - lift * 1.75, 0.10 * (1.0 - 2.0 * float(i)), 0.0)

	func solve_arm(i: int, wrist: Vector3, wrist_basis: Basis, flare: float, finger_curl: float, walk_blend := 0.0) -> void:
		var from := arms[i].position
		var d := clampf(from.distance_to(wrist), 0.10, UPPER_ARM + FOREARM - 0.004)
		var axis := from.direction_to(wrist)
		var along := (d * d + UPPER_ARM * UPPER_ARM - FOREARM * FOREARM) / (2.0 * d)
		var side := 2.0 * float(i) - 1.0
		var hint := Vector3(side * (0.14 + flare), -0.68, 0.72) if walk_blend > 0.5 else Vector3(side * (0.24 + flare), -0.82, 0.62)
		var outward := hint.slide(axis).normalized()
		if outward.length_squared() < 0.01:
			outward = Vector3(side, 0.0, 0.0)
		var elbow := from + axis * along + outward * sqrt(maxf(0.0, UPPER_ARM * UPPER_ARM - along * along))
		palms[i].position = from + axis * d
		palms[i].basis = wrist_basis
		arms[i].quaternion = Quaternion(Vector3.DOWN, from.direction_to(elbow))
		elbows[i].position = elbow
		elbows[i].quaternion = Quaternion(Vector3.DOWN, elbow.direction_to(palms[i].position))
		if i < fingers.size():
			# Imported Digits carry Voyager.TURN (180 deg Y), so negative X curls fingers inward around palm/tools.
			fingers[i].rotation.x = -absf(finger_curl)
		if i == 0 and _has_staff:
			palms[0].global_basis = Basis(Vector3.UP, global_rotation.y).scaled_local(scale)


static func _tool_material() -> StandardMaterial3D:
	if _tool_mat_cache == null:
		_tool_mat_cache = StandardMaterial3D.new()
		_tool_mat_cache.vertex_color_use_as_albedo = true
		_tool_mat_cache.metallic = 0.58
		_tool_mat_cache.roughness = 0.36
	return _tool_mat_cache


static func _wrench_mesh() -> ArrayMesh:
	if _wrench_mesh_cache != null:
		return _wrench_mesh_cache
	var art := IndustrialArt.new()
	var alloy := Color("#b8c4cc")
	var grip := Color("#cc6c28")
	var dark := Color("#232c36")
	# Built along palm-local -Y (true grip axis extending straight out through knuckles toward work surface).
	art.rod(Vector3(0.0, 0.045, -0.014), Vector3(0.0, -0.075, -0.014), 0.015, grip, IndustrialArt.PAINT, 10)
	art.hoop(Vector3(0.0, 0.042, -0.014), Vector3.UP, 0.017, 0.004, dark, IndustrialArt.STEEL, 10)
	art.box(Vector3(0.0, -0.150, -0.014), Vector3(0.021, 0.165, 0.011), alloy, 0.003, Basis.IDENTITY, IndustrialArt.STEEL)
	art.rod(Vector3(0.0, -0.238, -0.021), Vector3(0.0, -0.238, -0.007), 0.032, alloy, IndustrialArt.STEEL, 12)
	for jaw_s: float in [-1.0, 1.0]:
		art.box(Vector3(jaw_s * 0.020, -0.264, -0.014), Vector3(0.012, 0.042, 0.013), alloy, 0.002, Basis(Vector3.BACK, jaw_s * 0.15), IndustrialArt.STEEL)
	_wrench_mesh_cache = art.mesh()
	return _wrench_mesh_cache


static func _scanner_mesh() -> ArrayMesh:
	if _scanner_mesh_cache != null:
		return _scanner_mesh_cache
	var art := IndustrialArt.new()
	# Built along palm-local -Y: compact armored hull scanner with twin brass sensor prongs at y = -0.208.
	art.box(Vector3(0.0, -0.105, -0.016), Vector3(0.128, 0.155, 0.022), Color("#2c3a47"), 0.005, Basis.IDENTITY, IndustrialArt.FRAME)
	art.box(Vector3(0.0, -0.168, -0.016), Vector3(0.104, 0.030, 0.028), Color("#596d7d"), 0.004, Basis.IDENTITY, IndustrialArt.STEEL)
	for s: float in [-1.0, 1.0]:
		art.rod(Vector3(s * 0.034, -0.180, -0.016), Vector3(s * 0.034, -0.208, -0.016), 0.0055, Color("#d89e52"), IndustrialArt.STEEL, 8)
	_scanner_mesh_cache = art.mesh()
	return _scanner_mesh_cache


static func _scanner_screen_mesh() -> ArrayMesh:
	if _scanner_screen_mesh_cache != null:
		return _scanner_screen_mesh_cache
	var art := IndustrialArt.new()
	art.box(Vector3(0.0, -0.102, -0.0285), Vector3(0.098, 0.108, 0.004), Color.WHITE, 0.001, Basis.IDENTITY, IndustrialArt.LIGHT)
	_scanner_screen_mesh_cache = art.mesh()
	return _scanner_screen_mesh_cache


static func _stanchion_mesh() -> ArrayMesh:
	if _stanchion_mesh_cache != null:
		return _stanchion_mesh_cache
	var art := IndustrialArt.new()
	var iron := Color("#394652")
	var steel := Color("#8d9ba6")
	var hazard := Color("#d89b38")
	var brass := Color("#c98a46")
	# Anchored on APRON (y=0) up to y=1.12m, front work panel & valve manifold at local +Z facing the technician.
	art.box(Vector3(0.0, 0.035, 0.0), Vector3(0.52, 0.07, 0.44), iron, 0.012, Basis.IDENTITY, IndustrialArt.FRAME)
	for sx: float in [-1.0, 1.0]:
		art.box(Vector3(sx * 0.22, 0.072, 0.0), Vector3(0.06, 0.012, 0.40), hazard, 0.002, Basis.IDENTITY, IndustrialArt.PAINT)
	art.box(Vector3(0.0, 0.54, -0.03), Vector3(0.24, 0.96, 0.20), iron, 0.015, Basis.IDENTITY, IndustrialArt.FRAME)
	for sy: float in [0.28, 0.58, 0.84]:
		art.box(Vector3(0.0, sy, 0.075), Vector3(0.26, 0.035, 0.025), steel, 0.004, Basis.IDENTITY, IndustrialArt.STEEL)
	# Angled upper diagnostic hood & brass calibration valves at y = 0.94..1.08m
	art.box(Vector3(0.0, 1.02, 0.02), Vector3(0.38, 0.20, 0.28), Color("#465664"), 0.014, Basis(Vector3.RIGHT, -0.38), IndustrialArt.STEEL)
	for sx: float in [-0.11, 0.0, 0.11]:
		art.rod(Vector3(sx, 0.88, 0.08), Vector3(sx, 0.88, 0.155), 0.018, brass, IndustrialArt.STEEL, 10)
		art.hoop(Vector3(sx, 0.88, 0.152), Vector3.BACK, 0.024, 0.005, hazard, IndustrialArt.STEEL, 10)
	art.rod(Vector3(-0.15, 0.07, -0.10), Vector3(-0.15, 0.96, -0.10), 0.026, brass, IndustrialArt.STEEL, 10)
	_stanchion_mesh_cache = art.mesh()
	return _stanchion_mesh_cache


static func _stanchion_screen_mesh() -> ArrayMesh:
	if _stanchion_screen_mesh_cache != null:
		return _stanchion_screen_mesh_cache
	var art := IndustrialArt.new()
	art.box(Vector3(0.0, 1.055, 0.132), Vector3(0.28, 0.12, 0.008), Color.WHITE, 0.001, Basis(Vector3.RIGHT, -0.38), IndustrialArt.LIGHT)
	_stanchion_screen_mesh_cache = art.mesh()
	return _stanchion_screen_mesh_cache


static func _scan_fan_mesh() -> QuadMesh:
	if _scan_fan_mesh_cache == null:
		_scan_fan_mesh_cache = QuadMesh.new()
		_scan_fan_mesh_cache.size = Vector2(1.0, 1.0)
		_scan_fan_mesh_cache.center_offset = Vector3.UP * 0.5
	return _scan_fan_mesh_cache


static func _scan_fan_mat() -> ShaderMaterial:
	if _scan_fan_mat_cache == null:
		_scan_fan_mat_cache = ShaderMaterial.new()
		_scan_fan_mat_cache.shader = SCAN_SHADER
	return _scan_fan_mat_cache


static func _hull_tri(mesh: Mesh) -> TriangleMesh:
	var key := mesh.get_rid().get_id()
	if not _tri_cache.has(key):
		_tri_cache[key] = mesh.generate_triangle_mesh()
	return _tri_cache[key]


func setup(station: Node3D) -> void:
	name = "HangarVoyagers"
	platform_workers.clear()
	lower_walkers.clear()
	apron_stanchions.clear()

	var addr := int(station.architecture.address) if station.get("architecture") != null else 0
	var cast := _pick_role_cast(addr)
	var stride_ids: PackedInt32Array = cast["stride"]
	var upright_ids: PackedInt32Array = cast["upright"]
	assigned_ids = cast["all"]

	var u_slot := 0
	var s_slot := 3 # indices 0..2 reserved for the 3 APRON walkers!

	# 1. Eight Aft Parked Ship Platforms (1 unique Voyager per platform next to their ship)
	for idx: int in station.parked_ships.size():
		var ship: Node3D = station.parked_ships[idx]
		var side: float = -1.0 if idx < 4 else 1.0
		var row: int = idx % 4
		var deck_y: float = -8.22 if row < 2 else 2.78
		var placement := _place_beside_parked_ship(ship, side, row, deck_y, idx)
		var raw_task: int = (idx + (1 if side > 0.0 else 0)) % 4
		var v_id: int
		if raw_task == TaskKind.CROUCH_INSPECT and s_slot < stride_ids.size():
			v_id = stride_ids[s_slot]
			s_slot += 1
		elif u_slot < upright_ids.size():
			v_id = upright_ids[u_slot]
			u_slot += 1
			if raw_task == TaskKind.CROUCH_INSPECT and v_id not in FREE_STRIDE_IDS:
				raw_task = TaskKind.WRENCH
		else:
			v_id = stride_ids[s_slot]
			s_slot += 1
		var rig := _spawn_worker(v_id, placement["pos"] as Vector3, float(placement["yaw"]), raw_task)
		var hull_pt_p := placement["hull_point"] as Vector3
		platform_workers.append({
			"rig": rig,
			"kind": "parked",
			"platform_index": idx,
			"ship": ship,
			"deck_y": deck_y,
			"task": raw_task,
			"phase": idx * 1.73 + 0.4,
			"hull_point": hull_pt_p,
		})

	# 2. Six Non-Robot Active Repair Slips: RepairBay_Port_0..2 and RepairBay_Stbd_0..2
	var repair_idx: int = 0
	var repair_tasks: Array[int] = [TaskKind.SCANNER, TaskKind.WRENCH, TaskKind.DATAPAD, TaskKind.CROUCH_INSPECT, TaskKind.SCANNER, TaskKind.WRENCH]
	for bay_name: String in ["RepairBay_Port_0", "RepairBay_Port_1", "RepairBay_Port_2", "RepairBay_Stbd_0", "RepairBay_Stbd_1", "RepairBay_Stbd_2"]:
		if not station.has_node(bay_name):
			continue
		var slip := station.get_node(bay_name) as Node3D
		var slip_row: int = int(bay_name.get_slice("_", 2))
		var cut_side: float = 1.0 if (slip_row % 2 == 0) else -1.0
		var craft: Node3D = null
		for ch in slip.get_children():
			if ch is Node3D and String(ch.name).begins_with("DamagedShip_"):
				craft = ch as Node3D
				break
		if craft == null:
			continue
		var placement := _place_on_repair_slip(slip, craft, cut_side, slip_row, repair_idx)
		var raw_task: int = repair_tasks[repair_idx % repair_tasks.size()]
		var v_id: int
		if raw_task == TaskKind.CROUCH_INSPECT and s_slot < stride_ids.size():
			v_id = stride_ids[s_slot]
			s_slot += 1
		elif u_slot < upright_ids.size():
			v_id = upright_ids[u_slot]
			u_slot += 1
			if raw_task == TaskKind.CROUCH_INSPECT and v_id not in FREE_STRIDE_IDS:
				raw_task = TaskKind.SCANNER
		else:
			v_id = stride_ids[s_slot]
			s_slot += 1
		var rig := _spawn_worker(v_id, placement["pos"] as Vector3, float(placement["yaw"]), raw_task)
		var hull_pt_r := placement["hull_point"] as Vector3
		platform_workers.append({
			"rig": rig,
			"kind": "repair",
			"bay_name": bay_name,
			"slip": slip,
			"ship": craft,
			"deck_y": slip.position.y,
			"task": raw_task,
			"phase": 2.1 + repair_idx * 2.05,
			"hull_point": hull_pt_r,
		})
		repair_idx += 1

	# 3. Three Lower-Platform Voyagers (strictly free-stride cast) + grounded diagnostic stanchions at stops
	var apron_y: float = float(station.get("APRON"))
	var routes := _lower_deck_routes(apron_y)
	for w_idx: int in mini(3, routes.size()):
		var r_spec: Dictionary = routes[w_idx]
		var w_id: int = stride_ids[w_idx]
		var rig := CrewRig.new()
		rig.build(w_id, true, true)
		add_child(rig)
		var stops: Array = r_spec["stops"]
		for st_spec: Dictionary in stops:
			if float(st_spec["dwell"]) > 0.01:
				var p0: Vector2 = st_spec["at"]
				var look_p: Vector2 = st_spec["look"]
				var dir2 := (look_p - p0).normalized()
				var stanchion_xz := p0 + dir2 * 0.62
				var work_world := Vector3(stanchion_xz.x - dir2.x * 0.08, apron_y + 0.98, stanchion_xz.y - dir2.y * 0.08)
				st_spec["work_world"] = work_world
				_spawn_apron_stanchion(Vector3(stanchion_xz.x, apron_y, stanchion_xz.y), atan2(-dir2.x, -dir2.y), w_idx)
		var compiled := _compile_route(stops, float(r_spec["speed"]))
		lower_walkers.append({
			"rig": rig,
			"deck_y": apron_y,
			"route": compiled,
			"phase": float(r_spec["phase"]),
			"walker_index": w_idx,
		})

	# Refresh exact 17 assigned IDs in spawn order for deterministic telemetry.
	var final_ids := PackedInt32Array()
	for pw in platform_workers:
		final_ids.append((pw["rig"] as CrewRig).traveller_id)
	for lw in lower_walkers:
		final_ids.append((lw["rig"] as CrewRig).traveller_id)
	assigned_ids = final_ids


func _spawn_apron_stanchion(at: Vector3, walker_yaw: float, idx: int) -> void:
	var st := Node3D.new()
	st.name = "ApronStanchion_%d_%d" % [idx, apron_stanchions.size()]
	st.position = at
	# Stanchion front (+Z) faces back toward the approaching walker (-Z along walker_yaw).
	st.rotation.y = walker_yaw
	var body := MeshInstance3D.new()
	body.mesh = _stanchion_mesh()
	body.material_override = _tool_material()
	body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	st.add_child(body)
	var scr := MeshInstance3D.new()
	scr.mesh = _stanchion_screen_mesh()
	scr.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var smat := StandardMaterial3D.new()
	smat.albedo_color = Color("#122b36")
	smat.emission_enabled = true
	smat.emission = Color("#5ce8dc") if (apron_stanchions.size() % 2 == 0) else Color("#ffb25c")
	smat.emission_energy_multiplier = 1.15
	scr.material_override = smat
	st.add_child(scr)
	StageArt.shadow(st, Vector3(0.0, 0.015, 0.0), Vector2(0.58, 0.50), 0.76)
	add_child(st)
	apron_stanchions.append(st)


static func _pick_role_cast(station_addr: int) -> Dictionary:
	var pool: Array[int] = []
	var review := Voyager.review_id()
	for id: int in Voyager.FLOOR:
		if id != review:
			pool.append(id)
	var rng := RandomNumberGenerator.new()
	rng.seed = int(station_addr) * 2654435761 + 73856093
	for i in range(pool.size() - 1, 0, -1):
		var j := rng.randi_range(0, i)
		var tmp: int = pool[i]
		pool[i] = pool[j]
		pool[j] = tmp
	var selected: Array[int] = []
	if review > 0 and review in Voyager.FLOOR:
		selected.append(review)
	# Guarantee at least 6 FREE_STRIDE_IDS (3 walkers + up to 3 crouch slots) inside the 17 unique draws.
	for id in pool:
		if selected.size() >= 17:
			break
		if id in FREE_STRIDE_IDS and selected.filter(func(x: int) -> bool: return x in FREE_STRIDE_IDS).size() < 6:
			selected.append(id)
	for id in pool:
		if selected.size() >= 17:
			break
		if id not in selected:
			selected.append(id)
	var stride := PackedInt32Array()
	var upright := PackedInt32Array()
	var all_ids := PackedInt32Array()
	for id in selected:
		all_ids.append(id)
		if id in FREE_STRIDE_IDS:
			stride.append(id)
		else:
			upright.append(id)
	return {"stride": stride, "upright": upright, "all": all_ids}


func _spawn_worker(id: int, at: Vector3, yaw: float, task: int) -> CrewRig:
	var rig := CrewRig.new()
	var need_wrench := task in [TaskKind.WRENCH, TaskKind.CROUCH_INSPECT]
	var need_scanner := task in [TaskKind.SCANNER, TaskKind.DATAPAD]
	rig.build(id, need_wrench, need_scanner)
	rig.position = at
	rig.rotation.y = yaw
	add_child(rig)
	return rig


func _place_beside_parked_ship(ship: Node3D, side: float, row: int, deck_y: float, idx: int) -> Dictionary:
	var hull_mi := ship.get_child(0) as MeshInstance3D
	var tri := _hull_tri(hull_mi.mesh)
	var aabb := hull_mi.mesh.get_aabb()
	var xf := ship.transform * hull_mi.transform
	var inv := xf.affine_inverse()
	var deck_tri := _station_deck_tri(ship.get_parent())
	var gear_tri: TriangleMesh = null
	var gear_inv := Transform3D.IDENTITY
	if ship.has_node("LandingGear"):
		var gear_node := ship.get_node("LandingGear") as Node3D
		if gear_node.get_child_count() > 0 and gear_node.get_child(0) is MeshInstance3D:
			var g_mi := gear_node.get_child(0) as MeshInstance3D
			gear_tri = _hull_tri(g_mi.mesh)
			gear_inv = (ship.transform * gear_node.transform * g_mi.transform).affine_inverse()

	# Safe platform bounds valid across both Astra and all PortInterior halls.
	var min_abs_x := 13.8 if (row % 2 == 0) else 31.2
	var max_abs_x := 28.5 if (row % 2 == 0) else 46.0
	var min_z := -57.0
	var max_z := -33.0
	if row == 1:
		# Keep >= 7 m aft of the SideGantry drop zone at z = -44.8.
		min_z = -67.0
		max_z = -52.2
	elif row >= 2:
		min_z = -84.0
		max_z = -60.0

	var stand_gap := 0.64 if (idx % 2 == 0) else 0.70
	var z_fracs := PackedFloat32Array([-0.58, -0.32, 0.35, -0.72, 0.55, 0.0])
	if row == 1:
		z_fracs = PackedFloat32Array([-0.62, -0.42, -0.78, -0.22, 0.25])
	elif idx % 3 == 1:
		z_fracs = PackedFloat32Array([0.38, -0.45, -0.65, 0.15, -0.25])
	elif idx % 3 == 2:
		z_fracs = PackedFloat32Array([-0.35, 0.48, -0.68, 0.22, -0.15])

	var x_signs := PackedFloat32Array([-side, side]) if (idx % 2 == 0) else PackedFloat32Array([side, -side])
	for zf: float in z_fracs:
		var z_loc := lerpf(aabb.position.z, aabb.end.z, clampf(0.5 + zf * 0.5, 0.08, 0.92))
		for xs: float in x_signs:
			var target_world := xf * Vector3(0.0, aabb.get_center().y, z_loc)
			target_world.y = deck_y + 1.42
			var dir_out := (xf.basis * Vector3(xs, 0.0, zf * 0.28)).slide(Vector3.UP).normalized()
			var far_world := Vector3(target_world.x, deck_y, target_world.z) + dir_out * 11.5
			var best_dist := -1.0
			var hit_world := target_world
			for h_off: float in [0.95, 1.32, 1.58, 1.85, 2.15]:
				var from_p := Vector3(far_world.x, deck_y + h_off, far_world.z)
				var to_p := Vector3(target_world.x, deck_y + h_off, target_world.z)
				var hit := tri.intersect_segment(inv * from_p, inv * to_p)
				if not hit.is_empty():
					var hw: Vector3 = xf * Vector3(hit["position"])
					var d := Vector2(hw.x - target_world.x, hw.z - target_world.z).dot(Vector2(dir_out.x, dir_out.z))
					if d > best_dist:
						best_dist = d
						hit_world = hw
			if best_dist < 0.0:
				continue
			var stand := Vector3(hit_world.x, deck_y, hit_world.z) + dir_out * stand_gap
			if signf(stand.x) != side or absf(stand.x) < min_abs_x or absf(stand.x) > max_abs_x:
				continue
			if stand.z < min_z or stand.z > max_z:
				continue
			if deck_tri != null and not _has_deck_support(deck_tri, stand, deck_y):
				continue
			if not _clear_of_hull(tri, inv, stand, 0.44):
				continue
			if gear_tri != null and not _clear_of_gear(gear_tri, gear_inv, stand, 0.50):
				continue
			var contact := Vector3(hit_world.x, clampf(hit_world.y, deck_y + 1.28, deck_y + 1.74), hit_world.z)
			var to_ship := Vector3(contact.x - stand.x, 0.0, contact.z - stand.z)
			var yaw := atan2(-to_ship.x, -to_ship.z)
			return {"pos": stand, "yaw": yaw, "hull_point": contact}

	var nose_world := xf * Vector3(0.0, 0.0, aabb.position.z - 0.85)
	var fallback := Vector3(
		side * clampf(absf(nose_world.x), min_abs_x, max_abs_x),
		deck_y,
		clampf(nose_world.z, min_z, max_z)
	)
	var look := ship.position - fallback
	var fb_contact := fallback + Vector3(look.x, 0.0, look.z).normalized() * 0.66 + Vector3.UP * 1.45
	return {"pos": fallback, "yaw": atan2(-look.x, -look.z), "hull_point": fb_contact}


func _place_on_repair_slip(slip: Node3D, craft: Node3D, cut_side: float, _slip_row: int, repair_idx: int) -> Dictionary:
	var hull_mi := craft.get_child(0) as MeshInstance3D
	var tri := _hull_tri(hull_mi.mesh)
	var xf := craft.transform * hull_mi.transform
	var inv := xf.affine_inverse()
	var intact_side := -cut_side
	var deck_y := slip.position.y

	# Collect hydraulic support stands (stand_*) on slip so workers never overlap jacks or beams.
	var stand_tris: Array[Dictionary] = []
	for ch in slip.get_children():
		if ch is MeshInstance3D and String(ch.name).begins_with("stand_") and (ch as MeshInstance3D).mesh != null:
			var smi := ch as MeshInstance3D
			stand_tris.append({"tri": _hull_tri(smi.mesh), "inv": smi.transform.affine_inverse()})

	var z_candidates := PackedFloat32Array([0.35, 6.35, -0.45, 5.85, 1.05, 6.85]) if (repair_idx % 2 == 0) else PackedFloat32Array([6.25, 0.25, 5.75, -0.50, 6.80, 0.95])
	var stand_gap := 0.66
	for z_slip: float in z_candidates:
		var dir_out := Vector3(intact_side, 0.0, 0.18 if z_slip > 3.0 else 0.0).normalized()
		var target_s := Vector3(0.0, 1.35, z_slip if absf(z_slip) < 4.5 else clampf(z_slip, -4.2, 4.2))
		var far_s := target_s + dir_out * 9.5
		var best_dist := -1.0
		var hit_s := target_s
		for h_off: float in [0.85, 1.25, 1.55, 1.85, 2.25]:
			var from_p := Vector3(far_s.x, h_off, far_s.z)
			var to_p := Vector3(target_s.x, h_off, target_s.z)
			var hit := tri.intersect_segment(inv * from_p, inv * to_p)
			if not hit.is_empty():
				var hs: Vector3 = xf * Vector3(hit["position"])
				var d := Vector2(hs.x - target_s.x, hs.z - target_s.z).dot(Vector2(dir_out.x, dir_out.z))
				if d > best_dist:
					best_dist = d
					hit_s = hs
		var stand_s: Vector3
		if best_dist >= 0.0:
			stand_s = Vector3(hit_s.x, 0.0, hit_s.z) + dir_out * stand_gap
		else:
			var body_box: AABB = slip.get_meta("body_box")
			var edge_x := body_box.position.x if intact_side < 0.0 else body_box.end.x
			stand_s = Vector3(edge_x + intact_side * stand_gap, 0.0, z_slip)
			hit_s = Vector3(edge_x, 1.38, clampf(z_slip, body_box.position.z + 0.5, body_box.end.z - 0.5))

		if absf(stand_s.x) > 5.35 and stand_s.z > -7.4 and stand_s.z < 5.55:
			continue
		if Vector2(stand_s.x, stand_s.z - (-3.4)).length() < 2.25:
			continue
		if absf(stand_s.x) > 11.5 or stand_s.z < -8.5 or stand_s.z > 13.5:
			continue
		if not _clear_of_hull(tri, inv, stand_s, 0.44):
			continue
		var jack_hit := false
		for st_d: Dictionary in stand_tris:
			if not _clear_of_gear(st_d["tri"] as TriangleMesh, st_d["inv"] as Transform3D, stand_s, 0.54):
				jack_hit = true
				break
		if jack_hit:
			continue

		var world_pos := slip.position + stand_s
		world_pos.y = deck_y
		var contact_s := Vector3(hit_s.x, clampf(hit_s.y, 1.22, 1.72), hit_s.z)
		var world_hit := slip.position + contact_s
		var look := world_hit - world_pos
		return {"pos": world_pos, "yaw": atan2(-look.x, -look.z), "hull_point": world_hit}

	var fallback_s := Vector3(intact_side * 4.95, 0.0, 6.25)
	var fb_world := slip.position + fallback_s
	fb_world.y = deck_y
	var fb_hit := slip.position + Vector3(intact_side * 4.30, 1.42, 6.05)
	var fb_look := fb_hit - fb_world
	return {"pos": fb_world, "yaw": atan2(-fb_look.x, -fb_look.z), "hull_point": fb_hit}


static func _station_deck_tri(station: Node) -> TriangleMesh:
	if station == null or station.get_child_count() == 0:
		return null
	var term := station.get_child(0)
	if term == null:
		return null
	var hall := term.get_node_or_null("PressureHall") as MeshInstance3D
	if hall != null and hall.mesh != null:
		return _hull_tri(hall.mesh)
	for ch in term.get_children():
		if ch is MeshInstance3D and ch.name != &"Annulus" and (ch as MeshInstance3D).mesh != null:
			return _hull_tri((ch as MeshInstance3D).mesh)
	return null


static func _has_deck_support(deck_tri: TriangleMesh, stand_world: Vector3, expected_y: float) -> bool:
	for off: Vector3 in [Vector3.ZERO, Vector3(0.22, 0, 0), Vector3(-0.22, 0, 0), Vector3(0, 0, 0.22), Vector3(0, 0, -0.22)]:
		var p := stand_world + off
		var hit := deck_tri.intersect_segment(p + Vector3.UP * 0.45, p + Vector3.DOWN * 0.45)
		if hit.is_empty() or absf(Vector3(hit["position"]).y - expected_y) > 0.08:
			return false
	return true


static func _clear_of_hull(tri: TriangleMesh, inv_hull: Transform3D, stand_local: Vector3, radius: float) -> bool:
	# Checks full vertical clearance up to 2.28m so tall crests/antlers (e.g. v14, v16, v31) never clip hulls.
	for h: float in [0.30, 0.90, 1.45, 1.85, 2.28]:
		var c := stand_local + Vector3.UP * h
		for dir: Vector3 in [Vector3(radius, 0, 0), Vector3(-radius, 0, 0), Vector3(0, 0, radius), Vector3(0, 0, -radius), Vector3(0, 0.18, 0)]:
			if not tri.intersect_segment(inv_hull * (c - dir), inv_hull * (c + dir)).is_empty():
				return false
	return true


static func _clear_of_gear(gear_tri: TriangleMesh, inv_gear: Transform3D, stand_world: Vector3, radius: float) -> bool:
	for dx: float in [-radius, 0.0, radius]:
		for dz: float in [-radius, 0.0, radius]:
			var p := stand_world + Vector3(dx, 0.0, dz)
			if not gear_tri.intersect_segment(inv_gear * (p + Vector3.UP * 1.8), inv_gear * (p + Vector3.DOWN * 0.1)).is_empty():
				return false
	return true


static func _lower_deck_routes(_apron_y: float) -> Array[Dictionary]:
	# Grounded strictly on APRON = -25.325 at |x| in [15.6..18.6], outside z in [-16.0, +24.0].
	# Each dwell stop spawns a grounded ApronStanchion 0.62 m along the look vector.
	return [
		{
			"speed": 1.16,
			"phase": 0.0,
			"stops": [
				{"at": Vector2(-15.65, 26.2), "look": Vector2(-12.5, 26.2), "dwell": 5.2, "task": TaskKind.CROUCH_INSPECT},
				{"at": Vector2(-18.35, 28.8), "look": Vector2(-22.0, 28.8), "dwell": 4.8, "task": TaskKind.SCANNER},
				{"at": Vector2(-15.75, 33.0), "look": Vector2(-12.5, 33.0), "dwell": 4.6, "task": TaskKind.WRENCH},
				{"at": Vector2(-18.25, 26.5), "look": Vector2(-15.65, 26.2), "dwell": 0.0, "task": TaskKind.SCANNER},
			],
		},
		{
			"speed": 1.12,
			"phase": 9.4,
			"stops": [
				{"at": Vector2(15.75, 36.4), "look": Vector2(12.5, 36.4), "dwell": 5.4, "task": TaskKind.SCANNER},
				{"at": Vector2(15.65, 49.4), "look": Vector2(12.5, 49.4), "dwell": 4.8, "task": TaskKind.CROUCH_INSPECT},
				{"at": Vector2(18.45, 48.0), "look": Vector2(22.0, 48.0), "dwell": 4.9, "task": TaskKind.WRENCH},
				{"at": Vector2(18.35, 37.0), "look": Vector2(15.75, 36.4), "dwell": 0.0, "task": TaskKind.WRENCH},
			],
		},
		{
			"speed": 1.14,
			"phase": 19.7,
			"stops": [
				{"at": Vector2(-15.80, -20.6), "look": Vector2(-12.5, -20.6), "dwell": 5.0, "task": TaskKind.SCANNER},
				{"at": Vector2(-15.85, -29.6), "look": Vector2(-12.5, -29.6), "dwell": 5.1, "task": TaskKind.CROUCH_INSPECT},
				{"at": Vector2(-18.35, -28.4), "look": Vector2(-22.0, -28.4), "dwell": 4.6, "task": TaskKind.DATAPAD},
				{"at": Vector2(-18.25, -21.2), "look": Vector2(-15.80, -20.6), "dwell": 0.0, "task": TaskKind.DATAPAD},
			],
		},
	]


static func _compile_route(stops: Array, speed: float) -> Dictionary:
	var segments: Array[Dictionary] = []
	var t_cursor := 0.0
	var cycle_cursor := 0.0
	var stride_len := 1.28
	var n := stops.size()
	for i in n:
		var cur: Dictionary = stops[i]
		var nxt: Dictionary = stops[(i + 1) % n]
		var p0: Vector2 = cur["at"]
		var p1: Vector2 = nxt["at"]
		var prev_p: Vector2 = stops[(i - 1 + n) % n]["at"]
		var in_dir := (p0 - prev_p).normalized()
		var out_dir := (p1 - p0).normalized()
		var in_yaw := atan2(-in_dir.x, -in_dir.y)
		var out_yaw := atan2(-out_dir.x, -out_dir.y)
		var dwell := float(cur["dwell"])
		if dwell > 0.01:
			var look_dir := ((cur["look"] as Vector2) - p0).normalized()
			var task_yaw := atan2(-look_dir.x, -look_dir.y)
			segments.append({
				"kind": "dwell",
				"t0": t_cursor,
				"t1": t_cursor + dwell,
				"p0": p0,
				"p1": p0,
				"c0": cycle_cursor,
				"c1": cycle_cursor,
				"in_yaw": in_yaw,
				"task_yaw": task_yaw,
				"out_yaw": out_yaw,
				"task": int(cur["task"]),
				"work_world": cur.get("work_world", Vector3(p0.x + look_dir.x * 0.56, -24.34, p0.y + look_dir.y * 0.56)),
			})
			t_cursor += dwell
		var leg_len := p0.distance_to(p1)
		var leg_dur := maxf(0.8, leg_len / speed)
		var half_strides := maxi(2, roundi(2.0 * leg_len / stride_len))
		var c_span := 0.5 * float(half_strides)
		segments.append({
			"kind": "walk",
			"t0": t_cursor,
			"t1": t_cursor + leg_dur,
			"p0": p0,
			"p1": p1,
			"c0": cycle_cursor,
			"c1": cycle_cursor + c_span,
			"in_yaw": out_yaw,
			"task_yaw": out_yaw,
			"out_yaw": out_yaw,
			"task": int(cur["task"]),
			"work_world": Vector3.ZERO,
		})
		t_cursor += leg_dur
		cycle_cursor += c_span
	return {"segments": segments, "period": t_cursor, "total_cycles": cycle_cursor}


func apply_quality(level: int, reduced: bool) -> void:
	_quality = level
	_reduced = reduced
	for w in platform_workers:
		(w["rig"] as CrewRig).apply_quality(level, reduced)
	for w in lower_walkers:
		(w["rig"] as CrewRig).apply_quality(level, reduced)


func advance(delta: float, age: float, reduced: bool) -> void:
	_reduced = reduced
	var dt := clampf(delta if delta > 0.0 else 0.016, 0.004, 0.1)
	for w in platform_workers:
		_pose_stationary_worker(
			w["rig"] as CrewRig,
			int(w["task"]),
			age + float(w["phase"]),
			1.0,
			reduced,
			dt,
			0.0,
			0.0,
			0.0,
			w["hull_point"] as Vector3
		)
	for w in lower_walkers:
		_pose_lower_walker(w, age, reduced, dt)


static func _aim_palm_basis(aim_dir: Vector3, roll_angle := 0.0) -> Basis:
	# Palm local -Y points straight along aim_dir (wrist -> work surface) so tools align with the hull/stanchion.
	var dir := aim_dir.normalized()
	if dir.length_squared() < 0.01:
		dir = Vector3.FORWARD
	var y_axis := -dir
	var up_ref := Vector3.UP.slide(dir)
	if up_ref.length_squared() < 0.005:
		up_ref = Vector3.BACK.slide(dir)
	var z_axis := -up_ref.normalized()
	var x_axis := y_axis.cross(z_axis).normalized()
	var base := Basis(x_axis, y_axis, z_axis)
	return Basis(dir, roll_angle) * base if absf(roll_angle) > 0.001 else base


func _pose_stationary_worker(rig: CrewRig, task: int, t: float, task_blend: float, reduced: bool, dt: float, walk_cycle := 0.0, walk_blend := 0.0, yaw_vel := 0.0, target_station := Vector3.ZERO) -> void:
	var work := task_blend * (1.0 - walk_blend)
	var motion_scale := 0.35 if reduced else 1.0
	var breath := sin(t * 1.65) * motion_scale
	var inspect_up := smoothstep(0.74, 0.84, fposmod(t * 0.13, 1.0)) * (1.0 - smoothstep(0.92, 0.99, fposmod(t * 0.13, 1.0)))
	var crouch := 0.0
	var shift := sin(t * 0.78) * motion_scale
	var lean_fwd := 0.0
	var chest_yaw := 0.0
	var head_pitch := 0.0
	var head_yaw := 0.0
	var glance := 0.0
	var focus := 0.0
	var scan := 0.0

	if task == TaskKind.CROUCH_INSPECT:
		var cyc := fposmod(t * 0.16, 1.0)
		var kneel := smoothstep(0.06, 0.20, cyc) * (1.0 - smoothstep(0.70, 0.86, cyc))
		crouch = kneel * (0.52 if reduced else 0.86)
		lean_fwd = lerpf(-0.08, -0.24, crouch)
		chest_yaw = 0.07 * sin(t * 2.2) * motion_scale
	elif task == TaskKind.WRENCH:
		lean_fwd = -0.12 * (1.0 - 0.45 * inspect_up)
		chest_yaw = -0.08 + 0.07 * maxf(0.0, sin(t * 2.85) * motion_scale)
	elif task == TaskKind.SCANNER:
		lean_fwd = -0.07
		chest_yaw = -0.11 * sin(t * 1.35) * motion_scale
	else:
		var lp := 0.5 + 0.5 * sin(t * 0.88)
		lean_fwd = -0.06 * lp
		chest_yaw = lerpf(0.14, -0.07, lp)

	# Solve legs & torso first so chest transform is exact when transforming target_station into chest space!
	var swing := cos(TAU * walk_cycle)
	rig.solve_legs(walk_cycle, walk_blend, crouch * work, shift)
	rig.hips.rotation.y = 0.065 * swing * walk_blend + chest_yaw * 0.25 * work
	rig.chest.position.y = 0.004 * breath
	rig.chest.rotation = Vector3(
		lean_fwd * work + 0.032 * walk_blend,
		-0.135 * swing * walk_blend + chest_yaw * 0.75 * work,
		-0.035 * swing * walk_blend + 0.02 * shift * work
	)

	# Natural relaxed walking arms (dropped lower, natural backward elbow bend).
	var w_l := Vector3(-0.242, -0.032 + 0.032 * absf(swing), -0.025 + swing * 0.165 * walk_blend)
	var w_r := Vector3(0.242, -0.032 + 0.032 * absf(swing), -0.025 - swing * 0.165 * walk_blend)
	var b_l := Basis(Vector3.UP, -0.35) * Basis(Vector3.RIGHT, 0.18 - 0.30 * swing * walk_blend)
	var b_r := Basis(Vector3.UP, 0.35) * Basis(Vector3.RIGHT, 0.18 + 0.30 * swing * walk_blend)
	var curl_l := 0.36
	var curl_r := 0.36

	# Compute exact chest-local surface target so the tool tip lands within 0.03-0.05 m of the hull or stanchion!
	var chest_xf := rig.transform * rig.hips.transform * rig.chest.transform
	var raw_local := chest_xf.affine_inverse() * target_station if target_station != Vector3.ZERO else Vector3(0.08, 0.46, -0.66)
	raw_local.z = minf(-0.34, raw_local.z)
	raw_local.x = clampf(raw_local.x, -0.32, 0.36)
	raw_local.y = clampf(raw_local.y, 0.06, 0.88)

	var sh_r := rig.arms[1].position
	var task_l := w_l
	var task_r := w_r
	var tb_l := b_l
	var tb_r := b_r
	var tc_l := 0.55
	var tc_r := 0.95

	match task:
		TaskKind.WRENCH:
			var stroke := sin(t * 2.85) * motion_scale
			var bolt_pt := raw_local + Vector3(0.0, 0.015 * stroke, 0.025)
			var dir_to_bolt := sh_r.direction_to(bolt_pt)
			var max_tip := UPPER_ARM + FOREARM + TOOL_TIP_REACH - 0.025
			var tip_dist := clampf(sh_r.distance_to(bolt_pt) - 0.035, 0.36, max_tip)
			task_r = sh_r + dir_to_bolt * (tip_dist - TOOL_TIP_REACH)
			tb_r = _aim_palm_basis(dir_to_bolt, 0.42 * stroke)
			var brace_pt := Vector3(-0.18, clampf(bolt_pt.y - 0.08, 0.22, 0.62), maxf(-0.44, bolt_pt.z + 0.16))
			task_l = brace_pt
			tb_l = _aim_palm_basis(rig.arms[0].position.direction_to(bolt_pt))
			tc_r = 1.05
			tc_l = 0.68
			var elev := clampf(atan2(bolt_pt.y - 0.57, maxf(0.35, -bolt_pt.z)), -0.22, 0.25)
			head_pitch = lerpf(elev, 0.24, inspect_up)
			head_yaw = lerpf(0.07 * sin(t * 1.1), -0.22, inspect_up)
			glance = clampf(head_yaw, -0.45, 0.45)
			focus = 0.25 * (1.0 - inspect_up)
		TaskKind.SCANNER:
			var sweep_x := sin(t * 1.35) * motion_scale
			var sweep_y := cos(t * 0.92) * motion_scale
			scan = 0.5 + 0.5 * sweep_y
			var scan_pt := raw_local + Vector3(0.11 * sweep_x, 0.08 * sweep_y, 0.0)
			var dir_scan := sh_r.direction_to(scan_pt)
			# Hold scanner prongs ~0.26 m off surface so the 0.34 m laser ScanFan illuminates the plating cleanly.
			var wrist_dist := clampf(sh_r.distance_to(scan_pt) - 0.44, 0.26, UPPER_ARM + FOREARM - 0.04)
			task_r = sh_r + dir_scan * wrist_dist
			tb_r = _aim_palm_basis(dir_scan, -0.14 * sweep_x)
			task_l = Vector3(-0.17, 0.24 + 0.015 * breath, -0.30)
			tb_l = _aim_palm_basis(Vector3(0.08, 0.05, -0.95))
			tc_r = 0.95
			tc_l = 0.58
			var elev_s := clampf(atan2(scan_pt.y - 0.57, maxf(0.35, -scan_pt.z)), -0.20, 0.24)
			head_pitch = lerpf(elev_s, 0.24, inspect_up)
			head_yaw = -0.16 * sweep_x
			glance = -0.26 * sweep_x
			focus = 0.35
		TaskKind.CROUCH_INSPECT:
			var reach_osc := sin(t * 2.4) * motion_scale
			var low_pt := raw_local + Vector3(0.02 * reach_osc, -0.04 * crouch, 0.02)
			var dir_low := sh_r.direction_to(low_pt)
			var max_tip_c := UPPER_ARM + FOREARM + TOOL_TIP_REACH - 0.025
			var tip_dist_c := clampf(sh_r.distance_to(low_pt) - 0.035, 0.36, max_tip_c)
			task_r = sh_r + dir_low * (tip_dist_c - TOOL_TIP_REACH)
			tb_r = _aim_palm_basis(dir_low, 0.36 * reach_osc)
			task_l = Vector3(-0.18, clampf(low_pt.y - 0.04, 0.14, 0.42), -0.34)
			tb_l = _aim_palm_basis(rig.arms[0].position.direction_to(low_pt))
			tc_r = 1.05
			tc_l = 0.72
			var elev_c := clampf(atan2(low_pt.y - 0.57, maxf(0.35, -low_pt.z)), -0.25, 0.22)
			head_pitch = elev_c
			head_yaw = 0.14 * sin(t * 0.95)
			glance = clampf(head_yaw, -0.45, 0.45)
			focus = 0.4 * crouch
		TaskKind.DATAPAD:
			var look_pad := 0.5 + 0.5 * sin(t * 0.88)
			var tap := maxf(0.0, sin(t * 4.1)) * motion_scale * look_pad
			# Right hand holds diagnostic scanner/datapad angled toward hull & eyes; left hand taps readout or points to hull.
			var pad_aim := Vector3(-0.08, 0.12, -0.96).normalized().lerp(sh_r.direction_to(raw_local), 1.0 - look_pad).normalized()
			task_r = Vector3(0.13, 0.28 + 0.015 * breath, -0.34).lerp(sh_r + pad_aim * 0.38, 1.0 - look_pad)
			tb_r = _aim_palm_basis(pad_aim)
			if not rig._has_staff:
				var l_aim := rig.arms[0].position.direction_to(raw_local)
				task_l = Vector3(-0.02, 0.31 - 0.02 * tap, -0.34).lerp(rig.arms[0].position + l_aim * 0.42, 1.0 - look_pad)
				tb_l = _aim_palm_basis(Vector3(0.22, -0.10, -0.95)).slerp(_aim_palm_basis(l_aim), 1.0 - look_pad)
			tc_r = 0.95
			tc_l = lerpf(0.32 + 0.40 * tap, 0.22, 1.0 - look_pad)
			head_pitch = lerpf(0.20, -0.24, look_pad)
			head_yaw = lerpf(0.18, -0.06, look_pad)
			glance = clampf(head_yaw, -0.45, 0.45)
			focus = 0.45 * look_pad

	var show_wrench := work > 0.25 and task in [TaskKind.WRENCH, TaskKind.CROUCH_INSPECT]
	var show_scan := work > 0.25 and (not show_wrench) and task in [TaskKind.SCANNER, TaskKind.DATAPAD]
	if rig.wrench_prop != null:
		rig.wrench_prop.visible = show_wrench
	if rig.scanner_prop != null:
		rig.scanner_prop.visible = show_scan
		if rig.scanner_beam != null:
			rig.scanner_beam.visible = show_scan and not reduced and task == TaskKind.SCANNER and work > 0.65

	var walk_head_yaw := 0.075 * sin(walk_cycle * TAU + float(rig.traveller_id)) * walk_blend
	rig.head.rotation = Vector3(
		clampf(head_pitch * work + 0.015 * breath, -0.27, 0.27),
		walk_head_yaw + head_yaw * work,
		0.03 * sin(t * 0.72) * work
	)

	var blink := exp(-pow((fposmod(t + float(rig.traveller_id) * 0.41, 3.7) - 1.6) / 0.085, 2.0))
	rig.visitor.animate(
		walk_cycle * TAU if walk_blend > 0.2 else t,
		0.0,
		reduced,
		glance * work,
		focus * work,
		0.0 if reduced else blink,
		scan * work,
		walk_blend,
		yaw_vel,
		dt
	)

	rig.solve_arm(0, w_l.lerp(task_l, work), b_l.slerp(tb_l, work), 0.12 * work, lerpf(curl_l, tc_l, work), walk_blend)
	rig.solve_arm(1, w_r.lerp(task_r, work), b_r.slerp(tb_r, work), 0.16 * work, lerpf(curl_r, tc_r, work), walk_blend)


func _pose_lower_walker(entry: Dictionary, age: float, reduced: bool, dt: float) -> void:
	var rig := entry["rig"] as CrewRig
	var route: Dictionary = entry["route"]
	var period: float = route["period"]
	var segments: Array = route["segments"]
	var local_t := fposmod(age + float(entry["phase"]), period)
	var deck_y: float = entry["deck_y"]

	var seg: Dictionary = segments[segments.size() - 1]
	for cand: Dictionary in segments:
		if local_t >= float(cand["t0"]) and local_t < float(cand["t1"]):
			seg = cand
			break

	var t0 := float(seg["t0"])
	var t1 := float(seg["t1"])
	var dur := maxf(0.001, t1 - t0)
	var u := clampf((local_t - t0) / dur, 0.0, 1.0)

	if seg["kind"] == "walk":
		var p0: Vector2 = seg["p0"]
		var p1: Vector2 = seg["p1"]
		var c0 := float(seg["c0"])
		var c1 := float(seg["c1"])
		var prev_is_dwell := _neighbor_is_dwell(segments, seg, -1)
		var next_is_dwell := _neighbor_is_dwell(segments, seg, 1)
		var progress := _smooth_leg_progress(u, prev_is_dwell, next_is_dwell)
		var pos2 := p0.lerp(p1, progress)
		var cycle := lerpf(c0, c1, progress)
		var base_yaw := float(seg["out_yaw"])
		if not prev_is_dwell and local_t - t0 < 0.45:
			var prev_seg := _neighbor_seg(segments, seg, -1)
			base_yaw = lerp_angle(float(prev_seg["out_yaw"]), base_yaw, smoothstep(0.0, 0.45, local_t - t0))
		rig.position = Vector3(pos2.x, deck_y, pos2.y)
		var prev_yaw := rig.rotation.y
		rig.rotation.y = base_yaw
		var yaw_rate := clampf(angle_difference(prev_yaw, base_yaw) / maxf(dt, 0.016), -2.5, 2.5)
		_pose_stationary_worker(rig, int(seg["task"]), age + float(entry["walker_index"]) * 3.1, 0.0, reduced, dt, cycle, 1.0, yaw_rate)
	else:
		var p0: Vector2 = seg["p0"]
		rig.position = Vector3(p0.x, deck_y, p0.y)
		var settle := minf(smoothstep(0.0, 0.36, local_t - t0), smoothstep(0.0, 0.36, t1 - local_t))
		var turn_in := smoothstep(0.0, 0.55, local_t - t0)
		var turn_out := smoothstep(0.0, 0.55, t1 - local_t)
		var task_blend := minf(turn_in, turn_out)
		var yaw := lerp_angle(float(seg["in_yaw"]), float(seg["task_yaw"]), turn_in)
		if t1 - local_t < 0.55:
			yaw = lerp_angle(float(seg["out_yaw"]), float(seg["task_yaw"]), turn_out)
		var prev_yaw := rig.rotation.y
		rig.rotation.y = yaw
		var yaw_rate := clampf(angle_difference(prev_yaw, yaw) / maxf(dt, 0.016), -2.5, 2.5)
		var cycle := float(seg["c0"])
		var work_world: Vector3 = seg["work_world"]
		_pose_stationary_worker(rig, int(seg["task"]), age + float(entry["walker_index"]) * 3.1, task_blend, reduced, dt, cycle, 1.0 - settle, yaw_rate, work_world)


static func _neighbor_seg(segments: Array, cur: Dictionary, offset: int) -> Dictionary:
	var idx := segments.find(cur)
	return segments[posmod(idx + offset, segments.size())]


static func _neighbor_is_dwell(segments: Array, cur: Dictionary, offset: int) -> bool:
	return _neighbor_seg(segments, cur, offset)["kind"] == "dwell"


static func _smooth_leg_progress(u: float, ease_start: bool, ease_end: bool) -> float:
	if ease_start and ease_end:
		return u * u * (3.0 - 2.0 * u)
	elif ease_start:
		var a := 0.22
		var v := 1.0 / (1.0 - 0.5 * a)
		if u < a:
			return 0.5 * v * u * u / a
		return v * (u - 0.5 * a)
	elif ease_end:
		return 1.0 - _smooth_leg_progress(1.0 - u, true, false)
	return u
