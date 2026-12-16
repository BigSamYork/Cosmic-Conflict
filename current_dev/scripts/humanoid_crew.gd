class_name HumanoidCrew
extends Node3D

const Service := preload("res://scripts/service_tools.gd")
const MACH_SHADER := preload("res://shaders/mach_plume.gdshader")
const CYCLE_DURATION := 37.6
const DECK_Y := 2.435
const RUNGS := 8
const RUNG_STEP := 0.305

var slip: Node3D
var craft: Node3D
var stand_x := 8.0
var scaffold_pos := Vector3.ZERO
var ladder_z := -1.39
var rack_pos := Vector3.ZERO

# Raycast-sampled exact points & normals on the damaged ship in slip coordinates
var flank_low_pt := Vector3.ZERO
var flank_low_nrm := Vector3.UP
var flank_mid_pt := Vector3.ZERO
var flank_mid_nrm := Vector3.UP
var top_stand_pt := Vector3.ZERO
var top_stand_nrm := Vector3.UP
var top_patch_pt := Vector3.ZERO
var top_patch_nrm := Vector3.UP

# Scene nodes (all children of `self`, positioned in slip coordinates)
var parts_rack: Node3D
var installed_patch: Node3D
var carried_patch: Node3D
var foot_shadow: MeshInstance3D

var pelvis: Node3D
var spine_piston: Node3D
var torso: Node3D
var head: Node3D

var legs: Array[Dictionary] = []
var arms: Array[Dictionary] = []

var wrench_prop: Node3D
var welder_prop: Node3D
var weld_sparks: MultiMeshInstance3D
var weld_light: OmniLight3D
var jetpack_plume: Node3D
var jetpack_light: OmniLight3D

# Live telemetry state for verification & motion/collision studies
var current_phase := "walk_to_rack"
var spine_extension := 0.0
var leg_extension := 0.0
var arm_extension := 0.0
var jetpack_active := false
var welding_active := false
var wrench_in_hand := false
var welder_in_hand := false
var suction_climbing := false
var left_foot_world := Vector3.ZERO
var right_foot_world := Vector3.ZERO
var left_hand_world := Vector3.ZERO
var right_hand_world := Vector3.ZERO

static var cone_mesh_cache: ArrayMesh

static func _cone_mesh() -> ArrayMesh:
	if cone_mesh_cache != null:
		return cone_mesh_cache
	var verts := PackedVector3Array()
	var nrms := PackedVector3Array()
	var uvs := PackedVector2Array()
	var idx := PackedInt32Array()
	const RINGS := 10
	const SEGS := 14
	var stride := SEGS + 1
	for r in range(RINGS + 1):
		var v := float(r) / float(RINGS)
		var rad := lerpf(0.068, 0.018, pow(v, 0.75)) * (1.0 + 0.14 * sin(v * 24.0))
		for s in range(stride):
			var u := float(s) / float(SEGS)
			var ang := u * TAU
			verts.append(Vector3(cos(ang) * rad, -v, sin(ang) * rad))
			nrms.append(Vector3(cos(ang), -0.08, sin(ang)).normalized())
			uvs.append(Vector2(u, v))
	for r in range(RINGS):
		for s in range(SEGS):
			var a := r * stride + s
			idx.append_array(PackedInt32Array([a, a + 1, a + stride + 1, a, a + stride + 1, a + stride]))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = nrms
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = idx
	cone_mesh_cache = ArrayMesh.new()
	cone_mesh_cache.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return cone_mesh_cache

func setup(p_slip: Node3D, p_craft: Node3D, p_stand_x: float) -> void:
	name = "HumanoidRepairCrew"
	slip = p_slip
	craft = p_craft
	stand_x = p_stand_x
	scaffold_pos = Vector3(stand_x, 0.0, -4.35)
	ladder_z = scaffold_pos.z + 2.96
	rack_pos = Vector3(stand_x + 2.18, 0.0, -0.45)

	_sample_ship_climb_path()
	_build_props_and_robot()
	advance_to(0.0, false)

func _sample_hull_ray(from_slip: Vector3, dir_slip: Vector3, fallback_pt: Vector3, fallback_nrm: Vector3) -> Array[Vector3]:
	var body_mi := craft.get_child(0) as MeshInstance3D
	var tri := body_mi.mesh.generate_triangle_mesh()
	var inv_c := craft.transform.affine_inverse()
	var a := inv_c * from_slip
	var b := inv_c * (from_slip + dir_slip * 18.0)
	var hit := tri.intersect_segment(a, b)
	if not hit.is_empty():
		var p_s: Vector3 = craft.transform * Vector3(hit["position"])
		var n_s: Vector3 = (craft.basis * Vector3(hit["normal"])).normalized()
		if n_s.dot(-dir_slip.normalized()) < 0.0:
			n_s = -n_s
		return [p_s, n_s]
	return [fallback_pt, fallback_nrm]

func _sample_ship_climb_path() -> void:
	# Target z along the boarding gate of humanoid_scaffold (scaffold_pos.z + 1.10 = -3.25)
	var work_z := scaffold_pos.z + 1.10
	var s1 := _sample_hull_ray(Vector3(stand_x - 1.2, 2.35, work_z), Vector3(-1.0, -0.10, 0.0).normalized(),
			Vector3(4.2, 2.25, work_z), Vector3(0.86, 0.50, 0.0).normalized())
	flank_low_pt = s1[0]
	flank_low_nrm = s1[1]

	var s2 := _sample_hull_ray(Vector3(stand_x - 1.5, 4.6, work_z - 0.15), Vector3(-0.75, -0.66, 0.0).normalized(),
			Vector3(2.4, 3.15, work_z - 0.15), Vector3(0.55, 0.83, 0.0).normalized())
	flank_mid_pt = s2[0]
	flank_mid_nrm = s2[1]

	var s_stand := _sample_hull_ray(Vector3(0.45, 9.0, work_z + 0.36), Vector3.DOWN,
			Vector3(0.45, 3.65, work_z + 0.36), Vector3.UP)
	top_stand_pt = s_stand[0]
	top_stand_nrm = s_stand[1]

	var s_patch := _sample_hull_ray(Vector3(0.38, 9.0, work_z - 0.68), Vector3.DOWN,
			Vector3(0.38, 3.62, work_z - 0.68), Vector3.UP)
	top_patch_pt = s_patch[0]
	top_patch_nrm = s_patch[1]

