extends Node3D
## Twin counter-rotating scrub heads, articulated boom, motor controller
## and the operator's hands. All contact points are in the floor frame.
const Rules := preload("res://scripts/hallway_rules.gd")
const Hand := preload("res://scripts/dish_hand.gd")
const Coat := preload("res://scripts/dish_model.gd")
const Trim := preload("res://scripts/hallway_concourse.gd")
const INK := Color("#102032")
const BODY := Color("#ea762d")
const STEEL := IndustrialArt.STEEL
const GLOW := IndustrialArt.LIGHT
const MINT := Color("#55f5d0")
const METAL := Color("#829da6")
const WHITE := Color("#faf0cb")
const GRIP := Color("#263644")
var _arm := Node3D.new()
var _pads: Array[Node3D] = []
var _power := Node3D.new()
var _meter: Array[Node3D] = []
var _suds := MultiMesh.new()
var _rotation := 0.0
var _speed := 0.0

func build(surface: Material) -> void:
	var base := Node3D.new()
	add_child(base)
	base.position.z = -Rules.BOOM
	StageArt.shadow(base, Vector3.ZERO, Vector2(0.73, 0.48), 0.87)
	var case := IndustrialArt.new()
	var paint := Coat.finish()
	var arm := IndustrialArt.new()
	add_child(_arm)
	add_child(_power)
	for side: float in [-1, 1]:
		_rotor(base, side, surface)
		_cowl(case, side)
		_handle(arm, side, paint)
	case.box(Vector3(0, 0.141, 0.006), Vector3(0.45, 0.128, 0.39), BODY, 0.035)
	case.box(Vector3(0, 0.218, 0.013), Vector3(0.246, 0.091, 0.288), INK, 0.022)
	case.box(Vector3(0, 0.263, -0.054), Vector3(0.201, 0.012, 0.114), METAL, 0.004, Basis.IDENTITY, STEEL)
	for j in 5:
		case.box(Vector3(0, 0.273, -0.098 + j * 0.022), Vector3(0.153, 0.009, 0.008), GRIP)
	case.rod(Vector3(-0.143, 0.226, 0.111), Vector3(0.143, 0.226, 0.111), 0.072, METAL)
	base.add_child(case.instance(surface))
	var lamp := IndustrialArt.new()
	lamp.box(Vector3(0, 0.278, -Rules.BOOM + 0.034), Vector3(0.16, 0.019, 0.039), MINT, 0.007, Basis.IDENTITY, GLOW)
	_power.add_child(lamp.instance(surface))
	_arm.add_child(arm.instance(surface))
	_control_box(surface)
	var bead := IndustrialArt.new()
	bead.oval(Vector3.ZERO, Vector3.ONE, Color("#ccf0ef"), bead.GLASS, Basis.IDENTITY, 7, 4)
	_suds.transform_format = MultiMesh.TRANSFORM_3D
	_suds.mesh = bead.mesh()
	_suds.instance_count = 46
	_suds.visible_instance_count = 0
	_suds.custom_aabb = AABB(Vector3(-0.72, 0.0, -0.5), Vector3(1.44, 0.28, 1.0))
	var spray := MultiMeshInstance3D.new()
	spray.multimesh = _suds
	spray.material_override = surface
	spray.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	base.add_child(spray)

func _rotor(base: Node3D, side: float, surface: Material) -> void:
	var hub := Node3D.new()
	hub.position.x = side * Rules.HUB
	_pads.append(hub)
	base.add_child(hub)
	var pad := IndustrialArt.new()
	pad.rod(Vector3.UP * 0.008, Vector3.UP * 0.061, 0.217, GRIP, pad.FRAME, 32)
	for i in 34:
		var rot := Basis(Vector3.UP, i * TAU / 34)
		var at := rot.z * 0.218
		pad.rod(at + rot.z * 0.008, at + Vector3.UP * 0.05, 0.016, MINT if i % 6 == 0 else METAL, pad.PAINT, 5)
		if i % 2 == 0:
			pad.box(rot.z * 0.134 + Vector3.UP * 0.192, Vector3(0.019, 0.013, 0.029), WHITE if i % 4 else MINT, 0.003, rot)
	hub.add_child(pad.instance(surface))

