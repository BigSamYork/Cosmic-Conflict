extends MultiMeshInstance3D

const COUNTS := [576, 1536, 5120]
var drive := Vector2.ZERO
var spray := ShaderMaterial.new()
var centre := Vector2.ZERO
var aft := Vector2.ZERO

func _ready() -> void:
	var droplets := MultiMesh.new()
	droplets.transform_format = MultiMesh.TRANSFORM_3D
	droplets.use_custom_data = true
	droplets.mesh = QuadMesh.new()
	droplets.instance_count = COUNTS.back()
	droplets.custom_aabb = AABB(Vector3(-46, -6, -29), Vector3(92, 20, 103))
	var rng := RandomNumberGenerator.new()
	rng.seed = 70831
	for i in droplets.instance_count:
		droplets.set_instance_transform(i, Transform3D.IDENTITY)
		droplets.set_instance_custom_data(i, Color(rng.randf(), rng.randf(), rng.randf(), rng.randf()))
	multimesh = droplets
	spray.shader = preload("res://shaders/tempest_spray.gdshader")
	spray.set_shader_parameter(&"sea_detail", preload("res://assets/ground/sea_detail.png"))
	material_override = spray
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	hide()

func advance(pose: Transform3D, contact: Vector4, seconds: float, speed: float, bend: float, sinking: float) -> void:
	centre = Vector2(contact.x, contact.y)
	aft = Vector2(contact.z, contact.w)
	var power := smoothstep(1.0, FlightState.SPEED, speed)
	drive = Vector2(power * (1.0 - smoothstep(0.0, 1.45, sinking)), bend)
	visible = drive.x > 0.01
	if not visible:
		return
	# Spray flies in the level course frame, not the listing hull's frame.
	transform = pose.affine_inverse() * Transform3D(Basis.IDENTITY, Vector3(contact.x, FrontierArt.SEA_LEVEL, contact.y))
	multimesh.visible_instance_count = COUNTS[VectorArt.graphics_quality]
	spray.set_shader_parameter(&"wave_time", seconds)
	spray.set_shader_parameter(&"wake_drive", drive)

# The same height field as tempest_wake.gdshaderinc, sampled at the displaced
# sea point. The floating body spans several metres, so use a broad derivative.
func _lift(q: Vector2, seconds: float) -> float:
	var z := q.y
	var d := absf(q.x) - (20.4 + 0.354 * z - 0.9 * (1.0 - smoothstep(-25.0, -8.0, z)))
	var envelope := smoothstep(-26.0, -15.0, z) * (1.0 - smoothstep(0.0, 116.0, z))
	var crest := 1.17 * exp(-0.105 * d*d) - 0.48 * exp(-0.062 * (d+5.1)*(d+5.1))
	var stern := smoothstep(22.0, 32.0, z) * (1.0 - smoothstep(32.0, 106.0, z))
	var trough := cos(z * 0.395 + 0.009 * q.x*q.x) * (1.0 - smoothstep(10.0, 26.0, absf(q.x)))
	var jet := (absf(q.x) - 13.6) / 5.4
	var boil := exp(-jet * jet) * (0.31 + 0.26 * sin(z * 0.72 - seconds * 6.0 + q.x))
	return drive.x * (envelope * crest + stern * (0.38 * trough + boil))

func disturb(surface: Transform3D, seconds: float) -> Transform3D:
	var delta := Vector2(surface.origin.x, surface.origin.z) - centre
	var z := delta.dot(aft)
	if drive.x <= 0.0 or z < -26.0 or z > 116.0:
		return surface
	var across := Vector2(aft.y, -aft.x)
	var q := Vector2(delta.dot(across) - drive.y * smoothstep(10.0, 132.0, z), z)
	if absf(q.x) > 76.0:
		return surface
	var rise := _lift(q, seconds)
	var side := (_lift(q + Vector2(2, 0), seconds) - _lift(q - Vector2(2, 0), seconds)) * 0.25
	var along := (_lift(q + Vector2(0, 3), seconds) - _lift(q - Vector2(0, 3), seconds)) / 6.0
	var slope := across * side + aft * along
	var up := surface.basis.y
	up = (up / up.y - Vector3(slope.x, 0, slope.y)).normalized()
	surface.origin.y += rise
	surface.basis = Basis(Quaternion(Vector3.UP, up))
	return surface