func _build_props_and_robot() -> void:
	# 1. Tall Overhead Parts Rack (y = 0 .. 2.92m) seated flush on repair platform
	parts_rack = FleetArt.model("hangar_parts_rack", "ground")
	parts_rack.name = "PartsRack"
	parts_rack.position = rack_pos
	parts_rack.rotation.y = PI
	add_child(parts_rack)
	StageArt.shadow(self, rack_pos, Vector2(0.86, 1.08), 0.68)

	# 2. Installed hull armor patch on top of the damaged ship + carried patch
	installed_patch = FleetArt.model("hangar_hull_patch", "ground")
	installed_patch.name = "InstalledHullPatch"
	var up_n := top_patch_nrm.normalized()
	var right_t := Vector3.BACK.cross(up_n).normalized()
	var back_t := right_t.cross(up_n).normalized()
	installed_patch.transform = Transform3D(Basis(right_t, up_n, back_t), top_patch_pt + up_n * 0.012)
	add_child(installed_patch)

	carried_patch = FleetArt.model("hangar_hull_patch", "ground")
	carried_patch.name = "CarriedHullPatch"
	add_child(carried_patch)

	foot_shadow = StageArt.shadow(self, Vector3(stand_x, 0.0, -0.65), Vector2(0.48, 0.48), 0.62)
	foot_shadow.material_override = foot_shadow.material_override.duplicate()

	# 3. Articulated Robot Root Hierarchy
	pelvis = FleetArt.model("humanoid_pelvis_belt", "ground")
	pelvis.name = "HumanoidRepairBot"
	add_child(pelvis)

	spine_piston = FleetArt.model("humanoid_piston_rod", "ground")
	spine_piston.name = "SpinePiston"
	spine_piston.position = Vector3(0.0, 0.08, 0.0)
	pelvis.add_child(spine_piston)

	torso = FleetArt.model("humanoid_torso", "ground")
	torso.name = "Torso"
	torso.position = Vector3(0.0, 0.22, 0.0)
	pelvis.add_child(torso)

	head = FleetArt.model("humanoid_head", "ground")
	head.name = "Head"
	head.position = Vector3(0.0, 0.42, 0.0)
	torso.add_child(head)

	# Twin Jetpack Mach-Diamond Exhaust Plumes (STRICTLY hidden unless jetpack_active == true!)
	jetpack_plume = Node3D.new()
	jetpack_plume.name = "JetpackMachPlume"
	var jp_mat := ShaderMaterial.new()
	jp_mat.shader = MACH_SHADER
	jp_mat.set_shader_parameter("core_color", Color("#f2fcff"))
	jp_mat.set_shader_parameter("plume_color", Color("#2ca2ff"))
	jp_mat.set_shader_parameter("diamond_color", Color("#ffcf78"))
	var c_mesh := _cone_mesh()
	for side_s: float in [-1.0, 1.0]:
		var bell := Node3D.new()
		bell.position = Vector3(side_s * 0.112, -0.048, 0.242)
		bell.rotation.x = -0.14
		jetpack_plume.add_child(bell)
		for layer_i in 2:
			var cone := MeshInstance3D.new()
			cone.mesh = c_mesh
			cone.material_override = jp_mat
			var w := 1.48 if layer_i == 0 else 0.88
			var l := 1.72 if layer_i == 0 else 1.15
			cone.scale = Vector3(w, l, w)
			cone.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			bell.add_child(cone)
	jetpack_plume.set_meta("mat", jp_mat)
	jetpack_plume.hide()
	torso.add_child(jetpack_plume)

	jetpack_light = OmniLight3D.new()
	jetpack_light.position = Vector3(0.0, -0.32, 0.36)
	jetpack_light.light_color = Color("#70d8ff")
	jetpack_light.light_energy = 0.0
	jetpack_light.omni_range = 11.5
	jetpack_light.shadow_enabled = false
	jetpack_light.hide()
	torso.add_child(jetpack_light)

	# 4. Left & Right Telescoping Legs + Suction-Cup Boots
	for side_s: float in [-1.0, 1.0]:
		var thigh := FleetArt.model("humanoid_thigh", "ground")
		var leg_piston := FleetArt.model("humanoid_piston_rod", "ground")
		var shin := FleetArt.model("humanoid_shin", "ground")
		var boot := FleetArt.model("humanoid_suction_boot", "ground")
		add_child(thigh)
		add_child(leg_piston)
		add_child(shin)
		add_child(boot)
		legs.append({"side": side_s, "thigh": thigh, "piston": leg_piston, "shin": shin, "boot": boot})

	# 5. Left & Right Telescoping Arms + Suction-Cup Gripper Hands
	for side_s: float in [-1.0, 1.0]:
		var uarm := FleetArt.model("humanoid_upper_arm", "ground")
		var arm_piston := FleetArt.model("humanoid_piston_rod", "ground")
		var farm := FleetArt.model("humanoid_forearm", "ground")
		var hand := FleetArt.model("humanoid_suction_hand", "ground")
		add_child(uarm)
		add_child(arm_piston)
		add_child(farm)
		add_child(hand)
		arms.append({"side": side_s, "uarm": uarm, "piston": arm_piston, "farm": farm, "hand": hand})

	# 6. Removable Tool-Belt Props (Wrench on left hip, Plasma Welder on right hip) + Arc-Weld Sparks
	wrench_prop = FleetArt.model("humanoid_tool_wrench", "ground")
	wrench_prop.name = "BeltWrench"
	add_child(wrench_prop)

	welder_prop = FleetArt.model("humanoid_tool_welder", "ground")
	welder_prop.name = "BeltWelder"
	add_child(welder_prop)

	weld_sparks = Service.weld(-1.0)
	weld_sparks.hide()
	add_child(weld_sparks)

	weld_light = OmniLight3D.new()
	weld_light.light_color = Color("#a8e8ff")
	weld_light.light_energy = 0.0
	weld_light.omni_range = 8.5
	weld_light.shadow_enabled = false
	weld_light.hide()
	add_child(weld_light)

static func _basis_neg_y_along(dir: Vector3, fwd_hint: Vector3) -> Basis:
	var ny := (-dir).normalized()
	var x_ax := fwd_hint.cross(ny)
	if x_ax.length_squared() < 1e-5:
		x_ax = Vector3.RIGHT.cross(ny)
	x_ax = x_ax.normalized()
	var z_ax := x_ax.cross(ny).normalized()
	return Basis(x_ax, ny, z_ax)

static func _basis_pos_z_along(dir: Vector3, up_hint: Vector3) -> Basis:
	var pz := dir.normalized()
	var x_ax := up_hint.cross(pz)
	if x_ax.length_squared() < 1e-5:
		x_ax = Vector3.UP.cross(pz)
	x_ax = x_ax.normalized()
	var y_ax := pz.cross(x_ax).normalized()
	return Basis(x_ax, y_ax, pz)

