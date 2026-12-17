class_name VectorArt
extends RefCounted

const LINE_SHADER: Shader = preload("res://shaders/vector_line.gdshader")
const AMBER := Color("#ff984b")
const CYAN := Color("#6eebed")
const HOSTILE := Color("#ff667e")
const VIEW_DISTANCE: float = 1200.0
const DETAIL_FADE_START: float = 850.0
const DETAIL_FADE_END: float = 1150.0
const CHUNK_LENGTH: float = 128.0
const TERRAIN_CACHE_CHUNKS: int = 62
static var line_material: ShaderMaterial
static var flat_materials: Dictionary = {}
static var vertex_materials: Dictionary = {}
static var model_cache: Dictionary = {}
static var graphics_quality: int = 1

static func cached_model(key: String) -> Node3D:
	if not model_cache.has(key):
		return null
	var result := Node3D.new()
	for item in model_cache[key]:
		var instance: GeometryInstance3D
		if item["mesh"] is MultiMesh:
			instance = MultiMeshInstance3D.new()
			instance.multimesh = item["mesh"]
		else:
			instance = MeshInstance3D.new()
			instance.mesh = item["mesh"]
		instance.material_override = item["material"]
		instance.extra_cull_margin = item["margin"]
		instance.visibility_range_end = item["range_end"]
		instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		result.add_child(instance)
	return result

static func remember_model(key: String, model: Node3D) -> Node3D:
	var surfaces: Array[Dictionary] = []
	for child in model.get_children():
		var mesh: Resource = child.multimesh if child is MultiMeshInstance3D else child.mesh
		surfaces.append({"mesh": mesh, "material": child.material_override, "margin": child.extra_cull_margin,
			"range_end": child.visibility_range_end})
	model_cache[key] = surfaces
	return model

# Scale only the world pass. The cockpit, sights and menus retain the output resolution.
static func configure_viewport(vp: Viewport, quality: int) -> void:
	vp.scaling_3d_scale = [0.55, 0.75, 1.0][quality]
	vp.msaa_3d = Viewport.MSAA_DISABLED if quality == 0 else (Viewport.MSAA_4X if quality == 2 else Viewport.MSAA_2X)
	if RenderingServer.get_current_rendering_method() != "gl_compatibility":
		vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA if quality == 2 else Viewport.SCREEN_SPACE_AA_DISABLED

static func set_graphics_quality(level: int) -> void:
	graphics_quality = clampi(level, 0, 2)
	ensure_material()
	FleetArt.set_pulse_strength(0.0 if graphics_quality == 0 else (1.25 if graphics_quality == 2 else 1.0))
	line_material.set_shader_parameter("halo_strength", 0.0 if graphics_quality == 0 else (1.05 if graphics_quality == 2 else 0.65))
	line_material.set_shader_parameter("stroke_width", 1.15 if graphics_quality == 0 else (1.62 if graphics_quality == 2 else 1.4))
	RenderingServer.global_shader_parameter_set("graphics_tier", float(graphics_quality))

static func set_reduced_effects(reduced: bool) -> void:
	set_graphics_quality(0 if reduced else 1)

static func ensure_material() -> void:
	if line_material == null:
		line_material = ShaderMaterial.new()
		line_material.shader = LINE_SHADER
		line_material.set_shader_parameter("fade_start", DETAIL_FADE_START)
		line_material.set_shader_parameter("fade_end", DETAIL_FADE_END)

static func lines(points: PackedVector3Array, color: Color, segment_colors: PackedColorArray = PackedColorArray()) -> MeshInstance3D:
	ensure_material()
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var colors := PackedColorArray()
	var indices := PackedInt32Array()
	for i in range(0, points.size(), 2):
		var start: Vector3 = points[i]
		var end: Vector3 = points[i + 1]
		var direction: Vector3 = end - start
		if direction.length_squared() < 0.000001:
			continue
		var base: int = vertices.size()
		vertices.append_array(PackedVector3Array([start, start, end, end]))
		# NORMAL carries the segment direction for screen-space stroke expansion.
		for _j in range(4):
			normals.append(direction)
			colors.append(color if segment_colors.is_empty() else segment_colors[i / 2])
		uvs.append_array(PackedVector2Array([Vector2(0, -1), Vector2(0, 1), Vector2(1, 1), Vector2(1, -1)]))
		indices.append_array(PackedInt32Array([base, base + 1, base + 2, base, base + 2, base + 3]))
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var instance := MeshInstance3D.new()
	instance.mesh = mesh
	instance.material_override = line_material
	instance.extra_cull_margin = 2.0
	instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return instance

