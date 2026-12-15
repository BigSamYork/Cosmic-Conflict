class_name BurrowSerpentArt
extends RefCounted
## Local +Z is the face. The rupture in the floor stays at the buried base.

const SKIN_SHADER := preload("res://shaders/burrow_serpent.gdshader")
const SCALES := preload("res://assets/ground/burrow_serpent_scales.png")
const HIDE := Color("#596352")
const RIDGE := Color("#858467")
const SEAM := Color("#333d33")
const THROAT := Color("#31191e")
const GUM := Color("#8d514a")
const IVORY := Color("#d8cbb0")
const EYE_OFFSET := Vector3(3.25, 1.24, 2.72)
const RECOMMENDED_CENTERS := 15
const STATION_LENGTH := 2.5
static var meshes: Dictionary[String, ArrayMesh] = {}

## One watertight sweep from the shaft to the nape. The shader transports
## all of its cross sections with the fifteen gameplay centres in one draw.
static func build() -> Node3D:
	_bake()
	var model := Node3D.new()
	var material := ShaderMaterial.new()
	material.shader = SKIN_SHADER
	material.set_shader_parameter("scales", SCALES)
	_attach(model, "Body", "Body", material)
	var head := _attach(model, "Head", "Head", material)
	_attach(head, "UpperJaw", "UpperJaw", material)
	_attach(head, "LowerJaw", "LowerJaw", material)
	for eye_name in ["EyeLeft", "EyeRight"]:
		var eye := Node3D.new()
		eye.name = eye_name
		model.add_child(eye)
		_attach(eye, "Socket", "Socket", material).scale.x = -1.0 if eye_name == "EyeLeft" else 1.0
		_attach(eye, "Globe", "Eye", material)
		_attach(eye, "Injured", "InjuredEye", material).hide()
	return model

## Eye anchors and the collision chain remain at their authored positions.
static func pose(model: Node3D, centers: PackedVector3Array, facing: Vector3, jaw_open: float, eye_alive: Array, charge: float) -> void:
	if centers.size() < 2:
		model.hide()
		return
	model.show()
	var body := model.get_node("Body") as MeshInstance3D
	var head := model.get_node("Head") as MeshInstance3D
	var forward := facing.normalized() if facing.length_squared() > 0.00001 else Vector3.BACK
	var up := Vector3.FORWARD if absf(forward.y) > 0.985 else Vector3.UP
	var basis := Basis.looking_at(forward, up, true)
	head.transform = Transform3D(basis, centers[-1])
	var gape := smoothstep(0.23, 1.0, clampf(jaw_open, 0.0, 1.0))
	head.get_node("UpperJaw").rotation.x = -0.084 * gape
	head.get_node("LowerJaw").rotation.x = 0.028 + 0.535 * gape
	for side in 2:
		var sign_x := -1.0 if side == 0 else 1.0
		var eye := model.get_node("EyeLeft" if side == 0 else "EyeRight") as Node3D
		eye.transform = head.transform * Transform3D(Basis(Vector3.UP, sign_x * 0.28), EYE_OFFSET * Vector3(sign_x, 1, 1))
		var alive: bool = eye_alive[side] if side < eye_alive.size() else true
		eye.get_node("Globe").visible = alive
		eye.get_node("Injured").visible = not alive
	var material := body.material_override as ShaderMaterial
	material.set_shader_parameter("charge", clampf(charge, 0.0, 1.0))
	material.set_shader_parameter("gape", gape)
	_bend(body, material, centers, basis)

