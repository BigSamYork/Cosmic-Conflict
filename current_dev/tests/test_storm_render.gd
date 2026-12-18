extends SceneTree

var failures := 0
var captures := ""

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	if DisplayServer.get_name() == "headless":
		quit(1)
		return
	root.size = Vector2i(1280, 720)
	root.unfocusable = true
	root.mouse_passthrough = true
	AudioServer.set_bus_mute(0, true)
	for argument in OS.get_cmdline_user_args():
		if argument.begins_with("--capture-dir="):
			captures = argument.trim_prefix("--capture-dir=")
	var game = load("res://main.tscn").instantiate()
	game.automation = "--native-fixture"
	root.add_child(game)
	await process_frame
	game.set_process(false)
	game.set_physics_process(false)
	game.settings["reduced_effects"] = false
	game.is_campaign = true
	game.campaign = CampaignState.new()
	game.campaign.sector = "thalassa"
	game.campaign.phase = "ground"
	await game._load_phase()
	var field: StormLightning = game.lightning_fields[0]
	# Hold the storm over the test rig for the leader and return-stroke measurements.
	field.storm_seed = 0
	field.age = StormLightning.CYCLE + 0.8
	field.advance(0.01, field.global_position, field.global_position)
	var destination := field.to_global(field.landing)
	var rig: OffshorePlatform
	for platform: OffshorePlatform in get_nodes_in_group(&"offshore_platforms"):
		if platform.global_position.distance_to(destination) < 4.0:
			rig = platform
	assert(rig != null)
	game.camera.global_position = destination + Vector3(35, 15, 110)
	game.camera.look_at(destination + Vector3.UP * 33)
	game._update_contacts()
	await physics_frame
	await physics_frame
	var bright := -1
	var leader := -1
	var returned := -1
	var fading := -1
	var sky: ShaderMaterial = game.get_world_3d().environment.sky.sky_material
	var shared_flash := false
	var source_aligned := false
	for i in range(79):
		game._advance_storm(1.0 / 30.0, game.camera.global_position)
		var glow: float = sky.get_shader_parameter("storm_glow")
		if not shared_flash and glow > 0.1 and is_equal_approx(glow, game.ocean_material.get_shader_parameter("storm_glow")):
			shared_flash = sky.get_shader_parameter("storm_direction") == game.ocean_material.get_shader_parameter("storm_direction")
			var cloud: Vector3 = game.ocean_material.get_shader_parameter("storm_cloud")
			var strike: Vector3 = game.ocean_material.get_shader_parameter("storm_contact")
			for active: StormLightning in game.lightning_fields:
				if active.paths.is_empty():
					continue
				var trunk := active.paths[0]
				if cloud.is_equal_approx(active.to_global(trunk[0])) and strike.is_equal_approx(active.to_global(trunk[-1])):
					source_aligned = true
		game._advance_debris(1.0 / 30.0)
		game._advance_explosions(1.0 / 30.0)
		game._advance_ocean(1.0 / 30.0)
		await process_frame
		await RenderingServer.frame_post_draw
		var frame := root.get_texture().get_image()
		# Isolate the upper, cloud-side channel from the impact and the ocean.
		var a: Vector2 = game.camera.unproject_position(field.to_global(field.paths[0][0]))
		var b: Vector2 = game.camera.unproject_position(field.to_global(field.paths[0][5]))
		var region := Rect2i(Rect2(a, Vector2.ZERO).expand(b).grow(14)).intersection(Rect2i(Vector2i.ZERO, frame.get_size()))
		if i in [15, 21, 26, 28]:
			var luminous := 0
			for y in range(region.position.y, region.end.y):
				for x in range(region.position.x, region.end.x):
					var color := frame.get_pixel(x, y)
					luminous += int(color.b > 0.57 and color.g > 0.43)
			match i:
				15: leader = luminous
				21: bright = luminous
				26: fading = luminous
				28: returned = luminous
		if not captures.is_empty():
			frame.save_png(captures.path_join("strike-%03d.png" % i))
	check(bright > leader + 15 and returned > fading + 10, "The native bolt brightens on the first and return strokes (%d, %d, %d, %d)" % [leader, bright, fading, returned])
	check(shared_flash and source_aligned, "Clouds and water reflect the same live channel and contact point")
	check(not rig.visible and rig.collision_layer == 0 and not game.explosions.is_empty(), "A normal storm cycle detonates its offshore structure in the rendered scene")
	check(game.sound.voices.any(func(voice: AudioStreamPlayer) -> bool: return voice.stream == preload("res://assets/sfx/thunder_crack.wav")), "A nearby lightning strike plays the supplied Thunder Crack recording")
	game.settings["reduced_effects"] = true
	game._apply_settings()
	field.age = StormLightning.CYCLE * 2 + StormLightning.WARNING - 0.02
	game._advance_storm(0.04, game.camera.global_position)
	check(field.channel.visible and field.ink.get_shader_parameter("quiet") and is_zero_approx(sky.get_shader_parameter("storm_glow")), "Reduced effects keeps the strike readable without cloud flashes")
	check(is_zero_approx(game.ocean_material.get_shader_parameter("storm_glow")), "Reduced effects removes reflected flashes too")
	await verify_tempest(game)
	game.sound.stop_all()
	game.free()
	await process_frame
	await verify_water()
	print("STORM_RENDER_FAILURES=", failures)
	quit(failures)

