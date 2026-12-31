extends Node3D
## A local regular, facing -Z. The route owns the feet and timing. The
## reaction only changes the pose, never a collision point or a job result.

enum Role { RIGGER, REEF, DRIFTER, GUARD, AUTOMATON, ENVOY, MEDIC }
const Voyager := preload("res://scripts/voyager_registry.gd")
const CAST := [Role.RIGGER, Role.REEF, Role.AUTOMATON, Role.DRIFTER, Role.MEDIC, Role.GUARD, Role.ENVOY]
const COATS := [Color("#e17b2d"), Color("#226170"), Color("#905038"), Color("#a52f32"),
	Color("#698057"), Color("#593964"), Color("#dfddc7")]
const TRIMS := [Color("#ffd778"), Color("#b5dcba"), Color("#dcb778"), Color("#c9b5a2"),
	Color("#d09553"), Color("#deac5a"), Color("#158092")]
const SIZES := [Vector3(1.06, 0.97, 1.02), Vector3(0.91, 1.034, 0.95), Vector3(0.98, 1.0, 1.0),
	Vector3(1.15, 1.06, 1.09), Vector3(1.04, 0.91, 0.98), Vector3(0.91, 1.07, 0.96), Vector3(0.98, 0.975, 0.97)]
const INK := Color("#172433")
const RUBBER := Color("#202331")
const VISOR := Color("#112532")
const BRASS := Color("#c79459")
const MINT := Color("#6df9e3")
const LEATHER := 0.74
const SHOULDER := Vector3(0.232, 0.445, 0)
const THIGH := 0.428
const SHIN := 0.407
const HIP_HEIGHT := 0.913
const ANKLE_HEIGHT := 0.101
const UPPER_ARM := 0.298
const FOREARM := 0.262

var hips := Node3D.new()
var chest := Node3D.new()
var head := Node3D.new()
var legs: Array[Node3D] = []
var knees: Array[Node3D] = []
var feet: Array[Node3D] = []
var arms: Array[Node3D] = []
var elbows: Array[Node3D] = []
var palms: Array[Node3D] = []
var fingers: Array[Node3D] = []
var tips: Array[Node3D] = []
var brows: Array[Node3D] = []
var _role: int
var _coat: Color
var _trim: Color
var _turn := 0.0
var _turning := false
var _foot_reach := 0.33
var _hip_dip := 0.052
var _jacket: MeshInstance3D
var visitor: Voyager
var _flaps: Array[Node3D] = []
var _leading_digits: Node3D
var _chart_pad := Vector3.ZERO
static var _trace_grip := Basis(Vector3.UP, -.69) * Basis(Vector3.BACK, .69) * Basis(Vector3.RIGHT, -.14)
var _lips: MeshInstance3D
var _radio: StandardMaterial3D
var _film := preload("res://scripts/cantina_flight_kit.gd").enabled()
var _sight: Node3D
var _speech := 0.
var _stress := 0.
var _release := 0.
var _clock := 0.

func setup(index: int, material: Material, traveller := 0) -> void:
	_role = CAST[index % CAST.size()]
	name = Role.keys()[_role].capitalize()
	_coat = COATS[_role]
	_trim = TRIMS[_role]
	add_child(hips)
	hips.add_child(chest)
	chest.add_child(head)
	head.position = Vector3(0, 0.60 if _role in [Role.REEF, Role.ENVOY] else 0.57, -0.007)
	if traveller:
		name = "Voyager%02d" % traveller
		visitor = Voyager.new(traveller)
		head.position = Vector3.UP * .57
		_jacket = visitor.mount("Chest", chest)
		visitor.mount("Head", head)
		visitor.mount_walker_hood(chest, head)
	else:
		var suit := StageCrew.new()
		_jumpsuit(suit)
		if _film:
			_workwear(suit)
		_jacket = suit.instance(material)
		_jacket.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		chest.add_child(_jacket)
		var helmet := StageCrew.new()
		_headgear(helmet)
		head.add_child(helmet.instance(material))
		if _film:
			_optics(material)
	for side: float in [-1, 1]:
		_leg(side, material)
		_arm(side, material)
		if not visitor:
			_brow(side, material)
	if visitor:
		visitor.finish(_jacket)
	scale = SIZES[_role]
	# Compensate for differences in leg length and body depth so planted
	# feet stay on the deck even at the limits of a stride.
	_foot_reach = stride_length() * 0.25 / scale.z
	var extension := sqrt(pow(THIGH + SHIN, 2) - _foot_reach * _foot_reach)
	_hip_dip = maxf(0.052, HIP_HEIGHT - ANKLE_HEIGHT - extension + 0.003)
	StageArt.shadow(self, Vector3.ZERO, Vector2(0.47, 0.50), 0.80)

func stain(material: Material) -> void:
	_jacket.material_overlay = material

func articulate(level: float, reduced: bool) -> void:
	if _film or visitor:
		_speech = 0. if reduced else clampf(level, 0., 1.)
	if _lips:
		_lips.set_blend_shape_value(0, level)
	elif _radio:
		_radio.emission_energy_multiplier = level * (0.24 if reduced else 1.32)

func _workwear(h: IndustrialArt) -> void:
	# The tools are mounted on the coat, not the palms. Guests retain both
	# hands for breaking a fall, inspecting a spill or waving the runner past.
	match _role:
		Role.RIGGER:
			for s: float in [-1., 1.]:
				h.cable([Vector3(.08*s, .50, .20), Vector3(.17*s, .542, .095),
					Vector3(.166*s, .49, -.073), Vector3(.136*s, .387, -.131)], .015, BRASS)
				h.hoop(Vector3(.136*s, .398, -.14), Vector3.FORWARD, .025, .006, INK, h.FRAME, 10)
		Role.REEF:
			for j in 3:
				var start := Vector3(.137, .30 + j * .064, .099)
				h.rod(start, start + Vector3(.088, .068, .157), .039, _trim.darkened(.23), h.GLASS, 9, .003)
				h.rod(start, start + Vector3(.08, .055, .154), .007, BRASS)
		Role.DRIFTER:
			var watch := Vector3(.117, .308, -.157)
			h.cable([Vector3(.17, .45, -.111), Vector3(.088, .386, -.162), watch], .006, BRASS)
			h.rod(watch, watch + Vector3.FORWARD * .022, .041, BRASS, h.STEEL, 16)
			h.hoop(watch + Vector3.FORWARD * .023, Vector3.FORWARD, .026, .005, _trim, h.LIGHT, 14)
		Role.GUARD:
			for j in 3:
				h.box(Vector3(0, .157 + .037*j, -.147 - .009*j), Vector3(.276 - .021*j, .045, .052),
					INK, .009, Basis.IDENTITY, h.STEEL)
			h.rail(Vector3(-.081, .33, .246), Vector3(.081, .33, .246), Vector2(.024, .018), BRASS)
		Role.AUTOMATON:
			for s: float in [-1., 1.]:
				h.rod(Vector3(.138*s, .26, .118), Vector3(.19*s, .518, .096), .031, BRASS, h.STEEL)
				h.hoop(Vector3(.186*s, .494, .097), Vector3.UP, .033, .005, MINT, h.LIGHT, 12)
		Role.ENVOY:
			var from := Vector3(-.223, .265, .137)
			var to := Vector3(.196, .508, .092)
			var axis := from.direction_to(to)
			h.rod(from, to, .046, _trim, h.FRAME, 14)
			for part in [.02, .09, .88, .96]:
				h.hoop(from.lerp(to, part), axis, .047, .007, BRASS, h.STEEL, 12)
		Role.MEDIC:
			for j in 3:
				var tube := Vector3(.074 + j * .037, .275, -.18)
				h.rod(tube, tube + Vector3.UP * .079, .014, MINT.darkened(.29), h.GLASS)
				h.rod(tube + Vector3.UP * .076, tube + Vector3.UP * .09, .015, BRASS)
			h.box(Vector3(.111, .29, -.192), Vector3(.122, .028, .014), INK, .004)

