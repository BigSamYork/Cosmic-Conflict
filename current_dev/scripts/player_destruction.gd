extends Node3D

signal reactor_burst

const Discharge := preload("res://scripts/discharge_art.gd")
const BREACH := 0.35
const FRACTURE := 1.85
const DURATION := 5.65
const RECOVERY := "ASTRA RECOVERY SIGNAL ACQUIRED"
var age := 0.0
var span := 1.0
var reduced := false
var orbital := false
var ship: Node3D
var hull: MeshInstance3D
var pod_camera := Camera3D.new()
var engine_fire: DestructionEffect
var engine_port := Vector3.ZERO
var fire_light: OmniLight3D
var core_fire: DestructionEffect
var shards: BreakupEffect
var panels: Array[Node3D] = []
var velocities: Array[Vector3] = []
var rotations: Array[Vector3] = []
var ring: MeshInstance3D
var status := Label.new()
var fade := ColorRect.new()

func begin(pose: Transform3D, ship_id: String, primary: int, low_effects: bool) -> void:
	global_transform = pose.orthonormalized()
	reduced = low_effects
	ship = FrontierArt.player_ship(ship_id, primary)
	add_child(ship)
	hull = ship.get_child(0) as MeshInstance3D
	span = hull.get_aabb().size.length()
	engine_port = _engine_plate(hull.name)
	add_child(pod_camera)
	pod_camera.fov = 54
	pod_camera.far = VectorArt.VIEW_DISTANCE
	pod_camera.make_current()
	var overlay := CanvasLayer.new()
	overlay.layer = 4
	add_child(overlay)
	_readout(overlay)
	overlay.add_child(fade)
	fade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	advance(0)

func _readout(overlay: CanvasLayer) -> void:
	var panel := PanelContainer.new()
	overlay.add_child(panel)
	var viewport := get_viewport().get_visible_rect().size
	panel.position = (viewport * Vector2(0.022, 0.030)).round()
	panel.scale = Vector2.ONE * clampf(viewport.x / 1920.0, 0.64, 1.15)
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var field := StyleBoxFlat.new()
	field.bg_color = Color(0.011, 0.019, 0.031, 0.81)
	field.set_content_margin_all(14.0)
	field.content_margin_left = 19
	field.content_margin_right = 19
	field.set_corner_radius_all(4)
	panel.add_theme_stylebox_override("panel", field)
	var lines := VBoxContainer.new()
	panel.add_child(lines)
	var title := Label.new()
	title.text = "ESCAPE POD   /   AFT CAMERA"
	title.add_theme_color_override("font_color", Color("#ffc383"))
	title.add_theme_font_size_override("font_size", 23)
	status.text = "HULL BREACH"
	status.add_theme_color_override("font_color", Color("#f0f5fb"))
	status.add_theme_font_size_override("font_size", 29)
	for label in [title, status]:
		lines.add_child(label)
		label.add_theme_color_override("font_outline_color", Color("#030509"))
		label.add_theme_constant_override("outline_size", 4)
	# Reserve the longest state so the background stays still through the cut.
	status.custom_minimum_size.x = ceilf(status.get_theme_font("font").get_string_size(RECOVERY, HORIZONTAL_ALIGNMENT_LEFT, -1, 29).x)

func _engine_plate(id: String) -> Vector3:
	var ports := FleetArt.engine_ports(id)
	var radii := FleetArt.engine_radii(id)
	if ports.is_empty():
		return hull.get_aabb().get_center()
	# The pod is above the forward starboard quarter. Pick the exposed
	# nozzle on that side, then find the skin immediately over its throat.
	var near := 0
	var facing := Vector3(0.62, 0.87, -0.12)
	for i in ports.size():
		if ports[i].dot(facing) > ports[near].dot(facing):
			near = i
	var point := ports[near] + Vector3.FORWARD * radii[near] * 0.82
	var triangles := hull.mesh.generate_triangle_mesh()
	var hit := triangles.intersect_segment(point + Vector3.UP * radii[near] * 3.5, point)
	return hit.get("position", ports[near])

