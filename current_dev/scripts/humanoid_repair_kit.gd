class_name HumanoidRepairKit
extends RefCounted
## Builds conformable hull-matching replacement plates, progressive 3D metallic
## weld seams, the three repair-pad supply stations, shipboard radar/gun mounts,
## and the Astra Station crew access corridor with motorized parting blast doors.

const Fittings := preload("res://scripts/hangar_fittings.gd")
const RepairHull := preload("res://scripts/repair_hull.gd")
const WELD_SEAM_SHADER := preload("res://shaders/weld_seam.gdshader")
const WELD_BEAD_TEX := preload("res://assets/textures/weld_seam_bead.png")

const DOOR_AMBER := Color("#f5a638")
const DOOR_GREEN := Color("#6ef5a8")

# Clip triangles of `hull_mesh` against an 8-sided chamfered rectangle in local XZ
# so the resulting replacement skin plate has the EXACT curvature, vertex colors,
# painted deck markings, normals, and UVs of the ship's own hull.
static func build_conformable_hull_patch(
	hull_mesh: Mesh,
	center_xz: Vector2,
	half_xz: Vector2,
	y_min: float,
	hull_material: Material,
	plate_thickness: float = 0.036
) -> Dictionary:
	var arrays := hull_mesh.surface_get_arrays(0)
	var src_v: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var src_n: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var src_c: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
	var src_uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	var src_idx: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]

	# Half-planes n.x * (x - cx) + n.y * (z - cz) <= limit
	var planes: Array[Vector3] = [
		Vector3(1.0, 0.0, half_xz.x),
		Vector3(-1.0, 0.0, half_xz.x),
		Vector3(0.0, 1.0, half_xz.y),
		Vector3(0.0, -1.0, half_xz.y),
		Vector3(1.0 / half_xz.x, 1.0 / half_xz.y, 1.76),
		Vector3(-1.0 / half_xz.x, 1.0 / half_xz.y, 1.76),
		Vector3(1.0 / half_xz.x, -1.0 / half_xz.y, 1.76),
		Vector3(-1.0 / half_xz.x, -1.0 / half_xz.y, 1.76),
	]

	var out_v := PackedVector3Array()
	var out_n := PackedVector3Array()
	var out_c := PackedColorArray()
	var out_uv := PackedVector2Array()
	var out_idx := PackedInt32Array()
	var avg_nrm := Vector3.ZERO
	var sum_pos := Vector3.ZERO

	for t_i in range(0, src_idx.size(), 3):
		var i0 := src_idx[t_i]
		var i1 := src_idx[t_i + 1]
		var i2 := src_idx[t_i + 2]
		var v0 := src_v[i0]
		var v1 := src_v[i1]
		var v2 := src_v[i2]
		if v0.y < y_min and v1.y < y_min and v2.y < y_min:
			continue
		var tri_n := (src_n[i0] + src_n[i1] + src_n[i2]).normalized()
		if tri_n.y < 0.22:
			continue
		# Quick XZ reject
		var min_x := minf(v0.x, minf(v1.x, v2.x))
		var max_x := maxf(v0.x, maxf(v1.x, v2.x))
		var min_z := minf(v0.z, minf(v1.z, v2.z))
		var max_z := maxf(v0.z, maxf(v1.z, v2.z))
		if max_x < center_xz.x - half_xz.x or min_x > center_xz.x + half_xz.x:
			continue
		if max_z < center_xz.y - half_xz.y or min_z > center_xz.y + half_xz.y:
			continue

		var poly: Array[Dictionary] = [
			{"v": v0, "n": src_n[i0], "c": src_c[i0], "uv": src_uv[i0]},
			{"v": v1, "n": src_n[i1], "c": src_c[i1], "uv": src_uv[i1]},
			{"v": v2, "n": src_n[i2], "c": src_c[i2], "uv": src_uv[i2]},
		]
		for pl in planes:
			if poly.is_empty():
				break
			var clipped: Array[Dictionary] = []
			var cnt := poly.size()
			for p_i in cnt:
				var cur := poly[p_i]
				var nxt := poly[(p_i + 1) % cnt]
				var cv: Vector3 = cur["v"]
				var nv: Vector3 = nxt["v"]
				var dc := pl.x * (cv.x - center_xz.x) + pl.y * (cv.z - center_xz.y) - pl.z
				var dn := pl.x * (nv.x - center_xz.x) + pl.y * (nv.z - center_xz.y) - pl.z
				var cur_in := dc <= 0.0
				var nxt_in := dn <= 0.0
				if cur_in:
					clipped.append(cur)
				if cur_in != nxt_in:
					var alpha := clampf(dc / (dc - dn), 0.0, 1.0)
					clipped.append({
						"v": cv.lerp(nv, alpha),
						"n": (cur["n"] as Vector3).lerp(nxt["n"] as Vector3, alpha).normalized(),
						"c": (cur["c"] as Color).lerp(nxt["c"] as Color, alpha),
						"uv": (cur["uv"] as Vector2).lerp(nxt["uv"] as Vector2, alpha),
					})
			poly = clipped

		if poly.size() < 3:
			continue
		var base := out_v.size()
		for vert in poly:
			var pv: Vector3 = vert["v"]
			var pn: Vector3 = vert["n"]
			out_v.append(pv)
			out_n.append(pn)
			out_c.append(vert["c"] as Color)
			out_uv.append(vert["uv"] as Vector2)
			avg_nrm += pn
			sum_pos += pv
		for k in range(1, poly.size() - 1):
			out_idx.append_array(PackedInt32Array([base, base + k, base + k + 1]))

	var centroid := (sum_pos / float(maxi(1, out_v.size())))
	var patch_nrm := avg_nrm.normalized() if avg_nrm.length_squared() > 1e-5 else Vector3.UP

	var skin_mesh := ArrayMesh.new()
	if not out_v.is_empty():
		var skin_arrays := []
		skin_arrays.resize(Mesh.ARRAY_MAX)
		skin_arrays[Mesh.ARRAY_VERTEX] = out_v
		skin_arrays[Mesh.ARRAY_NORMAL] = out_n
		skin_arrays[Mesh.ARRAY_COLOR] = out_c
		skin_arrays[Mesh.ARRAY_TEX_UV] = out_uv
		skin_arrays[Mesh.ARRAY_INDEX] = out_idx
		skin_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, skin_arrays)

	# Compute exact raycast 8-corner boundary loop on `hull_mesh` for the edge bevel skirt & weld seam!
	var tri := hull_mesh.generate_triangle_mesh()
	var cut_f := 0.76  # since (1.0) + (0.76) = 1.76 chamfer plane!
	var corner_uvs: Array[Vector2] = [
		Vector2(-cut_f, -1.0), Vector2(cut_f, -1.0),
		Vector2(1.0, -cut_f), Vector2(1.0, cut_f),
		Vector2(cut_f, 1.0), Vector2(-cut_f, 1.0),
		Vector2(-1.0, cut_f), Vector2(-1.0, -cut_f),
	]
	var perim_pts := PackedVector3Array()
	var perim_nrms := PackedVector3Array()
	for cuv in corner_uvs:
		var px := center_xz.x + cuv.x * half_xz.x
		var pz := center_xz.y + cuv.y * half_xz.y
		var hit := tri.intersect_segment(Vector3(px, 5.0, pz), Vector3(px, y_min - 0.35, pz))
		if not hit.is_empty():
			perim_pts.append(Vector3(hit["position"]))
			perim_nrms.append(Vector3(hit["normal"]).normalized())
		else:
			perim_pts.append(Vector3(px, centroid.y, pz))
			perim_nrms.append(patch_nrm)

	# Build beveled steel edge skirt so the plate has crisp physical thickness before morphing flush
	var rim_kit := IndustrialArt.new()
	for i in perim_pts.size():
		var j := (i + 1) % perim_pts.size()
		var a_top := perim_pts[i]
		var b_top := perim_pts[j]
		var a_bot := a_top - perim_nrms[i] * (plate_thickness + 0.012)
		var b_bot := b_top - perim_nrms[j] * (plate_thickness + 0.012)
		var edge_out := (b_top - a_top).cross(patch_nrm).normalized()
		rim_kit.panel(a_top, b_top, b_bot, a_bot, IndustrialArt.ALLOY, IndustrialArt.STEEL, edge_out)
		# Small tack-clamp bosses at midpoints of the 4 cardinal edges
		if i % 2 == 0:
			var mid_p := a_top.lerp(b_top, 0.5)
			var mid_n := (perim_nrms[i] + perim_nrms[j]).normalized()
			rim_kit.rod(mid_p - mid_n * 0.01, mid_p + mid_n * 0.022, 0.024, IndustrialArt.IRON, IndustrialArt.STEEL, 6)

	var holder := Node3D.new()
	var skin_mi := MeshInstance3D.new()
	skin_mi.name = "HullSkinPlate"
	skin_mi.mesh = skin_mesh
	skin_mi.material_override = hull_material
	skin_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	holder.add_child(skin_mi)

	var rim_mi := rim_kit.instance(FleetArt.scenery)
	rim_mi.name = "PlateBevelRim"
	holder.add_child(rim_mi)

	# Also build a standalone carried/rack preview node centered at its own centroid!
	var carry_holder := Node3D.new()
	var carry_inner := Node3D.new()
	carry_inner.position = -centroid
	var c_skin := MeshInstance3D.new()
	c_skin.mesh = skin_mesh
	c_skin.material_override = hull_material
	c_skin.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	carry_inner.add_child(c_skin)
	var c_rim := rim_kit.instance(FleetArt.scenery)
	carry_inner.add_child(c_rim)
	carry_holder.add_child(carry_inner)

	return {
		"installed_node": holder,
		"skin_mi": skin_mi,
		"rim_mi": rim_mi,
		"carry_node": carry_holder,
		"centroid": centroid,
		"normal": patch_nrm,
		"thickness": plate_thickness,
		"perim_pts": perim_pts,
		"perim_nrms": perim_nrms,
	}

