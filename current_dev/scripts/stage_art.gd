class_name StageArt
extends RefCounted
## Fittings used by both the playable station and its cinematic sets.

const CONTACT := preload("res://shaders/contact_patch.gdshader")
# Local coordinates of the positive X/Z strut in build_astra_station.py.
const TRUNNION := Vector3(0.84, -1.05, 1.01)
const AXLE := Vector3(1.26, -2.185, 1.473)
const SOLE_DENSITY := 0.76
const SWING_END := 0.62

static var patches: Dictionary = {}
static var shadow_plane: PlaneMesh
static var pad_shadows: MultiMesh
static var saddles: Dictionary[String, ArrayMesh] = {}
static var packed_leg: ArrayMesh
static var fittings: Dictionary = {}

static func shadow(parent: Node3D, at: Vector3, radii: Vector2, opacity := 0.6) -> MeshInstance3D:
	if shadow_plane == null:
		shadow_plane = PlaneMesh.new()
		shadow_plane.size = Vector2(2, 2)
	if not patches.has(opacity):
		var material := ShaderMaterial.new()
		material.shader = CONTACT
		material.set_shader_parameter("density", opacity)
		patches[opacity] = material
	var decal := MeshInstance3D.new()
	decal.name = "Occlusion"
	decal.mesh = shadow_plane
	decal.material_override = patches[opacity]
	decal.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	decal.position = at + Vector3.UP * 0.025
	decal.scale = Vector3(radii.x, 1, radii.y)
	parent.add_child(decal)
	return decal

# Contact point, normal and footprint all live in the local frame of the
# supporting part. Project its lateral axis onto the sloping ground.
static func contact_frame(at: Vector3, normal: Vector3, radii: Vector2) -> Transform3D:
	var up := normal.normalized()
	var reference := Vector3.RIGHT if absf(up.x) < 0.97 else Vector3.BACK
	var along := reference.slide(up).normalized()
	var across := along.cross(up)
	var frame := Basis(along * radii.x, up, across * radii.y)
	return Transform3D(frame, at + up * 0.035)

static func ground_contact(parent: Node3D, at: Vector3, normal: Vector3, radii: Vector2,
		opacity := 0.55) -> MeshInstance3D:
	var patch := shadow(parent, at, radii, opacity)
	patch.transform = contact_frame(at, normal, radii)
	return patch

static func fitting(parent: Node3D, key: String, make: Callable) -> MeshInstance3D:
	if not fittings.has(key):
		var kit: IndustrialArt = make.call()
		fittings[key] = kit.mesh()
	var part := MeshInstance3D.new()
	part.mesh = fittings[key]
	part.material_override = FleetArt.scenery
	part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(part)
	return part

# Split hulls share vertex arrays. The local bounds of the unreferenced part
# are meaningless, especially on the tilted assembly stand.
static func bounds(mesh: Mesh, basis: Basis = Basis.IDENTITY) -> AABB:
	var data := mesh.surface_get_arrays(0)
	var points: PackedVector3Array = data[Mesh.ARRAY_VERTEX]
	var ids: PackedInt32Array = data[Mesh.ARRAY_INDEX]
	if ids.is_empty():
		return Transform3D(basis, Vector3.ZERO) * mesh.get_aabb()
	var result := AABB(basis * points[ids[0]], Vector3.ZERO)
	for id in ids:
		result = result.expand(basis * points[id])
	return result

static func flash_panel(kit: IndustrialArt, at: Vector3, basis: Basis, tint: Color, width: float) -> void:
	kit.box(at, Vector3(width, 0.36, 0.7), IndustrialArt.IRON, 0.075, basis, IndustrialArt.STEEL)
	kit.box(at + basis.y * 0.10, Vector3(width * 0.95, 0.24, 0.64), IndustrialArt.SEAL, 0.035, basis)
	kit.box(at + basis.y * 0.216, Vector3(width * 0.86, 0.065, 0.46), tint, 0.025, basis, IndustrialArt.LIGHT)
	for side: float in [-1, 1]:
		kit.box(at + basis.z * side * 0.30, Vector3(width, 0.53, 0.08), IndustrialArt.ALLOY, 0.018, basis, IndustrialArt.STEEL)

