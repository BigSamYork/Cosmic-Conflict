class_name FrontierArt
extends RefCounted

const WATER: Shader = preload("res://shaders/storm_water.gdshader")
const WATER_REFLECTION: Shader = preload("res://shaders/storm_water_reflection.gdshader")
const WATER_ARRIVAL: Shader = preload("res://shaders/storm_water_arrival.gdshader")
const OCEAN := Color("#72d8ff")
const SAND := Color("#e8bf65")
const SEA_LEVEL := -1.8
const SEA_COLUMNS := 96
const SEA_ROWS := 24
# Keep these five deep-water components in step with sea_swell.gdshaderinc.
# XZ direction, angular wavenumber, amplitude in metres, initial phase.
const SEA_WAVES := [
	[Vector2(0.60, 0.80), 0.084, 1.016, 0.3],
	[Vector2(-0.28, 0.96), 0.152, 0.538, 2.1],
	[Vector2(0.91, 0.415), 0.256, 0.218, 4.7],
	[Vector2(-0.96, 0.28), 0.115, 0.169, 3.4],
	[Vector2(-0.936, 0.352), 0.138, 0.139, 1.8],
]
static var sea_indices_by_grid: Dictionary = {}

static func _static_init() -> void:
	for shader: Shader in [WATER, WATER_REFLECTION, WATER_ARRIVAL]:
		shader.set_default_texture_parameter(&"sea_detail", preload("res://assets/ground/sea_detail.png"))
		shader.set_default_texture_parameter(&"shelf_color", preload("res://assets/ground/thalassa_surface.png"))
		shader.set_default_texture_parameter(&"cloud_atlas", preload("res://assets/ground/sector_sky.png"))

static func is_frontier(sector: String) -> bool:
	return sector in ["thalassa", "kharon"]

static func sea_frame(at: Vector3, seconds: float) -> Transform3D:
	# A material point of the sea moves horizontally as well as vertically.
	# Sample in the untransformed course, the same space as the water tiles.
	var p := Vector2(at.x, at.z)
	var offset := Vector3.ZERO
	var gradient := Vector2.ZERO
	var compression := 0.0
	for wave: Array in SEA_WAVES:
		var direction: Vector2 = wave[0]
		var k: float = wave[1]
		var amplitude: float = wave[2]
		var phase: float = direction.dot(p) * k - sqrt(9.81 * k) * seconds + wave[3]
		var rise := amplitude * sin(phase)
		var surge := amplitude * cos(phase)
		offset += Vector3(0.47 * direction.x * surge, rise, 0.47 * direction.y * surge)
		gradient += direction * (k * surge)
		compression += k * rise
	var edge := 1.0 - smoothstep(218.0, 288.0, absf(at.x))
	gradient *= edge / maxf(0.68, 1.0 - 0.47 * compression * edge)
	var up := Vector3(-gradient.x, 1.0, -gradient.y).normalized()
	var point := Vector3(p.x, SEA_LEVEL, p.y) + offset * edge
	return Transform3D(Basis(Quaternion(Vector3.UP, up)), point)

static func floor_point(x: float, travel: float, sector: String = "thalassa", branching: bool = false) -> Vector3:
	var rise: float = 0
	if sector == "kharon":
		# Crescent dunes rise from the margins of the dry transport channel.
		# The curved crest has a long stoss slope and a shorter, steeper slip face.
		var shoulder := maxf(0, absf(x) - 16)
		if branching:
			# Let dunes rise from the nearer channel. Multiplying the full
			# outer dune height by a narrow falloff made a cliff where the
			# walker steps off the branch. Keep the first 20 m clear.
			var branch := GroundRoute.lateral_offset(travel)
			var bank := maxf(0.0, absf(x - branch) - 20.0)
			shoulder = lerpf(shoulder, minf(shoulder, bank), smoothstep(0.0, 15.0, branch))
		var arc := 1.48 * sin(travel * 0.024 + x * 0.011) + 0.51 * sin(travel * 0.049 - x * 0.021)
		var phase := x * 0.093 + travel * 0.024 + arc
		var ridge := 0.5 + 0.5 * sin(phase + 0.53 * sin(phase - 0.4))
		var dune_height := minf(9.0, shoulder * 0.20) * smoothstep(0.0, 25.0, shoulder)
		rise = shoulder * (0.098 + 0.032 * sin(travel * 0.013 - x * 0.008)) + dune_height * ridge
	return Vector3(FlightState.rail_point(travel).x + x, -1 + rise, -travel)

