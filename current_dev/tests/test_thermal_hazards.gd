extends SceneTree

var failures: int = 0

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	_check_planetary_ejecta()
	_check_relay_footings()
	_check_vent_grounding()
	var reference_exposure: float = -1.0
	for fps in [30, 45, 60]:
		var vent := HeatVent.new()
		root.add_child(vent)
		var exposure: float = 0.0
		for _i in range(fps):
			exposure += vent.advance(1.0 / fps, Vector3(0, 10, 0), Vector3(0, 10, 0))
		check(exposure == 0 and not vent.plume.visible, "Ground vent warns without applying heat at %d FPS" % fps)
		for _i in range(fps * 3):
			exposure += vent.advance(1.0 / fps, Vector3(0, 10, 0), Vector3(0, 10, 0))
		if reference_exposure < 0:
			reference_exposure = exposure
		check(absf(exposure - HeatVent.ERUPTION * HeatVent.HEAT_PER_SECOND) < 1 and absf(exposure - reference_exposure) < 1, "Vent heat follows active exposure rather than update count at %d FPS" % fps)
		vent.age = 2.0
		check(vent.advance(0.1, Vector3(6, 10, 0), Vector3(6, 10, 0)) == 0 and vent.advance(0.1, Vector3(0, 21, 0), Vector3(0, 21, 0)) == 0, "Flying around or above the plume avoids external heat")
		vent.age = 2.0
		var swept: float = vent.advance(0.5, Vector3(0, 10, 10), Vector3(0, 10, -10))
		check(swept > 15 and swept < 30, "Fast plume crossings integrate only the time inside the hazard")
		vent.queue_free()
	var volcano := HeatVent.new()
	root.add_child(volcano)
	volcano.age = 0.2
	volcano.advance(0, Vector3.ZERO, Vector3.ZERO)
	var channels: MeshInstance3D = volcano.volcano.get_child(1)
	check(channels.mesh.get_aabb().size.x > 16 and volcano.volcano.lava_light.omni_range >= 8 and volcano.volcano.lava_light.light_energy > 0 and volcano.volcano.lava_light.light_energy < 1.2, "The lava extends past the cone toe and casts a restrained local light")
	var early_flow: float = volcano.volcano.lava_material.get_shader_parameter("flow_amount")
	volcano.age = 3.0
	volcano.advance(0, Vector3.ZERO, Vector3.ZERO)
	check(volcano.volcano.lava_material.get_shader_parameter("flow_amount") > early_flow and volcano.plume.visible, "Lava advances down the slopes as the active eruption develops")
	volcano.age = 5.99
	volcano.advance(0, Vector3.ZERO, Vector3.ZERO)
	check(not volcano.plume.visible and volcano.volcano.lava_material.get_shader_parameter("activity") < 0.01, "The hot jet ends on schedule and lava cools before the next cycle")
	await physics_frame
	await physics_frame
	var cone_ray := PhysicsRayQueryParameters3D.create(Vector3(0, 2, 8), Vector3(0, 2, -8), 1)
	var contact: Dictionary = volcano.get_world_3d().direct_space_state.intersect_ray(cone_ray)
	check(contact.get("collider") == volcano.cone_body, "The visible volcanic cone is real solid cover, even between eruptions")
	volcano.queue_free()
	var flight := FlightState.new()
	flight.training = false
	flight.heat = 95
	check(flight.add_external_heat(10) and flight.heat == 100 and flight.overheat_remaining == 2.0, "External heat triggers the normal exact two-second weapon lock")
	flight.advance_primary(1.0, false)
	check(not flight.add_external_heat(100) and flight.overheat_remaining == 1.0, "A continuing heat hazard cannot reset an active vent lock forever")
	flight.advance_primary(1.0, false)
	check(flight.advance_primary(0.001, true) == 1, "Primary firing resumes when environmental overheat clears")
	flight.zero_heat = true
	flight.heat = 0
	check(not flight.add_external_heat(50) and flight.heat == 0, "Zero-heat testing also bypasses environmental heat")
	flight.training = true
	flight.zero_heat = false
	check(not flight.add_external_heat(50) and flight.heat == 0, "Training retains unlimited heat-free practice")
	for fps in [30, 45, 60]:
		var emitter := ThermalEmitter.new()
		root.add_child(emitter)
		var sweep := ThermalSweep.new()
		sweep.emitter = emitter
		sweep.aim = Basis.IDENTITY
		root.add_child(sweep)
		var hits: int = 0
		for _i in range(fps):
			if sweep.advance(1.0 / fps, Vector3(0, 0, -100), Vector3(0, 0, -100), 0.6):
				hits += 1
		check(hits == 0 and not sweep.beam.visible, "Thermal projector warns before damaging the pilot at %d FPS" % fps)
		for _i in range(fps * 4):
			if sweep.advance(1.0 / fps, Vector3(0, 0, -100), Vector3(0, 0, -100), 0.6):
				hits += 1
		check(hits == 1 and sweep.complete(), "A full thermal sweep hits at most once and expires at %d FPS" % fps)
		sweep.queue_free()
		var dodged := ThermalSweep.new()
		dodged.emitter = emitter
		dodged.aim = Basis.IDENTITY
		root.add_child(dodged)
		check(not dodged.advance(5.0, Vector3(0, 4, -100), Vector3(0, 4, -100), 0.6), "A vertical dodge clears the complete sweeping beam")
		dodged.queue_free()
		var interrupted := ThermalSweep.new()
		interrupted.emitter = emitter
		interrupted.aim = Basis.IDENTITY
		root.add_child(interrupted)
		emitter.receive_hit(emitter.armor)
		check(not interrupted.advance(5.0, Vector3(0, 0, -100), Vector3(0, 0, -100), 0.6) and interrupted.complete() and not interrupted.visible, "Destroying the projector immediately cancels its thermal sweep")
		interrupted.queue_free()
		emitter.queue_free()
	var boss := BossEncounter.new()
	boss.orbital = true
	root.add_child(boss)
	var launches: Array[int] = [0]
	boss.sweep_requested.connect(func(_emitter: ThermalEmitter) -> void: launches[0] += 1)
	boss.advance(4.1, Vector3(0, 0, 120), Vector3.ZERO)
	check(launches[0] == 1 and not boss.core.unlocked, "Orbital boss uses its projector independently of shield-generator progression")
	boss.thermal_emitter.receive_hit(boss.thermal_emitter.armor)
	boss.advance(12.0, Vector3(0, 0, 120), Vector3.ZERO)
	check(launches[0] == 1 and not boss.defeated() and boss.core.unlocked, "Disabling the thermal weapon stops future sweeps and exposes the reactor")
	boss.queue_free()
	await process_frame
	var scene: PackedScene = load("res://main.tscn")
	var game: Node3D = scene.instantiate()
	root.add_child(game)
	await process_frame
	game.start_flight()
	game.pause_flight()
	game.set_process(false)
	game.set_physics_process(false)
	game.is_campaign = true
	game.campaign = CampaignState.new()
	game.hud.campaign = game.campaign
	game.flight.configure_campaign(game.campaign)
	var emitter := ThermalEmitter.new()
	game.add_child(emitter)
	game.camera.global_position = Vector3(0, 0, -100)
	game.mode = game.Mode.FLIGHT
	game._start_thermal_sweep(emitter)
	game.pause_flight()
	game._physics_process(3.0)
	check(game.thermal_sweeps[0].age == 0 and game.flight.shields == 100, "Pause freezes beam warnings and thermal damage")
	game.thermal_sweeps[0].aim = Basis.IDENTITY
	game._advance_thermal_hazards(4.7, game.camera.global_position, game.camera.global_position)
	check(game.flight.shields == 100 - ThermalSweep.DAMAGE and game.flight.heat == ThermalSweep.HEAT, "An actual thermal collision applies shield damage and weapon heat")
	game._clear_stage()
	check(game.thermal_sweeps.is_empty() and game.heat_vents.is_empty(), "Phase cleanup removes all thermal hazards")
	game.sound.stop_all()
	game.queue_free()
	await process_frame
	print("THERMAL_HAZARDS_FAILURES=", failures)
	quit(failures)

