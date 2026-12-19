extends SceneTree

var failures: int = 0

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	await verify()
	await process_frame
	print("GROUND_ROUTES_FAILURES=", failures)
	quit(failures)

func verify() -> void:
	verify_geometry()
	verify_canyon_rims()
	verify_steering_envelope()
	verify_distant_ground()
	verify_supplies()
	await verify_game()

func verify_geometry() -> void:
	for fps in [30, 45]:
		for hazard in [false, true]:
			var director := FlightDirector.new()
			director.ground_course = Transform3D(Basis(Vector3.UP, 0.8), Vector3(1700, 900, -2300))
			director.ground_route = GroundRoute.new()
			director.ground_route.advance(GroundRoute.FORK, 5 if hazard else -5)
			director.begin_phase("ground", Transform3D.IDENTITY)
			var previous: Transform3D = director.frame
			var max_step: float = 0
			var max_turn: float = 0
			var wrong_path: bool = false
			for i in range(1, fps * 90 + 1):
				var elapsed: float = float(i) / fps
				var distance: float = elapsed * FlightState.SPEED
				director.advance("ground", 1.0 / fps, distance, elapsed, [])
				max_step = maxf(max_step, director.frame.origin.distance_to(previous.origin))
				max_turn = maxf(max_turn, director.frame.basis.get_rotation_quaternion().angle_to(previous.basis.get_rotation_quaternion()))
				if not hazard or distance >= GroundRoute.REJOIN:
					wrong_path = wrong_path or not director.frame.is_equal_approx(director.ground_course * FlightState.rail_frame(distance))
				previous = director.frame
			check(max_step < 50.0 / fps and max_turn < 0.025 and not wrong_path, "%s route is continuous through fork/rejoin and translated course at %d Hz (%.3fm / %.4frad)" % ["Hazard" if hazard else "Safe", fps, max_step, max_turn])
			check(director.frame.is_equal_approx(director.ground_course * FlightState.rail_frame(3780)), "Both routes reach the same boss entry after exactly ninety active seconds")
	var closed := GroundRoute.new()
	check(not closed.advance(GroundRoute.FORK - 0.01, 8), "Steering on approach does not commit early")
	closed.advance(GroundRoute.FORK, 0)
	check(not closed.advance(GroundRoute.FORK + 1, 8) and not closed.selected, "Center defaults to safe and crossing sides after commitment cannot reroute")
	check(not closed.finish_hazard(GroundRoute.REJOIN + 100, true), "The default safe route cannot complete the hazard trench")
	var selected := GroundRoute.new()
	selected.advance(GroundRoute.FORK, GroundRoute.HAZARD_COMMIT_X)
	check(not selected.finish_hazard(GroundRoute.REJOIN - 0.1, true) and not selected.finish_hazard(GroundRoute.REJOIN, false), "Hazard completion requires reaching the rejoin alive")
	check(selected.finish_hazard(GroundRoute.REJOIN, true) and not selected.finish_hazard(GroundRoute.REJOIN + 100, true), "Hazard completion triggers once")

func verify_canyon_rims() -> void:
	for icy in [false, true]:
		var sector := "Cryo" if icy else "Ignis"
		var seams := true
		var collision := true
		for start in [1408, 1536, 1920, 2048, 2560, 2688]:
			var chunk := VectorArt.terrain_chunk(start, true, icy)
			var mesh: Mesh = chunk.get_child(0).mesh
			var points: PackedVector3Array = mesh.get_meta("fragment_vertices")
			var edge := {}
			for i in mesh.get_meta("fragment_indices"):
				var point := points[i]
				edge[-point.z] = maxf(edge.get(-point.z, -INF), point.x)
			for row in 17:
				var travel: float = start + 8 * row
				var right := maxf(153, GroundRoute.lateral_offset(travel) + 108)
				seams = seams and is_equal_approx(edge.get(travel, -INF), VectorArt.ground_point(right, travel, true).x)
			var cover: ConcavePolygonShape3D = mesh.get_meta("ground_cover", null)
			collision = collision and cover != null and cover.get_faces().size() == 16 * 29 * 6
			if cover != null:
				for point in cover.get_faces():
					collision = collision and point.x - FlightState.rail_point(-point.z).x <= 153.001
			chunk.free()
		check(seams, "%s rim follows the outer lane across the entrance, full split and rejoin seams" % sector)
		check(collision, "%s keeps the original 29 collision cells per row inside the 153 m boundary" % sector)