static func _bend(body: MeshInstance3D, material: ShaderMaterial, centers: PackedVector3Array, head: Basis) -> void:
	var spine := centers
	if centers.size() != RECOMMENDED_CENTERS:
		spine = PackedVector3Array()
		for i in RECOMMENDED_CENTERS:
			var d := float(centers.size() - 1) * i / (RECOMMENDED_CENTERS - 1)
			var start := mini(floori(d), centers.size() - 2)
			spine.append(centers[start].lerp(centers[start + 1], d - start))
	var widths := PackedVector3Array()
	var heights := PackedVector3Array()
	widths.resize(spine.size())
	heights.resize(spine.size())
	var right := head.x
	var bounds := AABB(spine[-1], Vector3.ZERO)
	# Parallel transport from the eyes toward the tail. The back can
	# pass through vertical without the dorsal plates rolling over.
	for i in range(spine.size() - 1, -1, -1):
		var tangent := spine[maxi(0, i - 1)].direction_to(spine[mini(i + 1, spine.size() - 1)])
		if i == spine.size() - 1 or tangent.is_zero_approx():
			tangent = head.z
		elif i == spine.size() - 2:
			tangent = tangent.lerp(head.z, 0.23).normalized()
		var up := tangent.cross(right)
		if up.length_squared() < 0.0001:
			up = Vector3.FORWARD if absf(tangent.y) > 0.98 else Vector3.UP
		right = up.cross(tangent).normalized()
		widths[i] = right
		heights[i] = tangent.cross(right).normalized()
		bounds = bounds.expand(spine[i])
	body.custom_aabb = bounds.grow(4.75)
	material.set_shader_parameter("spine", spine)
	material.set_shader_parameter("across", widths)
	material.set_shader_parameter("upward", heights)

static func burrow() -> Node3D:
	_bake()
	var root := Node3D.new()
	var material := ShaderMaterial.new()
	material.shader = SKIN_SHADER
	material.set_shader_parameter("scales", SCALES)
	_attach(root, "TornPeat", "Burrow", material)
	return root

static func _attach(parent: Node3D, label: String, mesh_key: String, material: Material) -> MeshInstance3D:
	var part := MeshInstance3D.new()
	part.name = label
	part.mesh = meshes[mesh_key]
	part.material_override = material
	part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(part)
	return part

static func _bake() -> void:
	if not meshes.is_empty():
		return
	for label in ["Body", "Head", "UpperJaw", "LowerJaw", "Socket", "Eye", "InjuredEye", "Burrow"]:
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		match label:
			"Body": _body(st)
			"Head": _head(st)
			"UpperJaw": _jaw(st, 1.0)
			"LowerJaw": _jaw(st, -1.0)
			"Socket": _socket(st)
			"Eye": _eye(st, true)
			"InjuredEye": _eye(st, false)
			"Burrow": _burrow(st)
		st.index()
		meshes[label] = st.commit()

static func _body(st: SurfaceTool) -> void:
	var rings: Array[PackedVector3Array] = []
	var shades := PackedColorArray()
	var bands := 22
	var span := STATION_LENGTH * (RECOMMENDED_CENTERS - 1)
	# The ridged shield curls over a shorter strip of flexible hide.
	# The lip recedes along the sides and disappears across the belly.
	var profile := [Vector2(0.00, 0.992), Vector2(0.16, 1.000), Vector2(0.48, 1.012),
		Vector2(0.76, 1.037), Vector2(0.88, 1.052), Vector2(0.92, 1.040),
		Vector2(0.86, 1.007), Vector2(0.90, 0.988)]
	for band in range(bands + 1):
		var olive := HIDE.lerp(Color("#767558"), 0.41 + 0.38 * sin(1.65 * band))
		var pigment := PackedColorArray([olive.darkened(0.13), olive, olive, olive.lightened(0.044),
			olive.lerp(RIDGE, 0.53), olive.lerp(RIDGE, 0.22), SEAM, SEAM])
		for j in (1 if band == bands else profile.size()):
			var section: Vector2 = profile[j]
			var t := (band + section.x) / bands
			var u := t + 0.036 * sin(t * 11.4) * sin(t * PI)
			var radius := 2.42 + 1.07 * sin(PI * u) + 0.31 * u - 0.68 * smoothstep(0.74, 1.0, u)
			var ring := PackedVector3Array()
			for k in 64:
				var a := TAU * k / 64.0
				var back := smoothstep(-0.90, 0.16, sin(a))
				var shield := pow(0.5 + 0.5 * cos(14.0 * a - 0.59 * sin(8.0 * u + a * 3.0)), 0.55)
				var spine := pow(maxf(0.0, sin(a)), 23.0)
				var peak := smoothstep(0.05, 0.82, section.x) * (1.0 if j < 6 else 0.03)
				var lip := back * peak * (0.059 * shield + spine * (0.081 + 0.057 * sin(20.0 * t)))
				var contour := 0.021 * sin(5.0 * a - u * 7.3) + 0.010 * sin(9.0 * a + u * 23.0)
				var r := radius * (lerpf(1.0, section.y, 0.12 + 0.74 * back * shield) + lip + contour)
				var shift := 0.58 * sin(a) - 0.37 * shield - 0.40 * sin(3.0 * a + u * 7.5)
				var z := u * span - shift * (0.66 + 0.34 * back) * sin(PI * t)
				# The soft underside has no overlapping lip.
				var seam := 0.0
				if j == 4:
					seam = -0.079
				elif j == 5:
					seam = -0.097
				elif j == 6:
					seam = 0.023
				elif j == 7:
					seam = 0.069
				z += seam * (1.0 - back * shield) * (span / bands)
				ring.append(Vector3(r * cos(a), 0.89 * r * sin(a), z))
			shades.append(pigment[j])
			rings.append(ring)
	_loft(st, rings, shades, 0.42, 1.0, 1.0)
	for endpoint in [0, -1]:
		var ring := rings[endpoint]
		var normal := Vector3.FORWARD if endpoint == 0 else Vector3.BACK
		var centre := Vector3(0, 0, 0 if endpoint == 0 else span)
		for i in ring.size():
			for point: Vector3 in [ring[i], centre, ring[(i + 1) % ring.size()]]:
				st.set_normal(normal)
				st.set_uv(Vector2(0.32, 0.0))
				st.set_uv2(Vector2(0.0, 1.0))
				st.set_color(SEAM)
				st.add_vertex(point)

