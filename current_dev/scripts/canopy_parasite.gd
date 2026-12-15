class_name CanopyParasite
extends Node3D

const ROLL_WINDOW := 1.2
const LEAP := 0.58
const LATCH := 15.0
const SLIDE := 0.85
const BITES := 5
const INTERVAL := LATCH / BITES
const HULL_FRACTION := 0.10
const SKIN := preload("res://shaders/canopy_skin.gdshader")
const BREACH_TIME := 1.65 # Seconds after latch.
const BODY_DEPTH := 1.45
const CLOSE_DEPTH := 1.20
const MOUTH := Vector3(0, 0.05, 0.44)
const THROAT := Vector3(0, 0.05, 0.18)
const CENTER_MOUTH := Vector2(0.475, 0.318)
# Local Z of the flattened toe pads on the pilot-facing side of the mesh.
const PAD_PLANE := 0.49

var age := 0.0
var bites := 0
var dislodged := false
var emergence: Vector3
var lean := 0.0
var pilot: Camera3D
var reduced_motion := false
var body := MeshInstance3D.new()
var tongue := MeshInstance3D.new()
var muscle := ShaderMaterial.new()
var breached := false
var made_hole := false
var wound: MeshInstance3D
var toe_prints := Node3D.new()
var film := ShaderMaterial.new()
var skin := ShaderMaterial.new()
var legs := PackedVector4Array()

func launch(camera: Camera3D, at: Vector3, tilt: float, reduced: bool) -> void:
	pilot = camera
	# Solve the intercept in the pilot's frame. A ship at belt speed can
	# pass the broken egg before the hatchling reaches the canopy.
	emergence = pilot.to_local(at)
	lean = tilt
	reduced_motion = reduced
	pilot.add_child(self)
	body.mesh = FleetArt.mesh_for("canopy_parasite", "ground")
	skin.shader = SKIN
	body.material_override = skin
	legs.resize(8)
	add_child(body)
	add_child(toe_prints)
	var pad := QuadMesh.new()
	pad.size = Vector2(0.334, 0.318)
	film.shader = preload("res://shaders/canopy_contact.gdshader")
	pad.material = film
	# The eight toe centres come from the ventral mesh in build_walkers.py.
	for side in [-1.0, 1.0]:
		for j in range(4):
			var toe := MeshInstance3D.new()
			toe.mesh = pad
			toe.set_instance_shader_parameter(&"pad_index", float(toe_prints.get_child_count()))
			toe.position = Vector3(side * (1.49 + 0.13*cos(j)), 1.07 - 0.77*j, PAD_PLANE + 0.004)
			if lean < 0.0:
				# The close latch braces the outer feet across the upper windshield.
				toe.position += Vector3(0.345, 0.36, 0.0) * smoothstep(0.52, 1.37, absf(toe.position.x))
			toe.rotation.z = side * (0.48 - 0.24*j)
			toe.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			toe_prints.add_child(toe)
	# The shader bends the rings along two curves that share a tangent at
	# the opening in the glass.
	var tube := CylinderMesh.new()
	tube.rings = 99
	tube.radial_segments = 32
	tube.cap_top = false
	tube.cap_bottom = false
	tongue.mesh = tube
	muscle.shader = preload("res://shaders/canopy_tongue.gdshader")
	tongue.material_override = muscle
	tongue.custom_aabb = AABB(Vector3(-5, -5, -5), Vector3(10, 10, 10))
	add_child(tongue)
	var hook_rings := CylinderMesh.new()
	hook_rings.rings = 23
	hook_rings.radial_segments = 14
	hook_rings.cap_top = false
	hook_rings.cap_bottom = false
	for index in range(4):
		var claw := MeshInstance3D.new()
		claw.mesh = hook_rings
		claw.material_override = muscle
		claw.custom_aabb = tongue.custom_aabb
		claw.set_instance_shader_parameter(&"claw_index", float(index))
		tongue.add_child(claw)
	advance(0.0)

func can_shake_off() -> bool:
	var next_bite := LEAP + (bites + 1) * LATCH / BITES
	return breached and not dislodged and bites < BITES and age >= next_bite - ROLL_WINDOW

func shake_off() -> void:
	if can_shake_off():
		dislodged = true
		# Use the existing peel animation without charging any skipped bites.
		age = LEAP + LATCH

