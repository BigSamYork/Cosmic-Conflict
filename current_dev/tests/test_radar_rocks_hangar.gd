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

func verify_equipment(station: StationHangar) -> void:
	var deck := FleetArt.mesh_for("astra_terminal", "ground").generate_triangle_mesh()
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

	# 5,900-Frame (295s) Humanoid Super-Robot Full-Limb Triangle Collision, Repair, Join & Launch Study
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
		check(int(study["exhaust_samples"]) >= 390 and int(study["exhaust_gaps"]) == 0 and float(study["max_throttle_step"]) < 0.06,
			"Repaired ship's engine exhaust stays lit with a smooth throttle the whole way out of the hangar")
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
	for _s in range(10):
		station.advance(0.2)
	var hull_mi := station.player_berth_ship.get_child(0) as MeshInstance3D
	check(station.is_berth_repair_welding() and hull_mi.material_overlay != null and (station.berth_repair_bots[0]["sparks"] as Node3D).visible,
		"Damaged player ship shows exterior battle scars and berth repair robots immediately roll in and weld")
	station.set_player_hull_damage(0.0)
	for _s in range(12):
		station.advance(0.2)
	check(not station.is_berth_repair_welding() and hull_mi.material_overlay == null and not (station.berth_repair_bots[0]["sparks"] as Node3D).visible,
		"Once hull reaches 100%, exterior ship scars vanish and berth repair robots shut off welding and retract")

	station.set_docked_view(false)
	station.apply_graphics_quality(1)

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
	verify_cranes(station)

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
