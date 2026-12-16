extends RefCounted
## Fixtures for the four views on the departure console.

const Berth := preload("res://scripts/launch_berth.gd")
const Cine := preload("res://scripts/cinema_rig.gd")
const APRON := preload("res://assets/textures/intro_apron_pbr.png")
const SEAL := IndustrialArt.SEAL
const IRON := IndustrialArt.IRON
const ALLOY := IndustrialArt.ALLOY
const STEEL := IndustrialArt.STEEL
const AMBER := IndustrialArt.SAFETY
const TEAL := Color("#779a9a")
const GUIDES := [0, 1, 3, 4]

static func fixture(parent: Node3D, kit: IndustrialArt, material: ShaderMaterial = null) -> MeshInstance3D:
	var m := kit.instance(Cine.finish(APRON, 0.43) if material == null else material)
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	parent.add_child(m)
	return m

static func slip(kit: IndustrialArt, at: Vector3, ship: Node3D) -> void:
	var surface: TriangleMesh = ship.get_child(0).mesh.generate_triangle_mesh()
	# Common drydock level, with open stringers and a continuous walkway.
	kit.box(at + Vector3(0, -0.69, -3.4), Vector3(23.2, 1.38, 32.4), IRON, 0.18)
	kit.box(at + Vector3(-17.8, -0.69, -9.5), Vector3(13.2, 1.38, 17.6), IRON, 0.18)
	for side: float in [-1, 1]:
		var x := 11.2 * side
		kit.box(at + Vector3(x, -1.73, -3.4), Vector3(0.78, 1.33, 32.36), SEAL, 0.062)
		for i in 17:
			var z := 12.46 - i * 1.973
			kit.box(at + Vector3(x, -1.82, z), Vector3(0.96, 1.45, 0.18), ALLOY, 0.036)
			kit.box(at + Vector3(5.46 * side, 0.028, z - 0.92), Vector3(10.7, 0.065, 1.88), Color("#53626a"), 0.013)
			kit.box(at + Vector3(9.28 * side, 0.074, z - 0.83), Vector3(0.18, 0.035, 1.47), AMBER)
		for z: float in [-9.0, -4.0, 1.0]:
			var post := at + Vector3(1.6 * side, 0, z)
			var top := Berth.contact(surface, ship, post, Vector3.UP)
			kit.box(post + Vector3.UP * 0.16, Vector3(1.91, 0.32, 1.37), SEAL, 0.07)
			kit.rod(post, top, 0.31, ALLOY, STEEL, 12, 0.21)
			kit.rod(post, post + Vector3.UP * 1.34, 0.39, AMBER)
			kit.box(top - Vector3.UP * 0.096, Vector3(1.06, 0.24, 0.87), SEAL, 0.06)

static func torch(kit: IndustrialArt, base: Vector3, seam: Vector3) -> void:
	var upper := base + Vector3.UP * 1.8
	var elbow := base + Vector3(-0.82, 3.83, -0.07)
	var swivel := seam + Vector3(1.18, 1.03, -0.41)
	kit.box(base + Vector3.UP * 0.18, Vector3(1.69, 0.36, 1.62), IRON, 0.077)
	kit.rod(base, upper, 0.59, SEAL, STEEL, 12, 0.39)
	for link in [[upper, elbow], [elbow, swivel]]:
		kit.rail(link[0], link[1], Vector2(0.37, 0.57), AMBER, IndustrialArt.PAINT, 0.07)
		kit.rod(link[0] + Vector3(0.19, 0, 0.24), link[1] + Vector3(0.19, 0, 0.24), 0.098, ALLOY)
	for point: Vector3 in [upper, elbow, swivel]:
		kit.rod(point + Vector3.FORWARD * 0.38, point + Vector3.BACK * 0.38, 0.362, IRON, STEEL, 14)
		kit.rod(point + Vector3.BACK * 0.38, point + Vector3.BACK * 0.431, 0.189, ALLOY)
	kit.rod(swivel, seam, 0.156, SEAL, STEEL, 10, 0.05)

