extends RefCounted
## Two complementary sections of a repair ship. Intersect each crossing
## triangle with the same plane so the two edges still fit back together.

static var cache: Dictionary = {}

static func sections(hull_id: String, side: float, cut_x: float) -> Array[ArrayMesh]:
	var key := "%s/%.1f/%.3f" % [hull_id, side, cut_x]
	if cache.has(key):
		return cache[key]
	var data := FleetArt.mesh_for(hull_id).surface_get_arrays(0)
	var vertices: PackedVector3Array = data[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = data[Mesh.ARRAY_NORMAL]
	var colors: PackedColorArray = data[Mesh.ARRAY_COLOR]
	var uv: PackedVector2Array = data[Mesh.ARRAY_TEX_UV]
	var ids: PackedInt32Array = data[Mesh.ARRAY_INDEX]
	var distance := PackedFloat32Array()
	var plane := Vector3(side, 0.0, 0.055)
	for v in vertices:
		distance.append(v.dot(plane) - cut_x)

	var body := PackedInt32Array()
	var wing := PackedInt32Array()
	var seam := PackedVector3Array()
	for i in range(0, ids.size(), 3):
		var a := ids[i]
		var b := ids[i + 1]
		var c := ids[i + 2]
		if distance[a] <= 0 and distance[b] <= 0 and distance[c] <= 0:
			body.append_array([a, b, c])
		elif distance[a] > 0 and distance[b] > 0 and distance[c] > 0:
			wing.append_array([a, b, c])
		else:
			var inboard := PackedInt32Array()
			var outboard := PackedInt32Array()
			var prev := c
			for j in 3:
				var next := ids[i + j]
				if (distance[prev] > 0) != (distance[next] > 0):
					var t := distance[prev] / (distance[prev] - distance[next])
					inboard.append(vertices.size())
					outboard.append(vertices.size())
					var point := vertices[prev].lerp(vertices[next], t)
					vertices.append(point)
					seam.append(point)
					normals.append(normals[prev].lerp(normals[next], t).normalized())
					colors.append(colors[prev].lerp(colors[next], t))
					uv.append(uv[prev].lerp(uv[next], t))
				if distance[next] > 0:
					outboard.append(next)
				else:
					inboard.append(next)
				prev = next
			for j in range(2, inboard.size()):
				body.append_array([inboard[0], inboard[j - 1], inboard[j]])
			for j in range(2, outboard.size()):
				wing.append_array([outboard[0], outboard[j - 1], outboard[j]])

	var result: Array[ArrayMesh] = []
	data[Mesh.ARRAY_VERTEX] = vertices
	data[Mesh.ARRAY_NORMAL] = normals
	data[Mesh.ARRAY_COLOR] = colors
	data[Mesh.ARRAY_TEX_UV] = uv
	# The hull material reads geometric normals and authored finish tags.
	data[Mesh.ARRAY_TANGENT] = null
	for faces: PackedInt32Array in [body, wing]:
		var mesh := ArrayMesh.new()
		data[Mesh.ARRAY_INDEX] = faces
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, data)
		mesh.set_meta("seam", seam)
		mesh.set_meta("surface", mesh.generate_triangle_mesh())
		result.append(mesh)
	cache[key] = result
	return result

# Return the upper lip where a transverse rib meets an actual cut face.
# Interpolate on that edge, including when a long panel has no nearby vertex.
static func lip(mesh: Mesh, z: float) -> Vector3:
	var seam: PackedVector3Array = mesh.get_meta("seam")
	var best := -INF
	var point := Vector3.ZERO
	for i in range(0, seam.size(), 2):
		var a := seam[i]
		var b := seam[i + 1]
		var t := clampf((z - a.z) / (b.z - a.z), 0, 1) if absf(b.z - a.z) > 0.00001 else 0.0
		var p := a.lerp(b, t)
		var score := p.y - absf(p.z - z) * 7.0
		if score > best:
			best = score
			point = p
	return point

# Join crossing segments back into contours in the cut plane. Each closed
# contour gets its own recessed metal face, leaving actual gaps between parts.
static func _seal_sections(kit: IndustrialArt, seam: PackedVector3Array, normal: Vector3) -> void:
	var used := PackedByteArray()
	used.resize(seam.size())
	for start in range(0, seam.size(), 2):
		if used[start] != 0:
			continue
		var loop := PackedVector3Array()
		var next := start
		while next >= 0:
			loop.append(seam[next])
			used[next & ~1] = 1
			var tip := seam[next ^ 1]
			if tip.distance_squared_to(loop[0]) < 0.000001:
				break
			next = -1
			for j in seam.size():
				if used[j & ~1] == 0 and tip.distance_squared_to(seam[j]) < 0.000001:
					next = j
					break
		if next < 0 or loop.size() < 3:
			continue
		var polygon := PackedVector2Array()
		for point in loop:
			polygon.append(Vector2(point.z, point.y))
		var tris := Geometry2D.triangulate_polygon(polygon)
		var recess := normal * (0.026 + fmod(start * 0.0177, 0.018))
		var tint := Color("#302f2c") if start % 3 else Color("#232931")
		for j in range(0, tris.size(), 3):
			kit.triangle(loop[tris[j]] - recess, loop[tris[j + 1]] - recess, loop[tris[j + 2]] - recess, tint, normal)