# Build a continuous 3D arched stacked-dime weld ribbon (with GIMP 3.2.8 texture &
# incandescent cooling shader) raycast-snapped directly onto `tri`!
static func build_progressive_weld_seam(
	tri: TriangleMesh,
	control_pts: PackedVector3Array,
	closed: bool,
	total_segments: int,
	strip_half_width: float = 0.056
) -> Dictionary:
	var raw_pts := PackedVector3Array()
	var raw_nrms := PackedVector3Array()
	var edge_count := control_pts.size() if closed else (control_pts.size() - 1)
	var per_edge := maxi(3, int(ceilf(float(total_segments) / float(maxi(1, edge_count)))))

	for e_i in edge_count:
		var a := control_pts[e_i]
		var b := control_pts[(e_i + 1) % control_pts.size()]
		var limit := per_edge if (closed or e_i < edge_count - 1) else (per_edge + 1)
		for s_i in limit:
			var u := float(s_i) / float(per_edge)
			var p := a.lerp(b, u)
			var hit := tri.intersect_segment(p + Vector3(0.0, 1.4, -0.12), p + Vector3(0.0, -1.4, 0.12))
			if hit.is_empty():
				hit = tri.intersect_segment(p + Vector3.UP * 2.2, p + Vector3.DOWN * 2.2)
			if not hit.is_empty():
				raw_pts.append(Vector3(hit["position"]))
				raw_nrms.append(Vector3(hit["normal"]).normalized())
			else:
				raw_pts.append(p)
				raw_nrms.append(Vector3.UP)

	if closed and raw_pts.size() >= 2:
		raw_pts.append(raw_pts[0])
		raw_nrms.append(raw_nrms[0])

	var cum_len := PackedFloat32Array()
	cum_len.resize(raw_pts.size())
	var total_len := 0.0
	for i in raw_pts.size():
		if i > 0:
			total_len += raw_pts[i - 1].distance_to(raw_pts[i])
		cum_len[i] = total_len
	total_len = maxf(total_len, 0.001)

	# 5-point arched cross-section across strip [-strip_half_width .. +strip_half_width]
	var prof_u := [-1.0, -0.40, 0.0, 0.40, 1.0]
	var prof_tex_u := [0.0, 0.30, 0.50, 0.70, 1.0]
	var prof_lift := [0.004, 0.007, 0.019, 0.007, 0.004]
	var cols := prof_u.size()

	var verts := PackedVector3Array()
	var nrms := PackedVector3Array()
	var uvs := PackedVector2Array()
	var uv2s := PackedVector2Array()
	var idx := PackedInt32Array()

	for i in raw_pts.size():
		var p := raw_pts[i]
		var n := raw_nrms[i]
		var prev_p := raw_pts[maxi(0, i - 1)]
		var next_p := raw_pts[mini(raw_pts.size() - 1, i + 1)]
		var tang := (next_p - prev_p).normalized()
		if tang.length_squared() < 1e-5:
			tang = Vector3.FORWARD
		var side := tang.cross(n).normalized()
		if side.length_squared() < 1e-5:
			side = Vector3.RIGHT
		var prog_v := cum_len[i] / total_len
		var tex_v := cum_len[i] * 2.25
		for c_i in cols:
			var lat := float(prof_u[c_i]) * strip_half_width
			var lift := float(prof_lift[c_i])
			var slope_n := (n - side * (float(prof_u[c_i]) * 0.38)).normalized()
			verts.append(p + side * lat + n * lift)
			nrms.append(slope_n)
			uvs.append(Vector2(float(prof_tex_u[c_i]), tex_v))
			uv2s.append(Vector2(float(prof_tex_u[c_i]), prog_v))

	for i in range(raw_pts.size() - 1):
		var row_a := i * cols
		var row_b := (i + 1) * cols
		for c_i in range(cols - 1):
			var a := row_a + c_i
			var b := a + 1
			var c := row_b + c_i
			var d := c + 1
			idx.append_array(PackedInt32Array([a, b, d, a, d, c]))

	var ribbon_mesh := ArrayMesh.new()
	if not verts.is_empty():
		var arr := []
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = verts
		arr[Mesh.ARRAY_NORMAL] = nrms
		arr[Mesh.ARRAY_TEX_UV] = uvs
		arr[Mesh.ARRAY_TEX_UV2] = uv2s
		arr[Mesh.ARRAY_INDEX] = idx
		ribbon_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)

	var mat := ShaderMaterial.new()
	mat.shader = WELD_SEAM_SHADER
	mat.set_shader_parameter("bead_tex", WELD_BEAD_TEX)
	mat.set_shader_parameter("progress", 0.0)
	mat.set_shader_parameter("active_arc", false)

	var root_node := Node3D.new()
	root_node.name = "ProgressiveWeldSeam"
	var ribbon_mi := MeshInstance3D.new()
	ribbon_mi.name = "WeldRibbon"
	ribbon_mi.mesh = ribbon_mesh
	ribbon_mi.material_override = mat
	ribbon_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ribbon_mi.hide()
	root_node.add_child(ribbon_mi)

	var fracs := PackedFloat32Array()
	fracs.resize(raw_pts.size())
	for i in raw_pts.size():
		fracs[i] = cum_len[i] / total_len

	return {
		"root": root_node,
		"ribbon": ribbon_mi,
		"material": mat,
		"pts": raw_pts,
		"normals": raw_nrms,
		"fracs": fracs,
	}

