extends IndustrialArt
## Finish values occupy the unused ranges in IndustrialArt's vertex format.
const WOOD := 0.04
const CLOTH := 0.52
const CHINA := 0.60
const GLAZE := 0.65
const FOAM := 0.73
const BRASS := Color("#d7a360")
const COPPER := Color("#bb6634")
const TEAL := Color("#186564")
const MINT := Color("#53e6d4")
const CREAM := Color("#eee4cf")
const DARK := Color("#17242b")
const SINK := Color("#7c969a")

static func finish() -> ShaderMaterial:
	var paint := ShaderMaterial.new()
	paint.shader = preload("res://shaders/galley_surface.gdshader")
	paint.set_shader_parameter("steel", preload("res://assets/textures/supply_crate_steel_albedo.png"))
	paint.set_shader_parameter("timber", preload("res://assets/textures/supply_crate_wood_albedo.png"))
	return paint

func mount(parent: Node3D, paint: Material, title: String, shadows := true) -> MeshInstance3D:
	var part := instance(paint)
	part.name = title
	if shadows:
		part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	parent.add_child(part)
	return part

# Cross sections follow the outline from the foot to the outer lip and
# back along the inside of a turned ceramic or metal vessel.
func turn(center: Vector3, profile: PackedVector2Array, tint: Color, coating := STEEL, sides := 64) -> void:
	var pigment := tint.srgb_to_linear()
	var start := vertices.size()
	for j in profile.size():
		var p := profile[j]
		var tangent := profile[mini(j + 1, profile.size() - 1)] - profile[maxi(0, j - 1)]
		for i in sides:
			var radial := Vector3(cos(i * TAU / sides), 0, -sin(i * TAU / sides))
			var normal := (radial * tangent.y - Vector3.UP * tangent.x).normalized()
			_point(center + radial * p.x + Vector3.UP * p.y, normal, pigment, coating)
			if j > 0:
				var a := start + j * sides + i
				var b := start + j * sides + (i + 1) % sides
				_quad(a - sides, a, b, b - sides)

func elbow(at: Vector3, radius: float, gauge: float, color: Color, start: float, end: float, axis := Vector3.BACK) -> void:
	var right := Vector3.UP.cross(axis)
	for i in 18:
		var angle := lerpf(start, end, i / 17.0)
		var radial := axis * cos(angle) + Vector3.UP * sin(angle)
		var center := at + radial * radius
		var base := vertices.size()
		for j in 16:
			var a := j * TAU / 16.0
			var normal := radial * cos(a) + right * sin(a)
			_point(center + normal * gauge, normal, color.srgb_to_linear(), STEEL)
			if i > 0:
				var k := (j + 1) % 16
				if end < start:
					_quad(base + j - 16, base + k - 16, base + k, base + j)
				else:
					_quad(base + j - 16, base + j, base + k, base + k - 16)

# Tapered sections for sleeves, palm pads and finger joints. Width and
# thickness may change independently along the length of a glove.
func sleeve(profile: PackedVector3Array, tint: Color, coating := CLOTH, sides := 18) -> void:
	var pigment := tint.srgb_to_linear()
	for j in profile.size():
		var frame := profile[j]
		var tangent := profile[mini(j + 1, profile.size() - 1)] - profile[maxi(0, j - 1)]
		var base := vertices.size()
		for i in sides:
			var a := TAU * i / sides
			var p := Vector3(frame.x * cos(a), frame.y * sin(a), frame.z)
			var u := Vector3(-frame.x * sin(a), frame.y * cos(a), 0)
			var v := Vector3(tangent.x * cos(a), tangent.y * sin(a), tangent.z)
			_point(p, u.cross(v).normalized(), pigment, coating)
			if j > 0:
				var k := (i + 1) % sides
				_quad(base + i - sides, base + i, base + k, base + k - sides)

func plate() -> void:
	turn(Vector3.ZERO, PackedVector2Array([
		Vector2(0,0.004), Vector2(0.071,0.004), Vector2(0.073,0), Vector2(0.079,0),
		Vector2(0.081,0.004), Vector2(0.119,0.005), Vector2(0.133,0.008), Vector2(0.149,0.016),
		Vector2(0.158,0.019), Vector2(0.161,0.022), Vector2(0.160,0.025), Vector2(0.157,0.026),
		Vector2(0.150,0.0245), Vector2(0.145,0.0225), Vector2(0.131,0.015),
		Vector2(0.119,0.0112), Vector2(0.113,0.011)]), CREAM, CHINA, 96)
	hoop(Vector3.UP * 0.025, Vector3.UP, 0.155, 0.00155, TEAL, CHINA, 96)
	hoop(Vector3.UP * 0.0214, Vector3.UP, 0.143, 0.00072, TEAL, CHINA, 96)
	hoop(Vector3.UP * 0.0236, Vector3.UP, 0.148, 0.00062, BRASS, CHINA, 96)
	rod(Vector3.UP * 0.005, Vector3.UP * 0.0111, 0.116, CREAM, GLAZE, 96)

func bowl() -> void:
	# x/z half extents, height and corner fillet. The turned-over lip is
	# part of the same continuous mesh as the bowl and drain.
	var loops := [
		Vector4(0.279, 0.210, 0.998, 0.061), Vector4(0.277, 0.208, 1.007, 0.061),
		Vector4(0.267, 0.198, 1.009, 0.061), Vector4(0.259, 0.190, 1.008, 0.060),
		Vector4(0.252, 0.183, 1.001, 0.056), Vector4(0.248, 0.179, 0.983, 0.054),
		Vector4(0.236, 0.167, 0.874, 0.052), Vector4(0.233, 0.164, 0.858, 0.050),
		Vector4(0.221, 0.152, 0.847, 0.048), Vector4(0.205, 0.136, 0.842, 0.045),
		Vector4(0.194, 0.124, 0.838, 0.039),
	]
	var previous := PackedVector3Array()
	for ring: Vector4 in loops:
		var row := PackedVector3Array()
		for i in 36:
			var angle := (int(i / 9) + float(i % 9) / 8.0) * PI * 0.5
			var radial := Vector3(cos(angle), 0, sin(angle))
			var corner := Vector3(ring.x - ring.w, 0, ring.y - ring.w)
			corner.x *= 1.0 if i < 9 or i >= 27 else -1.0
			corner.z *= 1.0 if i < 18 else -1.0
			row.append(corner + radial * ring.w + Vector3.UP * ring.z)
		if not previous.is_empty():
			for i in row.size():
				var k := (i + 1) % row.size()
				panel(previous[i], row[i], row[k], previous[k], SINK if ring.z > 0.86 else IRON, STEEL)
		previous = row
	box(Vector3(0,0.835,0),Vector3(0.421,0.010,0.281),IRON,0.002,Basis.IDENTITY,STEEL)
	rod(Vector3(0,0.836,0), Vector3(0,0.842,0), 0.044, ALLOY, STEEL, 48)
	hoop(Vector3.UP * 0.842, Vector3.UP, 0.039, 0.003, COPPER, STEEL, 44)
	for ring: float in [0.013, 0.026]:
		for i in 12:
			var p := Vector3(cos(i * TAU / 12), 0, sin(i * TAU / 12)) * ring
			rod(p + Vector3.UP * 0.842, p + Vector3.UP * 0.843, 0.0036, SEAL)