static func cot(kit: IndustrialArt, bed: Vector3) -> void:
	var cold := Color("#385164")
	for side: float in [-1, 1]:
		for end: float in [-1, 1]:
			var leg := bed + Vector3(side * 0.42, 0, end * 0.826)
			kit.rod(leg, leg + Vector3.UP * 0.68, 0.043, cold)
			kit.rod(leg, leg + Vector3.UP * 0.071, 0.08, IRON)
			kit.rod(leg + Vector3(side * 0.136, 0.642, 0), leg + Vector3(side * 0.136, 1.093, 0), 0.027, ALLOY)
		kit.rod(bed + Vector3(side * 0.556, 1.093, -0.862), bed + Vector3(side * 0.556, 1.093, 0.862), 0.029, ALLOY)
	kit.box(bed + Vector3.UP * 0.65, Vector3(1.18, 0.13, 2.28), cold, 0.031)
	kit.box(bed + Vector3.UP * 0.776, Vector3(1.068, 0.15, 2.157), Color("#977b69"), 0.051)
	# The cover rises over shoulders and knees and falls over the end of the
	# cot. A bound seam runs down each side where it meets the mattress.
	var last := PackedVector3Array()
	var phase := bed.z + bed.x
	for row in 23:
		var t := row / 22.0
		var z := lerpf(-0.597, 1.06, t)
		var outline := PackedVector3Array()
		var shoulders := 0.152 * exp(-pow(absf(t - 0.157) * 6.4, 2.0))
		var knees := 0.087 * exp(-pow(absf(t - 0.626) * 10.0, 2.0))
		for k in 17:
			var width := k / 8.0 - 1.0
			var x := 0.51 * width
			var axis := width + 0.092 * sin(phase + 4.7 * t)
			var volume := (0.118 + shoulders + knees) * (1.0 - smoothstep(0.122, 0.87, absf(axis)))
			var fall := 0.11 * smoothstep(0.875, 1.0, t) + 0.073 * smoothstep(0.88, 1.0, absf(width))
			var fold := 0.0092 * sin(31 * width + phase + t * 6.1) + 0.012 * sin(t * 37.5 + 4.5 * width)
			var lift := 0.872 + volume + fold - fall
			outline.append(bed + Vector3(x, lift, z))
			if k > 0 and row > 0:
				var depth := clampf((lift - 0.809) * 2.51, 0.0, 1.0)
				var tint := Color("#796e67").lerp(Color("#d29b76"), depth)
				kit.panel(last[k - 1], outline[k - 1], outline[k], last[k], tint)
				if k == 1 or k == 16:
					kit.rod(last[k], outline[k], 0.012, Color("#9c8871"))
		if row in [0, 22]:
			kit.cable(outline, 0.013, Color("#a78575"))
			for k in 16:
				var a := outline[k]
				var b := outline[k + 1]
				kit.panel(a, b, Vector3(b.x, 0.782, b.z), Vector3(a.x, 0.782, a.z), Color("#947863"))
		last = outline
	kit.oval(bed + Vector3(0, 0.906, -0.792), Vector3(0.413, 0.09, 0.244), Color("#af9074"))
	kit.oval(bed + Vector3(0.018, 1.012, -0.727), Vector3(0.144, 0.11, 0.157), Color("#e88c57"))
	kit.box(bed + Vector3(0, 0.85, -1.13), Vector3(1.2, 0.62, 0.075), IRON, 0.024)
	var stalk := bed + Vector3(0.52, 0.669, -1.12)
	kit.rod(stalk, stalk + Vector3.UP * 1.19, 0.019, ALLOY)
	kit.box(stalk + Vector3.UP * 0.991, Vector3(0.38, 0.253, 0.103), IRON, 0.028)
	kit.box(stalk + Vector3(0, 0.991, 0.052), Vector3(0.29, 0.165, 0.012), Color("#a77159"))
	for i in 5:
		kit.box(stalk + Vector3(0.05 * i - 0.1, 0.979, 0.061),
				Vector3(0.025, 0.026 + 0.023 * (i % 3), 0.008), Color("#c6966e"))
	kit.cable([stalk + Vector3.UP * 0.78, stalk + Vector3(0.09, 0.42, 0.016),
			stalk + Vector3(0.1, -0.032, 0.28), stalk + Vector3(0.07, 0.05, 0.6)], 0.014, SEAL)

