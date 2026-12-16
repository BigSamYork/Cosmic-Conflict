extends RefCounted

const Art := preload("res://scripts/industrial_art.gd")
const Stone := preload("res://scripts/impact_stone.gd")
const RANGE := 10.25
static var panel: ArrayMesh
static var shard: ArrayMesh

# Clip each bisector to the two adjacent ice plates. Short splinters fork
# from the surviving edges, so the pressure cracks occupy the gaps between
# the actual slabs instead of a second, unrelated radial arrangement.
static func fault(layout: PackedVector3Array, floor_at: Callable, rng: RandomNumberGenerator) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var sites := PackedVector2Array()
	for site in layout:
		sites.append(Vector2(site.x, site.z))
	for i in sites.size():
		for j in range(i):
			var a := sites[i]
			var b := sites[j]
			var center := (a + b) * 0.5
			var tangent := (b - a).orthogonal().normalized()
			var projection := center.dot(tangent)
			var reach := sqrt(RANGE * RANGE - center.length_squared() + projection * projection)
			var start := -projection - reach
			var end := -projection + reach
			for k in sites.size():
				if k == i or k == j:
					continue
				var delta := sites[k] - a
				var limit := 0.5 * (sites[k].length_squared() - a.length_squared()) - center.dot(delta)
				var rate := tangent.dot(delta)
				if absf(rate) < 0.00001:
					if limit < 0.0:
						start = end
						break
					continue
				if rate > 0:
					end = minf(end, limit / rate)
				else:
					start = maxf(start, limit / rate)
			if end - start < 0.25:
				continue
			var p := center + tangent * start
			var q := center + tangent * end
			var width := rng.randf_range(0.146, 0.39)
			_split(st, p, q, width, floor_at, rng, true)
	return st.commit()

static func _split(st: SurfaceTool, p: Vector2, q: Vector2, width: float, floor_at: Callable,
		rng: RandomNumberGenerator, primary: bool) -> void:
	var span := p.distance_to(q)
	var count := maxi(2, ceili(span / (0.491 if primary else 0.318)))
	var direction := p.direction_to(q)
	var across := direction.orthogonal()
	var old_left: Vector3
	var old_right: Vector3
	for i in count + 1:
		var t := float(i) / count
		var jitter := rng.randf_range(-0.132, 0.132) * sin(t * PI)
		var middle := p.lerp(q, t) + across * jitter
		var w := width * rng.randf_range(0.69, 1.15)
		w *= 1.0 - 0.94 * smoothstep(3.31, RANGE, middle.length()) if primary else 1.0 - 0.97 * t
		var left := _ground(middle - across * w, floor_at)
		var right := _ground(middle + across * w, floor_at)
		if i > 0:
			for point: Vector3 in [old_left, old_right, left, left, old_right, right]:
				st.set_uv(Vector2(-1.0 if point == old_left or point == left else 1.0, point.length() / RANGE))
				st.add_vertex(point)
		if primary and i > 0 and i < count and rng.randf() < 0.24:
			var turn := rng.randf_range(0.447, 1.194) * (1 if rng.randi() % 2 else -1)
			var tip := middle + direction.rotated(turn) * rng.randf_range(0.96, 2.65)
			_split(st, middle, tip, w * 0.413, floor_at, rng, false)
		old_left = left
		old_right = right

static func _ground(p: Vector2, floor_at: Callable) -> Vector3:
	var point := Vector3(p.x, 0, p.y)
	point.y = floor_at.call(point) + 0.052
	return point

static func chipped_ice() -> ArrayMesh:
	if shard == null:
		var art := Art.new()
		Stone.chip(art, Vector3.ZERO, Vector3(0.81, 0.96, 0.67), Basis.IDENTITY, Color.WHITE, 1.433)
		shard = art.mesh()
	return shard

static func torn_panel() -> ArrayMesh:
	if panel != null:
		return panel
	var art := Art.new()
	# The fold runs diagonally through a thin sheet. Its raw edge catches
	# heat, with an oxidised interior revealed underneath the painted skin.
	var outline := [Vector3(-0.49, 0.21, -0.46), Vector3(-0.276, 0.11, -0.367),
		Vector3(0.087, -0.035, -0.561), Vector3(0.465, -0.061, -0.382),
		Vector3(0.47, 0.083, 0.259), Vector3(0.196, -0.031, 0.521),
		Vector3(0.072, -0.061, 0.364), Vector3(-0.336, 0.11, 0.593),
		Vector3(-0.48, 0.14, -0.169)]
	var inside := Vector3.DOWN * 0.063
	for i in outline.size():
		var a: Vector3 = outline[i]
		var b: Vector3 = outline[(i + 1) % outline.size()]
		var n := b.cross(a).normalized()
		art.triangle(Vector3.ZERO, a, b, Color("#9b8d87"), n)
		art.triangle(inside, a + inside, b + inside, Color("#3c434c"), -n)
		art.panel(a, b, b + inside, a + inside, Color("#e89756"), Art.LIGHT)
	for i in art.finishes.size():
		art.finishes[i] = Vector2(0.71 if art.finishes[i].x == Art.LIGHT else 0.0, Art.STEEL)
		art.colors[i] = art.colors[i].linear_to_srgb()
	panel = art.mesh()
	return panel
