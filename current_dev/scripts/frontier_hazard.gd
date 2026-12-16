extends Node3D
## A time-sampled visual for the localized planetary strike. The encounter
## director owns contact and advances this clock even across long frames.
const Art := preload("res://scripts/frontier_hazard_art.gd")
const Fractures := preload("res://scripts/frontier_fractures.gd")
const FAULT := preload("res://shaders/glacier_fault.gdshader")
const SURFACE := preload("res://shaders/frontier_hazard_material.gdshader")
const DUST := preload("res://shaders/frontier_hazard_dust.gdshader")
const MAULER := preload("res://scripts/glacier_mauler.gd")
const CONTACT := 2.5
const END := 5.5
const NOSE := Vector3(0, -1.1, 9.25)
const BLOCKS := 13
const FRAGMENTS := 46
const CLOUDS := 24

var sector := "cryo"
var terrain_mounted := false
var branching := true
var creature_encounter := false
var creature: Node3D
var carriage: MeshInstance3D
var ice: MultiMeshInstance3D
var scar: MeshInstance3D
var fragments: MultiMeshInstance3D
var cloud: MultiMeshInstance3D
var light := OmniLight3D.new()
var material := ShaderMaterial.new()
var layout := PackedVector3Array()
var dimensions := PackedVector3Array()
var yaw := 0.72
var bearing_offsets := PackedFloat32Array()
var seats := PackedFloat32Array()
var carriage_support := PackedVector3Array()
var contact_patches: Array[MeshInstance3D] = []

func _ready() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(Vector2i(roundi(global_position.x), roundi(global_position.z))) ^ 629
	yaw *= -1.0 if rng.randi() % 2 else 1.0
	material.shader = SURFACE
	material.set_shader_parameter("ice", sector == "cryo")
	if sector == "cryo" and creature_encounter:
		# Scale the approach and the anatomy around the paw strike together.
		# The beast clears the canyon skyline while the feet still hit the marker.
		var stride := Node3D.new()
		stride.scale = Vector3.ONE * 1.55
		add_child(stride)
		creature = MAULER.new()
		creature.approach_side = signf(yaw)
		creature.ground_height = _floor_at
		stride.add_child(creature)
	elif sector == "cryo":
		ice = _instances(Art.glacier_block(), material, BLOCKS)
		for i in range(BLOCKS):
			var a := i * 2.39996 + rng.randf_range(-0.15, 0.15)
			var r := 6.7 * sqrt(float(i) / BLOCKS)
			layout.append(Vector3(cos(a) * r, a, sin(a) * r))
			dimensions.append(Vector3(rng.randf_range(2.8, 5.0), lerpf(15.0, 3.9, r / 7.0) * rng.randf_range(0.89, 1.09), rng.randf_range(0.86, 1.85)))
		scar = MeshInstance3D.new()
		for i in BLOCKS:
			bearing_offsets.append(rng.randf_range(-0.61, 0.74))
			var center := Vector3(layout[i].x, 0.0, layout[i].z)
			seats.append(_floor_at(center))
		scar.mesh = Fractures.fault(layout, _floor_at, rng)
		var ink := ShaderMaterial.new()
		ink.shader = FAULT
		scar.material_override = ink
		scar.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(scar)
	else:
		carriage = MeshInstance3D.new()
		carriage.mesh = Art.railcar()
		carriage.material_override = material
		add_child(carriage)
		# Keep only the lower and outboard sill, wheel and nose vertices for
		# the rolled body's contact with the road after the initial impact.
		var points: PackedVector3Array = carriage.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		var unique := {}
		for p in points:
			if (p.y < -0.96 and p.x < -1.1) or (p.x < -2.53 and p.y < 0.0):
				unique[p] = true
		carriage_support = PackedVector3Array(unique.keys())
		for i in 3:
			var patch := StageArt.shadow(self, Vector3.ZERO, Vector2(4.3, 6.21))
			patch.material_override = patch.material_override.duplicate()
			contact_patches.append(patch)
	var particle_mesh := Fractures.chipped_ice() if sector == "cryo" else Fractures.torn_panel()
	var chipped := ShaderMaterial.new()
	chipped.shader = SURFACE
	chipped.set_shader_parameter("ice", sector == "cryo")
	chipped.set_shader_parameter("debris", true)
	fragments = _instances(particle_mesh, chipped, FRAGMENTS)
	var quad := QuadMesh.new()
	quad.size = Vector2(2, 2)
	var vapor := ShaderMaterial.new()
	vapor.shader = DUST
	cloud = _instances(quad, vapor, CLOUDS)
	light.light_color = Color("#a0e5ff") if sector == "cryo" else Color("#ff914d")
	light.omni_range = 18.0
	light.shadow_enabled = false
	add_child(light)
	advance_event(0, false)

