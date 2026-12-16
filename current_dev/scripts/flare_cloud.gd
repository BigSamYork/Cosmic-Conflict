class_name FlareCloud
extends Node3D

const DURATION: float = 2.2
const RANGE: float = 110.0
const MAX_DIVERTED: int = 4
const HEADS := 8
static var sprites: MultiMesh
static var material := ShaderMaterial.new()
var age: float = 0.0
var carrier_velocity: Vector3
var spray := MultiMeshInstance3D.new()

func _ready() -> void:
	if sprites == null:
		material.shader = preload("res://shaders/flare_cloud.gdshader")
		sprites = MultiMesh.new()
		sprites.transform_format = MultiMesh.TRANSFORM_3D
		sprites.use_custom_data = true
		sprites.mesh = QuadMesh.new()
		sprites.instance_count = HEADS * 10
		sprites.custom_aabb = AABB(Vector3(-23, -15, -28), Vector3(46, 21, 24))
		# Heads first, then trailing gas and small cooling flecks.
		for i in sprites.instance_count:
			var head := i % HEADS
			var part := floorf(float(i) / HEADS)
			var side := -1.0 if head % 2 == 0 else 1.0
			sprites.set_instance_transform(i, Transform3D.IDENTITY)
			sprites.set_instance_custom_data(i, Color(side, head, part, fmod(0.618 * i, 1.0)))
	spray.multimesh = sprites
	spray.material_override = material
	spray.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(spray)
	advance(0.0)

func advance(delta: float) -> void:
	age += delta
	global_position += carrier_velocity * delta
	spray.set_instance_shader_parameter(&"release", Vector2(age, age / DURATION))
	spray.set_instance_shader_parameter(&"reduced", PrimaryArt.reduced)

func complete() -> bool:
	return age >= DURATION
