extends RefCounted
## One transparent contact surface per land tile. A plane at the object's
## origin would float through the banks and disappear on the opposing slope.

static var material := ShaderMaterial.new()
var vertices := PackedVector3Array()
var triangles := PackedInt32Array()
var distance := PackedVector2Array()
var pigment := PackedVector2Array()
var corners: Dictionary[Vector2i, Vector3] = {}
var sector: String
var branching: bool
var dx: float
var dz: float

static func _static_init() -> void:
	material.shader = preload("res://shaders/terrain_contact.gdshader")

static func _bearings(mesh: Mesh) -> PackedVector3Array:
	if not mesh.has_meta(&"bearing_points"):
		var bottom := mesh.get_aabb().position.y
		var unique := {}
		var points: PackedVector3Array = mesh.get_meta(&"fragment_vertices")
		for p in points:
			if p.y < bottom + 0.09:
				unique[p] = true
		mesh.set_meta(&"bearing_points", PackedVector3Array(unique.keys()))
	return mesh.get_meta(&"bearing_points")

static func seat(id: String, pose: Transform3D, world: String, fork: bool, building := false) -> Transform3D:
	if world not in ["ignis", "cryo", "kharon"]:
		return pose
	var feet := _bearings(FleetArt.mesh_for(id, "ground"))
	if feet.is_empty():
		return pose
	var best := pose
	var lowest := INF
	# A natural outcrop needs a buried root. For buildings, check every
	# pile and try the same site along the contour before lowering a deck.
	for turn in (6 if building else 1):
		var frame := Transform3D(pose.basis.rotated(Vector3.UP, PI * turn / 3.0), pose.origin)
		var gap := -INF if building else INF
		for foot in feet:
			var p := frame * foot
			var clearance := p.y - GroundArt.surface_height(p, GroundArt.surface_plane(p, world, fork))
			gap = maxf(gap, clearance) if building else minf(gap, clearance)
			if building and gap > lowest:
				break
			if not building and gap < -0.085:
				return pose
		if gap < lowest:
			best = frame
			lowest = gap
			if gap < -0.085:
				break
	best.origin.y -= maxf(0.0, lowest + 0.085)
	return best

static func _footprint(mesh: Mesh) -> Rect2:
	if mesh.has_meta(&"footprint"):
		return mesh.get_meta(&"footprint")
	# Measure just the bearing part of each authored mesh. A tall canopy
	# or roof overhang should not produce a solid black disk at its base.
	var floor_band := minf(1.22, mesh.get_aabb().size.y * 0.32)
	var extent := Rect2()
	var points: PackedVector3Array = mesh.get_meta(&"fragment_vertices")
	for p in points:
		if p.y <= floor_band:
			extent = extent.expand(Vector2(p.x, p.z))
	mesh.set_meta(&"footprint", extent)
	return extent

func build(tile: Node3D, world: String, fork: bool, bearings: Array[Transform3D] = []) -> void:
	if world == "thalassa":
		return
	sector = world
	branching = fork
	var scale := 2.0 if VectorArt.graphics_quality == 0 else (0.5 if VectorArt.graphics_quality == 2 else 1.0)
	dx = (10.0 if sector == "kharon" else 9.0) * scale
	dz = 8.0 * scale
	var overlay: MeshInstance3D
	for child in tile.get_children():
		if child is MultiMeshInstance3D:
			_bank(child.multimesh)
		elif child is MeshInstance3D and child.mesh.has_meta(&"terrain_contact"):
			overlay = child
	for foot in bearings:
		_patch(foot, Vector2.ZERO, Vector2.ONE, 0.69, 0.74)
	if vertices.is_empty():
		if overlay != null:
			overlay.hide()
		return
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_INDEX] = triangles
	arrays[Mesh.ARRAY_TEX_UV] = distance
	arrays[Mesh.ARRAY_TEX_UV2] = pigment
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	mesh.set_meta(&"decorative_ground_cover", true)
	mesh.set_meta(&"terrain_contact", true)
	if overlay == null:
		overlay = MeshInstance3D.new()
		overlay.material_override = material
		overlay.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		overlay.visibility_range_end = 318.0
		tile.add_child(overlay)
	# A fresh mesh preserves the cached placements for subsequent visits.
	overlay.mesh = mesh
	overlay.show()

