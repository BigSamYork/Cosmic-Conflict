extends SceneTree

const NativeRender := preload("res://tests/native_render.gd")

var failures: int = 0

func _initialize() -> void:
	call_deferred("run")

func tally_finish(mesh: Mesh, values: Dictionary, weight: int) -> void:
	var arrays := mesh.surface_get_arrays(0)
	var uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	var paint: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
	for i: int in arrays[Mesh.ARRAY_INDEX]:
		var key := [uv[i], paint[i]]
		values[key] = values.get(key, 0) + weight

func verify_rig(id: String, clip: StringName, count: int, moving: Array) -> void:
	var model := SurfaceRig.model(id)
	root.add_child(model)
	var animation := SurfaceRig.start(model, clip, 0.0)
	await process_frame
	var attached := model.find_children("*", "BoneAttachment3D", true, false)
	var meshes := model.find_children("*", "MeshInstance3D", true, false)
	var rigid := attached.size() == count and meshes.size() == count
	var finishes := {}
	tally_finish(FleetArt.mesh_for(id, "ground"), finishes, 1)
	var initial := {}
	for piece: MeshInstance3D in meshes:
		rigid = rigid and piece.skin == null and piece.material_override == FleetArt.scenery
		rigid = rigid and piece.get_parent() is BoneAttachment3D
		initial[piece.name] = piece.global_transform
		tally_finish(piece.mesh, finishes, -1)
	check(rigid and finishes.values().all(func(n): return n == 0),
			"%s keeps every textured face on its own rigid assembly" % id)
	animation.advance(1.5)
	await process_frame
	for piece: MeshInstance3D in meshes:
		if String(piece.name) in moving and not piece.global_transform.is_equal_approx(initial[piece.name]):
			moving.erase(String(piece.name))
	check(moving.is_empty(), "%s attachments follow the %s clip" % [id, clip])
	model.free()

func verify_side_gantries(station: StationHangar) -> void:
	var deck := FleetArt.mesh_for("astra_terminal", "ground").generate_triangle_mesh()
	var rails := (station.get_node("CraneRunways") as MeshInstance3D).mesh.get_faces()
	# The vast empty centre of the harbour is not a solid obstruction.
	# Check its individual triangles just like the bridge rails.
	var harbour := station.get_node("AstraHarbour") as MeshInstance3D
	rails.append_array(harbour.transform * harbour.mesh.get_faces())
	var fixtures: Array[AABB] = []
	for ship in station.parked_ships:
		fixtures.append(CraneShuttle._tree_bounds(ship))
	for node in station.get_children():
		if String(node.name).begins_with("RepairBay") or node == station.supply_slip:
			for part in node.get_children():
				if part in station.repair_ships:
					# Use the fitted hull, not the hidden departure plumes.
					fixtures.append(node.transform * (node.get_meta("body_box") as AABB))
				elif part is Node3D:
					fixtures.append(node.transform * CraneShuttle._tree_bounds(part))
		elif node is MeshInstance3D and node != harbour and node.name != &"CraneRunways" and not node.mesh is PlaneMesh:
			fixtures.append(node.transform * node.mesh.get_aabb())
	check(station.lifts.size() == 6, "All six side bays have independent transfer hoists")
	const DT := 0.05
	var hoist_zones: Array[AABB] = []
	for lift in station.lifts:
		var rig := lift.rig
		var box := (rig.find_child("Container", true, false) as MeshInstance3D).mesh.get_aabb()
		var rope := (rig.find_child("Cable", true, false) as MeshInstance3D).mesh.get_aabb()
		var truck := (rig.find_child("Carriage", true, false) as MeshInstance3D).mesh.get_aabb()
		var swept := AABB()
		var rope_sweep := AABB()
		var max_speed := 0.0
		var max_error := 0.0
		var prev_head := Vector3.ZERO
		var prev_load := Vector3.ZERO
		var floor_stops := PackedVector3Array()
		var empty_lifts := 0
		var rested := false
		var detached := false
		for i in range(roundi(lift.LEG * 2.0 / DT) + 1):
			lift.apply(i * DT - lift.phase)
			var load_box := (lift.transform * rig.get_bone_global_pose(lift.container)) * box
			var lines := (lift.transform * rig.get_bone_global_pose(lift.cable)) * rope
			var carriage := (lift.transform * rig.get_bone_global_pose(lift.carriage)) * truck
			var head := lift.position + lift.head.position
			var load_p := load_box.get_center()
			var on_floor := absf(load_box.position.y - lift.position.y - lift.floor_y) < 0.001
			var gap := head.y - load_box.end.y
			var moving := load_box.merge(lines).merge(carriage).merge((lift.transform * lift.head.transform) * lift.head.get_aabb())
			swept = swept.merge(moving) if i else moving
			rope_sweep = rope_sweep.merge(lines) if i else lines
			max_error = maxf(max_error, absf(lines.position.y - head.y - 0.48))
			max_error = maxf(max_error, absf(head.x - load_p.x))
			if not on_floor:
				max_error = maxf(max_error, absf(gap))
			if i:
				max_speed = maxf(max_speed, maxf(head.distance_to(prev_head), load_p.distance_to(prev_load)) / DT)
				if absf(prev_load.x - load_p.x) > 0.001 and load_box.position.y < lift.position.y + lift.floor_y + 8.9:
					max_error = INF
			if on_floor and not rested:
				floor_stops.append(load_p)
				for sx in [-1, 1]:
					for sz in [-1, 1]:
						var foot := Vector3(load_p.x + sx * 1.63, load_box.position.y, load_p.z + sz * 1.32)
						var hit := deck.intersect_segment(foot + Vector3.UP, foot + Vector3.DOWN)
						max_error = maxf(max_error, foot.distance_to(hit.position) if not hit.is_empty() else INF)
			if on_floor and gap > 7.0:
				detached = true
			if detached and gap < 0.001 and on_floor:
				empty_lifts += 1
				detached = false
			rested = on_floor
			prev_head = head
			prev_load = load_p
		# The union envelope includes the space between samples. Use individual
		# runway triangle bounds, not one solid box spanning both sides of the hall.
		var clearance := INF
		var hits := 0
		for j in range(0, rails.size(), 3):
			var tri := AABB(rails[j], Vector3.ZERO).expand(rails[j + 1]).expand(rails[j + 2])
			var sep := (tri.position - rope_sweep.end).max(rope_sweep.position - tri.end)
			clearance = minf(clearance, sep[sep.max_axis_index()])
			if swept.intersects(tri):
				hits += 1
		for fixture in fixtures:
			if swept.intersects(fixture):
				print("SIDE_OBSTRUCTION[%s]: %s" % [lift.name, fixture])
				hits += 1
		hoist_zones.append(swept.grow(0.5))
		print("SIDE_GANTRY[%s]: speed=%.2f m/s cable_gap=%.3f m seating_error=%.5f m hits=%d" % [lift.name, max_speed, clearance, max_error, hits])
		check(hits == 0 and clearance > 1.0, "Side hoist sweep clears bridge rails, decks' fittings and parked ships")
		check(max_speed < 3.1 and max_error < 0.002 and empty_lifts == 2 and floor_stops.size() == 2 and floor_stops[0].distance_to(floor_stops[1]) > 7.9,
			"Both ends seat on the modeled deck, release, lift empty, reconnect and transfer at clearance height")
		lift.apply(station.age)
	verify_departure(station, hoist_zones)

func verify_departure(station: StationHangar, hoist_zones: Array[AABB]) -> void:
	var crew := station.humanoid_crew
	var fx := crew.departure
	var saved_age := crew.last_session_age
	var saved_quality := StationHangar.graphics_quality
	var hull := FleetArt.mesh_for("escort").get_aabb()
	var seats := fx.thrusters.size() == 4
	for i in fx.thrusters.size():
		var collar := fx.thrusters[i]
		var axis := collar.basis.z
		var nozzle: Vector3 = fx.side_jets[i].get_child(0).position
		var seat := crew.full_tri.intersect_segment(nozzle, nozzle - axis * 0.36)
		seats = seats and not seat.is_empty() and collar.position.distance_to(seat.position) < 0.002
		seats = seats and crew.full_tri.intersect_segment(nozzle, nozzle + axis * 3.75).is_empty()
		hull = hull.merge(collar.transform * collar.get_aabb())
	check(seats, "Four reaction thrusters seat on the split hull with clear outboard exhaust paths")
	var positive := 0
	var negative := 0
	var jet_errors := 0
	var hits := 0
	var exit_time := 0.0
	var min_overhead := INF
	var travel := 0.0
	var relights := 0
	var lit := false
	var last_pos := Vector3.INF
	station.apply_graphics_quality(2)
	for i in range(ceili((fx.GONE - fx.LIFT) * 10.0)):
		var t := fx.LIFT + 0.1 * i
		crew.advance_to(t, false)
		var xf := crew.slip.transform * crew.craft.transform
		var span := xf * hull
		var torque := 0
		var firing := 0
		for k in fx.side_jets.size():
			var jet := fx.side_jets[k]
			if not jet.is_visible_in_tree():
				continue
			var nozzle: Node3D = jet.get_child(0)
			var axis := nozzle.basis.z.normalized()
			firing += 1
			torque += int(signf(nozzle.position.cross(-axis).y))
			for zone in hoist_zones:
				if zone.intersects_segment(xf * nozzle.position, xf * (nozzle.position + nozzle.basis.z * 3.75)):
					jet_errors += 1
		if firing > 0 and (firing != 2 or absi(torque) != 2):
			jet_errors += 1
		if t > fx.TURN and t < fx.TURN + 2.0 and torque > 0:
			positive += 1
		if t > fx.RUN - 2.0 and t < fx.RUN and torque < 0:
			negative += 1
		for zone in hoist_zones:
			if span.intersects(zone) and HumanoidCrew.obb_overlap(xf, hull, Transform3D.IDENTITY, zone):
				if hits == 0:
					print("REPAIR_OBSTRUCTION: t=%.2f position=%s zone=%s" % [t, xf.origin, zone])
				hits += 1
		for shuttle in station.crane_shuttles:
			if span.position.z < shuttle.zone.y + 2.4 and span.end.z > shuttle.zone.x - 2.4:
				var bottom := CraneShuttle.CRUISE_Y - CraneRig.TURBINE_HANG + CraneShuttle.TURBINE_BOUNDS.position.y
				min_overhead = minf(min_overhead, bottom - span.end.y)
		if xf.origin.z >= 240.0 and exit_time == 0.0:
			exit_time = t - fx.LIFT
		if not lit and fx.jets[1].visible:
			relights += 1
		lit = fx.jets[1].visible
		if t >= fx.RUN and exit_time == 0.0 and not lit and last_pos.is_finite():
			travel += absf(xf.origin.x - last_pos.x)
		last_pos = xf.origin
	print("REPAIR_FLIGHT: hoist_hits=%d overhead=%.2fm exit=%.1fs relights=%d skid=%.2fm" % [hits, min_overhead, exit_time, relights, travel])
	print("TURN_JETS: turn_frames=%d brake_frames=%d errors=%d" % [positive, negative, jet_errors])
	check(positive >= 15 and negative >= 15 and jet_errors == 0, "Opposing bow and stern plumes turn, reverse to brake and clear the hoists")
	check(hits == 0 and min_overhead > 1.0 and exit_time > 24.0 and exit_time < 32.0,
		"Slow departure clears all side hoist sweeps and passes below crossing cargo")
	check(relights >= 4 and travel > 4.0, "Failed thrust repeatedly causes lateral skids and the second engine relights")
	for tier in [0, 1, 2]:
		station.apply_graphics_quality(tier)
		crew.advance_to(288.5, tier == 0)
		var emitting := fx.jets[0].is_visible_in_tree() and not fx.jets[1].visible and fx.smoke.is_visible_in_tree()
		var billows := fx.smoke.multimesh.visible_instance_count
		crew.advance_to(291.8, tier == 0)
		check(emitting and fx.jets[1].is_visible_in_tree() and fx.smoke.multimesh.visible_instance_count < billows,
			"Engine smoke dissipates on relight while the welds still vent on tier %d" % tier)
	crew.advance_to(HumanoidCrew.SEQUENCE_DURATION + 0.1, false)
	check(not fx.visible and fx.side_jets.all(func(jet: Node3D) -> bool: return not jet.visible),
		"Departure effects clear before the next resupply")
	station.apply_graphics_quality(saved_quality)
	crew.advance_to(saved_age, StationHangar.reduced_effects)

