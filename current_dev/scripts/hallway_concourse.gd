extends RefCounted
## The promenade and its two open cross passages are fixed landmarks.
## Manufacture a single static mesh, leaving lamps, signs and carts separate.
const Rules := preload("res://scripts/hallway_rules.gd")
const Type := preload("res://scripts/flight_console_theme.gd")
const WHITE := Color("#e3e5d8")
const PALE := Color("#a1bbc2")
const DARK := Color("#132531")
const IRON := Color("#334956")
const BLUE := Color("#18627a")
const GOLD := Color("#eda34d")
const BRASS := Color("#b57841")
const ICE := Color("#9beafc")
const GLOW := IndustrialArt.LIGHT
const STEEL := IndustrialArt.STEEL
const PAINT := IndustrialArt.PAINT
const DECK := 0.66
var _font := Type.typeface(0.86)

func label(parent: Node3D, at: Vector3, yaw: float, title: String, tint: Color, height: float) -> Label3D:
	var text := Label3D.new()
	text.position = at
	text.rotation.y = yaw
	text.font = _font
	text.font_size = 86
	text.pixel_size = height / 86.0
	text.outline_size = 3
	text.outline_modulate = DARK
	text.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	text.double_sided = false
	text.text = title
	text.modulate = tint
	parent.add_child(text)
	return text

func build(parent: Node3D, job: Rules, finish: Material) -> void:
	var h := IndustrialArt.new()
	_ceiling(h)
	for i in Rules.BAYS:
		var z := job.bays[i].y
		var accent: Color = [GOLD, Color("#54cec6"), Color("#ee7652")][i]
		_window(h, z, accent)
		_bulkhead(h, z, accent)
		_bay_tape(h, job.bays[i])
		label(parent, Vector3(-3.978, 2.16, z + 1.96), PI * 0.5, "0%d" % (i + 1), WHITE, 0.71)
		label(parent, Vector3(-3.96, 1.68, z + 1.96), PI * 0.5, "B A Y", accent, 0.24)
		label(parent, Vector3(-3.954, 2.94, z), PI * 0.5, ["ARRIVALS", "OBSERVATION", "DEPARTURES"][i], ICE, 0.29)
		for offset in [-2.64, 2.64]:
			_frame(h, z + offset)
	for i in Rules.LANES.size():
		var z: float = Rules.LANES[i]
		for side: float in [-1, 1]:
			_passage(h, side, z)
		_sign(parent, h, z, i + 2)
	for z in [5.26, -21.19]:
		_window(h, z, ICE)
		_bulkhead(h, z, GOLD)
		_frame(h, z - 0.33)
		label(parent, Vector3(-3.954, 2.94, z), PI * 0.5, "TRANSFER", ICE, 0.29)
	_end(h, parent, -22.7, 1.0)
	_end(h, parent, 7.48, -1.0)
	_towers(h)
	parent.add_child(h.instance(finish))

func _ceiling(h: IndustrialArt) -> void:
	h.box(Vector3(0, 4.43, -7.61), Vector3(8.76, 0.22, 30.45), DARK, 0, Basis.IDENTITY, DECK)
	for side: float in [-1, 1]:
		for j in 4:
			var x := side * (1.62 + 0.19 * j)
			h.rod(Vector3(x, 4.09, -22.7), Vector3(x, 4.09, 7.48), 0.069, BRASS if j == 1 else IRON, STEEL, 9)
		h.box(Vector3(side * 2.87, 4.18, -7.61), Vector3(1.02, 0.29, 30.2), BLUE, 0.06)
		for n in 8:
			var z := 6.0 - n * 4.0
			var lamp := Vector3(1.14 * side, 4.146, z)
			h.box(lamp, Vector3(0.49, 0.27, 3.68), IRON, 0.06)
			h.box(lamp + Vector3.DOWN * 0.135, Vector3(0.273, 0.07, 2.87), ICE, 0.02, Basis.IDENTITY, GLOW)
			h.box(Vector3(side * 0.414, 4.21, z), Vector3(0.79, 0.203, 3.94), PALE, 0.067)
			for rib in 8:
				h.box(Vector3(side * 2.84, 4.019, z - 1.47 + rib * 0.416), Vector3(0.64, 0.04, 0.232), DARK)
			h.box(Vector3(side * 0.12, 4.102, z), Vector3(0.084, 0.038, 3.86), BRASS, 0.011, Basis.IDENTITY, STEEL)

