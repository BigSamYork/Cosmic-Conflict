extends RefCounted
## Sunday Pay fittings use the rig builder's portrait pixels, not screen space.
const Gear := preload("res://scripts/cantina_headgear.gd")
const Marks := preload("res://scripts/cantina_landmarks.gd")
const BRASS := Color("#d69955")
const TRIM := Color("#ffda99")
const PATINA := Color("#266567")
const LEATHER := Color("#683d29")
const ENAMEL := Color("#102f37")
const GLASS := Color("#83dfcb")

# Each row is a different cut through the right sleeve. Its pitch and taper
# follow the arm *before* the elbow, preserving the working hand's range.
const SHOULDERS := [Vector3(16, -10, -38), Vector3(9, -13, -31),
	Vector3(40, -14, -32), Vector3(22, -13, -42)]
const RADII := [78., 70., 77., 65.]

static func enabled() -> bool:
	return "--no-sunday-pay" not in OS.get_cmdline_user_args()

static func _shell_point(radius: float, angle: float, row: float, role: int) -> Vector3:
	var outer := radius * (1. - .26 * pow(maxf(0., 1. - row * 2.8), 2.))
	var reach := 92. + 11. * role + (18. if role == 2 else 0.)
	return Vector3(outer * sin(angle) + row * 20.,
		42. - row * reach + 17. * cos(angle) - 7. * row * cos(3. * angle),
		-outer * cos(angle) - row * (77. if role == 2 else 54.))

static func _pauldron(h: IndustrialArt, role: int, dye: Color) -> void:
	var radius: float = RADII[role]
	var top := 0.
	for bottom: float in [.09, .31, .36, .86, .94, 1.]:
		var metal := bottom == .09 or bottom == .36 or bottom == .94
		var colour := BRASS if metal else LEATHER if bottom == 1. else dye
		for i in range(-10, 10):
			var a := i * .174
			var p := _shell_point(radius, a, top, role)
			var q := _shell_point(radius, a + .174, top, role)
			var normal := Vector3(sin(a + .087), .77 if bottom <= .31 else .38, -cos(a + .087)).normalized()
			h.panel(p, q, _shell_point(radius, a + .174, bottom, role),
				_shell_point(radius, a, bottom, role), colour, h.STEEL if metal else h.FRAME, normal)
			if bottom == 1. or bottom == .36:
				h.rod(p, q, 2., BRASS, h.STEEL, 6)
			if bottom == .31 and i % 3 == 0:
				h.oval(_shell_point(radius + 1., a, .21, role), Vector3.ONE * 2.7, TRIM, h.STEEL, Basis.IDENTITY, 7, 4)
		top = bottom

static func _insignia(h: IndustrialArt, at: Vector3, role: int, trim: Color) -> void:
	# Wings, keyhole, split crystal and field cross remain legible at bar scale.
	var axis := Vector3.FORWARD
	h.rod(at, at + axis * 11., 29., BRASS, h.STEEL, 8, 26.)
	at += axis * 11.
	h.rod(at, at + axis * 2., 22., ENAMEL, h.GLASS, 8)
	at += axis * 4.
	match role:
		0:
			for side: float in [-1., 1.]:
				for i in 2:
					h.rod(at + Vector3(3. * side, -6. + i * 6., 0.),
						at + Vector3(side * (13. + i * 4.), 1. + i * 6., 0.), 2.1, trim, h.LIGHT, 6)
			h.box(at, Vector3(6, 15, 3), TRIM)
		1:
			h.hoop(at + Vector3.UP * 5., axis, 6., 2.5, trim, h.LIGHT, 12, 4)
			h.rod(at, at + Vector3.DOWN * 13., 1.7, BRASS, h.STEEL, 6, 4.6)
		2:
			for side: float in [-1., 1.]:
				h.cable([at + Vector3.UP * 15., at + Vector3(12. * side, 3., 0.),
					at + Vector3.DOWN * 14.], 2., trim, h.LIGHT)
			h.rod(at + Vector3.UP * 12., at + Vector3.DOWN * 10., 1.6, BRASS)
		3:
			h.box(at, Vector3(8, 28, 3), trim, 1., Basis.IDENTITY, h.LIGHT)
			h.box(at, Vector3(28, 8, 3), trim, 1., Basis.IDENTITY, h.LIGHT)