func verify_hangar_voyagers(station: StationHangar) -> void:
	const VoyagerReg := preload("res://scripts/voyager_registry.gd")
	var hv := station.hangar_voyagers
	check(hv != null and hv.platform_workers.size() == 14 and hv.lower_walkers.size() == 3,
		"Hangar deploys 14 platform ship-maintenance Voyagers and 3 lower-deck Voyagers")
	if hv == null:
		return
	var seen := {}
	var floor_valid := true
	for id: int in hv.assigned_ids:
		seen[id] = true
		floor_valid = floor_valid and (id in VoyagerReg.FLOOR)
	check(seen.size() == 17 and floor_valid, "All 17 hangar Voyagers are unique FLOOR cast members")

	var deck := FleetArt.mesh_for("astra_terminal", "ground").generate_triangle_mesh()
	var parked_count := 0
	var repair_bays := {}
	var grounded_ok := true
	var facing_ok := true
	var clear_ok := true
	var initial_palms: Array[Transform3D] = []
	for w: Dictionary in hv.platform_workers:
		var rig: Node3D = w["rig"]
		var hit := deck.intersect_segment(rig.position + Vector3.UP * 0.4, rig.position + Vector3.DOWN * 0.4)
		grounded_ok = grounded_ok and not hit.is_empty() and absf(hit.position.y - float(w["deck_y"])) < 0.04
		var hull_pt: Vector3 = w["hull_point"]
		var to_hull := Vector3(hull_pt.x - rig.position.x, 0.0, hull_pt.z - rig.position.z).normalized()
		facing_ok = facing_ok and (-rig.basis.z).dot(to_hull) > 0.85
		var gap_2d := Vector2(hull_pt.x - rig.position.x, hull_pt.z - rig.position.z).length()
		clear_ok = clear_ok and gap_2d >= 0.50 and gap_2d <= 1.85
		if w["kind"] == "parked":
			parked_count += 1
		else:
			repair_bays[w["bay_name"]] = true
			var slip: Node3D = w["slip"]
			var cart: Vector3 = slip.get_meta("cart")
			var chalf: Vector2 = slip.get_meta("cart_half")
			var local_p := rig.position - slip.position
			if absf(local_p.x - cart.x) < chalf.x + 0.5 and absf(local_p.z - cart.z) < chalf.y + 0.5:
				clear_ok = false
		initial_palms.append((rig.palms[1] as Node3D).global_transform)
	check(parked_count == 8 and repair_bays.size() == 6 and not repair_bays.has("RepairBay_Port_3") and not repair_bays.has("SupplyBay_Stbd_3"),
		"One Voyager works on each of the 8 parked platforms and 6 non-robot repair slips")
	check(grounded_ok and facing_ok and clear_ok,
		"Every platform Voyager stands grounded on deck beside their ship, facing the hull and clear of carts")
	check(hv.apron_stanchions.size() == 9, "Nine grounded diagnostic stanchions equip the three lower-deck patrol routes")

	var saved_age := station.age
	station.advance(0.65)
	var animated := 0
	var tool_aim_ok := true
	var finger_curl_ok := true
	var material_ok := true
	for i in hv.platform_workers.size():
		var rig: Node3D = hv.platform_workers[i]["rig"]
		var palm_r := rig.palms[1] as Node3D
		if not palm_r.global_transform.is_equal_approx(initial_palms[i]):
			animated += 1
		var tool_axis := (-palm_r.global_basis.y).normalized()
		var hull_pt_w: Vector3 = station.to_global(hv.platform_workers[i]["hull_point"] as Vector3)
		var to_target := palm_r.global_position.direction_to(hull_pt_w)
		if int(hv.platform_workers[i]["task"]) != HangarVoyagers.TaskKind.DATAPAD and (tool_axis.dot(to_target) < 0.85 or tool_axis.y > 0.78):
			tool_aim_ok = false
		if rig.wrench_prop != null and rig.wrench_prop.material_override == null:
			material_ok = false
		if rig.scanner_prop != null and (rig.scanner_prop.get_child(0) as MeshInstance3D).material_override == null:
			material_ok = false
		if rig.wrench_prop != null and rig.scanner_prop != null and rig.wrench_prop.visible and rig.scanner_prop.visible:
			material_ok = false
		for f_node: Node3D in rig.fingers:
			if f_node.rotation.x > 0.001:
				finger_curl_ok = false
	check(animated == 14 and tool_aim_ok and finger_curl_ok and material_ok,
		"All 14 platform Voyagers animate painted single tools aimed at their ships with inward finger curl")

	var walk_ok := true
	var stops_seen := 0
	var walks_seen := 0
	for w: Dictionary in hv.lower_walkers:
		var rig: Node3D = w["rig"]
		var saw_walk := false
		var saw_stop := false
		var prev := Vector3.INF
		for step in 160:
			hv.advance(0.05, step * 0.45, false)
			var p := rig.position
			var floor_hit := deck.intersect_segment(p + Vector3.UP * 0.35, p + Vector3.DOWN * 0.35)
			if floor_hit.is_empty() or absf(floor_hit.position.y - StationHangar.APRON) > 0.04:
				walk_ok = false
			if absf(p.x) < 15.2 or absf(p.x) > 19.2:
				walk_ok = false
			if p.z > -16.0 and p.z < 24.0:
				walk_ok = false
			if absf((rig.head as Node3D).rotation.x) > 0.285:
				walk_ok = false
			for bot in station.berth_repair_bots:
				var bp: Vector3 = (bot["standby"] as Vector3)
				if Vector2(p.x - bp.x, p.z - bp.z).length() < 3.0:
					walk_ok = false
			for leak in station.oil_leaks:
				var lp: Vector3 = (leak["holder"] as Node3D).position
				if Vector2(p.x - lp.x, p.z - lp.z).length() < 3.2:
					walk_ok = false
			if prev.is_finite():
				var spd := p.distance_to(prev) / 0.45
				if spd > 0.7:
					saw_walk = true
				elif spd < 0.001:
					saw_stop = true
			prev = p
		if saw_walk:
			walks_seen += 1
		if saw_stop:
			stops_seen += 1
	station.age = saved_age
	station.advance(0.0)
	check(walk_ok and walks_seen == 3 and stops_seen == 3,
		"All 3 lower-deck Voyagers walk flat clear apron routes and pause at task stations to work")

