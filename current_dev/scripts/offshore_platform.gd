class_name OffshorePlatform
extends StaticBody3D

const SIGNAL := preload("res://shaders/lighthouse_beam.gdshader")
static var beam_slice := QuadMesh.new()

class FogSignal extends MeshInstance3D:
	func _process(_delta: float) -> void:
		var environment := get_world_3d().environment
		var fog := environment.fog_density if environment and environment.fog_enabled else 0.0
		# During descent the arrival system temporarily substitutes a curved
		# material. Keep its density in sync with the air around the camera.
		var material := material_override as ShaderMaterial
		material.set_shader_parameter("extinction", fog)
		visible = fog > 0.00016


# A streamed rig owns its collider and renderer; cached meshes stay shared.
func configure(mesh: Mesh, pose: Transform3D) -> void:
	transform = pose
	collision_layer = 1
	collision_mask = 0
	var deck := MeshInstance3D.new()
	deck.mesh = mesh
	deck.material_override = FleetArt.scenery
	deck.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(deck)
	var collider := CollisionShape3D.new()
	collider.shape = mesh.get_meta("ground_cover")
	add_child(collider)
	add_to_group(&"offshore_platforms")
	if mesh == FleetArt.mesh_for("thalassa_lighthouse", "ground"):
		var material := ShaderMaterial.new()
		material.shader = SIGNAL
		var signal_beam := FogSignal.new()
		signal_beam.mesh = beam_slice
		signal_beam.material_override = material
		signal_beam.position = Vector3.UP * 23.53
		signal_beam.custom_aabb = AABB(Vector3(-56, -6, -56), Vector3(112, 12, 112))
		signal_beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(signal_beam)
