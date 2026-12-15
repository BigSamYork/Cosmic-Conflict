extends RefCounted

# Fittings are authored in the imported transport's frame, +Z aft.
# Each load shares its deck and restraints in one indexed mesh.
const Art := preload("res://scripts/industrial_art.gd")
const Discharge := preload("res://scripts/discharge_art.gd")
const GRAPHITE := Color("#303b40")
const STEEL := Color("#79888e")
const EDGE := Color("#a4adb1")
const OXIDE := Color("#7e5141")
const OCHRE := Color("#bc7832")
const ENAMEL := Color("#c4c4b4")
const COOL := Color("#79d2e5")
const GREEN := Color("#7bebb7")
const AMBER := Color("#efad51")
const PORT := Vector3(-2.306, -0.218, 0.732)
const PORT_AXIS := Vector3(-0.819, 0.049, 0.572)
const CLINIC_PORT := Vector3(2.169, 0.75, 1.79)
const WINCH := Vector3(0.0, -0.32, 4.17)
const HITCH := Vector3(0.0, -0.20, -3.954)

static func attach(parent: Node3D, role: String) -> void:
	var key := "service:" + role
	var cached := VectorArt.cached_model(key)
	if cached == null:
		var art := Art.new()
		match role:
			"mold": _mold(art)
			"tender": _tender(art)
			"reeds": _reeds(art)
			"cradle": _cradle(art)
			"courier": _courier(art)
			"relay": _relay(art)
			"foundry": _foundry(art)
			"ward": _ward(art)
			"clinic": _clinic(art)
			"tow": _tow(art)
			"trailer": _trailer(art)
		if role in ["tender", "cradle", "courier"]:
			# The boom carries the transfer lens just outside the port engine
			# when seen from behind on the pilot's approach.
			var pad := Vector3(-1.695, -0.298, 0.207)
			fairing(art, pad, Vector3(0.819, 0.749, 1.179), STEEL)
			for z: float in [-0.142, 0.54]:
				art.rod(Vector3(-1.269, -0.488, z), Vector3(-1.991, -0.488, z), 0.163, GRAPHITE, Art.STEEL, 10)
			socket(art, PORT, PORT_AXIS, 0.27)
		cached = VectorArt.remember_model(key, art.build())
	parent.add_child(cached)

# A closed pressure fairing. Each longitudinal panel follows the same
# tapered stations as the end caps, leaving no cracks around the bends.
static func fairing(art: Art, center: Vector3, size: Vector3, tint: Color) -> void:
	var contour := PackedVector2Array([Vector2(-0.75, -1), Vector2(-1, -0.64),
		Vector2(-1, 0.45), Vector2(-0.80, 0.86), Vector2(-0.52, 1),
		Vector2(0.52, 1), Vector2(0.80, 0.86), Vector2(1, 0.45),
		Vector2(1, -0.64), Vector2(0.75, -1)])
	var last := PackedVector3Array()
	var half := size * 0.5
	for station in 4:
		var height: float = [0.64, 0.96, 1.0, 0.79][station]
		var breadth: float = [0.71, 0.98, 1.0, 0.86][station]
		var z: float = [-1.0, -0.74, 0.83, 1.0][station]
		var ring := PackedVector3Array()
		for p in contour:
			ring.append(center + Vector3(p.x * breadth, p.y * height, z) * half)
		for j in contour.size():
			var k := (j + 1) % contour.size()
			if station > 0:
				var outward := (ring[j] - last[j]).cross(last[k] - last[j]).normalized()
				var color := tint.darkened(0.28) if j in [0, 8, 9] else tint
				art.panel(last[j], ring[j], ring[k], last[k], color, Art.PAINT, outward)
			if station == 0 or station == 3:
				var normal := Vector3.FORWARD if station == 0 else Vector3.BACK
				art.triangle(center + Vector3.BACK * half.z * z, ring[j], ring[k], GRAPHITE, normal)
		last = ring

static func _saddle(art: Art, width: float, length: float) -> void:
	# Twin longitudinal shoes land on the cabin shoulders, straddling
	# the roof grille and the centre roof hatch.
	for side: float in [-1.0, 1.0]:
		art.box(Vector3(side * 0.647, 1.159, 0.06), Vector3(0.29, 0.176, 3.12), GRAPHITE, 0.048, Basis.IDENTITY, Art.STEEL)
		var z := side * minf(1.32, length * 0.36)
		art.box(Vector3(0, 1.272, z), Vector3(width, 0.195, 0.315), STEEL, 0.047, Basis.IDENTITY, Art.STEEL)
		for x: float in [-0.649, 0.649]:
			var foot := Vector3(x, 1.192, z)
			art.box(foot, Vector3(0.432, 0.231, 0.479), EDGE, 0.046, Basis.IDENTITY, Art.STEEL)
	art.box(Vector3(0, 1.392, 0), Vector3(width - 0.07, 0.161, length), GRAPHITE, 0.063, Basis.IDENTITY, Art.STEEL)

