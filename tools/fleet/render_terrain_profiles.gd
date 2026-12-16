extends SceneTree

# Capture eight bearings of each actual imported silhouette. Viewing the
# other half of an opaque silhouette is equivalent to mirroring the image.
# Run with Godot --path current_dev --script <absolute path to this file>.
const CELL := 64
const ANGLES := 8
const FILE := "res://assets/ground/terrain_profiles.png"

func _initialize() -> void:
	call_deferred("render")

func render() -> void:
	root.unfocusable = true
	root.mouse_passthrough = true
	var viewport := SubViewport.new()
	viewport.size = Vector2i.ONE * (CELL * 4)
	viewport.own_world_3d = true
	viewport.transparent_bg = true
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(viewport)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 2.0
	viewport.add_child(camera)

	var matte := StandardMaterial3D.new()
	matte.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	matte.cull_mode = BaseMaterial3D.CULL_DISABLED
	var caster := MeshInstance3D.new()
	caster.material_override = matte
	viewport.add_child(caster)

	var models := GroundArt.TerrainContact.shadow_casters()
	var sheet := Image.create_empty(CELL * ANGLES, CELL * models.size(), false, Image.FORMAT_L8)
	for row in models.size():
		caster.mesh = FleetArt.mesh_for(models[row], "ground")
		var span := GroundArt.TerrainContact.profile_bounds(caster.mesh)
		caster.scale = Vector3(1.0 / span.x, 2.0 / span.y, 1.0 / span.x)
		caster.position = Vector3.DOWN
		for index in ANGLES:
			var angle := PI * index / ANGLES
			camera.position = Vector3(cos(angle), 0, sin(angle)) * 4.0
			camera.look_at(Vector3.ZERO)
			await process_frame
			await RenderingServer.frame_post_draw
			await RenderingServer.frame_post_draw
			var capture := viewport.get_texture().get_image()
			capture.convert(Image.FORMAT_L8)
			capture.resize(CELL, CELL, Image.INTERPOLATE_LANCZOS)
			sheet.blit_rect(capture, Rect2i(0, 0, CELL, CELL), Vector2i(index, row) * CELL)
		print(models[row])
	var result := sheet.save_png(FILE)
	if result != OK:
		push_error(error_string(result))
	quit(result)