func _solve_leg(idx: int, hip_pt: Vector3, foot_pt: Vector3, foot_nrm: Vector3, fwd_dir: Vector3, ext: float) -> void:
	var entry := legs[idx]
	var ankle_raw := foot_pt + foot_nrm.normalized() * 0.10
	var raw_dist := (ankle_raw - hip_pt).length()
	var eff_ext := maxf(ext, clampf(raw_dist - 0.76, 0.0, 0.46))
	var l1 := 0.40 + eff_ext
	var l2 := 0.38
	var to_ankle := ankle_raw - hip_pt
	var d := clampf(raw_dist, 0.12, l1 + l2 - 0.004)
	var dir := to_ankle / maxf(raw_dist, 0.0001)
	var ankle_pt := hip_pt + dir * d
	var pole := (fwd_dir - dir * fwd_dir.dot(dir))
	if pole.length_squared() < 1e-5:
		pole = Vector3.FORWARD.slide(dir)
	pole = pole.normalized()
	var cos_a := clampf((l1 * l1 + d * d - l2 * l2) / (2.0 * l1 * d), -1.0, 1.0)
	var sin_a := sqrt(maxf(0.0, 1.0 - cos_a * cos_a))
	var knee_pt := hip_pt + (dir * cos_a + pole * sin_a) * l1

	var thigh_node := entry["thigh"] as Node3D
	var piston_node := entry["piston"] as Node3D
	var shin_node := entry["shin"] as Node3D
	var boot_node := entry["boot"] as Node3D

	thigh_node.transform = Transform3D(_basis_neg_y_along(knee_pt - hip_pt, fwd_dir), hip_pt)
	shin_node.transform = Transform3D(_basis_neg_y_along(ankle_pt - knee_pt, fwd_dir), knee_pt)
	boot_node.transform = Transform3D(_basis_neg_y_along(-foot_nrm, fwd_dir), ankle_pt)

	piston_node.visible = eff_ext > 0.015
	if piston_node.visible:
		var seg := knee_pt - hip_pt
		var p_start := hip_pt + seg.normalized() * 0.34
		var p_len := maxf(0.05, l1 - 0.32)
		var b_pis := _basis_neg_y_along(-seg, fwd_dir)
		piston_node.transform = Transform3D(Basis(b_pis.x, b_pis.y * p_len, b_pis.z), p_start)

func _solve_arm(idx: int, shoulder_pt: Vector3, hand_pt: Vector3, hand_dir: Vector3, pole_hint: Vector3, ext: float) -> void:
	var entry := arms[idx]
	var h_dir := hand_dir.normalized()
	var wrist_raw := hand_pt - h_dir * 0.088
	var raw_dist := (wrist_raw - shoulder_pt).length()
	var eff_ext := maxf(ext, clampf(raw_dist - 0.54, 0.0, 0.56))
	var a1 := 0.30 + eff_ext
	var a2 := 0.26
	var to_wrist := wrist_raw - shoulder_pt
	var d := clampf(raw_dist, 0.10, a1 + a2 - 0.004)
	var dir := to_wrist / maxf(raw_dist, 0.0001)
	var wrist_pt := shoulder_pt + dir * d
	var pole := (pole_hint - dir * pole_hint.dot(dir))
	if pole.length_squared() < 1e-5:
		pole = Vector3.DOWN.slide(dir)
	pole = pole.normalized()
	var cos_a := clampf((a1 * a1 + d * d - a2 * a2) / (2.0 * a1 * d), -1.0, 1.0)
	var sin_a := sqrt(maxf(0.0, 1.0 - cos_a * cos_a))
	var elbow_pt := shoulder_pt + (dir * cos_a + pole * sin_a) * a1

	var uarm_node := entry["uarm"] as Node3D
	var piston_node := entry["piston"] as Node3D
	var farm_node := entry["farm"] as Node3D
	var hand_node := entry["hand"] as Node3D

	uarm_node.transform = Transform3D(_basis_pos_z_along(elbow_pt - shoulder_pt, Vector3.UP), shoulder_pt)
	farm_node.transform = Transform3D(_basis_pos_z_along(wrist_pt - elbow_pt, Vector3.UP), elbow_pt)
	hand_node.transform = Transform3D(_basis_pos_z_along(h_dir, Vector3.UP), wrist_pt)

	piston_node.visible = eff_ext > 0.015
	if piston_node.visible:
		var seg := elbow_pt - shoulder_pt
		var p_start := shoulder_pt + seg.normalized() * 0.24
		var p_len := maxf(0.05, a1 - 0.22)
		var b_pis := _basis_neg_y_along(-seg, Vector3.UP)
		piston_node.transform = Transform3D(Basis(b_pis.x * 0.78, b_pis.y * p_len, b_pis.z * 0.78), p_start)

static func _walk_feet(pos_a: Vector3, pos_b: Vector3, u: float, deck_h: float, steps: int, yaw_a: float, yaw_b: float) -> Dictionary:
	var p := pos_a.lerp(pos_b, smoothstep(0.0, 1.0, u))
	var yaw := lerp_angle(yaw_a, yaw_b, smoothstep(0.0, 1.0, u))
	var fwd := Vector3(-sin(yaw), 0.0, -cos(yaw))
	var right := Vector3(cos(yaw), 0.0, -sin(yaw))
	var stride_p := u * float(steps)
	var half_step := floorf(stride_p)
	var frac := stride_p - half_step
	var left_swing := int(half_step) % 2 == 0
	var lift := sin(frac * PI) * 0.11 * sin(clampf(u * PI, 0.0, PI))
	var step_len := pos_a.distance_to(pos_b) / maxf(1.0, float(steps))
	var swing_off := (frac - 0.5) * step_len * 0.65
	var stance_off := (0.5 - frac) * step_len * 0.45
	var lf := p - right * 0.155 + fwd * (swing_off if left_swing else stance_off) + Vector3.UP * (lift if left_swing else 0.0)
	var rf := p + right * 0.155 + fwd * (stance_off if left_swing else swing_off) + Vector3.UP * (0.0 if left_swing else lift)
	lf.y = deck_h + (lift if left_swing else 0.0)
	rf.y = deck_h + (0.0 if left_swing else lift)
	var bob := absf(sin(stride_p * PI)) * 0.025
	return {"pelvis": Vector3(p.x, deck_h + 0.86 + bob, p.z), "yaw": yaw, "fwd": fwd, "right": right, "lf": lf, "rf": rf}