func _optics(material: Material) -> void:
	_sight = Node3D.new()
	_sight.name = "Sight"
	head.add_child(_sight)
	var lens := IndustrialArt.new()
	var organic := _role in [Role.REEF, Role.ENVOY]
	for s: float in [-1., 1.]:
		var at := Vector3(.047 * s, .128, -.168)
		match _role:
			Role.REEF, Role.ENVOY:
				at = Vector3(s * .055, .111, -.16)
				lens.oval(at, Vector3(.012, .022, .008), VISOR, lens.GLASS, Basis(Vector3.BACK, s * .27))
			Role.DRIFTER:
				at = Vector3(.054 * s, .13, -.2)
			Role.GUARD:
				at = Vector3(.029 * s, .129, -.189)
			Role.AUTOMATON:
				at = Vector3(.018 * s, .154, -.212)
			_:
				lens.oval(at, Vector3(.024, .011, .008), INK, lens.GLASS)
		var glint := at + (Vector3(-.003, .009, -.008) if organic else Vector3.FORWARD * .008)
		lens.oval(glint, Vector3(.004, .005, .002) if organic else Vector3(.008, .005, .003),
			Color("#ffeece") if organic or _role == Role.GUARD else MINT, lens.LIGHT, Basis.IDENTITY, 8, 4)
	_sight.add_child(lens.instance(material))

func _jumpsuit(suit: StageCrew) -> void:
	var long_coat := _role in [Role.DRIFTER, Role.ENVOY, Role.REEF]
	var hem := -0.166 if long_coat else -0.055
	var lining := _coat.darkened(0.41)
	suit._profile(Transform3D.IDENTITY, [
		Vector4(hem, 0.222, 0.167, 0.00), Vector4(hem + 0.024, 0.218, 0.166, 0.00),
		Vector4(0.04, 0.194, 0.145, 0.00), Vector4(0.119, 0.174, 0.132, 0.007),
		Vector4(0.20, 0.179, 0.14, 0.001), Vector4(0.32, 0.204, 0.155, -0.003),
		Vector4(0.407, 0.222, 0.157, -0.003), Vector4(0.47, 0.238, 0.142, 0.009),
		Vector4(0.503, 0.206, 0.125, 0.007), Vector4(0.545, 0.1, 0.102, 0.0)], _coat, 20)
	suit._profile(Transform3D.IDENTITY, [
		Vector4(hem - 0.001, 0.224, 0.168, 0), Vector4(hem + 0.017, 0.222, 0.168, 0)], _trim if long_coat else lining, 20)
	suit._profile(Transform3D.IDENTITY, [
		Vector4(0.035, 0.203, 0.152, 0.002), Vector4(0.107, 0.188, 0.147, 0.003)], RUBBER, 20)
	suit.rod(Vector3.UP * 0.5, Vector3.UP * 0.64, 0.132, lining, suit.FRAME, 20, 0.101)
	suit.hoop(Vector3.UP * 0.551, Vector3.UP, 0.119, 0.016, _trim, suit.STEEL)
	suit.box(Vector3(0, 0.071, -0.149), Vector3(0.104, 0.078, 0.018), BRASS, 0.008, Basis.IDENTITY, suit.STEEL)
	suit.box(Vector3(0, 0.071, -0.16), Vector3(0.069, 0.041, 0.009), INK, 0.003)
	suit.cable([Vector3(0, 0.10, -0.135), Vector3(0, 0.23, -0.153), Vector3(0, 0.39, -0.16),
		Vector3(0, 0.477, -0.135), Vector3(0, 0.537, -0.108)], 0.006, lining)
	for s: float in [-1, 1]:
		suit.box(Vector3(s * 0.18, 0.048, -0.045), Vector3(0.077, 0.113, 0.114), lining, 0.012, Basis.IDENTITY, LEATHER)
		suit.box(Vector3(s * 0.184, 0.071, -0.105), Vector3(0.065, 0.031, 0.009), _trim, 0.003)
	if _role in [Role.RIGGER, Role.MEDIC, Role.GUARD]:
		for s: float in [-1, 1]:
			suit.rail(Vector3(s * 0.069, 0.10, -0.134), Vector3(s * 0.159, 0.465, -0.103), Vector2(0.048, 0.038), INK)
			suit.rail(Vector3(s * 0.081, 0.149, -0.156), Vector3(s * 0.139, 0.40, -0.126), Vector2(0.009, 0.008), _trim)
			suit.box(Vector3(s * 0.111, 0.34, -0.142), Vector3(0.126, 0.125, 0.053), lining, 0.016)
			suit.box(Vector3(s * 0.111, 0.385, -0.173), Vector3(0.116, 0.029, 0.012), _trim, 0.004)
		var pack := Vector3(0, 0.316, 0.179)
		suit.box(pack, Vector3(0.28, 0.405, 0.126), INK, 0.031)
		if _role == Role.RIGGER:
			for s: float in [-1, 1]:
				var cylinder := pack + Vector3(s * 0.078, 0, 0.033)
				suit.rod(cylinder - Vector3.UP * 0.18, cylinder + Vector3.UP * 0.164, 0.068, _trim, suit.STEEL, 16)
				suit.oval(cylinder + Vector3.UP * 0.166, Vector3(0.068, 0.04, 0.068), _trim, suit.STEEL)
				for height in [-0.105, 0.087]:
					suit.hoop(cylinder + Vector3.UP * height, Vector3.UP, 0.068, 0.017, INK, suit.FRAME, 14)
		else:
			suit.box(pack + Vector3.BACK * 0.068, Vector3(0.236, 0.297, 0.047), _coat, 0.018)
			if _role == Role.MEDIC:
				_cross(suit, pack + Vector3.BACK * 0.095, Vector3.BACK, 1.0)
			else:
				for i in 4:
					suit.box(pack + Vector3(0, 0.034 * i, 0.092), Vector3(0.176, 0.013, 0.012), INK)
		if _role == Role.GUARD:
			suit.box(Vector3(0, 0.321, -0.169), Vector3(0.281, 0.186, 0.046), INK, 0.019, Basis.IDENTITY, suit.STEEL)
			for s: float in [-1, 1]:
				for i in 2:
					suit.rail(Vector3(0, 0.29 + 0.05 * i, -0.195), Vector3(0.105 * s, 0.332 + 0.05 * i, -0.195), Vector2(0.009, 0.022), _trim)
	elif _role == Role.AUTOMATON:
		for i in 6:
			suit.rod(Vector3(0, 0.27 + 0.035 * i, -0.143), Vector3(0, 0.27 + 0.035 * i, -0.161), 0.012, MINT, suit.LIGHT, 7)
		for s: float in [-1, 1]:
			suit.rail(Vector3(0.108 * s, 0.165, -0.106), Vector3(0.126 * s, 0.475, -0.111), Vector2(0.061, 0.079), BRASS, suit.STEEL, 0.011)
			suit.cable([Vector3(0, 0.46, 0.08), Vector3(s * 0.102, 0.443, 0.185), Vector3(s * 0.119, 0.27,
				0.177), Vector3(0, 0.19, 0.128)], 0.019, BRASS)
	else:
		# Heavy coats with a cross-body strap and an asymmetric dispatch bag.
		var sash := BRASS if _role == Role.ENVOY else Color("#a64932") if _role == Role.REEF else INK
		for s: float in [-1, 1]:
			suit.rail(Vector3(-0.166 * s, 0.078, -0.107 * s), Vector3(0, 0.278, -0.159 * s), Vector2(0.064, 0.023), sash, LEATHER, 0.008)
			suit.rail(Vector3(0, 0.278, -0.159 * s), Vector3(0.17 * s, 0.482, -0.105 * s), Vector2(0.064, 0.023), sash, LEATHER, 0.008)
		suit.box(Vector3(-0.18, 0.046, 0.12), Vector3(0.142, 0.242, 0.195), lining, 0.024, Basis.IDENTITY, LEATHER)
		suit.box(Vector3(-0.18, 0.081, 0.212), Vector3(0.142, 0.09, 0.033), sash, 0.011)
		suit.box(Vector3(-0.17, 0.05, 0.228), Vector3(0.04, 0.04, 0.011), BRASS, 0.004, Basis.IDENTITY, suit.STEEL)
		for i in 3:
			var tint := _trim if i == 1 and _role == Role.ENVOY else lining
			var loop := Basis(Vector3.BACK, (i - 1.1) * 0.13)
			var collar := 0.478 if _role != Role.DRIFTER else 0.496
			suit.hoop(Vector3.UP * (collar + 0.034 * i), loop.y, 0.173 - i * 0.016, 0.038, tint, LEATHER)
		if _role == Role.ENVOY:
			for i in 4:
				var brooch := Vector3(-0.073, 0.248 + i * 0.046, -0.148)
				suit.rod(brooch, brooch + Vector3.FORWARD * 0.009, 0.013, BRASS, suit.STEEL, 8)

