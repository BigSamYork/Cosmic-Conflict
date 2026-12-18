extends SceneTree

var failures: int = 0
var capture_dir: String = ""

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	if DisplayServer.get_name() == "headless":
		push_error("Planet opacity requires a native renderer.")
		quit(1)
		return
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT
	root.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_KEEP
	root.content_scale_size = Vector2i(1920, 1080)
	root.unfocusable = true
	root.mouse_passthrough = true
	AudioServer.set_bus_mute(0, true)
	for argument in OS.get_cmdline_user_args():
		if argument.begins_with("--capture-dir="):
			capture_dir = argument.trim_prefix("--capture-dir=")
	await verify_opacity()
	await verify_solar_disc()
	await verify_arrival()
	await process_frame
	print("PLANET_ARRIVAL_RENDER_FAILURES=", failures)
	quit(failures)

func verify_opacity() -> void:
	var scene := Node3D.new()
	root.add_child(scene)
	var environment := WorldEnvironment.new()
	environment.environment = Environment.new()
	environment.environment.background_mode = Environment.BG_COLOR
	scene.add_child(environment)
	var camera := Camera3D.new()
	camera.fov = 50
	camera.position.z = 3.3
	scene.add_child(camera)
	camera.make_current()
	for destination in SectorCatalog.AVAILABLE:
		var planet: Node3D = LaunchApproach._planet_model(destination)
		check(planet.get_child_count() == 1, destination + " globe has no wire overlay")
		scene.add_child(planet)
		var surface := planet.get_child(0) as MeshInstance3D
		var material: ShaderMaterial = surface.material_override.duplicate()
		surface.material_override = material
		for reveal in [0.12, 1.0]:
			material.set_shader_parameter("reveal", reveal)
			environment.environment.background_color = Color("#b52020")
			var red: Image = await image("")
			environment.environment.background_color = Color("#2033b5")
			var blue: Image = await image("")
			var differences: int = changed_pixels(red, blue, Rect2i(800, 390, 320, 300))
			check(differences == 0, "%s planet blocks the background even during reveal %.2f (%d leaking pixels)" % [destination, reveal, differences])
		environment.environment.background_color = Color("#02040b")
		await image("planet-detail-" + destination + ".png")
		check(surface.mesh.surface_get_array_len(0) > 8000, "The %s globe has substantially finer geometric relief than the original globe" % destination)
		planet.queue_free()
		await process_frame
	scene.queue_free()
	await process_frame

func solar_core_width(frame: Image) -> int:
	var width := 0
	for x in range(836, 1084):
		var rgb := frame.get_pixel(x, 540)
		if rgb.r > 0.93 and rgb.g > 0.90 and rgb.b > 0.79:
			width += 1
	return width