static func horizon(sector: String) -> Node3D:
	var key: String = sector + "_horizon"
	var cached: Node3D = VectorArt.cached_model(key)
	if cached != null:
		return cached
	var batch := GeometryBatch.new()
	for z in range(-20, 20):
		for x in range(-20, 20):
			var points := PackedVector3Array()
			for corner in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]:
				var px: float = (x + corner.x) * 1000
				var pz: float = (z + corner.y) * 1000
				var y: float = -9 if sector == "thalassa" else -24 - 10 * absf(sin(px * 0.002 + pz * 0.001))
				points.append(Vector3(px, y, pz))
			batch.surface(points, PackedInt32Array([0, 1, 2, 0, 2, 3]), Color("#143441") if sector == "thalassa" else Color("#5b3e29"))
	var model: Node3D = batch.build()
	if sector == "thalassa":
		var material := ShaderMaterial.new()
		material.shader = WATER
		model.get_child(0).material_override = material
	return VectorArt.remember_model(key, model)

static func terrain_chunk(start: float, sector: String, branching: bool) -> Node3D:
	var q: int = VectorArt.graphics_quality
	var q_suffix: String = "" if q == 1 else (":q%d" % q)
	var key: String = ("%s-terrain:%d:%s" % [sector, int(start), branching]) + q_suffix
	var cached: Node3D = VectorArt.cached_model(key)
	if cached != null:
		return cached
	var batch := GeometryBatch.new()
	var terrain := GeometryBatch.new()
	var scenery: Array[Transform3D] = []
	var layout := RandomNumberGenerator.new()
	layout.seed = hash(Vector2i(roundi(start / VectorArt.CHUNK_LENGTH), sector.hash()))
	if sector == "thalassa":
		scenery = _rigs(start, branching)
		var nearby := _rigs(start - VectorArt.CHUNK_LENGTH, branching)
		nearby.append_array(scenery)
		nearby.append_array(_rigs(start + VectorArt.CHUNK_LENGTH, branching))
		var result := Node3D.new()
		result.add_child(_sea_surface(start, nearby))
		GroundArt.finish_chunk(result, terrain, scenery, sector, start, branching)
		return VectorArt.remember_model(key, result) if start < VectorArt.TERRAIN_CACHE_CHUNKS * 128 else result
	var arches: Array[Transform3D] = []
	var dune_rows: int = 8 if q == 0 else (32 if q == 2 else 16)
	var dune_cols: int = 16 if q == 0 else (64 if q == 2 else 32)
	var dz: float = 128.0 / dune_rows
	var dx: float = 320.0 / dune_cols
	for row in range(dune_rows):
		var travel: float = start + row * dz
		for column in range(dune_cols):
			var x: float = (column - dune_cols * 0.5) * dx
			var points := PackedVector3Array()
			for corner in [Vector2(0, 0), Vector2(dx, 0), Vector2(dx, dz), Vector2(0, dz)]:
				points.append(floor_point(x + corner.x, travel + corner.y, sector, branching))
			terrain.surface(points, PackedInt32Array([0, 1, 2, 0, 2, 3]), Color.WHITE)
	for side in [-1.0, 1.0]:
		for i in range(3):
			var lateral: float = side * (layout.randf_range(36.0, 63.0) + i * 27.0)
			var travel := start + layout.randf_range(10.0, 30.0) + i * 39.0
			var at: Vector3 = floor_point(lateral, travel, sector)
			if branching and absf(lateral - GroundRoute.lateral_offset(travel)) < 35:
				continue
			scenery.append(GroundArt.placement(at, Vector3(1, layout.randf_range(0.69, 1.35) + i * 0.18, 1), layout.randf_range(-1.2, 1.2)))
			if i == 0 and layout.randf() < 0.29:
				var arch := GroundArt.placement(at + Vector3(0, 0, 30), Vector3(0.95, layout.randf_range(0.72, 1.21), 1), layout.randf_range(-0.52, 0.52))
				arches.append(GroundArt.seat_piers(arch, 12.0, sector, branching))
	var chunk := GroundArt.finish_chunk(batch.build(), terrain, scenery, sector, start, branching)
	GroundArt.add_landmarks(chunk, "ruin_arch", arches)
	GroundArt.TerrainContact.new().build(chunk, sector, branching)
	return VectorArt.remember_model(key, chunk) if start < VectorArt.TERRAIN_CACHE_CHUNKS * 128 else chunk