func verify_steering_envelope() -> void:
	# The outer ridge may change, but all four corners of any coarse
	# cell crossed at full lateral deflection must keep their old heights.
	# The finer grids subdivide these same cells.
	var clear := true
	for t in range(-128, 3781, 4):
		for pose: Transform3D in [FlightState.rail_frame(t), GroundRoute.frame(t)]:
			for side: float in [-1.0, 1.0]:
				var edge := pose * Vector3(side * (FlightState.WIDE_HALF_WIDTH + 1.5), 0, 0)
				var base := floorf(-edge.z / 16.0) * 16.0
				for row: float in [base, base + 16.0]:
					var left := floorf((edge.x - FlightState.rail_point(row).x) / 18.0) * 18.0
					for x: float in [left, left + 18.0]:
						var shoulder := maxf(0.0, absf(x) - 12.0)
						shoulder = minf(shoulder, maxf(0.0, absf(x - GroundRoute.lateral_offset(row)) - 10.0))
						var original := 0.4 * shoulder + sin(row * 0.043 + x * 0.17) * minf(8.0, 0.33 * shoulder)
						var height := VectorArt.ground_point(x, row, true).y
						clear = clear and absf(height - original + 1.0) < 0.0001
	check(clear, "The new skyline preserves the coarse collision cells at both full steering limits")

func verify_distant_ground() -> void:
	var initial_quality := VectorArt.graphics_quality
	for sector: String in ["ignis", "cryo", "kharon", "xylo", "vespera"]:
		var extended := true
		var seamless := true
		var decorative := true
		var grounded := true
		var contacts := 0
		for quality in 3:
			VectorArt.set_graphics_quality(quality)
			var previous := {}
			for block in [-1, 0, 8, 9, 10, 15, 16, 22, 23]:
				var start: float = block * VectorArt.CHUNK_LENGTH
				var tile: Node3D
				match sector:
					"xylo": tile = XyloArt.terrain_chunk(start, true)
					"vespera": tile = VesperaArt.terrain_chunk(start, true)
					"kharon": tile = FrontierArt.terrain_chunk(start, sector, true)
					_: tile = VectorArt.terrain_chunk(start, true, sector == "cryo")
				var beginning := {}
				var end := {}
				var fork := start + VectorArt.CHUNK_LENGTH > GroundRoute.FORK and start < GroundRoute.REJOIN
				var overlays := 0
				for child in tile.get_children():
					if child is MeshInstance3D and child.mesh.has_meta(&"terrain_contact"):
						overlays += 1
						contacts += 1
						grounded = grounded and child.mesh.has_meta(&"decorative_ground_cover")
						var patch: PackedVector3Array = child.mesh.get_faces()
						var bias := 0.029 if sector in ["xylo", "vespera"] else 0.032
						for i in range(0, patch.size(), 3):
							var point := (patch[i] + patch[i + 1] + patch[i + 2]) / 3.0
							var face := GroundArt.surface_plane(point, sector, fork)
							var height := GroundArt.surface_height(point, face)
							grounded = grounded and absf(point.y - height - bias) < 0.0015
					if not child is MeshInstance3D or child.material_override != GroundArt.materials[sector]:
						continue
					var mesh: Mesh = child.mesh
					extended = extended and mesh.get_surface_count() == 2 and mesh.get_aabb().size.x >= 936.0
					if block == -1:
						extended = extended and mesh.get_aabb().end.z >= 640.0
					for surface in mesh.get_surface_count():
						var arrays := mesh.surface_get_arrays(surface)
						var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
						var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
						for i in points.size():
							var p := points[i]
							if p.z == -start:
								beginning[p] = normals[i]
							if p.z == -start - VectorArt.CHUNK_LENGTH:
								end[p] = normals[i]
					# Trimesh collision welds positions to 0.1 mm. Rebuild
					# the original single surface with the same quantization.
					var original := ArrayMesh.new()
					original.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, mesh.surface_get_arrays(0))
					var faces: PackedVector3Array = mesh.get_meta(&"ground_cover").get_faces()
					if fork and sector in ["cryo", "ignis"]:
						var playable := {}
						for point in mesh.get_meta(&"fragment_vertices"):
							playable[point] = true
						for p in faces:
							decorative = decorative and playable.has(p)
					else:
						decorative = decorative and faces == original.create_trimesh_shape().get_faces()
				grounded = grounded and overlays <= 1
				if block in [0, 9, 10, 16, 23]:
					seamless = seamless and beginning.size() == previous.size() and not beginning.is_empty()
					for p: Vector3 in beginning:
						seamless = seamless and previous.has(p) and previous[p].dot(beginning[p]) > 0.999
				previous = end
				tile.free()
		check(extended, sector + " extends both sides and the first visible tile through the dive")
		check(seamless, sector + " distant ground joins the next tile at the fork, split and rejoin")
		check(decorative, sector + " keeps all collision vertices inside the original playable mesh")
		check(grounded and contacts > 0, sector + " batches decorative shadows on the actual triangle under each foundation")
	VectorArt.set_graphics_quality(initial_quality)

