class_name HumanoidCrew
extends Node3D

const Service := preload("res://scripts/service_tools.gd")
const RepairHull := preload("res://scripts/repair_hull.gd")
const RepairKit := preload("res://scripts/humanoid_repair_kit.gd")
const Departure := preload("res://scripts/repair_departure.gd")
const MACH_SHADER := preload("res://shaders/mach_plume.gdshader")

const SEQUENCE_DURATION := Departure.GONE + 0.5
# Repeating cycle after the first repair: idle -> crane resupply -> idle -> door exit -> repair.
const IDLE_GAP := 30.0
const EXIT_DUR := 28.5
const SEVERED_ROLL := 12.0
const DECK_Y := 2.435
const RUNGS := 8
const RUNG_STEP := 0.305
const RADAR_SCALE := 0.30
const POSE_BLEND := 0.5
const HEAD_CLEARANCE := 0.27  # head-centre to carried-part surface
const CHEST_CLEARANCE := 0.30  # chest-centre to carried-part surface
const LOC2_GRAB_T := 55.935
const PATCH3_WELD_T0 := 113.8
const PATCH3_DECK_STANCE := Vector2(-0.18, -2.62)
const RCS_POD := Vector3(0.20, 0.435, 0.19)    # torso-space shoulder pod centre (right side; mirrored left)
const RCS_NOZZLE := Vector3(0.088, 0.015, 0.0) # pod-space nozzle exit (outboard, tilted up RCS_TILT)
const RCS_TILT := 0.349
const RCS_RATE := Vector2(0.30, 1.10)          # yaw rate (rad/s) at which the jets start / reach full thrust

var slip: Node3D
var craft: Node3D
var station_ref: Node3D
var hull_material: Material
var body_mesh: ArrayMesh
var wing_mesh: ArrayMesh
var hull_id: String
var full_hull_mesh: Mesh
var body_tri: TriangleMesh
var wing_tri: TriangleMesh
var full_tri: TriangleMesh

var severed: MeshInstance3D
var rib_node: Node3D
var torn_node: Node3D
var stand_node: Node3D
var occlusion_node: MeshInstance3D
var dolly_nodes: Array[Node3D] = []
var dolly_shadows: Array[Node3D] = []
var saddle_blocks: Node3D
var lift_entry: Dictionary = {}
var welding_bot: Dictionary = {}
var weld_arc: Dictionary = {}
var inspector_drone: Dictionary = {}

var stand_x := 7.42
var scaffold_pos := Vector3.ZERO
var ladder_z := -1.39
var loc1_pos := Vector3.ZERO
var loc2_pos := Vector3.ZERO
var loc3_pos := Vector3.ZERO
var door_pos := Vector3.ZERO
var drone_dock_pos := Vector3(-10.80, 0.44, 12.60)

var craft_init_xf := Transform3D.IDENTITY
var sev_init_xf := Transform3D.IDENTITY
var joined_xf := Transform3D.IDENTITY
var cart_init_center := Vector3.ZERO
var wing_margin := 0.0
var chine_grips: Dictionary[float, Vector3] = {}
var dolly_z_offsets: Array[float] = []
var bot_init_base_pos := Vector3.ZERO
var drone_init_base := Vector3.ZERO
var scar_mat: ShaderMaterial
var initial_strikes := PackedVector4Array()

# Exact sampled craft-local coordinates for all 3 patches, cabin radar, 2 bow guns & join seam
var patch1_local_pt := Vector3(-0.45, 0.79, -3.88)
var patch1_local_nrm := Vector3.UP
var cabin_radar_local_pt := Vector3(-1.08, 2.53, 0.40)
var port_gun_local_pt := Vector3(-1.08, 0.53, -6.58)
var stbd_gun_local_pt := Vector3(1.08, 0.53, -6.58)

# Scene props on repair pad & ship
var parts_rack_1: Node3D
var parts_bench_2: Node3D
var parts_skid_3: Node3D
var station_door: Dictionary = {}
var drone_pad: Node3D

var rack_white_patch: Node3D
var rack_hull_patch2: Node3D
var rack_hull_patch3: Node3D
var rack_marine_radar: Node3D
var rack_gun1: Node3D
var rack_gun2: Node3D

var carried_white_patch: Node3D
var carried_hull_patch2: Node3D
var carried_hull_patch3: Node3D
var carried_radar: Node3D
var carried_gun: Node3D

var installed_patch: Node3D  # White patch #1 (kept permanently once placed!)
var patch2_kit: Dictionary = {}  # Flight-deck hull-matching morphing patch
var patch3_kit: Dictionary = {}  # Cabin-brow hull-matching morphing patch
var weld_seam_1: Dictionary = {}
var weld_seam_2: Dictionary = {}
var weld_seam_3: Dictionary = {}
var center_join_seam: Dictionary = {}
var carry_boxes := {}  # carried prop -> local mesh bounds, for head/chest clearance
var rack_home := {}    # rack prop -> crew-local stocked transform
var resupply: CraneResupply
var supply_crate: SupplyCrate
var sev_staging_xf := Transform3D.IDENTITY  # slip-local severed pose where the crane can set it down
var sev_roll := Vector2.INF                  # window clock [start, end] of the dolly roll-out
var dolly_in := Vector2(4.0, 14.0)           # dollies roll inboard to the staging spot
var seam_hover_table := PackedVector3Array()  # ship-local jetpack hover pelvis path along the join seam

var mounted_radar_root: Node3D
var mounted_radar_bar: Node3D
var mounted_gun_port: Node3D
var mounted_gun_stbd: Node3D

var departure: Departure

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
var task_light: SpotLight3D
var jetpack_plume: Node3D
var jetpack_light: OmniLight3D
var rcs_pods: Array[Node3D] = []    # [left, right] shoulder reaction-control pods
var rcs_plumes: Array[Node3D] = []
var rcs_thrust := Vector2.ZERO      # (left, right) 0..1
var flight_yaw_rate := 0.0

# Live telemetry state for verification & motion/collision studies
var current_phase := "walk_to_loc1"
var current_quality: int = 2
var last_session_age: float = 0.0
var last_reduced: bool = false
var spine_extension := 0.0
var leg_extension := 0.0
var arm_extension := 0.0
var jetpack_active := false
var welding_active := false
var wrench_in_hand := false
var welder_in_hand := false
var suction_climbing := false
var robot_inside_station := false
var pose_branch := ""
var door_open_amount := 0.0
var halves_join_ratio := 0.0
var ship_launched := false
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

func setup(p_slip: Node3D, p_craft: Node3D, p_stand_x: float, context: Dictionary = {}) -> void:
	name = "HumanoidRepairCrew"
	slip = p_slip
	craft = p_craft
	stand_x = p_stand_x
	scaffold_pos = Vector3(stand_x, 0.0, -4.35)
	ladder_z = scaffold_pos.z + 2.96
	loc1_pos = Vector3(stand_x + 2.18, 0.0, -0.45)
	loc2_pos = Vector3(6.65, 0.0, -9.0)
	# Inboard enough that the bridge crane hook (|x| <= 36.8m station-wide) can restock the skid.
	loc3_pos = Vector3(1.00, 0.0, -12.25)
	door_pos = Vector3(-13.34, 0.22, -13.20)

	station_ref = context.get("station") as Node3D
	hull_material = context.get("hull_material") as Material
	var mesh_pair: Array = context.get("meshes", [])
	if mesh_pair.size() >= 2:
		body_mesh = mesh_pair[0] as ArrayMesh
		wing_mesh = mesh_pair[1] as ArrayMesh
	else:
		body_mesh = (craft.get_child(0) as MeshInstance3D).mesh as ArrayMesh
	hull_id = context.get("hull_id", "escort")
	full_hull_mesh = FleetArt.mesh_for(hull_id)
	body_tri = body_mesh.generate_triangle_mesh()
	wing_tri = wing_mesh.generate_triangle_mesh() if wing_mesh != null else body_tri
	full_tri = full_hull_mesh.generate_triangle_mesh()

	severed = context.get("severed") as MeshInstance3D
	rib_node = context.get("rib_node") as Node3D
	torn_node = context.get("torn_node") as Node3D
	stand_node = context.get("stand_node") as Node3D
	occlusion_node = context.get("occlusion") as MeshInstance3D
	if context.has("dolly_nodes"):
		dolly_nodes.assign(context["dolly_nodes"])
	if context.has("dolly_shadows"):
		dolly_shadows.assign(context["dolly_shadows"])
	saddle_blocks = context.get("saddle_blocks") as Node3D
	lift_entry = context.get("lift_entry", {})
	welding_bot = context.get("welding_bot", {})
	weld_arc = context.get("weld_arc", {})
	inspector_drone = context.get("inspector_drone", {})

	craft_init_xf = craft.transform
	if severed != null:
		sev_init_xf = severed.transform
	joined_xf = Transform3D(Basis.IDENTITY, Vector3(-0.85, 2.56, 0.0))
	if slip.has_meta("cart"):
		cart_init_center = slip.get_meta("cart")
		if hull_id != "escort":
			wing_margin = maxf(0.0, float(slip.get_meta("cart_half").x) - 1.49)
	for d_node in dolly_nodes:
		dolly_z_offsets.append(d_node.position.z - cart_init_center.z)
	if not welding_bot.is_empty():
		bot_init_base_pos = welding_bot["base_pos"]
	if not inspector_drone.is_empty():
		drone_init_base = inspector_drone["base"]

	var hull_mi := craft.get_child(0) as MeshInstance3D
	scar_mat = hull_mi.material_overlay as ShaderMaterial
	if scar_mat != null:
		initial_strikes = (scar_mat.get_shader_parameter("strikes") as PackedVector4Array).duplicate()

	_sample_ship_work_sites()
	_build_props_and_robot()
	for c_node: Node3D in [carried_white_patch, carried_hull_patch2, carried_hull_patch3, carried_radar, carried_gun]:
		carry_boxes[c_node] = _local_mesh_bounds(c_node)
	for r_node: Node3D in [rack_white_patch, rack_hull_patch2, rack_hull_patch3, rack_marine_radar, rack_gun1, rack_gun2]:
		rack_home[r_node] = r_node.transform
	advance_to(0.0, false)

func apply_quality(quality_level: int, reduced: bool) -> void:
	current_quality = quality_level
	last_reduced = reduced
	if task_light != null:
		task_light.visible = quality_level == 2 and weld_sparks.visible
		if not welding_bot.is_empty() and not weld_arc.is_empty():
			welding_bot["task"].visible = quality_level == 2 and weld_arc["sparks"].visible
	if departure != null and departure.visible and departure.is_inside_tree():
		departure.apply(cycle_state(last_session_age)["t"], craft.transform, current_quality, reduced)

func reset_sequence(reduced: bool = false) -> void:
	advance_to(0.0, reduced)

func _sample_local_surface(tri: TriangleMesh, x: float, z: float, y_top: float = 4.8, y_bot: float = -1.8) -> Array[Vector3]:
	var hit := tri.intersect_segment(Vector3(x, y_top, z), Vector3(x, y_bot, z))
	if not hit.is_empty():
		var n := Vector3(hit["normal"]).normalized()
		if n.y < 0.0:
			n = -n
		return [Vector3(hit["position"]), n]
	return [Vector3(x, 0.85, z), Vector3.UP]

const SEAM_HOVER_SAMPLES := 120

# Precomputes a smooth ship-local hover path for the longitudinal join weld: the pelvis rides just
# outboard/aft of the arc front, low enough for the torch hand to reach, yet high enough that the
# tucked boots clear the joined hull (dilated + box-filtered so cabin walls become gentle ramps).
func _build_seam_hover_table() -> void:
	var raw := PackedFloat32Array()
	var bases: Array[Vector3] = []
	for i in SEAM_HOVER_SAMPLES + 1:
		var tip: Vector3 = RepairKit.seam_tip(center_join_seam, float(i) / float(SEAM_HOVER_SAMPLES))["tip"]
		var base := tip + Vector3(-0.58, 0.0, 0.30)
		var ground := -INF
		for dx: float in [-0.30, 0.0, 0.30]:
			for dz: float in [-0.30, 0.0, 0.30]:
				var hit := full_tri.intersect_segment(Vector3(base.x + dx, 6.0, base.z + dz), Vector3(base.x + dx, -2.0, base.z + dz))
				if not hit.is_empty():
					ground = maxf(ground, Vector3(hit["position"]).y)
		raw.append(maxf(tip.y + 0.62, ground + 0.68))
		bases.append(base)
	var dil := PackedFloat32Array()
	for i in raw.size():
		var m := -INF
		for k in range(maxi(0, i - 5), mini(raw.size(), i + 6)):
			m = maxf(m, raw[k])
		dil.append(m)
	seam_hover_table.clear()
	for i in dil.size():
		var acc := 0.0
		var cnt := 0
		for k in range(maxi(0, i - 5), mini(dil.size(), i + 6)):
			acc += dil[k]
			cnt += 1
		seam_hover_table.append(Vector3(bases[i].x, acc / float(cnt), bases[i].z))

func _seam_hover_local(prog: float) -> Vector3:
	var f := clampf(prog, 0.0, 1.0) * float(SEAM_HOVER_SAMPLES)
	var i := mini(int(floorf(f)), SEAM_HOVER_SAMPLES - 1)
	return seam_hover_table[i].lerp(seam_hover_table[i + 1], f - float(i))

static func _local_mesh_bounds(n: Node3D) -> AABB:
	var out := AABB()
	var first := true
	for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		if mi.mesh == null:
			continue
		var rel := Transform3D.IDENTITY
		var walk: Node = mi
		while walk != n:
			rel = (walk as Node3D).transform * rel
			walk = walk.get_parent()
		var bb := rel * mi.mesh.get_aabb()
		out = bb if first else out.merge(bb)
		first = false
	return out

# Carried prop pose: chest harness <-> extended hands (blended), then seated onto its rack/installed pose.
func _carry_transform(c_node: Node3D, torso_xf: Transform3D, lh: Vector3, rh: Vector3, carry_hand_w: float, seat_w: float, seat_xf: Transform3D, harness_push: Vector3) -> Transform3D:
	var flat := c_node == carried_radar or c_node == carried_gun
	var hand_xf := Transform3D(pelvis.basis * Basis(Vector3.RIGHT, 0.0 if flat else PI * 0.42), (lh + rh) * 0.5)
	var chest_xf := torso_xf * Transform3D(Basis(Vector3.RIGHT, 0.0 if c_node == carried_radar else PI * 0.5), Vector3(0.0, 0.18, -0.24))
	chest_xf.origin += harness_push
	var xf := chest_xf.interpolate_with(hand_xf, carry_hand_w)
	if seat_w > 0.0:
		xf = xf.interpolate_with(seat_xf, seat_w)
	return xf

# World-space step (along `out_dir`) that moves a carried part (local bounds `box` at `xf`) towards
# keeping its surface `clear` metres from `center`; zero once clear.
static func _clearance_push(xf: Transform3D, box: AABB, center: Vector3, clear: float, out_dir: Vector3) -> Vector3:
	var p := xf.affine_inverse() * center
	var q := p.clamp(box.position, box.end)
	var d := p.distance_to(q)
	if d >= clear:
		return Vector3.ZERO
	# Always slide forward-and-up (parts are carried in front): a fixed direction keeps the solve
	# continuous frame to frame instead of flipping between box faces.
	return out_dir * minf(clear - d + 0.01, 0.10)

func _sample_ship_work_sites() -> void:
	if hull_id != "escort":
		var bow := _sample_local_surface(body_tri, -0.4, -2.12)
		patch1_local_pt = bow[0]
		patch1_local_nrm = bow[1]
		cabin_radar_local_pt = _sample_local_surface(body_tri, -0.48, 0.4)[0]
		port_gun_local_pt = _sample_local_surface(body_tri, -1.08, -2.6)[0] + Vector3.UP * 0.04
		stbd_gun_local_pt = _sample_local_surface(body_tri, 1.08, -2.6)[0] + Vector3.UP * 0.04
		# Clear the entire hand span as the wing rolls and slides into place.
		for z: float in [-0.65, 2.25]:
			var contact := Vector3.INF
			for dz in range(-6, 7):
				for y in range(-10, 10):
					var hit := RepairHull.sample(wing_mesh, Vector3(-9, y * 0.1, z + dz * 0.1), Vector3.RIGHT)
					if hit.x < contact.x:
						contact = hit
			if contact.is_finite():
				chine_grips[z] = contact
			else:
				push_error("No wing grip for %s at z=%.2f" % [hull_id, z])
		return
	var s1 := _sample_local_surface(body_tri, -0.45, -3.88)
	patch1_local_pt = s1[0]
	patch1_local_nrm = s1[1]

	var sr := _sample_local_surface(body_tri, -1.08, 0.40, 5.0, 2.0)
	cabin_radar_local_pt = Vector3(-1.08, sr[0].y, 0.40)

	var sg_p := _sample_local_surface(body_tri, -1.08, -6.58, 3.0, -1.0)
	port_gun_local_pt = Vector3(-1.08, sg_p[0].y + 0.04, -6.58)
	var sg_s := _sample_local_surface(body_tri, 1.08, -6.58, 3.0, -1.0)
	stbd_gun_local_pt = Vector3(1.08, sg_s[0].y + 0.04, -6.58)

static func _make_marine_radar_prop(scale_val: float) -> Dictionary:
	var root := Node3D.new()
	var base_m := FleetArt.model("kharon_marine_radar_base", "ground")
	base_m.scale = Vector3.ONE * scale_val
	base_m.position.y = 1.76 * scale_val
	root.add_child(base_m)
	var bar_m := FleetArt.model("kharon_marine_radar_bar", "ground")
	bar_m.scale = Vector3.ONE * scale_val
	bar_m.position.y = 1.76 * scale_val
	root.add_child(bar_m)
	return {"root": root, "bar": bar_m}

func _build_props_and_robot() -> void:
	# --- 1. Three Distinct Parts Supply Stations on the Repair Pad ---
	# Location 1: Tall Overhead Parts Rack (starboard mid-pad)
	parts_rack_1 = FleetArt.model("hangar_parts_rack", "ground")
	parts_rack_1.name = "PartsRack_Loc1"
	parts_rack_1.position = loc1_pos
	parts_rack_1.rotation.y = PI
	add_child(parts_rack_1)
	StageArt.shadow(self, loc1_pos, Vector2(0.86, 1.08), 0.68)

	# Location 2: Forward-Starboard Hull-Skin Easel & Marine-Radar Calibration Bench
	parts_bench_2 = RepairKit.build_pad_station_2()
	parts_bench_2.position = loc2_pos
	add_child(parts_bench_2)
	StageArt.shadow(self, loc2_pos, Vector2(1.08, 1.38), 0.66)

	# Location 3: Forward-Port Heavy Ordnance & Hull-Armor Skid
	parts_skid_3 = RepairKit.build_pad_station_3()
	parts_skid_3.position = loc3_pos
	add_child(parts_skid_3)
	StageArt.shadow(self, loc3_pos, Vector2(1.78, 1.24), 0.68)

	# Dedicated aft-port Drone Landing Pad (where Inspector Drone docks before ship liftoff!)
	var dpad_kit := IndustrialArt.new()
	dpad_kit.rod(Vector3.ZERO, Vector3(0.0, 0.08, 0.0), 1.05, IndustrialArt.SEAL, IndustrialArt.FRAME, 16)
	dpad_kit.hoop(Vector3(0.0, 0.082, 0.0), Vector3.UP, 0.92, 0.045, IndustrialArt.SAFETY, IndustrialArt.PAINT, 20)
	dpad_kit.box(Vector3(0.0, 0.086, 0.0), Vector3(0.68, 0.012, 0.10), Color("#6ef2ff"), 0.004, Basis.IDENTITY, IndustrialArt.LIGHT)
	drone_pad = dpad_kit.build(FleetArt.scenery)
	drone_pad.name = "InspectorDronePad"
	drone_pad.position = Vector3(drone_dock_pos.x, 0.0, drone_dock_pos.z)
	add_child(drone_pad)

	# Station Crew Access Corridor Bridge & Motorized Interlocking Blast Doors (-X into Astra Station)
	station_door = RepairKit.build_station_crew_doorway(self, door_pos)

	# --- 2. Three Hull Patches + Progressive Stacked-Dime Weld Seams (parented to `craft`!) ---
	# Patch 1: White-and-orange armor plate (`hangar_hull_patch`) — stays permanently once installed!
	installed_patch = FleetArt.model("hangar_hull_patch", "ground")
	installed_patch.name = "InstalledWhitePatch"
	var up1 := patch1_local_nrm.normalized()
	var right1 := Vector3.BACK.cross(up1).normalized()
	var back1 := right1.cross(up1).normalized()
	installed_patch.transform = Transform3D(Basis(right1, up1, back1), patch1_local_pt + up1 * 0.010)
	installed_patch.hide()
	craft.add_child(installed_patch)

	var p1_perim := PackedVector3Array([
		patch1_local_pt + Vector3(-0.39, 0.0, -0.49),
		patch1_local_pt + Vector3(0.39, 0.0, -0.49),
		patch1_local_pt + Vector3(0.39, 0.0, 0.49),
		patch1_local_pt + Vector3(-0.39, 0.0, 0.49),
	])
	weld_seam_1 = RepairKit.build_progressive_weld_seam(body_tri, p1_perim, true, 36, 0.048)
	craft.add_child(weld_seam_1["root"] as Node3D)

	# Patch 2: Conformable Hull-Matching Flight-Deck Patch (over STRIKE[1] at local (1.14, 1.02, 0.52))
	var use_mat: Material = hull_material if hull_material != null else FleetArt.scenery
	var escort := hull_id == "escort"
	var patch_size := Vector2(0.82, 0.84) if escort else Vector2(0.57, 0.68)
	patch2_kit = RepairKit.build_conformable_hull_patch(body_mesh, Vector2(1.14, 0.52), patch_size, 0.88 if escort else 0.56, use_mat, 0.036)
	var p2_inst := patch2_kit["installed_node"] as Node3D
	p2_inst.name = "InstalledHullPatch_Deck"
	p2_inst.hide()
	craft.add_child(p2_inst)
	weld_seam_2 = RepairKit.build_progressive_weld_seam(body_tri, patch2_kit["perim_pts"] as PackedVector3Array, true, 48, 0.058)
	craft.add_child(weld_seam_2["root"] as Node3D)

	# Patch 3: Conformable Hull-Matching Cabin-Brow Patch (over STRIKE[0] at local (-1.12, 1.54, -1.86))
	patch3_kit = RepairKit.build_conformable_hull_patch(body_mesh, Vector2(-1.12, -1.86), Vector2(0.36, 0.68), 1.10 if escort else 0.2, use_mat, 0.034)
	var p3_inst := patch3_kit["installed_node"] as Node3D
	p3_inst.name = "InstalledHullPatch_CabinBrow"
	p3_inst.hide()
	craft.add_child(p3_inst)
	weld_seam_3 = RepairKit.build_progressive_weld_seam(body_tri, patch3_kit["perim_pts"] as PackedVector3Array, true, 44, 0.052)
	craft.add_child(weld_seam_3["root"] as Node3D)

	# Follow the actual length of the cut on compact rescue fighters.
	var join_ctrl := PackedVector3Array()
	var join_steps := 48
	var stern := 6.05
	var bow := -7.30
	if not escort:
		var seam: PackedVector3Array = body_mesh.get_meta("seam")
		stern = -INF
		bow = INF
		for point in seam:
			stern = maxf(stern, point.z)
			bow = minf(bow, point.z)
	for j_i in range(join_steps + 1):
		var z_v := lerpf(stern, bow, float(j_i) / float(join_steps))
		var x_v := -1.55 + 0.055 * z_v
		var sh := _sample_local_surface(full_tri, x_v, z_v, 4.5, -0.5)
		join_ctrl.append(sh[0])
	center_join_seam = RepairKit.build_progressive_weld_seam(full_tri, join_ctrl, false, 96, 0.064)
	(center_join_seam["root"] as Node3D).name = "CenterJoinWeldSeam"
	craft.add_child(center_join_seam["root"] as Node3D)
	_build_seam_hover_table()

	# --- 3. Shipboard Cabin Marine-Style Radar & Two Front Guns (parented to `craft`!) ---
	var m_radar := _make_marine_radar_prop(RADAR_SCALE)
	mounted_radar_root = m_radar["root"] as Node3D
	mounted_radar_root.name = "CabinMarineRadar"
	mounted_radar_root.position = cabin_radar_local_pt
	mounted_radar_root.hide()
	mounted_radar_bar = m_radar["bar"] as Node3D
	craft.add_child(mounted_radar_root)

	mounted_gun_port = RepairKit.build_bow_gun_assembly(use_mat)
	mounted_gun_port.name = "MountedBowGun_Port"
	mounted_gun_port.position = port_gun_local_pt
	mounted_gun_port.hide()
	craft.add_child(mounted_gun_port)

	mounted_gun_stbd = RepairKit.build_bow_gun_assembly(use_mat)
	mounted_gun_stbd.name = "MountedBowGun_Stbd"
	mounted_gun_stbd.position = stbd_gun_local_pt
	mounted_gun_stbd.hide()
	craft.add_child(mounted_gun_stbd)

	# --- 4. Twin Engine Exhaust Plumes on `craft` for Post-Repair Hangar Departure ---
	departure = Departure.new()
	departure.build(joined_xf, center_join_seam, [weld_seam_1, weld_seam_2, weld_seam_3], hull_id)
	departure.fit_thrusters(craft, severed, escort)
	craft.add_child(departure)

	# --- 5. Unmounted Stock Parts Sitting Visibly on Pad Stations 1, 2 & 3 + Carried Instances ---
	rack_white_patch = FleetArt.model("hangar_hull_patch", "ground")
	rack_white_patch.position = loc1_pos + Vector3(-0.28, 2.68, 0.0)
	rack_white_patch.rotation = Vector3(0.0, 0.0, PI * 0.46)
	add_child(rack_white_patch)

	rack_hull_patch2 = (patch2_kit["carry_node"] as Node3D).duplicate()
	# Full-size skin plate stands on its edge, leaning against the bench's port face (clear of the radar).
	rack_hull_patch2.position = loc2_pos + Vector3(-0.82, 0.84, -0.44)
	rack_hull_patch2.rotation = Vector3(0.0, 0.0, 1.45)
	add_child(rack_hull_patch2)

	var r_rad := _make_marine_radar_prop(RADAR_SCALE)
	rack_marine_radar = r_rad["root"] as Node3D
	rack_marine_radar.position = loc2_pos + Vector3(0.0, 0.97, 0.44)
	rack_marine_radar.rotation.y = -PI * 0.5
	add_child(rack_marine_radar)

	rack_hull_patch3 = (patch3_kit["carry_node"] as Node3D).duplicate()
	rack_hull_patch3.position = loc3_pos + Vector3(0.76, 0.84, -0.02)
	rack_hull_patch3.rotation = Vector3(0.0, 0.0, -1.22)
	add_child(rack_hull_patch3)

	rack_gun1 = RepairKit.build_bow_gun_assembly(use_mat)
	rack_gun1.position = loc3_pos + Vector3(-0.68, 0.72, -0.04)
	add_child(rack_gun1)

	rack_gun2 = RepairKit.build_bow_gun_assembly(use_mat)
	rack_gun2.position = loc3_pos + Vector3(0.08, 0.72, -0.04)
	add_child(rack_gun2)

	carried_white_patch = FleetArt.model("hangar_hull_patch", "ground")
	carried_white_patch.hide()
	add_child(carried_white_patch)

	carried_hull_patch2 = patch2_kit["carry_node"] as Node3D
	carried_hull_patch2.hide()
	add_child(carried_hull_patch2)

	carried_hull_patch3 = patch3_kit["carry_node"] as Node3D
	carried_hull_patch3.hide()
	add_child(carried_hull_patch3)

	var c_rad := _make_marine_radar_prop(RADAR_SCALE)
	carried_radar = c_rad["root"] as Node3D
	carried_radar.hide()
	add_child(carried_radar)

	carried_gun = RepairKit.build_bow_gun_assembly(use_mat)
	carried_gun.hide()
	add_child(carried_gun)

	# --- 6. Articulated Super-Humanoid Android Hierarchy ---
	foot_shadow = StageArt.shadow(self, Vector3(stand_x, 0.0, -0.65), Vector2(0.48, 0.48), 0.62)
	foot_shadow.material_override = foot_shadow.material_override.duplicate()
	build_android()

