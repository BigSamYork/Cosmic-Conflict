extends RefCounted

# Half-track, front and back contact in chassis-local metres.
const RUNNING_GEAR := {
	"cryo": Vector3(8.42, 9.624, -15.044),
	"kharon": Vector3(10.84, 11.44, -14.46),
}
const SOLE_HEIGHT := -10.62

# Half-width, half-length, centre along the course and depth below the
# pivot of the underside, all in metres. Ignore high, overhanging wings.
const UNDERSIDE := {
	"ignis": Vector4(25.0, 22.8, -1.25, 6.16),
	"cryo": Vector4(15.6, 23.2, -2.71, 10.62),
	"vespera": Vector4(21.6, 22.8, -3.94, 5.23),
	"xylo": Vector4(17.6, 18.6, -1.6, 7.28),
	"thalassa": Vector4(34.8, 27.2, -3.8, 7.74),
	"kharon": Vector4(20.1, 23.5, -1.51, 10.62),
}
static var shadow_owner := 0
static var shadow_pose := Vector4.ZERO
static var shadow_shape := Vector4.ZERO

static func clear_contact(owner: int) -> void:
	# A replacement boss can be ready before the preceding tile is freed.
	if owner == 0 or owner != shadow_owner:
		return
	shadow_owner = 0
	shadow_pose = Vector4.ZERO
	shadow_shape = Vector4.ZERO
	RenderingServer.global_shader_parameter_set(&"pursuit_shape", shadow_shape)
	RenderingServer.global_shader_parameter_set(&"pursuit_shadow", shadow_pose)

static func project_contact(owner: int, sector: String, pose: Transform3D, age: float, opacity: float) -> void:
	if opacity <= 0.0:
		clear_contact(owner)
		return
	var bounds: Vector4 = UNDERSIDE[sector]
	var centre := pose * Vector3(0, -bounds.w, bounds.z)
	var axis := Vector2(pose.basis.z.x, pose.basis.z.z).normalized()
	var height := FrontierArt.sea_frame(centre, age).origin.y if sector == "thalassa" else GroundArt.surface_height(
			centre, GroundArt.surface_plane(centre, sector, false))
	var width := smoothstep(0.0, 7.0, centre.y - height)
	var spread := 1.0 + 0.22 * width
	shadow_owner = owner
	shadow_pose = Vector4(centre.x, centre.z, axis.x, axis.y)
	shadow_shape = Vector4(1.0 / (spread * bounds.x), 1.0 / (spread * bounds.y), opacity * (0.80 - 0.38 * width), width)
	RenderingServer.global_shader_parameter_set(&"pursuit_shadow", shadow_pose)
	RenderingServer.global_shader_parameter_set(&"pursuit_shape", shadow_shape)