func _cross(h: IndustrialArt, center: Vector3, direction: Vector3, width: float) -> void:
	var frame := Basis.looking_at(direction)
	for extent: Vector3 in [Vector3(0.034, 0.102, 0.007), Vector3(0.102, 0.034, 0.007)]:
		h.box(center, extent * width, _trim, 0, frame)

func _grille(h: IndustrialArt, at: Vector3, slots: int, spacing: float, height: float, light: Color) -> void:
	h.box(at, Vector3(spacing * (slots + 0.4), height + 0.009, 0.013), INK, 0.003)
	var bars := IndustrialArt.new()
	for j in slots:
		var offset := j - (slots - 1) * 0.5
		var span := height * (1.0 - absf(offset) * 0.14)
		bars.box(at + Vector3(offset * spacing, 0, -0.007), Vector3(spacing * 0.57, span, 0.003), light, 0.001)
	# Only the strips emit. The rest of the mask keeps the same room
	# material and lighting as the suit when the speaker falls silent.
	_radio = StandardMaterial3D.new()
	_radio.albedo_color = light.darkened(0.80)
	_radio.emission_enabled = true
	_radio.emission = light
	_radio.emission_energy_multiplier = 0.0
	head.add_child(bars.instance(_radio))

func _headgear(h: StageCrew) -> void:
	var center := Vector3.UP * 0.125
	if _role == Role.AUTOMATON:
		h.rod(Vector3.UP * 0.025, Vector3.UP * 0.215, 0.105, BRASS, h.STEEL, 20, 0.135)
		h.oval(Vector3.UP * 0.21, Vector3(0.136, 0.092, 0.136), _coat, h.PAINT, Basis.IDENTITY, 20, 8)
		h.hoop(Vector3.UP * 0.217, Vector3.UP, 0.133, 0.011, INK)
		h.box(center + Vector3.FORWARD * 0.103, Vector3(0.23, 0.132, 0.082), INK, 0.033)
		var lens := center + Vector3(0, 0.017, -0.149)
		h.rod(lens, lens + Vector3.FORWARD * 0.039, 0.066, BRASS, h.STEEL, 24)
		h.oval(lens + Vector3.FORWARD * 0.034, Vector3(0.054, 0.054, 0.028), VISOR, h.GLASS)
		h.hoop(lens + Vector3.FORWARD * 0.054, Vector3.FORWARD, 0.034, 0.005, MINT, h.LIGHT)
		h.rod(lens + Vector3.FORWARD * 0.05, lens + Vector3.FORWARD * 0.063, 0.014, MINT, h.SIGNAL)
		h.rod(Vector3(0.08, 0.206, 0.057), Vector3(0.138, 0.394, 0.11), 0.006, BRASS)
		h.oval(Vector3(0.138, 0.394, 0.11), Vector3.ONE * 0.018, MINT, h.LIGHT)
		_grille(h, Vector3(0, 0.042, -0.123), 5, 0.020, 0.033, MINT)
		return
	if _role in [Role.REEF, Role.ENVOY]:
		_alien(h)
		return
	# The faceplate sits proud of a separate shell and neck seal.
	var shell := RUBBER if _role == Role.DRIFTER else _coat
	h.oval(center, Vector3(0.13, 0.155, 0.148), shell, h.PAINT, Basis.IDENTITY, 20, 14)
	h.oval(center + Vector3(0, 0.005, -0.064), Vector3(0.127, 0.107, 0.112), VISOR, h.GLASS, Basis.IDENTITY, 24, 14)
	for s: float in [-1, 1]:
		var ear := Vector3(s * 0.119, 0.115, 0)
		h.rod(ear, ear + Vector3.RIGHT * 0.036 * s, 0.064, INK, h.FRAME, 16)
		h.rod(ear + Vector3.RIGHT * 0.035 * s, ear + Vector3.RIGHT * 0.04 * s, 0.049, _trim, h.STEEL, 16)
		h.rod(ear + Vector3.RIGHT * 0.038 * s, ear + Vector3.RIGHT * 0.044 * s, 0.028, INK, h.FRAME, 10)
		h.box(ear + Vector3.RIGHT * 0.045 * s, Vector3(0.005, 0.026, 0.009), MINT, 0, Basis.IDENTITY, h.LIGHT)
	if _role == Role.DRIFTER:
		h.oval(Vector3.UP * 0.211, Vector3(0.248, 0.017, 0.239), Color("#804b32"), LEATHER, Basis(Vector3.BACK, 0.079), 32, 8)
		h.rod(Vector3.UP * 0.204, Vector3.UP * 0.311, 0.157, Color("#925635"), LEATHER, 24, 0.122)
		h.rod(Vector3.UP * 0.225, Vector3.UP * 0.251, 0.156, RUBBER, h.FRAME, 24, 0.148)
		h.hoop(Vector3.UP * 0.228, Vector3.UP, 0.155, 0.004, BRASS)
		for s: float in [-1, 1]:
			var eyepiece := Vector3(s * 0.054, 0.13, -0.16)
			h.rod(eyepiece, eyepiece + Vector3.FORWARD * 0.024, 0.05, BRASS, h.STEEL, 18)
			h.oval(eyepiece + Vector3.FORWARD * 0.024, Vector3(0.042, 0.042, 0.015), Color("#2e453e"), h.GLASS)
			h.hoop(eyepiece + Vector3.FORWARD * 0.037, Vector3.FORWARD, 0.021, 0.003, Color("#ffb05d"), h.LIGHT)
		for i in 3:
			h.hoop(Vector3(0, 0.01 + i * 0.026, -0.034), Vector3.UP, 0.129 - i * 0.004, 0.028, Color("#92462d"), LEATHER)
		_grille(h, Vector3(0.039, 0.043, -0.185), 4, 0.012, 0.024, Color("#ffae47"))
	elif _role == Role.GUARD:
		h.box(Vector3(0, 0.128, -0.115), Vector3(0.248, 0.149, 0.132), INK, 0.042, Basis.IDENTITY, h.STEEL)
		h.box(Vector3(0, 0.129, -0.183), Vector3(0.20, 0.021, 0.009), Color("#ff6a30"), 0.004, Basis.IDENTITY, h.LIGHT)
		h.box(Vector3(0, 0.254, 0.011), Vector3(0.068, 0.079, 0.225), RUBBER, 0.025)
		h.box(Vector3(0, 0.271, 0.011), Vector3(0.023, 0.055, 0.224), _trim, 0.01)
		h.box(Vector3(0, 0.048, -0.141), Vector3(0.139, 0.079, 0.106), _coat, 0.018)
		_grille(h, Vector3(0, 0.047, -0.195), 4, 0.024, 0.032, Color("#ff7535"))
	elif _role == Role.RIGGER:
		h.rod(Vector3.UP * 0.19, Vector3.UP * 0.207, 0.164, _trim, h.PAINT, 28)
		h.oval(Vector3.UP * 0.198, Vector3(0.137, 0.088, 0.145), _coat, h.PAINT, Basis.IDENTITY, 24, 8)
		h.box(Vector3(0, 0.224, -0.141), Vector3(0.109, 0.059, 0.076), INK, 0.012)
		h.box(Vector3(0, 0.224, -0.18), Vector3(0.086, 0.031, 0.01), _trim, 0.004, Basis.IDENTITY, h.LIGHT)
		h.box(Vector3(0, 0.036, -0.137), Vector3(0.145, 0.075, 0.083), RUBBER, 0.02)
		_grille(h, Vector3(0, 0.035, -0.18), 5, 0.011, 0.026, _trim)
		for s: float in [-1, 1]:
			var valve := Vector3(s * 0.083, 0.03, -0.133)
			h.rod(valve, valve + Vector3.FORWARD * 0.05, 0.046, _trim, h.STEEL, 16)
			h.rod(valve, valve + Vector3.FORWARD * 0.051, 0.032, INK, h.FRAME, 14)
			h.hoop(valve + Vector3.FORWARD * 0.053, Vector3.BACK, 0.024, 0.003, BRASS)
	else:
		h.oval(Vector3(0, 0.059, -0.13), Vector3(0.087, 0.067, 0.062), _trim, h.FRAME)
		h.hoop(Vector3(0, 0.058, -0.19), Vector3.BACK, 0.023, 0.005, INK)
		_grille(h, Vector3(0, 0.058, -0.192), 3, 0.009, 0.021, MINT)
		for s: float in [-1, 1]:
			h.cable([Vector3(0.04 * s, 0.055, -0.166), Vector3(0.122 * s, 0.042, -0.115), Vector3(0.135 * s, 0.082, 0.013)], 0.013, _coat)
		_cross(h, Vector3(0, 0.244, -0.084), Vector3(0, 0.8, -0.6).normalized(), 0.52)

