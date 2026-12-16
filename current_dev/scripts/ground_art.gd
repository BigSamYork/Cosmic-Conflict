class_name GroundArt
extends RefCounted

const SURFACE := preload("res://shaders/ground_surface.gdshader")
const TerrainRange := preload("res://scripts/terrain_range.gd")
const TerrainContact := preload("res://scripts/terrain_contact.gd")
static var materials: Dictionary[String, ShaderMaterial] = {}
const BUILDINGS := {
	"ignis": ["crucible", "kiln_battery", "exchange"],
	"cryo": ["observatory", "borehead", "greenhouse"],
	"vespera": ["arcade", "lantern_hotel", "sky_exchange"],
	"xylo": ["reed_lodge", "seed_vault", "canopy_clinic"],
	"thalassa": ["wave_station", "lighthouse", "nursery"],
	"kharon": ["windcatcher", "cistern", "caravanserai"],
}
const PLANTS := {
	"ignis": ["aloe", "emberbell", "ash_fan"],
	"cryo": ["rime_spruce", "frost_cushion", "willow"],
	"vespera": ["ginkgo", "wisteria", "cycad"],
	"xylo": ["pitchers", "shield_fern", "mangrove"],
	"thalassa": ["kelp", "bladderwrack", "lotus"],
	"kharon": ["barrel_bloom", "yucca", "acacia"],
}
static var foliage_material := ShaderMaterial.new()
static var plant_shapes: Dictionary[String, ConcavePolygonShape3D] = {}

static func _static_init() -> void:
	foliage_material.shader = preload("res://shaders/foliage.gdshader")

static func tower(sector: String) -> Node3D:
	var model := FleetArt.model("tower_" + sector, "ground")
	# Approach lights take over when the foundation and crown become subpixel.
	var marker := GeometryBatch.new()
	for side in [-1.0, 1.0]:
		marker.line(Vector3(side * 1.42, -4.7, 1.63), Vector3(side * 0.55, 4.2, 0.84), Color("#f3b879"))
	marker.line(Vector3(-1.42, -4.7, 1.63), Vector3(1.42, -4.7, 1.63), VectorArt.AMBER)
	var lights := VectorArt.lines(marker.edges, Color.WHITE, marker.edge_colors)
	lights.visibility_range_begin = 250.0
	model.add_child(lights)
	return model

static func placement(at: Vector3, size: Vector3, heading: float = 0.0) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, heading).scaled_local(size), at)

static func _height_sample(x: float, travel: float, sector: String, branching: bool) -> Vector3:
	if sector == "kharon":
		return FrontierArt.floor_point(x, travel, sector, branching)
	return VectorArt.ground_point(x, travel, branching)

static func surface_plane(at: Vector3, sector: String, branching: bool) -> Plane:
	if sector not in ["ignis", "cryo", "kharon"]:
		return Plane(Vector3.UP, FrontierArt.SEA_LEVEL if sector == "thalassa" else -1.0)
	# Sample the rendered triangles. On a steep bank, evaluating the continuous
	# terrain function at the root instead can leave an entire plant airborne.
	var scale_factor := 2.0 if VectorArt.graphics_quality == 0 else (0.5 if VectorArt.graphics_quality == 2 else 1.0)
	var dx := (10.0 if sector == "kharon" else 9.0) * scale_factor
	var dz := 8.0 * scale_factor
	var row := floorf(-at.z / dz) * dz
	var v := (-at.z - row) / dz
	var x := at.x - lerpf(FlightState.rail_point(row).x, FlightState.rail_point(row + dz).x, v)
	var column := floorf(x / dx) * dx
	var u := (x - column) / dx
	var a := _height_sample(column, row, sector, branching)
	var b := _height_sample(column + dx, row, sector, branching)
	var c := _height_sample(column, row + dz, sector, branching)
	var d := _height_sample(column + dx, row + dz, sector, branching)
	var face: Plane
	if sector == "ignis":
		face = Plane(a, b, c) if u + v <= 1.0 else Plane(b, d, c)
	else:
		face = Plane(a, b, d) if u >= v else Plane(a, d, c)
	return -face if face.normal.y < 0.0 else face

static func surface_height(at: Vector3, face: Plane) -> float:
	return (face.d - face.normal.x * at.x - face.normal.z * at.z) / face.normal.y

static func footing_heights(pose: Transform3D, sector: String, half_extents: Vector2) -> Vector2:
	# Use the installation's own vertical axis, including the small rise of a
	# rail frame. A rectangular footing can cross several terrain triangles.
	var span := Vector2(INF, -INF)
	var local := pose.affine_inverse()
	for x: float in [-half_extents.x, 0.0, half_extents.x]:
		for z: float in [-half_extents.y, 0.0, half_extents.y]:
			var p := pose * Vector3(x, 0, z)
			p.y = surface_height(p, surface_plane(p, sector, true))
			var y := (local * p).y
			span = Vector2(minf(span.x, y), maxf(span.y, y))
	return span