func verify_supplies() -> void:
	var campaign := CampaignState.new()
	campaign.ship = "emergency"
	campaign.secondary = true
	campaign.countermeasures = true
	var flight := FlightState.new()
	flight.configure_campaign(campaign)
	flight.shields = 10
	flight.ammo = 2
	campaign.flares = 2
	var heard: Array[String] = []
	for kind in ["shield", "ordnance", "flare"]:
		var supply := SupplyPickup.new()
		supply.sound_requested.connect(func(id: String) -> void: heard.append(id))
		supply.kind = kind
		root.add_child(supply)
		check(supply.label(campaign, flight).contains("FLY THROUGH"), "Usable %s refill advertises collection" % kind)
		var message: String = supply.advance(1.0, Vector3(0, 0, 20), Vector3(0, 0, -20), true, campaign, flight)
		check(not message.is_empty() and not supply.active, "Swept crossing collects the %s supply, even across a large frame" % kind)
		var snapshot := Vector3(flight.shields, flight.ammo, campaign.flares)
		check(supply.advance(1.0, Vector3.BACK, Vector3.FORWARD, true, campaign, flight).is_empty() and snapshot == Vector3(flight.shields, flight.ammo, campaign.flares), "The %s supply cannot be collected twice" % kind)
		supply.queue_free()
	check(heard == ["supply_shield", "supply_ordnance", "supply_flare"], "Each fly-through refill sounds once and identifies the inventory it charged")
	heard.clear()
	check(flight.shields == 35 and flight.ammo == 3 and campaign.flares == 3 and campaign.credits == 0, "Shield, ordnance and flare pickups use separate capped inventories without bonus credits")
	for kind in ["ordnance", "flare", "shield"]:
		var supply := SupplyPickup.new()
		supply.sound_requested.connect(func(id: String) -> void: heard.append(id))
		supply.kind = kind
		root.add_child(supply)
		flight.shields = flight.max_shields
		var before := campaign.credits
		check(supply.label(campaign, flight).contains("SALVAGE / +50 CR"), "Full %s inventory advertises salvage on approach" % kind)
		var message: String = supply.advance(0.1, Vector3.BACK, Vector3.FORWARD, true, campaign, flight)
		check(message.contains("+50 CR") and campaign.credits == before + 50 and flight.ammo == 3 and campaign.flares == 3 and flight.shields == flight.max_shields, "Full %s inventory pays salvage and never overfills" % kind)
		check(supply.advance(0.1, Vector3.FORWARD, Vector3.BACK, true, campaign, flight).is_empty() and campaign.credits == before + 50, "Crossing a salvaged supply again cannot pay twice")
		supply.queue_free()
	check(heard == ["salvage_mineral", "salvage_mineral", "salvage_mineral"], "Salvage uses the collection sound once per pickup")
	campaign.secondary = false
	campaign.countermeasures = false
	campaign.flares = 0
	flight.ammo = 0
	for kind in ["ordnance", "flare"]:
		var supply := SupplyPickup.new()
		supply.kind = kind
		root.add_child(supply)
		check(supply.label(campaign, flight).contains("SALVAGE / +50 CR"), "Missing %s equipment turns the supply into salvage on approach" % kind)
		check(supply.advance(0.1, Vector3.BACK, Vector3.FORWARD, true, campaign, flight).contains("+50 CR") and flight.ammo == 0 and campaign.flares == 0, "Missing %s equipment grants salvage without an unlock or ammunition" % kind)
		supply.queue_free()
	var untouched := SupplyPickup.new()
	root.add_child(untouched)
	check(untouched.advance(0.1, Vector3.BACK, Vector3.FORWARD, false, campaign, flight).is_empty() and untouched.active and not untouched.visible, "The safe route cannot see or collect hazard supplies")
	flight.hull = 0
	check(untouched.advance(0.1, Vector3.BACK, Vector3.FORWARD, true, campaign, flight).is_empty() and untouched.active, "An ejected pilot cannot collect a supply in the same frame")
	check(campaign.credits == 250 and campaign.earned == 250 and campaign.combat_score == 0, "Only the five collected surplus supplies contribute earnings")
	untouched.queue_free()