static func _head(st: SurfaceTool) -> void:
	var rings: Array[PackedVector3Array] = []
	# A broad temporal mass encloses the nape, narrowing into the palate
	# behind the orbits. The outer and inner mucosa share the last loop.
	var sections := [Vector3(1.59, 1.36, -3.3), Vector3(2.48, 2.01, -2.58),
		Vector3(3.39, 2.38, -1.62), Vector3(3.87, 2.52, -0.52),
		Vector3(4.03, 2.47, 0.41), Vector3(3.96, 2.20, 1.19),
		Vector3(3.56, 1.87, 1.77), Vector3(3.09, 1.68, 2.16),
		Vector3(2.64, 1.52, 2.34)]
	for s: Vector3 in sections:
		var ring := PackedVector3Array()
		for i in 56:
			var a := TAU * i / 56.0
			var crest := maxf(sin(a), 0.0)
			var lobe := 1.0 + 0.075 * crest * sin(a * 5.0) + 0.025 * sin(7.0 * a)
			ring.append(Vector3(s.x * cos(a), s.y * lobe * sin(a), s.z + 0.17 * cos(2.0 * a)))
		rings.append(ring)
	_loft(st, rings, [SEAM, HIDE, Color("#5c624a"), RIDGE, Color("#666447"), HIDE,
		Color("#4f543e"), Color("#433a2e"), Color("#392626")], 0.47, 1.0)
	var palate := rings[-1]
	rings = [palate]
	var blood := PackedColorArray([Color("#392626")])
	for i in 16:
		var t := (i + 1) / 16.0
		var ring := PackedVector3Array()
		var fold := sin(t * 8.0 * PI + 0.65)
		var radius := maxf(0.001, 1.0 - t + 0.043 * fold * sin(PI * t))
		for j in 56:
			var a := TAU * j / 56.0
			var r := radius * (1.0 + 0.032 * sin(9.0 * a + 3.6 * t) + 0.018 * cos(13.0 * a))
			ring.append(Vector3(2.64 * cos(a) * r, 1.48 * sin(a) * r - 0.21 * t,
					2.31 - 2.12 * t + 0.09 * r * cos(a * 2.0)))
		rings.append(ring)
		blood.append(GUM.lerp(Color("#140c0e"), smoothstep(0.0, 0.82, t)).darkened(0.33 - 0.10 * fold))
	_loft(st, rings, blood, 0.69)
	for sx: float in [-1.0, 1.0]:
		# Swept cheek muscle and paired brow crests, buried at both ends.
		_oval(st, Vector3(sx * 3.11, 1.04, 1.71), Vector3(1.26, 1.18, 1.27), HIDE, 0.43, 1.0)
		_tube(st, [Vector3(sx * 0.91, 1.74, 2.11), Vector3(sx * 1.57, 1.90, 2.22),
			Vector3(sx * 2.14, 1.98, 2.34), Vector3(sx * 2.59, 2.00, 2.22),
			Vector3(sx * 3.01, 1.95, 1.97), Vector3(sx * 3.33, 1.68, 1.44),
			Vector3(sx * 3.46, 1.47, 0.82), Vector3(sx * 3.19, 1.32, 0.1),
			Vector3(sx * 2.67, 1.06, -1.24)], [0.25, 0.38, 0.47, 0.51, 0.55, 0.55, 0.58, 0.47, 0.20],
			[SEAM, HIDE, HIDE, RIDGE, RIDGE, HIDE, HIDE, HIDE, SEAM], 16, 0.47, 1.0)
		_tube(st, [Vector3(sx * 2.93, 0.16, 2.47), Vector3(sx * 3.51, 0.14, 1.94),
			Vector3(sx * 3.79, -0.12, 1.03), Vector3(sx * 3.64, -0.36, -0.20),
			Vector3(sx * 3.15, -0.41, -1.49)], [0.30, 0.57, 0.49, 0.39, 0.11],
			[SEAM, HIDE, RIDGE, HIDE, SEAM], 15, 0.38, 1.0)
		_cheek(st, sx)
	_mouth_floor(st, palate)

