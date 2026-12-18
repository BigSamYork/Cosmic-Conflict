extends RefCounted
## Fittings with a common footprint for swapping cargo between the
## marshalling stands and the raised rollers feeding the ship's hold.

const Job := preload("res://scripts/deckhand_rules.gd")
const BLACK := Color("#17212a")
const IRON := Color("#485866")
const STEEL := Color("#8f9fa7")
const CHROME := Color("#c9d2d1")
const AMBER := Color("#f0a834")
const RUST := Color("#a94b20")
const COLD := Color("#c0f4ff")
const HOT := Color("#ffd48c")
const LIGHT := IndustrialArt.LIGHT
const METAL := IndustrialArt.STEEL
const RACK := 0.53
const DOCK := 1.28
const HEIGHT := 1.54

static func hazard(h: IndustrialArt, at: Vector3, count: int, pitch: float) -> void:
	var center := at - Vector3.RIGHT * (count - 1) * pitch * 0.5
	for i in count:
		h.box(center + Vector3.RIGHT * i * pitch, Vector3(0.45, 0.81, 0.05) * pitch,
			BLACK, 0, Basis(Vector3.BACK, -0.55))

static func platform(h: IndustrialArt, at: Vector2, i: int, raised: bool) -> void:
	var y := DOCK if raised else RACK
	var p := Vector3(at.x, y, at.y)
	var tint: Color = Job.TINT[i]
	h.box(p + Vector3.DOWN * y * 0.53, Vector3(3.50, y * 0.92, 2.80), BLACK, 0.10)
	h.box(p + Vector3.DOWN * 0.25, Vector3(3.75, 0.30, 2.95), IRON, 0.06)
	for side: float in [-1, 1]:
		var edge := p + Vector3.RIGHT * 1.6 * side
		h.box(edge + Vector3.DOWN * 0.04, Vector3(0.37, 0.22, 2.91), tint.darkened(0.15), 0.045)
		h.box(edge + Vector3.UP * 0.079, Vector3(0.11, 0.025, 2.51), tint, 0, Basis.IDENTITY, LIGHT)
		for z: float in [-1.12, 1.12]:
			var foot := edge + Vector3.BACK * z
			h.box(foot + Vector3.DOWN * y * 0.48, Vector3(0.42, y * 0.86, 0.47), STEEL, 0.052, Basis.IDENTITY, METAL)
			h.box(foot + Vector3.DOWN * (y - 0.09), Vector3(0.61, 0.17, 0.64), IRON, 0.028)
	var front := p + Vector3.BACK * 1.49
	h.box(front + Vector3.DOWN * 0.21, Vector3(2.83, 0.34, 0.12), tint.darkened(0.24), 0.03)
	for side: float in [-1, 1]:
		var fixture := front + Vector3(side * 1.10, -0.21, 0.064)
		h.box(fixture, Vector3(0.50, 0.20, 0.04), BLACK)
		h.box(fixture + Vector3.BACK * 0.023, Vector3(0.40, 0.092, 0.018), tint, 0, Basis.IDENTITY, LIGHT)
	if raised:
		for k in 25:
			var roller := p + Vector3(0, -0.12, 1.26 - k * 0.29)
			h.rod(roller + Vector3.LEFT * 1.39, roller + Vector3.RIGHT * 1.39, 0.12, STEEL if k % 2 else IRON, METAL, 12)
		for side: float in [-1, 1]:
			var line := p + Vector3(1.50 * side, -0.20, -3.60)
			h.box(line, Vector3(0.36, 0.45, 4.51), IRON, 0.038)
			h.box(line + Vector3.UP * 0.24, Vector3(0.095, 0.06, 4.44), AMBER)
		h.box(p + Vector3(0, -0.65, -3.62), Vector3(3.01, 1.19, 4.50), BLACK, 0.09)
		h.box(p + Vector3(0, -0.76, 1.415), Vector3(2.79, 0.43, 0.05), IRON)
		hazard(h, p + Vector3(0, -0.76, 1.45), 10, 0.255)
	else:
		h.box(p + Vector3.DOWN * 0.052, Vector3(2.89, 0.10, 2.54), STEEL, 0.025, Basis.IDENTITY, METAL)
		for k in 10:
			h.box(p + Vector3.RIGHT * (k - 4.5) * 0.266, Vector3(0.08, 0.009, 2.5), BLACK)

