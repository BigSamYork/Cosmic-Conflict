extends Node3D

# The encounter director controls age, so pausing and crossing the contact time
# in one physics step produce the same pose as normal flight.
const CONTACT := 2.5
const DUST_COUNT := 38
const CHIP_COUNT := 22
const WALKER_SCALE := 1.6
const STONE := preload("res://shaders/igneous_stone.gdshader")
const WAKE := preload("res://shaders/igneous_wake.gdshader")
const BASIN := preload("res://shaders/impact_basin.gdshader")
const SPLINTER := preload("res://shaders/igneous_splinter.gdshader")
const GEOLOGY := preload("res://assets/ground/regolith.png")
const Impact := preload("res://scripts/surface_impact.gd")

var walker_encounter := false
var walker_branching := true
var walker: Node3D
var sector := "kharon"
var source_world := Vector3.INF
var stone := MeshInstance3D.new()
var wake := MeshInstance3D.new()
var scar := MeshInstance3D.new()
var dust := MultiMeshInstance3D.new()
var chips := MultiMeshInstance3D.new()
var light := OmniLight3D.new()
var wake_ink := ShaderMaterial.new()
var stones_ink := ShaderMaterial.new()
var crust := ShaderMaterial.new()
var landings := PackedFloat32Array()
var start := Vector3.ZERO
var ground_y := 0.0
var launch_set := false
var spokes := PackedVector3Array()
var sizes := PackedFloat32Array()
var seed_value := 0.0
var seeded_offset := Vector3.ZERO

func _ready() -> void:
	if walker_encounter:
		walker = preload("res://scripts/kharon_piledriver.gd").new()
		walker.scale = Vector3.ONE * WALKER_SCALE
		walker.ground_height = _walker_floor
		add_child(walker)
	stones_ink.shader = STONE
	stones_ink.set_shader_parameter("volcanic", sector == "ignis")
	stones_ink.set_shader_parameter("geology", GEOLOGY)
	stones_ink.set_shader_parameter("seam_color", Color("#846448"))
	stone.material_override = stones_ink
	add_child(stone)
	wake_ink.shader = WAKE
	wake_ink.set_shader_parameter("basalt",sector == "ignis")
	wake.mesh = Impact.wake()
	wake.material_override = wake_ink
	wake.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(wake)
	var puff := QuadMesh.new()
	puff.size = Vector2(4.0,4.0)
	var vapor := ShaderMaterial.new()
	vapor.shader = preload("res://shaders/frontier_hazard_dust.gdshader")
	vapor.set_shader_parameter("terrain", true)
	_build_batch(dust, puff, vapor, DUST_COUNT)
	var shard_material := ShaderMaterial.new()
	shard_material.shader = SPLINTER
	_build_batch(chips, Impact.chip(), shard_material, CHIP_COUNT)
	crust.shader = BASIN
	crust.set_shader_parameter("volcanic", sector == "ignis")
	crust.set_shader_parameter("geology", GEOLOGY)
	scar.material_override = crust
	scar.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(scar)
	light.light_color = Color("#ff893d") if sector == "ignis" else Color("#ffc28d")
	light.omni_attenuation = 1.4
	light.omni_range = 24.0
	add_child(light)
	# The director may position this instance immediately after adding it.
	stone.hide()
	wake.hide()
	scar.hide()
	chips.hide()
	dust.hide()
	light.hide()

func _seed_event() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(global_position.round())
	seed_value = rng.randf_range(-9,9)
	seeded_offset = Vector3(rng.randf_range(48,78) * (-1 if rng.randi()%2 else 1),rng.randf_range(90,120),rng.randf_range(-90,-36))
	for i in range(DUST_COUNT + CHIP_COUNT):
		var angle := i * 2.39996 + rng.randf_range(-0.18,0.18)
		spokes.append(Vector3(cos(angle), rng.randf(), sin(angle)))
		sizes.append(rng.randf_range(0.65,1.3))
	stones_ink.set_shader_parameter("shape_seed",seed_value)

func _build_batch(node: MultiMeshInstance3D, mesh: Mesh, mat: Material, count: int) -> void:
	node.multimesh = MultiMesh.new()
	node.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	node.multimesh.use_colors = true
	node.multimesh.use_custom_data = node == dust
	node.multimesh.mesh = mesh
	node.multimesh.instance_count = count
	node.material_override = mat
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)

