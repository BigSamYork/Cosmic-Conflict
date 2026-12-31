extends TextureRect
## The same four skinned characters serve the dialogue counter and the floor.
## This camera is fixed at a guest's eye line. The counter sits between
## sleeves and hands, so the mug, ore and slate can be lifted clear of it.
signal chosen(index: int, inspect_prop: bool)
const Actor := preload("res://scripts/cantina_patron.gd")
const House := preload("res://scripts/cantina_house.gd")
const COUNTER := preload("res://assets/frontier/last_orbit.png")
const DIMENSIONS := Vector2(2022, 778)
const TABLE := 620.
const EDGES := [0, 488, 976, 1536, 2022]
const PROPS := ["Tankard", "Case", "Geode", "Slate"]
const HIT_RADII := [Vector2(68, 100), Vector2(132, 56), Vector2(66, 75), Vector2(109, 118)]
var stage: SubViewport
var camera: Camera3D
var actors: Array[Actor] = []
var current := -1
var hovered := -1
var pointing := -1
var opened := false
var speaking := 0.
var low := false
var _flight_cut := Actor.FlightKit.enabled()
var sightline := 0.
var house: House
var seat_offsets := PackedFloat32Array([0., 0., 0., 0.])

func setup(pub: bool, reduced: bool, sector := "", seating_draw := 0, station_key := 0) -> void:
	house = House.new(sector, seating_draw, station_key)
	opened = pub
	low = reduced
	name = "LastOrbit"
	expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	size_flags_vertical = Control.SIZE_EXPAND_FILL
	custom_minimum_size.y = 355
	if not opened:
		texture = house.room
		modulate = Color("#8791a4")
		mouse_filter = MOUSE_FILTER_IGNORE
		set_process(false)
		return
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	mouse_exited.connect(_leave_counter)
	stage = SubViewport.new()
	stage.own_world_3d = true
	stage.gui_disable_input = true
	stage.size = Vector2i(1011, 389) if low else Vector2i(2022, 778)
	stage.msaa_3d = Viewport.MSAA_DISABLED if low else Viewport.MSAA_2X
	add_child(stage)
	# Never show a previous cast while shaders compile.
	if DisplayServer.get_name() == "headless":
		texture = stage.get_texture()
	else:
		texture = COUNTER if sector.is_empty() else house.room
		stage.render_target_update_mode = SubViewport.UPDATE_ONCE
		RenderingServer.frame_post_draw.connect(_show_cast, CONNECT_ONE_SHOT)
	camera = Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = DIMENSIONS.y / Actor.PX
	camera.position = Vector3(0, .83 + (TABLE - DIMENSIONS.y * .5) / Actor.PX, -3.)
	camera.rotation.y = PI
	stage.add_child(camera)
	camera.make_current()
	# Only the seating changes. Animation, voices and contracts stay indexed by role.
	var left := 0.
	for role: int in house.seating:
		seat_offsets[role] = left - EDGES[role]
		left += EDGES[role + 1] - EDGES[role]
	_environment()
	for i in 4:
		var patron := Actor.new()
		stage.add_child(patron)
		patron.reduce = low
		patron.setup(i, house)
		patron.position.x = (DIMENSIONS.x * .5 - Actor.CENTRES[i] - seat_offsets[i]) / Actor.PX
		actors.append(patron)

func _show_cast() -> void:
	stage.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	texture = stage.get_texture()

func _environment() -> void:
	if house.story.is_empty():
		var env := Environment.new()
		env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_color = Color("#cbd9f2")
		env.ambient_light_energy = .41
		camera.environment = env
		for key: bool in [true, false]:
			var light := DirectionalLight3D.new()
			light.light_color = Color("#ffdaa9") if key else Color("#85dfff")
			light.light_energy = 1.65 if key else 1.46
			light.shadow_enabled = key and not low
			light.directional_shadow_max_distance = 6.
			light.shadow_normal_bias = .34
			light.shadow_opacity = .72
			stage.add_child(light)
			light.look_at_from_position(Vector3(1.1, 1.35, -1.7) if key else Vector3(-1.4, .8, 1.), Vector3.ZERO)
	_scenery(0., 1.)
	_scenery(TABLE, -.395)
	# Place the tumblers on the near lip. Project the original brass finish
	# onto their curved walls, preserving the warm reflections of the shelf.
	const GLASSES := [[43, 590, 80], [573, 558, 69], [1499, 564, 72], [1717, 553, 71]]
	for role in GLASSES.size():
		var glass: Array = GLASSES[role]
		var cup := MeshInstance3D.new()
		var cylinder := CylinderMesh.new()
		var h: float = 636. - glass[1]
		var w: float = glass[2]
		cylinder.height = h / Actor.PX
		cylinder.top_radius = .50 * w / Actor.PX
		cylinder.bottom_radius = .46 * w / Actor.PX
		var brass := ShaderMaterial.new()
		brass.shader = preload("res://shaders/bar_brass.gdshader")
		brass.set_shader_parameter("paint", house.counter)
		brass.set_shader_parameter("centre", Vector2(glass[0], 636. - h * .5))
		cup.mesh = cylinder
		cup.material_override = brass
		cup.position = Vector3((DIMENSIONS.x * .5 - glass[0] - seat_offsets[role]) / Actor.PX, .83 + (h * .5 - 16.) / Actor.PX, -.57)
		stage.add_child(cup)