# Hinge to snout. Width, dorsal depth and forward position in metres.
const PROFILE := [
	Vector3(3.21, 1.90, 0.08), Vector3(3.64, 2.11, 0.56), Vector3(3.68, 2.19, 1.12),
	Vector3(3.54, 2.34, 1.72), Vector3(3.10, 2.26, 2.23), Vector3(2.78, 2.05, 2.73),
	Vector3(2.57, 1.83, 3.21), Vector3(2.42, 1.68, 3.72), Vector3(2.31, 1.58, 4.23),
	Vector3(2.18, 1.53, 4.78), Vector3(2.02, 1.51, 5.23), Vector3(1.88, 1.46, 5.64),
	Vector3(1.63, 1.28, 5.98), Vector3(1.29, 1.05, 6.23), Vector3(0.90, 0.73, 6.38),
	Vector3(0.46, 0.41, 6.47), Vector3(0.01, 0.01, 6.51),
]

static func _station(z: float, side: float) -> Vector3:
	var k := 0
	while k < PROFILE.size() - 2 and PROFILE[k + 1].z < z:
		k += 1
	var p: Vector3 = PROFILE[k].lerp(PROFILE[k + 1], inverse_lerp(PROFILE[k].z, PROFILE[k + 1].z, z))
	if side < 0.0:
		p.x *= lerpf(0.94, 0.746, smoothstep(1.3, 5.5, z))
		p.y *= 0.81
		p.z *= 0.912
	return p

static func _lip(p: Vector3, side: float) -> float:
	return -0.06 + side * 0.047 - 0.088 * sin(p.z * 1.73) + 0.15 * smoothstep(5.56, 6.45, p.z)

static func _cheek(st: SurfaceTool, side: float) -> void:
	# The commissure opens with both lips. Interpolating each edge in the
	# same hinge frame avoids a hole at the corners during the strike.
	var rings: Array[PackedVector3Array] = []
	for i in 12:
		var z := 0.71 + i * 0.25
		var upper := _station(z, 1.0)
		var lower := _station(z, -1.0)
		var ring := PackedVector3Array()
		var a := Vector3(upper.x * side * 0.926, _lip(upper, 1.0) + 0.37, upper.z)
		var b := Vector3(lower.x * side * 0.93, _lip(lower, -1.0) - 0.31, lower.z)
		for j in 9:
			var t := j / 8.0
			var p := a.lerp(b, t)
			p.x -= side * sin(PI * t) * (0.16 + 0.071 * cos(i * 2.6))
			p.z -= 0.22 * sin(PI * t)
			ring.append(p)
		rings.append(ring)
	var shades := PackedColorArray()
	for i in 12:
		shades.append(THROAT.lerp(GUM, smoothstep(0.0, 11.0, i)))
	_loft(st, rings, shades, 0.72, 0.0, 2.0, false)