func verify_cranes(station: StationHangar) -> void:
	var girder := FleetArt.mesh_for("hangar_bridge_girder", "ground").generate_triangle_mesh()
	var winch := FleetArt.mesh_for("hangar_crane_trolley", "ground").generate_triangle_mesh()
	var payload := FleetArt.mesh_for("hangar_crane_payload", "ground").generate_triangle_mesh()
	var runway := (station.get_node("CraneRunways") as MeshInstance3D).mesh.generate_triangle_mesh()
	var fitted := station.bridge_cranes.size() == 3
	var rolling := true
	var clear := true
	for crane in station.bridge_cranes:
		var bridge: Node3D = crane["bridge"]
		var hook: Node3D = crane["hook"]
		var trolley: Node3D = crane["trolley"]
		fitted = fitted and bridge.has_node("BridgeGirder") and hook.has_node("CranePayload")
		for a: float in [-1, 1]:
			for b: float in [-1, 1]:
				var rope := Vector3(a * 1.15, 0, b * 0.45)
				var top := winch.intersect_segment(rope - Vector3.UP * 0.3, rope + Vector3.UP * 0.1)
				var lug := payload.intersect_segment(rope + Vector3.UP, rope + Vector3.UP * 0.5)
				fitted = fitted and not top.is_empty() and not lug.is_empty()
				var truck := Vector3(a * 40.5, -0.2, b * 1.88)
				var wheel := girder.intersect_ray(truck, Vector3.UP)
				var rail := runway.intersect_ray(bridge.position + truck + Vector3.UP, Vector3.DOWN)
				rolling = rolling and not wheel.is_empty() and not rail.is_empty()
				rolling = rolling and (bridge.position + wheel.position).distance_to(rail.position) < 0.003
				var axle := Vector3(a * 1.87, -1, b * 1.43)
				var tread := winch.intersect_ray(axle, Vector3.UP)
				var track := girder.intersect_ray(trolley.position + axle + Vector3.UP, Vector3.DOWN)
				rolling = rolling and not tread.is_empty() and not track.is_empty()
				rolling = rolling and (trolley.position + tread.position).distance_to(track.position) < 0.003
	check(fitted, "Three bridge assemblies have four seated rope guides and pickup points")
	# Every bridge crane reeves its four falls through a permanent bottom block.
	var block := FleetArt.mesh_for("hangar_crane_block", "ground").generate_triangle_mesh()
	var reeved := true
	for crane in station.bridge_cranes:
		reeved = reeved and (crane["hook"] as Node3D).has_node("CraneBottomBlock")
	for a: float in [-1, 1]:
		for b: float in [-1, 1]:
			var fall := Vector3(a * 1.15, CraneResupply.ROPE_PICKUP, b * 0.45)
			reeved = reeved and not block.intersect_segment(fall + Vector3.UP * 0.06, fall + Vector3.DOWN * 0.06).is_empty()
			reeved = reeved and block.intersect_segment(fall + Vector3.UP * 0.07, fall + Vector3.UP * 1.2).is_empty()
	check(reeved, "Every crane's hoist falls run plumb and unobstructed into the grooves of its bottom-block sheaves")
	check(station.crane_shuttles.size() == 2, "Cranes 0 and 2 run cargo shuttles between facing repair pads")
	for shuttle in station.crane_shuttles:
		var ss := shuttle.evaluate()
		print("CRANE_SHUTTLE[%d]: legs=%d period=%.1fs slots=%d items=%d reach=%d rig_hits=%d load_hits=%d hook=%.2fm/s sling=%.2fm/s telescope=%.2fm/s wrap=%.4fm hidden=%d first=%s" % [
			station.bridge_cranes.find(shuttle.crane), ss["legs"], ss["period"], ss["slots_used"], ss["items_moved"], ss["reach_violations"], ss["rig_hits"], ss["load_hits"],
			ss["max_hook_speed"], ss["max_sling_speed"], ss["max_telescope_speed"], ss["wrap_error"], ss["rig_hidden"], ss["first_hit"]])
		check(int(ss["legs"]) % 2 == 0 and int(ss["slots_used"]) == 4 and int(ss["items_moved"]) == 3,
			"A crane carries cargo across to the facing pad, picks up a different item there and carries it back, using every slot")
		check(int(ss["reach_violations"]) == 0 and int(ss["rig_hits"]) == 0 and int(ss["rig_hidden"]) == 0,
			"Shuttle crane rig, engine and freight boxes never collide with pad fittings, ships or each other")
		check(float(ss["max_hook_speed"]) < 4.8 and float(ss["max_sling_speed"]) < 3.0 and float(ss["max_telescope_speed"]) < 1.5 and float(ss["wrap_error"]) < 0.01,
			"Shuttle cranes move, telescope and pay slings out smoothly and loop seamlessly")
		check(float(ss["min_traffic_gap"]) > 1.5, "Shuttle cranes carry cargo well above the flight lanes")
	var ls := station.evaluate_launches()
	print("LAUNCH_STUDY: ships=%d types=%d fit_errors=%d door_hits=%d closed_between=%s accel_step=%.2fm/s first=%s" % [
		ls["ships"], ls["hull_types"], ls["fit_errors"], ls["door_hits"], ls["closed_between"], ls["max_speed_step"], ls["first"]])
	check(int(ls["hull_types"]) >= 15 and int(ls["fit_errors"]) == 0,
		"Departures cycle through every hull type that fits the aft launch tunnel and its door")
	check(int(ls["door_hits"]) == 0 and bool(ls["closed_between"]) and float(ls["max_speed_step"]) < 1.0,
		"The aft blast door opens before each ship rolls out, closes behind it and stays shut between 30 s departures")
	check(rolling, "End trucks and carriage treads meet the modeled running surfaces")
	# Sweep the entire cable slot, including both edges of each wire.
	for x in range(-272, 273):
		for z: float in [-0.49, -0.45, -0.41, 0.41, 0.45, 0.49]:
			var p := Vector3(x * 0.1, 0, z)
			clear = clear and girder.intersect_segment(p + Vector3.UP * 1.6, p + Vector3.DOWN).is_empty()
	check(clear, "The full cable path stays clear of girder ties and braces")

func fits_default_view(view: Transform3D, bounds: AABB) -> bool:
	# Use the default 75 degree vertical field of view at 16:10.
	for i in 8:
		var p := view * bounds.get_endpoint(i)
		var half_height := -p.z * tan(deg_to_rad(37.5))
		if absf(p.y) >= half_height or absf(p.x) >= half_height * 1.6:
			return false
	return true

func carriage_seated(gear: Node3D, hull: TriangleMesh) -> bool:
	# A single low vertex can make an AABB look grounded. Require a flat
	# contact patch in each quadrant and the full perimeter of every gasket.
	var legs := gear.get_child(0) as MeshInstance3D
	var sole := legs.mesh.get_aabb().position.y
	var tread := {}
	for p: Vector3 in legs.mesh.get_meta("fragment_vertices"):
		if absf(p.y - sole) < 0.001:
			var quadrant := Vector2(signf(p.x), signf(p.z))
			if not tread.has(quadrant):
				tread[quadrant] = AABB(p, Vector3.ZERO)
			tread[quadrant] = tread[quadrant].expand(p)
	if tread.size() != 4:
		return false
	for patch: AABB in tread.values():
		if patch.size.x < 0.35 or patch.size.z < 0.40:
			return false
	var saddles := gear.get_node("Saddles") as MeshInstance3D
	var points: PackedVector3Array = saddles.mesh.get_meta("fragment_vertices")
	var contacts := 0
	for i in range(0, points.size(), 4):
		if points[i].direction_to(points[i + 1]).dot(Vector3.UP) < 0.9999:
			continue
		for t: float in [0.0, 0.25, 0.5, 0.75]:
			var a := gear.transform * points[i].lerp(points[i + 3], t)
			var b := gear.transform * points[i + 1].lerp(points[i + 2], t)
			if hull.intersect_segment(a, b).is_empty():
				return false
		contacts += 1
	return contacts == 4 * 8

func verify_berth(station: StationHangar, id: String) -> void:
	var ship := station.player_berth_ship
	var gear := ship.get_node("LandingGear") as Node3D
	var gear_box := FleetArt.mesh_for("landing_gear", "ground").get_aabb()
	var sole := gear.global_transform * (Vector3.UP * gear_box.position.y)
	var grounded := absf(sole.y - StationHangar.RUNWAY) < 0.001
	grounded = grounded and absf(station.player_shadow.position.z - ship.position.z) < 0.001
	var camera := station.berth_camera_transform().affine_inverse()
	var bounds := FleetArt.mesh_for(id).get_aabb().merge(gear.transform * gear_box)
	var visible := fits_default_view(camera * ship.transform, bounds)
	check(grounded and visible, "%s sits on the runway with hull and feet in the berth camera" % id)
	var hull := ship.get_child(0) as MeshInstance3D
	var casts := hull.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	casts = casts and gear.get_child(0).cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	var lamp := station.berth_light
	var target := Vector3(0, StationHangar.RUNWAY, StationHangar.BERTH_Z)
	var aim := lamp.position.direction_to(target)
	check(casts and lamp.visible and lamp.shadow_enabled and aim.dot(-lamp.basis.z) > 0.999,
			"%s and its landing gear cast shadows from the overhead fixture" % id)
	var cabin := hull.material_override as ShaderMaterial
	var seat: Vector4 = cabin.get_shader_parameter("seat_crown")
	var hood: Vector4 = cabin.get_shader_parameter("hood_edge")
	var shell := hull.mesh.generate_triangle_mesh()
	check(carriage_seated(gear, shell), "%s bears on all four shoes and fitted hull saddles" % id)
	var enclosed := seat.z > hood.z and seat.w > 0.0 and hood.w > seat.w
	for part: Vector4 in [seat, hood]:
		var width := part.w * (0.60 if part == seat else 1.0)
		for x: float in [-width, 0, width]:
			var origin := Vector3(part.x + x, part.y, part.z)
			var hit := shell.intersect_ray(origin, Vector3.UP)
			enclosed = enclosed and not hit.is_empty() and hit.position.y > part.y + 0.01
	check(enclosed, "%s seat and instrument hood fit under the canopy" % id)
	verify_berth_welds(station, id, shell)

