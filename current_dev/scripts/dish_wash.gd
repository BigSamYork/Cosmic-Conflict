extends RefCounted
## Brush travel is measured on the plate, in metres. The same residue map
## controls the visible food, scrub resistance and the cook's inspection.

enum { PICK, LIFT, SCRUB, RINSE, STACK, LOWER, DONE }
const LIMIT := 75.0
const ORDERS := 3
const LIFT_TIME := 1.15
const RINSE_TIME := 1.28
const LOWER_TIME := 1.05
const RIM := 0.118
const BRUSH := 0.028
const GLAZE := 0.55
const CLEAN := 0.948
const EXTENT := 0.132
const SIZE := 192
const SCALE := SIZE / (2.0 * EXTENT)

class Plate:
	var centers := PackedVector2Array()
	var pixels := PackedByteArray()
	var stains := PackedInt32Array()
	var remaining := 0.0
	var total := 0.0
	var dirty := true
	var resistance: float

	func _init(rng: RandomNumberGenerator, number: int) -> void:
		resistance = 0.183 + number * 0.032
		pixels.resize(SIZE * SIZE * 4)
		var phase := rng.randf_range(0, TAU)
		var count := 4 + number
		for i in count + 1:
			var a := phase + i * TAU / count + rng.randf_range(-0.23, 0.23)
			var center := Vector2.from_angle(a) * (rng.randf_range(0.059, 0.086) if i < count else 0.012)
			centers.append(center)
			var p := center * SCALE + Vector2.ONE * (SIZE * 0.5)
			var size := rng.randf_range(0.019, 0.027) * SCALE
			var flavor := rng.randi_range(0, 3) * 76
			var stretch := rng.randf_range(0.68,1.15)
			var trail := Vector2(rng.randf_range(-0.76,0.76),rng.randf_range(-0.77,0.77))
			# Uneven sauce edges and baked-on flecks away from the centre.
			var reach := ceili(size * 1.45)
			for y in range(maxi(0, int(p.y) - reach), mini(SIZE, int(p.y) + reach + 1)):
				for x in range(maxi(0, int(p.x) - reach), mini(SIZE, int(p.x) + reach + 1)):
					var delta := (Vector2(x + 0.5, y + 0.5) - p).rotated(a) / size
					delta.y *= 1.0 / stretch
					var angle := delta.angle()
					var width := 0.89 + 0.15 * sin(angle * 3 + a) + 0.077 * cos(angle * 8.0) + 0.052 * sin(angle * 14.0)
					var speck := rng.randf()
					var radius := minf(delta.length(),0.35 + delta.distance_to(trail))
					if radius > 1.42 or (radius > width + speck * 0.17 and speck < 0.971):
						continue
					var offset := 4 * (x + y * SIZE)
					pixels[offset] = clampi(roundi(248 - 96 * radius + 41 * speck), 1, 255)
					pixels[offset + 1] = flavor
					pixels[offset + 3] = int(255.0 * speck)
		for n in range(0, pixels.size(), 4):
			if pixels[n] > 0:
				stains.append(n)
				total += pixels[n]
		remaining = total

	# Only store the remaining grease where there was originally food.
	# The seed reconstructs the rest of the texture and all untouched plates.
	func residue_map() -> PackedByteArray:
		var amounts := PackedByteArray()
		amounts.resize(stains.size())
		for i in stains.size():
			amounts[i] = pixels[stains[i]]
		return amounts

	func restore_map(amounts: PackedByteArray) -> void:
		remaining = 0.0
		for i in stains.size():
			var amount := 0 if amounts.is_empty() else amounts[i]
			pixels[stains[i]] = amount
			remaining += amount
		dirty = true

	func image() -> Image:
		dirty = false
		return Image.create_from_data(SIZE, SIZE, false, Image.FORMAT_RGBA8, pixels)

	func residue(point: Vector2) -> float:
		var at := Vector2i(point * SCALE + Vector2.ONE * (SIZE * 0.5))
		return pixels[4 * (at.x + SIZE * at.y)] / 255.0

	func scrub(point: Vector2, travel: float, seconds: float) -> bool:
		var p := point * SCALE + Vector2.ONE * (SIZE * 0.5)
		var r := BRUSH * SCALE
		var strength := 255.0 * travel / resistance
		var stamp := clampi(1 + roundi(254.0 * seconds / LIMIT), 1, 255)
		var removed := 0
		for y in range(maxi(0, int(p.y - r)), mini(SIZE, ceili(p.y + r))):
			for x in range(maxi(0, int(p.x - r)), mini(SIZE, ceili(p.x + r))):
				var d := p.distance_squared_to(Vector2(x + 0.5, y + 0.5)) / (r * r)
				if d >= 1.0:
					continue
				var offset := 4 * (x + y * SIZE)
				var rub := roundi(strength * minf((1.0 - d) * 2.8, 1.0))
				var amount := mini(rub, pixels[offset])
				pixels[offset] -= amount
				pixels[offset + 2] = stamp
				removed += amount
		remaining -= removed
		dirty = true
		return removed > 0