# Each GLB is shaded as a single assembly. UV.y names the three rigid
# links as 0.5, 0.625, 0.75 in pursuit_hulls.finish_link. Split them once
# per asset, before building pilot collision, so its contact moves with
# each shoe and the wheel and bearing faces stay circular on a slope.
static func _links(mesh: Mesh) -> Array[ArrayMesh]:
	if mesh.has_meta(&"rigid_links"):
		return mesh.get_meta(&"rigid_links")
	var source := mesh.surface_get_arrays(0)
	var uv: PackedVector2Array = source[Mesh.ARRAY_TEX_UV]
	var positions: PackedVector3Array = source[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = source[Mesh.ARRAY_NORMAL]
	var colors: PackedColorArray = source[Mesh.ARRAY_COLOR]
	var indices: PackedInt32Array = source[Mesh.ARRAY_INDEX]
	var links: Array[ArrayMesh] = []
	var remap := PackedInt32Array()
	remap.resize(positions.size())
	for link in 3:
		var points := PackedVector3Array()
		var directions := PackedVector3Array()
		var tint := PackedColorArray()
		var finish := PackedVector2Array()
		var faces := PackedInt32Array()
		remap.fill(-1)
		for i in uv.size():
			if roundi((uv[i].y - 0.5) * 8.0) == link:
				remap[i] = points.size()
				points.append(positions[i])
				directions.append(normals[i])
				tint.append(colors[i])
				finish.append(uv[i])
		for index in indices:
			if remap[index] >= 0:
				faces.append(remap[index])
		assert(not faces.is_empty() and faces.size() % 3 == 0)
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = points
		arrays[Mesh.ARRAY_NORMAL] = directions
		arrays[Mesh.ARRAY_COLOR] = tint
		arrays[Mesh.ARRAY_TEX_UV] = finish
		arrays[Mesh.ARRAY_INDEX] = faces
		var part := ArrayMesh.new()
		part.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		part.set_meta(&"fragment_vertices", points)
		part.set_meta(&"fragment_indices", faces)
		part.set_meta(&"fragment_colors", tint)
		links.append(part)
	mesh.set_meta(&"rigid_links", links)
	return links

static func articulate(model: Node3D) -> void:
	var hull := model.get_child(0) as MeshInstance3D
	var links := _links(hull.mesh)
	hull.mesh = links[0]
	for index in [1, 2]:
		var part := hull.duplicate() as MeshInstance3D
		part.mesh = links[index]
		part.name = String(hull.name) + str(index)
		model.add_child(part)

static func _level(pose: Transform3D, sector: String, at: Vector3) -> float:
	var sole := pose * at
	var face := GroundArt.surface_plane(sole, sector, false)
	return (face.d - face.normal.dot(sole)) / face.normal.dot(pose.basis.y)

static func suspension(model: Node3D, body: StaticBody3D, sector: String, pose: Transform3D) -> void:
	var ends: Vector3 = RUNNING_GEAR[sector]
	for side in 2:
		var x := -ends.x if side == 0 else ends.x
		var centre := Vector3(x, SOLE_HEIGHT, (ends.y + ends.z) * 0.5)
		var front := _level(pose, sector, Vector3(x, SOLE_HEIGHT, ends.y))
		var back := _level(pose, sector, Vector3(x, SOLE_HEIGHT, ends.z))
		var right := _level(pose, sector, centre + Vector3.RIGHT * 2.35)
		var left := _level(pose, sector, centre + Vector3.LEFT * 2.35)
		var tangent := Vector3(0, front - back, ends.y - ends.z).normalized()
		var bank := Vector3(4.7, clampf(right - left, -1.53, 1.53), 0)
		var normal := tangent.cross(bank).normalized()
		var axis := Basis(normal.cross(tangent), normal, tangent)
		# Leave the cleats slightly embedded. Pitch, bank and the height of
		# the central hull and all its attachment points are unaffected.
		var offset := centre + Vector3.UP * ((front + back) * 0.5 - 0.083)
		var location := Transform3D(axis, offset - axis * centre)
		var gear := model.get_child(side + 1) as MeshInstance3D
		var collider := body.get_child(side + 1) as CollisionShape3D
		gear.transform = location
		collider.transform = location


# Local pivots from the rigged meshes. The same knee axis runs through the
# upper fork and the lower guide for the entire gait.
const MARINE_KNEE := Vector3(7.83, -2.19, 2.83)
const MARINE_SOLE := Vector3(5.41, -10.72, -4.72)
const MARINE_HEIGHT := 1.94
const TITAN_KNEE := Vector3(5.73, -2.88, 3.42)
const TITAN_SOLE := Vector3(1.42, -8.88, 2.31)
const TITAN_HEIGHT := 1.478

static func _frame(axle: Vector3, link: Vector3) -> Basis:
	var along := link.normalized()
	return Basis(axle, along, axle.cross(along))

static func _bend(leg: Node3D, rest: Vector3, joint: Vector3, foot: Vector3, outward: Vector3) -> void:
	var upper := leg.get_child(0) as MeshInstance3D
	var lower := leg.get_child(1) as MeshInstance3D
	var direction := foot.normalized()
	var depth := foot.length()
	var pole := (outward - direction * outward.dot(direction)).normalized()
	var projected := (depth * depth + rest.length_squared() - rest.distance_squared_to(joint)) / (2.0 * depth)
	var bend := sqrt(maxf(0.0, rest.length_squared() - projected * projected))
	var knee := direction * projected + pole * bend
	var axle := pole.cross(direction).normalized()
	var initial := rest.cross(joint).normalized()
	upper.basis = _frame(axle, knee) * _frame(initial, rest).transposed()
	var axis := _frame(axle, foot - knee) * _frame(initial, joint - rest).transposed()
	lower.transform = Transform3D(axis, knee - axis * rest)

static func stride(legs: Array[Node3D], pose: Transform3D, distance: float, brace: float,
		marine: bool, ocean_age: float) -> void:
	var rest := MARINE_KNEE if marine else TITAN_KNEE
	var sole := MARINE_SOLE if marine else TITAN_SOLE
	var ankle := sole + Vector3.UP * (MARINE_HEIGHT if marine else TITAN_HEIGHT)
	var cycle := 27.0 if marine else 24.8
	# An impact can change the list in one frame. Keep the foothold in
	# the course frame and let the hip absorb the roll, even at sea.
	var yaw := atan2(pose.basis.z.x, pose.basis.z.z)
	var level := Transform3D(Basis(Vector3.UP, yaw), pose.origin)
	for i in legs.size():
		var leg := legs[i]
		var heel := leg.get_child(2) as MeshInstance3D
		# Opposite diagonals step together. During stance, the foot moves
		# back by exactly the distance the chassis travels along the course.
		var alternate := (i == 1 or i == 2) if marine else i == 1
		var progress := distance / cycle + (0.5 if alternate else 0.0)
		var phase := fposmod(progress, 1.0)
		var step := (phase - 0.2 - smoothstep(0.4, 1.0, phase)) * cycle
		var lift := maxf(0.0, sin(PI * clampf((phase - 0.4) / 0.6, 0.0, 1.0)))
		lift *= lift * (2.83 if marine else 1.821)
		var mount := pose * leg.transform
		var at := level * leg.transform * (sole + Vector3.RIGHT * brace * 0.517) + level.basis.z * step
		# Let the pilot see the toes stay planted as the body drifts
		# laterally. At sea the same point continues to move with the wave.
		var contact: Vector3 = leg.get_meta(&"foot_plant", Vector3.INF)
		if contact.y != floorf(progress):
			contact = Vector3(at.x, floorf(progress), at.z)
			leg.set_meta(&"foot_plant", contact)
		at = contact.lerp(at, smoothstep(0.4, 0.72, phase))
		var ground: Transform3D
		if marine:
			ground = FrontierArt.sea_frame(at, ocean_age)
		else:
			ground = Transform3D(Basis.IDENTITY, Vector3(at.x, -1.0, at.z))
		at = ground.origin + ground.basis.y * (lift - (0.385 if marine else 0.095))
		var local := mount.affine_inverse()
		var sole_axis := Basis(Quaternion(Vector3.UP, (local.basis * ground.basis.y).normalized()))
		heel.transform = Transform3D(sole_axis, local * at - sole_axis * sole)
		_bend(leg, rest, ankle, heel.transform * ankle, Vector3(1, 0.35, -0.145) if marine else rest)
