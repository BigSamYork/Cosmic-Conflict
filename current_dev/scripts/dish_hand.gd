extends Node3D
## Each glove has a separate wrist, thumb saddle and fourteen moving
## finger sections. The gauntlet follows the elbow independently.

const Model := preload("res://scripts/dish_model.gd")
const LEATHER := Color("#263739")
const PANEL := Color("#44595a")
const GRIP := Color("#121e23")
const SUIT := Color("#be5722")
const THREAD := Color("#a49778")
const DIGITS := [
	Vector3(0.038, 0.025, 0.018), Vector3(0.043, 0.027, 0.019),
	Vector3(0.040, 0.026, 0.018), Vector3(0.033, 0.020, 0.016),
	Vector3(0.041, 0.030, 0.0),
]
var wrist := Node3D.new()
var _arm := Node3D.new()
var _joints: Array[Node3D] = []
var _support := false
var _side := 1.0

func build(left: bool, paint: Material, tray := false) -> void:
	_support = left or tray
	_side = -1.0 if left else 1.0
	name = "PlateHand" if left else "SpongeHand"
	add_child(wrist)
	add_child(_arm)
	_gauntlet(paint)
	var palm := Model.new()
	palm.sleeve(PackedVector3Array([
		Vector3(0.004,0.005,-0.093), Vector3(0.033,0.014,-0.084), Vector3(0.043,0.019,-0.071),
		Vector3(0.044,0.021,-0.054), Vector3(0.041,0.023,-0.035), Vector3(0.036,0.023,-0.012),
		Vector3(0.034,0.021,0.017), Vector3(0.029,0.017,0.024),
	]), LEATHER)
	palm.oval(Vector3(-0.025 * _side,-0.008,-0.037), Vector3(0.022,0.019,0.032), LEATHER, Model.CLOTH)
	if _support:
		palm.oval(Vector3(-0.032 * _side,0.006,-0.032),Vector3(0.015,0.019,0.024),LEATHER,Model.CLOTH)
	palm.oval(Vector3(0.003 * _side,0.015,-0.043),Vector3(0.034,0.008,0.029), PANEL, Model.CLOTH)
	palm.box(Vector3(0,0.022,-0.042),Vector3(0.051,0.006,0.036),GRIP,0.0027)
	for i in 3:
		palm.box(Vector3(0,0.026,-0.052 + 0.009 * i),Vector3(0.041 - i * 0.003,0.003,0.005),
			Model.COPPER if i == 0 else PANEL,0.0012)
	for side in [-1,1]:
		palm.cable(PackedVector3Array([
			Vector3(0.024 * side,0.016,-0.01), Vector3(0.030 * side,0.016,-0.028),
			Vector3(0.034 * side,0.015,-0.057), Vector3(0.032 * side,0.014,-0.069),
		]), 0.00078, THREAD)
	for finger in DIGITS.size():
		var thumb := finger == 4
		var x := (finger - 1.5) * 0.0203 * _side
		var z: float = [-0.077, -0.081, -0.078, -0.069, -0.034][finger]
		var start := Vector3(-0.035 * _side, -0.007, z) if thumb else Vector3(x, -0.002, z)
		if thumb and _support:
			start = Vector3(-0.034 * _side,0.012,-0.027)
		var radius: float = [0.0104, 0.0107, 0.0102, 0.0092, 0.0132][finger]
		if not thumb:
			palm.oval(start + Vector3.UP * 0.011, Vector3(0.010,0.008,0.014), GRIP, Model.FRAME)
			palm.oval(start + Vector3.UP * 0.015, Vector3(0.008,0.005,0.010), PANEL, Model.CLOTH)
		var parent := wrist
		for joint in (2 if thumb else 3):
			var length: float = DIGITS[finger][joint]
			var segment := Node3D.new()
			parent.add_child(segment)
			segment.position = start
			_joints.append(segment)
			_finger(paint, segment, radius, length, joint == (1 if thumb else 2))
			parent = segment
			start = Vector3.FORWARD * length
			radius *= 0.93
	palm.mount(wrist, paint, "Glove")

