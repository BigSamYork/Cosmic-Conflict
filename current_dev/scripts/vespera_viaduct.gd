extends IndustrialArt
## Cast-in-place guideway sections and transverse frames. A pair of suspended
## seats carries the two staggered decks above either edge of the boulevard.
## Only the road bridges and the long spans at a junction cross its centre.

const CONCRETE := Color("#747179")
const WEB := Color("#4a4b59")
const SOFFIT := Color("#292a38")
const EDGE := Color("#848897")
const PATH := Color("#44414c")
const BEAM := Color("#5d596c")
const BLUE := Color("#72b4bf")
const AMBER := Color("#ce9656")

# Clockwise section starting at the left edge of the running surface. The
# same ring is evaluated at both ends of a section, even through a turnout.
const PROFILE := [
	Vector3(-1.84, 0, 0), Vector3(1.84, 0, 0),
	Vector3(1.84, -0.35, 0), Vector3(1.25, -0.54, 0),
	Vector3(1.12, -1.28, 0), Vector3(0.91, -1.48, 0),
	Vector3(-0.91, -1.48, 0), Vector3(-1.12, -1.28, 0),
	Vector3(-1.25, -0.54, 0), Vector3(-1.84, -0.35, 0)
]
const SKIN := [PATH, EDGE, SOFFIT, WEB, BEAM, SOFFIT, BEAM, WEB, SOFFIT, EDGE]
const CHANNELS := [-1.84, -1.27, -1.01, 1.01, 1.27, 1.84]
var bearings: Array[Transform3D] = []

static func _track(travel: float, offset: float, side: float, lane: int) -> Vector3:
	var point := FlightState.rail_point(travel)
	point.y = 32.0 + 4.0 * lane
	var x := 23.0 + lane * 4.0
	if lane == 2:
		# The east and west switch beds merge into the underside of the
		# lower tracks before separating and ducking under the through line.
		var dip := smoothstep(0.0, 24.0, offset)
		point.y = 31.73 - 2.73 * dip
		x = 23.0 - 5.0 * dip
		point.x += offset
	point.x += side * x
	return point

func tracks(travel: float, offset: float, next_offset: float) -> void:
	var split := maxf(offset, next_offset) > 0.23
	for side: float in [-1.0, 1.0]:
		for lane in (3 if split else 2):
			var a := _track(travel, offset, side, lane)
			var b := _track(travel + 16.0, next_offset, side, lane)
			var s := smoothstep(0, 2.0, offset) if lane == 2 else 1.0
			var t := smoothstep(0, 2.0, next_offset) if lane == 2 else 1.0
			# Narrower upper viaducts leave room for the outboard roofline
			# of a fully banked cabin on the lower tracks.
			var scale_x := 0.72 if lane == 1 else 1.0
			var width_a := Vector3(scale_x, 1, 1) * lerpf(0.53, 1.0, s)
			var width_b := Vector3(scale_x, 1, 1) * lerpf(0.53, 1.0, t)
			for i in range(1, PROFILE.size()):
				var j := (i + 1) % PROFILE.size()
				panel(a + PROFILE[i] * width_a, a + PROFILE[j] * width_a,
					b + PROFILE[j] * width_b, b + PROFILE[i] * width_b, SKIN[i], FRAME)
			if travel == -VectorArt.CHUNK_LENGTH:
				for i in range(1, PROFILE.size() - 1):
					triangle(a + PROFILE[0] * width_a, a + PROFILE[i] * width_a,
						a + PROFILE[i + 1] * width_a, WEB, Vector3.BACK)
			# Inlay polished tracks in the running surface. No second
			# sheet above it to flicker or cast a detached shadow.
			for i in CHANNELS.size() - 1:
				var x: Vector3 = Vector3.RIGHT * CHANNELS[i]
				var y: Vector3 = Vector3.RIGHT * CHANNELS[i + 1]
				panel(a + x * width_a, a + y * width_a, b + y * width_b, b + x * width_b,
					EDGE if i % 2 else PATH, STEEL if i % 2 else FRAME)
			if minf(s, t) < 1.0:
				continue
			var recess := Vector3(-side * 1.84 * scale_x, -0.20, 0)
			var p := a.lerp(b, 0.41) + recess
			var q := a.lerp(b, 0.59) + recess
			rail(p, q, Vector2(0.15, 0.29), SEAL)
			var lamp := Vector3.LEFT * side * 0.075
			rail(p.lerp(q, 0.16) + lamp, p.lerp(q, 0.84) + lamp,
				Vector2(0.064, 0.14), BLUE if lane != 1 else AMBER, LIGHT)

