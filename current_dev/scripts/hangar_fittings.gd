extends RefCounted

const STEEL := IndustrialArt.STEEL
const FRAME := IndustrialArt.FRAME
const DARK := IndustrialArt.SEAL
const IRON := IndustrialArt.IRON
const PAINT := Color("#bb792e")
const SILVER := IndustrialArt.ALLOY
const YELLOW := Color("#d99d43")

const SUPPORT_Z := [-16.0, 9.0, 59.0, 109.0, 161.0, 207.0]
const LANCE_LENGTH := 1.8

static func rails(steel_piers := true) -> IndustrialArt:
	var kit := IndustrialArt.new()
	for side: float in [-1, 1]:
		# The pier is open above the last two spans. Columns transfer the loads
		# to the outer edges of the repair decks, clear of the cable envelopes.
		var rail := Vector3(40.5 * side, 22.6, 94.0)
		kit.box(rail, Vector3(1.55, 1.2, 232), IRON, 0.08)
		kit.box(rail + Vector3.UP * 0.66, Vector3(0.38, 0.14, 232), SILVER, 0, Basis.IDENTITY, STEEL)
		kit.box(rail - Vector3.UP * 0.64, Vector3(2.0, 0.17, 232), Color("#755235"))
		if not steel_piers:
			continue
		for z: float in SUPPORT_Z:
			var p := Vector3(40.5 * side, 21.90, z)
			var foot := Vector3(48 * side, 21.9, z)
			kit.box(foot - Vector3.UP * 23.6, Vector3(1.56, 47.2, 1.55), IRON, 0.10)
			kit.box(foot - Vector3.UP * 46.85, Vector3(2.64, 0.7, 2.64), DARK, 0.095)
			kit.rail(foot, p, Vector2(0.9, 0.92), IRON)
			kit.rail(foot - Vector3.UP * 6.7, p, Vector2(0.72, 0.8), IRON)
			for dz: float in [-3.4, 3.4]:
				kit.rail(foot - Vector3.UP * 4.2, p + Vector3.BACK * dz, Vector2(0.34, 0.32), IRON)
			for h in [1.0, 4.0, 11.5]:
				kit.box(foot - Vector3.UP * h, Vector3(1.7, 0.24, 1.70), PAINT)
	return kit

## Dropped twin bearers tie the original ceiling anchors to a clear strip
## of deck. Both sets of uprights straddle the continuous bridge runway.
static func drop_track(dz: float) -> IndustrialArt:
	var kit := IndustrialArt.new()
	var bays := ceili(absf(dz) / 2.6)
	for x: float in [-7.8, 7.8]:
		var base := Vector3(x, 0.94, 0)
		var end := Vector3(x, 4.8, dz)
		kit.box(base, Vector3(1.36, 0.18, 2.76), IRON, 0.04)
		kit.box(end, Vector3(1.3, 0.18, 2.74), IRON, 0.04)
		for h: float in [1.22, 4.52]:
			kit.box(Vector3(x, h, dz * 0.5), Vector3(0.52, 0.36, absf(dz) + 0.42), IRON, 0.04)
		for i in range(bays + 1):
			var a := Vector3(x, 1.22, dz * i / bays)
			kit.rail(a, a + Vector3.UP * 3.30, Vector2(0.34, 0.36), IRON)
			if i < bays:
				kit.rail(a, a + Vector3(0, 3.30, dz / bays), Vector2(0.22, 0.24), SILVER)
		if absf(dz) > 4.0:
			kit.rail(Vector3(x, 4.52, 0), Vector3(x, 21.05, 0), Vector2(0.38, 0.4), IRON)
			kit.box(Vector3(x, 21.0, 0), Vector3(1.6, 0.32, 1.8), DARK, 0.04)
		for z: float in [-1, 1]:
			kit.box(base + Vector3(0, 0.1, z), Vector3(1.12, 0.15, 0.37), PAINT, 0.025)
			for dx: float in [-0.4, 0.4]:
				var pin := base + Vector3(dx, 0.16, z)
				kit.rod(pin, pin + Vector3.UP * 0.10, 0.077, SILVER, STEEL, 6)
	return kit

