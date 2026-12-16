extends Node3D

const Art = preload("res://scripts/canopy_claw_art.gd")
const CONTACT := 2.5
const THROW_AT := 4.6
const LAND_AT := 5.95
# Plane of Xylo's swamp beneath the impact point, expressed in course-local metres.
var floor_offset := 0.0
var upper: MeshInstance3D
var forearm: MeshInstance3D
var wing: MeshInstance3D
var palm: MeshInstance3D
var shadow := MeshInstance3D.new()
var shadow_ink := ShaderMaterial.new()
var prints := PackedVector4Array()
var knuckles: Array[Node3D] = []
var second_joints: Array[Node3D] = []
var talons: Array[Node3D] = []
var hold := Vector3.ZERO
var eclipse := 0.0
var pilot_caught := false
var shake_enabled := true

func _ready() -> void:
	upper = Art.part("upper")
	forearm = Art.part("fore")
	wing = Art.part("wing")
	wing.extra_cull_margin = 9.0
	palm = Art.part("palm")
	add_child(upper)
	add_child(forearm)
	add_child(wing)
	add_child(palm)
	# Four hooked digits and one broad, opposable dewclaw.
	for i in 5:
		var socket := Node3D.new()
		var azimuth: float = [-1.61, -0.83, 0.035, 0.871, 2.57][i]
		var size: float = [0.87, 1.05, 1.11, 0.97, 1.12][i]
		socket.position = Vector3(sin(azimuth) * 4.57, -0.15, cos(azimuth) * 4.46)
		socket.rotation.y = azimuth
		socket.scale = Vector3.ONE * size
		palm.add_child(socket)
		var root := Art.part("root", i)
		socket.add_child(root)
		knuckles.append(root)
		var joint := Art.part("medial", i)
		joint.position.y = -4.9
		root.add_child(joint)
		second_joints.append(joint)
		var claw := Art.part("unguis", i)
		claw.position.y = -3.7
		joint.add_child(claw)
		talons.append(claw)
	prints.resize(20)
	var surface := PlaneMesh.new()
	surface.size = Vector2(72, 68)
	shadow.mesh = surface
	shadow_ink.shader = preload("res://shaders/canopy_shadow.gdshader")
	shadow.material_override = shadow_ink
	shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(shadow)
	advance_event(0, false)

func advance_event(age: float, reduced: bool) -> void:
	# A searching pass casts a shadow ahead of the wrist. Flare the fingers
	# and draw back for a second strike, still landing on the original mark.
	var entering := smoothstep(0.0, 1.20, age)
	var reaching := smoothstep(1.18 if reduced else 1.82, CONTACT, age)
	var searching := 0.0 if reduced else smoothstep(0.14, 0.94, age) * (1.0 - smoothstep(1.12, 1.74, age))
	var windup := 0.0 if reduced else smoothstep(1.20, 1.83, age) * (1.0 - reaching)
	var lifting := smoothstep(2.62, 5.38, age)
	var ready_at := Vector3(-15, 27, -8)
	var approach := Vector3(-44, 57, -29).lerp(ready_at, entering)
	approach += Vector3(13, -12, 5) * searching + Vector3(-3, 5, -5) * windup
	var grip := approach.lerp(Vector3.ZERO, reaching)
	hold = grip + Vector3(-46 * lifting, 82 * lifting, -18 * lifting)
	var curl := smoothstep(2.16, CONTACT, age)
	var roll := lerpf(-0.24, 0.0, reaching) - 0.48 * lifting + 0.43 * searching
	if pilot_caught and age >= CONTACT:
		var recoil := smoothstep(THROW_AT, THROW_AT + 0.8, age)
		hold = pilot_hold(minf(age, THROW_AT)) + Vector3(-35, 62, 10) * recoil
		roll = -0.30 * smoothstep(CONTACT, CONTACT + 0.9, age) + 0.18 * shake_wave(age)
		curl = 1.0 - smoothstep(THROW_AT - 0.08, THROW_AT + 0.13, age)
	palm.position = hold + Vector3.UP * 6.8
	palm.rotation = Vector3(-0.13 * (1.0 - reaching) - lifting * 0.30, -0.10 + 0.20 * entering - 0.6 * lifting, roll)
	var wrist := palm.transform * Vector3(0, 1.35, 0)
	var elbow := wrist + Vector3(-23.0 - 9.0 * reaching, 28.0 - 5.0 * entering, -8.0)
	_align(upper, elbow, elbow+Art.SHOULDER, Art.UPPER_LENGTH)
	_align(forearm, elbow, wrist, Art.FORE_LENGTH)
	wing.position = elbow
	wing.set_instance_shader_parameter(&"wrist_shift", wrist-elbow-Art.WRIST)
	for i in knuckles.size():
		var flick := 0.0 if reduced else sin(age * 4.3 + i * 1.41) * 0.065 * (1.0 - curl)
		var feel := searching * smoothstep(0.33, 0.84, age - i * 0.106)
		knuckles[i].rotation.x = lerpf(-0.92, -0.241, curl) + flick + 0.32 * feel - 0.14 * windup
		second_joints[i].rotation.x = lerpf(-0.05, 0.72+0.033*sin(i*2.6), curl) - flick + 0.55 * feel
		talons[i].rotation.x = lerpf(0.31, 0.921-0.057*sin(i*2.6), curl) + 0.51 * feel
	var overhead := maxf(entering, searching) * (1.0 - lifting)
	var cover := smoothstep(0.12, 1.85, age) if reduced else 0.30 * entering + 0.51 * searching + 0.70 * reaching
	eclipse = cover * (1.0 - smoothstep(2.95, 5.24, age)) * (0.53 if reduced else 1.0)
	_project_grip(wrist, elbow, overhead * (0.48 if reduced else 0.72 - 0.21 * windup))
	visible = age >= 0 and age < 5.5