func verify_berth_welds(station: StationHangar, id: String, hull: TriangleMesh) -> void:
	var saved_age := station.age
	var ship := station.player_berth_ship
	var frame := ship.transform * (ship.get_child(0) as MeshInstance3D).transform
	var inverse := frame.affine_inverse()
	var tools := station.berth_repair_bots + [station.berth_repair_drone]
	var fixtures: Array[Dictionary] = []
	for part: MeshInstance3D in ship.find_children("*", "MeshInstance3D", true, false):
		var relative := station.global_transform.affine_inverse() * part.global_transform
		fixtures.append({"box": part.get_aabb(), "inverse": relative.affine_inverse(),
			"tri": hull if part == ship.get_child(0) else part.mesh.generate_triangle_mesh()})
	var bodies: Array[MeshInstance3D] = [station.berth_repair_drone.node, station.berth_repair_drone.torch]
	for bot in station.berth_repair_bots:
		bodies.append(bot.root.get_child(0))
		bodies.append(bot.arm)
		bodies.append(bot.torch)
	var previous := {}
	var hits := 0
	var samples := 0
	var misses := 0
	var worst_gap_error := 0.0
	var worst_aim := 0.0
	var peak_speed := 0.0
	const DT := 1.0 / 60.0
	station.set_player_hull_damage(0.6)
	for tick in 540:
		if tick == 420:
			station.set_player_hull_damage(0.0)
		station.age = saved_age + (tick + 1) * DT
		station._advance_berth_repair(DT)
		var welding := station.is_berth_repair_welding()
		# An axial ray alone misses nozzle rims, rotors and protruding guns.
		if tick % 6 == 0:
			for body in bodies:
				if body.visible and _berth_mesh_hit(body, fixtures):
					hits += 1
		for tool in tools:
			var torch := tool.torch as MeshInstance3D
			if not torch.visible:
				if welding:
					misses += 1
				continue
			# Measure the rendered mesh, independently of the IK target and particles.
			var tip := torch.transform * (Vector3.BACK * torch.get_aabb().end.z)
			if tool.has("arm") and not hull.intersect_segment(inverse * tool.arm.position, inverse * torch.position).is_empty():
				hits += 1
			if not hull.intersect_segment(inverse * torch.position, inverse * tip).is_empty():
				hits += 1
			if not welding:
				continue
			samples += 1
			if previous.has(torch):
				peak_speed = maxf(peak_speed, tip.distance_to(previous[torch]) / DT)
			previous[torch] = tip
			var ahead := tip + torch.basis.z.normalized() * 0.05
			var hit := hull.intersect_segment(inverse * tip, inverse * ahead)
			if hit.is_empty() or not tool.sparks.visible:
				misses += 1
				continue
			var contact: Vector3 = frame * hit.position
			worst_gap_error = maxf(worst_gap_error, absf(tip.distance_to(contact) - 0.020))
			worst_aim = maxf(worst_aim, contact.distance_to(tool.sparks.position))
			worst_aim = maxf(worst_aim, lamp_error(tool.task, station.to_global(contact)))
	print("BERTH_WELD[%s]: samples=%d misses=%d hits=%d gap_error=%.3fmm aim_error=%.6f speed=%.2fm/s" % [
		id, samples, misses, hits, worst_gap_error * 1000, worst_aim, peak_speed])
	check(samples > 1000 and misses == 0 and worst_gap_error < 0.001 and worst_aim < 0.001,
		id + " keeps all three weld tips 20 mm off real plating with sparks and lamps on the metal")
	check(hits == 0 and peak_speed < 1.5 and not station.berth_repair_drone.torch.visible,
		id + " clears the hull through deployment, seam tracking and withdrawal")
	station.age = saved_age

func _berth_mesh_hit(body: MeshInstance3D, fixtures: Array[Dictionary]) -> bool:
	for fixture in fixtures:
		var xf: Transform3D = fixture.inverse * body.transform
		if not fixture.box.intersects(xf * body.get_aabb()):
			continue
		var faces := xf * body.mesh.get_faces()
		var tri: TriangleMesh = fixture.tri
		for i in range(0, faces.size(), 3):
			for j in 3:
				if not tri.intersect_segment(faces[i + j], faces[i + (j + 1) % 3]).is_empty():
					return true
	return false

func lamp_error(spot: SpotLight3D, target: Vector3) -> float:
	if not spot.is_visible_in_tree() or spot.global_position.distance_to(target) >= spot.spot_range:
		return INF
	return spot.global_position.direction_to(target).distance_to(-spot.global_basis.z.normalized())

func verify_workshop(station: StationHangar, deck: TriangleMesh) -> void:
	var crew := station.humanoid_crew
	var saved_age := station.age
	var session := station.repair_session_age
	station.apply_graphics_quality(2)
	station.repair_session_age = 0.0
	station.advance(0.0)
	var clearance := INF
	var fixtures: Array[AABB] = []
	for child in station.workshop.get_children():
		if child is MeshInstance3D and not child.mesh is PlaneMesh:
			fixtures.append(child.transform * child.get_aabb())
	var bridge_box := FleetArt.mesh_for("hangar_bridge_girder", "ground").get_aabb()
	var carriage_box := FleetArt.mesh_for("hangar_crane_trolley", "ground").get_aabb()
	var bridge_y: float = station.bridge_cranes[0]["bridge"].position.y
	var trolley_y: float = station.bridge_cranes[0]["trolley"].position.y
	var top := bridge_y + maxf(bridge_box.end.y, trolley_y + carriage_box.end.y)
	# Conservative continuous sweep: all bridge Z and trolley X, with the
	# side winches, stowed gear, and tallest carried loads below this ceiling.
	var envelope := AABB(Vector3(-44.5, StationHangar.APRON, -83), Vector3(89, top - StationHangar.APRON, 310))
	for fixture in fixtures:
		var sep := (fixture.position - envelope.end).max(envelope.position - fixture.end)
		clearance = minf(clearance, sep[sep.max_axis_index()])
	var hits := 0
	var worst := 0.0
	var falling := 0
	var impacts := 0
	var error := 0.0
	for leak in station.hull_leaks:
		var craft: Node3D = leak["craft"]
		var p: Vector3 = leak["holder"].position
		var source := station.to_local(craft.to_global(leak["outlet"]))
		error = maxf(error, source.distance_to(p + Vector3.UP * leak["drip_h"]))
		var floor_hit := deck.intersect_segment(p + Vector3.UP * 0.2, p - Vector3.UP * 0.2)
		if floor_hit.is_empty() or absf(floor_hit.position.y + 0.023 - p.y) > 0.002:
			hits += 1
		var pad := craft.get_parent() as Node3D
		for ch in pad.get_children():
			if not ch is MeshInstance3D or ch.mesh is PlaneMesh:
				continue
			var bounds: AABB = (pad.transform * ch.transform) * ch.mesh.get_aabb()
			if bounds.grow(StationHangar.DROP_RADIUS).intersects_segment(p, source):
				print("OIL_OBSTRUCTION: %s %s %s" % [craft.name, ch.name, bounds])
				hits += 1
	for frame in range(301):
		station.advance(1.0 / 60.0)
		for bot in station.repair_robots:
			worst = maxf(worst, lamp_error(bot["task"], bot["slip"].to_global(bot["target"])))
		for leak in station.hull_leaks:
			var drop: MeshInstance3D = leak["drop"]
			var elapsed: float = leak["material"].get_shader_parameter("ripple_phase")
			if elapsed > 1.7:
				falling += 1
				if not drop.is_visible_in_tree() or drop.position.y < StationHangar.DROP_RADIUS * drop.scale.y:
					hits += 1
			elif elapsed < 1.0 / 60.0:
				impacts += 1
				if drop.visible:
					hits += 1
	for t: float in [31, 75, 119, 248]:
		station.repair_session_age = t
		station.advance(0)
		worst = maxf(worst, lamp_error(crew.task_light, crew.weld_sparks.global_position))
	var repaired: Dictionary = station.hull_leaks.filter(func(leak: Dictionary) -> bool: return leak.craft == crew.craft)[0]
	var quiet := true
	for t: float in [265, 289, HumanoidCrew.SEQUENCE_DURATION + 10, HumanoidCrew.SEQUENCE_DURATION + 174]:
		station.repair_session_age = t
		station.advance(0)
		quiet = quiet and not repaired.drop.visible and not repaired.bead.visible and not crew.task_light.visible and not crew.welding_bot.task.visible
	print("WORKSHOP: clearance=%.3fm hull_leaks=%d falling=%d impacts=%d seating=%.5fm hits=%d aim_error=%.6f" %
		[clearance, station.hull_leaks.size(), falling, impacts, error, hits, worst])
	check(clearance > 1.0 and station.workshop.lamps.all(func(light: SpotLight3D) -> bool: return light.shadow_enabled),
		"Overhead banks, signs and utility lines clear the entire moving machinery envelope")
	check(station.hull_leaks.size() == station.repair_ships.size() and error < 0.001 and hits == 0 and falling > 240 and impacts >= 14,
		"All damaged hulls drip from the skin onto solid decks, clear of fittings, with a ripple on impact")
	check(worst < 0.001 and quiet, "Tracked lamps and helmet spot follow weld points and park without stray light or airborne drips")
	station.apply_graphics_quality(1)
	check(not station.workshop.visible and station.runway_material.next_pass == null and
		station.workshop.lamps.all(func(light: SpotLight3D) -> bool: return not light.shadow_enabled) and
		station.repair_robots.all(func(bot: Dictionary) -> bool: return not bot.task.visible) and
		station.hull_leaks.all(func(leak: Dictionary) -> bool: return not leak.holder.visible),
		"Switching down releases workshop shadows, floor reflections, task lights and oil effects")
	station.age = saved_age
	station.repair_session_age = session
	station.advance(0)

