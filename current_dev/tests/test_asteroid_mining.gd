extends SceneTree

var failures: int = 0

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	verify_crossings()
	for variant in range(AsteroidArt.VARIANTS):
		var model: Node3D = AsteroidArt.create(variant, Color.WHITE)
		var hull: MeshInstance3D = model.get_child(0)
		var vertices: PackedVector3Array = hull.mesh.get_meta("fragment_vertices")
		var bound: float = 0.0
		for vertex in vertices:
			bound = maxf(bound, vertex.length())
		check(bound < 1.25 and vertices.size() > 500, "Cratered variant %d stays inside its collision envelope" % variant)
		if variant in [0, 2, 6]:
			var skin: PackedInt32Array = hull.mesh.get_meta(&"fragment_indices").duplicate()
			var crest: PackedInt32Array = model.get_child(1).mesh.get_meta(&"fragment_indices")
			var entering := AsteroidArt.impact_mesh(variant)
			check(hull.mesh.get_meta(&"fragment_indices") == skin and entering.get_meta(&"fragment_indices") == skin + crest,
				"Entry variant %d joins the crest without changing the breakup mesh" % variant)
		check(watertight(model, vertices), "Variant %d has continuous ridges and no loose rim edges" % variant)
		var center: Vector3 = AsteroidArt.crater_center(0, variant)
		var tangent: Vector3 = center.cross(Vector3.UP).normalized()
		var edge: Vector3 = center * cos(AsteroidArt.crater_radius(0)) + tangent * sin(AsteroidArt.crater_radius(0))
		check(AsteroidArt.point(center, variant).length() < AsteroidArt.point(edge, variant).length(), "Variant %d has a recessed crater rather than a painted circle" % variant)
		model.free()
	var pickup := MineralPickup.new()
	pickup.position = Vector3(10, 0, 0)
	root.add_child(pickup)
	var original: Vector3 = pickup.position
	pickup.advance(0.1, Vector3.ZERO, Vector3.ZERO, false)
	check(pickup.position == original and pickup.active, "Without a tractor, distant mineral cores require manual collection")
	var collected: bool = false
	for _i in range(20):
		if pickup.advance(0.02, Vector3.ZERO, Vector3.ZERO, true):
			collected = true
			break
	check(collected and not pickup.active and not pickup.advance(0.1, Vector3.ZERO, Vector3.ZERO, true), "Tractor pulls in a core and allows only one collection")
	pickup.queue_free()
	var carrier := Node3D.new()
	carrier.rotation = Vector3(0.8, 0.4, 0.12)
	carrier.scale = Vector3(0.99, 0.95, 1.03)
	root.add_child(carrier)
	var pod := MineralPickup.new()
	pod.biological = true
	carrier.add_child(pod)
	var receiver := Vector3(7.0, -3.0, 5.0)
	var path := Vector3(6, 4, -9).normalized()
	pod.global_position = receiver + path * (MineralPickup.TRACTOR_RANGE + 0.02)
	pod.advance(0.0, receiver, receiver, true)
	check(not pod.tether.visible, "The tether stays off outside the capture envelope")
	pod.global_position = receiver + path * (MineralPickup.TRACTOR_RANGE - 0.001)
	pod.advance(0.0, receiver, receiver, true)
	check(pod.tether.visible and pod.tether.global_position.distance_to(pod.global_position) < 0.001 and
		pod.tether.to_global(Vector3.FORWARD).distance_to(receiver) < 0.001,
		"The full oblique tether lands on both the rotating pickup and the receiver")
	pod.advance(MineralPickup.LIFETIME, receiver, receiver, true)
	check(not pod.active and not pod.tether.visible, "The nutrient pod and capture beam expire together")
	carrier.queue_free()
	var swept := MineralPickup.new()
	root.add_child(swept)
	check(swept.advance(0.1, Vector3(-10, 0, 0), Vector3(10, 0, 0), false), "Fast flight through a core uses swept collection detection")
	swept.queue_free()
	var cover := StaticBody3D.new()
	cover.position = Vector3(5, 0, 0)
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(2, 8, 8)
	collision.shape = shape
	cover.add_child(collision)
	root.add_child(cover)
	var occluded := MineralPickup.new()
	occluded.position = Vector3(10, 0, 0)
	root.add_child(occluded)
	await physics_frame
	await physics_frame
	occluded.advance(0.1, Vector3.ZERO, Vector3.ZERO, true)
	check(occluded.position == Vector3(10, 0, 0) and not occluded.being_pulled and not occluded.tether.visible, "The tractor does not pull mineral cores through solid rocks")
	occluded.advance(MineralPickup.LIFETIME, Vector3.ZERO, Vector3.ZERO, false)
	check(not occluded.active, "Uncollected cores expire without a reward")
	occluded.queue_free()
	cover.queue_free()
	await process_frame
	var scene: PackedScene = load("res://main.tscn")
	var game: Node3D = scene.instantiate()
	root.add_child(game)
	await process_frame
	game.start_flight()
	var motion := InputEventMouseMotion.new()
	motion.position = Vector2.ZERO
	var scripted_cursor: Vector2 = game.cursor
	game.automation = "--belt-benchmark"
	game._unhandled_input(motion)
	var ignored_live_motion: bool = game.cursor == scripted_cursor
	game.automation = ""
	game._unhandled_input(motion)
	check(ignored_live_motion and game.cursor == Vector2.ZERO, "Scripted belt aim ignores desktop mouse motion without disabling interactive steering")
	game.pause_flight()
	game.set_physics_process(false)
	game.set_process(false)
	game.campaign = CampaignState.new()
	game.is_campaign = true
	game.flight.configure_campaign(game.campaign)
	game.mode = game.Mode.FLIGHT
	var plus := InputEventKey.new()
	plus.keycode = KEY_KP_ADD
	plus.pressed = true
	game._unhandled_input(plus)
	check(game.campaign.credits == 0 and not game.campaign.assisted, "A plus key during flight cannot mint trading credits")
	game.mode = game.Mode.DEBUG
	game._unhandled_input(plus)
	plus.echo = true
	game._unhandled_input(plus)
	check(game.campaign.credits == 1000 and game.campaign.assisted and game.campaign.earned == 0, "Test grant is once per keypress and never counts as earnings")
	game.mode = game.Mode.PAUSE
	game.campaign = CampaignState.new()
	game.camera.global_position = Vector3(0, 0, 8)
	game.targets.clear()
	var rocks: Array[Asteroid] = []
	for index in range(4):
		var rock := Asteroid.new()
		rock.radius = 2.0
		rock.volatile = index <= 1
		rock.mineral = index == 2
		rock.indestructible = index == 3
		game.add_child(rock)
		rock.global_position = Vector3(index * 4.0, 0, 0)
		rocks.append(rock)
		game.targets.append(rock)
	game._strike({"collider": rocks[0], "position": rocks[0].global_position}, 2)
	check(game.volatile_blasts.size() == 1 and game.campaign.stats["asteroids"] == 1, "Destroying a volatile rock starts one telegraphed blast")
	var chunk: Asteroid = game.rock_fragments[1]
	var before := chunk.appearance.basis.orthonormalized().get_rotation_quaternion()
	game._advance_rock_fragments(.016, game.camera.position, game.camera.position)
	var after := chunk.appearance.basis.orthonormalized().get_rotation_quaternion()
	check(absf(before.angle_to(after) - .016 * chunk.spin_rate) < .001, "Fresh shards tumble from their birth pose, not the age of the belt")
	var shield: float = game.flight.shields
	var clock: float = game.volatile_blasts[0].age
	game._physics_process(1.0)
	check(game.volatile_blasts[0].age == clock and game.flight.shields == shield, "Pause freezes the volatile fuse and pilot damage")
	game._advance_salvage(VolatileBlast.FUSE - 0.01, game.camera.position, game.camera.position)
	check(game.flight.shields == shield, "Volatile damage waits until the warning fuse ends")
	game._advance_salvage(0.02, game.camera.position, game.camera.position)
	check(game.flight.shields == shield - VolatileBlast.DAMAGE, "An approved close-range volatile blast damages the pilot")
	check(rocks[1].destroyed and rocks[2].destroyed and not rocks[3].destroyed, "Blast destroys nearby ordinary/volatile rocks but preserves iron cores")
	check(game.volatile_blasts.size() == 2 and game.mineral_pickups.size() == 1, "A chain schedules another blast and releases a mineral core")
	var credited: int = game.campaign.credits
	var hits: int = game.flight.hits
	game._advance_salvage(VolatileBlast.FUSE, game.camera.position, game.camera.position)
	check(game.campaign.credits == credited and game.flight.hits == hits and game.campaign.combo_kills == 0, "Chain reactions cannot duplicate rewards or inflate accuracy/combat streaks")
	var core: MineralPickup = game.mineral_pickups[0]
	var depleted: float = game.flight.shields
	game._advance_salvage(0.01, core.global_position, core.global_position)
	check(game.campaign.stats["minerals"] == 1 and game.campaign.credits == credited, "Mineral collection records salvage and leaves the wallet alone")
	check(game.flight.shields == depleted + MineralPickup.SHIELD_CHARGE, "A collected mineral immediately replenishes shields")
	game.flight.shields = game.flight.max_shields - 2
	game._spawn_mineral(game.camera.global_position, true)
	game._advance_salvage(0.01, game.camera.global_position, game.camera.global_position)
	check(game.flight.shields == game.flight.max_shields and game.hud.message.contains("+2 SHIELDS"), "Nutrient cargo caps the actual recharge at capacity")
	game._clear_stage()
	check(game.mineral_pickups.is_empty() and game.volatile_blasts.is_empty(), "Phase cleanup removes uncollected cores and outstanding blasts")
	game.queue_free()
	await process_frame
	print("ASTEROID_MINING_FAILURES=", failures)
	quit(failures)