static func socket(art: Art, at: Vector3, normal: Vector3, radius: float, glass := Color("#14564e")) -> void:
	var axis := normal.normalized()
	var up := axis.cross(Vector3.UP).normalized()
	var right := up.cross(axis)
	art.rod(at - axis * radius * 2.61, at - axis * radius * 0.33, radius * 1.26, GRAPHITE, Art.FRAME, 16, radius * 1.17)
	art.rod(at - axis * radius * 0.47, at, radius * 1.22, STEEL, Art.STEEL, 16, radius * 1.06)
	art.rod(at - axis * radius * 0.03, at + axis * radius * 0.097, radius * 0.88, Art.SEAL, Art.FRAME, 16)
	art.hoop(at + axis * radius * 0.071, axis, radius * 0.908, radius * 0.169, EDGE, Art.STEEL, 16)
	art.rod(at + axis * radius * 0.07, at + axis * radius * 0.114, radius * 0.68, glass, Art.GLASS, 16)
	for i in 6:
		var direction := up * cos(TAU * i / 6) + right * sin(TAU * i / 6)
		var bolt := at + radius * (direction * 0.949 + axis * 0.188)
		art.rod(bolt, bolt + axis * radius * 0.061, radius * 0.08, Art.IRON, Art.STEEL, 6)

static func beacon(at: Vector3, normal: Vector3, radius: float, tint := GREEN) -> Node3D:
	var key := "beacon:%s:%s" % [radius, tint.to_html()]
	var lamp := VectorArt.cached_model(key)
	if lamp == null:
		var art := Art.new()
		art.oval(Vector3.FORWARD * radius * 0.108, Vector3(0.627, 0.627, 0.091) * radius,
			tint, Art.LIGHT, Basis.IDENTITY, 16, 6)
		art.rod(Vector3.FORWARD * radius * 0.18, Vector3.FORWARD * radius * 0.214, radius * 0.29,
			tint.lightened(0.36), Art.LIGHT, 14)
		lamp = VectorArt.remember_model(key, art.build())
	lamp.transform = Transform3D(Basis.looking_at(normal.normalized()), at)
	var glow := Discharge.glow(tint, radius * 8.2, 0.059)
	glow.position = Vector3.FORWARD * radius * 0.29
	lamp.add_child(glow)
	return lamp

static func pulse(lamp: Node3D, age: float, gain: float) -> void:
	Discharge.drive(lamp.get_child(1), age, gain)

static func _mold(art: Art) -> void:
	_saddle(art, 3.13, 3.61)
	var rust := Color("#744535")
	art.box(Vector3(0, 1.493, 0), Vector3(3.04, 0.144, 3.58), rust, 0.061)
	for side: float in [-1.0, 1.0]:
		var z := 1.695 * side
		art.box(Vector3(0, 1.709, z), Vector3(3.014, 0.382, 0.168), GRAPHITE, 0.054, Basis.IDENTITY, Art.STEEL)
		var x := 1.442 * side
		art.box(Vector3(x, 1.71, 0), Vector3(0.16, 0.419, 3.29), rust, 0.045)
		for j in 3:
			var at := Vector3(x, 1.447, (j - 1) * 1.29)
			art.box(at, Vector3(0.271, 0.912, 0.221), OCHRE, 0.054)
			art.rail(at + Vector3.DOWN * 0.366, Vector3(1.126 * side, 0.571, at.z), Vector2(0.199, 0.177), STEEL, Art.STEEL, 0.039)
			art.box(at + Vector3.UP * 0.423, Vector3(0.318, 0.171, 0.244), EDGE, 0.032, Basis.IDENTITY, Art.STEEL)
			var center := Vector3(side * 0.669, 1.55, (j - 1) * 1.038)
			art.box(center, Vector3(1.202, 0.237, 0.973), OXIDE, 0.078)
			art.rod(center, center + Vector3.UP * 0.408, 0.465, STEEL, Art.STEEL, 10, 0.377)
			art.rod(center + Vector3.UP * 0.4, center + Vector3.UP * 0.42, 0.303, Art.SEAL, Art.FRAME, 10)
			art.hoop(center + Vector3.UP * 0.412, Vector3.UP, 0.203, 0.049, GRAPHITE, Art.STEEL, 12)
		for i in 4:
			var grip := Vector3((i - 1.5) * 0.79, 1.66, z)
			art.box(grip, Vector3(0.211, 0.478, 0.216), OCHRE, 0.036)
			var end := grip + Vector3.BACK * side * 0.1
			art.rod(end, end + Vector3.BACK * side * 0.04, 0.052, EDGE, Art.STEEL, 6)