static func twistlock_head() -> IndustrialArt:
	var kit := IndustrialArt.new()
	kit.box(Vector3(0, 0.35, 0), Vector3(2.85, 0.32, 0.52), PAINT, 0.045)
	for s: float in [-1, 1]:
		var p := Vector3(s * 0.86, 0, 0)
		kit.rod(p, p + Vector3.UP * 0.54, 0.22, IRON, STEEL, 16)
		kit.rod(p + Vector3.UP * 0.51, p + Vector3.UP * 0.68, 0.125, SILVER, STEEL, 12)
		kit.box(Vector3(s * 1.34, 0.35, 0), Vector3(0.16, 0.38, 0.56), DARK, 0.025)
		for z: float in [-0.27, 0.27]:
			kit.box(Vector3(s * 0.46, 0.35, z), Vector3(0.42, 0.105, 0.04), YELLOW, 0.01)
	return kit

static func twistlock() -> IndustrialArt:
	var kit := IndustrialArt.new()
	kit.box(Vector3(0, 0.09, 0), Vector3(0.68, 0.13, 0.14), YELLOW, 0.025)
	return kit

static func transfer_marks() -> IndustrialArt:
	var kit := IndustrialArt.new()
	for x: float in [-1, 1]:
		for z: float in [-1, 1]:
			var corner := Vector3(x * 2.07, 0.009, z * 1.65)
			kit.box(corner - Vector3.RIGHT * x * 0.4, Vector3(0.9, 0.012, 0.10), YELLOW)
			kit.box(corner - Vector3.BACK * z * 0.45, Vector3(0.10, 0.012, 0.80), YELLOW)
	return kit

static func span() -> IndustrialArt:
	var kit := IndustrialArt.new()
	for side: float in [-1, 1]:
		# Wheel tread meets the rail at y = -0.07 in bridge coordinates.
		kit.box(Vector3(side * 40.5, 0.87, 0), Vector3(2.2, 1.05, 5.8), PAINT, 0.12)
		for dz: float in [-1.85, 1.85]:
			var wheel := Vector3(side * 40.5, 0.41, dz)
			kit.rod(wheel - Vector3.RIGHT * 0.55, wheel + Vector3.RIGHT * 0.55, 0.48, DARK, FRAME, 14)
			kit.rod(wheel - Vector3.RIGHT * 0.74, wheel + Vector3.RIGHT * 0.74, 0.27, SILVER)
		for h: float in [-0.54, 0.64]:
			kit.box(Vector3(0, h, side * 1.43), Vector3(81, 0.28, 0.71), PAINT, 0.045)
		kit.box(Vector3(0, 0.81, side * 1.43), Vector3(81, 0.12, 0.39), SILVER, 0, Basis.IDENTITY, STEEL)
		for i in range(32):
			var p := Vector3(-40.5 + i * 2.53, -0.48 if i % 2 == 0 else 0.60, side * 1.43)
			kit.rail(p, Vector3(p.x + 2.53, 0.12 - p.y, p.z), Vector2(0.20, 0.22), YELLOW)
			if i % 4 == 0:
				kit.box(Vector3(p.x, 0.10, p.z), Vector3(0.28, 1.25, 0.48), IRON)
	for x: float in [-37, -31, 31, 37]:
		kit.box(Vector3(x, 0.0, 0), Vector3(0.38, 0.74, 3.2), IRON)
	kit.rail(Vector3(-39, 1.68, -2.32), Vector3(39, 1.68, -2.32), Vector2(0.09, 0.10), YELLOW)
	for i in range(-10, 11):
		var p := Vector3(i * 3.9, 0.52, -1.56)
		kit.rod(p, p + Vector3(0, 0, -0.76), 0.071, IRON)
		kit.rod(p + Vector3(0, 0, -0.76), p + Vector3(0, 1.17, -0.76), 0.058, YELLOW)
	return kit

static func ropes() -> IndustrialArt:
	var kit := IndustrialArt.new()
	for x: float in [-1.15, 1.15]:
		for z: float in [-0.45, 0.45]:
			kit.rod(Vector3(x, 0.0, z), Vector3(x, 1.0, z), 0.041, Color("#6d7476"), STEEL, 8)
	return kit