func verify_game() -> void:
	var scene: PackedScene = load("res://main.tscn")
	var game: Node3D = scene.instantiate()
	root.add_child(game)
	await process_frame
	game.start_flight()
	check(game.ground_branch == null and game.director.ground_route == null, "Training retains its original unbranched course")
	game.set_process(false)
	game.set_physics_process(false)
	game.campaign = CampaignState.new()
	game.campaign.secondary = true
	game.campaign.countermeasures = true
	game.campaign.ammo = 1
	game.campaign.flares = 0
	var path: String = "user://ground-route-test-%d.json" % OS.get_process_id()
	game.store = CampaignStore.new(path)
	check(game.store.save_game(game.campaign) == OK, "Ground entry checkpoint is saved before choosing a branch")
	var entry: Dictionary = game.campaign.to_dict()
	await game._load_phase()
	game.mode = game.Mode.FLIGHT
	await physics_frame
	await physics_frame
	verify_terrain(game)
	await verify_scenery_contacts(game)
	for sector in ["ignis", "cryo"]:
		game.campaign.sector = sector
		for hazard in [false, true]:
			game.ground_branch.route.selected = hazard
			for distance in [1543.5, 2021.5, 2791.5]:
				game.director.advance("ground", 0, distance, 0, game.targets)
				for side in [-1, 1]:
					game.flight.offset = Vector2(side * 60, -25)
					check(game._limit_canyon_travel(), "%s rejects a below-ground steering request" % sector)
					game._update_camera()
					var local: Vector3 = game.director.ground_course.affine_inverse() * game.camera.transform.origin
					check(local.y > -1 and VectorArt.canyon_clearance(local, true, sector == "cryo", game.flight.collision_radius) >= -0.001,
						"%s pilot stays above the selected canyon floor" % sector)
			game.flight.offset = Vector2.ZERO
			check(not game._limit_canyon_travel(), "Clear lane centre is not constrained")
	game.campaign.sector = "ignis"
	game.ground_branch.route.selected = false
	game.flight.distance = GroundRoute.FORK - 1
	game.flight.elapsed = game.flight.distance / FlightState.SPEED
	game.flight.offset = Vector2(5, 0)
	game.director.advance("ground", 0, game.flight.distance, game.flight.elapsed, game.targets)
	game._update_camera()
	game.cursor = game.get_viewport().get_visible_rect().size * Vector2(0.45, 0.5)
	Input.action_release("primary")
	game._physics_process(1.0 / 30)
	check(game.ground_branch.route.selected and game.flight.shots == 0, "Being right at the fork selects hazard without firing, even with the reticle left")
	var branch: GroundBranch = game.ground_branch
	check(branch.engages(branch.turrets[0], 1800) and not branch.engages(game.turrets[7], 1800), "Selected hazard weapons engage while the alternate central-route sector is inactive")
	var gun: GroundTurret = branch.turrets[0]
	check(gun.aim_point().is_equal_approx(gun.head.global_position), "The hazard route sight tracks the gun rather than the base of its mount")
	branch.route.selected = false
	check(not branch.engages(branch.turrets[0], 1800) and branch.engages(game.turrets[7], 1800), "The safe route stays free of hazard-turret fire")
	branch.route.selected = true
	game.pause_flight()
	var before: Transform3D = game.camera.global_transform
	var elapsed: float = game.flight.elapsed
	var age: float = branch.supplies[0].age
	game._physics_process(2.0)
	check(game.camera.global_transform == before and game.flight.elapsed == elapsed and branch.supplies[0].age == age, "Pause freezes branch travel, choice timing and supply animation")
	game.resume_flight()
	var nominal_hits: int = 0
	game.player_probe_shape.radius = game.flight.collision_radius
	for distance in range(int(GroundRoute.FORK), int(GroundRoute.REJOIN) + 1, 2):
		game.player_probe.transform = game.director.ground_course * GroundRoute.frame(distance)
		game.player_probe.motion = Vector3.ZERO
		if not game.get_world_3d().direct_space_state.intersect_shape(game.player_probe, 1).is_empty():
			nominal_hits += 1
	check(nominal_hits == 0, "The nominal hazard lane clears real tower/turret collision volumes")
	game.flight.shields = 20
	game.flight.recharge_delay = 2
	game.cursor = game.get_viewport().get_visible_rect().size * 0.5
	game.flight.offset = Vector2.ZERO
	for i in branch.supplies.size():
		game.flight.distance = 2020.0 + i * 220.0 - 6.0
		game.flight.elapsed = game.flight.distance / game.flight.speed
		game.director.advance("ground", 0, game.flight.distance, game.flight.elapsed, game.targets)
		game._update_camera()
		for tick in 12:
			game._physics_process(1.0 / 60)
		check(not branch.supplies[i].active, "Flying the trench collects the %s supply" % branch.supplies[i].kind)
	check(game.flight.shields == 45 and game.flight.ammo == 3 and game.campaign.flares == 1, "Fly-through supplies update all three live inventories")
	game.flight.distance = GroundRoute.REJOIN
	branch.advance(0.1, game.camera.global_position, game.camera.global_position, game.campaign, game.flight)
	branch.advance(0.1, game.camera.global_position, game.camera.global_position, game.campaign, game.flight)
	check(game.campaign.credits == 0 and game.campaign.earned == 0 and game.campaign.combo_kills == 0, "Route rejoin grants no cash or kills")
	game.flight.distance = 3780
	game.flight.elapsed = 90
	game.director.advance("ground", 0, 3780, 90, game.targets)
	game._update_camera()
	game._finish_phase()
	var saved := CampaignStore.new(path)
	check(saved.load_game() == OK and saved.state.phase == "ground_boss" and saved.state.credits == 0 and saved.state.ammo == 3 and saved.state.flares == 1, "The normal boss checkpoint persists the wallet and both separate ammunition inventories together")
	game.campaign = CampaignState.new()
	check(game.campaign.restore(entry).is_empty(), "The saved ground-entry state remains valid without a schema change")
	await game._load_phase()
	check(not game.ground_branch.route.selected and not game.ground_branch.route.completed and game.campaign.credits == 0 and game.flight.ammo == 1 and game.campaign.flares == 0, "Retrying a ground-entry snapshot rolls back route choice, rewards and supplies together")
	DirAccess.remove_absolute(path)
	game.sound.stop_all()
	game.queue_free()
	await process_frame