static func _tender(art: Art) -> void:
	_saddle(art, 2.881, 3.31)
	for side: float in [-1.0, 1.0]:
		var center := Vector3(side * 0.679, 1.987, 0.049)
		fairing(art, center, Vector3(1.227, 1.119, 3.088), ENAMEL)
		for j in 4:
			var strap := center + Vector3.BACK * (j - 1.5) * 0.698
			art.box(strap + Vector3.UP * 0.51, Vector3(0.941, 0.112, 0.108), STEEL, 0.029, Basis.IDENTITY, Art.STEEL)
			var bend := strap + Vector3(0.63 * side, 0.248, 0)
			art.rail(strap + Vector3(0.437 * side, 0.516, 0), bend, Vector2(0.101, 0.092), STEEL, Art.STEEL)
			art.rail(bend, bend - Vector3.UP * 0.79, Vector2(0.105, 0.098), STEEL, Art.STEEL, 0.017)
		var bus := center + Vector3.BACK * 1.526
		art.box(bus, Vector3(0.859, 0.604, 0.141), GRAPHITE, 0.056)
		for i in 4:
			art.box(bus + Vector3(0, (i - 1.5) * 0.115, 0.08), Vector3(0.584, 0.075, 0.042), COOL, 0.014, Basis.IDENTITY, Art.LIGHT)
		var side_bus := center + Vector3(side * 0.598, -0.013, 0)
		art.box(side_bus, Vector3(0.119, 0.351, 2.304), GRAPHITE, 0.041)
		for j in 3:
			art.box(side_bus + Vector3(0.064 * side, 0, (j - 1) * 0.691), Vector3(0.039, 0.073, 0.502), COOL, 0.01, Basis.IDENTITY, Art.LIGHT)
	# A pair of insulated conduits collects on the port-side bus.
	for z: float in [0.202, 0.464]:
		art.cable(PackedVector3Array([Vector3(-1.19, 1.865, z), Vector3(-1.537, 1.48, z),
			Vector3(-1.564, 0.221, z), Vector3(-1.499, -0.22, 0.357)]), 0.073, Color("#456672"), Art.FRAME)
	art.box(Vector3(-1.532, 0.761, 0.329), Vector3(0.186, 0.231, 0.49), EDGE, 0.038, Basis.IDENTITY, Art.STEEL)

static func _reeds(art: Art) -> void:
	# Vented sleeves sit against the pod's two pressure bands. The green
	# cut ends and the long wet ribs remain visible on the pickup approach.
	for z: float in [-0.63, 0.57]:
		art.box(Vector3(0, -0.65, z), Vector3(2.897, 0.192, 0.186), GRAPHITE, 0.048)
		for side: float in [-1.0, 1.0]:
			var p := Vector3(side * 1.107, 0.0, z)
			art.box(p - Vector3.UP * 0.508, Vector3(0.49, 0.308, 0.159), OCHRE, 0.04)
			art.rod(Vector3(side * 0.60, 0, z), p, 0.095, STEEL, Art.STEEL, 8)
			art.hoop(p, Vector3.BACK, 0.447, 0.062, OCHRE, Art.PAINT, 16)
			art.box(p + Vector3.RIGHT * side * 0.442, Vector3(0.091, 0.171, 0.202), EDGE, 0.016)
	for side: float in [-1.0, 1.0]:
		var offset := Vector3(side * 1.107, 0.0, 0.0)
		for i in 7:
			var radial := Vector3.UP.rotated(Vector3.BACK, TAU * i / 6)
			var p := offset + radial * (0.258 if i < 6 else 0.0)
			var pigment := Color("#417756").lerp(Color("#99b15e"), 0.43 + 0.37 * sin(i * 4.6))
			var base := p + Vector3.FORWARD * (1.086 + 0.086 * sin(i * 1.3))
			var top := p + Vector3.BACK * (1.163 + 0.099 * sin(i * 2.3))
			art.rod(base, top, 0.128, pigment, Art.PAINT, 10)
			art.rod(base + radial * 0.076, top + radial * 0.076, 0.079, Color("#246551"), Art.GLASS, 8)
			art.rod(base + radial * 0.117, top + radial * 0.117, 0.021, Color("#71b185"), Art.LIGHT, 6)
			art.rod(top - Vector3.BACK * 0.095, top + Vector3.BACK * 0.018, 0.132, GRAPHITE, Art.FRAME, 10)
			art.rod(top + Vector3.BACK * 0.014, top + Vector3.BACK * 0.027, 0.085, pigment.lightened(0.13), Art.LIGHT)
			art.hoop(base, Vector3.BACK, 0.114, 0.023, STEEL, Art.STEEL, 10, 5)
		for z: float in [-0.92, 0.0, 0.886]:
			art.hoop(offset + Vector3.BACK * z, Vector3.BACK, 0.411, 0.029, STEEL, Art.STEEL, 16, 5)

