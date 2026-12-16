extends Node3D

# All vertical distances are fractions of the gameplay height. The parent
# owns the start, end and elevation of an active eruption.
enum Medium { FIRE, FROST, ACID, SPORES }
const SHEETS := preload("res://shaders/eruption_sheet.gdshader")
const SPRAY := preload("res://shaders/eruption_spray.gdshader")
const MIST := preload("res://shaders/eruption_mist.gdshader")
const FRAGMENTS := preload("res://shaders/eruption_fragments.gdshader")
const Art := preload("res://scripts/industrial_art.gd")
const Stone := preload("res://scripts/impact_stone.gd")
const PORES: Array[Vector3] = [
	Vector3(-0.21, 0, 0.16), Vector3(1.61, 0, -0.42), Vector3(-1.18, 0, -1.39),
	Vector3(-1.91, 0, 1.02), Vector3(0.65, 0, 1.91)
]
static var shard: Mesh
static var husk: Mesh
static var ribbon: PlaneMesh
static var sprite: QuadMesh
var batches: Array[MultiMeshInstance3D] = []
var medium: int

func _init(kind: Medium) -> void:
	medium = kind
	if kind == Medium.FIRE or kind == Medium.ACID:
		if ribbon == null:
			ribbon = PlaneMesh.new()
			ribbon.subdivide_depth = 21
			ribbon.subdivide_width = 2
		_emit(ribbon, SHEETS, 13 if kind == Medium.FIRE else 11)
	if sprite == null:
		sprite = QuadMesh.new()
	if kind == Medium.FIRE or kind == Medium.ACID:
		_emit(sprite, SPRAY, 88 if kind == Medium.FIRE else 112)
	else:
		var frost := kind == Medium.FROST
		_emit(sprite, MIST, 48 if frost else 31)
		if frost and shard == null:
			var art := Art.new()
			Stone.chip(art, Vector3.ZERO, Vector3(0.139, 0.53, 0.091), Basis.IDENTITY, Color.WHITE, 7.32)
			shard = art.mesh()
		elif not frost and husk == null:
			var art := Art.new()
			art.oval(Vector3.ZERO, Vector3(0.068, 0.114, 0.05), Color.WHITE, Art.PAINT, Basis.IDENTITY, 6, 4)
			for side: float in [-1.0, 1.0]:
				var point := Vector3(0.03 * side, 0.072, 0.0)
				art.rod(point, point + Vector3(0.089 * side, 0.132, 0.02), 0.015, Color.WHITE, Art.PAINT, 4, 0.003)
			husk = art.mesh()
		_emit(shard if frost else husk, FRAGMENTS, 56 if frost else 93)
	advance(0.0)

func _emit(shape: Mesh, shader: Shader, count: int) -> void:
	var pack := MultiMesh.new()
	pack.transform_format = MultiMesh.TRANSFORM_3D
	pack.mesh = shape
	pack.use_custom_data = true
	pack.instance_count = count
	for i in count:
		# Every liquid strand, drop and pollen cluster belongs to a pore on
		# the ground mesh. Three seeds share each cloud's path through the air.
		var id := floori(i / 3.0) if medium == Medium.SPORES and shader == FRAGMENTS else i
		var mouth := PORES[id % PORES.size()] if medium == Medium.ACID or medium == Medium.SPORES else Vector3.ZERO
		pack.set_instance_transform(i, Transform3D(Basis.IDENTITY, mouth))
		pack.set_instance_custom_data(i, Color(fmod(id * 0.618034, 1.0), fmod(id * 0.4572, 1.0),
			fmod(id * 0.2173 + 0.341, 1.0), fmod(id * 0.7139, 1.0)))
	pack.custom_aabb = AABB(Vector3(-6, -0.15, -6), Vector3(12, 1.5, 12))
	var ink := ShaderMaterial.new()
	ink.shader = shader
	if shader == FRAGMENTS:
		ink.render_priority = 1
	ink.set_shader_parameter(&"medium", medium)
	var draw := MultiMeshInstance3D.new()
	draw.multimesh = pack
	draw.material_override = ink
	draw.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(draw)
	batches.append(draw)

func advance(age: float) -> void:
	for draw in batches:
		draw.material_override.set_shader_parameter(&"elapsed", age)
		var count := draw.multimesh.instance_count
		draw.multimesh.visible_instance_count = ceili(count * 0.54) if PrimaryArt.reduced else count
