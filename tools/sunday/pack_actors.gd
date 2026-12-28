extends SceneTree
## Convert bake_actors.py output to portable, compressed native scenes.
const ROOT := "res://assets/sunday"
const FINISH := preload("res://shaders/sunday_actor.gdshader")
const NECK := Vector3(0, .62, 0)

func _initialize() -> void:
	var folder := OS.get_cmdline_user_args()[0]
	if DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(ROOT)) != OK:
		push_error("Cannot create actor directory")
		quit(1)
		return
	for key in ["rill", "jo", "sol", "nell", "ilex"]:
		if not pack_actor(key, folder.path_join(key + ".bin")):
			push_error("Cannot pack actor: " + key)
			quit(1)
			return
	quit()

func pivot(part: String, center: Vector3) -> Vector3:
	var side := signf(center.x)
	match part:
		"Body": return Vector3.ZERO
		"Head", "Trunk": return NECK
		"Feel0", "Feel1": return Vector3(side * .067, 1.19, -.065)
		"Jaw0", "Jaw1": return Vector3(side * .085, .835, -.21)
		"Ear0", "Ear1": return Vector3(side * .225, .953, .02)
		"Fin0", "Fin1": return Vector3(side * .33, 1.02, 0.)
	if part.begins_with("Arm"):
		return Vector3(side * .426, .22 + floorf(part.right(1).to_float() * .5) * .094, .146)
	return center

func pack_actor(key: String, path: String) -> bool:
	var input := FileAccess.open(path, FileAccess.READ)
	if not input:
		return false
	var actor := Node3D.new()
	actor.name = key
	var material := ShaderMaterial.new()
	material.shader = FINISH
	var head := MeshInstance3D.new()
	head.name = "Head"
	actor.add_child(head)
	head.owner = actor
	for group in input.get_32():
		var part := input.get_pascal_string()
		var count := input.get_32()
		var size := input.get_32()
		var shapes := input.get_32()
		var mesh := ArrayMesh.new()
		mesh.blend_shape_mode = Mesh.BLEND_SHAPE_MODE_NORMALIZED
		var rest := []
		var targets: Array[Array] = []
		var origin := Vector3.ZERO
		for frame in shapes + 1:
			var arrays := []
			arrays.resize(Mesh.ARRAY_MAX)
			var points := input.get_buffer(count * 12).to_vector3_array()
			if frame == 0:
				var bounds := AABB(points[0], Vector3.ZERO)
				for point in points:
					bounds = bounds.expand(point)
				origin = pivot(part, bounds.get_center())
				rest = arrays
			else:
				mesh.add_blend_shape("Pose%d" % frame)
				targets.append(arrays)
			for i in count:
				points[i] -= origin
			arrays[Mesh.ARRAY_VERTEX] = points
			arrays[Mesh.ARRAY_NORMAL] = input.get_buffer(count * 12).to_vector3_array()
		var data := input.get_buffer(count * 24).to_float32_array()
		var pigments := PackedColorArray()
		var surface := PackedVector2Array()
		for i in range(0, data.size(), 6):
			pigments.append(Color(data[i], data[i+1], data[i+2], data[i+3]))
			surface.append(Vector2(data[i+4], data[i+5]))
		rest[Mesh.ARRAY_COLOR] = pigments
		rest[Mesh.ARRAY_TEX_UV] = surface
		rest[Mesh.ARRAY_INDEX] = input.get_buffer(size * 4).to_int32_array()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, rest, targets)
		if mesh.get_surface_count() != 1:
			actor.free()
			return false
		var node := head if part == "Head" else MeshInstance3D.new()
		var on_face := part not in ["Body", "Head", "Token"] and not part.begins_with("Arm")
		if node != head:
			node.name = part
			(head if on_face else actor).add_child(node)
			node.owner = actor
		node.position = origin - NECK if on_face else origin
		node.mesh = mesh
		node.material_override = material
		if shapes:
			node.extra_cull_margin = .6
	var packed := PackedScene.new()
	var valid := input.get_position() == input.get_length() and packed.pack(actor) == OK
	actor.free()
	var target := ROOT.path_join(key + ".scn")
	return valid and ResourceSaver.save(packed, target, ResourceSaver.FLAG_COMPRESS) == OK