static func _cradle(art: Art) -> void:
	for side: float in [-1.0, 1.0]:
		var x := side * 1.112
		art.box(Vector3(x, -1.101, 0.059), Vector3(0.377, 0.33, 4.15), GRAPHITE, 0.073, Basis.IDENTITY, Art.STEEL)
		for z: float in [-1.48, 0.0, 1.544]:
			var shoe := Vector3(x, -1.116, z)
			var pad := Vector3(side * 1.716, -1.69, z)
			art.rail(Vector3(side * 0.937, -0.724, z), shoe, Vector2(0.232, 0.258), STEEL, Art.STEEL, 0.042)
			art.rail(shoe, pad, Vector2(0.252, 0.281), STEEL, Art.STEEL, 0.054)
			art.rail(shoe + Vector3(-0.42 * side, -0.055, 0), pad + Vector3.DOWN * 0.104,
				Vector2(0.14, 0.116), OCHRE, Art.PAINT, 0.021)
			art.rod(pad + Vector3.UP * 0.145, pad - Vector3.UP * 0.116, 0.259, GRAPHITE, Art.FRAME, 12, 0.351)
			art.rod(pad - Vector3.UP * 0.11, pad - Vector3.UP * 0.206, 0.358, EDGE, Art.STEEL, 14)
			art.rod(pad - Vector3.UP * 0.2, pad - Vector3.UP * 0.248, 0.279, Art.SEAL, Art.FRAME, 12)
		var rail := Vector3(side * 1.627, -1.49, 0.037)
		art.box(rail, Vector3(0.203, 0.172, 3.714), Color("#476870"), 0.039)
		art.rod(rail + Vector3.BACK * 1.838, rail + Vector3.BACK * 1.891, 0.086, AMBER, Art.LIGHT, 8)
	for z: float in [-1.48, 0.0, 1.544]:
		art.box(Vector3(0, -1.143, z), Vector3(2.14, 0.196, 0.246), GRAPHITE, 0.048, Basis.IDENTITY, Art.STEEL)
	for z: float in [-0.751, 0.761]:
		art.rail(Vector3(-1.1, -1.15, z - 0.726), Vector3(1.1, -1.15, z + 0.726),
			Vector2(0.139, 0.12), STEEL, Art.STEEL, 0.021)

static func _courier(art: Art) -> void:
	art.box(Vector3(0, -0.963, 0.143), Vector3(2.127, 0.284, 3.285), GRAPHITE, 0.073, Basis.IDENTITY, Art.STEEL)
	var center := Vector3(0, -1.326, 0.143)
	art.box(center, Vector3(2.676, 0.562, 3.722), Color("#9a835d"), 0.137)
	art.box(center - Vector3.UP * 0.231, Vector3(2.744, 0.182, 3.793), GRAPHITE, 0.073, Basis.IDENTITY, Art.STEEL)
	for side: float in [-1.0, 1.0]:
		var edge := center + Vector3.RIGHT * side * 1.319
		art.box(edge, Vector3(0.072, 0.073, 3.441), Art.SEAL, 0.02)
		for i in 3:
			var lock := edge + Vector3(0.02 * side, -0.02, (i - 1) * 1.26)
			art.box(lock, Vector3(0.069, 0.689, 0.191), OCHRE, 0.016)
			art.box(lock, Vector3(0.149, 0.181, 0.259), STEEL, 0.024, Basis.IDENTITY, Art.STEEL)
			art.box(lock + Vector3.UP * 0.317 + Vector3.LEFT * side * 0.366, Vector3(0.768, 0.103, 0.193), OCHRE, 0.023)
		var aft := center + Vector3(side * 0.835, 0, 1.849)
		art.box(aft, Vector3(0.218, 0.627, 0.121), OCHRE, 0.026)
		art.box(aft, Vector3(0.27, 0.178, 0.172), STEEL, 0.023, Basis.IDENTITY, Art.STEEL)
		for z: float in [-1.678, 1.68]:
			art.box(center + Vector3(side * 1.282, 0.015, z), Vector3(0.195, 0.496, 0.241), GRAPHITE, 0.046)
	for i in 3:
		art.box(center + Vector3(0, -0.307, (i - 1) * 1.26), Vector3(2.722, 0.085, 0.191), OCHRE, 0.019)