func water_frame(view: SubViewport) -> Image:
	await process_frame
	await RenderingServer.frame_post_draw
	return view.get_texture().get_image()

func changed_samples(left: Image, right: Image, threshold: float) -> int:
	var changed := 0
	for y in range(0, left.get_height(), 2):
		for x in range(0, left.get_width(), 2):
			var delta := left.get_pixel(x, y) - right.get_pixel(x, y)
			changed += int(absf(delta.r) + absf(delta.g) + absf(delta.b) > threshold)
	return changed

func verify_tempest(game: Node3D) -> void:
	game.campaign.phase = "ground_boss"
	await game._load_phase()
	game.hud.hide()
	game.get_node("CockpitArtworkLayer").hide()
	var boss: BossEncounter = game.boss
	boss.age = 32.0
	boss.ocean_age = boss.age
	boss.advance(0, game.camera.global_position, Vector3.ZERO)
	game.flight.distance += boss.age * FlightState.SPEED
	game._stream_ground(game.flight.distance)
	game._advance_ocean(boss.age)
	game.camera.global_position = boss.global_position + Vector3(0, 45, 99)
	game.camera.look_at(boss.global_position + Vector3.BACK * 34.0)
	for tier in [0, 2]:
		game._change_setting("graphics_quality", tier)
		var water: ShaderMaterial = game.ocean_material
		# Isolate the water itself from airborne spray and keep the wave clock fixed.
		boss.tempest_wake.hide()
		await process_frame
		await RenderingServer.frame_post_draw
		var driven := root.get_texture().get_image()
		water.set_shader_parameter("wake_drive", Vector2.ZERO)
		await process_frame
		await RenderingServer.frame_post_draw
		var calm := root.get_texture().get_image()
		var changes := changed_samples(driven, calm, 0.20)
		check(changes > 1500, "Tempest displaces and aerates water without relying on spray: tier %d, %d samples" % [tier, changes])

func verify_water() -> void:
	# A bare patch with one shallow offshore footprint isolates the water
	# from cockpit reflections, lightning meshes, moving clouds and wrecks.
	var view := SubViewport.new()
	view.size = Vector2i(544, 306)
	view.own_world_3d = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(view)
	var camera := Camera3D.new()
	camera.environment = Environment.new()
	camera.environment.background_mode = Environment.BG_COLOR
	camera.environment.background_color = Color("#2c4450")
	view.add_child(camera)
	camera.position = Vector3(19, 17, -13)
	var site := Vector3(9, FrontierArt.SEA_LEVEL, -42)
	camera.look_at(site)
	var quality := VectorArt.graphics_quality
	VectorArt.set_graphics_quality(0)
	var sea := FrontierArt._sea_surface(0, [Transform3D(Basis.IDENTITY, site)])
	view.add_child(sea)
	var water := sea.material_override as ShaderMaterial
	var start := await water_frame(view)
	water.set_shader_parameter(&"wave_time", 0.92)
	var moving := await water_frame(view)
	check(changed_samples(start, moving, 0.035) > 1200, "Low retains moving waves and ripples")
	var dark := Image.create_empty(4, 4, false, Image.FORMAT_RGB8)
	dark.fill(Color.BLACK)
	water.set_shader_parameter(&"shelf_color", ImageTexture.create_from_image(dark))
	var deep := await water_frame(view)
	var shoals := changed_samples(moving, deep, 0.018)
	check(shoals > 200 and shoals < 20000, "Submerged mineral patches appear only around the offshore footprint (%d samples)" % shoals)
	water.set_shader_parameter(&"shelf_color", preload("res://assets/ground/thalassa_surface.png"))
	water.set_shader_parameter(&"storm_contact", site)
	water.set_shader_parameter(&"storm_cloud", site + Vector3(3, 105, -6))
	water.set_shader_parameter(&"storm_direction", camera.position.direction_to(site + Vector3(3, 105, -6)))
	water.set_shader_parameter(&"storm_glow", 1.0)
	var reflected := await water_frame(view)
	var lit := changed_samples(moving, reflected, 0.18)
	check(lit > 150 and lit < 22000, "A local discharge lights only part of the wave field (%d samples)" % lit)
	var arrival := ShaderMaterial.new()
	arrival.shader = FrontierArt.WATER_ARRIVAL
	arrival.set_shader_parameter(&"effect_opacity", 1.0)
	arrival.set_shader_parameter(&"arrival_curvature", 0.0)
	arrival.set_shader_parameter(&"wave_time", 0.92)
	sea.material_override = arrival
	var handoff := await water_frame(view)
	var differences := changed_samples(moving, handoff, 0.025)
	check(differences < 160, "Curved arrival and active water meet without a color jump (%d samples)" % differences)
	VectorArt.set_graphics_quality(quality)
	view.free()

func check(ok: bool, message: String) -> void:
	if ok:
		print("PASS: ", message)
	else:
		failures += 1
		push_error(message)
