class_name FlightDirector
extends RefCounted

const TURN_RATE: float = 0.7
const DOGFIGHT_SPEED: float = 24.0
const BOSS_TURN_DURATION: float = 1.0
const UNDOCK_DURATION: float = 4.0
const ALIGN_DURATION: float = 4.0
const DESCENT_DURATION: float = 11.0
const VICTORY_DURATION: float = 1.0
const ASCENT_DURATION: float = 6.0
const BELT_TRANSFER_DURATION: float = 14.0
const STATION_APPROACH_DURATION: float = 12.0
const DOCK_DURATION: float = 14.0
const ASTEROID_SPEED: float = 48.0
const ASTEROID_DURATION: float = 60.0
const BELT_COAST_DURATION: float = 3.0
const BELT_CLIMB_DURATION: float = 10.0
const RADAR_RANGE: float = 220.0

var frame: Transform3D = FlightState.rail_frame(0)
var origin: Transform3D = frame
var tracked: EnemyFighter
var transition_time: float = 0.0
var transition_duration: float = 0.0
var transition_end: Transform3D
var control_points := PackedVector3Array()
var ground_course: Transform3D = Transform3D.IDENTITY
var ground_route: GroundRoute
var rotating: bool = false
var rotation_start: Quaternion
var follow_transition_path: bool = true
var transition_up := Vector3.UP
var contact_turn := Vector2.ZERO

func begin_phase(phase: String, entry: Transform3D, canyon_distance: float = 0.0) -> void:
	origin = entry
	frame = entry
	tracked = null
	contact_turn = Vector2.ZERO
	if phase.begins_with("ground"):
		frame = ground_course * FlightState.rail_frame(canyon_distance)
	elif phase == "asteroids":
		origin = entry * Transform3D(asteroid_frame(0).basis.inverse(), Vector3.ZERO)

func advance(phase: String, delta: float, distance: float, _elapsed: float, targets: Array[RangeTarget], stick: Vector2 = Vector2.ZERO, hold_heading: bool = false, autopilot := false, speed := DOGFIGHT_SPEED) -> void:
	match phase:
		"ground", "ground_boss":
			frame = ground_course * (GroundRoute.frame(distance) if ground_route != null and ground_route.selected else FlightState.rail_frame(distance))
		"orbit":
			# Sensors always identify a contact. Only the fitted autopilot
			# can point the nose at it. Holding the line overrides either mode.
			var authority := 0.0 if autopilot else smoothstep(0.18, 0.94, stick.length())
			if not is_instance_valid(tracked) or tracked.destroyed or tracked.expired:
				tracked = select_target(frame, targets)
			if autopilot and is_instance_valid(tracked) and not hold_heading:
				var direction: Vector3 = tracked.global_position - frame.origin
				if direction.length_squared() > 0.01:
					var horizontal: float = Vector2(direction.x, direction.z).length()
					direction.y = clampf(direction.y, -horizontal * 0.7, horizontal * 0.7)
					if direction.length_squared() < 0.0001:
						direction = -frame.basis.z
					var desired: Quaternion = Basis.looking_at(direction.normalized(), Vector3.UP).get_rotation_quaternion()
					var current: Quaternion = frame.basis.get_rotation_quaternion()
					var angle: float = current.angle_to(desired)
					frame.basis = Basis(current.slerp(desired, minf(1.0, TURN_RATE * delta / maxf(angle, 0.0001))))
			if authority > 0.0 and not hold_heading:
				var heading := -frame.basis.z
				var yaw := atan2(-heading.x, -heading.z) - stick.x * delta * authority * 1.25
				var pitch := clampf(asin(clampf(heading.y, -1, 1)) - stick.y * delta * authority, -1.16, 1.16)
				var manual := Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, pitch)
				# Auto-pursuit can have some bank. Don't erase it in one frame at the stick threshold.
				var from := frame.basis.get_rotation_quaternion()
				var to := manual.get_rotation_quaternion()
				frame.basis = Basis(from.slerp(to, minf(1, 2.0 * delta / maxf(from.angle_to(to), 0.0001))))
			if not contact_turn.is_zero_approx():
				var impulse := contact_turn * (1.0 - exp(-8.0 * delta))
				frame.basis = frame.basis * Basis(Vector3.UP, impulse.x) * Basis(Vector3.RIGHT, impulse.y)
				contact_turn -= impulse
			frame.origin -= frame.basis.z * speed * delta
		"orbit_boss":
			frame = origin.translated_local(Vector3.FORWARD * distance)
		"asteroids":
			frame = origin * asteroid_frame(distance)