static func scaffold() -> IndustrialArt:
	var kit := IndustrialArt.new()
	for i in range(3):
		var y := 2.35 * i
		if i > 0:
			kit.box(Vector3(0, y, 0), Vector3(2.85, 0.17, 5.9), Color("#536570"), 0.04)
		for x: float in [-1.22, 1.22]:
			for z: float in [-2.68, 0, 2.68]:
				if i == 0:
					kit.box(Vector3(x, 0.05, z), Vector3(0.40, 0.10, 0.36), DARK)
					kit.rod(Vector3(x, 0, z), Vector3(x, 5.82, z), 0.075, SILVER)
				else:
					kit.box(Vector3(x, y, z), Vector3(0.24, 0.33, 0.24), PAINT, 0.04)
			if i > 0:
				for dy: float in [0.15, 0.63, 1.08]:
					kit.rail(Vector3(x, y + dy, -2.7), Vector3(x, y + dy, 2.7), Vector2(0.07, 0.10), YELLOW)
				kit.rod(Vector3(x, y, 2.7), Vector3(x, y - 2.35, -2.7), 0.048, IRON)
				kit.rod(Vector3(x, y, -2.7), Vector3(x, y - 2.35, 2.7), 0.048, IRON)
	for x: float in [-0.45, 0.45]:
		kit.rod(Vector3(x, 0, 2.96), Vector3(x, 5.82, 2.96), 0.056, IRON)
	for i in range(15):
		kit.rod(Vector3(-0.46, 0.32 * i + 0.3, 2.96), Vector3(0.46, 0.32 * i + 0.3, 2.96), 0.043, SILVER)
	for y: float in [2.92, 3.45, 5.28, 5.78]:
		kit.rod(Vector3(-1.22, y, -2.7), Vector3(1.22, y, -2.7), 0.047, PAINT)
	return kit

static func humanoid_scaffold() -> IndustrialArt:
	# Open-top single-stage service scaffold (deck top y = 2.435m) with an unobstructed
	# +Z ladder hatch (x in [-0.52, +0.52]) and a cantilevered -X ship-boarding bay (z in [+0.25, +1.95]).
	var kit := IndustrialArt.new()
	var y_deck := 2.35
	kit.box(Vector3(0, y_deck, 0), Vector3(2.85, 0.17, 5.9), Color("#536570"), 0.04)
	# Cantilevered ship-side boarding gangway at z in [+0.35, +1.85], x in [-1.88, -1.35]
	kit.box(Vector3(-1.60, y_deck, 1.10), Vector3(0.56, 0.15, 1.50), PAINT, 0.03)
	for x: float in [-1.22, 1.22]:
		for z: float in [-2.68, 0.0, 2.68]:
			kit.box(Vector3(x, 0.05, z), Vector3(0.40, 0.10, 0.36), DARK)
			kit.rod(Vector3(x, 0, z), Vector3(x, 3.55, z), 0.075, SILVER)
			kit.box(Vector3(x, y_deck, z), Vector3(0.24, 0.33, 0.24), PAINT, 0.04)
		for dy: float in [0.15, 0.63, 1.08]:
			if x > 0.0:
				kit.rail(Vector3(x, y_deck + dy, -2.7), Vector3(x, y_deck + dy, 2.7), Vector2(0.07, 0.10), YELLOW)
			else:
				# Leave clean boarding gate open at z in [+0.25, +1.95] facing the ship!
				kit.rail(Vector3(x, y_deck + dy, -2.7), Vector3(x, y_deck + dy, 0.20), Vector2(0.07, 0.10), YELLOW)
				kit.rail(Vector3(x, y_deck + dy, 2.00), Vector3(x, y_deck + dy, 2.70), Vector2(0.07, 0.10), YELLOW)
		kit.rod(Vector3(x, y_deck, 2.7), Vector3(x, 0.0, -2.7), 0.048, IRON)
		kit.rod(Vector3(x, y_deck, -2.7), Vector3(x, 0.0, 2.7), 0.048, IRON)
	# Front (-Z) safety rails + rear (+Z) safety rails flanking the central ladder gate
	for y: float in [2.92, 3.45]:
		kit.rod(Vector3(-1.22, y, -2.7), Vector3(1.22, y, -2.7), 0.047, PAINT)
		kit.rod(Vector3(-1.22, y, 2.7), Vector3(-0.52, y, 2.7), 0.047, PAINT)
		kit.rod(Vector3(0.52, y, 2.7), Vector3(1.22, y, 2.7), 0.047, PAINT)
	# 8-rung access ladder at z = +2.96 with tall top grab-rails up to y = 3.55m
	for x: float in [-0.45, 0.45]:
		kit.rod(Vector3(x, 0, 2.96), Vector3(x, 3.55, 2.96), 0.056, IRON)
		kit.rod(Vector3(x, 3.55, 2.96), Vector3(x, 3.55, 2.70), 0.052, YELLOW)
	for i in range(8):
		var ry := 0.305 * float(i + 1)
		kit.rod(Vector3(-0.46, ry, 2.96), Vector3(0.46, ry, 2.96), 0.043, SILVER)
	return kit

