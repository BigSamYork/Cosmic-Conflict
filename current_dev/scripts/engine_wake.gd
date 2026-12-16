class_name EngineWake
extends MultiMeshInstance3D

enum Style { JET, FROST, SPORE }
const Discharge := preload("res://scripts/discharge_art.gd")
static var sprites: MultiMesh
var emission := ShaderMaterial.new()
var compact := false

# Local zero is the emitting surface. Positive Z is the downstream axis.
func mount(body: Node3D, tint: Color, style := Style.JET, confined := false) -> void:
	compact = confined
	emission.shader = preload("res://shaders/engine_wake.gdshader")
	if sprites == null:
		sprites = MultiMesh.new()
		sprites.transform_format = MultiMesh.TRANSFORM_3D
		sprites.use_custom_data = true
		sprites.mesh = QuadMesh.new()
		sprites.instance_count = 10
		sprites.custom_aabb = AABB(Vector3(-2, -2, -0.65), Vector3(4, 4, 6.9))
		for i in range(sprites.instance_count):
			sprites.set_instance_transform(i, Transform3D.IDENTITY)
			sprites.set_instance_custom_data(i, Color(float(i) / sprites.instance_count, fmod(i * 0.618, 1.0), 0, 1))
	multimesh = sprites
	material_override = emission
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	body.add_child(self)
	emission.set_shader_parameter(&"exhaust_color", Discharge.linear(tint))
	emission.set_shader_parameter(&"style", style)
	emission.set_shader_parameter(&"compact", compact)
	visible = not PrimaryArt.reduced

func advance(age: float, power := 1.0) -> void:
	visible = not PrimaryArt.reduced
	if visible:
		emission.set_shader_parameter(&"flight_age", age)
		if compact:
			emission.set_shader_parameter(&"power", power)