func verify_equipment(station: StationHangar) -> void:
	var deck := FleetArt.mesh_for("astra_terminal", "ground").generate_triangle_mesh()
	verify_workshop(station, deck)
	var pad_y := FleetArt.mesh_for("landing_gear", "ground").get_aabb().position.y
	var supported := true
	for ship in station.parked_ships:
		var gear := ship.get_node("LandingGear") as Node3D
		var sole := gear.global_transform * (Vector3.UP * pad_y)
		var deck_hit := deck.intersect_ray(sole + Vector3.UP * 0.2, Vector3.DOWN)
		supported = supported and not deck_hit.is_empty() and sole.distance_to(deck_hit["position"]) < 0.005
		supported = supported and carriage_seated(gear, ship.get_child(0).mesh.generate_triangle_mesh())
	check(supported, "All parked soles touch the modeled parking decks")
	var runway_clear := true
	for z in range(-125, 235, 2):
		for x: float in [-8, 0, 8]:
			var p := Vector3(x, StationHangar.RUNWAY, z)
			# The procedural runway covers the floor. No structural piece can project through it.
			runway_clear = runway_clear and deck.intersect_segment(p + Vector3.UP * 3.0, p).is_empty()
	check(runway_clear, "The ring braces and platform castings leave a clear runway")
	var drains := true
	for leak in station.oil_leaks:
		var p: Vector3 = leak["holder"].position
		var spout := p + Vector3.UP * float(leak["drip_h"])
		drains = drains and not deck.intersect_segment(spout, spout + Vector3.UP * 0.74).is_empty()
		for corner in [Vector3.ZERO, Vector3(1.8, 0, 1.8), Vector3(-1.8, 0, 1.8), Vector3(1.8, 0, -1.8), Vector3(-1.8, 0, -1.8)]:
			var top: Vector3 = p + corner
			drains = drains and not deck.intersect_segment(top + Vector3.UP * 0.01, top - Vector3.UP * 0.024).is_empty()
	check(drains, "Every leak starts at a service deck and lands on a solid apron panel")
	var maximum_error := 0.0
	var cable_error := 0.0
	var load_box := FleetArt.mesh_for("hangar_crane_payload", "ground").get_aabb()
	load_box.position.y -= CraneRig.TURBINE_HANG  # slung below the spreader
	var framed := true
	var deck_error := 0.0
	var fan_error := 0.0
	var inspected := 0
	var seated := 0
	var folding := false
	var extending := false
	var plume_fit := true
	var lift := (station.scissor_lifts[0]["node"] as Node3D).get_child(0) as MeshInstance3D
	check(lift.mesh.get_blend_shape_count() == 1 and lift.mesh.get_blend_shape_name(0) == &"Elevation",
			"The lift has a driven elevation pose")
	station.apply_graphics_quality(2)
	station.set_docked_view(true, "rook", 1)
	var attached := true
	var landed := true
	var growing := 0
	var falling := 0
	for frame in 120:
		station.advance(0.25)
		for leak in station.oil_leaks:
			var drop: MeshInstance3D = leak["drop"]
			var wave: float = leak["material"].get_shader_parameter("ripple_phase")
			var extent := drop.mesh.get_aabb().end.y * drop.scale.y
			# Each new ripple starts at impact. The next drop gathers up to release at 1.7s.
			if wave > 1.18 and wave < 1.7:
				growing += 1
				var join := drop.position.y + extent - float(leak["drip_h"])
				attached = attached and drop.visible and join >= -0.0001 and join < 0.01
			elif wave < 1.15:
				landed = landed and not drop.visible
			elif wave > 1.7:
				falling += 1
				landed = landed and drop.visible and drop.position.y >= extent - 0.0001
		for bot in station.repair_robots:
			var torch: Node3D = bot["torch"]
			var contact := torch.transform * (Vector3.BACK * float(bot["length"]))
			maximum_error = maxf(maximum_error, contact.distance_to(bot["target"]))
			var arm: Node3D = bot["arm"]
			var elbow := arm.transform * (Vector3.BACK * float(bot["length"]))
			maximum_error = maxf(maximum_error, elbow.distance_to(torch.position))
		for crane in station.bridge_cranes:
			var rope: Node3D = crane["cables"]
			var hook: Node3D = crane["hook"]
			cable_error = maxf(cable_error, absf(rope.position.y + rope.scale.y))
			cable_error = maxf(cable_error, absf(rope.position.y - hook.position.y - 0.63))
		var load_view := station.get_crane_load_camera_transform().affine_inverse()
		var carrier: Node3D = station.bridge_cranes[0]["hook"]
		framed = framed and fits_default_view(load_view * carrier.global_transform, load_box)
		for robot in station.repair_drones:
			var beam: Node3D = robot["beam"]
			var drone: Node3D = robot["node"]
			if beam.visible:
				inspected += 1
				var lens := drone.transform * Vector3(0, -0.411, 0)
				fan_error = maxf(fan_error, lens.distance_to(beam.position))
		for entry in station.traffic_ships:
			var ship: Node3D = entry["node"]
			var gear: Node3D = entry["gear"]
			var legs := gear.get_child(0) as MeshInstance3D
			if gear.visible and not legs.visible:
				var folded := gear.get_node("FoldingLegs") as MultiMeshInstance3D
				folding = folding or (folded.visible and folded.multimesh.instance_count == 4)
			elif gear.visible and legs.get_blend_shape_count() == 1:
				var stroke := legs.get_blend_shape_value(0)
				extending = extending or (stroke > 0.01 and stroke < 0.99 and gear.scale.is_equal_approx(Vector3.ONE))
			if entry["landed"]:
				var sole := gear.global_transform * (Vector3.UP * pad_y)
				deck_error = maxf(deck_error, absf(sole.y - StationHangar.RUNWAY))
				seated += 1
			if frame != 1:
				continue
			var ports := FleetArt.engine_ports(String(ship.get_child(0).name))
			for tier in ["line_plume", "glow_plume"]:
				var streams: Node3D = entry[tier]
				plume_fit = plume_fit and ports.size() > 0 and streams.get_child_count() == ports.size()
				for i in mini(ports.size(), streams.get_child_count()):
					plume_fit = plume_fit and streams.get_child(i).position.is_equal_approx(ports[i])
	check(growing > 50 and attached, "Growing oil drops stay attached to the drain lips until release")
	check(falling > 200 and landed, "Oil drops reach the slick without clipping the deck or lingering through the ripple")
	check(maximum_error < 0.001 and cable_error < 0.001, "The manipulator joints, welding tips and hoist lines remain registered")
	check(framed, "The moving load camera keeps the complete turbine and spreader in view")
	check(inspected > 0 and fan_error < 0.001, "Moving scan fans start on their camera lens")
	check(seated > 0 and deck_error < 0.001, "The lift rider and arriving traffic remain on their respective deck surfaces")
	check(folding and extending, "Arrivals unfold four rigid legs and extend the telescopic struts")
	check(plume_fit, "Both thruster tiers use every modeled port on the four traffic hulls")
	station.apply_graphics_quality(0)
	station.advance(0.1)
	var quiet := true
	for arc in station.weld_arcs:
		quiet = quiet and not arc["sparks"].visible and arc["light"].light_energy == 0
	for drone in station.repair_drones:
		quiet = quiet and not drone["beam"].visible
	check(quiet, "Reduced effects suppresses welding arcs and inspection beams")

	# Full-limb triangle collision, repair, join and launch study.
	station.apply_graphics_quality(2)
	check(station.humanoid_crew != null, "Astra Hangar deploys the articulated telescoping humanoid repair android")
	if station.humanoid_crew != null:
		var study := station.humanoid_crew.evaluate_motion_and_collisions()
		print("HUMANOID_STUDY: max_speed=%.2fm/s stretch=%.2fm obs_clr=%.2fm plat_margin=%.2fm hull_hits=%d bot_clr=%.2fm drone_clr=%.2fm door_err=%d locs=%d" % [
			study["max_speed"], study["max_total_stretch"], study["min_obstacle_clearance"], study["min_platform_margin"],
			study["hull_limb_collisions"], study["min_welding_bot_clearance"], study["min_drone_clearance"],
			study["door_clip_errors"], study["pad_locations_visited"]
		])
		if int(study["hull_limb_collisions"]) > 0:
			print("HUMANOID_HULL_HITS: first=%s by_phase=%s" % [study["first_hull_collision"], str(study["hull_hit_phases"])])
		check(float(study["max_speed"]) < 4.2 and float(study["max_total_stretch"]) > 0.90,
			"Humanoid android moves smoothly without teleports and stretches >0.9m (arms+torso+legs) to grab high parts")
		check(int(study["climb_up_rung_hits"]) >= 12 and int(study["climb_down_rung_hits"]) >= 10 and int(study["ship_top_samples"]) >= 80,
			"Humanoid android climbs up and down scaffold rungs and suction-climbs onto the top of the ship")
		check(int(study["wrench_samples"]) >= 30 and int(study["welder_samples"]) >= 30,
			"Humanoid android draws both the wrench and plasma welder from its tool belt and holsters them after work")
		check(int(study["jetpack_on_samples"]) >= 50 and int(study["jetpack_leak_errors"]) == 0,
			"Humanoid jetpack Mach-diamond exhaust glows strictly during jetpack flight and stays off otherwise")
		check(int(study["exhaust_samples"]) >= 720 and int(study["exhaust_gaps"]) == 0 and float(study["max_throttle_step"]) < 0.06,
			"Port exhaust stays lit with a smooth throttle the whole way out of the hangar")
		check(float(study["min_obstacle_clearance"]) > 0.05 and float(study["min_platform_margin"]) > 2.0,
			"Collision study proves humanoid android never walks or flies through scaffold posts, scissor lift, rack, or platform edges")
		check(int(study["hull_limb_collisions"]) == 0 and float(study["min_welding_bot_clearance"]) > 1.5 and float(study["min_drone_clearance"]) > 1.4 and int(study["door_clip_errors"]) == 0,
			"Full-limb triangle study proves zero leg/arm hull clipping and zero collisions with welding robot, drone, or station door")
		check(int(study["pad_locations_visited"]) == 3 and bool(study["white_patch_persisted"]) and bool(study["scars_cleared"]) and bool(study["seams_complete"]),
			"Humanoid fetches parts from 3 pad locations, keeps white patch, and perimeter-welds & morphs 2 hull-matching patches with weld seams")
		print("HUMANOID_MOTION: skate=%.2fm/s skate_frames=%d arm_joint=%.2fm/s leg_joint=%.2fm/s yaw_rate=%.2frad/s reach_err=%.3fm torso_hits=%d shin_gap=%.3fm" % [
			study["max_planted_skate"], study["skate_frames"], study["max_arm_joint_speed"], study["max_leg_joint_speed"],
			study["max_yaw_rate"], study["max_hand_reach_error"], study["torso_hull_hits"], study["min_shin_gap"]
		])
		check(float(study["max_planted_skate"]) < 0.75 and int(study["skate_frames"]) <= 24,
			"Planted boots never skate: feet stay on their plants until they swing (walk, shuffle, pivot and ladder)")
		check(float(study["max_arm_joint_speed"]) < 8.0 and float(study["max_leg_joint_speed"]) < 10.0 and float(study["max_yaw_rate"]) < 9.5,
			"No joint pops or heading snaps between choreography phases (stateless transition blending)")
		check(float(study["max_hand_reach_error"]) < 0.25 and int(study["torso_hull_hits"]) == 0 and float(study["min_shin_gap"]) > 0.10,
			"Hands reach their tool/part targets, torso and head never enter the hull, and the legs never cross")
		print("HUMANOID_CARRY: min_part_head_gap=%.3fm arm_peak_at=%s shin_min_at=%s" % [float(study["min_part_head_gap"]), str(study["max_arm_joint_at"]), str(study["min_shin_at"])])
		check(float(study["min_part_head_gap"]) > 0.24,
			"Carried panels, radar and guns are held out at arm's length, clear of the android's head")
		print("HUMANOID_RCS: samples=%d leaks=%d wrong_side=%d pod_part_gap=%.3fm pod_arm_head_gap=%.3fm" % [
			study["rcs_samples"], study["rcs_leaks"], study["rcs_wrong_side"], study["min_pod_part_gap"], study["min_pod_arm_gap"]])
		check(int(study["rcs_samples"]) >= 40 and int(study["rcs_leaks"]) == 0 and int(study["rcs_wrong_side"]) == 0,
			"Shoulder RCS jets fire on the turning side only while the android flies, and stay dark otherwise")
		check(float(study["min_pod_part_gap"]) > 0.02 and float(study["min_pod_arm_gap"]) > 0.0,
			"Shoulder RCS pods clear the carried parts, the head and both upper arms throughout the repair")
		var rs := station.humanoid_crew.evaluate_resupply()
		print("HUMANOID_RESUPPLY: duration=%.1fs cycle=%.1fs reach_viol=%d zone_viol=%d load_hits=%d roll_hits=%d restock_err=%.4fm hook_speed=%.2fm/s first=%s" % [
			station.humanoid_crew.resupply.duration, station.humanoid_crew.cycle_length(), rs["reach_violations"], rs["zone_violations"],
			rs["load_hits"], rs["roll_hits"], rs["restock_error"], rs["max_hook_speed"], rs["first_hit"]
		])
		check(int(rs["reach_violations"]) == 0 and int(rs["zone_violations"]) == 0 and float(rs["max_hook_speed"]) < 4.8,
			"Crane 1 restocks the pad within its trolley reach and its gantry-bounded runway zone at steady crane speeds")
		check(int(rs["load_hits"]) == 0 and int(rs["roll_hits"]) == 0 and bool(rs["lid_open_seen"]) and bool(rs["turbine_parked_seen"]),
			"Crate parts, hull halves and bundles clear the crate, lid, parked turbine, pad fixtures and each other; the dolly roll-out is clear")
		check(float(rs["restock_error"]) < 0.001,
			"After the crane resupply every part and both hull halves sit exactly in their start-of-shift positions")
		print("CRANE_RIG: rig_hits=%d hidden=%d sling_speed=%.2fm/s telescope=%.2fm/s max_spread=%.2fm traffic_gap=%.2fm first=%s" % [
			rs["rig_hits"], rs["rig_hidden"], rs["max_sling_speed"], rs["max_telescope_speed"], rs["max_extension"], rs["min_traffic_gap"], rs["first_rig_hit"]])
		check(float(rs["min_traffic_gap"]) > 2.5,
			"Crane 1 lifts every load high enough to cross well above the departing and arriving ships")
		check(int(rs["rig_hits"]) == 0 and int(rs["rig_hidden"]) == 0,
			"Crane 1's bottom block, swivel hook, spreader gantry and hanging turbine never collide and never pop in or out")
		check(float(rs["max_sling_speed"]) < 3.0 and float(rs["max_telescope_speed"]) < 1.5 and float(rs["max_extension"]) > 4.0,
			"Spreader arms telescope smoothly out to each load and the slings pay out and reel in without jumps")
		var hc2 := station.humanoid_crew
		var exit_start := HumanoidCrew.SEQUENCE_DURATION + hc2.interlude_length()
		hc2.advance_to(exit_start + 0.5, false)
		var hidden_before := not (hc2.pelvis as Node3D).visible
		hc2.advance_to(exit_start + HumanoidCrew.EXIT_DUR * 0.6, false)
		var walking_out := (hc2.pelvis as Node3D).visible and hc2.current_phase == "walk_out_to_ladder"
		hc2.advance_to(exit_start + HumanoidCrew.EXIT_DUR + 3.0, false)
		var repeats := hc2.current_phase == "stretch_grab_patch1"
		check(hidden_before and walking_out and repeats,
			"After the resupply the android walks back out through the airlock and repeats the full repair")
		hc2.advance_to(0.0, false)
		check(bool(study["equipment_mounted"]) and float(study["halves_join_error"]) < 0.001 and bool(study["departed_cleanly"]),
			"Humanoid mounts rotating cabin marine radar & 2 front guns, joins & welds ship halves, enters station door, and ship flies out of hangar")

	station.set_docked_view(true, "rook", 1)
	station.set_player_hull_damage(0.60)
	var aim := 0.0
	for _s in range(10):
		station.advance(0.2)
		if station.is_berth_repair_welding():
			for bot in station.berth_repair_bots + [station.berth_repair_drone]:
				aim = maxf(aim, lamp_error(bot.task, bot.sparks.global_position))
	check(aim < 0.001, "Both berth manipulators and hovering repair drone aim their lights at the moving welds")
	check(not station.berth_leak.is_empty() and station.berth_leak.holder.is_visible_in_tree(), "Damaged player hull drips in the occupied berth")
	var hull_mi := station.player_berth_ship.get_child(0) as MeshInstance3D
	check(station.is_berth_repair_welding() and hull_mi.material_overlay != null and (station.berth_repair_bots[0]["sparks"] as Node3D).visible,
		"Damaged player ship shows exterior battle scars and berth repair robots immediately roll in and weld")
	station.set_player_hull_damage(0.0)
	for _s in range(12):
		station.advance(0.2)
	check(not station.is_berth_repair_welding() and hull_mi.material_overlay == null and not (station.berth_repair_bots[0]["sparks"] as Node3D).visible,
		"Once hull reaches 100%, exterior ship scars vanish and berth repair robots shut off welding and retract")
	check(not station.berth_repair_drone.task.visible and station.berth_repair_bots.all(func(bot: Dictionary) -> bool: return not bot.task.visible),
		"Berth work lights switch off after repair")
	check(not station.berth_leak.holder.visible, "The repaired player ship no longer leaks")

	station.set_docked_view(false)
	station.apply_graphics_quality(1)

