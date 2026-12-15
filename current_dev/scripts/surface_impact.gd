extends RefCounted

const Art := preload("res://scripts/industrial_art.gd")
const Stone := preload("res://scripts/impact_stone.gd")
static var splinter: ArrayMesh
static var sheath: ArrayMesh

static func chip() -> ArrayMesh:
	if splinter == null:
		var art := Art.new()
		Stone.chip(art, Vector3.ZERO, Vector3(0.71, 0.91, 0.52), Basis.IDENTITY, Color.WHITE, 0.4867)
		splinter = art.mesh()
	return splinter

# Each parcel is stretched along the velocity vector in the vertex shader.
# Encode the initial travel, crosswind seed and thermal layer on its corners.
static func wake() -> ArrayMesh:
	if sheath != null:
		return sheath
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for layer in 3:
		var count := [14, 28, 18][layer] as int
		for i in count:
			var t := (i + 0.5) / count
			var seed := fmod(i * 0.618034 + layer * 0.293, 1.0)
			var angle := seed * TAU
			var axis := Vector3(cos(angle), sin(angle), -t)
			for corner: Vector2 in [Vector2.ZERO, Vector2.RIGHT, Vector2.ONE, Vector2.ZERO, Vector2.ONE, Vector2.DOWN]:
				st.set_uv(corner)
				st.set_uv2(Vector2(layer, seed))
				st.add_vertex(axis)
	st.index()
	sheath = st.commit()
	sheath.custom_aabb = AABB(Vector3(-2, -2, -1.17), Vector3(4, 4, 1.46))
	return sheath

# A scar cannot cut a hole in a streamed terrain chunk. Anchor the black
# floor just above the rendered triangles and build up a bank of displaced
# material around it. A glancing strike throws a higher lip downrange.
static func crater(floor_at: Callable, arrival: Vector3, seed: float, ram: bool) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	const RADII := [0.0, 0.12, 0.25, 0.336, 0.397, 0.452, 0.493, 0.54, 0.632, 0.781, 0.918, 1.0]
	const LIP := [0.0, 0.016, 0.035, 0.082, 0.168, 0.445, 0.804, 0.671, 0.355, 0.16, 0.075, 0.0]
	var azimuth := Vector2(arrival.x, arrival.z).normalized()
	var size := 5.91 if ram else 7.77
	var sectors := 54 if VectorArt.graphics_quality == 0 else 89
	var previous := PackedVector3Array()
	var attributes := PackedVector2Array()
	for k in RADII.size():
		var row := PackedVector3Array()
		var coordinates := PackedVector2Array()
		for i in sectors:
			var a := TAU * i / sectors
			var radial := Vector2(cos(a), sin(a))
			var downrange := 0.0 if ram else radial.dot(azimuth)
			var r: float = RADII[k]
			var broad := 0.117 * sin(a * 3.0 + seed) + 0.048 * cos(a * 7.0 + seed * 0.721)
			var vein := 0.53 * sin(a * 11.0 + seed + r * 3.157) + 0.47 * cos(a * 19.0 - seed + r * 4.18)
			var torn := (broad + 0.037 * vein) * (0.49 if ram else 1.0)
			var radius := size * r * (1.0 + 0.148 * downrange + torn)
			var width := 0.91 + 0.317 * downrange + 0.37 * vein
			var uplift: float = LIP[k] * width * (0.624 if ram else 1.0)
			var p := Vector3(radial.x, 0.0, radial.y) * radius
			p.y = floor_at.call(p.x, p.z) + 0.066 + uplift
			row.append(p)
			coordinates.append(Vector2(r, uplift))
		if k > 0:
			for i in sectors:
				var j := (i + 1) % sectors
				_face(st, previous[i], row[i], row[j], attributes[i], coordinates[i], coordinates[j])
				if k > 1:
					_face(st, previous[i], row[j], previous[j], attributes[i], coordinates[j], attributes[j])
		previous = row
		attributes = coordinates
	st.generate_normals()
	st.index()
	return st.commit()

static func _face(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3,
		u: Vector2, v: Vector2, w: Vector2) -> void:
	st.set_smooth_group(0)
	st.set_uv(u)
	st.add_vertex(a)
	st.set_uv(v)
	st.add_vertex(b)
	st.set_uv(w)
	st.add_vertex(c)
