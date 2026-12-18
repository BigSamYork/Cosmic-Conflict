extends RefCounted
## Coordinates are metres on the deck (world X, Z). The trolley runs on
## rails. Cable deflection and its velocity continue after the brakes engage.

const SEC := 85.0
const LOADS := 3
const PER_LOAD := 6
const STRIKES := 3
const CYCLE := 2.4
const LOCKOUT := 1.6
const EDGE := Vector2(6.95, 4.96)
const LABELS := ["A", "B", "C"]
const FREIGHT := ["Coolant", "Spares", "Fuel cells"]
const TINT := [Color("#4fdaf9"), Color("#ffbc47"), Color("#fc7e62")]
const MASS := [1.05, 0.86, 1.24]

var seed_value: int
var elapsed := 0.0
var completed := 0
var strikes := 0
var carrying := false
var started := false
var awaiting_input := false
var position := Vector2.ZERO
var velocity := Vector2.ZERO
var swing := Vector2.ZERO
var swing_speed := Vector2.ZERO
var cycle := 0.0
var lockout := 0.0
var instructions := ""
var notice_time := 0.0
var sources: Array[Vector2] = []
var berths: Array[Vector2] = []
var order := PackedInt32Array([0, 1, 2])

func _init(seed_number: int, state := {}) -> void:
	seed_value = seed_number
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_number
	var racks := order.duplicate()
	var docks := order.duplicate()
	for row in [racks, docks, order]:
		for i in range(row.size() - 1, 0, -1):
			var j := rng.randi_range(0, i)
			var swap: int = row[i]
			row[i] = row[j]
			row[j] = swap
	# Every manifest includes a cross-deck transfer.
	if racks == docks:
		docks.push_back(docks[0])
		docks.remove_at(0)
	for i in LOADS:
		sources.append(Vector2((racks[i] - 1) * 5.3 + rng.randf_range(-0.47, 0.47), rng.randf_range(2.69, 3.90)))
		berths.append(Vector2((docks[i] - 1) * 5.25, -3.48))
	if valid_state(state) and int(state.seed) == seed_number:
		elapsed = state.elapsed
		completed = int(state.completed)
		strikes = int(state.strikes)
		carrying = state.carrying
		position = Vector2(state.x, state.z)
		velocity = Vector2(state.vx, state.vz)
		swing = Vector2(state.sx, state.sz)
		swing_speed = Vector2(state.wx, state.wz)
		cycle = state.cycle
		lockout = state.lockout
		started = state.started
		awaiting_input = started and not done()

func snapshot() -> Dictionary:
	return {"seed": seed_value, "elapsed": elapsed, "completed": completed, "strikes": strikes,
		"started": started, "carrying": carrying, "cycle": cycle, "lockout": lockout,
		"x": position.x, "z": position.y, "vx": velocity.x, "vz": velocity.y,
		"sx": swing.x, "sz": swing.y, "wx": swing_speed.x, "wz": swing_speed.y}

static func _number(value: Variant, low: float, high: float, whole := false) -> bool:
	return (value is int or value is float) and is_finite(value) and value >= low and value <= high and (not whole or floorf(value) == value)

static func valid_state(state: Dictionary) -> bool:
	if state.size() != 16 or not _number(state.get("seed"), 0, 2147483647, true) \
			or not _number(state.get("elapsed"), 0, SEC) or not _number(state.get("completed"), 0, LOADS, true) \
			or not _number(state.get("strikes"), 0, STRIKES, true) or not state.get("carrying") is bool \
			or not state.get("started") is bool or not _number(state.get("cycle"), 0, CYCLE) \
			or not _number(state.get("lockout"), 0, LOCKOUT):
		return false
	if not _number(state.get("x"), -EDGE.x, EDGE.x) or not _number(state.get("z"), -EDGE.y, EDGE.y) \
			or not _number(state.get("vx"), -3, 3) or not _number(state.get("vz"), -3, 3) \
			or not _number(state.get("sx"), -0.61, 0.61) or not _number(state.get("sz"), -0.61, 0.61) \
			or not _number(state.get("wx"), -4, 4) or not _number(state.get("wz"), -4, 4):
		return false
	if state.completed == LOADS and (state.strikes == STRIKES or state.carrying or state.cycle > 0 or state.lockout > 0):
		return false
	if state.lockout > 0 and (state.cycle > 0 or state.strikes == 0):
		return false
	if state.strikes == STRIKES and state.lockout == 0:
		return false
	if state.cycle > 0 and (state.vx != 0 or state.vz != 0 or state.wx != 0 or state.wz != 0):
		return false
	if not state.started:
		return state.elapsed == 0 and state.completed == 0 and state.strikes == 0 and not state.carrying \
			and state.cycle == 0 and state.x == 0 and state.z == 0 and state.vx == 0 and state.vz == 0 \
			and state.sx == 0 and state.sz == 0 and state.wx == 0 and state.wz == 0
	var minimum: float = (2 * state.completed + int(state.carrying)) * CYCLE
	if state.cycle > 0:
		minimum += CYCLE - state.cycle
	return state.elapsed + 0.0001 >= minimum