func verify_hall(bay: StationHangar, deck: MeshInstance3D) -> void:
	var port := bay.architecture
	var terminal := deck.get_parent()
	var title := port.title
	var columns := terminal.get_node("PlatformPiers") as MeshInstance3D
	var piers := columns.mesh.generate_triangle_mesh()
	var seats := 0
	for side: float in [-1, 1]:
		var crowns: Array[Vector3] = []
		for slip in StationHangar.REPAIR_SLIPS:
			for x: float in [-11.02, 11.02]:
				for z: float in [-12.24, 12.24]:
					crowns.append(Vector3(side * slip.pos.x + x, slip.pos.y - 1.45, slip.pos.z + z))
		for rack: Vector3 in StationHangar.AFT_RACKS:
			var rows := [-0.78, -10.77] if is_equal_approx(rack.y, 2.78) else [-10.2, 10.2]
			for x: float in [-7.06, 7.06]:
				for z: float in rows:
					crowns.append(Vector3(side * (rack.x + x), rack.y - 1.1, rack.z + z))
		for z: float in StationHangar.Fittings.SUPPORT_Z:
			crowns.append(Vector3(side * 48, 21.9, z))
		for crown in crowns:
			var foot := Vector3(crown.x, StationHangar.APRON + 0.32, crown.z)
			var top := crown - Vector3.UP * 1.1
			var reach := Vector3.RIGHT * 3
			if not piers.intersect_segment(foot - reach, foot + reach).is_empty() and not piers.intersect_segment(top - reach, top + reach).is_empty():
				seats += 1
	check(not terminal.has_node("SteelPiers") and seats == 92, "%s: %d/92 platform and gantry supports meet both ends" % [title, seats])
	check(deck.material_override == port.interior.lining and columns.material_override == port.interior.lining
			and bay.workshop.metal == port.interior.lining and not bay.workshop.has_node("CeilingLouvres")
			and bay.runway_material.get_shader_parameter("yard") >= 0, title + " uses local structure and surface finishes")
	var local := true
	for ship in bay.parked_ships:
		local = local and String(ship.get_child(0).name) in port.fleet
	for entry in bay.traffic_ships:
		local = local and String(entry.node.get_child(0).name) in port.fleet
	for ship in bay.repair_ships:
		local = local and port.fleet.any(func(id: String) -> bool: return ship.name.begins_with("DamagedShip_%s_" % id))
	var study := bay.evaluate_launches()
	check(local and study.hull_types == port.fleet.size() and study.fit_errors == 0 and study.door_hits == 0
			and bay.hull_leaks.size() == 7, title + " berths, repairs and launches its local fleet")
	if port.district != null:
		var signature: String = {"cryo": "cryo", "vespera": "vespera", "ignis": "strike", "thalassa": "tide", "kharon": "scarab"}[port.district.world]
		check(bay.parked_ships.any(func(ship: Node3D) -> bool: return ship.get_child(0).mesh == FleetArt.mesh_for(signature)),
				title + " racks include the mission fighter mesh")
		var crew := bay.humanoid_crew
		var outlets := FleetArt.engine_ports(crew.hull_id)
		var aligned := 0
		for jet in crew.departure.jets:
			for nozzle: Node3D in jet.get_children():
				if outlets.has(nozzle.position):
					aligned += 1
		check(aligned == outlets.size() and crew.departure.thrusters.size() == 4, title + " repair jets fit the actual engines")
	var overhead := deck.mesh.generate_triangle_mesh()
	var p := Vector3(2.5, 31, port.well_z + 2.5)
	var end := p + Vector3.UP * 300
	if port.skylight:
		var glass := bay.get_node("RoofLantern/Glazing") as MeshInstance3D
		var exterior := bay.get_node("PortSuperstructure") as MeshInstance3D
		var roof := glass.mesh.generate_triangle_mesh()
		check(overhead.intersect_segment(p, end).is_empty() and exterior.mesh.generate_triangle_mesh().intersect_segment(p, end).is_empty()
				and not roof.intersect_segment(p, end).is_empty() and not roof.intersect_segment(end, p).is_empty(),
				title + " has one open light well with glazing visible from both directions")
	else:
		check(not bay.has_node("RoofLantern") and not overhead.intersect_segment(p, end).is_empty(), title + " has a closed pressure roof")
	bay.apply_graphics_quality(0)
	check(deck.is_visible_in_tree() and columns.is_visible_in_tree() and not bay.workshop.visible,
			title + " keeps its structural shell on Low")
	bay.apply_graphics_quality(2)

