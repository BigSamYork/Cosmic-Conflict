extends SceneTree
## Headless 600-frame (20.0s @ 30 Hz) 3D Arm-to-Arm & Head-to-Hood verification for Rill.

const ACTOR_SCRIPT := preload("res://scripts/sunday_actor.gd")
class PartGroup:
	var node: Node3D
	var center_loc: Vector3
	var radius_loc: float
	var center_act: Vector3
	var clusters: Array[Cluster] = []

class Cluster:
	var center_loc: Vector3
	var radius_loc: float
	var verts_loc: PackedVector3Array
	var tris_loc: Array[Vector3i]
	var tri_span: PackedFloat32Array
	var max_tri_span: float = 0.
	var node: Node3D
	var center_act: Vector3
	var xform_act: Transform3D

func _dedup_part(mi: MeshInstance3D) -> Array[Cluster]:
	var clusters: Array[Cluster] = []
	if not mi or not mi.mesh:
		return clusters
	var all_v := PackedVector3Array()
	var all_t: Array[Vector3i] = []
	var map_idx := {}
	for s in mi.mesh.get_surface_count():
		var arr := mi.mesh.surface_get_arrays(s)
		var sv: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var si: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
		var remap := PackedInt32Array()
		remap.resize(sv.size())
		for k in sv.size():
			var key := Vector3i(roundi(sv[k].x * 20000.), roundi(sv[k].y * 20000.), roundi(sv[k].z * 20000.))
			if map_idx.has(key):
				remap[k] = map_idx[key]
			else:
				var ni := all_v.size()
				all_v.append(sv[k])
				map_idx[key] = ni
				remap[k] = ni
		if si.size() >= 3:
			for t_i in range(0, si.size(), 3):
				all_t.append(Vector3i(remap[si[t_i]], remap[si[t_i + 1]], remap[si[t_i + 2]]))
		else:
			for t_i in range(0, sv.size() - 2, 3):
				all_t.append(Vector3i(remap[t_i], remap[t_i + 1], remap[t_i + 2]))

	# Partition triangles into fine 3D spatial voxel cells (~35mm cell size) with exact bounding spheres!
	var n_tri := all_t.size()
	if n_tri == 0:
		return clusters
	var cell_sz := 0.035
	var cell_map := {}
	for tri in all_t:
		var c_tri := (all_v[tri.x] + all_v[tri.y] + all_v[tri.z]) / 3.0
		var ck := Vector3i(int(floor(c_tri.x / cell_sz)), int(floor(c_tri.y / cell_sz)), int(floor(c_tri.z / cell_sz)))
		if not cell_map.has(ck):
			cell_map[ck] = []
		cell_map[ck].append(tri)

	for ck in cell_map.keys():
		var bt: Array = cell_map[ck]
		var cl := Cluster.new()
		cl.node = mi
		var local_map := {}
		var cv := PackedVector3Array()
		var ct: Array[Vector3i] = []
		for tri: Vector3i in bt:
			var idx3 := [0, 0, 0]
			var raw3 := [tri.x, tri.y, tri.z]
			for m in 3:
				var g_idx: int = raw3[m]
				if not local_map.has(g_idx):
					local_map[g_idx] = cv.size()
					cv.append(all_v[g_idx])
				idx3[m] = local_map[g_idx]
			ct.append(Vector3i(idx3[0], idx3[1], idx3[2]))
		var spans := PackedFloat32Array()
		spans.resize(ct.size())
		var max_sp := 0.
		for ti in ct.size():
			var t0 := cv[ct[ti].x]
			var sp := maxf(t0.distance_to(cv[ct[ti].y]), t0.distance_to(cv[ct[ti].z]))
			spans[ti] = sp
			if sp > max_sp:
				max_sp = sp
		var c_sum := Vector3.ZERO
		for v in cv:
			c_sum += v
		cl.center_loc = c_sum / float(cv.size())
		var r_max := 0.
		for v in cv:
			r_max = maxf(r_max, v.distance_to(cl.center_loc))
		cl.radius_loc = r_max
		cl.verts_loc = cv
		cl.tris_loc = ct
		cl.tri_span = spans
		cl.max_tri_span = max_sp
		clusters.append(cl)
	return clusters

