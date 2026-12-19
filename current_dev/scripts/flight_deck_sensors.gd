class_name FlightDeckSensors
extends RefCounted

const RANGES := [180.0, 360.0, 720.0]
const UPDATE_INTERVAL := 0.10
const MAX_RETURNS := 28
const GUN_RANGE := 490.0
const CrossingRock := preload("res://scripts/crossing_rock.gd")
const WARNING_WINDOW := 1.9
const EVASIVE_OFFSET := 4.0

var range_index := 1
var returns: Array[Dictionary] = []
var range_m: float:
	get: return RANGES[range_index]
var intercept_seconds := INF
var collision_seconds := INF
var escape_side := 0.0
var belt: MissionWorld
var lead_target: EnemyFighter
var lead_world := Vector3.ZERO
var below_horizon := 0.0
var horizon_bank := 0.0
var previous_time := -1.0
var previous_eye := Vector3.ZERO
var flight_id := 0
var last_range_index := -1
var previous_targets: Dictionary[int, Vector3] = {}
var lead_time := -1.0

func cycle_range() -> void:
	range_index = (range_index + 1) % RANGES.size()

func scan_approach(pilot: Camera3D, targets: Array[RangeTarget]) -> void:
	# Time is frozen on approach. Report actual contacts without sampling
	# their fly-by velocities for the gun lead or warning of collisions.
	returns.clear()
	for target in targets:
		if not target.destroyed and target.visible and target.guided_lockable:
			_add_return(pilot.to_local(target.global_position), target_kind(target))
	_sort_returns()

func scan(pilot: Camera3D, state: FlightState, targets: Array[RangeTarget], missiles: Array[EnemyMissile], pickups: Array[MineralPickup], supplies: Array, tracked: EnemyFighter, cursor: Vector2, view: Camera3D = null) -> void:
	if view == null:
		view = pilot
	# The artificial horizon tracks each rendered bank. Contact scans stay at 10 Hz.
	var up := pilot.global_basis.inverse() * Vector3.UP
	horizon_bank = atan2(up.x, up.y)
	below_horizon = clampf(up.z, -1, 1)
	var now := state.elapsed
	var fresh := flight_id != state.get_instance_id() or now < previous_time
	if fresh or state.primary_level != 1:
		previous_targets.clear()
		lead_target = null
	if state.primary_level == 1 and (fresh or now != lead_time):
		_update_lead(pilot, view, targets, cursor, now - lead_time)
		lead_time = now
	var dt := now - previous_time
	if not fresh and dt >= 0.0 and dt < UPDATE_INTERVAL and last_range_index == range_index:
		return
	var velocity := -pilot.global_basis.z * state.speed
	if not fresh and dt >= 0.001 and dt < 0.5:
		velocity = (pilot.global_position - previous_eye) / dt
	previous_eye = pilot.global_position
	previous_time = now
	flight_id = state.get_instance_id()
	last_range_index = range_index
	returns.clear()
	intercept_seconds = INF
	collision_seconds = INF
	escape_side = 0.0
	var obstacles: Array[RangeTarget] = []
	for target in targets:
		if target.destroyed or not target.is_visible_in_tree() or not target.guided_lockable:
			continue
		if (target is EnemyFighter or target is PirateSkirmisher or target is FallingIce) and target.expired:
			continue
		var relative := target.aim_point() - pilot.global_position
		if relative.length_squared() > maxf(range_m, GUN_RANGE) ** 2:
			continue
		var local := pilot.global_basis.inverse() * relative
		var kind := target_kind(target)
		_add_return(local, kind, target == tracked)
		if target is EggShip or target is Asteroid:
			if is_instance_valid(belt):
				# Include crossing traffic and the full lateral steering range.
				if relative.length_squared() < 300.0 * 300.0:
					obstacles.append(target)
			else:
				var closing := velocity - _drift(target)
				var closest_time := relative.dot(closing) / maxf(1.0, closing.length_squared())
				if closest_time > 0 and closest_time < minf(collision_seconds, WARNING_WINDOW):
					if (relative - closing * closest_time).length() < target.collision_radius() + state.collision_radius:
						collision_seconds = closest_time
						escape_side = -1.0 if local.x > 0 else 1.0
	if not obstacles.is_empty():
		_scan_belt(state, pilot.global_position, obstacles)
	for missile in missiles:
		if not missile.active or missile.diverted:
			continue
		var relative := missile.global_position - pilot.global_position
		_add_return(pilot.global_basis.inverse() * relative, &"missile")
		var closing := missile.direction * EnemyMissile.SPEED - velocity
		var eta := -relative.dot(closing) / maxf(1.0, closing.length_squared())
		if eta > 0 and eta < minf(intercept_seconds, 4.0) and (relative + closing * eta).length() < state.collision_radius + 5.0:
			intercept_seconds = eta
	for cargo: MineralPickup in pickups:
		if cargo.active:
			_add_return(pilot.to_local(cargo.global_position), &"salvage")
	for supply: SupplyPickup in supplies:
		if supply.active and supply.is_visible_in_tree():
			_add_return(pilot.to_local(supply.global_position), &"salvage")
	_sort_returns()