func build_android() -> void:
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

	# Shoulder reaction-control jets: each fires outboard, so the left pod yaws the android left.
	for side_s: float in [-1.0, 1.0]:
		var pod := FleetArt.model("humanoid_shoulder_rcs", "ground")
		pod.name = "ShoulderRCS_L" if side_s < 0.0 else "ShoulderRCS_R"
		pod.position = Vector3(side_s * RCS_POD.x, RCS_POD.y, RCS_POD.z)
		pod.basis = Basis(Vector3.UP, PI if side_s < 0.0 else 0.0)
		torso.add_child(pod)
		rcs_pods.append(pod)
		var rcs_mat := jp_mat.duplicate() as ShaderMaterial
		var jet := Node3D.new()
		jet.name = pod.name + "Plume"
		jet.position = pod.position + Vector3(side_s * RCS_NOZZLE.x, RCS_NOZZLE.y, RCS_NOZZLE.z)
		jet.basis = _basis_neg_y_along(Vector3(side_s * cos(RCS_TILT), sin(RCS_TILT), 0.0), Vector3.FORWARD)
		for layer_i in 2:
			var cone := MeshInstance3D.new()
			cone.mesh = c_mesh
			cone.material_override = rcs_mat
			var w := 0.44 if layer_i == 0 else 0.26
			cone.scale = Vector3(w, 1.0 if layer_i == 0 else 0.62, w)
			cone.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			jet.add_child(cone)
		jet.set_meta("mat", rcs_mat)
		jet.hide()
		torso.add_child(jet)
		rcs_plumes.append(jet)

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

	arms = build_arms(self)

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
	task_light = Service.task_light(head, Vector3(0, 0.20, -0.17), 3.6)
	task_light.light_energy = 1.3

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
	var eff_ext := maxf(ext, clampf(raw_dist - 0.76, 0.0, 0.50))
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
	entry["knee_pt"] = knee_pt
	entry["ankle_pt"] = ankle_pt

	piston_node.visible = robot_inside_station == false and eff_ext > 0.015
	if piston_node.visible:
		var seg := knee_pt - hip_pt
		var p_start := hip_pt + seg.normalized() * 0.34
		var p_len := maxf(0.05, l1 - 0.32)
		var b_pis := _basis_neg_y_along(-seg, fwd_dir)
		piston_node.transform = Transform3D(Basis(b_pis.x, b_pis.y * p_len, b_pis.z), p_start)

# The galley uses the same telescoping manipulators as the hangar. All
# coordinates are in the local frame of the node that owns the arms.
static func build_arms(host: Node3D) -> Array[Dictionary]:
	var pair: Array[Dictionary] = []
	for side_s: float in [-1.0, 1.0]:
		var uarm := FleetArt.model("humanoid_upper_arm", "ground")
		var arm_piston := FleetArt.model("humanoid_piston_rod", "ground")
		var farm := FleetArt.model("humanoid_forearm", "ground")
		var hand := FleetArt.model("humanoid_suction_hand", "ground")
		host.add_child(uarm)
		host.add_child(arm_piston)
		host.add_child(farm)
		host.add_child(hand)
		pair.append({"side": side_s, "uarm": uarm, "piston": arm_piston, "farm": farm, "hand": hand})
	return pair

func _solve_arm(idx: int, shoulder_pt: Vector3, hand_pt: Vector3, hand_dir: Vector3, pole_hint: Vector3, ext: float) -> void:
	pose_arm(arms[idx], shoulder_pt, hand_pt, hand_dir, pole_hint, ext, robot_inside_station)

static func pose_arm(entry: Dictionary, shoulder_pt: Vector3, hand_pt: Vector3, hand_dir: Vector3, pole_hint: Vector3, ext: float, inside := false) -> void:
	var h_dir := hand_dir.normalized()
	var wrist_raw := hand_pt - h_dir * 0.088
	var raw_dist := (wrist_raw - shoulder_pt).length()
	var max_useful_ext := clampf(raw_dist - 0.38, 0.0, 1.10)
	var eff_ext := clampf(maxf(ext, raw_dist - 0.52), 0.0, max_useful_ext)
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
	entry["elbow_pt"] = elbow_pt
	entry["wrist_pt"] = wrist_pt

	piston_node.visible = not inside and eff_ext > 0.015
	if piston_node.visible:
		var seg := elbow_pt - shoulder_pt
		var p_start := shoulder_pt + seg.normalized() * 0.24
		var p_len := maxf(0.05, a1 - 0.22)
		var b_pis := _basis_neg_y_along(-seg, Vector3.UP)
		piston_node.transform = Transform3D(Basis(b_pis.x * 0.78, b_pis.y * p_len, b_pis.z * 0.78), p_start)

const FOOT_HALF_WIDTH := 0.155

# Plant-based, no-skate gait generator. A planted foot never slides: it holds its plant until it swings.
# WALK alternates feet with half-length first/last steps; SHUFFLE steps the travel-side foot out and
# then closes the trailing foot (careful suction-boot repositioning on the hull).
# path_fn(v) -> frame-space point, yaw_fn(v) -> frame-space yaw, ground_fn(p) -> [world_pos, world_nrm].
func _gait(path_fn: Callable, yaw_fn: Callable, ground_fn: Callable, u: float, n: int, shuffle: bool, lift_h: float, pelvis_h: float, frame_basis: Basis = Basis.IDENTITY, dip: float = 0.0) -> Dictionary:
	n = maxi(1, n)
	var uu := clampf(u, 0.0, 1.0)
	var v_from := PackedFloat32Array([0.0, 0.0])
	var v_to := PackedFloat32Array([0.0, 0.0])
	var swing := 0
	var frac := 0.0
	if shuffle:
		var m := n * 2
		var x := uu * float(m)
		var k := mini(int(floorf(x)), m - 1)
		frac = x - float(k)
		var pair := floori(float(k) * 0.5)
		var v0 := float(pair) / float(n)
		var v1 := float(pair + 1) / float(n)
		var d: Vector3 = (path_fn.call(v1) as Vector3) - (path_fn.call(v0) as Vector3)
		var y1: float = yaw_fn.call(v1)
		var lead := 1 if d.dot(Vector3(cos(y1), 0.0, -sin(y1))) >= 0.0 else 0
		var trail := 1 - lead
		if k % 2 == 0:
			swing = lead
			v_from[lead] = v0
			v_to[lead] = v1
			v_from[trail] = v0
			v_to[trail] = v0
		else:
			swing = trail
			v_from[lead] = v1
			v_to[lead] = v1
			v_from[trail] = v0
			v_to[trail] = v1
	else:
		var m := n + 2
		var x := uu * float(m)
		var k := mini(int(floorf(x)), m - 1)
		frac = x - float(k)
		swing = 0 if k % 2 == 0 else 1
		var stance := 1 - swing
		v_from[swing] = clampf((float(k - 1) - 0.5) / float(n), 0.0, 1.0)
		v_to[swing] = clampf((float(k + 1) - 0.5) / float(n), 0.0, 1.0)
		v_from[stance] = clampf((float(k) - 0.5) / float(n), 0.0, 1.0)
		v_to[stance] = v_from[stance]

	var sw := smoothstep(0.0, 1.0, frac)
	var feet_w: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
	var nrms_w: Array[Vector3] = [Vector3.UP, Vector3.UP]
	var feet_lin: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
	var feet_yaw := PackedFloat32Array([0.0, 0.0])
	var travel := 0.0
	for f in 2:
		var side := -1.0 if f == 0 else 1.0
		var ya: float = yaw_fn.call(v_from[f])
		var yb: float = yaw_fn.call(v_to[f])
		var pa: Vector3 = (path_fn.call(v_from[f]) as Vector3) + Vector3(cos(ya), 0.0, -sin(ya)) * side * FOOT_HALF_WIDTH
		var pb: Vector3 = (path_fn.call(v_to[f]) as Vector3) + Vector3(cos(yb), 0.0, -sin(yb)) * side * FOOT_HALF_WIDTH
		var a := sw if f == swing else 1.0
		var p_f := pa.lerp(pb, a)
		feet_lin[f] = pa.lerp(pb, frac if f == swing else 1.0)
		feet_yaw[f] = lerp_angle(ya, yb, a)
		var g: Array = ground_fn.call(p_f)
		var pos: Vector3 = g[0]
		var nrm: Vector3 = g[1]
		if f == swing:
			travel = Vector2(pb.x - pa.x, pb.z - pa.z).length()
			pos += nrm * lift_h * sin(frac * PI) * clampf(travel / 0.12, 0.0, 1.0)
		feet_w[f] = pos
		nrms_w[f] = nrm

	var mid := (feet_lin[0] + feet_lin[1]) * 0.5
	var g_mid: Array = ground_fn.call(mid)
	var g_l: Array = ground_fn.call(feet_lin[0])
	var g_r: Array = ground_fn.call(feet_lin[1])
	var base := ((g_mid[0] as Vector3) * 2.0 + (g_l[0] as Vector3) + (g_r[0] as Vector3)) * 0.25
	var up := frame_basis.y.normalized()
	var bob := absf(sin(frac * PI)) * 0.022 * clampf(travel / 0.25, 0.0, 1.0)
	var yaw_f := lerp_angle(feet_yaw[0], feet_yaw[1], 0.5)
	var fwd_w := frame_basis * Vector3(-sin(yaw_f), 0.0, -cos(yaw_f))
	var yaw_w := atan2(-fwd_w.x, -fwd_w.z)
	return {
		"pelvis": base + up * (pelvis_h + bob - dip * smoothstep(0.0, 0.12, uu) * (1.0 - smoothstep(0.88, 1.0, uu))),
		"yaw": yaw_w,
		"fwd": Vector3(-sin(yaw_w), 0.0, -cos(yaw_w)),
		"right": Vector3(cos(yaw_w), 0.0, -sin(yaw_w)),
		"lf": feet_w[0], "rf": feet_w[1],
		"lf_nrm": nrms_w[0], "rf_nrm": nrms_w[1],
		"c_nrm": up,
	}

static func _polyline_point(pts: Array, cum: PackedFloat32Array, v: float) -> Vector3:
	var total := cum[cum.size() - 1]
	var target_d := clampf(v, 0.0, 1.0) * total
	for i in range(pts.size() - 1):
		if cum[i + 1] >= target_d or i == pts.size() - 2:
			var seg := maxf(0.0001, cum[i + 1] - cum[i])
			return (pts[i] as Vector3).lerp(pts[i + 1] as Vector3, clampf((target_d - cum[i]) / seg, 0.0, 1.0))
	return pts[0]

static func _polyline_cum(pts: Array) -> PackedFloat32Array:
	var cum := PackedFloat32Array()
	cum.resize(pts.size())
	var total := 0.0
	for i in pts.size():
		if i > 0:
			var a: Vector3 = pts[i - 1]
			var b: Vector3 = pts[i]
			total += Vector2(b.x - a.x, b.z - a.z).length()
		cum[i] = total
	return cum

# Knee-bent pelvis dip for longer strides so the boots reach their plants without telescoping the legs.
static func _stride_dip(step_len: float) -> float:
	return 0.08 * clampf((step_len - 0.18) / 0.30, 0.0, 1.0)

static func _steps_for(dist: float, yaw_change: float, step_len: float, min_steps: int) -> int:
	return maxi(min_steps, maxi(ceili(dist / step_len), ceili(absf(yaw_change) / 0.70)))

func _pad_ground(deck_h: float, height_fn: Callable) -> Callable:
	return func(p: Vector3) -> Array:
		if not height_fn.is_valid():
			return [Vector3(p.x, deck_h, p.z), Vector3.UP]
		var h: float = height_fn.call(p.x)
		var slope: float = ((height_fn.call(p.x + 0.04) as float) - (height_fn.call(p.x - 0.04) as float)) / 0.08
		return [Vector3(p.x, h, p.z), Vector3(-slope, 1.0, 0.0).normalized()]

# Anti-slip approach ramp up to the station airlock threshold (rises 0.26m over x = -11.92 .. -12.98).
static func _door_ramp_height(x: float) -> float:
	return 0.26 * clampf((-11.92 - x) / 1.06, 0.0, 1.0)

func _hull_ground(tri: TriangleMesh) -> Callable:
	return func(p: Vector3) -> Array:
		var s := _sample_local_surface(tri, p.x, p.z)
		return [craft.transform * (s[0] + s[1] * 0.024), (craft.basis * s[1]).normalized()]

const PIVOT_COST := 0.62  # metres of gait "effort" per radian of in-place pivot turning

# Prefixes/suffixes a pivot-in-place turn onto a travel path so large heading changes are stepped
# out on the spot (no crossed legs) before/after walking. Returns [path_fn, yaw_fn, effort].
static func _pivot_wrap(travel_fn: Callable, travel_yaw_fn: Callable, dist: float, yaw_a: float, yaw_b: float) -> Array:
	var y0: float = travel_yaw_fn.call(0.0)
	var y1: float = travel_yaw_fn.call(1.0)
	var e1 := absf(angle_difference(yaw_a, y0)) * PIVOT_COST if not is_nan(yaw_a) else 0.0
	var e2 := absf(angle_difference(y1, yaw_b)) * PIVOT_COST if not is_nan(yaw_b) else 0.0
	var total := maxf(0.001, e1 + dist + e2)
	var va := e1 / total
	var vb := (e1 + dist) / total
	var path_fn := func(v: float) -> Vector3:
		return travel_fn.call(clampf((v - va) / maxf(0.0001, vb - va), 0.0, 1.0))
	var yaw_fn := func(v: float) -> float:
		if v < va:
			return lerp_angle(yaw_a, y0, smoothstep(0.0, 1.0, v / va))
		if v > vb:
			return lerp_angle(y1, yaw_b, smoothstep(0.0, 1.0, (v - vb) / maxf(0.0001, 1.0 - vb)))
		return travel_yaw_fn.call(clampf((v - va) / maxf(0.0001, vb - va), 0.0, 1.0))
	return [path_fn, yaw_fn, total]

# Straight pad walk. With face_travel the robot pivots into its direction of travel, walks, then
# pivots to yaw_b; otherwise it keeps yaw_a -> yaw_b (side- or back-stepping while pulling/pushing).
func _walk_feet(pos_a: Vector3, pos_b: Vector3, u: float, deck_h: float, steps: int, yaw_a: float, yaw_b: float, face_travel: bool = false, height_fn: Callable = Callable()) -> Dictionary:
	var d := Vector3(pos_b.x - pos_a.x, 0.0, pos_b.z - pos_a.z)
	var dist := d.length()
	var line_fn := func(v: float) -> Vector3: return pos_a.lerp(pos_b, v)
	var path_fn: Callable = line_fn
	var yaw_fn: Callable
	var effort := dist
	if face_travel and dist > 0.3:
		var travel_yaw := atan2(-d.x, -d.z)
		var const_yaw := func(_v: float) -> float: return travel_yaw
		var wrap := _pivot_wrap(line_fn, const_yaw, dist, yaw_a, yaw_b)
		path_fn = wrap[0]
		yaw_fn = wrap[1]
		effort = wrap[2]
	else:
		yaw_fn = func(v: float) -> float: return lerp_angle(yaw_a, yaw_b, smoothstep(0.0, 1.0, v))
		effort = maxf(dist, absf(angle_difference(yaw_a, yaw_b)) * PIVOT_COST)
	var n := maxi(steps, ceili(effort / 0.44))
	return _gait(path_fn, yaw_fn, _pad_ground(deck_h, height_fn), u, n, false, 0.11, 0.86, Basis.IDENTITY, _stride_dip(effort / float(n)))

# Polyline pad walk facing the direction of travel with rounded corners and optional start/end pivots.
func _walk_waypoints(pts: Array[Vector3], u: float, deck_h: float, _steps_per_seg: int, yaw_start: float = NAN, yaw_end: float = NAN) -> Dictionary:
	var cum := _polyline_cum(pts)
	var total := maxf(0.05, cum[cum.size() - 1])
	var win := clampf(0.9 / total, 0.0, 0.25)  # rounds corners over ~1.8m so heading changes stay gradual
	var line_fn := func(v: float) -> Vector3: return _polyline_point(pts, cum, v)
	var travel_yaw_fn := func(v: float) -> float:
		var a := _polyline_point(pts, cum, maxf(0.0, v - win))
		var b := _polyline_point(pts, cum, minf(1.0, v + win))
		return atan2(-(b.x - a.x), -(b.z - a.z))
	var wrap := _pivot_wrap(line_fn, travel_yaw_fn, total, yaw_start, yaw_end)
	var n := ceili((wrap[2] as float) / 0.50)
	return _gait(wrap[0], wrap[1], _pad_ground(deck_h, Callable()), u, n, false, 0.10, 0.86, Basis.IDENTITY, _stride_dip((wrap[2] as float) / float(n)))

func _craft_stand_pose(local_xz: Vector2, yaw_local: float, tri: TriangleMesh, crouch: float = 0.0) -> Dictionary:
	var right_l := Vector3(cos(yaw_local), 0.0, -sin(yaw_local))
	var sl := _sample_local_surface(tri, local_xz.x - right_l.x * FOOT_HALF_WIDTH, local_xz.y - right_l.z * FOOT_HALF_WIDTH)
	var sr := _sample_local_surface(tri, local_xz.x + right_l.x * FOOT_HALF_WIDTH, local_xz.y + right_l.z * FOOT_HALF_WIDTH)
	var sc := _sample_local_surface(tri, local_xz.x, local_xz.y)
	var ship_up := craft.basis.y.normalized()
	var lf_s := craft.transform * (sl[0] + sl[1] * 0.024)
	var rf_s := craft.transform * (sr[0] + sr[1] * 0.024)
	var l_nrm := (craft.basis * sl[1]).normalized()
	var r_nrm := (craft.basis * sr[1]).normalized()
	var center_s := craft.transform * Vector3(local_xz.x, maxf(sc[0].y, (sl[0].y + sr[0].y) * 0.5) + 0.024, local_xz.y)
	var fwd_s := (craft.basis * Vector3(-sin(yaw_local), 0.0, -cos(yaw_local)))
	var yaw_s := atan2(-fwd_s.x, -fwd_s.z)
	return {
		"pelvis": center_s + ship_up * (0.85 - crouch),
		"yaw": yaw_s,
		"lf": lf_s, "rf": rf_s,
		"lf_nrm": l_nrm, "rf_nrm": r_nrm,
		"c_nrm": ship_up,
		"fwd": Vector3(-sin(yaw_s), 0.0, -cos(yaw_s)),
		"right": Vector3(cos(yaw_s), 0.0, -sin(yaw_s)),
	}

static func _ground_stand_dict(pos: Vector3, yaw: float, deck_h: float = 0.0) -> Dictionary:
	var fwd := Vector3(-sin(yaw), 0.0, -cos(yaw))
	var right := Vector3(cos(yaw), 0.0, -sin(yaw))
	var base := Vector3(pos.x, deck_h, pos.z)
	return {
		"pelvis": base + Vector3.UP * 0.86,
		"yaw": yaw,
		"lf": base - right * FOOT_HALF_WIDTH,
		"rf": base + right * FOOT_HALF_WIDTH,
		"lf_nrm": Vector3.UP,
		"rf_nrm": Vector3.UP,
		"c_nrm": Vector3.UP,
		"fwd": fwd,
		"right": right,
	}

# Careful suction-boot shuffle across the hull along a ship-local polyline, always facing `look_target_xz`.
func _craft_walk_loop(pts_xz: Array[Vector2], u: float, tri: TriangleMesh, total_steps: int, look_target_xz: Vector2) -> Dictionary:
	var pts: Array = []
	for q in pts_xz:
		pts.append(Vector3(q.x, 0.0, q.y))
	var cum := _polyline_cum(pts)
	var path_fn := func(v: float) -> Vector3: return _polyline_point(pts, cum, v)
	var yaw_fn := func(v: float) -> float:
		var p := _polyline_point(pts, cum, v)
		var to_t := Vector2(look_target_xz.x - p.x, look_target_xz.y - p.z)
		return atan2(-to_t.x, -to_t.y) if to_t.length_squared() > 1e-4 else PI
	var n := maxi(total_steps, ceili(cum[cum.size() - 1] / 0.26))
	return _gait(path_fn, yaw_fn, _hull_ground(tri), u, n, true, 0.075, 0.85, craft.basis)

# Hull shuffle along a ship-local polyline, turning from yaw_local_a to yaw_local_b on the way.
func _craft_path_shuffle(pts_xz: Array[Vector2], u: float, tri: TriangleMesh, yaw_local_a: float, yaw_local_b: float) -> Dictionary:
	var pts: Array = []
	for q in pts_xz:
		pts.append(Vector3(q.x, 0.0, q.y))
	var cum := _polyline_cum(pts)
	var path_fn := func(v: float) -> Vector3: return _polyline_point(pts, cum, v)
	var yaw_fn := func(v: float) -> float: return lerp_angle(yaw_local_a, yaw_local_b, smoothstep(0.0, 1.0, v))
	var n := _steps_for(cum[cum.size() - 1], angle_difference(yaw_local_a, yaw_local_b), 0.26, 1)
	return _gait(path_fn, yaw_fn, _hull_ground(tri), u, n, true, 0.075, 0.85, craft.basis)

func _craft_shuffle(xz_a: Vector2, xz_b: Vector2, u: float, tri: TriangleMesh, yaw_local_a: float, yaw_local_b: float) -> Dictionary:
	return _craft_path_shuffle([xz_a, xz_b], u, tri, yaw_local_a, yaw_local_b)

# Contralateral arm swing: the left arm swings forward as the right boot leads (and vice versa).
static func _arm_swing(w: Dictionary) -> float:
	return clampf(((w["rf"] as Vector3) - (w["lf"] as Vector3)).dot(w["fwd"] as Vector3) * 0.42, -0.18, 0.18)

# Jetpack hover leg pose: knees bent with both boots trailing aft-and-below the pelvis.
static func _hover_feet(p: Vector3, yaw: float) -> Array[Vector3]:
	var right := Vector3(cos(yaw), 0.0, -sin(yaw))
	var fwd := Vector3(-sin(yaw), 0.0, -cos(yaw))
	return [p - right * 0.16 - fwd * 0.30 + Vector3.DOWN * 0.50, p + right * 0.16 - fwd * 0.26 + Vector3.DOWN * 0.48]

# Smooth vertical-clearance-first jetpack trajectory between two exact stand dictionaries:
# matches exact raycast left/right boots at u=0 and u=1, lifts cleanly to `apex_pelvis_y`,
# and keeps peak 3D speed < 3.5 m/s with zero hull-limb collisions!
static func _jetpack_between_stands(
	st_a: Dictionary, st_b: Dictionary,
	u: float, apex_pelvis_y: float
) -> Dictionary:
	var start_p: Vector3 = st_a["pelvis"]
	var end_p: Vector3 = st_b["pelvis"]
	var horiz_u := smoothstep(0.11, 0.89, u)
	var climb_u := smoothstep(0.0, 0.44, u)
	var desc_u := smoothstep(0.56, 1.0, u)
	var px := lerpf(start_p.x, end_p.x, horiz_u)
	var pz := lerpf(start_p.z, end_p.z, horiz_u)
	var y_up := lerpf(start_p.y, apex_pelvis_y, climb_u)
	var py := lerpf(y_up, end_p.y, desc_u)
	var pelvis_p := Vector3(px, py, pz)

	var yaw_a: float = st_a["yaw"]
	var yaw_b: float = st_b["yaw"]
	var travel := Vector2(end_p.x - start_p.x, end_p.z - start_p.z)
	var flight_yaw := atan2(-travel.x, -travel.y) if travel.length_squared() > 0.04 else yaw_a
	var yaw := lerp_angle(yaw_a, flight_yaw, smoothstep(0.06, 0.36, u))
	yaw = lerp_angle(yaw, yaw_b, smoothstep(0.64, 0.94, u))
	var fwd := Vector3(-sin(yaw), 0.0, -cos(yaw))
	var right := Vector3(cos(yaw), 0.0, -sin(yaw))

	var air_mask := sin(clampf(u, 0.0, 1.0) * PI)
	var tuck_len := lerpf(0.84, 0.66, air_mask)
	var start_lf: Vector3 = st_a["lf"]
	var start_rf: Vector3 = st_a["rf"]
	var end_lf: Vector3 = st_b["lf"]
	var end_rf: Vector3 = st_b["rf"]
	var air_lf := pelvis_p - right * 0.16 + Vector3(0.0, -tuck_len, 0.04 * air_mask)
	var air_rf := pelvis_p + right * 0.16 + Vector3(0.0, -tuck_len + 0.025 * air_mask, -0.04 * air_mask)

	var take_blend := smoothstep(0.0, 0.18, u)
	var land_blend := smoothstep(0.82, 1.0, u)
	var lf := start_lf.lerp(air_lf, take_blend).lerp(end_lf, land_blend)
	var rf := start_rf.lerp(air_rf, take_blend).lerp(end_rf, land_blend)
	var l_nrm := (st_a["lf_nrm"] as Vector3).lerp(Vector3.UP, take_blend).lerp(st_b["lf_nrm"] as Vector3, land_blend).normalized()
	var r_nrm := (st_a["rf_nrm"] as Vector3).lerp(Vector3.UP, take_blend).lerp(st_b["rf_nrm"] as Vector3, land_blend).normalized()
	return {
		"pelvis": pelvis_p,
		"yaw": yaw,
		"pitch": 0.16 * sin(horiz_u * PI),
		"lf": lf, "rf": rf,
		"lf_nrm": l_nrm, "rf_nrm": r_nrm,
		"fwd": fwd, "right": right,
		"jetpack_on": u >= 0.03 and u <= 0.96,
	}

