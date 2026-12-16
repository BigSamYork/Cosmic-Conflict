extends TextureRect
## One render per loadout change. The viewport has its own lighting rig
## and renders at twice the display resolution for fine edges on the fins.

const FRAME := Vector2i(800, 344)
const EYE := Vector3(7.8, 5.7, -10.0)
const MARGIN := 1.14

func _init() -> void:
	name = "MarketPreview"
	custom_minimum_size = Vector2(400, 172)
	expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var backdrop := ShaderMaterial.new()
	backdrop.shader = preload("res://shaders/market_studio.gdshader")
	material = backdrop

func exhibit(id: String, level: int, frames: Dictionary[String, Rect2], damage_fraction: float = 0.0) -> void:
	var studio := SubViewport.new()
	studio.name = "Studio"
	studio.own_world_3d = true
	studio.transparent_bg = true
	studio.size = FRAME
	studio.msaa_3d = Viewport.MSAA_2X
	studio.render_target_update_mode = SubViewport.UPDATE_ONCE
	add_child(studio)
	texture = studio.get_texture()
	_light(studio, Vector3(-42, 18, 0), Color("#d3e9ff"), 0.87)
	_light(studio, Vector3(-17, -135, 0), Color("#ffe1bc"), 1.22)
	_light(studio, Vector3(31, 24, 0), Color("#9dbcd3"), 0.26)
	var hull := FrontierArt.player_ship(id, level)
	studio.add_child(hull)
	FleetArt.set_pristine(hull)
	var view := Camera3D.new()
	view.projection = Camera3D.PROJECTION_ORTHOGONAL
	view.basis = Basis.looking_at(-EYE.normalized())
	studio.add_child(view)
	var key := "%s-%d" % [id, level]
	var dmg_mat: ShaderMaterial = null
	if damage_fraction > 0.005:
		dmg_mat = StationHangar.berth_finish(true)
		dmg_mat.set_shader_parameter("hull_damage_level", clampf(damage_fraction, 0.0, 1.0))
	for part: MeshInstance3D in hull.find_children("*", "MeshInstance3D", true, false):
		if dmg_mat != null and part.material_override == FleetArt.hull_material:
			part.material_override = dmg_mat
		else:
			part.set_instance_shader_parameter(&"parked", true)
	if not frames.has(key):
		frames[key] = _project_hull(hull, view.basis.inverse())
	var frame := frames[key]
	var centre := frame.get_center()
	view.size = maxf(frame.size.y, frame.size.x * float(FRAME.y) / FRAME.x) * MARGIN
	view.position = EYE + view.basis * Vector3(centre.x, centre.y - 0.018 * view.size, 0)

static func _light(studio: SubViewport, rotation: Vector3, tint: Color, energy: float) -> void:
	var lamp := DirectionalLight3D.new()
	lamp.light_color = tint
	lamp.light_energy = energy
	lamp.rotation_degrees = rotation
	studio.add_child(lamp)

static func _project_hull(hull: Node3D, world_to_view: Basis) -> Rect2:
	# Use the silhouette of every attached mesh. Projecting the eight
	# corners of the fuselage box alone misses the outboard equipment
	# and adds large empty margins to the swept wings.
	var low := Vector2(INF, INF)
	var high := -low
	for part: MeshInstance3D in hull.find_children("*", "MeshInstance3D", true, false):
		var to_view := Transform3D(world_to_view, Vector3.ZERO) * part.global_transform
		var points: PackedVector3Array = part.mesh.get_meta("fragment_vertices")
		for vertex in points:
			var p := to_view * vertex
			var point := Vector2(p.x, p.y)
			low = low.min(point)
			high = high.max(point)
	return Rect2(low, high - low)