func _frame(h: IndustrialArt, z: float) -> void:
	for s: float in [-1, 1]:
		var post := Vector3(3.975 * s, 1.71, z)
		h.box(post, Vector3(0.427, 3.56, 0.41), IRON, 0.07)
		h.box(post - Vector3(0.126 * s, 0.0, 0), Vector3(0.33, 2.64, 0.335), WHITE, 0.052)
		h.box(Vector3(3.722 * s, 0.42, z), Vector3(0.34, 0.84, 0.43), BLUE, 0.05)
		h.box(Vector3(3.525 * s, 0.41, z), Vector3(0.07, 0.51, 0.18), BRASS, 0.016)
		h.box(Vector3(3.67 * s, 1.83, z), Vector3(0.061, 1.42, 0.112), ICE, 0.017, Basis.IDENTITY, GLOW)
		var a := Vector3(3.886 * s, 2.767, z)
		var b := Vector3(2.511 * s, 4.195, z)
		h.rail(a, b, Vector2(0.43, 0.52), IRON, STEEL, 0.034)
		h.rail(a - Vector3(0.174 * s, 0.0, 0), b - Vector3(0.174 * s, 0.0, 0), Vector2(0.338, 0.418), WHITE, PAINT, 0.061)
		h.box(a, Vector3(0.544, 0.437, 0.522), BLUE, 0.059)
		for side in [-1, 1]:
			h.rod(a + Vector3.BACK * side * 0.234, a + Vector3.BACK * side * 0.282, 0.112, BRASS, STEEL, 8)
	h.box(Vector3(0, 4.014, z), Vector3(5.29, 0.16, 0.38), PALE, 0.028)

func _window(h: IndustrialArt, z: float, trim: Color) -> void:
	for height in [0.34, 3.875]:
		h.box(Vector3(4.14, height, z), Vector3(0.36, 0.79, 5.44), PALE, 0.063)
	h.box(Vector3(4.017, 0.17, z), Vector3(0.36, 0.291, 5.315), IRON, 0.021)
	h.box(Vector3(3.81, 0.35, z), Vector3(0.08, 0.061, 5.18), ICE, 0.012, Basis.IDENTITY, GLOW)
	for y in [0.775, 3.44]:
		h.rod(Vector3(4.108, y, z - 2.72), Vector3(4.108, y, z + 2.72), 0.115, IRON)
	h.rod(Vector3(3.736, 1.007, z - 2.63), Vector3(3.736, 1.007, z + 2.63), 0.051, BRASS)
	for s: float in [-1, 1]:
		var low := Vector3(4.126, 0.72, z + 1.22 * s)
		h.rail(low, low + Vector3(0.0, 2.75, -0.495 * s), Vector2(0.121, 0.128), IRON, STEEL, 0.019)
		h.rail(low, low + Vector3(-0.39, 0.29, 0), Vector2(0.081, 0.08), BLUE)
		h.box(Vector3(3.93, 0.548, low.z), Vector3(0.096, 0.202, 1.48), BLUE, 0.02)
		h.box(Vector3(3.87, 0.548, low.z), Vector3(0.017, 0.068, 1.31), trim, 0.005)
		h.box(Vector3(3.981, 3.684, low.z), Vector3(0.088, 0.13, 1.43), trim, 0.016, Basis.IDENTITY, GLOW)