func _alien(h: StageCrew) -> void:
	var reef := _role == Role.REEF
	var skin := Color("#518f80") if reef else Color("#957490")
	var eyes := Color("#f3b457") if reef else Color("#cfe879")
	h._profile(Transform3D.IDENTITY, [Vector4(-0.023, 0.053, 0.067, -0.023), Vector4(0.019, 0.076, 0.091, -0.046),
		Vector4(0.058, 0.089, 0.101, -0.049), Vector4(0.101, 0.119, 0.137, -0.014),
		Vector4(0.145, 0.114, 0.148, 0.002), Vector4(0.193, 0.12, 0.145, 0.028),
		Vector4(0.258, 0.093, 0.102, 0.057), Vector4(0.283, 0.045, 0.061, 0.067), Vector4(0.291, 0.012, 0.019, 0.062)], skin, 20)
	h.oval(Vector3(0, 0.077, -0.134), Vector3(0.028, 0.036, 0.032), skin)
	for s: float in [-1, 1]:
		var eye := Vector3(0.055 * s, 0.111, -0.135)
		var axis := Basis(Vector3.BACK, s * 0.27)
		h.oval(eye, Vector3(0.052, 0.035, 0.023), skin.darkened(0.49), h.PAINT, axis, 16, 9)
		h.oval(eye + Vector3.FORWARD * 0.004, Vector3(0.045, 0.026, 0.025), eyes, h.GLASS, axis, 16, 9)
		if not _film:
			h.oval(eye + Vector3.FORWARD * 0.025, Vector3(0.011, 0.022, 0.007), VISOR, h.GLASS, axis)
			h.oval(eye + Vector3(-0.004, 0.01, -0.032), Vector3.ONE * 0.003, eyes, h.LIGHT)
		h.oval(Vector3(0.014 * s, 0.062, -0.162), Vector3(0.005, 0.009, 0.006), INK, h.PAINT, axis)
		if reef:
			for i in 4:
				var start := Vector3(s * 0.088, 0.177 - 0.039 * i, 0.01)
				var tip := start + Vector3(s * (0.092 - i * 0.013), 0.087 - i * 0.023, 0.158)
				h.rod(start, tip, 0.056 - i * 0.006, skin.lightened(0.03 * i), h.PAINT, 12, 0.004)
				h.rod(start + Vector3.FORWARD * 0.041, tip, 0.011, eyes, h.PAINT, 7, 0.002)
			h.hoop(Vector3(0.122 * s, 0.024, -0.001), Vector3.FORWARD, 0.021, 0.0045, BRASS)
		else:
			var root := Vector3(s * 0.077, 0.167, 0.008)
			var curl := Vector3(s * 0.141, 0.253, 0.095)
			var tip := Vector3(s * 0.098, 0.359, 0.033)
			h.rod(root, curl, 0.058, Color("#8f644b"), h.STEEL, 16, 0.04)
			h.oval(curl, Vector3.ONE * 0.04, Color("#a17858"))
			h.rod(curl, tip, 0.041, Color("#d5ba8c"), h.PAINT, 16, 0.002)
			for i in 4:
				h.hoop(root.lerp(curl, i * 0.22), root.direction_to(curl), 0.056 - i * 0.004, 0.004, BRASS, h.STEEL, 12)
			h.hoop(Vector3(0.129 * s, 0.09, 0.019), Vector3.FORWARD, 0.041, 0.005, BRASS)
	for i in 5:
		var at := Vector3(0, 0.176 + i * 0.016, -0.141 + i * 0.015)
		h.oval(at, Vector3(0.012, 0.006, 0.01), skin.lightened(0.28))
	_mouth(skin)