static func dolly() -> IndustrialArt:
	var cart := IndustrialArt.new()
	for x: float in [-1.75, 1.75]:
		for z: float in [-2.1, 2.1]:
			var hub := Vector3(x, 0.25, z)
			cart.rod(hub - Vector3.RIGHT * 0.18, hub + Vector3.RIGHT * 0.18, 0.25, DARK, FRAME, 14)
			cart.rod(hub - Vector3.RIGHT * 0.20, hub + Vector3.RIGHT * 0.20, 0.117, SILVER)
		cart.box(Vector3(x, 0.43, 0), Vector3(0.51, 0.22, 5.1), IRON, 0.05)
	cart.box(Vector3(0, 0.57, 0), Vector3(4.28, 0.22, 5.2), PAINT, 0.069)
	cart.box(Vector3(0, 0.71, 0), Vector3(3.98, 0.071, 4.93), DARK)
	return cart

static func task_lens() -> IndustrialArt:
	var kit := IndustrialArt.new()
	kit.rod(Vector3.BACK * 0.10, Vector3.ZERO, 0.077, IRON, STEEL, 12)
	kit.rod(Vector3.BACK * 0.032, Vector3.FORWARD * 0.012, 0.083, YELLOW, STEEL, 12)
	kit.rod(Vector3.FORWARD * 0.012, Vector3.FORWARD * 0.017, 0.063, Color("#edfbff"), IndustrialArt.LIGHT, 12)
	return kit

static func turntable() -> IndustrialArt:
	var kit := IndustrialArt.new()
	kit.rod(Vector3.DOWN * 0.065, Vector3.UP * 0.12, 0.51, DARK, FRAME, 18)
	kit.rod(Vector3.UP * 0.1, Vector3.UP * 0.34, 0.49, PAINT, IndustrialArt.PAINT, 18, 0.38)
	for x: float in [-0.22, 0.22]:
		kit.rail(Vector3(x, 0.21, 0.03), Vector3(x, 0.56, 0), Vector2(0.2, 0.41), IRON, STEEL, 0.048)
	kit.box(Vector3(0, 0.31, 0.32), Vector3(0.65, 0.39, 0.48), PAINT, 0.095)
	for z: float in [0.21, 0.31, 0.41]:
		kit.box(Vector3(0, 0.506, z), Vector3(0.4, 0.03, 0.058), DARK, 0.012)
	kit.rod(Vector3(0, 0.25, -0.31), Vector3(0, 0.25, -0.46), 0.122, DARK)
	kit.rod(Vector3(0, 0.25, -0.45), Vector3(0, 0.25, -0.48), 0.087, Color("#86b3c2"), IndustrialArt.GLASS)
	return kit

static func linkage(length: float, torch: bool) -> IndustrialArt:
	# The pivot is local zero and the next pivot (or the torch tip) is +Z.
	var kit := IndustrialArt.new()
	var pivot := 0.165 if torch else 0.208
	var width := 0.24 if torch else 0.37
	var end := Vector3.BACK * (length - (0.51 if torch else 0.0))
	kit.rod(Vector3.LEFT * width, Vector3.RIGHT * width, pivot, IRON, FRAME, 16)
	for side: float in [-1, 1]:
		var boss := Vector3.RIGHT * width * side
		kit.rod(boss * 0.94, boss * 1.07, pivot * 0.79, PAINT, IndustrialArt.PAINT, 14)
		kit.rod(boss * 1.06, boss * 1.11, pivot * 0.43, SILVER)
	kit.rail(Vector3.ZERO, end, Vector2(0.208, 0.23), PAINT if torch else IRON, IndustrialArt.PAINT, 0.044)
	kit.rod(end * 0.11 + Vector3.UP * 0.16, end * 0.72 + Vector3.UP * 0.156, 0.073, IRON)
	kit.rod(end * 0.71 + Vector3.UP * 0.156, end * 0.93 + Vector3.UP * 0.156, 0.052, SILVER)
	for t: float in [0.135, 0.89]:
		kit.box(end * t + Vector3.UP * 0.044, Vector3(0.26, 0.32, 0.15), PAINT, 0.031)
	kit.cable([Vector3.LEFT * 0.11, Vector3(-0.15, -0.18, 0.23),
			end * 0.77 + Vector3(-0.135, -0.21, 0.0), end + Vector3.LEFT * 0.075], 0.031)
	if torch:
		_nozzle(kit, length)
	return kit