static func set_weld_seam_progress(seam: Dictionary, progress: float, actively_welding: bool) -> Dictionary:
	var ribbon: MeshInstance3D = seam["ribbon"]
	var mat: ShaderMaterial = seam["material"]
	var clamped := clampf(progress, 0.0, 1.0)
	ribbon.visible = clamped > 0.001
	mat.set_shader_parameter("progress", clamped)
	mat.set_shader_parameter("active_arc", actively_welding)
	return seam_tip(seam, clamped)

# Side-effect-free arc-front position (seam-local) and surface normal at `progress` along the seam.
static func seam_tip(seam: Dictionary, progress: float) -> Dictionary:
	var pts: PackedVector3Array = seam["pts"]
	var nrms: PackedVector3Array = seam["normals"]
	var fracs: PackedFloat32Array = seam["fracs"]
	var clamped := clampf(progress, 0.0, 1.0)
	if pts.is_empty():
		return {"tip": Vector3.ZERO, "normal": Vector3.UP}
	var count := pts.size()
	var i0 := 0
	for k in range(count - 1):
		if fracs[k + 1] >= clamped:
			i0 = k
			break
		i0 = k
	var i1 := mini(count - 1, i0 + 1)
	var span := maxf(0.00001, fracs[i1] - fracs[i0])
	var alpha := clampf((clamped - fracs[i0]) / span, 0.0, 1.0)
	var cur_nrm := nrms[i0].lerp(nrms[i1], alpha).normalized()
	var cur_tip := pts[i0].lerp(pts[i1], alpha) + cur_nrm * 0.018
	return {"tip": cur_tip, "normal": cur_nrm}

