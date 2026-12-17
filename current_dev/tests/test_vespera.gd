extends SceneTree

var failures: int = 0

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	verify_migration()
	verify_branch_city()
	verify_viaduct()
	verify_streams()
	await verify_gates()
	await verify_flight()
	await process_frame
	print("VESPERA_TEST_FAILURES=", failures)
	quit(failures)

func verify_viaduct() -> void:
	var elevated := true
	var separated := true
	var supported := true
	var suspended := 0
	var crossings := 0
	for block in range(-1, 25):
		var tile := VesperaArt.terrain_chunk(block * 128.0, true)
		var mesh := (tile.get_child(0) as MeshInstance3D).mesh
		var faces := mesh.get_faces()
		var shoes := {}
		for i in range(0, faces.size(), 3):
			var low := Vector2(INF, INF)
			var high := Vector2(-INF, -INF)
			for j in 3:
				var v := faces[i + j]
				var dx := v.x - FlightState.rail_point(-v.z).x
				var p := Vector2(dx, v.y)
				low = low.min(p)
				high = high.max(p)
				if v.y < 25.0:
					var split := GroundRoute.frame(-v.z).affine_inverse() * v
					elevated = elevated and minf(absf(dx), absf(split.x)) > FlightState.WIDE_HALF_WIDTH
				if v.y <= -1.0:
					shoes[Vector2i(roundi(v.z / 64.0), signi(roundi(dx)))] = true
			# Sweep the banked cabins between supports, including along the
			# curved switch where a hanging rod might enter the opposite lane.
			var nearest := 0.0 if low.x * high.x < 0.0 else minf(absf(low.x), absf(high.x))
			var farthest := maxf(absf(low.x), absf(high.x))
			if nearest < 25.45 and farthest > 20.55:
				separated = separated and (high.y < 32.85 or low.y > 37.23)
			if nearest < 29.45 and farthest > 24.55:
				separated = separated and (high.y < 37.65 or low.y > 42.03)
		supported = supported and shoes.size() == 4
		suspended += int(mesh.get_aabb().end.y >= 49.0)
		crossings += int(mesh.get_aabb().end.y >= 54.0)
		tile.free()
	check(elevated, "The suspended tracks keep both steering lanes clear at every pier")
	check(supported and suspended == 26 and crossings > 0, "All gantries and street bridges bear on grounded piers")
	check(separated, "Deck edges and suspenders leave both traffic streams unobstructed")

func verify_streams() -> void:
	var traffic := CityTraffic.new()
	var replay := CityTraffic.new()
	root.add_child(traffic)
	root.add_child(replay)
	var body := FleetArt.mesh_for("traffic").get_aabb()
	var margin := INF
	var minimum := INF
	var maximum := 0.0
	var repeatable := true
	var inside := true
	for step: float in [0.0, 0.1, 3.6, 33.0, 91.2, 178.1]:
		var distance := (traffic.age + step) * FlightState.SPEED
		traffic.advance(step, distance)
		replay.advance(step * 0.5, distance)
		replay.advance(step * 0.5, distance)
		for i in CityTraffic.COUNT:
			var pose := traffic.poses[i]
			repeatable = repeatable and pose.is_equal_approx(replay.poses[i])
			for j in 8:
				var vertex := pose * body.get_endpoint(j)
				var side := absf(vertex.x - FlightState.rail_point(-vertex.z).x)
				margin = minf(margin, minf(30.0 - side, 52.0 - vertex.y))
				var upper := i % 2 == 1
				inside = inside and absf(side - (27.0 if upper else 23.0)) < 2.45
				inside = inside and vertex.y > (37.65 if upper else 32.85) and vertex.y < (42.03 if upper else 37.23)
			var next := traffic.poses[(i + 4) % CityTraffic.COUNT]
			var gap := fposmod(pose.origin.z - next.origin.z, CityTraffic.STREAM_LENGTH)
			minimum = minf(minimum, gap)
			maximum = maxf(maximum, gap)
	check(margin > 0.0, "All 80 banked cabs clear the city walls and bridges by %.2f metres" % margin)
	check(inside, "All 80 banked cabs fit the reserved moving clearance above both guideways")
	check(minimum > 86.0 and maximum - minimum > 61.0 and repeatable,
		"Traffic intervals vary by the same amount across repeated flights and frame rates")
	var saved_tier := VectorArt.graphics_quality
	var pose_snapshot := traffic.poses.duplicate()
	var submitted: Array[int] = []
	for tier in [0, 1, 2]:
		VectorArt.set_graphics_quality(tier)
		traffic.advance(0, traffic.age * FlightState.SPEED)
		submitted.append(traffic.meshes[0].visible_instance_count)
	VectorArt.set_graphics_quality(saved_tier)
	check(submitted[0] > 0 and submitted[0] < submitted[1] and submitted[1] < submitted[2] and
		submitted[2] == CityTraffic.COUNT and traffic.poses == pose_snapshot,
		"Tier changes trim the visible traffic loop without moving or dropping simulated cabs")
	traffic.free()
	replay.free()

