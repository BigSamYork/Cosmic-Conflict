class_name StormLightning
extends FrostField

signal aim_requested(field: StormLightning, cycle: int)
signal contact(body: CollisionObject3D, at: Vector3, direction: Vector3)
signal grounded(at: Vector3)

const CHANNEL := preload("res://shaders/storm_channel.gdshader")
const CORONA := preload("res://shaders/storm_corona.gdshader")
const STROKES := [0.0, 0.22, 0.53]
const HEIGHT_M := 105.0
const VIEW_RANGE := 680.0
var site := 0
var storm_seed := 0
var landing := Vector3.DOWN
var reduced := false
var pilot_radius := 2.5
var paths: Array[PackedVector3Array] = []
var parents := PackedInt32Array()
var cycle_id := -1
var next_stroke := 0
var channel := MeshInstance3D.new()
var ink := ShaderMaterial.new()
var ionization := ShaderMaterial.new()
var ocean_age := 0.0

func _ready() -> void:
	var footprint := PlaneMesh.new()
	footprint.size = Vector2.ONE * (2.62 * RADIUS)
	footprint.subdivide_depth = 9
	footprint.subdivide_width = 9
	var warning := MeshInstance3D.new()
	ionization.shader = CORONA
	ionization.set_shader_parameter(&"ripples", preload("res://assets/ground/sea_detail.png"))
	ionization.render_priority = 2
	warning.mesh = footprint
	warning.material_override = ionization
	warning.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	warning.extra_cull_margin = 3.0
	ring = warning
	add_child(ring)
	ink.shader = CHANNEL
	# Depth test against the finished screen-traced sea, including its horizon.
	ink.render_priority = 3
	channel.material_override = ink
	channel.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	plume = channel
	add_child(channel)
	ring.hide()
	channel.hide()

func active(at: float) -> bool:
	var t := fposmod(at + phase, CYCLE) - WARNING
	return t >= 0 and t < 0.85

func advance(delta: float, previous: Vector3, pilot: Vector3) -> bool:
	if delta <= 0:
		return false
	var before := age
	age += delta
	if global_position.distance_squared_to(pilot) > VIEW_RANGE * VIEW_RANGE:
		ring.hide()
		channel.hide()
		return false
	var hit_pilot := false
	var first_cycle := floori((before + phase) / CYCLE)
	var last_cycle := floori((age + phase) / CYCLE)
	for cycle in range(first_cycle, last_cycle + 1):
		if cycle_id != cycle:
			_prepare(cycle)
		var start := cycle * CYCLE - phase + WARNING
		while next_stroke < STROKES.size() and start + STROKES[next_stroke] <= age:
			var when: float = start + STROKES[next_stroke]
			if when >= before:
				var at := previous.lerp(pilot, clampf((when - before) / delta, 0, 1))
				var hit := _discharge(at)
				hit_pilot = hit_pilot or hit
			next_stroke += 1
	_update_visual()
	return hit_pilot

func _prepare(cycle: int) -> void:
	cycle_id = cycle
	next_stroke = 0
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(Vector3i(site + 173, cycle, storm_seed))
	landing = Vector3(rng.randf_range(-2, 2), -1.0, rng.randf_range(-3, 3))
	aim_requested.emit(self, cycle)
	ring.position = landing + Vector3.UP * 1.2
	var at_sea := position.y + landing.y < -0.6
	if at_sea:
		ring.position.y = FrontierArt.SEA_LEVEL - position.y + (0.69 if reduced else 0.29)
	ionization.set_shader_parameter(&"at_sea", at_sea)
	ionization.set_shader_parameter(&"site", Vector2(position.x + landing.x, position.z + landing.z))
	var cloud := Vector3(rng.randf_range(-29, 29), HEIGHT_M, rng.randf_range(-22, 22))
	var trunk := _channel_points(cloud, landing, 5, rng)
	paths.assign([trunk])
	parents = PackedInt32Array([-1])
	for i in range(6):
		var fork := trunk[3 + i * 4]
		var reach := rng.randf_range(20, 42) * (1.0 - 0.055 * i)
		var angle := rng.randf_range(0, TAU)
		var tip := fork + Vector3(cos(angle) * reach, -reach * rng.randf_range(0.42, 1.1), sin(angle) * reach)
		var branch := _channel_points(fork, tip, 3, rng)
		paths.append(branch)
		parents.append(0)
		if i % 2 == 0:
			var spur := branch[4]
			var split := Vector3(-sin(angle), -0.82, cos(angle)) * reach * 0.42
			parents.append(paths.size() - 1)
			paths.append(_channel_points(spur, spur + split, 2, rng))
	_upload()

