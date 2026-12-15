class_name StageCrew
extends IndustrialArt
## Adult passengers in metres. Foot soles sit at the origin and the subject
## faces local -Z. A pose is built once and reused across the crowd batches.

enum Pose { WAIT, GUIDE, WORK, GREET, LOOK_UP }

const CLOTH := [Color("#a1643c"), Color("#516d80"), Color("#aba499"), Color("#586a56"),
	Color("#84433d"), Color("#444954"), Color("#425c69"), Color("#635769")]
const SKIN := [Color("#ac7454"), Color("#d4a883"), Color("#754731"), Color("#c99675"),
	Color("#905d40"), Color("#e3b895"), Color("#694839"), Color("#ab7051")]
const HAIR := [Color("#3c2a22"), Color("#241d1c"), Color("#2e201e"), Color("#685039"),
	Color("#343034"), Color("#9a9289"), Color("#1e191a"), Color("#332523")]
const BOOT := Color("#27282c")

static var wardrobe: Dictionary[int, ArrayMesh] = {}

static func figure(look: int, pose: Pose) -> ArrayMesh:
	look = posmod(look, CLOTH.size())
	var key := look + CLOTH.size() * int(pose)
	if not wardrobe.has(key):
		var cut := StageCrew.new()
		cut._dress(look, pose)
		wardrobe[key] = cut.mesh()
	return wardrobe[key]

static func actor(parent: Node3D, cloth: Material, look: int, pose: Pose, at: Vector3,
		yaw: float, height := 1.0, shade := true) -> MeshInstance3D:
	var person := MeshInstance3D.new()
	person.mesh = figure(look, pose)
	person.material_override = cloth
	person.position = at
	person.rotation.y = yaw
	person.scale = Vector3.ONE * height
	parent.add_child(person)
	if shade:
		var spot := StageArt.shadow(parent, at, Vector2(0.46, 0.38) * height, 0.72)
		spot.rotation.y = yaw
	return person

# Sweep elliptical sections down each garment. Adjacent rings share vertices
# through the knee and elbow. Varying the section radius gives knees, cuffs,
# fitted waists and the curve of the jaw their own silhouettes.
func _cut(path: PackedVector3Array, widths: PackedVector2Array, color: Color, sides := 10,
		axis := Vector3.RIGHT, section_up := Vector3.ZERO) -> void:
	assert(path.size() == widths.size())
	var base := vertices.size()
	var dye := color.srgb_to_linear()
	var right := axis
	for i in path.size():
		var direction := section_up if section_up != Vector3.ZERO else path[maxi(i - 1, 0)].direction_to(path[mini(i + 1, path.size() - 1)])
		if right.cross(direction).length_squared() < 0.001:
			right = Vector3.BACK
		right = right.slide(direction).normalized()
		var back := right.cross(direction)
		for j in sides:
			var angle := TAU * j / sides
			var side := cos(angle) * right
			var rear := sin(angle) * back
			var edge := side * widths[i].x + rear * widths[i].y
			var n := (side / widths[i].x + rear / widths[i].y).normalized()
			_point(path[i] + edge, n, dye, PAINT)
			if i > 0:
				var a := base + (i - 1) * sides + j
				var b := base + (i - 1) * sides + (j + 1) % sides
				_quad(a, b, b + sides, a + sides)
	# Cap cloth at the hem and neckline. Smooth the normals over tapered
	# cross-sections, including the inward turn at a sleeve opening.
	var end := base + (path.size() - 1) * sides
	for j in range(1, sides - 1):
		indices.append_array([base, base + j + 1, base + j, end, end + j, end + j + 1])
	for i in path.size():
		var start := base + i * sides
		for j in sides:
			var across := vertices[start + (j + 1) % sides] - vertices[start + posmod(j - 1, sides)]
			var along := vertices[mini(start + sides, end) + j] - vertices[maxi(start - sides, base) + j]
			var n := along.cross(across)
			if n.length_squared() > 0.0000000001:
				normals[start + j] = n.normalized()

