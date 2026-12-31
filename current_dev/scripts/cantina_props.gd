extends RefCounted
## Rigid props use the existing finger, wrist and inspection pivots.
const Art := preload("res://scripts/industrial_art.gd")
const PX := preload("res://scripts/cantina_landmarks.gd").PX
const COPPER := Color("#af7742")
const CHIP := Vector3(91., -9., -41.)
const READER := Vector3(-67., 50., 0.)

static func collar(rig: Skeleton3D, role: int, sector: String, jacket: Texture2D) -> void:
	var art := Art.new()
	var width: float = [55., 62., 58., 51.][role]
	var depth: float = [70., 75., 74., 59.][role]
	var band_height: float = [25., 42., 34., 18.][role]
	var fabric: Color = [Color("#745033"), Color("#483333"), Color("#714830"), Color("#c5b8a9")][role]
	var shell: Color = SectorCatalog.ACCENTS[sector].darkened(.41)
	var piping := Art.ALLOY if sector in ["cryo", "vespera", "xylo"] else COPPER
	var wide := sector in ["cryo", "thalassa"]
	var drop: float = [85., 94., 86., 92.][role]
	var dunes_medic := role == 3 and sector == "kharon"
	if dunes_medic:
		fabric = Color("#422b21")
		shell = COPPER
	var inset: float = [19., 39., 62., 37.][role]
	var drape: float = [48., 41., 46., 57.][role]
	var last := Vector3.ZERO
	var last_lower := Vector3.ZERO
	var last_edge := Vector3.ZERO
	for j in 41:
		var a := j * TAU / 40.
		var high := 15. * (1. - cos(a)) + (7. if wide else 0.)
		if role == 0:
			high += 14. * absf(sin(a)) - 12. * pow(maxf(0., cos(a)), 6)
		elif role == 1:
			high += 10. * sin(a + .8) + 4. * sin(3. * a)
		elif role == 3:
			high += 5. * cos(a * 2.)
		var rim := Vector3(width * sin(a), high, -depth * cos(a) - (21. if role == 1 else 6.))
		var lower := rim * Vector3(1.11, .65, 1.06) + Vector3.DOWN * band_height
		# Each garment has a different chest depth. Let the lower facing
		# enter the coat, instead of ending in a free-standing metal skirt.
		var edge := Vector3(rim.x * 1.74, high * .55 - band_height - drape - 6. * cos(3. * a),
			rim.z * 1.11 + inset)
		if role == 3:
			# Keep the facing inside the narrow lapels. The chest slopes
			# away earlier on the wearer's left, toward the raised scanner.
			var side := absf(sin(a))
			edge.x = rim.x * 1.04 + 5.
			edge.y -= 13. + 7. * side
			edge.z = 32. - 38. * cos(a)
			lower.x *= .92
		elif role == 0:
			edge.y -= 12. * pow(maxf(0., cos(a)), 4)
		if j:
			var inside := Vector3(.56, 1., .48)
			var normal := Vector3(sin(a), .24, -cos(a)).normalized()
			art.panel(last, rim, rim * inside + Vector3.DOWN * 16, last * inside + Vector3.DOWN * 16, Art.SEAL, Art.FRAME, Vector3.UP)
			art.panel(last, rim, lower, last_lower, fabric, Art.FRAME, normal)
			var crease := lower.lerp(edge, .4)
			var previous := last_lower.lerp(last_edge, .4)
			crease.z -= 6. * cos(a)
			previous.z -= 6. * cos(a - TAU / 40.)
			art.panel(last_lower, lower, crease, previous, fabric, Art.FRAME, normal)
			art.panel(previous, crease, edge, last_edge, fabric.darkened(.16), Art.FRAME, normal)
			match role:
				0:
					art.rod(last, rim, 6. if wide else 4., fabric.lightened(.09), Art.FRAME)
					art.rod(last_lower, lower, 1.7, COPPER)
					if j % 2:
						art.rod(last.lerp(last_lower, .41), rim.lerp(lower, .41), 1.1, Art.WHITE)
				1:
					for fold in [.04, .37, .78]:
						art.rod(last.lerp(last_lower, fold), rim.lerp(lower, fold), 7., fabric.darkened(fold * .33), Art.FRAME)
				2:
					art.rod(last, rim, 4., Art.SEAL)
					art.rod(last_lower, lower, 3., piping)
					if j % 4:
						art.rail(last.lerp(last_lower, .48), rim.lerp(lower, .48), Vector2(7, 15), piping, Art.STEEL, 1.)
					else:
						art.rod(rim, lower, 4., Art.IRON)
				3:
					art.rod(last, rim, 2.7, fabric.lightened(.12) if dunes_medic else Art.WHITE)
					art.rod(last_lower, lower, 1.5, shell, Art.STEEL if dunes_medic else Art.LIGHT)
		last = rim
		last_lower = lower
		last_edge = edge
	var front := Vector3(0, -band_height * .55, -depth - 12.)
	if role == 2:
		art.box(front, Vector3(36, 29, 13), Art.IRON, 3.)
		art.rod(front + Vector3.FORWARD * 7, front + Vector3.FORWARD * 11, 11, piping, Art.STEEL, 8)
		art.rod(front + Vector3.FORWARD * 11, front + Vector3.FORWARD * 13, 6, shell, Art.GLASS)
	elif role == 3:
		art.box(front, Vector3(20, 20, 5), Art.SEAL, 2.)
		for axis in [Vector3.RIGHT, Vector3.UP]:
			art.box(front + Vector3.FORWARD * 4, Vector3.ONE * 4 + axis * 10, shell, .5, Basis.IDENTITY, Art.LIGHT)
	var mount := BoneAttachment3D.new()
	mount.bone_name = "Chest"
	rig.add_child(mount)
	var paint := preload("res://scripts/cantina_headgear.gd").finish()
	paint.set_shader_parameter("jacket", jacket)
	paint.set_shader_parameter("seam", true)
	paint.set_shader_parameter("soft", role != 2)
	var swatch: Vector2 = [Vector2(150,435), Vector2(664,433), Vector2(1234,492), Vector2(1674,453)][role]
	paint.set_shader_parameter("sample_at", Vector2(1771, 361) if dunes_medic else swatch)
	paint.set_shader_parameter("undershirt", dunes_medic)
	paint.set_shader_parameter("hem", band_height)
	var band := art.instance(paint)
	var chest := rig.get_bone_global_rest(rig.find_bone("Chest"))
	var head := rig.get_bone_global_rest(rig.find_bone("Head"))
	band.position = chest.affine_inverse() * head.origin + Vector3.DOWN * drop / PX
	var seat := rig.get_bone_global_rest(rig.find_bone("Seat"))
	var chest_uv := Vector2(preload("res://scripts/cantina_landmarks.gd").CENTRES[role], 920.)
	chest_uv -= Vector2(head.origin.x - seat.origin.x, head.origin.y - seat.origin.y) * PX
	paint.set_shader_parameter("origin", chest_uv + Vector2.DOWN * drop)
	paint.set_shader_parameter("clean_row", [366., 365., 416., 345.][role])
	band.scale = Vector3.ONE / PX
	mount.add_child(band)

