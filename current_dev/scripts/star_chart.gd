extends Control
## Orthographic 3D nav table. One MultiMesh holds the contact lights.
## Picking and text use the same camera as the geometry, including on touch.

signal selected(id: int)
const Atlas := preload("res://scripts/star_atlas.gd")
const Console := preload("res://scripts/flight_console_theme.gd")
const SKY := preload("res://shaders/chart_sky.gdshader")
const BEACON := preload("res://shaders/chart_beacon.gdshader")
const PLANET := preload("res://shaders/chart_planet.gdshader")
const WATER := ["#551e14", "#426987", "#542513", "#064277", "#174664", "#30284c", "#834037", "#423e40"]
const LAND := ["#ff7a2d", "#ccf6ff", "#f3ac64", "#60e3d0", "#a8bd62", "#b58bdc", "#f8cd93", "#cdc4b6"]
const CYAN := Color("#87e4f5")
const GOLD := Color("#ffc277")
const MISSION := Color("#b4ff91")
const ABOVE := Color("#5eeaff")
const BELOW := Color("#ff9dc4")
const WHITE := Color("#e4f3ff")
const FOG := Color("#6e8495")
const DARK := Color("#04111de6")
var campaign: CampaignState
var viewport := SubViewport.new()
var camera := Camera3D.new()
var overlay := Control.new()
var sky := ShaderMaterial.new()
var stars := ShaderMaterial.new()
var locations: Dictionary = {}
var points: Dictionary = {}
var named_points: Array[int] = []
var labels: Dictionary = {}
var known_ids: Dictionary = {}
var in_range := {}
var center := Vector3.ZERO
var yaw := -0.36
var tilt := 0.67
var extent := 14.0
var selected_id := -1
var local := false
var mouse_down := false
var dragging := false
var press := Vector2.ZERO
var focus_id := -1
var touches: Dictionary[int, Vector2] = {}
var touch_ui := OS.has_feature("mobile")
var two_fingers := false
var home := -1
var route := -1
var mission := -1
var mission_hop := -1
var edge_marker := -1
var short_font := Console.typeface(0.36)
var label_rects: Array[Rect2] = []

func setup(state: CampaignState, local_view: bool, selection: int) -> void:
	campaign = state
	local = local_view
	name = "SystemOrrery" if local else "StarChart"
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	focus_mode = Control.FOCUS_ALL
	clip_contents = true
	var v := campaign.voyage
	home = v.orbit if local else v.system_id
	selected_id = selection
	route = v.recommend() if not local else -1
	mission = v.mission_orbit() if local else v.mission_system()
	if not local and mission >= 0:
		# A separately plotted course must not move the contract marker.
		mission_hop = route if v.route_goal() == mission else v.mission_hop()
	for id: int in v.visited + v.hints:
		known_ids[id] = true
	sky.shader = SKY
	var background := ColorRect.new()
	background.material = sky
	_full(background)
	viewport.own_world_3d = true
	viewport.transparent_bg = true
	viewport.gui_disable_input = true
	viewport.msaa_3d = Viewport.MSAA_2X
	add_child(viewport)
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.far = 1000
	viewport.add_child(camera)
	camera.make_current()
	var plate := TextureRect.new()
	plate.texture = viewport.get_texture()
	plate.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_full(plate)
	_full(overlay)
	overlay.draw.connect(_draw_labels)
	stars.shader = BEACON
	if local:
		_orrery()
	else:
		center = Atlas.position_of(home)
		extent = v.jump_range() * 2.55
		_catalog()
		if v.chart_view.get("port") == home * 10 + v.orbit:
			center = v.chart_view.center
			yaw = v.chart_view.yaw
			tilt = v.chart_view.tilt
			extent = v.chart_view.extent
		else:
			_expose_route()
	resized.connect(_refresh)
	mouse_exited.connect(func() -> void:
		focus_id = -1
		overlay.queue_redraw())
	_refresh()

func _full(control: Control) -> void:
	add_child(control)
	control.mouse_filter = Control.MOUSE_FILTER_IGNORE
	control.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

