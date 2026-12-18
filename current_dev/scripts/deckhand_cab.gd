extends Node3D
## Camera-relative operator station. The left palm follows the bridge
## drive, the right follows the winch lever through its complete stroke.

const Job := preload("res://scripts/deckhand_rules.gd")
const Kit := preload("res://scripts/deckhand_fittings.gd")
const Glove := preload("res://scripts/dish_hand.gd")
var _hands: Array[Glove] = []
var _levers: Array[MeshInstance3D] = []

func build(metal: Material) -> void:
	var h := IndustrialArt.new()
	var panel := Vector3(0, -0.596, -1.085)
	h.box(panel, Vector3(3.36, 0.327, 0.152), Kit.BLACK, 0.037)
	h.box(panel + Vector3.UP * 0.143, Vector3(3.11, 0.032, 0.19), Kit.IRON, 0.008)
	h.box(panel + Vector3(0, 0.151, 0.095), Vector3(2.64, 0.009, 0.004), Kit.STEEL, 0, Basis.IDENTITY, Kit.METAL)
	h.box(Vector3(0, -0.547, -0.999), Vector3(0.891, 0.216, 0.093), Kit.IRON, 0.022)
	h.box(Vector3(0, -0.546, -0.977), Vector3(0.853, 0.182, 0.075), Kit.BLACK, 0.018)
	for side: float in [-1, 1]:
		# Raked window mullions with a grab handle and hazard tape.
		var sill := Vector3(side * 0.878, -0.445, -0.997)
		var crown := Vector3(side * 1.09, 0.624, -1.053)
		h.rail(sill, crown, Vector2(0.095, 0.092), Kit.BLACK, Kit.METAL, 0.017)
		var seam := Vector3(side * -0.048, 0, 0)
		h.rail(sill + seam, crown + seam, Vector2(0.018, 0.074), Kit.IRON, Kit.METAL, 0.004)
		for k in 12:
			var p := sill.lerp(crown, 0.05 + k * 0.078)
			h.rod(p, p + Vector3.BACK * 0.052, 0.011, Kit.STEEL, Kit.METAL, 6)
		var base := Vector3(side * 0.799, -0.432, -0.976)
		h.box(base, Vector3(0.29, 0.089, 0.087), Kit.BLACK, 0.016)
		for k in 8:
			var key := base + Vector3(0.031 * (k - 3.5), 0.008, 0.044)
			h.box(key, Vector3(0.021, 0.014, 0.011), Kit.COLD if k < 6 else Kit.HOT, 0.002, Basis.IDENTITY, Kit.LIGHT)
		var stand := Vector3(0.536 * side, -0.557, -0.956)
		h.box(stand, Vector3(0.178, 0.281, 0.265), Kit.IRON, 0.038)
		h.box(stand + Vector3.UP * 0.127, Vector3(0.145, 0.034, 0.20), Kit.BLACK, 0.014)
		for k in 3:
			h.box(stand + Vector3((k - 1) * 0.032, 0.074, 0.136), Vector3(0.012, 0.051, 0.005), Kit.AMBER)
		var lever := IndustrialArt.new()
		lever.rod(Vector3.DOWN * 0.171, Vector3.ZERO, 0.022, Kit.STEEL)
		lever.oval(Vector3.ZERO, Vector3(0.066, 0.038, 0.063), Kit.BLACK, IndustrialArt.FRAME, Basis.IDENTITY, 16)
		lever.hoop(Vector3.UP * 0.006, Vector3.UP, 0.048, 0.009, Kit.AMBER)
		var handle := lever.instance(metal)
		add_child(handle)
		_levers.append(handle)
		var hand := Glove.new()
		add_child(hand)
		hand.build(side < 0, metal)
		_hands.append(hand)
	add_child(h.instance(metal))
	var lamp := OmniLight3D.new()
	lamp.light_color = Color("#8fcde9")
	lamp.light_energy = 0.42
	lamp.omni_range = 1.1
	lamp.position = Vector3(0.0, 0.035, -0.56)
	add_child(lamp)

func update_controls(job: Job, reduced: bool) -> void:
	var axis := job.velocity / 2.6
	for index in 2:
		var side := 2.0 * index - 1.0
		var control := axis if index == 0 else Vector2(0, -sin(PI * job.progress()))
		var displacement := Vector3(control.x * 0.022, 0.0, control.y * 0.049)
		var handle := Vector3(side * 0.414, -0.363, -0.814) + (Vector3.ZERO if reduced else displacement)
		_levers[index].position = handle
		var pose := Basis(Vector3.UP, -0.338 * side) * Basis(Vector3.RIGHT, -0.22)
		var wrist := handle + pose * Vector3(0, 0.055, 0.077)
		_hands[index].pose(Transform3D(pose, wrist), 0.18 if index == 0 else 0.83, Vector3(side * 0.397, -0.495, -0.476))