static func fit(rig: Skeleton3D, role: int, sector: String) -> MeshInstance3D:
	var art := Art.new()
	var light: Color = SectorCatalog.ACCENTS[sector]
	var bone: String = ["Tankard", "Hand.L", "", "Slate"][role]
	match role:
		0: _carrier(art, sector, light)
		1: _key(art, sector, light)
		3: _locator(art, sector, light)
	var joint := BoneAttachment3D.new()
	joint.bone_name = bone
	rig.add_child(joint)
	var item := art.instance(preload("res://scripts/cantina_headgear.gd").finish())
	item.scale = Vector3.ONE / PX
	joint.add_child(item)
	return item

static func _carrier(art: Art, sector: String, light: Color) -> void:
	var sea := sector in ["xylo", "thalassa"]
	var cold := sector in ["cryo", "ignis"]
	var shell := Art.WHITE if cold else COPPER if sea else Art.IRON
	art.rod(Vector3.DOWN * 72, Vector3.UP * 26, 41, Art.SEAL, Art.FRAME, 24)
	for i in 14:
		var at := Vector3(cos(i * TAU / 14.), 0., sin(i * TAU / 14.)) * 40.
		art.rod(at + Vector3.DOWN * 66, at + Vector3.UP * 20, 3, shell)
	for y in [-70, 20, 29]:
		art.rod(Vector3.UP * y, Vector3.UP * (y + 6), 44, shell, Art.STEEL, 24)
	if sea:
		art.oval(Vector3.UP * 59, Vector3(43, 39, 43), light.darkened(.23), Art.GLASS)
		for x in [-1, 1]:
			art.hoop(Vector3.UP * 59, Vector3(x, 0, .46), 42, 3, COPPER)
	else:
		for i in (1 if cold else 3):
			var at := Vector3(0 if cold else (i - 1) * 24, 0, 0)
			art.rod(at + Vector3.UP * 34, at + Vector3.UP * 90, 33 if cold else 10, light.darkened(.3), Art.GLASS, 18)
		for y in [43, 52, 61, 70, 79]:
			art.box(Vector3(0, y, -34 if cold else -10), Vector3(17 if cold else 8, 3, 3), light, 1., Basis.IDENTITY, Art.LIGHT)
		for x in [-36, 36]:
			art.rod(Vector3(x, 32, -10), Vector3(x, 92, -10), 4, shell)
	art.rod(Vector3.UP * 89, Vector3.UP * 98, 23 if sea else 38, shell, Art.STEEL, 20)
	art.rod(Vector3.UP * 98, Vector3.UP * 110, 18, Art.SEAL, Art.FRAME, 12)
	art.rod(Vector3.UP * 110, Vector3.UP * 113, 17, light, Art.LIGHT)