static func freight(i: int) -> IndustrialArt:
	var h := IndustrialArt.new()
	var tint: Color = Job.TINT[i]
	var paint := tint.darkened(0.16)
	var mid := HEIGHT * 0.5
	# Corner castings and quick-release slots match the two jaws.
	for y in [0.095, HEIGHT - 0.095]:
		h.box(Vector3(0, y, 0), Vector3(2.29, 0.19, 1.86), BLACK, 0.048)
		h.box(Vector3(0, y, 0), Vector3(2.17, 0.087, 1.89), STEEL, 0.024, Basis.IDENTITY, METAL)
	for side: float in [-1, 1]:
		for z: float in [-0.82, 0.82]:
			h.box(Vector3(1.06 * side, mid, z), Vector3(0.22, HEIGHT, 0.20), paint, 0.034)
			for y in [0.14, HEIGHT - 0.14]:
				h.box(Vector3(1.08 * side, y, z), Vector3(0.22, 0.26, 0.28), STEEL, 0.03, Basis.IDENTITY, METAL)
				h.box(Vector3(1.11 * side, y, z), Vector3(0.18, 0.126, 0.12), BLACK, 0.016)
		h.box(Vector3(side * 1.15, HEIGHT - 0.31, 0), Vector3(0.10, 0.15, 1.36), STEEL, 0.035)
	if i == 2:
		# Insulated fuel-cell stack.
		for x: float in [-0.68, 0, 0.68]:
			for z: float in [-0.39, 0.39]:
				var tank := Vector3(x, 0, z)
				h.rod(tank + Vector3.UP * 0.14, tank + Vector3.UP * 1.35, 0.325, paint, IndustrialArt.PAINT, 16)
				for y: float in [0.30, 1.13]:
					h.hoop(tank + Vector3.UP * y, Vector3.UP, 0.334, 0.042, CHROME, METAL, 16, 6)
				h.oval(tank + Vector3.UP * 1.32, Vector3(0.324, 0.16, 0.324), paint)
	else:
		h.box(Vector3.UP * mid, Vector3(2.07, 1.33, 1.57), paint.darkened(0.32), 0.09)
		if i == 0:
			for k in 13:
				h.box(Vector3(0.15 * (k - 6), mid, 0), Vector3(0.093, 1.17, 1.72), paint, 0.029)
			for k in 4:
				h.box(Vector3(0, HEIGHT - 0.085, (k - 1.5) * 0.35), Vector3(1.81, 0.18, 0.23), tint, 0.036)
		else:
			for side: float in [-1, 1]:
				h.rail(Vector3(-0.97, mid - 0.59 * side, 0.84), Vector3(0.97, mid + 0.59 * side, 0.84),
					Vector2(0.14, 0.14), paint, IndustrialArt.PAINT, 0.023)
				h.box(Vector3(0.52 * side, HEIGHT - 0.105, 0), Vector3(0.97, 0.21, 1.40), paint, 0.054)
	h.box(Vector3(0, mid, 0.92), Vector3(0.87, 0.89, 0.12), BLACK, 0.04)
	h.box(Vector3(0, mid, 0.98), Vector3(0.76, 0.78, 0.022), paint.darkened(0.35))
	for side: float in [-1, 1]:
		h.box(Vector3(0.478 * side, mid, 0.96), Vector3(0.078, 1.25, 0.08), BLACK, 0.012)
		h.box(Vector3(0.478 * side, mid, 1.006), Vector3(0.041, 0.70, 0.012), tint, 0, Basis.IDENTITY, LIGHT)
	return h

static func gantry() -> IndustrialArt:
	var h := IndustrialArt.new()
	for front: float in [-1, 1]:
		h.box(Vector3(0, 0.95, front * 0.95), Vector3(19.6, 0.88, 0.34), AMBER, 0.07)
		for y in [0.51, 1.4]:
			h.box(Vector3(0, y, front * 0.95), Vector3(19.65, 0.15, 0.55), IRON, 0.02)
		for j in 15:
			var x := (j - 7) * 1.26
			h.box(Vector3(x, 0.97, front * 1.13), Vector3(0.13, 0.75, 0.11), RUST)
	for side: float in [-1, 1]:
		h.box(Vector3(side * 9.42, -0.18, 0), Vector3(1.03, 3.01, 3.27), IRON, 0.11)
		h.box(Vector3(side * 9.42, 0.43, 1.64), Vector3(0.83, 0.15, 0.07), HOT, 0.02, Basis.IDENTITY, LIGHT)
	return h

