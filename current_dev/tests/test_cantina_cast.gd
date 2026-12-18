extends SceneTree
const Stage := preload("res://scripts/cantina_stage.gd")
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
	print("CANTINA_CAST_FAILURES=", failures)
	quit(1 if failures else 0)