static func _nozzle(kit: IndustrialArt, length: float) -> void:
	var end := Vector3.BACK * (length - 0.51)
	kit.rod(end - Vector3.BACK * 0.11, end + Vector3.BACK * 0.16, 0.135, DARK, FRAME, 14)
	kit.rod(end + Vector3.BACK * 0.15, end + Vector3.BACK * 0.34, 0.095, SILVER, STEEL, 12, 0.063)
	kit.rod(end + Vector3.BACK * 0.32, Vector3.BACK * length, 0.061, Color("#b57953"), STEEL, 12, 0.018)

static func drone_lance() -> IndustrialArt:
	var kit := IndustrialArt.new()
	kit.rod(Vector3.ZERO, Vector3.BACK * 0.58, 0.105, PAINT)
	kit.rod(Vector3.BACK * 0.52, Vector3.BACK * 0.64, 0.13, DARK)
	kit.rod(Vector3.BACK * 0.62, Vector3.BACK * (LANCE_LENGTH - 0.51), 0.074, SILVER)
	_nozzle(kit, LANCE_LENGTH)
	return kit

static func drone() -> IndustrialArt:
	var kit := IndustrialArt.new()
	kit.box(Vector3.ZERO, Vector3(0.79, 0.31, 1.05), IRON, 0.092, Basis.IDENTITY, STEEL)
	kit.box(Vector3(0, 0.15, 0.078), Vector3(0.72, 0.16, 0.81), PAINT, 0.069)
	kit.box(Vector3(0, 0.045, -0.48), Vector3(0.56, 0.19, 0.18), DARK, 0.052)
	for i in 5:
		kit.box(Vector3(0, 0.225, 0.045 + i * 0.068), Vector3(0.37, 0.026, 0.038), DARK, 0.007)
	for side: float in [-1, 1]:
		kit.rod(Vector3(side * 0.185, 0.05, -0.56), Vector3(side * 0.185, 0.05, -0.59),
				0.073, Color("#6c9299"), IndustrialArt.GLASS)
		for q: float in [-1, 1]:
			var p := Vector3(side * 0.86, 0.042, 0.605 * q)
			var joint := Vector3(0.24 * side, 0, 0.24 * q)
			kit.rail(joint, p, Vector2(0.103, 0.13), IRON, STEEL, 0.021)
			kit.rail(joint - Vector3.BACK * q * 0.19, p - Vector3.BACK * q * 0.36, Vector2(0.091, 0.10), IRON)
			kit.hoop(p, Vector3.UP, 0.395, 0.063, DARK, FRAME)
			kit.hoop(p + Vector3.UP * 0.046, Vector3.UP, 0.406, 0.022, SILVER)
			kit.rod(p - Vector3.UP * 0.105, p + Vector3.UP * 0.067, 0.088, DARK)
			kit.rod(p + Vector3.UP * 0.058, p + Vector3.UP * 0.085, 0.053, PAINT)
			for blade in 10:
				var axis := Basis(Vector3.UP, blade * TAU / 10)
				kit.box(p + axis.x * 0.205 + Vector3.UP * 0.020, Vector3(0.28, 0.023, 0.083),
						IRON, 0.006, axis * Basis(Vector3.RIGHT, side * q * 0.38), STEEL)
	kit.rod(Vector3.DOWN * 0.125, Vector3.DOWN * 0.24, 0.232, DARK, FRAME, 16)
	kit.oval(Vector3.DOWN * 0.236, Vector3(0.195, 0.15, 0.195), SILVER, STEEL)
	kit.rod(Vector3.DOWN * 0.28, Vector3.DOWN * 0.399, 0.15, DARK, FRAME, 16)
	kit.rod(Vector3.DOWN * 0.397, Vector3.DOWN * 0.412, 0.105, Color("#80b5ae"), IndustrialArt.GLASS, 16)
	return kit