static func winch() -> IndustrialArt:
	var h := IndustrialArt.new()
	h.box(Vector3.UP * 0.31, Vector3(2.76, 0.86, 1.77), AMBER, 0.11)
	h.box(Vector3(0, 0.02, 0), Vector3(2.85, 0.28, 1.88), IRON, 0.04)
	h.box(Vector3(0, 0.27, 0.994), Vector3(2.45, 0.43, 0.24), AMBER, 0.04)
	hazard(h, Vector3(0, 0.27, 1.12), 7, 0.31)
	for side: float in [-1, 1]:
		for z: float in [-0.57, 0.57]:
			var point := Vector3(0.78 * side, -0.19, z)
			h.rod(point + Vector3.FORWARD * 0.21, point + Vector3.BACK * 0.21, 0.275, BLACK, METAL, 16)
			h.rod(point + Vector3.FORWARD * 0.25, point + Vector3.BACK * 0.25, 0.161, STEEL, METAL, 16)
		h.box(Vector3(1.15 * side, -0.15, 0.76), Vector3(0.25, 0.13, 0.12), HOT, 0, Basis.IDENTITY, LIGHT)
	return h

static func hoist() -> IndustrialArt:
	var h := IndustrialArt.new()
	h.box(Vector3.UP * 0.22, Vector3(2.41, 0.40, 1.54), AMBER, 0.075)
	h.box(Vector3.UP * 0.067, Vector3(2.29, 0.13, 1.68), BLACK, 0.024)
	h.box(Vector3.UP * 0.443, Vector3(1.14, 0.24, 0.97), IRON, 0.048)
	for k in 7:
		h.box(Vector3((k - 3) * 0.14, 0.573, 0), Vector3(0.068, 0.028, 0.76), BLACK)
	for z: float in [-0.54, 0.54]:
		h.rod(Vector3(-1.38, 0.23, z), Vector3(1.38, 0.23, z), 0.086, CHROME, METAL, 14)
		for x: float in [-0.78, 0.78]:
			var lug := Vector3(x, 0.34, z)
			h.rod(lug, lug + Vector3.UP * 0.25, 0.145, BLACK, METAL, 12, 0.08)
	hazard(h, Vector3(0, 0.259, 0.78), 9, 0.23)
	return h

static func jaw(side: float) -> IndustrialArt:
	var h := IndustrialArt.new()
	h.box(Vector3.UP * 0.23, Vector3(0.30, 0.36, 1.82), BLACK, 0.056)
	h.box(Vector3.UP * 0.31, Vector3(0.35, 0.22, 1.74), AMBER, 0.033)
	for z: float in [-0.49, 0.49]:
		h.box(Vector3(0, -0.14, z), Vector3(0.21, 0.71, 0.31), IRON, 0.04, Basis.IDENTITY, METAL)
		h.box(Vector3(-0.058 * side, -0.465, z), Vector3(0.30, 0.15, 0.34), AMBER, 0.027)
	h.box(Vector3(0, 0.24, 0.92), Vector3(0.19, 0.14, 0.035), COLD, 0.012, Basis.IDENTITY, LIGHT)
	return h

