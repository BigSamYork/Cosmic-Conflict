class_name GateEmitter
extends RangeTarget

signal disabled
signal jammed
var aperture: ShaderMaterial
var jam_remaining: float = 0.0

func _ready() -> void:
	collision_layer = 2
	collision_mask = 0
	armor = 4
	var post := VesperaArt.gate_emitter()
	var skin := post.get_child(0) as MeshInstance3D
	# Keep the moving state out of the 256-slot GLES instance buffer.
	# Only tagged glass apertures and service lamps accept this tint.
	aperture = FleetArt.scenery.duplicate() as ShaderMaterial
	skin.material_override = aperture
	add_child(post)
	FleetArt.add_pilot_hull(post)
	illuminate(0.0, false, false, Color.WHITE)
	var collider := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(1.8, 22, 3.2)
	collider.position.y = 2
	collider.shape = shape
	add_child(collider)

func animate(_time: float) -> void:
	pass

func illuminate(clock: float, live: bool, charging: bool, tint: Color, shift := 0.0) -> void:
	var color := Color("#26343e")
	if jam_remaining > 0.0:
		color = Color("#10171c")
	elif live:
		color = tint.lightened(0.19 + 0.064 * cos(21.0 * clock))
	elif charging:
		var flash := 0.5 + 0.5 * sin(17.0 * clock)
		color = Color("#ffa132").darkened(0.29 * flash)
	aperture.set_shader_parameter(&"nav_tint", color)
	aperture.set_shader_parameter(&"gate_motion", Vector2(shift, -signf(position.x)))

func jam() -> void:
	jam_remaining = FlightState.EMP_STUN_DURATION
	jammed.emit()

func receive_hit(damage: int = 1) -> bool:
	if super.receive_hit(damage):
		disabled.emit()
		return true
	return false

func aim_point() -> Vector3:
	return to_global(Vector3(0, 2, 1.6))