func _ladder_pose(climb_u: float) -> Dictionary:
	var total_rungs := float(RUNGS)
	var prog := clampf(climb_u, 0.0, 1.0) * total_rungs
	var base_r := floori(prog)
	var frac := prog - float(base_r)
	var left_moving := (base_r % 2) == 0

	# The moving foot climbs from rung (base_r - 1) to (base_r + 1) while the other foot holds rung base_r,
	# so each foot leapfrogs two rungs per move and never teleports between rungs.
	var from_y := float(clampi(base_r - 1, 0, RUNGS)) * RUNG_STEP
	var to_y := float(clampi(base_r + 1, 0, RUNGS)) * RUNG_STEP
	var hold_y := float(clampi(base_r, 0, RUNGS)) * RUNG_STEP
	var move_y := lerpf(from_y, to_y, smoothstep(0.0, 1.0, frac))
	var ly := move_y if left_moving else hold_y
	var ry := hold_y if left_moving else move_y
	var l_arc := (sin(frac * PI) * 0.09 if left_moving else 0.0)
	var r_arc := (0.0 if left_moving else sin(frac * PI) * 0.09)

	var over_top := smoothstep(0.78, 1.0, climb_u)
	var z_body := lerpf(ladder_z + 0.42, ladder_z - 0.65, over_top)
	var y_pelvis := lerpf(prog * RUNG_STEP + 0.86, DECK_Y + 0.86, over_top)

	# Each boot steps in from the pad onto the rungs as it first leaves the ground, then the boots step
	# over the platform lip one after the other (left, then right) instead of gliding together.
	var ot_l := smoothstep(0.78, 0.90, climb_u)
	var ot_r := smoothstep(0.88, 1.0, climb_u)
	var z_l := lerpf(ladder_z + 0.42, ladder_z + 0.03, clampf(ly / RUNG_STEP, 0.0, 1.0)) + l_arc
	var z_r := lerpf(ladder_z + 0.42, ladder_z + 0.03, clampf(ry / RUNG_STEP, 0.0, 1.0)) + r_arc
	var lf := Vector3(stand_x - FOOT_HALF_WIDTH, lerpf(ly, DECK_Y, ot_l) + sin(ot_l * PI) * 0.12, lerpf(z_l, ladder_z - 0.65, ot_l))
	var rf := Vector3(stand_x + FOOT_HALF_WIDTH, lerpf(ry, DECK_Y, ot_r) + sin(ot_r * PI) * 0.12, lerpf(z_r, ladder_z - 0.65, ot_r))

	var hl_y := minf(3.42, ly + 3.0 * RUNG_STEP)
	var hr_y := minf(3.42, ry + 3.0 * RUNG_STEP)
	var z_hand := lerpf(ladder_z + 0.02, ladder_z - 0.48, over_top)
	var lh := Vector3(stand_x - 0.24, lerpf(hl_y, DECK_Y + 1.15, over_top), z_hand + r_arc * 0.6 * (1.0 - over_top))
	var rh := Vector3(stand_x + 0.24, lerpf(hr_y, DECK_Y + 1.15, over_top), z_hand + l_arc * 0.6 * (1.0 - over_top))

	return {
		"pelvis": Vector3(stand_x, y_pelvis, z_body),
		"yaw": 0.0,
		"lf": lf, "rf": rf, "lh": lh, "rh": rh,
	}

func _set_robot_visible(vis: bool) -> void:
	pelvis.visible = vis
	wrench_prop.visible = vis
	welder_prop.visible = vis
	for leg in legs:
		(leg["thigh"] as Node3D).visible = vis
		(leg["shin"] as Node3D).visible = vis
		(leg["boot"] as Node3D).visible = vis
		if not vis:
			(leg["piston"] as Node3D).hide()
	for arm in arms:
		(arm["uarm"] as Node3D).visible = vis
		(arm["farm"] as Node3D).visible = vis
		(arm["hand"] as Node3D).visible = vis
		if not vis:
			(arm["piston"] as Node3D).hide()

func _solve_tracked_bot(bot_pos: Vector3, bot_yaw: float, tip_target: Vector3) -> void:
	if welding_bot.is_empty():
		return
	var tracks := welding_bot["root"] as Node3D
	var swivel := welding_bot["turret"] as Node3D
	var upper := welding_bot["arm"] as Node3D
	var lower := welding_bot["torch"] as Node3D
	var sh := welding_bot["shadow"] as Node3D
	var length: float = welding_bot["length"]

	tracks.position = bot_pos
	tracks.rotation.y = bot_yaw
	sh.position = Vector3(bot_pos.x, 0.025, bot_pos.z)

	var shoulder := bot_pos + Service.SWIVEL + Service.SHOULDER
	var ray := tip_target - shoulder
	var max_reach := length * 1.96
	if ray.length() > max_reach:
		ray = ray.normalized() * max_reach
	var clamped_target := shoulder + ray
	welding_bot["target"] = clamped_target

	var axis := ray.normalized()
	swivel.rotation.y = atan2(-axis.x, -axis.z) - bot_yaw
	var offset := sqrt(maxf(0.0, length * length - ray.length_squared() * 0.25))
	var elbow := shoulder.lerp(clamped_target, 0.5) + Vector3.UP.slide(axis).normalized() * offset
	var up := Vector3.UP.slide(axis).normalized()
	var normal := up.cross(axis).normalized()
	for part: Node3D in [upper, lower]:
		var origin := shoulder if part == upper else elbow
		var to := elbow if part == upper else clamped_target
		var along := (to - origin).normalized()
		part.transform = Transform3D(Basis(normal, along.cross(normal), along), origin)

func _update_supporting_robots_and_ship(t: float, reduced: bool) -> void:
	# 1. Ship Halves Transform & Hull-Joining Physics (4 realistic pull/push steps over 204.0..231.6s)
	var u_craft_lvl := 0.0
	var u_join := 0.0
	if t >= 204.0 and t < 209.0:
		var s1 := smoothstep(204.6, 208.4, t)
		u_join = 0.28 * s1
		u_craft_lvl = 0.55 * s1
	elif t >= 209.0 and t < 215.2:
		var s2 := smoothstep(211.0, 214.6, t)
		u_join = lerpf(0.28, 0.52, s2)
		u_craft_lvl = lerpf(0.55, 1.00, s2)
	elif t >= 215.2 and t < 222.4:
		u_join = 0.52
		u_craft_lvl = 1.00
	elif t >= 222.4 and t < 226.4:
		u_join = lerpf(0.52, 0.78, smoothstep(223.0, 226.0, t))
		u_craft_lvl = 1.00
	elif t >= 226.4 and t < 231.6:
		u_join = lerpf(0.78, 1.00, smoothstep(228.2, 231.2, t))
		u_craft_lvl = 1.00
	elif t >= 231.6:
		u_join = 1.00
		u_craft_lvl = 1.00

	halves_join_ratio = u_join
	var base_craft_xf := craft_init_xf.interpolate_with(joined_xf, u_craft_lvl)
	var base_sev_xf := sev_init_xf.interpolate_with(joined_xf, u_join)

	# 2. Keep both halves rigid through the staggered lift, turn and engine failures.
	ship_launched = t >= Departure.LIFT
	var ship_in_deep_space := t >= Departure.GONE
	craft.visible = not ship_in_deep_space
	if severed != null:
		severed.visible = not ship_in_deep_space

	var stand_retract := lerpf(1.0, 0.22, smoothstep(Departure.LIFT, Departure.LIFT + 3.3, t))
	var shadow_fade := 1.0 - smoothstep(Departure.LIFT, Departure.TURN, t)
	if ship_launched:
		base_craft_xf = departure.pose(minf(t, Departure.GONE))
		base_sev_xf = base_craft_xf

	craft.transform = base_craft_xf
	if severed != null:
		severed.transform = base_sev_xf

	var show_torn := u_join < 0.92 and not ship_in_deep_space
	if rib_node != null:
		rib_node.visible = show_torn
	if torn_node != null:
		torn_node.visible = show_torn
	if stand_node != null:
		stand_node.scale.y = stand_retract
	if occlusion_node != null:
		occlusion_node.visible = shadow_fade > 0.02 and not ship_in_deep_space
		occlusion_node.position = Vector3(craft.position.x, 0.025, craft.position.z)
		occlusion_node.rotation.y = craft.rotation.y

	var dolly_retract := smoothstep(231.8, 236.2, t) if t >= 231.8 else 0.0
	var sev_dx := (sev_init_xf.interpolate_with(joined_xf, u_join)).origin.x - sev_init_xf.origin.x
	var sev_dz := (sev_init_xf.interpolate_with(joined_xf, u_join)).origin.z - sev_init_xf.origin.z
	var cart_cur := Vector3(
		lerpf(cart_init_center.x + sev_dx, cart_init_center.x, dolly_retract),
		cart_init_center.y,
		lerpf(cart_init_center.z + sev_dz, cart_init_center.z, dolly_retract)
	)
	for i in dolly_nodes.size():
		var dz_off := dolly_z_offsets[i] if i < dolly_z_offsets.size() else 0.0
		var d_pos := Vector3(cart_cur.x, 0.0, cart_cur.z + dz_off)
		dolly_nodes[i].position = d_pos
		if i < dolly_shadows.size():
			dolly_shadows[i].position = Vector3(d_pos.x, 0.025, d_pos.z)
	if saddle_blocks != null:
		saddle_blocks.position = cart_cur
		saddle_blocks.visible = u_join < 0.98

	departure.apply(t, craft.transform, current_quality, reduced)

	# 3. Tracked Welding Robot Relocation (moves out from between ship halves at 184.0..194.0s BEFORE join!)
	if not welding_bot.is_empty():
		var ground_y := bot_init_base_pos.y
		var bot_phase: float = welding_bot["phase"]
		var park_pos := Vector3(-3.60, ground_y, 10.60)
		welding_bot["task"].visible = current_quality == 2 and not reduced and t < 184.0
		if t < 184.0:
			var osc_z := bot_init_base_pos.z + sin(t * 0.55 + bot_phase) * 0.82
			var b_pos := Vector3(bot_init_base_pos.x, ground_y, osc_z)
			var lip_pt := craft.transform * RepairHull.lip(body_mesh, -0.28)
			_solve_tracked_bot(b_pos, 0.0, lip_pt)
			if not weld_arc.is_empty():
				var spk := weld_arc["sparks"] as MultiMeshInstance3D
				var fl := weld_arc["light"] as OmniLight3D
				spk.position = welding_bot["target"]
				fl.position = slip.position + (welding_bot["target"] as Vector3) + Vector3.UP * 0.082
				Service.advance_weld(spk, fl, t + float(weld_arc["phase"]), reduced)
		else:
			if not weld_arc.is_empty():
				(weld_arc["sparks"] as MultiMeshInstance3D).hide()
				(weld_arc["light"] as OmniLight3D).light_energy = 0.0
			var u_move := smoothstep(184.0, 194.0, t)
			var start_z := bot_init_base_pos.z + sin(184.0 * 0.55 + bot_phase) * 0.82
			var start_p := Vector3(bot_init_base_pos.x, ground_y, start_z)
			var mid_p := Vector3(-3.60, ground_y, 3.20)
			var b_pos := start_p.lerp(mid_p, smoothstep(0.0, 0.45, u_move)).lerp(park_pos, smoothstep(0.35, 1.0, u_move))
			var b_yaw := lerp_angle(0.0, PI, smoothstep(0.0, 0.30, u_move))
			b_yaw = lerp_angle(b_yaw, 0.0, smoothstep(0.75, 1.0, u_move))
			var fwd_b := Vector3(-sin(b_yaw), 0.0, -cos(b_yaw))
			var stowed := b_pos + Service.SWIVEL + Service.SHOULDER + fwd_b * 1.55 + Vector3.UP * 0.72
			var init_lip := craft.transform * RepairHull.lip(body_mesh, -0.28)
			var cur_tip := init_lip.lerp(stowed, smoothstep(0.0, 0.28, u_move))
			_solve_tracked_bot(b_pos, b_yaw, cur_tip)

	# 4. Hovering Inspector Drone (elevated patrol at y=9.25m clear of jetpack, docks at corner pad at 248..256s!)
	if not inspector_drone.is_empty():
		var d_node := inspector_drone["node"] as Node3D
		var d_beam := inspector_drone["beam"] as MeshInstance3D
		var d_phase: float = inspector_drone["phase"]
		var high_center := Vector3(drone_init_base.x, 9.25, drone_init_base.z)
		var ox := cos(t * 0.67 + d_phase)
		var oz := sin(t * 0.62 + d_phase)
		var patrol_pos := high_center + Vector3(ox * 1.55, sin(t * 1.7 + d_phase) * 0.18, oz * 1.50)
		var patrol_rot := Vector3(-oz * 0.065, sin(t * 0.6 + d_phase) * 0.35, ox * 0.065)
		if t < 248.0:
			d_node.position = patrol_pos
			d_node.rotation = patrol_rot
			d_beam.visible = (not reduced) and (sin(t * 1.53 + d_phase) > -0.82)
			if d_beam.visible:
				var active_mesh: Mesh = full_hull_mesh if halves_join_ratio >= 0.99 else body_mesh
				if not active_mesh.has_meta("surface"):
					active_mesh.set_meta("surface", full_tri)
				var loc_probe := Vector3(0.25 * ox, 20.0, -0.56 + oz * 1.65)
				var sa := RepairHull.sample(active_mesh, loc_probe + Vector3.LEFT * 0.36, Vector3.DOWN)
				var sb := RepairHull.sample(active_mesh, loc_probe + Vector3.RIGHT * 0.36, Vector3.DOWN)
				if sa.is_finite() and sb.is_finite():
					var src := d_node.transform * Service.LENS
					var span := craft.basis * (sb - sa)
					var tgt := craft.transform * sa.lerp(sb, 0.5) + Vector3.UP * 0.035
					var ax := tgt - src
					d_beam.transform = Transform3D(Basis(span, ax, span.cross(ax).normalized()), src)
				else:
					d_beam.hide()
		else:
			d_beam.hide()
			var ud := smoothstep(248.0, 256.0, t)
			var mid_arc := Vector3(-6.2, 9.40, 6.5)
			var hover_end := patrol_pos.lerp(mid_arc, smoothstep(0.0, 0.55, ud)).lerp(drone_dock_pos, smoothstep(0.42, 1.0, ud))
			d_node.position = hover_end
			d_node.rotation = patrol_rot.lerp(Vector3.ZERO, ud)

# Persistent repair & morphing milestones (pure function of t).
static func _timeline(t: float) -> Dictionary:
	var patch1_installed := t >= 21.8
	var seam1_prog := clampf((t - 28.0) / 10.0, 0.0, 1.0)
	var seam1_active := t >= 28.0 and t <= 38.0

	var patch2_placed := t >= 64.8
	var seam2_prog := clampf((t - 69.8) / 14.0, 0.0, 1.0)
	var seam2_active := t >= 69.8 and t <= 83.8
	var patch2_morph := smoothstep(84.8, 87.6, t)

	var patch3_placed := t >= 106.8
	var seam3_prog := clampf((t - 114.0) / 12.4, 0.0, 1.0)
	var seam3_active := t >= 114.0 and t <= 126.4
	var patch3_morph := smoothstep(127.4, 130.2, t)

	var radar_mounted := t >= 149.4
	var radar_spinning := t >= 153.8
	var gun1_mounted := t >= 173.2
	var gun2_mounted := t >= 193.6

	var join_seam_prog := clampf((t - 238.8) / 17.4, 0.0, 1.0)
	var join_seam_active := t >= 238.8 and t <= 256.2
	return {
		"patch1_installed": patch1_installed,
		"seam1_prog": seam1_prog,
		"seam1_active": seam1_active,
		"patch2_placed": patch2_placed,
		"seam2_prog": seam2_prog,
		"seam2_active": seam2_active,
		"patch2_morph": patch2_morph,
		"patch3_placed": patch3_placed,
		"seam3_prog": seam3_prog,
		"seam3_active": seam3_active,
		"patch3_morph": patch3_morph,
		"radar_mounted": radar_mounted,
		"radar_spinning": radar_spinning,
		"gun1_mounted": gun1_mounted,
		"gun2_mounted": gun2_mounted,
		"join_seam_prog": join_seam_prog,
		"join_seam_active": join_seam_active,
	}

# Choreography pose at t, eased out of the previous branch: find the most recent branch switch inside
# the blend window and cross-fade from the (itself blended) end pose of the previous branch.
# Stateless, so scrubbing / resetting the repair clock stays exact.
func _blended_pose(t: float, depth: int) -> Dictionary:
	var pose := _choreography_pose(t)
	if t - POSE_BLEND < -EXIT_DUR or depth >= 3:
		return pose
	var lo := t - POSE_BLEND
	var key: String = pose["key"]
	if String(_choreography_pose(lo)["key"]) == key:
		return pose
	var hi := t
	for _i in 7:
		var mid := (lo + hi) * 0.5
		if String(_choreography_pose(mid)["key"]) == key:
			hi = mid
		else:
			lo = mid
	return _blend_pose(_blended_pose(lo, depth + 1), pose, smoothstep(0.0, 1.0, (t - hi) / POSE_BLEND))

func _adopt_pose(pose: Dictionary) -> void:
	current_phase = pose["phase"]
	left_foot_world = pose["lf"]
	right_foot_world = pose["rf"]
	left_hand_world = pose["lh"]
	right_hand_world = pose["rh"]
	spine_extension = pose["spine"]
	leg_extension = pose["leg"]
	arm_extension = pose["arm"]
	jetpack_active = pose["jetpack"]
	welding_active = pose["welding"]
	wrench_in_hand = pose["wrench"]
	welder_in_hand = pose["welder"]
	suction_climbing = pose["suction"]
	robot_inside_station = pose["inside"]

static func _blend_dir(a: Vector3, b: Vector3, w: float) -> Vector3:
	var d := a.lerp(b, w)
	return d.normalized() if d.length_squared() > 1e-6 else b

func _blend_pose(a: Dictionary, b: Dictionary, w: float) -> Dictionary:
	var out := b.duplicate()
	for k: String in ["pelvis", "head", "lf", "rf"]:
		out[k] = (a[k] as Vector3).lerp(b[k] as Vector3, w)
	out["yaw"] = lerp_angle(a["yaw"] as float, b["yaw"] as float, w)
	# Hands blend in the body frame so a turning torso never sweeps an arm through itself.
	var xa := Transform3D(Basis(Vector3.UP, a["yaw"] as float), a["pelvis"] as Vector3)
	var xb := Transform3D(Basis(Vector3.UP, b["yaw"] as float), b["pelvis"] as Vector3)
	var xw := Transform3D(Basis(Vector3.UP, out["yaw"] as float), out["pelvis"] as Vector3)
	for k: String in ["lh", "rh"]:
		var la := xa.affine_inverse() * (a[k] as Vector3)
		var lb := xb.affine_inverse() * (b[k] as Vector3)
		out[k] = xw * la.lerp(lb, w)
	for k: String in ["lf_nrm", "rf_nrm", "lh_dir", "rh_dir"]:
		out[k] = _blend_dir(a[k] as Vector3, b[k] as Vector3, w)
	for k: String in ["pitch", "spine", "leg", "arm", "spin"]:
		out[k] = lerpf(a[k] as float, b[k] as float, w)
	if a["carry"] == b["carry"]:
		out["carry_hand_w"] = lerpf(a["carry_hand_w"] as float, b["carry_hand_w"] as float, w)
		out["seat_w"] = lerpf(a["seat_w"] as float, b["seat_w"] as float, w)
		if (b["seat_w"] as float) <= 0.0:
			out["seat_xf"] = a["seat_xf"]
	return out

func interlude_length() -> float:
	return IDLE_GAP * 2.0 + (resupply.duration if resupply != null else 0.0)

func cycle_length() -> float:
	return interlude_length() + EXIT_DUR + SEQUENCE_DURATION

## Session clock -> what is happening: the first repair runs from t=0; afterwards the hangar loops
## idle / crane resupply / idle / door exit (negative repair time) / repair forever.
func cycle_state(session_age: float) -> Dictionary:
	var s := maxf(0.0, session_age)
	if s < SEQUENCE_DURATION or resupply == null:
		return {"mode": "repair", "t": s}
	var u := fmod(s - SEQUENCE_DURATION, cycle_length())
	if u < interlude_length():
		return {"mode": "interlude", "t": u}
	return {"mode": "repair", "t": u - interlude_length() - EXIT_DUR}

func advance_to(session_age: float, reduced: bool) -> void:
	last_session_age = maxf(0.0, session_age)
	last_reduced = reduced
	var cs := cycle_state(last_session_age)
	if cs["mode"] == "interlude":
		_advance_interlude(cs["t"], reduced)
		return
	_advance_repair(cs["t"], reduced)
	if resupply != null:
		resupply.rest()
		_restock_racks()

func _restock_racks() -> void:
	for n: Node3D in rack_home:
		n.transform = rack_home[n]

