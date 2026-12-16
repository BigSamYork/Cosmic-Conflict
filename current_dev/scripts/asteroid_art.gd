class_name AsteroidArt
extends RefCounted

enum Kind { STONE, ORE, VOLATILE, IRON }

const VARIANTS: int = 8
const GIANT_VARIANTS: Array[int] = [3, 4]
const CRATERS := [
	Vector3(0.3, 0.6, 0.75), Vector3(-0.65, -0.2, 0.8),
	Vector3(0.72, -0.55, 0.3), Vector3(-0.5, 0.65, -0.55),
	Vector3(0.4, -0.15, -0.95), Vector3(-0.85, -0.5, -0.3),
	Vector3(0.1, -0.95, 0.15), Vector3(0.85, 0.3, -0.35),
	Vector3(-0.2, 0.1, 1), Vector3(0.45, 0.25, 1), Vector3(0.2, -0.6, 1),
	Vector3(-0.5, 0.65, 0.4), Vector3(0.92, 0.1, 0.15), Vector3(0.3, 0.8, -0.5),
	Vector3(0.1, 0, -1), Vector3(-0.6, 0.1, -0.7), Vector3(0.7, -0.7, -0.3),
	Vector3(-0.2, -0.7, 0.7)
]

static var _centers: Dictionary[int, PackedVector3Array] = {}
static var _rim_cutoffs := PackedFloat64Array()
static var _profiles := {}
static var _impact_profiles := {}
static var _shards := {}
static var _strata := FastNoiseLite.new()

static func _static_init() -> void:
	_strata.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_strata.seed = 937811
	_strata.frequency = 2.3
	_strata.fractal_octaves = 3
	_strata.fractal_gain = 0.43

static func _crater_centers(variant: int) -> PackedVector3Array:
	if not _centers.has(variant):
		var centers := PackedVector3Array()
		var rotation := Basis(Vector3.UP, variant * 0.37)
		for direction: Vector3 in CRATERS:
			centers.append((rotation * direction).normalized())
		_centers[variant] = centers
		if _rim_cutoffs.is_empty():
			for i in range(CRATERS.size()):
				_rim_cutoffs.append(cos(crater_radius(i) * 1.3))
	return _centers[variant]

# Use a single seeded field in model space. Coarser meshes sample the same
# stone as nearby ones and keep the same basins through a quality change.
static func point(direction: Vector3, variant: int) -> Vector3:
	var relief := _relief(direction.normalized(), variant)
	return Vector3(relief.x, relief.y, relief.z)