func pay() -> int:
	return completed * PER_LOAD

func done() -> bool:
	return completed >= LOADS or strikes >= STRIKES or elapsed >= SEC

func cargo() -> int:
	return order[mini(completed, LOADS - 1)]

func target() -> Vector2:
	return berths[cargo()] if carrying else sources[cargo()]

func hook() -> Vector2:
	return position + swing

func margin() -> float:
	return (0.53 if carrying else 0.62) - completed * 0.07

func ready() -> bool:
	return not done() and cycle <= 0.0 and lockout <= 0.0 and hook().distance_to(target()) <= margin() \
		and velocity.length() <= 0.67 and swing_speed.length() <= 0.56 and swing.length() <= 0.16

func progress() -> float:
	return 1.0 - cycle / CYCLE if cycle > 0.0 else 0.0

func attached() -> bool:
	return carrying != (progress() >= 0.5)

func _notice(text: String) -> void:
	instructions = text
	notice_time = 1.65

func interact() -> bool:
	if done():
		return false
	var resuming := awaiting_input
	awaiting_input = false
	started = true
	if cycle > 0 or lockout > 0 or (resuming and not ready()):
		return false
	if ready():
		cycle = CYCLE
		velocity = Vector2.ZERO
		swing_speed = Vector2.ZERO
		notice_time = 0.0
		return true
	if hook().distance_to(target()) < margin() + 0.45:
		_notice("Release the controls to steady the hook" if velocity.length() > 0.67 else "Center the hook and wait for green")
		return false
	var wrong_crate := false
	for source in sources:
		if hook().distance_to(source) < 1.32:
			wrong_crate = true
	if carrying or wrong_crate:
		strikes += 1
		lockout = LOCKOUT
		_notice("Unsafe release blocked" if carrying else "Wrong freight selected")
	else:
		_notice("Move to the marked crate")
	return false

func advance(delta: float, axis: Vector2) -> void:
	if done() or delta <= 0.0:
		return
	if not axis.is_zero_approx():
		started = true
		awaiting_input = false
	if not started or awaiting_input:
		return
	var left := minf(delta, SEC - elapsed)
	while left > 0 and not done():
		var dt := minf(left, 1.0 / 60.0)
		left -= dt
		elapsed = minf(SEC, elapsed + dt)
		if SEC - elapsed < 0.000001:
			elapsed = SEC
		notice_time = maxf(0, notice_time - dt)
		lockout = maxf(0, lockout - dt)
		if cycle > 0.0:
			# Docking magnets pull the last few centimetres into register
			# before the winch descends. No manual travel during this stroke.
			position = position.move_toward(target(), dt * 3.4)
			swing = swing.move_toward(Vector2.ZERO, dt * 0.95)
			cycle = maxf(0, cycle - dt)
			if cycle < 0.000001:
				cycle = 0.0
				if carrying:
					completed += 1
				carrying = not carrying
		else:
			_drive(dt, axis.limit_length())

func _drive(dt: float, axis: Vector2) -> void:
	var mass: float = MASS[cargo()] if carrying else 0.76
	var speed := 1.96 / mass
	var distance := position.distance_to(target())
	# Automatic low gear close to the active mark permits fine keyboard
	# positioning without chasing the hook back and forth.
	speed *= lerpf(0.50, 1.0, smoothstep(0.42, 1.85, distance))
	var previous := velocity
	var effort := 6.9 if axis.is_zero_approx() else 4.3
	velocity = velocity.move_toward(axis * speed, effort * dt / mass)
	var requested := position + velocity * dt
	position = requested.clamp(-EDGE, EDGE)
	if requested.x != position.x:
		velocity.x = 0.0
	if requested.y != position.y:
		velocity.y = 0.0
	# A damped pendulum in the moving trolley's reference frame. A hard
	# stop at either rail end leaves the sling swinging under the carriage.
	swing_speed -= (velocity - previous) * 0.82
	swing_speed -= (swing * (32.0 / mass) + swing_speed * (5.45 / mass)) * dt
	swing_speed = swing_speed.limit_length(3.8)
	swing = (swing + swing_speed * dt).limit_length(0.60)
