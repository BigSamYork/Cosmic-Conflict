class_name FleetArt
extends RefCounted

const HULL_SHADER: Shader = preload("res://shaders/fleet_hull.gdshader")
const HULL_GRIME: Texture2D = preload("res://assets/textures/hull_grime.png")
const HULL_SCARS: Texture2D = preload("res://assets/textures/hull_blaster_scars.png")
const HULL_HIGH_DETAIL: Texture2D = preload("res://assets/textures/hull_high_detail.png")
const HULL_REPAIR_MASK: Texture2D = preload("res://assets/textures/hull_repair_weld_mask.png")
const PILOT_LAYER := 16
static var hull_material := ShaderMaterial.new()
static var scenery := ShaderMaterial.new()
static var limb := ShaderMaterial.new()
static var cuticle := ShaderMaterial.new()
static var egg_shell := ShaderMaterial.new()
static var distant_shell := ShaderMaterial.new()
static var meshes: Dictionary[String, Mesh] = {}

static func _static_init() -> void:
	hull_material.shader = HULL_SHADER
	scenery.shader = preload("res://shaders/scenery_hull.gdshader")
	limb.shader = scenery.shader
	limb.set_shader_parameter("chitin", true)
	limb.set_shader_parameter("weathered", false)
	# Small joints and trailing pores take the fine shell pigment, with
	# fixed vertices at their pivots and at the particle emission plane.
	for shell in [cuticle, egg_shell, distant_shell]:
		shell.shader = scenery.shader
		shell.set_shader_parameter("living_shell", true)
		shell.set_shader_parameter("weathered", false)
	cuticle.set_shader_parameter("pulse_strength", 0.0)
	distant_shell.set_shader_parameter("hive_background", true)
	for surface in [hull_material, scenery, limb, cuticle, egg_shell, distant_shell]:
		surface.set_shader_parameter("hull_grime_tex", HULL_GRIME)
		surface.set_shader_parameter("hull_scars_tex", HULL_SCARS)
		surface.set_shader_parameter("hull_detail_tex", HULL_HIGH_DETAIL)
		surface.set_shader_parameter("hull_repair_mask_tex", HULL_REPAIR_MASK)

static func set_pulse_strength(strength: float) -> void:
	for surface in [hull_material, scenery, limb, egg_shell, distant_shell]:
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

# Shaded assemblies use UV.y = 0.5 + link / 8 for detachable parts.
# Group by that tag, never by triangle order (the importer reorders faces).
static func rigid_links(mesh: Mesh, count: int) -> Array[ArrayMesh]:
	if mesh.has_meta(&"rigid_links"):
		return mesh.get_meta(&"rigid_links")
	var source := mesh.surface_get_arrays(0)
	var uv: PackedVector2Array = source[Mesh.ARRAY_TEX_UV]
	var positions: PackedVector3Array = source[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = source[Mesh.ARRAY_NORMAL]
	var colors: PackedColorArray = source[Mesh.ARRAY_COLOR]
	var indices: PackedInt32Array = source[Mesh.ARRAY_INDEX]
	var links: Array[ArrayMesh] = []
	var remap := PackedInt32Array()
	remap.resize(positions.size())
	for link in count:
		var points := PackedVector3Array()
		var directions := PackedVector3Array()
		var tint := PackedColorArray()
		var finish := PackedVector2Array()
		var faces := PackedInt32Array()
		remap.fill(-1)
		for i in uv.size():
			if roundi((uv[i].y - 0.5) * 8.0) == link:
				remap[i] = points.size()
				points.append(positions[i])
				directions.append(normals[i])
				tint.append(colors[i])
				finish.append(uv[i])
		for index in indices:
			if remap[index] >= 0:
				faces.append(remap[index])
		assert(not faces.is_empty() and faces.size() % 3 == 0)
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = points
		arrays[Mesh.ARRAY_NORMAL] = directions
		arrays[Mesh.ARRAY_COLOR] = tint
		arrays[Mesh.ARRAY_TEX_UV] = finish
		arrays[Mesh.ARRAY_INDEX] = faces
		var part := ArrayMesh.new()
		part.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		part.set_meta(&"fragment_vertices", points)
		part.set_meta(&"fragment_indices", faces)
		part.set_meta(&"fragment_colors", tint)
		links.append(part)
	mesh.set_meta(&"rigid_links", links)
	return links

# The base of each short exhaust cell is a triangle fan. flight_geometry.py
# tags its centre and rim with two exact binary fractions of the flow length.
# Reading it once from the imported mesh keeps the cinematic plumes in place
# even when the model's dimensions change, without extra nodes or draw calls.
static func _engine_mesh(id: String) -> Mesh:
	var mesh := mesh_for(id)
	if mesh.has_meta("engine_ports"):
		return mesh
	var vertices: PackedVector3Array = mesh.get_meta("fragment_vertices")
	var uv: PackedVector2Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_TEX_UV]
	var ports := PackedVector3Array()
	var rims := PackedVector3Array()
	for i in uv.size():
		if absf(uv[i].x - 0.73) > 0.002:
			continue
		if absf(uv[i].y - 0.03125) < 0.002 and not ports.has(vertices[i]):
			ports.append(vertices[i])
		elif absf(uv[i].y - 0.0625) < 0.002:
			rims.append(vertices[i])
	var radii := PackedFloat32Array()
	for port in ports:
		var radius := INF
		for rim in rims:
			radius = minf(radius, port.distance_to(rim))
		radii.append(radius if is_finite(radius) else 0.0)
	mesh.set_meta("engine_ports", ports)
	mesh.set_meta("engine_radii", radii)
	return mesh

