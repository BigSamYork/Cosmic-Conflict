extends SceneTree
const Stage := preload("res://scripts/cantina_stage.gd")
const Atlas := preload("res://scripts/star_atlas.gd")
var bar: Stage
var failures := 0
var folder := ""

func _initialize() -> void:
	call_deferred("test")

func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)

func capture(label: String) -> void:
	for i in 4:
		await process_frame
	if not folder.is_empty() and DisplayServer.get_name() != "headless":
		await RenderingServer.frame_post_draw
		bar.stage.get_texture().get_image().save_png(folder.path_join(label + ".png"))

func test() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-dir="):
			folder = arg.trim_prefix("--capture-dir=")
	var closed := Stage.new()
	root.add_child(closed)
	closed.setup(false, false)
	check(closed.stage == null and closed.camera == null and closed.actors.is_empty(), "No 3D stage allocated at ports without a pub")
	closed.queue_free()
	bar = Stage.new()
	root.add_child(bar)
	bar.size = Stage.DIMENSIONS
	bar.setup(true, false)
	check(bar.actors.size() == 4, "Four people in the actual bar")
	if DisplayServer.get_name() != "headless":
		check(bar.texture == Stage.COUNTER, "Painted counter covers the initial render")
	bar.set_process(false)
	for i in bar.actors.size():
		var actor := bar.actors[i]
		actor.set_process(false)
		check(actor.rig.get_bone_count() >= 17 and actor.rig.find_bone("Head") >= 0, "Skeletal actor")
		var surface: MeshInstance3D = actor.rig.get_node("Costume")
		check(surface.skin.get_bind_count() == actor.rig.get_bone_count() and surface.mesh.get_aabb().size.z > .5, "Volumetric costume is skinned")
		check(bar._pick(Vector2(actor.CENTRES[i], 280)) == i, "Pick a character at the bar")
		var data := surface.mesh.surface_get_arrays(0)
		var profile: PackedFloat32Array = data[Mesh.ARRAY_CUSTOM0]
		check(profile.size() == data[Mesh.ARRAY_VERTEX].size() * 3 and profile.has(1.), "Profile UVs present for the side of the booth")
		var weights: PackedFloat32Array = data[Mesh.ARRAY_WEIGHTS]
		var valid := true
		for offset in range(0, weights.size(), 4):
			var sum := weights[offset] + weights[offset + 1] + weights[offset + 2] + weights[offset + 3]
			if absf(sum - 1.) > .001:
				valid = false
				break
		check(valid, "Each skinned vertex has normalized weights")
		if i != 1:
			check(actor.rig.find_bone("Brow.L") > 0 and actor.rig.find_bone("Cheek.R") > 0 and actor.rig.find_bone("Lid.L") > 0, "Expression joints")
		actor.clock = .32
		actor._pose()
	await capture("counter")
	check(bar.texture == bar.stage.get_texture(), "Live cast takes over the counter")
	var cup := bar._prop_center(0)
	var case_at := bar._prop_center(1)
	for i in 4:
		var at := bar._prop_center(i)
		check(bar._pick(at) == i and bar._on_prop(at, i), "Pick the moving prop for guest %d" % i)
		check(not bar._on_prop(Vector2(bar.actors[i].CENTRES[i], 220), i), "Face and prop have separate hit areas")
	for i in bar.actors.size():
		var actor := bar.actors[i]
		var hand := actor.rig.find_bone("Hand.R")
		var first := actor.rig.get_bone_global_pose(hand)
		actor.engage(1.)
		actor.face_toward(-1.)
		actor.react("accept")
		for tick in 42:
			actor._process(1.0 / 60.)
		check(not first.is_equal_approx(actor.rig.get_bone_global_pose(hand)), "Hand gesture for contact %d" % i)
		check(actor.attention > .95, "Patron acknowledged player")
	await capture("deal")
	check(bar._prop_center(0).y < cup.y - 55., "The hit area rises with Mara's glass")
	check(bar._prop_center(1).distance_to(case_at) < 1., "The case stays planted during the finger roll")
	bar.camera.position.x = -.65
	bar.camera.look_at(Vector3(0, 1.1, 0))
	await capture("angle")
	bar.camera.position.x = 0
	bar.camera.rotation.y = PI
	for i in bar.actors.size():
		bar.converse(i, "late")
		bar._process(.1)
		for tick in 24:
			bar.actors[i]._process(.0167)
	await capture("refused")
	bar.converse(0, "explain", 4.)
	for tick in 25:
		bar._process(.0167)
		bar.actors[0]._process(.0167)
	var first := bar.actors[0]
	check(first.rig.get_bone_pose_position(first.joints["Brow.R"]).distance_to(first.rest["Brow.R"]) > .002, "Question raises the brow")
	bar.converse(1, "greet", 3.)
	check(first.speech_seconds < first.event_time + .15, "Switching contacts releases the previous speaker")
	for tick in 24:
		bar._process(.0167)
		bar.actors[0]._process(.0167)
		bar.actors[1]._process(.0167)
	check(first._voice < .01 and bar.actors[1]._voice > .95, "Only the new contact speaks")
	var fence := bar.actors[1]
	var finger := fence.rig.get_bone_pose_rotation(fence.joints.Finger0)
	var pinkie := fence.rig.get_bone_pose_rotation(fence.joints.Finger3)
	check(finger.angle_to(pinkie) > .1, "The fence drums his fingers in sequence")
	bar.converse(0, "greet", 3., "a. m")
	var vowel := first._articulation()
	first._process(1.)
	check(vowel > .9 and first._articulation() < .01, "The mouth rests between sentences")
	first.face_toward(.9)
	first._process(.3)
	check(first.costume.get_shader_parameter("gaze") > .65, "The eyes follow the contact, too")
	first.follow_guest(Vector3(-1.6, .37, -.5))
	for tick in 60:
		first._process(1. / 60.)
	var facing := first.rig.get_bone_global_pose(first.joints.Head).basis * Vector3.FORWARD
	check(facing.x < -.55 and facing.y > .03 and facing.z < -.35, "The seated patron looks up and turns toward the approaching server")
	bar.queue_free()
	await process_frame
	var names := {}
	var rooms := {}
	var heads := {}
	var voices := {}
	var audio := preload("res://scripts/cantina_audio.gd").new()
	root.add_child(audio)
	audio.set_level(0, true)
	for id: int in Atlas.RESCUES:
		var story: String = Atlas.planet(id, 0).story
		bar = Stage.new()
		root.add_child(bar)
		bar.size = Stage.DIMENSIONS
		check(Atlas.has_pub(id), "Rescue dock always has a public bar: " + story)
		bar.setup(true, false, story)
		check(not rooms.has(bar.house.room.resource_path), "Distinct scenery: " + story)
		rooms[bar.house.room.resource_path] = true
		for i in 4:
			var actor := bar.actors[i]
			var guest: String = bar.house.names[i]
			check(not names.has(guest) and guest not in Stage.House.CAST[""], "Unique local contact: " + guest)
			names[guest] = true
			for sheet in ["costume", "faces", "uniforms", "profiles"]:
				var plate: Texture2D = actor.costume.get_shader_parameter(sheet)
				check(plate != null and plate.resource_path.get_base_dir().get_file() == story, "Local " + sheet + " for " + guest)
			var face := actor.face
			check(face != null and not heads.has(face.mesh.resource_path) and face.get_blend_shape_count() == 11,
				"A unique expressive face, including the fence: " + guest)
			heads[face.mesh.resource_path] = true
			var duration := audio.say("greet", i, 0., 0., story)
			var line := audio.last_line
			check(not voices.has(line) and audio.last_shape.size() == audio.last_mouth.size() and not audio.last_shape.is_empty(),
				"A personal voice with two synchronized speech tracks: " + guest)
			voices[line] = true
			bar.converse(i, "greet", duration, audio.last_caption, audio.last_mouth, audio.last_shape)
			var jaw := 0.
			var lips := 0.
			var blinked := false
			var reopened := false
			var min_tip := INF
			var max_tip := -INF
			var fan_range := Vector2.ZERO
			for tick in ceili(duration * 25):
				actor._process(.04)
				jaw = maxf(jaw, face.get_blend_shape_value(face.Channel.Jaw))
				lips = maxf(lips, maxf(face.get_blend_shape_value(face.Channel.Spread), face.get_blend_shape_value(face.Channel.Round)))
				if actor.shadow_eyes != null:
					var blink: float = actor.shadow_eyes.get_shader_parameter("blink")
					blinked = blinked or blink > .9
					reopened = reopened or (blinked and blink < .1)
				if actor.trunk != null:
					var tip := actor.trunk.get_bone_global_pose(actor.trunk.SEGMENTS).origin
					min_tip = minf(min_tip, tip.x)
					max_tip = maxf(max_tip, tip.x)
				if face.has_fans:
					var turns: Vector2 = face.face_material.get_shader_parameter("ear_turn")
					fan_range.x = minf(fan_range.x, turns.x - turns.y)
					fan_range.y = maxf(fan_range.y, turns.x - turns.y)
			check(jaw > .12 and lips > .04, "Muted dialogue still articulates jaw and vowels: " + guest)
			if guest == "Moth":
				check(not face.visible and reopened, "Moth's hidden face stays dark while both eyes blink and reopen")
			elif guest in ["Whiteout", "Mirage"]:
				check(face.visible and face.face_material.get_shader_parameter("hood"), "The cloth shades the visible face: " + guest)
			elif guest == "Moss Ivo":
				check(max_tip - min_tip > .01 and actor.trunk.get_bone_global_pose(0).is_equal_approx(Transform3D.IDENTITY),
					"The tip moves over a centimetre without shifting the skull")
			elif guest == "Dr. Sorrel":
				check(fan_range.y - fan_range.x > .25, "Fan ears flick out of phase while listening")
			bar.converse(i, "accept", 2., "Open.", PackedByteArray([255, 255]))
			actor._process(.3)
			var at := bar._prop_center(i)
			check(actor._mouth > .5 and bar._pick(at) == i and bar._on_prop(at, i), "Articulation and prop tracking: " + guest)
			actor.follow_guest(Vector3(1.6, .24, -.5))
			bar.converse(i, "inspect")
			for step in 40:
				actor._process(1. / 60.)
			var neck: Transform3D = face.face_material.get_shader_parameter("collar")
			var chest := actor.rig.get_bone_global_pose(actor.joints.Chest)
			var head := actor.rig.get_bone_global_pose(actor.joints.Head)
			check((head * neck).is_equal_approx(chest * face.collar_rest), "The neck stays seated through a turn: " + guest)
			# BoneAttachment3D applies the new pose at skeleton-update time.
			await process_frame
			var item_center := actor.item.to_global(actor.item.mesh.get_aabb().get_center())
			var projected := bar.camera.unproject_position(item_center) * Stage.DIMENSIONS / Vector2(bar.stage.size)
			check(bar._pick(projected) == i and bar._on_prop(projected, i), "Moving item selects its owner: " + guest)
		await capture(story)
		bar.queue_free()
		await process_frame
	audio.free()
	print("CANTINA_CAST_FAILURES=", failures)
	quit(1 if failures else 0)