func _advance_repair(t: float, reduced: bool) -> void:

	_update_supporting_robots_and_ship(t, reduced)

	var tl := _timeline(t)
	var patch1_installed: bool = tl["patch1_installed"]
	var seam1_prog: float = tl["seam1_prog"]
	var seam1_active: bool = tl["seam1_active"]
	var patch2_placed: bool = tl["patch2_placed"]
	var seam2_prog: float = tl["seam2_prog"]
	var seam2_active: bool = tl["seam2_active"]
	var patch2_morph: float = tl["patch2_morph"]
	var patch3_placed: bool = tl["patch3_placed"]
	var seam3_prog: float = tl["seam3_prog"]
	var seam3_active: bool = tl["seam3_active"]
	var patch3_morph: float = tl["patch3_morph"]
	var radar_mounted: bool = tl["radar_mounted"]
	var radar_spinning: bool = tl["radar_spinning"]
	var gun1_mounted: bool = tl["gun1_mounted"]
	var gun2_mounted: bool = tl["gun2_mounted"]
	var join_seam_prog: float = tl["join_seam_prog"]
	var join_seam_active: bool = tl["join_seam_active"]

	installed_patch.visible = patch1_installed
	var w1_info := RepairKit.set_weld_seam_progress(weld_seam_1, seam1_prog, seam1_active and not reduced)

	var p2_node := patch2_kit["installed_node"] as Node3D
	var p2_rim := patch2_kit["rim_mi"] as MeshInstance3D
	var p2_nrm: Vector3 = patch2_kit["normal"]
	var p2_thick: float = patch2_kit["thickness"]
	p2_node.visible = patch2_placed and patch2_morph < 0.995
	if p2_node.visible:
		p2_node.position = p2_nrm * lerpf(p2_thick, 0.0005, patch2_morph)
		p2_rim.visible = patch2_morph < 0.92
		p2_rim.scale = Vector3(1.0, maxf(0.05, 1.0 - patch2_morph), 1.0)
	var w2_info := RepairKit.set_weld_seam_progress(weld_seam_2, seam2_prog, seam2_active and not reduced)

	var p3_node := patch3_kit["installed_node"] as Node3D
	var p3_rim := patch3_kit["rim_mi"] as MeshInstance3D
	var p3_nrm: Vector3 = patch3_kit["normal"]
	var p3_thick: float = patch3_kit["thickness"]
	p3_node.visible = patch3_placed and patch3_morph < 0.995
	if p3_node.visible:
		p3_node.position = p3_nrm * lerpf(p3_thick, 0.0005, patch3_morph)
		p3_rim.visible = patch3_morph < 0.92
		p3_rim.scale = Vector3(1.0, maxf(0.05, 1.0 - patch3_morph), 1.0)
	var w3_info := RepairKit.set_weld_seam_progress(weld_seam_3, seam3_prog, seam3_active and not reduced)

	if scar_mat != null and initial_strikes.size() >= 3:
		var live_strikes := initial_strikes.duplicate()
		live_strikes[1].w = initial_strikes[1].w * (1.0 - patch2_morph)
		live_strikes[0].w = initial_strikes[0].w * (1.0 - patch3_morph)
		scar_mat.set_shader_parameter("strikes", live_strikes)

	var wj_info := RepairKit.set_weld_seam_progress(center_join_seam, join_seam_prog, join_seam_active and not reduced)

	mounted_radar_root.visible = radar_mounted
	if radar_spinning:
		mounted_radar_bar.rotation.y = fposmod((t - 153.8) * 1.38, TAU)
	else:
		mounted_radar_bar.rotation.y = 0.0
	mounted_gun_port.visible = gun1_mounted
	mounted_gun_stbd.visible = gun2_mounted

	rack_white_patch.visible = t < 4.2
	rack_hull_patch2.visible = t < LOC2_GRAB_T
	rack_hull_patch3.visible = t < 96.4
	rack_marine_radar.visible = t < 138.8
	rack_gun1.visible = t < 164.2
	rack_gun2.visible = t < 184.4

	# Station Crew Airlock Door: opens for the exit walk (t < 0) and again at 264.0s for the return.
	if t < 0.0:
		door_open_amount = smoothstep(-EXIT_DUR + 0.2, -EXIT_DUR + 1.8, t) * (1.0 - smoothstep(-EXIT_DUR + 8.4, -EXIT_DUR + 10.0, t))
	elif t < 264.0:
		door_open_amount = 0.0
	elif t < 269.6:
		door_open_amount = smoothstep(264.0, 265.6, t)
	else:
		door_open_amount = 1.0 - smoothstep(269.6, 271.4, t)
	RepairKit.set_door_state(station_door, door_open_amount, t >= 263.8 or (t < -EXIT_DUR + 10.5), reduced)

	var pose := _blended_pose(t, 0)
	# Flight heading rate for the shoulder jets (sampled before _adopt_pose, which owns the phase state).
	flight_yaw_rate = 0.0
	if pose["jetpack"]:
		const RATE_DT := 0.08
		flight_yaw_rate = angle_difference(_blended_pose(t - RATE_DT, 0)["yaw"] as float, pose["yaw"] as float) / RATE_DT
	_adopt_pose(pose)
	var pelvis_pos: Vector3 = pose["pelvis"]
	var pelvis_yaw: float = pose["yaw"]
	var torso_pitch: float = pose["pitch"]
	var head_angles: Vector3 = pose["head"]
	var lf_nrm: Vector3 = pose["lf_nrm"]
	var rf_nrm: Vector3 = pose["rf_nrm"]
	var lh_dir: Vector3 = pose["lh_dir"]
	var rh_dir: Vector3 = pose["rh_dir"]
	var wrench_spin: float = pose["spin"]
	var active_carry_node: Node3D = pose["carry"]
	var carry_hand_w: float = pose["carry_hand_w"]
	var seat_w: float = pose["seat_w"]
	var seat_xf: Transform3D = pose["seat_xf"]
	var spark_pos: Vector3 = pose["spark"]
	if spark_pos.is_finite():
		weld_sparks.position = spark_pos
		weld_light.position = spark_pos + Vector3.UP * 0.15

	# Apply articulated robot transforms & visibility
	_set_robot_visible(not robot_inside_station)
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
	# Keep every carried part clear of the head and chest: extend the arms (or the harness) to suit.
	var harness_push := Vector3.ZERO
	if active_carry_node != null and not robot_inside_station and seat_w < 0.999:
		var head_c := torso_xf * (head.transform * Vector3(0.0, 0.14, -0.02))
		var chest_c := torso_xf * Vector3(0.0, 0.24, 0.02)
		var out_dir := (body_fwd * 0.9 + Vector3.UP * 0.3).normalized()
		var box: AABB = carry_boxes[active_carry_node]
		for _iter in 12:
			var xf := _carry_transform(active_carry_node, torso_xf, left_hand_world, right_hand_world, carry_hand_w, seat_w, seat_xf, harness_push)
			var push := _clearance_push(xf, box, head_c, HEAD_CLEARANCE, out_dir)
			if push == Vector3.ZERO:
				push = _clearance_push(xf, box, chest_c, CHEST_CLEARANCE, out_dir)
			if push == Vector3.ZERO:
				break
			var free_w := 1.0 - seat_w
			left_hand_world += push * carry_hand_w * free_w
			right_hand_world += push * carry_hand_w * free_w
			harness_push += push * (1.0 - carry_hand_w) * free_w
	var sh_l := torso_xf * Vector3(-0.275, 0.32, 0.0)
	var sh_r := torso_xf * Vector3(0.275, 0.32, 0.0)
	var pole_l := -pelvis.basis.x * 0.65 + (Vector3.UP * 0.72 if wrench_in_hand else Vector3.DOWN * 0.55) - body_fwd * 0.25
	var pole_r := pelvis.basis.x * 0.45 + Vector3.UP * 0.88 if welder_in_hand else (pelvis.basis.x * 0.65 + Vector3.DOWN * 0.55 - body_fwd * 0.35)
	_solve_arm(0, sh_l, left_hand_world, lh_dir, pole_l, arm_extension)
	_solve_arm(1, sh_r, right_hand_world, rh_dir, pole_r, arm_extension)

	# Update Tool-Belt Wrench & Plasma Welder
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

	# Update carried props: chest harness <-> hands (blended), then seat exactly onto the installed part
	for c_node: Node3D in [carried_white_patch, carried_hull_patch2, carried_hull_patch3, carried_radar, carried_gun]:
		c_node.visible = (c_node == active_carry_node) and (not robot_inside_station)
		if c_node.visible:
			c_node.transform = _carry_transform(c_node, torso_xf, left_hand_world, right_hand_world, carry_hand_w, seat_w, seat_xf, harness_push)

	# Update Arc-Welding Sparks & Light
	task_light.visible = current_quality == 2 and welding_active and not reduced and not robot_inside_station
	if task_light.visible:
		Service.aim_task(task_light, (torso_xf * head.transform).affine_inverse() * weld_sparks.position)
	if welding_active and (not reduced) and (not robot_inside_station):
		weld_light.visible = true
		Service.advance_weld(weld_sparks, weld_light, t * 1.35, false)
	else:
		weld_sparks.hide()
		weld_light.hide()
		weld_light.light_energy = 0.0

	# Update Jetpack Mach-Diamond Plume & Light (STRICTLY active ONLY when jetpack_active == true!)
	jetpack_plume.visible = jetpack_active and (not reduced) and (not robot_inside_station)
	jetpack_light.visible = jetpack_active and (not reduced) and (not robot_inside_station)
	if jetpack_plume.visible:
		var throttle := 0.92 + 0.20 * sin(t * 28.0)
		var jp_mat := jetpack_plume.get_meta("mat") as ShaderMaterial
		jp_mat.set_shader_parameter("thrust", throttle)
		jp_mat.set_shader_parameter("flow", t)
		jetpack_light.light_energy = 2.6 * throttle
	else:
		jetpack_light.light_energy = 0.0

	# Shoulder RCS: the outboard jet on the side the android is turning toward fires while he flies.
	var rcs_on := jetpack_active and (not reduced) and (not robot_inside_station)
	var turn := smoothstep(RCS_RATE.x, RCS_RATE.y, absf(flight_yaw_rate)) if rcs_on else 0.0
	rcs_thrust = Vector2(turn if flight_yaw_rate > 0.0 else 0.0, turn if flight_yaw_rate < 0.0 else 0.0)
	for side_i in 2:
		var jet := rcs_plumes[side_i]
		var k := rcs_thrust[side_i]
		jet.visible = k > 0.02
		if jet.visible:
			var flick := 0.9 + 0.1 * sin(t * 41.0 + float(side_i) * 1.7)
			jet.scale = Vector3(1.0, 0.12 + 0.30 * k * flick, 1.0)
			var rmat := jet.get_meta("mat") as ShaderMaterial
			rmat.set_shader_parameter("thrust", 0.35 + 0.75 * k)
			rmat.set_shader_parameter("flow", t * 1.6)

	# Update dynamic floor/deck contact shadow beneath the robot
	var shadow_y := DECK_Y if (pelvis_pos.y > DECK_Y + 0.3 and absf(pelvis_pos.x - stand_x) < 1.9 and absf(pelvis_pos.z - scaffold_pos.z) < 3.1) else 0.0
	foot_shadow.visible = (not suction_climbing) and (not robot_inside_station) and (pelvis_pos.x > door_pos.x + 0.35)
	if foot_shadow.visible:
		foot_shadow.position = Vector3(pelvis_pos.x, shadow_y + 0.02, pelvis_pos.z)
		var h_above := maxf(0.0, minf(left_foot_world.y, right_foot_world.y) - shadow_y)
		(foot_shadow.material_override as ShaderMaterial).set_shader_parameter("density", 0.62 * (1.0 - smoothstep(0.0, 2.8, h_above)))

