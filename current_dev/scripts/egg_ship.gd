class_name EggShip
extends RangeTarget

var radius: float = 5.0
var cargo: bool = false
var infested: bool = false
var variant: int = 0
var near_pass: bool = true
var course: Transform3D = Transform3D.IDENTITY
var course_position: Vector3
var appearance: Node3D
var protected_brood := false
var spin: Vector3

func _ready() -> void:
	collision_layer = 3
	collision_mask = 0
	armor = ceili(radius * 0.7)
	if infested:
		appearance = FleetArt.model("brood_egg", "ground")
		appearance.get_child(0).set_instance_shader_parameter(&"living_shell", true)
	elif int(travel / 51.0) % 3 == 1:
		appearance = FleetArt.model("clutch_%d" % (2 if cargo else variant))
	else:
		appearance = XyloArt.egg_ship(2 if cargo else variant)
	add_child(appearance)
	var shape := SphereShape3D.new()
	shape.radius = collision_radius()
	var collider := CollisionShape3D.new()
	collider.shape = shape
	add_child(collider)
	global_transform = course * Transform3D(Basis.IDENTITY, course_position)
	spin = AsteroidArt.tumble_velocity(roundi(travel * 13 + phase * 100)) * 0.4
	animate(0)

func animate(time: float) -> void:
	if not destroyed and appearance != null:
		appearance.basis = Basis(spin.normalized(), time * spin.length() + phase).scaled(Vector3.ONE * radius)

func collision_radius() -> float:
	return radius * 1.4

func mark_brood() -> void:
	protected_brood = true

# Project the upper tangent of the entire rotating envelope. The hold-fire
# notice belongs to the HUD so the shell cannot occlude its own warning.
func warning_anchor(camera: Camera3D) -> Vector2:
	var center := camera.to_local(global_position)
	var range_y := Vector2(center.y, center.z).length()
	var elevation := atan2(center.y, -center.z)
	var angular_radius := asin(clampf(collision_radius() / maxf(range_y, 0.001), 0.0, 1.0))
	var top := camera.unproject_position(global_position)
	var viewport := camera.get_viewport().get_visible_rect().size
	if elevation + angular_radius < 1.5:
		center.y = -center.z * tan(elevation + angular_radius)
		var projected := camera.unproject_position(camera.to_global(center))
		# Leave room for the objective panel and its text.
		if projected.y >= 308.0 and projected.y < viewport.y - 148.0:
			return projected
	# Near the objective panel or the edge of the window, follow the
	# horizontal tangent instead. A fixed offset drifts across the egg as
	# it grows and leaves the warning in empty space at narrower FOVs.
	var side := -1.0 if center.x >= 0.0 else 1.0
	var range_x := Vector2(center.x, center.z).length()
	var horizontal := asin(clampf(collision_radius() / maxf(range_x, 0.001), 0.0, 1.0))
	var azimuth := atan2(center.x, -center.z) + side * horizontal
	center.x = -center.z * tan(clampf(azimuth, -1.5, 1.5))
	top.x = clampf(camera.unproject_position(camera.to_global(center)).x + 102.0 * side, 118, viewport.x - 118)
	top.y = clampf(top.y, 338, viewport.y - 178)
	return top

func tint() -> Color:
	if infested:
		return Color("#ff4b7b")
	return VectorArt.AMBER if cargo else XyloArt.SHELL