func verify_solar_disc() -> void:
	var scene := Node3D.new()
	root.add_child(scene)
	var environment := WorldEnvironment.new()
	environment.environment = Environment.new()
	environment.environment.background_mode = Environment.BG_SKY
	var sky := Sky.new()
	var material := ShaderMaterial.new()
	material.shader = preload("res://shaders/sky.gdshader")
	material.set_shader_parameter("cloud_atlas", preload("res://assets/ground/sector_sky.png"))
	sky.sky_material = material
	environment.environment.sky = sky
	scene.add_child(environment)
	var camera := Camera3D.new()
	camera.fov = 24
	scene.add_child(camera)
	camera.look_at(Vector3(-0.44, 0.25, -1))
	camera.make_current()
	var wide := await image("ignis-solar-disc.png")
	material.set_shader_parameter("icy_mix", 1.0)
	var cool := await image("cryo-solar-disc.png")
	var size_ignis := solar_core_width(wide)
	var size_cryo := solar_core_width(cool)
	check(size_ignis >= 60 and size_ignis <= 84 and size_cryo >= 48 and size_cryo < size_ignis,
		"Solar cores at 24 degrees have distinct angular diameters on Ignis and Cryo (%d and %d px)" % [size_ignis, size_cryo])
	material.set_shader_parameter("icy_mix", 0.0)
	# Magnify the smaller solar disc to inspect its core and both dusty arcs
	# at the same pixel scale as the lunar detail checks.
	camera.fov = 5.4
	var plain: Image = await image("")
	material.set_shader_parameter("icy_mix", 1.0)
	var ice: Image = await image("")
	check(plain.get_pixel(960, 540).r > 0.75 and changed_pixels(plain, ice, Rect2i(885, 465, 150, 150)) == 0,
		"Sun has a bright solid interior independent of the sector sky behind it")
	material.set_shader_parameter("icy_mix", 0.0)
	material.set_shader_parameter("desert_mix", 1.0)
	var ringed: Image = await image("kharon-ringed-sun.png")
	check(changed_pixels(plain, ringed, Rect2i(975, 630, 45, 25)) > 300 and changed_pixels(plain, ringed, Rect2i(900, 435, 40, 25)) == 0,
		"Kharon's near ring crosses the disc while its far ring stays behind the sun")
	camera.fov = 24
	camera.look_at(Vector3(0.62, 0.3, -1))
	material.set_shader_parameter("desert_mix", 0.0)
	material.set_shader_parameter("ocean_mix", 1.0)
	for reveal in [0.15, 1.0]:
		material.set_shader_parameter("planet_visibility", reveal)
		material.set_shader_parameter("atmosphere_mix", 0.0)
		var clear: Image = await image("")
		material.set_shader_parameter("atmosphere_mix", 1.0)
		var overcast: Image = await image("")
		check(changed_pixels(clear, overcast, Rect2i(1400, 400, 90, 90)) > 1000 and changed_pixels(clear, overcast, Rect2i(835, 420, 250, 240)) == 0,
			"Moon blocks the changing sky at reveal %.2f" % reveal)
	material.set_shader_parameter("ocean_mix", 0.0)
	material.set_shader_parameter("icy_mix", 1.0)
	var daylight_ring := await image("")
	material.set_shader_parameter("planet_visibility", 0.0)
	var daylight_clear := await image("")
	check(changed_pixels(daylight_ring, daylight_clear, Rect2i(1260, 642, 80, 44)) > 1800,
		"The ice ring remains distinct above the bright cloud deck")
	# Check the same outer arc against orbital black. The flight sky is
	# substantially brighter than the ring’s old black-level threshold.
	material.set_shader_parameter("atmosphere_mix", 0.0)
	material.set_shader_parameter("planet_visibility", 1.0)
	var frost_ring: Image = await image("cryo-ringed-moon.png")
	material.set_shader_parameter("planet_visibility", 0.0)
	var hidden: Image = await image("")
	var lit_ice := frost_ring.get_pixel(604, 411).b
	var shaded_ice := frost_ring.get_pixel(1316, 669).b
	check(lit_ice > 0.45 and lit_ice > shaded_ice * 1.55 and shaded_ice > hidden.get_pixel(1316, 669).b + 0.12,
		"Cryo-Vex shadows the far arc of its ice rings")
	check(frost_ring.get_pixel(1300, 704).b > 0.35 and hidden.get_pixel(1300, 704).b < 0.25
		and hidden.get_pixel(604, 411).b < 0.25 and hidden.get_pixel(1316, 669).b < 0.25,
		"Cryo-Vex's ice ring extends beyond the lunar limb and hides with the moon")
	material.set_shader_parameter("icy_mix", 0.0)
	material.set_shader_parameter("city_mix", 1.0)
	material.set_shader_parameter("atmosphere_mix", 0.0)
	camera.look_at(Vector3(0.34, 0.12, -1))
	var empty_orbit: Image = await image("")
	material.set_shader_parameter("planet_visibility", 1.0)
	var gas_giant: Image = await image("vespera-orbital-rings.png")
	check(changed_pixels(empty_orbit, gas_giant, Rect2i(1270, 605, 80, 50)) > 600,
		"Vespera's orbital ring extends beyond the planet's illuminated limb")
	scene.queue_free()
	await process_frame

func verify_arrival() -> void:
	var packed: PackedScene = load("res://main.tscn")
	var game: Node3D = packed.instantiate()
	var path: String = "user://planet-arrival-native-%d.json" % OS.get_process_id()
	game.normal_save_path = path
	game.automation = "--native-fixture"
	root.add_child(game)
	await process_frame
	game.automation = "--native-fixture"
	game.set_process(false)
	game.set_physics_process(false)
	game.screenshot_directory = capture_dir
	for destination in SectorCatalog.AVAILABLE:
		await verify_sector_arrival(game, destination)
	game.campaign.phase = "docking"
	await game._load_phase()
	for _i in range(20 * 30):
		if game.mode == game.Mode.MARKET:
			break
		game._physics_process(1.0 / 30)
	check(game.hangar_observation and (-game.director.frame.basis.z).dot(game.station.global_basis.z) > 0.999,
		"Automatic docking leaves the ship aligned for departure while the hangar camera takes over")
	DirAccess.remove_absolute(path)
	game.sound.stop_all()
	game.queue_free()
	await process_frame