static func _relief(n: Vector3, variant: int) -> Vector4:
	var crest := 0.0
	var ridges := _strata.get_noise_3dv(n + Vector3(0.0, 4.13 * variant, 0.0))
	var chips := _strata.get_noise_3dv(n * 3.65 + Vector3(variant * 0.37, 0.0, 9.61))
	var radial := 0.918 + 0.136 * ridges + 0.048 * chips
	var centers := _crater_centers(variant)
	for i in centers.size():
		var dot := n.dot(centers[i])
		if dot <= _rim_cutoffs[i]:
			continue
		var radius := crater_radius(i)
		var ratio := acos(clampf(dot, -1.0, 1.0)) * (1.0 + 0.13 * chips) / radius
		var steep := 0.23 if i == 0 else minf(0.11, radius * 0.49)
		var bowl := steep * (1.0 - smoothstep(0.18, 0.96, ratio))
		var rim := (0.029 + 0.029 * chips) * exp(-pow((ratio - 1.0) / 0.18, 2.0))
		radial += rim - bowl
		crest = maxf(crest, 1.0 - smoothstep(0.07, 0.28, absf(ratio - 1.0)))
	var p := n * radial
	match variant:
		0: # Deep basin above a broken shoulder.
			p *= Vector3(1.08, 0.998, 0.92)
			p.x = minf(p.x, 0.83 - 0.16 * p.y + 0.029 * chips)
			p.z += 0.10 * p.x * p.x
		1: # Sloping sheared crown and a broad off-centre foot.
			p *= Vector3(0.90, 1.235, 0.796)
			p.y = minf(p.y, 0.96 - 0.46 * p.x - 0.12 * p.z + 0.065 * chips)
			p.x += 0.133 * (1.0 - smoothstep(-0.61, 0.11, p.y))
			p.z += 0.062 * p.y
		2: # Bedding is exposed at different levels across the broken flank.
			p *= Vector3(1.21, 0.85, 0.978)
			var split := p.x - 0.22 * p.z + 0.05 * ridges
			var height := 0.47 + 0.134 * smoothstep(-0.6, -0.51, split) + 0.16 * smoothstep(-0.14, -0.07, split)
			p.y = minf(p.y, height + 0.025 * chips)
			p.z = minf(p.z, 0.77 + 0.23 * p.x - 0.064 * p.y + 0.028 * chips)
		3: # Oblate giant. A shelf survives beneath an eroded upper cap.
			var lip := 1.0 - smoothstep(0.075, 0.36, absf(n.y + 0.16 * n.z + 0.09 * ridges))
			p *= Vector3(1.20 + 0.127 * lip, 0.717, 0.81 + 0.105 * lip)
			p.y = minf(p.y, 0.57 - 0.19 * n.x + 0.073 * ridges)
			p.x += 0.112 * n.y
		4: # Two accreted masses with a rubble-filled saddle.
			var neck := smoothstep(0.03, 0.72, absf(n.x - 0.095 + 0.049 * chips))
			var width := 0.625 + 0.49 * neck - n.x * 0.089
			p *= Vector3(1.27, 0.729 * width, 0.813 * width)
			p.z += 0.111 * sin(n.x * 2.91)
			p.y += 0.084 * n.x
		5: # Narrow neck and dissimilar lobes of a contact binary.
			var neck := smoothstep(0.047, 0.61, absf(n.x + 0.147 - 0.056 * ridges))
			var diameter := 0.34 + neck * 0.57 + 0.14 * n.x
			p *= Vector3(1.22, diameter, 0.92 * diameter)
			p.y += 0.174 * n.x + 0.031 * chips
			p.z -= 0.054 * n.x
		6: # Two near-planar fractures meet at a sharp, weathered arris.
			p *= Vector3(1.03, 1.19, 0.97)
			var shear := Vector3(-0.49, 0.32, 0.81).normalized()
			var foot := Vector3(0.32, -0.88, 0.38).normalized()
			p -= shear * maxf(0.0, p.dot(shear) - 0.542 - 0.03 * chips)
			p -= foot * maxf(0.0, p.dot(foot) - 0.718 - 0.025 * ridges)
			p.x -= 0.082 * n.y
		7: # Laminated disc. The upper shelf overhangs a recessed seam.
			var level := n.y + 0.094 * n.x - 0.061 * chips
			var ledge := 1.0 - smoothstep(0.09, 0.27, absf(level - 0.18))
			var groove := 1.0 - smoothstep(0.026, 0.18, absf(level + 0.12))
			var width := 1.09 + 0.17 * ledge - 0.10 * groove
			p *= Vector3(width, 0.525, width * 0.91)
			p.y = clampf(p.y, -0.404 + 0.096 * p.x, 0.42 - 0.057 * p.z + 0.038 * ridges)
	p = p.limit_length(1.218)
	return Vector4(p.x, p.y, p.z, crest)

static func crater_center(index: int, variant: int) -> Vector3:
	return _crater_centers(variant)[index]

static func crater_radius(index: int) -> float:
	if index == 0:
		return 0.38
	return (0.16 + float(index % 3) * 0.065) if index < 8 else (0.085 + float(index % 3) * 0.02)

static func tumble_velocity(seed_value: int) -> Vector3:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var axis := Vector3(rng.randf_range(-1, 1), rng.randf_range(0.25, 1), rng.randf_range(-1, 1)).normalized()
	return axis * rng.randf_range(0.06, 0.65) * (-1.0 if rng.randf() < 0.5 else 1.0)

static func create(variant: int, tint: Color, distant := false, icy := false, kind := Kind.STONE) -> Node3D:
	var quality := VectorArt.graphics_quality
	var shape := Vector3i(variant, int(distant), quality)
	var key := "stone:%s:%s:%s:%s" % [shape, tint.to_html(), icy, kind]
	var cached := VectorArt.cached_model(key)
	if cached != null:
		return cached
	if not _profiles.has(shape):
		_profiles[shape] = _profile(variant, distant, quality)
	var material := material_for(variant, tint, icy, kind)
	material.set_shader_parameter(&"distant", distant)
	var result := Node3D.new()
	for mesh: ArrayMesh in _profiles[shape]:
		_add_surface(result, mesh, material)
	return VectorArt.remember_model(key, result)

