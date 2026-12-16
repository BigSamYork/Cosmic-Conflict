extends RefCounted

# A single opaque surface carries each moving hazard. UV.x controls the
# lamps and UV.y selects bare steel or the reflective glazing in a recess.
const STEEL := 0.29
const GLASS := 0.44
const SEAL := Color("#1b222b")
const TRIM := Color("#5c666d")
const PRIMER := Color("#827b79")
const WINDOW := Color("#29404e")

static var carriage_mesh: ArrayMesh
static var floe_mesh: ArrayMesh

static func _face(st: SurfaceTool, points: PackedVector3Array, outward: Vector3, color: Color, emission: float = 0.0, finish: float = 0.0) -> void:
	var normal := (points[1] - points[0]).cross(points[2] - points[0]).normalized()
	var reverse := normal.dot(outward) >= 0.0
	if not reverse:
		normal = -normal
	for i in range(1, points.size() - 1):
		for index: int in [0, i + 1 if reverse else i, i if reverse else i + 1]:
			st.set_normal(normal)
			st.set_color(color)
			st.set_uv(Vector2(emission, finish))
			st.add_vertex(points[index])

static func _box(st: SurfaceTool, at: Vector3, size: Vector3, color: Color, emission: float = 0.0, finish: float = 0.0) -> void:
	var half := size * 0.5
	for axis: Vector3 in [Vector3.RIGHT, Vector3.UP, Vector3.BACK]:
		var u: Vector3 = Vector3.UP if axis == Vector3.RIGHT else Vector3.RIGHT
		var v: Vector3 = axis.cross(u)
		for signum: float in [-1.0, 1.0]:
			var center: Vector3 = at + axis * half * signum
			var p: Vector3 = u * half
			var q: Vector3 = v * half
			_face(st, PackedVector3Array([center - p - q, center + p - q, center + p + q, center - p + q]), axis * signum, color, emission, finish)

static func _axle(st: SurfaceTool, at: Vector3, radius: float, length: float, tint: Color, finish: float = STEEL) -> void:
	var left := PackedVector3Array()
	var right := PackedVector3Array()
	var half := Vector3.RIGHT * length * 0.5
	for i in range(16):
		var angle := i * TAU / 16.0
		var rim := at + Vector3(0.0, cos(angle), sin(angle)) * radius
		left.append(rim - half)
		right.append(rim + half)
	for i in range(16):
		var j := (i + 1) % 16
		var n := (left[i] + left[j]) * 0.5 + half - at
		_face(st, PackedVector3Array([left[i], left[j], right[j], right[i]]), n, tint, 0.0, finish)
	_face(st, left, Vector3.LEFT, tint, 0.0, finish)
	_face(st, right, Vector3.RIGHT, tint, 0.0, finish)

static func _bogie(st: SurfaceTool, z: float) -> void:
	_box(st, Vector3(0, -1.86, z), Vector3(3.72, 0.54, 3.12), Color("#353b40"))
	for offset: float in [-0.97, 0.97]:
		var station := Vector3(0, -2.07, z + offset)
		_axle(st, station, 0.153, 4.21, TRIM)
		for side: float in [-1.0, 1.0]:
			var lateral := Vector3.RIGHT * side
			_axle(st, station + lateral * 1.82, 0.53, 0.34, SEAL, 0.0)
			_axle(st, station + lateral * 1.98, 0.395, 0.151, Color("#454953"))
			_axle(st, station + lateral * 2.121, 0.246, 0.32, TRIM)
			_axle(st, station + lateral * 2.265, 0.139, 0.099, Color("#899193"))
	for side: float in [-1.0, 1.0]:
		_box(st, Vector3(side * 2.147, -1.991, z), Vector3(0.217, 0.267, 2.351), TRIM, 0, STEEL)
		for j in [-1, 1]:
			var spring := Vector3(side * 2.127, -1.766, z + j * 0.614)
			_box(st, spring, Vector3(0.251, 0.482, 0.379), SEAL)
			for i in range(4):
				_box(st, spring + Vector3.UP * (i - 1.5) * 0.103, Vector3(0.329, 0.057, 0.443), TRIM, 0, STEEL)

