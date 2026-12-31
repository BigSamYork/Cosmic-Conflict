extends Node3D
## A seated patron, in metres, facing local -Z. Their eyes, speech, posture
## and hands respond independently to proximity, conversation and service.
const Voyager := preload("res://scripts/voyager_registry.gd")
const Instrument := preload("res://scripts/cantina_instrument.gd")
const Marks := preload("res://scripts/cantina_landmarks.gd")
const House := preload("res://scripts/cantina_house.gd")
const Face := preload("res://scripts/cantina_face.gd")
const Headgear := preload("res://scripts/cantina_headgear.gd")
const Props := preload("res://scripts/cantina_props.gd")
const Trunk := preload("res://scripts/cantina_trunk.gd")
const Android := preload("res://scripts/cantina_android.gd")
const FlightKit := preload("res://scripts/cantina_flight_kit.gd")
const CENTRES := Marks.CENTRES
const PX := Marks.PX
const FACES := Marks.FACES

var rig: Skeleton3D
var costume := ShaderMaterial.new()
var role := 0
var attention := 0.
var looking := 0.
var action := ""
var clock := 0.
var event_time := 60.
var speech_seconds := 0.
var target := 0.
var gaze := 0.
var pointed_at := false
var _prop_focus := 0.
var _guest := Vector2.ZERO
var _turn := Vector2.ZERO
var rest := {}
var joints := {}
var reduce := false
var _blend := 1.
var _voice := 0.
var _cadence := PackedFloat32Array()
var _mouth := 0.
var _tempo := 1.0
var face: Face
var voyager: Voyager
var trunk: Trunk
var android: Android
var shadow_eyes: ShaderMaterial
var hood_fabric: ShaderMaterial
var item: MeshInstance3D
var instrument: Instrument
var guest: String
var _cup_shadow: MeshInstance3D
var _confirmed: MeshInstance3D
var _validated := false
var _graft: MeshInstance3D
var _vowels := PackedFloat32Array()
var _film := FlightKit.enabled()
var _style := Vector3.ZERO
var _eyes := 0.
var _lower := 0.
var _accent := 0.
var _settle := 0.

# Seconds to gather breath, preferred side of the head, and how openly the
# guest gestures. Indexed by job, never the shuffled seat or the voice take.
const DELIVERY := {
	"": [Vector3(.08, -.84, 1.1), Vector3(.15, .91, .78), Vector3(.21, -.47, 1.2), Vector3(.12, .57, .86)],
	"ignis": [Vector3(.05, .87, 1.24), Vector3(.12, -.69, .92), Vector3(.17, .64, .82), Vector3(.09, -.6, 1.03)],
	"cryo": [Vector3(.12, -.47, .94), Vector3(.23, -.81, .68), Vector3(.2, .71, .87), Vector3(.08, .83, 1.06)],
	"vespera": [Vector3(.07, .66, 1.16), Vector3(.16, .93, .85), Vector3(.1, -.96, 1.04), Vector3(.06, -.46, 1.12)],
	"xylo": [Vector3(.09, -.69, 1.17), Vector3(.24, .53, .72), Vector3(.21, .56, 1.01), Vector3(.14, -.82, .97)],
	"thalassa": [Vector3(.16, .68, .95), Vector3(.19, -.79, 1.06), Vector3(.14, -.64, .88), Vector3(.17, .77, .78)],
	"kharon": [Vector3(.14, -.94, 1.14), Vector3(.22, .65, .81), Vector3(.09, .54, 1.16), Vector3(.18, -.71, 1.03)]
}

