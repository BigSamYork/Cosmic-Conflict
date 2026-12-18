extends RefCounted
## A walking shift in metres. Floor positions are (world X, world Z), so
## north on the floor plan is also forward at the initial camera heading.

enum Task { FOOD, DRINK, SERVE, CLEAR, WASH }
const SOUP := 1
const ALE := 2
const EMPTIES := 4
const ORDERS := [SOUP, ALE, SOUP | ALE]
const SEC := 75.0
const STRIKES := 3
const GALLEY := Vector2(-3.8, -6.34)
const BAR := Vector2(3.8, -6.34)
const HATCH := Vector2(0, -6.34)
const TABLES := [Vector2(-4.50, -1.65), Vector2(4.50, -1.65), Vector2(-4.50, 4.1), Vector2(4.50, 4.1)]
const WALKABLE := Rect2(-6.71, -5.69, 13.42, 13.35)
const LANES := [-4.02, 0.60, 2.02, 6.50]
const RUN := 3.75
const CARRY := 2.90
const REACH := 1.87
const TABLE_CLEARANCE := 1.10
const GUEST_CLEARANCE := 0.69
const RECOVERY := 1.75
const BUMP_PAUSE := 1.0
const SPILL_PAUSE := 1.7
const GUEST_COUNT := 7
# The four original cross-aisles leave room for two circuits between the
# booths. Two patrons share the larger one, starting half a lap apart.
const FRONT_PAIR := [4, 5]
const REAR_WALKER := 6
const FRONT_RADIUS := 1.09
const REAR_RADIUS := 0.69
const CIRCUIT_WIDTH := 4.02
const FRONT_GAP := CIRCUIT_WIDTH - 2.0 * FRONT_RADIUS + PI * FRONT_RADIUS
const MIN_GAP := 1.50

var position := Vector2(0.0, 3.14)
var yaw := 0.0
var pitch := -0.085
var travel := 0.0
var moving := false
var elapsed := 0.0
var started := false
var awaiting_input := false
var task := Task.FOOD
var loadout := 0
var served := 0
var completed := 0
var strikes := 0
var recovery := 0.0
var contact_index: int = -1
var contact_load: int = 0
var contact_count: int = 0
var _contact_latched := false
var message := ""
var message_time := 0.0
var impatient := false
var _ordered_at := 0.0
var order := PackedInt32Array([0, 1, 2, 3])
var guests: Array[Vector2] = []
var headings := PackedFloat32Array()
var distances := PackedFloat32Array()
var _seed_value: int
var _speed := PackedFloat32Array()
var _phase := PackedFloat32Array()

func _init(seed_value: int, state := {}) -> void:
	_seed_value = seed_value
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	for i in range(order.size() - 1, 0, -1):
		var other := rng.randi_range(0, i)
		var swap := order[i]
		order[i] = order[other]
		order[other] = swap
	for i in GUEST_COUNT:
		_phase.append(rng.randf_range(0.0, 24.0))
		_speed.append(rng.randf_range(1.22, 1.74))
		if i == FRONT_PAIR[1]:
			_phase[i] = _phase[FRONT_PAIR[0]] + FRONT_GAP
			_speed[i] = _speed[FRONT_PAIR[0]]
		guests.append(Vector2.ZERO)
		headings.append(0)
		distances.append(0)
	for i in GUEST_COUNT:
		_walk_guest(i, 0.0)
	if valid_state(state) and int(state.seed) == seed_value:
		_restore(state)

# The seed recreates the order and walking lanes. Save distance along each
# lane separately because guests circulate even before the timer starts.
# Order progress determines both tray contents and earnings on reload.
func snapshot() -> Dictionary:
	return {"seed": _seed_value, "x": position.x, "z": position.y, "yaw": yaw, "pitch": pitch,
		"travel": travel, "elapsed": elapsed, "task": task, "completed": completed, "strikes": strikes,
		"recovery": recovery, "ordered_at": _ordered_at, "impatient": impatient, "distances": Array(distances),
		"contact_index": contact_index, "contact_load": contact_load, "contact_count": contact_count,
		"contact_latched": _contact_latched}

static func _number(value: Variant, low: float, high: float, whole := false) -> bool:
	return (value is int or value is float) and is_finite(value) and value >= low and value <= high and (not whole or floorf(value) == value)

