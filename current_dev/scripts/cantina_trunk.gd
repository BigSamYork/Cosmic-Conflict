extends Skeleton3D
## The face and the first nasal rings stay on the fixed skull bind.
const PX := preload("res://scripts/cantina_landmarks.gd").PX
const SEGMENTS := 15
const STEP := 8.6
var _swing := 0.
var _curl := 0.
var _surface: ShaderMaterial

func fit(face: MeshInstance3D) -> void:
	name = "Proboscis"
	add_bone("Skull")
	for i in SEGMENTS:
		add_bone("Nose%d" % i)
		set_bone_parent(i + 1, i)
		var origin := Vector3(0., -17., -94.) if i == 0 else Vector3.FORWARD * STEP
		set_bone_rest(i + 1, Transform3D(Basis.IDENTITY, origin / PX))
		reset_bone_pose(i + 1)
	face.skin = create_skin_from_rest_transforms()
	face.skeleton = NodePath("..")
	face.extra_cull_margin = .2
	_surface = face.material_override
	_surface.set_shader_parameter("trunk", true)
	add_child(face)

func animate(t: float, breath: float, speech: float, focus: float, gaze: float, strength: float, blend: float) -> void:
	# The tip trails the base and samples the air while the speaker listens.
	_swing = lerpf(_swing, (.34 * gaze - .46 * speech + .18 * focus) * strength, blend * .32)
	_curl = lerpf(_curl, (.60 * focus + .24 * speech) * strength, blend * .25)
	var sniff := pow(maxf(0., cos(t * 1.18 + .39 * sin(t * .83))), 9.) * strength
	_surface.set_shader_parameter("breath", .5 + .32 * breath + .18 * sniff)
	for i in SEGMENTS:
		var u := float(i) / (SEGMENTS - 1)
		var wave := sin(1.41 * t - 2.1 * u) * .17 + sin(.64 * t - 1.6 * u) * .32
		var droop := -.195 * (1. - smoothstep(.29, .62, u))
		var tip := smoothstep(.51, .96, u)
		var pitch := droop + tip * (.175 + .25 * _curl + .092 * sniff + .053 * strength * sin(t * 1.64 - u * 2.))
		var yaw := .115 * (1. - smoothstep(.04, .41, u)) - .035 * tip
		yaw += smoothstep(.02, .55, u) * (wave * strength - _swing) * .14
		set_bone_pose_rotation(i + 1, Quaternion.from_euler(Vector3(pitch, yaw, .012 * breath * strength)))
