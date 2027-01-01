extends SceneTree
## Run with and without -- --sunday-pay. A native run may add --capture-dir=...
## to save the actual viewport; headless runs exercise the same poses.
const Room := preload("res://scripts/cantina_room.gd")
const Job := preload("res://scripts/cantina_shift_rules.gd")
const Stage := preload("res://scripts/cantina_stage.gd")
const Walker := preload("res://scripts/cantina_walker.gd")
var film := preload("res://scripts/cantina_flight_kit.gd").enabled()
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

func _check_hood(actor: Stage.Actor) -> void:
	var hood := actor.rig.get_node("Hood") as MeshInstance3D
	var head := actor.rig.find_child("Head", true, false) as MeshInstance3D
	var chest := actor.rig.find_child("Chest", true, false) as MeshInstance3D
	var vertices: PackedVector3Array = hood.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var max_error := 0.
	var moving := false
	var poses := 0
	var initial := head.transform
	var lowest_hem := INF
	var highest_sleeve := -INF
	for side: float in [0., -1., 1.]:
		actor.follow_guest(Vector3(side, .35, -.4))
		actor.react("explain", 2., "A flight to the clinic.")
		for step in 30:
			actor._process(.04)
		await process_frame
		var baked := hood.bake_mesh_from_current_skeleton_pose()
		check(baked != null, "Mara's hood can be evaluated on the actual skeleton")
		if not baked:
			return
		var current: PackedVector3Array = baked.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		var to_rig := actor.rig.global_transform.affine_inverse()
		for part in ["Upper0", "Upper1", "WatchInsignia"]:
			var sleeve := actor.rig.find_child(part, true, false) as MeshInstance3D
			if sleeve:
				var to_shirt := to_rig * sleeve.global_transform
				for surface in sleeve.mesh.get_surface_count():
					var sleeve_points: PackedVector3Array = sleeve.mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]
					for point in sleeve_points:
						highest_sleeve = maxf(highest_sleeve, (to_shirt * point).y)
		var to_chest := chest.global_transform.affine_inverse() * hood.global_transform
		var from_head := chest.global_transform.affine_inverse() * head.global_transform
		if not poses:
			initial = from_head
		elif not initial.is_equal_approx(from_head):
			moving = true
		for i in vertices.size():
			# Compare the engine's actual deformed vertices to the offline
			# interference study, including the blended seam and piping.
			var v := vertices[i]
			lowest_hem = minf(lowest_hem, current[i].y)
			var shoulder := Vector3(v.x, .56 + .65*v.y, v.z)
			var study := shoulder.lerp(from_head * v, smoothstep(.035, .195, v.y))
			max_error = maxf(max_error, study.distance_to(to_chest * current[i]))
		poses += 1
	print("MARA_HOOD_BAKED poses=", poses, " vertices=", vertices.size(), " max_error_mm=", max_error * 1000.)
	print("MARA_SLEEVE_VERTICAL_GAP_MM=", (lowest_hem - highest_sleeve)*1000.)
	check(is_finite(highest_sleeve) and lowest_hem > highest_sleeve, "Hood hem clears the shoulder fittings")
	check(moving and not vertices.is_empty() and max_error < .00025, "Native hood stays within 0.25 mm of the study during speech and head turns")

func _check_key(actor: Stage.Actor) -> void:
	var at := actor.rig.get_bone_global_pose(actor.joints.Case) * ((actor.Props.READER + Vector3.UP * 43.) / actor.PX)
	actor.react("inspect", 2.7, "Read the transponder.")
	var first := -1
	var gap := INF
	var separation := 0.
	var raised := actor.voyager.extras[0].transform
	for tick in 84:
		actor._process(1./30.)
		var grip := actor.rig.get_bone_global_pose(actor.joints["Hand.L"])
		separation = at.distance_to(grip * (actor.Props.CHIP / actor.PX))
		gap = minf(gap, separation)
		if actor._confirmed.visible and first == -1:
			first = tick
			check(separation <= .004, "Confirmation requires the card at the reader")
			check(not actor.voyager.extras[0].transform.is_equal_approx(raised), "Auxiliary pincers move during validation")
	check(first > 0 and gap < .004 and separation > .09 and not actor._confirmed.visible,
		"Xylar inserts the transponder, confirms the code and withdraws it")
	print("XYLAR_READER_GAP_MM=", gap*1000., " confirmation_frame=", first, " return_mm=", separation*1000.)