static func _mouth_floor(st: SurfaceTool, palate: PackedVector3Array) -> void:
	var rings: Array[PackedVector3Array] = []
	var shades := PackedColorArray()
	# Start on the lower half of the gullet itself. Guide the free edge
	# below the tongue, keeping both sides sealed even at maximum gape.
	for i in 29:
		var u := -cos(PI * i / 28.0)
		var p := _station(4.02 - 0.82 * absf(u), -1.0)
		var tip := _jaw_surface(p, -1.0, u * 0.93, true) - Vector3.UP * 0.025
		var bridge := palate[(i + 28) % 56]
		var ring := PackedVector3Array()
		for k in 9:
			var t := k / 8.0
			var point := bridge.lerp(tip, t)
			point.y += (0.14 + 0.032 * cos(8.2 * u + 4.9 * t)) * sin(t * PI)
			point.z += 0.21 * sin(t * PI)
			ring.append(point)
		rings.append(ring)
		shades.append(THROAT.lerp(Color("#8b5047"), 0.44 + 0.17 * cos(u * 3.1)))
	_loft(st, rings, shades, 0.69, 0.0, 3.0, false)

static func _nostril(st: SurfaceTool, sx: float) -> void:
	# Wrap the skin and the dark inner valve over the actual muzzle arc.
	var rings: Array[PackedVector3Array] = []
	for layer: Vector2 in [Vector2(1.0, -0.091), Vector2(0.81, 0.047), Vector2(0.62, 0.118),
			Vector2(0.48, 0.132), Vector2(0.38, 0.089), Vector2(0.21, 0.052), Vector2(0.001, 0.046)]:
		var loop := PackedVector3Array()
		for j in 21:
			var a := TAU * j / 21.0
			var q := _station(5.46 + 0.57 * sin(a) * layer.x, 1.0)
			var u := sx * (0.56 + (0.22 * cos(a) + 0.11 * sin(a)) * layer.x)
			var v := _jaw_surface(q, 1.0, u, false)
			v.y += layer.y * (0.91 - 0.30 * sin(a))
			loop.append(v)
		rings.append(loop)
	_loft(st, rings, [HIDE, Color("#7c7358"), Color("#777154"), Color("#544a36"), Color("#282020"),
			Color("#141213"), Color("#131212")], 0.51, 0.61)

static func _jaw_surface(p: Vector3, side: float, u: float, inner: bool) -> Vector3:
	var arc := sqrt(maxf(0.0, 1.0 - u * u))
	var y := p.y * pow(arc, 0.78)
	if inner:
		# Stretch folds laterally across the wet palate, stopping at the
		# soft sockets. The thinner front closes the underside of the nose.
		var folds := 0.086 * cos(10.7 * p.z + 3.47 * u * u)
		var dentition := smoothstep(0.67, 0.91, absf(u))
		var front := 1.0 - smoothstep(4.21, 6.32, p.z)
		y *= (0.17 + 0.41 * front + folds) * (1.0 - 0.61 * dentition)
	else:
		y *= 1.0 - 0.045 * sin(u * u * 15.0 + p.z * 1.2)
	return Vector3(p.x * u, _lip(p, side) + side * y, p.z)

