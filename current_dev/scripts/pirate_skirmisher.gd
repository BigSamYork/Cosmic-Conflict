class_name PirateSkirmisher
extends RangeTarget

signal missile_requested(origin: Vector3, direction: Vector3)

const BOUNTY: int = 80
const SPEED: float = 50.0
const LIFETIME: float = 14.0
const CLEARANCE_RADIUS: float = 2.4

var course: Transform3D = Transform3D.IDENTITY
var age: float = 0.0
var engaged: bool = false
var expired: bool = false
var cooldown: float = 1.0
const Discharge := preload("res://scripts/discharge_art.gd")
const Art := preload("res://scripts/industrial_art.gd")
var wakes: Array[EngineWake] = []
var glints: Array[MeshInstance3D] = []
var engine: MeshInstance3D
var stun_remaining: float = 0.0
var biological: bool = false

func _ready() -> void:
	collision_layer = 2
	collision_mask = 0
	armor = ceili(5 * health_scale)
	var model: Node3D = XyloArt.hive_mother() if biological else EncounterArt.pirate_skirmisher()
	if biological:
		# Encounter guardians travel nose first along the rail. The same
		# organism on the cinematic rig faces aft toward the camera.
		model.rotate_y(PI)
		model.scale = Vector3.ONE * 0.7
	else:
		engine = model.get_child(0)
	add_child(model)
	FleetArt.add_pilot_hull(model)
	var collider := CollisionShape3D.new()
	var shape := SphereShape3D.new()
	shape.radius = CLEARANCE_RADIUS
	collider.shape = shape
	add_child(collider)
	_exhaust(model)
	_update_pose()

func _exhaust(model: Node3D) -> void:
	var tint := Color("#b6cf64") if biological else Color("#ffac54")
	if not biological:
		var mouths := FleetArt.engine_ports("pirate")
		var radii := FleetArt.engine_radii("pirate")
		for i in mouths.size():
			_stream(model, mouths[i], Vector3.BACK, radii[i], tint)
		return
	# The two outlets penetrate the moving abdominal cuticle through
	# its complete breathing cycle. Their measured roots are in the
	# unscaled hive_mother mesh, before the encounter's half turn.
	var tissue := Art.new()
	for side: float in [-1.0, 1.0]:
		var root := Vector3(side * 0.19, 0.086, -1.42948 if side < 0.0 else -1.435067)
		var axis := Vector3(side * 0.13, -0.23, -0.964).normalized()
		var mouth := root + axis * 0.069
		tissue.rod(root - axis * 0.121, mouth, 0.107, Color("#687345"), Art.FRAME, 14, 0.077)
		tissue.hoop(mouth, axis, 0.072, 0.023, Color("#798351"), Art.PAINT, 14, 6)
		tissue.rod(mouth - axis * 0.015, mouth + axis * 0.012, 0.055, Color("#4c542e"), Art.GLASS, 12)
		_stream(model, mouth + axis * 0.012, axis, 0.068, tint)
	model.add_child(tissue.instance(FleetArt.cuticle))

func _stream(model: Node3D, mouth: Vector3, axis: Vector3, radius: float, tint: Color) -> void:
	var wake := EngineWake.new()
	wake.mount(model, tint, EngineWake.Style.SPORE if biological else EngineWake.Style.JET, true)
	var frame := Basis.looking_at(-axis)
	wake.transform = Transform3D(frame, mouth)
	var width := radius * (6.95 if biological else 3.94)
	wake.scale = Vector3(width, width, 1.0)
	wakes.append(wake)
	var glint := Discharge.glow(tint, radius * 6.7, 0.017 if biological else 0.071, false, true)
	glint.transform = Transform3D(frame, mouth + axis * 0.014)
	model.add_child(glint)
	glints.append(glint)

func _thrust(remaining: float) -> void:
	var power := 1.0 - 0.93 * smoothstep(0.0, 0.38, remaining)
	for i in wakes.size():
		var phase_age := age + i * 0.136 + phase * 0.11
		var pressure := 0.93 + 0.057 * sin(phase_age * 9.8) + 0.021 * cos(phase_age * 19.6)
		wakes[i].scale.z = (0.338 if biological else 0.704) * pressure * (0.18 + 0.82 * power)
		wakes[i].advance(phase_age, power * pressure)
		Discharge.drive(glints[i], phase_age, power * pressure * (0.79 if biological else 0.91))

func animate(_time: float) -> void:
	pass

func advance(delta: float, pilot: Vector3, pilot_velocity: Vector3) -> void:
	if destroyed or expired:
		return
	age += delta
	if age >= LIFETIME:
		retire()
		return
	_update_pose(delta)
	if stun_remaining > 0:
		var blocked: float = minf(delta, stun_remaining)
		stun_remaining -= blocked
		if stun_remaining <= 0.0 and engine != null:
			engine.set_instance_shader_parameter(&"parked", false)
		delta -= blocked
		if delta <= 0:
			return
	if not engaged or global_position.distance_to(pilot) > 250:
		return
	cooldown -= delta
	if cooldown <= 0.0:
		var origin: Vector3 = to_global(Vector3(0, 0, 2.3))
		missile_requested.emit(origin, EnemyMissile.aim_direction(origin, pilot, pilot_velocity))
		cooldown += 3.8

func stun() -> void:
	stun_remaining = FlightState.EMP_STUN_DURATION
	if engine != null:
		engine.set_instance_shader_parameter(&"parked", true)
	_thrust(stun_remaining)
	engaged = true
	cooldown = maxf(cooldown, 1.0)

func _update_pose(delta := 0.0) -> void:
	var distance: float = travel + age * SPEED
	var frame: Transform3D = FlightDirector.asteroid_frame(distance)
	# Stay inside the existing clear center lane, rather than clipping the rocks.
	frame.origin += frame.basis * Vector3(sin(age * 1.7 + phase) * 0.5, cos(age * 1.3 + phase) * 0.4, 0)
	global_transform = course * frame
	rotate_object_local(Vector3.FORWARD, sin(age * 1.7 + phase) * 0.35)
	_thrust(maxf(0.0, stun_remaining - delta))

func receive_hit(damage: int = 1) -> bool:
	if expired:
		return false
	engaged = true
	return super.receive_hit(damage)

func retire() -> void:
	expired = true
	collision_layer = 0
	hide()
