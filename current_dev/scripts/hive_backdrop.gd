class_name HiveBackdrop
extends BeltBackdrop

# Keep only the passive background shells under the distant lighting curve.
# Active eggs and the rescue pod retain their individual foreground finish.
func build_hive(course: Transform3D, arrival: PackedVector3Array) -> void:
	transform = course
	var field_end := FlightDirector.ASTEROID_SPEED * (FlightDirector.ASTEROID_DURATION + FlightDirector.BELT_COAST_DURATION) - 24.0
	var paths: Array[PackedVector3Array] = [arrival]
	var bounds := AABB()
	if not arrival.is_empty():
		bounds.position = arrival[0]
		for point in arrival:
			bounds = bounds.expand(point)
	var path_bounds: Array[AABB] = [bounds]
	var rng := RandomNumberGenerator.new()
	rng.seed = 78341
	var occupied := PackedVector4Array()
	for section in range(ceili(field_end / 480.0)):
		var mothers := PackedVector4Array()
		for kind in 3:
			var mother := kind == 0
			var transforms: Array[Transform3D] = []
			var axes := PackedVector3Array()
			var speeds := PackedFloat32Array()
			var count := 14 if mother else 45
			for i in count:
				var size := rng.randf_range(18, 30) if mother else rng.randf_range(7, 17)
				var envelope := size * (3.12 if mother else 1.4)
				var at := Vector3.INF
				for attempt in 4:
					var candidate: Vector3
					if not mother and not mothers.is_empty() and i % 6 != 0:
						var parent := mothers[(i + kind * 9) % mothers.size()]
						candidate = _grouped_point(parent, envelope, i + kind * count, rng)
					else:
						var travel := section * 480.0 + rng.randf_range(-100, 380)
						var angle := (i + rng.randf()) * TAU / count + section * 1.57
						var distance := envelope + rng.randf_range(72, 165)
						candidate = FlightDirector.asteroid_point(travel) + Vector3(cos(angle), sin(angle), 0) * distance
					if -candidate.z + envelope > field_end or not clears_exit(candidate, envelope):
						continue
					if candidate.distance_to(FlightDirector.asteroid_point(-candidate.z)) < envelope + FlightState.WIDE_HALF_WIDTH + 12:
						continue
					if not _separate(candidate, envelope, occupied):
						continue
					if _clears_transits(course * candidate, envelope / 1.3, paths, path_bounds):
						at = candidate
						break
				if not at.is_finite():
					continue
				var extent := Vector4(at.x, at.y, at.z, envelope)
				occupied.append(extent)
				if mother:
					mothers.append(extent)
				var rotation := Basis.from_euler(Vector3(rng.randf_range(-0.15, 0.15), rng.randf_range(-0.6, 0.6), rng.randf_range(-0.3, 0.3))) if mother else Basis.from_euler(Vector3(rng.randf() * TAU, rng.randf() * TAU, rng.randf() * TAU))
				var velocity := Vector3.UP * rng.randf_range(0.003, 0.012) if mother else AsteroidArt.tumble_velocity(section * 301 + kind * 77 + i) * 0.18
				transforms.append(Transform3D(rotation.scaled(Vector3.ONE * size), at))
				axes.append(velocity.normalized())
				speeds.append(velocity.length())
				rocks.append({"position": course * at, "radius": envelope / 1.3, "peripheral": true, "kind": "mother" if mother else "egg"})
			if transforms.is_empty():
				continue
			var model := XyloArt.hive_mother(true) if mother else XyloArt.egg_ship(kind - 1, true)
			for surface: MeshInstance3D in model.get_children():
				surface.material_override = FleetArt.distant_shell
			_add_batch(model, transforms, axes, speeds, course * FlightDirector.asteroid_point(section * 480 + 240))
			batches[-1]["kind"] = "mother" if mother else "egg"

# A broken arc around each moving silhouette gives the clutches their own
# varying depth, without laying out another ring around the flight axis.
static func _grouped_point(parent: Vector4, radius: float, index: int, rng: RandomNumberGenerator) -> Vector3:
	var center := Vector3(parent.x, parent.y, parent.z)
	var radial := FlightDirector.asteroid_point(-parent.z).direction_to(center)
	var tangent := Vector3.BACK.cross(radial)
	var angle := index * 2.39996 + rng.randf_range(-0.89, 0.89)
	var side := tangent * cos(angle) + Vector3.BACK * sin(angle) + radial * rng.randf_range(-0.39, 0.74)
	return center + side.normalized() * (parent.w + radius + rng.randf_range(3.2, 28.0))

static func _separate(point: Vector3, radius: float, occupied: PackedVector4Array) -> bool:
	for other in occupied:
		var reach := radius + other.w
		if absf(point.z - other.z) >= reach:
			continue
		if point.distance_squared_to(Vector3(other.x, other.y, other.z)) < reach * reach:
			return false
	return true