func _channel_points(a: Vector3, b: Vector3, levels: int, rng: RandomNumberGenerator) -> PackedVector3Array:
	var points := PackedVector3Array([a, b])
	for _level in range(levels):
		var stepped := PackedVector3Array([points[0]])
		for i in range(1, points.size()):
			var span := points[i].distance_to(points[i - 1])
			var bend := Vector3(rng.randf_range(-0.21, 0.21), rng.randf_range(-0.05, 0.05), rng.randf_range(-0.21, 0.21))
			stepped.append(points[i - 1].lerp(points[i], 0.5) + bend * span)
			stepped.append(points[i])
		points = stepped
	return points

func _discharge(pilot: Vector3) -> bool:
	var query := PhysicsRayQueryParameters3D.new()
	query.collision_mask = 3 | SurfacePatrol.STORM_LAYER
	query.hit_back_faces = true
	var space := get_world_3d().direct_space_state
	var hit_pilot := false
	var changed := false
	for branch in range(paths.size()):
		var path := paths[branch]
		if path.is_empty():
			continue
		if branch > 0 and not paths[parents[branch]].has(path[0]):
			paths[branch] = PackedVector3Array()
			changed = true
			continue
		for i in range(1, path.size()):
			query.from = to_global(path[i - 1])
			query.to = to_global(path[i])
			var result := space.intersect_ray(query)
			var end: Vector3 = result.get("position", query.to)
			# Compare the pilot with the first solid contact on the same segment.
			var nearest := Geometry3D.get_closest_point_to_segment(pilot, query.from, end) if not end.is_equal_approx(query.from) else end
			if pilot_radius > 0 and nearest.distance_squared_to(pilot) <= pilot_radius * pilot_radius:
				end = nearest
				hit_pilot = hit_pilot or struck_cycle != cycle_id
				struck_cycle = cycle_id
			elif result.is_empty():
				continue
			else:
				contact.emit(result.collider, end, query.from.direction_to(query.to))
			path.resize(i + 1)
			path[i] = to_local(end)
			paths[branch] = path
			changed = true
			break
	if next_stroke == 0:
		grounded.emit(to_global(paths[0][-1]))
	if changed:
		_upload()
	return hit_pilot

func _upload() -> void:
	# Use a continuous ribbon per branch. Sharing the two edge vertices
	# through each bend keeps an unbroken current along the actual ray path.
	var centers := PackedVector3Array()
	var tangents := PackedVector3Array()
	var strips := PackedVector2Array()
	var stages := PackedVector2Array()
	var triangles := PackedInt32Array()
	var descent := maxf(0.01, paths[0][0].y - paths[0][-1].y)
	for branch in range(paths.size()):
		var points := paths[branch]
		var power := 1.0 if branch == 0 else (0.57 if parents[branch] == 0 else 0.31)
		for i in range(points.size()):
			var tangent := points[mini(i + 1, points.size() - 1)] - points[maxi(0, i - 1)]
			var at := centers.size()
			var along := float(i) / maxf(1, points.size() - 1)
			var delay := clampf((HEIGHT_M - points[i].y) / descent, 0.0, 1.0)
			for side in [-1, 1]:
				centers.append(points[i])
				tangents.append(tangent.normalized())
				strips.append(Vector2(along, side))
				stages.append(Vector2(delay, power))
			if i > 0:
				triangles.append_array(PackedInt32Array([at - 2, at - 1, at + 1, at - 2, at + 1, at]))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = centers
	arrays[Mesh.ARRAY_NORMAL] = tangents
	arrays[Mesh.ARRAY_TEX_UV] = strips
	arrays[Mesh.ARRAY_TEX_UV2] = stages
	arrays[Mesh.ARRAY_INDEX] = triangles
	var strokes := ArrayMesh.new()
	strokes.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	channel.mesh = strokes
	channel.extra_cull_margin = 4.0

func _update_visual() -> void:
	var t := fposmod(age + phase, CYCLE) - WARNING
	ring.visible = t < 0.0
	if ring.visible:
		ionization.set_shader_parameter(&"wave_time", ocean_age)
		ionization.set_shader_parameter(&"charge", 1.0 + t / WARNING)
		ionization.set_shader_parameter(&"quiet", reduced)
	channel.visible = t >= -0.26 and t < 0.85
	if channel.visible:
		ink.set_shader_parameter("stroke_age", t)
		ink.set_shader_parameter("quiet", reduced)

func cloud_brightness() -> float:
	if reduced or not channel.visible:
		return 0.0
	var t := fposmod(age + phase, CYCLE) - WARNING
	if t < 0.0:
		return 0.13 * smoothstep(-0.26, -0.015, t)
	var glow := 0.0
	for i in range(STROKES.size()):
		var elapsed: float = t - STROKES[i]
		if elapsed >= 0.0:
			# A sharp discharge illuminates the nearest vapour first.
			# Scattering from the rest of the cloud outlives the channel.
			var light := 1.19 * exp(-18.0 * elapsed) + 0.52 * exp(-6.6 * elapsed)
			glow += light / (1.0 + 0.64 * float(i))
	return glow * (1.0 - smoothstep(0.66, 0.85, t))