static func bench() -> IndustrialArt:
	var kit := IndustrialArt.new()
	for x: float in [0.19, 1.12]:
		kit.box(Vector3(x, 0.67, -1.32), Vector3(0.11, 1.34, 0.11), IRON)
		kit.box(Vector3(x, 0.055, -1.32), Vector3(0.29, 0.11, 0.34), DARK, 0.021)
	kit.box(Vector3(0.65, 1.335, -1.33), Vector3(1.29, 0.092, 0.84), SILVER, 0.022)
	kit.box(Vector3(0.65, 1.62, -1.45), Vector3(1.06, 0.56, 0.56), IRON, 0.055)
	kit.box(Vector3(0.65, 1.58, -1.175), Vector3(0.94, 0.31, 0.084), DARK, 0.026)
	for i in 6:
		kit.rod(Vector3(0.3 + i * 0.14, 1.57, -1.14), Vector3(0.3 + i * 0.14, 1.57, -1.1), 0.053, SILVER)
		kit.box(Vector3(0.3 + i * 0.14, 1.803, -1.16), Vector3(0.057, 0.02, 0.024), YELLOW, 0, Basis.IDENTITY, IndustrialArt.LIGHT)
	kit.box(Vector3(0.65, 1.63, -1.73), Vector3(0.89, 0.42, 0.047), DARK, 0.022)
	for i in 7:
		kit.box(Vector3(0.49, 1.49 + i * 0.042, -1.762), Vector3(0.43, 0.023, 0.045),
				IRON, 0.006, Basis(Vector3.RIGHT, -0.26))
	kit.box(Vector3(0.892, 1.714, -1.764), Vector3(0.24, 0.091, 0.027), Color("#ba9043"), 0.005)
	kit.box(Vector3(0.892, 1.613, -1.764), Vector3(0.24, 0.06, 0.027), SILVER, 0.005)
	for x: float in [0.25, 1.051]:
		for y: float in [1.471, 1.795]:
			kit.rod(Vector3(x, y, -1.76), Vector3(x, y, -1.781), 0.019, SILVER, STEEL, 6)
		kit.box(Vector3(x, 1.9, -1.45), Vector3(0.06, 0.023, 0.39), DARK, 0.008)
	kit.cable([Vector3(0.81, 1.51, -1.741), Vector3(0.88, 1.37, -1.83),
			Vector3(0.98, 1.04, -1.82), Vector3(1.14, 0.64, -1.46), Vector3(1.12, 0.27, -1.31)], 0.026)
	return kit

static func pedestal_foot() -> IndustrialArt:
	var kit := IndustrialArt.new()
	kit.rod(Vector3.DOWN * 0.58, Vector3.UP * 0.13, 3.42, DARK, FRAME, 16, 3.15)
	kit.rod(Vector3.UP * 0.11, Vector3.UP * 0.46, 3.21, IRON, STEEL, 16, 3.02)
	for i in 12:
		var pin := Basis(Vector3.UP, TAU * i / 12.0).x * 2.78
		kit.rod(pin + Vector3.UP * 0.44, pin + Vector3.UP * 0.55, 0.113, SILVER, STEEL, 6)
	return kit

static func side_bracket() -> IndustrialArt:
	var kit := IndustrialArt.new()
	for z: float in [-0.51, 0.51]:
		kit.rail(Vector3(0.61, 6.23, z), Vector3(6.32, 6.23, z), Vector2(0.34, 0.45), IRON)
		kit.rail(Vector3(0.64, 2.96, z), Vector3(5.91, 6.18, z), Vector2(0.31, 0.31), SILVER, STEEL)
		kit.rail(Vector3(1.6, 6.22, z), Vector3(3.6, 4.8, z), Vector2(0.18, 0.18), PAINT)
	kit.rod(Vector3(6.27, 5.93, 0), Vector3(6.27, 6.49, 0), 0.871, IRON, STEEL, 16)
	return kit

static func clinic_stand() -> IndustrialArt:
	var kit := IndustrialArt.new()
	kit.box(Vector3(0, -0.087, 0), Vector3(2.09, 0.17, 0.89), IRON, 0.032)
	kit.box(Vector3(0, -0.18, -0.405), Vector3(1.85, 0.074, 0.065), Color("#87a99e"), 0.022)
	for x: float in [-0.79, 0.79]:
		kit.box(Vector3(x, -0.815, 0), Vector3(0.13, 1.57, 0.11), IRON, 0.022)
		kit.box(Vector3(x, -1.563, 0), Vector3(0.36, 0.074, 0.71), DARK, 0.024)
		kit.rail(Vector3(x, -0.68, 0), Vector3(x, -0.13, -0.34), Vector2(0.068, 0.068), SILVER)
	kit.box(Vector3(0, -1.07, 0.065), Vector3(1.63, 0.165, 0.079), DARK, 0.022)
	return kit
