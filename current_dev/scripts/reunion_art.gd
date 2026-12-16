extends IndustrialArt
## Reception deck and outside wall of Astra's observation gallery.

const Fittings := preload("res://scripts/hangar_fittings.gd")
const GLAZING := preload("res://shaders/gallery_glass.gdshader")
const CREAM := Color("#c8c3b5")
const BAY := Color("#697b88")
const RUNWAY := Color("#ccdfe8")
const BRIDGE_Y := 11.8
const BRIDGE_Z := -17.5

static func hall(parent: Node3D, material: Material) -> void:
	var steel := IndustrialArt.new()
	var sides := [-1, 1]
	for side: float in sides:
		var x := 22.275 * side
		var inward := Vector3.LEFT * side
		# Side galleries carry the crane rails and roof glazing.
		steel.box(Vector3(x + side * 1.45, 8, -7), Vector3(0.75, 16, 48), IRON)
		steel.box(Vector3(x, BRIDGE_Y - 0.53, -7), Vector3(2.45, 0.76, 48), BAY, 0.082)
		steel.box(Vector3(x, BRIDGE_Y - 0.11, -7), Vector3(0.64, 0.08, 48), ALLOY, 0, Basis.IDENTITY, STEEL)
		for bay in 8:
			var z := -28.0 + bay * 6.0
			var base := Vector3(x, 0, z)
			steel.box(base + Vector3.UP * 5.5, Vector3(1.3, 11, 1.0), BAY, 0.1)
			steel.box(base + Vector3.UP * 0.52, Vector3(1.77, 1.04, 1.33), IRON, 0.08)
			steel.rail(base + Vector3.UP * 8.1, base + Vector3(0, 11.05, 2.54), Vector2(0.45, 0.43), ALLOY)
			steel.box(base + Vector3(0, 4.74, 3.0), Vector3(1.2, 0.33, 5.3), IRON)
			for j in 3:
				var panel_at := base + Vector3(-side * 0.29, 6.0, 1.38 + j * 1.62)
				steel.box(panel_at, Vector3(0.30, 2.19, 1.6), ALLOY, 0.05)
				steel.box(panel_at + inward * 0.161, Vector3(0.06, 1.99, 1.39), Color("#405e75"), 0.024, Basis.IDENTITY, GLASS)
				steel.box(panel_at + inward * 0.191 + Vector3.UP * 0.74, Vector3(0.064, 0.067, 1.07), RUNWAY, 0, Basis.IDENTITY, LIGHT)
			for y: float in [2.8, 8.25]:
				steel.box(base + Vector3.UP * y + inward * 0.71, Vector3(0.19, 0.72, 0.33), SEAL, 0.026)
				steel.box(base + Vector3.UP * y + inward * 0.81, Vector3(0.05, 0.50, 0.15), CREAM, 0, Basis.IDENTITY, LIGHT)
			steel.box(base + Vector3(0, 0.008, 0) + inward * 6, Vector3(0.14, 0.016, 5.3), CREAM)
		# Return wings and diagonal knees leave an unobstructed 26 m aperture.
		var at := Vector3(x, 0, -30)
		steel.box(at + inward * 4 + Vector3.UP * 8, Vector3(10.8, 16, 1.2), IRON, 0.12)
		for i in 5:
			steel.box(at + inward * (i * 1.72 + 1) + Vector3(0, 6.0, 0.6), Vector3(1.66, 11.5, 0.31), BAY, 0.055)
		for dz: float in [0.74, 1.18]:
			steel.rail(at + inward * 8.7 + Vector3(0, 7.3, dz), at + inward * 14.4 + Vector3(0, 14.1, dz), Vector2(0.53, 0.89), IRON)
		steel.box(at + inward * 9.4 + Vector3(0, 5.98, 0.71), Vector3(0.19, 11.8, 0.27), SAFETY)
		for i in 7:
			steel.box(at + inward * 8.98 + Vector3(0, 0.98 + i * 1.42, 0.89), Vector3(0.15, 0.68, 0.10), CREAM, 0.025, Basis.IDENTITY, LIGHT)
		for i in 11:
			var spot := Vector3(-3.0 + side * 9.8, 0.009, -29.0 + 3.2 * i)
			steel.box(spot, Vector3(0.31, 0.016, 1.63), SEAL)
			steel.box(spot + Vector3.UP * 0.009, Vector3(0.089, 0.021, 1.49), RUNWAY, 0, Basis.IDENTITY, LIGHT)
		for i in 4:
			var mark := Vector3(-3.0 + side * 6.9, 0.009, -11.0 + i * 4.8)
			steel.box(mark, Vector3(0.16, 0.018, 2.7), SAFETY)
	# Seat the departure windows in the return wings. The ribbed pressure
	# roof admits direct light while its deep side channels shade the galleries.
	var glazing := IndustrialArt.new()
	for x: float in [-12.75, -8.5, -4.25, 0, 4.25, 8.5, 12.75]:
		steel.box(Vector3(x, 6.94, -29.94), Vector3(0.21, 13.9, 0.51), IRON, 0.035)
	for y: float in [0.26, 4.59, 9.19, 13.72]:
		steel.box(Vector3(0, y, -30), Vector3(26, 0.54 if y < 1 else 0.13, 0.49), BAY)
	glazing.panel(Vector3(-13, 0, -30), Vector3(13, 0, -30), Vector3(13, 14, -30), Vector3(-13, 14, -30), BAY)
	for x: float in [-19.54, 19.54]:
		steel.box(Vector3(x, 16, -7), Vector3(8.35, 0.68, 48), IRON, 0.044)
		steel.box(Vector3(x, 15.68, -7), Vector3(0.18, 0.14, 46), CREAM, 0, Basis.IDENTITY, LIGHT)
	for x: float in [-15.6, -10.4, -5.2, 0, 5.2, 10.4, 15.6]:
		steel.box(Vector3(x, 16.0, -7), Vector3(0.26, 0.57, 48), BAY, 0.03)
	for i in 9:
		steel.box(Vector3(0, 16.04, -30.0 + i * 5.8), Vector3(32, 0.41, 0.22), IRON)
	glazing.panel(Vector3(-16, 16, -30), Vector3(16, 16, -30), Vector3(16, 16, 17), Vector3(-16, 16, 17), BAY)
	var windows := ShaderMaterial.new()
	windows.shader = GLAZING
	windows.set_shader_parameter("rib_spacing", 4.25)
	parent.add_child(glazing.instance(windows))
	steel.box(Vector3(0, 14.83, -30.0), Vector3(33, 2.34, 1.38), BAY, 0.23)
	steel.box(Vector3(0, 13.8, -29.42), Vector3(29, 0.41, 0.67), IRON)
	steel.box(Vector3(-3.0, 0.01, 5.62), Vector3(31, 0.018, 0.13), SAFETY)
	for i in range(-9, 10):
		steel.box(Vector3(-3 + i * 1.51, 0.009, 5.94), Vector3(0.21, 0.018, 0.41), SAFETY, 0, Basis(Vector3.UP, -0.42))
	var walls := steel.instance(material)
	walls.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	parent.add_child(walls)

	var span := StageArt.fitting(parent, "beam", Fittings.span)
	span.position = Vector3(0, BRIDGE_Y, BRIDGE_Z)
	span.scale.x = 0.55
	span.material_override = material
	span.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON

static func stairs(parent: Node3D, material: Material) -> void:
	# A mobile boarding stair parked at the opening in the crowd barrier.
	# All four rollers are tangent to the deck.
	var kit := IndustrialArt.new()
	for i in 9:
		var at := Vector3(0, 0.156 + 0.196 * i, -0.27 * i)
		kit.box(at, Vector3(1.03, 0.072, 0.27), IRON, 0.016)
		kit.box(at + Vector3(0, 0.037, 0.105), Vector3(1.03, 0.018, 0.046), SAFETY)
	for side: float in [-1, 1]:
		var p := Vector3(side * 0.49, 0.11, 0)
		var q := p + Vector3(0, 1.57, -2.16)
		kit.rail(p, q, Vector2(0.11, 0.17), ALLOY, FRAME, 0.023)
		kit.rail(q, Vector3(q.x, 0.13, q.z), Vector2(0.092, 0.11), IRON)
		kit.rail(p + Vector3.FORWARD * 0.15, p + Vector3.FORWARD * 2.16, Vector2(0.086, 0.105), IRON)
		kit.rod(p + Vector3.UP, q + Vector3.UP, 0.034, SAFETY, PAINT)
		for t: float in [0, 0.5, 1]:
			var foot := p.lerp(q, t)
			kit.rod(foot, foot + Vector3.UP, 0.025, ALLOY)
		for z: float in [-0.25, -2.08]:
			var wheel := p + Vector3.BACK * z
			kit.rod(wheel - Vector3.RIGHT * 0.08, wheel + Vector3.RIGHT * 0.08, 0.11, SEAL)
			kit.rod(wheel - Vector3.RIGHT * 0.092, wheel + Vector3.RIGHT * 0.092, 0.062, ALLOY)
	for x: float in [1.05, 2.92, 4.79, 6.66]:
		kit.rod(Vector3(x, 0, 0), Vector3(x, 0.09, 0), 0.17, IRON)
		kit.rod(Vector3(x, 0.08, 0), Vector3(x, 1.06, 0), 0.056, ALLOY)
	for y: float in [0.49, 1.06]:
		kit.rod(Vector3(1.05, y, 0), Vector3(6.66, y, 0), 0.047, SAFETY if y > 1 else IRON)
	var step := kit.instance(material)
	step.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	step.position = Vector3(4.6, 0, 7.6)
	parent.add_child(step)
	StageArt.shadow(parent, step.position + Vector3.FORWARD, Vector2(0.99, 1.84))

static func pane(x: float, chord: int) -> Vector3:
	var a := PI * chord / 24.0
	return Vector3(x, 18.5 * sin(a), -2.0 - 22.0 * cos(a))

static func pressure_wall(parent: Node3D) -> void:
	var kit := IndustrialArt.new()
	for bay in range(-4, 4):
		var x := bay * 6.8
		for j in 12:
			kit.panel(pane(x, j), pane(x + 6.8, j), pane(x + 6.8, j + 1), pane(x, j + 1), ALLOY)
	var glass := ShaderMaterial.new()
	glass.shader = GLAZING
	var panes := kit.instance(glass)
	panes.name = "PressureGlazing"
	parent.add_child(panes)