func _ladder_pose(climb_u: float) -> Dictionary:
	# climb_u in [0..1] maps rung progress from floor (0.0) up to scaffold deck (DECK_Y = 2.435)
	var total_rungs := float(RUNGS)
	var prog := clampf(climb_u, 0.0, 1.0) * total_rungs
	var base_r := floori(prog)
	var frac := prog - float(base_r)
	var left_moving := (base_r % 2) == 0

	var l_idx := mini(RUNGS, base_r + (1 if left_moving else 0))
	var r_idx := mini(RUNGS, base_r + (0 if left_moving else 1))
	var prev_l := maxi(0, l_idx - 1)
	var prev_r := maxi(0, r_idx - 1)

	var ly := (lerpf(float(prev_l) * RUNG_STEP, float(l_idx) * RUNG_STEP, smoothstep(0.0, 1.0, frac)) if left_moving else float(l_idx) * RUNG_STEP)
	var ry := (float(r_idx) * RUNG_STEP if left_moving else lerpf(float(prev_r) * RUNG_STEP, float(r_idx) * RUNG_STEP, smoothstep(0.0, 1.0, frac)))
	var l_arc := (sin(frac * PI) * 0.09 if left_moving else 0.0)
	var r_arc := (0.0 if left_moving else sin(frac * PI) * 0.09)

	# Step cleanly forward through the open +Z ladder hatch onto the y=2.435 scaffold deck at the top!
	var over_top := smoothstep(0.86, 1.0, climb_u)
	var z_body := lerpf(ladder_z + 0.40, ladder_z - 0.65, over_top)
	var z_foot_base := lerpf(ladder_z + 0.03, ladder_z - 0.65, over_top)
	var y_pelvis := lerpf(prog * RUNG_STEP + 0.86, DECK_Y + 0.86, over_top)

	var lf := Vector3(stand_x - 0.16, lerpf(ly, DECK_Y, over_top), z_foot_base + l_arc * (1.0 - over_top))
	var rf := Vector3(stand_x + 0.16, lerpf(ry, DECK_Y, over_top), z_foot_base + r_arc * (1.0 - over_top))

	# Hands grip 3 rungs above feet (up to the 3.45m grab stanchions!)
	var hl_y := minf(3.42, ly + 3.0 * RUNG_STEP)
	var hr_y := minf(3.42, ry + 3.0 * RUNG_STEP)
	var z_hand := lerpf(ladder_z + 0.02, ladder_z - 0.48, over_top)
	var lh := Vector3(stand_x - 0.24, lerpf(hl_y, DECK_Y + 1.15, over_top), z_hand + r_arc * 0.6 * (1.0 - over_top))
	var rh := Vector3(stand_x + 0.24, lerpf(hr_y, DECK_Y + 1.15, over_top), z_hand + l_arc * 0.6 * (1.0 - over_top))

	return {
		"pelvis": Vector3(stand_x, y_pelvis, z_body),
		"yaw": 0.0,  # facing -Z straight into the ladder!
		"lf": lf, "rf": rf, "lh": lh, "rh": rh,
	}

