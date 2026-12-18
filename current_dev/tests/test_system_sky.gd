extends SceneTree

const SkyMap := preload("res://scripts/system_sky.gd")
const Atlas := preload("res://scripts/star_atlas.gd")
const BINARY := Atlas.HOME - Atlas.PLANE
var failures := 0
var capture := ""

func _initialize() -> void:
	call_deferred("run")

func check(ok: bool, reason: String) -> void:
	if not ok:
		push_error(reason)
		failures += 1

func run() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-dir="):
			capture = arg.trim_prefix("--capture-dir=")
	var material := ShaderMaterial.new()
	material.shader = SkyMap.FIELD
	material.set_shader_parameter("cloud_atlas", preload("res://assets/ground/sector_sky.png"))
	_test_chart()
	if DisplayServer.get_name() != "headless":
		await _render(material)
	SkyMap.apply(material, BINARY)
	check(material.get_shader_parameter("charted") == true and material.get_shader_parameter("chart_sun").w > 0, "Binary light enabled")
	SkyMap.apply(material, Atlas.HOME)
	check(material.get_shader_parameter("chart_sun").w == 0, "Single sun after a jump")
	SkyMap.apply(material, -1)
	check(material.get_shader_parameter("charted") == false, "Training and title restore the original sky")
	print("SYSTEM_SKY_FAILURES=", failures)
	quit(mini(1, failures))

func _test_chart() -> void:
	var home := SkyMap.profile(Atlas.HOME)
	var known := Atlas.HOME - 1
	var companion := SkyMap.profile(BINARY)
	check(home.chart_frame != companion.chart_frame and home.chart_offset != companion.chart_offset, "A different flight lane and dust region")
	check(home.chart_sun.w == 0 and companion.chart_sun.w > 0, "Host multiplicity follows the atlas")
	check(home == SkyMap.profile(Atlas.HOME), "Return jump reconstructs the same sky")
	var direction := Atlas.position_of(Atlas.HOME).direction_to(Atlas.position_of(known))
	var found := false
	for point: Vector4 in home.chart_points:
		if Vector3(point.x, point.y, point.z).is_equal_approx(direction):
			found = true
	check(found, "Caph is visible in the correct direction from Astra")
	for id in range(0, Atlas.COUNT, 53):
		var sky := SkyMap.profile(id)
		var frame: Basis = sky.chart_frame
		check(is_equal_approx(frame.determinant(), 1.0), "Flight orientation preserves angular distances")
		check((sky.chart_sun.w > 0) == Atlas.binary(id), "Consistent binary data")
		check(sky.chart_points.size() == SkyMap.NEIGHBORS and sky.chart_colors.size() == SkyMap.NEIGHBORS, "Constant-size neighborhood")
		for star: Vector4 in sky.chart_points:
			var direction_local := frame.transposed() * Vector3(star.x, star.y, star.z)
			check(star.w == 0 or direction_local.is_normalized(), "Unit direction on the sky sphere")

func _render(material: ShaderMaterial) -> void:
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT
	root.content_scale_size = Vector2i(1280, 720)
	root.unfocusable = true
	root.mouse_passthrough = true
	var scene := Node3D.new()
	root.add_child(scene)
	var sky := WorldEnvironment.new()
	sky.environment = Environment.new()
	sky.environment.background_mode = Environment.BG_SKY
	sky.environment.sky = Sky.new()
	sky.environment.sky.sky_material = material
	scene.add_child(sky)
	var camera := Camera3D.new()
	camera.fov = 68
	scene.add_child(camera)
	camera.make_current()
	material.set_shader_parameter("planet_visibility", 0.0)
	var original := await _frame("original")
	SkyMap.apply(material, Atlas.HOME)
	var astra := await _frame("astra")
	var orientation: Basis = material.get_shader_parameter("chart_frame")
	var caph := Atlas.position_of(Atlas.HOME).direction_to(Atlas.position_of(Atlas.HOME - 1))
	camera.look_at(orientation.transposed() * caph)
	var local_star := await _frame("")
	var empty := PackedVector4Array()
	empty.resize(SkyMap.NEIGHBORS)
	material.set_shader_parameter("chart_points", empty)
	var distant := await _frame("")
	var increase := local_star.get_pixel(640, 360) - distant.get_pixel(640, 360)
	check(increase.r + increase.g + increase.b > 0.6, "Caph renders on the predicted chart bearing")
	camera.rotation = Vector3.ZERO
	for id in [Atlas.HOME-1, Atlas.HOME+1, Atlas.HOME-Atlas.WIDTH, BINARY, 3987]:
		SkyMap.apply(material, id)
		var view := await _frame(Atlas.name_for(id))
		var changed := 0
		for y in range(0, 720, 6):
			for x in range(0, 1280, 6):
				var d := view.get_pixel(x,y) - astra.get_pixel(x,y)
				if absf(d.r) + absf(d.g) + absf(d.b) > 0.04:
					changed += 1
		check(changed > 2500, "%s visibly changes the sky (%d samples)" % [Atlas.name_for(id),changed])
	SkyMap.apply(material, BINARY)
	var offset: float = material.get_shader_parameter("chart_sun").w
	camera.look_at(Vector3(-0.44 + offset, 0.25 + offset * 0.31, -1.0))
	var binary := await _frame("companion")
	check(binary.get_pixel(640,360).b > 0.87, "The blue secondary star renders at the expected bearing")
	camera.rotation = Vector3.ZERO
	SkyMap.apply(material, Atlas.HOME)
	var back := await _frame("")
	check(astra.get_data() == back.get_data(), "Astra is identical after a return trip")
	SkyMap.apply(material, -1)
	back = await _frame("")
	check(original.get_data() == back.get_data(), "No local chart colors bleed into the reference sky")
	scene.queue_free()
	await process_frame

func _frame(label: String) -> Image:
	await process_frame
	await RenderingServer.frame_post_draw
	var frame := root.get_texture().get_image()
	if not capture.is_empty() and label != "":
		check(frame.save_png(capture.path_join(label + ".png")) == OK, "Save " + label)
	return frame