func _instances(mesh: Mesh, ink: Material, count: int) -> MultiMeshInstance3D:
	var set := MultiMesh.new()
	set.transform_format = MultiMesh.TRANSFORM_3D
	set.use_colors = true
	set.mesh = mesh
	set.instance_count = count
	var node := MultiMeshInstance3D.new()
	node.multimesh = set
	node.material_override = ink
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# Include the approaching train's spark trail before the impact.
	node.custom_aabb = AABB(Vector3(-110, -10, -110), Vector3(220, 140, 235))
	add_child(node)
	return node

func _floor_at(point: Vector3) -> float:
	if not terrain_mounted:
		return 0
	var world := transform * point
	return GroundArt.surface_height(world, GroundArt.surface_plane(world, sector, branching)) - position.y

func advance_event(age: float, reduced: bool) -> void:
	if cloud == null:
		return
	visible = age >= 0 and age < END
	if not visible:
		return
	var t := age - CONTACT
	if creature != null:
		creature.advance_event(age, reduced)
		light.position = Vector3(0, 3, 0)
		light.light_energy = 0.2 + 0.5 * exp(-absf(t) * 4.0)
	elif sector == "cryo":
		_glacier(age, t)
	else:
		carriage.transform = _carriage_pose(age)
		_seat_shadows()
		light.position = carriage.transform * Vector3(0, 0, 7.4)
		light.light_energy = 0.42 + 0.42 * exp(-3.0 * absf(t))
		material.set_shader_parameter("power", 0.47 + 0.30 * (0.5 + 0.5 * sin(age * 5.1)) if t < 0 else 0.13 + exp(-1.7 * t))
	light.visible = not reduced
	_particles(age, t, reduced)

func _glacier(age: float, t: float) -> void:
	var pressure := smoothstep(0.0, CONTACT, age)
	var escape := 1.0 - exp(-maxf(0, t) * 7)
	var decay := smoothstep(0.85, 2.98, t)
	var footprint := lerpf(0.05, 1.0, smoothstep(0, 2.1, age))
	scar.scale = Vector3(footprint, 1, footprint)
	scar.material_override.set_shader_parameter("reach", footprint)
	scar.material_override.set_shader_parameter("effect_opacity", 1.0 - smoothstep(2.17, 2.96, t))
	for i in range(BLOCKS):
		var site := layout[i]
		var heave := maxf(0.0, t + 0.095 - 0.024 * (i % 4))
		# The sheet flexes first, then the advancing pressure front tips the
		# fractured plates toward the rim. Slabs settle below the surface.
		var lift := 0.026 + 0.102 * pressure + (1 - exp(-heave * 8.2)) * (1 - 0.97 * decay)
		var angle: float = site.y + bearing_offsets[i]
		var tilt: float = (0.045 * pressure + 0.53 * escape) * (0.70 + 0.35 * sin(i * 1.7))
		var size := dimensions[i] * Vector3(0.9 + pressure * 0.1, lift, 1.0)
		var rotation_basis := Basis(Vector3.UP, -angle) * Basis(Vector3.BACK, -tilt)
		var sink := 0.21 + (1.0 - smoothstep(0.69, 2.39, age)) * 1.31 + decay * 1.34
		var origin := Vector3(site.x * (0.91 + 0.15 * escape), seats[i] - sink, site.z * (0.91 + 0.15 * escape))
		ice.multimesh.set_instance_transform(i, Transform3D(rotation_basis * Basis.from_scale(size), origin))
		ice.multimesh.set_instance_color(i, Color.WHITE.lerp(Color("#9bb9c6"), 0.14 + 0.13 * sin(i * 2.73)))
	light.position = Vector3(0, 2 + escape * 3, 0)
	light.light_energy = 0.15 + 0.38 * pressure + 0.5 * exp(-2.8 * absf(t))