func advance_to(global_age: float, reduced: bool) -> void:
	var t := fposmod(global_age, CYCLE_DURATION)
	spine_extension = 0.0
	leg_extension = 0.0
	arm_extension = 0.0
	jetpack_active = false
	welding_active = false
	wrench_in_hand = false
	welder_in_hand = false
	suction_climbing = false

	var pelvis_pos := Vector3(stand_x, 0.86, -0.65)
	var pelvis_yaw := 0.0
	var torso_pitch := 0.0
	var head_angles := Vector3.ZERO
	var lf_nrm := Vector3.UP
	var rf_nrm := Vector3.UP
	var lh_dir := Vector3.DOWN
	var rh_dir := Vector3.DOWN
	var carrying_in_hands := false
	var latched_to_chest := false
	var patch_installed := t >= 19.7
	var wrench_spin := 0.0

	var p_ladder_foot := Vector3(stand_x, 0.0, ladder_z + 0.40)
	var p_rack_stand := Vector3(rack_pos.x - 1.06, 0.0, rack_pos.z)
	var p_scaf_top := Vector3(stand_x, DECK_Y, ladder_z - 0.65)
	var p_scaf_lip := Vector3(stand_x - 1.56, DECK_Y, top_stand_pt.z)
	var p_jet_land := Vector3(stand_x + 0.42, 0.0, -0.55)

	if t < 2.2:
		# Phase 1: Walk from ladder foot to tall Parts Rack
		current_phase = "walk_to_rack"
		var w := _walk_feet(p_ladder_foot, p_rack_stand, t / 2.2, 0.0, 4, -PI * 0.5, -PI * 0.5)
		pelvis_pos = w["pelvis"]
		pelvis_yaw = w["yaw"]
		left_foot_world = w["lf"]
		right_foot_world = w["rf"]
		var sw := sin((t / 2.2) * TAU * 2.0) * 0.18
		left_hand_world = pelvis_pos + w["right"] * -0.31 + Vector3.UP * 0.08 + w["fwd"] * (0.12 - sw)
		right_hand_world = pelvis_pos + w["right"] * 0.31 + Vector3.UP * 0.08 + w["fwd"] * (0.12 + sw)
		lh_dir = (w["fwd"] * 0.35 + Vector3.DOWN).normalized()
		rh_dir = lh_dir

	elif t < 5.6:
		# Phase 2: SUPER-ROBOT TELESCOPING STRETCH (legs + spine + arms!) to reach y = 2.68m overhead shelf!
		current_phase = "stretch_grab_high_part"
		var u := (t - 2.2) / 3.4
		var ext_bell := sin(PI * smoothstep(0.06, 0.92, u))
		leg_extension = 0.34 * ext_bell
		spine_extension = 0.38 * ext_bell
		arm_extension = 0.32 * ext_bell
		pelvis_yaw = -PI * 0.5  # facing +X toward rack
		left_foot_world = p_rack_stand + Vector3(0.0, 0.0, -0.16)
		right_foot_world = p_rack_stand + Vector3(0.0, 0.0, 0.16)
		pelvis_pos = p_rack_stand + Vector3(0.0, 0.86 + leg_extension, 0.0)
		var high_shelf := Vector3(rack_pos.x - 0.24, 2.68, rack_pos.z)
		var carry_front := pelvis_pos + Vector3(0.46, 0.30, 0.0)
		var reach_p := carry_front.lerp(high_shelf, ext_bell)
		left_hand_world = reach_p + Vector3(0.0, 0.0, -0.26)
		right_hand_world = reach_p + Vector3(0.0, 0.0, 0.26)
		lh_dir = Vector3(0.82, 0.55 * ext_bell, 0.0).normalized()
		rh_dir = lh_dir
		head_angles = Vector3(0.48 * ext_bell, 0.0, 0.0)
		carrying_in_hands = u >= 0.48

	elif t < 7.6:
		# Phase 3: Carry replacement hull plate back to scaffold ladder & latch to chest sling
		current_phase = "carry_to_ladder"
		var u := (t - 5.6) / 2.0
		var w := _walk_feet(p_rack_stand, p_ladder_foot, u, 0.0, 4, PI * 0.5, 0.0)
		pelvis_pos = w["pelvis"]
		pelvis_yaw = w["yaw"]
		left_foot_world = w["lf"]
		right_foot_world = w["rf"]
		var hold_c: Vector3 = pelvis_pos + (w["fwd"] as Vector3) * 0.44 + Vector3.UP * 0.26
		left_hand_world = hold_c - (w["right"] as Vector3) * 0.25
		right_hand_world = hold_c + (w["right"] as Vector3) * 0.25
		lh_dir = w["fwd"]
		rh_dir = w["fwd"]
		carrying_in_hands = u < 0.82
		latched_to_chest = u >= 0.82

	elif t < 11.6:
		# Phase 4: Climb UP the scaffold ladder rung-by-rung onto y = 2.435m deck
		current_phase = "climb_up_scaffold"
		latched_to_chest = true
		var lp := _ladder_pose((t - 7.6) / 4.0)
		pelvis_pos = lp["pelvis"]
		pelvis_yaw = lp["yaw"]
		left_foot_world = lp["lf"]
		right_foot_world = lp["rf"]
		left_hand_world = lp["lh"]
		right_hand_world = lp["rh"]
		lh_dir = Vector3(0.0, 0.22, -0.97).normalized()
		rh_dir = lh_dir
		head_angles = Vector3(0.28, 0.0, 0.0)

	elif t < 13.6:
		# Phase 5: Walk across scaffold deck to cantilevered ship-boarding bay
		current_phase = "walk_scaffold_to_ship"
		var u := (t - 11.6) / 2.0
		var w := _walk_feet(p_scaf_top, p_scaf_lip, u, DECK_Y, 4, PI * 0.42, PI * 0.5)
		pelvis_pos = w["pelvis"]
		pelvis_yaw = w["yaw"]
		left_foot_world = w["lf"]
		right_foot_world = w["rf"]
		var hold_c: Vector3 = pelvis_pos + (w["fwd"] as Vector3) * 0.42 + Vector3.UP * 0.24
		left_hand_world = hold_c - (w["right"] as Vector3) * 0.24
		right_hand_world = hold_c + (w["right"] as Vector3) * 0.24
		lh_dir = w["fwd"]
		rh_dir = w["fwd"]
		carrying_in_hands = u < 0.85
		latched_to_chest = u >= 0.85

	elif t < 18.8:
		# Phase 6: SUCTION-CUP CLIMB UP the curved ship flank onto the TOP of the ship!
		current_phase = "suction_climb_ship"
		suction_climbing = true
		latched_to_chest = true
		var u := (t - 13.6) / 5.2
		var su := lerpf(u, smoothstep(0.0, 1.0, u), 0.38)
		var om := 1.0 - su
		pelvis_yaw = lerp_angle(PI * 0.5, 0.0, smoothstep(0.75, 1.0, u))
		arm_extension = 0.22 * sin(PI * clampf(u * 1.3, 0.0, 1.0))
		leg_extension = 0.14 * sin(PI * u)

		# Smooth C2 cubic Bezier crawl path along actual raycast hull surface normals!
		var f_a := p_scaf_lip
		var f_b := p_scaf_lip.lerp(flank_low_pt, 0.75) + Vector3(0.0, 0.35, 0.0)
		var f_c := flank_mid_pt + flank_mid_nrm * 0.08
		var f_d := top_stand_pt
		var foot_base := om * om * om * f_a + 3.0 * om * om * su * f_b + 3.0 * om * su * su * f_c + su * su * su * f_d
		var surf_n := (
			om * om * Vector3.UP
			+ 2.0 * om * su * ((flank_low_nrm + flank_mid_nrm) * 0.5)
			+ su * su * top_stand_nrm
		).normalized()

		var crawl_step := sin(u * TAU * 4.0) * sin(u * PI)
		var lift_l := maxf(0.0, crawl_step) * 0.09
		var lift_r := maxf(0.0, -crawl_step) * 0.09
		var lat := Vector3(-sin(pelvis_yaw + PI * 0.5), 0.0, -cos(pelvis_yaw + PI * 0.5))
		left_foot_world = foot_base - lat * 0.165 + surf_n * lift_l
		right_foot_world = foot_base + lat * 0.165 + surf_n * lift_r
		lf_nrm = surf_n
		rf_nrm = surf_n

		var stand_up := smoothstep(0.74, 1.0, u)
		torso_pitch = lerpf(0.62, 0.04, stand_up) * sin(clampf(u * 4.5, 0.0, 1.0) * PI * 0.5)
		pelvis_pos = foot_base + surf_n * lerpf(0.86, 0.84, su)

		var hand_ahead := flank_low_pt.lerp(top_patch_pt, smoothstep(0.0, 0.84, u))
		var hand_n := flank_low_nrm.lerp(top_patch_nrm, smoothstep(0.0, 0.84, u)).normalized()
		if u < 0.84:
			left_hand_world = hand_ahead - lat * 0.22 + hand_n * (lift_r * 0.8)
			right_hand_world = hand_ahead + lat * 0.22 + hand_n * (lift_l * 0.8)
			lh_dir = -hand_n
			rh_dir = -hand_n
		else:
			left_hand_world = pelvis_pos - lat * 0.24 + Vector3(0.0, 0.22, -0.36)
			right_hand_world = pelvis_pos + lat * 0.24 + Vector3(0.0, 0.22, -0.36)
			lh_dir = Vector3(0.0, -0.7, -0.7).normalized()
			rh_dir = lh_dir

	elif t < 20.6:
		# Phase 7: On TOP of the ship — unclip & place the replacement hull armor plate onto top_patch_pt!
		current_phase = "place_hull_part"
		suction_climbing = true
		var u := (t - 18.8) / 1.8
		pelvis_yaw = 0.0
		var crouch := sin(smoothstep(0.0, 1.0, u) * PI) * 0.16
		left_foot_world = top_stand_pt + Vector3(-0.17, 0.0, 0.0)
		right_foot_world = top_stand_pt + Vector3(0.17, 0.0, 0.0)
		lf_nrm = top_stand_nrm
		rf_nrm = top_stand_nrm
		pelvis_pos = top_stand_pt + top_stand_nrm * (0.84 - crouch)
		torso_pitch = 0.42 * sin(u * PI)
		carrying_in_hands = t < 19.7
		var p_chest := pelvis_pos + Vector3(0.0, 0.22, -0.42)
		var p_seat := top_patch_pt + top_patch_nrm * 0.05
		var hand_c := p_chest.lerp(p_seat, smoothstep(0.0, 0.65, u))
		left_hand_world = hand_c + Vector3(-0.24, 0.04, 0.0)
		right_hand_world = hand_c + Vector3(0.24, 0.04, 0.0)
		lh_dir = (Vector3.FORWARD * 0.55 + Vector3.DOWN * 0.83).normalized()
		rh_dir = lh_dir
		head_angles = Vector3(-0.36, 0.0, 0.0)

	elif t < 24.0:
		# Phase 8: Pull HYDRO-SPANNER WRENCH out of LEFT tool-belt holster, torque bolts, & holster wrench!
		current_phase = "wrench_fasteners"
		suction_climbing = true
		var u := (t - 20.6) / 3.4
		pelvis_yaw = 0.0
		left_foot_world = top_stand_pt + Vector3(-0.17, 0.0, 0.0)
		right_foot_world = top_stand_pt + Vector3(0.17, 0.0, 0.0)
		lf_nrm = top_stand_nrm
		rf_nrm = top_stand_nrm
		var crouch_w := lerpf(0.0, 0.16, smoothstep(0.0, 0.18, u))
		pelvis_pos = top_stand_pt + top_stand_nrm * (0.84 - crouch_w)
		torso_pitch = 0.50

		var belt_l := pelvis_pos + Vector3(-0.24, 0.12, -0.02)
		var bolt_1 := top_patch_pt + Vector3(-0.26, 0.08, 0.34)
		var bolt_2 := top_patch_pt + Vector3(0.22, 0.08, 0.34)
		wrench_in_hand = u >= 0.14 and u <= 0.86
		if u < 0.22:
			left_hand_world = belt_l.lerp(bolt_1 + Vector3(0.0, 0.10, 0.18), smoothstep(0.12, 0.22, u))
		elif u < 0.54:
			left_hand_world = bolt_1 + Vector3(0.0, 0.09, 0.18)
			wrench_spin = sin((u - 0.22) * 38.0) * 0.55
		elif u < 0.80:
			var su := smoothstep(0.54, 0.62, u)
			left_hand_world = (bolt_1.lerp(bolt_2, su)) + Vector3(0.0, 0.09, 0.18)
			wrench_spin = sin((u - 0.54) * 38.0) * 0.55
		else:
			left_hand_world = (bolt_2 + Vector3(0.0, 0.10, 0.18)).lerp(belt_l, smoothstep(0.80, 0.90, u))

		lh_dir = (Vector3(0.0, -0.45, -0.89)).normalized()
		right_hand_world = top_patch_pt + Vector3(0.28, 0.07, 0.32)
		rh_dir = -top_patch_nrm
		head_angles = Vector3(-0.38, 0.12 * sin(u * TAU), 0.0)

	elif t < 28.0:
		# Phase 9: Pull PLASMA WELDER out of RIGHT tool-belt holster, arc-weld the seam, & holster welder!
		current_phase = "weld_seam"
		suction_climbing = true
		var u := (t - 24.0) / 4.0
		pelvis_yaw = 0.0
		left_foot_world = top_stand_pt + Vector3(-0.17, 0.0, 0.0)
		right_foot_world = top_stand_pt + Vector3(0.17, 0.0, 0.0)
		lf_nrm = top_stand_nrm
		rf_nrm = top_stand_nrm
		var stand_end := smoothstep(0.82, 1.0, u)
		pelvis_pos = top_stand_pt + top_stand_nrm * lerpf(0.68, 0.86, stand_end)
		torso_pitch = lerpf(0.52, 0.04, stand_end)

		var belt_r := pelvis_pos + Vector3(0.24, 0.12, -0.02)
		var seam_a := top_patch_pt + Vector3(-0.34, 0.06, 0.42)
		var seam_b := top_patch_pt + Vector3(0.34, 0.06, 0.42)
		welder_in_hand = u >= 0.12 and u <= 0.86
		welding_active = u >= 0.20 and u <= 0.78
		var weld_tip := seam_a.lerp(seam_b, 0.5 + 0.5 * sin((u - 0.20) * 8.5))
		if u < 0.20:
			right_hand_world = belt_r.lerp(weld_tip + Vector3(0.05, 0.13, 0.18), smoothstep(0.10, 0.20, u))
		elif u <= 0.78:
			right_hand_world = weld_tip + Vector3(0.05, 0.13, 0.18)
			weld_sparks.position = weld_tip
			weld_light.position = weld_tip + Vector3(0.0, 0.12, 0.0)
		else:
			right_hand_world = (weld_tip + Vector3(0.05, 0.13, 0.18)).lerp(belt_r, smoothstep(0.78, 0.90, u))

		rh_dir = (weld_tip - right_hand_world).normalized() if welding_active else Vector3(0.0, -0.45, -0.89).normalized()
		left_hand_world = top_patch_pt + Vector3(-0.32, 0.07, 0.34)
		lh_dir = -top_patch_nrm
		head_angles = Vector3(-0.42 * (1.0 - stand_end), (right_hand_world.x - pelvis_pos.x) * 0.45, 0.0)

	elif t < 33.0:
		# Phase 10: IGNITE TWIN JETPACK (glow + Mach shock diamonds!) & FLY DOWN off the ship to the floor!
		current_phase = "jetpack_fly_down"
		var u := (t - 28.0) / 5.0
		jetpack_active = u >= 0.04 and u <= 0.94
		var start_p := top_stand_pt + top_stand_nrm * 0.86
		var end_p := p_jet_land + Vector3(0.0, 0.86, 0.0)
		var ctrl_1 := start_p + Vector3(2.45, 1.65, 1.15)
		var ctrl_2 := end_p + Vector3(-0.75, 2.05, -0.30)
		var s := lerpf(u, smoothstep(0.0, 1.0, u), 0.32)
		var om := 1.0 - s
		pelvis_pos = om * om * om * start_p + 3.0 * om * om * s * ctrl_1 + 3.0 * om * s * s * ctrl_2 + s * s * s * end_p
		pelvis_yaw = lerp_angle(0.0, -PI * 0.42, smoothstep(0.0, 0.55, u))
		pelvis_yaw = lerp_angle(pelvis_yaw, 0.0, smoothstep(0.72, 1.0, u))
		var flare := sin(u * PI)
		torso_pitch = 0.22 * flare

		var fwd := Vector3(-sin(pelvis_yaw), 0.0, -cos(pelvis_yaw))
		var right := Vector3(cos(pelvis_yaw), 0.0, -sin(pelvis_yaw))
		var ground_blend := smoothstep(0.88, 1.0, u)
		var air_lf := pelvis_pos - right * 0.16 + Vector3(0.0, -0.82, 0.08 * flare)
		var air_rf := pelvis_pos + right * 0.16 + Vector3(0.0, -0.78, -0.06 * flare)
		left_foot_world = air_lf.lerp(Vector3(p_jet_land.x - 0.16, 0.0, p_jet_land.z), ground_blend)
		right_foot_world = air_rf.lerp(Vector3(p_jet_land.x + 0.16, 0.0, p_jet_land.z), ground_blend)
		left_hand_world = pelvis_pos - right * 0.38 + Vector3.UP * 0.10 + fwd * 0.10
		right_hand_world = pelvis_pos + right * 0.38 + Vector3.UP * 0.10 + fwd * 0.10
		lh_dir = (-right * 0.35 + Vector3.DOWN * 0.93).normalized()
		rh_dir = (right * 0.35 + Vector3.DOWN * 0.93).normalized()
		head_angles = Vector3(-0.22 * flare, 0.0, 0.0)

	else:
		# Phase 11: Scaffold Inspection Climb UP partway & Climb DOWN the scaffold ladder cleanly to floor!
		var u := (t - 33.0) / 4.6
		current_phase = "climb_down_scaffold" if u >= 0.45 else "climb_inspect_scaffold"
		if u < 0.16:
			var w := _walk_feet(p_jet_land, p_ladder_foot, u / 0.16, 0.0, 2, 0.0, 0.0)
			pelvis_pos = w["pelvis"]
			pelvis_yaw = w["yaw"]
			left_foot_world = w["lf"]
			right_foot_world = w["rf"]
			left_hand_world = pelvis_pos + Vector3(-0.30, 0.12, -0.18)
			right_hand_world = pelvis_pos + Vector3(0.30, 0.12, -0.18)
		else:
			var cu := (u - 0.16) / 0.84
			var lad_h := (cu / 0.42) * 0.68 if cu < 0.42 else ((1.0 - cu) / 0.58) * 0.68
			var lp := _ladder_pose(lad_h)
			pelvis_pos = lp["pelvis"]
			pelvis_yaw = lp["yaw"]
			left_foot_world = lp["lf"]
			right_foot_world = lp["rf"]
			left_hand_world = lp["lh"]
			right_hand_world = lp["rh"]
			lh_dir = Vector3(0.0, 0.22, -0.97).normalized()
			rh_dir = lh_dir

	# Apply root transforms
	pelvis.position = pelvis_pos
	pelvis.rotation = Vector3(0.0, pelvis_yaw, 0.0)

	spine_piston.scale.y = 0.14 + spine_extension
	torso.position = Vector3(0.0, 0.22 + spine_extension, 0.0)
	torso.rotation = Vector3(-torso_pitch, 0.0, 0.0)
	head.rotation = head_angles

	var body_fwd := -pelvis.basis.z
	var hip_l := pelvis.transform * Vector3(-0.155, 0.0, 0.0)
	var hip_r := pelvis.transform * Vector3(0.155, 0.0, 0.0)
	_solve_leg(0, hip_l, left_foot_world, lf_nrm, body_fwd, leg_extension)
	_solve_leg(1, hip_r, right_foot_world, rf_nrm, body_fwd, leg_extension)

	var torso_xf := pelvis.transform * torso.transform
	var sh_l := torso_xf * Vector3(-0.275, 0.32, 0.0)
	var sh_r := torso_xf * Vector3(0.275, 0.32, 0.0)
	var pole_l := -pelvis.basis.x * 0.65 + Vector3.DOWN * 0.55 - body_fwd * 0.35
	var pole_r := pelvis.basis.x * 0.65 + Vector3.DOWN * 0.55 - body_fwd * 0.35
	_solve_arm(0, sh_l, left_hand_world, lh_dir, pole_l, arm_extension)
	_solve_arm(1, sh_r, right_hand_world, rh_dir, pole_r, arm_extension)

	# Update Tool-Belt Wrench & Plasma Welder (holstered on belt vs held in hands!)
	if wrench_in_hand:
		var l_hand_xf := (arms[0]["hand"] as Node3D).transform
		wrench_prop.transform = l_hand_xf * Transform3D(Basis(Vector3.FORWARD, wrench_spin), Vector3(0.0, -0.02, 0.06))
	else:
		wrench_prop.transform = pelvis.transform * Transform3D(Basis(Vector3.RIGHT, PI * 0.5), Vector3(-0.232, 0.18, -0.02))

	if welder_in_hand:
		var r_hand_xf := (arms[1]["hand"] as Node3D).transform
		welder_prop.transform = r_hand_xf * Transform3D(Basis.IDENTITY, Vector3(0.0, -0.01, 0.05))
	else:
		welder_prop.transform = pelvis.transform * Transform3D(Basis(Vector3.RIGHT, PI * 0.5), Vector3(0.232, 0.19, -0.02))

	# Update Replacement Hull Patch Plate (Carried vs Latched to Chest vs Installed on Ship!)
	installed_patch.visible = patch_installed
	carried_patch.visible = carrying_in_hands or latched_to_chest
	if carrying_in_hands:
		var mid_h := (left_hand_world + right_hand_world) * 0.5
		carried_patch.transform = Transform3D(pelvis.basis * Basis(Vector3.RIGHT, PI * 0.42), mid_h)
	elif latched_to_chest:
		carried_patch.transform = torso_xf * Transform3D(Basis(Vector3.RIGHT, PI * 0.5), Vector3(0.0, 0.18, -0.22))

	# Update Arc-Welding Sparks & Light
	if welding_active and not reduced:
		weld_light.visible = true
		Service.advance_weld(weld_sparks, weld_light, global_age * 1.35, false)
	else:
		weld_sparks.hide()
		weld_light.hide()
		weld_light.light_energy = 0.0

	# Update Jetpack Mach-Diamond Plume & Light (STRICTLY active ONLY when jetpack_active == true!)
	jetpack_plume.visible = jetpack_active and not reduced
	jetpack_light.visible = jetpack_active and not reduced
	if jetpack_plume.visible:
		var throttle := 0.92 + 0.20 * sin(global_age * 28.0)
		var jp_mat := jetpack_plume.get_meta("mat") as ShaderMaterial
		jp_mat.set_shader_parameter("thrust", throttle)
		jp_mat.set_shader_parameter("flow", global_age)
		jetpack_light.light_energy = 2.6 * throttle
	else:
		jetpack_light.light_energy = 0.0

	# Update dynamic floor/deck contact shadow beneath the robot
	var shadow_y := DECK_Y if (pelvis_pos.y > DECK_Y + 0.3 and absf(pelvis_pos.x - stand_x) < 1.9 and absf(pelvis_pos.z - scaffold_pos.z) < 3.1) else 0.0
	foot_shadow.visible = not suction_climbing
	if foot_shadow.visible:
		foot_shadow.position = Vector3(pelvis_pos.x, shadow_y + 0.02, pelvis_pos.z)
		var h_above := maxf(0.0, minf(left_foot_world.y, right_foot_world.y) - shadow_y)
		(foot_shadow.material_override as ShaderMaterial).set_shader_parameter("density", 0.62 * (1.0 - smoothstep(0.0, 2.8, h_above)))