var plates: Array[Plate] = []
var shift_seed: int
var stage := PICK
var completed := 0
var patron := 0
var strikes := 0
var elapsed := 0.0
var stage_time := 0.0
var wear := 0.0
var recovery := 0.0
var pressure := 0.0
var sponge := Vector2(0.074, 0.064)
var rubbing := false
var idle := 0.0
var _target := Vector2.INF
var _held := false
var _travel := 0.0
var _stroke := 0.0

# Validation runs during every campaign copy and save. Keep only the
# pristine food strengths for the current shift, never the player's edits.
static var _original_seed := -1
static var _originals: Array[PackedByteArray] = []

func _init(seed_value: int, state := {}) -> void:
	shift_seed = seed_value
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	patron = rng.randi_range(0, 3)
	_original_seed = seed_value
	_originals.clear()
	for i in ORDERS:
		plates.append(Plate.new(rng, i))
		_originals.append(plates[i].residue_map())
	if not state.is_empty() and state.get("seed") == shift_seed and valid_state(state):
		_restore(state)

func snapshot() -> Dictionary:
	var mask := plates[completed].residue_map().hex_encode() if stage in [SCRUB,RINSE] else ""
	return {"seed":shift_seed, "stage":stage, "completed":completed, "elapsed":elapsed,
		"stage_time":minf(stage_time,elapsed), "strikes":strikes, "wear":wear,
		"recovery":recovery, "x":sponge.x, "y":sponge.y, "residue":mask}

func _restore(data: Dictionary) -> void:
	stage = int(data.stage)
	completed = int(data.completed)
	patron = (patron + completed) % 4
	elapsed = data.elapsed
	stage_time = data.stage_time
	strikes = int(data.strikes)
	wear = data.wear
	recovery = data.recovery
	sponge = Vector2(data.x,data.y)
	for i in completed:
		plates[i].restore_map(PackedByteArray())
	if stage in [SCRUB,RINSE]:
		plates[completed].restore_map(data.residue.hex_decode())
	elif stage in [STACK,LOWER]:
		plates[completed].restore_map(PackedByteArray())

static func valid_state(data: Dictionary) -> bool:
	if data.is_empty():
		return true
	var limits := {"seed":2147483647, "stage":DONE, "completed":ORDERS, "elapsed":LIMIT,
		"stage_time":LIMIT, "strikes":3, "wear":1.0, "recovery":1.4, "x":RIM+0.0001, "y":RIM+0.0001}
	if data.size() != limits.size() + 1 or not data.get("residue") is String:
		return false
	for key in limits:
		if typeof(data.get(key)) not in [TYPE_FLOAT,TYPE_INT] or not is_finite(data[key]) or absf(data[key]) > limits[key]:
			return false
		if data[key] < 0 and key not in ["x","y"]:
			return false
		if key in ["seed","stage","completed","strikes"] and data[key] != floorf(data[key]):
			return false
	var mode := int(data.stage)
	if Vector2(data.x,data.y).length() > RIM+0.0001 or data.stage_time > data.elapsed:
		return false
	if (mode == DONE) != (data.completed == ORDERS or data.elapsed >= LIMIT or data.strikes == 3):
		return false
	var minimum: float = data.completed * (LIFT_TIME + RINSE_TIME + LOWER_TIME)
	if mode in [SCRUB,RINSE,STACK,LOWER]:
		minimum += LIFT_TIME
	if mode in [STACK,LOWER]:
		minimum += RINSE_TIME
	if data.elapsed + 0.0001 < minimum + data.stage_time:
		return false
	if mode == PICK and data.completed == 0 and (data.elapsed > 0 or data.strikes > 0):
		return false
	if (mode == LIFT and data.stage_time > LIFT_TIME) or (mode == LOWER and data.stage_time > LOWER_TIME) \
			or (mode == RINSE and data.stage_time > RINSE_TIME):
		return false
	if mode not in [SCRUB,RINSE]:
		return data.residue == ""
	if _original_seed != data.seed:
		# First load after restarting, before the station has been built.
		new(int(data.seed))
	var original := _originals[int(data.completed)]
	var hex: String = data.residue
	if hex.length() != 2 * original.size() or hex.begins_with("-") or hex.begins_with("+") or not hex.is_valid_hex_number(false):
		return false
	var amounts := hex.hex_decode()
	var remaining := 0
	var total := 0
	for i in original.size():
		if amounts[i] > original[i]:
			return false
		remaining += amounts[i]
		total += original[i]
	return (mode == RINSE) == (1.0 - float(remaining) / total >= CLEAN)