func setup(index: int, house: House = House.new()) -> void:
	role = index
	guest = house.names[index]
	if role == house.android_slot:
		android = Android.new()
		add_child(android)
		android.scale = Vector3.ONE / PX
		android.position.y = .83
		android.setup(house.room, reduce, house.story)
		return
	if not house.story.is_empty():
		var world := SectorCatalog.AVAILABLE.find(house.story)
		_tempo = .87 + .045 * ((world * 3 + role) % 7)
		clock = world * .83 + role * .41
	name = "Patron_%d" % index
	var model: PackedScene
	var traveller := house.traveller(role)
	if traveller:
		model = load("res://assets/voyagers/seat_%d.scn" % role)
	else:
		var folder := "xylo/" if house.story == "xylo" and role in [2, 3] else ""
		model = load("res://assets/frontier/%sbody_%d.scn" % [folder, role])
	rig = model.instantiate()
	add_child(rig)
	for i in rig.get_bone_count():
		var joint := rig.get_bone_name(i)
		rest[joint] = rig.get_bone_rest(i).origin
		joints[joint] = i
	costume.shader = preload("res://shaders/patron.gdshader")
	costume.set_shader_parameter("local_cast", not house.story.is_empty())
	if house.story == "xylo" and role in [2, 3]:
		costume.set_shader_parameter("fine_grain", preload("res://assets/frontier/millinery.webp"))
	costume.set_shader_parameter("costume", house.counter)
	costume.set_shader_parameter("uniforms", house.jackets)
	costume.set_shader_parameter("profiles", house.profiles)
	costume.set_shader_parameter("faces", house.speech)
	costume.set_shader_parameter("eye_a", FACES[index][0])
	costume.set_shader_parameter("eye_b", FACES[index][1])
	costume.set_shader_parameter("mouth", FACES[index][2])
	rig.get_node("Costume").material_override = costume
	if _film:
		_style = DELIVERY[house.story][role]
		if traveller != 18:
			FlightKit.fit(rig, role, house.story)
		costume.set_shader_parameter("flight_cut", true)
	if traveller:
		_fit_voyager(traveller)
	elif not house.story.is_empty():
		var mount := BoneAttachment3D.new()
		mount.bone_name = "Head"
		rig.add_child(mount)
		face = Face.new()
		face.fit(house.story, role, rig, joints)
		if _film:
			face.face_material.set_shader_parameter("flight_cut", true)
		costume.set_shader_parameter("skin_atlas", face.face_material.get_shader_parameter("paint"))
		if house.story == "xylo" and role == 2:
			trunk = Trunk.new()
			mount.add_child(trunk)
			trunk.fit(face)
		else:
			mount.add_child(face)
		var gear := Headgear.fit(mount, role, house.story, house.jackets)
		gear.set_shader_parameter("flight_cut", _film)
		if Headgear.cover(role, house.story) != Headgear.Cover.OPEN:
			hood_fabric = gear
		else:
			Props.collar(rig, role, house.story, house.jackets)
		match Headgear.cover(role, house.story):
			Headgear.Cover.SHADED:
				face.face_material.set_shader_parameter("hood", true)
			Headgear.Cover.EYES:
				face.hide()
				shadow_eyes = gear
		if role != 2:
			item = Props.fit(rig, role, house.story)
	if role == 2:
		instrument = Instrument.new()
		_socket("Geode").add_child(instrument)
		instrument.fit(guest, house.story)
		item = instrument
	_pose()

func _socket(bone: String) -> BoneAttachment3D:
	var socket := BoneAttachment3D.new()
	socket.bone_name = bone
	rig.add_child(socket)
	return socket

func _fit_voyager(id: int) -> void:
	costume.set_shader_parameter("fine_grain", preload("res://assets/frontier/millinery.webp"))
	if id == 18:
		item = Props.manifest_key(_socket("Hand.L"))
		_confirmed = Props.manifest_reader(_socket("Case"))
	if role == 0 and id == 6:
		costume.set_shader_parameter("outrider", true)
	voyager = Voyager.new(id)
	var torso := voyager.mount("Chest", _socket("Chest"), Vector3(0, -.276, .018), Basis.from_scale(Vector3(.73, .82, .8)))
	var head := voyager.mount("Head", _socket("Head"), Vector3(0, -.124, .026), Basis.from_scale(Vector3.ONE * .82))
	if id == 4:
		head.scale = Vector3.ONE * .715
		head.position += Vector3(0., .026, .065)
	if id == 26:
		head.scale = Vector3.ONE * .73
		head.position += Vector3(0., .012, 0.)
		_graft = Props.graft_scan(_socket("Slate"))
	if role == 0 and voyager.has_part("Hood"):
		voyager.fit_hood(rig, torso, head)
	# The skinned hands stay on their tools. Fit the rigid sleeves to the two
	# measured rest vectors, including the fence's raised left wrist.
	for i in 2:
		var side := ".R" if i == 0 else ".L"
		var upper: Vector3 = rest["Elbow" + side]
		var fore: Vector3 = rest["Hand" + side]
		voyager.mount("Upper%d" % i, _socket("Arm" + side), Vector3.ZERO,
			Basis(Quaternion(Vector3.DOWN, upper.normalized())).scaled_local(Vector3(.79, upper.length() / .298, .79)))
		voyager.mount("Fore%d" % i, _socket("Elbow" + side), Vector3.ZERO,
			Basis(Quaternion(Vector3.DOWN, fore.normalized())).scaled_local(Vector3(.84, fore.length() / .262, .84)))
	voyager.finish(torso)
	if role == 0 and id == 6:
		_cup_shadow = StageArt.shadow(self, Vector3.ZERO, Vector2(.094, .093), .87)