func _markers(centers: Array[Vector3], colors: Array[Color]) -> void:
	var lights := MultiMeshInstance3D.new()
	var data := MultiMesh.new()
	var quad := QuadMesh.new()
	quad.material = stars
	data.mesh = quad
	data.transform_format = MultiMesh.TRANSFORM_3D
	data.use_colors = true
	data.instance_count = centers.size()
	for i in centers.size():
		data.set_instance_transform(i, Transform3D(Basis.IDENTITY, centers[i]))
		data.set_instance_color(i, colors[i])
	lights.multimesh = data
	lights.extra_cull_margin = 10
	viewport.add_child(lights)

func _catalog() -> void:
	var centers: Array[Vector3] = []
	var colors: Array[Color] = []
	var reach := campaign.voyage.jump_range()
	for id in Atlas.COUNT:
		var at := Atlas.position_of(id)
		var near := center.distance_to(at) <= reach
		var mapped := known_ids.has(id)
		# Unresolved stars are only transponder echoes in the fog of war.
		var tint: Color = Atlas.SPECTRUM[Atlas.star_type(id)] if mapped else Color("#95b8d2")
		tint.a = 1.0 if mapped else 0.58 if near else 0.16
		centers.append(at)
		colors.append(tint)
		if mapped and Atlas.binary(id):
			centers.append(at + Vector3(.31, .08, 0))
			colors.append(Color("#9acfff"))
		locations[id] = at
	var r := reach
	_markers(centers, colors)
	_ring(center, r, Color("#417c94"), 0.65)
	_ring(center, r * .5, Color("#31566c"), 0.42)
	_ring(center, r, Color("#31566c"), .27, true)
	# Droplines resolve positions above or below the current galactic plane.
	var up := PackedVector3Array()
	var down := PackedVector3Array()
	for id in Atlas.nearby(home, reach):
		in_range[id] = true
		var at: Vector3 = locations[id]
		var lines := up if at.y > center.y else down
		lines.append(at)
		lines.append(Vector3(at.x, center.y, at.z))
	_lines(up, ABOVE, .54)
	_lines(down, BELOW, .54)

func _lines(ends: PackedVector3Array, tint: Color, alpha: float) -> void:
	if ends.is_empty():
		return
	var mesh := ImmediateMesh.new()
	var ink := StandardMaterial3D.new()
	ink.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ink.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ink.albedo_color = Color(tint, alpha)
	mesh.surface_begin(Mesh.PRIMITIVE_LINES, ink)
	for pos in ends:
		mesh.surface_add_vertex(pos)
	mesh.surface_end()
	var obj := MeshInstance3D.new()
	obj.mesh = mesh
	viewport.add_child(obj)

func _ring(origin: Vector3, radius: float, ink: Color, alpha: float, upright := false) -> void:
	var ends := PackedVector3Array()
	var last := origin + Vector3.RIGHT * radius
	for segment in range(1, 161):
		var angle := segment * TAU / 160.0
		var pos := origin + radius * (Vector3.RIGHT * cos(angle) + (Vector3.UP if upright else Vector3.BACK) * sin(angle))
		ends.append(last)
		ends.append(pos)
		last = pos
	_lines(ends, ink, alpha)

func _body(at: Vector3, radius: float, sea: Color, soil: Color, stage: float, kind := -1) -> void:
	var material := ShaderMaterial.new()
	material.shader = PLANET
	material.set_shader_parameter("ocean", sea)
	material.set_shader_parameter("land", soil)
	material.set_shader_parameter("phase", stage)
	material.set_shader_parameter("banding", 1.0 if kind == 6 else 0.0)
	material.set_shader_parameter("clouds", .85 if kind in [1, 3, 4, 5] else .08)
	material.set_shader_parameter("sun", kind == -1)
	var sphere := SphereMesh.new()
	sphere.radius = radius
	sphere.height = 2.0 * radius
	sphere.material = material
	var ball := MeshInstance3D.new()
	ball.mesh = sphere
	ball.position = at
	viewport.add_child(ball)

