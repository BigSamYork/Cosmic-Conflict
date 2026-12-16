extends SceneTree

# Run build_catalogue.py in Blender before invoking this script through
# Godot --path current_dev --script <absolute path to render_catalogue.gd>.
# Each planet and ship uses the game's own mesh, finish and weather data.
# All subjects are baked once. The station only needs two small textures.
const TILE := 256
const SECTORS := SectorCatalog.AVAILABLE
const SHIPS := ["rook", "hawk", "titan", "bastion"]
const EQUIPMENT := ["primary", "secondary", "swarm", "emp", "shield", "armor",
	"cooling", "countermeasures", "tractor", "headlight", "ammo", "flare_reload"]

# Local tilt and observation longitude. Sun direction is specified in view
# space so the planet is still lit from upper left after choosing a coast.
const VIEWS := {
	"ignis": [Vector3(-5, 164, 18), Vector3(-0.55, 0.54, 0.48), 394.0],
	"cryo": [Vector3(8, 12, 31), Vector3(-0.76, 0.61, 0.22), 601.0],
	"vespera": [Vector3(3, 115, -11), Vector3(-0.68, 0.51, -0.49), 462.0],
	"xylo": [Vector3(14, 123, -9), Vector3(-0.58, 0.62, 0.59), 190.0],
	"thalassa": [Vector3(0, 302, 24), Vector3(-0.65, 0.49, 0.45), 297.0],
	"kharon": [Vector3(-5, 355, 2), Vector3(-0.69, 0.51, 0.47), 639.0]
}

var view := SubViewport.new()
var camera := Camera3D.new()
var weather := Shader.new()
var source := ProjectSettings.globalize_path("res://../.tools/fleet/catalogue")
var output := "res://assets/catalogue"

func _initialize() -> void:
	call_deferred("render")

func camera_rig() -> void:
	var folder := (get_script() as Script).resource_path.get_base_dir()
	weather.code = FileAccess.get_file_as_string(folder.path_join("catalogue_weather.gdshader"))
	view.size = Vector2i.ONE * TILE * 2
	view.own_world_3d = true
	view.transparent_bg = true
	view.msaa_3d = Viewport.MSAA_4X
	view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	root.add_child(view)
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.position.z = 24.0
	view.add_child(camera)
	VectorArt.set_graphics_quality(2)
	# A portrait uses steady running lights at every bake time.
	FleetArt.set_pulse_strength(0.0)
	RenderingServer.global_shader_parameter_set("sector_ambient", Vector3.ONE)
	RenderingServer.global_shader_parameter_set("sector_key", Vector3(-0.68, 0.45, 0.77).normalized())

func planet(id: String, angles: Vector3, key: Vector3, age: float) -> Node3D:
	var model := LaunchApproach._planet_model(id)
	model.rotation_degrees = angles
	camera.size = 2.21
	var surface: MeshInstance3D = model.get_child(0)
	var skin: ShaderMaterial = surface.material_override.duplicate()
	skin.set_shader_parameter("solar_direction", model.basis.inverse() * key.normalized())
	skin.set_shader_parameter("surface_time", age)
	var survey := ShaderMaterial.new()
	survey.shader = weather
	survey.set_shader_parameter("sun", key.normalized())
	survey.set_shader_parameter("weather_map", skin.get_shader_parameter("weather_map"))
	survey.set_shader_parameter("terrain_style", skin.get_shader_parameter("terrain_style"))
	skin.next_pass = survey
	surface.material_override = skin
	return model

func ship(id: String) -> Node3D:
	RenderingServer.global_shader_parameter_set("sector_ambient",
		Vector3.ONE * (1.24 if id == "rook" else 1.66))
	var model := FrontierArt.player_ship(id)
	model.rotation_degrees = Vector3(107, 11, -11)
	FleetArt.set_pristine(model)
	var lo := Vector2(INF, INF)
	var hi := -lo
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		part.set_instance_shader_parameter("parked", true)
		var pose := part.transform
		var parent := part.get_parent()
		while parent != model:
			pose = parent.transform * pose
			parent = parent.get_parent()
		var points: PackedVector3Array = part.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		for p in points:
			var v := model.basis * (pose * p)
			lo = lo.min(Vector2(v.x, v.y))
			hi = hi.max(Vector2(v.x, v.y))
	var center := (hi + lo) * 0.5
	model.position = Vector3(-center.x, -center.y, 0.0)
	camera.size = maxf(hi.x - lo.x, hi.y - lo.y) * 1.081
	return model

func photograph(subject: Node3D) -> Image:
	view.add_child(subject)
	view.render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	var image := view.get_texture().get_image()
	subject.free()
	return image

func store_tile(atlas: Image, image: Image, index: int, columns: int) -> bool:
	if image == null or image.is_empty():
		return false
	image.convert(Image.FORMAT_RGBA8)
	image.fix_alpha_edges()
	image.resize(TILE, TILE, Image.INTERPOLATE_BILINEAR)
	var used := image.get_used_rect()
	if not used.has_area() or not Rect2i(4, 4, TILE - 8, TILE - 8).encloses(used):
		push_error("Empty or clipped tile %d at %s" % [index, used])
		return false
	var target := Vector2i(index % columns, floori(float(index) / columns)) * TILE
	atlas.blit_rect(image, Rect2i(0, 0, TILE, TILE), target)
	return true

func render() -> void:
	var args := OS.get_cmdline_user_args()
	for i in args.size() - 1:
		match args[i]:
			"--source": source = args[i + 1]
			"--output": output = args[i + 1]
	camera_rig()
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(output))
	var sectors := Image.create(TILE * 3, TILE * 2, false, Image.FORMAT_RGBA8)
	for i in SECTORS.size():
		var id: String = SECTORS[i]
		var v: Array = VIEWS[id]
		var world := planet(id, v[0], v[1], v[2])
		var image := await photograph(world)
		if not store_tile(sectors, image, i, 3):
			quit(1)
			return
	var market := Image.create(TILE * 4, TILE * 4, false, Image.FORMAT_RGBA8)
	for i in SHIPS.size():
		var image := await photograph(ship(SHIPS[i]))
		if not store_tile(market, image, i, 4):
			quit(1)
			return
	for i in EQUIPMENT.size():
		var path := source.path_join(EQUIPMENT[i] + ".png")
		var image := Image.load_from_file(path)
		if not store_tile(market, image, i + SHIPS.size(), 4):
			push_error("Could not compose " + path)
			quit(1)
			return
	if sectors.save_png(output.path_join("sectors.png")) != OK or market.save_png(output.path_join("market.png")) != OK:
		push_error("Could not save the catalogue to " + output)
		quit(1)
		return
	print("CATALOGUE_RENDERED 6 destinations, 4 ships and 12 equipment portraits")
	quit()
