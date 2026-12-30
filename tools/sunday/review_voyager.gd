extends SceneTree
## Native review of one traveller; no save or campaign state.
const Registry := preload("res://scripts/voyager_registry.gd")
const Stage := preload("res://scripts/cantina_stage.gd")
const Room := preload("res://scripts/cantina_room.gd")
const Job := preload("res://scripts/cantina_shift_rules.gd")
const Walker := preload("res://scripts/cantina_walker.gd")
var folder := ""
var id := Registry.review_id()

func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-dir="):
			folder = arg.trim_prefix("--capture-dir=")
	if id == 0 or not DirAccess.dir_exists_absolute(folder) or DisplayServer.get_name() == "headless":
		push_error("Use a native renderer, --review-voyager=1..50 and an existing --capture-dir=...")
		quit(1)
		return
	run.call_deferred()

func capture(view: SubViewport, tag: String, crop := Rect2i()) -> void:
	await process_frame
	await RenderingServer.frame_post_draw
	var image := view.get_texture().get_image()
	if crop.has_area():
		image = image.get_region(crop)
	if image.save_jpg(folder.path_join(tag + ".jpg"), .96) != OK:
		push_error("Could not save " + tag)
		quit(1)

func run() -> void:
	var view := SubViewport.new()
	view.own_world_3d = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	view.size = Vector2i(670, 960)
	view.msaa_3d = Viewport.MSAA_4X
	root.add_child(view)
	var camera := Camera3D.new()
	view.add_child(camera)
	camera.make_current()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 2.23
	camera.look_at_from_position(Vector3(0., 1.05, 3.), Vector3(0., 1.05, 0.))
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("#293542")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_energy = .46
	camera.environment = env
	for key: bool in [true, false]:
		var light := DirectionalLight3D.new()
		view.add_child(light)
		light.light_energy = 1.65 if key else 1.13
		light.shadow_enabled = key
		light.directional_shadow_max_distance = 6.
		light.look_at_from_position(Vector3(-1.3, 1.6, 2.) if key else Vector3(1., .5, -1.), Vector3.ZERO)
	var subject := Registry.new(id)
	var actor := subject.source
	view.add_child(actor)
	for angle in [0, 90, 145]:
		actor.rotation_degrees.y = angle
		await capture(view, "body_%d" % angle)
	actor.rotation_degrees.y = 16
	camera.position.y = 1.633
	camera.size = .65
	await capture(view, "neutral")
	if id == 5:
		actor.rotation_degrees.y = 0.
		camera.size = .43
		await capture(view, "mask")
		actor.rotation_degrees.y = 180.
		camera.position.y = 1.33
		camera.size = 1.24
		await capture(view, "harness")
	for node in view.get_children():
		node.free()
	var role := Registry.ASTRA.find(id)
	if role < 0:
		await walk(view)
	if role >= 0:
		var bar := Stage.new()
		root.add_child(bar)
		bar.size = Stage.DIMENSIONS
		bar.setup(true, false)
		for person in bar.actors:
			person.set_process(false)
		bar.set_process(false)
		var patron := bar.actors[role]
		assert(patron.voyager.id == id)
		patron.clock = .3
		patron._process(.04)
		await capture(bar.stage, "station")
		var crop := Rect2i(clampi(patron.CENTRES[role] - 281, 0, 1460), 0, 562, 680)
		for i in 108:
			if i == 9:
				patron.face_toward(.85)
				patron.engage(1.)
			elif i == 24:
				patron.react("accept", 1.7, "A place on the next flight.")
			elif i == 60:
				patron.face_toward(.0)
				patron.engage(0.)
			patron._process(1. / 24.)
			await capture(bar.stage, "take_%03d" % i, crop)
		if id == 6:
			var audio := preload("res://scripts/cantina_audio.gd").new()
			root.add_child(audio)
			audio.set_level(0, true)
			for look in [-1, 1]:
				patron.follow_guest(Vector3(.8 * look, .35, -.35))
				for step in 50:
					patron._process(.04)
				var duration := audio.say("greet", 0)
				patron.react("greet", duration, audio.last_caption, audio.last_mouth, audio.last_shape)
				for step in 60:
					patron._process(.04)
					await capture(bar.stage, "speech_%d_%02d" % [look, step], crop)
			audio.free()
		bar.free()
		view.size = Vector2i(960, 800)
		var room := Room.new()
		view.add_child(room)
		room.setup(Job.new(73))
		var seat := room.patrons[role]
		assert(seat.voyager.id == id)
		seat.set_process(false)
		room.camera.fov = 52.
		var views := {"seated": [Vector3(-1.41, 1.32, -1.04), Vector3(0, .83, -.15)],
			"overhead": [Vector3(.08, 2.02, -.81), Vector3(0., .93, -.29)],
			"hands": [Vector3(-.29, 1.11, -.89), Vector3(0., .93, -.32)]}
		for key: String in views:
			room.camera.look_at_from_position(seat.to_global(views[key][0]), seat.to_global(views[key][1]))
			await capture(view, key)
		if id in [4, 18, 26]:
			room.camera.look_at_from_position(seat.to_global(Vector3(-.43, 1.26, -.87)), seat.to_global(Vector3(-.074, .97, -.34)))
			if id == 18:
				seat.react("inspect", 2.7, "Check the code against the case.")
			for step in 96:
				seat._process(1. / 24.)
				if step in [0, 12, 25, 34, 49, 70, 85, 95]:
					await capture(view, "scan_%02d" % step)
	view.free()
	print("VOYAGER_REVIEW_CAPTURED=", id)
	quit()

