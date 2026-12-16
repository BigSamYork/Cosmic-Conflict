class_name VolcanoEruption
extends Node3D

const CRATER_HEIGHT: float = 3.65
const Rock := preload("res://scripts/industrial_art.gd")
const Stone := preload("res://scripts/impact_stone.gd")
const BASALT := preload("res://shaders/volcanic_basalt.gdshader")
const SIDES := 48
const LIP := 7
const OUTLETS: Array[float] = [0.197, 1.44, 2.176, 3.417, 4.185, 5.451]
const PROFILE: Array[Vector2] = [
	Vector2(4.82, 0.0), Vector2(4.49, 0.13), Vector2(4.04, 0.42),
	Vector2(3.51, 0.84), Vector2(2.81, 1.43), Vector2(2.16, 2.25),
	Vector2(1.53, 3.22), Vector2(1.059, 4.18), Vector2(0.732, 3.807),
	Vector2(0.489, 3.36),
]
const SMOKE_COUNT: int = 30
const CINDER_COUNT: int = 16
static var basalt: ShaderMaterial
static var cinder: ShaderMaterial
static var smoke_mesh: QuadMesh
static var smoke_material: ShaderMaterial

var rings: Array[PackedVector3Array] = []
var cone: Node3D
var jet: Node3D
var smoke: MultiMeshInstance3D
var cinders: Array[MultiMeshInstance3D] = []
var lava_material: ShaderMaterial
var terrain_height: Callable
var lava_light := OmniLight3D.new()

func _ready() -> void:
	cone = cone_model()
	add_child(cone)
	var lava := MeshInstance3D.new()
	lava.mesh = _lava_mesh()
	lava.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	lava_material = ShaderMaterial.new()
	lava_material.shader = preload("res://shaders/volcanic_lava.gdshader")
	lava_material.render_priority = 1
	lava.material_override = lava_material
	add_child(lava)
	lava_light.light_color = Color("#ff792e")
	lava_light.omni_range = 12.0
	lava_light.omni_attenuation = 1.45
	lava_light.position.y = 2.6
	lava_light.distance_fade_enabled = true
	lava_light.distance_fade_begin = 85.0
	lava_light.distance_fade_length = 30.0
	add_child(lava_light)
	jet = EncounterArt.heat_plume()
	jet.position.y = CRATER_HEIGHT
	add_child(jet)
	if smoke_mesh == null:
		smoke_mesh = QuadMesh.new()
		smoke_mesh.size = Vector2(3.9,3.9)
	smoke = _instances(smoke_mesh, ash_material(), SMOKE_COUNT)
	add_child(smoke)
	var stones := cinder_model()
	var stone := stones.get_child(0) as MeshInstance3D
	var instances := _instances(stone.mesh, stone.material_override, CINDER_COUNT)
	add_child(instances)
	cinders.append(instances)
	stones.free()

func update_visual(time: float, eruption_age: float, active: bool, cooling: float, height: float) -> void:
	var warming: float = clampf(eruption_age + 1.0, 0, 1) if eruption_age < 0 else 1.0
	var ash_alpha: float = (1.0 - smoothstep(0.2, 1.0, cooling)) if eruption_age >= 0 else 0.0
	jet.visible = active
	jet.scale = Vector3(1.0, height - CRATER_HEIGHT, 1.0)
	if active:
		jet.advance(time)
	lava_material.set_shader_parameter("activity", (0.12 + warming * 0.32) if eruption_age < 0 else 1.0 - smoothstep(0.1, 1, cooling))
	lava_material.set_shader_parameter("flow_amount", 0.2 + warming * 0.5 if eruption_age < 0 else minf(1, 0.7 + eruption_age * 0.5))
	lava_material.set_shader_parameter("flow_time", time)
	lava_light.light_energy = 0.38 + 0.52 * (warming if eruption_age < 0 else 1.0 - cooling) + 0.03 * sin(time * 2.4)
	_emit_ash(time, eruption_age, active, cooling, warming, ash_alpha)
	for i in range(CINDER_COUNT):
		var age: float = eruption_age - (i % 6) * 0.17
		var angle := i * 2.399
		var speed := 1.8 + (i % 4) * 0.45
		var p := Vector3(cos(angle) * speed * maxf(0, age),
			CRATER_HEIGHT + (10 + i % 5) * age - 7 * age * age, sin(angle) * speed * maxf(0, age))
		var size := 0.136 + 0.164 * fposmod(i * 0.6813, 1.0)
		var extent := Vector3(0.81 + 0.26 * sin(i * 0.72), 1.07 + 0.23 * cos(i * 1.26), 0.82) * size
		var axis := Basis.from_euler(Vector3(age * 2.4, angle + age, age * (3.0 + i * 0.31)))
		var pose := Transform3D(axis.scaled_local(extent), p)
		var alpha := (1.0 - smoothstep(1.0, 2.7, age)) if age >= 0 and p.y > 0.2 else 0.0
		var stones := cinders[0].multimesh
		stones.set_instance_transform(i, pose)
		stones.set_instance_color(i, Color(1, 1, 1, alpha))