func verify_sector_arrival(game: Node3D, destination: String) -> void:
	game._new_campaign(destination)
	await process_frame
	await process_frame
	check((-game.camera.global_basis.z).dot(game.station.global_basis.z) > 0.999, "The native departure camera faces directly through the station exit")
	check(not game.launch_approach.planet.visible and game.sky_planet_visibility == 0, "Neither the destination globe nor sky planet is exposed at departure")
	await game._capture(destination + "-departure-facing-exit.png")
	reach(game, "warp_alignment", FlightDirector.ALIGN_DURATION * 0.7)
	check(not game.launch_approach.planet.visible and -game.camera.global_basis.z.y > 0.3, "The visible station-clearance climb occurs before any planet reveal")
	await game._capture(destination + "-departure-pullup.png")
	reach(game, "hyperspace", LaunchApproach.HYPERSPACE_DURATION * 0.5)
	check(not game.launch_approach.planet.visible and game.launch_approach.streaks.visible and not game.launch_approach.plasma.visible,
		"Hyperspace clears the atmospheric entry effects")
	var transit := await image(destination + "-departure-hyperspace.png")
	game.launch_approach.streaks.hide()
	var clear := await image("")
	check(changed_pixels(transit, clear, Rect2i(310, 340, 1300, 315)) > 300 and
		changed_pixels(transit, clear, Rect2i(928, 508, 64, 64)) < 25,
		destination + " transit has visible streaks outside the sight")
	game.launch_approach.streaks.show()
	if destination == "ignis":
		var previous := VectorArt.graphics_quality
		VectorArt.set_graphics_quality(2)
		var meteors := await image("high-hyperspace.png")
		game.launch_approach.streaks.hide()
		var background := await image("")
		var canopy := Rect2i(310, 340, 1300, 315)
		check(changed_pixels(meteors, background, canopy) > changed_pixels(transit, clear, canopy) * 1.5 and
			changed_pixels(meteors, background, Rect2i(928, 508, 64, 64)) < 25,
			"High adds broad meteor wakes without crossing the center sight")
		game.launch_approach.streaks.show()
		VectorArt.set_graphics_quality(previous)
	reach(game, "planet_descent", 0.5)
	await game._capture(destination + "-planet-reveal-start.png")
	reach(game, "planet_descent", 2.5)
	check(game.launch_approach.planet.visible and game.launch_approach.planet_material.get_shader_parameter("reveal") == 1, "The detailed globe fades to full appearance only after hyperspace")
	await game._capture(destination + "-planet-revealed.png")
	var approach: LaunchApproach = game.launch_approach
	var environment: Environment = game.get_world_3d().environment
	check(is_zero_approx(environment.fog_density) and is_zero_approx(approach.local_air),
		destination + " surface fog leaves the distant globe clear")
	check(approach.atmosphere.is_visible_in_tree(), destination + " has a visible atmosphere above the globe")
	var halo := await image("")
	approach.atmosphere.hide()
	var bare := await image("")
	approach.atmosphere.show()
	check(changed_pixels(halo, bare, Rect2i(240, 215, 1440, 530)) > 250,
		destination + " atmosphere scatters light in the native arrival frame")
	var alignment_checked: bool = false
	var plasma_checked := false
	for fraction in [0.25, 0.44, 0.56, 0.69, 0.70, 0.75, 0.81, 0.875, 0.97]:
		var moment: float = FlightDirector.DESCENT_DURATION * fraction
		if fraction == 0.97:
			await verify_surface_materials(game, destination)
		reach(game, "planet_descent", moment)
		var height: float = (game.director.ground_course.affine_inverse() * game.camera.global_position).y
		var reveal: float = game.launch_approach.terrain_reveal(game.camera.global_transform)
		print("ARRIVAL_GEOMETRY sector=%s seconds=%.2f height=%.2f terrain=%.3f curvature=%.3f" % [destination, game.sequence_time, height, reveal, game.launch_approach.curvature])
		await game._capture("%s-descent-%04d.png" % [destination, roundi(moment * 10)])
		if fraction == 0.70:
			check(approach.cloud.visible and float(approach.cloud_material.get_shader_parameter("density")) > 0.99,
				destination + " cloud core covers the change from orbital to local geometry")
		if not plasma_checked and approach.plasma.visible and float(approach.plasma_material.get_shader_parameter("heat")) > 0.4:
			var hot := await image("")
			approach.plasma.hide()
			var cool := await image("")
			approach.plasma.show()
			check(changed_pixels(hot, cool, Rect2i(100, 220, 640, 440)) > 350,
				destination + " reentry plasma illuminates the side of the canopy")
			check(changed_pixels(hot, cool, Rect2i(880, 440, 160, 90)) < 100,
				destination + " reentry keeps the pilot's sightline clear")
			plasma_checked = true
		if reveal > 0.7 and game.launch_approach.curvature > 0.99 and not alignment_checked:
			await verify_curved_silhouette(game, destination)
			alignment_checked = true
	check(alignment_checked, "The %s approach includes a visibly curved terrain reveal before leveling into the canyon" % destination)
	check(plasma_checked and not approach.plasma.visible and not approach.atmosphere.visible and not approach.cloud.visible,
		destination + " entry heating ends before the surface handoff")
	# The comparison spans render frames. Hold the installations' running lights
	# steady so only the globe's visibility changes between the two captures.
	var pulse: float = FleetArt.hull_material.get_shader_parameter("pulse_strength")
	FleetArt.set_pulse_strength(0.0)
	var before: Image = await image(destination + "-planet-ground-handoff.png")
	game.launch_approach.planet.hide()
	var after: Image = await image("")
	FleetArt.set_pulse_strength(pulse)
	var differences: int = changed_pixels(before, after, Rect2i(220, 320, 1480, 380))
	check(differences == 0, "%s prepared terrain already occludes the globe before removal (%d changed canopy pixels)" % [destination, differences])
	game.launch_approach.planet.show()
	var density := environment.fog_density
	var tint := environment.fog_light_color
	while game.mode != game.Mode.FLIGHT:
		game._physics_process(1.0 / 30)
	check(environment.fog_enabled and density > 0.0 and is_equal_approx(density, environment.fog_density)
		and tint.is_equal_approx(environment.fog_light_color), destination + " descent and flight meet without a fog jump")
	await game._capture(destination + "-planet-ground-active.png")