func _breach() -> void:
	var engine := Node3D.new()
	ship.add_child(engine)
	engine.position = engine_port
	engine_fire = _fire(engine, span * 0.24)
	if not reduced:
		fire_light = OmniLight3D.new()
		engine.add_child(fire_light)
		fire_light.shadow_enabled = false
		fire_light.position.y = span * 0.054
		fire_light.omni_range = span * 0.38
		fire_light.light_color = Color("#ff9950")

func _fire(target: Node3D, radius: float) -> DestructionEffect:
	var fire := DestructionEffect.new()
	fire.source = target
	fire.size = radius
	fire.reduced = reduced
	fire.orbital = orbital
	add_child(fire)
	return fire

func _fracture() -> void:
	# Keep the paint, outline and fitted guns. Each bit records a panel
	# touching a vertex. More than one bit means a newly exposed cut.
	var arrays := hull.mesh.surface_get_arrays(0)
	var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var paint: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
	var owners := PackedByteArray()
	owners.resize(vertices.size())
	var groups: Array[PackedInt32Array] = [PackedInt32Array(), PackedInt32Array(), PackedInt32Array(), PackedInt32Array()]
	var bounds := hull.get_aabb()
	for i in range(0, indices.size(), 3):
		var center := (vertices[indices[i]] + vertices[indices[i+1]] + vertices[indices[i+2]]) / 3.0 - bounds.get_center()
		var group := 0 if center.z < 0 else 1
		if absf(center.x) > bounds.size.x * 0.18:
			group = 2 if center.x < 0 else 3
		for corner in range(3):
			var index := indices[i + corner]
			groups[group].append(index)
			owners[index] |= 1 << group
	for i in vertices.size():
		owners[i] &= owners[i] - 1
		if owners[i] != 0:
			paint[i] = paint[i].lerp(Color(0.021, 0.011, 0.008), 0.87 + 0.11 * fmod(i * 0.618, 1.0))
	arrays[Mesh.ARRAY_COLOR] = paint
	shards = BreakupEffect.new()
	add_child(shards)
	shards.top_level = true
	shards.orbital = orbital
	shards.global_transform = Transform3D.IDENTITY
	shards.build(ship, true, Color.WHITE, 50 if reduced else 180, DURATION - FRACTURE, span * 0.45)
	for group in groups:
		if group.is_empty():
			continue
		var center := Vector3.ZERO
		var extent := AABB(vertices[group[0]], Vector3.ZERO)
		for index in group:
			center += vertices[index]
			extent = extent.expand(vertices[index])
		center /= group.size()
		arrays[Mesh.ARRAY_INDEX] = group
		var panel_mesh := ArrayMesh.new()
		panel_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var panel := Node3D.new()
		ship.add_child(panel)
		panel.position = center
		var skin := MeshInstance3D.new()
		skin.mesh = panel_mesh
		skin.material_override = hull.material_override
		skin.set_instance_shader_parameter(&"parked", true)
		skin.position = -center
		panel.add_child(skin)
		_fold_edges(skin, vertices, group, owners)
		_detach(panel, extent.size.length() / span)
	var guns := ship.get_node_or_null("PrimaryGuns")
	if guns:
		for mount: Node3D in guns.get_children():
			_detach(mount, 0.18)
	core_fire = _fire(ship, span * 0.85)
	ship.hide()
	if not reduced:
		fire_light.reparent(self, false)
		fire_light.position = ship.position + Vector3.UP * span * 0.09
		fire_light.omni_range = span * 1.15
		ring = Discharge.shock(Discharge.Wave.REACTOR)
		add_child(ring)
		ring.position = ship.position
		ring.rotation.z = 0.22
	status.text = "REACTOR LOST"
	reactor_burst.emit()

