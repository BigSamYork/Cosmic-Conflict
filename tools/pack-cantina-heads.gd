extends SceneTree
## Convert the offline sculptor's planar float arrays to native blend shapes.
const Face := preload("res://scripts/cantina_face.gd")

func _initialize() -> void:
	var folder := OS.get_cmdline_user_args()[0]
	for sector in SectorCatalog.AVAILABLE:
		for role in 4:
			var source := folder.path_join("%s_%d.bin" % [sector, role])
			var file := FileAccess.open(source, FileAccess.READ)
			if file == null:
				push_error("Missing sculpt: " + source)
				quit(1)
				return
			var count := file.get_32()
			var indices := file.get_32()
			var mesh := ArrayMesh.new()
			# Godot packs each normal as a unit direction. A tiny normal delta
			# would become a full-strength lighting change on a moving cheek.
			mesh.blend_shape_mode = Mesh.BLEND_SHAPE_MODE_NORMALIZED
			var rest := []
			rest.resize(Mesh.ARRAY_MAX)
			rest[Mesh.ARRAY_VERTEX] = _vectors(file, count)
			rest[Mesh.ARRAY_NORMAL] = _vectors(file, count)
			var coords := _vectors(file, count)
			var uv := PackedVector2Array()
			var parts := PackedVector2Array()
			for point in coords:
				uv.append(Vector2(point.x, point.y))
				parts.append(Vector2(minf(5., point.z), maxf(0., point.z - 5.)))
			rest[Mesh.ARRAY_TEX_UV] = uv
			rest[Mesh.ARRAY_TEX_UV2] = parts
			if sector == "xylo" and role == 2:
				var bones := PackedInt32Array()
				var weights := PackedFloat32Array()
				for i in count:
					var part := parts[i]
					var span := part.y * 15.
					var primary := floori(span)
					var fraction := span - primary
					bones.append_array([primary, mini(primary + 1, 15), 0, 0])
					weights.append_array([1. - fraction, fraction, 0., 0.])
					if part.y == 1.:
						var at: Vector3 = rest[Mesh.ARRAY_VERTEX][i] * 880.
						parts[i] = Vector2(7. + at.x / 20., 2. + (at.y + 17.) / 20.)
				rest[Mesh.ARRAY_TEX_UV2] = parts
				rest[Mesh.ARRAY_BONES] = bones
				rest[Mesh.ARRAY_WEIGHTS] = weights
			var targets: Array[Array] = []
			for channel in Face.Channel.keys():
				mesh.add_blend_shape(channel)
				var target := []
				target.resize(Mesh.ARRAY_MAX)
				target[Mesh.ARRAY_VERTEX] = _vectors(file, count, rest[Mesh.ARRAY_VERTEX])
				target[Mesh.ARRAY_NORMAL] = _vectors(file, count, rest[Mesh.ARRAY_NORMAL])
				targets.append(target)
			rest[Mesh.ARRAY_INDEX] = file.get_buffer(indices * 4).to_int32_array()
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, rest, targets)
			var path := "res://assets/frontier/%s/head_%d.res" % [sector, role]
			if mesh.get_surface_count() != 1 or ResourceSaver.save(mesh, path, ResourceSaver.FLAG_COMPRESS) != OK:
				push_error("Cannot save " + path)
				quit(1)
				return
		print("Packed ", sector)
	quit()

func _vectors(file: FileAccess, count: int, base := PackedVector3Array()) -> PackedVector3Array:
	var values := file.get_buffer(12 * count).to_float32_array()
	var result := PackedVector3Array()
	result.resize(count)
	for i in count:
		result[i] = Vector3(values[i], values[count + i], values[2 * count + i])
		if not base.is_empty():
			result[i] += base[i]
	return result
