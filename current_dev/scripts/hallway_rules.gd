extends RefCounted
## Operator, brush contact and crossing traffic share one floor plan in
## metres (X, Z). Everything on the clock can be reconstructed from a save.

const SEC := 90.0
const BAYS := 3
const STRIKES := 3
const WIDTH := 15
const HEIGHT := 11
const STEP := 0.24
const AREA := Vector2(WIDTH, HEIGHT) * STEP
const NAMES := ["Dockyard clay", "Coolant spill", "Engine oil"]
const WALK := 3.18
const SCRUB := 0.92
const BOOM := 1.47
const PAD := 0.327
const HUB := 0.228
const QUOTA := 0.96
const AISLE := Rect2(-3.32, -20.36, 6.64, 25.45)
const EDGE := 3.035
const LANES := [-4.0, -12.0]
const TRACK := 16.8
const RECOVERY := 2.1

var seed_value: int
var position := Vector2(0, 4.25)
var yaw := 0.0
var pitch := -0.394
var elapsed := 0.0
var completed := 0
var strikes := 0
var travel := 0.0
var heat := 0.0
var lockout := 0.0
var awaiting_input := true
var running := false
var moving := false
var cleaning := false
var last_incident := ""
var bays: Array[Vector2] = []
var kinds := PackedInt32Array([0, 1, 2])
var dirt := PackedFloat32Array()
var remaining := 0.0
var _initial := 0.0
var _speed := PackedFloat32Array()
var _phase := PackedFloat32Array()
var directions := PackedInt32Array()

func _init(number: int, state := {}) -> void:
	seed_value = number
	var rng := RandomNumberGenerator.new()
	rng.seed = number
	for i in BAYS:
		bays.append(Vector2(rng.randf_range(-0.33, 0.33) if i == 0 else rng.randf_range(-0.95, 0.95), -8.0 * i))
		var other := rng.randi_range(0, i)
		var swap := kinds[i]
		kinds[i] = kinds[other]
		kinds[other] = swap
	for lane in LANES.size():
		_speed.append(rng.randf_range(1.75, 2.06))
		_phase.append(rng.randf_range(4.7, 9.0) if lane == 0 else rng.randf_range(0.0, TRACK))
		directions.append(1 if rng.randi() & 1 else -1)
	if valid_state(state) and int(state.seed) == number:
		position = Vector2(state.x, state.z)
		yaw = state.yaw
		pitch = state.pitch
		travel = state.travel
		elapsed = state.elapsed
		completed = int(state.completed)
		strikes = int(state.strikes)
		heat = state.heat
		lockout = state.lockout
		awaiting_input = not done()
		_load_bay(PackedFloat32Array(state.dirt))
	else:
		_load_bay()

static func fresh(number: int, bay: int) -> PackedFloat32Array:
	# A central splash and a trail of secondary spills. Preserve the dry
	# border so the edge of the floor material is never visible.
	var cover := PackedFloat32Array()
	if bay >= BAYS:
		return cover
	cover.resize(WIDTH * HEIGHT)
	var rng := RandomNumberGenerator.new()
	rng.seed = number + 8317 * bay
	for island in 9 + bay * 2:
		var center := Vector2(rng.randf_range(-4.5, 4.5), rng.randf_range(-3.0, 3.0))
		var radius := rng.randf_range(1.7, 3.3)
		if island == 0:
			center = Vector2(0, 0.26)
			radius = 4.2
		elif island < 5:
			center = Vector2(-3.95 if island & 1 else 3.95, -2.1 if island <= 2 else 2.1) + center * 0.21
		for y in range(1, HEIGHT - 1):
			for x in range(1, WIDTH - 1):
				var d := center.distance_to(Vector2(x - WIDTH / 2, y - HEIGHT / 2))
				var depth := smoothstep(0.0, radius * 0.81, radius - d + rng.randf_range(-0.46, 0.49))
				var i := y * WIDTH + x
				cover[i] = maxf(cover[i], depth)
	return cover

func _load_bay(saved := PackedFloat32Array()) -> void:
	dirt = fresh(seed_value, completed)
	_initial = 0.0
	for value in dirt:
		_initial += value
	remaining = _initial
	if not saved.is_empty():
		dirt = saved
		remaining = 0.0
		for value in dirt:
			remaining += value

func snapshot() -> Dictionary:
	return {"seed": seed_value, "x": position.x, "z": position.y, "yaw": yaw, "pitch": pitch,
		"elapsed": elapsed, "completed": completed, "strikes": strikes, "travel": travel,
		"heat": heat, "lockout": lockout, "dirt": Array(dirt)}

static func _number(value: Variant, low: float, high: float, integer := false) -> bool:
	return (value is int or value is float) and is_finite(value) and value >= low and value <= high \
		and (not integer or floorf(value) == value)

