extends SceneTree
## Export only the animated head surfaces and millinery in skull-local metres.
const Gear := preload("res://scripts/cantina_headgear.gd")

func _initialize() -> void:
	var folder := OS.get_cmdline_user_args()[0]
	for sector in SectorCatalog.AVAILABLE:
		for role in 4:
			var mesh: ArrayMesh = load("res://assets/frontier/%s/head_%d.res" % [sector, role])
			var file := FileAccess.open(folder.path_join("%s_%d.bin" % [sector, role]), FileAccess.WRITE)
			if file == null:
				push_error("Cannot write portrait geometry to " + folder)
				quit(1)
				return
			var head := mesh.surface_get_arrays(0)
			var points: PackedVector3Array = head[Mesh.ARRAY_VERTEX]
			var indices: PackedInt32Array = head[Mesh.ARRAY_INDEX]
			file.store_32(points.size())
			file.store_32(indices.size())
			for channel in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_TEX_UV2, Mesh.ARRAY_INDEX]:
				file.store_buffer(head[channel].to_byte_array())
			var mount := BoneAttachment3D.new()
			Gear.fit(mount, role, sector, null)
			var hat := mount.get_child(0) as MeshInstance3D
			var faces := hat.mesh.get_faces()
			file.store_32(faces.size())
			file.store_buffer((hat.transform * faces).to_byte_array())
			mount.free()
			file.close()
		print("Portrait geometry: ", sector)
	quit()
