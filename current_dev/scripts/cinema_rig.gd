extends RefCounted
## A single sunlight direction drives the shadow map, sky and planetary limb.

const SKY := preload("res://shaders/cinema_sky.gdshader")
const PBR := preload("res://shaders/completion_pbr.gdshader")
const ATLAS := preload("res://assets/ground/sector_sky.png")
const ORBIT := 0
const PAD := 1
const ASCENT := 2
const DAWN := 3

static func mount(parent: Node3D, backing: ShaderMaterial, key: DirectionalLight3D, fill: DirectionalLight3D,
		reduced: bool, miniature := false) -> Environment:
	var env := Environment.new()
	backing.shader = SKY
	backing.set_shader_parameter("weather_map", ATLAS)
	env.sky = Sky.new()
	env.sky.radiance_size = Sky.RADIANCE_SIZE_128 if miniature else Sky.RADIANCE_SIZE_256
	env.sky.sky_material = backing
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_sky_contribution = 0.58
	env.ambient_light_color = Color("#74849b")
	env.ambient_light_energy = 0.64
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.94
	env.glow_enabled = not reduced and not miniature
	env.glow_intensity = 0.5
	env.glow_bloom = 0.015
	env.glow_hdr_threshold = 1.35
	env.fog_sky_affect = 0.0
	var surround := WorldEnvironment.new()
	surround.environment = env
	parent.add_child(surround)
	key.shadow_enabled = not miniature and VectorArt.graphics_quality > 0
	key.shadow_bias = 0.033
	key.shadow_normal_bias = 0.68
	key.shadow_blur = 1.34
	key.directional_shadow_max_distance = 154
	key.directional_shadow_blend_splits = true
	key.directional_shadow_fade_start = 0.82
	key.light_angular_distance = 0.53
	parent.add_child(key)
	parent.add_child(fill)
	return env

static func illuminate(env: Environment, sky: ShaderMaterial, source: Texture2D, layer: int,
		key: DirectionalLight3D, fill: DirectionalLight3D, rotation: Vector3, energy: float, tint: Color) -> void:
	key.rotation_degrees = rotation
	key.light_color = tint
	key.light_energy = energy
	fill.rotation_degrees = Vector3(-rotation.x * 0.74, rotation.y + 158, 0)
	fill.light_color = Color("#86abda")
	fill.light_energy = 0.33 if layer == ORBIT else 0.24
	sky.set_shader_parameter("panorama", source)
	sky.set_shader_parameter("solar_direction", key.basis.z)
	sky.set_shader_parameter("elevation", layer)
	env.sky.sky_material = sky
	env.background_mode = Environment.BG_SKY
	env.fog_enabled = layer != ORBIT
	env.fog_density = 0.00055 if layer == ASCENT else 0.0011
	env.fog_light_color = Color("#8ba4ba") if layer != DAWN else Color("#ccab90")
	env.ambient_light_energy = 0.63 if layer == ORBIT else 0.50

static func planet(parent: Node3D, sector: String, position: Vector3, radius: float, sun: Vector3) -> Node3D:
	var globe := LaunchApproach._planet_model(sector)
	globe.position = position
	globe.scale = Vector3.ONE * radius
	parent.add_child(globe)
	var surface := globe.get_child(0) as MeshInstance3D
	var finish: ShaderMaterial = surface.material_override.duplicate()
	finish.set_shader_parameter("solar_direction", sun)
	surface.material_override = finish
	var air := LaunchApproach.air_shell(sector)
	air.material_override.set_shader_parameter("reveal", 1.0)
	air.material_override.set_shader_parameter("solar_direction", sun)
	globe.add_child(air)
	return globe

static func finish(texture: Texture2D, strength := 0.53, pitch := 0.0) -> ShaderMaterial:
	var surface := ShaderMaterial.new()
	surface.shader = PBR
	surface.set_shader_parameter("deck_pbr_tex", texture)
	surface.set_shader_parameter("reflection_strength", strength)
	surface.set_shader_parameter("tile_size", pitch)
	return surface

static func model_finish(texture: Texture2D, strength: float, id: String, folder: String, span: float) -> ShaderMaterial:
	# Each model has its own scale and motion. Keep this material separate from
	# the shared architecture, deck and people in the same shot.
	var surface := finish(texture, strength)
	if folder == "fleet" or id.begins_with("hangar_") or id in [
			"orbital_jump_gate", "astra_launch_catapult", "cargo_gantry", "astra_terminal"]:
		surface.set_shader_parameter("hull_detail_tex", FleetArt.HULL_HIGH_DETAIL)
		surface.set_shader_parameter("is_ship_hull", true)
		# Small craft retain the flight finish. Capital ships have wider
		# plates, independent of the scale used to place them in the scene.
		surface.set_shader_parameter("hull_detail_scale", clampf(3.8 / maxf(span, 1.0), 0.028, 0.19))
	return surface

static func skin(model: Node3D, material: ShaderMaterial) -> void:
	for child: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		if child.name == "Occlusion":
			continue
		child.material_override = material
		child.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON

static func floor_slab(parent: Node3D, center: Vector3, size: Vector2, texture: Texture2D, pitch: float) -> MeshInstance3D:
	var slab := MeshInstance3D.new()
	slab.name = "FloorSlab"
	var block := BoxMesh.new()
	block.size = Vector3(size.x, 0.8, size.y)
	slab.mesh = block
	# This is the receiving plane. Casting a second copy of its surface
	# produces a moving shadow pattern across the tile at oblique angles.
	slab.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	slab.material_override = finish(texture, 0.6, pitch)
	slab.position = center - Vector3.UP * 0.4
	parent.add_child(slab)
	return slab