static func foundation(parent: Node3D, sector: String, half_extents: Vector2,
		heights: Vector2, top: float) -> MeshInstance3D:
	# Retain the authored pivot locations. The foundation fills the distance
	# to the terrain and stays in place when the structure above it breaks.
	var marine := sector == "thalassa"
	var pose := parent.transform
	if not marine:
		var p := pose.origin
		var plane := surface_plane(p, sector, true)
		p.y = surface_height(p, plane)
		var foot := pose.affine_inverse() * p
		StageArt.ground_contact(parent, foot, pose.basis.inverse() * plane.normal, half_extents * 2.05, 0.73)
	var low := heights.x - (2.47 if marine else 0.22)
	if heights.x >= top - 0.02 or sector == "xylo":
		return null
	var kit := IndustrialArt.new()
	var dark := Color("#34454a") if marine else Color("#373f45")
	var steel := Color("#536169") if marine else Color("#62676b")
	var cap := Vector3(half_extents.x, 0.0, half_extents.y)
	var height := top - low
	var depth := minf(height, 0.43)
	kit.box(Vector3.UP * (top - depth * 0.5), cap * 2.07 + Vector3.UP * depth, steel, 0.074)
	if height > depth:
		var axis := Vector3.UP
		var r := minf(half_extents.x, half_extents.y)
		kit.rod(axis * low, axis * (top - depth * 0.65), r * 0.94, dark, IndustrialArt.FRAME, 12, r * 0.81)
		if height > 0.91:
			kit.rod(axis * (top - 0.86), axis * (top - 0.37), r * 0.89, steel, IndustrialArt.STEEL, 12, r * 1.03)
			for sx: float in [-1.0, 1.0]:
				for sz: float in [-1.0, 1.0]:
					var spur := cap * Vector3(sx, 0.0, sz)
					var toe := spur * 0.64 + axis * low
					kit.rail(toe, spur * 0.88 + axis * (top - 0.32), Vector2(0.34, 0.39), dark)
					kit.rail(toe, spur * 0.48 + axis * (top - 0.62), Vector2(0.23, 0.24), steel)
	var base := kit.instance()
	base.name = "Foundation"
	parent.add_child(base)
	return base

static func seat_piers(pose: Transform3D, radius: float, sector: String, branching: bool) -> Transform3D:
	# The two ends stand on separate terrain triangles. Sink the higher
	# pier into the slope to keep the opening upright and both ends planted.
	var base := INF
	for signum: float in [-1.0, 1.0]:
		var foot := pose * Vector3(signum * radius, 0.0, 0.0)
		base = minf(base, surface_height(foot, surface_plane(foot, sector, branching)))
	pose.origin.y = base
	return pose

static func _ground_normals(vertices: PackedVector3Array, colors: PackedColorArray, sector: String, branching: bool) -> PackedVector3Array:
	var normals := PackedVector3Array()
	normals.resize(vertices.size())
	if sector not in ["ignis", "cryo", "kharon"]:
		normals.fill(Vector3.UP)
		return normals
	# Sample the same height field beyond both ends of each chunk. Shared
	# vertices get the same lighting even when their neighbours stream out.
	var corners: Dictionary[Vector3, Vector4] = {}
	var step_x := 10.0 if sector == "kharon" else 9.0
	var edge := 160.0 if sector == "kharon" else 108.0
	for i in vertices.size():
		var p := vertices[i]
		if not corners.has(p):
			var travel := -p.z
			var x := p.x - FlightState.rail_point(travel).x
			var east := _height_sample(x + step_x, travel, sector, branching)
			var west := _height_sample(x - step_x, travel, sector, branching)
			var north := _height_sample(x, travel + 8.0, sector, branching)
			var south := _height_sample(x, travel - 8.0, sector, branching)
			var n := (east - west).cross(north - south).normalized()
			# Glacial powder softens the transition from a shelf to the
			# channel. The collision and the compacted ice beneath stay put.
			if sector == "cryo" and absf(x) < edge:
				var cover := TerrainRange.relief.get_noise_2d(x * 2.05, travel * 0.92)
				var width := smoothstep(14.0, 39.0, absf(x)) * (1.0 - smoothstep(69.0, edge, absf(x)))
				var mask := clampf(0.49 + 0.48 * cover, 0.0, 0.82) * width * smoothstep(-128.0, -96.0, travel)
				var nx := _height_sample(x + 18.0, travel, sector, branching)
				var px := _height_sample(x - 18.0, travel, sector, branching)
				var smoothed := (nx - px).cross(north - south).normalized()
				n = n.lerp(smoothed, mask).normalized()
			# Estimate how much sky the two opposing banks obscure. A
			# tilted plane has zero curvature, while a hollow loses fill.
			var valley := maxf(east.y + west.y - 2.0 * p.y, 0.0) / step_x
			valley += maxf(north.y + south.y - 2.0 * p.y, 0.0) / 8.0
			var fade := 1.0 - smoothstep(edge - 24.0, edge, absf(x))
			fade *= smoothstep(-128.0, -96.0, travel)
			var light := 1.0 - 0.27 * smoothstep(0.09, 0.99, valley) * fade
			corners[p] = Vector4(n.x, n.y, n.z, light)
		var sample := corners[p]
		normals[i] = Vector3(sample.x, sample.y, sample.z)
		colors[i] *= Color(sample.w, sample.w, sample.w)
	return normals

