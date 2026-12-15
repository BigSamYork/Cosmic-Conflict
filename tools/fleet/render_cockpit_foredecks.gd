extends SceneTree

# Bake from the pilot's eye, below each ship's outer canopy glass. The live
# cockpit adds the interior hoops, display seats and their own glazing.
# Run with Godot --path current_dev --script <absolute path to this file>.
const STATIONS := {
	# Pilot position, vertical tilt, distance to the edge of the coaming
	# shadow and distance to unobstructed light, in ship coordinates.
	"rook": [Vector3(0, 1.04, -0.35), -6.7, 1.10, 1.84],
	"hawk": [Vector3(0, 0.94, -0.50), -4.7, 1.55, 2.48],
	"titan": [Vector3(0, 1.04, -1.87), -8.71, 2.29, 2.78],
	"bastion": [Vector3(0, 1.55, 1.16), -2.6, 0.47, 1.89],
	"emergency": [Vector3(-0.69, 1.056, -0.01), -5.71, 0.75, 1.41],
}
const PLATE_SIZE := Vector2i(1376, 768)

func _initialize() -> void:
	call_deferred("render")

func render() -> void:
	var viewport := SubViewport.new()
	viewport.size = PLATE_SIZE * 2
	viewport.own_world_3d = true
	viewport.transparent_bg = true
	viewport.msaa_3d = Viewport.MSAA_4X
	root.add_child(viewport)
	var camera := Camera3D.new()
	camera.fov = 75
	camera.near = 0.12
	viewport.add_child(camera)
	var dir := "res://assets/cockpits/foredecks/"
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(dir))
	for ship: String in STATIONS:
		var hull := FleetArt.model(ship)
		var mesh := hull.get_child(0) as MeshInstance3D
		mesh.mesh = interior_view(mesh.mesh, ship)
		var fittings := MeshInstance3D.new()
		fittings.mesh = foredeck(ship, mesh.mesh)
		fittings.material_override = FleetArt.hull_material
		hull.add_child(fittings)
		for part in [mesh, fittings]:
			# Resolve grime and brushing on small service covers at arm's length.
			part.set_instance_shader_parameter("hull_detail_transform", Vector4(0, 0, 0, 3.4))
		mesh.set_instance_shader_parameter("parked", true)
		viewport.add_child(hull)
		camera.position = STATIONS[ship][0]
		camera.rotation_degrees.x = STATIONS[ship][1]
		viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
		await RenderingServer.frame_post_draw
		var image := viewport.get_texture().get_image()
		image.fix_alpha_edges()
		image.resize(PLATE_SIZE.x, PLATE_SIZE.y, Image.INTERPOLATE_BILINEAR)
		var err := image.save_png(dir + ship + ".png")
		if err != OK or not image.get_used_rect().has_area():
			push_error("Could not bake " + ship)
			quit(1)
			return
		print(ship, " ", image.get_used_rect())
		hull.free()
	quit()

func interior_view(source: Mesh, ship: String) -> ArrayMesh:
	# flight_geometry.Airframe.cockpit builds one connected shell. Grow
	# through the triangles touching its glass, including the pressure arch
	# and sill. Duplicate positions at material breaks share the same key.
	var arrays := source.surface_get_arrays(0)
	var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	var triangles: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var canopy := {}
	var facets := PackedInt32Array()
	for i in range(0, triangles.size(), 3):
		var finish := uv[triangles[i]].x
		if absf(finish - 0.44) < 0.005:
			for k in 3:
				canopy[vertices[triangles[i + k]]] = true
		elif absf(finish - 0.18) < 0.005 or absf(finish - 0.29) < 0.005:
			facets.append(i)
	assert(not canopy.is_empty())
	var previous := 0
	while previous < canopy.size():
		previous = canopy.size()
		for i in facets:
			var a := vertices[triangles[i]]
			var b := vertices[triangles[i + 1]]
			var c := vertices[triangles[i + 2]]
			if canopy.has(a) or canopy.has(b) or canopy.has(c):
				canopy[a] = true
				canopy[b] = true
				canopy[c] = true
	var keep := PackedInt32Array()
	for i in range(0, triangles.size(), 3):
		if ship == "titan" and vertices[triangles[i]].z >= -2.15 and vertices[triangles[i + 1]].z >= -2.15 and vertices[triangles[i + 2]].z >= -2.15:
			continue # The enclosed rear spine terminates behind the eye.
		if not canopy.has(vertices[triangles[i]]):
			keep.append(triangles[i])
			keep.append(triangles[i + 1])
			keep.append(triangles[i + 2])
	arrays[Mesh.ARRAY_INDEX] = keep
	var colors: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
	for i in vertices.size():
		var v := vertices[i]
		var pigment := colors[i]
		# Darken the inset fin bank inside each purple arm.
		if ship == "bastion" and absf(absf(v.x) - 2.156) < 0.442 and absf(v.z + 2.29) < 0.68 and v.y > 0.41:
			pigment = Color("#374152").srgb_to_linear() if uv[i].x > 0.26 else Color("#0e131c").srgb_to_linear()
			uv[i].x = 0.18
			vertices[i].y -= 0.019
		colors[i] = shaded(ship, v, pigment)
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_VERTEX] = vertices
	var cutaway := ArrayMesh.new()
	cutaway.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return cutaway

