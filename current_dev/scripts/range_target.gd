class_name RangeTarget
extends StaticBody3D

var travel: float = 0.0
var lane: Vector2 = Vector2.ZERO
var armor: int = 2
var health_scale: float = 1.0
var destroyed: bool = false
var phase: float = 0.0
var guided_lockable: bool = true
var ground_pilot: Camera3D
var training_flyby := false
var trainer: Node3D
const SCAR_SHADER := preload("res://shaders/impact_scar.gdshader")
var scar_slot := 0
var scar_surface: MeshInstance3D
var scar_face := -1
var scar_surfaces: Array[MeshInstance3D] = []
var armor_before_damage := 0

# Collision volumes are intentionally generous. Place visual damage on the
# nearest opaque skin along the incoming path without modifying the hit.
func surface_contact(at: Vector3, shot_axis: Vector3) -> Dictionary:
	if shot_axis.is_zero_approx():
		return {}
	var axis := shot_axis.normalized()
	var start := at - axis * 16.0
	var end := at + axis * 42.0
	var nearest := INF
	var contact := {}
	for surface: MeshInstance3D in find_children("*", "MeshInstance3D", true, false):
		if not surface.is_visible_in_tree() or surface.mesh == null or not surface.mesh.has_meta("fragment_vertices"):
			continue
		var mesh := surface.mesh
		var a := surface.to_local(start)
		var b := surface.to_local(end)
		if mesh.get_aabb().intersects_segment(a, b) == null:
			continue
		if not mesh.has_meta(&"contact_triangles"):
			mesh.set_meta(&"contact_triangles", mesh.generate_triangle_mesh())
		var triangles: TriangleMesh = mesh.get_meta(&"contact_triangles")
		if triangles == null:
			continue
		var hit := triangles.intersect_segment(a, b)
		if hit.is_empty():
			continue
		var point := surface.to_global(hit.position)
		var distance := start.distance_squared_to(point)
		if distance < nearest:
			nearest = distance
			var normal := (surface.global_basis.inverse().transposed() * Vector3(hit.normal)).normalized()
			contact = {"surface": surface, "position": point, "normal": -normal if normal.dot(axis) > 0.0 else normal,
				"face": hit.get("face_index", -1)}
	return contact

func mark_impact(at: Vector3, shot_axis: Vector3, organic: bool, previous_armor: int,
		in_orbit := false, skin_normal := Vector3.ZERO) -> Dictionary:
	var contact := {}
	if skin_normal.is_zero_approx():
		contact = surface_contact(at, shot_axis)
		at = contact.get("position", at)
		skin_normal = contact.get("normal", -shot_axis)
	scar_surface = contact.get("surface")
	scar_face = contact.get("face", -1)
	if not skin_normal.is_zero_approx():
		shot_axis = -skin_normal
	if armor_before_damage == 0:
		armor_before_damage = previous_armor
		for surface: MeshInstance3D in find_children("*", "MeshInstance3D", true, false):
			if surface.mesh == null or not surface.mesh.has_meta("fragment_vertices") or not surface.is_visible_in_tree():
				continue
			if surface.material_override is BaseMaterial3D and surface.material_override.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
				continue
			var material := ShaderMaterial.new()
			material.shader = SCAR_SHADER
			material.set_shader_parameter("organic", organic)
			material.set_shader_parameter("orbital", in_orbit or (get_parent() is BossEncounter and get_parent().orbital))
			var strikes := PackedVector4Array()
			var axes := PackedVector3Array()
			strikes.resize(3)
			axes.resize(3)
			material.set_shader_parameter("strikes", strikes)
			material.set_shader_parameter("axes", axes)
			surface.material_overlay = material
			scar_surfaces.append(surface)
	var wear := 1.0 - float(maxi(0, armor)) / armor_before_damage
	for surface in scar_surfaces:
		var material := surface.material_overlay as ShaderMaterial
		var strikes: PackedVector4Array = material.get_shader_parameter("strikes")
		var axes: PackedVector3Array = material.get_shader_parameter("axes")
		var dimensions := surface.global_basis.get_scale().abs()
		var center := surface.to_local(at) * dimensions
		var span := (surface.mesh.get_aabb().size * dimensions).length()
		var radius := clampf(span * 0.068, 0.47, 1.2) * (0.69 + 0.52 * wear)
		if organic:
			radius *= 0.78
		strikes[scar_slot] = Vector4(center.x, center.y, center.z, radius)
		axes[scar_slot] = ((surface.global_basis.inverse() * shot_axis) * dimensions).normalized()
		material.set_shader_parameter("strikes", strikes)
		material.set_shader_parameter("axes", axes)
	scar_slot = (scar_slot + 1) % 3
	return contact

