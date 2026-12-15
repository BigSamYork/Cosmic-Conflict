extends RefCounted

# Transport fixtures share one indexed mesh and one lit material per item.
const Art := preload("res://scripts/industrial_art.gd")
const GASKET := Color("#1a242c")
const PLATE := Color("#798990")
const ARMOR := Color("#adb3b4")
const CELLS := Color("#3cecff")
const SERVICE := Color("#79ffae")
const AMBER := Color("#ffc353")
const ROSE := Color("#ff75ad")

# Sweep a closed, convex radial section through an arc of the recovery hoop.
# Each free end gets a solid cut face. Adjacent sectors share the dark inner
# carrier, including the gaps between the glass strips.
static func _arc(art: Art, section: PackedVector2Array, start: float, end: float, count: int,
		tint: Color, finish: float) -> void:
	for i in count:
		var a := Vector3.RIGHT.rotated(Vector3.BACK, lerpf(start, end, float(i) / count))
		var b := Vector3.RIGHT.rotated(Vector3.BACK, lerpf(start, end, float(i + 1) / count))
		var radial := (a + b).normalized()
		for j in section.size():
			var from := section[j]
			var to := section[(j + 1) % section.size()]
			var edge := to - from
			var normal := (radial * edge.y - Vector3.BACK * edge.x).normalized()
			art.panel(a * from.x + Vector3.BACK * from.y, b * from.x + Vector3.BACK * from.y,
				b * to.x + Vector3.BACK * to.y, a * to.x + Vector3.BACK * to.y, tint, finish, normal)
	if is_equal_approx(end - start, TAU):
		return
	for side: float in [-1.0, 1.0]:
		var heading := Vector3.RIGHT.rotated(Vector3.BACK, start if side < 0 else end)
		var normal := Vector3.BACK.cross(heading) * side
		for j in range(1, section.size() - 1):
			var first := section[0]
			var next := section[j]
			var last := section[j + 1]
			art.triangle(heading * first.x + Vector3.BACK * first.y, heading * next.x + Vector3.BACK * next.y,
				heading * last.x + Vector3.BACK * last.y, tint, normal, finish)

static func _chamfer(radius: float, center: float, width: float, depth: float, bevel: float) -> PackedVector2Array:
	var a := radius - width * 0.5
	var b := radius + width * 0.5
	var c := center - depth * 0.5
	var d := center + depth * 0.5
	return PackedVector2Array([
		Vector2(a + bevel, c), Vector2(b - bevel, c), Vector2(b, c + bevel), Vector2(b, d - bevel),
		Vector2(b - bevel, d), Vector2(a + bevel, d), Vector2(a, d - bevel), Vector2(a, c + bevel)
	])

static func hoop(radius: float, rim: float, jackpot: bool) -> Node3D:
	var key := "salvage:%s:%s:%s" % [radius, rim, jackpot]
	var cached := VectorArt.cached_model(key)
	if cached != null:
		return cached
	var art := Art.new()
	# The inner lip of every facet, including the chord at its midpoint,
	# stays outside the 4.8 m flight circle. Nothing protrudes into the lane.
	var mid := radius + rim * 0.5
	_arc(art, _chamfer(mid, 0.0, rim - 0.111, 0.266, 0.037), 0.0, TAU, 96, GASKET, Art.FRAME)
	for i in 16:
		var a := i * TAU / 16
		var b := (i + 1) * TAU / 16
		var tint := PLATE if i % 4 in [1, 2] else ARMOR
		_arc(art, _chamfer(mid + 0.002, 0.0, rim - 0.040, 0.346, 0.048), a + 0.017, b - 0.017, 6, tint, Art.STEEL)
		for side: float in [-1.0, 1.0]:
			_arc(art, _chamfer(mid, side * 0.177, 0.197, 0.051, 0.012),
				a + 0.039, b - 0.039, 6, GASKET, Art.FRAME)
			_arc(art, _chamfer(mid, side * 0.199, 0.149, 0.026, 0.010),
				a + 0.051, b - 0.051, 6, SERVICE, Art.LIGHT)
		_arc(art, _chamfer(radius + 0.022, 0.0, 0.017, 0.105, 0.006),
			a + 0.054, b - 0.054, 6, SERVICE.darkened(0.26), Art.LIGHT)
		var mount := Basis(Vector3.BACK, a)
		var at := mount.x * mid
		art.box(at, Vector3(0.306, 0.237, 0.414), Art.IRON, 0.035, mount, Art.STEEL)
		if i % 4 == 0:
			art.box(at, Vector3(0.316, 0.315, 0.459), Color("#287151"), 0.035, mount)
			for side: float in [-1.0, 1.0]:
				var p := at + side * Vector3.BACK * 0.23
				art.rod(p - side * Vector3.BACK * 0.011, p + side * Vector3.BACK * 0.027, 0.115, GASKET, Art.FRAME, 12)
				art.rod(p + side * Vector3.BACK * 0.024, p + side * Vector3.BACK * 0.043,
					0.087, AMBER if jackpot else SERVICE, Art.LIGHT, 12, 0.074)
		else:
			art.rod(at - Vector3.BACK * 0.217, at + Vector3.BACK * 0.217, 0.063, ARMOR, Art.STEEL, 6)
	return VectorArt.remember_model(key, art.build())