func _choreography_pose(t: float) -> Dictionary:
	var tl := _timeline(t)
	var join_seam_prog: float = tl["join_seam_prog"]
	var patch1_installed: bool = tl["patch1_installed"]
	var seam1_active: bool = tl["seam1_active"]
	var patch2_placed: bool = tl["patch2_placed"]
	var seam2_active: bool = tl["seam2_active"]
	var patch3_placed: bool = tl["patch3_placed"]
	var seam3_active: bool = tl["seam3_active"]
	var radar_mounted: bool = tl["radar_mounted"]
	var gun1_mounted: bool = tl["gun1_mounted"]
	var gun2_mounted: bool = tl["gun2_mounted"]
	var join_seam_active: bool = tl["join_seam_active"]
	var w1_info := RepairKit.seam_tip(weld_seam_1, tl["seam1_prog"])
	var w2_info := RepairKit.seam_tip(weld_seam_2, tl["seam2_prog"])
	var w3_info := RepairKit.seam_tip(weld_seam_3, tl["seam3_prog"])
	var wj_info := RepairKit.seam_tip(center_join_seam, tl["join_seam_prog"])
	pose_branch = ""
	var spark_pos := Vector3.INF
	var seat_w := 0.0
	var seat_xf := Transform3D.IDENTITY
	spine_extension = 0.0
	leg_extension = 0.0
	arm_extension = 0.0
	jetpack_active = false
	welding_active = false
	wrench_in_hand = false
	welder_in_hand = false
	suction_climbing = false
	robot_inside_station = t >= 269.6 or t < -EXIT_DUR + 1.6

	var pelvis_pos := Vector3(stand_x, 0.86, ladder_z + 0.42)
	var pelvis_yaw := 0.0
	var torso_pitch := 0.0
	var head_angles := Vector3.ZERO
	var lf_nrm := Vector3.UP
	var rf_nrm := Vector3.UP
	var lh_dir := Vector3.DOWN
	var rh_dir := Vector3.DOWN
	var wrench_spin := 0.0
	var active_carry_node: Node3D = null
	var carry_in_hands := false

	var p_ladder_foot := Vector3(stand_x, 0.0, ladder_z + 0.42)
	var p_scaf_top := Vector3(stand_x, DECK_Y, ladder_z - 0.65)
	var p_scaf_lip := Vector3(stand_x - 1.56, DECK_Y, scaffold_pos.z + 1.10)
	var p_loc1 := Vector3(loc1_pos.x - 1.10, 0.0, loc1_pos.z)
	var p_loc2_plate := Vector3(5.26 if hull_id == "escort" else 4.95, 0.0, loc2_pos.z - 0.44)
	var p_loc2_radar := Vector3(5.26, 0.0, loc2_pos.z + 0.44)
	var p_loc3_plate := loc3_pos + Vector3(0.78, 0.0, 1.40)
	var p_loc3_gun1 := loc3_pos + Vector3(-0.68, 0.0, 1.40)
	var p_loc3_gun2 := loc3_pos + Vector3(0.08, 0.0, 1.40)
	var p_door_wait := Vector3(-11.80, 0.0, door_pos.z)
	var p_door_inside := Vector3(-17.10, 0.28, door_pos.z)

	var st_scaf_lip := _ground_stand_dict(p_scaf_lip, PI * 0.5, DECK_Y)
	var st_scaf_ret := _ground_stand_dict(p_scaf_lip, -PI * 0.5, DECK_Y)
	var st_loc2_plate := _ground_stand_dict(p_loc2_plate, -PI * 0.5, 0.0)
	var st_loc2_radar := _ground_stand_dict(p_loc2_radar, -PI * 0.5, 0.0)
	var st_loc3_plate := _ground_stand_dict(p_loc3_plate, 0.0, 0.0)
	var st_loc3_gun1 := _ground_stand_dict(p_loc3_gun1, 0.0, 0.0)
	var st_loc3_gun2 := _ground_stand_dict(p_loc3_gun2, 0.0, 0.0)

	var patch_stance := Vector2(patch1_local_pt.x, patch1_local_pt.z - 0.86)
	var gun1_stance := Vector2(port_gun_local_pt.x, port_gun_local_pt.z + 1.22)
	var gun2_stance := Vector2(stbd_gun_local_pt.x, stbd_gun_local_pt.z + 1.22)
	var site1_stand := _craft_stand_pose(patch_stance, PI, body_tri)
	var site2_stand_fwd := _craft_stand_pose(Vector2(1.14, -0.94), PI, body_tri)
	var site3_stand_fwd := _craft_stand_pose(Vector2(-0.98, -3.28), PI, body_tri)
	var deck_stance := PATCH3_DECK_STANCE if hull_id == "escort" else Vector2(-0.49, -2.42)
	var site3_deck_stand := _craft_stand_pose(deck_stance, PI * 0.5, body_tri)
	var radar_stand := _craft_stand_pose(Vector2(0.36, 0.40), PI * 0.5, body_tri)
	var radar_back_stand := _craft_stand_pose(Vector2(0.64, 0.40), PI * 0.5, body_tri)
	var gun1_stand := _craft_stand_pose(gun1_stance, 0.0, body_tri)
	var gun2_stand := _craft_stand_pose(gun2_stance, 0.0, body_tri)

	# --- MASTER CHOREOGRAPHY STATE MACHINE (-EXIT_DUR .. 278.0s) ---
	if t < 0.0:
		# Return shift: step out of the airlock, down the anti-slip ramp and around the pad edge to the
		# ladder foot, arriving exactly in the t = 0 pose of the repair narrative.
		var tau := t + EXIT_DUR
		var ramp_x := func(x: float) -> float: return _door_ramp_height(x)
		var w: Dictionary
		if tau < 2.4:
			current_phase = "exit_station_door"
			pose_branch = "inside"
			w = _ground_stand_dict(p_door_inside, -PI * 0.5, _door_ramp_height(p_door_inside.x))
		elif tau < 6.4:
			current_phase = "exit_station_door"
			pose_branch = "ramp"
			w = _walk_feet(p_door_inside, p_door_wait, (tau - 2.4) / 4.0, 0.0, 5, -PI * 0.5, -PI * 0.5, false, ramp_x)
			lf_nrm = w["lf_nrm"]
			rf_nrm = w["rf_nrm"]
		else:
			current_phase = "walk_out_to_ladder"
			var exit_pts: Array[Vector3] = [p_door_wait, Vector3(-9.0, 0.0, -14.2), Vector3(4.6, 0.0, -14.2), Vector3(5.26, 0.0, -11.0), Vector3(5.26, 0.0, -3.0), Vector3(5.36, 0.0, -1.85), Vector3(5.78, 0.0, -1.18), Vector3(6.45, 0.0, -0.98), p_ladder_foot]
			w = _walk_waypoints(exit_pts, (tau - 6.4) / (EXIT_DUR - 6.4), 0.0, 6, -PI * 0.5, -PI * 0.5)
		pelvis_pos = w["pelvis"]
		pelvis_yaw = w["yaw"]
		left_foot_world = w["lf"]
		right_foot_world = w["rf"]
		var sw_e := _arm_swing(w)
		left_hand_world = pelvis_pos - (w["right"] as Vector3) * 0.30 + Vector3.UP * 0.08 + (w["fwd"] as Vector3) * sw_e
		right_hand_world = pelvis_pos + (w["right"] as Vector3) * 0.30 + Vector3.UP * 0.08 - (w["fwd"] as Vector3) * sw_e
		lh_dir = ((w["fwd"] as Vector3) * 0.35 + Vector3.DOWN).normalized()
		rh_dir = lh_dir

	elif t < 2.4:
		current_phase = "walk_to_loc1"
		var w := _walk_feet(p_ladder_foot, p_loc1, t / 2.4, 0.0, 4, -PI * 0.5, -PI * 0.5, true)
		pelvis_pos = w["pelvis"]
		pelvis_yaw = w["yaw"]
		left_foot_world = w["lf"]
		right_foot_world = w["rf"]
		var sw := _arm_swing(w)
		left_hand_world = pelvis_pos + (w["right"] as Vector3) * -0.31 + Vector3.UP * 0.08 + (w["fwd"] as Vector3) * (0.12 + sw)
		right_hand_world = pelvis_pos + (w["right"] as Vector3) * 0.31 + Vector3.UP * 0.08 + (w["fwd"] as Vector3) * (0.12 - sw)
		lh_dir = ((w["fwd"] as Vector3) * 0.35 + Vector3.DOWN).normalized()
		rh_dir = lh_dir

	elif t < 6.0:
		current_phase = "stretch_grab_patch1"
		var u := (t - 2.4) / 3.6
		var ext_bell := sin(PI * smoothstep(0.06, 0.92, u))
		leg_extension = 0.35 * ext_bell
		spine_extension = 0.39 * ext_bell
		arm_extension = 0.34 * ext_bell
		pelvis_yaw = -PI * 0.5
		left_foot_world = p_loc1 + Vector3(0.0, 0.0, -FOOT_HALF_WIDTH)
		right_foot_world = p_loc1 + Vector3(0.0, 0.0, FOOT_HALF_WIDTH)
		pelvis_pos = p_loc1 + Vector3(0.0, 0.86 + leg_extension, 0.0)
		var high_shelf := loc1_pos + Vector3(-0.28, 2.68, 0.0)
		var carry_front := pelvis_pos + Vector3(0.46, 0.30, 0.0)
		var reach_p := carry_front.lerp(high_shelf, ext_bell)
		left_hand_world = reach_p + Vector3(0.0, 0.0, -0.26)
		right_hand_world = reach_p + Vector3(0.0, 0.0, 0.26)
		lh_dir = Vector3(0.82, 0.55 * ext_bell, 0.0).normalized()
		rh_dir = lh_dir
		head_angles = Vector3(0.48 * ext_bell, 0.0, 0.0)
		if t >= 4.2:
			active_carry_node = carried_white_patch
			carry_in_hands = true
			seat_xf = rack_white_patch.transform
			seat_w = 1.0 - smoothstep(4.2, 4.2 + 0.5, t)

	elif t < 8.2:
		current_phase = "carry_patch1_to_ladder"
		var u := (t - 6.0) / 2.2
		var w := _walk_feet(p_loc1, p_ladder_foot, u, 0.0, 4, -PI * 0.5, 0.0, true)
		pelvis_pos = w["pelvis"]
		pelvis_yaw = w["yaw"]
		left_foot_world = w["lf"]
		right_foot_world = w["rf"]
		var hold_c := pelvis_pos + (w["fwd"] as Vector3) * 0.44 + Vector3.UP * 0.26
		left_hand_world = hold_c - (w["right"] as Vector3) * 0.25
		right_hand_world = hold_c + (w["right"] as Vector3) * 0.25
		lh_dir = w["fwd"]
		rh_dir = w["fwd"]
		active_carry_node = carried_white_patch
		carry_in_hands = u < 0.82

	elif t < 12.2:
		current_phase = "climb_up_scaffold"
		active_carry_node = carried_white_patch
		var lp := _ladder_pose((t - 8.2) / 4.0)
		pelvis_pos = lp["pelvis"]
		pelvis_yaw = lp["yaw"]
		left_foot_world = lp["lf"]
		right_foot_world = lp["rf"]
		left_hand_world = lp["lh"]
		right_hand_world = lp["rh"]
		lh_dir = Vector3(0.0, 0.22, -0.97).normalized()
		rh_dir = lh_dir
		head_angles = Vector3(0.28, 0.0, 0.0)

	elif t < 14.2:
		current_phase = "walk_scaffold_to_ship"
		active_carry_node = carried_white_patch
		var u := (t - 12.2) / 2.0
		var w := _walk_feet(p_scaf_top, p_scaf_lip, u, DECK_Y, 4, 0.0, PI * 0.5, true)
		pelvis_pos = w["pelvis"]
		pelvis_yaw = w["yaw"]
		left_foot_world = w["lf"]
		right_foot_world = w["rf"]
		left_hand_world = pelvis_pos - (w["right"] as Vector3) * 0.28 + Vector3.UP * 0.14 + (w["fwd"] as Vector3) * 0.18
		right_hand_world = pelvis_pos + (w["right"] as Vector3) * 0.28 + Vector3.UP * 0.14 + (w["fwd"] as Vector3) * 0.18
		lh_dir = ((w["fwd"] as Vector3) * 0.5 + Vector3.DOWN * 0.86).normalized()
		rh_dir = lh_dir

	elif t < 20.6:
		current_phase = "jetpack_board_ship_1"
		active_carry_node = carried_white_patch
		var u := (t - 14.2) / 6.4
		var jp := _jetpack_between_stands(st_scaf_lip, site1_stand, u, 5.95)
		pelvis_pos = jp["pelvis"]
		pelvis_yaw = jp["yaw"]
		torso_pitch = jp["pitch"]
		left_foot_world = jp["lf"]
		right_foot_world = jp["rf"]
		lf_nrm = jp["lf_nrm"]
		rf_nrm = jp["rf_nrm"]
		jetpack_active = jp["jetpack_on"]
		suction_climbing = u >= 0.92
		left_hand_world = pelvis_pos - (jp["right"] as Vector3) * 0.36 + Vector3.UP * 0.10 + (jp["fwd"] as Vector3) * 0.12
		right_hand_world = pelvis_pos + (jp["right"] as Vector3) * 0.36 + Vector3.UP * 0.10 + (jp["fwd"] as Vector3) * 0.12
		lh_dir = (-(jp["right"] as Vector3) * 0.35 + Vector3.DOWN * 0.93).normalized()
		rh_dir = ((jp["right"] as Vector3) * 0.35 + Vector3.DOWN * 0.93).normalized()

	elif t < 23.0:
		current_phase = "place_white_patch"
		suction_climbing = true
		var u := (t - 20.6) / 2.4
		var crouch := sin(u * PI) * 0.08
		var st := _craft_stand_pose(patch_stance, PI, body_tri, crouch)
		pelvis_pos = st["pelvis"]
		pelvis_yaw = st["yaw"]
		left_foot_world = st["lf"]
		right_foot_world = st["rf"]
		lf_nrm = st["lf_nrm"]
		rf_nrm = st["rf_nrm"]
		torso_pitch = 0.34 * sin(u * PI)
		arm_extension = 0.24 * sin(u * PI)
		var chest_p := pelvis_pos + (st["fwd"] as Vector3) * 0.40 + Vector3.UP * 0.22
		var seat_p := craft.transform * (patch1_local_pt + patch1_local_nrm * 0.06)
		var hc := chest_p.lerp(seat_p, smoothstep(0.0, 0.55, u)) if u < 0.65 else seat_p.lerp(chest_p, smoothstep(0.65, 1.0, u))
		left_hand_world = hc - (st["right"] as Vector3) * 0.24
		right_hand_world = hc + (st["right"] as Vector3) * 0.24
		lh_dir = ((st["fwd"] as Vector3) * 0.55 + Vector3.DOWN * 0.83).normalized()
		rh_dir = lh_dir
		head_angles = Vector3(-0.32, 0.0, 0.0)
		if not patch1_installed:
			active_carry_node = carried_white_patch
			carry_in_hands = true
			seat_w = smoothstep(0.30, 0.50, u)
			seat_xf = craft.transform * installed_patch.transform

	elif t < 27.0:
		current_phase = "wrench_white_patch"
		suction_climbing = true
		var u := (t - 23.0) / 4.0
		var st := _craft_stand_pose(patch_stance, PI, body_tri, 0.08 * sin(u * PI))
		pelvis_pos = st["pelvis"]
		pelvis_yaw = st["yaw"]
		left_foot_world = st["lf"]
		right_foot_world = st["rf"]
		lf_nrm = st["lf_nrm"]
		rf_nrm = st["rf_nrm"]
		torso_pitch = 0.36
		arm_extension = 0.30 * sin(clampf(u * 1.1, 0.0, 1.0) * PI)
		wrench_in_hand = u >= 0.12 and u <= 0.88
		var belt_l := pelvis_pos - (st["right"] as Vector3) * 0.24 + Vector3.UP * 0.12
		# Four bolts in turn: each slot lifts the wrench in a short arc from the previous bolt, seats it,
		# then ratchets (no teleporting between bolts).
		var slot_f := clampf((u - 0.18) / 0.64, 0.0, 0.999) * 4.0
		var b_idx := mini(3, int(floorf(slot_f)))
		var in_slot := slot_f - float(b_idx)
		var b_offs: Array[Vector3] = [Vector3(-0.28, 0.08, -0.36), Vector3(0.28, 0.08, -0.36), Vector3(0.28, 0.08, 0.36), Vector3(-0.28, 0.08, 0.36)]
		var hop := smoothstep(0.0, 0.28, in_slot) if b_idx > 0 else 1.0
		var bolt_local := b_offs[maxi(0, b_idx - 1)].lerp(b_offs[b_idx], hop)
		var bolt_w := craft.transform * (patch1_local_pt + bolt_local)
		var grip_w := bolt_w - (st["fwd"] as Vector3) * 0.24 + Vector3.UP * (0.08 + sin(hop * PI) * 0.12)
		if u < 0.18:
			left_hand_world = belt_l.lerp(grip_w, smoothstep(0.10, 0.18, u))
		elif u <= 0.82:
			left_hand_world = grip_w
			wrench_spin = sin((u - 0.18) * 42.0) * 0.58 * (1.0 - sin(hop * PI))
		else:
			left_hand_world = grip_w.lerp(belt_l, smoothstep(0.82, 0.92, u))
		lh_dir = (bolt_w - left_hand_world).normalized() if (u >= 0.18 and u <= 0.82) else ((st["fwd"] as Vector3) * 0.6 + Vector3.DOWN * 0.8).normalized()
		right_hand_world = pelvis_pos + (st["right"] as Vector3) * 0.32 + Vector3.UP * 0.22
		rh_dir = Vector3.DOWN
		head_angles = Vector3(-0.34, 0.10 * sin(u * TAU * 2.0), 0.0)

	elif t < 38.8:
		current_phase = "weld_white_patch_perimeter"
		suction_climbing = true
		var u := (t - 27.0) / 11.8
		var st := _craft_stand_pose(patch_stance, PI, body_tri, 0.07 * sin(u * PI))
		pelvis_pos = st["pelvis"]
		pelvis_yaw = st["yaw"]
		left_foot_world = st["lf"]
		right_foot_world = st["rf"]
		lf_nrm = st["lf_nrm"]
		rf_nrm = st["rf_nrm"]
		torso_pitch = 0.34 * sin(clampf(u * 1.1, 0.0, 1.0) * PI)
		arm_extension = 0.38
		welder_in_hand = u >= 0.06 and u <= 0.94
		welding_active = seam1_active
		var tip_slip := craft.transform * (w1_info["tip"] as Vector3)
		var belt_r := pelvis_pos + (st["right"] as Vector3) * 0.24 + Vector3.UP * 0.12
		var torch_dir := (tip_slip - (pelvis_pos + Vector3.UP * 0.38)).normalized()
		var hand_target := tip_slip - torch_dir * 0.285
		if u < 0.09:
			right_hand_world = belt_r.lerp(hand_target, smoothstep(0.05, 0.09, u))
		elif u <= 0.91:
			right_hand_world = hand_target
			spark_pos = tip_slip
		else:
			right_hand_world = hand_target.lerp(belt_r, smoothstep(0.91, 0.96, u))
		rh_dir = torch_dir if welding_active else ((st["fwd"] as Vector3) * 0.6 + Vector3.DOWN * 0.8).normalized()
		left_hand_world = pelvis_pos - (st["right"] as Vector3) * 0.32 + Vector3.UP * 0.22
		lh_dir = Vector3.DOWN
		head_angles = Vector3(-0.34, clampf((tip_slip.x - pelvis_pos.x) * 0.35, -0.35, 0.35), 0.0)

	elif t < 45.0:
		current_phase = "jetpack_to_scaffold_return"
		var u := (t - 38.8) / 6.2
		var jp := _jetpack_between_stands(site1_stand, st_scaf_ret, u, 5.95)
		pelvis_pos = jp["pelvis"]
		pelvis_yaw = jp["yaw"]
		torso_pitch = jp["pitch"]
		left_foot_world = jp["lf"]
		right_foot_world = jp["rf"]
		lf_nrm = jp["lf_nrm"]
		rf_nrm = jp["rf_nrm"]
		jetpack_active = jp["jetpack_on"]
		left_hand_world = pelvis_pos - (jp["right"] as Vector3) * 0.36 + Vector3.UP * 0.10
		right_hand_world = pelvis_pos + (jp["right"] as Vector3) * 0.36 + Vector3.UP * 0.10

	elif t < 49.6:
		var u := (t - 45.0) / 4.6
		if u < 0.40:
			current_phase = "walk_scaffold_to_ladder"
			var w := _walk_feet(p_scaf_lip, p_scaf_top, u / 0.40, DECK_Y, 3, -PI * 0.5, 0.0, true)
			pelvis_pos = w["pelvis"]
			pelvis_yaw = w["yaw"]
			left_foot_world = w["lf"]
			right_foot_world = w["rf"]
			left_hand_world = pelvis_pos - (w["right"] as Vector3) * 0.30 + Vector3.UP * 0.10
			right_hand_world = pelvis_pos + (w["right"] as Vector3) * 0.30 + Vector3.UP * 0.10
		else:
			current_phase = "climb_down_scaffold"
			var lp := _ladder_pose(1.0 - (u - 0.40) / 0.60)
			pelvis_pos = lp["pelvis"]
			pelvis_yaw = lp["yaw"]
			left_foot_world = lp["lf"]
			right_foot_world = lp["rf"]
			left_hand_world = lp["lh"]
			right_hand_world = lp["rh"]
			lh_dir = Vector3(0.0, 0.22, -0.97).normalized()
			rh_dir = lh_dir

	elif t < 56.6:
		current_phase = "walk_to_loc2"
		var u := (t - 49.6) / 7.0
		if u < 0.81:
			var w := _walk_waypoints([p_ladder_foot, Vector3(5.26, 0.0, -1.05), p_loc2_plate], u / 0.81, 0.0, 6, 0.0, -PI * 0.5)
			pelvis_pos = w["pelvis"]
			pelvis_yaw = w["yaw"]
			left_foot_world = w["lf"]
			right_foot_world = w["rf"]
			var sw := _arm_swing(w)
			left_hand_world = pelvis_pos - (w["right"] as Vector3) * 0.30 + Vector3.UP * 0.08 + (w["fwd"] as Vector3) * sw
			right_hand_world = pelvis_pos + (w["right"] as Vector3) * 0.30 + Vector3.UP * 0.08 - (w["fwd"] as Vector3) * sw
		else:
			current_phase = "pickup_hull_patch2"
			var gu := (u - 0.81) / 0.19
			pelvis_yaw = -PI * 0.5
			left_foot_world = p_loc2_plate + Vector3(0.0, 0.0, -FOOT_HALF_WIDTH)
			right_foot_world = p_loc2_plate + Vector3(0.0, 0.0, FOOT_HALF_WIDTH)
			pelvis_pos = p_loc2_plate + Vector3(0.0, 0.86 - 0.07 * sin(gu * PI), 0.0)
			torso_pitch = 0.26 * sin(gu * PI)
			var easel_pt := loc2_pos + Vector3(-0.90, 1.00, -0.44)
			var chest_pt := pelvis_pos + Vector3(0.42, 0.24, 0.0)
			var hc := chest_pt.lerp(easel_pt, sin(gu * PI))
			left_hand_world = hc + Vector3(0.0, 0.0, -0.28)
			right_hand_world = hc + Vector3(0.0, 0.0, 0.28)
			lh_dir = Vector3.RIGHT
			rh_dir = Vector3.RIGHT
			if t >= LOC2_GRAB_T:
				active_carry_node = carried_hull_patch2
				carry_in_hands = true
				seat_xf = rack_hull_patch2.transform
				seat_w = 1.0 - smoothstep(LOC2_GRAB_T, LOC2_GRAB_T + 0.5, t)

	elif t < 63.4:
		current_phase = "jetpack_to_flight_deck"
		active_carry_node = carried_hull_patch2
		var u := (t - 56.6) / 6.8
		var jp := _jetpack_between_stands(st_loc2_plate, site2_stand_fwd, u, 6.15)
		pelvis_pos = jp["pelvis"]
		pelvis_yaw = jp["yaw"]
		torso_pitch = jp["pitch"]
		left_foot_world = jp["lf"]
		right_foot_world = jp["rf"]
		lf_nrm = jp["lf_nrm"]
		rf_nrm = jp["rf_nrm"]
		jetpack_active = jp["jetpack_on"]
		# Bulky parts ride in the outstretched hands (head/chest clearance solved before the arm IK).
		carry_in_hands = true
		var hold := pelvis_pos + (jp["fwd"] as Vector3) * 0.58 + Vector3.UP * 0.30
		left_hand_world = hold - (jp["right"] as Vector3) * 0.27
		right_hand_world = hold + (jp["right"] as Vector3) * 0.27
		lh_dir = jp["fwd"]
		rh_dir = jp["fwd"]

	elif t < 68.8:
		current_phase = "place_and_wrench_patch2"
		suction_climbing = true
		var u := (t - 63.4) / 5.4
		var st := _craft_stand_pose(Vector2(1.14, -0.94), PI, body_tri, 0.10 * sin(u * PI))
		pelvis_pos = st["pelvis"]
		pelvis_yaw = st["yaw"]
		left_foot_world = st["lf"]
		right_foot_world = st["rf"]
		lf_nrm = st["lf_nrm"]
		rf_nrm = st["rf_nrm"]
		torso_pitch = 0.34 + 0.12 * sin(clampf(u / 0.30, 0.0, 1.0) * PI)
		arm_extension = 0.28
		if not patch2_placed:
			# Both hands lower the plate by its near edge and press it flush onto the deck seat.
			active_carry_node = carried_hull_patch2
			carry_in_hands = true
			var c2: Vector3 = patch2_kit["centroid"]
			var n2: Vector3 = patch2_kit["normal"]
			seat_xf = craft.transform * Transform3D(Basis.IDENTITY, c2 + n2 * (patch2_kit["thickness"] as float))
			seat_w = smoothstep(0.08, 0.26, u)
			var edge_w := craft.transform * Vector3(c2.x, c2.y + 0.05, c2.z - 0.78)
			if hull_id != "escort":
				edge_w = craft.transform * (_sample_local_surface(body_tri, 1.14, -0.28)[0] + Vector3.UP * 0.28)
			var chest_p := pelvis_pos + (st["fwd"] as Vector3) * 0.42 + Vector3.UP * 0.22
			var hc := chest_p.lerp(edge_w, smoothstep(0.0, 0.24, u))
			left_hand_world = hc - (st["right"] as Vector3) * 0.28
			right_hand_world = hc + (st["right"] as Vector3) * 0.28
			lh_dir = ((st["fwd"] as Vector3) * 0.5 + Vector3.DOWN * 0.86).normalized()
			rh_dir = lh_dir
			head_angles = Vector3(-0.38, 0.0, 0.0)
		else:
			wrench_in_hand = u >= 0.30 and u <= 0.88
			var target_w := craft.transform * Vector3(1.14, 1.06, -0.28)
			if hull_id != "escort":
				target_w = craft.transform * (_sample_local_surface(body_tri, 1.14, -0.28)[0] + Vector3.UP * 0.18)
			var grip_w := target_w - (st["fwd"] as Vector3) * 0.24 + Vector3.UP * 0.08
			var belt2 := pelvis_pos - (st["right"] as Vector3) * 0.24 + Vector3.UP * 0.12
			left_hand_world = grip_w.lerp(belt2, smoothstep(0.88, 0.97, u))
			wrench_spin = sin(u * 36.0) * 0.55 if wrench_in_hand else 0.0
			lh_dir = (target_w - left_hand_world).normalized()
			right_hand_world = pelvis_pos + (st["right"] as Vector3) * 0.32 + Vector3.UP * 0.22
			rh_dir = Vector3.DOWN
			head_angles = Vector3(-0.34, 0.0, 0.0)

	elif t < 87.8:
		current_phase = "weld_hull_patch2_perimeter" if t < 84.8 else "morph_hull_patch2"
		suction_climbing = true
		var walk_loop: Array[Vector2] = [
			Vector2(1.14, -0.94), Vector2(1.88, 0.52), Vector2(1.14, 1.96), Vector2(0.66, 0.52), Vector2(1.14, -0.94)
		]
		var loop_u := clampf((t - 68.8) / 15.6, 0.0, 1.0)
		pose_branch = "loop" if t < 84.4 else "stand"
		var st := _craft_walk_loop(walk_loop, loop_u, body_tri, 12, Vector2(1.14, 0.52)) if t < 84.4 else _craft_stand_pose(Vector2(1.14, -0.94), PI, body_tri)
		pelvis_pos = st["pelvis"]
		pelvis_yaw = st["yaw"]
		left_foot_world = st["lf"]
		right_foot_world = st["rf"]
		lf_nrm = st["lf_nrm"]
		rf_nrm = st["rf_nrm"]

		welder_in_hand = t >= 69.2 and t <= 84.4
		welding_active = seam2_active
		if welder_in_hand:
			torso_pitch = 0.32
			arm_extension = 0.44
			var tip_slip := craft.transform * (w2_info["tip"] as Vector3)
			var torch_dir := (tip_slip - (pelvis_pos + Vector3.UP * 0.38)).normalized()
			right_hand_world = tip_slip - torch_dir * 0.285
			rh_dir = torch_dir
			if welding_active:
				spark_pos = tip_slip
			left_hand_world = pelvis_pos - (st["right"] as Vector3) * 0.32 + Vector3.UP * 0.24
			lh_dir = Vector3.DOWN
			head_angles = Vector3(-0.32, 0.0, 0.0)
		else:
			left_hand_world = pelvis_pos - (st["right"] as Vector3) * 0.30 + Vector3.UP * 0.08 + (st["fwd"] as Vector3) * 0.14
			right_hand_world = pelvis_pos + (st["right"] as Vector3) * 0.30 + Vector3.UP * 0.08 + (st["fwd"] as Vector3) * 0.14
			head_angles = Vector3(-0.24, 0.0, 0.0)

	elif t < 95.0:
		current_phase = "jetpack_to_loc3_patch3"
		var u := (t - 87.8) / 7.2
		var jp := _jetpack_between_stands(site2_stand_fwd, st_loc3_plate, u, 6.25)
		pelvis_pos = jp["pelvis"]
		pelvis_yaw = jp["yaw"]
		torso_pitch = jp["pitch"]
		left_foot_world = jp["lf"]
		right_foot_world = jp["rf"]
		lf_nrm = jp["lf_nrm"]
		rf_nrm = jp["rf_nrm"]
		jetpack_active = jp["jetpack_on"]
		left_hand_world = pelvis_pos - (jp["right"] as Vector3) * 0.36 + Vector3.UP * 0.10
		right_hand_world = pelvis_pos + (jp["right"] as Vector3) * 0.36 + Vector3.UP * 0.10

	elif t < 98.2:
		current_phase = "pickup_hull_patch3"
		var u := (t - 95.0) / 3.2
		pelvis_yaw = 0.0
		left_foot_world = p_loc3_plate + Vector3(-FOOT_HALF_WIDTH, 0.0, 0.0)
		right_foot_world = p_loc3_plate + Vector3(FOOT_HALF_WIDTH, 0.0, 0.0)
		pelvis_pos = p_loc3_plate + Vector3(0.0, 0.86 - 0.07 * sin(u * PI), 0.0)
		torso_pitch = 0.26 * sin(u * PI)
		var rack3_pt := loc3_pos + Vector3(0.76, 0.84, -0.02)
		var chest_pt := pelvis_pos + Vector3(0.0, 0.24, -0.42)
		var hc := chest_pt.lerp(rack3_pt, sin(u * PI))
		left_hand_world = hc + Vector3(-0.26, 0.0, 0.0)
		right_hand_world = hc + Vector3(0.26, 0.0, 0.0)
		lh_dir = Vector3.FORWARD
		rh_dir = Vector3.FORWARD
		if t >= 96.4:
			active_carry_node = carried_hull_patch3
			carry_in_hands = true
			seat_xf = rack_hull_patch3.transform
			seat_w = 1.0 - smoothstep(96.4, 96.4 + 0.5, t)

	elif t < 105.0:
		current_phase = "jetpack_to_cabin_brow"
		active_carry_node = carried_hull_patch3
		var u := (t - 98.2) / 6.8
		var jp := _jetpack_between_stands(st_loc3_plate, site3_stand_fwd, u, 6.15)
		pelvis_pos = jp["pelvis"]
		pelvis_yaw = jp["yaw"]
		torso_pitch = jp["pitch"]
		left_foot_world = jp["lf"]
		right_foot_world = jp["rf"]
		lf_nrm = jp["lf_nrm"]
		rf_nrm = jp["rf_nrm"]
		jetpack_active = jp["jetpack_on"]
		# Bulky parts ride in the outstretched hands (head/chest clearance solved before the arm IK).
		carry_in_hands = true
		var hold := pelvis_pos + (jp["fwd"] as Vector3) * 0.58 + Vector3.UP * 0.30
		left_hand_world = hold - (jp["right"] as Vector3) * 0.27
		right_hand_world = hold + (jp["right"] as Vector3) * 0.27
		lh_dir = jp["fwd"]
		rh_dir = jp["fwd"]

	elif t < 111.4:
		current_phase = "place_and_wrench_patch3"
		suction_climbing = true
		var u := (t - 105.0) / 6.4
		var st := _craft_stand_pose(Vector2(-0.98, -3.28), PI, body_tri, 0.07 * sin(u * PI))
		pelvis_pos = st["pelvis"]
		pelvis_yaw = st["yaw"]
		left_foot_world = st["lf"]
		right_foot_world = st["rf"]
		lf_nrm = st["lf_nrm"]
		rf_nrm = st["rf_nrm"]
		torso_pitch = 0.32 + 0.10 * sin(clampf(u / 0.32, 0.0, 1.0) * PI)
		arm_extension = 0.32
		if not patch3_placed:
			active_carry_node = carried_hull_patch3
			carry_in_hands = true
			var c3: Vector3 = patch3_kit["centroid"]
			var n3: Vector3 = patch3_kit["normal"]
			seat_xf = craft.transform * Transform3D(Basis.IDENTITY, c3 + n3 * (patch3_kit["thickness"] as float))
			seat_w = smoothstep(0.10, 0.28, u)
			var e3 := _sample_local_surface(body_tri, c3.x, c3.z - 0.62)
			var edge_w := craft.transform * ((e3[0] as Vector3) + (e3[1] as Vector3) * 0.05)
			var chest_p := pelvis_pos + (st["fwd"] as Vector3) * 0.42 + Vector3.UP * 0.22
			var hc := chest_p.lerp(edge_w, smoothstep(0.0, 0.26, u))
			left_hand_world = hc - (st["right"] as Vector3) * 0.26
			right_hand_world = hc + (st["right"] as Vector3) * 0.26
			lh_dir = ((st["fwd"] as Vector3) * 0.6 + Vector3.DOWN * 0.8).normalized()
			rh_dir = lh_dir
		else:
			wrench_in_hand = u >= 0.32 and u <= 0.90
			var target_w := craft.transform * Vector3(-1.00, 1.46, -2.56)
			var belt3 := pelvis_pos - (st["right"] as Vector3) * 0.24 + Vector3.UP * 0.12
			left_hand_world = (target_w - (st["fwd"] as Vector3) * 0.24 + Vector3.UP * 0.12).lerp(belt3, smoothstep(0.90, 0.98, u))
			wrench_spin = sin(u * 38.0) * 0.55 if wrench_in_hand else 0.0
			lh_dir = (target_w - left_hand_world).normalized()
			right_hand_world = pelvis_pos + (st["right"] as Vector3) * 0.32 + Vector3.UP * 0.26
			rh_dir = Vector3.DOWN
		head_angles = Vector3(-0.30, 0.0, 0.0)

	elif t < 130.4:
		current_phase = "weld_hull_patch3_perimeter" if t < 127.4 else "morph_hull_patch3"
		suction_climbing = true
		# Step down off the cabin brow onto the flight deck beside the patch, then side-shuffle along the
		# deck so the torch always stays within comfortable reach of the arc front.
		var st: Dictionary
		if t < PATCH3_WELD_T0:
			pose_branch = "to_deck"
			var mu := (t - 111.4) / (PATCH3_WELD_T0 - 111.4)
			st = _craft_path_shuffle([Vector2(-0.98, -3.28), Vector2(-0.40, -3.28), deck_stance], mu, body_tri, PI, PI * 0.5)
		elif t < 126.8:
			pose_branch = "weld"
			var fu := (t - PATCH3_WELD_T0) / (126.8 - PATCH3_WELD_T0)
			var follow := func(v: float) -> Vector3:
				var tv := lerpf(PATCH3_WELD_T0, 126.8, v)
				var tip3: Vector3 = RepairKit.seam_tip(weld_seam_3, _timeline(tv)["seam3_prog"])["tip"]
				return Vector3(deck_stance.x, 0.0, clampf(tip3.z, deck_stance.y, deck_stance.y + 0.80))
			var face := func(_v: float) -> float: return PI * 0.5
			st = _gait(follow, face, _hull_ground(body_tri), fu, 17, true, 0.07, 0.85, craft.basis)
		else:
			pose_branch = "watch"
			st = _craft_stand_pose(deck_stance, PI * 0.5, body_tri)
		pelvis_pos = st["pelvis"]
		pelvis_yaw = st["yaw"]
		left_foot_world = st["lf"]
		right_foot_world = st["rf"]
		lf_nrm = st["lf_nrm"]
		rf_nrm = st["rf_nrm"]

		welder_in_hand = t >= PATCH3_WELD_T0 + 0.1 and t <= 126.8
		welding_active = seam3_active
		if welder_in_hand:
			torso_pitch = 0.30
			arm_extension = 0.40
			var tip_slip := craft.transform * (w3_info["tip"] as Vector3)
			var torch_dir := (tip_slip - (pelvis_pos + Vector3.UP * 0.48)).normalized()
			right_hand_world = tip_slip - torch_dir * 0.285
			rh_dir = torch_dir
			if welding_active:
				spark_pos = tip_slip
			left_hand_world = pelvis_pos - (st["right"] as Vector3) * 0.34 + Vector3.UP * 0.28
			lh_dir = Vector3.DOWN
			head_angles = Vector3(-0.30, 0.0, 0.0)
		else:
			left_hand_world = pelvis_pos - (st["right"] as Vector3) * 0.32 + Vector3.UP * 0.18
			right_hand_world = pelvis_pos + (st["right"] as Vector3) * 0.32 + Vector3.UP * 0.18
			head_angles = Vector3(-0.22, 0.0, 0.0)

	elif t < 137.4:
		current_phase = "jetpack_to_loc2_radar"
		var u := (t - 130.4) / 7.0
		var jp := _jetpack_between_stands(site3_deck_stand, st_loc2_radar, u, 6.25)
		pelvis_pos = jp["pelvis"]
		pelvis_yaw = jp["yaw"]
		torso_pitch = jp["pitch"]
		left_foot_world = jp["lf"]
		right_foot_world = jp["rf"]
		lf_nrm = jp["lf_nrm"]
		rf_nrm = jp["rf_nrm"]
		jetpack_active = jp["jetpack_on"]
		left_hand_world = pelvis_pos - (jp["right"] as Vector3) * 0.36 + Vector3.UP * 0.10
		right_hand_world = pelvis_pos + (jp["right"] as Vector3) * 0.36 + Vector3.UP * 0.10

	elif t < 140.4:
		current_phase = "pickup_marine_radar"
		var u := (t - 137.4) / 3.0
		pelvis_yaw = -PI * 0.5
		left_foot_world = p_loc2_radar + Vector3(0.0, 0.0, -FOOT_HALF_WIDTH)
		right_foot_world = p_loc2_radar + Vector3(0.0, 0.0, FOOT_HALF_WIDTH)
		pelvis_pos = p_loc2_radar + Vector3(0.0, 0.86, 0.0)
		arm_extension = 0.26 * sin(u * PI)
		var rad_ped := loc2_pos + Vector3(-0.08, 1.24, 0.44)
		var chest_pt := pelvis_pos + Vector3(0.42, 0.28, 0.0)
		var hc := chest_pt.lerp(rad_ped, sin(u * PI))
		left_hand_world = hc + Vector3(0.0, 0.0, -0.26)
		right_hand_world = hc + Vector3(0.0, 0.0, 0.26)
		lh_dir = Vector3.RIGHT
		rh_dir = Vector3.RIGHT
		if t >= 138.8:
			active_carry_node = carried_radar
			carry_in_hands = true
			seat_xf = rack_marine_radar.transform
			seat_w = 1.0 - smoothstep(138.8, 138.8 + 0.5, t)

	elif t < 147.4:
		current_phase = "jetpack_to_cabin_radar"
		active_carry_node = carried_radar
		var u := (t - 140.4) / 7.0
		var jp := _jetpack_between_stands(st_loc2_radar, radar_stand, u, 6.45)
		pelvis_pos = jp["pelvis"]
		pelvis_yaw = jp["yaw"]
		torso_pitch = jp["pitch"]
		left_foot_world = jp["lf"]
		right_foot_world = jp["rf"]
		lf_nrm = jp["lf_nrm"]
		rf_nrm = jp["rf_nrm"]
		jetpack_active = jp["jetpack_on"]
		# Bulky parts ride in the outstretched hands (head/chest clearance solved before the arm IK).
		carry_in_hands = true
		var hold := pelvis_pos + (jp["fwd"] as Vector3) * 0.58 + Vector3.UP * 0.30
		left_hand_world = hold - (jp["right"] as Vector3) * 0.27
		right_hand_world = hold + (jp["right"] as Vector3) * 0.27
		lh_dir = jp["fwd"]
		rh_dir = jp["fwd"]

	elif t < 155.4:
		current_phase = "mount_cabin_marine_radar"
		suction_climbing = true
		var u := (t - 147.4) / 8.0
		var step_back := smoothstep(0.76, 0.96, u)
		var st: Dictionary
		if u <= 0.76:
			st = _craft_stand_pose(Vector2(0.36, 0.40), PI * 0.5, body_tri)
		elif u < 0.96:
			st = _craft_shuffle(Vector2(0.36, 0.40), Vector2(0.64, 0.40), (u - 0.76) / 0.20, body_tri, PI * 0.5, PI * 0.5)
		else:
			st = _craft_stand_pose(Vector2(0.64, 0.40), PI * 0.5, body_tri)
		var ext_bell := smoothstep(0.0, 0.20, u) * (1.0 - step_back)
		leg_extension = 0.32 * ext_bell if hull_id == "escort" else 0.0
		spine_extension = 0.36 * ext_bell if hull_id == "escort" else 0.0
		arm_extension = 0.46 * ext_bell
		pelvis_pos = (st["pelvis"] as Vector3) + (st["c_nrm"] as Vector3) * leg_extension
		pelvis_yaw = st["yaw"]
		left_foot_world = st["lf"]
		right_foot_world = st["rf"]
		lf_nrm = st["lf_nrm"]
		rf_nrm = st["rf_nrm"]
		torso_pitch = 0.18 * ext_bell

		var roof_slip := craft.transform * (cabin_radar_local_pt + Vector3(0.18, 0.12 if hull_id == "escort" else 0.34, 0.0))
		pose_branch = "carry" if not radar_mounted else ("work" if u < 0.76 else "free")
		if not radar_mounted:
			active_carry_node = carried_radar
			carry_in_hands = true
			seat_w = smoothstep(0.12, 0.25, u)
			seat_xf = craft.transform * mounted_radar_root.transform
			var chest_pt := pelvis_pos + (st["fwd"] as Vector3) * 0.42 + Vector3.UP * 0.45
			var hc := chest_pt.lerp(roof_slip, smoothstep(0.08, 0.26, u))
			left_hand_world = hc - (st["right"] as Vector3) * 0.24
			right_hand_world = hc + (st["right"] as Vector3) * 0.24
			lh_dir = (st["fwd"] as Vector3)
			rh_dir = lh_dir
		elif u < 0.76:
			wrench_in_hand = u >= 0.32 and u <= 0.58
			welder_in_hand = u > 0.58 and u <= 0.75
			welding_active = u >= 0.60 and u <= 0.73
			left_hand_world = roof_slip - (st["fwd"] as Vector3) * 0.22 - (st["right"] as Vector3) * 0.14
			wrench_spin = sin(u * 45.0) * 0.55 if wrench_in_hand else 0.0
			lh_dir = (roof_slip - left_hand_world).normalized()
			var tip_r := craft.transform * (cabin_radar_local_pt + Vector3(0.24, 0.04, 0.0))
			var tdir := (tip_r - (pelvis_pos + Vector3.UP * 0.55)).normalized()
			right_hand_world = (tip_r - tdir * 0.285) if welder_in_hand else (roof_slip + (st["right"] as Vector3) * 0.20)
			rh_dir = tdir if welder_in_hand else (st["fwd"] as Vector3)
			if welding_active:
				spark_pos = tip_r
		else:
			left_hand_world = pelvis_pos - (st["right"] as Vector3) * 0.30 + Vector3.UP * 0.10
			right_hand_world = pelvis_pos + (st["right"] as Vector3) * 0.30 + Vector3.UP * 0.10
		head_angles = Vector3(0.22 * ext_bell, 0.0, 0.0)

	elif t < 162.8:
		current_phase = "jetpack_to_loc3_gun1"
		var u := (t - 155.4) / 7.4
		var jp := _jetpack_between_stands(radar_back_stand, st_loc3_gun1, u, 6.50)
		pelvis_pos = jp["pelvis"]
		pelvis_yaw = jp["yaw"]
		torso_pitch = jp["pitch"]
		left_foot_world = jp["lf"]
		right_foot_world = jp["rf"]
		lf_nrm = jp["lf_nrm"]
		rf_nrm = jp["rf_nrm"]
		jetpack_active = jp["jetpack_on"]
		left_hand_world = pelvis_pos - (jp["right"] as Vector3) * 0.36 + Vector3.UP * 0.10
		right_hand_world = pelvis_pos + (jp["right"] as Vector3) * 0.36 + Vector3.UP * 0.10

	elif t < 165.6:
		current_phase = "pickup_front_gun1"
		var u := (t - 162.8) / 2.8
		pelvis_yaw = 0.0
		left_foot_world = p_loc3_gun1 + Vector3(-FOOT_HALF_WIDTH, 0.0, 0.0)
		right_foot_world = p_loc3_gun1 + Vector3(FOOT_HALF_WIDTH, 0.0, 0.0)
		pelvis_pos = p_loc3_gun1 + Vector3(0.0, 0.86 - 0.07 * sin(u * PI), 0.0)
		torso_pitch = 0.25 * sin(u * PI)
		var yoke1 := loc3_pos + Vector3(-0.68, 0.82, 0.0)
		var chest_pt := pelvis_pos + Vector3(0.0, 0.24, -0.44)
		var hc := chest_pt.lerp(yoke1, sin(u * PI))
		left_hand_world = hc + Vector3(-0.24, 0.0, 0.0)
		right_hand_world = hc + Vector3(0.24, 0.0, 0.0)
		lh_dir = Vector3.FORWARD
		rh_dir = Vector3.FORWARD
		if t >= 164.2:
			active_carry_node = carried_gun
			carry_in_hands = true
			seat_xf = rack_gun1.transform
			seat_w = 1.0 - smoothstep(164.2, 164.2 + 0.5, t)

	elif t < 171.8:
		current_phase = "jetpack_to_port_bow"
		active_carry_node = carried_gun
		var u := (t - 165.6) / 6.2
		var jp := _jetpack_between_stands(st_loc3_gun1, gun1_stand, u, 5.75)
		pelvis_pos = jp["pelvis"]
		pelvis_yaw = jp["yaw"]
		torso_pitch = jp["pitch"]
		left_foot_world = jp["lf"]
		right_foot_world = jp["rf"]
		lf_nrm = jp["lf_nrm"]
		rf_nrm = jp["rf_nrm"]
		jetpack_active = jp["jetpack_on"]
		# Bulky parts ride in the outstretched hands (head/chest clearance solved before the arm IK).
		carry_in_hands = true
		var hold := pelvis_pos + (jp["fwd"] as Vector3) * 0.58 + Vector3.UP * 0.30
		left_hand_world = hold - (jp["right"] as Vector3) * 0.27
		right_hand_world = hold + (jp["right"] as Vector3) * 0.27
		lh_dir = jp["fwd"]
		rh_dir = jp["fwd"]

	elif t < 176.8:
		current_phase = "mount_front_gun1"
		suction_climbing = true
		var u := (t - 171.8) / 5.0
		var st := _craft_stand_pose(gun1_stance, 0.0, body_tri, 0.30 * smoothstep(0.0, 0.22, u) * (1.0 - smoothstep(0.90, 1.0, u)))
		pelvis_pos = st["pelvis"]
		pelvis_yaw = st["yaw"]
		left_foot_world = st["lf"]
		right_foot_world = st["rf"]
		lf_nrm = st["lf_nrm"]
		rf_nrm = st["rf_nrm"]
		torso_pitch = 0.34
		arm_extension = 0.30
		var mount1_w := craft.transform * (port_gun_local_pt + Vector3(0.0, 0.10 if hull_id == "escort" else 0.39, 0.32))
		if not gun1_mounted:
			active_carry_node = carried_gun
			carry_in_hands = true
			seat_w = smoothstep(0.10, 0.28, u)
			seat_xf = craft.transform * mounted_gun_port.transform
			var hc := (pelvis_pos + (st["fwd"] as Vector3) * 0.42 + Vector3.UP * 0.22).lerp(mount1_w, smoothstep(0.0, 0.25, u))
			left_hand_world = hc - (st["right"] as Vector3) * 0.24
			right_hand_world = hc + (st["right"] as Vector3) * 0.24
			lh_dir = st["fwd"]
			rh_dir = st["fwd"]
		else:
			wrench_in_hand = u >= 0.32 and u <= 0.88
			var belt_g := pelvis_pos - (st["right"] as Vector3) * 0.24 + Vector3.UP * 0.12
			left_hand_world = (mount1_w - (st["fwd"] as Vector3) * 0.22 - (st["right"] as Vector3) * 0.16 + Vector3.UP * 0.08).lerp(belt_g, smoothstep(0.88, 0.97, u))
			wrench_spin = sin(u * 42.0) * 0.56 if wrench_in_hand else 0.0
			lh_dir = (mount1_w - left_hand_world).normalized()
			right_hand_world = pelvis_pos + (st["right"] as Vector3) * 0.32 + Vector3.UP * 0.22
			rh_dir = Vector3.DOWN
		head_angles = Vector3(-0.32, 0.0, 0.0)

	elif t < 183.0:
		current_phase = "jetpack_to_loc3_gun2"
		var u := (t - 176.8) / 6.2
		var jp := _jetpack_between_stands(gun1_stand, st_loc3_gun2, u, 5.75)
		pelvis_pos = jp["pelvis"]
		pelvis_yaw = jp["yaw"]
		torso_pitch = jp["pitch"]
		left_foot_world = jp["lf"]
		right_foot_world = jp["rf"]
		lf_nrm = jp["lf_nrm"]
		rf_nrm = jp["rf_nrm"]
		jetpack_active = jp["jetpack_on"]
		left_hand_world = pelvis_pos - (jp["right"] as Vector3) * 0.36 + Vector3.UP * 0.10
		right_hand_world = pelvis_pos + (jp["right"] as Vector3) * 0.36 + Vector3.UP * 0.10

	elif t < 185.8:
		current_phase = "pickup_front_gun2"
		var u := (t - 183.0) / 2.8
		pelvis_yaw = 0.0
		left_foot_world = p_loc3_gun2 + Vector3(-FOOT_HALF_WIDTH, 0.0, 0.0)
		right_foot_world = p_loc3_gun2 + Vector3(FOOT_HALF_WIDTH, 0.0, 0.0)
		pelvis_pos = p_loc3_gun2 + Vector3(0.0, 0.86 - 0.07 * sin(u * PI), 0.0)
		torso_pitch = 0.25 * sin(u * PI)
		var yoke2 := loc3_pos + Vector3(0.08, 0.82, 0.0)
		var chest_pt := pelvis_pos + Vector3(0.0, 0.24, -0.44)
		var hc := chest_pt.lerp(yoke2, sin(u * PI))
		left_hand_world = hc + Vector3(-0.24, 0.0, 0.0)
		right_hand_world = hc + Vector3(0.24, 0.0, 0.0)
		lh_dir = Vector3.FORWARD
		rh_dir = Vector3.FORWARD
		if t >= 184.4:
			active_carry_node = carried_gun
			carry_in_hands = true
			seat_xf = rack_gun2.transform
			seat_w = 1.0 - smoothstep(184.4, 184.4 + 0.5, t)

	elif t < 192.2:
		current_phase = "jetpack_to_stbd_bow"
		active_carry_node = carried_gun
		var u := (t - 185.8) / 6.4
		var jp := _jetpack_between_stands(st_loc3_gun2, gun2_stand, u, 5.85)
		pelvis_pos = jp["pelvis"]
		pelvis_yaw = jp["yaw"]
		torso_pitch = jp["pitch"]
		left_foot_world = jp["lf"]
		right_foot_world = jp["rf"]
		lf_nrm = jp["lf_nrm"]
		rf_nrm = jp["rf_nrm"]
		jetpack_active = jp["jetpack_on"]
		# Bulky parts ride in the outstretched hands (head/chest clearance solved before the arm IK).
		carry_in_hands = true
		var hold := pelvis_pos + (jp["fwd"] as Vector3) * 0.58 + Vector3.UP * 0.30
		left_hand_world = hold - (jp["right"] as Vector3) * 0.27
		right_hand_world = hold + (jp["right"] as Vector3) * 0.27
		lh_dir = jp["fwd"]
		rh_dir = jp["fwd"]

	elif t < 197.2:
		current_phase = "mount_front_gun2"
		suction_climbing = true
		var u := (t - 192.2) / 5.0
		var st := _craft_stand_pose(gun2_stance, 0.0, body_tri, 0.30 * smoothstep(0.0, 0.22, u) * (1.0 - smoothstep(0.90, 1.0, u)))
		pelvis_pos = st["pelvis"]
		pelvis_yaw = st["yaw"]
		left_foot_world = st["lf"]
		right_foot_world = st["rf"]
		lf_nrm = st["lf_nrm"]
		rf_nrm = st["rf_nrm"]
		torso_pitch = 0.34
		arm_extension = 0.30
		var mount2_w := craft.transform * (stbd_gun_local_pt + Vector3(0.0, 0.10 if hull_id == "escort" else 0.39, 0.32))
		if not gun2_mounted:
			active_carry_node = carried_gun
			carry_in_hands = true
			seat_w = smoothstep(0.10, 0.28, u)
			seat_xf = craft.transform * mounted_gun_stbd.transform
			var hc := (pelvis_pos + (st["fwd"] as Vector3) * 0.42 + Vector3.UP * 0.22).lerp(mount2_w, smoothstep(0.0, 0.25, u))
			left_hand_world = hc - (st["right"] as Vector3) * 0.24
			right_hand_world = hc + (st["right"] as Vector3) * 0.24
			lh_dir = st["fwd"]
			rh_dir = st["fwd"]
		else:
			wrench_in_hand = u >= 0.32 and u <= 0.88
			var belt_g := pelvis_pos - (st["right"] as Vector3) * 0.24 + Vector3.UP * 0.12
			left_hand_world = (mount2_w - (st["fwd"] as Vector3) * 0.22 - (st["right"] as Vector3) * 0.16 + Vector3.UP * 0.08).lerp(belt_g, smoothstep(0.88, 0.97, u))
			wrench_spin = sin(u * 42.0) * 0.56 if wrench_in_hand else 0.0
			lh_dir = (mount2_w - left_hand_world).normalized()
			right_hand_world = pelvis_pos + (st["right"] as Vector3) * 0.32 + Vector3.UP * 0.22
			rh_dir = Vector3.DOWN
		head_angles = Vector3(-0.32, 0.0, 0.0)

	elif t < 204.0:
		current_phase = "jetpack_to_gap_pull"
		var u := (t - 197.2) / 6.8
		var st_gap_land := _ground_stand_dict(Vector3(cart_cur_x_at(0.0) + 2.02, 0.0, 0.20), PI * 0.5, 0.0)
		var jp := _jetpack_between_stands(gun2_stand, st_gap_land, u, 6.05)
		pelvis_pos = jp["pelvis"]
		pelvis_yaw = jp["yaw"]
		torso_pitch = jp["pitch"]
		left_foot_world = jp["lf"]
		right_foot_world = jp["rf"]
		lf_nrm = jp["lf_nrm"]
		rf_nrm = jp["rf_nrm"]
		jetpack_active = jp["jetpack_on"]
		left_hand_world = pelvis_pos - (jp["right"] as Vector3) * 0.36 + Vector3.UP * 0.10
		right_hand_world = pelvis_pos + (jp["right"] as Vector3) * 0.36 + Vector3.UP * 0.10

	elif t < 209.0:
		current_phase = "pull_ship_halves_step1"
		var u := (t - 204.0) / 5.0
		var p_start := Vector3(cart_cur_x_at(0.0) + 2.02, 0.0, 0.20)
		var p_end := Vector3(cart_cur_x_at(0.28) + 2.02, 0.0, 0.20)
		var w := _walk_feet(p_start, p_end, smoothstep(0.12, 0.88, u), 0.0, 4, PI * 0.5, PI * 0.5)
		pelvis_pos = (w["pelvis"] as Vector3) - Vector3(0.0, 0.07 * sin(u * PI), 0.0)
		pelvis_yaw = PI * 0.5
		left_foot_world = w["lf"]
		right_foot_world = w["rf"]
		torso_pitch = -0.18 * sin(u * PI)
		arm_extension = 0.52
		spine_extension = 0.14 * sin(u * PI)
		var pull_x1 := (severed.transform * Vector3(-1.56, 0.0, 0.20)).x + 0.03
		left_hand_world = Vector3(pull_x1, 1.48, 0.20 + 0.26)
		right_hand_world = Vector3(pull_x1, 1.48, 0.20 - 0.26)
		lh_dir = Vector3.LEFT
		rh_dir = Vector3.LEFT

	elif t < 215.2:
		current_phase = "pull_ship_halves_step2"
		var u := (t - 209.0) / 6.2
		var p_prev := Vector3(cart_cur_x_at(0.28) + 2.02, 0.0, 0.20)
		var p_fwd_s := Vector3(cart_cur_x_at(0.28) + 2.02, 0.0, -3.30)
		var p_fwd_e := Vector3(cart_cur_x_at(0.52) + 2.00, 0.0, -3.30)
		pose_branch = "walk" if u < 0.30 else "pull"
		if u < 0.30:
			var w0 := _walk_feet(p_prev, p_fwd_s, u / 0.30, 0.0, 4, PI * 0.5, PI * 0.5, true)
			pelvis_pos = w0["pelvis"]
			pelvis_yaw = w0["yaw"]
			left_foot_world = w0["lf"]
			right_foot_world = w0["rf"]
			left_hand_world = pelvis_pos - (w0["right"] as Vector3) * 0.30 + Vector3.UP * 0.12
			right_hand_world = pelvis_pos + (w0["right"] as Vector3) * 0.30 + Vector3.UP * 0.12
		else:
			var pu := (u - 0.30) / 0.70
			var w1 := _walk_feet(p_fwd_s, p_fwd_e, smoothstep(0.06, 0.90, pu), 0.0, 4, PI * 0.5, PI * 0.5)
			pelvis_pos = (w1["pelvis"] as Vector3) - Vector3(0.0, 0.07 * sin(pu * PI), 0.0)
			pelvis_yaw = PI * 0.5
			left_foot_world = w1["lf"]
			right_foot_world = w1["rf"]
			torso_pitch = -0.20 * sin(pu * PI)
			arm_extension = 0.52
			spine_extension = 0.14 * sin(pu * PI)
			var pull_x2 := (severed.transform * Vector3(-1.73, 0.0, -3.30)).x + 0.03
			left_hand_world = Vector3(pull_x2, 1.44, -3.30 + 0.26)
			right_hand_world = Vector3(pull_x2, 1.44, -3.30 - 0.26)
			lh_dir = Vector3.LEFT
			rh_dir = Vector3.LEFT

	elif t < 222.4:
		current_phase = "jetpack_over_hull_to_push"
		# Lift up and over the severed hull section from the cut gap to its outboard (port) flank.
		var u := (t - 215.2) / 7.2
		var st_gap := _ground_stand_dict(Vector3(cart_cur_x_at(0.52) + 2.00, 0.0, -3.30), PI * 0.5, 0.0)
		var st_port := _ground_stand_dict(Vector3(cart_cur_x_at(0.52, true) - 1.84, 0.0, -0.65), -PI * 0.5, 0.0)
		var jp := _jetpack_between_stands(st_gap, st_port, u, 5.6)
		pelvis_pos = jp["pelvis"]
		pelvis_yaw = jp["yaw"]
		torso_pitch = jp["pitch"]
		left_foot_world = jp["lf"]
		right_foot_world = jp["rf"]
		lf_nrm = jp["lf_nrm"]
		rf_nrm = jp["rf_nrm"]
		jetpack_active = jp["jetpack_on"]
		left_hand_world = pelvis_pos - (jp["right"] as Vector3) * 0.36 + Vector3.UP * 0.10
		right_hand_world = pelvis_pos + (jp["right"] as Vector3) * 0.36 + Vector3.UP * 0.10

	elif t < 226.4:
		current_phase = "push_ship_halves_step3"
		var u := (t - 222.4) / 4.0
		var p_s := Vector3(cart_cur_x_at(0.52, true) - 1.84, 0.0, -0.65)
		var p_e := Vector3(cart_cur_x_at(0.78, true) - 1.84, 0.0, -0.65)
		var w := _walk_feet(p_s, p_e, smoothstep(0.12, 0.88, u), 0.0, 4, -PI * 0.5, -PI * 0.5)
		var push_bell3 := sin(clampf(u * 1.05, 0.0, 1.0) * PI)
		leg_extension = 0.26 * push_bell3
		spine_extension = 0.24 * push_bell3
		pelvis_pos = (w["pelvis"] as Vector3) + Vector3(0.0, leg_extension, 0.0)
		pelvis_yaw = -PI * 0.5
		left_foot_world = w["lf"]
		right_foot_world = w["rf"]
		torso_pitch = 0.24 * push_bell3
		arm_extension = 0.84
		var chine3 := _severed_port_chine(-0.65)
		var hand_y3 := lerpf(1.42, chine3.y, smoothstep(0.0, 0.22, u) * (1.0 - smoothstep(0.82, 1.0, u)))
		left_hand_world = Vector3(chine3.x - 0.028, hand_y3, -0.65 - 0.26)
		right_hand_world = Vector3(chine3.x - 0.028, hand_y3, -0.65 + 0.26)
		lh_dir = Vector3.RIGHT
		rh_dir = Vector3.RIGHT

	elif t < 231.6:
		current_phase = "push_ship_halves_step4"
		var u := (t - 226.4) / 5.2
		var p_prev := Vector3(cart_cur_x_at(0.78, true) - 1.84, 0.0, -0.65)
		var p_aft_s := Vector3(cart_cur_x_at(0.78, true) - 1.84, 0.0, 2.25)
		var p_aft_e := Vector3(cart_cur_x_at(1.00, true) - 1.84, 0.0, 2.25)
		pose_branch = "walk" if u < 0.34 else "push"
		if u < 0.34:
			var w0 := _walk_feet(p_prev, p_aft_s, u / 0.34, 0.0, 4, -PI * 0.5, -PI * 0.5, true)
			pelvis_pos = w0["pelvis"]
			pelvis_yaw = w0["yaw"]
			left_foot_world = w0["lf"]
			right_foot_world = w0["rf"]
			left_hand_world = pelvis_pos - (w0["right"] as Vector3) * 0.30 + Vector3.UP * 0.10
			right_hand_world = pelvis_pos + (w0["right"] as Vector3) * 0.30 + Vector3.UP * 0.10
		else:
			var pu := (u - 0.34) / 0.66
			var w1 := _walk_feet(p_aft_s, p_aft_e, smoothstep(0.06, 0.90, pu), 0.0, 4, -PI * 0.5, -PI * 0.5)
			var push_bell4 := sin(pu * PI)
			leg_extension = 0.26 * push_bell4
			spine_extension = 0.24 * push_bell4
			pelvis_pos = (w1["pelvis"] as Vector3) + Vector3(0.0, leg_extension, 0.0)
			pelvis_yaw = -PI * 0.5
			left_foot_world = w1["lf"]
			right_foot_world = w1["rf"]
			torso_pitch = 0.24 * push_bell4
			arm_extension = 0.84
			var chine4 := _severed_port_chine(2.25)
			var hand_y4 := lerpf(1.42, chine4.y, smoothstep(0.0, 0.22, pu) * (1.0 - smoothstep(0.82, 1.0, pu)))
			left_hand_world = Vector3(chine4.x - 0.028, hand_y4, 2.25 - 0.26)
			right_hand_world = Vector3(chine4.x - 0.028, hand_y4, 2.25 + 0.26)
			lh_dir = Vector3.RIGHT
			rh_dir = Vector3.RIGHT

	elif t < 238.0:
		current_phase = "jetpack_to_aft_seam"
		var u := (t - 231.6) / 6.4
		var p_aft_hover := craft.transform * _seam_hover_local(0.0)
		var r_aft := Vector3(cos(-0.38), 0.0, -sin(-0.38))
		var st_port_done := _ground_stand_dict(Vector3(cart_cur_x_at(1.00, true) - 1.84, 0.0, 2.25), -PI * 0.5, 0.0)
		var su := smoothstep(0.0, 1.0, u)
		pelvis_pos = (st_port_done["pelvis"] as Vector3).lerp(p_aft_hover, su) + Vector3(-0.72 * sin(u * PI), sin(u * PI) * 1.75, 0.0)
		pelvis_yaw = lerp_angle(-PI * 0.5, -0.38, smoothstep(0.10, 0.85, u))
		torso_pitch = 0.22 * su + 0.14 * sin(u * PI)
		var air_b := smoothstep(0.02, 0.16, u)
		var tuck := _hover_feet(pelvis_pos, pelvis_yaw)
		var tuck_lf0 := tuck[0]
		var tuck_rf0 := tuck[1]
		left_foot_world = (st_port_done["lf"] as Vector3).lerp(tuck_lf0, air_b)
		right_foot_world = (st_port_done["rf"] as Vector3).lerp(tuck_rf0, air_b)
		lf_nrm = Vector3.UP
		rf_nrm = Vector3.UP
		jetpack_active = u >= 0.04
		var right_cur0 := Vector3(cos(pelvis_yaw), 0.0, -sin(pelvis_yaw))
		left_hand_world = pelvis_pos - right_cur0 * 0.34 + Vector3.UP * 0.14
		right_hand_world = pelvis_pos + right_cur0 * 0.34 + Vector3.UP * 0.14

	elif t < 257.0:
		current_phase = "weld_center_join_seam"
		var u := (t - 238.0) / 19.0
		var tip_local: Vector3 = wj_info["tip"]
		var tip_slip := craft.transform * tip_local
		welder_in_hand = u >= 0.02 and u <= 0.98
		welding_active = join_seam_active
		jetpack_active = true

		pelvis_pos = craft.transform * _seam_hover_local(join_seam_prog) + Vector3.UP * (0.025 * sin(t * 1.9) * sin(u * PI))
		pelvis_yaw = -0.38
		torso_pitch = 0.24
		arm_extension = 0.88

		var right_h := Vector3(cos(pelvis_yaw), 0.0, -sin(pelvis_yaw))
		var hover_feet := _hover_feet(pelvis_pos, pelvis_yaw)
		left_foot_world = hover_feet[0]
		right_foot_world = hover_feet[1]
		lf_nrm = Vector3.UP
		rf_nrm = Vector3.UP

		var sh_ref := pelvis_pos + Vector3.UP * (0.54 + spine_extension) + right_h * 0.24
		# Aim the torch mostly along the seam's outward normal so the gloved hand stays clear of the hull.
		var seam_n := (craft.basis * (wj_info["normal"] as Vector3)).normalized()
		var torch_dir := ((tip_slip - sh_ref).normalized() * 0.45 - seam_n * 0.55).normalized()
		if welder_in_hand:
			right_hand_world = tip_slip - torch_dir * 0.285
			rh_dir = torch_dir
		else:
			right_hand_world = pelvis_pos + right_h * 0.32 + Vector3.UP * 0.18
			rh_dir = Vector3.DOWN
		if welding_active:
			spark_pos = tip_slip
		left_hand_world = pelvis_pos - right_h * 0.38 + Vector3.UP * 0.26
		lh_dir = Vector3.DOWN
		head_angles = Vector3(-0.30, -0.34, 0.0)

	elif t < 263.4:
		current_phase = "jetpack_to_pad_exit"
		var u := (t - 257.0) / 6.4
		var p_bow_hover := craft.transform * _seam_hover_local(1.0)
		var r_bow := Vector3(cos(-0.38), 0.0, -sin(-0.38))
		var bow_hover_dict := {
			"pelvis": p_bow_hover,
			"yaw": -0.38,
			"lf": _hover_feet(p_bow_hover, -0.38)[0],
			"rf": _hover_feet(p_bow_hover, -0.38)[1],
			"lf_nrm": Vector3.UP,
			"rf_nrm": Vector3.UP,
		}
		var st_exit_land := _ground_stand_dict(Vector3(-9.40, 0.0, door_pos.z), PI * 0.5, 0.0)
		var su := smoothstep(0.0, 1.0, u)
		pelvis_pos = p_bow_hover.lerp(st_exit_land["pelvis"] as Vector3, su) + Vector3(0.0, sin(u * PI) * 0.85, 0.0)
		pelvis_yaw = lerp_angle(-0.38, PI * 0.5, smoothstep(0.08, 0.75, u))
		torso_pitch = 0.15 * sin(u * PI)
		var right_e := Vector3(cos(pelvis_yaw), 0.0, -sin(pelvis_yaw))
		var air_lf := pelvis_pos - right_e * 0.16 + Vector3(0.0, -0.68, 0.04)
		var air_rf := pelvis_pos + right_e * 0.16 + Vector3(0.0, -0.66, -0.04)
		var land_b := smoothstep(0.80, 1.0, u)
		left_foot_world = (bow_hover_dict["lf"] as Vector3).lerp(air_lf, smoothstep(0.0, 0.25, u)).lerp(st_exit_land["lf"] as Vector3, land_b)
		right_foot_world = (bow_hover_dict["rf"] as Vector3).lerp(air_rf, smoothstep(0.0, 0.25, u)).lerp(st_exit_land["rf"] as Vector3, land_b)
		lf_nrm = Vector3.UP
		rf_nrm = Vector3.UP
		jetpack_active = u <= 0.96
		left_hand_world = pelvis_pos - right_e * 0.36 + Vector3.UP * 0.10
		right_hand_world = pelvis_pos + right_e * 0.36 + Vector3.UP * 0.10

	elif t < 269.6:
		current_phase = "walk_into_station_door"
		var u := (t - 263.4) / 6.2
		var p_exit_land := Vector3(-9.40, 0.0, door_pos.z)
		var ramp_h := func(x: float) -> float: return _door_ramp_height(x)
		var w: Dictionary
		pose_branch = "approach" if u < 0.36 else ("wait" if u < 0.40 else "ramp")
		if u < 0.36:
			w = _walk_feet(p_exit_land, p_door_wait, u / 0.36, 0.0, 4, PI * 0.5, PI * 0.5)
		elif u < 0.40:
			w = _ground_stand_dict(p_door_wait, PI * 0.5, 0.0)
		else:
			var wu := (u - 0.40) / 0.60
			w = _walk_feet(p_door_wait, p_door_inside, wu, 0.0, 5, PI * 0.5, PI * 0.5, false, ramp_h)
			lf_nrm = w["lf_nrm"]
			rf_nrm = w["rf_nrm"]
		pelvis_pos = w["pelvis"]
		pelvis_yaw = w["yaw"]
		left_foot_world = w["lf"]
		right_foot_world = w["rf"]
		var sw := _arm_swing(w)
		left_hand_world = pelvis_pos - (w["right"] as Vector3) * 0.30 + Vector3.UP * 0.08 + (w["fwd"] as Vector3) * sw
		right_hand_world = pelvis_pos + (w["right"] as Vector3) * 0.30 + Vector3.UP * 0.08 - (w["fwd"] as Vector3) * sw
		lh_dir = ((w["fwd"] as Vector3) * 0.35 + Vector3.DOWN).normalized()
		rh_dir = lh_dir

	else:
		current_phase = "ship_departing_hangar" if t < Departure.GONE else "repairs_complete"
		var st_in := _ground_stand_dict(p_door_inside, PI * 0.5, _door_ramp_height(p_door_inside.x))
		pelvis_pos = st_in["pelvis"]
		pelvis_yaw = PI * 0.5
		left_foot_world = st_in["lf"]
		right_foot_world = st_in["rf"]
		left_hand_world = pelvis_pos + Vector3(0.0, 0.08, -0.30)
		right_hand_world = pelvis_pos + Vector3(0.0, 0.08, 0.30)

	return {
		"phase": current_phase,
		"key": "%s|%s|%d%d%d|%s" % [current_phase, pose_branch, int(wrench_in_hand), int(welder_in_hand), int(carry_in_hands), "" if active_carry_node == null else String(active_carry_node.name)],
		"pelvis": pelvis_pos, "yaw": pelvis_yaw, "pitch": torso_pitch, "head": head_angles,
		"lf": left_foot_world, "rf": right_foot_world, "lh": left_hand_world, "rh": right_hand_world,
		"lf_nrm": lf_nrm, "rf_nrm": rf_nrm, "lh_dir": lh_dir, "rh_dir": rh_dir,
		"spine": spine_extension, "leg": leg_extension, "arm": arm_extension, "spin": wrench_spin,
		"carry": active_carry_node, "carry_hand_w": 1.0 if carry_in_hands else 0.0,
		"jetpack": jetpack_active, "welding": welding_active, "wrench": wrench_in_hand, "welder": welder_in_hand,
		"suction": suction_climbing, "inside": robot_inside_station, "spark": spark_pos,
		"seat_w": seat_w, "seat_xf": seat_xf,
	}

