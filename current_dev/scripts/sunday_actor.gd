extends Node3D
## Close-up film maquettes & weathered space travelers. Each instance owns its pose, not the shared mesh.
const CAST := ["rill", "nell", "sol", "jo", "ilex"]

var _key: String
var _reduced: bool
var _use_glb := false
var _actor: Node3D
var _head: Node3D
var _hood: Node3D
var _hood_in_head := false
var _eyes: Array[Node3D] = []
var _upper_lids: Array[Node3D] = []
var _lower_lids: Array[Node3D] = []
var _mouth: Node3D
var _ears: Array[Node3D] = []
var _fins: Array[Node3D] = []
var _feelers: Array[Node3D] = []
var _jaws: Array[Node3D] = []
var _arms: Array[Node3D] = []
var _forearms: Array[Node3D] = []
var _hands: Array[Node3D] = []
var _cloth_meshes: Array[MeshInstance3D] = []
var _trunk: MeshInstance3D
var _token: Node3D

var _rest_pos: Dictionary = {}
var _rest_rot: Dictionary = {}

var _clock := 0.
var _phase := 0.
var _gesture := 0.
var _level := 0.
var _voice := 0.
var _head_yaw_lag := 0.
var _cloth_flow := 0.
var _cloth_sway := 0.
var _prev_a := 0
var _prev_b := 0

func _cache_rest(node: Node3D) -> void:
	if node:
		_rest_pos[node] = node.position
		_rest_rot[node] = node.rotation

func _rpos(node: Node3D) -> Vector3:
	return _rest_pos.get(node, Vector3.ZERO)

func _rrot(node: Node3D) -> Vector3:
	return _rest_rot.get(node, Vector3.ZERO)

func _set_named_blend(mesh_inst: MeshInstance3D, shape_name: String, fallback_idx: int, val: float) -> void:
	if not mesh_inst or not mesh_inst.mesh:
		return
	var count := mesh_inst.get_blend_shape_count()
	if count <= 0:
		return
	var idx := mesh_inst.find_blend_shape_by_name(shape_name)
	if idx < 0 and fallback_idx >= 0 and fallback_idx < count:
		idx = fallback_idx
	if idx >= 0 and idx < count:
		mesh_inst.set_blend_shape_value(idx, val)

func setup(key: String, reduced: bool) -> void:
	if key not in CAST or _actor:
		push_error("Invalid Sunday actor setup: " + key)
		return
	var glb_path := "res://assets/sunday/%s.glb" % key
	_use_glb = ResourceLoader.exists(glb_path)
	var scene := load(glb_path if _use_glb else "res://assets/sunday/%s.scn" % key) as PackedScene
	if scene == null:
		push_error("Missing Sunday actor: " + key)
		return
	_actor = scene.instantiate()
	add_child(_actor)
	if _use_glb:
		_actor.rotation.y = PI
	_key = key
	_reduced = reduced
	_phase = float(CAST.find(key)) * 1.37

	_head = _actor.find_child("Head", true, false) as Node3D
	_cache_rest(_head)

	_hood = _actor.find_child("Hood", true, false) as Node3D
	if _hood:
		_cache_rest(_hood)
		_hood_in_head = _head != null and _head.is_ancestor_of(_hood)

	for side in 2:
		var eye := _head.find_child("Eye%d" % side, true, false) as Node3D if _head else null
		_eyes.append(eye)
		_cache_rest(eye)
		var ulid := _head.find_child("UpperLid%d" % side, true, false) as Node3D if _head else null
		var llid := _head.find_child("LowerLid%d" % side, true, false) as Node3D if _head else null
		_upper_lids.append(ulid)
		_lower_lids.append(llid)
		_cache_rest(ulid)
		_cache_rest(llid)

	if _head:
		_mouth = _head.find_child("Mouth", true, false) as Node3D
		_cache_rest(_mouth)

	var arm_count := 6 if key == "rill" else (0 if key == "ilex" else 2)
	for i in arm_count:
		var arm := _actor.find_child("Arm%d" % i, true, false) as Node3D
		var fore := _actor.find_child("Forearm%d" % i, true, false) as Node3D
		var hand := _actor.find_child("Hand%d" % i, true, false) as Node3D
		_arms.append(arm)
		_forearms.append(fore)
		_hands.append(hand)
		_cache_rest(arm)
		_cache_rest(fore)
		_cache_rest(hand)

	for cloth_name in ["Cloak", "Cape", "Robe", "Mantle", "Scarf", "Hood"]:
		var cm := _actor.find_child(cloth_name, true, false) as MeshInstance3D
		if cm and cm.get_blend_shape_count() > 0 and cm not in _cloth_meshes:
			_cloth_meshes.append(cm)

	match key:
		"sol":
			if _head:
				_trunk = _head.find_child("Trunk", true, false) as MeshInstance3D
				for i in 2:
					var ear := _head.find_child("Ear%d" % i, true, false) as Node3D
					_ears.append(ear)
					_cache_rest(ear)
		"nell":
			if _head:
				for i in 2:
					var feel := _head.find_child("Feel%d" % i, true, false) as Node3D
					var jaw := _head.find_child("Jaw%d" % i, true, false) as Node3D
					_feelers.append(feel)
					_jaws.append(jaw)
					_cache_rest(feel)
					_cache_rest(jaw)
		"jo":
			if _head:
				for i in 2:
					var fin := _head.find_child("Fin%d" % i, true, false) as Node3D
					_fins.append(fin)
					_cache_rest(fin)
		"ilex":
			_token = _actor.find_child("Token", true, false) as Node3D
			_cache_rest(_token)

	if key == "ilex":
		_actor.position.y = .12
	elif key in ["rill", "jo"]:
		_actor.scale = Vector3.ONE * .98
		_actor.position.y = .035
	elif key in ["nell", "sol"]:
		_actor.scale = Vector3.ONE
		_actor.position.y = .018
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