func check(condition: bool, description: String) -> void:
	if condition:
		print("PASS: ", description)
	else:
		push_error("FAIL: " + description)
		failures += 1

func verify_scenery_contacts(game: Node3D) -> void:
	var grove := Node3D.new()
	grove.position = Vector3(8000, 4000, -5000)
	game.add_child(grove)
	var poses: Array[Transform3D] = [Transform3D.IDENTITY]
	GroundArt.add_landmarks(grove, "cryo_rime_spruce", poses, true)
	GroundArt.add_landmarks(grove, "thalassa_kelp", poses, true, true)
	grove.add_child(FrontierArt._sea_surface(0, []))
	game._add_ground_cover(grove)
	await physics_frame
	await physics_frame
	var center := grove.global_position + Vector3.UP * 3.5
	var space := grove.get_world_3d().direct_space_state
	var query := PhysicsRayQueryParameters3D.create(center + Vector3.BACK * 5, center + Vector3.FORWARD * 5, FleetArt.PILOT_LAYER)
	check(not space.intersect_ray(query).is_empty(), "The pilot can hit the generated spruce trunk")
	query.from += Vector3.RIGHT * 2.6
	query.to += Vector3.RIGHT * 2.6
	check(space.intersect_ray(query).is_empty(), "Flexible needles and kelp fronds stay clear beside the trunk")
	var water := grove.position + Vector3(30, FrontierArt.SEA_LEVEL, -20)
	query = PhysicsRayQueryParameters3D.create(water + Vector3.UP * 3, water + Vector3.DOWN * 3, 1)
	check(not space.intersect_ray(query).is_empty(), "The sea retains cover for incoming fire")
	game.flight.advance(1, false)
	var hull: float = game.flight.hull
	game._check_obstacles(query.from, query.to)
	check(game.flight.hull == hull, "Crossing a rendered wave never counts as a solid collision")
	grove.free()

