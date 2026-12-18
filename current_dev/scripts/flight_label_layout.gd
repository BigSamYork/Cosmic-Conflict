extends RefCounted

# Work in the same 1920 x 1080 design units as the masthead. World contacts
# remain at their actual projections. Only text and off-screen cues can move.
const GAP := 5.0
var origin := Vector2.ZERO
var scale := 1.0
var area := Rect2()
var glass := Rect2()
var combiner := Rect2()
var blocked: Array[Rect2] = []
var panels: Dictionary[StringName, Rect2] = {}
var tags: Array[Rect2] = []
var leaders := PackedVector2Array()
var projections := PackedVector2Array()

func start(safe: Rect2, viewport: Vector2, touch: bool, chase := false) -> void:
	origin = safe.position
	scale = maxf(0.01, minf(1.0, minf(safe.size.x / 1920.0, safe.size.y / 1080.0)))
	area = Rect2(Vector2.ZERO, safe.size / scale)
	blocked.clear()
	panels.clear()
	tags.clear()
	leaders.clear()
	projections.clear()
	var frame := CockpitInstruments.artwork_transform(viewport)
	var opening := PackedVector2Array(CockpitInstruments.PANELS.combiner.corners)
	combiner = Rect2(project(frame * opening[0]), Vector2.ZERO)
	for point in opening:
		combiner = combiner.expand(project(frame * point))
	combiner = combiner.grow(16)
	blocked.append(combiner)
	var sill := minf(area.size.y - 28, project(frame * Vector2(688, 557)).y)
	glass = Rect2(26, 134, area.size.x - 52, sill - 134)
	if chase:
		blocked.clear()
		combiner = Rect2(area.get_center().x - 274, 0, 548, 153)
		blocked.append(combiner)
		glass = Rect2(26, 134, area.size.x - 52, area.size.y - 374)
		blocked.append(Rect2(area.get_center() + Vector2(-244, 68), Vector2(488, 380)))
	if touch:
		# Room for the lower thumb arcs and the upper pause key.
		blocked.append(Rect2(0, area.end.y - 485, 487, 485))
		blocked.append(Rect2(area.end - Vector2(439, 485), Vector2(439, 485)))
		blocked.append(Rect2(area.end.x - 650, 8, 306, 147))

func project(point: Vector2) -> Vector2:
	return (point - origin) / scale

func reserve(point: Vector2, radius: float) -> void:
	var box := Rect2(point - Vector2.ONE * radius, Vector2.ONE * radius * 2.0)
	if box.intersects(area):
		blocked.append(box)

# Entry and exit fractions of a finite segment through a rectangular keepout.
# The clip is also used when a contact is behind the edge of the hold guide.
static func _span(box: Rect2, a: Vector2, b: Vector2) -> Vector2:
	var d := b - a
	if absf(d.x) < 0.0001: d.x = 0.0001
	if absf(d.y) < 0.0001: d.y = 0.0001
	var t := (box.position - a) / d
	var u := (box.end - a) / d
	return Vector2(maxf(0, maxf(minf(t.x, u.x), minf(t.y, u.y))),
		minf(1, minf(maxf(t.x, u.x), maxf(t.y, u.y))))

func free_at(rect: Rect2) -> bool:
	if not glass.encloses(rect):
		return false
	var padded := rect.grow(GAP)
	for box in blocked:
		if padded.intersects(box):
			return false
	for i in range(0, leaders.size(), 2):
		var span := _span(padded, leaders[i], leaders[i + 1])
		if span.x <= span.y:
			return false
	return true

func _clamp(at: Vector2, extent: Vector2) -> Rect2:
	return Rect2(at.round().clamp(glass.position.ceil(), (glass.end - extent).floor()), extent)

