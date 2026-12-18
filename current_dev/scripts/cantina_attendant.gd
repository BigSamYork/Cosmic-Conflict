extends Node3D
## Counter-mounted service units. The head follows the runner and the suction
## gripper presents the correct order or draws dirty dishes into the hatch.

const Job := preload("res://scripts/cantina_shift_rules.gd")
const LINEN := Color("#eedfc0")
const INK := Color("#20303b")
const COPPER := Color("#bd7540")
var torso := FleetArt.model("humanoid_torso", "ground")
var head := FleetArt.model("humanoid_head", "ground")
var arms: Array[Dictionary]
var station: Vector2
var _reach := 0.0
var _gaze := 0.0

func setup(at: Vector2, material: Material) -> void:
	station = at
	position = Vector3(at.x + 0.36, 0, -7.56)
	rotation.y = PI
	add_child(torso)
	torso.position.y = 1.14
	torso.add_child(head)
	head.position.y = 0.42
	arms = HumanoidCrew.build_arms(self)
	for mesh: MeshInstance3D in find_children("*", "MeshInstance3D", true, false):
		mesh.material_override = material
	# The exposed palm has an inset pressure sensor and a vacuum seal.
	var valve := IndustrialArt.new()
	var center := Vector3.BACK * 0.097
	valve.hoop(center, Vector3.BACK, 0.061, 0.005, COPPER)
	valve.hoop(center, Vector3.BACK, 0.048, 0.003, Color("#7ad5e3"), valve.LIGHT)
	valve.rod(center, center + Vector3.BACK * 0.003, 0.031, INK, valve.STEEL, 18)
	for arm in arms:
		arm.hand.add_child(valve.instance(material))
	var mount := IndustrialArt.new()
	mount.rod(Vector3.UP * 0.114, Vector3.UP * 1.18, 0.11, INK)
	for height in [0.18, 0.94, 1.02, 1.11]:
		mount.hoop(Vector3.UP * height, Vector3.UP, 0.11, 0.023, COPPER)
	add_child(mount.instance(material))
	var kit := IndustrialArt.new()
	if at == Job.GALLEY:
		# Pleated cook's cap and copper hat band.
		kit.rod(Vector3.UP * 0.25, Vector3.UP * 0.36, 0.128, LINEN, kit.PAINT, 24)
		kit.hoop(Vector3.UP * 0.27, Vector3.UP, 0.128, 0.009, COPPER)
		for n in 12:
			var offset := Vector3.RIGHT.rotated(Vector3.UP, float(n) * TAU / 12.0)
			kit.rod(Vector3.UP * 0.346 + offset * 0.086, Vector3.UP * 0.426 + offset * 0.102,
				0.048, LINEN, kit.PAINT, 10, 0.059)
		kit.rod(Vector3.UP * 0.34, Vector3.UP * 0.426, 0.103, LINEN, kit.PAINT, 18)
	elif at == Job.BAR:
		for side in [-1, 1]:
			kit.rod(Vector3(0, 0.361, -0.166), Vector3(side * 0.094, 0.361, -0.166),
				0.024, Color("#aa2931"), kit.PAINT, 5, 0.052)
		kit.box(Vector3(0, 0.361, -0.187), Vector3(0.046, 0.056, 0.042), COPPER, 0.009)
		torso.add_child(kit.instance(material))
		return
	else:
		for side in [-1, 1]:
			var ear := Vector3(0.108 * side, 0.154, 0)
			var end: Vector3 = ear + Vector3.RIGHT * side * 0.038
			kit.rod(ear, end, 0.077, INK, kit.STEEL, 16)
			kit.hoop(end, Vector3.RIGHT, 0.052, 0.009, Color("#85f1fd"), kit.LIGHT)
		kit.rod(Vector3(0.132, 0.2, 0), Vector3(0.146, 0.38, 0.024), 0.006, COPPER)
		kit.oval(Vector3(0.146, 0.38, 0.024), Vector3.ONE * 0.017, Color("#85f1fd"), kit.LIGHT)
	head.add_child(kit.instance(material))

func serve(runner: Vector3, target: Vector2, order: MeshInstance3D, delta: float, reduced: bool) -> void:
	var local := transform.affine_inverse()
	var guest := local * runner
	var near := 1.0 - smoothstep(2.4, 4.6, guest.length())
	var hatch := station == Job.HATCH
	var offer := target == station and (hatch or order.visible)
	var reach := 1.0 if hatch and order.visible else (near if offer else 0.0)
	_reach = reach if reduced else move_toward(_reach, reach, delta * 3.2)
	_gaze = near if reduced else move_toward(_gaze, near, delta * 4.0)
	var extension := smoothstep(0.0, 1.0, _reach)
	if not hatch:
		order.position.z = station.y - (0.0 if reduced else 0.36 * (1.0 - extension))
	var dish := local * order.position
	var angle := clampf(atan2(-guest.x, -guest.z), -0.92, 0.92)
	torso.rotation = Vector3(-0.21 * extension, -0.09 * extension, 0)
	head.rotation = Vector3(lerpf(-0.48, -0.055, _gaze) - torso.rotation.x,
		lerpf(-0.3, angle, _gaze) - torso.rotation.y, 0.0)
	for arm in arms:
		var side: float = arm.side
		var shoulder := torso.transform * Vector3(0.275 * side, 0.32, 0)
		var palm := Vector3(side * 0.285, 1.142, -0.42)
		if side > 0:
			var gap := 0.102 if station == Job.BAR else 0.151
			palm = palm.lerp(dish + Vector3(0.08 if hatch else 0.0, 0.078, gap), extension)
		var tilt := lerpf(-1.19, 0.0, extension if side > 0.0 else 0.0)
		HumanoidCrew.pose_arm(arm, shoulder, palm, Vector3.FORWARD.rotated(Vector3.RIGHT, tilt),
			Vector3(side * 0.65, -0.16, 0.16), 0.0)
