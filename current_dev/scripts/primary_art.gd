class_name PrimaryArt
extends RefCounted

const TINT := [Color("#ffc284"), Color("#ffdb9c"), Color("#a3eaff")]
const SHADER := preload("res://shaders/tachyon_beam.gdshader")
static var segment_mesh: Mesh
# One shared material per 8-bit opacity and weapon tier. This bounds the
# cache and never reserves a global instance block for a passing segment.
static var materials: Dictionary[Vector2i, ShaderMaterial] = {}
static var reduced: bool = false

static func segment(level: int) -> MeshInstance3D:
	assert(level in [0, 1, 2])
	if segment_mesh == null:
		var prototype := VectorArt.lines(PackedVector3Array([Vector3.ZERO, Vector3.FORWARD]), Color.WHITE)
		segment_mesh = prototype.mesh
		prototype.free()
	var result := MeshInstance3D.new()
	result.mesh = segment_mesh
	result.material_override = _material(Vector2i(level, 255))
	result.extra_cull_margin = 6.0
	result.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return result

static func _material(key: Vector2i) -> ShaderMaterial:
	if not materials.has(key):
		var material := ShaderMaterial.new()
		material.shader = SHADER
		material.set_shader_parameter(&"level", key.x)
		material.set_shader_parameter(&"exposure", key.y / 255.0)
		materials[key] = material
		_configure(key)
	return materials[key]

static func fade(surface: GeometryInstance3D, level: int, gain: float) -> void:
	surface.material_override = _material(Vector2i(level, clampi(roundi(gain * 255.0), 0, 255)))

static func set_reduced_effects(value: bool) -> void:
	reduced = value
	for key: Vector2i in materials:
		_configure(key)

static func _configure(key: Vector2i) -> void:
	var level := key.x
	var material := materials[key]
	material.set_shader_parameter(&"width", [0.95, 2.2, 3.55][level] if reduced else [1.04, 2.65, 4.25][level])
	material.set_shader_parameter(&"halo", 0.12 if reduced else 1.0)