func _align(segment: MeshInstance3D, start: Vector3, end: Vector3, native_length: float) -> void:
	var axis := end.direction_to(start)
	var side := axis.cross(Vector3.BACK).normalized()
	segment.transform = Transform3D(Basis(side, axis*(start.distance_to(end)/native_length), side.cross(axis).normalized()), start)

func _imprint(point: Vector3, radius: float) -> Vector4:
	var p := point-shadow.position
	return Vector4(p.x, p.z, maxf(0.0,p.y), radius)

func _project_grip(wrist: Vector3, elbow: Vector3, density: float) -> void:
	# Project the same animated joints that close around the craft. The
	# shadow follows the searching sweep even with reduced motion enabled.
	shadow.position = Vector3(palm.position.x-5.2, -floor_offset+0.13, palm.position.z-1.3)
	shadow_ink.set_shader_parameter(&"density", density)
	shadow_ink.set_shader_parameter(&"palm", _imprint(palm.position, 5.21))
	shadow_ink.set_shader_parameter(&"wrist", _imprint(wrist, 3.81))
	shadow_ink.set_shader_parameter(&"elbow", _imprint(elbow, 6.61))
	for i in knuckles.size():
		var socket := knuckles[i].get_parent() as Node3D
		var root := palm.transform * socket.transform * knuckles[i].transform
		var joint := root * second_joints[i].transform
		var claw := joint * talons[i].transform
		var size := socket.scale.x
		prints[i*4] = _imprint(root.origin, 1.52*size)
		prints[i*4+1] = _imprint(joint.origin, 1.08*size)
		prints[i*4+2] = _imprint(claw.origin, 0.82*size)
		prints[i*4+3] = _imprint(claw*Art.hook_tip(i), 0.19*size)
	shadow_ink.set_shader_parameter(&"joints", prints)

func grasp_point() -> Vector3:
	return to_global(hold)

func shake_wave(t: float) -> float:
	var envelope := smoothstep(3.18, 3.47, t) * (1.0 - smoothstep(4.21, 4.43, t))
	return envelope * sin((t - 3.18) * 15.4) if shake_enabled else 0.0

func pilot_hold(t: float) -> Vector3:
	var lift := smoothstep(CONTACT, 3.52, t)
	var windup := smoothstep(4.16, 4.44, t)
	var fling := smoothstep(4.44, THROW_AT, t)
	return Vector3(-8, 25, -10) * lift + Vector3(-5, 4, 4) * windup + Vector3(9, -5, -13) * fling + Vector3(2.8, 0.85, 0) * shake_wave(t)

# Maximum shadow lies under the reaching forearm. Pilots well outside its
# footprint retain their local daylight; HUD and instruments are handled by
# their normal cockpit path.
func eclipse_strength(viewer_global: Vector3) -> float:
	var point := to_local(viewer_global)
	var nearest := Geometry3D.get_closest_point_to_segment(Vector3(point.x, 0, point.z), Vector3(-90, 0, -17), Vector3(4, 0, 3))
	var range_m := Vector2(point.x - nearest.x, point.z - nearest.z).length()
	return eclipse * (1.0 - smoothstep(38.0, 228.0, range_m)) * (1.0 - smoothstep(70.0, 150.0, absf(point.y)))
