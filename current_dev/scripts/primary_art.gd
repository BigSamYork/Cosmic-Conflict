class_name PrimaryArt
extends RefCounted

const TINT := [Color("#ffc284"), Color("#ffdb9c"), Color("#a3eaff")]
const SHADER := preload("res://shaders/tachyon_beam.gdshader")
static var segment_mesh: Mesh
static var materials: Dictionary = {}
static var reduced: bool = false

static func segment(level: int) -> MeshInstance3D:
	assert(level in [0, 1, 2])
	if segment_mesh == null:
		var prototype := VectorArt.lines(PackedVector3Array([Vector3.ZERO, Vector3.FORWARD]), Color.WHITE)
		segment_mesh = prototype.mesh
		prototype.free()
	if not materials.has(level):
		var material := ShaderMaterial.new()
		material.shader = SHADER
		material.set_shader_parameter(&"level", level)
		materials[level] = material
		_configure(level)
	var result := MeshInstance3D.new()
	result.mesh = segment_mesh
	result.material_override = materials[level]
	result.extra_cull_margin = 6.0
	result.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return result

static func set_reduced_effects(value: bool) -> void:
	reduced = value
	for level: int in materials:
		_configure(level)

static func _configure(level: int) -> void:
	var material: ShaderMaterial = materials[level]
	material.set_shader_parameter(&"width", [0.95, 2.2, 3.55][level] if reduced else [1.04, 2.65, 4.25][level])
	material.set_shader_parameter(&"halo", 0.12 if reduced else 1.0)