func verify_port_exteriors() -> void:
	const Atlas := preload("res://scripts/star_atlas.gd")
	const Port := preload("res://scripts/port_architecture.gd")
	var astra := StationHangar.new(Atlas.HOME)
	root.add_child(astra)
	var harbour := astra.get_node("AstraHarbour") as MeshInstance3D
	var astra_span := harbour.get_aabb().get_longest_axis_size()
	var geometry := harbour.mesh.generate_triangle_mesh()
	for lane: float in [-18, 0, 18]:
		check(geometry.intersect_segment(Vector3(lane, 0, 550), Vector3(lane, 0, -150)).is_empty(),
			"Astra habitation rings leave the flight path clear")
	astra.free()
	var largest_port := 0.0
	var examples := {Atlas.HOME - 1: Port.Shell.CRUISER, Atlas.HOME - Atlas.PLANE: Port.Shell.CITADEL,
		Atlas.HOME - Atlas.WIDTH: Port.Shell.SPIRES, Atlas.HOME + Atlas.WIDTH: Port.Shell.SUNPETAL,
		Atlas.RESCUES.find_key("ignis"): Port.Shell.CALDERA, Atlas.RESCUES.find_key("cryo"): Port.Shell.RIME,
		Atlas.RESCUES.find_key("vespera"): Port.Shell.SKYLINE, Atlas.RESCUES.find_key("thalassa"): Port.Shell.TIDEGLASS,
		Atlas.RESCUES.find_key("kharon"): Port.Shell.MERIDIAN,
		Atlas.RESCUES.find_key("xylo"): Port.Shell.NIGHTBLOOM}
	var combinations := {}
	for id in 512:
		var sample := Port.new(id, 0)
		combinations[Vector4i(sample.ceiling, int(sample.skylight), int(sample.roman_piers), int(sample.roman_girders))] = true
		if sample.shell == Port.Shell.RING and sample.roman_piers and sample.roman_girders and sample.skylight and not examples.values().has(Port.Shell.RING):
			examples[id] = Port.Shell.RING
	check(combinations.size() == 32 and examples.values().has(Port.Shell.RING), "Independent roof, glazing, pillar and beam choices occur on the chart")
	for system: int in examples:
		var bay := StationHangar.new(system)
		if examples[system] in [Port.Shell.SUNPETAL, Port.Shell.CRUISER, Port.Shell.SPIRES]:
			bay.architecture.skylight = true
		root.add_child(bay)
		bay.apply_graphics_quality(2)
		var title := bay.architecture.title
		var deck: MeshInstance3D = bay.get_child(0).get_child(0)
		var extent := AABB()
		for section: MeshInstance3D in bay.find_children("*", "MeshInstance3D", true, false):
			if section.mesh != null:
				extent = extent.merge((bay.global_transform.affine_inverse() * section.global_transform) * section.get_aabb())
		largest_port = maxf(largest_port, extent.get_longest_axis_size())
		check(astra_span >= 2.0 * extent.get_longest_axis_size(), "Astra is at least twice the span of %s (%s)" % [title, extent.size])
		check(bay.architecture.shell == examples[system] and deck.get_aabb().size.y < 90.0 and deck.get_aabb().size.z >= 400.0
				and bay.get_child(0).has_node("Annulus") == (examples[system] == Port.Shell.RING),
			title + " keeps a full repair deck and only a ring port has the annulus")
		var layers := ["PortSuperstructure", "ArrivalBrow"]
		if bay.architecture.district != null:
			layers.append("Habitat")
		for layer in layers:
			var outside := bay.find_child(layer, true, false) as MeshInstance3D
			var exterior_mesh := outside.mesh.generate_triangle_mesh()
			var inverse := outside.global_transform.affine_inverse()
			var clear := true
			for x: float in [-18, 0, 18]:
				for y: float in [-5, 0, 10]:
					clear = clear and exterior_mesh.intersect_segment(inverse * Vector3(x, y, 550), inverse * Vector3(x, y, -12)).is_empty()
			check(clear, title + " leaves the docking and launch lanes clear of " + layer)
		var active := bay.radar_domes + bay.marine_radars + bay.gun_heads
		var poses: Array[Transform3D] = []
		for unit in active:
			poses.append(unit.global_transform)
		bay.advance(1.25)
		if examples[system] == Port.Shell.NIGHTBLOOM:
			check(active.is_empty() and bay.bloom != null and bay.bloom.skin.get_shader_parameter("tide") > 1,
				"Xylo-Mire breathes rather than using mechanical antenna and gun mounts")
			check(bay.find_children("RootCradle", "MeshInstance3D", true, false).size() == 8 and bay.runway_material.get_shader_parameter("nursery"), "Living cradles and resin runway at the hive")
			var roots := bay.bloom.get_node("MangrovePiers") as MeshInstance3D
			var piers := roots.mesh.generate_triangle_mesh()
			check(not bay.get_child(0).has_node("SteelPiers") and roots.material_override == bay.bloom.skin and roots.get_instance_shader_parameter("root_column") == true,
				"Living supports replace rather than cover the steel legs")
			check(deck.material_override == bay.bloom.lining and bay.workshop.metal == bay.bloom.lining and
				bay.bloom.lining.get_shader_parameter("chitin_map") == bay.runway_material.get_shader_parameter("chitin_map"),
				"The hive walls, ceiling louvres and runway share their resin texture")
			for side: float in [-1, 1]:
				for slip in StationHangar.REPAIR_SLIPS:
					for x: float in [-11.02, 11.02]:
						for z: float in [-12.24, 12.24]:
							var foot := Vector3(slip.pos.x * side + x, StationHangar.APRON + 0.4, slip.pos.z + z)
							check(not piers.intersect_segment(foot - Vector3.RIGHT * 4, foot + Vector3.RIGHT * 4).is_empty(),
								"Repair leg has a rooted foot under " + str(slip.pos))
				for rack: Vector3 in StationHangar.AFT_RACKS:
					var rows := [-0.78, -10.77] if is_equal_approx(rack.y, 2.78) else [-10.2, 10.2]
					for x: float in [-7.06, 7.06]:
						for z: float in rows:
							var crown := Vector3(side * (rack.x + x), rack.y - 1.05, rack.z + z)
							check(not piers.intersect_segment(crown - Vector3.RIGHT * 3, crown + Vector3.RIGHT * 3).is_empty(),
								"Living supports meet the aft shelf at " + str(crown))
		else:
			verify_hall(bay, deck)
			check(not bay.radar_domes.is_empty() and not bay.marine_radars.is_empty() and not bay.gun_heads.is_empty(),
				title + " has dishes, rotating arrays and lasers")
			if bay.architecture.district != null:
				var drive := bay.architecture.district.moving.front() as Node3D
				var prior := drive.transform
				bay.advance(0.5)
				check(not drive.transform.is_equal_approx(prior), title + " has a working local mechanism")
		for i in active.size():
			var pose: Transform3D = active[i].global_transform
			var raised := pose.origin.y > 30
			if examples[system] == Port.Shell.RING:
				raised = Vector2(pose.origin.x, pose.origin.y - 6).length() >= 167.9
			check(pose.origin.is_equal_approx(poses[i].origin) and not pose.basis.is_equal_approx(poses[i].basis) and raised,
				title + " deck equipment turns about a fixed raised mount")
		bay.free()
	print("PORT_SPANS_METRES astra=", astra_span, " largest_other=", largest_port)