static func graft_scan(socket: BoneAttachment3D) -> MeshInstance3D:
	var art := Art.new()
	var mint := Color("#69ffcc")
	var stem := Vector3.ZERO
	for i in 5:
		var next := Vector3(5.*sin(i), 14.*(i+1), 0.)
		art.rod(stem, next, 1.8, mint, Art.LIGHT)
		stem = next
		var axis := Vector3(1. if i%2 else -1., .67, 0.).normalized()
		var tip := stem + axis * (28. - i*2.)
		art.rod(stem, tip, 1.1, mint, Art.LIGHT)
		var side := Vector3(-axis.y, axis.x, 0.)
		for sign: float in [-1., 1.]:
			var mid := stem.lerp(tip,.56) + side*sign*6.
			art.rod(stem, mid, 1.2, mint, Art.LIGHT)
			art.rod(mid, tip, 1.2, mint, Art.LIGHT)
	art.hoop(Vector3.ZERO, Vector3.UP, 25., 1.5, mint, Art.LIGHT)
	var sprout := art.instance(preload("res://scripts/cantina_headgear.gd").finish())
	sprout.position = Vector3(-47, 115, 28) / PX
	sprout.scale = Vector3.ONE / PX
	socket.add_child(sprout)
	var ring := Art.new()
	ring.hoop(Vector3.ZERO, Vector3.UP, 32., 1.9, Color("#ffb859"), Art.LIGHT)
	var sweep := ring.instance(sprout.material_override)
	sweep.name = "Sweep"
	sprout.add_child(sweep)
	var result := Label3D.new()
	result.name = "Result"
	result.text = "GRAFT OK"
	result.modulate = mint
	result.pixel_size = .47
	result.font_size = 34
	result.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	result.position = Vector3(0, 104, 0)
	sprout.add_child(result)
	return sprout

static func manifest_key(socket: BoneAttachment3D) -> MeshInstance3D:
	var art := Art.new()
	_key(art, "vespera", Color("#59e6cd"))
	var token := art.instance(preload("res://scripts/cantina_headgear.gd").finish())
	token.scale = Vector3.ONE / PX
	socket.add_child(token)
	return token