static func robot_arm(parent: Node3D, raised: bool, tool := false) -> Node3D:
	var shoulder := Node3D.new()
	shoulder.name = "RightShoulder"
	shoulder.position = Vector3(0.60, 2.06, 0)
	parent.add_child(shoulder)
	var elbow := Vector3(0.29, -0.28, -0.39) if raised else Vector3(0.09, -0.49, -0.20)
	var wrist := elbow + (Vector3(0.10, 0.45, -0.10) if raised else Vector3(0, 0.04, -0.46))
	var hand_axis := (wrist - elbow).normalized()
	var arm := IndustrialArt.new()
	var amber := IndustrialArt.SAFETY
	arm.rod(Vector3.LEFT * 0.16, Vector3.RIGHT * 0.13, 0.17, IndustrialArt.IRON, IndustrialArt.FRAME, 16)
	arm.rod(Vector3.RIGHT * 0.125, Vector3.RIGHT * 0.164, 0.115, amber, IndustrialArt.PAINT, 16)
	arm.rod(Vector3.ZERO, elbow, 0.11, IndustrialArt.ALLOY, IndustrialArt.STEEL, 12, 0.078)
	arm.rod(elbow - Vector3.RIGHT * 0.118, elbow + Vector3.RIGHT * 0.118, 0.116, IndustrialArt.IRON)
	arm.cable([Vector3(-0.03, 0, 0), elbow + Vector3(0.1, -0.112, 0.042), elbow + Vector3(0.094, 0, -0.10)], 0.022)
	shoulder.add_child(arm.instance())

	var forearm := Node3D.new()
	forearm.name = "Forearm"
	forearm.position = elbow
	shoulder.add_child(forearm)
	var span := wrist - elbow
	var cuff := IndustrialArt.new()
	cuff.rod(Vector3.ZERO, span, 0.10, amber, IndustrialArt.PAINT, 12, 0.069)
	cuff.rod(span - hand_axis * 0.075, span + hand_axis * 0.05, 0.077, IndustrialArt.SEAL)
	cuff.cable([Vector3(0.094, 0, -0.046), span * 0.56 + Vector3(0.101, 0, 0), span], 0.022)
	forearm.add_child(cuff.instance())

	var palm := Node3D.new()
	palm.name = "Palm"
	palm.position = span
	forearm.add_child(palm)
	var grip := IndustrialArt.new()
	grip.oval(hand_axis * 0.09, Vector3(0.098, 0.060, 0.106), IndustrialArt.IRON, IndustrialArt.STEEL, IndustrialArt._frame(hand_axis))
	for i in 4:
		var finger := hand_axis * 0.14 + Vector3.RIGHT * (i - 1.5) * 0.044
		var knuckle := finger + hand_axis * (0.072 - 0.004 * absf(i - 1.0))
		grip.rod(finger, knuckle, 0.022, IndustrialArt.ALLOY)
		grip.rod(knuckle, knuckle + hand_axis * 0.051 + Vector3.FORWARD * 0.022, 0.019, IndustrialArt.IRON)
	grip.rod(Vector3.LEFT * 0.05, hand_axis * 0.17 - Vector3(0.11, 0, 0.05), 0.033, IndustrialArt.IRON)
	if tool:
		grip.rod(hand_axis * 0.11, hand_axis * 0.37, 0.048, IndustrialArt.ALLOY)
		grip.rod(hand_axis * 0.36, hand_axis * 0.49, 0.034, Color("#a67550"), IndustrialArt.STEEL, 10, 0.014)
		shoulder.set_meta("tip", wrist + hand_axis * 0.49)
	palm.add_child(grip.instance())
	return shoulder

static func planter() -> IndustrialArt:
	var kit := IndustrialArt.new()
	kit.box(Vector3(0, 0.15, 0), Vector3(1.59, 0.30, 0.64), Color("#506266"), 0.054)
	kit.box(Vector3(0, 0.29, 0), Vector3(1.67, 0.068, 0.71), Color("#8c9996"), 0.021, Basis.IDENTITY, IndustrialArt.STEEL)
	kit.box(Vector3(0, 0.317, 0), Vector3(1.55, 0.032, 0.60), Color("#423a2e"), 0.012)
	var rng := RandomNumberGenerator.new()
	rng.seed = 1306
	for i in 12:
		var root := Vector3(-0.68 + (i % 6) * 0.265, 0.323, -0.123 + floorf(i / 6.0) * 0.24)
		root.x += rng.randf_range(-0.05, 0.05)
		for j in 6:
			var a := rng.randf_range(0, TAU)
			var f := Vector3(cos(a), 0, sin(a))
			var h := rng.randf_range(0.28, 0.93)
			var reach := rng.randf_range(0.08, 0.34)
			var width := f.cross(Vector3.UP) * rng.randf_range(0.014, 0.029)
			var pigment := Color("#63784e").lerp(Color("#b3b475") if j == 0 else Color("#a0ae77"), rng.randf())
			var last := root
			var old := width * 0.54
			for segment in range(1, 5):
				var t := segment / 4.0
				var p := root + f * t * t * reach + Vector3.UP * h * (t - 0.43 * t * t * t * reach / 0.35)
				var w := width * (0.06 + sin(pow(t, 1.3) * PI))
				kit.panel(last - old, last + old, p + w, p - w, pigment.darkened(0.38 * (1.0 - t)))
				old = w
				last = p
	return kit