func _update_lead(pilot: Camera3D, view: Camera3D, targets: Array[RangeTarget], cursor: Vector2, dt: float) -> void:
	# The sight follows the rendered target between 10 Hz radar sweeps.
	var incumbent := lead_target if is_instance_valid(lead_target) else null
	lead_target = null
	var positions: Dictionary[int, Vector3] = {}
	var best := INF
	var margin := 0.012 * view.get_viewport().get_visible_rect().size.y
	for target in targets:
		if not target is EnemyFighter or target.destroyed or target.expired or not target.guided_lockable or not target.is_visible_in_tree():
			continue
		var at := target.aim_point()
		var relative := at - pilot.global_position
		if relative.length_squared() >= GUN_RANGE ** 2 or pilot.global_basis.z.dot(relative) >= -1 or view.is_position_behind(at):
			continue
		var id := target.get_instance_id()
		positions[id] = at
		if not previous_targets.has(id) or dt <= 0.001 or dt >= 0.5:
			continue
		# Crossing silhouettes should not swap the lead on a one-pixel tie.
		var error := view.unproject_position(at).distance_to(cursor) - (margin if target == incumbent else 0.0)
		if error >= best:
			continue
		var velocity := (at - previous_targets[id]) / dt
		var intercept := plasma_intercept(relative, velocity)
		if intercept > 0.0:
			lead_target = target
			lead_world = at + velocity * intercept
			best = error
	previous_targets = positions

func _sort_returns() -> void:
	returns.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.priority < b.priority)
	if returns.size() > MAX_RETURNS:
		returns.resize(MAX_RETURNS)

static func _drift(target: RangeTarget) -> Vector3:
	if target is CrossingRock:
		return target.drift
	if target is Asteroid and target.fragment:
		return target.fragment_velocity
	return Vector3.ZERO

func _scan_belt(state: FlightState, eye: Vector3, obstacles: Array[RangeTarget]) -> void:
	# The director bends the path around each row of rocks. Extending a tangent
	# from the last camera sample predicts impacts even on a clear centre line.
	var frames: Array[Transform3D] = []
	var seconds := minf(WARNING_WINDOW, state.remaining_seconds())
	for i in range(1, ceili(seconds / UPDATE_INTERVAL) + 1):
		var distance := state.distance + state.speed * minf(i * UPDATE_INTERVAL, seconds)
		frames.append(belt.asteroid_course * FlightDirector.asteroid_frame(distance))
	var desired := state.steering_target()
	collision_seconds = _first_contact(state, eye, frames, obstacles, desired, 0)
	if is_inf(collision_seconds):
		return
	# Prefer a correction back toward centre. Only display an arrow when a
	# modest move in that direction clears every obstacle in the forecast.
	var inward := -1.0 if desired.x > 0 else 1.0
	for side: float in [inward, -inward]:
		if is_inf(_first_contact(state, eye, frames, obstacles, desired, side)):
			escape_side = side
			break