# The flight surface follows the course mesh exactly. Repeated Blender scenery
# shares one GPU instance batch per chunk, including on cached return trips.
static func finish_chunk(model: Node3D, floor_mesh: GeometryBatch, props: Array[Transform3D], sector: String, start: float, branching: bool) -> Node3D:
	if not floor_mesh.vertices.is_empty() and not materials.has(sector):
		var material := ShaderMaterial.new()
		material.shader = SURFACE
		material.set_shader_parameter("swatch", load("res://assets/ground/%s_surface.png" % sector))
		var deposits := preload("res://assets/ground/ignis_basalt.png") if sector == "ignis" else preload("res://assets/ground/sea_detail.png")
		material.set_shader_parameter("deposits_map", deposits)
		material.set_shader_parameter("surface_id", SectorCatalog.AVAILABLE.find(sector))
		if sector == "cryo":
			material.set_shader_parameter("cryo_snow_map", preload("res://assets/ground/cryo_snow.png"))
		materials[sector] = material
	if not floor_mesh.vertices.is_empty():
		var normals := _ground_normals(floor_mesh.vertices, floor_mesh.face_colors, sector, branching)
		var floor_surface := VectorArt.solid(floor_mesh.vertices, floor_mesh.indices, Color.WHITE, floor_mesh.face_colors, normals)
		TerrainRange.new().extend(floor_surface.mesh, start, sector, branching)
		floor_surface.material_override = materials[sector]
		model.add_child(floor_surface)
	var familiar: Array[Transform3D] = []
	var landmarks: Array[Transform3D] = []
	var block := floori(start / VectorArt.CHUNK_LENGTH)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(Vector2i(block, sector.hash()))
	var slot := -1
	if not props.is_empty() and posmod(block, 4) != 3:
		var first := rng.randi_range(0, props.size() - 1)
		for i in range(props.size()):
			var candidate := (first + i) % props.size()
			var at := props[candidate].origin
			var lateral := at.x - FlightState.rail_point(-at.z).x
			if absf(lateral) >= 31 and (not branching or absf(lateral - GroundRoute.lateral_offset(-at.z)) >= 30):
				slot = candidate
				break
	for i in range(props.size()):
		var pose := props[i]
		if sector in ["ignis", "cryo", "kharon"]:
			pose.origin.y = surface_height(pose.origin, surface_plane(pose.origin, sector, branching))
		if i == slot:
			var variant := posmod(block + hash(Vector2i(floori(block / 3.0), sector.hash())), 3)
			pose.basis = pose.basis.orthonormalized().scaled_local(Vector3.ONE * rng.randf_range(0.89, 1.13))
			var building: String = sector + "_" + BUILDINGS[sector][variant]
			add_landmarks(model, building, [TerrainContact.seat(building, pose, sector, branching, true)])
			continue
		# Broad districts change the mix, with irregular transitions inside each district.
		var at := pose.origin
		var district := sin(at.z * 0.0061 + sector.length()) + cos(at.z * 0.0022)
		var seed_value := hash(Vector2i(roundi(at.x * 4), roundi(at.z * 4)))
		var fraction := float(posmod(seed_value, 997)) / 997.0
		if fraction < clampf(0.43 + district * 0.17, 0.13, 0.78):
			var size := 0.83 + fraction * 0.36
			pose.basis = pose.basis.rotated(Vector3.UP, (fraction - 0.31) * 0.92).scaled_local(Vector3(size, 0.79 + 0.43 * (1.0 - fraction), size))
			if sector == "cryo":
				pose = seat_piers(pose, 4.73, sector, branching)
			landmarks.append(TerrainContact.seat("vista_" + sector, pose, sector, branching))
		else:
			familiar.append(TerrainContact.seat("landmark_" + sector, pose, sector, branching))
	add_landmarks(model, "landmark_" + sector, familiar)
	add_landmarks(model, "vista_" + sector, landmarks)
	_plant_banks(model, sector, start, branching, props, rng)
	return model