func _cowl(h: IndustrialArt, side: float) -> void:
	var rim := Vector3.RIGHT * side * Rules.HUB
	h.rod(rim + Vector3.UP * 0.044, rim + Vector3.UP * 0.096, 0.224, INK, h.FRAME, 36)
	h.hoop(rim + Vector3.UP * 0.08, Vector3.UP, 0.213, 0.011, METAL, STEEL, 36)
	h.rod(rim + Vector3.UP * 0.093, rim + Vector3.UP * 0.159, 0.213, BODY, h.PAINT, 36, 0.18)
	h.hoop(rim + Vector3.UP * 0.158, Vector3.UP, 0.17, 0.013, WHITE, h.PAINT, 36)
	h.rod(rim + Vector3.UP * 0.161, rim + Vector3.UP * 0.188, 0.158, INK, h.FRAME, 36)
	h.rod(rim + Vector3.UP * 0.187, rim + Vector3.UP * 0.226, 0.108, BODY, h.PAINT, 32, 0.095)
	h.hoop(rim + Vector3.UP * 0.228, Vector3.UP, 0.073, 0.008, METAL, STEEL, 32)
	h.rod(rim + Vector3.UP * 0.224, rim + Vector3.UP * 0.24, 0.051, INK, h.FRAME, 8)
	for n in 4:
		var bolt := rim + Vector3.RIGHT.rotated(Vector3.UP, PI / 4 + n * PI / 2) * 0.082
		h.rod(bolt + Vector3.UP * 0.222, bolt + Vector3.UP * 0.232, 0.008, METAL, STEEL, 7)
	var tyre := rim + Vector3(-0.064 * side, 0.077, 0.228)
	h.rod(tyre - Vector3.RIGHT * 0.03, tyre + Vector3.RIGHT * 0.03, 0.077, INK, h.FRAME, 24)
	h.rod(tyre, tyre + Vector3.RIGHT * side * 0.036, 0.044, METAL)
	h.rod(rim + Vector3(0.143 * side, 0.104, -0.129), rim + Vector3(0.196 * side, 0.076, -0.196), 0.023, METAL)

func _handle(arm: IndustrialArt, side: float, paint: Material) -> void:
	var lower := Vector3(side * 0.052, 0.23, 0.116 - Rules.BOOM)
	var upper := Vector3(side * 0.09, 0.916, -0.436)
	arm.rod(lower, upper, 0.022, METAL, STEEL, 16)
	arm.rod(lower.lerp(upper, 0.23), lower.lerp(upper, 0.61), 0.027, BODY, arm.PAINT, 16)
	for j in [0.08, 0.22, 0.60, 0.915]:
		arm.rod(lower.lerp(upper, j), lower.lerp(upper, j + 0.024), 0.031, GRIP)
	var clips := PackedVector3Array([Vector3(side * 0.207, 0.177, -1.36),
		Vector3(side * 0.18, 0.328, -1.29), Vector3(side * 0.108, 0.421, -1.21),
		Vector3(side * 0.079, 0.554, -0.97), Vector3(side * 0.047, 0.744, -0.68), upper])
	arm.cable(clips, 0.01, INK)
	arm.rod(upper, Vector3(side * 0.174, 0.925, -0.389), 0.029, BODY, arm.PAINT, 14)
	arm.rod(upper, upper - Vector3.UP * 0.058, 0.024, GRIP, arm.FRAME, 12)
	arm.rod(upper.lerp(Vector3(side * 0.174, 0.925, -0.389), 0.64), Vector3(side * 0.154, 0.924, -0.396), 0.031, METAL)
	var bar := Vector3(0.179 * side, 0.924, -0.393)
	arm.rod(bar, bar + Vector3.RIGHT * side * 0.153, 0.024, GRIP, arm.FRAME, 16)
	for j in 15:
		arm.hoop(bar + Vector3.RIGHT * side * (0.016 + j * 0.009), Vector3.RIGHT, 0.023, 0.002, INK, arm.PAINT, 12, 4)
	arm.rod(bar + Vector3.RIGHT * side * 0.137, bar + Vector3.RIGHT * side * 0.155, 0.029, BODY, arm.PAINT, 16)
	var hand := Hand.new()
	_arm.add_child(hand)
	hand.build(side < 0, paint)
	var wrist := Vector3(side * 0.249, 0.974, -0.315)
	hand.pose(Transform3D(Basis.from_euler(Vector3(-0.27, side * 0.086, 0)), wrist), 0.0 if side < 0 else 0.85,
		Vector3(side * 0.373, 0.854, 0.037))