func _profile(frame: Transform3D, pattern: Array[Vector4], tint: Color, sides := 12) -> void:
	var path := PackedVector3Array()
	var radii := PackedVector2Array()
	for section in pattern:
		path.append(frame * Vector3(0, section.x, section.w))
		radii.append(Vector2(section.y, section.z))
	_cut(path, radii, tint, sides, frame.basis.x, frame.basis.y)

func _dress(look: int, pose: Pose) -> void:
	var coat: Color = CLOTH[look]
	var skin: Color = SKIN[look]
	var pants := Color("#303842").lerp(coat, 0.16 + 0.05 * (look % 4))
	var hip := Vector3(0, 0.921, 0)
	var lean := -0.296 if pose == Pose.WORK else 0.012 * (look % 6 - 3)
	var tilt := Basis(Vector3.RIGHT, lean) * Basis(Vector3.UP, 0.035 * (look % 5 - 2))
	var body := Transform3D(tilt, hip)
	var build := 0.89 + (look % 4) * 0.049
	var length := -0.156 if look in [1, 4, 7] else -0.072
	for side: float in [-1, 1]:
		var foot := Vector3(side * (0.121 + 0.015 * (look % 3)), 0, side * (0.037 * (look % 6 - 2)))
		var thigh := hip + Vector3(0.080 * side, 0.013, 0)
		var knee := thigh.lerp(foot, 0.484) + Vector3(0, 0, -0.039 if pose == Pose.WORK else -0.021)
		var ankle := foot + Vector3.UP * 0.074
		_cut([ankle, ankle.lerp(knee, 0.11), ankle.lerp(knee, 0.19), ankle.lerp(knee, 0.43), ankle.lerp(knee, 0.61),
				knee - Vector3.UP * 0.068, knee, knee + Vector3.UP * 0.043, knee.lerp(thigh, 0.51), knee.lerp(thigh, 0.842), thigh],
				[Vector2(0.067, 0.076), Vector2(0.067, 0.077), Vector2(0.062, 0.072),
				Vector2(0.064, 0.069), Vector2(0.073, 0.082), Vector2(0.066, 0.069), Vector2(0.073, 0.076),
				Vector2(0.069, 0.079), Vector2(0.084, 0.092), Vector2(0.083, 0.09), Vector2(0.069, 0.072)], pants)
		var boot := Transform3D(Basis(Vector3.UP, -side * 0.118), foot)
		_profile(boot, [Vector4(0, 0.053, 0.133, -0.055), Vector4(0.028, 0.055, 0.137, -0.055),
				Vector4(0.064, 0.051, 0.127, -0.055), Vector4(0.097, 0.049, 0.079, -0.009),
				Vector4(0.12, 0.041, 0.051, 0)], BOOT)
	_profile(body, [Vector4(length, 0.224, 0.164, -0.009), Vector4(length + 0.018, 0.222, 0.161, -0.009),
			Vector4(-0.011, 0.203, 0.146, -0.002),
			Vector4(0.064, 0.176, 0.118, 0.008), Vector4(0.08, 0.173, 0.119, 0.012),
			Vector4(0.136, 0.153 * build, 0.111, 0), Vector4(0.261, 0.179 * build, 0.122, -0.004),
			Vector4(0.351, 0.191 * build, 0.133, -0.006), Vector4(0.435, 0.207 * build, 0.119, 0.006),
			Vector4(0.496, 0.222 * build, 0.107, 0.012), Vector4(0.515, 0.172 * build, 0.091, 0.011),
			Vector4(0.557, 0.077, 0.068, 0)], coat, 16)
	var binding := coat.darkened(0.31)
	_profile(body, [Vector4(0.502, 0.117, 0.108, 0), Vector4(0.541, 0.106, 0.099, 0),
			Vector4(0.58, 0.099, 0.092, -0.003)], binding)
	rod(body * Vector3(0, 0.539, 0), body * Vector3(0, 0.656, -0.018), 0.061, skin, PAINT, 10, 0.053)
	cable([body * Vector3(0, length, -0.174), body * Vector3(0, -0.01, -0.149),
		body * Vector3(0, 0.07, -0.111), body * Vector3(0, 0.13, -0.113),
		body * Vector3(0, 0.35, -0.14), body * Vector3(0, 0.515, -0.091)], 0.0052, binding, FRAME, 5)
	_profile(body, [Vector4(length, 0.2245, 0.165, -0.009),
			Vector4(length + 0.013, 0.2235, 0.164, -0.009)], binding, 16)
	# Yoke piping, storm flap and two breast pockets follow the garment's taper.
	var yoke := PackedVector3Array()
	for i in 9:
		var a := PI * i / 8
		yoke.append(body * Vector3(0.197 * build * cos(a), 0.4 + 0.027 * absf(cos(a)), 0.126 * sin(a) + 0.003))
	cable(yoke, 0.004, binding, FRAME, 5)
	for side: float in [-1, 1]:
		var seam := body * Vector3(side * 0.087 * build, 0.371, -0.113)
		var bias := tilt * Basis(Vector3.UP, -side * 0.365)
		box(seam, Vector3(0.098, 0.022, 0.012), coat.lightened(0.087), 0.003, bias)
		box(seam - tilt.y * 0.015, Vector3(0.091, 0.005, 0.012), binding, 0.001, bias)
		if pose in [Pose.WORK, Pose.GUIDE] and side > 0:
			box(seam + tilt.y * 0.044, Vector3(0.068, 0.028, 0.013), Color("#d9ccb0"), 0.003, bias)
	# A turn and a small shift of weight keep each group focused on the action.
	var pitch := -0.33 if pose == Pose.WORK else 0.23 if pose in [Pose.LOOK_UP, Pose.GREET] else -0.042
	var head := body * Transform3D(Basis(Vector3.UP, 0.113 * (look % 5 - 2))
			* Basis(Vector3.RIGHT, pitch), Vector3(0, 0.596, -0.022))
	_profile(head, [Vector4(0.001, 0.033, 0.04, -0.045), Vector4(0.024, 0.054, 0.063, -0.027),
			Vector4(0.052, 0.067, 0.079, -0.012), Vector4(0.101, 0.074, 0.093, -0.002),
			Vector4(0.133, 0.076, 0.094, 0.003), Vector4(0.183, 0.071, 0.089, 0.011),
			Vector4(0.219, 0.048, 0.061, 0.014), Vector4(0.234, 0.019, 0.02, 0.015)], skin, 16)
	var face := head * Transform3D(Basis.IDENTITY, Vector3(0, 0, -0.089))
	_profile(face, [Vector4(0.06, 0.012, 0.006, 0), Vector4(0.078, 0.017, 0.019, -0.002),
			Vector4(0.116, 0.007, 0.009, 0)], skin, 8)
	_profile(head, [Vector4(0.048, 0.055, 0.04, 0.041), Vector4(0.07, 0.071, 0.055, 0.045),
			Vector4(0.122, 0.081, 0.077, 0.028),
			Vector4(0.171, 0.079, 0.101, 0.005), Vector4(0.205, 0.072, 0.091, 0.014),
			Vector4(0.235, 0.046, 0.064, 0.014), Vector4(0.246, 0.018, 0.026, 0.014)], HAIR[look], 14)
	var lip := skin.lerp(Color("#64352f"), 0.51)
	rod(head * Vector3(-0.018, 0.041, -0.089), head * Vector3(0.018, 0.041, -0.089),
			0.0034, lip, PAINT, 6)
	if look in [1, 4, 7]:
		oval(head * Vector3(0, 0.162, 0.11), Vector3(0.059, 0.067, 0.053), HAIR[look], PAINT, head.basis)
	for side: float in [-1, 1]:
		oval(head * Vector3(0.074 * side, 0.087, 0.001), Vector3(0.013, 0.032, 0.019),
				skin.darkened(0.12), PAINT, head.basis, 8, 5)
		rod(head * Vector3(0.019 * side, 0.122, -0.088), head * Vector3(0.049 * side, 0.117, -0.07),
				0.0055, HAIR[look], PAINT, 5, 0.004)
		oval(head * Vector3(side * 0.032, 0.105, -0.086), Vector3(0.013, 0.0038, 0.0046),
				skin.darkened(0.53), PAINT, head.basis * Basis(Vector3.UP, -side * 0.42), 8, 4)
		_arm(body, build, side, pose, coat, skin, look)