static func valid_state(state: Dictionary) -> bool:
	var legacy := state.size() == 14
	if (not legacy and state.size() != 18) or not _number(state.get("seed"), 0, 2147483647, true):
		return false
	if not _number(state.get("x"), WALKABLE.position.x - 0.001, WALKABLE.end.x + 0.001) \
			or not _number(state.get("z"), WALKABLE.position.y - 0.001, WALKABLE.end.y + 0.001) \
			or not _number(state.get("yaw"), -PI - 0.001, PI + 0.001) or not _number(state.get("pitch"), -1.08, 0.86) \
			or not _number(state.get("travel"), 0, SEC * RUN + 1) or not _number(state.get("elapsed"), 0, SEC) \
			or not _number(state.get("ordered_at"), 0, state.elapsed) or not _number(state.get("recovery"), 0, RECOVERY) \
			or not _number(state.get("strikes"), 0, STRIKES, true) or not _number(state.get("completed"), 0, ORDERS.size(), true) \
			or not _number(state.get("task"), Task.FOOD, Task.WASH, true) or not state.get("impatient") is bool:
		return false
	if not state.get("distances") is Array or state.distances.size() != (LANES.size() if legacy else GUEST_COUNT):
		return false
	for distance in state.distances:
		if not _number(distance, 0, 1000000):
			return false
	if not legacy:
		if not _number(state.get("contact_index"), -1, GUEST_COUNT - 1, true) \
				or not _number(state.get("contact_count"), 0, ceili(SEC / RECOVERY), true) \
				or not _number(state.get("contact_load"), 0, EMPTIES, true) or not state.get("contact_latched") is bool:
			return false
		if (state.contact_count == 0) != (state.contact_index == -1) \
				or (state.contact_count == 0 and (state.contact_load != 0 or state.contact_latched)) \
				or (state.contact_load != 0 and state.strikes == 0):
			return false
		var drift := absf(state.distances[FRONT_PAIR[0]] - state.distances[FRONT_PAIR[1]])
		if drift > FRONT_GAP - MIN_GAP + 0.001:
			return false
	if state.completed == ORDERS.size():
		return state.task == Task.FOOD and state.strikes < STRIKES
	var order_type: int = ORDERS[int(state.completed)]
	if state.strikes == STRIKES and state.task != Task.CLEAR:
		return state.task == (Task.DRINK if order_type == ALE else Task.FOOD)
	return not ((state.task == Task.FOOD and order_type == ALE) or (state.task == Task.DRINK and order_type == SOUP))

func _restore(state: Dictionary) -> void:
	position = Vector2(state.x, state.z)
	yaw = state.yaw
	pitch = state.pitch
	travel = state.travel
	elapsed = state.elapsed
	task = int(state.task) as Task
	completed = int(state.completed)
	strikes = int(state.strikes)
	recovery = state.recovery
	_ordered_at = state.ordered_at
	impatient = state.impatient
	served = completed + int(task in [Task.CLEAR, Task.WASH])
	match task:
		Task.DRINK: loadout = dish() & SOUP
		Task.SERVE: loadout = dish()
		Task.WASH: loadout = EMPTIES
	for i in state.distances.size():
		distances[i] = state.distances[i]
		_walk_guest(i, 0.0)
	if state.distances.size() == LANES.size():
		# Keep the original four on their saved routes. If a new arrival
		# would spawn on the pilot, move their group a few metres ahead.
		for i in range(LANES.size(), GUEST_COUNT):
			if position.distance_to(guests[i]) < 1.0:
				for other in (FRONT_PAIR if i in FRONT_PAIR else [REAR_WALKER]):
					distances[other] = FRONT_GAP * 0.5
					_walk_guest(other, 0.0)
	else:
		contact_index = int(state.contact_index)
		contact_load = int(state.contact_load)
		contact_count = int(state.contact_count)
		_contact_latched = state.contact_latched
	awaiting_input = not done()

func pay() -> int:
	return served + completed

func done() -> bool:
	return elapsed >= SEC or strikes >= STRIKES or completed == ORDERS.size()

func dish() -> int:
	return ORDERS[mini(completed, ORDERS.size() - 1)]

func booth() -> int:
	return order[completed]

func clear_booth() -> int:
	# On the first run gather yesterday's empties. After that, clear the
	# previous table, giving each guest time to eat before bussing it.
	return order[posmod(completed - 1, order.size())]