static func valid_state(state: Dictionary) -> bool:
	if state.size() != 12 or not _number(state.get("seed"), 0, 2147483647, true) \
			or not _number(state.get("completed"), 0, BAYS, true) or not _number(state.get("strikes"), 0, STRIKES, true) \
			or not _number(state.get("elapsed"), 0, SEC) or not _number(state.get("heat"), 0, 1) \
			or not _number(state.get("lockout"), 0, RECOVERY) or not _number(state.get("travel"), 0, WALK * SEC + 1) \
			or not _number(state.get("x"), AISLE.position.x - 0.001, AISLE.end.x + 0.001) \
			or not _number(state.get("z"), AISLE.position.y - 0.001, AISLE.end.y + 0.001) \
			or not _number(state.get("yaw"), -PI - 0.001, PI + 0.001) or not _number(state.get("pitch"), -0.68, -0.08) \
			or not state.get("dirt") is Array or (state.completed == BAYS and state.strikes == STRIKES):
		return false
	var baseline := fresh(int(state.seed), int(state.completed))
	if state.dirt.size() != baseline.size():
		return false
	if state.lockout > 0 and state.strikes == 0:
		return false
	var total := 0.0
	var left := 0.0
	for i in baseline.size():
		if not _number(state.dirt[i], 0.0, baseline[i] + 0.00001):
			return false
		total += baseline[i]
		left += state.dirt[i]
	# A bay settles atomically. No active bay can have a cleared floor.
	return state.completed == BAYS or left > total * (1.0 - QUOTA) - 0.0001

func done() -> bool:
	return elapsed >= SEC or completed >= BAYS or strikes >= STRIKES

func pay() -> int:
	return completed * 3

func progress() -> float:
	return clampf((1.0 - remaining / _initial) / QUOTA, 0, 1) if _initial > 0.0 else 1.0

func target() -> Vector2:
	return bays[mini(completed, BAYS - 1)]

func forward() -> Vector2:
	return Vector2.UP.rotated(yaw)

func head() -> Vector2:
	return position + forward() * BOOM

func cell(i: int) -> Vector2:
	return target() + Vector2(i % WIDTH - WIDTH / 2, i / WIDTH - HEIGHT / 2) * STEP

func cart(lane: int) -> Vector2:
	var distance := fposmod(_phase[lane] + elapsed * _speed[lane], TRACK)
	return Vector2((distance - 7.1) * directions[lane], LANES[lane])

func escort(lane: int) -> Vector2:
	return cart(lane) - Vector2.RIGHT * 1.72 * directions[lane]

func safe_to_cross(lane: int, x: float, seconds := 1.9) -> bool:
	# Include the dockhand following the cart and the time needed to
	# bring the operator and the entire machine across the painted lane.
	var ahead := (x - cart(lane).x) * directions[lane]
	if ahead >= -2.62 and ahead <= 1.32:
		return false
	return fposmod(ahead - 1.32, TRACK) > _speed[lane] * seconds

func look(turn: Vector2) -> void:
	if done() or turn.is_zero_approx():
		return
	yaw = wrapf(yaw + turn.x, -PI, PI)
	pitch = clampf(pitch - turn.y, -0.68, -0.08)
	_keep_clear()

func _keep_clear() -> void:
	# When turning near a rail, pivot the rigid boom around the outside
	# pad. The operator and the entire machine stay inside the passage.
	position = position.clamp(AISLE.position, AISLE.end)
	var x := head().x
	position.x += clampf(x, -EDGE, EDGE) - x

func advance(delta: float, axis: Vector2, motor: bool) -> void:
	cleaning = false
	if done() or delta <= 0:
		return
	moving = not axis.is_zero_approx()
	if awaiting_input:
		if not moving and not motor:
			return
		awaiting_input = false
	var direction := axis.limit_length().rotated(yaw)
	var left := minf(delta, SEC - elapsed)
	while left > 0.0 and not done():
		var dt := minf(1.0 / 60.0, left)
		left -= dt
		elapsed += dt
		if SEC - elapsed < 0.00001:
			elapsed = SEC
		lockout = maxf(0.0, lockout - dt)
		running = motor and lockout <= 0
		var previous := position
		var speed := SCRUB if running else WALK
		if lockout < RECOVERY - 0.34:
			position += direction * speed * dt
			_keep_clear()
		travel += previous.distance_to(position)
		_traffic()
		if running:
			heat = minf(1.0, heat + dt / 8.4)
			if heat >= 1.0:
				_incident("Motor overheated")
			else:
				_scrub(dt)
		else:
			heat = maxf(0, heat - dt * 0.42)
	if done():
		running = false
		moving = false
		cleaning = false

func _traffic() -> void:
	for lane in LANES.size():
		var gap: float = position.y - LANES[lane]
		if absf(gap) > BOOM + 0.89:
			continue
		for center in [position, head()]:
			var cart_delta: Vector2 = (center - cart(lane)).abs()
			var worker_delta: Vector2 = center - escort(lane)
			if (cart_delta.x < 1.18 and cart_delta.y < 0.81) or worker_delta.length_squared() < 0.72 * 0.72:
				position.y = LANES[lane] + (2.36 if gap >= 0 else -2.36)
				_incident("Freight lane collision")
				return

func _incident(reason: String) -> void:
	if lockout <= 0.0:
		strikes += 1
		last_incident = reason
		lockout = RECOVERY
	running = false

func _scrub(delta: float) -> void:
	var offset := head() - target()
	if absf(offset.x) > 2.28 or absf(offset.y) > 1.71:
		return
	var axle := Vector2.RIGHT.rotated(yaw) * HUB
	var pressure := (2.34 - completed * 0.15) * delta
	for i in dirt.size():
		if dirt[i] <= 0.0:
			continue
		var d := cell(i) - target() - offset
		var d2 := minf((d - axle).length_squared(), (d + axle).length_squared())
		if d2 >= PAD * PAD:
			continue
		var removed := minf(dirt[i], pressure * (1.0 - 0.39 * d2 / (PAD * PAD)))
		dirt[i] -= removed
		remaining -= removed
		cleaning = true
	if progress() >= 1.0:
		completed += 1
		_load_bay()
