class_name SurfaceRig
extends RefCounted

static var rigid_bone_cache: Dictionary = {}

# Each rigid part needs its own local coordinates for triplanar wear.
# Keep a conventional skinned mesh if the source ever uses blended weights.
static func _extract_rigid_parts(id: String, skel: Skeleton3D, surface: MeshInstance3D) -> Array[Dictionary]:
	if rigid_bone_cache.has(id):
		return rigid_bone_cache[id]
	var parts: Array[Dictionary] = []
	var mesh := surface.mesh
	var skin := surface.skin
	if skin == null or mesh.get_surface_count() != 1:
		return parts
	var arrays := mesh.surface_get_arrays(0)
	var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var norms: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var uvs: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	var cols: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
	var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
	var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
	var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	if verts.is_empty() or bones.is_empty() or indices.is_empty():
		return parts
	var stride := bones.size() / verts.size()
	var v_bind := PackedInt32Array()
	v_bind.resize(verts.size())
	for vi in range(verts.size()):
		var base := vi * stride
		var slot := base
		while slot < base + stride and weights[slot] < 0.9999:
			slot += 1
		if slot == base + stride:
			return parts
		v_bind[vi] = bones[slot]

	# Grow reference arrays in place. Copying a packed buffer out of a
	# dictionary before each append duplicates all prior faces of that part.
	var tri_groups: Array[Array] = []
	for slot in skin.get_bind_count():
		var group: Array[int] = []
		tri_groups.append(group)
	for i in range(0, indices.size(), 3):
		var b_slot := v_bind[indices[i]]
		if v_bind[indices[i + 1]] != b_slot or v_bind[indices[i + 2]] != b_slot:
			return parts
		var group: Array[int] = tri_groups[b_slot]
		group.append(indices[i])
		group.append(indices[i + 1])
		group.append(indices[i + 2])

	var remap := PackedInt32Array()
	remap.resize(verts.size())
	remap.fill(-1)
	for b_slot in tri_groups.size():
		var src_tris: Array[int] = tri_groups[b_slot]
		if src_tris.is_empty():
			continue
		var bone_idx := skin.get_bind_bone(b_slot)
		var b_name := skin.get_bind_name(b_slot)
		if bone_idx < 0 and not b_name.is_empty():
			bone_idx = skel.find_bone(b_name)
		if bone_idx < 0:
			parts.clear()
			return parts
		var bone_label := skel.get_bone_name(bone_idx)
		var bind_xform := skin.get_bind_pose(b_slot)
		var nrm_basis := bind_xform.basis.inverse().transposed()
		var p_verts := PackedVector3Array()
		var p_norms := PackedVector3Array()
		var p_uvs := PackedVector2Array()
		var p_cols := PackedColorArray()
		var p_idx := PackedInt32Array()
		for old_vi in src_tris:
			if remap[old_vi] == -1:
				remap[old_vi] = p_verts.size()
				p_verts.append(bind_xform * verts[old_vi])
				if not norms.is_empty():
					p_norms.append((nrm_basis * norms[old_vi]).normalized())
				if not uvs.is_empty():
					p_uvs.append(uvs[old_vi])
				if not cols.is_empty():
					p_cols.append(cols[old_vi])
			p_idx.append(remap[old_vi])
		var sub_arrays: Array = []
		sub_arrays.resize(Mesh.ARRAY_MAX)
		sub_arrays[Mesh.ARRAY_VERTEX] = p_verts
		if not p_norms.is_empty():
			sub_arrays[Mesh.ARRAY_NORMAL] = p_norms
		if not p_uvs.is_empty():
			sub_arrays[Mesh.ARRAY_TEX_UV] = p_uvs
		if not p_cols.is_empty():
			sub_arrays[Mesh.ARRAY_COLOR] = p_cols
		sub_arrays[Mesh.ARRAY_INDEX] = p_idx
		var sub_mesh := ArrayMesh.new()
		sub_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, sub_arrays)
		sub_mesh.set_meta("fragment_vertices", p_verts)
		sub_mesh.set_meta("fragment_indices", p_idx)
		sub_mesh.set_meta("fragment_colors", p_cols)
		parts.append({"bone_idx": bone_idx, "bone_name": bone_label, "mesh": sub_mesh})

	rigid_bone_cache[id] = parts
	return parts

# Keep the imported armature and animations when fitting the game's hull finish.
static func model(id: String) -> Node3D:
	var scene: PackedScene = load("res://assets/ground/%s.glb" % id)
	var assembly: Node3D = scene.instantiate()
	var skeletons := assembly.find_children("*", "Skeleton3D", true, false)
	var surfaces := assembly.find_children("*", "MeshInstance3D", true, false)
	if not skeletons.is_empty() and surfaces.size() == 1 and (surfaces[0] as MeshInstance3D).skin != null:
		var skel := skeletons[0] as Skeleton3D
		var skinned := surfaces[0] as MeshInstance3D
		var parts := _extract_rigid_parts(id, skel, skinned)
		if not parts.is_empty():
			for part in parts:
				var attach := BoneAttachment3D.new()
				attach.name = "%sAttachment" % String(part["bone_name"])
				attach.bone_idx = int(part["bone_idx"])
				skel.add_child(attach)
				var rigid_mi := MeshInstance3D.new()
				rigid_mi.name = String(part["bone_name"])
				rigid_mi.mesh = part["mesh"]
				rigid_mi.material_override = FleetArt.scenery
				rigid_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				attach.add_child(rigid_mi)
			skinned.get_parent().remove_child(skinned)
			skinned.free()
			return assembly
	for surface: MeshInstance3D in surfaces:
		surface.material_override = FleetArt.scenery
		surface.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return assembly

static func start(model_root: Node3D, clip: StringName, phase: float) -> AnimationPlayer:
	var player := model_root.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
	player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	var animation := player.get_animation(clip)
	animation.loop_mode = Animation.LOOP_LINEAR
	player.play(clip)
	player.seek(fposmod(phase, animation.length), true)
	return player
