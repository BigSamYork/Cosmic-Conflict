extends MeshInstance3D
## Separate eyes, brows, mouth muscles and gaze on a unique sculpt per speaker.
enum Channel { BlinkL, BlinkR, BrowL, BrowR, Jaw, Round, Spread, Smile, Frown, Look, Lower }

var jaw_travel: float
var brow_bias: float
var expression: float
var vowel := 0.
var stance: Vector3
var face_material := ShaderMaterial.new()
var collar_rest: Transform3D
var has_fans := false

func fit(sector: String, role: int, rig: Skeleton3D, joints: Dictionary) -> void:
	name = "Face"
	var path := "res://assets/frontier/%s/head_%d" % [sector, role]
	mesh = load(path + ".res")
	# Give the jaw room to open above the collar and keep the lower neck
	# seated on the chest when the guest turns to look down the aisle.
	var lift: float = [14., 14., 20., 12.][role] / preload("res://scripts/cantina_landmarks.gd").PX
	rig.set_bone_pose_position(joints.Head, rig.get_bone_rest(joints.Head).origin + Vector3.UP * lift)
	collar_rest = rig.get_bone_global_rest(joints.Chest).affine_inverse() * rig.get_bone_global_rest(joints.Head)
	collar_rest.origin.y += lift
	face_material.shader = preload("res://shaders/cantina_face.gdshader")
	face_material.set_shader_parameter("paint", load(path + ".webp"))
	face_material.set_shader_parameter("portrait", load("res://assets/frontier/%s/portrait_%d.png" % [sector, role]))
	face_material.set_shader_parameter("tissue", preload("res://assets/frontier/millinery.webp"))
	face_material.set_shader_parameter("rim", SectorCatalog.ACCENTS[sector])
	face_material.set_shader_parameter("hat", sector in ["ignis", "cryo", "kharon"])
	has_fans = sector == "xylo" and role == 3
	face_material.set_shader_parameter("fans", has_fans)
	face_material.set_shader_parameter("match_ears", has_fans or (sector == "kharon" and role == 3))
	material_override = face_material
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var id := SectorCatalog.AVAILABLE.find(sector) * 4 + role
	face_material.set_shader_parameter("patron_id", float(id))
	jaw_travel = .44 + .025 * ((id * 5) % 9)
	brow_bias = .16 * ((id % 5) - 2)
	expression = .72 + .06 * ((id * 3) % 8)
	stance = Vector3((id * 5) % 7 - 3, (id * 7) % 17 - 8, (id * 3) % 9 - 4)

func seat_neck(rig: Skeleton3D, joints: Dictionary) -> Transform3D:
	var torso := rig.get_bone_global_pose(joints.Chest) * collar_rest
	var offset := rig.get_bone_global_pose(joints.Head).affine_inverse() * torso
	face_material.set_shader_parameter("collar", offset)
	return offset

func waggle(time: float, attention: float, gaze: float, strength: float) -> void:
	var ears := Vector2.ZERO
	for i in 2:
		var phase := time - i * .19
		var flick := pow(maxf(0., cos(phase * 1.43 + .3 * sin(phase * .57))), 8)
		var turn := gaze * (.18 if i == 0 else -.18)
		ears[i] = strength * (.12 * sin(phase * 2.33) + flick * sin(phase * 13.) * .34 + turn + .17 * attention)
	face_material.set_shader_parameter("ear_turn", ears)
	face_material.set_shader_parameter("ear_wave", sin(time * 3.41) * strength)

func animate(opening: float, colour: float, blink: float, gaze: float, down: float,
		inflection: float, mood: float, blend: float) -> void:
	vowel = lerpf(vowel, colour, blend)
	set_blend_shape_value(Channel.BlinkL, blink)
	set_blend_shape_value(Channel.BlinkR, smoothstep(.0, .94, blink))
	set_blend_shape_value(Channel.BrowL, inflection * (1. + brow_bias))
	set_blend_shape_value(Channel.BrowR, inflection * (1. - brow_bias))
	set_blend_shape_value(Channel.Jaw, opening * jaw_travel)
	set_blend_shape_value(Channel.Round, maxf(0., -vowel) * opening * .76)
	set_blend_shape_value(Channel.Spread, maxf(0., vowel) * opening * .64)
	set_blend_shape_value(Channel.Smile, maxf(0., mood) * expression)
	set_blend_shape_value(Channel.Frown, maxf(0., -mood) * expression)
	set_blend_shape_value(Channel.Look, gaze)
	set_blend_shape_value(Channel.Lower, down)