# Batch concentrated contact shadows under individual pads. The broader
# shadow above these remains attached to the whole object.
static func contacts(parent: Node3D, points: PackedVector3Array, radii: Vector2, density := 0.75) -> MultiMeshInstance3D:
	var stamp := PlaneMesh.new()
	stamp.size = radii * 2
	var prints := MultiMesh.new()
	prints.transform_format = MultiMesh.TRANSFORM_3D
	prints.mesh = stamp
	prints.instance_count = points.size()
	for i in points.size():
		prints.set_instance_transform(i, Transform3D(Basis.IDENTITY, points[i] + Vector3.UP * 0.012))
	var material := ShaderMaterial.new()
	material.shader = CONTACT
	material.set_shader_parameter("density", density)
	var group := MultiMeshInstance3D.new()
	group.multimesh = prints
	group.material_override = material
	group.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(group)
	return group

static func _quadrant(i: int) -> Vector3:
	return Vector3(-1 if i % 2 == 0 else 1, 1, -1 if i < 2 else 1)


static func _foot_contacts(gear: Node3D, sole: float) -> void:
	# Centers match the four compressed soles in build_astra_station.py.
	# Batch the patches so the moving gear still costs only one extra draw.
	if pad_shadows == null:
		var plane := PlaneMesh.new()
		plane.size = Vector2(1.46, 2.05)
		pad_shadows = MultiMesh.new()
		pad_shadows.transform_format = MultiMesh.TRANSFORM_3D
		pad_shadows.mesh = plane
		pad_shadows.instance_count = 4
		for i in 4:
			var foot := Vector3(AXLE.x, sole, AXLE.z) * _quadrant(i)
			pad_shadows.set_instance_transform(i, Transform3D(Basis.IDENTITY, foot))
	var shade := ShaderMaterial.new()
	shade.shader = CONTACT
	shade.set_shader_parameter("density", SOLE_DENSITY)
	var contacts := MultiMeshInstance3D.new()
	contacts.name = "FootContacts"
	contacts.multimesh = pad_shadows
	contacts.material_override = shade
	contacts.position.y = 0.014
	contacts.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	gear.add_child(contacts)


static func _saddle(id: String, fit: float, sole: float) -> ArrayMesh:
	var key := "%s:%s" % [id, fit]
	if saddles.has(key):
		return saddles[key]
	# Shoot from below the complete model. The lowest part can be a nacelle
	# far from the bearing surface, and some hulls have an open centerline.
	var hull := FleetArt.mesh_for(id)
	var lower := hull.get_aabb().position.y
	var skin := hull.generate_triangle_mesh()
	var offset := minf(0.16 * fit, lower - 0.34 - sole * fit)
	var seats := PackedVector3Array()
	const EDGE := [Vector2(1, -0.62), Vector2(1, 0.62), Vector2(0.62, 1), Vector2(-0.62, 1),
			Vector2(-1, 0.62), Vector2(-1, -0.62), Vector2(-0.62, -1), Vector2(0.62, -1)]
	for i in 4:
		var x := 0.48 * _quadrant(i).x
		var z := -0.67 if i < 2 else 0.59
		for edge: Vector2 in EDGE:
			var seat := Vector3(x + edge.x * 0.21, 0, z + edge.y * 0.205)
			var hit := skin.intersect_ray(seat * fit + Vector3.UP * (lower - 0.1), Vector3.UP)
			var y: float = hit.position.y if not hit.is_empty() else lower
			# Leave at least 26 cm between the upper pin and the belly.
			offset = minf(offset, y - (TRUNNION.y + 0.26) * fit)
			seat.y = y / fit
			seats.append(seat)
	var kit := IndustrialArt.new()
	for i in 4:
		# Match the trunnions in build_astra_station.py. Each casting flares
		# into a broad gasket that follows the local curvature of the skin.
		var pivot := TRUNNION * _quadrant(i)
		var sections := [PackedVector3Array(), PackedVector3Array(), PackedVector3Array(), PackedVector3Array()]
		for k in EDGE.size():
			var edge: Vector2 = EDGE[k]
			var root := pivot + Vector3(edge.x * 0.133, 0, edge.y * 0.101)
			var top := seats[i * EDGE.size() + k] - Vector3.UP * (offset / fit)
			sections[0].append(root)
			sections[1].append(root.lerp(top, 0.63) - Vector3(edge.x * 0.039, 0, edge.y * 0.023))
			sections[2].append(top - Vector3.UP * 0.048)
			sections[3].append(top + Vector3.UP * 0.025)
		for band in 3:
			var a: PackedVector3Array = sections[band]
			var b: PackedVector3Array = sections[band + 1]
			for k in EDGE.size():
				var j := (k + 1) % EDGE.size()
				var tint := IndustrialArt.SEAL if band == 2 else IndustrialArt.IRON
				kit.panel(a[k], b[k], b[j], a[j], tint, IndustrialArt.FRAME)
	var saddle := kit.mesh()
	saddle.set_meta("offset", offset)
	saddles[key] = saddle
	return saddle