func _check_planetary_ejecta() -> void:
	var course := Node3D.new()
	course.transform = Transform3D(Basis.from_euler(Vector3(0.18,0.4,-0.1)),Vector3(54,30,160))
	root.add_child(course)
	for sector in ["ignis", "kharon"]:
		var event := preload("res://scripts/igneous_hazard.gd").new()
		event.sector = sector
		event.position = Vector3(0,8,-145)
		event.source_world = course.to_global(Vector3(14,5,-90)) if sector == "ignis" else Vector3.INF
		course.add_child(event)
		event.advance_event(0.0,false)
		if sector == "ignis":
			check(event.stone.global_position.distance_to(event.source_world) < 0.001, "Volcanic bomb launches from the transformed cone")
		var follows_course := true
		for age: float in [0.18, 0.91, 1.54, 2.46]:
			event.advance_event(age, false)
			var t := age / event.CONTACT
			var path := event._trajectory(t + 0.002) - event._trajectory(t - 0.002)
			var direction := (event.global_basis * path).normalized()
			var heating: Vector3 = event.stones_ink.get_shader_parameter("velocity")
			follows_course = follows_course and heating.dot(direction) > 0.999
			follows_course = follows_course and event.wake.global_basis.z.normalized().dot(direction) > 0.999
		check(follows_course, "%s windward heating and trailing wake follow the transformed trajectory" % sector)
		check(event.stone.mesh is ArrayMesh and event.chips.multimesh.mesh is ArrayMesh, "%s has a fractured core and chipped fragments" % sector)
		event.advance_event(2.49,false)
		check(event.stone.visible and event.stone.position.length() < 2.0 and not event.scar.visible, "%s incoming body converges on the advertised contact" % sector)
		event.advance_event(2.5,true)
		check(not event.stone.visible and event.scar.visible and event.chips.visible and event.light.visible, "%s contact lands on the same tick with reduced effects" % sector)
		check(event.ground_y < -6.0 and event.scar.mesh.get_aabb().end.y < -4, "%s aerial hit projects the impact scar down to the transformed terrain" % sector)
		check(event.dust.multimesh.visible_instance_count == 21 and event.chips.multimesh.visible_instance_count == 12,
			"%s preserves the reduced-density impact budget" % sector)
		var vertices: PackedVector3Array = event.scar.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		var rim: PackedVector2Array = event.scar.mesh.surface_get_arrays(0)[Mesh.ARRAY_TEX_UV]
		var worst_gap := 0.0
		for i in vertices.size():
			var world := event.transform * vertices[i]
			var soil := GroundArt.surface_height(world, GroundArt.surface_plane(world, sector, true))
			worst_gap = maxf(worst_gap, absf(world.y - soil - rim[i].y - 0.066))
		check(worst_gap < 0.004, "%s crater elevation tracks the terrain across the full displaced rim" % sector)
		event.advance_event(5.5,true)
		check(not event.dust.visible and not event.light.visible and not event.chips.visible, "%s impact dissipates before retirement" % sector)
		event.free()
	var driver := preload("res://scripts/igneous_hazard.gd").new()
	driver.walker_encounter = true
	driver.position = Vector3(0,-1,-120)
	course.add_child(driver)
	driver.advance_event(1.3,false)
	var foot_heights := Array(driver.walker.foot_lifts)
	check(foot_heights.max() > 0.2 and foot_heights.min() < 0.01, "Kharon walker lifts a diagonal pair while the other feet plant")
	driver.advance_event(2.0,false)
	var wound_tip: Vector3 = driver.walker.ram_tip
	driver.advance_event(2.5,true)
	var contact_tip: Vector3 = driver.walker.ram_tip
	check(wound_tip.y - contact_tip.y > 4.5 and driver.walker.to_global(contact_tip).distance_to(driver.global_position) < 0.01, "The raised pile driver actually strikes the fixed contact point on the warning boundary")
	check(driver.scar.visible and not driver.stone.visible and not driver.wake.visible, "The desert walker strikes through the sand without meteor geometry")
	driver.advance_event(5.3,true)
	check(driver.walker.chassis.position.x > 16 and driver.walker.ram_tip.y > 2, "The rig retracts its hammer and strides away after impact")
	driver.free()
	course.free()