func _carriage_pose(age: float) -> Transform3D:
	var t := age - CONTACT
	var direction := Vector3(sin(yaw), 0, cos(yaw))
	var bearing := yaw
	var pitch: float
	var roll: float
	var contact: Vector3
	if t < 0:
		var pre := clampf(age / CONTACT, 0, 1)
		contact = direction * (t * 32) + Vector3.UP * (51.0 * (1.0 - pre * pre) + 0.22)
		pitch = lerpf(0.095, 0.585, pre)
		roll = 0.19 + 0.22 * pre + 0.05 * sin(age * 3.4)
	else:
		var slide := 1 - exp(-t * 1.35)
		contact = direction * (17.0 * slide) + Vector3.UP * (0.22 + 1.05 * absf(sin(t * 7)) * exp(-t * 3))
		pitch = 0.585 * exp(-t * 1.84) + 0.10 * sin(t * 8) * exp(-2.0 * t)
		roll = 0.40 + 0.78 * (1.0 - exp(-0.824 * t)) + 0.10 * sin(t * 8) * exp(-t * 2.9)
		bearing += 0.36 * slide
	var pose := Basis(Vector3.UP, bearing) * Basis(Vector3.RIGHT, pitch) * Basis(Vector3.BACK, roll)
	var origin := contact - pose * NOSE
	if t > 0:
		var down := pose.transposed() * Vector3.DOWN
		var support := 0.0
		for point in carriage_support:
			support = maxf(support, point.dot(down))
		# Allow the leading corner to crumple on impact. As the carriage
		# skids, pivot onto whichever wheel, sill or handrail is now lowest.
		var bounce := 0.34 * absf(sin(t * 7.1)) * exp(-t * 2.33)
		origin.y = lerpf(origin.y, support + bounce - 0.031, smoothstep(0.0, 0.214, t))
	return Transform3D(pose, origin)

func _seat_shadows() -> void:
	var pose := carriage.transform
	var angle := atan2(pose.basis.z.x, pose.basis.z.z)
	for i in contact_patches.size():
		var patch := contact_patches[i]
		var p := pose * Vector3(-0.65, -0.87, (i - 1.0) * 6.13)
		var weight := 1.0 - smoothstep(1.13, 13.45, p.y)
		patch.visible = weight > 0.003
		if patch.visible:
			patch.position = Vector3(p.x, 0.036, p.z)
			patch.rotation.y = angle
			patch.material_override.set_shader_parameter("density", weight * 0.72)