func _floor(x: float,z: float) -> float:
	var point := transform * Vector3(x,0,z)
	var surface := GroundArt.surface_plane(point, sector, walker_branching)
	point.y = GroundArt.surface_height(point, surface)
	return (transform.affine_inverse() * point).y

func _prepare_shape() -> void:
	if not walker_encounter:
		var variant := (6 if seed_value < 3.1 else 2) if sector == "ignis" else 0
		stone.mesh = AsteroidArt.impact_mesh(variant)
		stones_ink.set_shader_parameter("formation", float(variant))
	var incoming := _trajectory(1.0) - _trajectory(0.97)
	scar.mesh = Impact.crater(_floor, incoming, seed_value, walker_encounter)
	# Compute each ballistic landing once on the actual canyon or fork.
	# Sample time directly, so seeking and long frames have the same motion.
	for i in CHIP_COUNT:
		var velocity := _launch_velocity(i)
		var launch_y := _launch_height()
		var hit := 2.41
		for step in 14:
			var t := (step + 1.0) * 0.19
			var p := velocity * t
			if launch_y + p.y - 9.6 * t * t > _floor(p.x, p.z):
				continue
			var low := t - 0.19
			hit = t
			for iteration in 6:
				var mid := 0.5 * (low + hit)
				var at := velocity * mid
				if launch_y + at.y - 9.6 * mid * mid > _floor(at.x, at.z):
					low = mid
				else:
					hit = mid
			break
		landings.append(hit)

func _launch_height() -> float:
	return (ground_y if walker_encounter else maxf(ground_y, 0.0)) + 0.12

func _launch_velocity(i: int) -> Vector3:
	var grain := spokes[DUST_COUNT + i]
	var mass := sizes[DUST_COUNT + i]
	var speed := (6.0 + 6.5 * grain.y) * (1.36 - mass * 0.39)
	var rise := (9.0 + 6.0 * grain.y) * (1.19 - mass * 0.23)
	return Vector3(grain.x * speed, rise * (0.48 if walker_encounter else 1.0), grain.z * speed)

func _trajectory(t: float) -> Vector3:
	if sector == "ignis":
		return start*(1.0-t) + Vector3.UP*(4*t*(1-t)*maxf(21.0,start.length()*0.23))
	return start*(1.0-pow(maxf(0,t),1.25))

func advance_event(age: float, reduced: bool) -> void:
	dust.material_override.set_shader_parameter("elapsed", age)
	if not launch_set:
		_seed_event()
		start = to_local(source_world) if source_world.is_finite() else seeded_offset
		if sector=="ignis" and not source_world.is_finite():
			start.y = _floor(start.x,start.z)+VolcanoEruption.CRATER_HEIGHT
		ground_y = _floor(0,0)
		_prepare_shape()
		launch_set = true
	if walker_encounter:
		_advance_walker(age,reduced)
		return
	var t := clampf(age/CONTACT,0,1)
	var after := age-CONTACT
	var air := after<0
	var fade := 1-smoothstep(2.25,3.0,after)
	stone.visible = air
	wake.visible = air
	scar.visible = not air
	light.visible = fade>0.005
	if air:
		stone.position = _trajectory(t)
		stone.basis = Basis.from_euler(Vector3(age * 2.6, age * 0.9, age * 1.8)).scaled_local(Vector3(2.2, 1.6, 1.8))
		var tangent := _trajectory(t-.002) - _trajectory(t+.002)
		var reference := Vector3.RIGHT if absf(tangent.normalized().y)>0.96 else Vector3.UP
		var speed := 9.0 if sector=="ignis" else 28.0
		wake.basis = Basis.looking_at(tangent.normalized(),reference)*Basis.from_scale(Vector3(2.2,2.2,speed))
		wake.position = stone.position
		stones_ink.set_shader_parameter("velocity", -(global_basis * tangent).normalized())
		stones_ink.set_shader_parameter("intensity", 0.707 if reduced else 1.0)
		wake_ink.set_shader_parameter("phase", age)
		wake_ink.set_shader_parameter("intensity",0.55 if reduced else 1.0)
		light.position = stone.position
		light.light_energy = (0.62 if reduced else 1.05)*(0.5+t)
	else:
		light.position = Vector3.UP*1.5
		light.light_energy = (1.8 if reduced else 4.6)*exp(-after*3.4) + 0.20*fade
		_light_scar(after)
	_update_ejecta(age,reduced)