func _mouth(skin: Color) -> void:
	# One blend shape drives both jaws and the inside of the mouth. The
	# corners stay on the cheeks while the lower lip rolls down and back.
	var rest := _jaw(skin, 0.0)
	var open := _jaw(skin, 1.0)
	var target := []
	target.resize(Mesh.ARRAY_MAX)
	target[Mesh.ARRAY_VERTEX] = open.vertices
	target[Mesh.ARRAY_NORMAL] = open.normals
	var shape := ArrayMesh.new()
	shape.add_blend_shape("Speech")
	shape.blend_shape_mode = Mesh.BLEND_SHAPE_MODE_NORMALIZED
	shape.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, rest.mesh().surface_get_arrays(0), [target])
	_lips = MeshInstance3D.new()
	_lips.mesh = shape
	_lips.material_override = _jacket.material_override
	_lips.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	head.add_child(_lips)

func _jaw(skin: Color, open: float) -> IndustrialArt:
	var band := IndustrialArt.new()
	var last := PackedVector3Array()
	var shades := [skin, skin.darkened(0.36), Color("#dbcb9c"), Color("#220e1a"),
		Color("#92435a"), skin.darkened(0.25), skin]
	var slope := [0.27, 0.05, -0.12, -0.27, 0.13, 0.22, -0.51]
	for i in 17:
		var u := i / 8.0 - 1.0
		var middle := 1.0 - u * u
		var lift := middle * open
		var top := 0.017 + 0.018 * middle + 0.004 * lift
		var gap := 0.002 + 0.002 * middle + 0.023 * lift
		var front := Vector3(u * (0.052 - 0.006 * lift), top, -0.114 - 0.039 * middle)
		var section := PackedVector3Array([
			front + Vector3(0, 0.011, 0.013),
			front + Vector3(0, 0.004, -0.001),
			front,
			front + Vector3(0, -0.005 * lift, 0.002),
			front + Vector3(0, -gap + 0.007 * lift, 0.004 + 0.003 * lift),
			front + Vector3(0, -gap, 0.003 + 0.004 * lift),
			front + Vector3(0, -gap - 0.005, 0.001 + 0.004 * lift),
			front + Vector3(0, -gap - 0.019, 0.031 + 0.038 * lift)])
		if i > 0:
			for row in shades.size():
				var normal := Vector3((u - 0.0625) * 0.89, slope[row], -1).normalized()
				band.panel(last[row], section[row], section[row + 1], last[row + 1], shades[row], band.PAINT, normal)
		last = section
	return band

func _brow(s: float, material: Material) -> void:
	var joint := Node3D.new()
	head.add_child(joint)
	brows.append(joint)
	var h := IndustrialArt.new()
	var alien := _role in [Role.REEF, Role.ENVOY]
	var z := -0.182 if _role in [Role.GUARD, Role.DRIFTER] else -0.157
	joint.position = Vector3(s * 0.058, 0.145 if alien else 0.158, z)
	var dye := Color("#325151") if _role == Role.REEF else Color("#563c56")
	if alien:
		h.oval(Vector3.ZERO, Vector3(0.057, 0.014, 0.015), dye)
	elif _role in [Role.RIGGER, Role.MEDIC]:
		h.box(Vector3.ZERO, Vector3(0.075, 0.011, 0.018), MINT, 0.003, Basis.IDENTITY, h.LIGHT)
	else:
		h.box(Vector3.ZERO, Vector3(0.081, 0.024, 0.018), _coat, 0.005, Basis.IDENTITY, h.STEEL)
	joint.add_child(h.instance(material))

func _joint(parent: Node3D, parts: Array[Node3D], at := Vector3.ZERO) -> Node3D:
	var node := Node3D.new()
	node.position = at
	parent.add_child(node)
	parts.append(node)
	return node