static func _window(st: SurfaceTool, side: float, at: Vector3, width: float, height: float) -> void:
	# Return the metal rim to a pane seated behind its rubber seal.
	var frame := PackedVector3Array()
	var pane := PackedVector3Array()
	var n := Vector3.RIGHT * side
	for corner: Vector2 in [Vector2(-0.78, -1), Vector2(0.78, -1), Vector2(1, -0.76), Vector2(1, 0.76),
			Vector2(0.78, 1), Vector2(-0.78, 1), Vector2(-1, 0.76), Vector2(-1, -0.76)]:
		var along := Vector3.BACK * corner.x * width * 0.5
		var rise := Vector3.UP * corner.y * height * 0.5
		frame.append(at + along + rise)
		pane.append(at + along * 0.921 + rise * 0.888 - n * 0.053)
	for i in range(frame.size()):
		var j := (i + 1) % frame.size()
		var edge := (frame[i] + frame[j]) * 0.5 - at
		_face(st, PackedVector3Array([frame[i], frame[j], frame[j] - n * 0.136, frame[i] - n * 0.136]), edge, TRIM)
		_face(st, PackedVector3Array([frame[i], frame[j], pane[j], pane[i]]), n, SEAL)
	_face(st, pane, n, WINDOW, 0.0, GLASS)

static func _saloon(st: SurfaceTool, side: float) -> void:
	# Sill, cornice and pillars lap the inner shell. Door leaves sit in
	# shallow pockets between the side panels, with a continuous step below.
	_box(st, Vector3(side * 2.55, 1.11, -0.868), Vector3(0.264, 0.291, 14.38), TRIM)
	_box(st, Vector3(side * 2.54, -1.119, -0.868), Vector3(0.269, 0.251, 14.38), TRIM)
	for i in range(9):
		var z := -7.986 + i * 1.78
		_box(st, Vector3(side * 2.606, -0.017, z), Vector3(0.202, 2.284, 0.157), PRIMER)
		if i == 8:
			break
		z += 0.89
		if i in [2, 6]:
			_box(st, Vector3(side * 2.553, 0, z), Vector3(0.142, 2.184, 1.724), SEAL)
			for signum: float in [-1.0, 1.0]:
				var center := Vector3(side * 2.61, -0.071, z + signum * 0.409)
				_box(st, center, Vector3(0.073, 2.077, 0.77), Color("#68595b"))
				_window(st, side, center + Vector3(side * 0.11, 0.524, 0), 0.581, 0.849)
				_box(st, center + Vector3(side * 0.036, -0.239, -signum * 0.323),
					Vector3(0.074, 0.371, 0.047), TRIM, 0.0, STEEL)
			_box(st, Vector3(side * 2.659, -1.126, z), Vector3(0.283, 0.129, 1.647), TRIM, 0.0, STEEL)
			_box(st, Vector3(side * 2.682, 1.108, z), Vector3(0.083, 0.081, 0.549), Color("#ef9461"), 0.54)
		else:
			_box(st, Vector3(side * 2.608, -0.567, z), Vector3(0.218, 1.047, 1.647), PRIMER)
			_box(st, Vector3(side * 2.691, -0.286, z), Vector3(0.082, 0.169, 1.662), Color("#aa633d"))
			_box(st, Vector3(side * 2.556, 0.445, z), Vector3(0.128, 1.127, 1.642), SEAL)
			_window(st, side, Vector3(side * 2.687, 0.447, z), 1.592, 1.036)
			_box(st, Vector3(side * 2.599, 0.452, z + 0.297), Vector3(0.163, 0.967, 0.047), TRIM)
	_box(st, Vector3(side * 2.488, 0.24, 6.728), Vector3(0.164, 1.421, 1.003), SEAL)
	_window(st, side, Vector3(side * 2.641, 0.277, 6.787), 0.936, 1.242)