func shaded(ship: String, point: Vector3, paint: Color) -> Color:
	var distance := -point.z
	var t := smoothstep(STATIONS[ship][2], STATIONS[ship][3], distance)
	var light := lerpf(0.23, 1.0, t)
	if ship == "emergency" and point.x > 0.045:
		# The upper retaining bands and the access shelf occlude the tank.
		var seam := minf(absf(distance - 1.093), absf(distance - 1.284))
		light *= (0.42 + 0.31 * smoothstep(0.5, 0.84, point.y)) * (0.66 + 0.34 * smoothstep(0.0, 0.074, seam))
	return Color(paint.r * light, paint.g * light, paint.b * light)

# The flight hulls remain the source of the silhouette. Short-range panel
# returns and seals are built just for this bake, where a metre fills most
# of the view. All dimensions below are model-space metres.
var shell: TriangleMesh
var station: String
var trim: SurfaceTool

func surface(x: float, distance: float, lift: float, fixed: float, upright: bool) -> Vector3:
	if fixed > -1.0:
		return Vector3(x, fixed + lift, -distance)
	# Upright panels face the pilot from the inside of the tank saddle.
	# Cast from the gap between the shells so we only hit the saddle.
	var point := Vector3(0.088, x, -distance) if upright else Vector3(x, 3.0, -distance)
	var axis := Vector3.LEFT if upright else Vector3.UP
	var hit := shell.intersect_segment(point, point - axis * 4.6)
	assert(not hit.is_empty(), "Unseated %s fitting at %s" % [station, point])
	return hit.position + axis * lift

func triangle(a: Vector3, b: Vector3, c: Vector3, paint: Color, finish: float) -> void:
	var normal := (c - a).cross(b - a).normalized()
	if normal == Vector3.ZERO:
		return
	for point: Vector3 in [a, b, c]:
		trim.set_normal(normal)
		trim.set_uv(Vector2(finish, 0.0))
		trim.set_color(shaded(station, point, paint))
		trim.add_vertex(point)

func quad(a: Vector3, b: Vector3, c: Vector3, d: Vector3, paint: Color, finish: float) -> void:
	triangle(a, b, c, paint, finish)
	triangle(c, d, a, paint, finish)