func _first_contact(state: FlightState, eye: Vector3, frames: Array[Transform3D], obstacles: Array[RangeTarget], desired: Vector2, side: float) -> float:
	var path := PackedVector3Array([eye])
	var offset := state.offset
	var response := state.response * (1.4 if state.power_mode == "engines" else 1.0)
	var remaining := state.remaining_seconds()
	for i in frames.size():
		var dt := minf(UPDATE_INTERVAL, remaining - i * UPDATE_INTERVAL)
		var t := i * UPDATE_INTERVAL + dt
		var goal := desired
		if side != 0 and t > 0.2:
			goal.x = clampf(goal.x + side * EVASIVE_OFFSET, -state.lateral_limit, state.lateral_limit)
		if t < state.roll_remaining:
			var angle := (state.roll_progress() + t / FlightState.ROLL_DURATION) * TAU
			goal += Vector2(state.roll_side * 2.8 * sin(angle), 1.4 * (1.0 - cos(angle)))
			var limits := Vector2(state.lateral_limit, FlightState.CORRIDOR.y)
			goal = goal.clamp(-limits, limits)
		offset = offset.lerp(goal, 1.0 - exp(-response * dt))
		if t <= state.evade_remaining:
			var progress := 1.0 - (state.evade_remaining - t) / FlightState.EVADE_DURATION
			offset.x = lerpf(state.evade_start_x, state.evade_target_x, smoothstep(0, 1, progress))
		elif t - dt < state.evade_remaining:
			offset.x = lerpf(state.evade_target_x, goal.x, 1.0 - exp(-response * (t - state.evade_remaining)))
		path.append(frames[i] * Vector3(offset.x, offset.y, 0))
	var first := INF
	for target in obstacles:
		var radius: float = target.collision_radius() + state.collision_radius
		var at := target.global_position
		var drift := _drift(target)
		for i in frames.size():
			var time := i * UPDATE_INTERVAL
			if time >= first:
				break
			var dt := minf(UPDATE_INTERVAL, remaining - time)
			var start := path[i] - at
			at += drift * dt
			var end := path[i + 1] - at
			var hit := Geometry3D.segment_intersects_sphere(start, end, Vector3.ZERO, radius)
			if not hit.is_empty():
				var fraction := start.distance_to(hit[0]) / maxf(0.001, start.distance_to(end))
				first = minf(first, time + dt * fraction)
				break
	return first

func _add_return(local: Vector3, kind: StringName, selected: bool = false) -> void:
	var distance := local.length()
	if distance > range_m or distance < 0.5:
		return
	var priority := distance / range_m
	if selected or kind == &"missile":
		priority -= 3.0
	elif kind == &"objective" or kind == &"salvage":
		priority -= 1.0
	returns.append({"point": Vector2(local.x, local.z) / range_m, "altitude": local.y, "distance": distance, "kind": kind, "selected": selected, "priority": priority})

static func target_kind(target: RangeTarget) -> StringName:
	if target is BossPart or target is DestructibleTower or target is RadarDish or target is WebNode or target is GateEmitter:
		return &"objective"
	if target is EggShip:
		return &"danger" if target.infested else &"salvage" if target.cargo else &"obstacle"
	if target is Asteroid:
		return &"danger" if target.volatile else &"salvage" if target.mineral else &"obstacle"
	if target is FallingIce:
		return &"obstacle"
	return &"hostile"

static func plasma_intercept(relative: Vector3, velocity: Vector3) -> float:
	# Solve |relative + velocity * t| = projectile_speed * t, then reject
	# intercepts beyond the gun's physical range.
	var a := velocity.length_squared() - PlasmaBolt.SPEED ** 2
	var b := 2.0 * relative.dot(velocity)
	var c := relative.length_squared()
	var t := -1.0
	if absf(a) < 0.001:
		if b < -0.001:
			t = -c / b
	else:
		var discriminant := b * b - 4.0 * a * c
		if discriminant >= 0:
			var first := (-b - sqrt(discriminant)) / (2.0 * a)
			var second := (-b + sqrt(discriminant)) / (2.0 * a)
			t = minf(first, second) if first > 0 and second > 0 else maxf(first, second)
	return t if t > 0 and t <= PlasmaBolt.RANGE / PlasmaBolt.SPEED else -1.0