# The original shell is paper thin. Turn only the broken edges inwards
# to expose the dark material beneath the paint when a panel tumbles.
func _fold_edges(skin: Node3D, vertices: PackedVector3Array, indices: PackedInt32Array, cut: PackedByteArray) -> void:
	var wall := PackedVector3Array()
	var triangles := PackedInt32Array()
	for i in range(0, indices.size(), 3):
		if cut[indices[i]] == 0 and cut[indices[i + 1]] == 0:
			continue
		for edge in 3:
			var ia := indices[i + edge]
			var ib := indices[i + (edge + 1) % 3]
			if cut[ia] == 0 or cut[ib] == 0:
				continue
			var a := vertices[ia]
			var b := vertices[ib]
			var c := vertices[indices[i + (edge + 2) % 3]]
			var normal := (b - a).cross(c - a).normalized()
			var index := wall.size()
			wall.append_array(PackedVector3Array([a, b, b + normal * span * 0.009, a + normal * span * 0.007]))
			triangles.append_array(PackedInt32Array([index, index + 1, index + 2, index, index + 2, index + 3]))
	if not wall.is_empty():
		var lining := VectorArt.solid(wall, triangles, Color("#392920"))
		lining.name = "ScorchedEdges"
		skin.add_child(lining)

func _detach(part: Node3D, relative_size: float) -> void:
	part.reparent(self, true)
	panels.append(part)
	var outward := (part.position - ship.position).normalized()
	var inertia := clampf(relative_size, 0.12, 1.0)
	var angle := panels.size() * 2.39996
	var axis := Vector3(cos(angle), sin(angle), 0.75 * cos(0.73 * angle)).normalized()
	rotations.append(axis * (0.53 + 1.62 * (1.0 - inertia)))
	velocities.append((outward * (0.72 - 0.33 * inertia) + Vector3(0, 0.12, -0.23)) * span)

func advance(delta: float) -> void:
	age += delta
	if not core_fire:
		ship.position = Vector3(0, 0.12, -0.28) * span * minf(age, FRACTURE)
		ship.rotation = Vector3(-0.09, 0.15, -0.27) * minf(age, FRACTURE)
	if age >= BREACH and not engine_fire:
		_breach()
	if engine_fire:
		var elapsed := age - BREACH
		engine_fire.advance(elapsed - engine_fire.age)
		if fire_light and not core_fire:
			var flicker := 0.82 + 0.15 * sin(elapsed * 19.7) + 0.07 * cos(elapsed * 28.4)
			fire_light.light_energy = 3.25 * flicker * (1.0 - smoothstep(0.32, 1.45, elapsed))
	if age >= FRACTURE and not core_fire:
		_fracture()
	if core_fire:
		var t := age - FRACTURE
		var step := t - core_fire.age
		core_fire.advance(step)
		shards.advance(step)
		for i in panels.size():
			if not orbital:
				velocities[i] += Vector3.DOWN * 2.5 * step
			panels[i].position += velocities[i] * step
			panels[i].rotate_object_local(rotations[i].normalized(), step * rotations[i].length())
		if not reduced:
			fire_light.light_energy = 5.6 * exp(-t * 3.7)
			ring.scale = Vector3.ONE * span * (0.15 + 2.9 * t - 0.39 * t * t)
			Discharge.shock_phase(ring, clampf(t / 0.96, 0.0, 1.0))
			ring.visible = t < 0.96
		if t > 1.45:
			status.text = RECOVERY
	var pull := 1.0 - exp(-age * 0.64)
	pod_camera.position = ship.position + span * Vector3(0.45 + pull * 0.85, 0.30 + pull * 0.80, -0.82 - pull * 1.32)
	pod_camera.look_at(ship.global_position, global_basis.y)
	var kick := maxf(0.0, age - FRACTURE)
	if not reduced and age > FRACTURE:
		pod_camera.rotate_object_local(Vector3.FORWARD, 0.024 * sin(kick * 28) * exp(-kick * 5))
	fade.color = Color(0, 0, 0, smoothstep(DURATION - 0.55, DURATION, age))