static func supply(kind: String) -> Node3D:
	var key := "supply:%s" % kind
	var cached := VectorArt.cached_model(key)
	if cached != null:
		return cached
	var art := Art.new()
	match kind:
		"shield":
			_cell(art, true)
		"ordnance":
			_carrier(art)
		"flare":
			_cell(art, false)
	return VectorArt.remember_model(key, art.build())

# A sealed inner drum locates the lid, perimeter guards, catches and both
# inspection windows. Repeat the charge indicator on the two edge guards
# so the case remains identifiable throughout its slow revolution.
static func _cell(art: Art, shield: bool) -> void:
	var sides := 6 if shield else 8
	var paint := Color("#377285") if shield else Color("#88395f")
	var lens := CELLS if shield else ROSE
	var radius := 1.48 if shield else 1.30
	var width := 1.22 if shield else 1.36
	var step := TAU / sides
	var apothem := radius * cos(step * 0.5)
	var edge := radius * sin(step * 0.5) * 2.0
	art.rod(Vector3.FORWARD * width * 0.5, Vector3.BACK * width * 0.5,
		radius, paint, Art.PAINT, sides)
	for side: float in [-1.0, 1.0]:
		var n := Vector3.BACK * side
		var at := n * width * 0.5
		art.rod(at - n * 0.052, at + n * 0.054, radius * 0.966, GASKET, Art.FRAME, sides)
		art.rod(at + n * 0.044, at + n * 0.133, radius * 0.924, ARMOR, Art.STEEL, sides, radius * 0.87)
		art.rod(at + n * 0.13, at + n * 0.159, radius * 0.78, Art.IRON, Art.PAINT, sides)
		art.rod(at + n * 0.15, at + n * 0.191, radius * 0.74, GASKET, Art.FRAME, sides, radius * 0.696)
		_mark(art, at + n * 0.19, Basis(Vector3.UP, PI if side < 0.0 else 0.0), lens, shield, 1.0)
		for i in sides:
			var bolt := at + n * 0.13 + Vector3.RIGHT.rotated(Vector3.BACK, i * step) * radius * 0.818
			var rib := Basis(Vector3.BACK, (i + 0.5) * step)
			var seat := at + n * 0.137 + rib.x * apothem * 0.824
			art.box(seat, Vector3(0.043, 0.49, 0.025), Art.IRON, 0.006, rib, Art.FRAME)
			art.box(seat + n * 0.013, Vector3(0.024, 0.319, 0.009), paint, 0.003, rib)
			for hand: float in [-1.0, 1.0]:
				var p := seat + rib.y * hand * 0.205 + n * 0.009
				art.rod(p, p + n * 0.013, 0.018, ARMOR, Art.STEEL, 6)
			art.rod(bolt, bolt + n * 0.024, 0.044, Art.IRON, Art.STEEL, 6)
	for i in sides:
		var radial := Vector3.RIGHT.rotated(Vector3.BACK, (i + 0.5) * step)
		var frame := Basis(Vector3.BACK.cross(radial), Vector3.BACK, radial)
		var p := radial * apothem
		art.box(p, Vector3(edge * 0.96, width * 1.2, 0.136), Art.IRON, 0.041, frame, Art.STEEL)
		art.box(p + radial * 0.068, Vector3(edge * 0.8, width * 0.86, 0.083), GASKET, 0.026, frame, Art.FRAME)
		if absf(radial.x) > 0.79:
			_mark(art, p + radial * 0.10, frame, lens, shield, 0.585)
		else:
			for slot in range(-2, 3):
				art.box(p + radial * 0.103 + frame.x * slot * edge * 0.133,
					Vector3(0.068, width * 0.65, 0.081), PLATE, 0.024, frame, Art.STEEL)
		# Raised corners take the impact before it reaches either glass face.
		var guard := Basis(Vector3.BACK, i * step)
		var corner := guard.x * radius
		art.box(corner, Vector3(0.231, 0.395, width + 0.58), paint, 0.074, guard)
		for sign_i: float in [-1.0, 1.0]:
			var lug := corner + Vector3.BACK * sign_i * (width * 0.5 + 0.149)
			art.box(lug, Vector3(0.259, 0.433, 0.178), ARMOR, 0.042, guard, Art.STEEL)
			var plate := corner + Vector3.BACK * sign_i * (width * 0.5 + 0.297)
			art.box(plate, Vector3(0.139, 0.268, 0.023), Art.IRON, 0.009, guard, Art.STEEL)
			for off: float in [-0.074, 0.074]:
				var bolt := plate + guard.y * off
				art.rod(bolt, bolt + Vector3.BACK * sign_i * 0.029, 0.039, ARMOR, Art.STEEL, 7)