# A descending rock has one thermal material across both its exposed
# fracture crests and weathered shell. Reuse the same contiguous topology.
static func impact_mesh(variant: int) -> ArrayMesh:
	var shape := Vector3i(variant, 0, VectorArt.graphics_quality)
	if not _impact_profiles.has(shape):
		if not _profiles.has(shape):
			_profiles[shape] = _profile(variant, false, shape.z)
		var skin: ArrayMesh = _profiles[shape][0]
		var crest: ArrayMesh = _profiles[shape][1]
		var indices: PackedInt32Array = skin.get_meta(&"fragment_indices").duplicate()
		indices.append_array(crest.get_meta(&"fragment_indices"))
		_impact_profiles[shape] = _stone_mesh(skin.surface_get_arrays(0), indices)
	return _impact_profiles[shape]

static func material_for(variant: int, tint: Color, icy: bool, kind: int, fading := false) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = preload("res://shaders/regolith_fragment.gdshader") if fading else preload("res://shaders/regolith.gdshader")
	material.set_shader_parameter(&"geology", preload("res://assets/ground/regolith.png"))
	material.set_shader_parameter(&"formation", float(variant))
	material.set_shader_parameter(&"glacial", icy)
	material.set_shader_parameter(&"kind", kind)
	material.set_shader_parameter(&"seam_color", tint)
	return material

static func _add_surface(model: Node3D, mesh: Mesh, material: Material) -> void:
	var surface := MeshInstance3D.new()
	surface.mesh = mesh
	surface.material_override = material
	surface.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	model.add_child(surface)

static func _profile(variant: int, distant: bool, quality: int) -> Array:
	var rings: int = [16, 30, 46][quality]
	if distant:
		rings = [10, 18, 25][quality] if variant >= 3 else [8, 14, 21][quality]
	var sectors := rings * 2
	var vertices := PackedVector3Array([point(Vector3.UP, variant)])
	var crests := PackedFloat32Array([0.0])
	var triangles := PackedInt32Array()
	for ring in range(1, rings):
		var theta := PI * ring / rings
		for sector in sectors:
			var phi := TAU * sector / sectors
			var sample := _relief(Vector3(sin(theta) * cos(phi), cos(theta), sin(theta) * sin(phi)), variant)
			vertices.append(Vector3(sample.x, sample.y, sample.z))
			crests.append(sample.w)
	var bottom := vertices.size()
	vertices.append(point(Vector3.DOWN, variant))
	crests.append(0.0)
	for sector in sectors:
		var next := (sector + 1) % sectors
		triangles.append_array(PackedInt32Array([0, 1 + next, 1 + sector]))
		var last := 1 + (rings - 2) * sectors
		triangles.append_array(PackedInt32Array([bottom, last + sector, last + next]))
	for ring in range(rings - 2):
		for sector in sectors:
			var a := 1 + ring * sectors + sector
			var b := 1 + ring * sectors + (sector + 1) % sectors
			triangles.append_array(PackedInt32Array([a, b, a + sectors, b, b + sectors, a + sectors]))
	var skin := PackedInt32Array()
	var cap_count := vertices.size()
	var faces := PackedInt32Array()
	var rng := RandomNumberGenerator.new()
	rng.seed = 6117 + variant * 251
	# Split selected crest facets into jagged crowns. Every foot shares
	# exact positions with the surrounding surface, even on a very coarse
	# mesh or on the steepest, most concave wall of a basin.
	for i in range(0, triangles.size(), 3):
		var ia := triangles[i]
		var ib := triangles[i + 1]
		var ic := triangles[i + 2]
		var crest := maxf(crests[ia], maxf(crests[ib], crests[ic]))
		if crest < 0.25 or rng.randf() > 0.49 * crest:
			skin.append(ia)
			skin.append(ib)
			skin.append(ic)
			continue
		var a := vertices[ia]
		var b := vertices[ib]
		var c := vertices[ic]
		var foot := a.lerp(b, rng.randf_range(0.36, 0.72)).lerp(c, rng.randf_range(0.18, 0.48))
		var shortest := minf(a.distance_to(b), minf(a.distance_to(c), b.distance_to(c)))
		var height := minf(rng.randf_range(0.006, 0.022) * crest, shortest * 0.19)
		var k := vertices.size()
		vertices.append((foot + foot.normalized() * height).limit_length(1.245))
		faces.append_array(PackedInt32Array([ia, ib, k, ib, ic, k, ic, ia, k]))
	var data := _surface_arrays(vertices, skin + faces, 0.36, cap_count)
	return [_stone_mesh(data, skin), _stone_mesh(data, faces)]