static func _jaw(st: SurfaceTool, side: float) -> void:
	var upper := side > 0
	for inner: bool in [false, true]:
		var rings: Array[PackedVector3Array] = []
		var shades := PackedColorArray()
		for i in PROFILE.size():
			var p := _station(PROFILE[i].z, side)
			var ring := PackedVector3Array()
			for j in 37:
				var u := sin(PI * (j / 36.0 - 0.5))
				ring.append(_jaw_surface(p, side, u, inner))
			rings.append(ring)
			var top := HIDE.lerp(Color("#85795d"), 0.12 + 0.64 * smoothstep(2.1, 6.2, p.z))
			var chin := Color("#766955").lerp(Color("#a69573"), 0.24 + 0.12 * cos(4.1 * p.z))
			var flesh := THROAT.lerp(Color("#945454"), smoothstep(1.2, 5.7, p.z))
			shades.append(flesh if inner else (top if upper else chin))
		_loft(st, rings, shades, 0.78 if inner else 0.49, 0.0 if inner else 1.0, 0.0, false)
	for sx: float in [-1.0, 1.0]:
		if upper:
			_nostril(st, sx)
		var gums := PackedVector3Array()
		var widths := []
		var tint := []
		for i in range(3, PROFILE.size()):
			var p := _station(PROFILE[i].z, side)
			var gum := _jaw_surface(p, side, sx * 0.86, true)
			gums.append(gum + Vector3.UP * side * 0.038)
			widths.append(minf(0.153 - 0.072 * smoothstep(5.27, 6.34, p.z), p.x * 0.17))
			tint.append(THROAT.lerp(GUM, smoothstep(1.2, 4.0, p.z) * 0.67))
		_tube(st, gums, widths, tint, 11, 0.77)
		# Two recurved front fangs sit outside the narrower lower jaw.
		# Alternating small teeth lean back toward the gullet.
		var roots := [2.39, 2.77, 3.24, 3.59, 3.99, 4.43, 4.78, 5.25, 5.77, 6.05, 6.25, 6.39, 6.465]
		for i in roots.size():
			var z: float = roots[i] + (0.015 * sx if i < 10 else 0.0)
			var p := _station(z, side)
			var fang := upper and i == 7
			var root := _jaw_surface(p, side, sx * (0.895 if fang else 0.85), true)
			var axis := Vector3.UP * side
			var age := 0.5 + 0.5 * sin(i * 4.55 + side * 1.51 + sx)
			var length := 1.59 if fang else (0.36 + 0.19 * age) * (1.0 if upper else 0.76)
			length *= 0.94 + 0.12 * cos(i * 1.72 + sx)
			var radius := 0.194 if fang else 0.078 + age * 0.034
			var hook := Vector3(-sx * (0.058 if fang else 0.028), 0.0, -length * 0.23)
			var enamel := Color("#bfaa88").lerp(IVORY, age)
			_tube(st, [root + axis * 0.13, root - axis * 0.032, root - axis * length * 0.24,
				root - axis * length * 0.62 + hook * 0.22, root - axis * length * 0.85 + hook * 0.60,
				root - axis * length + hook], [radius, radius * 1.1, radius, radius * 0.60, radius * 0.29, 0.009],
				[GUM, Color("#ae795a"), Color("#bd9d7c"), enamel, IVORY, IVORY], 11, 0.56)
	if not upper:
		_tongue(st)

static func _tongue(st: SurfaceTool) -> void:
	var rings: Array[PackedVector3Array] = []
	var shades := PackedColorArray()
	for i in 22:
		var t := i / 21.0
		var p := _station(1.4 + 4.51 * t, -1.0)
		var base := _jaw_surface(p, -1.0, 0.0, true)
		var ring := PackedVector3Array()
		var width := 0.96 * (0.57 + 0.48 * sin(PI * t)) * (1.0 - 0.98 * smoothstep(0.81, 1.0, t))
		for j in 24:
			var a := TAU * j / 24.0
			var groove := exp(-31.0 * cos(a) * cos(a)) * maxf(0.0, sin(a))
			var depth := 0.30 * (sin(a) - 0.27 * groove)
			ring.append(base + Vector3(width * cos(a), width * (0.07 + depth), 0))
		rings.append(ring)
		shades.append(THROAT.lerp(Color("#944f52"), 0.81 * sin(t * 2.5)))
	_loft(st, rings, shades, 0.89)

static func _socket(st: SurfaceTool) -> void:
	var rings: Array[PackedVector3Array] = []
	# A thickened temporal shield recedes into a narrow, shaded lid.
	for s: Vector3 in [Vector3(1.26, 1.10, -1.18), Vector3(1.23, 1.07, -0.49),
			Vector3(1.17, 0.93, -0.07), Vector3(1.07, 0.74, 0.23), Vector3(0.96, 0.58, 0.38),
			Vector3(0.84, 0.46, 0.49), Vector3(0.76, 0.369, 0.51), Vector3(0.71, 0.33, 0.34)]:
		var ring := PackedVector3Array()
		for i in 44:
			var a := TAU * i / 44.0
			var upper := maxf(0.0, sin(a))
			var lid := signf(sin(a)) * pow(absf(sin(a)), 1.31)
			ring.append(Vector3(s.x * cos(a), s.y * lid + 0.137 * cos(a) - 0.04,
					s.z + 0.053 * upper - 0.16 * cos(a) * cos(a)))
		rings.append(ring)
	_loft(st, rings, [SEAM, HIDE, Color("#646445"), Color("#756d48"),
			Color("#473d2e"), Color("#302721"), Color("#211c1a"), SEAM], 0.50, 0.93)
	_tube(st, [Vector3(-0.91, 0.17, 0.04), Vector3(-0.65, 0.45, 0.41),
			Vector3(-0.16, 0.64, 0.46), Vector3(0.47, 0.59, 0.41), Vector3(0.84, 0.42, 0.21),
			Vector3(1.05, 0.12, -0.38)], [0.17, 0.15, 0.166, 0.22, 0.23, 0.16],
			[HIDE, SEAM, HIDE, RIDGE, HIDE, SEAM], 13, 0.46, 1.0)