# ---------------------------------------------------------------------------------------------
# Crane resupply between repair shifts
# ---------------------------------------------------------------------------------------------

func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and resupply != null:
		resupply.dispose()

func setup_resupply(station: StationHangar, crate: SupplyCrate) -> void:
	supply_crate = crate
	resupply = CraneResupply.new()
	resupply.setup(station, self, crate)
	var slip_xf := slip.transform
	var crate_xf := (crate.get_parent() as Node3D).transform * crate.transform
	var floor_y := SupplyCrate.FLOOR_Y
	var cradle := 0.30
	var inner := Vector2(SupplyCrate.SIZE.x * 0.5 - SupplyCrate.WALL - 0.20, SupplyCrate.SIZE.z * 0.5 - SupplyCrate.WALL - 0.25)

	# Severed section staging: its centre of mass moved inboard to where the hook can reach (x = +1.0 local).
	var sev_box := _mesh_vertex_bounds(severed.mesh)
	var body_box := _mesh_vertex_bounds((craft.get_child(0) as MeshInstance3D).mesh)
	for collar in departure.thrusters:
		var bounds := collar.transform * collar.get_aabb()
		if collar.get_parent() == severed:
			sev_box = sev_box.merge(bounds)
		else:
			body_box = body_box.merge(bounds)
	var cg_init := sev_init_xf * sev_box.get_center()
	sev_staging_xf = Transform3D(sev_init_xf.basis, sev_init_xf.origin + Vector3(1.0 - cg_init.x, 0.0, 0.0))

	var loads: Array[Dictionary] = []
	# Halves packed level on timber cradles along the -X wall.
	var body_pick := Transform3D(Basis.IDENTITY, Vector3(-inner.x - body_box.position.x, floor_y + cradle - body_box.position.y, -body_box.get_center().z))
	var sev_x0 := body_pick.origin.x + body_box.end.x + 0.40
	var sev_pick := Transform3D(Basis.IDENTITY, Vector3(sev_x0 - sev_box.position.x, floor_y + cradle - sev_box.position.y, -sev_box.get_center().z))
	var strip_x0 := sev_pick.origin.x + sev_box.end.x + 0.40
	if strip_x0 > inner.x - 3.0:
		# Broad manta and scarab wings fit end-to-end along the crate's long axis.
		var turn := Basis(Vector3.UP, PI * 0.5)
		var a := Transform3D(turn, Vector3.ZERO) * body_box
		var b := Transform3D(turn, Vector3.ZERO) * sev_box
		body_pick = Transform3D(turn, Vector3(-inner.x - a.position.x, floor_y + cradle - a.position.y, -inner.y - a.position.z))
		sev_pick = Transform3D(turn, Vector3(-inner.x - b.position.x, floor_y + cradle - b.position.y, inner.y - b.end.z))
		strip_x0 = -inner.x + maxf(a.size.x, b.size.x) + 0.23
	for pair: Array in [[body_pick, body_box], [sev_pick, sev_box]]:
		var pk: Transform3D = pair[0]
		var bx: AABB = pair[1]
		var packed_box := pk * bx
		var c := packed_box.get_center()
		for fz: float in [-0.34, 0.0, 0.34]:
			crate.add_dunnage(Vector3(c.x, floor_y + cradle * 0.5, c.z + fz * packed_box.size.z), Vector3(packed_box.size.x * 0.86, cradle, 0.46))
	var sev_tri: TriangleMesh = wing_tri if severed.mesh == wing_mesh else severed.mesh.generate_triangle_mesh()
	var body_node := craft.get_child(0) as Node3D
	loads.append({"name": "severed", "members": [{"node": severed, "rel": Transform3D.IDENTITY}], "space": slip,
		"pick": crate_xf * sev_pick, "drop": slip_xf * sev_staging_xf, "box": sev_box, "sling": 3.4,
		"surfaces": [{"tri": sev_tri, "xf": Transform3D.IDENTITY}], "on_release": _on_severed_release})
	loads.append({"name": "body", "members": [{"node": craft, "rel": Transform3D.IDENTITY}], "space": slip,
		"pick": crate_xf * body_pick, "drop": slip_xf * craft_init_xf, "box": body_box, "sling": 3.4,
		"surfaces": [{"tri": body_tri, "xf": body_node.transform}]})

	# Small parts strip alongside the severed section, packed along Z on dunnage at their station heights.
	var bundles := [
		["white_patch", [rack_white_patch], Vector3.ZERO, true],
		["bench_bundle", [rack_hull_patch2, rack_marine_radar], loc2_pos, false],
		["skid_bundle", [rack_hull_patch3, rack_gun1, rack_gun2], loc3_pos, false],
	]
	# Centre the strip along the crate so the stowed spreader clears both end walls at every pick.
	var strip_len := -0.45
	for bd: Array in bundles:
		var flat0: bool = bd[3]
		var home0 := Transform3D(Basis.IDENTITY, bd[2] as Vector3) if not flat0 else (rack_home[(bd[1] as Array)[0]] as Transform3D)
		var span := AABB()
		var first0 := true
		for n: Node3D in bd[1]:
			var rel0 := Transform3D.IDENTITY if flat0 else home0.affine_inverse() * (rack_home[n] as Transform3D)
			span = rel0 * _local_mesh_bounds(n) if first0 else span.merge(rel0 * _local_mesh_bounds(n))
			first0 = false
		strip_len += span.size.z + 0.45
	var cursor := -strip_len * 0.5
	for bd: Array in bundles:
		var members: Array = bd[1]
		var anchor: Vector3 = bd[2]
		var flat: bool = bd[3]
		var group_drop_local := Transform3D(Basis.IDENTITY, anchor) if not flat else (rack_home[members[0]] as Transform3D)
		var mem: Array[Dictionary] = []
		var box := AABB()
		var first := true
		for n: Node3D in members:
			var rel := Transform3D.IDENTITY if flat else group_drop_local.affine_inverse() * (rack_home[n] as Transform3D)
			mem.append({"node": n, "rel": rel})
			var mb := rel * _local_mesh_bounds(n)
			box = mb if first else box.merge(mb)
			first = false
		var lift_y := floor_y + (0.14 if flat else 0.0)
		var pick_local := Transform3D(Basis.IDENTITY, Vector3(strip_x0 - box.position.x, lift_y - (box.position.y if flat else 0.0), cursor - box.position.z))
		cursor += box.size.z + 0.45
		# Dunnage: a block under every member up to its lowest point, plus slot posts for leaning plates.
		for m in mem:
			var mb2: AABB = (pick_local * (m["rel"] as Transform3D)) * _local_mesh_bounds(m["node"] as Node3D)
			var under := mb2.position.y - floor_y
			if under > 0.04:
				crate.add_dunnage(Vector3(mb2.get_center().x, floor_y + under * 0.5, mb2.get_center().z), Vector3(maxf(0.2, mb2.size.x * 0.7), under, maxf(0.2, mb2.size.z * 0.7)))
			if mb2.size.y > 0.9 and mb2.size.x < 0.55:
				for sx: float in [-1.0, 1.0]:
					for sz: float in [-0.38, 0.38]:
						crate.add_dunnage(Vector3(mb2.get_center().x + sx * (mb2.size.x * 0.5 + 0.06), floor_y + mb2.size.y * 0.36, mb2.get_center().z + sz * mb2.size.z), Vector3(0.08, mb2.size.y * 0.72, 0.12))
		# Long slings keep the spreader above the neighbouring bundles still packed in the crate.
		var surfaces: Array = []
		for m in mem:
			surfaces.append_array(_mesh_surfaces(m["node"] as Node3D, m["rel"] as Transform3D))
		loads.append({"name": bd[0], "members": mem, "space": self,
			"pick": crate_xf * pick_local, "drop": slip_xf * group_drop_local, "box": box, "sling": 4.4,
			"surfaces": surfaces})

	var turbine_rest := Transform3D(Basis(Vector3.UP, PI * 0.5), crate_xf * Vector3(0.0, 2.22, -SupplyCrate.SIZE.z * 0.5 - 2.3))
	resupply.plan(loads, turbine_rest)