func _light_scar(after: float) -> void:
	crust.set_shader_parameter("effect_opacity", 1.0 - smoothstep(2.25, 3.0, after))
	crust.set_shader_parameter("age", after)

func _walker_floor(x: float, z: float) -> float:
	return _floor(x*WALKER_SCALE,z*WALKER_SCALE)/WALKER_SCALE

func _advance_walker(age: float, reduced: bool) -> void:
	walker.advance(age)
	if walker.destroyed and walker.disabled_at < CONTACT:
		dust.hide()
		chips.hide()
		scar.hide()
		return
	var after := age - CONTACT
	if after >= 0:
		_update_ejecta(age,reduced)
		scar.show()
		_light_scar(after)
		return
	chips.hide()
	dust.show()
	dust.material_override.set_shader_parameter("tread", Vector2(1.154, 1.691) * WALKER_SCALE)
	var count := 12 if reduced else 20
	dust.multimesh.visible_instance_count = count
	for i in count:
		# Fan sand out from the actual load-bearing tread. The diagonal
		# pair in mid-swing has no new pressure plume beneath the shoe.
		var shoe: Node3D = walker.shoes[i % 4]
		var step: float = walker.foot_loading[i % 4]
		var loaded := 1.0 - smoothstep(0.003, 0.133, walker.foot_lifts[i % 4])
		var turn := floori(i / 4.0)
		var lag := float(turn) / (3.0 if reduced else 5.0)
		var travel := fposmod(step + 0.071, 1.0)
		var pulse := smoothstep(0.0, 0.092, travel) * (1.0 - smoothstep(0.18, 0.71, travel))
		var side := -1.0 if i % 4 < 2 else 1.0
		var edge: Vector3
		match turn:
			0:
				edge = Vector3(-0.676, 0, 1.64)
			1:
				edge = Vector3(-1.104, 0, -0.91)
			2:
				edge = Vector3(0.66, 0, 1.64 * side)
			3:
				edge = Vector3(0.51, 0, -1.639 * side)
			_:
				edge = Vector3(-1.091, 0, 0.81)
		var foot := (shoe.transform * edge) * WALKER_SCALE
		var outward := shoe.basis * edge.normalized()
		var gust := outward * (0.19 + 1.43 * travel) - Vector3.RIGHT * (0.47 + 0.63 * travel)
		var at := foot + gust + Vector3.LEFT * lag
		var lift := 0.245 + lag * (0.327 + 0.46 * travel)
		at.y = _floor(at.x, at.z) + lift
		var shoe_offset := shoe.basis.transposed() * (at - shoe.position * WALKER_SCALE)
		dust.multimesh.set_instance_custom_data(i, Color(lift, shoe_offset.x, shoe_offset.z))
		var size := Vector3(0.91 + lag * 0.86, 0.31 + lag * 0.48, 0.93) * sizes[i]
		var tint := Color("#764929").lerp(Color("#e3b675"), lag)
		tint.a = loaded * pulse * (0.777 - 0.19 * lag) * (1.0 - smoothstep(1.87, 2.34, age))
		dust.multimesh.set_instance_transform(i, Transform3D(shoe.basis.scaled_local(size), at))
		dust.multimesh.set_instance_color(i, tint)