static func concourse(parent: Node3D) -> void:
	var kit := IndustrialArt.new()
	var people: Dictionary = {}
	var feet := PackedVector3Array()
	var rng := RandomNumberGenerator.new()
	rng.seed = 9214
	for lane in 5:
		var x := (lane - 2.0) * 2.22
		for i in 23:
			var marker := (i + lane) % 9 == 0
			var role := StageCrew.Pose.GUIDE if marker else StageCrew.Pose.WAIT
			var look: int = GUIDES[(i + lane * 3) % GUIDES.size()] if marker else rng.randi_range(0, 7)
			var shape := StageCrew.figure(look, role)
			var z := 6.6 - 1.035 * i + rng.randf_range(-0.083, 0.083)
			var pos := Vector3(x + sin(i * 0.43 + lane) * 0.161 + rng.randf_range(-0.154, 0.154), 0, z)
			var yaw := rng.randf_range(-0.37, 0.37)
			if marker and lane % 2 == 1:
				yaw += PI
			var size := rng.randf_range(0.905, 1.076)
			var b := Basis(Vector3.UP, yaw).scaled(Vector3(size * rng.randf_range(0.91, 1.07), size, size))
			if not people.has(shape):
				people[shape] = []
			people[shape].append(Transform3D(b, pos))
			feet.append(pos)
		# Waist-high retractable queue dividers. Open ends alternate by lane.
		for i in 9:
			var z := 6.89 - 2.75 * i
			var post := Vector3(x + 1.11, 0, z)
			kit.rod(post, post + Vector3.UP * 0.049, 0.157, SEAL)
			kit.rod(post, post + Vector3.UP * 0.935, 0.033, ALLOY, STEEL, 8)
			kit.rod(post + Vector3.UP * 0.891, post + Vector3.UP * 0.991, 0.045, IRON)
			if i > 0:
				kit.box(post + Vector3(0, 0.933, 1.375), Vector3(0.009, 0.061, 2.751), TEAL)
			if (i == 0 and lane % 2 == 0) or (i == 8 and lane % 2 == 1):
				kit.box(post + Vector3(-1.11, 0.932, 0), Vector3(2.22, 0.062, 0.011), TEAL)
				if lane == 0:
					kit.rod(post + Vector3.LEFT * 2.22, post + Vector3(-2.22, 0.99, 0), 0.033, ALLOY)
	var cloth := Cine.finish(APRON, 0.18)
	for shape: ArrayMesh in people:
		var batch := MultiMesh.new()
		batch.transform_format = MultiMesh.TRANSFORM_3D
		batch.mesh = shape
		batch.instance_count = people[shape].size()
		for i in batch.instance_count:
			batch.set_instance_transform(i, people[shape][i])
		var queue := MultiMeshInstance3D.new()
		queue.multimesh = batch
		queue.material_override = cloth
		parent.add_child(queue)
	StageArt.contacts(parent, feet, Vector2(0.53, 0.389), 0.71)
	fixture(parent, kit)

static func panel(kit: IndustrialArt, at: Vector3) -> void:
	kit.box(at + Vector3.UP * 0.072, Vector3(1.83, 0.144, 0.91), SEAL, 0.036)
	kit.box(at + Vector3.UP * 0.535, Vector3(1.647, 0.865, 0.748), IRON, 0.051)
	kit.box(at + Vector3.UP * 0.968, Vector3(1.836, 0.139, 0.865), TEAL, 0.034)
	for side: float in [-1, 1]:
		var display := at + Vector3(0.39 * side, 1.288, -0.197)
		var facing := Basis(Vector3.RIGHT, -0.227)
		kit.box(display, Vector3(0.742, 0.618, 0.166), SEAL, 0.035, facing)
		kit.box(display + facing.z * 0.084, Vector3(0.66, 0.468, 0.024), TEAL, 0.006, facing, IndustrialArt.GLASS)
		kit.box(display + facing.z * 0.099 + facing.y * 0.167, Vector3(0.519, 0.016, 0.005),
				Color("#85dacc"), 0, facing, IndustrialArt.LIGHT)
	for i in 9:
		kit.box(at + Vector3(0.092 * i - 0.385, 1.048, 0.282), Vector3(0.069, 0.032, 0.118), SEAL, 0.008)
# The cargo model contains a suspended container. Put each assembly over a
# clear transfer lane with a crosshead beneath both ends of its top chords.
static func bridge(kit: IndustrialArt, floor_origin: Vector3, turn: float) -> Vector3:
	var rail := Transform3D(Basis(Vector3.UP, turn), floor_origin + Vector3.UP * 9.51)
	for side: float in [-1, 1]:
		var x := 8.87 * side
		kit.box(rail * Vector3(x, -0.18, 0), Vector3(0.47, 0.35, 2.82), ALLOY, 0.065, rail.basis)
		for depth: float in [-1.0, 1.0]:
			var base := rail * Vector3(x, -9.51, depth)
			var top := rail * Vector3(x, -0.31, depth)
			kit.box(base + Vector3.UP * 0.186, Vector3(0.828, 0.372, 0.8), SEAL, 0.043)
			kit.rail(base, top, Vector2(0.39, 0.39), IRON, STEEL, 0.055)
			kit.rail(top - Vector3.UP * 1.37, rail * Vector3(x - side * 1.37, -0.02, depth),
					Vector2(0.21, 0.21), ALLOY)
			kit.rod(base + Vector3.UP * 1.03, base + Vector3.UP * 1.28, 0.302, AMBER, IndustrialArt.PAINT, 8)
		for i in 5:
			var dz := 1.0 if i % 2 == 0 else -1.0
			kit.rail(rail * Vector3(x, -0.43 - 1.74 * i, dz), rail * Vector3(x, -2.17 - 1.74 * i, -dz),
					Vector2(0.13, 0.119), IRON)
	return rail.origin