static func _relay(art: Art) -> void:
	# A fixed service platform out of the walker's swept footprint.
	art.box(Vector3(0, 0.026, 0), Vector3(4.819, 0.689, 4.27), GRAPHITE, 0.206)
	art.box(Vector3(0, 0.381, 0), Vector3(4.527, 0.174, 4.009), STEEL, 0.074, Basis.IDENTITY, Art.STEEL)
	for side: float in [-1.0, 1.0]:
		for z: float in [-1.569, 1.562]:
			var p := Vector3(side * 1.917, 0.059, z)
			art.rod(p - Vector3.UP, p + Vector3.UP * 0.489, 0.359, OCHRE, Art.PAINT, 10)
			art.rod(p + Vector3.UP * 0.476, p + Vector3.UP * 0.559, 0.259, Art.IRON, Art.STEEL, 8)
		var x := side * 1.892
		art.rod(Vector3(x, 1.328, -1.461), Vector3(x, 1.328, 1.356), 0.055, OCHRE)
		for z: float in [-1.461, -0.034, 1.356]:
			art.rod(Vector3(x, 0.429, z), Vector3(x, 1.374, z), 0.067, OCHRE)
	art.box(Vector3(-0.334, 1.544, 0.401), Vector3(2.207, 2.253, 1.754), Color("#827969"), 0.182)
	art.box(Vector3(-0.334, 2.682, 0.617), Vector3(2.593, 0.277, 2.67), GRAPHITE, 0.127)
	art.box(Vector3(-0.334, 1.878, 1.288), Vector3(1.406, 0.887, 0.137), Art.SEAL, 0.049)
	art.box(Vector3(-0.334, 1.884, 1.357), Vector3(1.208, 0.676, 0.062), Color("#215d5b"), 0.024, Basis.IDENTITY, Art.GLASS)
	for i in 4:
		var p := Vector3(-0.724 + i * 0.217, 1.904, 1.393)
		art.box(p, Vector3(0.116, 0.319 + 0.057 * i, 0.039), GREEN, 0.013, Basis.IDENTITY, Art.LIGHT)
	art.box(Vector3(-0.329, 1.22, 1.482), Vector3(1.516, 0.192, 0.488), STEEL, 0.054, Basis(Vector3.RIGHT, 0.207), Art.STEEL)
	for i in 7:
		art.box(Vector3(0.807, 1.373 + 0.118 * i, 0.436), Vector3(0.23, 0.064, 0.95), Art.IRON, 0.024)
	var foot := Vector3(0.77, 0, -0.858)
	art.rod(foot, foot + Vector3.UP * 1.17, 0.559, GRAPHITE, Art.STEEL, 12, 0.42)
	art.rod(foot + Vector3.UP, foot + Vector3.UP * 5.228, 0.318, STEEL, Art.STEEL, 12, 0.169)
	for i in 5:
		var p := foot + Vector3.UP * (1.121 + i * 0.91)
		art.rod(p, p + Vector3.UP * 0.14, 0.419 - 0.032 * i, OCHRE)
	var dish := foot + Vector3.UP * 4.739
	var axis := Vector3(-0.37, 0.42, 0.728).normalized()
	art.rod(dish, dish + axis * 0.48, 0.373, Art.IRON, Art.STEEL, 16, 1.217)
	art.rod(dish + axis * 0.46, dish + axis * 0.59, 1.201, ENAMEL, Art.PAINT, 24, 1.293)
	art.hoop(dish + axis * 0.58, axis, 1.226, 0.091, EDGE, Art.STEEL, 24)
	for i in 3:
		var radial := axis.cross(Vector3.RIGHT).normalized().rotated(axis, i * TAU / 3)
		art.rod(dish + axis * 0.592 + radial * 1.124, dish + axis * 1.481, 0.041, GRAPHITE)
	art.rod(dish + axis * 1.409, dish + axis * 1.597, 0.179, Art.IRON)
	art.rod(dish + axis * 1.594, dish + axis * 1.688, 0.119, GREEN, Art.LIGHT)