static func engine_ports(id: String) -> PackedVector3Array:
	return _engine_mesh(id).get_meta("engine_ports")

static func engine_radii(id: String) -> PackedFloat32Array:
	return _engine_mesh(id).get_meta("engine_radii")

# Shoulder seats measured on each host, in model metres. Each entry gives
# half the separation, deck height, aft offset and plate length. Both halves
# of heavy_armor are one mesh, centred at x = ±1.6 with a length of 2.4.
const ARMOR_SEATS := {
	&"range": Vector4(1.152, 0.399, -0.232, 1.334),
	&"engine_scout": Vector4(2.572, 0.592, -0.415, 1.731),
	&"strike": Vector4(2.309, 0.643, -0.047, 2.426),
	&"delta": Vector4(2.409, 0.329, 1.176, 2.226),
	&"cryo": Vector4(1.823, 0.387, -0.227, 2.296),
	&"vespera": Vector4(2.018, 0.545, 1.351, 1.719),
	&"tide_heavy": Vector4(2.792, 0.746, -0.634, 3.216),
	&"scarab_heavy": Vector4(2.47, 0.759, -0.585, 2.376),
	&"web_drone": Vector4(2.11, 0.704, 0.117, 1.879),
	&"escort": Vector4(3.099, 0.437, 0.429, 4.929),
}

static func heavy_armor(host: Node3D) -> Node3D:
	var seat: Vector4 = ARMOR_SEATS[host.get_child(0).name]
	var plate := model("heavy_armor")
	plate.position = Vector3(0.0, seat.y, seat.z)
	plate.scale = Vector3(seat.x / 1.6, seat.x / 1.6, seat.w / 2.4)
	return plate

static func model(id: String, folder: String = "fleet") -> Node3D:
	var root := Node3D.new()
	var hull := MeshInstance3D.new()
	hull.name = id
	hull.mesh = mesh_for(id, folder)
	# Reserve the limited GLES instance buffer for meshes that actually need
	# independent state (cloaking, breathing, damage, landing and navigation).
	var shell := id in ["bio_titan", "bio_titan_sealed", "titan_leg", "leviathan", "leviathan_sealed",
			"boss_organ_body", "boss_spore", "boss_membrane", "boss_heart"]
	if id in ["mount_xylo", "spitter", "insect"]:
		hull.material_override = limb
	elif id in ["hive_flight_leg", "living_spore_round"]:
		hull.material_override = cuticle
	elif id.begins_with("egg_") or id.begins_with("clutch_") or id in [
			"hive_mother", "hive_mother_far"]:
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