func _emit_ash(time: float, eruption_age: float, active: bool, cooling: float, warming: float, strength: float) -> void:
	var count := 18 if PrimaryArt.reduced else SMOKE_COUNT
	var column := smoke.multimesh
	column.visible_instance_count = count if strength > 0.01 else 6
	for i in column.visible_instance_count:
		var seed := fposmod(i * 0.618034, 1.0)
		var twist := i * 2.39996
		var position: Vector3
		var extent: Vector3
		var shade: Color
		if i < 6:
			var t := fposmod(time * (0.38 + seed * 0.12) + i / 6.0, 1.0)
			position = Vector3(sin(time * 0.82 + i) * t * 0.63 + t * t, CRATER_HEIGHT + t * (4.7 + warming * 3.82), t * 0.56)
			extent = Vector3.ONE * (0.39 + t * (0.68 + warming * 0.43))
			shade = Color("#64565a")
			shade.a = sin(t * PI) * (0.18 if active else 0.58)
		else:
			# Stagger the release around the throat. The leading billows
			# decelerate and shear downwind, lighter ash peels off their edges.
			var t := maxf(0.0, eruption_age - 1.937 * fposmod(i * 0.41791, 1.0))
			var travel := minf(2.6, t)
			var uplift := (17.113 + 3.231 * seed) * travel - 3.19 * travel * travel
			var drift := t * t * (1.56 + 0.742 * seed)
			var branch := twist + time * 0.167
			var spread := smoothstep(0.07, 1.15, t) * (0.29 + 4.13 * seed)
			position = Vector3(cos(branch) * spread + drift, CRATER_HEIGHT + uplift, sin(branch) * spread + drift * 0.38)
			var radius := 0.57 + (1.489 + 0.87 * seed) * smoothstep(0.0, 1.39, t) + cooling * 0.71
			extent = Vector3(1.0 + 0.19 * sin(branch), 1.21 - 0.34 * smoothstep(0.27, 1.25, t), 1.0) * radius
			shade = Color("#ac7050").lerp(Color("#786f6b"), smoothstep(0.0, 0.57, t))
			shade = shade.lerp(Color("#999593"), smoothstep(0.68, 1.83, t) * 0.72)
			shade.a = (0.763 - seed * 0.239) * smoothstep(0.0, 0.17, t) * (1.0 - smoothstep(1.3, 2.92, t)) * strength
		column.set_instance_transform(i, Transform3D(Basis.from_scale(extent), position))
		column.set_instance_color(i, shade)

static func ash_material() -> ShaderMaterial:
	if smoke_material == null:
		smoke_material = ShaderMaterial.new()
		smoke_material.shader = preload("res://shaders/volcanic_smoke.gdshader")
		smoke_material.set_shader_parameter("density_map",_density_map())
	return smoke_material

# One shared RG texture supplies irregular density and internally lit folds to all
# puffs. Baking the turbulence keeps the fragment shader to a single texture read.
static func _density_map() -> ImageTexture:
	var img := Image.create_empty(96,96,false,Image.FORMAT_RG8)
	var noise := FastNoiseLite.new()
	noise.seed = 527
	noise.frequency = 1.0
	noise.fractal_octaves = 4
	for y in img.get_height():
		for x in img.get_width():
			var p := (Vector2(x,y)+Vector2(0.5,0.5))/48.0-Vector2.ONE
			var q := p*3.5 + Vector2(noise.get_noise_2dv(p*2.3),noise.get_noise_2dv(p*2.3+Vector2(8,5)))*1.4
			var billow := noise.get_noise_2dv(q)*0.55+noise.get_noise_2dv(q*2.1)*0.25
			var edge := 0.73 - p.length() + billow * 0.33
			var density := smoothstep(-0.06,0.27,edge) * (0.62+0.38*smoothstep(-0.26,0.34,billow))
			var ridge := billow-noise.get_noise_2dv(q+Vector2(-0.20,-0.21))*0.60
			img.set_pixel(x,y,Color(density,clampf(0.48+2.2*ridge,0,1),0))
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)