func engage(strength: float) -> void:
	target = clampf(strength, 0., 1.)

func face_toward(direction: float) -> void:
	looking = clampf(direction, -1., 1.)
	if android != null:
		android.look = looking

# A guest can approach the table from either side of the aisle. Split
# the turn between the neck and skull and keep the shoulders at the table.
func follow_guest(offset: Vector3) -> void:
	var bearing := rad_to_deg(atan2(-offset.x, -offset.z))
	var elevation := rad_to_deg(atan2(offset.y, Vector2(offset.x, offset.z).length()))
	var near := (1. - smoothstep(2.45, 4.55, offset.length())) * (1. - smoothstep(96., 135., absf(bearing)))
	_guest = Vector2(clampf(bearing * .74, -42., 42.), clampf(elevation * .63, -6., 13.)) * near
	face_toward(bearing * near / 55.)

func react(gesture: String, duration := 1.95, line := "", articulation := PackedByteArray(), shape := PackedByteArray()) -> void:
	event_time = 0.
	_validated = false
	speech_seconds = duration
	action = gesture
	if android != null:
		android.reply(duration, articulation, gesture == "inspect")
		return
	_cadence.clear()
	_vowels.clear()
	for value in shape:
		_vowels.append(value / 127.5 - 1.)
	# Recorded speech drives the jaw even with voice playback muted. Keep
	# the letter-based fallback for text-only reactions and previews.
	if not articulation.is_empty():
		for fraction in articulation:
			_cadence.append(fraction / 255.0)
		return
	for letter in line.to_lower():
		if letter in ".!?":
			_cadence.append_array(PackedFloat32Array([.0, .0, .0, .0]))
		elif letter in ",–—":
			_cadence.append_array(PackedFloat32Array([.0, .0]))
		elif letter in "bmp ":
			_cadence.append(.0)
		elif letter in "aou":
			_cadence.append(1.)
		elif letter in "eiy":
			_cadence.append(.71)
		elif letter != "'":
			_cadence.append(.23)

func listen() -> void:
	# A new speaker can take over in the middle of a gesture.
	if android != null:
		android.duration = 0.
	speech_seconds = minf(speech_seconds, event_time + .12)
	_cadence.clear()
	_vowels.clear()

func _articulation() -> float:
	if _cadence.is_empty():
		return clampf(.75 * sin(23. * event_time) + .24 * cos(33. * event_time) + .21 * sin(8. * event_time), 0., 1.)
	return _sample(_cadence)

func _sample(track: PackedFloat32Array) -> float:
	var frame := event_time * track.size() / maxf(.01, speech_seconds)
	var i := floori(frame)
	if i >= track.size():
		return .0
	var next := track[i + 1] if i + 1 < track.size() else .0
	return lerpf(track[i], next, smoothstep(.2, 1., frame - i))

func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	if android != null:
		android.advance(delta)
		return
	if rig == null:
		return
	clock += delta * _tempo
	event_time += delta
	var follow := clampf(1. - exp(-delta * 7.), 0., 1.)
	attention = lerpf(attention, target, follow)
	gaze = lerpf(gaze, looking, follow)
	_turn = _turn.lerp(_guest, 1. - exp(-delta * 4.4))
	_blend = 1. - exp(-delta * 23.)
	_pose()

func _rotate(bone: String, pitch: float, yaw: float, tilt: float) -> void:
	var id: int = joints[bone]
	var target_rotation := Quaternion.from_euler(Vector3(pitch, yaw, tilt) * (PI / 180.))
	rig.set_bone_pose_rotation(id, rig.get_bone_pose_rotation(id).slerp(target_rotation, _blend))

func _shift(bone: String, right: float, up: float, front: float) -> void:
	var id: int = joints[bone]
	var position_delta := Vector3(-right, up, -front) / PX
	rig.set_bone_pose_position(id, rig.get_bone_pose_position(id).lerp(rest[bone] + position_delta, _blend))