func walk(view: SubViewport) -> void:
	view.size = Vector2i(700, 800)
	var room := Room.new()
	view.add_child(room)
	room.setup(Job.new(73))
	var visitor: Walker = room._walkers[0]
	assert(visitor.visitor.id == id)
	room.camera.look_at_from_position(Vector3(0., 1.17, -5.7), Vector3(0., .99, -3.1))
	room.camera.fov = 49.
	for step in 72:
		var progress := (step - 32.) / 39. if step >= 32 else -1.
		var voice := maxf(0., sin(.73 * step)) if progress >= 0. else 0.
		visitor.articulate(voice, false)
		var distance := minf(step, 32.) * .041
		visitor.stride(Vector2(0., -2.03 - distance), .21, distance,
			Vector2(0., -5.7), progress, true, false, 1. / 24.)
		if step in [0, 8, 16, 24, 32, 36, 44, 52, 60, 71]:
			await capture(view, "walk_%02d" % step)
		if id == 5 and step in [8, 24, 36, 52, 71]:
			var front := room.camera.transform
			var target := visitor.global_position + Vector3.UP * 1.28
			room.camera.look_at_from_position(target + Vector3(.59, .25, 1.82), target)
			await capture(view, "rear_%02d" % step)
			room.camera.transform = front
		if id == 5 and step in [42, 47, 50, 53, 56, 57, 60, 64, 68]:
			var front := room.camera.transform
			var target := visitor.visitor.chart_panel.global_position
			room.camera.look_at_from_position(target + Vector3(.38, .19, -.58), target)
			await capture(view, "chart_%02d" % step)
			room.camera.transform = front
		if id == 7 and step in [43, 47, 51, 54, 58, 61, 65]:
			var front := room.camera.transform
			var target := visitor.chest.to_global(Vector3(-.205, .667, .04))
			room.camera.look_at_from_position(target + Vector3(-.47, .05, -.91), target)
			await capture(view, "listen_%02d" % step)
			room.camera.transform = front
		if id == 8 and step in [42, 50, 52, 56, 58, 62, 66, 70]:
			var front := room.camera.transform
			var target := visitor.chest.to_global(Vector3(-.105, .09, -.238))
			room.camera.look_at_from_position(target + Vector3(-.44, .165, -.99), target)
			await capture(view, "line_%02d" % step)
			room.camera.transform = front
	for side in [-1, 1]:
		var target := Vector2(1.25 * side, -3.96)
		for tick in 12:
			visitor.stride(Vector2(0., -3.1), 0., .58, target, .51, true, false, 1. / 24.)
		await capture(view, "turn_%d" % side)