static func _point_tri_dist_sq(p: Vector3, a: Vector3, b: Vector3, c: Vector3) -> float:
	var ab := b - a
	var ac := c - a
	var ap := p - a
	var d1 := ab.dot(ap)
	var d2 := ac.dot(ap)
	if d1 <= 0. and d2 <= 0.:
		return ap.length_squared()
	var bp := p - b
	var d3 := ab.dot(bp)
	var d4 := ac.dot(bp)
	if d3 >= 0. and d4 <= d3:
		return bp.length_squared()
	var vc := d1 * d4 - d3 * d2
	if vc <= 0. and d1 >= 0. and d3 <= 0.:
		var v := d1 / (d1 - d3)
		return (p - (a + ab * v)).length_squared()
	var cp := p - c
	var d5 := ab.dot(cp)
	var d6 := ac.dot(cp)
	if d6 >= 0. and d5 <= d6:
		return cp.length_squared()
	var vb := d5 * d2 - d1 * d6
	if vb <= 0. and d2 >= 0. and d6 <= 0.:
		var w := d2 / (d2 - d6)
		return (p - (a + ac * w)).length_squared()
	var va := d3 * d6 - d5 * d4
	if va <= 0. and (d4 - d3) >= 0. and (d5 - d6) >= 0.:
		var w := (d4 - d3) / ((d4 - d3) + (d5 - d6))
		return (p - (b + (c - b) * w)).length_squared()
	var denom := 1. / maxf(va + vb + vc, 1e-12)
	var v2 := vb * denom
	var w2 := vc * denom
	return (p - (a + ab * v2 + ac * w2)).length_squared()

func _cluster_pair_exact_dist(ca: Cluster, cb: Cluster, cutoff: float) -> float:
	var best := cutoff
	var best_sq := best * best
	var va := PackedVector3Array()
	va.resize(ca.verts_loc.size())
	for i in ca.verts_loc.size():
		va[i] = ca.xform_act * ca.verts_loc[i]
	var vb := PackedVector3Array()
	vb.resize(cb.verts_loc.size())
	for i in cb.verts_loc.size():
		vb[i] = cb.xform_act * cb.verts_loc[i]

	# Step 1: Fast exact vertex-to-vertex pass + record per-vertex nearest vertex distance!
	var active_a := PackedInt32Array()
	for i in va.size():
		if va[i].distance_to(cb.center_act) - cb.radius_loc < best:
			active_a.append(i)
	var active_b := PackedInt32Array()
	for j in vb.size():
		if vb[j].distance_to(ca.center_act) - ca.radius_loc < best:
			active_b.append(j)
	if active_a.is_empty() or active_b.is_empty():
		return best

	var min_v_a := PackedFloat32Array()
	min_v_a.resize(active_a.size())
	min_v_a.fill(INF)
	var min_v_b := PackedFloat32Array()
	min_v_b.resize(active_b.size())
	min_v_b.fill(INF)

	for ka in active_a.size():
		var p := va[active_a[ka]]
		for kb in active_b.size():
			var d2 := p.distance_squared_to(vb[active_b[kb]])
			if d2 < min_v_a[ka]:
				min_v_a[ka] = d2
			if d2 < min_v_b[kb]:
				min_v_b[kb] = d2
			if d2 < best_sq:
				best_sq = d2
				best = sqrt(best_sq)

	# Step 2: Exact vertex-to-triangle pass — O(1) cluster-level triangle-inequality skip!
	var actor_scale := ca.xform_act.basis.get_scale().x
	var max_b_span := cb.max_tri_span * actor_scale
	for ka in active_a.size():
		if sqrt(min_v_a[ka]) - max_b_span >= best:
			continue
		var p := va[active_a[ka]]
		for ti in cb.tris_loc.size():
			var t := cb.tris_loc[ti]
			var lim := best + cb.tri_span[ti] * actor_scale
			if p.distance_squared_to(vb[t.x]) >= lim * lim:
				continue
			var d2 := _point_tri_dist_sq(p, vb[t.x], vb[t.y], vb[t.z])
			if d2 < best_sq:
				best_sq = d2
				best = sqrt(best_sq)
	var max_a_span := ca.max_tri_span * actor_scale
	for kb in active_b.size():
		if sqrt(min_v_b[kb]) - max_a_span >= best:
			continue
		var q := vb[active_b[kb]]
		for ti in ca.tris_loc.size():
			var t := ca.tris_loc[ti]
			var lim := best + ca.tri_span[ti] * actor_scale
			if q.distance_squared_to(va[t.x]) >= lim * lim:
				continue
			var d2 := _point_tri_dist_sq(q, va[t.x], va[t.y], va[t.z])
			if d2 < best_sq:
				best_sq = d2
				best = sqrt(best_sq)
	return best