# UV.x stores local visibility estimated from the adjacent face planes.
# UV.y distinguishes newly exposed faces from the older weathered crust.
static func _surface_arrays(vertices: PackedVector3Array, triangles: PackedInt32Array, fresh: float, cap_count: int) -> Array:
	var normals := PackedVector3Array()
	var neighbours := PackedVector3Array()
	var weights := PackedFloat32Array()
	normals.resize(vertices.size())
	neighbours.resize(vertices.size())
	weights.resize(vertices.size())
	for i in range(0, triangles.size(), 3):
		var ia := triangles[i]
		var ib := triangles[i + 1]
		var ic := triangles[i + 2]
		var a := vertices[ia]
		var b := vertices[ib]
		var c := vertices[ic]
		var normal := (b - a).cross(c - a)
		if normal.dot(a + b + c) < 0.0:
			normal = -normal
		normals[ia] += normal
		normals[ib] += normal
		normals[ic] += normal
		neighbours[ia] += b + c
		neighbours[ib] += a + c
		neighbours[ic] += a + b
		weights[ia] += 2
		weights[ib] += 2
		weights[ic] += 2
	var uv := PackedVector2Array()
	var tint := PackedColorArray()
	for i in vertices.size():
		var vertex := vertices[i]
		normals[i] = normals[i].normalized() if not normals[i].is_zero_approx() else vertex.normalized()
		var concavity := (neighbours[i] / maxf(weights[i], 1.0) - vertex).dot(normals[i])
		var visibility := 1.0 - 0.67 * smoothstep(0.0, 0.041, concavity)
		uv.append(Vector2(visibility, fresh if i >= cap_count else 0.0))
		tint.append(Color(0.21, 0.18, 0.16) * Color(visibility, visibility, visibility))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_COLOR] = tint
	return arrays

# Both material batches use one continuous set of normals and UVs. A
# shared rim edge must never introduce a hard lighting seam of its own.
static func _stone_mesh(arrays: Array, triangles: PackedInt32Array) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	arrays[Mesh.ARRAY_INDEX] = triangles
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	mesh.set_meta(&"fragment_vertices", arrays[Mesh.ARRAY_VERTEX])
	mesh.set_meta(&"fragment_indices", triangles)
	mesh.set_meta(&"fragment_colors", arrays[Mesh.ARRAY_COLOR])
	return mesh

static func shard(variant: int, material: Material) -> Node3D:
	if not _shards.has(variant):
		var rng := RandomNumberGenerator.new()
		rng.seed = 7911 + variant * 313
		var sides := 6 + variant % 4
		var width := rng.randf_range(0.54, 0.89)
		var thickness := rng.randf_range(0.19, 0.44)
		var vertices := PackedVector3Array([Vector3(0.07, thickness * 1.24, 0.09)])
		var indices := PackedInt32Array()
		for i in sides:
			var angle := (i + rng.randf_range(-0.24, 0.24)) * TAU / sides
			var radius := rng.randf_range(0.67, 1.02)
			vertices.append(Vector3(cos(angle) * radius, thickness * rng.randf_range(0.44, 0.98), sin(angle) * radius * width))
		# Duplicate the upper ring to keep a hard lip around the fresh cut.
		for i in sides:
			vertices.append(vertices[i + 1])
		for i in sides:
			var top := vertices[i + 1]
			vertices.append(Vector3(top.x * rng.randf_range(0.67, 1.12), -thickness * rng.randf_range(0.39, 1.0), top.z + 0.091).limit_length(1.19))
		vertices.append(Vector3(-0.14, -thickness * 1.22, -0.04))
		for i in sides:
			var a := 1 + i
			var b := 1 + (i + 1) % sides
			var c := a + sides
			var d := b + sides
			indices.append_array(PackedInt32Array([0, a, b, c, d, c + sides, d, d + sides, c + sides, vertices.size() - 1, d + sides, c + sides]))
		_shards[variant] = _stone_mesh(_surface_arrays(vertices, indices, 1.0, sides + 1), indices)
	var model := Node3D.new()
	_add_surface(model, _shards[variant], material)
	return model