func _check_chart(walker: Walker) -> void:
	var panel := walker.find_child("Chart", true, false) as MeshInstance3D
	check(panel != null and panel.get_parent() == walker._jacket and panel.material_override == walker.visitor.chart,
		"Zephyr's live route is mounted on her belt")
	var rifle := walker.find_child("Rifle", true, false) as MeshInstance3D
	check(rifle != null and rifle.get_parent() == walker._jacket and rifle.position.z < 0.,
		"Zephyr carries the rifle on the rear torso harness")
	if not panel or not rifle:
		return
	var sling := rifle.transform
	var pos := Vector2(0., -3.)
	var eye := Vector2(0., -4.)
	for reduced: bool in [false, true]:
		walker.stride(pos, 0., 0., eye, -1., false, reduced)
		var start: float = walker.visitor.chart.get_shader_parameter("progress")
		walker.stride(pos, 0., walker.stride_length() * .5, eye, -1., false, reduced)
		var end: float = walker.visitor.chart.get_shader_parameter("progress")
		check(is_equal_approx(start, end) if reduced else absf(end - start) > .3,
			"Route marker advances during a stride and holds with reduced effects")
		print("ZEPHYR_CHART reduced=", reduced, " start=", start, " end=", end)
	var digits := walker.find_child("Index1", true, false) as MeshInstance3D
	var vertices: PackedVector3Array = digits.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var previous: Vector2 = walker.visitor.chart.get_shader_parameter("previous_port")
	var last: Vector2 = walker.visitor.chart.get_shader_parameter("last_port")
	var worst := 0.
	for tick in range(46, 66):
		var progress := tick / 100.
		walker.stride(pos, .21, 1.312, eye, progress, true, false, .01)
		var to_map := panel.global_transform.affine_inverse() * digits.global_transform
		var tip := Vector3(0., 0., INF)
		for vertex in vertices:
			var point := to_map * vertex
			if point.z < tip.z:
				tip = point
		var leg: float = walker.visitor.chart.get_shader_parameter("return_leg")
		check(is_equal_approx(leg, smoothstep(.46, .60, progress)), "Route selection returns one leg, then holds")
		var uv := last.lerp(previous, leg)
		var expected := Vector3((uv.x-.5)*.24, (uv.y-.5)*.186, .0045)
		worst = maxf(worst, tip.distance_to(expected))
		check(rifle.transform.is_equal_approx(sling), "Rifle remains slung through the reply")
	print("ZEPHYR_TRACE_MAX_ERROR_MM=", worst * 1000.)
	check(worst < .001, "Gloved fingertip follows the last chart segment at 4.5 mm clearance")
	walker.stride(pos, .21, 1.312, eye, .55, true, true, .01)
	var quiet := walker.palms[0].transform
	walker.stride(pos, .21, 1.312, eye, .61, true, true, .01)
	check(quiet.is_equal_approx(walker.palms[0].transform), "Reduced effects suppress Zephyr's tracing gesture")