func _finger(paint: Material, segment: Node3D, r: float, length: float, tip: bool) -> void:
	var leather := Model.new()
	var extension := 0.0 if tip else r * 0.52
	leather.sleeve(PackedVector3Array([
		Vector3(0.0004,0.0004,-length-extension), Vector3(r * 0.76,r * 0.74,-length-extension + r * 0.27),
		Vector3(r * 0.94,r * 0.91,-length * 0.69), Vector3(r,r,-length * 0.33),
		Vector3(r * 0.98,r * 1.01,0.0), Vector3(r * 0.65,r * 0.72,r * 0.53),
	]), GRIP if tip else LEATHER, Model.CLOTH, 12)
	leather.oval(Vector3(0,r * 0.77,-length * 0.54),Vector3(r * 0.78,r * 0.35,length * 0.34),
		PANEL, Model.CLOTH)
	if not tip:
		for i in 2:
			leather.hoop(Vector3.FORWARD * (0.002 + 0.003 * i), Vector3.FORWARD, r, 0.00115, GRIP, Model.FRAME, 12, 5)
	leather.mount(segment, paint, "Finger")

func _gauntlet(paint: Material) -> void:
	var arm := Model.new()
	var shape := PackedVector3Array([Vector3(0.038,0.032,0.035),Vector3(0.052,0.043,0.072)])
	for i in 14:
		var r := 0.052 + 0.0013 * i + sin(4.5 * i) * (0.004 - i * 0.00017)
		shape.append(Vector3(r, r * 0.91, 0.080 + 0.022 * i))
	arm.sleeve(shape, SUIT, Model.CLOTH, 24)
	for band in [0.004, 0.013, 0.022]:
		arm.hoop(Vector3.BACK * band, Vector3.BACK, 0.034, 0.005, GRIP, Model.FRAME)
	arm.rod(Vector3.BACK * 0.022, Vector3.BACK * 0.082, 0.043, GRIP, Model.FRAME, 28, 0.054)
	arm.rod(Vector3.BACK * 0.026, Vector3.BACK * 0.06, 0.047, Model.COPPER, Model.STEEL, 32, 0.052)
	for i in 18:
		var b := Basis(Vector3.BACK, TAU * i / 18)
		arm.box(b.y * 0.049 + Vector3.BACK * 0.044, Vector3(0.006,0.005,0.022),Model.BRASS,0.001,b,Model.STEEL)
	arm.hoop(Vector3.BACK * 0.067, Vector3.BACK, 0.052, 0.0025, Model.MINT, Model.LIGHT, 32)
	arm.hoop(Vector3.BACK * 0.076, Vector3.BACK, 0.053, 0.004, GRIP, Model.FRAME, 32)
	arm.box(Vector3(0,0.047,0.063), Vector3(0.052,0.014,0.059),GRIP,0.004)
	arm.box(Vector3(0,0.055,0.064), Vector3(0.043,0.005,0.047),Model.BRASS,0.002)
	arm.box(Vector3(0,0.058,0.064), Vector3(0.037,0.003,0.041),GRIP,0.001)
	for i in 4:
		arm.box(Vector3(-0.011 + i * 0.007,0.060,0.064), Vector3(0.004,0.002,0.024),
			Model.MINT if i < 3 else Model.IRON,0.0007,Basis.IDENTITY,Model.LIGHT)
	arm.mount(_arm, paint, "PressureCuff")

func pose(at: Transform3D, grip: float, elbow := Vector3.INF) -> void:
	wrist.transform = at
	if not elbow.is_finite():
		elbow = Vector3(0.325 * _side, 0.982, 0.49)
	var toward := at.origin.direction_to(elbow)
	_arm.transform = Transform3D(Basis.looking_at(-toward, at.basis.y), at.origin)
	for i in 4:
		var spread := (i - 1.5) * _side
		var curl := 0.15 + 0.023 * i
		_joints[i * 3].rotation = Vector3(-curl + grip * (0.14 if _support else 0.04), -spread * (0.093 - grip * 0.054), 0)
		_joints[i * 3 + 1].rotation.x = lerpf(-0.34, 0.20 if _support else -0.17, grip)
		_joints[i * 3 + 2].rotation.x = lerpf(-0.24, 0.15 if _support else -0.34, grip)
	_joints[12].rotation = Vector3(lerpf(-0.18, 0.95 if _support else -0.36, grip), _side * (0.74 - 0.38 * grip), _side * 0.20)
	_joints[13].rotation = Vector3(-0.35 - (0.35 * grip if _support else 0.0), -_side * (0.26 + 0.21 * grip), 0.0)