static func _eye(st: SurfaceTool, alive: bool) -> void:
	# Iris, pupils, radial fibres and highlights are one continuous cornea.
	_oval(st, Vector3(0, 0, -0.144), Vector3(0.943, 0.713, 0.699),
			Color("#8a663f") if alive else Color("#503733"), 0.91, 0.0, 1.0 if alive else -1.0)

static func _burrow(st: SurfaceTool) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 117811
	var rings: Array[PackedVector3Array] = []
	# Lift whole wedges of sod with different fractures on each side.
	# Below them a wider chamber cuts back under the exposed root mat.
	for row in 13:
		rings.append(PackedVector3Array())
	for i in 112:
		var a := TAU * i / 112.0
		var bank := Vector3(cos(a), 0, sin(a))
		var rim := 4.45 + 0.24 * sin(a * 3.0) + 0.15 * cos(a * 7.0)
		var crack := 0.18 * sin(13.0 * a + 1.7 * cos(a * 4.0)) + rng.randf_range(-0.084, 0.084)
		var block := floorf(2.5 * a + 0.36 * sin(a * 6.0))
		var lip := clampf(rim - 0.075 + crack, 4.24, 4.67)
		var fold := 0.5 + 0.5 * sin(block * 4.11 + 1.23)
		var crest := 0.23 + fold * (0.77 + 0.53 * sin(a * 3.0)) + 0.33 * sin(a * 7.0) + crack
		crest = maxf(0.18, crest)
		var throw_length := 1.5 + 1.7 * fold + 0.42 * cos(a * 9.0) + 0.85 * crack
		var shelf := [Vector2(0.001, -6.7), Vector2(2.94 + crack, -5.74),
			Vector2(3.69 + crack, -3.59), Vector2(lip + 0.4, -1.41 + crack),
			Vector2(lip + 0.73, -0.71 + crack), Vector2(lip + 0.58, -0.28 + crack),
			Vector2(lip, 0.09), Vector2(lip + 0.17, crest * 0.49),
			Vector2(lip + 0.08, crest * 0.79), Vector2(lip + 0.26, crest),
			Vector2(lip + 0.34 + throw_length * 0.34, crest * 0.74),
			Vector2(lip + throw_length * 0.91, 0.071 + crack * 0.42),
			Vector2(lip + throw_length + 0.79, -0.14)]
		for row in rings.size():
			var layer: Vector2 = shelf[row]
			var ring := rings[row]
			ring.append(bank * layer.x + Vector3.UP * layer.y)
			rings[row] = ring
	_loft(st, rings, [Color("#0f1010"), Color("#171417"), Color("#231d1c"), Color("#2f2622"),
		Color("#302723"), Color("#433630"), Color("#5a4738"), Color("#654d3d"), Color("#493e30"),
		Color("#6a5b3f"), Color("#514a30"), Color("#3c442f"), Color("#26372f")], 0.48, 0, -1)
	# Fresh breaks reveal pale, irregular secondary rootlets. Group them
	# along the broken faces and keep their tips clear of the passage.
	for cluster in 19:
		var cursor := rng.randi_range(0, 111)
		var count := rng.randi_range(2, 5)
		for strand in count:
			var i := (cursor + strand) % 112
			var bank := Vector3(rings[8][i].x, 0, rings[8][i].z).normalized()
			if bank.x < -0.38 and bank.z > -0.78:
				continue
			var across := bank.cross(Vector3.UP) * rng.randf_range(-0.85, 0.85)
			var origin := rings[8][i] + Vector3.UP * 0.038
			var root := origin - bank * 0.09 + Vector3.UP * 0.025
			var elbow := root - bank * 0.14 + across * 0.32 - Vector3.UP * 0.097
			var end := elbow + across - Vector3.UP * rng.randf_range(0.29, 1.12)
			var r := rng.randf_range(0.038, 0.082)
			var hue := Color("#594734").lerp(Color("#927151"), rng.randf())
			var tip := Color("#bb966b").lerp(Color("#836146"), rng.randf())
			_tube(st, [origin + bank * 0.23 - Vector3.UP * 0.041, origin, root, elbow,
					elbow.lerp(end, 0.57) + across * 0.13, end],
					[r, r, r * 0.92, r * 0.76, r * 0.44, 0.012],
					[SEAM, hue.darkened(0.3), hue, hue, hue, tip], 7, 0.34)
			for twig in 2:
				var at := elbow.lerp(elbow.lerp(end, 0.57) + across * 0.13, twig * 0.42)
				var delta := -across * (0.28 + 0.22 * twig) + Vector3.DOWN * rng.randf_range(0.22, 0.48)
				_tube(st, [at, at + delta * 0.33, at + delta + bank * 0.05],
						[r * 0.52, r * 0.31, 0.009], [hue, hue, tip], 5, 0.31)