static func select_target(pilot: Transform3D, targets: Array[RangeTarget]) -> EnemyFighter:
	var best: EnemyFighter
	var score: float = INF
	for target in targets:
		if not target is EnemyFighter or not target.dogfight or target.destroyed or target.expired:
			continue
		var relative: Vector3 = target.global_position - pilot.origin
		var candidate: float = relative.length() + 55.0 * (1.0 - (-pilot.basis.z).dot(relative.normalized()))
		if candidate < score:
			best = target
			score = candidate
	return best

static func radar_position(pilot: Transform3D, location: Vector3) -> Vector2:
	var local: Vector3 = pilot.basis.inverse() * (location - pilot.origin)
	return (Vector2(local.x, local.z) / RADAR_RANGE).limit_length(1.0)

static func orbital_boss_entry(start: Transform3D) -> Transform3D:
	var forward: Vector3 = -start.basis.z
	var heading := Vector3(forward.x, 0, forward.z).normalized().rotated(Vector3.UP, -PI * 0.5)
	var intercept_leg: float = 30.0 * BOSS_TURN_DURATION
	return Transform3D(Basis.looking_at(heading), start.origin + (forward + heading) * intercept_leg)

static func asteroid_point(distance: float) -> Vector3:
	return Vector3(10.0 * sin(distance * 0.012), 5.0 * sin(distance * 0.017), -distance)

static func asteroid_frame(distance: float) -> Transform3D:
	var tangent: Vector3 = (asteroid_point(distance + 0.5) - asteroid_point(distance - 0.5)).normalized()
	return Transform3D(Basis.looking_at(tangent), asteroid_point(distance))

static func asteroid_station(course: Transform3D, distance: float) -> Transform3D:
	var coast_end: Transform3D = course * asteroid_frame(distance + ASTEROID_SPEED * BELT_COAST_DURATION)
	var station: Transform3D = coast_end * Transform3D(Basis.IDENTITY, Vector3(0, 0, -850))
	station.origin.y = coast_end.origin.y + 520
	return station

static func transition_path(start: Transform3D, end: Transform3D, duration: float, start_speed: float, end_speed: float) -> PackedVector3Array:
	var transit := FlightDirector.new()
	transit.frame = start
	transit.begin_transition(end, duration, start_speed, end_speed)
	var points := PackedVector3Array([start.origin])
	for _i in range(90):
		transit.advance_transition(duration / 90)
		points.append(transit.frame.origin)
	return points

func begin_transition(end: Transform3D, duration: float, start_speed: float, end_speed: float, follow_path: bool = true, path_up := Vector3.UP) -> void:
	rotating = false
	follow_transition_path = follow_path
	transition_up = path_up
	rotation_start = frame.basis.get_rotation_quaternion()
	transition_time = 0.0
	transition_duration = duration
	transition_end = end
	control_points = PackedVector3Array([
		frame.origin,
		frame.origin - frame.basis.z * start_speed * duration / 3.0,
		end.origin + end.basis.z * end_speed * duration / 3.0,
		end.origin])

func begin_turn(end_basis: Basis, duration: float) -> void:
	rotating = true
	transition_time = 0
	transition_duration = duration
	transition_end = Transform3D(end_basis, frame.origin)
	rotation_start = frame.basis.get_rotation_quaternion()

func advance_transition(delta: float) -> bool:
	transition_time = minf(transition_duration, transition_time + delta)
	var t: float = transition_time / transition_duration
	if rotating:
		frame.basis = Basis(rotation_start.slerp(transition_end.basis.get_rotation_quaternion(), smoothstep(0, 1, t)))
		if transition_time >= transition_duration:
			frame = transition_end
			return true
		return false
	var a: Vector3 = control_points[0].lerp(control_points[1], t)
	var b: Vector3 = control_points[1].lerp(control_points[2], t)
	var c: Vector3 = control_points[2].lerp(control_points[3], t)
	var d: Vector3 = a.lerp(b, t)
	var e: Vector3 = b.lerp(c, t)
	frame.origin = d.lerp(e, t)
	if not follow_transition_path:
		frame.basis = Basis(rotation_start.slerp(transition_end.basis.get_rotation_quaternion(), smoothstep(0, 1, t)))
	elif d.distance_squared_to(e) > 0.000001:
		frame.basis = Basis.looking_at((e - d).normalized(), transition_up)
	if transition_time >= transition_duration:
		frame = transition_end
		return true
	return false