func _arm(body: Transform3D, build: float, side: float, pose: Pose, coat: Color, skin: Color, look: int) -> void:
	var shoulder := body * Vector3(0.171 * build * side, 0.445, 0.008)
	var elbow := shoulder + Vector3(0.063 * side, -0.298, 0.039)
	var wrist := elbow + Vector3(-0.016 * side, -0.254, -0.095)
	var raised := side > 0 and pose in [Pose.GUIDE, Pose.GREET]
	if raised:
		elbow = shoulder + Vector3(0.202, 0.163, -0.138)
		wrist = elbow + Vector3(-0.034, 0.247, -0.106)
	elif pose == Pose.WORK:
		elbow = shoulder + Vector3(side * 0.077, -0.273, -0.106)
		wrist = elbow + Vector3(-0.108 * side, -0.062, -0.244)
	elif side < 0 and look % 3 == 1:
		elbow = shoulder + Vector3(-0.114, -0.264, -0.065)
		wrist = elbow + Vector3(0.174, -0.058, -0.167)
	var reach := elbow.direction_to(wrist)
	var sleeve := coat.darkened(0.044)
	var cap := Vector3.UP * 0.061 if not raised else -shoulder.direction_to(elbow) * 0.052
	_cut([shoulder + cap, shoulder, shoulder.lerp(elbow, 0.5), shoulder.lerp(elbow, 0.87),
			elbow, elbow.lerp(wrist, 0.18), elbow.lerp(wrist, 0.45), elbow.lerp(wrist, 0.94), wrist],
			[Vector2(0.034, 0.044), Vector2(0.074, 0.086), Vector2(0.068, 0.08), Vector2(0.057, 0.064),
			Vector2(0.063, 0.068), Vector2(0.059, 0.067), Vector2(0.058, 0.061),
			Vector2(0.046, 0.048), Vector2(0.047, 0.047)], sleeve)
	rod(wrist - reach * 0.038, wrist, 0.051, sleeve.darkened(0.24), PAINT, 10, 0.045)
	var across := Vector3.RIGHT.slide(reach).normalized()
	var radial := across.cross(reach).normalized()
	var palm := wrist + reach * 0.052
	oval(palm, Vector3(0.042, 0.066, 0.027), skin, PAINT, Basis(across, reach, radial), 8, 5)
	for i in 4:
		var knuckle := palm + across * (i - 1.5) * 0.018 + 0.031 * reach
		var tip := knuckle + reach * (0.077 - 0.011 * absf(i - 1.0)) + radial * (-0.046 if pose == Pose.GUIDE else -0.017)
		rod(knuckle, tip, 0.011, skin, PAINT, 6, 0.0078)
	rod(palm - across * side * 0.026, palm - across * side * 0.043 + reach * 0.051 - radial * 0.024,
			0.017, skin, PAINT, 6, 0.011)
	if raised and pose == Pose.GUIDE:
		var grip := palm + reach * 0.041 - radial * 0.028
		rod(grip - reach * 0.075, grip + reach * 0.088, 0.029, SEAL, FRAME)
		rod(grip + reach * 0.077, grip + reach * 0.291, 0.024, Color("#f7c27c") if look % 2 else Color("#afdacc"), LIGHT)
		rod(grip + reach * 0.29, grip + reach * 0.31, 0.024, IRON, FRAME)