func verify_migration() -> void:
	var old := CampaignState.new()
	old.sector = "cryo"
	old.phase = "orbit"
	old.credits = 450
	old.earned = 450
	old.cleared_sectors.assign(["ignis", "cryo"])
	old.stats["sorties"] = 2
	var legacy: Dictionary = old.to_dict()
	legacy["schema"] = 8
	legacy.erase("replays_unlocked")
	var path: String = "user://vespera-migration-%d.json" % OS.get_process_id()
	var text: String = JSON.stringify(legacy, "\t")
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(text)
	file.close()
	var store := CampaignStore.new(path)
	check(store.load_game() == OK and store.state.replays_unlocked and store.state.can_visit("ignis") and store.state.can_visit("cryo") and store.state.can_visit("vespera"), "Existing two-sector pilots retain replays while gaining Vespera access")
	check(store.state.phase == "orbit" and store.state.sector == "cryo" and store.state.credits == 450, "Schema-eight migration preserves the active checkpoint and wallet")
	check(store.save_game(store.state) == OK and store.migration_backup_path.contains(".v8-") and FileAccess.get_file_as_string(store.migration_backup_path) == text, "Schema-eight migration preserves an exact original-format backup")
	var reload := CampaignStore.new(path)
	reload.load_game()
	reload.state.eject()
	check(reload.state.replays_unlocked and reload.state.can_visit("cryo"), "Grandfathered replay access survives reload and ejection")
	var invalid: Dictionary = legacy.duplicate(true)
	invalid["sector"] = "vespera"
	check(not CampaignState.new().restore(invalid).is_empty(), "A legacy save cannot claim a sector that did not exist in its schema")
	invalid = CampaignState.new().to_dict()
	invalid["replays_unlocked"] = true
	check(not CampaignState.new().restore(invalid).is_empty(), "Replay entitlement without the required clears is rejected")
	DirAccess.remove_absolute(store.migration_backup_path)
	DirAccess.remove_absolute(path)

func verify_branch_city() -> void:
	var pavement_clear := true
	var towers_clear := true
	var outer_towers := 0
	var start := floorf(GroundRoute.FORK / VectorArt.CHUNK_LENGTH) * VectorArt.CHUNK_LENGTH
	while start < GroundRoute.REJOIN:
		var chunk := VesperaArt.terrain_chunk(start, true)
		var edge := {}
		for child in chunk.get_children():
			if child is MeshInstance3D and child.material_override == GroundArt.materials["vespera"]:
				for vertex: Vector3 in child.mesh.get_meta("fragment_vertices"):
					edge[-vertex.z] = maxf(edge.get(-vertex.z, -INF), vertex.x)
			elif child is MultiMeshInstance3D and not child.multimesh.has_meta("species"):
				for pose: Transform3D in child.multimesh.get_meta("placements"):
					if pose.origin.x - FlightState.rail_point(-pose.origin.z).x <= 160:
						continue
					outer_towers += 1
					var local := GroundRoute.frame(-pose.origin.z).affine_inverse() * pose
					var bounds: AABB = local * child.multimesh.mesh.get_aabb()
					towers_clear = towers_clear and bounds.position.x > FlightState.WIDE_HALF_WIDTH
		# Check both ends of every chunk, including the fork and rejoin curves.
		for row in 9:
			var travel := start + row * 16
			pavement_clear = pavement_clear and is_equal_approx(edge.get(travel, -INF), GroundRoute.point(travel).x + 160)
		chunk.free()
		start += VectorArt.CHUNK_LENGTH
	check(pavement_clear, "The outer street edge follows the hazard lane across every Vespera chunk seam")
	check(outer_towers > 0 and towers_clear, "The outer skyline leaves the full Vespera steering corridor clear")