func run() -> void:
	var radar := RadarDish.new()
	root.add_child(radar)
	radar.animate(0)
	radar.animate(4)
	check(absf(radar.dish.rotation.y - 3.0) < 0.001, "Ground radar rotates continuously beyond the old oscillating range")
	radar.receive_hit(5)
	var stopped: Basis = radar.dish.basis
	radar.animate(8)
	check(radar.dish.basis.is_equal_approx(stopped), "Destroyed ground radars stop rotating")
	radar.queue_free()
	var kharon_radar := RadarDish.new()
	kharon_radar.sector = "kharon"
	root.add_child(kharon_radar)
	kharon_radar.animate(0.0)
	var k_rot0 := kharon_radar.dish.rotation.y
	kharon_radar.animate(3.2)
	check(kharon_radar.dish.get_child(0).name == "kharon_marine_radar_bar" and absf(kharon_radar.dish.rotation.y - k_rot0) > 1.5,
		"Kharon ground radar uses a continuously rotating rectangular open-array marine radar")
	kharon_radar.queue_free()
	for orbital in [false, true]:
		var boss := BossEncounter.new()
		boss.orbital = orbital
		root.add_child(boss)
		var before: Basis = boss.radars[0].scanner.basis
		boss.advance(1.0, Vector3(0, 0, 120), Vector3.ZERO)
		check(boss.radars.size() == 2 and not before.is_equal_approx(boss.radars[0].scanner.basis) and boss.radars[0].is_visible_in_tree(), "Capital ships carry two visibly rotating marine radar scanners")
		boss.queue_free()
	var station := StationHangar.new()
	root.add_child(station)
	var designs: Dictionary = {}
	var clear_lane: bool = true
	for ship in station.parked_ships:
		designs[ship.get_meta("design")] = true
		clear_lane = clear_lane and absf(ship.position.x) >= 22
	check(station.parked_ships.size() == 8 and designs.size() == 4, "Expanded hangar contains eight parked ships in four distinct designs")
	check(clear_lane, "Parked ships leave the central docking corridor clear")
	var hull: MeshInstance3D = station.get_child(0).get_child(0)
	var bounds: AABB = hull.mesh.get_aabb()
	check(bounds.size.x > 180 and bounds.size.z > 230, "Station shell and docking apron are substantially larger than the original bay")
	check(bounds.size.x >= 380 and bounds.size.y >= 380 and bounds.size.z >= 400, "Enlarged Astra concourse and outer ring span over 380m across and 400m long")
	var repair_clear := true
	var scarred_repairs := 0
	for broken in station.repair_ships:
		var world_bay: Vector3 = broken.get_parent().position
		repair_clear = repair_clear and absf(world_bay.x) >= 28.0 and world_bay.z > 10.0
		var surface := broken.get_child(0) as MeshInstance3D
		if surface != null and surface.material_overlay != null:
			scarred_repairs += 1
	check(station.repair_ships.size() == 7 and repair_clear and scarred_repairs == 7 and station.supply_crate != null, "Seven battle-damaged ships line the landing approach (Stbd bay 3 holds the supply crate) without encroaching on the flight lane")
	check(station.humanoid_robot != null and station.scissor_lifts.size() == 7 and station.oil_leaks.size() == 5, "Hangar includes scissor lifts, reflective oil pools and one humanoid repair robot")
	check(station.hangar_lights.size() >= 20 and station.weld_arcs.size() >= 4, "Hangar concourse and repair bays include multi-bay OmniLight3D point lighting and active welding arcs")
	var dome_before: Basis = station.radar_domes[0].basis
	var marine_before: Basis = station.marine_radars[0].basis
	var gun_before: Basis = station.gun_heads[0].basis
	var station_before: Transform3D = station.transform
	station.advance(1.0)
	check(station.radar_domes.size() == 6 and station.marine_radars.size() == 8 and station.gun_heads.size() == 8 and not station.radar_domes[0].basis.is_equal_approx(dome_before) and not station.marine_radars[0].basis.is_equal_approx(marine_before) and not station.gun_heads[0].basis.is_equal_approx(gun_before), "Radar domes, marine scanners, and gun heads all move independently")
	check(station.transform.is_equal_approx(station_before), "Animated station equipment never moves the docking reference frame")

	await verify_rig("cargo_gantry", &"Transfer", 4, ["Carriage", "Cable", "Container"])
	await verify_rig("field_rover", &"Patrol", 8, ["Panorama", "Wheel_-1_0", "Wheel_1_2"])
	verify_side_gantries(station)
	verify_cranes(station)
	verify_hangar_voyagers(station)

	# Hangar Motion Study: 300 frames (60s @ 5Hz) across all playable hulls (2.0x Rook/Hawk/Skiff + 3.0x Titan + 3.2x Bastion)
	station.apply_graphics_quality(2)
	for playable_hull in ["rook", "hawk", "titan", "bastion", "emergency"]:
		station.set_docked_view(true, playable_hull, 2)
		verify_berth(station, playable_hull)
		var min_crane := INF
		var min_hook := INF
		var min_berth_traffic := INF
		var min_wingtip := INF
		var min_robot := INF
		var min_platform := INF
		var cam_pos0: Vector3 = station.get_crane_load_camera_transform().origin
		var cam_moved := false
		for _step in range(300):
			station.advance(0.2)
			var c: Dictionary = station.check_motion_clearances()
			min_crane = minf(min_crane, float(c["min_crane_gap"]))
			min_hook = minf(min_hook, float(c["min_hook_clearance"]))
			min_berth_traffic = minf(min_berth_traffic, float(c["min_berth_traffic_gap"]))
			min_wingtip = minf(min_wingtip, float(c["min_bay_wingtip_gap"]))
			min_robot = minf(min_robot, float(c["min_robot_clearance"]))
			min_platform = minf(min_platform, float(c["min_platform_margin"]))
			if station.get_crane_load_camera_transform().origin.distance_to(cam_pos0) > 4.0:
				cam_moved = true
		print("MOTION_STUDY[%s]: crane_gap=%.2fm hook_clr=%.2fm traffic_gap=%.2fm wingtip_gap=%.2fm robot_clr=%.2fm plat_margin=%.2fm" % [
			playable_hull, min_crane, min_hook, min_berth_traffic, min_wingtip, min_robot, min_platform
		])
		check(min_crane > 20.0 and min_hook > 3.0 and min_berth_traffic > 5.0 and min_wingtip > 4.0 and min_robot > 0.8 and min_platform > 3.5 and cam_moved,
			"Motion & platform study for %s proves zero interference and >3.5m platform edge margin" % playable_hull)
	station.transform = Transform3D(Basis.from_euler(Vector3(0.1, 1.2, 0.0)), Vector3(114, 287, -318))
	station.force_update_transform()
	var from_world: Transform3D = station.bay_pilot.get_shader_parameter("bay_from_world")
	var fixture := from_world * station.berth_light.global_position
	check(fixture.distance_to(station.berth_light.position) < 0.001, "Glazing follows a rotated station's roof lights")
	station.transform = Transform3D.IDENTITY
	station.force_update_transform()
	for tier in [0, 1]:
		station.apply_graphics_quality(tier)
		check(not station.berth_light.visible and not station.berth_light.shadow_enabled,
				"Berth light needs no shadow atlas on quality %d" % tier)
	station.apply_graphics_quality(2)
	station.set_docked_view(false)
	check(not station.berth_light.visible and not station.berth_light.shadow_enabled,
			"An empty berth releases the shadow light")
	verify_equipment(station)
	station.queue_free()
	await process_frame
	verify_port_exteriors()
	var scene: PackedScene = load("res://main.tscn")
	var game: Node3D = scene.instantiate()
	root.add_child(game)
	await process_frame
	game.start_flight()
	game.pause_flight()
	game.set_process(false)
	game.set_physics_process(false)
	game.targets.clear()
	game.is_campaign = true
	game.campaign = CampaignState.new()
	game.hud.campaign = game.campaign
	game.flight.configure_campaign(game.campaign)
	var rock := Asteroid.new()
	rock.radius = 6.0
	rock.routed = true
	rock.course_position = Vector3(0, 0, -50)
	rock.mineral = true
	game.add_child(rock)
	game.targets.append(rock)
	game._strike({"collider": rock, "position": rock.global_position}, 6)
	var chunks_valid: bool = true
	for chunk in game.rock_fragments:
		chunks_valid = chunks_valid and chunk.fragment and chunk.radius < rock.radius and chunk.collision_layer == 3 and not chunk.mineral and not chunk.volatile and not chunk.indestructible
	check(game.rock_fragments.size() == 3 and chunks_valid, "Shattering an asteroid creates three smaller shootable and collidable rocks")
	check(game.debris.is_empty() and not game.rock_debris.is_empty() and game.rock_debris[0].chunks.size() == 7, "Asteroids use rocky volumetric debris rather than ship hull triangles")
	var paid: int = game.campaign.credits
	var first: Asteroid = game.rock_fragments[0]
	var at: Vector3 = first.global_position
	game._strike({"collider": first, "position": at}, first.armor)
	game._advance_rock_fragments(0.1, Vector3(0, 100, 0), Vector3(0, 100, 0))
	check(game.rock_fragments.size() == 2 and game.campaign.credits == paid and game.campaign.stats["asteroids"] == 1 and game.mineral_pickups.size() == 1, "Destroying child rocks neither splits recursively nor duplicates credits, minerals, or original-rock statistics")
	var moving: Asteroid = game.rock_fragments[0]
	moving.global_position = Vector3(-10, 0, 0)
	moving.fragment_velocity = Vector3(100, 0, 0)
	game.mode = game.Mode.FLIGHT
	var shield: float = game.flight.shields
	var hull_before_impact: float = game.flight.hull
	var offset_before_impact: Vector2 = game.flight.offset
	game._advance_rock_fragments(0.2, Vector3.ZERO, Vector3.ZERO)
	check(game.flight.hull < hull_before_impact and game.flight.shields == shield and game.flight.offset != offset_before_impact and not game.rock_fragments.has(moving), "A fast-moving fragment deflects the pilot and dents the hull through shields")
	game.pause_flight()
	var frozen: Vector3 = game.rock_fragments[0].global_position
	game._physics_process(3.0)
	check(game.rock_fragments[0].global_position == frozen, "Pause freezes physical rock fragments")
	for fragment in game.rock_fragments:
		fragment.fragment_age = Asteroid.FRAGMENT_LIFETIME - 0.1
	game._advance_rock_fragments(0.2, Vector3(0, 100, 0), Vector3(0, 100, 0))
	check(game.rock_fragments.is_empty() and game.campaign.credits == paid, "Old fragments expire without another payout")
	for _i in range(18):
		game._spawn_rock_fragments(rock)
	check(game.rock_fragments.size() == game.MAX_ROCK_FRAGMENTS, "Physical fragment population remains bounded during heavy shattering")
	game._clear_stage()
	check(game.rock_fragments.is_empty() and game.rock_debris.is_empty(), "Phase cleanup removes all physical and visual rock fragments")
	await NativeRender.close_game(game)
	print("RADAR_ROCK_HANGAR_FAILURES=", failures)
	quit(failures)

func check(condition: bool, description: String) -> void:
	if condition:
		print("PASS: ", description)
	else:
		push_error("FAIL: " + description)
		failures += 1