func _leg(s: float, material: Material) -> void:
	var leg := _joint(hips, legs, Vector3(0.095 * s, 0.0, 0.0))
	var knee := _joint(leg, knees, Vector3.DOWN * THIGH)
	var ankle := _joint(knee, feet, Vector3.DOWN * SHIN)
	if visitor:
		# Turning the +Z imports around also reverses their left/right pivots.
		var suffix := "1" if s < 0 else "0"
		if visitor.has_part("Flap" + suffix):
			_flaps.append(visitor.mount("Flap" + suffix, leg))
		visitor.mount("Thigh" + suffix, leg)
		visitor.mount("Shin" + suffix, knee)
		visitor.mount("Foot" + suffix, ankle, Vector3.DOWN * .023)
		return
	var pants := RUBBER.lerp(_coat, 0.24)
	var thigh := StageCrew.new()
	thigh._profile(Transform3D.IDENTITY, [Vector4(-THIGH, 0.074, 0.083, 0),
		Vector4(-0.352, 0.087, 0.086, 0), Vector4(-0.25, 0.082, 0.101, 0.012),
		Vector4(-0.14, 0.094, 0.107, 0.008), Vector4(0.026, 0.095, 0.125, 0.0)], pants)
	thigh.box(Vector3(s * 0.082, -0.226, 0.0), Vector3(0.047, 0.133, 0.138), pants.darkened(0.37), 0.015)
	if _role == Role.GUARD:
		thigh.rail(Vector3(0, -0.12, -0.089), Vector3(0, -0.315, -0.081), Vector2(0.115, 0.039), _coat, thigh.STEEL, 0.013)
	leg.add_child(thigh.instance(material))
	var shin := IndustrialArt.new()
	shin.oval(Vector3.ZERO, Vector3(0.079, 0.088, 0.091), pants)
	shin.rod(Vector3.ZERO, Vector3.DOWN * SHIN, 0.073, pants, shin.PAINT, 14, 0.061)
	shin.rod(Vector3.DOWN * 0.155, Vector3.DOWN * SHIN, 0.081, RUBBER, LEATHER, 14, 0.07)
	shin.rod(Vector3.DOWN * 0.141, Vector3.DOWN * 0.166, 0.084, _trim, shin.FRAME, 14)
	shin.box(Vector3(0, -0.072, -0.072), Vector3(0.107, 0.166, 0.045), _coat, 0.019)
	knee.add_child(shin.instance(material))
	var boot := IndustrialArt.new()
	boot.box(Vector3(0, -0.031, -0.048), Vector3(0.148, 0.117, 0.249), RUBBER, 0.032)
	boot.box(Vector3(0, -0.084, -0.052), Vector3(0.152, 0.034, 0.263), INK, 0.014)
	boot.box(Vector3(0, -0.044, -0.131), Vector3(0.149, 0.07, 0.092), pants, 0.019)
	ankle.add_child(boot.instance(material))

func _arm(s: float, material: Material) -> void:
	var shoulder := _joint(chest, arms, SHOULDER * Vector3(s, 1, 1))
	var elbow := _joint(chest, elbows)
	var palm := _joint(chest, palms)
	if visitor:
		var suffix := "1" if s < 0 else "0"
		visitor.mount("Upper" + suffix, shoulder)
		visitor.mount("Fore" + suffix, elbow)
		visitor.mount("Palm" + suffix, palm)
		if visitor.has_part("Digits" + suffix):
			var knuckle := _joint(palm, fingers, Vector3.DOWN * .076)
			visitor.mount("Digits" + suffix, knuckle)
			if s < 0 and visitor.id in [5, 7]:
				_leading_digits = Node3D.new()
				palm.add_child(_leading_digits)
				_leading_digits.position = knuckle.position
				var finger := visitor.mount("Index1" if visitor.chart else "Probe1", _leading_digits)
				if not visitor.chart:
					return
				var vertices: PackedVector3Array = finger.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
				# Cache the forwardmost pad on the actual extended glove, in wrist space.
				for vertex in vertices:
					var pad := _trace_grip * (knuckle.position + finger.transform * vertex)
					if pad.z > _chart_pad.z:
						_chart_pad = pad
		return
	var knuckles := _joint(palm, fingers, Vector3(0, -0.076, 0))
	var curl := _joint(knuckles, tips, Vector3(0, -0.041, -0.003))
	var cap := StageCrew.new()
	var plating := _role in [Role.RIGGER, Role.GUARD, Role.AUTOMATON]
	var padding := 0.102 if plating else 0.085
	cap._profile(Transform3D.IDENTITY, [Vector4(-UPPER_ARM, 0.066, 0.066, 0),
		Vector4(-0.25, 0.075, 0.072, -0.003), Vector4(-0.16, 0.069, 0.076, 0),
		Vector4(-0.09, 0.078, 0.082, 0), Vector4(0.01, 0.084, 0.094, 0),
		Vector4(0.063, 0.059, 0.066, 0), Vector4(0.091, 0.012, 0.014, 0)], _coat)
	cap.oval(Vector3.ZERO, Vector3(padding, padding, 1.08 * padding), _coat.darkened(0.16), cap.STEEL if plating else LEATHER)
	cap.rod(Vector3.DOWN * 0.095, Vector3.DOWN * 0.135, 0.082, _trim, cap.FRAME, 14, 0.08)
	if _role == Role.MEDIC:
		cap.rod(Vector3.DOWN * 0.07, Vector3.DOWN * 0.196, 0.084, _coat, cap.PAINT, 14)
		_cross(cap, Vector3(0.083 * s, -0.13, 0), Vector3.RIGHT * s, 0.79)
	elif plating:
		cap.rod(Vector3.RIGHT * s * 0.083, Vector3.RIGHT * s * 0.109, 0.059, INK, cap.STEEL, 12)
		cap.rod(Vector3.RIGHT * s * 0.109, Vector3.RIGHT * s * 0.112, 0.034, _trim, cap.FRAME, 6)
	shoulder.add_child(cap.instance(material))
	var fore := IndustrialArt.new()
	fore.oval(Vector3.ZERO, Vector3(0.068, 0.064, 0.069), _coat.darkened(0.42))
	fore.rod(Vector3.ZERO, Vector3.DOWN * FOREARM, 0.066, _coat, fore.PAINT, 14, 0.049)
	fore.rod(Vector3.DOWN * 0.113, Vector3.DOWN * FOREARM, 0.066, INK, LEATHER, 14, 0.051)
	fore.hoop(Vector3.DOWN * 0.209, Vector3.UP, 0.055, 0.008, _trim, fore.STEEL, 16)
	fore.box(Vector3(0, -0.152, 0.054), Vector3(0.064, 0.093, 0.035), RUBBER, 0.011)
	for n in 2:
		fore.box(Vector3(0, -0.14 - n * 0.023, 0.075), Vector3(0.041, 0.009, 0.004), MINT if n == 1 else _trim, 0, Basis.IDENTITY, fore.LIGHT)
	elbow.add_child(fore.instance(material))
	var glove := IndustrialArt.new()
	var pads := IndustrialArt.new()
	var ends := IndustrialArt.new()
	var skin := Color("#493c32") if _role in [Role.DRIFTER, Role.RIGGER] else Color("#2b3840")
	glove.oval(Vector3(0, -0.038, 0), Vector3(0.049, 0.063, 0.031), skin)
	glove.box(Vector3(0, -0.041, 0.027), Vector3(0.074, 0.046, 0.014), _coat, 0.005)
	var thumb := Vector3(0.066 * s, -0.079, -0.043)
	glove.rod(Vector3(0.028 * s, -0.032, -0.009), thumb, 0.02, skin, glove.PAINT, 8, 0.014)
	glove.oval(thumb, Vector3.ONE * 0.014, skin, glove.PAINT, Basis.IDENTITY, 8, 5)
	for n in 4:
		var finger := glove if n == 0 else pads
		var from := Vector3((1.5 - n) * s * 0.021, -0.075 if n == 0 else 0.0, 0)
		var mid := from + Vector3((1.5 - n) * s * 0.005, -0.041, -0.003)
		finger.rod(from, mid, 0.012, skin, finger.PAINT, 7, 0.011)
		finger.oval(mid, Vector3.ONE * 0.011, skin, finger.PAINT, Basis.IDENTITY, 7, 4)
		if n != 0:
			finger = ends
			mid -= curl.position
		var tip := mid + Vector3((1.5 - n) * s * 0.004, -0.039 + 0.009 * absf(n - 1), -0.013)
		finger.rod(mid, tip, 0.0115, skin, finger.PAINT, 7, 0.009)
		finger.oval(tip, Vector3.ONE * 0.009, RUBBER, finger.PAINT, Basis.IDENTITY, 7, 4)
	palm.add_child(glove.instance(material))
	knuckles.add_child(pads.instance(material))
	curl.add_child(ends.instance(material))