# Triangle surfaces of every mesh under `n`, in the frame where `n` sits at `rel`.
static func _mesh_surfaces(n: Node3D, rel: Transform3D) -> Array:
	var out: Array = []
	var stack: Array = [[n, rel]]
	while not stack.is_empty():
		var item: Array = stack.pop_back()
		var node: Node3D = item[0]
		var xf: Transform3D = item[1]
		if node is MeshInstance3D and (node as MeshInstance3D).mesh != null:
			out.append({"tri": (node as MeshInstance3D).mesh.generate_triangle_mesh(), "xf": xf})
		for ch in node.get_children():
			if ch is Node3D:
				stack.append([ch, xf * (ch as Node3D).transform])
	return out

# Exact geometry bounds (the sectioned hull meshes keep the whole ship's custom AABB).
static func _mesh_vertex_bounds(mesh: Mesh) -> AABB:
	var out := AABB()
	var first := true
	for si in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(si)
		var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var ids: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
		var count := ids.size() if not ids.is_empty() else verts.size()
		for k in count:
			var v := verts[ids[k]] if not ids.is_empty() else verts[k]
			if first:
				out = AABB(v, Vector3.ZERO)
				first = false
			else:
				out = out.expand(v)
	return out

func _on_severed_release(L: Dictionary, t_release: float) -> void:
	# The dollies wait until the slings are off and reeled in.
	sev_roll = Vector2(t_release + CraneResupply.UNHOOK + 0.4, t_release + CraneResupply.UNHOOK + 0.4 + SEVERED_ROLL)
	for other in resupply.loads:
		if other["name"] == "body":
			other["wait_until"] = sev_roll.y + 6.5

## Interlude between shifts: the repaired ship is gone, the robot waits inside the station while crane 1
## restocks the pad from the supply crate, then the drone and tracked welder return to their posts.
func _advance_interlude(u: float, reduced: bool) -> void:
	_advance_repair(-EXIT_DUR, reduced)
	current_phase = "station_idle" if u < IDLE_GAP else ("crane_resupply" if u < IDLE_GAP + resupply.duration else "resupply_complete")
	if not welding_bot.is_empty():
		welding_bot["task"].hide()
	robot_inside_station = true
	_set_robot_visible(false)
	foot_shadow.hide()
	for c_node: Node3D in carry_boxes:
		c_node.hide()
	weld_sparks.hide()
	weld_light.hide()
	jetpack_plume.hide()
	jetpack_light.hide()
	for jet in rcs_plumes:
		jet.hide()
	rcs_thrust = Vector2.ZERO
	if not weld_arc.is_empty():
		(weld_arc["sparks"] as Node3D).hide()
		(weld_arc["light"] as OmniLight3D).light_energy = 0.0
	var c := u - IDLE_GAP
	var age0 := (station_ref.get("age") as float) - c if station_ref != null else 0.0
	var stocked := c >= 0.0
	var slip_inv := slip.transform.affine_inverse()
	var hook := Vector3.ZERO
	if c >= 0.0 and c <= resupply.duration:
		hook = resupply.apply(c, age0)
	else:
		resupply.rest()
	var cc := clampf(c, 0.0, resupply.duration)
	for L in resupply.loads:
		var frame := resupply.load_frame(L, cc, hook) if c <= resupply.duration else (L["drop"] as Transform3D)
		var space: Node3D = L["space"]
		var to_space := slip_inv if space == slip else (slip.transform * transform).affine_inverse()
		for m in L["members"]:
			var n: Node3D = m["node"]
			n.transform = to_space * frame * (m["rel"] as Transform3D)
			n.visible = stocked
	# Severed section: dollies roll in under the staging spot, receive it, then roll it out to the cut.
	var dx := sev_staging_xf.origin.x - sev_init_xf.origin.x
	var roll_in := smoothstep(dolly_in.x, dolly_in.y, cc) if stocked else 0.0
	var roll_out := smoothstep(sev_roll.x, sev_roll.y, cc) if stocked and sev_roll.x < INF else 0.0
	var cart_dx := dx * roll_in * (1.0 - roll_out)
	if stocked and cc >= _load_time("severed", "t_release"):
		severed.transform = Transform3D(sev_staging_xf.basis, sev_staging_xf.origin - Vector3(dx * roll_out, 0.0, 0.0))
	for i in dolly_nodes.size():
		var dz_off := dolly_z_offsets[i] if i < dolly_z_offsets.size() else 0.0
		var d_pos := Vector3(cart_init_center.x + cart_dx, 0.0, cart_init_center.z + dz_off)
		dolly_nodes[i].position = d_pos
		if i < dolly_shadows.size():
			dolly_shadows[i].position = Vector3(d_pos.x, 0.025, d_pos.z)
	if saddle_blocks != null:
		saddle_blocks.position = Vector3(cart_init_center.x + cart_dx, cart_init_center.y, cart_init_center.z)
		saddle_blocks.visible = true
	# Support stands fold flat while the dollies pass, then rise to meet the main hull half.
	if stand_node != null:
		var fold := smoothstep(dolly_in.x - 3.0, dolly_in.x, cc) if stocked else 0.0
		var rise := smoothstep(sev_roll.y + 0.5, sev_roll.y + 5.5, cc) if stocked else 0.0
		stand_node.scale.y = lerpf(lerpf(0.22, 0.03, fold), 1.0, rise)
	if occlusion_node != null:
		occlusion_node.visible = stocked and cc >= _load_time("body", "t_release")
		occlusion_node.position = Vector3(craft.position.x, 0.025, craft.position.z)
		occlusion_node.rotation.y = craft.rotation.y
	# Drone stays docked and the welder parked until the crane has finished, then both return to post.
	var back := u - (IDLE_GAP + resupply.duration)
	_drone_return(back, reduced)
	_welder_return(back)

func _load_time(load_name: String, key: String) -> float:
	for L in resupply.loads:
		if L["name"] == load_name:
			return float(L[key])
	return INF

func _drone_patrol(t: float) -> Array:
	var d_phase: float = inspector_drone["phase"]
	var high_center := Vector3(drone_init_base.x, 9.25, drone_init_base.z)
	var ox := cos(t * 0.67 + d_phase)
	var oz := sin(t * 0.62 + d_phase)
	return [high_center + Vector3(ox * 1.55, sin(t * 1.7 + d_phase) * 0.18, oz * 1.50), Vector3(-oz * 0.065, sin(t * 0.6 + d_phase) * 0.35, ox * 0.065)]

func _drone_return(back: float, _reduced: bool) -> void:
	if inspector_drone.is_empty():
		return
	var d_node := inspector_drone["node"] as Node3D
	(inspector_drone["beam"] as Node3D).hide()
	var target := _drone_patrol(-EXIT_DUR)
	var ud := smoothstep(3.0, 19.0, back)
	var mid_arc := Vector3(-6.2, 9.40, 6.5)
	d_node.position = drone_dock_pos.lerp(mid_arc, smoothstep(0.0, 0.58, ud)).lerp(target[0] as Vector3, smoothstep(0.45, 1.0, ud))
	d_node.rotation = Vector3.ZERO.lerp(target[1] as Vector3, ud)

func _welder_return(back: float) -> void:
	if welding_bot.is_empty():
		return
	var ground_y := bot_init_base_pos.y
	var bot_phase: float = welding_bot["phase"]
	var park_pos := Vector3(-3.60, ground_y, 10.60)
	var start_p := Vector3(bot_init_base_pos.x, ground_y, bot_init_base_pos.z + sin(-EXIT_DUR * 0.55 + bot_phase) * 0.82)
	var v := smoothstep(2.0, 16.0, back)
	var mid_p := Vector3(-3.60, ground_y, 3.20)
	var b_pos := park_pos.lerp(mid_p, smoothstep(0.0, 0.55, v)).lerp(start_p, smoothstep(0.45, 1.0, v))
	var stowed := b_pos + Service.SWIVEL + Service.SHOULDER + Vector3.FORWARD * 1.55 + Vector3.UP * 0.72
	var lip := craft.transform * RepairHull.lip(body_mesh, -0.28)
	_solve_tracked_bot(b_pos, 0.0, stowed.lerp(lip, smoothstep(0.78, 1.0, v)))

func _severed_port_chine(z_slip: float) -> Vector3:
	if chine_grips.has(z_slip):
		return severed.transform * chine_grips[z_slip]
	if severed == null:
		return Vector3(-4.5, 1.92, z_slip)
	var inv_s := severed.transform.affine_inverse()
	var best_x := INF
	var best_y := 1.92
	for dz: float in [-0.30, 0.0, 0.30]:
		for y_test: float in [1.68, 1.82, 1.94, 2.08, 2.20]:
			var a := Vector3(-18.0, y_test, z_slip + dz)
			var b := Vector3(4.0, y_test, z_slip + dz)
			var hit := wing_tri.intersect_segment(inv_s * a, inv_s * b)
			if not hit.is_empty():
				var hp := severed.transform * Vector3(hit["position"])
				if hp.x < best_x:
					best_x = hp.x
					best_y = clampf(y_test, 1.80, 1.88)
	if is_inf(best_x):
		best_x = severed.position.x - 3.35
	return Vector3(best_x, best_y, z_slip)

func cart_cur_x_at(join_u: float, outboard := false) -> float:
	var dx := (sev_init_xf.interpolate_with(joined_xf, join_u)).origin.x - sev_init_xf.origin.x
	# Stand clear of the leading edge, not the centre of the wider manta wing.
	return cart_init_center.x + dx + (-wing_margin if outboard else wing_margin)

static func _seg_dist_to_aabb_xz(p: Vector3, box: AABB) -> float:
	if p.y < box.position.y or p.y > box.end.y:
		return INF
	var dx := maxf(0.0, maxf(box.position.x - p.x, p.x - box.end.x))
	var dz := maxf(0.0, maxf(box.position.z - p.z, p.z - box.end.z))
	return Vector2(dx, dz).length()

static func _segment_gap(a0: Vector3, a1: Vector3, b0: Vector3, b1: Vector3) -> float:
	var c := Geometry3D.get_closest_points_between_segments(a0, a1, b0, b1)
	return c[0].distance_to(c[1])

# Separating-axis overlap of two oriented boxes (local bounds `ab` at `a`, `bb` at `b`; rigid transforms).
static func obb_overlap(a: Transform3D, ab: AABB, b: Transform3D, bb: AABB) -> bool:
	var ca := a * ab.get_center()
	var cb := b * bb.get_center()
	var ea := ab.size * 0.5
	var eb := bb.size * 0.5
	var A: Array[Vector3] = [a.basis.x.normalized(), a.basis.y.normalized(), a.basis.z.normalized()]
	var B: Array[Vector3] = [b.basis.x.normalized(), b.basis.y.normalized(), b.basis.z.normalized()]
	var axes: Array[Vector3] = []
	axes.append_array(A)
	axes.append_array(B)
	for i in 3:
		for j in 3:
			axes.append(A[i].cross(B[j]))
	var d := cb - ca
	for ax in axes:
		if ax.length_squared() < 1e-8:
			continue
		var n := ax.normalized()
		var ra := absf(A[0].dot(n)) * ea.x + absf(A[1].dot(n)) * ea.y + absf(A[2].dot(n)) * ea.z
		var rb := absf(B[0].dot(n)) * eb.x + absf(B[1].dot(n)) * eb.y + absf(B[2].dot(n)) * eb.z
		if absf(d.dot(n)) > ra + rb:
			return false
	return true

static func _shrunk(b: AABB, m: float) -> AABB:
	return AABB(b.position + Vector3.ONE * m, (b.size - Vector3.ONE * 2.0 * m).max(Vector3.ONE * 0.01))

# Station-space group frame of a resupply load at window clock `c` (packed, carried, delivered or rolling out).
func _resupply_frame(L: Dictionary, c: float, hook: Vector3) -> Transform3D:
	if c >= float(L["t_attach"]) and c < float(L["t_release"]):
		return resupply.load_frame(L, c, hook)
	if L["name"] == "severed" and c >= sev_roll.x:
		return slip.transform * Transform3D(sev_staging_xf.basis, sev_staging_xf.origin.lerp(sev_init_xf.origin, smoothstep(sev_roll.x, sev_roll.y, c)))
	return L["pick"] if c < float(L["t_attach"]) else L["drop"]