# Return newly due bites, including every crossed boundary on a long physics step.
func advance(delta: float) -> int:
	age += delta
	var attached_time := clampf(age - LEAP, 0.0, LATCH)
	var due := bites if dislodged else mini(BITES, floori(attached_time * BITES / LATCH + 0.000001))
	var count := due - bites
	bites = due
	var rect := pilot.get_viewport().get_visible_rect()
	var close_latch := lean < 0.0
	var depth := CLOSE_DEPTH if close_latch else BODY_DEPTH
	var half_height := pilot.project_position(rect.get_center(), depth).distance_to(
		pilot.project_position(Vector2(rect.get_center().x, rect.position.y), depth))
	var reach := clampf(age / LEAP, 0, 1)
	var release := clampf((age - LEAP - LATCH) / SLIDE, 0, 1)
	body.set_instance_shader_parameter(&"grip_age", attached_time * (0.3 if reduced_motion else 1.0))
	var peel := smoothstep(0.34, 0.86, release)
	var pressure := smoothstep(0.76, 1.0, reach) * (1.0 - peel)
	body.set_instance_shader_parameter(&"pressure", pressure)
	body.set_instance_shader_parameter(&"wide_grip", pressure if close_latch else 0.0)
	# The toe pads arrest the fall. The abdomen carries on towards the
	# pilot, then the legs spring it back without moving the contact plane.
	var compression := 0.0 if reduced_motion else sin(29.0 * attached_time) * exp(-9.0 * attached_time)
	body.set_instance_shader_parameter(&"compression", compression)
	film.set_shader_parameter(&"squeeze", compression)
	var amplitude := 0.30 if reduced_motion else 1.0
	# Phase zero is the actual damage boundary. Load the rib cage before
	# the bite and pull the shoulders back as the jaw shuts.
	var beat := fposmod(attached_time, INTERVAL)
	var load_up := smoothstep(INTERVAL - 0.82, INTERVAL - 0.24, beat) * (1.0 - smoothstep(INTERVAL - 0.19, INTERVAL, beat))
	var snap := smoothstep(INTERVAL - 0.16, INTERVAL, beat) + (1.0 - smoothstep(0.0, 0.36, beat)) * smoothstep(0.4, 0.6, attached_time)
	snap *= 1.0 - smoothstep(0.0, 0.5, release)
	var gape := smoothstep(0.48, 1.25, attached_time) * (1.0 - smoothstep(LATCH - 0.58, LATCH, attached_time))
	skin.set_shader_parameter(&"jaw", Vector3(gape, load_up, snap) * amplitude)
	skin.set_shader_parameter(&"activity", amplitude)
	_pose_legs(age - LEAP, reach, release, (load_up - snap) * amplitude)
	body.set_instance_shader_parameter(&"left_lobe", _lobe_motion(age - LEAP, -1.0) * amplitude)
	body.set_instance_shader_parameter(&"right_lobe", _lobe_motion(age - LEAP, 1.0) * amplitude)
	var side := -1.0 if lean < 0.0 else 1.0
	# Keep a separate starboard foothold for another simultaneous hatch.
	var seat := pilot.to_local(pilot.project_position(rect.position + rect.size * Vector2(0.705, 0.27), depth))
	var latch_scale := Vector3.ONE * half_height * 0.26
	var roll := lean
	if close_latch:
		var fit := minf(1.0, rect.size.aspect() / (16.0 / 9.0))
		latch_scale = Vector3(0.556, 0.298, 0.395) * half_height * fit
		roll = lean * 0.5
		var mouth_offset := Basis(Vector3.BACK, roll) * (MOUTH * latch_scale)
		var mouth_pixel := rect.position + rect.size * CENTER_MOUTH
		seat = pilot.to_local(pilot.project_position(mouth_pixel, depth - mouth_offset.z)) - mouth_offset
	var remaining := pow(1.0 - reach, 3)
	if not reduced_motion:
		# A plain ease-out floats to a stop against the glass. Retain up to
		# 27 m/s of closing speed at impact, even for distant hatches.
		var momentum := minf(1.0, 27.0 * LEAP / maxf(emergence.distance_to(seat), 0.01))
		remaining += momentum * reach * reach * (1.0 - reach)
	position = emergence.lerp(seat, 1.0 - remaining)
	# The last pair lets go before the air stream takes the animal away.
	var lift := maxf(0.0, (release - 0.34) / 0.66)
	position.y += half_height * (sin(reach * PI) * 0.5 + 3.9 * lift * lift)
	position.x += lean * half_height * lift
	position.x += side * half_height * sin(reach * PI) * 0.9
	var bank := side * sin(reach * PI) * 0.87 * amplitude
	rotation = Vector3((1 - reach) * 0.95 - peel * 1.1 * amplitude, (1 - reach) * 0.65, roll + bank + lift * 1.12 * amplitude)
	scale = (Vector3.ONE * 1.6).lerp(latch_scale, reach)
	toe_prints.visible = reach >= 1.0 and release < 0.96
	if toe_prints.visible:
		# Residual suction rings stay on the pane throughout the roll away.
		toe_prints.transform = transform.affine_inverse() * Transform3D(Basis(Vector3.BACK, roll).scaled_local(latch_scale), seat)
		film.set_shader_parameter(&"residue", smoothstep(0.12, 0.96, release))
	if reach >= 1.0:
		_advance_tongue(attached_time, rect, side, half_height, depth, beat)
	else:
		tongue.hide()
	return count