func support(travel: float, offset: float, bridge: bool) -> void:
	var base := FlightState.rail_point(travel)
	base.y = 0.0
	var west := base - Vector3.RIGHT * 78.0
	var east := base + Vector3.RIGHT * (78.0 + offset)
	var seat := 50.05 if bridge else 44.2
	_pier(west, -1.0, seat, bridge)
	_pier(east, 1.0, seat, bridge)
	if bridge:
		_crossing(west, east)
	elif offset > 0.23:
		_transom(west, east)
	else:
		_transom(west, base - Vector3.RIGHT * 30.7)
		_transom(base + Vector3.RIGHT * 30.7, east)
	for side: float in [-1.0, 1.0]:
		# Twin iron rods and a stepped lower crosshead outside the moving cabs.
		_hanger(base + Vector3.RIGHT * (side * 31.68), seat, 30.1, side, 9.7)
		box(base + Vector3(side * 27.0, 32.53, 0), Vector3(1.29, 4.16, 1.59), WEB, 0.12)
		box(base + Vector3(side * 27.0, 34.38, 0), Vector3(1.97, 0.42, 2.02), SOFFIT, 0.07)
		if offset < 2.0:
			continue
		var split := _track(travel, offset, side, 2)
		var x := split.x - base.x + side * 3.0
		if absf(x) > 17.5 and absf(x) < 31.68:
			x = signf(x) * (17.5 if absf(x) < 24.5 else 31.68)
		var reach := base.x + x - split.x
		var anchor := 30.1 if is_equal_approx(absf(x), 31.68) else seat
		_hanger(base + Vector3.RIGHT * x, anchor, split.y - 1.9, signf(reach), absf(reach) + 1.08)

func _pier(base: Vector3, side: float, seat: float, bridge: bool) -> void:
	var depth := 9.4 if bridge else 4.86
	bearings.append(GroundArt.placement(base, Vector3(8.1, 1.0, depth + 3.5)))
	box(base - Vector3.UP * 0.32, Vector3(6.85, 1.78, depth + 2.1), CONCRETE, 0.27)
	box(base + Vector3.UP * (seat * 0.5), Vector3(4.29, seat, depth), BEAM, 0.38)
	box(base + Vector3.UP * (seat - 0.78), Vector3(6.83, 1.31, depth + 1.44), CONCRETE, 0.16)
	box(base + Vector3.UP * (seat - 0.13), Vector3(5.88, 0.48, depth + 0.21), SOFFIT, 0.04)
	# The haunch is above the highest flight envelope even on the fork.
	var foot := base + Vector3(0, seat - 15.0, 0)
	rail(foot, base + Vector3(-side * 32.0, seat + 0.31, 0), Vector2(depth * 0.52, 2.32), WEB)
	rail(foot + Vector3.UP * 4.2, base + Vector3(-side * 11.7, seat + 0.12, 0),
		Vector2(depth * 0.72, 2.74), CONCRETE)
	# External rain ribs interrupt the long concrete pour. At a crossing
	# the pier also contains a lift core to the transfer hall above.
	for edge: float in [-1.0, 1.0]:
		var rib := base + Vector3(0, seat * 0.48, edge * (depth * 0.5 + 0.07))
		box(rib, Vector3(1.62, seat * 0.96, 0.23), SOFFIT)
		box(rib + Vector3.BACK * edge * 0.12, Vector3(0.69, seat * 0.96, 0.18), EDGE)
	if bridge:
		_transfer_hall(base, side)

func _transfer_hall(base: Vector3, side: float) -> void:
	var core := base + Vector3.RIGHT * side * 2.78
	box(core + Vector3.UP * 29.2, Vector3(4.25, 60.5, 11.16), WEB, 0.43)
	box(core + Vector3.UP * 59.74, Vector3(5.22, 0.96, 12.31), CONCRETE, 0.22)
	box(core + Vector3(-side * 4.68, 58.96, 0), Vector3(5.25, 0.45, 11.59), BEAM, 0.1)
	for face: float in [-1.0, 1.0]:
		var frame := core + Vector3(0, 28.55, face * 5.57)
		box(frame, Vector3(2.87, 55.4, 0.37), SEAL)
		box(frame + Vector3.BACK * face * 0.17, Vector3(2.38, 54.7, 0.13), Color("#3c4c67"), 0, Basis.IDENTITY, GLASS)
		for y in 7:
			var lintel := frame + Vector3(0, 7.45 * (y - 3), face * 0.26)
			box(lintel, Vector3(3.33, 0.48, 0.48), EDGE)
		var gate := core + Vector3(-side * 2.14, 56.03, face * 2.58)
		box(gate, Vector3(0.28, 4.08, 4.66), SOFFIT)
		box(gate - Vector3.RIGHT * side * 0.16, Vector3(0.14, 3.62, 3.96), EDGE, 0, Basis.IDENTITY, STEEL)
		box(gate + Vector3(-side * 0.18, 2.04, 0), Vector3(0.12, 0.16, 2.41), BLUE, 0, Basis.IDENTITY, LIGHT)
		box(core + Vector3(-side * 6.89, 56.49, face * 5.29), Vector3(0.51, 5.36, 0.58), CONCRETE)