func target() -> Vector2:
	match task:
		Task.FOOD: return GALLEY
		Task.DRINK: return BAR
		Task.SERVE: return TABLES[booth()]
		Task.CLEAR: return TABLES[clear_booth()]
	return HATCH

func dropoff() -> Vector2:
	if task == Task.FOOD and dish() & ALE:
		return BAR
	return HATCH if task in [Task.CLEAR, Task.WASH] else TABLES[booth()]

func objective() -> String:
	match task:
		Task.FOOD: return "Pick up the stew"
		Task.DRINK: return "Pick up the ale"
		Task.SERVE: return "Serve table %02d" % (booth() + 1)
		Task.CLEAR: return "Clear table %02d" % (clear_booth() + 1)
	return "Return the dishes"

func landmark() -> String:
	match task:
		Task.FOOD: return "Galley"
		Task.DRINK: return "Bar"
		Task.SERVE: return "Table %02d" % (booth() + 1)
		Task.CLEAR: return "Table %02d" % (clear_booth() + 1)
	return "Dish return"

func forward() -> Vector2:
	return Vector2.UP.rotated(yaw)

func can_use() -> bool:
	var distance := position.distance_to(target())
	if done() or distance > REACH:
		return false
	var pitch_to_goal := atan2(-0.67 if absf(target().x) > 4.0 else -0.48, distance)
	return absf(pitch_to_goal - pitch) < 0.96 and forward().dot(position.direction_to(target())) > 0.57

func _notice(text: String) -> void:
	message = text
	message_time = 1.65

func interact() -> bool:
	if done():
		return false
	if awaiting_input:
		awaiting_input = false
		started = true
	if not can_use():
		_notice("Move closer to " + landmark().to_lower() if position.distance_to(target()) > REACH else "Face " + landmark().to_lower())
		return false
	started = true
	match task:
		Task.FOOD:
			loadout = SOUP
			task = Task.DRINK if dish() & ALE else Task.SERVE
			_notice("Hot stew on the tray")
		Task.DRINK:
			loadout |= ALE
			task = Task.SERVE
			_notice("Ale poured")
		Task.SERVE:
			loadout = 0
			served += 1
			task = Task.CLEAR
			_notice("Order served    +1 CR")
		Task.CLEAR:
			loadout = EMPTIES
			task = Task.WASH
			_notice("Dishes collected")
		Task.WASH:
			loadout = 0
			completed += 1
			impatient = false
			_ordered_at = elapsed
			task = Task.DRINK if dish() == ALE else Task.FOOD
			_notice("Dishes returned    +1 CR")
	return true

func look(turn: Vector2) -> void:
	if awaiting_input and not turn.is_zero_approx():
		awaiting_input = false
		started = true
	yaw = wrapf(yaw + turn.x, -PI, PI)
	pitch = clampf(pitch - turn.y, -1.08, 0.86)

func contact_remaining(i: int) -> float:
	if i < 0 or i != contact_index:
		return 0.0
	var pause := SPILL_PAUSE if contact_load else BUMP_PAUSE
	return maxf(0.0, pause - (RECOVERY - recovery))

func advance(delta: float, axis: Vector2) -> void:
	if done():
		return
	moving = not axis.is_zero_approx()
	if awaiting_input and not moving:
		return
	if moving:
		awaiting_input = false
		started = true
	var direction := axis.limit_length().rotated(yaw)
	# Patrons circulate even before the pilot starts the clock. Substeps
	# prevent tunneling through booths or missing a collision on a slow frame.
	var left := minf(delta, SEC - elapsed)
	while left > 0.0 and not done():
		var dt := minf(left, 1.0 / 60.0)
		left -= dt
		message_time = maxf(0.0, message_time - dt)
		for i in guests.size():
			_walk_guest(i, maxf(0.0, dt - contact_remaining(i)))
		recovery = maxf(0.0, recovery - dt)
		if not started:
			continue
		elapsed = minf(SEC, elapsed + dt)
		if SEC - elapsed < 0.00001:
			elapsed = SEC
		var previous := position
		position += direction * (CARRY if loadout else RUN) * dt
		_keep_clear()
		travel += previous.distance_to(position)
		# A single sustained contact remains one incident even if the
		# pilot keeps pushing into the same patron after the grace period.
		if _contact_latched:
			# Ignore the initial shove itself, but register a real departure
			# even when the pilot returns before recovery has worn off.
			var release := 1.10 if recovery > 0.0 else GUEST_CLEARANCE + 0.12
			if position.distance_to(guests[contact_index]) > release:
				_contact_latched = false
		for i in guests.size():
			var guest := guests[i]
			if position.distance_to(guest) < GUEST_CLEARANCE:
				if recovery <= 0 and (i != contact_index or not _contact_latched):
					_bump(i)
				# Recovery protects a fresh order from a second strike. It
				# must not let the eye walk through a helmet or backpack.
				if position.distance_to(guest) < 0.52:
					var away := guest.direction_to(position)
					position = guest + (Vector2.DOWN if away.is_zero_approx() else away) * 0.52
					_keep_clear()
		if not impatient and task <= Task.SERVE and elapsed - _ordered_at > 12.0 and message_time == 0.0:
			impatient = true
			_notice("Table %02d is waiting" % (booth() + 1))