static func _local_work(h: IndustrialArt, sector: String, role: int, light: Color) -> void:
	var top := Vector3(21, 49, -60)
	match sector:
		"ignis":
			# Porcelain vanes protect the high side of a foundry coat.
			for i in 3:
				var foot := top + Vector3(i * 13., -13., 5. * i)
				h.rail(foot, foot + Vector3(15, 34 - i * 7, 18), Vector2(10, 17), TRIM, h.FRAME, 2.)
		"cryo":
			for i in 3:
				var piping := top + Vector3(2, 4. - i * 8., 8.)
				h.rod(piping + Vector3(-42, 2, -11), piping + Vector3(36, -5, 12), 5., Color("#cbdedc"), h.FRAME, 9)
		"vespera":
			for i in 3:
				var tip := top + Vector3(i * 9, 25 - 5 * i + 3 * role, 8)
				h.rod(top, tip, 3., BRASS, h.STEEL, 6)
				h.rod(tip, tip + Vector3.UP * 9., 2.5, light, h.LIGHT, 6)
		"xylo":
			for i in 3:
				var axis := Vector3(.4 + .41 * i, 1., .35).normalized()
				var end := top + axis * (27. + 7. * i)
				h.oval(top.lerp(end, .5), Vector3(8., 20., 5.), PATINA, h.GLASS, Basis(Quaternion(Vector3.UP, axis)))
				h.rod(top + Vector3.FORWARD * 4., end, 1.6, light, h.LIGHT, 6)
		"thalassa":
			var base := top + Vector3(10, 3, 6)
			h.rod(base, base + Vector3.FORWARD * 14., 21., BRASS, h.STEEL, 16)
			h.oval(base + Vector3.FORWARD * 16., Vector3(16, 16, 6), PATINA, h.GLASS)
			h.hoop(base + Vector3.FORWARD * 22., Vector3.FORWARD, 9., 2., GLASS, h.LIGHT, 12, 5)
		"kharon":
			for i in 4:
				var bead := top + Vector3(-26 + i * 14, -4 + 6 * sin(i), -6 + i * 3)
				h.rod(bead, bead + Vector3.UP * 11., 7., BRASS, h.STEEL, 8)
				h.oval(bead + Vector3(0, 6, -6), Vector3(4, 5, 3), PATINA, h.GLASS)
		_:
			for i in role + 1:
				h.rail(top + Vector3(-38, -i * 5, -10), top + Vector3(6, 7 - i * 5, 0), Vector2(3., 4.), TRIM)

static func fit(rig: Skeleton3D, role: int, sector: String) -> void:
	var piece := IndustrialArt.new()
	var light: Color = SectorCatalog.ACCENTS.get(sector, GLASS)
	var dye: Color = [PATINA, ENAMEL, LEATHER, Color("#b4b8a9")][role]
	_pauldron(piece, role, dye.lerp(light, .13))
	_insignia(piece, _shell_point(RADII[role], .04, .59, role) + Vector3.FORWARD * 5., role, GLASS.lerp(light, .48))
	_local_work(piece, sector, role, light)
	var anchor := BoneAttachment3D.new()
	anchor.name = "FlightShoulder"
	anchor.bone_name = "Arm.R"
	rig.add_child(anchor)
	var patch := piece.instance(Gear.finish())
	patch.name = "WatchInsignia"
	patch.position = SHOULDERS[role] / Marks.PX
	patch.scale = Vector3.ONE / Marks.PX
	anchor.add_child(patch)