func _orrery() -> void:
	var id := campaign.voyage.system_id
	var count := Atlas.planet_count(id)
	tilt = 0.66
	extent = 7.6 + count * 1.94
	var shade: Color = Atlas.SPECTRUM[Atlas.star_type(id)]
	var centers: Array[Vector3] = []
	var colors: Array[Color] = []
	var companion := Atlas.binary(id)
	for i in (2 if companion else 1):
		var at := Vector3(1.02 * (1.0 if i else -1.0), 0, 0) if companion else Vector3.ZERO
		var tint := Color("#94c6ff") if i else shade
		_body(at, .71 if i else .97 if companion else 1.24, tint.darkened(.25), Color.WHITE, id * .002)
		centers.append(at)
		colors.append(tint)
	_markers(centers, colors)
	for orbit in count:
		var spec := Atlas.planet(id, orbit)
		var radius := 3.3 + orbit * 1.48
		var angle := orbit * 2.399963 + Atlas.roll(id, 201, 314) / 100.0
		var pos := Vector3(cos(angle), 0, sin(angle)) * radius
		var kind: int = spec.kind
		locations[orbit] = pos
		_ring(Vector3.ZERO, radius, Color("#5c95a9") if orbit == home else Color("#395570"), .78)
		_body(pos, .42 + minf(.46, spec.radius / 40000.0), Color(WATER[kind]), Color(LAND[kind]), spec.seed * .000001, kind)

func zoom(amount: float) -> void:
	extent = clampf(extent * amount, 4.0, 48.0 if local else 245.0)
	_camera_changed()

func _expose_route() -> void:
	# Some jumps point almost straight at the camera. Turn the chart
	# broadside on opening so both ends can be picked independently.
	if mission_hop < 0 or mission_hop == home:
		return
	var direction: Vector3 = locations[home].direction_to(locations[mission_hop])
	var eye := Vector3(sin(yaw) * cos(tilt), sin(tilt), cos(yaw) * cos(tilt))
	if absf(eye.dot(direction)) > 0.85:
		yaw = atan2(-direction.z, direction.x)

func reset_camera() -> void:
	yaw = -.36
	tilt = .67
	center = Vector3.ZERO if local else Atlas.position_of(home)
	extent = 7.6 + locations.size() * 1.94 if local else campaign.voyage.jump_range() * 2.55
	_expose_route()
	_camera_changed()

func select(id: int, fit := false) -> void:
	if not locations.has(id):
		return
	selected_id = id
	if fit and id != home:
		var a: Vector3 = locations[home]
		var b: Vector3 = locations[id]
		center = (a + b) * .5
		extent = clampf(a.distance_to(b) * 1.35, 10, 350)
		_camera_changed()
	else:
		overlay.queue_redraw()

func _camera_changed() -> void:
	# Merely opening or resizing a chart must not mutate the checkpoint.
	if not local:
		campaign.voyage.chart_view = {"port": home * 10 + campaign.voyage.orbit,
			"center": center, "yaw": yaw, "tilt": tilt, "extent": extent}
	_refresh()

func _refresh() -> void:
	if size.x < 20 or size.y < 20:
		return
	viewport.size = Vector2i(size)
	camera.size = extent
	camera.position = center + Vector3(sin(yaw)*cos(tilt), sin(tilt), cos(yaw)*cos(tilt)) * 350.
	camera.look_at(center)
	sky.set_shader_parameter("bearing", Vector2(yaw, tilt))
	# A local beacon is a large pick target. At galactic scale its core
	# must be smaller than the projected distance to the next system.
	var pixels := clampf(size.y * 2.45 / extent, 8.0, 66.0)
	stars.set_shader_parameter("scale_factor", 10.0 if local else extent * pixels / size.y)
	stars.set_shader_parameter("overview", smoothstep(20., 125., extent) if not local else 0.)
	sky.set_shader_parameter("stars", lerpf(1.0, .22, smoothstep(45., 145., extent)) if not local else 1.)
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS if local else SubViewport.UPDATE_ONCE
	points.clear()
	named_points.clear()
	var bounds := Rect2(Vector2.ZERO, size).grow(24)
	for id: int in locations:
		var pt := camera.unproject_position(locations[id])
		if bounds.has_point(pt):
			points[id] = pt
			if local or known_ids.has(id):
				named_points.append(id)
	overlay.queue_redraw()