static func manifest_reader(socket: BoneAttachment3D) -> MeshInstance3D:
	var art := Art.new()
	art.box(Vector3(0, 4, 0), Vector3(66, 10, 38), Art.IRON, 3.)
	for side in [-1, 1]:
		art.box(Vector3(0, 12, 10 * side), Vector3(63, 9, 9), COPPER, 2.)
	art.box(Vector3(0, -10, -75), Vector3(53, 19, 5), Art.SEAL, 2.)
	for x in [-20, -10, 0, 10, 20]:
		art.box(Vector3(x, -10, -79), Vector3(6, 6, 3), Art.SAFETY, 1., Basis.IDENTITY, Art.LIGHT)
	var reader := art.instance(preload("res://scripts/cantina_headgear.gd").finish())
	reader.position = READER / PX
	reader.scale = Vector3.ONE / PX
	socket.add_child(reader)
	var checkmark := Art.new()
	checkmark.rod(Vector3(-15,-9,-82),Vector3(-5,-16,-82),3.,Art.WHITE)
	checkmark.rod(Vector3(-5,-16,-82),Vector3(15,-3,-82),3.,Art.WHITE)
	var green := StandardMaterial3D.new()
	green.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	green.albedo_color = Color("#5affac")
	var confirmed := checkmark.instance(green)
	reader.add_child(confirmed)
	confirmed.hide()
	return confirmed

static func _key(art: Art, sector: String, light: Color) -> void:
	if sector in ["kharon", "xylo", "ignis"]:
		art.rod(CHIP, CHIP + Vector3.FORWARD * 6, 32, COPPER, Art.STEEL, 16)
		art.hoop(CHIP + Vector3.FORWARD * 7, Vector3.FORWARD, 24, 3, Art.SEAL)
		art.rod(CHIP + Vector3.FORWARD * 6, CHIP + Vector3.FORWARD * 9, 13, light, Art.LIGHT, 6)
	else:
		art.box(CHIP, Vector3(50, 70, 7), Art.IRON, 3.)
		art.box(CHIP + Vector3.FORWARD * 4, Vector3(42, 58, 3), Art.SEAL, 1.)
		for i in 5:
			art.box(CHIP + Vector3((i - 2) * 8, -29, -6), Vector3(5, 10, 2), COPPER)
		for i in 3:
			art.box(CHIP + Vector3(0, 4 - i * 7, -7), Vector3(31 - i * 6, 3, 2), light, 0., Basis.IDENTITY, Art.LIGHT)

static func _locator(art: Art, sector: String, light: Color) -> void:
	var up := Vector3(-.32, .91, .24).normalized()
	var right := up.cross(Vector3.BACK).normalized()
	var pose := Basis(right, up, right.cross(up))
	var center := up * 12
	art.box(center, Vector3(132, 168, 35), Art.SEAL, 10., pose)
	art.box(center + pose.z * -18, Vector3(124, 156, 8), Art.ALLOY, 4., pose)
	art.box(center + pose.z * -23, Vector3(109, 131, 6), Color("#102134"), 3., pose)
	var scan := center + pose * Vector3(0, 19, -28)
	if sector in ["kharon", "thalassa", "vespera"]:
		for r in [11, 24, 36]:
			art.hoop(scan, pose.z, r, 1.5, light, Art.LIGHT)
		art.rod(scan, scan + pose * Vector3(29, 20, 0), 2.4, Art.WHITE, Art.LIGHT)
	else:
		var last := scan - right * 46
		for i in 10:
			var end: Vector3 = scan + right * (i * 10 - 43) + up * [0, 0, 6, -8, 30, -18, 5, 0, 0, 0][i]
			art.rod(last, end, 2, light, Art.LIGHT)
			last = end
	for i in 4:
		art.box(center + pose * Vector3(-33 + 22 * i, -41, -28), Vector3(13, 9, 3), light if i < 3 else Art.IRON, 1., pose, Art.LIGHT)