static func _foundry(art: Art) -> void:
	# The stern fork fits between the two nozzle bells. Its port and
	# starboard spars continue under the shoulders to the cargo keel.
	for side: float in [-1.0, 1.0]:
		var keel := Vector3(0.616 * side, -0.85, 1.16)
		var fork := Vector3(0.576 * side, -0.462, 4.24)
		art.rail(keel, fork, Vector2(0.296, 0.351), OXIDE, Art.STEEL, 0.067)
		art.rail(Vector3(side * 0.53, 0.69, 2.17), fork, Vector2(0.223, 0.286), GRAPHITE, Art.STEEL, 0.057)
		art.box(fork, Vector3(0.418, 0.659, 0.701), STEEL, 0.092, Basis.IDENTITY, Art.STEEL)
		art.rod(fork - Vector3.RIGHT * 0.27, fork + Vector3.RIGHT * 0.27, 0.182, OCHRE, Art.PAINT, 12)
		var p := Vector3(side * 1.245, 0.441, 0.091)
		fairing(art, p, Vector3(0.709, 1.207, 3.694), Color("#615049"))
		art.box(p + Vector3.RIGHT * side * 0.354, Vector3(0.105, 0.506, 2.931), GRAPHITE, 0.042)
		for j in 8:
			var slat := p + Vector3(side * 0.404, 0.037, (j - 3.5) * 0.329)
			art.box(slat, Vector3(0.092, 0.346, 0.128), OXIDE, 0.031, Basis(Vector3.RIGHT, 0.28), Art.STEEL)
		for z: float in [-1.024, 1.197]:
			var at := p + Vector3(0, 0.513, z)
			art.rail(at + Vector3.RIGHT * side * 0.273, at + Vector3(-0.509 * side, 0.218, 0),
				Vector2(0.162, 0.196), OCHRE, Art.PAINT, 0.041)
	art.rod(Vector3(-0.62, -0.462, 4.24), Vector3(0.62, -0.462, 4.24), 0.144, EDGE, Art.STEEL, 14)
	art.hoop(Vector3(0, -0.462, 4.24), Vector3.RIGHT, 0.182, 0.071, OCHRE, Art.STEEL, 16)
	art.hoop(Vector3(0, -0.479, 4.65), Vector3.UP, 0.267, 0.114, STEEL, Art.STEEL, 20)
	art.box(Vector3(0, -0.471, 4.406), Vector3(0.236, 0.321, 0.308), GRAPHITE, 0.065)

static func _ward(art: Art) -> void:
	_saddle(art, 2.917, 3.786)
	fairing(art, Vector3(0, 1.613, 0.021), Vector3(2.938, 0.584, 3.918), ENAMEL)
	for side: float in [-1.0, 1.0]:
		var p := Vector3(side * 1.552, 0.588, -0.091)
		fairing(art, p, Vector3(0.994, 1.705, 4.281), Color("#a7b6bf"))
		for j in 4:
			var at := p + Vector3(0.491 * side, -0.041, (j - 1.5) * 0.784)
			art.box(at, Vector3(0.124, 1.037, 0.718), ENAMEL, 0.059)
			art.box(at + Vector3(side * 0.052, 0.196, 0), Vector3(0.094, 0.182, 0.542), Art.SEAL, 0.041)
			art.box(at + Vector3(side * 0.102, 0.197, 0), Vector3(0.019, 0.099, 0.419), COOL, 0.007, Basis.IDENTITY, Art.LIGHT)
			art.box(at + Vector3(side * 0.061, -0.335, 0), Vector3(0.055, 0.073, 0.413), STEEL, 0.021)
		var aft := p + Vector3.BACK * 2.131
		art.box(aft, Vector3(0.624, 1.085, 0.142), ENAMEL, 0.061)
		art.box(aft + Vector3(0, 0.244, 0.084), Vector3(0.491, 0.127, 0.073), COOL, 0.026, Basis.IDENTITY, Art.LIGHT)
		var rail := p + Vector3(side * 0.419, 0.749, 0)
		art.rod(rail + Vector3.FORWARD * 1.58, rail + Vector3.BACK * 1.79, 0.072, STEEL, Art.STEEL, 8)
		for z: float in [-1.449, 0.215, 1.667]:
			art.box(rail + Vector3(-0.048 * side, -0.098, z), Vector3(0.237, 0.29, 0.137), GRAPHITE, 0.031, Basis.IDENTITY, Art.FRAME)
	for i in 4:
		var p := Vector3(0, 1.895, (i - 1.5) * 0.74)
		art.box(p, Vector3(1.739, 0.093, 0.578), Color("#8a9ba8"), 0.032)
		art.box(p + Vector3.UP * 0.043, Vector3(1.424, 0.043, 0.248), ENAMEL, 0.02)

