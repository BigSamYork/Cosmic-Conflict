class_name FleetArt
extends RefCounted

const HULL_SHADER: Shader = preload("res://shaders/fleet_hull.gdshader")
const HULL_GRIME: Texture2D = preload("res://assets/textures/hull_grime.png")
const HULL_SCARS: Texture2D = preload("res://assets/textures/hull_blaster_scars.png")
const HULL_HIGH_DETAIL: Texture2D = preload("res://assets/textures/hull_high_detail.png")
const PILOT_LAYER := 16
static var hull_material := ShaderMaterial.new()
static var scenery := ShaderMaterial.new()
static var limb := ShaderMaterial.new()
static var egg_shell := ShaderMaterial.new()
static var meshes: Dictionary[String, Mesh] = {}

static func _static_init() -> void:
	hull_material.shader = HULL_SHADER
	scenery.shader = preload("res://shaders/scenery_hull.gdshader")
	limb.shader = scenery.shader
	limb.set_shader_parameter("chitin", true)
	limb.set_shader_parameter("weathered", false)
	egg_shell.shader = scenery.shader
	egg_shell.set_shader_parameter("living_shell", true)
	egg_shell.set_shader_parameter("weathered", false)
	for surface in [hull_material, scenery, limb, egg_shell]:
		surface.set_shader_parameter("hull_grime_tex", HULL_GRIME)
		surface.set_shader_parameter("hull_scars_tex", HULL_SCARS)
		surface.set_shader_parameter("hull_detail_tex", HULL_HIGH_DETAIL)

static func set_pulse_strength(strength: float) -> void:
	for surface in [hull_material, scenery, limb, egg_shell]:
		surface.set_shader_parameter("pulse_strength", strength)

static func mesh_for(id: String, folder: String = "fleet") -> Mesh:
	var path := "res://assets/%s/%s.glb" % [folder, id]
	if not meshes.has(path):
		var scene: PackedScene = load(path)
		var imported: Node3D = scene.instantiate()
		var surface := imported as MeshInstance3D
		if surface == null:
			surface = imported.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
		var mesh := surface.mesh
		assert(mesh.get_surface_count() == 1)
		var arrays := mesh.surface_get_arrays(0)
		mesh.set_meta("fragment_vertices", arrays[Mesh.ARRAY_VERTEX])
		mesh.set_meta("fragment_indices", arrays[Mesh.ARRAY_INDEX])
		mesh.set_meta("fragment_colors", arrays[Mesh.ARRAY_COLOR])
		meshes[path] = mesh
		imported.free()
	return meshes[path]

static func model(id: String, folder: String = "fleet") -> Node3D:
	var root := Node3D.new()
	var hull := MeshInstance3D.new()
	hull.name = id
	hull.mesh = mesh_for(id, folder)
	# Reserve the limited GLES instance buffer for meshes that actually need
	# independent state (cloaking, breathing, damage, landing and navigation).
	var shell := id in ["bio_titan", "bio_titan_sealed", "titan_leg", "leviathan", "leviathan_sealed",
			"boss_organ_body", "boss_spore", "mount_xylo", "spitter", "insect"]
	if id == "hive_flight_leg":
		hull.material_override = limb
	elif id.begins_with("egg_") or id.begins_with("clutch_") or id == "hive_mother_far":
		hull.material_override = egg_shell
	elif folder == "ground" and not shell and id not in ["astra_terminal", "brood_egg"]:
		hull.material_override = scenery
	else:
		hull.material_override = hull_material
		if folder == "ground":
			hull.set_instance_shader_parameter(&"weathered", true)
		if id == "astra_terminal":
			hull.set_instance_shader_parameter(&"terminal", true)
		if shell:
			hull.set_instance_shader_parameter(&"chitin", true)
	hull.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(hull)
	return root

static func set_pristine(model_root: Node, clean: bool = true) -> void:
	if model_root == null:
		return
	var surfaces: Array[Node] = model_root.find_children("*", "MeshInstance3D", true, false)
	if model_root is MeshInstance3D:
		surfaces.append(model_root)
	var xform := Vector4(0.0, 0.0, 0.0, -1.0 if clean else 1.0)
	for node in surfaces:
		var mi := node as MeshInstance3D
		if mi != null and mi.material_override == hull_material:
			mi.set_instance_shader_parameter(&"hull_detail_transform", xform)
			if clean:
				mi.set_instance_shader_parameter(&"weathered", false)

# Weapons keep their aiming envelopes. Pilot contact follows the rendered hull,
# including its local scale, articulation, and orientation on a ground pass.
static func add_pilot_hull(model_root: Node3D) -> void:
	var surfaces := model_root.find_children("*", "MeshInstance3D", true, false)
	if model_root is MeshInstance3D:
		surfaces.append(model_root)
	for surface: MeshInstance3D in surfaces:
		if surface.mesh == null or surface.material_override == VectorArt.line_material:
			continue
		var mesh := surface.mesh
		if not mesh.has_meta("pilot_hull"):
			var shape := mesh.create_trimesh_shape()
			if shape == null:
				continue
			shape.backface_collision = true
			mesh.set_meta("pilot_hull", shape)
		var body := StaticBody3D.new()
		body.collision_layer = PILOT_LAYER if surface.is_visible_in_tree() else 0
		body.collision_mask = 0
		var collider := CollisionShape3D.new()
		collider.shape = mesh.get_meta("pilot_hull")
		body.add_child(collider)
		surface.add_child(body)
		surface.visibility_changed.connect(func(): body.collision_layer = PILOT_LAYER if surface.is_visible_in_tree() else 0)