# Critical instructions get a second search along the free sides of existing
# panels. The preferred order is deterministic even when two labels coincide.
func nearest(extent: Vector2, preferred: PackedVector2Array, required := false,
		band := Vector2(-INF, INF)) -> Rect2:
	var top := maxf(glass.position.y, band.x)
	var bottom := minf(glass.end.y, band.y)
	if extent.y > bottom - top:
		return Rect2()
	for at in preferred:
		var shot := _clamp(at, extent)
		if shot.position.y >= top and shot.end.y <= bottom and free_at(shot):
			return shot
	if not required:
		return Rect2()
	var anchor := _clamp(preferred[0], extent)
	var rows := PackedFloat32Array([anchor.position.y, ceilf(top), floorf(bottom - extent.y)])
	for box in blocked:
		rows.append(ceilf(box.end.y + GAP))
		rows.append(floorf(box.position.y - extent.y - GAP))
	var best := Rect2()
	var cost := INF
	for y in rows:
		if y < top or y + extent.y > bottom:
			continue
		if (y - anchor.position.y) ** 2 >= cost:
			continue
		var candidate := Rect2(Vector2(anchor.position.x, y), extent)
		# Any free horizontal interval starts at the glass edge or the
		# trailing edge of an occupied strip on the same scan line.
		var columns := PackedFloat32Array([anchor.position.x, glass.position.x, floorf(glass.end.x - extent.x)])
		for box in blocked:
			if box.position.y - GAP < candidate.end.y and box.end.y + GAP > y:
				columns.append(ceilf(box.end.x + GAP))
				columns.append(floorf(box.position.x - GAP - extent.x))
		for x in columns:
			candidate.position.x = x
			var score := candidate.position.distance_squared_to(anchor.position)
			if score < cost and free_at(candidate):
				best = candidate
				cost = score
	return best

# Projection centres are a softer constraint than the pilot's commands.
# Prefer a clear sightline, without losing an instruction in a dense group.
func hidden_tracks(rect: Rect2) -> int:
	var count := 0
	var guard := rect.grow(20)
	for point in projections:
		count += int(guard.has_point(point))
	return count

func panel(id: StringName, extent: Vector2, preferred: PackedVector2Array) -> Rect2:
	var clear := PackedVector2Array()
	if preferred.size() > 1 and not projections.is_empty():
		for point in preferred:
			if hidden_tracks(_clamp(point, extent)) == 0:
				clear.append(point)
	clear.append_array(preferred)
	var box := nearest(extent.ceil(), clear, true)
	if box.has_area():
		panels[id] = box
		blocked.append(box)
	return box

static func around(at: Vector2, extent: Vector2, clearance: float, above := true) -> PackedVector2Array:
	var up := at - Vector2(extent.x * 0.5, extent.y + clearance)
	var down := at + Vector2(-extent.x * 0.5, clearance)
	return PackedVector2Array([up if above else down, down if above else up,
		at + Vector2(clearance, -extent.y * 0.5), at - Vector2(extent.x + clearance, extent.y * 0.5)])

func _link(screen: Vector2, box: Rect2, radius: float) -> bool:
	var tail := screen.clamp(box.position, box.end)
	var length := screen.distance_to(tail)
	if length <= radius + 3.0:
		return false
	var start := radius / length
	var path := Rect2(screen, Vector2.ZERO).expand(tail).grow(1.0)
	for obstacle in blocked:
		if not path.intersects(obstacle):
			continue
		var crossing := _span(obstacle.grow(2.0), screen, tail)
		if crossing.x > crossing.y:
			continue
		if crossing.x > start + 0.001:
			return false
		start = maxf(start, crossing.y)
	if (1.0 - start) * length < 3.0:
		return false
	var tip := screen.lerp(tail, start)
	for i in range(0, leaders.size(), 2):
		if Geometry2D.segment_intersects_segment(tip, tail, leaders[i], leaders[i + 1]) != null:
			return false
	leaders.append(tip)
	leaders.append(tail)
	return true

func tag(screen: Vector2, extent: Vector2, radius: float, urgent: bool, above: bool) -> Rect2:
	if not area.has_point(screen):
		return Rect2()
	var candidates := around(screen, extent, radius + 13)
	if above:
		candidates[1] = candidates[0] - Vector2(0, extent.y + GAP)
	var max_gap := 211.0 if urgent else 107.0
	for gap in [radius + 23, radius + 56, radius + 96, radius + 154]:
		if gap > max_gap:
			break
		for side in [-1, 1]:
			var shift := float(side) * (extent.x * 0.5 + 9)
			candidates.append(screen + Vector2(shift - extent.x * 0.5, -gap - extent.y))
			if not above:
				candidates.append(screen + Vector2(shift - extent.x * 0.5, gap))
		candidates.append_array(around(screen, extent, gap))
	for at in candidates:
		var box := _clamp(at, extent)
		if screen.distance_squared_to(screen.clamp(box.position, box.end)) > max_gap * max_gap:
			continue
		if free_at(box) and _link(screen, box, radius):
			blocked.append(box)
			tags.append(box)
			return box
	# A projected point hidden entirely by a prompt can still issue a
	# warning. Avoid drawing a spurious connector across the prompt.
	if urgent:
		var warning := nearest(extent, candidates, true)
		if warning.has_area():
			blocked.append(warning)
			tags.append(warning)
		return warning
	return Rect2()