func _notification(what: int) -> void:
	if what in [NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_APPLICATION_PAUSED]:
		touches.clear()
		mouse_down = false
		two_fingers = false

func _tap(at: Vector2) -> void:
	var id := _hit(at)
	if id >= 0:
		if id == edge_marker:
			reset_camera()
		select(id, id == edge_marker and not local)
		selected.emit(id)

func _touch(event: InputEventScreenTouch) -> void:
	if event.pressed:
		if touches.size() >= 2:
			return
		touch_ui = true
		focus_id = -1
		press = event.position
		two_fingers = not touches.is_empty()
		dragging = two_fingers
		touches[event.index] = event.position
		overlay.queue_redraw()
	elif touches.erase(event.index):
		if not dragging and not event.canceled and event.position.distance_to(press) <= 8.:
			_tap(event.position)
		if touches.is_empty():
			two_fingers = false
	accept_event()

func _screen_offset(at: Vector2) -> Vector3:
	var pixels := at - size * .5
	return (camera.basis.x * pixels.x - camera.basis.y * pixels.y) * extent / size.y

func _drag(event: InputEventScreenDrag) -> void:
	if not touches.has(event.index):
		return
	var old := touches[event.index]
	var at := event.position
	touches[event.index] = at
	if touches.size() == 2:
		# Preserve the sky coordinate under the pinch, including when
		# alternating events move both fingertips in the same direction.
		var ids := touches.keys()
		var other := touches[ids[1] if event.index == ids[0] else ids[0]]
		var before := _screen_offset((other + old) * .5)
		var ratio := maxf(30., other.distance_to(old)) / maxf(30., other.distance_to(at))
		extent = clampf(extent * ratio, 4., 48. if local else 245.)
		center += before - _screen_offset((other + at) * .5)
		_camera_changed()
	elif not two_fingers and (dragging or at.distance_to(press) > 8.):
		dragging = true
		yaw -= (at.x - old.x) * .006
		tilt = clampf(tilt + (at.y - old.y) * .005, -1.46, 1.46)
		_camera_changed()
	accept_event()

func _gui_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		_touch(event)
	elif event is InputEventScreenDrag:
		_drag(event)
	elif event is InputEventMouse and (event.device == InputEvent.DEVICE_ID_EMULATION or not touches.is_empty()):
		# Other dock controls use emulated mouse events. A touch over this
		# view already selected or rotated the stars above.
		accept_event()
	elif event is InputEventMouseButton:
		touch_ui = false
		if event.pressed and event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
			zoom(.82 if event.button_index == MOUSE_BUTTON_WHEEL_UP else 1.22)
		elif event.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT]:
			mouse_down = event.pressed
			if event.pressed:
				grab_focus()
				press = event.position
				dragging = false
			elif not dragging:
				_tap(event.position)
		accept_event()
	elif event is InputEventMouseMotion:
		if mouse_down and (event.position.distance_to(press) > 5 or dragging):
			dragging = true
			if event.button_mask & MOUSE_BUTTON_MASK_RIGHT:
				center += (-camera.basis.x * event.relative.x + camera.basis.y * event.relative.y) * extent / size.y
			else:
				yaw -= event.relative.x * .006
				tilt = clampf(tilt + event.relative.y * .005, -1.46, 1.46)
			_camera_changed()
		else:
			var id := _hit(event.position)
			if id != focus_id:
				focus_id = id
				overlay.queue_redraw()
	elif event is InputEventKey and event.pressed:
		match event.keycode:
			KEY_LEFT: yaw -= .12
			KEY_RIGHT: yaw += .12
			KEY_UP: tilt = minf(tilt + .1, 1.46)
			KEY_DOWN: tilt = maxf(tilt - .1, -1.46)
			KEY_HOME:
				reset_camera()
				accept_event()
				return
			_: return
		_camera_changed()
		accept_event()