static func _rigs(start: float, branching: bool) -> Array[Transform3D]:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(Vector2i(roundi(start / VectorArt.CHUNK_LENGTH), "thalassa".hash()))
	var rigs: Array[Transform3D] = []
	for side in [-1.0, 1.0]:
		var travel := start + rng.randf_range(22.0, 106.0)
		var lateral: float = side * rng.randf_range(46.0, 96.0)
		var at := floor_point(lateral, travel)
		if branching and absf(lateral - GroundRoute.lateral_offset(travel)) < 40:
			at.x += side * 75
		if rng.randf() > 0.19:
			var width := rng.randf_range(0.87, 1.23)
			rigs.append(GroundArt.placement(at, Vector3(width, rng.randf_range(0.8, 1.18), width), rng.randf_range(-0.6, 0.6) + (PI if side > 0 else 0.0)))
	return rigs

static func _sea_surface(start: float, rigs: Array[Transform3D]) -> MeshInstance3D:
	var q: int = VectorArt.graphics_quality
	var cols: int = 48 if q == 0 else (160 if q == 2 else SEA_COLUMNS)
	var rows: int = 12 if q == 0 else (40 if q == 2 else SEA_ROWS)
	# Beyond the surface run the wake needs more samples along the pursuit.
	# Keep the same edge vertices as the approach and concentrate columns
	# gradually around the vessel instead of tessellating the distant sea.
	var pursuit_start := FlightState.GROUND_DISTANCE
	if start >= pursuit_start:
		rows *= 2
	var col_width: float = 576.0 / float(cols)
	var vertices := PackedVector3Array()
	var rig_masks := PackedVector2Array()
	var stride := cols + 1
	vertices.resize(stride * (rows + 1))
	rig_masks.resize(vertices.size())
	for row in range(rows + 1):
		var z := -start - VectorArt.CHUNK_LENGTH * row / rows
		var focus := smoothstep(pursuit_start, pursuit_start + 256.0, -z)
		for column in range(stride):
			var index := row * stride + column
			var x := (column - cols * 0.5) * col_width
			if focus > 0.0:
				x = lerpf(x, x * (0.36 + 0.64 * pow(x / 288.0, 2)), focus)
			vertices[index] = Vector3(x, SEA_LEVEL, z)
	# UV.x follows the oil plume down-current. UV.y marks disturbed water by the rig.
	# Include adjacent chunks so both edges agree when a plume crosses the seam.
	for rig in rigs:
		var center := Vector2(rig.origin.x, rig.origin.z)
		for row in range(rows + 1):
			var dz := vertices[row * stride].z - center.y
			if absf(dz) > 55.0:
				continue
			for column in range(stride):
				var index := row * stride + column
				var dx := vertices[index].x - center.x
				if absf(dx) > 86.0:
					continue
				var oil := 1.0 - Vector2((dx - 30.0) / 56.0, (dz - 0.24 * dx) / 22.0).length()
				var wash := 1.0 - Vector2(dx / 23.0, dz / 31.0).length()
				var mask := rig_masks[index]
				rig_masks[index] = Vector2(maxf(mask.x, oil), maxf(mask.y, wash))
	var grid := Vector2i(cols, rows)
	if not sea_indices_by_grid.has(grid):
		var tier_idx := PackedInt32Array()
		for row in range(rows):
			for column in range(cols):
				var a := row * stride + column
				tier_idx.append_array(PackedInt32Array([a, a + 1, a + stride, a + 1, a + stride + 1, a + stride]))
		sea_indices_by_grid[grid] = tier_idx
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_TEX_UV] = rig_masks
	arrays[Mesh.ARRAY_INDEX] = sea_indices_by_grid[grid]
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	# Missiles and weapon cover rays only need the mean waterline.
	var cover := ConcavePolygonShape3D.new()
	cover.backface_collision = true
	cover.set_faces(PackedVector3Array([vertices[0], vertices[cols], vertices[-1], vertices[0], vertices[-1], vertices[-stride]]))
	mesh.set_meta("ground_cover", cover)
	var surface := MeshInstance3D.new()
	surface.mesh = mesh
	var water := ShaderMaterial.new()
	water.shader = WATER
	surface.material_override = water
	surface.extra_cull_margin = 3.0
	surface.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return surface

static func fighter(sector: String, heavy: bool = false) -> Node3D:
	var id := "tide" if sector == "thalassa" else "scarab"
	return FleetArt.model(id + "_heavy" if heavy else id)

static func pylon(sector: String) -> Node3D:
	return GroundArt.tower(sector)

static func turret_base(sector: String) -> Node3D:
	return FleetArt.model("thalassa_patrol_boat" if sector == "thalassa" else "mount_" + sector, "ground")