static func _plant_banks(model: Node3D, sector: String, start: float, branching: bool, props: Array[Transform3D], rng: RandomNumberGenerator) -> void:
	var block := floori(start / VectorArt.CHUNK_LENGTH)
	for bank in range(2):
		var poses: Array[Transform3D] = []
		var species := posmod(block + bank + sector.length(), 3)
		var plant: String = PLANTS[sector][species]
		var spreading := plant in ["frost_cushion", "barrel_bloom", "aloe", "ash_fan", "yucca"]
		var side := -1.0 if bank == 0 else 1.0
		var center_x := side * rng.randf_range(23, 44)
		var center_z := start + rng.randf_range(21, 106)
		for _i in range(rng.randi_range(3, 6)):
			var lateral := center_x + rng.randf_range(-6, 6)
			var travel := center_z + rng.randf_range(-14, 14)
			if branching and absf(lateral - GroundRoute.lateral_offset(travel)) < 19:
				continue
			var at := Vector3(FlightState.rail_point(travel).x + lateral, 0.0, -travel)
			var clear := true
			for prop in props:
				if Vector2(prop.origin.x - at.x, prop.origin.z - at.z).length_squared() < 140:
					clear = false
					break
			if clear:
				var scale := rng.randf_range(0.72, 1.23)
				var yaw := rng.randf_range(0, TAU)
				for other in poses:
					if Vector2(other.origin.x - at.x, other.origin.z - at.z).length_squared() < 23.0:
						clear = false
						break
				if not clear:
					continue
				var face := surface_plane(at, sector, branching)
				at.y = surface_height(at, face)
				var pose := placement(at, Vector3.ONE * scale, yaw)
				# Low clumps follow the slope. Trees keep a predominantly upright trunk.
				pose.basis = Basis(Quaternion(Vector3.UP, face.normal).slerp(Quaternion.IDENTITY, 0.18 if spreading else 0.83)) * pose.basis
				poses.append(pose)
		add_landmarks(model, sector + "_" + plant, poses, true, sector == "thalassa")

static func add_landmarks(model: Node3D, id: String, props: Array[Transform3D], foliage: bool = false, floating: bool = false) -> void:
	if props.is_empty():
		return
	var instances := MultiMesh.new()
	instances.transform_format = MultiMesh.TRANSFORM_3D
	# With custom instance data the Compatibility renderer also reads the
	# color attribute. Explicit white preserves the baked vertex pigments.
	instances.use_colors = foliage
	instances.use_custom_data = foliage
	instances.mesh = FleetArt.mesh_for(id, "ground")
	instances.instance_count = props.size()
	instances.set_meta("placements", props)
	instances.set_meta(&"ground_model", id)
	if foliage:
		instances.set_meta("species", id)
	for i in range(props.size()):
		instances.set_instance_transform(i, props[i])
		if foliage:
			instances.set_instance_color(i, Color.WHITE)
			var at := props[i].origin
			# A positive marker also carries the plant's yaw. Convert course
			# surge to local coordinates before the instance transform runs.
			var heading := 1.0 + fposmod(props[i].basis.get_euler().y, TAU) if floating else 0.0
			instances.set_instance_custom_data(i, Color(at.x, at.z, heading, props[i].basis.get_scale().y))
	var terrain_prop := MultiMeshInstance3D.new()
	terrain_prop.multimesh = instances
	terrain_prop.material_override = foliage_material if foliage else FleetArt.scenery
	if foliage:
		terrain_prop.extra_cull_margin = 3.0
	terrain_prop.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	model.add_child(terrain_prop)

static func plant_hull(instances: MultiMesh) -> ConcavePolygonShape3D:
	var species: String = instances.get_meta("species")
	if species.begins_with("thalassa_") or species in ["ignis_emberbell", "ignis_aloe", "xylo_shield_fern"]:
		return null
	if plant_shapes.has(species):
		return plant_shapes[species]
	# The Blender garden exporter bakes the frame finish into UV.x for wood.
	# Three fleshy species instead use the paint finish for their solid bodies.
	var finish := 0.15 if species in ["xylo_pitchers", "kharon_barrel_bloom", "cryo_frost_cushion"] else 0.18
	var arrays := instances.mesh.surface_get_arrays(0)
	var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var faces := PackedVector3Array()
	for i in range(0, indices.size(), 3):
		if absf(uv[indices[i]].x - finish) < 0.002:
			faces.append(vertices[indices[i]])
			faces.append(vertices[indices[i + 1]])
			faces.append(vertices[indices[i + 2]])
	var shape: ConcavePolygonShape3D
	if not faces.is_empty():
		shape = ConcavePolygonShape3D.new()
		shape.backface_collision = true
		shape.set_faces(faces)
	plant_shapes[species] = shape
	return shape
