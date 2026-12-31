extends Node3D
## Counter-mounted service units. The head follows the runner and the suction
## gripper presents the correct order or draws dirty dishes into the hatch.
## Photorealistic Art-Deco PBR hospitality automatons by Atelier Solaris — Marcus Korr (Team 1).

const Job := preload("res://scripts/cantina_shift_rules.gd")
const GALLEY_BOT := "res://assets/voyagers/bar_bot_galley.glb"
const BAR_BOT := "res://assets/voyagers/bar_bot_bar.glb"
const HATCH_BOT := "res://assets/voyagers/bar_bot_hatch.glb"
const LINEN := Color("#eedfc0")
const INK := Color("#20303b")
const COPPER := Color("#bd7540")
var torso := FleetArt.model("humanoid_torso", "ground")
var head := FleetArt.model("humanoid_head", "ground")
var arms: Array[Dictionary]
var station: Vector2
var _reach := 0.0
var _gaze := 0.0
var _optics: Node3D
var _clock := 0.
var _follow := 0.
var _turn := -.3

func setup(at: Vector2, material: Material) -> void:
	station = at
	position = Vector3(at.x + 0.36, 0, -7.56)
	rotation.y = PI
	add_child(torso)
	torso.position.y = 1.14
	torso.add_child(head)
	head.position.y = 0.42
	arms = HumanoidCrew.build_arms(self)
	if _mount_glam_robot(at):
		return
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
	if preload("res://scripts/cantina_flight_kit.gd").enabled():
		_fit_service_kit(material)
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

func _mount_glam_robot(at: Vector2) -> bool:
	var path := GALLEY_BOT if at == Job.GALLEY else BAR_BOT if at == Job.BAR else HATCH_BOT
	if not ResourceLoader.exists(path):
		return false
	var packed := load(path) as PackedScene
	if not packed:
		return false
	var bot := packed.instantiate() as Node3D
	if not bot:
		return false
	# Hide legacy FleetArt block meshes while keeping torso, head, and arms hierarchy intact.
	for mesh: MeshInstance3D in find_children("*", "MeshInstance3D", true, false):
		mesh.visible = false
	_attach_part(bot, "Pedestal", self)
	_attach_part(bot, "Torso", torso)
	_attach_part(bot, "Head", head)
	_optics = Node3D.new()
	_optics.name = "Rangefinder"
	head.add_child(_optics)
	_attach_part(bot, "Optics", _optics)
	var upper := bot.find_child("Upper", true, false) as Node3D
	var piston := bot.find_child("Piston", true, false) as Node3D
	var fore := bot.find_child("Fore", true, false) as Node3D
	var hand := bot.find_child("Hand", true, false) as Node3D
	for arm in arms:
		_attach_arm_piece(upper, arm.uarm)
		_attach_arm_piece(piston, arm.piston)
		_attach_arm_piece(fore, arm.farm)
		_attach_arm_piece(hand, arm.hand)
	bot.free()
	return true

func _attach_part(bot: Node3D, part_name: String, parent: Node3D) -> void:
	var node := bot.find_child(part_name, true, false) as Node3D
	if not node:
		return
	node.owner = null
	node.reparent(parent, false)
	node.transform = Transform3D.IDENTITY

func _attach_arm_piece(template: Node3D, parent: Node3D) -> void:
	if not template or not parent:
		return
	var copy := template.duplicate() as Node3D
	copy.transform = Transform3D.IDENTITY
	parent.add_child(copy)