static func solid(vertices: PackedVector3Array, triangles: PackedInt32Array, tint: Color, vertex_colors: PackedColorArray = PackedColorArray(), normals: PackedVector3Array = PackedVector3Array()) -> MeshInstance3D:
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_INDEX] = triangles
	if not normals.is_empty():
		arrays[Mesh.ARRAY_NORMAL] = normals
	if not vertex_colors.is_empty():
		arrays[Mesh.ARRAY_COLOR] = vertex_colors
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	# Keep breakup data on the CPU instead of reading renderer buffers on impact.
	mesh.set_meta("fragment_vertices", vertices)
	mesh.set_meta("fragment_indices", triangles)
	mesh.set_meta("fragment_colors", vertex_colors)
	var materials: Dictionary = flat_materials if vertex_colors.is_empty() else vertex_materials
	if not materials.has(tint):
		var material := StandardMaterial3D.new()
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		material.cull_mode = BaseMaterial3D.CULL_DISABLED
		material.albedo_color = tint
		material.vertex_color_use_as_albedo = not vertex_colors.is_empty()
		material.vertex_color_is_srgb = true
		materials[tint] = material
	var instance := MeshInstance3D.new()
	instance.mesh = mesh
	instance.material_override = materials[tint]
	instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return instance

static func box(size: Vector3, color: Color) -> Node3D:
	var batch := GeometryBatch.new()
	batch.box(Vector3.ZERO, size, color)
	return batch.build()

static func ship() -> Node3D:
	return FleetArt.model("range")

static func cockpit_detail() -> Node3D:
	var batch := GeometryBatch.new()
	var trim := Color("#37616e")
	for side in [-1.0, 1.0]:
		var x: float = side * 1.12
		batch.box(Vector3(x, -0.7, -2.28), Vector3(0.32, 0.24, 1.45), trim, Color("#13232c"))
		batch.box(Vector3(x, -0.7, -3.12), Vector3(0.16, 0.14, 0.5), AMBER)
		batch.ring(Vector3(x, -0.7, -3.38), 0.07, AMBER, 8)
		for i in range(6):
			batch.box(Vector3(x, -0.565, -2.75 + i * 0.19), Vector3(0.28, 0.035, 0.06), trim)
		batch.box(Vector3(x, -0.88, -1.91), Vector3(0.46, 0.2, 0.37), trim)
		batch.outline(PackedVector3Array([Vector3(side * 1.5, -0.86, -1.79), Vector3(side * 1.82, -0.6, -2.0), Vector3(side * 2.0, -0.55, -2.2)]), trim, false)
		batch.box(Vector3(side * 0.63, -0.94, -1.69), Vector3(0.5, 0.28, 0.05), trim, Color("#08131d"))
		for i in range(5):
			batch.box(Vector3(side * (0.44 + i * 0.085), -0.9, -1.654), Vector3(0.025, 0.07 + (i % 3) * 0.025, 0.008), Color("#397c85"))
		batch.outline(PackedVector3Array([Vector3(side * 0.36, -1.11, -1.65), Vector3(side * 0.9, -1.11, -1.65), Vector3(side * 1.03, -1.3, -1.65)]), trim, false)
	batch.box(Vector3(0, -0.79, -1.76), Vector3(0.65, 0.07, 0.12), trim)
	for i in range(11):
		batch.line(Vector3(-0.28 + i * 0.056, -0.77, -1.69), Vector3(-0.28 + i * 0.056, -0.805, -1.69), Color("#59898d"))
	return batch.build()

static func tower() -> Node3D:
	return GroundArt.tower("ignis")