func _update_ejecta(age: float, reduced: bool) -> void:
	var after := age - CONTACT
	var fade := 1.0 - smoothstep(1.95, 3.0, after)
	dust.visible = fade > 0
	chips.visible = age > 0.32 and after < 2.4
	dust.material_override.set_shader_parameter("tread", Vector2.ZERO)
	var count := 21 if reduced else DUST_COUNT
	dust.multimesh.visible_instance_count = count
	for i in count:
		var s := spokes[i]
		var clearance := 21.0
		var at: Vector3
		var size: Vector3
		var tint: Color
		if after < 0:
			var lag := (i + 1.0) / count * 0.693
			var prior := clampf((age - lag) / CONTACT, 0, 1)
			# Smoke is released along the actual arc. Only old, light
			# parcels peel away from the track under crosswind.
			at = _trajectory(prior) + Vector3(s.x, s.y, s.z) * lag * 3.45
			at.x += lag * lag * 4.03
			size = Vector3.ONE * (0.58 + lag * 2.61) * sizes[i]
			tint = Color("#635459") if sector == "ignis" else Color("#938983")
			tint.a = (0.168 if reduced else 0.282) * smoothstep(0, 0.2, age - lag) * (1.0 - lag)
		else:
			var low := i % 5 != 0
			var time := maxf(0, after - fmod(i * 0.37133, 0.283))
			var release := smoothstep(0.0, 0.268, time)
			var travel := 1.0 - exp(-time * (1.36 + 0.67 * s.y))
			var horizontal := Vector3(s.x, 0, s.z)
			var reach := (8.85 + 5.91 * s.y) if low else 2.42 + s.y * 1.61
			at = horizontal * (0.63 + reach * travel)
			at.x += time * time * (0.79 + 0.69 * s.y)
			var site := _floor(at.x, at.z)
			var height := 0.618 + time * (0.69 + 0.68 * s.y) if low else time * (3.17 + 2.08 * s.y)
			if walker_encounter:
				height *= 0.52 if low else 0.29
			at.y = lerpf(maxf(site, 0.0), site, smoothstep(0.0, 0.68, time)) + height
			clearance = at.y - site
			var width := (0.61 + travel * 0.771 + time * (0.71 + 0.47 * s.y)) * sizes[i]
			size = Vector3(1.23, 0.64 if low else 1.46, 1.09) * width
			tint = Color("#5e4d47") if sector == "ignis" else Color("#af8a5d")
			var lit := Color("#c37440") if sector == "ignis" else Color("#e2be89")
			tint = tint.lerp(lit, (0.34 + 0.373 * s.y) * exp(-time * 1.76))
			tint.a = fade * release * (0.31 if reduced else 0.561) * (1.0 - smoothstep(0.49, 2.39, time))
			if walker_encounter:
				tint.a *= 0.82
				size.y *= 0.66
		dust.multimesh.set_instance_custom_data(i, Color(clearance, 0, 0))
		dust.multimesh.set_instance_transform(i, Transform3D(Basis.from_scale(size), at))
		dust.multimesh.set_instance_color(i, tint)
	if not chips.visible:
		return
	var hot := sector == "ignis"
	var core := Color("#443732") if hot else Color("#564335")
	if after < 0:
		var count_in_air := 3 if reduced else 6
		chips.multimesh.visible_instance_count = count_in_air
		for i in count_in_air:
			var lag := 0.049 + i * 0.031
			var at := _trajectory(clampf((age - lag) / CONTACT, 0, 1))
			at += spokes[DUST_COUNT + i] * (1.34 + i * 0.37) * smoothstep(0.35, 1.25, age)
			var size := (0.391 - 0.033 * i) * sizes[DUST_COUNT + i]
			var spin := Vector3(age * 4.17 + i, age * 2.1, i * 2.61)
			var basis := Basis.from_euler(spin).scaled_local(Vector3(0.769, 1.213, 1.53) * size)
			chips.multimesh.set_instance_transform(i, Transform3D(basis, at))
			chips.multimesh.set_instance_color(i, Color(core, (0.81 if hot else 0.49) - i * 0.068))
		return
	var shards := 12 if reduced else CHIP_COUNT
	chips.multimesh.visible_instance_count = shards
	for i in shards:
		var time := minf(landings[i], after)
		var at := _launch_velocity(i) * time + Vector3.UP * (_launch_height() - 9.6 * time * time)
		var mass := sizes[DUST_COUNT + i]
		var size := (0.063 + mass * 0.327) * (1.0 - smoothstep(1.55, 2.4, after))
		var tumble := time * (6.2 - mass * 1.67)
		var basis := Basis.from_euler(Vector3(i * 1.6 + tumble, tumble * 1.21, i))
		var extent := Vector3(0.823, 1.079, 1.63) * maxf(size, 0.002)
		var pose := Transform3D(basis.scaled_local(extent), at)
		var tint := core.lerp(Color("#765f52") if hot else Color("#9b7752"), mass - 0.47)
		tint.a = 0.0 if walker_encounter else (0.87 if hot else 0.36) * exp(-after * 3.39)
		chips.multimesh.set_instance_transform(i, pose)
		chips.multimesh.set_instance_color(i, tint)
