extends Node3D
## One survey basin exists at a time. Only the visited planet's seed is
## needed to reconstruct the mesh, landing heights, vegetation and sky.

const Sites := preload("res://scripts/planet_sites.gd")
const CELL := 10.0
const INNER := 100
const HALF := INNER + 16
const ROW := HALF * 2 + 1
const SKIES := ["", "icy_mix", "desert_mix", "ocean_mix", "swamp_mix", "city_mix"]
const TEXTURES := ["ignis_surface", "cryo_surface", "kharon_surface",
	"thalassa_surface", "xylo_surface", "regolith"]
const HAZE := ["#ad7263", "#b5cbdc", "#ebbf91", "#88acbd", "#a1c4b7", "#967993"]
const LOW := ["#563e3f", "#8fbbd7", "#bd7746", "#d2b88a", "#80945a", "#594963"]
const HIGH := ["#b17358", "#eaf6ff", "#f7ce99", "#648762", "#c9b369", "#cb8b89"]

var pads: PackedVector2Array
var decks := PackedFloat32Array()
var biome: int
var _vertices := PackedVector3Array()
var _sky: ShaderMaterial
var _sea: ShaderMaterial

func build(planet: Dictionary) -> void:
	biome = Sites.biome(planet)
	pads = Sites.waypoints(planet)
	var rng := RandomNumberGenerator.new()
	rng.seed = int(planet.seed) ^ 0x18134b
	_environment(rng)
	preload("res://scripts/system_sky.gd").apply(_sky, planet.get("system_id", -1))
	var field := FastNoiseLite.new()
	field.seed = int(planet.seed) & 0x7fffffff
	field.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	field.frequency = rng.randf_range(0.0021, 0.0037)
	field.fractal_octaves = 5
	field.fractal_gain = 0.48
	var relief := rng.randf_range(0.82, 1.23)
	for pad in pads:
		decks.append(maxf(7.0, _rock(field, pad, relief)))
	var mass := MeshInstance3D.new()
	mass.mesh = _terrain_mesh(field, relief)
	mass.name = "SurveyTerrain"
	var finish := ShaderMaterial.new()
	finish.shader = preload("res://shaders/expedition_terrain.gdshader")
	finish.set_shader_parameter("swatch", load("res://assets/ground/%s.png" % TEXTURES[biome]))
	var deposits := preload("res://assets/ground/ignis_basalt.png") if biome == 0 else preload("res://assets/ground/sea_detail.png")
	finish.set_shader_parameter("deposits", deposits)
	finish.set_shader_parameter("lowland", Color(LOW[biome]))
	finish.set_shader_parameter("highland", Color(HIGH[biome]))
	finish.set_shader_parameter("biome", biome)
	mass.material_override = finish
	add_child(mass)
	if biome == 3:
		_water()
	_scatter(rng)

func _environment(rng: RandomNumberGenerator) -> void:
	var weather := WorldEnvironment.new()
	var env := Environment.new()
	var haze := Color(HAZE[biome])
	var sun := rng.randf_range(0.17, 0.55) if biome != 5 else 0.075
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	_sky = ShaderMaterial.new()
	_sky.shader = preload("res://shaders/sky.gdshader")
	_sky.set_shader_parameter("cloud_atlas", preload("res://assets/ground/sector_sky.png"))
	_sky.set_shader_parameter("atmosphere_mix", 1.0)
	_sky.set_shader_parameter("horizon_haze", Vector3(haze.r, haze.g, haze.b))
	_sky.set_shader_parameter("sun_height", sun)
	if biome > 0:
		_sky.set_shader_parameter(SKIES[biome], 1.0)
	env.sky.sky_material = _sky
	env.sky_rotation.y = rng.randf_range(-0.28, 0.28)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#a5b3d1").lerp(haze, 0.24)
	env.ambient_light_energy = 0.57
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.fog_enabled = true
	env.fog_sky_affect = 0.0
	env.fog_light_color = haze
	env.fog_density = 0.00083
	env.glow_enabled = VectorArt.graphics_quality > 0
	env.glow_intensity = 0.68
	env.glow_hdr_threshold = 1.16
	weather.environment = env
	add_child(weather)
	var key := DirectionalLight3D.new()
	key.basis = Basis.looking_at(-Vector3(-0.44, sun, -1.0).rotated(Vector3.UP, env.sky_rotation.y))
	key.light_energy = 1.12
	key.light_color = Color("#ffe4be").lerp(Color.WHITE, sun)
	key.shadow_enabled = VectorArt.graphics_quality > 0
	key.directional_shadow_max_distance = 195.0
	key.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	add_child(key)

func _water() -> void:
	var ocean := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(4900, 4900)
	_sea = ShaderMaterial.new()
	_sea.shader = preload("res://shaders/storm_water.gdshader")
	_sea.set_shader_parameter("sea_detail", preload("res://assets/ground/sea_detail.png"))
	_sea.set_shader_parameter("shelf_color", preload("res://assets/ground/thalassa_surface.png"))
	_sea.set_shader_parameter("cloud_atlas", preload("res://assets/ground/sector_sky.png"))
	ocean.mesh = plane
	ocean.material_override = _sea
	ocean.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(ocean)

func advance(time: float) -> void:
	if VectorArt.graphics_quality > 0:
		_sky.set_shader_parameter("surface_time", time)
		if _sea:
			_sea.set_shader_parameter("wave_time", time)
			_sky.set_shader_parameter("weather_time", time)

