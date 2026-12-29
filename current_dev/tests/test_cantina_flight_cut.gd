extends SceneTree
## Run with and without -- --sunday-pay. A native run may add --capture-dir=...
## to save the actual viewport; headless runs exercise the same poses.
const Room := preload("res://scripts/cantina_room.gd")
const Job := preload("res://scripts/cantina_shift_rules.gd")
const Stage := preload("res://scripts/cantina_stage.gd")
const Walker := preload("res://scripts/cantina_walker.gd")
var film := "--sunday-pay" in OS.get_cmdline_user_args()
var folder := ""
var failures := 0

func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-dir=") and DisplayServer.get_name() != "headless":
			folder = arg.trim_prefix("--capture-dir=")
	_check.call_deferred()

func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)

func _capture(view: SubViewport, id: String) -> void:
	if folder.is_empty():
		return
	await process_frame
	await RenderingServer.frame_post_draw
	var frame := view.get_texture().get_image()
	check(frame != null and not frame.is_empty(), "No native image for " + id)
	if frame:
		check(frame.save_png(folder.path_join(id + ".png")) == OK, "Cannot save " + id)

func _check() -> void:
	for sector: String in Stage.House.CAST:
		var bar := Stage.new()
		root.add_child(bar)
		bar.size = Stage.DIMENSIONS
		bar.setup(true, false, sector)
		bar.set_process(false)
		for actor in bar.actors:
			actor.set_process(false)
			var mount := actor.rig.get_node_or_null("FlightShoulder") as BoneAttachment3D
			check((mount != null) == film, "Opt-in sleeve for " + bar.house.names[actor.role])
			if mount:
				check(mount.bone_idx == actor.joints["Arm.R"], "Shoulder plate follows the upper arm")
			actor.face_toward(1.)
			actor.react("inspect", 1.2, "", PackedByteArray([255, 255, 0, 0]))
			actor._process(.08)
			if film:
				check(actor.costume.get_shader_parameter("gaze") > actor.gaze, "Eyes turn before skull")
				check(actor.costume.get_shader_parameter("prop_focus") > .5, "Eyes acquire the inspected prop before wrist moves")
			for i in 20:
				actor._process(1. / 60.)
			check(bar._on_prop(bar._prop_center(actor.role), actor.role), "Prop still tracks its owner")
		await _capture(bar.stage, "watch_" + (sector if sector else "astra"))
		bar.free()
	var view := SubViewport.new()
	view.own_world_3d = true
	view.size = Vector2i(1280, 720)
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(view)
	var job := Job.new(5162)
	var room := Room.new()
	view.add_child(room)
	room.setup(job)
	check(room.patrons.size() == 4 and room.attendants.size() == 3 and room._walkers.size() == 7, "Only the original gameplay roles")
	check((room._rill != null) == (film and ResourceLoader.exists(Room.GALLEY_COOK)), "Optional galley cameo")
	var cook := room.attendants[0]
	job.position = Job.GALLEY + Vector2.DOWN * 1.25
	job.pitch = -.064
	var before := job.snapshot()
	var idle: Vector3 = cook.arms[1].wrist_pt
	for i in 42:
		room.refresh(job, 1. / 60.)
	check(job.snapshot() == before, "Presentation poses may not change the job")
	check(cook.arms[1].wrist_pt.z < idle.z - .45 and job.can_use(), "Service hand meets the tray at the normal pickup point")
	if room._rill:
		var rill := room._rill
		var eyes := rill.to_global(Vector3.UP * .98)
		var forward := -rill.global_basis.z.normalized()
		check(room.camera.is_position_in_frustum(eyes), "Rill visible from the pickup")
		for i in 6:
			check(rill.find_child("Arm%d" % i, true, false) != null, "Rill arm %d is present" % i)
		check(forward.dot(eyes.direction_to(room.camera.global_position)) > .87, "Rill faces the runner")
		check(rill.position.x + .9 * rill.scale.x < cook.position.x - .4 and rill.position.z < Job.WALKABLE.position.y,
			"Rill is clear of the cook and the playable floor")
		check(rill.find_children("*", "CollisionObject3D", true, false).is_empty(), "Cameo has no collisions")
	await _capture(view, "galley")
	job.position = Vector2(0., -2.81)
	job.pitch = .0
	for i in 32:
		job.advance(.05, Vector2.ZERO)
		room.refresh(job, .05)
	await _capture(view, "counter")
	for walker in room._walkers:
		var pos := Vector2(0., -3.)
		var eye := Vector2(0., -4.)
		walker.stride(pos, 0., 0., eye, .51, true, false, .05)
		var quiet := walker.head.rotation
		walker.articulate(.94, false)
		walker.stride(pos, 0., 0., eye, .51, true, false, .12)
		check(walker.position == Vector3(0, 0, -3), "Speech does not move contact root")
		if film:
			check(not quiet.is_equal_approx(walker.head.rotation), "Speech inflects the contact pose")
		walker.articulate(0., true)
		walker.stride(pos, 0., 0., eye, .51, true, true, .04)
		quiet = walker.head.rotation
		walker.articulate(1., true)
		walker.stride(pos, 0., 0., eye, .51, true, true, .12)
		check(quiet.is_equal_approx(walker.head.rotation), "Reduced gestures do not add speech bob")
	if not folder.is_empty():
		room.camera.position = Vector3(0, 1.42, -4.9)
		room.camera.rotation = Vector3(-.13, PI, 0)
		for i in room._walkers.size():
			var walker: Walker = room._walkers[i]
			walker.articulate(.67, false)
			walker.stride(Vector2((3-i)*.85, -1.9), 0., 1.73, Vector2(0,-4.9), .47, true, false, .1)
		await _capture(view, "crew")
	room.free()
	var local := Room.new()
	local.reduce = true
	view.add_child(local)
	local.setup(Job.new(23), "xylo", 2)
	check(not local._rill and local.patrons[1].android != null, "Local rotating seat retained; no Rill here")
	var conductor := local.patrons[1].android
	check((conductor._film_head != null) == film, "Conductor wears the same head as the booth only in Flight Cut")
	conductor.reply(1., PackedByteArray([255, 255, 255, 255]), true)
	conductor.advance(.08)
	check(conductor.lift > 0. and conductor.token.is_inside_tree(), "Token inspection remains live")
	if film:
		var slat := conductor._film_head.get_node("Slat2") as Node3D
		check(slat.rotation.x > .1, "Conductor's grille responds to recorded speech")
	if not folder.is_empty():
		var front := -conductor.global_basis.z.normalized()
		local.camera.look_at_from_position(conductor.global_position + Vector3.UP * .48 + front * .85,
			conductor.global_position + Vector3.UP * .32)
		await _capture(view, "conductor")
	local.free()
	view.free()
	print("CANTINA_FLIGHT_CUT_FAILURES=", failures, " sunday=", film)
	quit(1 if failures else 0)