static func _instances(mesh: Mesh, material: Material, count: int) -> MultiMeshInstance3D:
	var instances := MultiMesh.new()
	instances.transform_format = MultiMesh.TRANSFORM_3D
	instances.use_colors = true
	instances.mesh = mesh
	instances.instance_count = count
	var result := MultiMeshInstance3D.new()
	result.multimesh = instances
	result.material_override = material
	result.custom_aabb = AABB(Vector3(-14, -1, -14), Vector3(40, 45, 32))
	result.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return result

func collision_points() -> PackedVector3Array:
	var points := PackedVector3Array()
	for row in rings:
		points.append_array(row)
	return points

func _floor_at(point: Vector3) -> float:
	return float(terrain_height.call(point)) if terrain_height.is_valid() else 0.0

func _stone(angle: float, level: int) -> Vector3:
	var profile := PROFILE[level]
	var shoulder := cos(angle * 3.0 + 0.7) * 0.41 + sin(angle * 5.0 + 0.33) * 0.59
	var fissure := sin(angle * 13.0 + level * 0.61) * 0.57 + cos(angle * 19.0 - level * 0.27) * 0.43
	var grain := 0.71 * shoulder + 0.39 * fissure
	var radius := profile.x * (1.0 + grain * (0.021 if level <= 1 else 0.082))
	var point := Vector3(cos(angle) * radius, profile.y, sin(angle) * radius)
	if level <= 3:
		var floor_y := _floor_at(point)
		if level == 0:
			point.y = floor_y - 0.094
		elif level == 1:
			point.y = floor_y + 0.092 + grain * 0.061 - 0.22 * smoothstep(0.32, 1.13, floor_y)
		else:
			var lower := floor_y * (0.46 if level == 2 else 0.19)
			# Bury steep, up-slope sectors instead of raising a wall
			# to chase the very top of the adjacent canyon face.
			point.y = maxf(minf(profile.y + 0.429, floor_y + 0.15), point.y + lower + grain * 0.19)
	else:
		var notch := 0.0
		for stream in OUTLETS:
			var join := maxf(0.0, cos(angle - stream))
			notch = maxf(notch, pow(join, 72.0))
		var relief := 0.177 if level <= 7 else 0.084
		point.y += relief * grain - notch * (0.427 if level == LIP else 0.197)
	return point

func cone_model() -> Node3D:
	# Build a unique lower apron for every site. Its outer edge buries
	# into the actual canyon triangles, even across the fork and its bank.
	for level in PROFILE.size():
		var row := PackedVector3Array()
		for i in SIDES:
			row.append(_stone(i * TAU / SIDES, level))
		rings.append(row)
	var art := Rock.new()
	for level in PROFILE.size() - 1:
		for i in SIDES:
			var next := (i + 1) % SIDES
			var a := rings[level][i]
			var b := rings[level][next]
			var c := rings[level + 1][next]
			var d := rings[level + 1][i]
			var deposit := 0.5 + 0.25 * sin(i * 1.31) + 0.25 * cos(i * 0.71 - level * 1.67)
			var hue := Color("#3c3535").lerp(Color("#5c4942"), deposit)
			if level >= LIP:
				hue = hue.darkened(0.45)
			elif level <= 1:
				hue = hue.lerp(Color("#77635c"), 0.36)
			art.triangle(a, b, c, hue, (c - a).cross(b - a).normalized())
			art.triangle(a, c, d, hue, (d - a).cross(c - a).normalized())
	# Lightly embedded scree steps break up the lower shoulder and
	# cast catching faces along the lip without lifting the crater.
	var count := 37 if VectorArt.graphics_quality == 0 else 87
	for i in count:
		var angle := i * 2.39996
		var layer := 1.22 + 5.49 * fposmod(i * 0.3361, 1.0)
		var p := _slope(angle, layer)
		var size := 0.142 + 0.249 * fposmod(i * 0.778, 1.0)
		var shape := Vector3(size, size * (0.47 + 0.16 * sin(i * 2.7)), size * 0.731)
		var slope := atan2((_slope(angle, layer + 0.19) - p).y, 0.134)
		var basis := Basis(Vector3.UP, -angle) * Basis(Vector3.BACK, -slope)
		Stone.chip(art, p, shape, basis, Color("#544543"), i * 0.437)
	if basalt == null:
		basalt = ShaderMaterial.new()
		basalt.shader = BASALT
	return art.build(basalt)

func _slope(angle: float, layer: float) -> Vector3:
	# Barycentric interpolation on exactly the two facets emitted above.
	# A steeper stream follows the slope even when its banks span a notch.
	var station := fposmod(angle / TAU, 1.0) * SIDES
	var i := floori(station) % SIDES
	var j := (i + 1) % SIDES
	var level := clampi(floori(layer), 0, rings.size() - 2)
	var x := station - floorf(station)
	var y := layer - level
	var a := rings[level][i]
	var c := rings[level + 1][j]
	if x >= y:
		return a * (1.0 - x) + rings[level][j] * (x - y) + c * y
	return a * (1.0 - y) + rings[level + 1][i] * (y - x) + c * x