static func _clinic(art: Art) -> void:
	for side: float in [-1.0, 1.0]:
		var x := 1.69 * side
		var p := Vector3(x, 0.596, -0.034)
		fairing(art, p, Vector3(1.247, 1.379, 3.497), Color("#47766d"))
		for j in 3:
			var bay := p + Vector3(side * 0.548, -0.037, (j - 1) * 1.036)
			art.oval(bay, Vector3(0.275, 0.488, 0.469), ENAMEL, Art.PAINT, Basis.IDENTITY, 15, 9)
			art.oval(bay + Vector3.RIGHT * side * 0.132, Vector3(0.198, 0.341, 0.303), Color("#205c54"), Art.GLASS, Basis.IDENTITY, 14, 8)
			art.box(bay + Vector3.RIGHT * side * 0.329, Vector3(0.042, 0.132, 0.251), GREEN.darkened(0.19), 0.018, Basis.IDENTITY, Art.LIGHT)
		for z: float in [-1.429, -0.519, 0.496, 1.384]:
			var shoulder := p + Vector3(0.377 * side, 0.594, z)
			art.rail(shoulder, Vector3(0.752 * side, 1.069, z), Vector2(0.109, 0.181), EDGE, Art.STEEL, 0.033)
		var aft := p + Vector3.BACK * 1.728
		art.box(aft, Vector3(0.78, 0.738, 0.145), GRAPHITE, 0.061)
		art.box(aft + Vector3.BACK * 0.081, Vector3(0.416, 0.094, 0.033), GREEN, 0.013, Basis.IDENTITY, Art.LIGHT)
	# A small upper isolation compartment joins both side bays.
	fairing(art, Vector3(0, 1.291, -0.18), Vector3(1.557, 0.514, 2.138), ENAMEL)
	art.box(Vector3(0, 1.567, -0.147), Vector3(0.756, 0.158, 0.836), GRAPHITE, 0.054)
	art.box(Vector3(0, 1.639, -0.147), Vector3(0.516, 0.081, 0.147), GREEN, 0.027, Basis.IDENTITY, Art.LIGHT)
	socket(art, CLINIC_PORT, Vector3(0.47, 0.023, 0.88).normalized(), 0.273)

static func _tow(art: Art) -> void:
	var hub := WINCH - Vector3.BACK * 0.477
	art.rod(Vector3(0, -0.32, 3.30), hub, 0.401, GRAPHITE, Art.STEEL, 12, 0.31)
	for side: float in [-1.0, 1.0]:
		var x := side * 0.483
		art.rail(Vector3(x, -0.795, 2.396), hub + Vector3.RIGHT * x, Vector2(0.252, 0.334), STEEL, Art.STEEL, 0.036)
		art.rail(Vector3(x, 0.109, 2.764), hub + Vector3.RIGHT * x, Vector2(0.263, 0.276), STEEL, Art.STEEL, 0.042)
		var axle := hub + Vector3.RIGHT * x
		art.rod(axle - Vector3.RIGHT * 0.093, axle + Vector3.RIGHT * 0.093, 0.47, OCHRE, Art.PAINT, 16)
		art.rod(axle, axle + Vector3.RIGHT * side * 0.149, 0.225, GRAPHITE, Art.STEEL, 10)
	art.rod(hub - Vector3.RIGHT * 0.45, hub + Vector3.RIGHT * 0.45, 0.329, Art.SEAL, Art.FRAME, 18)
	for i in 9:
		art.hoop(hub + Vector3.RIGHT * (i - 4) * 0.086, Vector3.RIGHT, 0.342, 0.039, STEEL, Art.STEEL, 18, 5)
	art.rod(hub + Vector3.BACK * 0.226, WINCH, 0.177, EDGE, Art.STEEL, 10, 0.118)
	_saddle(art, 2.118, 2.919)
	for side: float in [-1.0, 1.0]:
		var x := side * 0.646
		art.rod(Vector3(x, 1.68, -1.297), Vector3(x, 1.68, 1.255), 0.302, OCHRE, Art.PAINT, 14)
		for z: float in [-0.904, 0.883]:
			art.hoop(Vector3(x, 1.68, z), Vector3.BACK, 0.307, 0.057, GRAPHITE, Art.STEEL, 14)