func _bulkhead(h: IndustrialArt, z: float, trim: Color) -> void:
	h.box(Vector3(-4.33, 2.17, z), Vector3(0.242, 4.32, 5.55), IRON)
	h.box(Vector3(-4.199, 1.394, z), Vector3(0.105, 2.827, 2.5), DARK, 0.048)
	for s: float in [-1, 1]:
		var panel := Vector3(-4.111, 1.346, z + s * 0.557)
		h.box(panel, Vector3(0.126, 2.65, 1.069), PALE, 0.042)
		h.box(panel + Vector3(0.061, 0.447, 0), Vector3(0.069, 0.58, 0.623), DARK, 0.026)
		h.box(panel + Vector3(0.094, 0.447, 0), Vector3(0.036, 0.442, 0.498), BLUE, 0.016, Basis.IDENTITY, h.GLASS)
		h.box(panel + Vector3(0.061, -0.328, 0), Vector3(0.04, 0.306, 1.071), trim, 0.012)
		h.box(panel + Vector3(0.098, -0.32, -0.414 * s), Vector3(0.071, 0.592, 0.05), BRASS)
		h.box(Vector3(-4.06, 1.44, z + s * 1.248), Vector3(0.262, 2.913, 0.209), BLUE, 0.052)
		h.box(Vector3(-4.105, 1.93, z + s * 1.944), Vector3(0.186, 3.84, 1.119), WHITE, 0.052)
		h.box(Vector3(-4.052, 2.084, z + s * 1.944), Vector3(0.122, 1.48, 1.118), BLUE, 0.028)
		for j in 6:
			h.box(Vector3(-4.006, 0.31 + 0.083 * j, z + s * 1.944), Vector3(0.08, 0.052, 0.762), IRON, 0.005)
	h.box(Vector3(-4.059, 2.941, z), Vector3(0.19, 0.421, 2.85), DARK, 0.041)
	h.box(Vector3(-4.007, 3.203, z), Vector3(0.186, 0.068, 2.02), trim, 0.019, Basis.IDENTITY, GLOW)
	var screen := Vector3(-3.951, 2.136, z - 1.942)
	h.box(screen, Vector3(0.156, 1.12, 0.72), DARK, 0.043)
	for j in 8:
		h.box(screen + Vector3(0.09, 0.39 - j * 0.105, 0), Vector3(0.028, 0.044, 0.25 + 0.19 * sin(j)), trim if j % 4 else ICE, 0.009, Basis.IDENTITY, GLOW)

func _bay_tape(h: IndustrialArt, center: Vector2) -> void:
	for x: float in [-1, 1]:
		for z: float in [-1, 1]:
			var p := Vector3(center.x + x * 1.762, 0.004, center.y + z * 1.301)
			h.box(p - Vector3.RIGHT * x * 0.228, Vector3(0.51, 0.006, 0.054), GOLD)
			h.box(p - Vector3.BACK * z * 0.186, Vector3(0.054, 0.006, 0.428), GOLD)
			for j in 4:
				h.box(p - Vector3.RIGHT * x * (0.575 + 0.068 * j), Vector3(0.03, 0.005, 0.059), WHITE, 0, Basis(Vector3.UP, 0.46))

func _passage(h: IndustrialArt, side: float, z: float) -> void:
	var center := Vector3(7.58 * side, 0, z)
	h.box(center + Vector3.DOWN * 0.086, Vector3(6.71, 0.154, 3.35), IRON, 0, Basis.IDENTITY, DECK)
	h.box(center + Vector3.UP * 3.31, Vector3(6.95, 0.21, 3.22), DARK)
	h.box(Vector3(side * 10.75, 1.62, z), Vector3(0.29, 3.34, 3.31), DARK, 0, Basis.IDENTITY, DECK)
	h.box(Vector3(side * 4.21, 3.63, z), Vector3(0.22, 1.19, 2.92), BLUE)
	for s: float in [-1, 1]:
		h.box(center + Vector3(0, 0.34, 1.53 * s), Vector3(6.84, 0.74, 0.31), BLUE)
		h.box(center + Vector3(0, 0.55, 1.356 * s), Vector3(6.71, 0.081, 0.088), GOLD, 0, Basis.IDENTITY, GLOW)
		h.rod(center + Vector3(-3.42, 0.94, 1.434 * s), center + Vector3(3.42, 0.94, 1.434 * s), 0.042, BRASS)
		for j in 4:
			var jamb := center + Vector3(j * 2.18 - 3.26, 1.94, 1.51 * s)
			h.box(jamb, Vector3(0.13, 2.62, 0.14), IRON, 0.03)
	for i in 5:
		var x := (4.22 + 1.33 * i) * side
		h.box(Vector3(x, 3.16, z), Vector3(0.17, 0.114, 2.28), GOLD, 0.018, Basis.IDENTITY, GLOW)

