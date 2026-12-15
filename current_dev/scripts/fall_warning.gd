extends Node3D

# The marker is parented to the falling piece, but the projection, loose
# debris and stirred powder stay fixed to the same patch of terrain.
const Deposit := preload("res://scripts/field_deposit.gd")
const Impact := preload("res://scripts/surface_impact.gd")
const FROST := preload("res://shaders/frontier_hazard_material.gdshader")
const SAND := preload("res://shaders/igneous_splinter.gdshader")
const MIST := preload("res://shaders/frontier_hazard_dust.gdshader")
const FRAGMENTS := 34
const PUFFS := 11
var footprint: MeshInstance3D
var flakes: MultiMesh
var powder: MultiMesh
var vapor := ShaderMaterial.new()
var frozen: bool
var phase: float
var scatter := PackedVector3Array()
var grain := PackedFloat32Array()
var updraft := PackedVector3Array()

static func _silhouette(model: Node3D) -> PackedVector2Array:
	var block := model.get_child(0) as MeshInstance3D
	var mesh := block.mesh
	if not mesh.has_meta(&"projected_drop"):
		var vertices: PackedVector3Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		var footprint_points := PackedVector2Array()
		for vertex in vertices:
			var p := model.transform * (block.transform * vertex)
			footprint_points.append(Vector2(p.x, p.z))
		mesh.set_meta(&"projected_drop", Geometry2D.convex_hull(footprint_points))
	return mesh.get_meta(&"projected_drop")

func _init(model: Node3D, radius: float, kind: int, seed_value: int, floor_at: Callable) -> void:
	frozen = kind == Deposit.Kind.CALVING
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value ^ 12391
	phase = rng.randf() * TAU
	footprint = Deposit.footprint(radius, floor_at, kind, phase, _silhouette(model))
	add_child(footprint)
	var ink := ShaderMaterial.new()
	ink.shader = FROST if frozen else SAND
	if frozen:
		ink.set_shader_parameter("ice", true)
		ink.set_shader_parameter("debris", true)
	flakes = _batch(Impact.chip(), ink, FRAGMENTS)
	vapor.shader = MIST
	vapor.set_shader_parameter("terrain", true)
	powder = _batch(QuadMesh.new(), vapor, PUFFS)
	for i in FRAGMENTS:
		var angle := phase + i * 2.39996 + rng.randf_range(-0.13, 0.13)
		var distance := radius * rng.randf_range(0.23, 0.914)
		var point := Vector3(cos(angle), 0.0, sin(angle)) * distance
		point.y = floor_at.call(point)
		scatter.append(point)
		grain.append(rng.randf_range(0.081, 0.248))
		if i < PUFFS:
			var start := point * 0.84
			start.y = floor_at.call(start)
			updraft.append(start)

func _batch(mesh: Mesh, material: Material, count: int) -> MultiMesh:
	var batch := MultiMesh.new()
	batch.transform_format = MultiMesh.TRANSFORM_3D
	batch.mesh = mesh
	batch.use_colors = true
	batch.use_custom_data = material == vapor
	batch.instance_count = count
	batch.custom_aabb = AABB(Vector3(-5.3, -4.03, -5.3), Vector3(10.6, 43.0, 10.6))
	var view := MultiMeshInstance3D.new()
	view.multimesh = batch
	view.material_override = material
	view.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(view)
	return batch

func advance(age: float, height: float, drop_height: float, gravity: float) -> void:
	var closing := 1.0 - clampf(height / drop_height, 0.0, 1.0)
	var pulse := 0.079 * sin(age * 7.13) + 0.036 * sin(age * 11.89 + phase)
	Deposit.illuminate(footprint, 1.016 + pulse + 0.226 * closing)
	footprint.material_override.set_shader_parameter("proximity", closing)
	flakes.visible_instance_count = 17 if PrimaryArt.reduced else FRAGMENTS
	for i in flakes.visible_instance_count:
		var seed := fmod(i * 0.37131, 1.0)
		var radius := grain[i]
		var place := scatter[i]
		var delay := seed * 1.84
		var elapsed := maxf(0.0, age - delay)
		var contact := sqrt(2.0 * (drop_height - place.y) / gravity)
		var t := minf(elapsed, contact)
		if i % 3 == 0:
			# Old chips on the ground precede the flakes shed by the fresh crack.
			t = contact
		elif age <= delay:
			radius = 0.001
		place.y = maxf(place.y, drop_height - 0.5 * gravity * t * t) + radius * 0.29
		var spin := Basis.from_euler(Vector3(i * 1.751 + t * 6.7, t * 3.91, phase + i * 3.23 + t * 5.7))
		var shape := Vector3(0.73, 0.391, 1.617) if frozen else Vector3(0.769, 0.946, 1.291)
		var tint := Color("#73afcb").lerp(Color("#bdd8e7"), seed) if frozen else Color("#694128").lerp(Color("#bd8858"), seed)
		tint.a = 0.0 if not frozen else 1.0
		flakes.set_instance_transform(i, Transform3D(spin.scaled_local(shape * radius), place))
		flakes.set_instance_color(i, tint)

	vapor.set_shader_parameter("elapsed", age)
	powder.visible_instance_count = 6 if PrimaryArt.reduced else PUFFS
	for i in powder.visible_instance_count:
		var seed := fmod(i * 0.618034, 1.0)
		var t := fmod(age * (0.829 + 0.381 * seed) + seed, 1.0)
		var lift := 0.19 + t * (0.46 + closing * 0.56)
		var at := updraft[i] + Vector3(0.821 * t * t, lift, t * 0.221)
		var size := Vector3(0.562 + 0.516 * t, 0.218 + 0.296 * t, 0.61 + seed * 0.26)
		var tint := Color("#b4d4e6") if frozen else Color("#ba8551")
		tint.a = (0.163 + 0.131 * smoothstep(1.5, 2.15, age) + 0.267 * closing) * sin(t * PI)
		powder.set_instance_transform(i, Transform3D(Basis.from_scale(size), at))
		powder.set_instance_custom_data(i, Color(lift, 0, 0))
		powder.set_instance_color(i, tint)