func panel(stations: Array, lift: float, pigment: String, bevel := 0.006, finish := 0.15,
		fixed := -2.0, upright := false) -> void:
	# Each station is [lateral centre, distance forward, full width, optional lift factor].
	# The short bevels on either side return into the sampled flight skin.
	var paint := Color(pigment).srgb_to_linear()
	var seal := Color("#28323c").srgb_to_linear().lerp(paint, 0.29)
	var rows: Array[PackedVector3Array] = []
	for i in range(1, stations.size()):
		var a := Vector3(stations[i - 1][0], stations[i - 1][1], stations[i - 1][2])
		var b := Vector3(stations[i][0], stations[i][1], stations[i][2])
		var steps := maxi(1, ceili(a.distance_to(b) / 0.047))
		for j in range(0 if i == 1 else 1, steps + 1):
			var p := a.lerp(b, float(j) / steps)
			var rise := lift * lerpf(stations[i - 1][3] if stations[i - 1].size() > 3 else 1.0,
				stations[i][3] if stations[i].size() > 3 else 1.0, float(j) / steps)
			var w := p.z * 0.5
			var edge := minf(w * 0.32, bevel)
			var row := PackedVector3Array()
			for dx in [-w, -w + edge, -w * 0.6, -w * 0.3, 0.0, w * 0.3, w * 0.6, w - edge, w]:
				row.append(surface(p.x + dx, p.y, -0.003 if absf(dx) >= w else rise, fixed, upright))
			rows.append(row)
	for i in range(1, rows.size()):
		var a := rows[i - 1]
		var b := rows[i]
		for j in range(a.size() - 1):
			var side := j == 0 or j == a.size() - 2
			quad(a[j], b[j], b[j + 1], a[j + 1], seal if side else paint, 0.18 if side else finish)
		quad(a[-1], b[-1], b[0], a[0], seal, 0.18)
	for j in range(1, rows[0].size() - 1):
		triangle(rows[0][0], rows[0][j], rows[0][j + 1], seal, 0.18)
		triangle(rows[-1][0], rows[-1][j + 1], rows[-1][j], seal, 0.18)

func fastener(x: float, distance: float, height: float, radius := 0.012, upright := false) -> void:
	# Low countersunk lugs, with the socket kept below the bright lip.
	var rings := [[1.0, -0.005], [1.0, 0.002], [0.71, 0.003], [0.43, 0.003], [0.34, 0.001], [0.0, 0.001]]
	var colors := ["#28313c", "#3f4952", "#96a3ac", "#25282c", "#14191e"]
	var previous := PackedVector3Array()
	for i in range(13):
		var dx := cos(TAU * i / 12) * radius
		var dz := sin(TAU * i / 12) * radius
		var row := PackedVector3Array()
		for ring in rings:
			var pos := Vector2(x + dx * ring[0], distance + dz * ring[0])
			row.append(surface(pos.x, pos.y, height + ring[1], -2.0, upright))
		if previous.size() > 0:
			for k in colors.size():
				quad(previous[k], previous[k + 1], row[k + 1], row[k], Color(colors[k]).srgb_to_linear(), 0.29)
		previous = row

func tank_band(from: float, to: float, offset: float, pigment: String, start := 0.05, end := 1.8) -> void:
	# Wrap both returns of the collar around the actual rescue capsule.
	var paint := Color(pigment).srgb_to_linear()
	var plate := Color("#4e5661").srgb_to_linear()
	var a := PackedVector3Array()
	for i in range(33):
		var angle := lerpf(start, end, float(i) / 32.0)
		var axis := Vector3(-cos(angle), sin(angle), 0)
		var b := PackedVector3Array()
		for t in [[from, -0.008], [from, offset * 0.71], [from + 0.005, offset],
				[to - 0.005, offset], [to, offset * 0.71], [to, -0.008]]:
			var distance: float = t[0]
			var radius := lerpf(0.63, 0.607, (distance - 1.134) / 0.115)
			b.append(Vector3(0.764, 0.267, -distance) + axis * (radius + t[1]))
		if a.size() > 0:
			for k in range(5):
				quad(a[k], a[k + 1], b[k + 1], b[k], paint if k == 2 else plate, 0.29)
		if i == 0 or i == 32:
			for k in range(1, b.size() - 1):
				triangle(b[0], b[k], b[k + 1], plate, 0.29)
		a = b

func cooling_bezel(side: int) -> void:
	# Follow the sloping louvre bank of the corresponding arm. The outer
	# flange turns down into the armour below the bright rolled inner lip.
	var sections := [[0.491, 0.74, 0.014], [0.474, 0.711, 0.085],
		[0.453, 0.691, 0.114], [0.413, 0.653, 0.114], [0.405, 0.645, 0.105],
		[0.397, 0.636, 0.054]]
	var colors := ["#3c3546", "#938d97", "#635b6e", "#9d9c9f", "#1c1b23"]
	var previous := PackedVector3Array()
	for i in sections.size():
		var w: float = sections[i][0]
		var h: float = sections[i][1]
		var y: float = sections[i][2]
		var k := 0.087
		var rim := PackedVector3Array()
		for p in [[-w + k, -h], [w - k, -h], [w, -h + k], [w, h - k],
				[w - k, h], [-w + k, h], [-w, h - k], [-w, -h + k]]:
			rim.append(Vector3(2.156 * side + p[0], 0.54 + y - p[1] * 0.16, -2.29 - p[1]))
		if i > 0:
			for j in rim.size():
				quad(previous[j - 1], previous[j], rim[j], rim[j - 1],
						Color(colors[i - 1]).srgb_to_linear(), 0.29 if i == 4 else 0.15)
		previous = rim