func verify_terrain(game: Node3D) -> void:
	var course: Transform3D = game.director.ground_course
	# Probe the roof above the canyon floor. This hits only if the streamed
	# instance and its shared collision mesh use the same placement.
	var station := VectorArt.ground_point(-28, 64) + Vector3(0, 0, -1.7)
	var query := PhysicsRayQueryParameters3D.create(course * (station + Vector3.UP * 6), course * (station + Vector3.UP * 2), 1)
	var roof: Dictionary = game.get_world_3d().direct_space_state.intersect_ray(query)
	check(not roof.is_empty(), "The instanced canyon substation blocks fire at its visible roof")
	for side in [-1, 1]:
		game.flight.aim = Vector2(side, 0)
		game.flight.advance(1, false)
		check(side * game.flight.offset.x > 50 and game.flight.offset.y == 0, "Full ground steering reaches the %s ridge" % ("left" if side < 0 else "right"))
	var ridge: Vector3 = VectorArt.ground_point(45, 160)
	var shields: float = game.flight.shields
	var hull: float = game.flight.hull
	var before: Vector2 = game.flight.offset
	game._check_obstacles(course * (ridge + Vector3.UP * 4), course * (ridge - Vector3.UP * 4))
	check(game.flight.hull < hull and game.flight.shields == shields and game.flight.offset != before, "Sweeping through the visible slope deflects the pilot and dents the hull through full shields")
	var dented: float = game.flight.hull
	for i in 60:
		game.flight.advance(1.0 / 60, false)
		game._check_obstacles(course * (ridge + Vector3.UP * 4), course * (ridge - Vector3.UP * 4))
	check(game.flight.hull == dented, "Continuous contact across a second of physics ticks only charges one impact")
	for lateral in [0, 45]:
		var a: Vector3 = FlightState.rail_point(120) + Vector3(lateral, 0, 0)
		var b: Vector3 = FlightState.rail_point(200) + Vector3(lateral, 0, 0)
		a.y = 14
		b.y = a.y
		var missile := EnemyMissile.new()
		game.add_child(missile)
		missile.position = course * a
		var pilot: Vector3 = course * b
		missile.direction = missile.position.direction_to(pilot)
		missile.age = EnemyMissile.HOMING_TIME
		var hits := [0]
		missile.hit_pilot.connect(func(): hits[0] += 1)
		missile.advance(1.1, pilot, pilot)
		check(not missile.active and hits[0] == (1 if lateral == 0 else 0), "An exposed pilot is hit" if lateral == 0 else "The intervening ridge stops a missile before it can hit the pilot")
		missile.free()