static func ground_point(x: float, travel: float, branching: bool = false) -> Vector3:
	var cliff: float = maxf(0.0, absf(x) - 12.0)
	var offset := GroundRoute.lateral_offset(travel) if branching else 0.0
	if branching:
		cliff = minf(cliff, maxf(0.0, absf(x - offset) - 10.0))
	var height: float = cliff * 0.4 + sin(travel * 0.043 + x * 0.17) * minf(8.0, cliff * 0.33)
	# Keep the full steering envelope and the neighbouring low-tier
	# collision cells. A turning branch requires additional lateral room.
	var shoulder := minf(absf(x), absf(x - offset))
	var edge := FlightState.WIDE_HALF_WIDTH + 12.0 + 26.0 * smoothstep(0.0, 2.0, offset)
	if shoulder > edge:
		var ridge := GroundArt.TerrainRange.ridge_height(x, travel, cliff)
		height = lerpf(height, ridge, smoothstep(edge, edge + 18.0, shoulder))
	return Vector3(FlightState.rail_point(travel).x + x, height - 1.0, -travel)

static func canyon_clearance(point: Vector3, branching: bool, icy: bool, radius: float) -> float:
	var row := floorf(-point.z / 8.0) * 8.0
	var v := (-point.z - row) / 8.0
	var x := point.x - lerpf(FlightState.rail_point(row).x, FlightState.rail_point(row + 8).x, v)
	if x - radius < -108.0 or x + radius > (153.0 if branching else 108.0):
		return -INF
	var column := floorf(x / 9.0) * 9.0
	var u := (x - column) / 9.0
	var a := ground_point(column, row, branching).y
	var b := ground_point(column + 9, row, branching).y
	var c := ground_point(column, row + 8, branching).y
	var d := ground_point(column + 9, row + 8, branching).y
	# The two meshes split the same sloping quad on opposite diagonals.
	var height: float
	if icy:
		height = a + u * (b - a) + v * (d - b) if u >= v else a + u * (d - c) + v * (c - a)
	else:
		height = a + u * (b - a) + v * (c - a) if u + v <= 1 else d + (1 - u) * (c - d) + (1 - v) * (b - d)
	return point.y - height - radius - 0.35 # Includes cockpit shake and road markings.

static func ground_horizon(icy: bool = false) -> Node3D:
	var key: String = "cryo_horizon" if icy else "ground_horizon"
	var cached: Node3D = cached_model(key)
	if cached != null:
		return cached
	var batch := GeometryBatch.new()
	for row in range(40):
		for column in range(40):
			var points := PackedVector3Array()
			for corner in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]:
				var x: float = (column - 20 + corner.x) * 1000
				var z: float = (row - 20 + corner.y) * 1000
				var y: float = -22 - absf(sin(x * 0.002) * cos(z * 0.0015)) * 12
				points.append(Vector3(x, y, z))
			batch.surface(points, PackedInt32Array([0, 1, 2, 0, 2, 3]), Color("#152e44") if icy else Color("#1d151e"))
	return remember_model(key, batch.build())

static func turret_base() -> Node3D:
	return FleetArt.model("mount_ignis", "ground")

static func turret_head() -> Node3D:
	return FleetArt.model("battery", "ground")

static func enemy_missile(tint: Color = HOSTILE) -> Node3D:
	var projectile := FleetArt.model("interceptor_round")
	projectile.get_child(0).set_instance_shader_parameter(&"nav_tint", tint)
	return projectile

static func _canyon_chunk(start: float, branching: bool, icy: bool, scenery: Array[Transform3D]) -> Node3D:
	var terrain := GeometryBatch.new()
	var points := PackedVector3Array()
	var triangles := PackedInt32Array()
	var solid_faces := PackedVector3Array()
	var q: int = graphics_quality
	var rows: int = 9 if q == 0 else (33 if q == 2 else 17)
	var row_step: float = 128.0 / float(rows - 1)
	var base_cols: int = 13 if q == 0 else (49 if q == 2 else 25)
	var branch_cols: int = 20 if q == 0 else (75 if q == 2 else 38)
	var columns: int = branch_cols if branching else base_cols
	var col_center: float = float(base_cols - 1) * 0.5
	var col_step: float = 108.0 / col_center
	var cover_limit: int = roundi(col_center + 153.0 / col_step)
	for row in rows:
		var travel := start + row * row_step
		# The outer wall follows the branch until it reaches the same 108 m
		# shoulder as the main canyon. Taper it back into the existing ridge.
		var edge := maxf(153.0, GroundRoute.lateral_offset(travel) + 108.0) if branching else 108.0
		for column in columns:
			points.append(ground_point(minf((column - col_center) * col_step, edge), travel, branching))
	for row in (rows - 1):
		for column in range(columns - 1):
			var a := row * columns + column
			var b := a + 1
			var c := a + columns
			var d := c + 1
			if column < cover_limit:
				# Match the two diagonals used by canyon_clearance.
				var cell := PackedInt32Array([a, b, d, a, d, c] if icy else [a, c, b, b, c, d])
				triangles.append_array(cell)
				if branching:
					for index in cell:
						solid_faces.append(points[index])
			else:
				# Skip collapsed triangles where the outer ridge tapers off.
				if points[a] != points[b]:
					triangles.append_array(PackedInt32Array([a, b, d] if icy else [a, c, b]))
				if points[c] != points[d]:
					triangles.append_array(PackedInt32Array([a, d, c] if icy else [b, c, d]))
	terrain.surface(points, triangles, Color.WHITE)
	var chunk := GroundArt.finish_chunk(Node3D.new(), terrain, scenery, "cryo" if icy else "ignis", start, branching)
	if branching:
		# Keep the original collision mesh ending at 153 m. The extra rim
		# shares the terrain draw and normals but never intercepts a shot.
		var cover := ConcavePolygonShape3D.new()
		cover.backface_collision = true
		cover.set_faces(solid_faces)
		chunk.get_child(0).mesh.set_meta("ground_cover", cover)
	return chunk