static func torn_edge(mesh: Mesh, side: float, ribs: bool) -> IndustrialArt:
	var kit := IndustrialArt.new()
	var seam: PackedVector3Array = mesh.get_meta("seam")
	var normal := Vector3(side, 0, 0.055 * (1 if ribs else -1)).normalized()
	_seal_sections(kit, seam, normal)
	# Fold a dark return under the bare sheet at the tear.
	for i in range(0, seam.size(), 2):
		var a := seam[i]
		var b := seam[i + 1]
		if a.distance_squared_to(b) < 0.00001:
			continue
		var fold := (b - a).normalized().cross(normal) * 0.062 - normal * 0.048
		kit.panel(a, b, b + fold, a + fold, Color("#504a46"), IndustrialArt.STEEL)
	if ribs:
		var last := Vector3.ZERO
		for i in 5:
			var p := lip(mesh, -1.35 + i * 0.74)
			if i > 0 and p.distance_to(last) < 0.24:
				continue
			var end := p + normal * (0.24 + 0.11 * (i % 3)) + Vector3(0, -0.071 - 0.035 * i, 0.07)
			kit.rail(p - normal * 0.12, end, Vector2(0.071, 0.13), IndustrialArt.IRON)
			kit.rod(end, end + normal * 0.021, 0.061, IndustrialArt.ALLOY, IndustrialArt.STEEL, 6)
			if i > 0:
				var arc := p.lerp(last, 0.5) + normal * 0.37 + Vector3.DOWN * (0.26 + 0.043 * i)
				kit.cable([last, arc.lerp(last, 0.43) + normal * 0.14, arc, arc.lerp(p, 0.44) + normal * 0.14, p],
						0.029, Color("#956040") if i == 2 else IndustrialArt.SEAL)
			last = p
	return kit

static func sample(mesh: Mesh, start: Vector3, direction: Vector3) -> Vector3:
	var surface: TriangleMesh = mesh.get_meta("surface")
	var hit := surface.intersect_ray(start, direction)
	return hit.get("position", Vector3.INF)

# Pack each dolly to the underside of the actual panel, including its tilt.
static func saddles(mesh: Mesh, pose: Transform3D, size: Vector3) -> IndustrialArt:
	var kit := IndustrialArt.new()
	var inverse := pose.affine_inverse()
	for station in (5 if size.z > 12 else 3):
		var z := lerpf(-0.32, 0.32, station / (4.0 if size.z > 12 else 2.0)) * size.z
		for side: float in [-1, 1]:
			for distance: float in [0.28, 0.16, 0.05]:
				var foot := Vector3(side * distance * size.x, 0.74, z)
				var hit := sample(mesh, inverse * foot, (inverse.basis * Vector3.UP).normalized())
				if not hit.is_finite():
					continue
				var top := pose * hit
				var rise := top.y - foot.y
				if rise > 0.04:
					kit.box(foot.lerp(top, 0.5), Vector3(0.32, rise, 0.54), IndustrialArt.IRON, 0.026)
					kit.box(top, Vector3(0.42, 0.099, 0.68), IndustrialArt.SEAL, 0.032)
				break
	return kit

static func support_stand(mesh: Mesh, pose: Transform3D) -> IndustrialArt:
	var kit := IndustrialArt.new()
	var inverse := pose.affine_inverse()
	for z: float in [-1.5, 1.5]:
		kit.box(Vector3(0, 0.17, z), Vector3(3.32, 0.30, 0.36), IndustrialArt.IRON, 0.062)
		for x: float in [-0.72, 0.72]:
			var foot := Vector3(x, 0, z)
			var contact := sample(mesh, inverse * foot, (inverse.basis * Vector3.UP).normalized())
			if not contact.is_finite():
				contact = sample(mesh, inverse * (foot * 0.56), (inverse.basis * Vector3.UP).normalized())
			if not contact.is_finite():
				continue
			var top := pose * contact
			kit.box(foot + Vector3.UP * 0.084, Vector3(0.74, 0.168, 0.83), IndustrialArt.SEAL, 0.052)
			kit.rod(foot, foot.lerp(top, 0.62), 0.195, IndustrialArt.SAFETY, IndustrialArt.PAINT)
			kit.rod(foot.lerp(top, 0.61), top, 0.117, IndustrialArt.ALLOY)
			kit.oval(top, Vector3(0.32, 0.094, 0.29), IndustrialArt.SEAL)
			for dir: float in [-1, 1]:
				kit.rod(foot + Vector3.RIGHT * dir * 0.65 + Vector3.UP * 0.26,
						foot.lerp(top, 0.57), 0.07, IndustrialArt.IRON)
	for x: float in [-1.24, 1.24]:
		kit.rail(Vector3(x, 0.13, -1.5), Vector3(x, 0.13, 1.5), Vector2(0.16, 0.24), IndustrialArt.IRON)
	return kit