func _course(head: Vector3, heading: Vector2, n: int, stream: int) -> Vector3:
	var best_cost := INF
	var candidate := head
	for turn: float in [-0.61, -0.31, 0.0, 0.31, 0.61]:
		var direction := heading.rotated(turn + 0.102 * sin(n * 0.84 + stream))
		var probe := head + Vector3(direction.x, 0, direction.y) * 0.58
		probe.y = _floor_at(probe)
		var cost := probe.y + 0.17 * absf(turn)
		if cost < best_cost:
			best_cost = cost
			candidate = probe
	return candidate

func _lava_mesh() -> ArrayMesh:
	var vertices := PackedVector3Array()
	var coords := PackedVector2Array()
	var cells := PackedInt32Array()
	# Close the bottom of the throat with a recessed, radiating melt pool.
	var center := Vector3.UP * 3.23
	vertices.append(center)
	coords.append(Vector2(0.5, -1.0))
	for i in SIDES:
		vertices.append(rings[-1][i])
		coords.append(Vector2(0.0, -1.0))
		cells.append_array([0, i + 1, (i + 1) % SIDES + 1])
	var columns := 5 if VectorArt.graphics_quality == 0 else 7
	for stream in OUTLETS.size():
		var base := OUTLETS[stream]
		var head := _slope(base, PROFILE.size() - 1.0)
		var heading := Vector2(cos(base), sin(base))
		var width_scale := 0.73 + 0.33 * sin(stream * 4.36)
		var first := vertices.size()
		for row in 39:
			var layer := PROFILE.size() - 1.0 - row * 0.5
			var theta := base + 0.084 * sin(row * 0.43 + stream) * smoothstep(1.0, 9.0, row)
			if layer >= 1.0:
				var slope := _slope(theta, layer)
				if layer < LIP and (slope.y > head.y + 0.072 or _floor_at(slope) > slope.y + 0.047):
					break
				head = slope
				heading = Vector2(cos(theta), sin(theta))
			else:
				var next := _course(head, heading, row, stream)
				if next.y > head.y + 0.087:
					break
				heading = Vector2(next.x - head.x, next.z - head.z).normalized()
				head = next
			var cross := Vector3(-heading.y, 0, heading.x)
			var distance := Vector2(head.x, head.z).length()
			var width := (0.139 + 0.39 * smoothstep(1.0, 4.86, distance)) * width_scale
			width *= 1.0 + 0.21 * sin(row * 0.93 + stream) + 0.15 * cos(row * 0.43 + stream)
			width += 0.384 * exp(-0.086 * pow(row - 17.0 - stream * 0.37, 2.0))
			width *= 1.0 - 0.81 * smoothstep(33.0, 38.0, row)
			for col in columns:
				var u := float(col) / (columns - 1)
				var offset := 2.0 * u - 1.0
				var p := head + cross * offset * width
				if layer >= 1.0:
					p = _slope(theta + offset * width / maxf(distance, 0.47), layer)
				else:
					p.y = _floor_at(p)
				p.y += 0.031 + 0.071 * (1.0 - offset * offset)
				vertices.append(p)
				coords.append(Vector2(u, row / 38.0))
				if col > 0 and row > 0:
					var a := first + (row - 1) * columns + col - 1
					var b := a + columns
					cells.append_array([a, a + 1, b, b, a + 1, b + 1])
		# A run that meets an uphill bank cools in a short tongue.
		var last := vertices.size() - columns
		for row_offset in 3:
			var start := last - columns * row_offset
			if start < first:
				break
			var middle := vertices[start + floori(columns * 0.5)]
			for col in columns:
				var p := vertices[start + col]
				vertices[start + col] = p.lerp(middle, [0.764, 0.295, 0.072][row_offset])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_TEX_UV] = coords
	arrays[Mesh.ARRAY_INDEX] = cells
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh

static func cinder_model() -> Node3D:
	var cached := VectorArt.cached_model("volcanic_cinder")
	if cached != null:
		return cached
	var art := Rock.new()
	Stone.chip(art, Vector3.ZERO, Vector3(0.97, 0.85, 1.13), Basis.IDENTITY, Color.WHITE, 0.867)
	cinder = ShaderMaterial.new()
	cinder.shader = BASALT
	cinder.set_shader_parameter(&"airborne", true)
	return VectorArt.remember_model("volcanic_cinder", art.build(cinder))