func _bank(bank: MultiMesh) -> void:
	var sedge := bank.has_meta(&"decorative_ground_cover")
	if not sedge and not bank.has_meta(&"ground_model"):
		return
	var id: String = bank.get_meta(&"ground_model", "sedge")
	var plant := bank.has_meta(&"species")
	var pier := 12.0 if id == "ruin_arch" else (4.73 if id == "vista_cryo" else 0.0)
	var bounds := Rect2(-1.6, -1.15, 3.2, 2.30) if sedge else _footprint(bank.mesh)
	var centre := bounds.get_center()
	var radii := bounds.size * (0.74 if plant else 0.92) + Vector2.ONE * (0.61 if sedge else 1.13)
	var density := 0.30 if sedge else (0.54 if plant else 0.72)
	var angular := 0.67 if sector == "vespera" and not plant else 0.0
	for i in bank.instance_count:
		var pose := bank.get_instance_transform(i)
		if pose.origin.y < -100.0:
			continue # Crushed scenery in the current Xylo sortie.
		if pier > 0.0:
			var half_pier := Vector2((bounds.size.x - 2.0 * pier) * 0.96, radii.y)
			for side: float in [-1.0, 1.0]:
				_patch(pose, Vector2(side * pier, 0), half_pier, density, 0.23)
		else:
			_patch(pose, centre, radii, density, angular)

func _patch(pose: Transform3D, offset: Vector2, radii: Vector2, density: float, angular: float) -> void:
	var origin := pose * Vector3(offset.x, 0, offset.y)
	var at := Vector2(origin.x, origin.z)
	var span := radii * Vector2(pose.basis.x.length(), pose.basis.z.length())
	var axis := Vector2(pose.basis.x.x, pose.basis.x.z).normalized()
	var across := axis / span.x
	var ahead := axis.orthogonal() / span.y
	var paint := Vector2(density, angular)
	if sector in ["xylo", "vespera"]:
		var first := vertices.size()
		for uv: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1)]:
			var point := at + axis * span.x * uv.x + axis.orthogonal() * span.y * uv.y
			vertices.append(Vector3(point.x, -0.971, point.y))
			pigment.append(paint)
			distance.append(uv)
		triangles.append_array(PackedInt32Array([first, first + 1, first + 2, first, first + 2, first + 3]))
		return
	var radius := axis.abs() * span.x + axis.orthogonal().abs() * span.y
	var x := at.x - FlightState.rail_point(-at.y).x
	var reach := radius.x + 0.057 * (radius.y + dz)
	var start := floori((x - reach) / dx)
	var count := ceili((x + reach) / dx) - start + 1
	var row := floori((-at.y - radius.y) / dz)
	for j in range(row, ceili((-at.y + radius.y) / dz) + 1):
		for i in count:
			var key := Vector2i(start + i, j)
			if not corners.has(key):
				corners[key] = GroundArt._height_sample(key.x * dx, key.y * dz, sector, branching)
			var p := corners[key]
			var delta := Vector2(p.x, p.z) - at
			vertices.append(p + Vector3.UP * 0.032)
			distance.append(Vector2(delta.dot(across), delta.dot(ahead)))
			pigment.append(paint)
			if j == row or i == 0:
				continue
			var d := vertices.size() - 1
			var a := d - count - 1
			var b := a + 1
			var c := d - 1
			# The diagonal must match the actual rendered face on either bank.
			triangles.append_array(PackedInt32Array([a, c, b, b, c, d] if sector == "ignis" else [a, b, d, a, d, c]))