func _scenery(top: float, z: float) -> void:
	var wall := MeshInstance3D.new()
	var quad := QuadMesh.new()
	var height := DIMENSIONS.y - top
	quad.size = Vector2(DIMENSIONS.x * 1.6, height) / Actor.PX
	var surface := ShaderMaterial.new()
	surface.shader = preload("res://shaders/cantina_backdrop.gdshader")
	surface.set_shader_parameter("paint", house.room)
	surface.set_shader_parameter("still", low)
	if _flight_cut:
		surface.set_shader_parameter("flight_cut", true)
	surface.set_shader_parameter("sector", SectorCatalog.AVAILABLE.find(house.story))
	surface.set_shader_parameter("top", top / DIMENSIONS.y)
	quad.material = surface
	wall.mesh = quad
	wall.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	wall.rotation.y = PI
	wall.position = Vector3(0., camera.position.y - top * .5 / Actor.PX, z)
	stage.add_child(wall)

func converse(index: int, gesture := "greet", duration := 3.8, line := "", articulation := PackedByteArray(), shape := PackedByteArray()) -> void:
	if not opened or index < 0 or index >= actors.size():
		return
	if current >= 0 and current != index:
		actors[current].listen()
	current = index
	speaking = duration
	actors[index].react(gesture, duration, line, articulation, shape)

func _process(delta: float) -> void:
	if not is_visible_in_tree() or not opened:
		return
	speaking = maxf(0., speaking - delta)
	if not low:
		# Lean a few centimetres to follow the conversation. The nearer
		# tumblers and props move against the shelf and distant window.
		var subject := hovered if hovered >= 0 else current
		var lean := (1.5 - house.seating.find(subject)) * .033 if subject >= 0 else 0.
		sightline = lerpf(sightline, lean, 1. - exp(-delta * 4.2))
		camera.position.x = sightline
		camera.look_at(Vector3(0, camera.position.y, 0))
	for i in actors.size():
		var patron := actors[i]
		var key := i == current
		patron.engage(1. if key else .65 if hovered == i else .0)
		patron.pointed_at = pointing == i
		var seat := house.seating.find(i)
		var listen := signi(house.seating.find(current) - seat) * .55 if speaking > 0. and not key else 0.
		patron.face_toward(listen if hovered < 0 else clampf((house.seating.find(hovered) - seat) * .57, -1., 1.))

func _leave_counter() -> void:
	hovered = -1
	pointing = -1

func _counter_point(at: Vector2) -> Vector2:
	var scale_factor := minf(size.x / DIMENSIONS.x, size.y / DIMENSIONS.y)
	if scale_factor <= .0:
		return -Vector2.ONE
	return (at - size * .5) / scale_factor + DIMENSIONS * .5

func _pick(at: Vector2) -> int:
	var pt := _counter_point(at)
	if pt.x < 0 or pt.x > DIMENSIONS.x or pt.y < 96 or pt.y > 646:
		return -1
	for role: int in house.seating:
		if pt.x < EDGES[role + 1] + seat_offsets[role]:
			return role
	return house.seating.back()

func _prop_center(index: int) -> Vector2:
	# Follow the bone, including a raised cup or a tilted tablet.
	if actors[index].android != null:
		return camera.unproject_position(actors[index].android.token.global_position) * DIMENSIONS / Vector2(stage.size)
	return _joint_point(index, PROPS[index])

func _joint_point(index: int, bone: String, offset := Vector3.ZERO) -> Vector2:
	var actor := actors[index]
	var joint: int = actor.joints[bone]
	var point := actor.rig.to_global(actor.rig.get_bone_global_pose(joint) * offset)
	return camera.unproject_position(point) * DIMENSIONS / Vector2(stage.size)

func _on_prop(at: Vector2, index: int) -> bool:
	if index < 0:
		return false
	var point := _counter_point(at)
	if actors[index].android != null:
		return point.distance_to(_prop_center(index)) <= 48.
	if actors[index].item != null:
		if index == 1:
			var chip := preload("res://scripts/cantina_props.gd").CHIP / Actor.PX
			if point.distance_to(_joint_point(index, "Hand.L", chip)) < 38.:
				return true
		elif index == 2:
			var grip := _joint_point(index, "Probe")
			if point.distance_to(grip) < 34.:
				return true
		elif index == 0 and point.distance_to(_joint_point(index, "Tankard", Vector3.UP * 93. / Actor.PX)) < 35.:
			return true
	return ((point - _prop_center(index)) / HIT_RADII[index]).length_squared() <= 1.

func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		hovered = _pick(event.position)
		pointing = hovered if _on_prop(event.position, hovered) else -1
		mouse_default_cursor_shape = Control.CURSOR_HELP if pointing >= 0 else Control.CURSOR_POINTING_HAND if hovered >= 0 else Control.CURSOR_ARROW
	elif (event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed) or (event is InputEventScreenTouch and event.pressed):
		var selected := _pick(event.position)
		if selected >= 0:
			accept_event()
			chosen.emit(selected, _on_prop(event.position, selected))