# Pad Location 2: FreeCAD 26.3 Hull-Skin Easel & Marine-Radar Calibration Bench
static func build_pad_station_2() -> Node3D:
	var model := FleetArt.model("hangar_radar_skin_bench", "ground")
	model.name = "RadarSkinBench"
	return model

# Pad Location 3: FreeCAD 26.3 Heavy Ordnance & Hull-Armor Skid
static func build_pad_station_3() -> Node3D:
	var model := FleetArt.model("hangar_ordnance_skid", "ground")
	model.name = "OrdnanceArmorSkid"
	return model

# FreeCAD 26.3 shipboard armored gun barbette + quad-plasma cannon assembly
static func build_bow_gun_assembly(hull_material: Material) -> Node3D:
	var root := Node3D.new()
	var barbette := FleetArt.model("hangar_bow_gun_mount", "ground")
	barbette.name = "BowGunBarbette"
	for part: MeshInstance3D in barbette.find_children("*", "MeshInstance3D", true, false):
		part.material_override = hull_material
	if barbette.get_child_count() > 0 and barbette.get_child(0) is MeshInstance3D:
		(barbette.get_child(0) as MeshInstance3D).material_override = hull_material
	root.add_child(barbette)

	var gun := FleetArt.model("quad_plasma", "guns")
	gun.name = "BowQuadPlasma"
	gun.scale = Vector3.ONE * 0.90
	gun.position = Vector3(0.0, 0.14, -0.10)
	for part: MeshInstance3D in gun.find_children("*", "MeshInstance3D", true, false):
		part.material_override = hull_material
	if gun.get_child_count() > 0 and gun.get_child(0) is MeshInstance3D:
		(gun.get_child(0) as MeshInstance3D).material_override = hull_material
	root.add_child(gun)
	return root