func _walk_guest(i: int, dt: float) -> void:
	var advance_by := dt * _speed[i]
	if i in FRONT_PAIR:
		# If a companion stops to react, ease back and leave them room
		# to gesture. Recover the usual spacing as both get moving again.
		var other: int = FRONT_PAIR[1] if i == FRONT_PAIR[0] else FRONT_PAIR[0]
		var gap := FRONT_GAP + distances[other] - distances[i]
		advance_by = minf(advance_by * clampf(gap / FRONT_GAP, 0.0, 1.18), maxf(0.0, gap - MIN_GAP))
	distances[i] += advance_by
	if i >= LANES.size():
		_circuit(i, _phase[i] + distances[i])
		return
	var path := fposmod(_phase[i] + distances[i], 24.0)
	guests[i] = Vector2(6.0 - absf(path - 12.0), LANES[i])
	# Turn over the last quarter metre instead of flipping a model abruptly.
	var turn := clampf((absf(path - 12.0) - 11.72) / 0.28, 0.0, 1.0)
	turn -= clampf((0.28 - absf(path - 12.0)) / 0.28, 0.0, 1.0)
	headings[i] = (PI * 0.5 if path > 12 else -PI * 0.5) * (1.0 - absf(turn))

# Straight sections joined by semicircles give constant foot speed and
# continuous turns. The rear circuit runs in the opposite direction.
func _circuit(i: int, distance: float) -> void:
	var rear := i == REAR_WALKER
	var radius := REAR_RADIUS if rear else FRONT_RADIUS
	var straight := CIRCUIT_WIDTH - radius * 2.0
	var half_lap := straight + PI * radius
	var path := fposmod(distance, 2.0 * half_lap)
	var side := 1.0 if path < half_lap else -1.0
	var along := fposmod(path, half_lap)
	var angle := maxf(0.0, along - straight) / radius
	var z_side := -side if rear else side
	var x := (minf(along, straight) - straight * 0.5 + radius * sin(angle)) * side
	var z := (4.70 if rear else -1.70) - radius * cos(angle) * z_side
	guests[i] = Vector2(x, z)
	headings[i] = atan2(-cos(angle) * side, -sin(angle) * z_side)

func _bump(i: int) -> void:
	contact_index = i
	contact_load = loadout
	contact_count += 1
	_contact_latched = true
	recovery = RECOVERY
	var guest := guests[i]
	var away := guest.direction_to(position)
	var separation := maxf(0.85, position.distance_to(guest) + 0.37)
	position = guest + (Vector2.DOWN if away.is_zero_approx() else away) * separation
	_keep_clear()
	if loadout == 0:
		_notice("Mind the other guests")
		return
	strikes += 1
	if loadout == EMPTIES:
		task = Task.CLEAR
		_notice("Broken plate! Fetch the rest.")
	else:
		task = Task.DRINK if dish() == ALE else Task.FOOD
		_notice("Tray spilled! Collect a fresh order.")
	loadout = 0

func _keep_clear() -> void:
	position = position.clamp(WALKABLE.position, WALKABLE.end)
	for center: Vector2 in TABLES:
		if absf(position.y - center.y) < 1.56 and absf(position.x) > 4.92 and signf(position.x) == signf(center.x):
			var lateral := absf(position.x) - 4.92
			var depth := 1.56 - absf(position.y - center.y)
			if lateral < depth:
				position.x = 4.92 * signf(center.x)
			else:
				position.y = center.y + 1.56 * signf(position.y - center.y)
		if position.distance_to(center) < TABLE_CLEARANCE:
			position = center + center.direction_to(position) * TABLE_CLEARANCE
