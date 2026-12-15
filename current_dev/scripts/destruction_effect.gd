class_name DestructionEffect
extends Node3D

signal fracture_requested
const DURATION := 4.0
var source: Node3D
var age := 0.0
var size := 20.0
var fired := false
var reduced := false
var orbital := false
var plume := MultiMeshInstance3D.new()
static var smoke_shader := preload("res://shaders/blast_cloud.gdshader")
static var cloud_material := ShaderMaterial.new()
static var blood_material := ShaderMaterial.new()
var wound: BossPart
static var sprite := QuadMesh.new()

func _ready() -> void:
	var particles := MultiMesh.new()
	particles.transform_format = MultiMesh.TRANSFORM_3D
	particles.use_custom_data = true
	particles.mesh = sprite
	particles.instance_count = 18 if reduced else (110 if VectorArt.graphics_quality >= 2 else 55)
	particles.custom_aabb = AABB(Vector3.ONE * -size * 4, Vector3.ONE * size * 8)
	# Give each family its own spherical sample sequence. Previously the
	# direction was 1 - family, putting every spark in the same sector.
	const FAMILIES := [0, 1, 2, 1, 0, 1, 2]
	var counts := [0, 0, 0]
	for i in range(particles.instance_count):
		var family: int = FAMILIES[i % FAMILIES.size()]
		var n: int = counts[family]
		counts[family] += 1
		var azimuth := fmod(n * 0.618034 + 0.28 * family, 1.0)
		var latitude := fmod(n * 0.414214 + 0.74 - 0.13 * family, 1.0)
		var delay := fmod(i * 0.754878, 1.0)
		particles.set_instance_transform(i, Transform3D.IDENTITY)
		particles.set_instance_custom_data(i, Color(family * 0.5, azimuth, latitude, delay))
	if cloud_material.shader == null:
		cloud_material.shader = smoke_shader
		blood_material.shader = preload("res://shaders/blood_rupture.gdshader")
	plume.multimesh = particles
	if source is BossEncounter:
		orbital = source.orbital
		if source.core.biological:
			wound = source.core
	elif source is BossPart:
		orbital = source.orbital
		if source.biological:
			wound = source
	plume.material_override = blood_material if wound != null else cloud_material
	plume.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(plume)
	plume.set_instance_shader_parameter(&"radius", size)
	plume.set_instance_shader_parameter(&"orbital", orbital)
	advance(0)
	if wound != null:
		var axis := global_basis.inverse() * wound.global_basis * wound.last_blood_normal
		plume.set_instance_shader_parameter(&"jet_axis", axis.normalized() if not axis.is_zero_approx() else Vector3.BACK)
		if source is BossEncounter:
			plume.set_instance_shader_parameter(&"whole_body", true)
			plume.set_instance_shader_parameter(&"tear_a", _tear(source, -0.29, 0.13))
			plume.set_instance_shader_parameter(&"tear_b", _tear(source, 0.33, -0.064))

# Secondary ruptures follow the rolling hide. Anchor each to the outer
# surface of the body, not to empty space around the smaller exposed core.
func _tear(host: BossEncounter, x: float, y: float) -> Vector3:
	var center := host.model.to_local(global_position)
	var point := center + Vector3(x, y, 0.0) * size
	var hit := host._hull_surface(point + Vector3.BACK * size, point + Vector3.FORWARD * size * 2.5)
	return to_local(host.model.to_global(hit)) / size if hit.is_finite() else Vector3.ZERO

func advance(delta: float) -> void:
	age += delta
	if is_instance_valid(source) and age < 1.7:
		global_transform = source.model.global_transform if source is BossEncounter else source.global_transform
		if is_instance_valid(wound):
			global_position = wound.to_global(wound.last_blood_contact) if wound.last_blood_contact.is_finite() else wound.aim_point()
	plume.set_instance_shader_parameter(&"age", age)
	if age > 1.2 and not fired:
		fired = true
		fracture_requested.emit()

func complete() -> bool:
	return age >= DURATION