static func _cab(st: SurfaceTool) -> void:
	# Inclined windshield with two panes returned to the sloping cab.
	# Keep the impact nose at (0, -1.1, 9.25) in FrontierHazard.
	var outward := Vector3(0, 0.53, 0.847)
	_face(st, PackedVector3Array([Vector3(-1.867, 0.028, 9.301), Vector3(1.867, 0.028, 9.301),
		Vector3(1.649, 1.169, 9.212), Vector3(-1.649, 1.169, 9.212)]), outward, SEAL)
	for side: float in [-1.0, 1.0]:
		var a := Vector3(side * 0.057, 0.182, 9.338)
		var b := Vector3(side * 1.718, 0.182, 9.338)
		var c := Vector3(side * 1.534, 1.062, 9.255)
		var d := Vector3(side * 0.057, 1.062, 9.255)
		_face(st, PackedVector3Array([a, b, c, d]), outward, WINDOW, 0.0, GLASS)
		_face(st, PackedVector3Array([b, c, Vector3(side * 1.731, 1.18, 8.936),
			Vector3(side * 1.986, 0.121, 9.211)]), Vector3(side, 0.0, 0.25), TRIM, 0.0, STEEL)
		# Quarter lights wrap the two tapered corners back to the cab door.
		var cheek := Vector3(side, 0.0, 0.32)
		var rear := Vector3(side * 2.559, 0.114, 7.233)
		var nose := Vector3(side * 2.026, 0.114, 9.232)
		var brow := Vector3(side * 2.045, 1.044, 9.161)
		var crown := Vector3(side * 2.559, 1.102, 7.233)
		var bend := Vector3(side * 2.451, 0.114, 8.032)
		var lintel := Vector3(side * 2.451, 1.075, 8.032)
		for frame: PackedVector3Array in [PackedVector3Array([rear, bend, lintel, crown]),
				PackedVector3Array([bend, nose, brow, lintel])]:
			var pane := PackedVector3Array()
			_face(st, frame, cheek, SEAL)
			var center := (frame[0] + frame[1] + frame[2] + frame[3]) * 0.25
			for i in range(4):
				pane.append(frame[i].lerp(center, 0.123) + cheek * 0.027)
			for i in range(4):
				var j := (i + 1) % 4
				_face(st, PackedVector3Array([frame[i], frame[j], pane[j], pane[i]]), cheek, SEAL)
				var return_normal := (frame[i] + frame[j]) * 0.5 - center
				var lip := Vector3.RIGHT * side * 0.337
				_face(st, PackedVector3Array([frame[i], frame[j], frame[j] - lip, frame[i] - lip]), return_normal, TRIM)
			_face(st, pane, cheek, WINDOW, 0.0, GLASS)
		_face(st, PackedVector3Array([rear, bend, bend - Vector3.UP * 0.176, rear - Vector3.UP * 0.176]), cheek, TRIM, 0, STEEL)
		_face(st, PackedVector3Array([bend, nose, nose - Vector3.UP * 0.176, bend - Vector3.UP * 0.176]), cheek, TRIM, 0, STEEL)
		_box(st, Vector3(side * 2.459, -0.553, 7.314), Vector3(0.181, 0.497, 0.921), SEAL)
		for j in range(4):
			_box(st, Vector3(side * 2.548, -0.721 + j * 0.114, 7.321), Vector3(0.043, 0.049, 0.823), TRIM, 0.0, STEEL)
		_box(st, Vector3(side * 1.312, -0.34, 9.232), Vector3(0.754, 0.358, 0.203), SEAL)
		for j in range(2):
			_box(st, Vector3(side * (1.161 + j * 0.304), -0.34, 9.331),
				Vector3(0.247, 0.158, 0.059), Color("#f4ca93"), 0.87)
		_box(st, Vector3(side * 1.346, 0.159, -8.997), Vector3(0.513, 0.321, 0.136), SEAL)
		_box(st, Vector3(side * 1.346, 0.16, -9.06), Vector3(0.357, 0.16, 0.059), Color("#ca4f43"), 0.66)
		_box(st, Vector3(side * 1.453, -0.688, -8.969), Vector3(0.673, 0.431, 0.247), TRIM, 0, STEEL)
		_box(st, Vector3(side * 1.211, -1.333, -8.887), Vector3(0.311, 0.391, 0.874), SEAL)
	_box(st, Vector3(0, 0.048, 9.283), Vector3(3.828, 0.201, 0.205), TRIM, 0.0, STEEL)
	_box(st, Vector3(0, 0.619, 9.266), Vector3(0.116, 1.131, 0.179), TRIM, 0.0, STEEL)
	_box(st, Vector3(0, 1.145, 9.17), Vector3(3.416, 0.22, 0.317), Color("#383e43"))
	_box(st, Vector3(0, -0.689, 9.219), Vector3(2.104, 0.367, 0.226), SEAL)
	_box(st, Vector3(0, 0.013, -8.996), Vector3(1.751, 2.471, 0.181), SEAL)
	_box(st, Vector3(0, 0.011, -9.075), Vector3(1.593, 2.236, 0.092), TRIM)
	_box(st, Vector3(0, 0.321, -9.117), Vector3(1.167, 1.077, 0.05), WINDOW, 0, GLASS)
	for i in range(4):
		_box(st, Vector3(0, -0.81 + i * 0.086, 9.324), Vector3(1.811, 0.042, 0.039), TRIM, 0, STEEL)

