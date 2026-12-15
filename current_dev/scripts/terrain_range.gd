extends RefCounted
## Render-only continuation beyond the flight corridor. The first surface and
## its collider stay untouched. Adjacent tiles evaluate the same rows beyond
## their end, so even the crest normals meet when one tile streams out.

var sector: String
var branching: bool
var canyon: bool
var dune: bool
var rows: int
var columns: int
var dz: float
var dx: float
var stride: int
var horizon: float
var points := PackedVector3Array()
var normals := PackedVector3Array()
var triangles := PackedInt32Array()
static var relief := FastNoiseLite.new()

static func _static_init() -> void:
	relief.seed = 381905
	relief.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	relief.frequency = 0.008
	relief.fractal_type = FastNoiseLite.FRACTAL_FBM
	relief.fractal_octaves = 3
	relief.fractal_gain = 0.38

static func ridge_height(x: float, travel: float, rise: float) -> float:
	var mass := relief.get_noise_2d(x * 1.23, travel * 0.51)
	var flank := relief.get_noise_2d(2.36 * x + 33.0 * mass, 1.31 * travel)
	return 0.41 * rise + 15.0 * mass + 8.0 * flank

func extend(mesh: ArrayMesh, start: float, world: String, fork: bool) -> void:
	sector = world
	branching = fork
	canyon = world in ["ignis", "cryo"]
	dune = world == "kharon"
	var tier := VectorArt.graphics_quality
	rows = [8, 16, 32][tier] if canyon or dune else 8
	columns = roundi(1.5 * rows) if canyon else (2 * rows if dune else 32)
	dz = VectorArt.CHUNK_LENGTH / rows
	dx = (216.0 if canyon else 320.0) / columns
	horizon = -40.0 if canyon or dune else -14.0
	stride = [15, 21, 27][tier] if canyon or dune else 7
	var approach := start == -VectorArt.CHUNK_LENGTH
	for side: float in [-1.0, 1.0]:
		_strip(start, side, approach)
	if approach:
		_foreground(start)
	# Freeze the playable surface before appending the wider vista. The
	# forked canyon already has a custom, shorter collider in VectorArt.
	if not (branching and canyon):
		var cover := mesh.create_trimesh_shape()
		cover.backface_collision = true
		mesh.set_meta("ground_cover", cover)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = triangles
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)

func _strip(start: float, side: float, approach: bool) -> void:
	var spans := rows + (32 if approach else 0)
	var base := points.size()
	var first := -32 if approach else 0
	var extra := ceili(45.0 / dx) if side > 0.0 and canyon and not branching else 0
	var width := stride + extra
	var boundary := 108.0 if canyon else 160.0
	for row in range(first, rows + 1):
		var travel := start + (row * 16.0 if row < 0 else row * dz)
		var offset := GroundRoute.lateral_offset(travel) if branching and side > 0.0 else 0.0
		var edge := boundary
		if side > 0.0:
			if canyon:
				edge += maxf(45.0, offset)
			elif sector == "vespera":
				edge += offset
		var rail := FlightState.rail_point(travel).x
		for column in width:
			# At the fork the playable east edge moves from 108 to 153 m.
			# Continue its original regular grid up to that exact seam.
			var u := maxf(0.0, float(column - extra) / (stride - 1))
			var run := (boundary + 360.0 - edge) * u * (0.62 + 0.38 * u)
			var x := side * (edge + run) if column >= extra else boundary + column * dx
			var y := _height(x, travel, run)
			points.append(Vector3(rail + x, y, -travel))
			normals.append(_normal(x, travel) if column <= extra else Vector3.UP)
	_connect(base, width, spans, side)
	# Account for the bend of the flight corridor and shear of the fork.
	# Outer rows share their gradients across both ends of each tile.
	for row in range(spans + 1):
		for column in range(extra + 1, width - 1):
			var index := base + row * width + column
			var across := (points[index + 1] - points[index - 1]) * side
			var forward: Vector3
			if row == 0 or row == spans:
				var p := points[index]
				var x := p.x - FlightState.rail_point(-p.z).x
				var run := absf(p.x - points[index - column + extra].x)
				forward = FlightState.rail_point(-p.z + 8.0) - FlightState.rail_point(-p.z - 8.0)
				forward.y = _height(x, -p.z + 8.0, run) - _height(x, -p.z - 8.0, run)
			else:
				forward = points[index + width] - points[index - width]
			normals[index] = across.cross(forward).normalized()