func _rock(field: FastNoiseLite, point: Vector2, relief: float) -> float:
	var value := field.get_noise_2dv(point)
	var broad := field.get_noise_2dv(point * 0.37 + Vector2(1725, 880))
	var y := value * 105.0 + broad * 76.0
	match biome:
		0, 1: y += 48.0 * pow(1.0 - absf(value), 5.0)
		2: y = y * 0.26 + 58.0 * smoothstep(0.11, 0.28, value) + 32.0 * smoothstep(0.31, 0.44, value)
		3: y = y * 0.72 - 21.0
		4: y *= 0.68
	return y * relief

func _height(field: FastNoiseLite, point: Vector2, relief: float) -> float:
	var y := _rock(field, point, relief)
	for index in pads.size():
		var d := point.distance_squared_to(pads[index])
		if d < 175.0 * 175.0:
			return lerpf(decks[index], y, smoothstep(76.0, 175.0, sqrt(d)))
	# The low-resolution apron rises into a broken skyline beyond the
	# playable district. Its last row is hidden in the atmospheric haze.
	var edge := smoothstep(975, 1550, point.length())
	var peaks := 77.0 + 211.0 * absf(field.get_noise_2dv(point * 0.63))
	return y + edge * peaks

func _axis(i: int) -> float:
	var rings := maxi(0, absi(i) - INNER)
	return CELL * i + signi(i) * rings * rings * 5.0

func _terrain_mesh(field: FastNoiseLite, relief: float) -> ArrayMesh:
	_vertices.resize(ROW * ROW)
	var normals := PackedVector3Array()
	normals.resize(ROW * ROW)
	var indices := PackedInt32Array()
	indices.resize((ROW - 1) * (ROW - 1) * 6)
	for z in ROW:
		for x in ROW:
			var p := Vector2(_axis(x - HALF), _axis(z - HALF))
			_vertices[x + z * ROW] = Vector3(p.x, _height(field, p, relief), p.y)
	var base := 0
	for z in ROW:
		for x in ROW:
			var i := x + z * ROW
			var dx := _vertices[i + int(x < ROW - 1)] - _vertices[i - int(x > 0)]
			var dz := _vertices[i + ROW * int(z < ROW - 1)] - _vertices[i - ROW * int(z > 0)]
			normals[i] = dz.cross(dx).normalized()
			if x < ROW - 1 and z < ROW - 1:
				indices[base] = i
				indices[base + 1] = i + 1
				indices[base + 2] = i + ROW
				indices[base + 3] = i + 1
				indices[base + 4] = i + ROW + 1
				indices[base + 5] = i + ROW
				base += 6
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = _vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = indices
	var result := ArrayMesh.new()
	result.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return result

func terrain(at: Vector2) -> float:
	# Barycentric sampling on the very triangles the pilot can see. Sampling
	# the noise again would let the ship clip the lip of a sharp ridge.
	var p := at.clamp(Vector2(-990, -990), Vector2(990, 990)) / CELL + Vector2(HALF, HALF)
	var i := int(p.x) + int(p.y) * ROW
	var f := p - p.floor()
	if f.x + f.y <= 1.0:
		return _vertices[i].y * (1.0 - f.x - f.y) + _vertices[i + 1].y * f.x + _vertices[i + ROW].y * f.y
	return _vertices[i + 1 + ROW].y * (f.x + f.y - 1.0) + _vertices[i + 1].y * (1.0 - f.y) + _vertices[i + ROW].y * (1.0 - f.x)

func floor_height(at: Vector2) -> float:
	var y := terrain(at)
	return maxf(y, 0.0) if biome == 3 else y

func _scatter(rng: RandomNumberGenerator) -> void:
	# Clusters use a single mesh and draw call. Full-resolution flora and
	# buildings are reserved for the three landing areas.
	var rock := IndustrialArt.new()
	var pigment := Color(LOW[biome]).darkened(0.23)
	if biome == 4:
		rock.rod(Vector3.DOWN, Vector3.UP * 1.6, 0.11, Color("#684637"), IndustrialArt.FRAME, 5)
		for level in 3:
			rock.rod(Vector3.UP * (0.55 + level * 0.53), Vector3.UP * (2.35 + level * 0.37),
				0.87 - level * 0.18, pigment.darkened(0.39 - 0.04 * level), IndustrialArt.PAINT, 6, 0.05)
	else:
		for i in 3:
			var foot := Vector3(rng.randf_range(-0.8, 0.8), -1.0, rng.randf_range(-0.8, 0.8))
			var tip := foot + Vector3(0.33, rng.randf_range(1.4, 3.3), 0.13)
			rock.rod(foot, tip, 0.91, pigment.lightened(0.055 * i), IndustrialArt.PAINT, 6, 0.71 if biome == 2 else 0.21)
	var pieces := MultiMesh.new()
	pieces.transform_format = MultiMesh.TRANSFORM_3D
	pieces.mesh = rock.mesh()
	var poses: Array[Transform3D] = []
	for group in 210:
		var center := Vector2(rng.randf_range(-945, 945), rng.randf_range(-945, 945))
		for i in rng.randi_range(5, 17):
			var p := center + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(0, 48)
			var y := terrain(p)
			if (biome == 3 and y < 0) or p.distance_to(pads[0]) < 68 or p.distance_to(pads[1]) < 68 or p.distance_to(pads[2]) < 68:
				continue
			var size := rng.randf_range(0.44, 2.64)
			var pose := Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(size, size * rng.randf_range(0.66, 1.74), size))
			poses.append(Transform3D(pose, Vector3(p.x, y, p.y)))
	pieces.instance_count = poses.size()
	for i in poses.size():
		pieces.set_instance_transform(i, poses[i])
	var stones := MultiMeshInstance3D.new()
	stones.multimesh = pieces
	var material := StandardMaterial3D.new()
	material.vertex_color_use_as_albedo = true
	material.roughness = 0.93
	stones.material_override = material
	add_child(stones)