func progress() -> float:
	if completed >= ORDERS or stage in [RINSE, STACK, LOWER]:
		return 1.0
	var current := plates[completed]
	return minf(1, (1.0 - current.remaining / current.total) / CLEAN)

func pay() -> int:
	return completed * 2

func _change(next: int) -> void:
	stage = next
	stage_time = 0.0
	idle = 0.0
	release()

func take_or_stack() -> void:
	if stage == PICK:
		sponge = Vector2(0.074, 0.064)
		_change(LIFT)
	elif stage == STACK:
		_change(LOWER)

func release() -> void:
	_held = false
	_travel = 0.0
	_stroke = 0.0
	_target = Vector2.INF
	rubbing = false

func point(at: Vector2, pressed: bool, moved: bool) -> void:
	if stage != SCRUB:
		return
	var next := at.limit_length(RIM)
	if pressed or next.distance_to(sponge) > 0.003:
		idle = 0.0
	# Moving into place on the first tap never rubs away food. The sponge
	# only works as far as the pointer has actually moved while held down.
	if pressed and moved and _held and _target.is_finite():
		_travel = minf(0.049, _travel + next.distance_to(_target))
	else:
		_travel = 0.0
	_held = pressed
	_target = next

func advance(delta: float, axis := Vector2.ZERO, trigger := false) -> void:
	while delta > 0 and stage != DONE:
		var dt := minf(delta, 1.0 / 60.0)
		delta -= dt
		if stage != PICK or completed > 0:
			elapsed = minf(LIMIT, elapsed + dt)
		stage_time += dt
		recovery = maxf(0.0, recovery - dt)
		if elapsed >= LIMIT:
			_change(DONE)
			break
		match stage:
			LIFT:
				if stage_time >= LIFT_TIME:
					_change(SCRUB)
			SCRUB:
				_wash(dt, axis, trigger)
			RINSE:
				pressure = move_toward(pressure, 0, dt * 9.0)
				if stage_time >= RINSE_TIME:
					_change(STACK)
			LOWER:
				if stage_time >= LOWER_TIME:
					completed += 1
					patron = (patron + 1) % 4
					wear = 0.0
					_change(DONE if completed == ORDERS else PICK)

func _wash(dt: float, axis: Vector2, trigger: bool) -> void:
	var held := (trigger or _held) and recovery <= 0
	idle = idle + dt if not held and axis.is_zero_approx() else 0.0
	var before := sponge
	if not axis.is_zero_approx():
		_target = Vector2.INF
		sponge = (sponge + axis.limit_length() * dt * (0.246 if held else 0.34)).limit_length(RIM)
	elif _target.is_finite():
		sponge = sponge.move_toward(_target, dt * (0.43 if held else 0.75))
	pressure = move_toward(pressure, 1.0 if held else 0.0, dt * 10.0)
	var travel := sponge.distance_to(before)
	if not trigger:
		travel = minf(travel, _travel)
		_travel -= travel
	rubbing = held and travel > 0.00001 and pressure >= 0.55
	if not held:
		wear = maxf(0.0, wear - dt * 0.51)
		_stroke = 0.0
	if not rubbing:
		return
	# Accumulate tiny subpixel movements so high-refresh displays don't
	# lose brush pressure to 8-bit rounding.
	_stroke += travel
	if _stroke < 0.0014:
		return
	var hit := plates[completed].scrub((sponge + before) * 0.5, _stroke, elapsed)
	wear = clampf(wear + _stroke * (-0.95 if hit else 1.0 / GLAZE), 0.0, 1.0)
	_stroke = 0.0
	if progress() >= 1:
		_change(RINSE)
	elif wear >= 1.0:
		strikes += 1
		wear = 0.0
		recovery = 1.4
		release()
		if strikes >= 3:
			_change(DONE)