static func railcar() -> ArrayMesh:
	if carriage_mesh != null:
		return carriage_mesh
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var previous := PackedVector3Array()
	const SECTION := [Vector2(-0.724, -1), Vector2(0.724, -1), Vector2(1, -0.61),
		Vector2(1, 0.63), Vector2(0.74, 1), Vector2(-0.74, 1), Vector2(-1, 0.63), Vector2(-1, -0.61)]
	for station: Vector3 in [Vector3(2.1, 1.5, -9.0), Vector3(2.553, 1.88, -8.2),
			Vector3(2.553, 1.88, 6.45), Vector3(2.374, 1.58, 8.05), Vector3(1.95, 1.13, 9.25)]:
		var rim := PackedVector3Array()
		for pt: Vector2 in SECTION:
			rim.append(Vector3(station.x * pt.x, station.y * pt.y, station.z))
		if previous.is_empty():
			_face(st, rim, Vector3.FORWARD, TRIM)
		else:
			for i in range(rim.size()):
				var j := (i + 1) % rim.size()
				var n := (rim[i] + rim[j]) * 0.5
				n.z = 0
				var panel := PRIMER if i in [2, 6] else TRIM
				if n.y < -0.8:
					panel = Color("#292f38")
				_face(st, PackedVector3Array([previous[i], previous[j], rim[j], rim[i]]), n, panel)
		previous = rim
	_face(st, previous, Vector3.BACK, Color("#605757"))
	_saloon(st, -1.0)
	_saloon(st, 1.0)
	_cab(st)
	_bogie(st, -5.548)
	_bogie(st, 4.491)
	_box(st, Vector3(0, -1.864, -0.446), Vector3(2.962, 0.529, 5.419), SEAL)
	for side: float in [-1.0, 1.0]:
		for j in range(3):
			var z := -2.399 + j * 1.823
			_box(st, Vector3(side * 1.679, -1.853, z), Vector3(0.421, 0.479, 1.779), TRIM)
			for k in range(3):
				_box(st, Vector3(side * 1.889, -1.972 + k * 0.083, z), Vector3(0.052, 0.042, 1.384), SEAL)
	for z: float in [-5.64, -0.463, 4.173]:
		_box(st, Vector3(0, 1.942, z), Vector3(2.648, 0.324, 2.14), Color("#565e63"))
		_box(st, Vector3(0, 2.101, z), Vector3(2.388, 0.061, 1.842), SEAL)
		for l in range(9):
			_box(st, Vector3(0, 2.141, z - 0.844 + l * 0.209), Vector3(2.328, 0.058, 0.081), TRIM, 0, STEEL)
	st.index()
	carriage_mesh = st.commit()
	return carriage_mesh