func _pose_legs(t: float, reach: float, release: float, strain: float) -> void:
	# Delay the trailing side by half a step. Lock each toe as its own
	# suction seal forms, then free the lowermost pair first on departure.
	for i in legs.size():
		var row := i % 4
		var order := row * 2 + (1 if i >= 4 else 0)
		var touch := order * 0.028
		var planted := smoothstep(touch - 0.045, touch + 0.046, t)
		var detach := (7 - order) * 0.032
		var curl := smoothstep(detach, detach + 0.115, release)
		var fold := 1.0 - smoothstep(0.22 + touch, 0.92 + touch, reach + maxf(t, 0.0))
		var spring := maxf(0.0, t - touch)
		var push := sin(26.0 * spring) * exp(-6.3 * spring)
		push += (0.29 * sin(4.6 * t - i * 1.7) + 0.84 * strain) * planted
		if reduced_motion:
			fold *= 0.3
			push = 0.0
			curl *= 0.3
		legs[i] = Vector4(fold, planted, push, curl)
		var seal := toe_prints.get_child(i) as MeshInstance3D
		seal.visible = planted > 0.82
		seal.scale = Vector3.ONE * (0.52 + 0.48 * planted + 0.057 * push * (1.0-curl))
	skin.set_shader_parameter(&"legs", legs)

func _lobe_motion(t: float, side: float) -> Vector3:
	# Each side of the lower mantle lags the impact, then picks up the
	# tongue's side-to-side pull. The skin shader blends across the midline.
	var landed := maxf(t, 0.0)
	var rate := 11.0 + 0.9 * side
	var landing := exp(-2.4 * landed) * sin(rate * landed)
	var breach := maxf(t - BREACH_TIME, 0.0)
	var recoil := exp(-2.8 * breach) * sin((rate + 2.0) * breach)
	var pull := smoothstep(0.0, 0.55, breach) * (1.0 - smoothstep(LATCH - 1.0, LATCH, t))
	var swing := 0.034 * sin(t * (3.1 + 0.17 * side) + side * 0.45)
	swing += 0.18 * landing + 0.095 * recoil + pull * 0.105 * sin(2.33 * breach - 0.65 + side * 0.24)
	var stretch := -0.23 * landing + 0.14 * recoil + 0.052 * sin(t * 4.0 + side * 0.65)
	var peel := maxf(t - LATCH, 0.0)
	stretch += 0.21 * exp(-2.3 * peel) * sin(8.5 * peel)
	return Vector3(swing, stretch, 0.10 * landing - 0.13 * recoil + 0.031 * sin(t * 3.8 + side))