static func _trailer(art: Art) -> void:
	_saddle(art, 4.907, 4.376)
	for side: float in [-1.0, 1.0]:
		# Cold caps over the idle nozzle lips keep the trailer visibly towed.
		var cap := Vector3(side * 1.427, -0.171, 3.69)
		art.rod(cap - Vector3.BACK * 0.091, cap + Vector3.BACK * 0.103, 0.46, GRAPHITE, Art.FRAME, 18, 0.388)
		art.hoop(cap + Vector3.BACK * 0.092, Vector3.BACK, 0.339, 0.049, STEEL, Art.STEEL, 18)
		var stem := HITCH + Vector3(side * 0.516, -0.022, 0.578)
		art.rod(stem + Vector3.BACK * 0.198, HITCH, 0.116, OCHRE, Art.STEEL, 10, 0.141)
		for j in 3:
			var p := Vector3(side * 1.961, 1.38, (j - 1.0) * 1.757)
			art.rail(p, Vector3(1.04 * side, 0.146, p.z),
				Vector2(0.228, 0.214), STEEL, Art.STEEL, 0.052)
			art.box(p + Vector3(0.312 * side, 0.204, 0), Vector3(0.206, 0.862, 0.241), OCHRE, 0.049)
		var outer := Vector3(2.281 * side, 1.982, 0.0)
		art.rod(outer - Vector3.BACK * 2.162, outer + Vector3.BACK * 2.162, 0.068, STEEL)
		art.rod(outer + Vector3.BACK * 2.152, outer + Vector3.BACK * 2.221, 0.063, AMBER, Art.LIGHT)
	art.rod(HITCH + Vector3.BACK * 0.663, HITCH, 0.271, GRAPHITE, Art.STEEL, 12, 0.131)
	for i in 3:
		var p := Vector3((i - 1) * 1.328, 1.918, -0.86 + 0.41 * i)
		fairing(art, p, Vector3(1.145, 0.974, 2.279), STEEL if i != 1 else OCHRE)
		for j in 6:
			art.box(p + Vector3(0, 0.474, (j - 2.5) * 0.214), Vector3(0.738, 0.091, 0.098), GRAPHITE, 0.026)
		art.rod(p + Vector3.BACK * 0.958, p + Vector3.BACK * 1.284, 0.324, Art.IRON, Art.STEEL, 12)
		art.hoop(p + Vector3.BACK * 1.279, Vector3.BACK, 0.237, 0.052, EDGE, Art.STEEL, 12)
	fairing(art, Vector3(-0.522, 1.669, 1.619), Vector3(2.174, 0.444, 0.872), GRAPHITE)

static func tow_line(start: Vector3, end: Vector3) -> Node3D:
	var art := Art.new()
	var axis := start.direction_to(end)
	var up := axis.cross(Vector3.RIGHT).normalized()
	var tangent := axis.cross(up)
	# The reinforced core carries three bright, counter-twisted strands.
	# The sockets overlap the first and last turns under load.
	art.rod(start, end, 0.069, GRAPHITE, Art.FRAME, 12)
	for i in 3:
		var points := PackedVector3Array()
		for j in 65:
			var t := j / 64.0
			var angle := TAU * (t * 9.0 + i / 3.0)
			var strand := up * sin(angle) + tangent * cos(angle)
			points.append(start.lerp(end, t) + strand * 0.063)
		art.cable(points, 0.023, STEEL if i != 1 else EDGE, Art.STEEL, 6)
	for from: Vector3 in [start, end]:
		var toward := axis if from == start else -axis
		art.rod(from - toward * 0.122, from + toward * 0.181, 0.163, STEEL, Art.STEEL, 12, 0.139)
		art.rod(from + toward * 0.171, from + toward * 0.487, 0.139, Art.SEAL, Art.FRAME, 12, 0.092)
		for t: float in [0.039, 0.162]:
			art.hoop(from + toward * t, axis, 0.148, 0.034, OCHRE, Art.PAINT, 12, 5)
	return art.build()

static func insulated_pier(pose: Transform3D) -> Node3D:
	# The elevated battery must keep its original sight line and collider.
	# Seat the service piers individually on the exposed canyon triangles.
	var art := Art.new()
	art.box(Vector3(0, -1.357, 0), Vector3(5.783, 0.604, 5.822), GRAPHITE, 0.178)
	art.box(Vector3(0, -1.619, 0), Vector3(5.306, 0.317, 5.426), STEEL, 0.137)
	for side: float in [-1.0, 1.0]:
		var feet := PackedVector3Array()
		for z: float in [-1.957, 1.957]:
			var end := Vector3(side * 1.979, -1.57, z)
			var hit := pose * end
			hit.y = GroundArt.surface_height(hit, GroundArt.surface_plane(hit, "ignis", true))
			var start := pose.affine_inverse() * hit
			feet.append(start)
			art.rod(start - Vector3.UP * 0.51, end, 0.635, GRAPHITE, Art.STEEL, 10, 0.473)
			art.box(start, Vector3(1.648, 0.956, 1.673), OXIDE, 0.186)
			for t: float in [0.12, 0.46, 0.817]:
				var anchor := start.lerp(end, t)
				art.rod(anchor, anchor + Vector3.UP * 0.313, 0.676, OCHRE, Art.PAINT, 10)
			var opposite := Vector3(-end.x, end.y, end.z)
			art.rail(start.lerp(end, 0.14), opposite, Vector2(0.242, 0.293), STEEL, Art.STEEL, 0.038)
		art.rail(feet[0] + Vector3.UP * 0.931, Vector3(side * 1.979, -1.57, 1.957),
			Vector2(0.321, 0.254), STEEL, Art.STEEL, 0.046)
	var result := art.build()
	result.transform = pose
	return result