func _sign(parent: Node3D, h: IndustrialArt, z: float, next: int) -> void:
	h.box(Vector3(0, 3.179, z), Vector3(4.44, 0.72, 0.202), IRON, 0.071)
	for s: float in [-1, 1]:
		h.rod(Vector3(1.975 * s, 3.406, z), Vector3(1.975 * s, 4.31, z), 0.049, BRASS)
		h.box(Vector3(0, 3.179, z + s * 0.102), Vector3(4.24, 0.592, 0.06), DARK)
		var bay := next if s > 0 else next - 1
		label(parent, Vector3(-0.651 * s, 3.183, z + s * 0.142), 0 if s > 0 else PI, "BAY  0%d" % bay, WHITE, 0.354)
		label(parent, Vector3(0.857 * s, 3.183, z + s * 0.142), 0 if s > 0 else PI, "CROSSING", GOLD, 0.209)
		for direction in [-1, 1]:
			var p := Vector3(-1.61 * s, 3.31, z + s * 0.151)
			h.rail(p, p + Vector3(direction * 0.148, -0.177, 0), Vector2(0.023, 0.059), ICE, GLOW)

func _end(h: IndustrialArt, parent: Node3D, z: float, s: float) -> void:
	h.box(Vector3(0, 2.16, z), Vector3(8.97, 4.32, 0.21), BLUE)
	for x: float in [-1, 1]:
		h.box(Vector3(x * 3.21, 2.12, z + 0.27 * s), Vector3(2.13, 4.41, 0.39), WHITE, 0.116)
		h.box(Vector3(x * 1.033, 1.57, z + 0.19 * s), Vector3(2.01, 3.13, 0.12), IRON, 0.05, Basis.IDENTITY, DECK)
		h.box(Vector3(x * 2.17, 1.66, z + 0.502 * s), Vector3(0.122, 3.37, 0.114), GOLD, 0.03, Basis.IDENTITY, GLOW)
		h.box(Vector3(x * 1.033, 1.325, z + 0.256 * s), Vector3(2.01, 0.16, 0.039), GOLD)
	label(parent, Vector3(0, 3.532, z + 0.178 * s), 0.0 if s > 0 else PI, "T R A N S I T", WHITE, 0.46)

func _towers(h: IndustrialArt) -> void:
	for j in 11:
		var at := Vector3(26.0 + 3.2 * sin(j), -12 + sin(j * 1.9) * 3.0, 12 - j * 8.11)
		var top := at + Vector3.UP * (9.0 + 4.02 * cos(j * 2.35))
		h.rod(at + Vector3.DOWN * 42.0, top, 1.34, DARK, DECK, 10, 0.93)
		h.rod(top, top + Vector3.UP * 3.4, 0.115, IRON)
		h.oval(top + Vector3.UP * 3.5, Vector3.ONE * 0.162, Color("#ff6b29"), GLOW)
		for k in 4:
			var base := top + Vector3.DOWN * (0.72 + 2.67 * k)
			h.rod(base, base + Vector3.UP * 0.85, 1.86, IRON, STEEL, 10, 1.41)
			h.rod(base, base + Vector3.UP * 0.11, 1.94, GOLD if j % 2 else ICE, GLOW, 10)