func verify_gates() -> void:
	var course := Transform3D(Basis(Vector3.UP, 0.7), Vector3(1300, 900, -2400))
	for fps in [30, 45, 120]:
		var gate := CityLaserGate.new()
		root.add_child(gate)
		gate.global_transform = course
		check(gate.warnings[0].visible and gate.beams[1].visible, "Independent rows retain the four second phase offset")
		var seated := true
		var hits: int = 0
		for i in range(fps * 10):
			var z: float = 20 - float(i) / fps * 5
			for side in 2:
				var sign_x := -1.0 if side == 0 else 1.0
				var start := Vector3(gate.OUTER * sign_x, sin(gate.age * 1.5 + side) * 0.45, 0)
				var finish := Vector3(gate.SAFE_HALF_WIDTH * sign_x, start.y, 0)
				var head := gate.beams[side].transform
				seated = seated and head.origin.distance_to(start) < 0.001 and (head * Vector3.FORWARD).distance_to(finish) < 0.001
				seated = seated and head.is_equal_approx(gate.warnings[side].transform)
			hits += int(gate.advance(1.0 / fps, course * Vector3(0, 0, z), course * Vector3(0, 0, z - 5.0 / fps), 0.6))
		check(hits == 0, "The central lane stays clear through every laser-gate state at %d Hz on a transformed course" % fps)
		check(seated, "The pilot and active banks stay on the shifting apertures and clear the safe half-width")
		gate.age = 2.5
		gate.struck = false
		check(gate.advance(0.1, course * Vector3(-9, 0, 4), course * Vector3(-9, 0, -4), 0.6), "Swept side-lane crossings hit a real active beam at %d Hz" % fps)
		check(not gate.advance(0.1, course * Vector3(-9, 0, 4), course * Vector3(-9, 0, -4), 0.6), "A gate crossing cannot inflict repeated frame-based hits")
		gate.struck = false
		gate.emitters[0].jam()
		check(not gate.beams[0].visible and not gate.warnings[0].visible, "A jam immediately extinguishes both states of the affected bank")
		check(not gate.advance(0.1, course * Vector3(-9, 0, 4), course * Vector3(-9, 0, -4), 0.6), "EMP-jammed gate emitters do not deal damage")
		gate.emitters[0].receive_hit(4)
		gate.age = 2.5
		gate.emitters[0].jam_remaining = 0
		check(not gate.advance(0.1, course * Vector3(-9, 0, 4), course * Vector3(-9, 0, -4), 0.6) and not gate.beams[0].visible, "Destroying a post permanently disables its visible beams and damage")
		gate.queue_free()
	await process_frame