## Motion & collision study of the crane resupply interlude (station-space oriented boxes).
func evaluate_resupply() -> Dictionary:
	var saved_age := last_session_age
	var saved_red := last_reduced
	var result := {"reach_violations": 0, "zone_violations": 0, "load_hits": 0, "roll_hits": 0, "first_hit": "", "restock_error": 0.0, "lid_open_seen": false, "turbine_parked_seen": false, "max_hook_speed": 0.0,
		"rig_hits": 0, "first_rig_hit": "", "max_sling_speed": 0.0, "max_telescope_speed": 0.0, "max_extension": 0.0, "rig_hidden": 0, "min_traffic_gap": INF}
	if resupply == null:
		return result
	var slip_xf := slip.transform
	var crew_xf := slip_xf * transform
	var crate_xf := (supply_crate.get_parent() as Node3D).transform * supply_crate.transform
	var hx := SupplyCrate.SIZE.x * 0.5
	var hz := SupplyCrate.SIZE.z * 0.5
	var fixtures: Array[Dictionary] = []
	for wall: Array in [[Vector3(-hx + 0.06, SupplyCrate.SIZE.y * 0.5, 0.0), Vector3(0.12, SupplyCrate.SIZE.y, SupplyCrate.SIZE.z)],
			[Vector3(hx - 0.06, SupplyCrate.SIZE.y * 0.5, 0.0), Vector3(0.12, SupplyCrate.SIZE.y, SupplyCrate.SIZE.z)],
			[Vector3(0.0, SupplyCrate.SIZE.y * 0.5, -hz + 0.06), Vector3(SupplyCrate.SIZE.x, SupplyCrate.SIZE.y, 0.12)],
			[Vector3(0.0, SupplyCrate.SIZE.y * 0.5, hz - 0.06), Vector3(SupplyCrate.SIZE.x, SupplyCrate.SIZE.y, 0.12)]]:
		fixtures.append({"name": "crate wall", "xf": crate_xf, "box": AABB((wall[0] as Vector3) - (wall[1] as Vector3) * 0.5, wall[1])})
	fixtures.append({"name": "scaffold", "xf": slip_xf, "box": AABB(scaffold_pos + Vector3(-1.45, 0.0, -2.95), Vector3(2.9, 4.4, 5.9))})
	fixtures.append({"name": "scissor lift", "xf": slip_xf, "box": AABB(Vector3(stand_x - 1.35, 0.0, 3.5 - 2.30), Vector3(2.70, 4.4, 4.60))})
	fixtures.append({"name": "parts rack", "xf": crew_xf, "box": AABB(Vector3(loc1_pos.x - 0.6, 0.0, loc1_pos.z - 0.8), Vector3(1.2, 2.5, 1.6)), "dest": "white_patch"})
	fixtures.append({"name": "bench", "xf": crew_xf, "box": AABB(Vector3(loc2_pos.x - 0.68, 0.0, loc2_pos.z - 0.88), Vector3(1.36, 0.95, 1.76)), "dest": "bench_bundle"})
	fixtures.append({"name": "skid", "xf": crew_xf, "box": AABB(Vector3(loc3_pos.x - 1.16, 0.0, loc3_pos.z - 0.78), Vector3(2.32, 0.70, 1.56)), "dest": "skid_bundle"})
	fixtures.append({"name": "welding bot", "xf": slip_xf, "box": AABB(Vector3(-3.6 - 1.25, 0.0, 10.6 - 1.45), Vector3(2.5, 2.6, 2.9))})
	fixtures.append({"name": "drone dock", "xf": slip_xf, "box": AABB(drone_dock_pos + Vector3(-1.1, -0.5, -1.1), Vector3(2.2, 1.6, 2.2))})
	var turbine_box := _local_mesh_bounds(resupply.turbine)
	# Roll-away cover: the unwound slats over the opening, plus the drum housing on the outboard edge.
	var age0 := 0.0
	var prev_hook := Vector3.INF
	var prev_bowls: Array = []
	var prev_spread := Vector2(-1.0, -1.0)
	var c := 0.0
	const DTC := 0.1
	while c <= resupply.duration:
		var hook := resupply.hook_at(c, age0)
		if absf(hook.x) > CraneResupply.REACH_X + 0.01:
			result["reach_violations"] = int(result["reach_violations"]) + 1
		if hook.z < CraneResupply.ZONE_Z.x - 0.01 or hook.z > CraneResupply.ZONE_Z.y + 0.01:
			result["zone_violations"] = int(result["zone_violations"]) + 1
		# Planned moves only: the entry/exit blends inherit the overhead patrol's own speed.
		var planned := c >= float(resupply.keys[1]["t"]) and c <= float(resupply.keys[resupply.keys.size() - 1]["t"])
		if prev_hook.is_finite() and planned:
			result["max_hook_speed"] = maxf(float(result["max_hook_speed"]), hook.distance_to(prev_hook) / DTC)
		prev_hook = hook
		var lid_amt := smoothstep(resupply.lid_open.x, resupply.lid_open.y, c) * (1.0 - smoothstep(resupply.lid_close.x, resupply.lid_close.y, c))
		if lid_amt > 0.99:
			result["lid_open_seen"] = true
		var cover_boxes := SupplyCrate.cover_boxes(lid_amt)
		var parked := c >= resupply.turbine_off and c < resupply.turbine_on
		if parked:
			result["turbine_parked_seen"] = true
		var L := resupply.carried_load(c)
		if not L.is_empty():
			var frame := resupply.load_frame(L, c, hook)
			var lbox := _shrunk(L["box"], 0.08)
			var hits: Array[String] = []
			for f in fixtures:
				if f.get("dest", "") == L["name"]:
					continue
				if obb_overlap(frame, lbox, f["xf"], f["box"]):
					hits.append(f["name"])
			if cover_boxes.any(func(cb: AABB) -> bool: return obb_overlap(frame, lbox, crate_xf, cb)):
				hits.append("crate lid")
			if parked and obb_overlap(frame, lbox, resupply.turbine_rest, turbine_box):
				hits.append("parked turbine")
			for other in resupply.loads:
				if other == L:
					continue
				var o_frame: Transform3D = other["pick"] if c < float(other["t_attach"]) else other["drop"]
				if other["name"] == "severed" and c >= sev_roll.x:
					o_frame = slip_xf * Transform3D(sev_staging_xf.basis, sev_staging_xf.origin.lerp(sev_init_xf.origin, smoothstep(sev_roll.x, sev_roll.y, c)))
				if obb_overlap(frame, lbox, o_frame, _shrunk(other["box"], 0.08)):
					hits.append(String(other["name"]))
			if not hits.is_empty():
				result["load_hits"] = int(result["load_hits"]) + 1
				if String(result["first_hit"]).is_empty():
					result["first_hit"] = "c=%.1f %s hits %s" % [c, L["name"], ", ".join(hits)]
		# Rigging: spreader + bottom block never touch the fixtures, crate, lid, turbine or any load (carried
		# included: the spreader rides above it); a hanging turbine clears everything too.
		var rig := resupply.rig_state(c, hook, age0)
		var spread := Vector2(clampf((rig["dims"] as Vector2).x, CraneResupply.HX_MIN, CraneResupply.HX_MAX), clampf((rig["dims"] as Vector2).y, CraneResupply.HZ_MIN, CraneResupply.HZ_MAX))
		var rig_xf := Transform3D(Basis(Vector3.UP, rig["yaw"] as float), hook)
		var rig_box := AABB(Vector3(-spread.x - 0.30, CraneResupply.SLING_Y - 0.08, -spread.y - 0.25), Vector3(2.0 * spread.x + 0.60, -1.0 - CraneResupply.SLING_Y + 0.08, 2.0 * spread.y + 0.50))
		var block_xf := Transform3D(Basis.IDENTITY, hook)
		var block_box := AABB(Vector3(-1.5, -0.5, -0.62), Vector3(3.0, 1.75, 1.24))
		var hanging := not parked
		var t_xf := resupply.turbine_xf(c, hook)
		var hangar := station_ref as StationHangar
		if hangar != null:
			if not L.is_empty():
				result["min_traffic_gap"] = minf(float(result["min_traffic_gap"]), hangar.traffic_gap(resupply.load_frame(L, c, hook), L["box"]))
			if hanging:
				result["min_traffic_gap"] = minf(float(result["min_traffic_gap"]), hangar.traffic_gap(t_xf, turbine_box))
		var obstacles: Array[Dictionary] = []
		obstacles.append_array(fixtures)
		for cb in cover_boxes:
			obstacles.append({"name": "crate cover", "xf": crate_xf, "box": cb})
		if parked:
			obstacles.append({"name": "parked turbine", "xf": resupply.turbine_rest, "box": turbine_box})
		for other in resupply.loads:
			obstacles.append({"name": String(other["name"]), "xf": _resupply_frame(other, c, hook), "box": _shrunk(other["box"], 0.05)})
		var r_hits: Array[String] = []
		for ob in obstacles:
			if obb_overlap(rig_xf, rig_box, ob["xf"], ob["box"]) or obb_overlap(block_xf, block_box, ob["xf"], ob["box"]):
				r_hits.append("rig/" + String(ob["name"]))
			if hanging and String(ob["name"]) != "parked turbine" and obb_overlap(t_xf, _shrunk(turbine_box, 0.05), ob["xf"], ob["box"]):
				r_hits.append("turbine/" + String(ob["name"]))
		if not r_hits.is_empty():
			result["rig_hits"] = int(result["rig_hits"]) + 1
			if String(result["first_rig_hit"]).is_empty():
				result["first_rig_hit"] = "c=%.1f %s" % [c, ", ".join(r_hits)]
		var bowls: Array = []
		for b in rig["bowls"]:
			bowls.append((b as Vector3) - hook)
		if not prev_bowls.is_empty():
			for i in bowls.size():
				result["max_sling_speed"] = maxf(float(result["max_sling_speed"]), (bowls[i] as Vector3).distance_to(prev_bowls[i] as Vector3) / DTC)
		prev_bowls = bowls
		if prev_spread.x >= 0.0:
			result["max_telescope_speed"] = maxf(float(result["max_telescope_speed"]), maxf(absf(spread.x - prev_spread.x), absf(spread.y - prev_spread.y)) / DTC)
		prev_spread = spread
		if rig["attached"]:
			result["max_extension"] = maxf(float(result["max_extension"]), spread.y)
		resupply.apply(c, age0)
		for part in resupply.rig_parts:
			if not part.is_visible_in_tree():
				result["rig_hidden"] = int(result["rig_hidden"]) + 1
				break
		if c >= sev_roll.x and c <= sev_roll.y:
			var sev_xf := slip_xf * Transform3D(sev_staging_xf.basis, sev_staging_xf.origin.lerp(sev_init_xf.origin, smoothstep(sev_roll.x, sev_roll.y, c)))
			var sbox := _shrunk(_mesh_vertex_bounds(severed.mesh), 0.05)
			for f in fixtures:
				if f["name"] in ["scaffold", "scissor lift", "welding bot", "drone dock", "skid", "bench"] and obb_overlap(sev_xf, sbox, f["xf"], f["box"]):
					result["roll_hits"] = int(result["roll_hits"]) + 1
		c += DTC
	# The interlude must hand over exactly the stocked start-of-shift layout.
	advance_to(SEQUENCE_DURATION + interlude_length() - 0.01, false)
	var err := 0.0
	for n: Node3D in rack_home:
		err = maxf(err, n.transform.origin.distance_to((rack_home[n] as Transform3D).origin))
	err = maxf(err, craft.transform.origin.distance_to(craft_init_xf.origin))
	err = maxf(err, severed.transform.origin.distance_to(sev_init_xf.origin))
	result["restock_error"] = err
	advance_to(saved_age, saved_red)
	return result

func evaluate_motion_and_collisions() -> Dictionary:
	# Full-limb triangle-mesh and multi-robot collision study, including the complete departure.
	var saved_age := last_session_age
	var saved_red := last_reduced

	var lift_box := AABB(Vector3(stand_x - 1.35, 0.0, 3.5 - 2.30), Vector3(2.70, 4.4, 4.60))
	var loc1_box := AABB(Vector3(loc1_pos.x - 0.35, 0.0, loc1_pos.z - 0.68), Vector3(0.85, 2.85, 1.36))
	var loc2_box := AABB(Vector3(loc2_pos.x - 0.95, 0.0, loc2_pos.z - 1.28), Vector3(1.47, 1.70, 2.16))
	var loc3_box := AABB(Vector3(loc3_pos.x - 1.04, 0.0, loc3_pos.z - 0.68), Vector3(2.08, 1.35, 1.36))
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
	var exhaust_samples := 0
	var exhaust_gaps := 0
	var prev_throttle := -1.0
	var max_throttle_step := 0.0

	var hull_limb_collisions := 0
	var first_hull_collision := ""
	var hull_hit_phases := {}
	var min_welding_bot_clearance := INF
	var min_drone_clearance := INF
	var door_clip_errors := 0
	var door_opened := false
	var door_closed_after := false
	var white_patch_disappeared := false
	var white_patch_seen := false
	var loc_visits := {1: false, 2: false, 3: false}

	var prev_pos := Vector3.INF
	# Motion-quality metrics: planted-boot skating, joint pops, heading snaps, IK reach, self-contact.
	var max_planted_skate := 0.0
	var skate_frames := 0
	var max_arm_joint_speed := 0.0
	var max_arm_joint_at := ""
	var max_leg_joint_speed := 0.0
	var max_yaw_rate := 0.0
	var max_hand_reach_error := 0.0
	var torso_hull_hits := 0
	var min_shin_gap := INF
	var min_part_head_gap := INF
	var min_pod_part_gap := INF
	var min_pod_arm_gap := INF
	var rcs_samples := 0
	var rcs_leaks := 0
	var rcs_wrong_side := 0
	var min_shin_at := ""
	var prev_joints: Array[Vector3] = []
	var prev_feet: Array[Vector3] = []
	var prev2_feet_y := PackedFloat32Array([0.0, 0.0])
	var prev_yaw := INF
	const DT := 0.05
	var total_steps := int((SEQUENCE_DURATION + 3.0 + EXIT_DUR) / DT)
	for i in total_steps:
		var t_s := -EXIT_DUR + float(i) * DT
		if t_s < 0.0:
			_advance_repair(t_s, false)
		else:
			advance_to(t_s, false)
		var p := pelvis.position
		if prev_pos.is_finite() and i > 0 and not robot_inside_station:
			max_speed = maxf(max_speed, p.distance_to(prev_pos) / DT)
		prev_pos = p if not robot_inside_station else Vector3.INF

		max_total_stretch = maxf(max_total_stretch, leg_extension + spine_extension + arm_extension)
		if p.distance_to(Vector3(loc1_pos.x - 1.10, p.y, loc1_pos.z)) < 0.35:
			loc_visits[1] = true
		if p.distance_to(Vector3(5.38, p.y, loc2_pos.z)) < 0.65:
			loc_visits[2] = true
		if p.distance_to(Vector3(loc3_pos.x + 0.05, p.y, loc3_pos.z + 1.40)) < 0.95:
			loc_visits[3] = true

		if installed_patch.visible:
			white_patch_seen = true
		elif white_patch_seen and t_s < Departure.GONE:
			white_patch_disappeared = true

		if door_open_amount > 0.92:
			door_opened = true
		elif door_opened and robot_inside_station and door_open_amount < 0.05:
			door_closed_after = true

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
		if suction_climbing:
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
		if t_s >= Departure.LIFT and t_s < Departure.GONE:
			exhaust_samples += 1
			if not departure.jets[0].is_visible_in_tree() or departure.throttle < 0.6:
				exhaust_gaps += 1
			if prev_throttle >= 0.0:
				max_throttle_step = maxf(max_throttle_step, absf(departure.throttle - prev_throttle))
			prev_throttle = departure.throttle

		# Check drone clearance against BOTH humanoid and ship!
		if not inspector_drone.is_empty():
			var d_pos: Vector3 = (inspector_drone["node"] as Node3D).position
			if not robot_inside_station:
				min_drone_clearance = minf(min_drone_clearance, d_pos.distance_to(p + Vector3.UP * 0.35) - 0.85)
			if craft.visible and t_s < Departure.RUN:
				var d_local := craft.transform.affine_inverse() * d_pos
				var near_ship := Vector3(clampf(d_local.x, -3.7, 3.7), clampf(d_local.y, -1.65, 2.95), clampf(d_local.z, -7.9, 6.9))
				min_drone_clearance = minf(min_drone_clearance, (craft.transform * near_ship).distance_to(d_pos) - 0.65)

		# Check tracked welding robot clearance against humanoid AND moving ship halves!
		if not welding_bot.is_empty():
			var b_pos: Vector3 = (welding_bot["root"] as Node3D).position
			if not robot_inside_station:
				min_welding_bot_clearance = minf(min_welding_bot_clearance, Vector2(p.x - b_pos.x, p.z - b_pos.z).length() - 1.45)
			if halves_join_ratio > 0.01 and halves_join_ratio < 0.99:
				# Verify tracked welding bot moved aft clear of both ship halves BEFORE hull joining!
				var dz_clear := b_pos.z - 8.10
				min_welding_bot_clearance = minf(min_welding_bot_clearance, dz_clear)

		if robot_inside_station:
			prev_joints.clear()
			prev_feet.clear()
			prev_yaw = INF
			continue

		var joints: Array[Vector3] = [legs[0]["knee_pt"], legs[0]["ankle_pt"], legs[1]["knee_pt"], legs[1]["ankle_pt"], arms[0]["elbow_pt"], arms[0]["wrist_pt"], arms[1]["elbow_pt"], arms[1]["wrist_pt"]]
		if prev_joints.size() == joints.size():
			for j_i in joints.size():
				var js := joints[j_i].distance_to(prev_joints[j_i]) / DT
				if j_i < 4:
					max_leg_joint_speed = maxf(max_leg_joint_speed, js)
				elif js > max_arm_joint_speed:
					max_arm_joint_speed = js
					max_arm_joint_at = "t=%.2f %s joint=%d" % [t_s, current_phase, j_i]
		prev_joints = joints
		if prev_yaw != INF:
			max_yaw_rate = maxf(max_yaw_rate, absf(angle_difference(prev_yaw, pelvis.rotation.y)) / DT)
		prev_yaw = pelvis.rotation.y
		var feet_now: Array[Vector3] = [left_foot_world, right_foot_world]
		var on_ladder := current_phase.begins_with("climb_")
		if prev_feet.size() == 2:
			for f_i in 2:
				var fw := feet_now[f_i]
				var pw := prev_feet[f_i]
				var fl := craft.transform.affine_inverse() * fw
				var pl := craft.transform.affine_inverse() * pw
				var settled := absf(fw.y - pw.y) < 0.0008 and absf(fw.y - prev2_feet_y[f_i]) < 0.0012
				if settled and not jetpack_active and not on_ladder:
					var s := minf(Vector2(fw.x - pw.x, fw.z - pw.z).length(), Vector2(fl.x - pl.x, fl.z - pl.z).length()) / DT
					max_planted_skate = maxf(max_planted_skate, s)
					if s > 0.25:
						skate_frames += 1
				prev2_feet_y[f_i] = pw.y
		prev_feet = feet_now
		var hand_targets: Array[Vector3] = [left_hand_world, right_hand_world]
		for h_i in 2:
			var hand_n := arms[h_i]["hand"] as Node3D
			max_hand_reach_error = maxf(max_hand_reach_error, (hand_n.position + hand_n.basis.z.normalized() * 0.088).distance_to(hand_targets[h_i]))
		var gap_now := _segment_gap(legs[0]["knee_pt"], legs[0]["ankle_pt"], legs[1]["knee_pt"], legs[1]["ankle_pt"])
		if gap_now < min_shin_gap:
			min_shin_gap = gap_now
			min_shin_at = "t=%.2f %s" % [t_s, current_phase]
		var t_xf := pelvis.transform * torso.transform
		var h_xf := t_xf * head.transform
		for c_node: Node3D in carry_boxes:
			if c_node.visible:
				var hp := c_node.transform.affine_inverse() * (h_xf * Vector3(0.0, 0.14, -0.02))
				var cb: AABB = carry_boxes[c_node]
				min_part_head_gap = minf(min_part_head_gap, hp.distance_to(hp.clamp(cb.position, cb.end)))
				for pod in rcs_pods:
					var pp := c_node.transform.affine_inverse() * (t_xf * pod.position)
					min_pod_part_gap = minf(min_pod_part_gap, pp.distance_to(pp.clamp(cb.position, cb.end)) - 0.09)
		for side_i in 2:
			var pod_w := t_xf * rcs_pods[side_i].position
			var uarm := arms[side_i]["uarm"] as Node3D
			var arm_gap := Geometry3D.get_closest_point_to_segment(pod_w, uarm.position, uarm.transform * Vector3(0.0, 0.0, 0.30)).distance_to(pod_w) - 0.075 - 0.08
			min_pod_arm_gap = minf(min_pod_arm_gap, arm_gap)
			var ph := h_xf.affine_inverse() * pod_w
			var hb := AABB(Vector3(-0.115, 0.0, -0.152), Vector3(0.23, 0.28, 0.267))
			min_pod_arm_gap = minf(min_pod_arm_gap, ph.distance_to(ph.clamp(hb.position, hb.end)) - 0.075)
		if rcs_plumes[0].visible or rcs_plumes[1].visible:
			rcs_samples += 1
			if not jetpack_active:
				rcs_leaks += 1
			if (rcs_plumes[0].visible and flight_yaw_rate <= 0.0) or (rcs_plumes[1].visible and flight_yaw_rate >= 0.0):
				rcs_wrong_side += 1
		for tseg: Array in [[pelvis.position, h_xf.origin], [h_xf.origin, h_xf * Vector3(0.0, 0.22, 0.0)], [t_xf * Vector3(-0.20, 0.30, 0.0), t_xf * Vector3(0.20, 0.30, 0.0)]]:
			var ta := craft.transform.affine_inverse() * (tseg[0] as Vector3)
			var tb := craft.transform.affine_inverse() * (tseg[1] as Vector3)
			if not body_tri.intersect_segment(ta, tb).is_empty():
				torso_hull_hits += 1
			elif severed != null and not wing_tri.intersect_segment(severed.transform.affine_inverse() * (tseg[0] as Vector3), severed.transform.affine_inverse() * (tseg[1] as Vector3)).is_empty():
				torso_hull_hits += 1

		# Check ALL humanoid limb segments (both thighs, both shins, both boots, spine) against BOTH ship halves!
		var inv_c := craft.transform.affine_inverse()
		var inv_s := severed.transform.affine_inverse() if severed != null else inv_c
		for li in 2:
			var leg := legs[li]
			var hip_p := (leg["thigh"] as Node3D).position
			var knee_p: Vector3 = leg["knee_pt"]
			var ankle_p: Vector3 = leg["ankle_pt"]
			var boot_n := leg["boot"] as Node3D
			var sole_check := ankle_p - boot_n.basis.y * (0.095 if jetpack_active else 0.072)
			for seg: Array in [[hip_p, knee_p, "thigh"], [knee_p, ankle_p, "shin"], [ankle_p, sole_check, "boot"]]:
				var s0: Vector3 = seg[0]
				var s1: Vector3 = seg[1]
				var sname: String = seg[2]
				var hc := body_tri.intersect_segment(inv_c * s0, inv_c * s1)
				if not hc.is_empty():
					hull_limb_collisions += 1
					hull_hit_phases[current_phase] = int(hull_hit_phases.get(current_phase, 0)) + 1
					if first_hull_collision.is_empty():
						first_hull_collision = "t=%.2f phase=%s leg=%d %s hit craft" % [t_s, current_phase, li, sname]
				if severed != null:
					var hs := wing_tri.intersect_segment(inv_s * s0, inv_s * s1)
					if not hs.is_empty():
						hull_limb_collisions += 1
						hull_hit_phases[current_phase] = int(hull_hit_phases.get(current_phase, 0)) + 1
						if first_hull_collision.is_empty():
							first_hull_collision = "t=%.2f phase=%s leg=%d %s hit severed" % [t_s, current_phase, li, sname]

		for ai in 2:
			var arm := arms[ai]
			var sh_p := (arm["uarm"] as Node3D).position
			var el_p: Vector3 = arm["elbow_pt"]
			var wr_p: Vector3 = arm["wrist_pt"]
			for seg_a: Array in [[sh_p, el_p, "uarm"], [el_p, wr_p, "farm"]]:
				var a0: Vector3 = seg_a[0]
				var a1: Vector3 = seg_a[1]
				var aname: String = seg_a[2]
				if not body_tri.intersect_segment(inv_c * a0, inv_c * a1).is_empty():
					hull_limb_collisions += 1
					hull_hit_phases[current_phase] = int(hull_hit_phases.get(current_phase, 0)) + 1
					if first_hull_collision.is_empty():
						first_hull_collision = "t=%.2f phase=%s arm=%d %s hit craft" % [t_s, current_phase, ai, aname]
				if severed != null and not wing_tri.intersect_segment(inv_s * a0, inv_s * a1).is_empty():
					hull_limb_collisions += 1
					hull_hit_phases[current_phase] = int(hull_hit_phases.get(current_phase, 0)) + 1
					if first_hull_collision.is_empty():
						first_hull_collision = "t=%.2f phase=%s arm=%d %s hit severed" % [t_s, current_phase, ai, aname]

		# Check doorway clearance: must never cross x = door_pos.x unless door is open & centered in doorway!
		if p.x < door_pos.x + 0.55 and p.x > door_pos.x - 0.55:
			if door_open_amount < 0.85 or absf(p.z - door_pos.z) > 0.65:
				door_clip_errors += 1

		# Obstacle clearance checks against scaffold posts, scissor lift, and all 3 pad supply stations
		var p2 := Vector2(p.x, p.z)
		for post in post_centers:
			if p.y - 0.85 < 3.55:
				min_obstacle_clearance = minf(min_obstacle_clearance, p2.distance_to(post) - 0.32)
		for obs_box: AABB in [lift_box, loc1_box, loc2_box, loc3_box]:
			min_obstacle_clearance = minf(min_obstacle_clearance, _seg_dist_to_aabb_xz(p, obs_box) - 0.24)

		# Platform edge margin (excluding when walking inside the enclosed Astra Station corridor bridge!)
		var in_corridor := absf(p.z - door_pos.z) < 1.25 and p.x <= -10.0
		if not in_corridor:
			min_platform_margin = minf(min_platform_margin, minf(13.7 - (absf(p.x) + 0.4), 17.2 - (absf(p.z) + 0.4)))

	# Check the in-flight assembly, then the transition to the empty repair bay.
	advance_to(280.0, false)
	var join_err := craft.transform.origin.distance_to(severed.transform.origin) if severed != null else 0.0
	var strikes_end: PackedVector4Array = scar_mat.get_shader_parameter("strikes") if scar_mat != null else PackedVector4Array()
	var scars_cleared := strikes_end.size() >= 2 and strikes_end[0].w <= 0.001 and strikes_end[1].w <= 0.001
	var seams_complete := (
		(weld_seam_1["ribbon"] as Node3D).visible
		and (weld_seam_2["ribbon"] as Node3D).visible
		and (weld_seam_3["ribbon"] as Node3D).visible
		and (center_join_seam["ribbon"] as Node3D).visible
	)
	var equipment_mounted := (
		installed_patch.visible
		and mounted_radar_root.visible
		and mounted_radar_bar.rotation.y > 0.1
		and mounted_gun_port.visible
		and mounted_gun_stbd.visible
	)
	advance_to(SEQUENCE_DURATION + 1.0, false)
	var departed_cleanly := (not craft.visible) and robot_inside_station and door_closed_after

	# Restore caller's exact session clock
	advance_to(saved_age, saved_red)

	var visited_cnt := (1 if loc_visits[1] else 0) + (1 if loc_visits[2] else 0) + (1 if loc_visits[3] else 0)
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
		"exhaust_samples": exhaust_samples,
		"exhaust_gaps": exhaust_gaps,
		"max_throttle_step": max_throttle_step,
		"hull_limb_collisions": hull_limb_collisions,
		"first_hull_collision": first_hull_collision,
		"hull_hit_phases": hull_hit_phases,
		"min_welding_bot_clearance": min_welding_bot_clearance,
		"min_drone_clearance": min_drone_clearance,
		"door_clip_errors": door_clip_errors,
		"pad_locations_visited": visited_cnt,
		"white_patch_persisted": white_patch_seen and (not white_patch_disappeared),
		"scars_cleared": scars_cleared,
		"seams_complete": seams_complete,
		"equipment_mounted": equipment_mounted,
		"halves_join_error": join_err,
		"departed_cleanly": departed_cleanly,
		"max_planted_skate": max_planted_skate,
		"skate_frames": skate_frames,
		"max_arm_joint_speed": max_arm_joint_speed,
		"max_arm_joint_at": max_arm_joint_at,
		"max_leg_joint_speed": max_leg_joint_speed,
		"max_yaw_rate": max_yaw_rate,
		"max_hand_reach_error": max_hand_reach_error,
		"torso_hull_hits": torso_hull_hits,
		"min_shin_gap": min_shin_gap,
		"min_part_head_gap": min_part_head_gap,
		"min_pod_part_gap": min_pod_part_gap,
		"min_pod_arm_gap": min_pod_arm_gap,
		"rcs_samples": rcs_samples,
		"rcs_leaks": rcs_leaks,
		"rcs_wrong_side": rcs_wrong_side,
		"min_shin_at": min_shin_at,
	}