func _check_receiver(walker: Walker) -> void:
	var pickup := walker.find_child("Receiver", true, false) as MeshInstance3D
	var probes := walker.find_child("Probe1", true, false) as MeshInstance3D
	check(pickup != null and probes != null, "Silas has a shoulder receiver and two listening fingers")
	if not pickup or not probes:
		return
	var fingertips: PackedVector3Array = probes.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var pos := Vector2(0., -3.)
	var eye := Vector2(0., -4.)
	var worst := 0.
	var tilt := 0.
	for tick in range(46, 70):
		walker.stride(pos, .21, 1.312, eye, tick / 100., true, false, .01)
		var to_pickup := pickup.global_transform.affine_inverse() * probes.global_transform
		var gaps := [INF, INF]
		for point in fingertips:
			var local := to_pickup * point
			# Outer pickup grille: centre and usable radius in receiver coordinates.
			if Vector2(local.x, local.y).distance_to(Vector2(.164, .172)) < .025:
				var finger := 0 if point.x < -.025 else 1
				gaps[finger] = minf(gaps[finger], local.z - .050)
		check(minf(gaps[0], gaps[1]) > 0., "Neither fingertip enters the grille")
		worst = maxf(worst, maxf(gaps[0], gaps[1]))
		if tick == 50:
			tilt = walker.head.rotation.y
	check(worst < .003 and tilt - walker.head.rotation.y > .45,
		"Silas keeps two fingers on the pickup while turning toward the source")
	print("SILAS_RECEIVER_MAX_GAP_MM=", worst * 1000.)
	for reduced: bool in [false, true]:
		walker.stride(pos, .21, 1.312, eye, .55 if reduced else .95, true, reduced, .01)
		check(probes.global_position.distance_to(pickup.global_position) > .23,
			"Listening hand withdraws on release and stays clear in reduced mode")

func _check_lifeline(walker: Walker) -> void:
	var kit := walker.visitor
	var eye := Vector2(0., -4.)
	var pos := Vector2(0., -3.)
	walker.stride(pos, 0., 1.312, eye, .46, true)
	var grip := walker.palms[0].to_local(kit.snap.global_position)
	walker.stride(pos, 0., 1.312, eye, .62, true)
	check(kit.snap.position.distance_to(kit.keeper) > .32 and kit.lifeline.get_blend_shape_value(0) > .99,
		"Tavi offers a paid-out line, not just an open glove")
	check(walker.palms[0].to_local(kit.snap.global_position).distance_to(grip) < .001,
		"Tavi keeps the hook in her grasp through payout")
	for reduced: bool in [false, true]:
		walker.stride(pos, 0., 1.312, eye, .62 if reduced else .9, true, reduced)
		check(kit.snap.position.is_equal_approx(kit.keeper) and is_zero_approx(kit.lifeline.get_blend_shape_value(0)),
			"Tavi secures the hook on return and in reduced effects")
	print("TAVI_LIFELINE_CHECKED")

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
			var chitin := actor.voyager != null and actor.voyager.id == 18
			check((mount != null) == (film and not chitin), "Opt-in sleeve for " + bar.house.names[actor.role])
			if chitin:
				check(actor.voyager.extras.size() == 2 and actor.item != null, "Four arms and an inspectable transponder")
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
		if sector.is_empty():
			if bar.actors[1].voyager != null:
				_check_key(bar.actors[1])
			check(bar.house.names[0] == "Mara Dun" and bar.actors[0].voyager != null, "Astra seats the approved outrider")
			if DisplayServer.get_name() != "headless":
				await _check_hood(bar.actors[0])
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
	check(room.patrons[0].guest == "Mara Dun" and room.patrons[0].voyager != null, "Same outrider on the dining floor")
	var guests := {}
	for guest in room._walkers:
		if guest.visitor:
			check(guest.visitor.id not in Walker.Voyager.ASTRA and not guests.has(guest.visitor.id), "No duplicate seated or walking guests")
			guests[guest.visitor.id] = true
			if guest.visitor.id == 5:
				_check_chart(guest)
			elif guest.visitor.id == 7:
				_check_receiver(guest)
			elif guest.visitor.id == 8:
				_check_lifeline(guest)
	if not room.house.review:
		check(guests.size() == mini(room._walkers.size(), Walker.Voyager.FLOOR.size()), "All available walking slots filled with approved visitors")
		for id in guests:
			check(id in Walker.Voyager.FLOOR, "No unreleased guest on a normal shift")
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
