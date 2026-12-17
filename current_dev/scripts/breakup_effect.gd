class_name BreakupEffect
extends Node3D

var pieces: Array[Dictionary] = []
var age: float = 0.0
var lifetime: float = 1.6
var orbital := false
var solid_instances: MultiMeshInstance3D
var line_instances: MultiMeshInstance3D
static var solid_mesh: Mesh
static var solid_material: Material
static var line_mesh: Mesh
static var cut_material: StandardMaterial3D
static var hull_material := ShaderMaterial.new()

func build(source: Node3D, destroyed: bool, _tint: Color, maximum_pieces: int = 96, duration: float = 2.6, force: float = 5.0) -> void:
	global_position = source.global_position
	var surfaces: Array[Dictionary] = []
	_collect(source, surfaces)
	var triangle_count: int = 0
	var chip := 0
	var shaded := false
	for surface in surfaces:
		shaded = shaded or surface["node"].material_override is ShaderMaterial
		if not destroyed and source is RangeTarget and source.scar_surface == surface["node"]:
			if source.scar_face >= 0 and source.scar_face * 3 < surface["indices"].size():
				chip = triangle_count + source.scar_face
		triangle_count += surface["indices"].size() / 3
	var scaled_max: int = maximum_pieces
	# Large collapses have their own budgets. Scale those too: every shard
	# updates both a painted face and a cut edge on every physics tick.
	if VectorArt.graphics_quality == 0:
		scaled_max = mini(144, ceili(maximum_pieces * 0.22))
	elif VectorArt.graphics_quality == 1 and maximum_pieces > 96:
		scaled_max = mini(512, ceili(maximum_pieces * 0.68))
	elif VectorArt.graphics_quality == 2 and maximum_pieces == 96:
		scaled_max = 216
	var count: int = mini(scaled_max if destroyed else 1, triangle_count)
	lifetime = duration if destroyed else 0.65
	_prepare_meshes()
	solid_instances = _instances(solid_mesh, hull_material if shaded else solid_material, count)
	line_instances = _instances(line_mesh, cut_material, count)
	var stride := maxi(1, triangle_count / maxi(count, 1)) if destroyed else 1
	for i in range(count):
		var face: Dictionary = _triangle(surfaces, int(float(i) * triangle_count / count) if destroyed else chip, stride)
		var triangle: PackedVector3Array = face["vertices"]
		var center: Vector3 = (triangle[0] + triangle[1] + triangle[2]) / 3.0
		# Godot imports clockwise faces. Keep the original cap outside.
		var edge_a: Vector3 = triangle[2] - triangle[0]
		var edge_b: Vector3 = triangle[1] - triangle[0]
		var normal := edge_a.cross(edge_b).normalized()
		var short_edge := minf(edge_a.length(), minf(edge_b.length(), edge_a.distance_to(edge_b)))
		var thickness := clampf(short_edge * 0.134, 0.008, 0.35)
		var transform := Transform3D(Basis(edge_a, edge_b, normal * thickness), center - global_position)
		var outward: Vector3 = (center - global_position + Vector3(cos(i * 2.4), 0.7, sin(i * 2.4))).normalized()
		var spin := Vector3(cos(i * 2.399), sin(i * 2.399), 0.84 * sin(1.79 * i - 0.63))
		spin *= (1.05 + 1.42 * fmod(i * 0.4142 + 0.31, 1.0)) / sqrt(1.0 + short_edge)
		pieces.append({"transform": transform, "velocity": outward * (force + (i % 7) * 0.8), "spin": spin, "opacity": 1.0,
			"color": face["color"], "edge_color": face["edge_color"]})
		_upload(i, transform)

# Each fragment keeps the original painted triangle. A narrower back, a
# buckled ridge and two bands of raw metal give the torn side real depth.
# Both MultiMeshes share one unit profile, including on large tower collapses.
static func _prepare_meshes() -> void:
	if solid_mesh != null:
		return
	var corner := Vector3(-1.0 / 3.0, -1.0 / 3.0, 0)
	var corners := PackedVector3Array([corner, corner + Vector3.RIGHT, corner + Vector3.UP])
	var face := PackedVector3Array()
	var ridge := PackedVector3Array()
	var back := PackedVector3Array()
	var indices := PackedInt32Array()
	# Clip the pointed ends and leave a recessed tear along each source
	# edge. The entire folded profile fits inside the selected triangle.
	for i in range(3):
		var a := corners[i]
		var b := corners[(i + 1) % 3]
		var gap := 0.27 + i * 0.14
		face.append(a.lerp(b, 0.046 + i * 0.029))
		face.append(a.lerp(b, gap))
		face.append(a.lerp(b, gap + 0.061) * (0.61 + i * 0.08))
		face.append(a.lerp(b, gap + 0.16) * 0.95)
		face.append(a.lerp(b, 0.79 + 0.046 * i))
	var count := face.size()
	for i in count:
		var curl := fmod(i * 0.618034 + 0.3, 1.0)
		ridge.append(face[i] * (0.79 + 0.21 * curl) + Vector3.FORWARD * (0.25 + curl * 0.46))
		back.append(face[i] * 0.84 + Vector3.FORWARD)
		var j := (i + 1) % count
		indices.append_array(PackedInt32Array([count * 2, j, i, count * 2 + 1, count + i, count + j]))
	var vertices := face + back + PackedVector3Array([Vector3.ZERO, Vector3.FORWARD])
	var caps := VectorArt.solid(vertices, indices, Color.WHITE)
	solid_mesh = caps.mesh
	var paint := caps.material_override.duplicate() as StandardMaterial3D
	paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	paint.cull_mode = BaseMaterial3D.CULL_BACK
	paint.vertex_color_use_as_albedo = true
	solid_material = paint
	hull_material.shader = preload("res://shaders/debris_skin.gdshader")
	caps.free()
	var wall := SurfaceTool.new()
	wall.begin(Mesh.PRIMITIVE_TRIANGLES)
	wall.set_smooth_group(-1)
	for i in count:
		var j := (i + 1) % count
		wall.set_color(Color("#9ca0a5"))
		for point in [face[i], face[j], ridge[j], face[i], ridge[j], ridge[i]]:
			wall.add_vertex(point)
		wall.set_color(Color("#4e5358"))
		for point in [back[i], ridge[j], back[j], back[i], ridge[i], ridge[j]]:
			wall.add_vertex(point)
	wall.generate_normals()
	line_mesh = wall.commit()
	cut_material = paint.duplicate()
	cut_material.shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL
	cut_material.roughness = 0.64
	cut_material.metallic = 0.39