func watertight(model: Node3D, vertices: PackedVector3Array) -> bool:
	# A crest may use its own material batch. Across both batches every
	# edge of the shared geometry still needs its opposite half.
	var edges := {}
	for surface: MeshInstance3D in model.get_children():
		if surface.mesh.get_meta(&"fragment_vertices") != vertices:
			return false
		var faces: PackedInt32Array = surface.mesh.get_meta(&"fragment_indices")
		for i in range(0, faces.size(), 3):
			for j in 3:
				var edge := Vector2i(faces[i + j], faces[i + (j + 1) % 3])
				if edges.has(edge):
					return false
				edges[edge] = true
	for edge: Vector2i in edges:
		if not edges.has(Vector2i(edge.y, edge.x)):
			return false
	return not edges.is_empty()

func verify_crossings() -> void:
	for sector in ["cryo", "ignis", "xylo"]:
		var world := MissionWorld.new()
		root.add_child(world)
		world.event_rng.seed = 71
		world.build("asteroids", Transform3D.IDENTITY, sector)
		world.crossing_clock = 0
		var broken: Array[Asteroid] = []
		world.rock_shattered.connect(func(rock: Asteroid) -> void: broken.append(rock))
		for i in range(28):
			world.advance(0.1, FlightDirector.asteroid_frame(i * 4.8))
		if sector == "xylo":
			check(world.crossing == null and broken.is_empty(), "Xylo's egg field is excluded")
		elif sector == "ignis":
			check(not broken.is_empty() and world.crossing != null, "A meteor shatters the first rock without stopping")
			if world.crossing != null:
				var iron := Asteroid.new()
				iron.routed = true
				iron.indestructible = true
				iron.course_position = world.crossing.global_position + world.crossing.drift * 0.2
				world.add_child(iron)
				world.targets.append(iron)
				world.advance(0.45, Transform3D.IDENTITY)
				check(iron.destroyed and broken.has(iron), "A subsequent iron core also breaks, even across a long frame")
		else:
			check(not broken.is_empty() and world.crossing != null, "The rogue breaks a rock and continues crossing")
		world.free()
	var orbit := MissionWorld.new()
	root.add_child(orbit)
	orbit.build("orbit")
	orbit.crossing_clock = 0
	orbit.advance(0.1, Transform3D.IDENTITY)
	var first_kind: bool = orbit.crossing.meteor
	orbit.advance(4.1, Transform3D.IDENTITY)
	check(orbit.crossing == null, "A dogfight crossing leaves the scene")
	orbit.crossing_clock = 0
	orbit.advance(0.1, Transform3D.IDENTITY)
	check(orbit.crossing.meteor != first_kind, "Both kinds of traffic occur during an orbital sortie")
	orbit.free()

func check(condition: bool, description: String) -> void:
	if condition:
		print("PASS: ", description)
	else:
		push_error("FAIL: " + description)
		failures += 1