static var kharon_boss_mesh: ArrayMesh
static var tempest_mesh: ArrayMesh

static func _append_transformed_mesh(src: Mesh, xform: Transform3D, out_verts: PackedVector3Array, out_norms: PackedVector3Array, out_uvs: PackedVector2Array, out_cols: PackedColorArray, out_idx: PackedInt32Array) -> void:
	var arrays := src.surface_get_arrays(0)
	var v: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var n: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var u: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	var c: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
	var idx: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var base := out_verts.size()
	var n_basis := xform.basis.inverse().transposed()
	for i in v.size():
		out_verts.append(xform * v[i])
		out_norms.append((n_basis * n[i]).normalized() if i < n.size() else Vector3.UP)
		out_uvs.append(u[i] if i < u.size() else Vector2.ZERO)
		out_cols.append(c[i] if i < c.size() else Color.WHITE)
	for index in idx:
		out_idx.append(base + index)

static func kharon_boss_walker() -> Node3D:
	if kharon_boss_mesh == null:
		var verts := PackedVector3Array()
		var norms := PackedVector3Array()
		var uvs := PackedVector2Array()
		var cols := PackedColorArray()
		var indices := PackedInt32Array()
		# Reuse the Kharon Piledriver walker chassis & pile-ram, scaled up 3.2x / 2.0x and
		# fused with the heavy FreeCAD weapon-sponson & missile-deck battle harness!
		_append_transformed_mesh(
			FleetArt.mesh_for("kharon_driver_chassis", "ground"),
			Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * 3.2), Vector3(0.0, 1.6, -5.8)),
			verts, norms, uvs, cols, indices
		)
		_append_transformed_mesh(
			FleetArt.mesh_for("kharon_driver_ram", "ground"),
			Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * 2.0), Vector3(0.0, -4.8, -5.8)),
			verts, norms, uvs, cols, indices
		)
		_append_transformed_mesh(
			FleetArt.mesh_for("kharon_boss_harness", "ground"),
			Transform3D.IDENTITY,
			verts, norms, uvs, cols, indices
		)
		kharon_boss_mesh = _assemble_hull(verts, norms, uvs, cols, indices)
	return _boss_model("kharon_boss_walker", kharon_boss_mesh)

static func _assemble_hull(verts: PackedVector3Array, norms: PackedVector3Array, uvs: PackedVector2Array,
		cols: PackedColorArray, indices: PackedInt32Array) -> ArrayMesh:
	var merged := []
	merged.resize(Mesh.ARRAY_MAX)
	merged[Mesh.ARRAY_VERTEX] = verts
	merged[Mesh.ARRAY_NORMAL] = norms
	merged[Mesh.ARRAY_TEX_UV] = uvs
	merged[Mesh.ARRAY_COLOR] = cols
	merged[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, merged)
	mesh.set_meta("fragment_vertices", verts)
	mesh.set_meta("fragment_indices", indices)
	mesh.set_meta("fragment_colors", cols)
	return mesh

static func _boss_model(id: String, mesh: ArrayMesh) -> Node3D:
	var root := Node3D.new()
	var hull := MeshInstance3D.new()
	hull.name = id
	hull.mesh = mesh
	hull.material_override = FleetArt.hull_material
	hull.set_instance_shader_parameter(&"weathered", true)
	hull.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(hull)
	return root

static func boss(sector: String, orbital: bool) -> Node3D:
	if orbital:
		return FleetArt.model("ark" if sector == "thalassa" else "sovereign")
	if sector == "kharon":
		return kharon_boss_walker()
	if tempest_mesh == null:
		var verts := PackedVector3Array()
		var norms := PackedVector3Array()
		var uvs := PackedVector2Array()
		var cols := PackedColorArray()
		var indices := PackedInt32Array()
		# One surface keeps impact marks, breaches and cover on the same hull.
		for id in ["tempest_walker", "tempest_pontoons"]:
			_append_transformed_mesh(FleetArt.mesh_for(id, "ground"), Transform3D.IDENTITY, verts, norms, uvs, cols, indices)
		tempest_mesh = _assemble_hull(verts, norms, uvs, cols, indices)
	return _boss_model("tempest_gunship", tempest_mesh)

static func player_ship(id: String, primary_level: int = 0) -> Node3D:
	var model := FleetArt.model(id if CampaignState.SHIPS.has(id) else "rook")
	model.set_meta("player_hull", id)
	GunAppearance.fit_exterior(model, id, primary_level)
	return model