# Each foot plants during the stance half of its cycle, then lifts and
# passes the other foot. Solve the leg from the ankle back to the hip.
func _step(i: int, phase: float, stop: float, recoil: float) -> void:
	var passing := maxf(0.0, phase * 2.0 - 1.0)
	var z := _foot_reach * (4.0 * phase - 1.0 if phase < 0.5 else 1.0 - 2.0 * smoothstep(0, 1, passing))
	z = lerpf(z, 0.086 if i else -0.086, stop)
	var lift := sin(PI * passing) * 0.118 * (1.0 - stop)
	var h := hips.position.y - ANKLE_HEIGHT - lift
	var cosine := (h * h + z * z - THIGH * THIGH - SHIN * SHIN) / (2.0 * THIGH * SHIN)
	var bend := -acos(clampf(cosine, -1.0, 1.0))
	var thigh := atan2(-z, h) - atan2(SHIN * sin(bend), THIGH + SHIN * cos(bend))
	legs[i].rotation.x = thigh
	if _flaps:
		# Inherit the leg pose before the imported mesh's 180-degree turn.
		_flaps[i].rotation.x = .03 * sin(phase * TAU) * (1. - stop)
	knees[i].rotation.x = bend
	feet[i].rotation = Vector3(-thigh - bend - lift * 1.8, (0.12 + recoil * 0.09) * (1.0 - 2 * i), 0)

func _reach(i: int, wrist: Vector3, flare: float) -> void:
	var from := arms[i].position
	var d := clampf(from.distance_to(wrist), 0.09, UPPER_ARM + FOREARM - 0.002)
	var axis := from.direction_to(wrist)
	var along := (d * d + UPPER_ARM * UPPER_ARM - FOREARM * FOREARM) / (2 * d)
	var side := 2.0 * i - 1.0
	var outward := Vector3(side * (0.29 + flare), -0.88, 0.6).slide(axis).normalized()
	var elbow := from + axis * along + outward * sqrt(maxf(0, UPPER_ARM * UPPER_ARM - along * along))
	palms[i].position = from + axis * d
	arms[i].quaternion = Quaternion(Vector3.DOWN, from.direction_to(elbow))
	elbows[i].position = elbow
	elbows[i].quaternion = Quaternion(Vector3.DOWN, elbow.direction_to(palms[i].position))

func _gesture(i: int, swing: float, stop: float, recoil: float, scold: float, shake: float, spill: bool, near: float, phrase: float, beat: float) -> void:
	var s := i * 2.0 - 1.0
	var lead := i == (_role % 2)
	var raise := stop if lead or spill else 0.16 * stop
	var at := Vector3(s * 0.268, -0.078 + 0.047 * swing * swing, -0.072 - s * swing * 0.199)
	var demand := scold if lead and spill else 0.0
	var gesture := Vector3(s * (0.34 + 0.14 * recoil), 0.422 + 0.111 * recoil - 0.09 * shake, -0.253)
	if spill and not lead:
		# The other hand drops to inspect the damage, then turns palm-up.
		gesture = gesture.lerp(Vector3(s * (0.141 + 0.173 * shake), 0.271, -0.257), scold)
	if lead:
		gesture = gesture.lerp(Vector3(s * (0.206 - 0.068 * shake), 0.508 + 0.102 * shake, -0.366), demand)
		if _film:
			gesture.y += phrase * .052
			gesture.x += s * .043 * phrase * (1. if spill else -1.)
	gesture.z += near * 0.128
	var wrist := at.lerp(gesture, raise)
	var rest := Basis(Vector3.UP, s * 1.22) * Basis(Vector3.RIGHT, 0.51 + s * 0.32 * swing)
	var palm_out := Basis(Vector3.BACK, s * (PI - 0.26)) * Basis(Vector3.RIGHT, 0.158)
	var point := Basis(Vector3.UP, s * 0.32) * Basis(Vector3.RIGHT, 1.74 + 0.36 * shake) * Basis(Vector3.UP, s * 1.38)
	var palm_up := Basis(Vector3.UP, s * 0.37) * Basis(Vector3.RIGHT, 1.85)
	var target := palm_out.slerp(point if lead else palm_up, scold if spill else 0.0)
	palms[i].basis = rest.slerp(target, raise)
	var curl := lerpf(.34, .07 + .46 * demand, raise)
	if i == 0 and _leading_digits and visitor.chart:
		# Zephyr retraces the last leg, then lingers over the old star.
		var blend := smoothstep(.27, .46, beat) * (1. - smoothstep(.65, .87, beat))
		_leading_digits.rotation.x = curl * (1. - blend)
		visitor.chart.set_shader_parameter("tracing", blend)
		if blend > 0.:
			var leg := smoothstep(.46, .60, beat)
			visitor.chart.set_shader_parameter("return_leg", leg)
			var uv := Voyager.LAST_PORT.lerp(Voyager.PREVIOUS_PORT, leg)
			var bounds := visitor.chart_panel.get_aabb()
			var mark := bounds.position + bounds.size * Vector3(uv.x, uv.y, 0.) + Vector3.BACK * .0045
			wrist = wrist.lerp(_jacket.transform * visitor.chart_panel.transform * mark - _chart_pad, blend)
			palms[i].basis = palms[i].basis.slerp(_trace_grip, blend)
			curl = lerpf(curl, 1.18, blend)
	elif i == 0 and _leading_digits:
		var listen := smoothstep(.28, .46, beat) * (1. - smoothstep(.69, .87, beat))
		wrist = wrist.lerp(Vector3(-.432, .615, .128), listen)
		palms[i].basis = palms[i].basis.slerp(Basis(Vector3.RIGHT, PI), listen)
		_leading_digits.rotation.x = curl * (1. - listen)
		curl = lerpf(curl, .92, listen)
	elif i == 0 and visitor and visitor.snap:
		var catch := smoothstep(.27, .46, beat) * (1. - smoothstep(.86, .99, beat))
		var hook := _jacket.transform * visitor.snap.position
		wrist = wrist.lerp(hook + Vector3(-.105, .061, .04), catch)
		palms[i].basis = palms[i].basis.slerp(Basis(Vector3.BACK, PI*.5), catch)
		curl = lerpf(curl, 1.21, catch)
	_reach(i, wrist, raise * .58)
	if visitor:
		if fingers:
			fingers[i].rotation.x = curl
		if i == 0 and visitor.id in [33, 38, 46]:
			# Keep the staff upright through a swing or a spilled drink.
			palms[i].global_basis = Basis(Vector3.UP, rotation.y).scaled_local(scale)
		return
	fingers[i].rotation.x = lerpf(0.36, 0.025 + 1.27 * demand, raise)
	tips[i].rotation.x = lerpf(0.55, 0.08 + 1.44 * demand, raise)

