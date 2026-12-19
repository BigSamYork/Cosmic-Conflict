extends RefCounted
## Measurements are in the portrait builder's pixels, relative to the Head joint.

const Art := preload("res://scripts/industrial_art.gd")
const BRASS := Color("#bb854c")
const LEATHER := Color("#52322b")
const PADDING := Color("#32313b")
const WIDTHS := [74., 73., 76., 74.]
enum Cover { OPEN, SHADED, EYES }

static func cover(role: int, sector: String) -> Cover:
	if role == 1:
		if sector == "xylo":
			return Cover.EYES
		if sector in ["cryo", "kharon"]:
			return Cover.SHADED
	return Cover.OPEN

static func fit(attachment: BoneAttachment3D, role: int, sector: String, jacket: Texture2D) -> ShaderMaterial:
	var h := Art.new()
	var hood := cover(role, sector)
	if hood != Cover.OPEN:
		_hood(h, sector, hood == Cover.EYES)
	else:
		_hat(h, role, sector)
	var paint := finish()
	if hood != Cover.OPEN:
		paint.set_shader_parameter("drape", true)
		paint.set_shader_parameter("jacket", jacket)
		paint.set_shader_parameter("sample_at", Vector2(762, 465))
		paint.set_shader_parameter("origin", Vector2(764, 220))
		paint.set_shader_parameter("clean_row", 365.)
	paint.set_shader_parameter("soft", hood != Cover.OPEN or sector in ["cryo", "kharon"])
	paint.set_shader_parameter("cut", Vector2(role * .293, SectorCatalog.AVAILABLE.find(sector) * .191))
	var mesh := h.instance(paint)
	mesh.scale = Vector3.ONE / preload("res://scripts/cantina_landmarks.gd").PX
	attachment.add_child(mesh)
	return paint

static func _hat(h: Art, role: int, sector: String) -> void:
	var crown := Vector3(0, 71 if role == 2 else 58, 4)
	var width: float = WIDTHS[role]
	var light: Color = SectorCatalog.ACCENTS[sector]
	var side := -1. if role % 2 else 1.
	var ear := Vector3(side * width, -2, -22)
	var front := crown + Vector3(0, 0, -width - 36)
	match sector:
		"ignis":
			# The casting crew's heat shields have rolled rims and ceramic ribs.
			var shell := BRASS if role == 0 else Art.IRON if role == 1 else LEATHER if role == 2 else Art.ALLOY
			h.oval(crown, Vector3(width + 6, 56 if role == 0 else 47, width + 38), shell, Art.STEEL, Basis.IDENTITY, 28, 12)
			h.oval(crown, Vector3(width + 17, 9, width + 57), Art.SEAL, Art.FRAME, Basis.IDENTITY, 28)
			for i in (3 if role == 0 else 1):
				h.oval(crown + Vector3((i - 1) * 34 if role == 0 else 0, 19, 0), Vector3(6, 41, 105), shell.lightened(.12))
			h.box(front, Vector3(68, 22, 20), Art.SEAL, 4.)
			for x in range(-24, 25, 8):
				h.box(front + Vector3(x, 0, -11), Vector3(4, 9, 2), light, 0., Basis.IDENTITY, Art.LIGHT)
		"cryo", "kharon":
			var frost := sector == "cryo"
			var cloth := (Color("#7796ac") if frost else Color("#90432e")).darkened(.13 * role)
			var axis := Basis(Vector3.FORWARD, .13 * side)
			h.oval(crown + Vector3.UP * 13, Vector3(width + 9, 54, width + 39), cloth, Art.FRAME, axis, 24)
			for i in 4:
				h.oval(crown + Vector3.UP * i * 8, Vector3(width + 15 - i, 12, width + 50 - i * 2),
					cloth.lightened(.07 * i), Art.FRAME, axis, 28)
			if frost and role != 2:
				for s in [-1, 1]:
					h.oval(Vector3(width * s, 1, -11), Vector3(30, 49, 52), PADDING)
					h.oval(Vector3(width * s, 6, -23), Vector3(33, 44, 48), Art.WHITE)
			elif not frost:
				for i in range(-3, 4):
					var bead := front + Vector3(i * 14, 8 - i * 2 * side, -9 + i * i)
					h.oval(bead, Vector3(8, 12 if i else 18, 5), BRASS, Art.STEEL)
					h.oval(bead + Vector3.FORWARD * 5, Vector3(4, 7, 3), Color("#158477"), Art.GLASS)
		"vespera", "thalassa":
			var marine := sector == "thalassa"
			for s in [-1, 1]:
				var at := Vector3(width * s, 0, -18)
				h.rod(at, at + Vector3(-s * 46, 0, 38), 27, PADDING, Art.FRAME, 16)
				h.box(at, Vector3(31, 78, 64), Art.SEAL, 11.)
				h.box(at + Vector3(8 * s, 4, -9), Vector3(26, 64, 58), Art.SAFETY if marine else Art.IRON, 7.)
				for y in [-13, 0, 13]:
					h.box(at + Vector3(9 * s, y, -39), Vector3(14, 4, 4), light, 1., Basis.IDENTITY, Art.LIGHT)
			var tip := ear + Vector3(side * 12, 118 + role * 5, 15)
			h.rod(ear, tip, 4, Art.ALLOY, Art.STEEL, 8, 2)
			h.oval(tip, Vector3(4, 8, 4), light, Art.LIGHT)
			if marine and role != 2:
				var mic := Vector3(39 * side, -48, -130)
				h.rod(ear, mic, 3, Art.IRON)
				h.oval(mic, Vector3(14, 8, 8), Art.SEAL)
			elif not marine:
				for i in (2 + role % 2):
					var start := ear + Vector3(0, i * 12, 0)
					var end := start + Vector3((42 - i * 12) * side, 57 + i * 9, 38)
					h.rail(start, end, Vector2(7, 12), Art.ALLOY)
					h.rod(end, end + Vector3.UP * 19, 2, light, Art.LIGHT)
		"xylo":
			for s in [-1, 1]:
				var root := Vector3(s * width * .79, 32, -38)
				h.oval(root, Vector3(29, 21, 37), Color("#335232"))
				for i in (5 - role):
					var axis := Vector3(s * (.13 + .22 * i), 1. - i * .19, .18).normalized()
					var length := 72. + 28. * sin(i + role)
					var tip := root + axis * length
					h.oval(root.lerp(tip, .5), Vector3(11, length * .57, 9), Color("#358764"), Art.GLASS,
						Basis(Quaternion(Vector3.UP, axis)))
					h.rod(root + Vector3.FORWARD * 8, tip + Vector3.FORWARD * 6, 1.5, light, Art.LIGHT)
					h.oval(tip, Vector3(5, 7, 5), light, Art.LIGHT)