static func landing_gear(ship: Node3D, id: String, fit := 1.0) -> Node3D:
	var gear := FleetArt.model("landing_gear", "ground")
	gear.name = "LandingGear"
	gear.scale = Vector3.ONE * fit
	var sole := FleetArt.mesh_for("landing_gear", "ground").get_aabb().position.y
	var spreaders := MeshInstance3D.new()
	spreaders.name = "Saddles"
	spreaders.mesh = _saddle(id, fit, sole)
	spreaders.material_override = FleetArt.scenery
	spreaders.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	gear.add_child(spreaders)
	gear.position.y = spreaders.mesh.get_meta("offset")
	gear.set_meta("height", -gear.position.y - sole * fit)
	gear.set_meta("extended", gear.position.y)
	_foot_contacts(gear, sole)
	ship.add_child(gear)
	return gear


static func _folding_legs(gear: Node3D, model: ArrayMesh) -> MultiMeshInstance3D:
	# The four legs share one geometry and one draw even while swinging.
	# Extract one quadrant of the fully compressed key once for all traffic.
	if packed_leg == null:
		var source := model.surface_get_arrays(0)
		var folded := model.surface_get_blend_shape_arrays(0)[0]
		var part := IndustrialArt.new()
		var remap := PackedInt32Array()
		for i in folded[Mesh.ARRAY_VERTEX].size():
			var p: Vector3 = folded[Mesh.ARRAY_VERTEX][i]
			if p.x < 0 or p.z < 0:
				remap.append(-1)
				continue
			remap.append(part.vertices.size())
			part.vertices.append(p)
			part.normals.append(folded[Mesh.ARRAY_NORMAL][i])
			part.colors.append(source[Mesh.ARRAY_COLOR][i])
			part.finishes.append(source[Mesh.ARRAY_TEX_UV][i])
		for i in source[Mesh.ARRAY_INDEX]:
			if remap[i] >= 0:
				part.indices.append(remap[i])
		packed_leg = part.mesh()
	var swinging := MultiMeshInstance3D.new()
	swinging.name = "FoldingLegs"
	swinging.material_override = FleetArt.scenery
	swinging.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	swinging.multimesh = MultiMesh.new()
	swinging.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	swinging.multimesh.mesh = packed_leg
	swinging.multimesh.instance_count = 4
	gear.add_child(swinging)
	return swinging


static func gear_extension(gear: Node3D, amount: float, clearance := INF) -> void:
	gear.visible = amount > 0.002
	if gear.visible:
		# Slide the pivots out under the belly, swing the legs clear, then
		# extend the rams axially. The shoes remain rigid throughout travel.
		var legs := gear.get_child(0) as MeshInstance3D
		var swinging := gear.get_node_or_null("FoldingLegs") as MultiMeshInstance3D
		var travel := 0.78 * (1.0 - smoothstep(0.20, SWING_END, amount))
		gear.position.y = float(gear.get_meta("extended")) + gear.scale.y * travel
		legs.visible = amount >= SWING_END
		if legs.visible:
			if swinging:
				swinging.hide()
			var compression := 1.0 - smoothstep(SWING_END, 1.0, amount)
			if not is_equal_approx(legs.get_blend_shape_value(0), compression):
				legs.set_blend_shape_value(0, compression)
		else:
			if not swinging:
				swinging = _folding_legs(gear, legs.mesh)
			swinging.show()
			var folded := Quaternion(TRUNNION.direction_to(AXLE), Vector3.FORWARD)
			var rotate := folded.slerp(Quaternion.IDENTITY, smoothstep(0.12, SWING_END, amount))
			var at := Vector3(0.46, -0.81, 1.39).lerp(TRUNNION, smoothstep(0.0, 0.29, amount))
			var pose := Transform3D(Basis(rotate), at - rotate * TRUNNION)
			for i in 4:
				swinging.multimesh.set_instance_transform(i, pose.scaled(_quadrant(i)))
		var contacts := gear.get_node("FootContacts") as MultiMeshInstance3D
		contacts.visible = amount >= 0.999 and clearance < 0.35
		if contacts.visible:
			var scale_y := gear.global_basis.y.length() if gear.is_inside_tree() else 1.0
			contacts.position.y = (0.018 - clearance) / scale_y
			var shade := contacts.material_override as ShaderMaterial
			shade.set_shader_parameter("density", SOLE_DENSITY * (1.0 - smoothstep(0.0, 0.35, clearance)))