# Convex quartz has a dark oblique lip, a broad luminous bed and a
# reflected strip along one shoulder. The light comes through separate
# flutes. The face stays one batch even on the smallest equipment tier.
static func _glass(art: Art, at: Vector3, frame: Basis, width: float, height: float, tint: Color, depth: float) -> void:
	var positions := [-0.50, -0.455, -0.367, 0.057, 0.368, 0.453, 0.50]
	var curve := [0.0, 0.56, 0.87, 1.0, 0.87, 0.56, 0.0]
	var colors := [tint.darkened(0.63), tint.darkened(0.28), tint.lightened(0.42), tint,
		tint.darkened(0.13), tint.darkened(0.36), tint.darkened(0.66)]
	var count := clampi(roundi(height * 9.5), 3, 14)
	art.box(at - frame.z * depth * 0.31, Vector3(width, height, depth * 0.62),
		tint.darkened(0.41), 0.0, frame, Art.LIGHT)
	for i in count:
		var y0 := height * (float(i) / count - 0.5)
		var y1 := height * ((i + 1.0) / count - 0.5)
		var size := y1 - y0
		var shade := lerpf(0.76, 1.0, sin(PI * (i + 0.5) / count))
		for j in range(positions.size() - 1):
			var a := at + frame.x * width * float(positions[j]) + frame.z * depth * float(curve[j])
			var b := at + frame.x * width * float(positions[j + 1]) + frame.z * depth * float(curve[j + 1])
			var h := frame.y * y0
			var k := frame.y * (y1 - size * 0.061)
			var c1: Color = colors[j]
			var c2: Color = colors[j + 1]
			var base := art.colors.size()
			art.panel(a + h, b + h, b + k, a + k, tint, Art.LIGHT)
			art.colors[base] = c1.darkened(1.0 - shade * 0.88).srgb_to_linear()
			art.colors[base + 1] = c2.darkened(1.0 - shade * 0.88).srgb_to_linear()
			art.colors[base + 2] = c2.darkened(1.0 - shade).srgb_to_linear()
			art.colors[base + 3] = c1.darkened(1.0 - shade).srgb_to_linear()

static func _mark(art: Art, at: Vector3, frame: Basis, lamp: Color, cross: bool, size: float) -> void:
	# Shoulders are higher than the lens. The three meeting panes of the
	# cross have separate mitres with no overlapping luminous faces.
	var n := frame.z
	var span := 1.40 if cross else 1.34
	var breadth := 0.377 if cross else 0.476
	var ends := (span - breadth) * 0.5
	for i in (2 if cross else 1):
		var direction := frame.rotated(n, i * PI * 0.5)
		for side: float in [-1.0, 1.0]:
			var p := at + direction.x * side * (breadth * 0.5 + 0.045) * size
			if cross:
				for s: float in [-1.0, 1.0]:
					art.box(p + direction.y * s * (breadth * 0.5 + ends * 0.5) * size,
						Vector3(0.077, ends, 0.125) * size, PLATE, 0.017 * size, direction, Art.STEEL)
			else:
				art.box(p, Vector3(0.096, span, 0.125) * size, PLATE, 0.017 * size, direction, Art.STEEL)
			art.box(at + direction.y * side * (span * 0.5 + 0.038) * size,
				Vector3(breadth + 0.15, 0.084, 0.122) * size, ARMOR, 0.016 * size, direction, Art.STEEL)
	_glass(art, at + n * 0.013 * size, frame, breadth * size, span * size, lamp, 0.038 * size)
	if cross:
		for side: float in [-1.0, 1.0]:
			var center := at + (frame.x * side * (ends + breadth) * 0.5 + n * 0.009) * size
			_glass(art, center, frame.rotated(n, PI * 0.5), breadth * size, ends * size, lamp, 0.038 * size)