func verify_surface_materials(game: Node3D, destination: String) -> void:
	# Compare at one fixed camera pose and wave phase. A ship moving even
	# one step forward would conceal a snap in the finish or water shading.
	reach(game, "planet_descent", 10.42)
	var approach: LaunchApproach = game.launch_approach
	check(not approach.ground_sources.is_empty() and approach.curvature < 0.01,
		destination + " material comparison starts just before the automatic handoff")
	var pulse: float = FleetArt.hull_material.get_shader_parameter("pulse_strength")
	FleetArt.set_pulse_strength(0.0)
	for material: ShaderMaterial in approach.ground_shaders:
		material.set_shader_parameter("arrival_curvature", 0.0)
		if material.shader == FleetArt.hull_material.shader or material.shader == FleetArt.scenery.shader:
			material.set_shader_parameter("pulse_strength", 0.0)
	var landing := await image(destination + "-terrain-landing.png")
	approach.restore_ground()
	var active := await image(destination + "-terrain-active.png")
	FleetArt.set_pulse_strength(pulse)
	var changed := 0
	# Allow for isolated animated lights, vegetation and remote silhouette edges.
	for y in range(230, 680, 2):
		for x in range(220, 1700, 2):
			var delta := active.get_pixel(x, y) - landing.get_pixel(x, y)
			if maxf(absf(delta.r), maxf(absf(delta.g), absf(delta.b))) > 0.04:
				changed += 1
	check(changed < 1665, "%s terrain and structures match in over 99%% of samples (%d changes)" % [destination, changed])