func _hit(pos: Vector2) -> int:
	for id: int in labels:
		if labels[id].has_point(pos):
			return id
	var dist := 36.0 if local else 23.0
	var found := -1
	for id: int in points:
		var d := pos.distance_to(points[id])
		if d < dist:
			dist = d
			found = id
	return found

func _text(point: Vector2, value: String, ink: Color, px := 16) -> void:
	overlay.draw_string(short_font, point, value, HORIZONTAL_ALIGNMENT_LEFT, -1, px, ink)

func _height(id: int) -> float:
	# Panning moves the camera pivot, not the departure plane.
	return snappedf(locations[id].y - locations[home].y, .01)

func _elevation_pin(id: int, radius: float) -> void:
	var height := _height(id)
	if is_zero_approx(height):
		return
	var at: Vector2 = points[id]
	var ink := ABOVE if height > 0 else BELOW
	var axis := Vector2.UP if height > 0 else Vector2.DOWN
	var tip := at + axis * (radius + 9)
	var base := tip - axis * 6
	var mark := PackedVector2Array([base + Vector2.LEFT * 6, tip, base + Vector2.RIGHT * 6])
	overlay.draw_polyline(mark, DARK, 5.5, true)
	overlay.draw_polyline(mark, ink, 2.6, true)
	if id == selected_id or id == focus_id:
		var foot: Vector3 = locations[id]
		foot.y = locations[home].y
		var end := camera.unproject_position(foot)
		if end.distance_to(at) > radius + 16:
			overlay.draw_dashed_line(at + at.direction_to(end) * (radius + 12), end, ink, 2., 5.)
			overlay.draw_arc(end, 5., 0, TAU, 20, ink, 2., true)

func _elevation_readout() -> void:
	var id := focus_id if locations.has(focus_id) else selected_id
	var height := _height(id)
	var text := "ON PLANE"
	if not is_zero_approx(height):
		text = ("ABOVE" if height > 0 else "BELOW") + "  %.2f LY" % absf(height)
	var ink := ABOVE if height > 0 else BELOW if height < 0 else WHITE
	var width := short_font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x
	var at := Vector2(size.x - width - 18, 28)
	overlay.draw_rect(Rect2(at - Vector2(8, 20), Vector2(width + 16, 27)), DARK)
	_text(at, text, ink)

func _caption(id: int, title: String, ink: Color, marker: String, priority: bool) -> void:
	var pt: Vector2 = points[id]
	var w := ceilf(maxf(short_font.get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, 18).x,
		short_font.get_string_size(marker, HORIZONTAL_ALIGNMENT_LEFT, -1, 14).x))
	var dims := Vector2(w + 22, 54 if marker else 34)
	var gap := (clampf(0.66 * size.y / extent, 18., 65.) if local else 16.) + 5
	if ink == MISSION:
		gap += 12
	for offset in [Vector2(gap, -dims.y - 3), Vector2(gap, 3), Vector2(-gap-dims.x, -dims.y-3), Vector2(-gap-dims.x, 3), Vector2(-dims.x*.5, gap+3), Vector2(-dims.x*.5,-gap-dims.y)]:
		var rect := Rect2((pt + offset).round(), dims)
		if not Rect2(Vector2(8, 39), size - Vector2(16, 78)).encloses(rect):
			continue
		var taken := false
		for test in label_rects:
			if rect.grow(3).intersects(test):
				taken = true
				break
		if mission >= 0:
			# A nameplate must not cover the next jump or the selected star.
			for contact in [home, selected_id, mission, mission_hop]:
				if id != contact and points.has(contact) and rect.grow(25).has_point(points[contact]):
					taken = true
					break
		if not taken and local:
			var radius := 1.36 * size.y / extent
			if rect.grow(radius).has_point(camera.unproject_position(Vector3.ZERO)):
				taken = true
		if not taken and not priority:
			var clearance := rect.grow(gap)
			for other in named_points:
				if other != id and clearance.has_point(points[other]):
					taken = true
					break
		if taken:
			continue
		labels[id] = rect
		label_rects.append(rect)
		var end := pt.clamp(rect.position, rect.end)
		overlay.draw_line(pt.lerp(end, .48), end, Color(ink, .78), 1.4, true)
		overlay.draw_rect(rect, Color("#10261fed") if ink == MISSION else DARK)
		overlay.draw_line(rect.position, rect.position + Vector2.DOWN * dims.y, ink, 2.)
		_text(rect.position + Vector2(10, 23), title, ink, 18)
		if marker:
			_text(rect.position + Vector2(10, 44), marker, ink if ink == MISSION else Color("#9bbacc"), 14)
		return