static func structure(h: IndustrialArt) -> void:
	# The transfer rollers feed a common raised ship apron. The engine
	# nacelles and the feet rest above the ends of all three loading lanes.
	var apron := Vector3(0, DOCK * 0.5, -15.04)
	h.box(apron, Vector3(16.45, DOCK, 11.60), IRON, 0.14)
	for i in 19:
		var p := Vector3((i - 9) * 0.82, DOCK + 0.01, -9.54)
		h.box(p, Vector3(0.53, 0.027, 0.085), AMBER)
	for side: float in [-1, 1]:
		h.box(Vector3(7.88 * side, DOCK, -14.91), Vector3(0.10, 0.037, 10.75), COLD, 0, Basis.IDENTITY, LIGHT)
		for k in 2:
			var row := Vector3((k * 4.63 + 2.625) * side, DOCK * 0.55, -9.24)
			h.box(row, Vector3(1.62, 0.83, 0.24), BLACK, 0.064)
			h.box(row + Vector3.BACK * 0.127, Vector3(1.36, 0.063, 0.038), COLD, 0, Basis.IDENTITY, LIGHT)
	# Double-height galleries, services, and crane runways. Leave the
	# center of the launch aperture clear out to the planet beyond.
	for side: float in [-1, 1]:
		var lamp := COLD if side < 0 else HOT
		h.box(Vector3(17.9 * side, 6.0, -5), Vector3(1.0, 14, 31), BLACK)
		h.box(Vector3(9.42 * side, 8.22, 0), Vector3(1.17, 0.70, 15.3), IRON, 0.08)
		h.box(Vector3(9.42 * side, 7.86, 0), Vector3(0.13, 0.06, 14.75), lamp, 0, Basis.IDENTITY, LIGHT)
		for k in 7:
			var z := 5.42 - 4.07 * k
			var foot := Vector3(9.42 * side, 0, z)
			if k < 4:
				h.box(foot + Vector3.UP * 0.43, Vector3(1.54, 0.86, 1.74), BLACK, 0.10)
				h.box(foot + Vector3.UP * 4.29, Vector3(0.74, 7.72, 0.85), STEEL, 0.085, Basis.IDENTITY, METAL)
				h.box(foot + Vector3(-0.37 * side, 3.44, 0), Vector3(0.10, 4.70, 0.36), IRON)
				h.box(foot + Vector3(-0.423 * side, 3.70, 0), Vector3(0.03, 3.97, 0.085), lamp, 0, Basis.IDENTITY, LIGHT)
				h.box(foot + Vector3.UP * 1.51, Vector3(0.89, 1.15, 1.04), AMBER, 0.043)
				h.box(foot + Vector3.UP * 7.12, Vector3(0.96, 0.62, 1.13), RUST, 0.054)
				h.rail(foot + Vector3(0, 6.8, 0), foot + Vector3(0, 8.14, -1.49), Vector2(0.25, 0.37), IRON)
			var gallery := Vector3(13.56 * side, 3.9, z)
			h.box(gallery, Vector3(6.0, 0.48, 4.00), IRON, 0.048)
			h.box(gallery + Vector3(-2.80 * side, -0.23, 0), Vector3(0.37, 0.56, 3.85), BLACK)
			h.box(gallery + Vector3(-3.0 * side, -0.30, 0), Vector3(0.045, 0.14, 2.96), lamp, 0, Basis.IDENTITY, LIGHT)
			h.box(gallery + Vector3(2.35 * side, 2.25, 0), Vector3(0.70, 13.0, 0.65), STEEL, 0.05)
			for j in 4:
				h.box(gallery + Vector3(-2.79 * side, 0.75, j - 1.5), Vector3(0.079, 1.1, 0.079), AMBER)
			for y in [0.79, 1.27]:
				h.box(gallery + Vector3(-2.79 * side, y, 0), Vector3(0.083, 0.084, 4.09), AMBER)
			for y in [1.1, 2.4, 6.5]:
				h.box(gallery + Vector3(3.67 * side, y, 0), Vector3(0.26, 0.62, 3.35), lamp.darkened(0.43), 0, Basis.IDENTITY, LIGHT)
			for j in 3:
				h.box(gallery + Vector3(side * (j * 1.11 - 1.45), -2.55, 0), Vector3(0.98, 2.45, 2.91),
					[STEEL, RUST, IRON][(k + j) % 3], 0.11)
		for i in 4:
			var line := Vector3((11.43 + 0.37 * i) * side, 8.47 + 0.18 * i, -20)
			h.rod(line, line + Vector3.BACK * 29.0, 0.151, RUST if i == 2 else STEEL, METAL, 12)
		var pier := Vector3(side * 12, 5, -20)
		h.box(pier, Vector3(7.6, 15.2, 3.4), IRON, 0.51)
		for lane in 4:
			h.box(pier + Vector3((-3.55 + lane * 1.68) * side, 0, 1.74), Vector3(0.35, 12.0, 0.72), STEEL, 0.044)
		h.box(pier + Vector3(-2.64 * side, -0.55, 1.72), Vector3(0.37, 7.0, 0.23), lamp, 0, Basis.IDENTITY, LIGHT)
		h.rail(Vector3(8.51 * side, 5.8, -18), Vector3(5.33 * side, 10.5, -18), Vector2(1.12, 1.53), IRON)
		h.rail(Vector3(8.17 * side, 5.90, -17.27), Vector3(5.27 * side, 10.1, -17.27), Vector2(0.13, 0.28), lamp, LIGHT)
	h.box(Vector3(0, 10.8, -19.1), Vector3(14, 1.9, 2.72), BLACK, 0.28)
	h.box(Vector3(0, 9.9, -17.64), Vector3(12.4, 0.16, 0.19), COLD, 0, Basis.IDENTITY, LIGHT)
