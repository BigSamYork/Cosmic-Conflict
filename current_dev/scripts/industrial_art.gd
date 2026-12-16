class_name IndustrialArt
extends RefCounted
## Opaque, indexed fittings for the procedural vehicles and stage sets.
## All dimensions are local. Colors are authored in sRGB, then stored like
## glTF vertex colors. UV.x selects the same finish as the fleet models.

const PAINT := 0.14
const FRAME := 0.18
const STEEL := 0.29
const GLASS := 0.44
const LIGHT := 0.88
const SIGNAL := 0.96
const SEAL := Color("#192128")
const IRON := Color("#46525b")
const ALLOY := Color("#99a4aa")
const SAFETY := Color("#ba792b")
const WHITE := Color("#c7c9c8")

var vertices := PackedVector3Array()
var normals := PackedVector3Array()
var indices := PackedInt32Array()
var colors := PackedColorArray()
var finishes := PackedVector2Array()

func _point(p: Vector3, n: Vector3, pigment: Color, finish: float) -> void:
	vertices.append(p)
	normals.append(n)
	colors.append(pigment)
	finishes.append(Vector2(finish, 0.5))

func _quad(a: int, b: int, c: int, d: int) -> void:
	indices.append_array([a, b, c, a, c, d])

func triangle(a: Vector3, b: Vector3, c: Vector3, tint: Color, normal: Vector3, finish := FRAME) -> void:
	var base := vertices.size()
	var pigment := tint.srgb_to_linear()
	_point(a, normal, pigment, finish)
	_point(b, normal, pigment, finish)
	_point(c, normal, pigment, finish)
	if (b - a).cross(c - a).dot(normal) > 0:
		indices.append_array([base, base + 2, base + 1])
	else:
		indices.append_array([base, base + 1, base + 2])

func panel(a: Vector3, b: Vector3, c: Vector3, d: Vector3, tint: Color, finish := PAINT, normal := Vector3.ZERO) -> void:
	var base := vertices.size()
	var cross := (b - a).cross(c - a)
	if normal == Vector3.ZERO:
		normal = cross.normalized()
	var pigment := tint.srgb_to_linear()
	_point(a, normal, pigment, finish)
	_point(b, normal, pigment, finish)
	_point(c, normal, pigment, finish)
	_point(d, normal, pigment, finish)
	if cross.dot(normal) > 0.0:
		_quad(base, base + 3, base + 2, base + 1)
	else:
		_quad(base, base + 1, base + 2, base + 3)

func box(center: Vector3, size: Vector3, tint: Color, bevel := 0.0, orientation := Basis.IDENTITY, finish := PAINT) -> void:
	var half := size.abs() * 0.5
	var r := clampf(bevel, 0.0, 0.92 * half[half.min_axis_index()])
	var inset := half - Vector3.ONE * r
	for i in 3:
		var u: Vector3 = orientation[(i + 1) % 3]
		var v: Vector3 = orientation[(i + 2) % 3]
		var du := u * inset[(i + 1) % 3]
		var dv := v * inset[(i + 2) % 3]
		for sign_i: float in [-1.0, 1.0]:
			var n := orientation[i] * sign_i
			var p := center + n * half[i]
			panel(p - du - dv, p + du - dv, p + du + dv, p - du + dv, tint, finish, n)
			if r > 0.0:
				for side: float in [-1.0, 1.0]:
					var edge := center + n * inset[i] + du * side
					var a := edge + n * r
					var b := edge + u * r * side
					panel(a - dv, b - dv, b + dv, a + dv, tint, finish, (n + u * side).normalized())
	if r > 0.0:
		var pigment := tint.srgb_to_linear()
		for i in 8:
			var signs := Vector3(1 if i & 1 else -1, 1 if i & 2 else -1, 1 if i & 4 else -1)
			var corner := center + orientation * (inset * signs)
			var normal := orientation * signs.normalized()
			var base := vertices.size()
			for axis in 3:
				_point(corner + orientation[axis] * signs[axis] * r, normal, pigment, finish)
			if signs.x * signs.y * signs.z > 0:
				indices.append_array([base, base + 2, base + 1])
			else:
				indices.append_array([base, base + 1, base + 2])

static func _frame(axis: Vector3) -> Basis:
	return Basis.looking_at(-axis, Vector3.UP if absf(axis.y) < 0.98 else Vector3.BACK)

