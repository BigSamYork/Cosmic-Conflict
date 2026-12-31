extends SceneTree
## Fixed-step Mara contact study. Each action starts at frame 0, one tick after the cue.
const Patron := preload("res://scripts/cantina_patron.gd")
const Audio := preload("res://scripts/cantina_audio.gd")
const FPS := 25
const TAKES := {
	"talking": "greet", "accept": "agreed", "inspect": "inspect", "reject": "declined",
	"late": "late", "serve": "serve", "explain": "details"
}

var folder := ""
var actor: Patron
var audio: Audio
var head: MeshInstance3D
var chest: MeshInstance3D
var poses: Array[Dictionary] = []
var angle_min := Vector3.INF
var angle_max := -Vector3.INF
var origin_min := Vector3.INF
var origin_max := -Vector3.INF

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	for arg in args:
		if arg.begins_with("--capture-dir="):
			folder = arg.trim_prefix("--capture-dir=")
	if (DisplayServer.get_name() != "headless" or args.size() != 3 or "--sunday-pay" not in args
			or "--review-voyager=6" not in args or not folder.is_absolute_path()
			or not DirAccess.dir_exists_absolute(folder)):
		push_error("Expected --headless and -- --sunday-pay --review-voyager=6 --capture-dir=<existing absolute directory>")
		quit(1)
		return
	_run.call_deferred()

func _run() -> void:
	audio = Audio.new()
	root.add_child(audio)
	var valid := _study(false) and _study(true)
	audio.free()
	if not valid or poses.is_empty():
		push_error("Missing or invalid Mara pose data; no export.")
		quit(1)
		return
	var file := FileAccess.open(folder.path_join("poses.json"), FileAccess.WRITE)
	if not file or not file.store_string(JSON.stringify(poses, "", false, true)):
		push_error("Cannot write poses.json")
		quit(1)
		return
	file.close()
	print("MARA_POSES=", poses.size(), " FPS=", FPS, " recorded seat 0 takes: ", TAKES)
	print("Head relative to Chest bones, XYZ degrees (YXZ order): ", angle_min, " to ", angle_max)
	print("Head mesh origin in Chest mesh coordinates: ", origin_min, " to ", origin_max)
	quit()

func _study(reduced: bool) -> bool:
	actor = Patron.new()
	root.add_child(actor)
	actor.set_process(false)
	actor.reduce = reduced
	actor.setup(0)
	if not actor.voyager or actor.voyager.id != 6 or actor.guest != "Mara Dun":
		push_error("Seat 0 is not Mara Dun")
		return false
	head = actor.rig.find_child("Head", true, false) as MeshInstance3D
	chest = actor.rig.find_child("Chest", true, false) as MeshInstance3D
	for mesh in [head, chest]:
		if not mesh or not mesh.get_parent() is BoneAttachment3D or mesh.get_parent().bone_name != mesh.name:
			push_error("Missing Head or Chest bone mount")
			return false
	var prefix := "reduced_" if reduced else ""
	if not _sample(prefix + "idle", 10.):
		return false
	actor.engage(1.)
	for side: String in ["", "follow_left", "follow_right"]:
		var label := prefix
		if not side.is_empty():
			# Near guest at standing eye height: saturate the turn before the wrist lifts.
			actor.follow_guest(Vector3(-.8 if side == "follow_left" else .8, .35, -.35))
			if not _sample(prefix + side, 2.):
				return false
			label += side + "_"
		for cue: String in TAKES:
			var duration := audio.say(TAKES[cue], 0)
			if duration <= 0. or audio.last_mouth.is_empty():
				push_error("Missing recorded seat 0 speech: " + cue)
				return false
			actor.react("greet" if cue == "talking" else cue, duration, audio.last_caption,
				audio.last_mouth, audio.last_shape)
			if not _sample(label + cue, maxf(2.66, duration) + .5):
				return false
	actor.free()
	return true

func _sample(action: String, seconds: float) -> bool:
	var first := Transform3D.IDENTITY
	var moving := false
	for frame in ceili(seconds * FPS):
		actor._process(1. / FPS)
		# BoneAttachment updates may be deferred. Read live bones, retaining both
		# mesh mounts (including the nonuniform chest scale) in the change of basis.
		var h := actor.rig.get_bone_global_pose(actor.joints.Head)
		var c := actor.rig.get_bone_global_pose(actor.joints.Chest)
		var local := (c * chest.transform).affine_inverse() * (h * head.transform)
		if not local.is_finite() or is_zero_approx(local.basis.determinant()):
			push_error("Invalid transform at %s:%d" % [action, frame])
			return false
		if frame == 0:
			first = local
		elif not local.is_equal_approx(first):
			moving = true
		var angles := (c.basis.inverse() * h.basis).get_euler() * (180. / PI)
		angle_min = angle_min.min(angles)
		angle_max = angle_max.max(angles)
		origin_min = origin_min.min(local.origin)
		origin_max = origin_max.max(local.origin)
		var b := local.basis
		var t := local.origin
		poses.append({"action": action, "frame": frame, "matrix": [
			b.x.x, b.y.x, b.z.x, t.x,
			b.x.y, b.y.y, b.z.y, t.y,
			b.x.z, b.y.z, b.z.z, t.z]})
	if not moving:
		push_error("Empty or identical live transforms for " + action)
	return moving