func stride_length() -> float:
	return 1.32 * scale.y

func stride(at: Vector2, heading: float, distance: float, eye: Vector2, progress := -1.0,
	spill := false, reduced := false, delta := 0.) -> void:
	position = Vector3(at.x, 0, at.y)
	var d := at.distance_to(eye)
	var toward := at.direction_to(eye)
	var yaw := wrapf(atan2(-toward.x, -toward.y) - heading, -PI, PI)
	var t := maxf(progress, 0.0)
	var stop := smoothstep(0.0, 0.135, t) * (1.0 - smoothstep(0.76, 1.0, t))
	var recoil := smoothstep(0.0, 0.069, t) * (1.0 - smoothstep(0.072, 0.27, t))
	var scold := smoothstep(0.28, 0.46, t) * (1.0 - smoothstep(0.69, 0.87, t))
	var look_down := smoothstep(0.12, 0.22, t) * (1.0 - smoothstep(0.30, 0.44, t)) if spill else 0.0
	var shake := 0.5 + 0.5 * cos(t * (32.0 if spill else 18.0) + _role)
	if reduced:
		recoil = 0.0
		shake = 0.5
		look_down *= 0.4
	# Split the turn between the pivoting feet, spine and gaze. Keep the
	# turn continuous if the pilot crosses behind the guest during a bump.
	_turn = _turn + angle_difference(_turn, yaw) if _turning else yaw
	_turning = progress >= 0.0 and progress < 1.0
	var turn := clampf(_turn, -PI * 1.22, PI * 1.22) * stop
	rotation.y = heading + turn * 0.55
	var cycle := distance / stride_length()
	var swing := cos(TAU * cycle)
	var walk := 1.0 - stop
	var near := 1.0 - smoothstep(0.56, 0.873, d)
	var force := (1.0 if spill else 0.63) * (0.31 if reduced else 1.0)
	var lean := force * (recoil * 0.27 - scold * (0.11 + shake * 0.076) * (1.0 - near * 0.56))
	var back := Vector3(-toward.x, 0, -toward.y).rotated(Vector3.UP, -rotation.y)
	# Brace against a runner who keeps pushing into the guest. Hold the
	# outstretched hand back far enough to keep it out of the near plane.
	hips.position = back * (recoil * force * 0.095 + stop * near * 0.106)
	hips.position.y = HIP_HEIGHT - _hip_dip * swing * swing * walk - 0.056 * recoil * force
	hips.rotation.y = 0.069 * swing * walk + turn * 0.089
	chest.rotation = Vector3(lean, -0.155 * swing * walk + turn * 0.217, -0.043 * swing * walk + scold * force * (shake - 0.5) * 0.21)
	var glance := clampf(yaw, -0.54, 0.54) * (1.0 - smoothstep(0.85, 2.6, d)) * (1.0 - smoothstep(1.85, 2.8, absf(yaw)))
	var pitch := atan2(1.62 - (hips.position.y + 0.691) * scale.y, maxf(0.45, d))
	head.rotation = Vector3(pitch * stop - lean * 0.69 - look_down * 0.74 + scold * force * (shake - 0.58) * 0.29,
		(0.086 * swing + glance) * walk + turn * 0.144, stop * (0.096 - 0.28 * shake) * force)
	var phrase := 0.
	if visitor:
		var turn_vel := turn * (1. - stop) + (angle_difference(_turn, yaw) if _turning else 0.)
		visitor.animate(cycle * TAU, _speech, reduced, glance, look_down, 0., 0., walk, turn_vel, delta if delta > 0. else 1. / 24.)
		if not _film and not reduced:
			head.rotation.x -= .062 * _speech
	if _film and not reduced:
		_clock += delta
		_stress = lerpf(_stress, _speech, 1. - exp(-delta * 12.))
		_release = lerpf(_release, _stress, 1. - exp(-delta * 4.8))
		phrase = (_stress - _release * .53) * (1.25 if spill else .85)
		var breath := sin(_clock * (1.54 + .076 * _role) + _role * 1.86)
		var lead := smoothstep(.06, .16, t) * (1. - smoothstep(.26, .38, t)) if spill else 0.
		var turn_eye := clampf(glance + _turn * stop * .38, -1., 1.)
		if _sight:
			_sight.position = Vector3(-turn_eye * .009, -.006 * lead, .0)
		chest.position.y = .004 * breath + .006 * _release
		chest.rotation.z += _release * (.073 if _role % 2 else -.073)
		head.rotation.x += -.108 * phrase + .014 * breath - .07 * lead
		head.rotation.y += .045 * sin(cycle * TAU + _role) * walk + .061 * _release
	var beat := t if spill and not reduced and visitor else 0.
	if visitor and visitor.snap:
		visitor.offer_line(beat)
		head.rotation.x -= .235 * smoothstep(.27, .46, beat) * (1. - smoothstep(.55, .74, beat))
	elif beat > 0. and visitor.chart:
		var study := smoothstep(.27, .42, beat) * (1. - smoothstep(.62, .76, beat))
		head.rotation.x -= .122 * study
		head.rotation.y += .105 * study
	elif beat > 0. and _leading_digits:
		var listen := smoothstep(.35, .48, beat) * (1. - smoothstep(.67, .87, beat))
		var locate := smoothstep(.54, .67, beat)
		var nod := phrase if _film else _speech
		head.rotation = head.rotation.lerp(Vector3(.065 - .062*nod, .16 - .61*locate, .21 - .14*locate), listen)
	for i in 2:
		_step(i, fposmod(cycle + i * 0.5, 1.0), stop, recoil)
		_gesture(i, swing, stop, recoil, scold, shake, spill, near, phrase, beat)
		if not visitor:
			brows[i].rotation.z = (i * 2 - 1) * (0.025 + stop * (0.31 if spill else 0.23) + phrase * .14)