func _control_box(surface: Material) -> void:
	var pane := Node3D.new()
	_arm.add_child(pane)
	pane.position = Vector3(0.0, 0.887, -0.421)
	pane.scale = Vector3.ONE * 0.74
	pane.rotation.x = 0.72
	var h := IndustrialArt.new()
	h.box(Vector3.ZERO, Vector3(0.286, 0.068, 0.147), BODY, 0.014)
	h.box(Vector3(0, 0.035, 0.0), Vector3(0.269, 0.025, 0.126), INK, 0.009)
	h.box(Vector3(0, 0.048, 0.023), Vector3(0.206, 0.006, 0.043), GRIP, 0.002)
	for i in 10:
		h.box(Vector3(-0.089 + 0.0198 * i, 0.051, 0.023), Vector3(0.015, 0.001, 0.028), METAL.darkened(0.58))
	for x in [-1, 1]:
		for z in [-1, 1]:
			var pin := Vector3(0.117 * x, 0.047, 0.042 * z)
			h.rod(pin, pin + Vector3.UP * 0.003, 0.006, METAL, STEEL, 8)
	pane.add_child(h.instance(surface))
	var label := Trim.new().label(pane, Vector3(0, 0.052, -0.023), 0.0, "MOTOR HEAT", WHITE, 0.028)
	label.rotation.x = -PI * 0.5
	for i in 10:
		var slot := IndustrialArt.new()
		var tint := MINT if i < 6 else Color("#ffb142") if i < 8 else Color("#ff4d26")
		slot.box(Vector3(-0.089 + 0.0198 * i, 0.052, 0.023), Vector3(0.015, 0.003, 0.028), tint, 0.001, Basis.IDENTITY, GLOW)
		var segment := slot.instance(surface)
		_meter.append(segment)
		pane.add_child(segment)

func refresh(job: Rules, delta: float, reduced: bool) -> void:
	position = Vector3(job.position.x, 0, job.position.y)
	rotation.y = -job.yaw
	_speed = move_toward(_speed, 1.0 if job.running else 0.0, delta * 6.0)
	_rotation += _speed * delta * (2.9 if reduced else 11.3)
	_pads[0].rotation.y = _rotation
	_pads[1].rotation.y = -_rotation
	_power.visible = job.running
	_arm.position.y = 0.0 if reduced else 0.0026 * _speed * sin(job.elapsed * 37)
	for i in _meter.size():
		_meter[i].visible = i < ceili(job.heat * _meter.size())
	var count := 0 if reduced or _speed < 0.06 else _suds.instance_count
	_suds.visible_instance_count = count
	for i in count:
		var f := fposmod(job.elapsed * 2.54 + i * 0.6645, 1.0)
		var heading := (fposmod(i * 0.327, 1.0) - 0.5) * 3.82 + f * 0.8
		var side := 1.0 if i % 2 else -1.0
		var rim := Vector3(cos(heading) * side, 0, sin(heading))
		var pos := Vector3(Rules.HUB * side, 0.012, 0) + rim * (0.197 + f * 0.16)
		pos.y += 0.046 * sin(PI * f) * _speed
		var radius := (0.007 + 0.009 * fposmod(i * 0.238, 1.0)) * _speed * (1.0 - f * f)
		_suds.set_instance_transform(i, Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * radius), pos))