func rail(a: Vector3, b: Vector3, size: Vector2, tint: Color, finish := FRAME, bevel := 0.0) -> void:
	var length := a.distance_to(b)
	if length > 0.0001:
		box((a + b) * 0.5, Vector3(size.x, size.y, length), tint, bevel, _frame((b - a) / length), finish)

func rod(a: Vector3, b: Vector3, radius: float, tint: Color, finish := STEEL, sides := 10, end_radius := -1.0) -> void:
	var length := a.distance_to(b)
	if length < 0.0001:
		return
	var axis := (b - a) / length
	var basis := _frame(axis)
	var pigment := tint.srgb_to_linear()
	var r2 := radius if end_radius < 0.0 else end_radius
	var base := vertices.size()
	for i in sides:
		var angle := i * TAU / sides
		var normal := basis.x * cos(angle) + basis.y * sin(angle)
		var slope := (normal + axis * ((radius - r2) / length)).normalized()
		_point(a + normal * radius, slope, pigment, finish)
		_point(b + normal * r2, slope, pigment, finish)
		_point(a + normal * radius, -axis, pigment, finish)
		_point(b + normal * r2, axis, pigment, finish)
		var j := base + i * 4
		var k := base + (i + 1) % sides * 4
		_quad(j, j + 1, k + 1, k)
		if i > 0 and i < sides - 1:
			indices.append_array([base + 2, j + 2, k + 2, base + 3, k + 3, j + 3])

func hoop(center: Vector3, axis: Vector3, radius: float, tube: float, tint: Color, finish := STEEL, sides := 24, rings := 7) -> void:
	var basis := _frame(axis.normalized())
	var pigment := tint.srgb_to_linear()
	var base := vertices.size()
	for i in sides:
		var theta := i * TAU / sides
		var radial := basis.x * cos(theta) + basis.y * sin(theta)
		for j in rings:
			var angle := j * TAU / rings
			var n := radial * cos(angle) + basis.z * sin(angle)
			_point(center + radial * radius + n * tube, n, pigment, finish)
			var a := base + i * rings
			var b := base + (i + 1) % sides * rings
			var k := (j + 1) % rings
			_quad(a + j, a + k, b + k, b + j)

func oval(center: Vector3, radii: Vector3, tint: Color, finish := PAINT, orientation := Basis.IDENTITY, sides := 12, rings := 7) -> void:
	var pigment := tint.srgb_to_linear()
	var base := vertices.size()
	_point(center + orientation.y * radii.y, orientation.y, pigment, finish)
	_point(center - orientation.y * radii.y, -orientation.y, pigment, finish)
	for row in range(1, rings):
		var phi := row * PI / rings
		for j in sides:
			var a := j * TAU / sides
			var n := Vector3(sin(phi) * cos(a), cos(phi), sin(phi) * sin(a))
			_point(center + orientation * (n * radii), orientation * (n / radii).normalized(), pigment, finish)
			var x := base + 2 + (row - 1) * sides
			var k := (j + 1) % sides
			if row == 1:
				indices.append_array([base, x + j, x + k])
			else:
				_quad(x + j - sides, x + j, x + k, x + k - sides)
			if row == rings - 1:
				indices.append_array([base + 1, x + k, x + j])

func cable(points: PackedVector3Array, radius: float, tint := SEAL, finish := FRAME, sides := 6) -> void:
	for i in range(1, points.size()):
		var extra := points[i - 1].direction_to(points[i]) * radius * 0.32
		rod(points[i - 1] - extra, points[i] + extra, radius, tint, finish, sides)

func mesh() -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = indices
	arrays[Mesh.ARRAY_TEX_UV] = finishes
	arrays[Mesh.ARRAY_COLOR] = colors
	var result := ArrayMesh.new()
	result.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	result.set_meta("fragment_vertices", vertices)
	result.set_meta("fragment_indices", indices)
	result.set_meta("fragment_colors", colors)
	return result

func instance(material: Material = null) -> MeshInstance3D:
	var surface := MeshInstance3D.new()
	surface.mesh = mesh()
	surface.material_override = material if material != null else FleetArt.scenery
	surface.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return surface

func build(material: Material = null) -> Node3D:
	var group := Node3D.new()
	if not vertices.is_empty():
		group.add_child(instance(material))
	return group