static func _ice_table(st: SurfaceTool, base: Vector3, scale: Vector3, phase: float) -> void:
	# An irregular blue core crosses two pressure seams. Angle and height of
	# each bed vary around the perimeter so a crack is never a uniform ring.
	const OUTLINE := [Vector2(-0.977, -0.246), Vector2(-0.739, -0.661), Vector2(-0.218, -0.796),
		Vector2(0.067, -0.684), Vector2(0.648, -0.718), Vector2(0.962, -0.154),
		Vector2(0.821, 0.393), Vector2(0.464, 0.568), Vector2(0.101, 0.763),
		Vector2(-0.328, 0.532), Vector2(-0.767, 0.471)]
	var previous := PackedVector3Array()
	var layer := 0
	for level: Vector2 in [Vector2(0, 1), Vector2(0.23, 1.02), Vector2(0.257, 0.956),
			Vector2(0.601, 0.881), Vector2(0.646, 0.953), Vector2(0.832, 0.914),
			Vector2(0.93, 0.853), Vector2(1.0, 0.646)]:
		var ring := PackedVector3Array()
		for i in range(OUTLINE.size()):
			var v: Vector2 = OUTLINE[i]
			var t := level.x
			var radius := level.y + 0.058 * sin(i * 1.36 + t * 2.12 + phase)
			var pressure := sin(i * 0.852 + phase) * 0.118 + 0.057 * cos(i * 1.911 + t * 1.352)
			var p := Vector3(v.x * radius + t * 0.177, t * (0.853 + pressure), v.y * radius + t * 0.076)
			ring.append(base + p * scale)
		if previous.is_empty():
			_face(st, ring, Vector3.DOWN, Color("#496677"))
		else:
			for i in range(ring.size()):
				var j := (i + 1) % ring.size()
				var tint := Color("#518699").lerp(Color("#8eb8c9"), 0.46 + 0.39 * sin(i * 2.978 + phase))
				if layer == 2:
					tint = tint.lerp(Color("#3e6473"), 0.481)
				elif layer == 4:
					tint = tint.lerp(Color("#b0cbd7"), 0.541)
				elif layer >= 6:
					tint = tint.lerp(Color("#c8dfe9"), 0.664)
				var n := Vector3(OUTLINE[i].x, 0, OUTLINE[i].y)
				_face(st, PackedVector3Array([previous[i], previous[j], ring[j], ring[i]]), n, tint)
		previous = ring
		layer += 1
	var crest := base + Vector3(0.112, 0.987, 0.017) * scale
	for i in range(previous.size()):
		var tint := Color("#bfd7e2").darkened(0.061 * (i % 3))
		_face(st, PackedVector3Array([previous[i], previous[(i + 1) % previous.size()], crest]), Vector3.UP, tint)

static func glacier_block() -> ArrayMesh:
	if floe_mesh != null:
		return floe_mesh
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	_ice_table(st, Vector3.ZERO, Vector3.ONE, 0.32)
	_ice_table(st, Vector3(-0.574, 0.014, -0.343), Vector3(0.423, 0.652, 0.531), 3.18)
	_ice_table(st, Vector3(0.684, 0.021, 0.223), Vector3(0.379, 0.783, 0.58), 2.12)
	st.index()
	floe_mesh = st.commit()
	return floe_mesh