func _check_relay_footings() -> void:
	var quality := VectorArt.graphics_quality
	var rail := GroundRoute.frame(preload("res://scripts/rescue_run.gd").ENTRY)
	for tier in [0, 1, 2]:
		VectorArt.set_graphics_quality(tier)
		var driver := preload("res://scripts/igneous_hazard.gd").new()
		driver.walker_encounter = true
		var at := rail * Vector3(9, 0, 0)
		at.y = GroundArt.surface_height(at, GroundArt.surface_plane(at, "kharon", true))
		driver.position = at
		root.add_child(driver)
		var rig = driver.walker
		var seated := true
		var connected := true
		var planted := 0
		for frame in 56:
			rig.advance(frame * 0.1)
			for i in 4:
				var upper: Transform3D = rig.upper[i].transform
				var lower: Transform3D = rig.lower[i].transform
				var shoe: Node3D = rig.shoes[i]
				var ankle := shoe.transform * Vector3(0, 0.95, 0)
				connected = connected and (upper * Vector3(0, 0, -5)).distance_to(lower.origin) < 0.001
				connected = connected and (lower * Vector3(0, 0, -5)).distance_to(ankle) < 0.001
				connected = connected and upper.basis.x.dot(lower.basis.x) > 0.999
				if rig.foot_lifts[i] < 0.001:
					var p := shoe.global_position
					var sand := GroundArt.surface_height(p, GroundArt.surface_plane(p, "kharon", true))
					seated = seated and p.y <= sand and p.y > sand - 0.08
					planted += 1
		check(seated and planted >= 112, "Relay walker plants both supporting feet on the branch at tier %d" % tier)
		check(connected, "Relay walker hinges stay aligned through every phase at tier %d" % tier)
		driver.free()
	VectorArt.set_graphics_quality(quality)