func verify_curved_silhouette(game: Node3D, destination: String) -> void:
	# Measure geometry under constant illumination. Sortie lighting can be
	# midnight, when even solid terrain falls below the mask threshold.
	RenderingServer.global_shader_parameter_set("sector_ambient", Vector3.ONE)
	var environment: Environment
	var layers: Array[CanvasLayer] = []
	for child in game.get_children():
		if child is WorldEnvironment:
			environment = child.environment
		elif child is CanvasLayer and child.visible:
			layers.append(child)
			child.hide()
	var background: int = environment.background_mode
	var background_color: Color = environment.background_color
	var fog: bool = environment.fog_enabled
	var glow: bool = environment.glow_enabled
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color.BLACK
	environment.fog_enabled = false
	environment.glow_enabled = false
	var planet: Node3D = game.launch_approach.planet
	var transform: Transform3D = planet.transform
	var solid: MeshInstance3D = planet.get_child(0)
	var material: Material = solid.material_override
	var foundation: MeshInstance3D = game.ground_horizon.get_child(0)
	var foundation_mesh: Mesh = foundation.mesh
	var vertices: PackedVector3Array = foundation_mesh.get_meta("fragment_vertices")
	var indices: PackedInt32Array = foundation_mesh.get_meta("fragment_indices")
	var filtered := PackedInt32Array()
	for i in range(0, indices.size(), 3):
		if maxf(vertices[indices[i]].y, maxf(vertices[indices[i + 1]].y, vertices[indices[i + 2]].y)) <= 0:
			filtered.append_array(PackedInt32Array([indices[i], indices[i + 1], indices[i + 2]]))
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_INDEX] = filtered
	arrays[Mesh.ARRAY_COLOR] = foundation_mesh.get_meta("fragment_colors")
	var floor_mesh := ArrayMesh.new()
	floor_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	foundation.mesh = floor_mesh
	var visibility: Dictionary = {}
	for child in game.world.get_children() + game.ground_horizon.get_children():
		if child is Node3D and child != game.ground_horizon and child != foundation:
			visibility[child] = child.visible
			child.hide()
	var mask := ShaderMaterial.new()
	mask.shader = Shader.new()
	mask.shader.code = "shader_type spatial; render_mode unshaded, fog_disabled, cull_disabled; void fragment() { ALBEDO = vec3(1.0); }"
	solid.material_override = mask
	planet.scale *= 1.025
	game.world.hide()
	var envelope: Image = await image(destination + "-planet-envelope-mask.png")
	planet.hide()
	game.world.show()
	var terrain: Image = await image(destination + "-curved-foundation-mask.png")
	var coverage: Vector2i = terrain_coverage(terrain, envelope)
	check(coverage.x > 5000 and coverage.y == 0, "%s curved foundation follows the globe within 2.5 percent radial clearance (%d visible, %d detached pixels)" % [destination, coverage.x, coverage.y])
	for shader: ShaderMaterial in game.launch_approach.ground_shaders:
		shader.set_shader_parameter("arrival_curvature", 0.0)
	var flat: Image = await image(destination + "-flat-negative-control.png")
	var flat_coverage: Vector2i = terrain_coverage(flat, envelope)
	check(flat_coverage.y > 5000, "%s negative control detects the original off-planet flat sheet (%d detached pixels)" % [destination, flat_coverage.y])
	for shader: ShaderMaterial in game.launch_approach.ground_shaders:
		shader.set_shader_parameter("arrival_curvature", game.launch_approach.curvature)
	foundation.mesh = foundation_mesh
	for child: Node3D in visibility:
		child.visible = visibility[child]
	solid.material_override = material
	planet.transform = transform
	planet.show()
	environment.background_mode = background
	environment.background_color = background_color
	environment.fog_enabled = fog
	environment.glow_enabled = glow
	for layer in layers:
		layer.show()
	game._apply_sector_light()

func terrain_coverage(terrain: Image, envelope: Image) -> Vector2i:
	var result := Vector2i.ZERO
	for y in range(1080):
		for x in range(1920):
			var color: Color = terrain.get_pixel(x, y)
			if maxf(color.r, maxf(color.g, color.b)) > 0.04:
				result.x += 1
				if envelope.get_pixel(x, y).r < 0.5:
					result.y += 1
	return result

func reach(game: Node3D, sequence: String, time: float) -> void:
	for _i in range(1400):
		if game.sequence == sequence and game.sequence_time >= time:
			return
		game._physics_process(0.05)
	check(false, "Arrival fixture failed to reach " + sequence)

func image(filename: String) -> Image:
	await process_frame
	await process_frame
	await RenderingServer.frame_post_draw
	var result: Image = root.get_texture().get_image()
	check(result.get_size() == Vector2i(1920, 1080), "Planet validation renders at actual 1920x1080")
	if not filename.is_empty() and not capture_dir.is_empty():
		check(result.save_png(capture_dir.path_join(filename)) == OK, "Planet validation capture saved")
	return result

func changed_pixels(a: Image, b: Image, region: Rect2i) -> int:
	var changes: int = 0
	for y in range(region.position.y, region.end.y):
		for x in range(region.position.x, region.end.x):
			var first: Color = a.get_pixel(x, y)
			var second: Color = b.get_pixel(x, y)
			if absf(first.r - second.r) + absf(first.g - second.g) + absf(first.b - second.b) > 0.01:
				changes += 1
	return changes

func check(condition: bool, description: String) -> void:
	if condition:
		print("PASS: ", description)
	else:
		push_error("FAIL: " + description)
		failures += 1
