class_name VesperaArt
extends RefCounted

const NEON := Color("#d979d5")
const SIGNAL := Color("#73dce3")
const HULL := Color("#242035")
const PANEL := Color("#382b4c")

static func warm_cache() -> void:
	for factory in [pylon, turret_base, fighter, overlord, core_ring, nyx, traffic_pod, gate_emitter, horizon]:
		var model: Node3D = factory.call()
		model.free()

static func pylon() -> Node3D:
	return GroundArt.tower("vespera")

static func turret_base() -> Node3D:
	return FleetArt.model("mount_vespera", "ground")

static func fighter() -> Node3D:
	return FleetArt.model("vespera")

static func overlord() -> Node3D:
	return FleetArt.model("overlord_spire", "ground")

static func core_ring() -> Node3D:
	return FleetArt.model("induction_carousel", "ground")

static func nyx() -> Node3D:
	return FleetArt.model("nyx")

static func traffic_pod() -> Node3D:
	return FleetArt.model("traffic")

static func gate_emitter() -> Node3D:
	return FleetArt.model("gate_projector", "ground")

const Viaduct := preload("res://scripts/vespera_viaduct.gd")

static func terrain_chunk(start: float, branching: bool = false) -> Node3D:
	branching = branching and start + VectorArt.CHUNK_LENGTH > GroundRoute.FORK and start < GroundRoute.REJOIN
	var key: String = ("vespera_branch:%d" if branching else "vespera_terrain:%d") % int(start)
	if VectorArt.graphics_quality == 0:
		key += ":low"
	var cached: Node3D = VectorArt.cached_model(key)
	if cached != null:
		return cached
	var viaduct := Viaduct.new()
	var terrain := GeometryBatch.new()
	var scenery: Array[Transform3D] = []
	var district := RandomNumberGenerator.new()
	district.seed = hash(Vector2i(roundi(start / VectorArt.CHUNK_LENGTH), 81961))
	for row in range(8):
		var travel: float = start + row * 16
		var offset := GroundRoute.lateral_offset(travel) if branching else 0.0
		var next_offset := GroundRoute.lateral_offset(travel + 16) if branching else 0.0
		for column in range(32):
			var x: float = (column - 16) * 10.0
			var a: Vector3 = floor_point(x, travel)
			var b: Vector3 = floor_point(x + 10, travel)
			var c: Vector3 = floor_point(x + 10, travel + 16)
			var d: Vector3 = floor_point(x, travel + 16)
			# The wet pavement uses world coordinates. Extend its outer edge
			# without stretching the pattern or adding any collision triangles.
			if column == 31:
				b.x += offset
				c.x += next_offset
			terrain.surface(PackedVector3Array([a, b, c, d]), PackedInt32Array([0, 1, 2, 0, 2, 3]), Color.WHITE)
		viaduct.tracks(travel, offset, next_offset)
	for row in range(3):
		for side in [-1.0, 1.0]:
			for tier in range(3):
				var travel: float = start + 24 + row * 40 + district.randf_range(-3.0, 3.0)
				var x: float = side * (49 + tier * 40 + district.randf_range(0.0, 13.0))
				if branching and absf(x - GroundRoute.lateral_offset(travel)) < 36:
					continue
				if tier == 0 and district.randf() < 0.23:
					continue # Open squares expose the next block and the distant skyline.
				var at: Vector3 = floor_point(x, travel)
				var height := district.randf_range(38.0, 134.0) + tier * 8.0
				scenery.append(GroundArt.placement(at, Vector3(district.randf_range(0.81, 1.15), height / 60, 1), PI if side < 0 else 0.0))
	# Leave the descent and climb-out open above the centre line.
	var crossing := district.randf() < 0.28 and start >= 0.0 and start <= GroundRoute.REJOIN
	for station in 2:
		var travel := start + station * 64.0
		var offset := GroundRoute.lateral_offset(travel) if branching else 0.0
		viaduct.support(travel, offset, station == 1 and crossing)
	if branching:
		# Continue the skyline where the fork leaves the main district.
		# Use the same instanced towers, outside even the widest steering arc.
		for row in 4:
			var travel := start + 16 + row * 32 + district.randf_range(-3, 3)
			var offset := GroundRoute.lateral_offset(travel)
			if offset < 80:
				continue
			var at := floor_point(offset + 102 + (row % 2) * 21, travel)
			var scale_y := district.randf_range(0.95, 2.6)
			scenery.append(GroundArt.placement(at, Vector3(1.05, scale_y, 1)))
	# Reserve a service street either side of each transverse girder. A
	# building set back behind its bearing can still face this street.
	scenery = scenery.filter(func(pose: Transform3D) -> bool:
		var station := snappedf(-pose.origin.z, 64.0)
		if absf(-pose.origin.z - station) >= 20.0:
			return true
		var x := pose.origin.x - FlightState.rail_point(station).x
		return x < -100.0 or x > 100.0 + GroundRoute.lateral_offset(station))
	var chunk := GroundArt.finish_chunk(viaduct.build(), terrain, scenery, "vespera", start, branching)
	Viaduct.plantings(chunk)
	GroundArt.TerrainContact.new().build(chunk, "vespera", branching, viaduct.bearings)
	return VectorArt.remember_model(key, chunk) if start < VectorArt.TERRAIN_CACHE_CHUNKS * VectorArt.CHUNK_LENGTH else chunk