func check(condition: bool, description: String) -> void:
	if condition:
		print("PASS: ", description)
	else:
		push_error("FAIL: " + description)
		failures += 1


func _check_vent_grounding() -> void:
	var warning_seated := true
	var apron_seated := true
	var lip_relief := INF
	for i in 8:
		var vent := HeatVent.new()
		var travel := 450.0 + i * 410 + (50 if i == 4 else 0)
		vent.phase = i * 1.1
		vent.terrain_mounted = true
		vent.position = VectorArt.ground_point(-16.0 if i % 2 == 0 else 16.0, travel)
		root.add_child(vent)
		var seam: PackedVector3Array = vent.warning_ring.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		for point in seam:
			var world := vent.transform * point
			var ground := GroundArt.surface_height(world, GroundArt.surface_plane(world, "ignis", true))
			var lift := world.y - ground
			warning_seated = warning_seated and lift > 0.037 and lift < 0.052
		for point in vent.volcano.rings[0]:
			var world := vent.transform * point
			var ground := GroundArt.surface_height(world, GroundArt.surface_plane(world, "ignis", true))
			apron_seated = apron_seated and absf(ground - world.y - 0.094) < 0.005
		var low := INF
		var high := -INF
		for point in vent.volcano.rings[VolcanoEruption.LIP]:
			low = minf(low, point.y)
			high = maxf(high, point.y)
		lip_relief = minf(lip_relief, high - low)
		vent.free()
	check(warning_seated and apron_seated, "All eight vent warnings and buried apron edges conform to the canyon grade")
	check(lip_relief > 0.38, "Volcanic outlets cut distinct low points into every crater lip")
