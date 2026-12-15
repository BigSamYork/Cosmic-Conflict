extends SceneTree

var failures: int = 0

func _initialize() -> void:
	call_deferred("run")

func verify_equipment(station: StationHangar) -> void:
	var deck := FleetArt.mesh_for("astra_terminal", "ground").generate_triangle_mesh()
	var pad_y := FleetArt.mesh_for("landing_gear", "ground").get_aabb().position.y
	var supported := true
	for ship in station.parked_ships:
		var gear := ship.get_node("LandingGear") as Node3D
		var sole := gear.global_transform * (Vector3.UP * pad_y)
		var deck_hit := deck.intersect_ray(sole + Vector3.UP * 0.2, Vector3.DOWN)
		supported = supported and not deck_hit.is_empty() and sole.distance_to(deck_hit["position"]) < 0.005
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
	var deck_error := 0.0
	var fan_error := 0.0
	var inspected := 0
	var seated := 0
	var plume_fit := true
	var lift := station.humanoid_robot.get_parent().get_child(0) as MeshInstance3D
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
			var rope: Node3D = crane["ropes"]
			var hook: Node3D = crane["hook"]
			cable_error = maxf(cable_error, absf(rope.position.y + rope.scale.y))
			cable_error = maxf(cable_error, absf(rope.position.y - hook.position.y - 0.63))
		if lift.mesh.get_blend_shape_count() == 1:
			var gap := station.humanoid_robot.position.y - lerpf(2.4, 3.5, lift.get_blend_shape_value(0))
			deck_error = maxf(deck_error, absf(gap))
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
	check(inspected > 0 and fan_error < 0.001, "Moving scan fans start on their camera lens")
	check(seated > 0 and deck_error < 0.001, "The lift rider and arriving traffic remain on their respective deck surfaces")
	check(plume_fit, "Both thruster tiers use every modeled port on the four traffic hulls")
	station.apply_graphics_quality(0)
	station.advance(0.1)
	var quiet := true
	for arc in station.weld_arcs:
		quiet = quiet and not arc["sparks"].visible and arc["light"].light_energy == 0
	for drone in station.repair_drones:
		quiet = quiet and not drone["beam"].visible
	check(quiet, "Reduced effects suppresses welding arcs and inspection beams")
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
	check(station.repair_ships.size() == 8 and repair_clear and scarred_repairs == 8, "Eight battle-damaged ships (four per side) line the landing approach without encroaching on the flight lane")
	check(station.humanoid_robot != null and station.scissor_lifts.size() == 8 and station.oil_leaks.size() == 5, "Hangar includes FreeCAD scissor lifts, reflective oil pools, and one humanoid repair robot")
	check(station.hangar_lights.size() >= 20 and station.weld_arcs.size() >= 4, "Hangar concourse and repair bays include multi-bay OmniLight3D point lighting and active welding arcs")
	var dome_before: Basis = station.radar_domes[0].basis
	var marine_before: Basis = station.marine_radars[0].basis
	var gun_before: Basis = station.gun_heads[0].basis
	var station_before: Transform3D = station.transform
	station.advance(1.0)
	check(station.radar_domes.size() == 6 and station.marine_radars.size() == 8 and station.gun_heads.size() == 8 and not station.radar_domes[0].basis.is_equal_approx(dome_before) and not station.marine_radars[0].basis.is_equal_approx(marine_before) and not station.gun_heads[0].basis.is_equal_approx(gun_before), "Radar domes, marine scanners, and gun heads all move independently")
	check(station.transform.is_equal_approx(station_before), "Animated station equipment never moves the docking reference frame")

	# Hangar Motion Study: 600 frames (60s @ 10Hz) for both 3.0x Titan and 3.2x Bastion
	station.apply_graphics_quality(2)
	for heavy_hull in ["titan", "bastion"]:
		station.set_docked_view(true, heavy_hull, 2)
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
			heavy_hull, min_crane, min_hook, min_berth_traffic, min_wingtip, min_robot, min_platform
		])
		check(min_crane > 20.0 and min_hook > 3.0 and min_berth_traffic > 5.0 and min_wingtip > 4.0 and min_robot > 0.8 and min_platform > 3.5 and cam_moved,
			"Motion & platform study for %s proves zero interference and >3.5m platform edge margin" % heavy_hull)
	station.apply_graphics_quality(1)
	station.set_docked_view(false)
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
	game.sound.stop_all()
	game.queue_free()
	await process_frame
	print("RADAR_ROCK_HANGAR_FAILURES=", failures)
	quit(failures)

func check(condition: bool, description: String) -> void:
	if condition:
		print("PASS: ", description)
	else:
		push_error("FAIL: " + description)
		failures += 1