static func floor_point(x: float, travel: float) -> Vector3:
	return Vector3(FlightState.rail_point(travel).x + x, -1, -travel)

static func horizon() -> Node3D:
	var cached: Node3D = VectorArt.cached_model("vespera_horizon")
	if cached != null:
		return cached
	var batch := GeometryBatch.new()
	batch.surface(PackedVector3Array([Vector3(-20000, -12, -20000), Vector3(20000, -12, -20000), Vector3(20000, -12, 20000), Vector3(-20000, -12, 20000)]), PackedInt32Array([0, 1, 2, 0, 2, 3]), Color("#100e20"))
	var model := batch.build()
	var district := RandomNumberGenerator.new()
	district.seed = 0x5649535441
	var lots: Array[AABB] = []
	var tower_bounds := FleetArt.mesh_for("landmark_vespera", "ground").get_aabb()
	var block_bounds := FleetArt.mesh_for("vista_vespera", "ground").get_aabb()
	# Reserve separate avenues for the two shores of the route. Towers
	# around an interchange share a prevailing height, with shorter wings
	# in front and occasional gaps to the next district through the rain.
	for stretch in 10:
		var blocks: Array[Transform3D] = []
		var spires: Array[Transform3D] = []
		for side: float in [-1.0, 1.0]:
			for group in 3:
				var travel := stretch * 800.0 - 257.0 + group * 266.0 + district.randf_range(-48.0, 48.0)
				var depth := district.randf_range(252.0, 428.0)
				var height := district.randf_range(2.65, 5.35)
				var angle := district.randf_range(-0.29, 0.29)
				var count := district.randi_range(2, 3)
				for tower in count:
					var middle := tower == 0
					var row := travel + (0.0 if middle else ((85.0 if tower == 1 else -85.0) + district.randf_range(-7, 7)))
					var x := depth - (0.0 if middle else district.randf_range(-31.0, 85.0))
					var setback := GroundRoute.lateral_offset(row) + 173.0 if side > 0.0 else 0.0
					x = maxf(x, maxf(207.0, setback))
					var at := Vector3(FlightState.rail_point(row).x + side * x, -12.0, -row)
					var y := height * (1.0 if middle else district.randf_range(0.36, 0.81))
					var size := Vector3(district.randf_range(1.78, 3.71), y, district.randf_range(1.76, 3.05))
					var pose := GroundArt.placement(at, size, angle + side * (PI * 0.5 if tower == 1 else 0.0))
					var tall := middle or district.randf() < 0.25
					var lot := (pose * (tower_bounds if tall else block_bounds)).grow(2.0)
					# Groups can meet across district edges. Keep a real gap
					# between exterior walls, even after turning a wing.
					if lots.any(func(other: AABB) -> bool: return lot.intersects(other)):
						pose.origin.x += side * 94.0
						lot.position.x += side * 94.0
						if lots.any(func(other: AABB) -> bool: return lot.intersects(other)):
							continue
					lots.append(lot)
					if tall:
						spires.append(pose)
					else:
						blocks.append(pose)
		GroundArt.add_landmarks(model, "landmark_vespera", spires)
		GroundArt.add_landmarks(model, "vista_vespera", blocks)
	return VectorArt.remember_model("vespera_horizon", model)