static func ward_room(kit: IndustrialArt) -> void:
	var trim := Color("#716968")
	for side: float in [-1, 1]:
		kit.box(Vector3(5.11 * side, 2.08, -0.7), Vector3(0.24, 4.16, 13.44), IRON, 0.048)
		for i in 6:
			var z := 5.0 - i * 2.22
			var column := Vector3(side * 4.926, 2.02, z)
			kit.box(column, Vector3(0.32, 4.04, 0.198), trim, 0.031)
			kit.box(column + Vector3(0, 0.1, -1.108), Vector3(0.132, 0.996, 1.77), SEAL, 0.018)
			kit.box(column + Vector3(-side * 0.09, 1.31, -1.108),
					Vector3(0.186, 0.17, 1.86), Color("#937866"), 0.023)
		for i in 2:
			var end := Vector3(2.83 * side, 0.217 + i * 0.122, -6.65)
			kit.rod(end, end + Vector3.BACK * 12.4, 0.042, trim)
		var unit := Vector3(3.32 * side, 0, -5.7)
		kit.box(unit + Vector3.UP * 1.124, Vector3(2.78, 2.254, 0.92), IRON, 0.073)
		for i in 12:
			kit.box(unit + Vector3(0, 0.18 + i * 0.16, 0.47), Vector3(2.29, 0.057, 0.03), trim)
	for z: float in [-4.67, -0.824, 2.85]:
		kit.box(Vector3(0, 0.006, z), Vector3(8.16, 0.009, 0.083), ALLOY)
	for i in 6:
		kit.rod(Vector3(-4.83, 0.961 + i * 0.36, -6.67),
				Vector3(4.83, 0.961 + i * 0.36, -6.67), 0.12, trim)
	kit.box(Vector3(0, 3.78, -6.94), Vector3(10.17, 0.54, 0.53), ALLOY)

static func edges(parent: Node3D, city: bool) -> void:
	var rail := IndustrialArt.new()
	var shade := IRON if city else Color("#826f5b")
	var width := 29.0
	var z := -18.0
	for side: float in [-1, 1]:
		var x := width * side
		var span := 14.0 - z
		for i in 15:
			var foot := Vector3(x, 0, z + span * i / 14)
			rail.rod(foot, foot + Vector3.UP * 1.29, 0.066, ALLOY)
		for y: float in [0.32, 0.87, 1.29]:
			rail.rod(Vector3(x, y, z), Vector3(x, y, 14), 0.063, shade)
	if city:
		# Covered walkway on the far side of the boarding lanes.
		for side: float in [-1, 1]:
			for i in 6:
				var p := Vector3(8.21 * side, 0.0, 5.72 - i * 4.45)
				rail.box(p + Vector3.UP * 2.66, Vector3(0.56, 5.32, 0.91), IRON, 0.079)
				rail.rail(p + Vector3.UP * 3.9, p + Vector3(1.54 * side, 5.31, 0), Vector2(0.22, 0.29), ALLOY)
				rail.box(p + Vector3(0, 3.86, 0.45), Vector3(0.36, 0.46, 0.06), TEAL, 0.02, Basis.IDENTITY, IndustrialArt.LIGHT)
			rail.box(Vector3(13.29 * side, 5.49, -6), Vector3(11.8, 0.41, 25.4), SEAL, 0.065)
			rail.box(Vector3(7.46 * side, 5.29, -6), Vector3(0.088, 0.1, 25.1), TEAL, 0.017, Basis.IDENTITY, IndustrialArt.LIGHT)
			rail.box(Vector3(15.51 * side, 2.72, -6), Vector3(0.415, 5.44, 25.39), shade, 0.06)
	else:
		for i in 12:
			var foot := Vector3(i * 3.42 - 11.61, 0, -17.55)
			rail.box(foot + Vector3.UP * 0.734, Vector3(3.4, 1.465, 0.58), shade, 0.06)
			rail.box(foot + Vector3.UP * 1.49, Vector3(3.4, 0.087, 0.68), IRON, 0.015)
			rail.box(foot + Vector3(-1.52, 0.815, 0.217), Vector3(0.29, 1.63, 0.42), ALLOY, 0.036)
		for i in 3:
			var spot := Vector3(0.3 + 5.79 * i, 0, -1.58 - 3.11 * i)
			for side: float in [-1, 1]:
				rail.box(spot + Vector3(2.69 * side, 0.01, 0), Vector3(0.094, 0.018, 8.83), AMBER)
	fixture(parent, rail)