func _advance_tongue(t: float, rect: Rect2, side: float, half_height: float, depth: float, beat: float) -> void:
	var glass_depth := depth - scale.z * PAD_PLANE
	var pane_uv := Vector2(0.545, 0.385) if side < 0.0 else Vector2(0.645, 0.34)
	var pane_point := rect.position + rect.size * pane_uv
	var hole := pilot.to_local(pilot.project_position(pane_point, glass_depth))
	var since := maxf(t - BREACH_TIME, 0.0)
	if not breached and t >= BREACH_TIME:
		breached = true
		_puncture(side)
	if is_instance_valid(wound):
		wound.position = hole
		wound.scale = Vector3.ONE * half_height * glass_depth / depth * 0.72
		if made_hole:
			wound.set_instance_shader_parameter(&"opening", minf(1.0, 0.38 + since * 4.0))
			wound.set_instance_shader_parameter(&"shard_time", 0.7 if reduced_motion else minf(0.7, since))
	var retract := 1.0 - smoothstep(LATCH - 0.36, LATCH, t)
	# Probe the pane, recoil slightly, then drive through in a single jab.
	var press := smoothstep(BREACH_TIME - 0.68, BREACH_TIME, t)
	if not reduced_motion:
		press = 0.62 * smoothstep(0.97, 1.34, t) - 0.26 * smoothstep(1.34, 1.54, t) + 0.64 * smoothstep(1.54, BREACH_TIME, t)
	press *= retract
	tongue.visible = press > 0.005
	if not tongue.visible:
		return
	# Follow the initial breach with a feint, a held aim and a rapid
	# extension. Vary the attack side without drifting off the bite clock.
	var first := smoothstep(0.0, 0.14, since) * (1.0 - smoothstep(0.16, 0.59, since))
	var strike := smoothstep(2.48, 2.79, beat) + 1.0 - smoothstep(0.0, 0.43, beat)
	var feint := smoothstep(0.68, 1.27, beat) * (1.0 - smoothstep(1.27, 1.93, beat))
	var grasp := maxf(first, strike + feint * 0.51) * (0.48 if reduced_motion else 1.0)
	var sway := 0.38 if reduced_motion else 1.0
	var aim_center := Vector2(0.61, 0.465) if side < 0.0 else Vector2(0.484, 0.421)
	var sweep := Vector2(-side * 0.119 * sin(since * 1.74), 0.049 * cos(since * 2.2))
	sweep.x += side * 0.076 * strike
	var aim := rect.position + rect.size * (aim_center + sweep * sway)
	var tip := pilot.to_local(pilot.project_position(aim, lerpf(0.72, 0.324, grasp)))
	var local := transform.affine_inverse()
	var gate := THROAT.lerp(local * hole, press)
	var thrust := smoothstep(0.0, 0.34 if reduced_motion else 0.14, since) * retract
	# The aim depth already accounts for extension. Keep the wrist inside
	# the cockpit between strikes until the final withdrawal.
	var end := gate.lerp(local * tip, thrust)
	muscle.set_shader_parameter(&"mouth", THROAT)
	muscle.set_shader_parameter(&"gate", gate)
	muscle.set_shader_parameter(&"tip", end)
	muscle.set_shader_parameter(&"eye", local * Vector3.ZERO)
	muscle.set_shader_parameter(&"opened", thrust)
	muscle.set_shader_parameter(&"sway", sway)
	muscle.set_shader_parameter(&"pulse", t * (0.72 if reduced_motion else 1.0))
	# Hold the four hooks out as the tongue searches, then snap them inward.
	var opening := smoothstep(0.54, 1.16, beat) * (1.0 - smoothstep(1.25, 1.57, beat))
	opening += smoothstep(1.65, 1.97, beat) * (1.0 - smoothstep(2.26, 2.58, beat))
	opening += smoothstep(2.68, 2.79, beat) * (1.0 - smoothstep(2.81, 2.99, beat))
	muscle.set_shader_parameter(&"aperture", thrust * opening)

func _puncture(side: float) -> void:
	var slot := "PortPuncture" if side < 0.0 else "StarboardPuncture"
	wound = pilot.get_node_or_null(slot) as MeshInstance3D
	if wound != null:
		return
	made_hole = true
	wound = MeshInstance3D.new()
	wound.name = slot
	wound.mesh = QuadMesh.new()
	var glass := ShaderMaterial.new()
	glass.shader = preload("res://shaders/punctured_glass.gdshader")
	glass.set_shader_parameter(&"seed", 5.0 if side < 0.0 else 19.0)
	wound.material_override = glass
	wound.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	pilot.add_child(wound)
	wound.add_to_group(&"punctured_canopy")

func shadow_strength() -> float:
	if reduced_motion:
		return 0.0
	var arrival := smoothstep(LEAP - 0.24, LEAP + 0.11, age)
	var departure := smoothstep(LEAP + LATCH, LEAP + LATCH + SLIDE, age)
	return (0.68 if lean < 0.0 else 0.29) * arrival * (1.0 - departure)

func gripping() -> bool:
	return age >= LEAP and age < LEAP + LATCH + SLIDE

func finished() -> bool:
	return age >= LEAP + LATCH + SLIDE