static func _carrier(art: Art) -> void:
	var ochre := Color("#c07c31")
	var casing := Color("#63707a")
	# A shared saddle and two end yokes keep the canisters in compression.
	art.box(Vector3.ZERO, Vector3(2.048, 1.94, 0.378), GASKET, 0.071, Basis.IDENTITY, Art.FRAME)
	for side: float in [-1.0, 1.0]:
		var center := Vector3.RIGHT * side * 0.571
		art.rod(center - Vector3.UP * 1.18, center + Vector3.UP * 1.18, 0.504, casing, Art.STEEL, 20)
		for end: float in [-1.0, 1.0]:
			var up := Vector3.UP * end
			var yoke := center + up * 1.058
			art.hoop(yoke - up * 0.259, up, 0.504, 0.041, GASKET, Art.FRAME, 20, 5)
			art.rod(yoke - up * 0.206, yoke - up * 0.065, 0.541, ochre, Art.PAINT, 16)
			art.rod(yoke + up * 0.107, yoke + up * 0.241, 0.477, PLATE, Art.STEEL, 16, 0.327)
			art.rod(yoke + up * 0.234, yoke + up * 0.268, 0.302, GASKET, Art.FRAME, 10)
			art.rod(yoke + up * 0.264, yoke + up * 0.303, 0.18, ARMOR, Art.STEEL, 6)
		for j in 2:
			var n := Vector3.BACK * (1 if j == 0 else -1)
			var p := center + n * 0.496
			art.box(p, Vector3(0.631, 1.638, 0.249), GASKET, 0.078, Basis.IDENTITY, Art.FRAME)
			for sign_i: float in [-1.0, 1.0]:
				var keeper := p + Vector3.RIGHT * sign_i * 0.348 - n * 0.081
				art.box(keeper, Vector3(0.124, 1.528, 0.136), PLATE, 0.024, Basis.IDENTITY, Art.STEEL)
				for off: float in [-0.667, -0.219, 0.219, 0.667]:
					var stud := keeper + Vector3.UP * off + n * 0.061
					art.rod(stud, stud + n * 0.024, 0.033, GASKET, Art.FRAME, 7)
			_mark(art, p + n * 0.121, Basis(Vector3.UP, j * PI), AMBER, false, 0.935)
		# The end rail doubles as the side guard for both inspection ports.
		var brace := Vector3.RIGHT * side * 1.138
		art.box(brace, Vector3(0.207, 2.344, 0.901), Art.IRON, 0.063, Basis.IDENTITY, Art.STEEL)
		for z in [-0.178, 0.178]:
			var at := brace + Vector3(side * 0.104, 0.0, z)
			art.box(at, Vector3(0.093, 1.66, 0.312), GASKET, 0.031)
			art.box(at + Vector3.RIGHT * side * 0.042, Vector3(0.058, 1.33, 0.197),
				AMBER, 0.018, Basis.IDENTITY, Art.LIGHT)
	for side: float in [-1.0, 1.0]:
		for front: float in [-1.0, 1.0]:
			var at := Vector3(0.0, 1.12 * side, 0.513 * front)
			art.box(at, Vector3(2.54, 0.247, 0.226), ochre, 0.057)
			for x in [-1.117, 0.0, 1.117]:
				var lock: Vector3 = at + Vector3.RIGHT * x
				art.box(lock, Vector3(0.212, 0.277, 0.261), ARMOR, 0.036, Basis.IDENTITY, Art.STEEL)
				art.rod(lock + Vector3.BACK * front * 0.126, lock + Vector3.BACK * front * 0.146,
					0.054, GASKET, Art.FRAME, 6)