static func _oval(st: SurfaceTool, at: Vector3, size: Vector3, color: Color, wet: float, scaled := 0.0, eye := 0.0) -> void:
	var rings: Array[PackedVector3Array] = []
	var colors := PackedColorArray()
	var rows := 24 if eye != 0.0 else 12
	var count := 44 if eye != 0.0 else 20
	for row in rows + 1:
		var phi := lerpf(0.001, PI - 0.001, float(row) / rows)
		var ring := PackedVector3Array()
		for i in count:
			var a := TAU * i / count
			ring.append(at + Vector3(cos(a) * sin(phi), sin(a) * sin(phi), -cos(phi)) * size)
		rings.append(ring)
		colors.append(color)
	_loft(st, rings, colors, wet, scaled, 0, true, eye)

static func _tube(st: SurfaceTool, path: PackedVector3Array, widths: Array, colors: Array, steps: int,
		wet: float, scaled := 0.0) -> void:
	var rings: Array[PackedVector3Array] = []
	var side := Vector3.RIGHT
	for i in path.size():
		var tangent := (path[mini(path.size() - 1, i + 1)] - path[maxi(0, i - 1)]).normalized()
		if absf(tangent.dot(side)) > 0.94:
			side = Vector3.UP if absf(tangent.y) < 0.9 else Vector3.BACK
		var up := tangent.cross(side).normalized()
		side = up.cross(tangent).normalized()
		var ring := PackedVector3Array()
		for j in steps:
			var a := TAU * j / steps
			ring.append(path[i] + (side * cos(a) + up * sin(a)) * float(widths[i]))
		rings.append(ring)
	_loft(st, rings, colors, wet, scaled)

# UV stores dampness and eye state. UV2 selects local scale coverage and
# the region that follows the spine, the jaw hinge or the fixed peat bank.
static func _loft(st: SurfaceTool, rings: Array[PackedVector3Array], colors: PackedColorArray,
		wet: float, scaled := 0.0, region := 0.0, closed := true, eye := 0.0) -> void:
	var sides := rings[0].size()
	var normals := PackedVector3Array()
	for row in rings.size():
		var ring := rings[row]
		var prev := rings[maxi(row - 1, 0)]
		var next := rings[mini(row + 1, rings.size() - 1)]
		for j in sides:
			var right := (j + 1) % sides if closed else mini(j + 1, sides - 1)
			var left := posmod(j - 1, sides) if closed else maxi(j - 1, 0)
			normals.append((ring[right] - ring[left]).cross(next[j] - prev[j]).normalized())
	for row in range(rings.size() - 1):
		for j in range(sides if closed else sides - 1):
			var a := row * sides + j
			var b := row * sides + (j + 1) % sides
			for idx: int in [a, a + sides, b, a + sides, b + sides, b]:
				var k := floori(float(idx) / sides)
				var point := rings[k][idx % sides]
				var tint := colors[k]
				var weight := scaled
				if region == 1.0:
					var ventral := smoothstep(0.14, 0.92, -Vector2(point.x, point.y).normalized().y)
					tint = tint.lerp(Color("#968360"), 0.75 * ventral)
					weight *= 1.0 - 0.68 * ventral
				elif region >= 2.0:
					weight = float(idx % sides) / (sides - 1)
				st.set_color(tint)
				st.set_uv(Vector2(wet, eye))
				st.set_uv2(Vector2(weight, region))
				st.set_normal(normals[idx])
				st.add_vertex(point)