func _particles(age: float, t: float, reduced: bool) -> void:
	var frozen := sector == "cryo"
	var sparks := fragments.multimesh
	var dust := cloud.multimesh
	cloud.material_override.set_shader_parameter("elapsed", age)
	sparks.visible_instance_count = 16 if reduced else FRAGMENTS
	dust.visible_instance_count = 9 if reduced else CLOUDS
	sparks.visible_instance_count = 0 if frozen and t < 0 else sparks.visible_instance_count
	for i in range(sparks.visible_instance_count):
		var angle := i * 2.39996
		var radial := Vector3(cos(angle), 0, sin(angle))
		var at: Vector3
		var size: Vector3
		var spin: Basis
		var tint: Color
		if frozen or t >= 0:
			var u := maxf(0, t - 0.014 * (i % 11))
			var grain := fmod(i * 0.37731, 1.0)
			var scale := 0.27 + 0.79 * grain * grain
			var speed := 4.1 + fmod(i * 3.37, 7.1) - 2.63 * grain
			var rise := 8.4 + fmod(i * 2.74, 10.3) - 2.26 * grain
			var scatter := radial * (0.7 + speed * u) + Vector3.UP * (rise * u - 9.6 * u * u + 0.15)
			if not frozen:
				scatter += Vector3(sin(yaw), 0, cos(yaw)) * (0.36 + u * 6.3)
			elif creature != null:
				scatter.x += -2.29 if i % 2 else 2.29
			at = scatter
			var width := 0.26 + 0.36 * fmod(i * 0.6813, 1.0)
			size = Vector3(width, 0.88, 0.39) * scale if frozen else Vector3(0.57, 0.65, 1.84) * scale
			var tumble := u * (6.77 - 3.37 * grain)
			spin = Basis.from_euler(Vector3(angle + tumble, angle * 0.7, angle + tumble * 1.26))
			if frozen:
				tint = Color("#80adbf").lerp(Color("#d3e5ed"), grain)
			else:
				tint = Color("#ffd096").lerp(Color("#b1a494"), smoothstep(0.11, 0.76, u))
			if at.y < _floor_at(at) or t < 0.014 * (i % 11):
				size *= 0.001
		else:
			# Sampling the actual falling body's earlier pose leaves a curved
			# wake from each failing bogie while the camera moves past it.
			var u := fposmod(age * 1.30 + i * 0.618, 1.0)
			var old := _carriage_pose(maxf(0, age - u * 0.63))
			at = old * Vector3(-2.295 if i % 2 else 2.295, -2.069, -4.578)
			at += radial * (u * (1 + i % 3)) + Vector3.UP * (-3 * u * u)
			size = Vector3(0.123, 0.386, 0.253 + 0.132 * (i % 4)) * (1.0 - u * 0.84)
			spin = old.basis * Basis.from_euler(Vector3(u * angle, angle * 0.637, u * 7.31))
			tint = Color("#ffb777").lerp(Color("#dc5726"), u)
		sparks.set_instance_transform(i, Transform3D(spin * Basis.from_scale(size), at))
		sparks.set_instance_color(i, tint)
	for i in range(dust.visible_instance_count):
		var angle := i * 2.39996
		var radial := Vector3(cos(angle), 0, sin(angle))
		var at: Vector3
		var width: float
		var alpha: float
		var tint: Color
		if t < 0 and not frozen:
			var trail := float(i) / dust.visible_instance_count
			var past := _carriage_pose(maxf(0.0, age - trail * 1.19))
			at = past * Vector3(-2.295 if i % 2 else 2.295, -2.069, -4.578)
			at += Vector3.UP * trail * 4.61 + radial * (0.19 + 0.49 * trail)
			width = 0.42 + 2.52 * trail
			alpha = (1.0 - trail) * 0.53 * minf(1, age * 2.0)
			tint = Color("#716763")
		else:
			var delay := fmod(i * 0.1163, 0.336)
			var swell := maxf(0.0, t - delay)
			var grade := fmod(i * 0.37709, 1.0)
			var rad := (3.68 if frozen else 1.22) + grade * (3.79 if frozen else 1.97)
			var spread := (1.0 - exp(-swell * 1.72)) * (2.41 + grade * 5.68)
			at = radial * (rad + spread)
			if not frozen:
				var distance := 13.1 * (1.0 - exp(-0.911 * swell)) * (0.51 + grade)
				at += Vector3(sin(yaw), 0, cos(yaw)) * distance
			at.x += swell * swell * 1.15
			at.y = _floor_at(at) + 0.36 + grade * 0.83 + swell * (1.08 + grade * 1.49)
			width = 1.0 + smoothstep(0, CONTACT, age) * (0.72 + grade) + swell * (0.68 + 0.5 * grade)
			var precursor := 0.224 * smoothstep(0.23, 2.12, age) if frozen else 0.0
			var release := (0.661 if frozen else 0.838) * (1.0 - exp(-swell * 8.21))
			alpha = (precursor + release) * (1.0 - smoothstep(0.49, 2.79, t)) * (1.0 - 0.246 * grade)
			if frozen:
				tint = Color("#7899ab").lerp(Color("#d3e2ed"), grade)
			else:
				tint = Color("#746964").lerp(Color("#b7a697"), grade)
		dust.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3(width, width * (0.73 + 0.14 * (i % 3)), width)), at))
		tint.a = alpha
		dust.set_instance_color(i, tint)
