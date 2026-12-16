class_name WebNode
extends RangeTarget

signal disabled

const Art := preload("res://scripts/industrial_art.gd")
const Discharge := preload("res://scripts/discharge_art.gd")
const PORT := Vector3.FORWARD * 1.086
const CLEARANCE := 1.5
const RED := Color("#fa3447")
const AMBER := Color("#ffae38")
var lens: MeshInstance3D

func _ready() -> void:
	collision_layer = 2
	collision_mask = 0
	armor = 2
	# Each gimbal faces the opposite node, on the existing collision axis.
	basis = Basis.looking_at(Vector3.LEFT if position.x > 0.0 else Vector3.RIGHT)
	add_child(_gimbal())
	lens = Discharge.glow(AMBER, 1.47, 0.069)
	lens.position = PORT
	add_child(lens)
	var collider := CollisionShape3D.new()
	var shape := SphereShape3D.new()
	shape.radius = CLEARANCE
	collider.shape = shape
	add_child(collider)

static func _gimbal() -> Node3D:
	var cached := VectorArt.cached_model("web_gimbal")
	if cached != null:
		return cached
	var art := Art.new()
	var axis := Vector3.FORWARD
	# A rear collector carries the opposed bearings and the inner optical
	# barrel. All parts, including the protective shroud, fit the sphere.
	art.rod(axis * -1.033, axis * -0.81, 0.51, Art.IRON, Art.STEEL, 14, 0.819)
	art.rod(axis * -0.82, axis * 0.26, 0.819, Color("#80434a"), Art.PAINT, 12, 0.74)
	art.rod(axis * -0.78, axis * -0.597, 0.87, Art.SEAL, Art.FRAME, 14)
	art.rod(axis * -0.61, axis * -0.53, 0.89, Art.ALLOY, Art.STEEL, 14)
	art.rod(axis * 0.24, axis * 0.66, 0.773, Art.IRON, Art.STEEL, 16, 0.577)
	for i in 8:
		var frame := Basis(Vector3.BACK, i * PI / 4)
		var origin := frame.y * 0.799 + Vector3.BACK * 0.19
		art.box(origin, Vector3(0.374, 0.166, 0.655), Art.IRON, 0.056, frame, Art.STEEL)
		art.box(origin + frame.y * 0.08, Vector3(0.219, 0.041, 0.481), Art.SEAL, 0.012, frame, Art.FRAME)
		for j in 4:
			var fin := origin + frame.y * 0.101 + axis * (j - 1.5) * 0.104
			art.box(fin, Vector3(0.189, 0.042, 0.051), Color("#697278"), 0.008, frame, Art.STEEL)
	for side: float in [-1.0, 1.0]:
		var n := Vector3.UP * side
		art.rod(n * 0.55, n * 1.23, 0.361, Art.SEAL, Art.FRAME, 16)
		art.rod(n * 0.94, n * 1.197, 0.532, Color("#59636a"), Art.STEEL, 16, 0.475)
		art.hoop(n * 1.072, n, 0.484, 0.041, Art.ALLOY, Art.STEEL, 18)
		for j in 8:
			var bolt := n * 1.19 + Vector3.RIGHT.rotated(n, j * PI * 0.25) * 0.382
			art.rod(bolt, bolt + n * 0.046, 0.046, Art.ALLOY, Art.STEEL, 6)
		art.rod(n * 1.194, n * 1.26, 0.287, Art.IRON, Art.STEEL, 8)
		var root := n * 1.049
		var bend := n * 0.607 + Vector3.BACK * 1.049
		art.rail(root + Vector3.BACK * 0.53, bend, Vector2(0.378, 0.231), Art.IRON, Art.STEEL, 0.054)
		art.box(bend, Vector3(0.423, 0.208, 0.226), Art.IRON, 0.052, Basis.IDENTITY, Art.STEEL)
		art.rail(bend, Vector3.BACK * 1.061, Vector2(0.334, 0.167), Art.IRON, Art.STEEL, 0.041)
		art.box(root + Vector3.BACK * 0.321, Vector3(0.48, 0.27, 0.81), Color("#8a4544"), 0.079)
		var at := Vector3.RIGHT * side * 0.823 + Vector3.BACK * 0.14
		art.box(at, Vector3(0.296, 0.473, 0.84), Art.IRON, 0.057, Basis.IDENTITY, Art.STEEL)
		art.box(at + Vector3.RIGHT * side * 0.139, Vector3(0.061, 0.274, 0.535), Art.SEAL, 0.016)
		for j in 4:
			var diode := at + Vector3.RIGHT * side * 0.175 + axis * (j - 1.5) * 0.103
			art.box(diode, Vector3(0.039, 0.127, 0.089), Color("#438ba1"), 0.009, Basis.IDENTITY, Art.LIGHT)
		for y: float in [-0.152, 0.152]:
			var port := at + Vector3(side * 0.078, y, 0.377)
			var socket := Vector3(side * 0.244, y, 1.008)
			art.cable(PackedVector3Array([port, port + Vector3.BACK * 0.14,
				Vector3(side * 0.596, y, 0.924), socket]), 0.043, Color("#90715a"), Art.STEEL, 8)
			art.rod(socket - axis * 0.047, socket + axis * 0.106, 0.083, Art.IRON, Art.STEEL, 8)
	art.rod(axis * 0.61, axis * 0.954, 0.589, Art.SEAL, Art.FRAME, 20, 0.489)
	for i in 3:
		art.hoop(axis * (0.663 + 0.104 * i), axis, 0.569 - i * 0.028, 0.041, Color("#868e95"), Art.STEEL, 24)
	art.rod(axis * 0.935, axis * 1.007, 0.466, Color("#522126"), Art.GLASS, 20, 0.377)
	art.oval(axis * 0.989, Vector3(0.339, 0.339, 0.057), Color("#8f2722"), Art.GLASS, Basis.IDENTITY, 18, 8)
	art.hoop(axis * 1.033, axis, 0.437, 0.085, Art.IRON, Art.STEEL, 24)
	art.hoop(axis * 1.031, axis, 0.281, 0.025, Color("#a82f21"), Art.LIGHT, 22)
	art.rod(axis * 1.035, axis * 1.064, 0.209, Art.SEAL, Art.FRAME, 16, 0.171)
	art.oval(axis * 1.059, Vector3(0.137, 0.137, 0.024), Color("#ff6e39"), Art.LIGHT, Basis.IDENTITY, 16, 6)
	for i in 12:
		var frame := Basis(Vector3.BACK, i * TAU / 12)
		var collar := frame.x * 0.432 + axis * 1.10
		art.box(collar, Vector3(0.096, 0.126, 0.065), Color("#646e77"), 0.019, frame, Art.STEEL)
		art.rod(collar + axis * 0.031, collar + axis * 0.042, 0.027, Art.SEAL, Art.FRAME, 6)
	return VectorArt.remember_model("web_gimbal", art.build())

func illuminate(time: float, armed: bool) -> void:
	var material := lens.material_override as ShaderMaterial
	material.set_shader_parameter(&"hue", Discharge.linear(RED if armed else AMBER))
	var gain := 1.52 if armed else 0.70 + 0.58 * pow(0.5 + 0.5 * cos(16.0 * time), 2.0)
	Discharge.drive(lens, time, gain)

func animate(_time: float) -> void:
	pass

func receive_hit(damage: int = 1) -> bool:
	if super.receive_hit(damage):
		disabled.emit()
		return true
	return false