func _mission_note(id: int) -> String:
	if id != mission:
		return "NEXT JUMP"
	if local:
		return "MISSION SITE"
	if campaign.voyage.board.returning:
		return "REPORT BACK"
	return "MISSION HERE" if id == home else "MISSION"

func _mission_beacon(at: Vector2, radius: float) -> void:
	# The diamond stays distinct from the circular selection and route
	# indicators even in a monochrome view or on a fully explored chart.
	var corners := PackedVector2Array()
	for axis in [Vector2.UP, Vector2.RIGHT, Vector2.DOWN, Vector2.LEFT, Vector2.UP]:
		corners.append(at + axis * radius)
	overlay.draw_polyline(corners, Color("#031813e6"), 6.0, true)
	overlay.draw_polyline(corners, MISSION, 2.5, true)
	overlay.draw_circle(corners[0], 4.0, MISSION, true, -1.0, true)

func _mission_edge() -> void:
	# Keep an off-screen instruction reachable after a pan, zoom or a
	# long jump. Tapping the arrow brings the star back into view.
	edge_marker = -1
	if mission < 0 or size.x < 280 or size.y < 200:
		return
	var id := mission_hop if mission_hop >= 0 else mission
	var at := camera.unproject_position(locations[id])
	if Rect2(Vector2(30, 45), size - Vector2(60, 90)).has_point(at):
		return
	edge_marker = id
	var direction := (at - size * 0.5).normalized()
	var text := _mission_note(id)
	var dims := Vector2(short_font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x + 53, 42)
	var room := (size - dims) * 0.5 - Vector2(12, 43)
	var distance := minf(room.x / maxf(0.001, absf(direction.x)), room.y / maxf(0.001, absf(direction.y)))
	var rect := Rect2(((size - dims) * 0.5 + direction * distance).round(), dims)
	overlay.draw_rect(rect, Color("#10261ff5"))
	overlay.draw_rect(rect, MISSION, false, 1.5)
	var p := rect.position + Vector2(20, 21)
	var side := direction.orthogonal() * 7
	overlay.draw_colored_polygon(PackedVector2Array([p + direction * 11, p - direction * 8 + side,
		p - direction * 4, p - direction * 8 - side]), MISSION)
	_text(rect.position + Vector2(40, 27), text, MISSION)
	labels[id] = rect
	label_rects.append(rect)