static func _hood(h: Art, sector: String, eyes_only: bool) -> void:
	var cloth := Color("#2c4734") if eyes_only else Color("#324656") if sector == "cryo" else Color("#684429")
	var trim := cloth.lightened(.24)
	# Height, width, forward and rear limits, half of the face opening.
	var sections := [[127, 1, 9, 12, 0], [116, 44, -52, 67, 0], [92, 71, -97, 92, 0],
		[61, 85, -129, 104, 0], [40, 93, -145, 112, 0], [25, 98, -157, 114, 0],
		[17, 101, -158, 116, 30], [6, 103, -154, 114, 47], [-16, 102, -146, 107, 53],
		[-42, 109, -142, 109, 48], [-63, 115, -144, 115, 34], [-76, 121, -148, 120, 0],
		[-95, 125, -154, 127, 0], [-115, 136, -134, 137, 0], [-135, 144, -118, 139, 0],
		[-152, 165, -105, 144, 0], [-171, 182, -82, 140, 0], [-198, 193, -54, 115, 0],
		[-219, 160, -17, 92, 0]]
	var previous := PackedVector3Array()
	for i in sections.size():
		var row: Array = sections[i]
		var ring := PackedVector3Array()
		var edge := asin(float(row[4]) / row[1])
		for j in 49:
			var a := lerpf(edge, TAU - edge, j / 48.)
			var pleat := sin(9. * a + i * .36) * 4. + sin(5. * a - i * .17) * 5.
			var pt := Vector3(sin(a) * row[1], row[0], lerpf(row[2], row[3], .5 - .5 * cos(a)))
			pt += Vector3(sin(a), 0, -cos(a)) * pleat * smoothstep(0., 4., i)
			pt.y -= (cos(a) * 28. + sin(4. * a) * 9.) * smoothstep(11., 14., i)
			ring.append(pt)
			if i == 0:
				continue
			if j > 0:
				var outward := Vector3(sin(a), .009 * maxf(0., pt.y), -cos(a)).normalized()
				h.panel(previous[j - 1], previous[j], pt, ring[j - 1], cloth, Art.FRAME, outward)
				if i == 14 or i == 16:
					h.rod(ring[j - 1], pt, 3.2, cloth.darkened(.26), Art.FRAME, 6)
			if (j == 0 or j == 48) and i >= 6 and i <= 11:
				h.rod(previous[j], pt, 4.7, cloth.darkened(.49), Art.FRAME)
				h.rod(previous[j] + Vector3.FORWARD * 4., pt + Vector3.FORWARD * 4., 1.45, trim, Art.FRAME)
		previous = ring
	if eyes_only:
		h.oval(Vector3(0, -24, -87), Vector3(74, 73, 17), Art.SEAL, .72, Basis.IDENTITY, 32, 20)
	h.rod(Vector3(0, -96, -154), Vector3(0, -96, -164), 12., BRASS, Art.STEEL, 8)
	h.rod(Vector3(0, -96, -164), Vector3(0, -96, -166), 7., cloth, Art.GLASS, 6)

static func finish() -> ShaderMaterial:
	var paint := ShaderMaterial.new()
	paint.shader = preload("res://shaders/cantina_headgear.gdshader")
	paint.set_shader_parameter("grain", FleetArt.HULL_GRIME)
	paint.set_shader_parameter("wear", preload("res://assets/frontier/millinery.webp"))
	return paint
