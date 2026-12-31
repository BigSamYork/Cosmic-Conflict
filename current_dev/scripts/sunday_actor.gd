extends Node3D
## Close-up film maquettes. Each instance owns its pose, not the shared mesh.
const CAST := ["rill", "nell", "sol", "jo", "ilex"]
var _key: String
var _reduced: bool
var _actor: Node3D
var _head: Node3D
var _eyes: Array[Node3D] = []
var _trunk: MeshInstance3D
var _clock := 0.
var _gesture := 0.
var _level := 0.
var _voice := 0.
var _prev_a := 0
var _prev_b := 0

func setup(key: String, reduced: bool) -> void:
	if key not in CAST or _actor:
		push_error("Invalid Sunday actor setup: " + key)
		return
	var glb_path := "res://assets/sunday/%s.glb" % key
	var use_glb := ResourceLoader.exists(glb_path)
	var scene := load(glb_path if use_glb else "res://assets/sunday/%s.scn" % key) as PackedScene
	if scene == null:
		push_error("Missing Sunday actor: " + key)
		return
	_actor = scene.instantiate()
	add_child(_actor)
	if use_glb:
		_actor.rotation.y = PI
	_key = key
	_reduced = reduced
	_head = _actor.find_child("Head", true, false) as Node3D
	for side in 2:
		_eyes.append(_head.find_child("Eye%d" % side, true, false) as Node3D)
	if key == "sol":
		_trunk = _head.find_child("Trunk", true, false) as MeshInstance3D
	if key == "ilex":
		_actor.position.y = .12
	elif key in ["rill", "jo"]:
		_actor.scale = Vector3.ONE * .85
		_actor.position.y = .14
	_process(0.)

func speak(level: float) -> void:
	_level = clampf(level, 0., 1.)

static func articulate_ilex(head: Node3D, voice: float, turn: float) -> void:
	for i in 5:
		var slit: Node3D = head.get_node("Slat%d" % i)
		slit.rotation.x = voice * (1. - .08 * i)
	for i in 2:
		var eye: Node3D = head.get_node("Eye%d" % i)
		eye.rotation.z = turn + .18 * voice

func _process(delta: float) -> void:
	if not _actor:
		return
	_clock += delta
	_voice = lerpf(_voice, _level, 1. - exp(-delta * 26.))
	var t := _clock
	var motion := 0. if _reduced else 1.
	var glance := tanh(3. * sin(1.66 * t)) * .046 * motion
	var blink := 0. if _reduced else exp(-pow((fmod(t, 4.29) - 2.41) / .074, 2.))
	_head.rotation = Vector3(.031 * cos(t * 2.4) + _voice * .042,
		.078 * sin(t * 1.18), .039 * sin(t * 1.84)) * motion
	_head.position.y = .62 + motion * .006 * sin(t * 2.62)
	for eye in _eyes:
		eye.rotation.y = glance
		eye.rotation.x = motion * .033 * sin(t * 1.41)
		if _key != "ilex":
			eye.scale.y = 1. - blink * .85
	if _key in ["rill", "jo", "nell"]:
		var mouth: Node3D = _head.find_child("Mouth", true, false) as Node3D
		if mouth:
			mouth.scale.y = 1. + _voice * 1.35
			mouth.scale.x = 1. - _voice * .14
	match _key:
		"rill":
			for i in 6:
				var arm: Node3D = _actor.find_child("Arm%d" % i, true, false) as Node3D
				if arm:
					var beat := sin(t * (1.65 + .12 * i) + i * 1.84)
					var side := 1. if i % 2 == 0 else -1.
					arm.rotation = Vector3(.082 * beat, side * .044 * cos(t * 2. + i),
						side * (.06 + .054 * beat + _voice * .048)) * motion
		"jo":
			for i in 2:
				var fin: Node3D = _head.find_child("Fin%d" % i, true, false) as Node3D
				if fin:
					fin.rotation.y = (1. if i == 0 else -1.) * motion * (.079 * sin(t * 2.31 + i) + _voice * .065)
		"nell":
			for i in 2:
				var side := 1. if i == 0 else -1.
				var feeler: Node3D = _head.find_child("Feel%d" % i, true, false) as Node3D
				if feeler:
					feeler.rotation.z = side * motion * (.125 * sin(3.65 * t + i) + .057 * sin(5.4 * t))
				var jaw: Node3D = _head.find_child("Jaw%d" % i, true, false) as Node3D
				if jaw:
					jaw.rotation.z = side * _voice * .235
		"ilex":
			articulate_ilex(_head, _voice, motion * .25 * sin(t * 3.))
			var token: Node3D = _actor.find_child("Token", true, false) as Node3D
			if token:
				token.rotation.z = .094 * sin(t * 2.71) * motion
		"sol":
			for i in 2:
				var ear: Node3D = _head.find_child("Ear%d" % i, true, false) as Node3D
				if ear:
					ear.rotation.y = (1. if i == 0 else -1.) * motion * (.11 * sin(t * 2.1 + i) + .06 * _voice)
			if not _reduced and _trunk and _trunk.get_blend_shape_count() >= 43:
				_gesture = fmod(_gesture + delta * (.74 + .52 * _voice), 9.5)
				_curl(_gesture)

func _curl(t: float) -> void:
	# C1 and C2 were sampled at 6 Hz including their final frames. Rest is pose 0.
	var a: int
	var b: int
	var blend: float
	if t < 4.:
		var frame := t * 6.
		a = floori(frame)
		b = a + 1
		blend = frame - a
	elif t < 4.85:
		a = 24
		b = 25
		blend = smoothstep(4., 4.85, t)
	elif t < 7.85:
		var frame := 25. + (t - 4.85) * 6.
		a = floori(frame)
		b = a + 1
		blend = frame - a
	else:
		a = 43
		b = 0
		blend = smoothstep(7.85, 9.5, t)
	for old in [_prev_a, _prev_b]:
		if old > 0:
			_trunk.set_blend_shape_value(old - 1, 0.)
	if a > 0:
		_trunk.set_blend_shape_value(a - 1, 1. - blend)
	if b > 0:
		_trunk.set_blend_shape_value(b - 1, blend)
	_prev_a = a
	_prev_b = b