func _draw_labels() -> void:
	labels.clear()
	label_rects.clear()
	var v := campaign.voyage
	if not local:
		var origin := camera.unproject_position(locations[home])
		var destination := camera.unproject_position(locations[selected_id])
		if home != selected_id and selected_id != mission_hop:
			overlay.draw_dashed_line(origin, destination, Color("#ffbf7899"), 1.6, 9.)
		if route >= 0 and route != home and route != mission_hop:
			overlay.draw_line(origin, camera.unproject_position(locations[route]), GOLD, 2.4, true)
		if mission_hop >= 0 and mission_hop != home:
			var step := camera.unproject_position(locations[mission_hop])
			overlay.draw_line(origin, step, Color(MISSION, 0.8), 2.5, true)
			if step.distance_to(origin) > 110:
				var mid := origin.lerp(step, 0.5)
				var arrow := step.direction_to(origin) * 11
				var span := arrow.orthogonal() * 0.65
				overlay.draw_polyline(PackedVector2Array([mid + arrow + span, mid, mid + arrow - span]), MISSION, 3, true)
	var priority := [mission_hop, mission, selected_id, home, focus_id, route]
	if not local and v.waypoint >= 0:
		priority.append(v.waypoint)
	# Paint anonymous echoes underneath the text, never over the letters.
	if not local and extent < 31:
		for id in in_range:
			if not points.has(id) or id in priority:
				continue
			_elevation_pin(id, 10)
			if not known_ids.has(id):
				overlay.draw_arc(points[id], 9.5, 0, TAU, 18, Color("#649bb39a"), 1., true)
	if not local:
		for id in points:
			if id in priority:
				_elevation_pin(id, 34 if id == mission or id == mission_hop else 23)
	# Thousands of overlapping labels would obscure the overview. Keep
	# hover, navigation and distress marks until the pilot zooms closer.
	var overview := named_points.size() > 90
	var other_labels := Atlas.RESCUES.keys() if overview else named_points
	var drawn := {}
	_mission_edge()
	for id: int in priority + other_labels:
		if drawn.has(id) or id == edge_marker or not points.has(id):
			continue
		drawn[id] = true
		var pt: Vector2 = points[id]
		var important := id in priority
		if not local and not important and not known_ids.has(id):
			continue
		if labels.size() >= 22 and not important:
			break
		var text := ""
		var note := ""
		var ink := CYAN if home == id else GOLD if id == selected_id or id == route else WHITE
		if local:
			var spec := Atlas.planet(v.system_id, id)
			text = spec.name
			note = "DOCKED" if id == home else "DISTRESS" if spec.story != "" else "LANDING" if spec.landable else ""
		else:
			text = Atlas.name_for(id) if known_ids.has(id) else "Uncharted"
			if id == home:
				note = "HERE"
			elif id == route:
				note = "NEXT HOP"
			elif id == v.waypoint:
				note = "WAYPOINT"
			elif id in Atlas.RESCUES and known_ids.has(id):
				note = "EVACUATED" if campaign.cleared_sectors.has(Atlas.RESCUES[id]) else "DISTRESS"
			elif id == selected_id:
				note = "%.1f LY" % Atlas.distance(home, id)
			elif id in v.hints:
				note = "SIGNAL"
		if id == mission or id == mission_hop:
			ink = MISSION
			note = _mission_note(id)
		if important:
			var r := clampf(.94 * size.y / extent, 20, 80) if local else 17.0
			if ink == MISSION:
				_mission_beacon(pt, r + 11)
			else:
				overlay.draw_arc(pt, r, 0, TAU, 64, Color(ink, .8), 1.7, true)
			if id == selected_id:
				for k in 4:
					overlay.draw_arc(pt, r if ink == MISSION else r + 5, k * PI * .5 - .22, k * PI * .5 + .22, 10, WHITE if ink == MISSION else ink, 2.5, true)
		_caption(id, text, ink, note, important or overview)
	var legend := "SYSTEM   /   %s     ·     %s" % [Atlas.name_for(v.system_id).to_upper(), "BINARY" if Atlas.binary(v.system_id) else "CLASS " + Atlas.STARS[Atlas.star_type(v.system_id)]] if local else "CHART   /   %d VISITED     ·     %d SIGNALS" % [v.visited.size(), v.hints.size()]
	_text(Vector2(18, 28), legend, CYAN)
	_elevation_readout()
	var gestures := "DRAG   Rotate      /      TWO FINGERS   Pan      /      PINCH   Zoom" if touch_ui else "DRAG   Rotate      /      RIGHT DRAG   Pan      /      WHEEL   Zoom"
	_text(Vector2(18, size.y - 15), gestures, Color("#99b9ca"))
	var length := 1.0 if extent <= 18 else 5.0 if extent <= 80 else 20.0
	if not local:
		var end := size - Vector2(24, 23)
		var start := end - Vector2.RIGHT * length / extent * size.y
		overlay.draw_line(start, end, CYAN, 1.5)
		for x in [start, end]:
			overlay.draw_line(x + Vector2.UP * 4, x + Vector2.DOWN * 4, CYAN, 1.5)
		_text(start - Vector2(57,-5), "%d LY" % length, CYAN)