func foredeck(ship: String, cutaway: Mesh) -> ArrayMesh:
	shell = cutaway.generate_triangle_mesh()
	station = ship
	trim = SurfaceTool.new()
	trim.begin(Mesh.PRIMITIVE_TRIANGLES)
	match ship:
		"rook": rook_deck()
		"hawk": hawk_deck()
		"titan": titan_deck()
		"bastion": bastion_deck()
		"emergency": emergency_deck()
	return trim.commit()

func rook_deck() -> void:
	panel([[0, 1.04, 0.40], [0, 1.44, 0.38], [0, 1.51, 0.32]], 0.007, "#c1c9c8")
	panel([[0, 1.52, 0.32], [0, 1.66, 0.34], [0, 1.84, 0.27]], 0.009, "#a4b0b5")
	panel([[0, 1.48, 0.356], [0, 1.502, 0.316]], 0.009, "#63717b", 0.004, 0.29)
	for s in [-1, 1]:
		panel([[0.46 * s, 1.00, 0.063], [0.371 * s, 1.73, 0.048],
				[0.316 * s, 2.36, 0.037]], 0.006, "#8a392f", 0.004)
		panel([[0.268 * s, 1.03, 0.007], [0.229 * s, 1.76, 0.007],
				[0.165 * s, 2.09, 0.005]], 0.002, "#74818b", 0.001)
		panel([[0.14 * s, 1.57, 0.024], [0.14 * s, 1.66, 0.024]], 0.012, "#63707a", 0.005, 0.29)
		fastener(0.154 * s, 1.432, 0.007, 0.014)
		fastener(0.124 * s, 1.701, 0.009)
		fastener(0.267 * s, 1.511, 0.002)

func hawk_deck() -> void:
	panel([[0, 1.5, 0.32], [0, 2.16, 0.26], [0, 2.34, 0.17]], 0.011, "#516476")
	for i in range(3):
		var d := 1.80 + 0.068 * i
		panel([[0.0, d, 0.148], [0.0, d + 0.031, 0.147]], 0.015, "#222d3a", 0.014, 0.18)
	for s in [-1, 1]:
		panel([[0.233 * s, 1.53, 0.027], [0.185 * s, 2.17, 0.024],
				[0.121 * s, 3.28, 0.014]], 0.005, "#ba8336", 0.003)
		panel([[0.283 * s, 1.52, 0.022], [0.226 * s, 2.17, 0.016],
				[0.159 * s, 3.18, 0.012]], 0.005, "#45515c", 0.004)
		panel([[0.086 * s, 1.96, 0.025], [0.086 * s, 2.07, 0.025]], 0.014, "#778087", 0.004, 0.29)
		fastener(0.115 * s, 1.774, 0.011, 0.014)
		fastener(0.086 * s, 2.114, 0.011, 0.013)

func titan_deck() -> void:
	panel([[0, 2.16, 0.28], [0, 2.47, 0.276], [0, 2.59, 0.21]], 0.008, "#485b6c")
	panel([[0, 2.62, 0.21], [0, 2.74, 0.22], [0, 2.84, 0.17]], 0.011, "#546775")
	panel([[0, 2.95, 0.39], [0, 3.21, 0.48], [0, 3.28, 0.43]], 0.009, "#394550")
	panel([[0, 2.465, 0.153], [0, 2.533, 0.137]], 0.010, "#293747", 0.009)
	panel([[0, 2.490, 0.083], [0, 2.507, 0.081]], 0.011, "#79848b", 0.003, 0.29)
	for s in [-1, 1]:
		panel([[0.41 * s, 2.16, 0.312, 0.39], [0.39 * s, 2.53, 0.272, 0.76],
				[0.331 * s, 2.89, 0.243], [0.29 * s, 3.14, 0.138]],
				0.026, "#657888", 0.038)
		panel([[0.31 * s, 2.16, 0.023, 0.42], [0.307 * s, 2.55, 0.023, 0.76],
				[0.271 * s, 2.87, 0.021], [0.259 * s, 3.12, 0.016]],
				0.029, "#bc8d50", 0.003)
		panel([[0.203 * s, 2.15, 0.017], [0.202 * s, 2.49, 0.018],
				[0.178 * s, 2.79, 0.017]], 0.005, "#637284", 0.006, 0.29)
		panel([[0.137 * s, 2.92, 0.034], [0.151 * s, 3.18, 0.036]],
				0.018, "#a57945", 0.006)
		fastener(0.101 * s, 2.423, 0.008)
		fastener(0.088 * s, 2.707, 0.011)
		fastener(0.39 * s, 2.602, 0.022)
		fastener(0.354 * s, 2.871, 0.026)