func clear_impact_marks() -> void:
	for surface in scar_surfaces:
		surface.material_overlay = null
	scar_surfaces.clear()
	scar_surface = null
	scar_face = -1
	scar_slot = 0
	armor_before_damage = 0

func _ready() -> void:
	collision_layer = 2
	collision_mask = 0
	var hull := create_model()
	add_child(hull)
	FleetArt.add_pilot_hull(hull)
	if training_flyby:
		trainer = hull
		# The bank belongs to the artwork. Keep the pilot collision shell
		# and the targeting box in the original course frame throughout.
		for body: StaticBody3D in hull.find_children("*", "StaticBody3D", true, false):
			body.reparent(self)
	var collider := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(6.4, 2.1, 5.5)
	collider.shape = shape
	add_child(collider)
	animate(0.0)

func animate(time: float) -> void:
	if destroyed:
		return
	_animate_rail(time)
	if ground_pilot != null:
		var direction := global_position.direction_to(ground_pilot.global_position)
		var up := global_basis.y
		if not direction.is_zero_approx():
			if absf(up.dot(direction)) > 0.999:
				up = direction.cross(global_basis.x).normalized()
			global_basis = Basis.looking_at(direction, up)
	if trainer != null:
		_bank_trainer(time)

func _bank_trainer(time: float) -> void:
	# Differentiate the actual rail offsets. Carry a small amount of lead
	# in the direction of travel and bank into the lateral acceleration.
	var frame := FlightState.rail_frame(travel).basis
	var x := time * 0.9 + phase
	var y := time * 1.2 + phase
	var velocity := frame * Vector3(1.3 * 0.9 * cos(x), 0.45 * 1.2 * cos(y), 0.0)
	var lateral := frame.x * (-1.3 * 0.9 * 0.9 * sin(x))
	var direction := -basis.z
	var up := frame.y if absf(direction.dot(frame.y)) < 0.999 else frame.x
	var level := Basis.looking_at(direction, up)
	var lead := (direction + velocity * 0.058 - level.y * 0.026).normalized()
	var roll := atan2(lateral.dot(level.x), 4.28)
	trainer.basis = basis.inverse() * Basis.looking_at(lead, level.y) * Basis(Vector3.FORWARD, roll)

func _animate_rail(time: float) -> void:
	transform = FlightState.rail_frame(travel)
	position += basis * Vector3(lane.x + sin(time * 0.9 + phase) * 1.3, lane.y + sin(time * 1.2 + phase) * 0.45, 0)
	rotate_object_local(Vector3.FORWARD, sin(time + phase) * 0.18)

func receive_hit(damage: int = 1) -> bool:
	if destroyed:
		return false
	armor -= damage
	if armor <= 0:
		destroyed = true
		hide()
		collision_layer = 0
	return destroyed

func reset() -> void:
	clear_impact_marks()
	destroyed = false
	armor = 2
	collision_layer = 2
	show()
	animate(0.0)

func create_model() -> Node3D:
	return VectorArt.ship()

func aim_point() -> Vector3:
	return global_position