func _blink_pulse(tp: float) -> float:
	var p1 := exp(-pow((fmod(tp, 4.15) - 2.15) / .068, 2.))
	var p2 := exp(-pow((fmod(tp, 12.45) - 6.62) / .062, 2.)) + .85 * exp(-pow((fmod(tp, 12.45) - 6.86) / .066, 2.))
	return clampf(maxf(p1, p2), 0., 1.)

func _process(delta: float) -> void:
	if not _actor or not _head:
		return
	_clock += delta
	var blend_alpha := 1. - exp(-delta * 26.) if delta > 0. else 1.
	_voice = lerpf(_voice, _level, blend_alpha)
	var t := _clock
	var ph := _phase
	var motion := 0. if _reduced else 1.

	# 1. Lifelike Multi-Axis Head Turns (up to ~20 deg yaw, speech nods, subtle roll tilts)
	var scan_yaw := (
		.235 * tanh(1.85 * sin(.58 * t + ph))
		+ .085 * sin(1.19 * t + ph * .7)
		+ .045 * sin(2.05 * t) * _voice
	)
	var head_pitch := (
		.036 * cos(1.65 * t + ph)
		+ .022 * sin(.82 * t)
		+ _voice * (.072 + .034 * sin(5.4 * t))
	)
	var head_roll := (
		.052 * sin(.94 * t + ph * 1.3)
		+ .14 * scan_yaw
		+ .026 * _voice * cos(3.7 * t)
	)
	var head_delta := Vector3(head_pitch, scan_yaw, head_roll) * motion
	_head.rotation = _rrot(_head) + head_delta
	_head.position.y = _rpos(_head).y + motion * (.0065 * sin(t * 2.08 + ph) + .003 * _voice)

	# Collar-anchored Hood follows ~55% of head turn so collar hem stays seated cleanly on shoulders
	if _hood:
		if _hood_in_head:
			_hood.rotation = _rrot(_hood) - Vector3(head_delta.x * .45, head_delta.y * .45, head_delta.z * .48)
		else:
			_hood.rotation = _rrot(_hood) + Vector3(head_delta.x * .52, head_delta.y * .56, head_delta.z * .50)
			_hood.position.y = _rpos(_hood).y + (_head.position.y - _rpos(_head).y) * .65

	# 2. Flowing Cloth Lag & Billow Morphs (Cloak, Cape, Robe, Mantle, Scarf, Hood)
	var lag_rate := 1. - exp(-delta * 7.5) if delta > 0. else 1.
	var yaw_vel := (scan_yaw - _head_yaw_lag) / maxf(delta, .016) if delta > 0. else 0.
	_head_yaw_lag = lerpf(_head_yaw_lag, scan_yaw, 1. - exp(-delta * 5.2) if delta > 0. else 1.)
	var target_flow := motion * clampf(.16 + .12 * sin(1.55 * t + ph) + .26 * _voice + .14 * absf(scan_yaw), 0., .72)
	var target_sway := motion * clampf(-yaw_vel * .22 - scan_yaw * .55 + .11 * sin(1.32 * t + ph), -.65, .65)
	_cloth_flow = lerpf(_cloth_flow, target_flow, lag_rate) if not _reduced else 0.
	_cloth_sway = lerpf(_cloth_sway, target_sway, lag_rate) if not _reduced else 0.
	for cm in _cloth_meshes:
		_set_named_blend(cm, "Flow", 0, _cloth_flow)
		_set_named_blend(cm, "Sway", 1, _cloth_sway)

	# 3. Spherical Eye Saccades + Gaze Tracking & Dedicated Eyelid Blinks (NEVER squash eye.scale.y!)
	var saccade_yaw := (
		.165 * tanh(4.6 * sin(1.42 * t + ph * .9))
		+ .065 * tanh(5.2 * sin(2.87 * t + ph * 1.7))
		- .36 * scan_yaw
	) * motion
	var saccade_pitch := (
		.078 * tanh(3.4 * sin(1.13 * t + ph * .5))
		- .28 * head_pitch
	) * motion

	for idx in _eyes.size():
		var eye := _eyes[idx]
		var blink_s := 0. if _reduced else _blink_pulse(t + ph * .4 - float(idx) * .016)
		var squint := motion * (.10 * _voice + .05 * absf(saccade_yaw))
		if eye:
			if _key != "ilex":
				eye.rotation = _rrot(eye) + Vector3(saccade_pitch, saccade_yaw, 0.)
				if not _use_glb and _upper_lids[idx] == null:
					eye.scale.y = 1. - blink_s * .85
				else:
					eye.scale = Vector3.ONE
		var ulid := _upper_lids[idx]
		var llid := _lower_lids[idx]
		if ulid:
			var u_close := clampf(blink_s * .62 + squint * .22 + maxf(0., saccade_pitch) * .45, -.08, .66)
			ulid.rotation = _rrot(ulid) + Vector3(u_close, 0., 0.)
			if ulid is MeshInstance3D:
				_set_named_blend(ulid as MeshInstance3D, "Blink", 0, blink_s)
		if llid:
			var l_close := clampf(blink_s * .28 + squint * .48 - minf(0., saccade_pitch) * .35, -.05, .36)
			llid.rotation = _rrot(llid) + Vector3(-l_close, 0., 0.)
			if llid is MeshInstance3D:
				_set_named_blend(llid as MeshInstance3D, "Blink", 0, blink_s)

	# 4. Speech Mouth Articulation (natural hinged lower-jaw drop — never stretch lips into O-rings!)
	if _mouth and _key in ["rill", "jo", "nell"]:
		_mouth.rotation = _rrot(_mouth) + Vector3(_voice * .22, 0., 0.)
		_mouth.position.y = _rpos(_mouth).y - _voice * .011
		_mouth.scale = Vector3(1. - _voice * .04, 1. + _voice * .12, 1.)

	# 5. Multi-Joint Arm -> Forearm -> Hand Articulation (Continuous Culinary Work + +40% Speech Boost!)
	if _key == "rill":
		var w_a := [1.17, 1.43, 1.69, 1.97, 1.31, 1.57]
		var w_b := [2.33, 2.09, 2.63, 2.23, 2.77, 2.47]
		var w_v := [3.71, 4.19, 3.89, 4.49, 3.53, 4.09]
		var ph_a := [0.15, 1.85, 0.95, 2.75, 2.10, 0.55]
		var amp := 1. + .40 * _voice
		for i in _arms.size():
			var arm := _arms[i]
			var fore := _forearms[i]
			var hand := _hands[i]
			var side := 1. if i % 2 == 0 else -1.
			var tier: int = i / 2
			var p0: float = ph_a[i] + ph * .35
			var wa: float = w_a[i]
			var wb: float = w_b[i]
			var wv: float = w_v[i]

			var wave1 := .74 * sin(t * wa + p0) + .26 * sin(t * wb + p0 * 1.7)
			var wave2 := .72 * cos(t * wa * .93 + p0 + .6) + .28 * sin(t * wb * 1.11 - p0)
			var talk_osc := .22 * sin(t * wv + float(i) * 1.15) * _voice

			# Corridor-bounded 14-28 deg (0.24-0.49 rad) arcs keeping Lower/Mid/Upper strictly disjoint!
			var sh_pitch := 0.
			var sh_yaw := 0.
			var sh_roll := 0.
			var el_pitch := 0.
			var el_yaw := 0.
			var el_roll := 0.
			var wr_pitch := 0.
			var wr_yaw := 0.
			var wr_roll := 0.

			if tier == 0:
				# Lower counter corridor: downward/forward chopping & stirring, strictly below Mid corridor!
				sh_pitch = clampf(.055 + .085 * wave1 * amp + .025 * talk_osc, -.02, .22)
				sh_yaw = side * (.115 * wave2 * amp + .035 * talk_osc)
				sh_roll = side * (-.045 + .045 * wave1 * amp)
				el_pitch = clampf(.065 + .115 * sin(t * wa + p0 - .38) * amp + .035 * talk_osc, -.02, .26)
				el_yaw = side * (.135 * cos(t * wb * .88 + p0) * amp + .04 * talk_osc)
				el_roll = side * (.055 * wave2 * amp)
				wr_pitch = clampf(.060 + .125 * sin(t * wb + p0 - .65) * amp + .045 * talk_osc, -.03, .28)
				wr_yaw = side * (.145 * wave1 * amp + .045 * talk_osc)
				wr_roll = side * (.125 * wave2 * amp)
			elif tier == 1:
				# Middle chest corridor: wide lateral-forward ladling & tasting sweep, strictly between Lower & Upper!
				sh_pitch = clampf(-.025 + .080 * wave1 * amp - .020 * _voice + .025 * talk_osc, -.14, .08)
				sh_yaw = side * (.145 * wave2 * amp + .045 * _voice + .045 * talk_osc)
				sh_roll = side * (.045 * wave1 * amp + .015 * _voice)
				el_pitch = clampf(-.045 + .115 * sin(t * wa + p0 - .34) * amp - .030 * _voice + .035 * talk_osc, -.22, .08)
				el_yaw = side * (.165 * cos(t * wa * 1.08 + p0 - .2) * amp + .05 * talk_osc)
				el_roll = side * (.075 * wave2 * amp)
				wr_pitch = clampf(-.035 + .135 * sin(t * wb + p0 - .55) * amp + .05 * talk_osc, -.24, .10)
				wr_yaw = side * (.175 * cos(t * wb * .95 + p0) * amp + .055 * talk_osc)
				wr_roll = side * (.155 * wave1 * amp + .04 * _voice)
			else:
				# Upper elevated outboard corridor: upward/outboard seasoning & skimming high above Mid!
				sh_pitch = clampf(-.065 + .105 * wave1 * amp - .035 * _voice + .03 * talk_osc, -.24, .06)
				sh_yaw = side * (.145 * wave2 * amp + .04 * _voice + .045 * talk_osc)
				sh_roll = side * (.060 + .085 * (0.5 + 0.5 * wave1) * amp + .035 * _voice)
				el_pitch = clampf(-.060 + .145 * sin(t * wa + p0 - .42) * amp - .04 * _voice + .045 * talk_osc, -.28, .10)
				el_yaw = side * (.155 * cos(t * wb * .92 + p0) * amp + .05 * talk_osc)
				el_roll = side * (.085 * wave2 * amp)
				wr_pitch = .175 * sin(t * wb + p0 - .60) * amp + .065 * talk_osc
				wr_yaw = side * (.165 * wave1 * amp + .055 * talk_osc)
				wr_roll = side * (.175 * cos(t * wa * 1.25 + p0) * amp + .05 * _voice)

			if arm:
				arm.rotation = _rrot(arm) + Vector3(sh_pitch, sh_yaw, sh_roll) * motion
			if fore:
				fore.rotation = _rrot(fore) + Vector3(el_pitch, el_yaw, el_roll) * motion
			if hand:
				hand.rotation = _rrot(hand) + Vector3(wr_pitch, wr_yaw, wr_roll) * motion
	elif _key in ["nell", "sol", "jo"]:
		for i in _arms.size():
			var arm := _arms[i]
			var fore := _forearms[i]
			var hand := _hands[i]
			var side := 1. if i == 0 else -1.
			var breath := sin(t * 1.72 + ph + i * .85)
			var g_wave := sin(t * (3.4 + .45 * i) + i * 1.9) * _voice
			var g_lift := _voice * (.14 if i == 0 else .10)
			if arm:
				arm.rotation = _rrot(arm) + Vector3(
					.048 * breath + g_lift + .055 * g_wave,
					side * (.042 * cos(t * 1.24 + i) - .05 * scan_yaw * side + .065 * g_wave),
					side * (.032 * breath + .048 * _voice)
				) * motion
			if fore:
				var fb := sin(t * 1.72 + ph + i * .85 - .28)
				fore.rotation = _rrot(fore) + Vector3(
					.065 * fb + g_lift * 1.45 + .095 * g_wave,
					side * (.06 * sin(t * 1.58 + i) + .11 * g_wave),
					side * (.035 * fb + .055 * _voice)
				) * motion
			if hand:
				var hb := sin(t * 2.05 + ph + i * 1.1 - .52)
				hand.rotation = _rrot(hand) + Vector3(
					.06 * hb + .12 * g_wave,
					side * (.075 * cos(t * 1.95 + i) + .12 * g_wave),
					side * (.055 * hb + .085 * _voice)
				) * motion

	# 6. Species-Specific Expressive Anatomy
	match _key:
		"jo":
			for i in _fins.size():
				var fin := _fins[i]
				if fin:
					var f_side := 1. if i == 0 else -1.
					fin.rotation = _rrot(fin) + Vector3(
						.042 * cos(t * 1.85 + i),
						f_side * (.115 * sin(t * 2.15 + i * .7) + .11 * _voice - .18 * scan_yaw * f_side),
						f_side * (.048 * sin(t * 1.62 + i) + .045 * _voice)
					) * motion
		"nell":
			for i in _feelers.size():
				var side := 1. if i == 0 else -1.
				var feeler := _feelers[i]
				if feeler:
					feeler.rotation = _rrot(feeler) + Vector3(
						.085 * cos(2.45 * t + i * 1.2) + .07 * _voice,
						-side * .12 * scan_yaw,
						side * (.145 * sin(3.25 * t + i * .9) + .062 * sin(5.3 * t) + .08 * _voice)
					) * motion
			for i in _jaws.size():
				var side := 1. if i == 0 else -1.
				var jaw := _jaws[i]
				if jaw:
					var idle_mand := .022 * sin(1.9 * t + i) * motion
					jaw.rotation = _rrot(jaw) + Vector3(0., 0., side * (_voice * .26 + idle_mand))
		"ilex":
			articulate_ilex(_head, _voice, motion * .25 * sin(t * 3.))
			if _token:
				_token.rotation = _rrot(_token) + Vector3(0., 0., .094 * sin(t * 2.71) * motion)
		"sol":
			for i in _ears.size():
				var ear := _ears[i]
				if ear:
					# Ear0 is at -X (+rot.y flares forward), Ear1 is at +X (-rot.y flares forward)
					# Forward-biased ear arc [-0.04 .. +0.28 rad] keeps >= 35 mm hood/mantle clearance!
					var ear_sign := 1. if i == 0 else -1.
					var flick := exp(-pow((fmod(t + float(i) * 2.35, 5.4) - 1.8) / .16, 2.))
					var listen_flare := clampf(
						-.03 + .15 * (0.5 + 0.5 * sin(t * 1.22 + float(i) * .72))
						+ .12 * _voice
						+ .14 * flick
						+ .06 * maxf(0., -ear_sign * scan_yaw),
						-.04, .28
					)
					ear.rotation = _rrot(ear) + Vector3(
						(.045 * cos(t * 1.54 + i) - .05 * _voice) * motion,
						ear_sign * listen_flare * motion,
						ear_sign * (.055 * listen_flare + .035 * sin(t * 1.92 + i)) * motion
					)
					if ear is MeshInstance3D:
						var ear_mesh := ear as MeshInstance3D
						_set_named_blend(ear_mesh, "Flare", 0, clampf(listen_flare * 1.6 * motion, 0., 1.))
						_set_named_blend(ear_mesh, "Fold", 1, clampf((.14 - listen_flare) * 2.2 * motion, 0., .85))
			if _trunk and _trunk.get_blend_shape_count() >= 43:
				if _reduced:
					for k in _trunk.get_blend_shape_count():
						_trunk.set_blend_shape_value(k, 0.)
					_prev_a = 0
					_prev_b = 0
				else:
					_gesture = fmod(_gesture + delta * (.78 + .56 * _voice), 9.5)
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