func _reach_control(grip: Vector3) -> void:
	var rest_arm: Vector3 = rest["Elbow.R"] + rest["Hand.R"]
	_reach_wrist(".R", rest_arm + Vector3(-grip.x, grip.y, -grip.z) / PX, Quaternion.IDENTITY)

func _reach_wrist(side: String, target: Vector3, wrist: Quaternion) -> void:
	# Solve the two sleeves about the original elbow plane; translating the
	# wrist alone leaves a gap at a cuff when reaching across a dial.
	var upper: Vector3 = rest["Elbow" + side]
	var fore: Vector3 = rest["Hand" + side]
	var axis := target.normalized()
	var d := clampf(target.length(), absf(upper.length() - fore.length()) + .001, upper.length() + fore.length() - .001)
	var along := (upper.length_squared() - fore.length_squared() + d*d) / (2. * d)
	var elbow := axis * along + upper.slide(axis).normalized() * sqrt(maxf(0., upper.length_squared() - along*along))
	var arm := Quaternion(upper.normalized(), elbow.normalized())
	var sleeve := Quaternion(fore.normalized(), (axis * d - elbow).normalized())
	for bone: String in ["Arm", "Elbow", "Hand"]:
		var rotation := arm if bone == "Arm" else arm.inverse() * sleeve if bone == "Elbow" else sleeve.inverse() * wrist
		var joint: int = joints[bone + side]
		rig.set_bone_pose_rotation(joint, rig.get_bone_pose_rotation(joint).slerp(rotation, _blend))

func _validate_key(scan: float, phase: float) -> void:
	var shoulder := rig.get_bone_global_pose(joints.Chest)
	shoulder.origin = shoulder * rig.get_bone_pose_position(joints["Arm.L"])
	var case_pose := rig.get_bone_global_pose(joints.Case)
	var socket := case_pose * ((Props.READER + Vector3.UP * 43.) / PX)
	var display: Vector3 = rest["Elbow.L"] + rest["Hand.L"]
	var dock := shoulder.affine_inverse() * (socket - case_pose.basis * (Props.CHIP / PX))
	var wrist := shoulder.basis.inverse() * case_pose.basis
	_reach_wrist(".L", display.lerp(dock, scan), Quaternion.IDENTITY.slerp(wrist.get_rotation_quaternion(), scan))
	var contact := rig.get_bone_global_pose(joints["Hand.L"]) * (Props.CHIP / PX)
	if phase < .1 or phase >= 2.48 or reduce:
		_validated = false
	elif phase >= .98 and phase < 1.72 and contact.distance_to(socket) <= .004:
		_validated = true
	_confirmed.visible = _validated

func _performance(t: float, breath: float, gesture: float, mood: float) -> Vector3:
	# The eyes acquire a mark before the neck catches it. An inspection first
	# looks down to the object, then back to the listener as the hand settles.
	var focus := 1. if action == "inspect" and event_time < 1.52 else .55 if pointed_at else 0.
	var shift := sin(t * 1.8 + _style.y) * .11 * (1. - attention)
	_eyes = lerpf(_eyes, clampf(looking + shift, -1., 1.), _blend)
	_lower = lerpf(_lower, focus, _blend)
	var delay := event_time - _style.x
	var inhale := smoothstep(0., .13, event_time) * (1. - smoothstep(.13, .36, event_time))
	var stress := smoothstep(.04, .22, delay) * (1. - smoothstep(.3, .58, delay))
	# The envelope comes from the actual take, including text-only or muted
	# runs. Shoulders carry phrase energy, not the jaw's individual syllables.
	_accent = lerpf(_accent, _mouth, 1. - pow(1. - _blend, .34))
	_settle = lerpf(_settle, (stress + .72 * _accent) * _style.z, 1. - pow(1. - _blend, .19))
	var swing := (stress - .77 * _settle) * _style.z
	var lift := 2.3 * inhale + 1.9 * _accent + 1.05 * breath
	_shift("Spine", 2.5 * _style.y * gesture, lift, .75 * mood * _settle)
	_rotate("Chest", -.94 * mood * _settle + .36 * breath, _style.y * (1.9 * _settle + .9 * gesture),
		_style.y * (swing + .47 * breath))
	_shift("Arm.R", 0., lift * .57 + _style.y * swing * 2., .7 * _settle)
	_shift("Arm.L", 0., lift * .32 - _style.y * swing * 2., -.7 * _settle)
	return Vector3(2.4 * (inhale - mood * swing) - 2.1 * _accent,
		_style.y * (2.4 * _settle - 1.6 * inhale), _style.y * (3.6 * swing + 1.7 * gesture))