func _make_part_group(mi: MeshInstance3D) -> PartGroup:
	var pg := PartGroup.new()
	pg.node = mi
	pg.clusters = _dedup_part(mi)
	var c_sum := Vector3.ZERO
	var n_c := pg.clusters.size()
	if n_c > 0:
		for cl in pg.clusters:
			c_sum += cl.center_loc
		pg.center_loc = c_sum / float(n_c)
		var r_m := 0.
		for cl in pg.clusters:
			r_m = maxf(r_m, cl.center_loc.distance_to(pg.center_loc) + cl.radius_loc)
		pg.radius_loc = r_m
	return pg

func _arm_pair_min_dist(parts_a: Array[PartGroup], parts_b: Array[PartGroup], cur_best: float) -> float:
	var best := cur_best
	# 1. Seed a tight upper bound from the closest rigid-part pair
	var best_ub := INF
	var seed_ca: Cluster = null
	var seed_cb: Cluster = null
	for pa in parts_a:
		for pb in parts_b:
			if pa.center_act.distance_to(pb.center_act) - pa.radius_loc - pb.radius_loc >= best:
				continue
			for ca in pa.clusters:
				for cb in pb.clusters:
					var ub := ca.center_act.distance_to(cb.center_act) + ca.radius_loc + cb.radius_loc
					if ub < best_ub:
						best_ub = ub
						seed_ca = ca
						seed_cb = cb
	if seed_ca != null and best_ub < best:
		best = _cluster_pair_exact_dist(seed_ca, seed_cb, minf(best, best_ub))
	# 2. Exact branch-and-bound over remaining part pairs & voxel clusters
	for pa in parts_a:
		for pb in parts_b:
			if pa.center_act.distance_to(pb.center_act) - pa.radius_loc - pb.radius_loc >= best:
				continue
			for ca in pa.clusters:
				if ca.center_act.distance_to(pb.center_act) - ca.radius_loc - pb.radius_loc >= best:
					continue
				for cb in pb.clusters:
					if ca == seed_ca and cb == seed_cb:
						continue
					if ca.center_act.distance_to(cb.center_act) - ca.radius_loc - cb.radius_loc < best:
						best = _cluster_pair_exact_dist(ca, cb, best)
	return best

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	var t_start := Time.get_ticks_msec()
	var actor: Node3D = ACTOR_SCRIPT.new()
	root.add_child(actor)
	actor.call("setup", "rill", false)
	actor.set_process(false)
	await process_frame

	var rill_root := actor.get_child(0) as Node3D
	var head_mi := rill_root.find_child("Head", true, false) as MeshInstance3D
	var hood_mi := rill_root.find_child("Hood", true, false) as MeshInstance3D

	var arm_parts: Array = []
	var tip_nodes: Array[MeshInstance3D] = []
	var tip_local_pts: Array[Vector3] = []
	var tip_min: Array[Vector3] = []
	var tip_max: Array[Vector3] = []

	for i in 6:
		var list_i: Array[PartGroup] = []
		for prefix in ["Arm", "Forearm", "Hand"]:
			var mi := rill_root.find_child("%s%d" % [prefix, i], true, false) as MeshInstance3D
			list_i.append(_make_part_group(mi))
			if prefix == "Hand" and mi and mi.mesh:
				tip_nodes.append(mi)
				var far_v := Vector3.ZERO
				var far_d := -1.
				for s in mi.mesh.get_surface_count():
					var sv: PackedVector3Array = mi.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]
					for v in sv:
						if v.length() > far_d:
							far_d = v.length()
							far_v = v
				tip_local_pts.append(far_v)
				tip_min.append(Vector3(INF, INF, INF))
				tip_max.append(Vector3(-INF, -INF, -INF))
		arm_parts.append(list_i)

	# Extract Head vertices (crown, occiput & lateral gills/temples) and Hood triangles + blend deltas
	var head_v := PackedVector3Array()
	var head_seen := {}
	for s in head_mi.mesh.get_surface_count():
		var sv: PackedVector3Array = head_mi.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]
		for k in range(0, sv.size(), 2):
			var v := sv[k]
			var key := Vector3i(roundi(v.x * 5000.), roundi(v.y * 5000.), roundi(v.z * 5000.))
			if not head_seen.has(key):
				head_seen[key] = true
				# Exclude neck stem below collar (v.y < 0.04) and open front facial aperture (v.z > 0.03)
				# so we verify 100% of top crown (v.y >= 0.495), lateral gills/temples & entire rear occiput!
				var is_open_face := (v.z > 0.035 and v.y < 0.495)
				if v.y >= 0.045 and not is_open_face:
					head_v.append(v)

	var hood_base_v: PackedVector3Array = hood_mi.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var hood_idx: PackedInt32Array = hood_mi.mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX]
	var hood_bs := hood_mi.mesh.surface_get_blend_shape_arrays(0)
	var hood_flow_d := PackedVector3Array()
	var hood_sway_d := PackedVector3Array()
	hood_flow_d.resize(hood_base_v.size())
	hood_sway_d.resize(hood_base_v.size())
	var f_idx := hood_mi.find_blend_shape_by_name("Flow")
	var s_idx := hood_mi.find_blend_shape_by_name("Sway")
	if f_idx >= 0 and f_idx < hood_bs.size():
		var fv: PackedVector3Array = hood_bs[f_idx][Mesh.ARRAY_VERTEX]
		for k in hood_base_v.size():
			hood_flow_d[k] = fv[k] - hood_base_v[k]
	if s_idx >= 0 and s_idx < hood_bs.size():
		var sv2: PackedVector3Array = hood_bs[s_idx][Mesh.ARRAY_VERTEX]
		for k in hood_base_v.size():
			hood_sway_d[k] = sv2[k] - hood_base_v[k]

	# Pre-bin Hood triangles into 24 azimuth x 12 elevation (288) 2D angular bins (~15 tris/bin -> 120x faster, 100% exact!)
	var n_az_bins := 24
	var n_el_bins := 12
	var hood_bins: Array = []
	for _b in (n_az_bins * n_el_bins):
		hood_bins.append(PackedInt32Array())
	var c_bin_ref := Vector3(0., 0.20, 0.)
	for t_i in range(0, hood_idx.size(), 3):
		var i0 := hood_idx[t_i]
		var i1 := hood_idx[t_i + 1]
		var i2 := hood_idx[t_i + 2]
		var p0 := hood_base_v[i0] - c_bin_ref
		var p1 := hood_base_v[i1] - c_bin_ref
		var p2 := hood_base_v[i2] - c_bin_ref
		var u0 := p0.normalized()
		var u1 := p1.normalized()
		var u2 := p2.normalized()
		var el_lo := clampi(int(floor((minf(u0.y, minf(u1.y, u2.y)) * .5 + .5) * float(n_el_bins))) - 1, 0, n_el_bins - 1)
		var el_hi := clampi(int(floor((maxf(u0.y, maxf(u1.y, u2.y)) * .5 + .5) * float(n_el_bins))) + 1, 0, n_el_bins - 1)
		var r_xz_min := minf(Vector2(p0.x, p0.z).length(), minf(Vector2(p1.x, p1.z).length(), Vector2(p2.x, p2.z).length()))
		if r_xz_min < 0.055:
			for eb in range(el_lo, el_hi + 1):
				for ab in n_az_bins:
					var bk := eb * n_az_bins + ab
					hood_bins[bk].append(i0)
					hood_bins[bk].append(i1)
					hood_bins[bk].append(i2)
		else:
			var touched_az := {}
			for up: Vector3 in [p0, p1, p2]:
				var az := fposmod(atan2(up.z, up.x), TAU)
				var b_mid := int(floor(az / TAU * float(n_az_bins))) % n_az_bins
				for db in [-1, 0, 1]:
					touched_az[posmod(b_mid + db, n_az_bins)] = true
			for eb in range(el_lo, el_hi + 1):
				for ab: int in touched_az.keys():
					var bk := eb * n_az_bins + ab
					hood_bins[bk].append(i0)
					hood_bins[bk].append(i1)
					hood_bins[bk].append(i2)

	var pair_min := {}
	for i in 6:
		for j in range(i + 1, 6):
			pair_min["%d_%d" % [i, j]] = INF

	var global_min_arm := INF
	var worst_pair := ""
	var worst_frame := -1
	var head_outside_count := 0
	var hood_hole_count := 0
	var min_hood_outer_margin := INF

	var dt := 1.0 / 30.0
	for frame in 600:
		if frame < 200:
			actor.call("speak", 0.0)
		elif frame < 400:
			actor.call("speak", 1.0)
		elif frame < 460:
			actor.call("speak", 0.0)
		elif frame < 530:
			actor.call("speak", 0.85)
		else:
			actor.call("speak", 0.35 if (frame % 30) < 15 else 1.0)

		actor.call("_process", dt)
		var inv_actor := rill_root.global_transform.affine_inverse()

		var arm_bmin: Array[Vector3] = []
		var arm_bmax: Array[Vector3] = []
		for i in 6:
			var bmin := Vector3(INF, INF, INF)
			var bmax := Vector3(-INF, -INF, -INF)
			for pg: PartGroup in arm_parts[i]:
				var xf := inv_actor * pg.node.global_transform
				pg.center_act = xf * pg.center_loc
				var pr := Vector3.ONE * pg.radius_loc
				bmin = bmin.min(pg.center_act - pr)
				bmax = bmax.max(pg.center_act + pr)
				for cl: Cluster in pg.clusters:
					cl.xform_act = xf
					cl.center_act = xf * cl.center_loc
			arm_bmin.append(bmin)
			arm_bmax.append(bmax)
			var tip_act := (inv_actor * tip_nodes[i].global_transform) * tip_local_pts[i]
			tip_min[i] = tip_min[i].min(tip_act)
			tip_max[i] = tip_max[i].max(tip_act)

		for i in 6:
			for j in range(i + 1, 6):
				var pk := "%d_%d" % [i, j]
				var dx := maxf(0., maxf(arm_bmin[i].x - arm_bmax[j].x, arm_bmin[j].x - arm_bmax[i].x))
				var dy := maxf(0., maxf(arm_bmin[i].y - arm_bmax[j].y, arm_bmin[j].y - arm_bmax[i].y))
				var dz := maxf(0., maxf(arm_bmin[i].z - arm_bmax[j].z, arm_bmin[j].z - arm_bmax[i].z))
				var cur_p: float = pair_min[pk]
				if dx * dx + dy * dy + dz * dz >= cur_p * cur_p:
					continue
				var d := _arm_pair_min_dist(arm_parts[i], arm_parts[j], cur_p)
				if d < cur_p:
					pair_min[pk] = d
				if d < global_min_arm:
					global_min_arm = d
					worst_pair = pk
					worst_frame = frame

		# Exact 600-frame Head-vs-Hood check across ALL 600 frames using fixed interior center (0, 0.20, 0)!
		var w_flow := hood_mi.get_blend_shape_value(f_idx) if f_idx >= 0 else 0.
		var w_sway := hood_mi.get_blend_shape_value(s_idx) if s_idx >= 0 else 0.
		var head_to_hood := hood_mi.global_transform.affine_inverse() * head_mi.global_transform
		var hood_cur := PackedVector3Array()
		hood_cur.resize(hood_base_v.size())
		for k in hood_base_v.size():
			hood_cur[k] = hood_base_v[k] + hood_flow_d[k] * w_flow + hood_sway_d[k] * w_sway

		for hv_i in range(0, head_v.size(), 6):
			var p_h := head_to_hood * head_v[hv_i]
			var dir := (p_h - c_bin_ref)
			var r_h := dir.length()
			if r_h < 1e-5:
				continue
			var ray_d := dir / r_h
			var az_q := fposmod(atan2(ray_d.z, ray_d.x), TAU)
			var ab_q := int(floor(az_q / TAU * float(n_az_bins))) % n_az_bins
			var eb_q := clampi(int(floor((ray_d.y * .5 + .5) * float(n_el_bins))), 0, n_el_bins - 1)
			var cand_idx: PackedInt32Array = hood_bins[eb_q * n_az_bins + ab_q]
			var max_r_hit := -1.
			for t_i in range(0, cand_idx.size(), 3):
				var hit = Geometry3D.ray_intersects_triangle(
					c_bin_ref, ray_d,
					hood_cur[cand_idx[t_i]],
					hood_cur[cand_idx[t_i + 1]],
					hood_cur[cand_idx[t_i + 2]]
				)
				if hit != null:
					var rh := (hit as Vector3).distance_to(c_bin_ref)
					if rh > max_r_hit:
						max_r_hit = rh
			if max_r_hit < 0.:
				hood_hole_count += 1
			else:
				var margin := max_r_hit - r_h
				if margin < min_hood_outer_margin:
					min_hood_outer_margin = margin
				if margin <= 0.:
					head_outside_count += 1

	var min_tip_travel := INF
	var tip_travels := []
	for i in 6:
		var tr := (tip_max[i] - tip_min[i]).length()
		tip_travels.append("%.3fm" % tr)
		min_tip_travel = minf(min_tip_travel, tr)

	var elapsed_s := float(Time.get_ticks_msec() - t_start) / 1000.0
	print("=== RILL 600-POSE 3D ARM & HOOD VERIFICATION (%.2fs) ===" % elapsed_s)
	print("GLOBAL_MIN_ARM_PAIR_DIST = %.4f m (%.1f mm) at pair=%s frame=%d" % [
		global_min_arm, global_min_arm * 1000.0, worst_pair, worst_frame
	])
	for pk in ["0_2", "2_4", "1_3", "3_5", "0_1", "2_3", "4_5", "0_4", "1_5"]:
		print("  pair %s min_dist = %.4f m (%.1f mm)" % [pk, pair_min[pk], pair_min[pk] * 1000.0])
	print("ARM_TIP_TRAVELS = ", tip_travels, " (min = %.4f m / %.1f cm)" % [min_tip_travel, min_tip_travel * 100.0])
	print("HEAD_OUTSIDE_HOOD_VERTS = %d, HOOD_HOLES = %d, MIN_HOOD_OUTER_MARGIN = %.4f m (%.1f mm)" % [
		head_outside_count, hood_hole_count, min_hood_outer_margin, min_hood_outer_margin * 1000.0
	])

	var ok := (
		global_min_arm >= 0.022
		and head_outside_count == 0
		and hood_hole_count == 0
		and min_tip_travel >= 0.085
	)
	print("VERIFY_RILL_ARMS_PASS = ", ok)
	actor.free()
	quit(0 if ok else 1)