func _foreground(start: float) -> void:
	# During the dive the pilot sees behind the first regular tile. Continue
	# the channel into the haze instead of exposing a straight cut edge.
	var base := points.size()
	var width := columns + 1
	for row in range(-32, 1):
		var travel := start + row * 16.0
		var rail := FlightState.rail_point(travel).x
		for column in width:
			var x := (column - columns * 0.5) * dx
			points.append(Vector3(rail + x, _height(x, travel, 0.0), -travel))
			normals.append(_normal(x, travel))
	_connect(base, width, 32, 1.0)

func _connect(base: int, width: int, count: int, side: float) -> void:
	for row in count:
		for column in width - 1:
			var a := base + row * width + column
			var b := a + 1
			var c := a + width
			var d := c + 1
			triangles.append_array(PackedInt32Array([a, b, d, a, d, c] if side > 0.0 else [a, c, d, a, d, b]))

func _normal(x: float, travel: float) -> Vector3:
	if not (canyon or dune):
		return Vector3.UP
	var step := 9.0 if canyon else 10.0
	var across := Vector3(step * 2.0, _height(x + step, travel, 0.0) - _height(x - step, travel, 0.0), 0)
	var forward := FlightState.rail_point(travel + 8.0) - FlightState.rail_point(travel - 8.0)
	forward.y = _height(x, travel + 8.0, 0.0) - _height(x, travel - 8.0, 0.0)
	return across.cross(forward).normalized()

func _height(x: float, travel: float, run: float) -> float:
	var y := -1.0
	if canyon or dune:
		var blend := smoothstep(0.0, 60.0, run)
		if blend < 1.0:
			y = GroundArt._height_sample(x, travel, sector, branching).y
		if blend > 0.0:
			var region := relief.get_noise_2d(x * 0.45, travel * 0.33)
			var fold := relief.get_noise_2d(x + 41.0 * region, travel * 0.61)
			var range_depth := smoothstep(124.0, 338.0, absf(x))
			if dune:
				# Sand follows a broad wind direction, with scalloped slip
				# faces and interrupted crests along each curved ridge.
				var arc := x * 0.058 + travel * 0.017 + 2.1 * fold + 3.1 * region
				var crest := 0.5 + 0.5 * sin(arc + 0.47 * sin(arc + 0.35))
				var back := 0.5 + 0.5 * sin(x * 0.031 - travel * 0.012 + 4.0 * region)
				var sand := 15.0 + 16.0 * region + (14.0 + 14.0 * fold) * crest
				sand += range_depth * (9.0 + 21.0 * back)
				y = lerpf(y, sand, blend)
			else:
				# A broken near shoulder gives way to a higher range. Both
				# fields use absolute coordinates, also across the outer fork.
				var spur := relief.get_noise_2d(x * 1.68 - 43.0 * fold, travel * 1.11)
				var ridge := pow(1.0 - minf(1.0, sqrt(fold * fold + 0.012)), 2.0)
				var summit := 33.0 + 42.0 * region + 32.0 * ridge + 14.0 * spur
				summit += range_depth * (29.0 + 18.0 * fold)
				if sector == "cryo":
					summit += 22.0 * ridge + 11.0 * absf(spur) + 14.0 * range_depth
				else:
					summit += 6.0 * smoothstep(-0.12, 0.045, spur)
				y = lerpf(y, summit, blend)
	var distance := absf(x) - (108.0 if canyon else 160.0)
	var fade := maxf(smoothstep(262.0, 360.0, distance), smoothstep(470.0, 640.0, -travel))
	return lerpf(y, horizon, fade)