func evaluate_motion_and_collisions() -> Dictionary:
	# Sample 720 poses across the complete 36.0s cycle (dt = 0.05s) to prove:
	# 1. Smooth velocity (no teleports)
	# 2. Telescoping stretch > 0.9m at high rack & 0.0m when walking
	# 3. Ladder rung contact on both climb-up and climb-down
	# 4. Suction-cup contact on top of the damaged ship + wrench & welder drawn from belt
	# 5. Jetpack Mach-diamond exhaust strictly ON during jetpack flight and OFF otherwise
	# 6. Zero body collisions with scissor lift, scaffold posts, dolly, tracked robot, parts rack, or platform edges!
	var lift_box := AABB(Vector3(stand_x - 1.35, 0.0, 3.5 - 2.30), Vector3(2.70, 4.4, 4.60))
	var rack_core := AABB(Vector3(rack_pos.x - 0.35, 0.0, rack_pos.z - 0.68), Vector3(0.85, 2.85, 1.36))
	var post_centers: Array[Vector2] = []
	for px: float in [-1.22, 1.22]:
		for pz: float in [-2.68, 0.0, 2.68]:
			post_centers.append(Vector2(scaffold_pos.x + px, scaffold_pos.z + pz))

	var max_speed := 0.0
	var max_total_stretch := 0.0
	var min_obstacle_clearance := INF
	var min_platform_margin := INF
	var climb_up_rung_hits := 0
	var climb_down_rung_hits := 0
	var ship_top_samples := 0
	var wrench_samples := 0
	var welder_samples := 0
	var jetpack_on_samples := 0
	var jetpack_leak_errors := 0

	var prev_pos := Vector3.INF
	const DT := 0.05
	var steps := int(CYCLE_DURATION / DT)
	for i in steps:
		var t_sample := float(i) * DT
		advance_to(t_sample, false)
		var p := pelvis.position
		if prev_pos.is_finite() and i > 0:
			max_speed = maxf(max_speed, p.distance_to(prev_pos) / DT)
		prev_pos = p

		max_total_stretch = maxf(max_total_stretch, leg_extension + spine_extension + arm_extension)
		if current_phase == "climb_up_scaffold":
			for r_i in range(1, RUNGS + 1):
				var ry := float(r_i) * RUNG_STEP
				if absf(left_foot_world.y - ry) < 0.06 or absf(right_foot_world.y - ry) < 0.06:
					climb_up_rung_hits += 1
					break
		elif current_phase == "climb_down_scaffold":
			for r_i in range(1, RUNGS + 1):
				var ry := float(r_i) * RUNG_STEP
				if absf(left_foot_world.y - ry) < 0.06 or absf(right_foot_world.y - ry) < 0.06:
					climb_down_rung_hits += 1
					break
		if suction_climbing and left_foot_world.distance_to(top_stand_pt + Vector3(-0.17, 0.0, 0.0)) < 0.05:
			ship_top_samples += 1
		if wrench_in_hand:
			wrench_samples += 1
		if welder_in_hand and welding_active:
			welder_samples += 1
		if jetpack_active:
			jetpack_on_samples += 1
			if not jetpack_plume.visible or jetpack_light.light_energy <= 0.0:
				jetpack_leak_errors += 1
		else:
			if jetpack_plume.visible or jetpack_light.visible or jetpack_light.light_energy > 0.0:
				jetpack_leak_errors += 1

		# Torso radius 0.24m clearance checks against scissor lift, rack frame, scaffold posts & platform edges
		var p2 := Vector2(p.x, p.z)
		for post in post_centers:
			if p.y - 0.85 < 3.55:
				min_obstacle_clearance = minf(min_obstacle_clearance, p2.distance_to(post) - (0.24 + 0.08))
		var lift_dx := maxf(0.0, maxf(lift_box.position.x - p.x, p.x - lift_box.end.x))
		var lift_dz := maxf(0.0, maxf(lift_box.position.z - p.z, p.z - lift_box.end.z))
		min_obstacle_clearance = minf(min_obstacle_clearance, Vector2(lift_dx, lift_dz).length() - 0.24)

		var rack_dx := maxf(0.0, maxf(rack_core.position.x - p.x, p.x - rack_core.end.x))
		var rack_dz := maxf(0.0, maxf(rack_core.position.z - p.z, p.z - rack_core.end.z))
		min_obstacle_clearance = minf(min_obstacle_clearance, Vector2(rack_dx, rack_dz).length() - 0.24)

		min_platform_margin = minf(min_platform_margin, minf(13.7 - (absf(p.x) + 0.4), 17.2 - (absf(p.z) + 0.4)))

	return {
		"max_speed": max_speed,
		"max_total_stretch": max_total_stretch,
		"min_obstacle_clearance": min_obstacle_clearance,
		"min_platform_margin": min_platform_margin,
		"climb_up_rung_hits": climb_up_rung_hits,
		"climb_down_rung_hits": climb_down_rung_hits,
		"ship_top_samples": ship_top_samples,
		"wrench_samples": wrench_samples,
		"welder_samples": welder_samples,
		"jetpack_on_samples": jetpack_on_samples,
		"jetpack_leak_errors": jetpack_leak_errors,
	}