func _pose() -> void:
	var t := clock + role * 2.344
	var breath := sin(t * (1.37 + role * .122))
	var idle := sin(t * .84 + .23 * sin(t * 2.3))
	var strength := .25 if reduce else 1.
	var beat := smoothstep(0., .37, event_time) * (1. - smoothstep(.88, 1.64, event_time))
	var answer := smoothstep(.17, .62, event_time) * (1. - smoothstep(1.85, 2.66, event_time))
	var speaking := smoothstep(.0, .23, event_time) * (1. - smoothstep(speech_seconds - .2, speech_seconds, event_time))
	_voice = lerpf(_voice, speaking, _blend)
	_mouth = lerpf(_mouth, _voice * _articulation(), 1. - pow(1. - _blend, 2.))
	var phoneme := _mouth
	var down := action in ["late", "reject"]
	var emphasis := action in ["accept", "serve"]
	var show_item := answer if action == "inspect" else 0.
	var scan_time := event_time if action in ["accept", "inspect"] else clock
	scan_time = fmod(scan_time, 6.5)
	var scan := 0.
	if _confirmed and not reduce:
		scan = smoothstep(.1, .85, scan_time) * (1. - smoothstep(1.72, 2.6, scan_time))
		show_item = maxf(show_item, scan)
	_prop_focus = lerpf(_prop_focus, maxf(show_item, .45 if pointed_at else 0.), _blend * .52)
	var nod := sin(event_time * 8.) * beat * (4.7 if emphasis else 2.3)
	var no := sin(event_time * 9.) * beat * 7. if down else 0.
	# Stagger the first blink and vary the interval with each idle cycle.
	var blink := fmod(t + 1.23 + .31 * sin(t * .77), 4.29 - role * .41)
	var eyes := smoothstep(.0, .06, blink) * (1. - smoothstep(.1, .19, blink))
	var lean := (attention * 14. + beat * (14. if not down else -16.)) * strength
	var live := _film and not reduce
	var phrasing := Vector3.ZERO
	if live:
		phrasing = _performance(t, breath, answer, -1. if down else 1.)
	else:
		_shift("Spine", idle * strength * 1.9, (.8 + breath * 1.6) * strength, 0.)
	_shift("Chest", 0., breath * 1.6 * strength, lean)
	_rotate("Neck", (breath * .56 - nod * .42 + _turn.y * .35) * strength,
		(gaze * 2.2 + _turn.x * .28) * strength, 0.)
	var glance := sin(.67 * t) * 2.3 * (1. - attention)
	var look_down := _prop_focus * (9. if role < 2 else 6.)
	if voyager and voyager.id == 4:
		look_down += (1. - attention) * 9.
	if voyager and voyager.id == 26:
		look_down += (1. - attention) * 12.
	var look_right := _prop_focus * (5. if role >= 2 else 1.5)
	var stance := Vector3.ZERO
	if face != null:
		stance = face.stance * (1. - .68 * attention)
		nod += _voice * face.expression * (sin(event_time * 5.6) * 1.45 + sin(t * 2.9) * .65)
	var eye_mark := _eyes if live else gaze
	var lower := _lower if live else _prop_focus
	if voyager and voyager.id == 26:
		lower = maxf(lower, .86 * (1. - attention))
		eye_mark = lerpf(eye_mark, .62, lower)
		look_right += 12. * lower
	if voyager:
		voyager.animate(t, phoneme, reduce, eye_mark, lower, eyes, scan)
	stance += phrasing
	_rotate("Head", (stance.x + nod - (1. - attention) * (1. if role < 2 else 5.2) + _turn.y * .65 - look_down) * strength,
		(stance.y + gaze * 7. + glance + no + _turn.x * .72 + look_right) * strength,
		(stance.z + idle * .93 + beat * (3.3 if down else -1.4)) * strength)
	_rotate("Jaw", -phoneme * 4.2, 0., 0.)
	if face != null:
		var collar := face.seat_neck(rig, joints)
		if hood_fabric != null:
			collar.origin *= PX
			hood_fabric.set_shader_parameter("shoulders", collar)
		var mood := answer * (.64 if emphasis else -.68 if down else .16) + .12 * idle + face.brow_bias * .38
		var lift := beat * (-.5 if down else .73 if action == "explain" else .38) + phoneme * .18
		if live:
			lift += .39 * _accent - .13 * _settle
			mood += (.14 if emphasis else -.14 if down else .06) * _settle
			face.face_material.set_shader_parameter("attention", attention)
		var eye_turn := clampf(eye_mark - stance.y * .046 + sin(t * 1.3) * .075, -1., 1.)
		face.animate(phoneme, _sample(_vowels), eyes, eye_turn, lower, lift, mood, _blend)
		if face.has_fans:
			face.waggle(t, attention, gaze, strength)
		if trunk != null:
			trunk.animate(t, breath, _voice, _prop_focus, gaze, strength, _blend)
		if shadow_eyes != null:
			shadow_eyes.set_shader_parameter("blink", eyes)
			shadow_eyes.set_shader_parameter("look", eye_turn)
	elif role != 1:
		var frown := -1. if down else 1.
		var lift := beat * frown * (5. if action == "explain" else 3.)
		var smile := answer * (3.2 if emphasis else -2.8 if down else .8)
		var narrow := .9 * answer if down else .0
		_shift("Lid.R", 0., -(6. * eyes + narrow), .3 * eyes)
		_shift("Lid.L", 0., -(5.8 * eyes + narrow), .3 * eyes)
		_shift("Brow.R", .0, lift + 1.2 * _voice, .32 * lift)
		_shift("Brow.L", .0, lift * .6 - eyes + .4 * _voice, .22 * lift)
		_shift("Cheek.R", -.57 * smile, smile - phoneme, .25 * smile)
		_shift("Cheek.L", .46 * smile, .75 * smile - phoneme, .18 * smile)
	costume.set_shader_parameter("blink", eyes)
	costume.set_shader_parameter("gaze", eye_mark)
	costume.set_shader_parameter("prop_focus", lower)
	costume.set_shader_parameter("speech", phoneme)
	costume.set_shader_parameter("phase", t)
	costume.set_shader_parameter("attention", maxf(attention, speaking))
	var pulse := .0
	var inflect := _settle * (1. if not down else -.55) if live else 0.
	var free := (1. - maxf(answer, _voice)) * (1. - .75 * attention) if not reduce else 0.
	var fidget := sin(t * 1.46) * free
	var pause := smoothstep(.35, .96, sin(t * .83)) * free
	match role:
		0:
			# Wrist counter-rotates to keep the mug mostly upright.
			var toast := (1. if emphasis else .58 if not down else .16) * answer * strength
			_rotate("Arm.R", 4. * toast, 0., toast * 2.)
			_rotate("Elbow.R", 8. * toast + inflect, toast * 3., -11. * toast)
			_rotate("Hand.R", -6. * toast - inflect, -2. * toast + show_item * 7. * strength, toast * 3.)
			_rotate("Tankard", 0., 0., toast * 3.)
			_shift("Hand.R", 0., toast * 7., show_item * 35. * strength)
			if _cup_shadow:
				var cup := rig.get_bone_global_pose(joints.Tankard).origin
				_cup_shadow.position = Vector3(cup.x, .845, cup.z)
				_cup_shadow.transparency = clampf((cup.y - .92) * 7., 0., .82)
			match guest:
				"Mara Dun": _rotate("Elbow.L", 3. * pause, -5. * pause, 0.)
				"Ada Slag": _rotate("Tankard", 0., 42. * fidget, 0.)
				"Iris Rime": _rotate("Elbow.R", 8. * toast + inflect + 10. * pause, toast * 3., -11. * toast - 7. * pause)
				"Juno Lux": _rotate("Hand.L", 6. * free * sin(t * 6.), 0., 0.)
				"Nia Reed": _rotate("Tankard", 9. * fidget, 0., toast * 3. - 13. * fidget)
				"Ola Keel": _rotate("Elbow.L", 0., 15. * pause, -7. * pause)
				"Reva Sol": _rotate("Tankard", -14. * pause, 28. * pause, 0.)
		1:
			var tap := maxf(0., sin((event_time - .26) * 12.)) * beat
			_rotate("Knuckles", tap * 8. * strength, 0., -tap * 4.)
			_shift("Hand.R", 0., tap * 4. * strength, 0.)
			# The fingers lift in sequence from the anchored case, then
			# curl back under their rings. Inspecting it draws a second roll.
			for digit in 4:
				var phase := (event_time - .07 * digit) * 10.
				var roll := maxf(0., sin(phase)) * maxf(beat, show_item)
				var flex := roll * 23. * strength
				_rotate("Finger%d" % digit, flex, 0., -flex * .19)
				_rotate("Tip%d" % digit, -flex * .58, 0., 0.)
			if not _confirmed:
				_rotate("Elbow.L", beat * -1.7, -answer * 1.4, -answer * 4.)
				_rotate("Hand.L", beat * 3.1 + 3. * inflect, -5. * inflect, answer * 8.)
			match guest:
				"Xylar":
					_validate_key(scan, scan_time)
					_rotate("Knuckles", 4. * pause, -4. * fidget, 0.)
				"Flashpoint": _rotate("Hand.L", 0., 0., answer * 8. + 48. * fidget)
				"Whiteout": _shift("Hand.L", 0., -39. * pause, 19. * pause)
				"Crosswire": _rotate("Elbow.L", -8. * fidget, 12. * fidget, 0.)
				"Moth": _rotate("Hand.L", 0., 58. * pause, 0.)
				"Undertow": _rotate("Knuckles", -12. * pause, 7. * fidget, 0.)
				"Mirage": _shift("Hand.L", 24. * fidget, -12. * pause, 0.)
			pulse = .4 + .6 * sin(t * 2.) + phoneme
		2:
			_rotate("Geode", 0., answer * 8., -answer * 4.)
			if instrument.activity == "CrewRoll":
				instrument.tally(clock, reduce)
				var wrist := rig.get_bone_global_pose(joints.Chest)
				wrist.origin = wrist * rig.get_bone_pose_position(joints["Arm.R"])
				var device := rig.get_bone_global_pose(joints.Geode)
				var push := instrument.moving.position + Vector3.RIGHT * (7. + 10. * (1. - instrument.travel))
				var fingertip := Vector3(-91., 27., -30.) / PX
				_reach_wrist(".R", wrist.affine_inverse() * (device * (push / PX - fingertip)),
					(wrist.basis.inverse() * device.basis).get_rotation_quaternion())
			else:
				_reach_control(instrument.work(t, free, show_item, reduce))
			pulse = strength * show_item
		3:
			var raise := (answer * (1. if emphasis else -.28 if down else .74) + .09 * (1. + idle)) * strength
			_rotate("Elbow.R", 3. * raise, 0., -4. * raise)
			_rotate("Elbow.L", 5. * raise, 0., 1. * raise)
			_shift("Hand.L", 0., 10. * raise, 1. * raise)
			_rotate("Slate", raise * 6. + 3. * inflect, -raise * 2. + inflect, 2. * raise)
			var swipe := show_item * sin((event_time - .35) * 5.)
			_rotate("Thumb", swipe * 11. * strength, 0., (sin(t*6.) * 5. - answer * 10. + swipe * 15.) * strength)
			match guest:
				"Dr. Mira Vance":
					var phase := 3. if reduce else fmod(clock, 4.25)
					var sweep := _graft.get_node("Sweep") as MeshInstance3D
					sweep.position.y = 4. + 83. * smoothstep(.18, 2.68, phase)
					sweep.visible = phase < 2.7
					_graft.get_node("Result").visible = phase >= 2.7
					_graft.rotation.y = .32 * fidget
					_rotate("Hand.R", -2. * pause, 2. * fidget, 0.)
				"Dr. Ember": _rotate("Slate", 6. * raise + 14. * pause, 0., 0.)
				"Dr. Neve": _shift("Hand.L", 0., 10. * raise + 21. * pause, -15. * pause)
				"Dr. Lumen": _rotate("Slate", 6. * raise, 12. * fidget, -17. * fidget)
				"Dr. Sorrel": _rotate("Hand.R", 0., 0., 14. * fidget)
				"Dr. Brine": _rotate("Slate", 6. * raise, -29. * pause, 0.)
				"Dr. Sirocco":
					_rotate("Hand.L", 4. * pause, -11. * pause, 0.)
					_rotate("Thumb", 8. * swipe, 0., free * 17. * maxf(0., sin(t * 8.)))
			pulse = .08 + .41 * raise
	costume.set_shader_parameter("accent", pulse)