func verify_flight() -> void:
	var packed: PackedScene = load("res://main.tscn")
	var game: Node3D = packed.instantiate()
	root.add_child(game)
	await process_frame
	game.set_process(false)
	game.set_physics_process(false)
	game.automation = "--unit-fixture"
	var path: String = "user://vespera-flight-%d.json" % OS.get_process_id()
	game.normal_save_path = path
	game._new_campaign("vespera")
	await process_frame
	await process_frame
	check(game.launch_approach.sector == "vespera" and game.city_traffic != null and game.laser_gates.size() == 9 and game.heat_vents.is_empty() and game.frost_fields.is_empty(), "Vespera launch prepares its city traffic and side gates instead of reusing volcanic or frost hazards")
	for _i in range(50 * 30):
		if game.mode == game.Mode.FLIGHT:
			break
		game._physics_process(1.0 / 30)
	check(game.mode == game.Mode.FLIGHT and game.flight.elapsed == 0 and game.sky_city_mix == 1 and game.sky_icy_mix == 0, "Vespera arrival preserves the full combat timer and reaches its own sky")
	var traffic: CityTraffic = game.city_traffic
	var pose: Transform3D = traffic.poses[0]
	traffic.advance(0.1, 0)
	check(traffic.poses[0] != pose and traffic.poses[0].origin.y > 14 + FlightState.CORRIDOR.y + 3 and game.targets.all(func(target: RangeTarget) -> bool: return target.get_parent() != traffic), "City traffic moves well above the flight corridor and is not a combat target")
	var traffic_clear: bool = true
	for traffic_pose in traffic.poses:
		var travel: float = -traffic_pose.origin.z
		var side_distance: float = absf(traffic_pose.origin.x - FlightState.rail_point(travel).x)
		traffic_clear = traffic_clear and side_distance + 2 < 30 and traffic_pose.origin.y + 1.5 < 52
	check(traffic_clear, "Decorative traffic stays inside the building faces and below the overhead bridges")
	game.pause_flight()
	var gate_age: float = game.laser_gates[0].age
	var traffic_age: float = traffic.age
	game._physics_process(5)
	check(game.laser_gates[0].age == gate_age and traffic.age == traffic_age, "Pause freezes laser gates and decorative traffic")
	game.resume_flight()
	var post: GateEmitter = game.laser_gates[0].emitters[0]
	var credits: int = game.campaign.credits
	var kills: int = game.campaign.stats["enemies"]
	game.flight.shots += 1
	game.campaign.stats["shots"] += 1
	game._strike({"collider": post, "position": post.aim_point()}, 4)
	check(post.destroyed and game.campaign.credits == credits and game.campaign.stats["enemies"] == kills, "Disabling infrastructure does not create enemy kills, combo rewards or credits")
	game.campaign.phase = "orbit"
	await game._load_phase()
	for target in game.targets:
		target.collision_layer = 0
	game.targets.clear()
	var fighter := EnemyFighter.new()
	fighter.sector = "vespera"
	fighter.dogfight = true
	fighter.spawn_frame = game.camera.global_transform
	fighter.spawn_position = game.camera.to_global(Vector3(0, 0, -55))
	fighter.velocity = -game.camera.global_basis.z * 20
	game.world.add_child(fighter)
	fighter.global_position = fighter.spawn_position
	game.targets.append(fighter)
	fighter.cloak.age = 3
	fighter.advance(0, game.camera.global_position + Vector3.UP * 1000, Vector3.ZERO)
	await physics_frame
	await physics_frame
	check(not fighter.guided_lockable and game._swarm_targets().is_empty() and fighter.collision_layer != 0, "Cloaked fighters remain physical targets but cannot acquire guided locks")
	game.cursor = game.camera.unproject_position(fighter.aim_point())
	game.fire_armed = true
	Input.action_press("primary")
	game._physics_process(0.125)
	Input.action_release("primary")
	check(fighter.armor == 1 and not fighter.destroyed and game.flight.hits > 0, "A real manual primary shot damages a visibly cloaked fighter")
	game.campaign.emp_launcher = true
	game.campaign.selected_secondary = "emp"
	game.flight.ammo = 3
	game.fire_secondary()
	check(fighter.guided_lockable and fighter.cloak.revealed_remaining > 2 and fighter.stun_remaining > 0 and game._swarm_targets().has(fighter), "Actual EMP reveals and stuns a cloaked ship and immediately restores guided acquisition")
	var rocket := PlayerTorpedo.new()
	rocket.homing = true
	rocket.homing_target = fighter
	rocket.direction = -game.camera.global_basis.z
	rocket.position = game.camera.global_position
	game.add_child(rocket)
	fighter.global_position += game.camera.global_basis.x * 12
	fighter.guided_lockable = false
	var direction: Vector3 = rocket.direction
	rocket.advance(0.1, false)
	check(rocket.direction.is_equal_approx(direction), "An existing guided rocket stops steering toward a target while its cloak blocks the lock")
	fighter.stun()
	rocket.advance(0.1, false)
	check(not rocket.direction.is_equal_approx(direction), "A revealed target can be reacquired by an existing guided rocket")
	rocket.queue_free()
	fighter.cloak.revealed_remaining = 0
	fighter.cloak.age = 3
	fighter.cloak.refresh()
	fighter.receive_hit(fighter.armor)
	check(fighter.cloak.meshes[0].material_override == fighter.cloak.originals[0], "Destroying a cloaked fighter restores its original hull material before polygon breakup")
	game.campaign.phase = "orbit_boss"
	await game._load_phase()
	VectorArt.set_reduced_effects(false)
	game.boss.cloak.age = 3
	game.boss.cloak.refresh()
	game.boss._update_guidance()
	check(game.boss.thermal_emitter == null and game.boss.drone_bay == null and not game.boss.parts[0].guided_lockable, "Nyx has its own cloaking system rather than copied thermal or drone mechanics")
	var hp: int = game.boss.core.armor
	check(not game._strike({"collider": game.boss.core, "position": game.boss.core.aim_point()}, 3) and game.boss.core.armor == hp, "Cloaking never bypasses the mandatory generator/core protection")
	game.boss.stun()
	check(game.boss.parts[0].guided_lockable and not game.boss.cloak.active(), "EMP reveals every Nyx weak point for guided targeting")
	var cloak: StealthSignature = game.boss.cloak
	cloak.advance(StealthSignature.UNVEIL_TIME * 0.5)
	cloak.reveal()
	check(is_equal_approx(cloak.discharge, 0.5), "Sustained EMP cannot restart the cloak discharge")
	VectorArt.set_reduced_effects(true)
	cloak.refresh()
	check(cloak.discharge == 0 and not cloak.active(), "Reduced effects stops the discharge without re-cloaking Nyx")
	VectorArt.set_reduced_effects(game.settings["reduced_effects"])
	game.boss.cloak.revealed_remaining = 0
	game.boss.cloak.age = 3
	game.boss.cloak.refresh()
	game.boss.begin_destruction()
	check(game.boss.cloak.meshes[0].material_override == game.boss.cloak.originals[0], "Nyx destruction restores original-colored hull materials instead of fragmenting the cloak effect")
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