# FreeCAD 26.3 Astra Station Crew Airlock Portal + Structural Corridor Bridge into Station Wall
static func build_station_crew_doorway(parent_slip: Node3D, door_pos: Vector3) -> Dictionary:
	var root := Node3D.new()
	root.name = "StationCrewAccess"
	root.position = door_pos  # (-12.6, 0.0, -13.2) in slip coords; -X leads straight into Astra Station!
	parent_slip.add_child(root)

	var portal := FleetArt.model("hangar_airlock_frame", "ground")
	portal.name = "AirlockFrame"
	root.add_child(portal)

	# Sloped pad approach ramp rising cleanly from pad deck (y=-0.22) up over the pad-edge curb pipe to y=+0.06!
	var bridge_kit := IndustrialArt.new()
	var r_top_a := Vector3(0.36, 0.055, -1.56)
	var r_top_b := Vector3(0.36, 0.055, 1.56)
	var r_bot_a := Vector3(1.42, -0.22, -1.56)
	var r_bot_b := Vector3(1.42, -0.22, 1.56)
	bridge_kit.panel(r_top_a, r_top_b, r_bot_b, r_bot_a, Color("#566874"), IndustrialArt.STEEL)
	bridge_kit.box(Vector3(0.10, -0.11, 0.0), Vector3(0.95, 0.22, 3.32), IndustrialArt.IRON, 0.02)
	for tread_i in 4:
		var tx := 0.54 + float(tread_i) * 0.23
		var ty := lerpf(0.055, -0.22, (tx - 0.36) / 1.06) + 0.008
		bridge_kit.box(Vector3(tx, ty, 0.0), Vector3(0.06, 0.015, 2.40), IndustrialArt.SAFETY, 0.004)
	# Structural bridge spanning from the vestibule (-8.8m) straight into Astra Station's port wall (-30.0m)
	bridge_kit.box(Vector3(-19.4, 3.22, 0.0), Vector3(21.4, 0.36, 3.72), Color("#3c4c58"), 0.05)
	bridge_kit.box(Vector3(-19.4, -0.18, 0.0), Vector3(21.4, 0.42, 3.72), IndustrialArt.IRON, 0.05)
	for sz: float in [-1.0, 1.0]:
		bridge_kit.box(Vector3(-19.4, 0.68, sz * 1.68), Vector3(21.2, 1.34, 0.26), Color("#465864"), 0.04)
		bridge_kit.box(Vector3(-19.4, 2.66, sz * 1.68), Vector3(21.2, 0.80, 0.26), Color("#465864"), 0.04)
		bridge_kit.box(Vector3(-19.4, 1.82, sz * 1.66), Vector3(20.8, 0.94, 0.10), Color("#203a4e"), 0.01, Basis.IDENTITY, IndustrialArt.GLASS)
		bridge_kit.box(Vector3(-19.4, 0.28, sz * 1.84), Vector3(21.2, 0.15, 0.08), IndustrialArt.SAFETY, 0.01)
		bridge_kit.rail(Vector3(-1.2, -0.35, sz * 1.56), Vector3(-7.4, -5.20, sz * 1.56), Vector2(0.32, 0.36), IndustrialArt.IRON)
		bridge_kit.rail(Vector3(-29.0, -5.80, sz * 1.56), Vector3(-20.8, -0.35, sz * 1.56), Vector2(0.34, 0.38), IndustrialArt.IRON)
	root.add_child(bridge_kit.instance(FleetArt.scenery))
	StageArt.shadow(root, Vector3(0.45, -0.22, 0.0), Vector2(1.95, 3.85), 0.58)

	# Motorized Interlocking FreeCAD 26.3 Parting Blast Door Leaves
	var leaf_fore := FleetArt.model("hangar_airlock_leaf", "ground")
	leaf_fore.name = "BlastDoorLeaf_Fore"
	root.add_child(leaf_fore)

	var leaf_aft := FleetArt.model("hangar_airlock_leaf", "ground")
	leaf_aft.name = "BlastDoorLeaf_Aft"
	leaf_aft.rotation.y = PI
	root.add_child(leaf_aft)

	# Illuminated Overhead Status Indicator Strip (Amber = Repairs Active, Green = Clear to Enter)
	var status_amber := IndustrialArt.new()
	status_amber.box(Vector3(0.31, 2.98, 0.0), Vector3(0.05, 0.16, 1.68), DOOR_AMBER, 0.01, Basis.IDENTITY, IndustrialArt.LIGHT)
	var amber_mi := status_amber.instance(FleetArt.scenery)
	root.add_child(amber_mi)

	var status_green := IndustrialArt.new()
	status_green.box(Vector3(0.31, 2.98, 0.0), Vector3(0.05, 0.16, 1.68), DOOR_GREEN, 0.01, Basis.IDENTITY, IndustrialArt.SIGNAL)
	var green_mi := status_green.instance(FleetArt.scenery)
	green_mi.hide()
	root.add_child(green_mi)

	var hall_light := OmniLight3D.new()
	hall_light.position = Vector3(-2.4, 2.35, 0.0)
	hall_light.light_color = Color("#ffdca2")
	hall_light.light_energy = 0.0
	hall_light.omni_range = 9.5
	hall_light.shadow_enabled = false
	hall_light.hide()
	root.add_child(hall_light)

	return {
		"root": root,
		"leaf_fore": leaf_fore,
		"leaf_aft": leaf_aft,
		"amber_mi": amber_mi,
		"green_mi": green_mi,
		"hall_light": hall_light,
	}

static func set_door_state(door: Dictionary, open_amount: float, green_ready: bool, reduced: bool) -> void:
	var u := smoothstep(0.0, 1.0, clampf(open_amount, 0.0, 1.0))
	var slide := u * 0.92
	(door["leaf_fore"] as Node3D).position.z = -slide
	(door["leaf_aft"] as Node3D).position.z = slide
	(door["amber_mi"] as MeshInstance3D).visible = not green_ready
	(door["green_mi"] as MeshInstance3D).visible = green_ready
	var hl := door["hall_light"] as OmniLight3D
	hl.visible = u > 0.03 and not reduced
	hl.light_energy = 2.15 * u if hl.visible else 0.0