func _hanger(origin: Vector3, seat: float, y: float, side: float, length: float) -> void:
	var lower := origin + Vector3.UP * y
	var top := origin + Vector3.UP * seat
	for z: float in [-0.65, 0.65]:
		var edge := Vector3.BACK * z
		rail(top + edge, lower + edge, Vector2(0.31, 0.28), EDGE, STEEL)
	if seat > 40.0:
		box(top, Vector3(1.18, 0.69, 1.98), SOFFIT, 0.08)
	rail(lower + Vector3.RIGHT * side * 0.49, lower - Vector3.RIGHT * side * length,
		Vector2(1.94, 0.98), BEAM, FRAME, 0.083)

func _transom(a: Vector3, b: Vector3) -> void:
	var low := Vector3.UP * 44.75
	var high := Vector3.UP * 48.86
	rail(a + low, b + low, Vector2(3.21, 1.16), WEB)
	rail(a + high, b + high, Vector2(2.61, 0.73), EDGE)
	var count := ceili((b.x - a.x) / 5.3)
	for i in count:
		var left := a.lerp(b, float(i) / count)
		var right := a.lerp(b, float(i + 1) / count)
		rail(left + (low if i % 2 else high), right + (high if i % 2 else low), Vector2(1.99, 0.74), BEAM)

func _crossing(a: Vector3, b: Vector3) -> void:
	# The traffic deck bears on two deep plate girders. A recessed soffit
	# conceals the drains and supplies hard points for the track suspension.
	var centre := (a + b) * 0.5
	var span := b.x - a.x + 8.4
	box(centre + Vector3.UP * 53.42, Vector3(span, 1.16, 12.08), PATH, 0.19)
	box(centre + Vector3.UP * 51.73, Vector3(span - 0.6, 3.43, 3.08), SOFFIT, 0.13)
	var count := ceili(span / 16.0)
	for side: float in [-1.0, 1.0]:
		var axis := centre + Vector3.BACK * side * 4.74
		box(axis + Vector3.UP * 51.64, Vector3(span - 0.6, 3.24, 0.95), WEB, 0.14)
		box(axis + Vector3.UP * 50.39, Vector3(span, 0.62, 1.88), BEAM)
		box(axis + Vector3(0, 54.54, side * 0.79), Vector3(span, 1.15, 0.74), CONCRETE, 0.12)
		for i in count:
			var rib := axis + Vector3.RIGHT * span * ((i + 0.5) / count - 0.5)
			box(rib + Vector3(0, 51.65, -side * 2.38), Vector3(0.39, 2.8, 5.66), BEAM)
			box(rib + Vector3(0, 54.71, side * 1.16), Vector3(1.94, 0.34, 0.17), SOFFIT)
			box(rib + Vector3(0, 54.71, side * 1.25), Vector3(1.61, 0.16, 0.054), AMBER, 0, Basis.IDENTITY, LIGHT)
			box(rib + Vector3(0, 54.0, -side * 2.23), Vector3(4.94, 0.037, 0.14), EDGE)


static func plantings(chunk: Node3D) -> void:
	# The curbs follow the actual row of tree roots. They are flush
	# paving trim, separate from the solid trunks and upper guideways.
	var paving := IndustrialArt.new()
	for child in chunk.get_children():
		if not child is MultiMeshInstance3D or not child.multimesh.has_meta(&"species"):
			continue
		var bank: MultiMesh = child.multimesh
		var footprint := GroundArt.TerrainContact._footprint(bank.mesh)
		var middle := footprint.get_center()
		var radius := footprint.size * 0.58 + Vector2(0.56, 0.56)
		var points := PackedVector2Array()
		for pose: Transform3D in bank.get_meta(&"placements"):
			for i in 10:
				var xz := middle + Vector2.from_angle(i * TAU / 10.0) * radius
				var p := pose * Vector3(xz.x, 0, xz.y)
				points.append(Vector2(p.x, p.z))
		var hull := Geometry2D.convex_hull(points)
		var axis := Vector3(hull[0].x, -0.987, hull[0].y)
		for index in hull.size() - 1:
			var a := Vector3(hull[index].x, axis.y, hull[index].y)
			var b := Vector3(hull[index + 1].x, axis.y, hull[index + 1].y)
			if index > 0 and index < hull.size() - 2:
				paving.triangle(axis, a, b, Color("#483a34"), Vector3.UP, FRAME)
				for j in range(paving.finishes.size() - 3, paving.finishes.size()):
					paving.finishes[j].y = 0.11
			var extension := a.direction_to(b) * 0.093
			var lift := Vector3.UP * 0.039
			paving.rail(a + lift - extension, b + lift + extension, Vector2(0.24, 0.21),
				CONCRETE if index % 3 else EDGE, FRAME, 0.035)
	if paving.vertices.is_empty():
		return
	var surface := paving.instance()
	surface.mesh.set_meta(&"decorative_ground_cover", true)
	surface.visibility_range_end = 385.0
	chunk.add_child(surface)