func _fit_service_kit(material: Material) -> void:
	# Recess the old welding strip behind a split brass binocular housing.
	var mask := IndustrialArt.new()
	var eyes := IndustrialArt.new()
	var bib := IndustrialArt.new()
	var trim := LINEN if station == Job.GALLEY else Color("#b44c36") if station == Job.BAR else Color("#337677")
	mask.box(Vector3(0, .17, -.152), Vector3(.212, .081, .029), INK, .012)
	for side: float in [-1., 1.]:
		var socket := Vector3(.048 * side, .17, -.165)
		mask.rod(socket, socket + Vector3.FORWARD * .016, .041, COPPER, mask.STEEL, 16)
		mask.rod(socket, socket + Vector3.FORWARD * .019, .033, INK, mask.GLASS, 16)
		eyes.hoop(socket + Vector3.FORWARD * .021, Vector3.FORWARD, .019, .004, Color("#76e9d7"), eyes.LIGHT, 14, 5)
		eyes.oval(socket + Vector3(.004, .006, -.023), Vector3.ONE * .007, LINEN, eyes.SIGNAL)
		mask.rail(socket + Vector3(side * .049, .041, .032), socket + Vector3(-side * .034, .044, .01),
			Vector2(.024, .014), trim, mask.FRAME, .004)
		bib.rail(Vector3(side * .161, .375, -.103), Vector3(side * .095, .253, -.183),
			Vector2(.045, .021), trim, bib.FRAME, .004)
		bib.rod(Vector3(side * .097, .249, -.182), Vector3(side * .097, .249, -.192), .012, COPPER, bib.STEEL, 8)
		bib.cable([Vector3(side * .187, .33, -.088), Vector3(side * .188, .15, -.122),
			Vector3(side * .116, .068, -.122)], .008, COPPER)
	for i in range(-2, 3):
		mask.box(Vector3(.022 * i, .096, -.13), Vector3(.014, .027, .025), INK, .004)
	bib.box(Vector3(0, .105, -.145), Vector3(.244, .10, .035), trim, .012)
	bib.box(Vector3(0, .14, -.163), Vector3(.222, .012, .015), COPPER, .003)
	torso.add_child(bib.instance(material))
	head.add_child(mask.instance(material))
	_optics = Node3D.new()
	_optics.name = "Rangefinder"
	head.add_child(_optics)
	_optics.add_child(eyes.instance(material))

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
	var assist := 0.
	if _optics and not reduced:
		_clock += delta
		var idle := sin(_clock * (1.45 if hatch else 1.17) + station.x)
		var mark := lerpf(-.3 + .12 * idle, angle, near)
		# Eyes lead; the head eases into the cue. The free hand sweeps
		# the pass slightly after the pressure seal has taken the load.
		_turn = lerpf(_turn, mark, 1. - exp(-delta * 6.5))
		_follow = lerpf(_follow, extension, 1. - exp(-delta * 6.))
		var lag := extension - _follow
		_optics.position = Vector3(clampf(_turn - mark, -.55, .55) * .013, .005 * (near - _gaze), 0)
		head.rotation.y = _turn - torso.rotation.y
		head.rotation.x += -.14 * lag + .033 * idle * (1. - _gaze)
		head.rotation.z = .075 * lag + idle * .024
		torso.position.y = 1.14 + .006 * idle - .016 * lag
		assist = _follow * (1. if hatch else .67 if station == Job.GALLEY else .43)
	for arm in arms:
		var side: float = arm.side
		var shoulder := torso.transform * Vector3(0.275 * side, 0.32, 0)
		var palm := Vector3(side * 0.285, 1.142, -0.42)
		if side > 0:
			var gap := 0.102 if station == Job.BAR else 0.151
			palm = palm.lerp(dish + Vector3(0.08 if hatch else 0.0, 0.078, gap), extension)
		elif assist > 0.:
			palm += Vector3(.18, .11, -.23 if hatch else -.12) * assist
		var tilt := lerpf(-1.19, 0.0, extension if side > 0.0 else 0.0)
		if side < 0.:
			tilt += .74 * assist
		HumanoidCrew.pose_arm(arm, shoulder, palm, Vector3.FORWARD.rotated(Vector3.RIGHT, tilt),
			Vector3(side * 0.65, -0.16, 0.16), 0.0)