func bastion_deck() -> void:
	for s in [-1, 1]:
		cooling_bezel(s)
		panel([[2.15 * s, 0.16, 0.68], [2.15 * s, 1.32, 0.696],
				[2.15 * s, 1.53, 0.48]], 0.012, "#675d75", 0.013)
		panel([[1.644 * s, 0.41, 0.035], [1.667 * s, 1.79, 0.034],
				[1.714 * s, 2.72, 0.028]], 0.012, "#abacaf", 0.01, 0.29)
		panel([[2.626 * s, 0.81, 0.078], [2.595 * s, 1.59, 0.061],
				[2.571 * s, 2.74, 0.052]], 0.019, "#766b84", 0.012)
		panel([[2.15 * s, 1.47, 0.46], [2.15 * s, 1.58, 0.68]], 0.016, "#484556", 0.031)
		fastener(1.91 * s, 1.218, 0.012, 0.027)
		fastener(2.39 * s, 1.218, 0.012, 0.027)

func emergency_deck() -> void:
	# Flush inspection cover on the inboard face of the tank saddle.
	panel([[0.742, 0.763, 0.086], [0.738, 0.781, 0.119],
			[0.692, 0.984, 0.119], [0.688, 1.002, 0.086]], 0.005, "#303942", 0.004, 0.18, -2.0, true)
	panel([[0.741, 0.771, 0.076], [0.737, 0.788, 0.104],
			[0.693, 0.977, 0.104], [0.689, 0.994, 0.076]], 0.008, "#9e9f97", 0.007, 0.29, -2.0, true)
	fastener(0.736, 0.796, 0.008, 0.012, true)
	fastener(0.694, 0.969, 0.008, 0.012, true)
	panel([[-0.69, 0.65, 0.41], [-0.69, 1.19, 0.332],
			[-0.69, 1.43, 0.24]], 0.008, "#a85f39")
	panel([[-0.69, 0.95, 0.226], [-0.69, 1.13, 0.226],
			[-0.69, 1.19, 0.178]], 0.013, "#955036")
	panel([[-0.69, 0.99, 0.14], [-0.69, 1.03, 0.14]], 0.016, "#505559", 0.008, 0.29)
	tank_band(1.139, 1.242, 0.013, "#363d45")
	tank_band(1.143, 1.164, 0.018, "#8d969a")
	tank_band(1.217, 1.238, 0.018, "#90999b")
	tank_band(1.124, 1.260, 0.030, "#484e56", 0.36, 0.71)
	tank_band(1.145, 1.239, 0.035, "#aa6036", 0.429, 0.63)
	# A fixed-height saddle crosses the valley between pressure shells.
	panel([[-0.004, 1.11, 0.698], [0.031, 1.25, 0.702],
			[0.064, 1.33, 0.644]], 0.093, "#53616b", 0.042, 0.29, 0.438)
	panel([[0.031, 1.17, 0.664], [0.031, 1.23, 0.612]], 0.012, "#a96438", 0.016, 0.15, 0.525)
	panel([[0.032, 1.097, 0.078], [0.053, 1.336, 0.087]], 0.020, "#343d48", 0.012, 0.18, 0.521)
	for s in [-1, 1]:
		panel([[-0.69 + 0.29 * s, 0.55, 0.046], [-0.69 + 0.229 * s, 1.38, 0.039]],
				0.007, "#7a3329")
		fastener(-0.69 + 0.157 * s, 0.93, 0.008)