func _instances(mesh: Mesh, material: Material, count: int) -> MultiMeshInstance3D:
	var instances := MultiMesh.new()
	instances.transform_format = MultiMesh.TRANSFORM_3D
	instances.use_colors = true
	instances.mesh = mesh
	instances.instance_count = count
	var node := MultiMeshInstance3D.new()
	node.multimesh = instances
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.extra_cull_margin = 2.0
	add_child(node)
	return node

func _upload(index: int, transform: Transform3D, opacity: float = 1.0) -> void:
	solid_instances.multimesh.set_instance_transform(index, transform)
	line_instances.multimesh.set_instance_transform(index, transform)
	if age > 0.0 and opacity == 1.0:
		return
	var fill: Color = pieces[index]["color"]
	var edge: Color = pieces[index]["edge_color"]
	solid_instances.multimesh.set_instance_color(index, Color(fill, fill.a * opacity))
	line_instances.multimesh.set_instance_color(index, Color(edge, edge.a * opacity))

func _collect(node: Node3D, output: Array[Dictionary]) -> void:
	if node is MeshInstance3D and node.mesh != null and node.mesh.has_meta("fragment_vertices"):
		output.append({"node": node, "vertices": node.mesh.get_meta("fragment_vertices"), "indices": node.mesh.get_meta("fragment_indices"), "transform": node.global_transform,
			"colors": node.mesh.get_meta("fragment_colors", PackedColorArray()), "base_color": node.material_override.albedo_color if node.material_override is StandardMaterial3D else Color.WHITE,
			"edge_colors": node.mesh.get_meta("fragment_edge_colors", PackedColorArray())})
	for child in node.get_children():
		if child is RangeTarget and child.destroyed:
			continue
		if child is Node3D and child.visible:
			_collect(child, output)

func _triangle(surfaces: Array[Dictionary], index: int, stride := 1) -> Dictionary:
	for surface in surfaces:
		var indices: PackedInt32Array = surface["indices"]
		var count: int = indices.size() / 3
		if index < count:
			var vertices: PackedVector3Array = surface["vertices"]
			var transform: Transform3D = surface["transform"]
			# A dense model has many tiny fastener and panel-edge triangles.
			# Test a bounded subset of the current interval for a legible intact
			# plate, never changing the triangle selected on a single impact.
			if stride > 1:
				var width := mini(stride, count - index)
				var samples := mini(6, width)
				var first := index
				var largest := -1.0
				for i in samples:
					var candidate := first + i * width / samples
					var corner := vertices[indices[candidate * 3]]
					var a := transform.basis * (vertices[indices[candidate * 3 + 1]] - corner)
					var b := transform.basis * (vertices[indices[candidate * 3 + 2]] - corner)
					var area := a.cross(b).length_squared()
					if area > largest:
						largest = area
						index = candidate
			var colors: PackedColorArray = surface["colors"]
			var tint: Color = surface["base_color"]
			if not colors.is_empty():
				tint *= (colors[indices[index * 3]] + colors[indices[index * 3 + 1]] + colors[indices[index * 3 + 2]]) / 3.0
			var edge_colors: PackedColorArray = surface["edge_colors"]
			return {"vertices": PackedVector3Array([transform * vertices[indices[index * 3]], transform * vertices[indices[index * 3 + 1]], transform * vertices[indices[index * 3 + 2]]]),
				"color": tint, "edge_color": edge_colors[index] if not edge_colors.is_empty() else tint}
		index -= count
	assert(false, "Breakup triangle is outside its source geometry.")
	return {}

func advance(delta: float) -> void:
	age += delta
	for i in range(pieces.size()):
		if not orbital:
			pieces[i]["velocity"] += Vector3.DOWN * delta * 2.5
		var transform: Transform3D = pieces[i]["transform"]
		transform.origin += pieces[i]["velocity"] * delta
		transform.basis = Basis.from_euler(pieces[i]["spin"] * delta) * transform.basis
		pieces[i]["transform"] = transform
		var fade_start: float = lifetime * (0.25 + (i % 5) * 0.03)
		var opacity: float = 1.0 - smoothstep(fade_start, lifetime, age)
		pieces[i]["opacity"] = opacity
		_upload(i, transform, opacity)

func complete() -> bool:
	return age >= lifetime