static func terrain_chunk(start: float, branching: bool = false, icy: bool = false) -> Node3D:
	if icy:
		return _ice_chunk(start, branching)
	branching = branching and start + CHUNK_LENGTH > GroundRoute.FORK and start < GroundRoute.REJOIN
	var q_suffix: String = "" if graphics_quality == 1 else (":q%d" % graphics_quality)
	var key: String = (("branch_terrain:%d" if branching else "terrain:%d") % int(start)) + q_suffix
	var cached: Node3D = cached_model(key)
	if cached != null:
		return cached
	var scenery: Array[Transform3D] = []
	for i in range(6):
		var travel: float = start + 12.0 + i * 19.0
		var side: float = -1.0 if i % 2 == 0 else 1.0
		var rock_x: float = side * (22.0 + (i % 3) * 11.0)
		if branching and absf(rock_x - GroundRoute.lateral_offset(travel)) < 18.0:
			continue
		var center: Vector3 = ground_point(rock_x, travel, branching)
		var size := Vector3(1.0, 0.72 + (i % 3) * 0.36, 1.0)
		scenery.append(GroundArt.placement(center, size, travel * 0.47))
	var station: Vector3 = ground_point(-28.0 if branching or int(start / CHUNK_LENGTH) % 2 == 0 else 28.0, start + 64.0)
	station.y = GroundArt.surface_height(station, GroundArt.surface_plane(station, "ignis", branching))
	var chunk := _canyon_chunk(start, branching, false, scenery)
	GroundArt.add_landmarks(chunk, "canyon_substation", [GroundArt.placement(station, Vector3.ONE)])
	GroundArt.TerrainContact.new().build(chunk, "ignis", branching)
	return remember_model(key, chunk) if start < TERRAIN_CACHE_CHUNKS * CHUNK_LENGTH else chunk

static func _ice_chunk(start: float, branching: bool) -> Node3D:
	branching = branching and start + CHUNK_LENGTH > GroundRoute.FORK and start < GroundRoute.REJOIN
	var q_suffix: String = "" if graphics_quality == 1 else (":q%d" % graphics_quality)
	var key: String = (("cryo_branch:%d" if branching else "cryo_terrain:%d") % int(start)) + q_suffix
	var cached: Node3D = cached_model(key)
	if cached != null:
		return cached
	var scenery: Array[Transform3D] = []
	for i in range(8):
		var travel: float = start + 8 + i * 15
		var x: float = (-1 if i % 2 == 0 else 1) * (25 + (i % 3) * 18)
		if branching and absf(x - GroundRoute.lateral_offset(travel)) < 22:
			continue
		var at: Vector3 = ground_point(x, travel, branching)
		var height := (18.0 + i % 4 * 7) / 22.0
		scenery.append(GroundArt.placement(at, Vector3(1, height, 1), travel * 0.23))
	var chunk := _canyon_chunk(start, branching, true, scenery)
	GroundArt.TerrainContact.new().build(chunk, "cryo", branching)
	return remember_model(key, chunk) if start < TERRAIN_CACHE_CHUNKS * CHUNK_LENGTH else chunk
