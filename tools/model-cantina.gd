extends SceneTree
## Offline character modeller for The Last Orbit.
## Godot --headless --path current_dev --script ../tools/model-cantina.gd
##
## Measurements are in 1/880 m, with the centre of the bar at y=620.
## Front elevations double as UV coordinates on the painted costume atlas.
## A separate depth, contour and skin are built for each anatomical part.
## The resulting skinned scenes need a single draw each and no runtime meshing.

const Marks := preload("res://scripts/cantina_landmarks.gd")
const CENTRES := Marks.CENTRES
const FILES := ["mara", "knives", "fen", "sable"]
const JACKETS := ["8f461f", "403e2c", "b47721", "c4b39f"]
const HAIR := ["241714", "403c24", "877364", "c5b8a9"]
const SKIN := ["844125", "846045", "a05f39", "b37652"]
const DENIM := "29292b"
const RUBBER := "2a2420"
const INK := "22223b"
const BRASS := "b48854"
const STEEL := "696358"
const FACE := 1
const METAL := 2
const GEM := 3
const GLASS := 4
const PLAIT := 9
const PPM := Marks.PX
const ELEVATION := Vector2(2022, 778)
const PROFILE := Vector2(2023, 777)
const CUFF_AXES := {
	"2R": [Vector3(1102,526,279), Vector3(1115,517,289)],
	"2L": [Vector3(1422,549,244), Vector3(1416,548,258)],
	"3R": [Vector3(1739,582,279), Vector3(1759,580,302)],
	"3L": [Vector3(1972,567,223), Vector3(1969,566,247)]
}

var verts: PackedVector3Array
var tex: PackedVector2Array
var attrs: PackedVector2Array
var profile_uv: PackedFloat32Array
var colors: PackedColorArray
var links: PackedInt32Array
var weights: PackedFloat32Array
var triangles: PackedInt32Array
var ns: PackedVector3Array
var actor: int
var centre: int
var skeleton: Skeleton3D
var joints: Dictionary
var anchors: Dictionary
var skin: String
var coat: String
var hair: String
var local_cast := false
var voyager_seats := false
var grip_directory := ""

func _initialize() -> void:
	local_cast = "--local-cast" in OS.get_cmdline_user_args()
	voyager_seats = "--voyager-seats" in OS.get_cmdline_user_args()
	var single := OS.get_cmdline_user_args().find("--seat")
	if "--xylo-grips" in OS.get_cmdline_user_args():
		grip_directory = OS.get_cmdline_user_args()[-1]
		local_cast = true
	for i in 4:
		if voyager_seats and single >= 0 and i != int(OS.get_cmdline_user_args()[single + 1]):
			continue
		if not grip_directory.is_empty() and i < 2:
			continue
		actor = i
		centre = CENTRES[i]
		skin = SKIN[i]
		coat = JACKETS[i]
		hair = HAIR[i]
		verts.clear()
		tex.clear()
		attrs.clear()
		profile_uv.clear()
		colors.clear()
		links.clear()
		weights.clear()
		triangles.clear()
		ns.clear()
		joints.clear()
		anchors.clear()
		skeleton = Skeleton3D.new()
		skeleton.name = "Armature"
		_bone("Seat", "", centre, 920, 0)
		_bone("Spine", "Seat", centre, 695, 0)
		_bone("Chest", "Spine", centre, 460, 22)
		_legs()
		match i:
			0: _courier()
			1: _fence()
			2: _miner()
			3: _medic()
		if not grip_directory.is_empty():
			_grip("L")
			_grip("R")
		_pack()
		skeleton.free()
	quit()

func _world(p: Vector3) -> Vector3:
	return Vector3(centre - p.x, 620 - p.y, -p.z) / PPM + Vector3.UP * .83

func _bone(label: String, parent: String, x: float, y: float, z: float) -> void:
	var id := skeleton.get_bone_count()
	joints[label] = id
	anchors[label] = _world(Vector3(x, y, z))
	skeleton.add_bone(label)
	if parent != "":
		skeleton.set_bone_parent(id, joints[parent])
	var origin: Vector3 = anchors[label] - anchors.get(parent, Vector3.ZERO)
	skeleton.set_bone_rest(id, Transform3D(Basis.IDENTITY, origin))
	skeleton.reset_bone_pose(id)

func _pack() -> void:
	for k in range(0, triangles.size(), 3):
		var a := triangles[k]
		var b := triangles[k + 1]
		var c := triangles[k + 2]
		var n := (verts[c] - verts[a]).cross(verts[b] - verts[a])
		ns[a] += n
		ns[b] += n
		ns[c] += n
	for i in ns.size():
		ns[i] = ns[i].normalized()
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_INDEX] = triangles
	arrays[Mesh.ARRAY_TEX_UV] = tex
	arrays[Mesh.ARRAY_TEX_UV2] = attrs
	arrays[Mesh.ARRAY_CUSTOM0] = profile_uv
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_NORMAL] = ns
	arrays[Mesh.ARRAY_BONES] = links
	arrays[Mesh.ARRAY_WEIGHTS] = weights
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_RGB_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	var surface := MeshInstance3D.new()
	surface.name = "Costume"
	surface.mesh = mesh
	skeleton.add_child(surface)
	surface.owner = skeleton
	surface.skin = skeleton.create_skin_from_rest_transforms()
	surface.skeleton = NodePath("..")
	surface.extra_cull_margin = .3
	var scene := PackedScene.new()
	assert(scene.pack(skeleton) == OK)
	var file := "res://assets/frontier/%s.scn" % ("body_%d" % actor if local_cast else FILES[actor])
	if voyager_seats:
		file = "res://assets/voyagers/seat_%d.scn" % actor
	if not grip_directory.is_empty():
		file = "res://assets/frontier/xylo/body_%d.scn" % actor
	var result := ResourceSaver.save(scene, file, ResourceSaver.FLAG_COMPRESS)
	if result != OK:
		push_error("Cannot bake " + file)
	print(file, "    bones ", joints.size(), "    vertices ", verts.size(), "    triangles ", triangles.size() / 3)

func _point(p: Vector3, primary: String, tint: String, weight: float, part: int, secondary := "", mix := 0., side := Vector2.ZERO) -> void:
	verts.append(_world(p))
	ns.append(Vector3.ZERO)
	tex.append(Vector2(p.x, p.y) / ELEVATION)
	profile_uv.append(side.x / PROFILE.x)
	profile_uv.append(side.y / PROFILE.y)
	profile_uv.append(1. if side.x > 0. else 0.)
	var layer := part
	if voyager_seats and actor == 0 and primary == "Hand.R" and part == 0:
		layer = 14
	if voyager_seats and actor == 1 and (primary.begins_with("Hand.") or primary.begins_with("Finger") or primary.begins_with("Tip")):
		layer = 17 if part == METAL else 16
	if voyager_seats and actor == 2 and primary.begins_with("Hand."):
		layer = 19 if part == METAL else 18
	if voyager_seats and actor == 3 and (primary.begins_with("Hand.") or primary == "Thumb"):
		layer = 21 if part == METAL else 20
	if local_cast and (primary.begins_with("Hand.") or primary.begins_with("Finger") or primary.begins_with("Tip") or primary == "Thumb"):
		layer = 11
	elif primary in ["Chest", "Neck"] or (primary == "Head" and actor == 1):
		layer = 5 if part == 0 else 1
	elif primary.begins_with("Arm") or primary.begins_with("Elbow"):
		layer = 6
	elif primary == "Tankard" or primary == "Case" or primary == "Slate":
		layer = 7
	attrs.append(Vector2(layer, actor))
	if actor == 0 and primary == "Head" and part == 0:
		# Keep the backlit bottle shelf out of the edge of the braids.
		weight *= smoothstep(190., 210., p.x + (p.y - 150.) * .9)
	colors.append(Color(Color(tint), clampf(weight, 0, 1)))
	links.append_array(PackedInt32Array([joints[primary], joints.get(secondary, 0), 0, 0]))
	weights.append_array(PackedFloat32Array([1. - mix, mix, 0, 0]))
	if part == FACE and primary == "Head" and weight > .25 and actor != 1:
		_expression_weights(p, weight)

func _expression_weights(p: Vector3, mask: float) -> void:
	var marks: Array = Marks.FACES[actor]
	var right: Vector2 = marks[0]
	var left: Vector2 = marks[1]
	var side := ".R" if p.x < (right.x + left.x) * .5 else ".L"
	var eye: Vector2 = right if side == ".R" else left
	var lip: Vector2 = marks[2]
	var d := Vector2(p.x, p.y) - eye
	# Follow the tilt of the orbital rim on the three different faces.
	d.y -= d.x * (left.y - right.y) / (left.x - right.x)
	var slot := links.size() - 4
	if d.y < 12.:
		var brow := .95 * _bump(d.x, d.y, 0., -16., 19., 9.)
		var lid := .92 * _bump(d.x, d.y, 0., -3., 13., 4.)
		var scale := mask / maxf(1., brow + lid)
		links[slot + 2] = joints["Brow" + side]
		links[slot + 3] = joints["Lid" + side]
		weights[slot + 2] = brow * scale
		weights[slot + 3] = lid * scale
	else:
		var corner := lip + Vector2(-16., -3.) if side == ".R" else lip + Vector2(16., 3.)
		var pull := _bump(p.x, p.y, corner.x, corner.y, 14., 10.)
		var cheek := _bump(d.x, d.y, 0., 24., 16., 15.)
		links[slot + 2] = joints["Cheek" + side]
		weights[slot + 2] = mask * minf(.86, .83 * pull + .42 * cheek)
	var head := maxf(0., 1. - weights[slot + 2] - weights[slot + 3])
	weights[slot] *= head
	weights[slot + 1] *= head

func _stitch(first: int, steps: int) -> void:
	for i in steps:
		var j := first + i
		var k := first + (i + 1) % steps
		triangles.append_array(PackedInt32Array([j, k, j + steps, k, k + steps, j + steps]))

# Close the first and last sections so changing the elbow or wrist angle
# cannot expose the interior of a sleeve, cup or lockbox.
func _cap_ends(first: int, steps: int) -> void:
	var last := verts.size() - steps
	for i in range(1, steps - 1):
		triangles.append_array(PackedInt32Array([first, first + i + 1, first + i, last, last + i, last + i + 1]))

## Keep the painted profile at the control sections. Extra rings carry the
## skin weights through the eyelids and lip corners when the jaw is moving.
func _face_sections(sections: Array) -> Array:
	var rings: Array = []
	for i in sections.size() - 1:
		var a: Array = sections[maxi(0, i - 1)]
		var b: Array = sections[i]
		var c: Array = sections[i + 1]
		var d: Array = sections[mini(i + 2, sections.size() - 1)]
		rings.append(b)
		var steps := ceili((c[0] - b[0]) / 3.25)
		for k in range(1, steps):
			var t := float(k) / steps
			var ring := [lerpf(b[0], c[0], t)]
			for j in range(1, 5):
				var span := float(c[0] - b[0])
				var start_slope: float = span * (c[j] - a[j]) / (c[0] - a[0])
				var end_slope: float = span * (d[j] - b[j]) / (d[0] - b[0])
				var v := bezier_interpolate(b[j], b[j] + start_slope / 3., c[j] - end_slope / 3., c[j], t)
				ring.append(clampf(v, minf(b[j], c[j]), maxf(b[j], c[j])))
			rings.append(ring)
	rings.append(sections.back())
	return rings

# Registration of the side painting on the curved parts of each skull.
# Each sample is [front y, profile y, profile rear x, profile front x].
# The eyes, ears and jawline stay on their own skin when the head turns.
const HEAD_SIDES := [
	[[120,39,163,220],[139,58,126,252],[160,86,105,290],[180,120,94,309],
	 [203,157,89,318],[224,188,108,336],[249,219,149,332],[266,236,165,327],[293,260,245,324]],
	[[195,124,726,807],[220,142,735,809],[249,181,736,818],[270,207,734,810],
	 [300,244,732,801],[326,270,739,795],[345,283,774,799]],
	[[160,54,1222,1280],[186,76,1163,1316],[211,103,1124,1340],[250,145,1105,1344],
	 [280,178,1092,1347],[314,219,1124,1364],[346,253,1170,1356],[380,296,1240,1362],[405,331,1317,1364]],
	[[149,55,1690,1760],[175,80,1641,1811],[201,126,1611,1829],[220,158,1612,1820],
	 [248,195,1612,1846],[272,226,1661,1836],[298,252,1722,1835],[314,266,1802,1833]]
]
const HAIR_SIDES := [
	[[117,37,172,214],[134,57,129,226],[163,92,90,212],[211,151,71,162],
	 [241,195,55,153],[286,252,38,127],[330,310,37,104]],
	[[141,44,648,721],[166,62,609,769],[200,110,594,829],[254,181,577,757],
	 [307,255,558,721],[347,306,570,754],[395,366,580,776]],
	[[145,48,1190,1255],[190,96,1152,1283],[233,128,1110,1262],
	 [284,182,1097,1225],[335,238,1095,1174],[373,269,1084,1161]],
	[[150,52,1693,1771],[180,97,1610,1779],[217,151,1592,1761],
	 [246,193,1581,1759],[291,242,1588,1760],[338,253,1643,1749]]
]
const BACKS := [
	[[270,273,155,254],[335,327,134,289],[395,404,74,293],[471,487,78,313],[624,605,65,290]],
	[[270,255,564,696],[341,320,563,763],[424,408,549,783],[619,574,554,786]],
	[[257,234,1128,1165],[307,292,1086,1206],[356,337,1044,1256],[461,429,1013,1284],[625,573,1022,1319]],
	[[310,284,1664,1743],[347,319,1647,1751],[392,374,1623,1766],[458,443,1598,1792],[622,602,1590,1831]]
]

func _profile_band(guide: Array, y: float) -> Vector3:
	for i in range(1, guide.size()):
		var a: Array = guide[i - 1]
		var b: Array = guide[i]
		if y <= b[0] or i == guide.size() - 1:
			var t := clampf(inverse_lerp(a[0], b[0], y), 0., 1.)
			return Vector3(a[1], a[2], a[3]).lerp(Vector3(b[1], b[2], b[3]), t)
	return Vector3.ZERO

func _side_band(label: String, part: int, y: float) -> Vector3:
	if label == "Head":
		return _profile_band(HEAD_SIDES[actor] if part == FACE else HAIR_SIDES[actor], y)
	if label == "Chest":
		var row := 612. - absf(y - 612.)
		# The upper profile swatch of the original miner includes his beard.
		return _profile_band(BACKS[actor], maxf(383., row) if local_cast and actor == 2 else row)
	if label == "Neck":
		return [Vector3(clampf(y - 60., 211., 312.), 179., 248.), Vector3.ZERO,
			Vector3(clampf(y - 89., 158., 281.), 1172., 1251.), Vector3(clampf(y - 46., 263., 340.), 1676., 1749.)][actor]
	return Vector3.ZERO

## Custom superellipse sections, each [height, left, right, depth, sagittal radius].
## Front and rear are continuous around the shoulders, hair, ears and chin.
func _loft(label: String, sections: Array, tint: String, part := 0, power := 1., detail := 40, painted := true) -> void:
	if voyager_seats and label in ["Head", "Loupe", "Neck", "Chest"]:
		return
	if local_cast and label in ["Head", "Loupe", "Neck", "Tankard", "Slate"]:
		return
	if local_cast and label == "Chest" and actor == 2:
		sections = [[306,1190,1270,5,61],[321,1125,1315,22,103]] + sections.slice(4)
	var y0: float = sections[0][0]
	var first := verts.size()
	var facial := label == "Head" and part == FACE and actor != 1
	if facial:
		detail = 104
	for s: Array in (_face_sections(sections) if facial else sections):
		var y := float(s[0])
		var x := float(s[1] + s[2]) * .5
		var radius := float(s[2] - s[1]) * .5
		var band := _side_band(label, part, y)
		for j in detail:
			var a := j * TAU / detail
			var front := cos(a)
			var px := x + radius * signf(sin(a)) * pow(absf(sin(a)), power)
			var depth := float(s[3]) + float(s[4]) * signf(front) * pow(absf(front), power)
			var other := ""
			var mix := 0.
			var mask := smoothstep(-.18, .09, front) if painted else 0.
			var side := Vector2.ZERO
			if band.z > .0:
				var u := signf(front) * pow(absf(front), power) * .5 + .5
				side = Vector2(lerpf(band.y, band.z, u), band.x)
				mask *= smoothstep(-.06, .63 if part == FACE else .52, front)
			if label == "Head" and part == FACE:
				# Ease from the painted face to the temple before the atlas
				# stretches around the skull in an oblique view.
				if facial:
					mask *= smoothstep(-.14, .23, front)
				depth += _features(px, y) * smoothstep(.01, .57, front)
				if actor != 1 and y > anchors.get("Lip", Vector2.ZERO).y and front > .01:
					mix = smoothstep(0., 19., y - anchors.Lip.y) * smoothstep(.01, .58, front)
					other = "Jaw"
			elif label == "Chest":
				other = "Spine"
				mix = smoothstep(455., 610., y)
				mask *= 1. - smoothstep(605., 620., y)
				if y < 365. and actor in [0, 2]:
					mask *= smoothstep(-37., 100., depth + (y - 335.) * 2.)
			elif label == "Neck":
				other = "Chest"
				mix = smoothstep(y0, 395., y)
			elif label == "Head" and actor in [0, 2] and part == 0:
				mask *= smoothstep(-12., 80., depth) if actor == 0 else smoothstep(130., 190., depth)
			var at := Vector3(px, y, depth)
			if local_cast and label == "Chest":
				# Open the front of the jacket around the actual throat rather than
				# laying the old painted collar flat across the underside of the jaw.
				var dx: float = absf(px - (centre - anchors.Head.x * PPM))
				var dip: float = [65., 78., 75., 45.][actor]
				var cut := (1. - smoothstep(30., 94., dx)) * smoothstep(-.28, .25, front)
				at.y += dip * cut * exp(-(y - y0) / (dip + 16.))
			_point(at, label, tint, mask, part, other, mix, side)
		if first != verts.size() - detail:
			_stitch(verts.size() - 2 * detail, detail)
	_cap_ends(first, detail)

# Unwrap the folded sleeve from shoulder to elbow and the bracer from
# elbow to wrist. The second axis runs around the bent limb in both poses.
func _sleeve(label: String, t: float, p: Vector3, radial: Vector3) -> Vector2:
	if label.begins_with("Arm."):
		var x := Vector2(175., 77.) if actor == 0 else Vector2(649., 99.) if actor == 1 else Vector2(1179., 96.) if actor == 2 else Vector2(1670., 61.)
		return Vector2(x.x + radial.z * x.y, clampf(lerpf(356., 669., t) + radial.y * 28., 343., 710.))
	if label.begins_with("Elbow."):
		var ends: Vector2 = [Vector2(183, 414), Vector2(637, 865), Vector2(1174, 1413), Vector2(1660, 1881)][actor]
		return Vector2(lerpf(ends.x, ends.y, t), 678. + radial.y * 30.)
	if label == "Head":
		var guide := _profile_band(HAIR_SIDES[actor], p.y)
		return Vector2(lerpf(guide.y, guide.z, .55 + radial.z * .16 + sin(p.x * .15) * .23), guide.x)
	return Vector2.ZERO

# The underside of a raised hand is visible from the aisle. Map each
# fingertip around a separate strip, including the fence's silver rings.
func _hand(t: float, radial: Vector3, finger: int) -> Vector2:
	var atlas: Vector3 = [Vector3(385, 448, 479), Vector3(885, 933, 971),
		Vector3(1414, 1467, 1508), Vector3(1904, 1954, 1993)][actor]
	var across := radial.y * .87 + radial.x * .47
	if finger >= 0:
		return Vector2(lerpf(atlas.y, atlas.z, t), 666. + finger * 12. + across * 5. + 6. * t)
	return Vector2(lerpf(atlas.x, atlas.y, t), 683. + across * 24.)

## Tube follows a limb, cable, strand or finger. Each knot gives x, y,
## z and transverse radius. The bend is shared across the elbow or wrist.
func _tube(label: String, path: Array, tint: String, part := 0, taper := 1., detail := 16, end := "", painted := true) -> void:
	if voyager_seats and label in ["Head", "Loupe", "Chest", "Arm.R", "Arm.L", "Elbow.R", "Elbow.L"]:
		return
	if not grip_directory.is_empty() and (label.begins_with("Hand.") or label == "Thumb"):
		return
	var cuff := not grip_directory.is_empty() and label.begins_with("Elbow.")
	if cuff:
		# The cuff axis follows the first two knots of the corresponding
		# forearm so that the wrist emerges through the centre of the sleeve.
		if actor == 2:
			if label == "Elbow.R":
				path = path.slice(0, 2) + [[1081,542,261,57]]
			else:
				path = path.slice(0, 2) + [[1440,551,212,48]]
		elif label == "Elbow.R":
			path = path.slice(0, 4)
		else:
			path = path.slice(0, 3)
		var ends: Array = CUFF_AXES[str(actor) + label.right(1)]
		var radius := (46. if label == "Elbow.R" else 39.) if actor == 2 else 33.
		for i in 2:
			var at: Vector3 = ends[i]
			path.append([at.x, at.y, at.z, radius + (4. if i == 0 else 0.)])
	if local_cast and label in ["Head", "Loupe", "Tankard", "Probe"]:
		return
	var pts: Array[Vector3] = []
	for k: Array in path:
		pts.append(Vector3(k[0], k[1], k[2]))
	var hand := label.begins_with("Hand.") or label.begins_with("Finger") or label == "Thumb"
	var finger := -1
	if hand and path[0][3] < 7:
		finger = posmod(roundi(pts[0].y / 11.), 4)
	var first := verts.size()
	if cuff:
		var k := pts.size() - 1
		var direction := pts[k-1].direction_to(pts[k])
		var radius: float = path[k][3]
		for knot: Vector2 in [Vector2(2,1.02), Vector2(5,1.04), Vector2(10,1.04), Vector2(14,1.0),
				Vector2(16,.96), Vector2(15,.80), Vector2(10,.65), Vector2(3,.48)]:
			pts.append(pts[k] + direction * knot.x)
			path.append([0, 0, 0, radius * knot.y])
	for i in pts.size():
		var axis := (pts[mini(i + 1, pts.size() - 1)] - pts[maxi(i - 1, 0)]).normalized()
		if cuff and i >= pts.size() - 9:
			axis = pts[-10].direction_to(pts[-9])
		var side := Vector3(-axis.y, axis.x, 0).normalized()
		if side.is_zero_approx():
			side = Vector3.RIGHT
		var normal := axis.cross(side).normalized()
		var mix := smoothstep(.22, .77, float(i) / (pts.size() - 1)) if not end.is_empty() else 0.
		for j in detail:
			var a := j * TAU / detail
			var delta := side * sin(a) + normal * cos(a) * taper
			var point := pts[i] + delta * float(path[i][3])
			var mask := smoothstep(-.18, .12, delta.z) if painted else 0.
			var reverse := Vector2.ZERO
			if painted and (part == 0 or hand):
				var t := float(i) / (pts.size() - 1)
				reverse = _hand(t, delta.normalized(), finger) if hand else _sleeve(label, t, point, delta.normalized())
				if reverse.x > 0:
					mask *= smoothstep(.02, .55, delta.normalized().z)
				if label == "Head" and actor in [0, 2]:
					mask *= smoothstep(13., 59., point.z) if actor == 0 else smoothstep(133., 165., point.z)
			elif part == PLAIT:
				reverse = Vector2(73. - (point.y - 240.) * .18 + delta.x * 12., clampf(point.y - 23., 180., 531.))
				mask = 0.
			if point.y >= 642 or point.x <= 0 or point.x >= 2022:
				mask = 0.
			_point(point, label, tint, mask, part, end, mix, reverse)
			if part in [15,20]:
				profile_uv[-3] = float(i) / (pts.size() - 1)
				profile_uv[-2] = sin(a)
				profile_uv[-1] = cos(a)
			if cuff:
				attrs[-1].x = 13.
				profile_uv[-3] = (point - pts[-9]).dot(pts[-10].direction_to(pts[-9]))
				profile_uv[-2] = cos(12. * TAU * j / detail)
				profile_uv[-1] = maxf(0., float(i - (pts.size() - 9)) / 8.)
		if first != verts.size() - detail:
			_stitch(verts.size() - 2 * detail, detail)
	if not cuff:
		_cap_ends(first, detail)
	else:
		# Only close the elbow end. The rolled opening surrounds the wrist.
		for i in range(1, detail - 1):
			triangles.append_array(PackedInt32Array([first, first + i + 1, first + i]))

func _grip(side: String) -> void:
	var file := FileAccess.open(grip_directory.path_join("hand_%d_%s.bin" % [actor, side]), FileAccess.READ)
	if file == null:
		push_error("Missing Xylo hand surface for %d %s" % [actor, side])
		quit(1)
		return
	var first := verts.size()
	var count := file.get_32()
	var size := file.get_32()
	var points := file.get_buffer(count * 24).to_float32_array()
	var ends: Array = CUFF_AXES[str(actor) + side]
	var axis: Vector3 = ends[0].direction_to(ends[1])
	for i in range(0, points.size(), 6):
		var p := Vector3(points[i], points[i+1], points[i+2])
		_point(p, "Hand." + side, skin, 1., 0, "Thumb" if actor == 3 else "Elbow." + side, points[i+5])
		attrs[-1].x = 12.
		profile_uv[-3] = points[i+3]
		profile_uv[-2] = points[i+4]
		# Signed distance to the fabric opening in bind space. The same
		# coordinate drives colour on the sleeve, forearm and moving palm.
		profile_uv[-1] = (p - ends[1]).dot(axis)
	for index in file.get_buffer(size * 4).to_int32_array():
		triangles.append(first + index)

func _body_bones(neck: Array, skull: Array, lip: Array, right: Array, left: Array) -> void:
	_bone("Neck", "Chest", neck[0], neck[1], neck[2])
	_bone("Head", "Neck", skull[0], skull[1], skull[2])
	_bone("Jaw", "Head", skull[0], lip[1] - 12, skull[2] + 20)
	anchors["Lip"] = Vector2(lip[0], lip[1])
	if actor != 1:
		for i in 2:
			var eye: Vector2 = Marks.FACES[actor][i]
			var side := ".R" if i == 0 else ".L"
			_bone("Brow" + side, "Head", eye.x, eye.y - 17., skull[2] + 80.)
			_bone("Lid" + side, "Head", eye.x, eye.y - 3., skull[2] + 84.)
			_bone("Cheek" + side, "Head", eye.x, eye.y + 22., skull[2] + 81.)
	for i in 2:
		var arm: Array = right if i == 0 else left
		var side := ".R" if i == 0 else ".L"
		_bone("Arm" + side, "Chest", arm[0], arm[1], arm[2])
		_bone("Elbow" + side, "Arm" + side, arm[3], arm[4], arm[5])
		_bone("Hand" + side, "Elbow" + side, arm[6], arm[7], arm[8])

func _legs() -> void:
	_loft("Seat", [[650,centre-100,centre+100,0,50],[791,centre-151,centre+151,0,87],[876,centre-160,centre+160,7,123],[913,centre-142,centre+142,7,97],[917,centre,centre,7,2]], DENIM, 0, .79, 20, false)
	for i in [-1, 1]:
		var x: int = centre + i * 88
		var k: int = centre + i * 124
		var side := ".R" if i == -1 else ".L"
		_bone("Thigh" + side, "Seat", x, 830, 13)
		_bone("Knee" + side, "Thigh" + side, k, 890, 375)
		_tube("Thigh" + side, [[x,828,3,62],[x,834,62,83],[x,846,186,66],[k,863,320,60],[k,864,369,68],[k,866,390,44],[k,875,403,3]], DENIM, 0, 1., 20, "", false)
		_loft("Knee" + side, [[817,k-14,k+14,376,26],[839,k-49,k+49,377,45],[880,k-60,k+60,380,63],[955,k-59,k+59,363,51],[1082,k-51,k+51,344,48],[1192,k-37,k+37,319,38],[1223,k,k,320,1]], DENIM, 0, 1., 18, false)
		_loft("Knee" + side, [[1040,k-52,k+52,347,47],[1058,k-54,k+54,348,47],[1071,k-49,k+49,345,45],[1172,k-41,k+41,328,42],[1211,k-48,k+48,361,91],[1240,k-53,k+53,390,124],[1265,k-51,k+51,391,127],[1270,k,k,391,1]], RUBBER, 0, .65, 20, false)



func _bump(x: float, y: float, cx: float, cy: float, w: float, h: float) -> float:
	var p := Vector2((x - cx) / w, (y - cy) / h)
	return exp(-p.length_squared())

func _features(x: float, y: float) -> float:
	if actor == 1:
		var ridge := 773. - (y - 236.) * .225
		return 31. - absf(x - ridge) * .47 - _bump(x, y, 776, 250, 46, 9) * 15.
	var nose: Vector2 = [Vector2(293,222), Vector2.ZERO, Vector2(1283,313), Vector2(1805,247)][actor]
	var dx := x - nose.x
	var dy := y - nose.y
	var bridge := _bump(dx, dy, 1, -14, 10, 26) * 14.
	var tip := _bump(dx, dy, 0, 0, 12, 10) * 14.
	var brow := _bump(dx, dy, -5, -34, 49, 9) * 8.
	var sockets := _bump(dx, dy, -25, -20, 16, 9) + _bump(dx, dy, 25, -16, 16, 10)
	var cheeks := _bump(dx, dy, -32, 1, 19, 14) + _bump(dx, dy, 21, 7, 14, 10)
	var lips := _bump(dx, dy, -5, 25, 23, 8) * 7.
	return bridge + tip + brow - sockets * 8. + cheeks * 5. + lips

func _courier() -> void:
	_body_bones([252,346,35], [259,222,48], [286,246],
		[108,384,4, 63,564,183, 208,571,369], [378,384,-27, 426,564,107, 345,595,209])
	_bone("Tankard", "Hand.R", 301, 545, 337)
	# Leather pressure jacket, tall unzipped collar and neck.
	_loft("Chest", [[270,183,281,-22,40],[277,159,319,-26,86],[289,149,356,-33,115],
		[304,154,391,-27,105],[323,134,369,0,99],[343,77,409,0,104],
		[370,74,397,12,125],[426,92,410,22,130],[496,95,404,33,149],
		[547,103,391,36,133],[620,99,370,22,114],[746,104,372,5,102],[799,144,331,2,84]], coat, 0, .72)
	_loft("Neck", [[225,228,278,54,34],[270,204,305,48,74],[289,204,293,59,71],
		[328,204,295,53,70],[365,224,311,58,75],[405,272,304,85,52]], skin)
	# Facial loft includes ear, temple and under-chin contours.
	_loft("Head", [[123,245,259,30,5],[127,222,276,24,40],[135,205,296,19,63],
		[147,185,309,19,82],[160,181,321,23,95],[172,179,329,28,101],[184,178,332,32,101],
		[193,180,333,39,98],[200,181,332,41,97],[206,179,330,42,96],[212,183,331,44,95],
		[219,187,331,46,95],[225,189,330,48,96],[231,191,330,51,94],[242,193,328,58,88],
		[251,199,326,68,80],[260,205,322,77,70],[268,212,318,84,66],[278,226,314,90,59],
		[285,245,310,97,48],[292,276,299,118,18],[293,286,287,131,1]], skin, FACE, .85, 68)
	_loft("Head", [[117,251,252,19,1],[119,234,268,17,23],[122,216,287,12,49],
		[136,199,304,3,62],[156,163,308,-3,86],[191,140,269,-29,99],
		[226,129,225,-47,79],[258,120,215,-49,65],[286,115,211,-58,58],[322,106,179,-71,47],[330,121,154,-72,19]], hair)
	for i in 5:
		var x := 118 + i * 14
		_tube("Head", [[249+i*9,125+i*2,50,6],[219+i*7,134+i*6,54,11],[185+i*10,160+i*4,58,10],
			[159+i*13,202+i*3,51,11],[x+23,245,22,11],[x,277,11,11],[x-4,311,-6,9],[x-14,325,-21,2]], hair)
	# Braids trail down the back of the jacket. Anchor each upper end in
	# the hairline, with the hanging weight resting against the shoulders.
	for i in 7:
		var x := 152 + 19 * i
		var end := 461 + i % 3 * 29
		var braid := [[226+i*5,153,-43,5],[x+18,180,-90,13],[x+6,222,-121,13],
			[x,255,-135,12],[x+4,295,-146,11],[x-4,341,-151,11],[x-5,392,-153,11],
			[x+2,443,-145,10],[x+7,end,-144,8],[x+5,end+8,-142,1]]
		_tube("Head", braid, hair, PLAIT, 1., 12, "Chest")
		if i % 2 == 0 and not local_cast:
			_tube("Chest", [[x-5,380,-153,12],[x-5,388,-153,12]], BRASS, METAL, 1., 12, "", false)
	_tube("Head", [[204,242,100,1],[198,252,106,2.1],[197,260,108,2.4],[202,269,106,2.5],[209,267,103,2.2],[208,252,103,1]], BRASS, METAL, 1., 10)
	_tube("Arm.R", [[135,359,11,20],[93,388,35,65],[73,432,62,74],[52,468,92,66],
		[45,499,132,74],[53,540,164,78],[58,563,189,73],[66,575,227,49]], coat, 0, 1., 28, "Elbow.R")
	_tube("Arm.L", [[351,370,-18,22],[388,397,-12,54],[402,449,5,58],[409,484,22,54],
		[419,526,57,60],[420,555,96,60],[411,571,128,53],[396,591,156,29]], coat, 0, .93, 26, "Elbow.L")
	_tube("Elbow.L", [[451,567,115,19],[418,580,132,43],[384,593,172,36],[365,597,198,41],[339,601,221,28],[325,601,237,17]], RUBBER, 0, 1., 22, "Hand.L")
	_loft("Hand.L", [[574,324,349,234,11],[585,291,364,247,20],[602,289,366,248,26],
		[614,306,356,245,22],[619,321,351,244,13]], RUBBER, 8, .83, 20)
	for i in 4:
		var y := 581 + i * 10
		_tube("Hand.L", [[328,y+1,247,4],[313,y,266,9],[293,y+3,276,8],[277+i*2,y+7,274,7],[262+i*3,y+10,268,4]], RUBBER, 8, 1., 16)
		_tube("Hand.L", [[294,y-2,281,1],[290,y+3,282,1.5],[288,y+8,278,1]], BRASS, METAL, .8, 8, "", false)
	_tube("Elbow.R", [[21,562,182,19],[42,568,221,54],[65,582,244,45],[119,587,275,39],[151,588,313,38],
		[174,587,333,43],[199,582,352,42],[229,574,373,46],[247,566,384,31]], RUBBER, 0, .96, 28)
	_loft("Tankard", [[455,282,312,337,18],[460,263,327,337,32],[469,265,325,337,31],[474,256,339,337,43],
		[479,251,345,337,47],[493,251,345,337,47],[495,246,347,337,51],[500,247,347,337,51],
		[503,255,344,337,45],[609,259,342,337,42],[613,256,344,337,45],[620,258,343,337,43],[622,297,305,337,4]], STEEL, METAL, 1., 48)
	_tube("Tankard", [[253,482,332,5],[245,484,335,4],[245,513,336,4],[251,518,335,4]], BRASS, METAL)
	if voyager_seats:
		_outrider_grip()
		return
	_loft("Hand.R", [[517,253,271,385,7],[533,239,284,389,18],[551,214,262,389,24],
		[587,209,267,387,28],[607,223,273,385,22],[618,238,253,383,6]], RUBBER)
	for i in 4:
		var y := [526,549,573,597][i] as int
		var x := [313,327,324,300][i] as int
		_tube("Hand.R", [[232,y+17,392,5],[247,y+5,401,13],[269,y,403,13],[x-12,y+2,402,11],[x,y+5,396,8],[x+2,y+6,393,2]], skin, 0, .96, 12)
	_tube("Hand.R", [[237,539,374,4],[236,515,361,13],[244,497,345,11],[259,486,343,6]], RUBBER, 0, .94, 12)

func _outrider_grip() -> void:
	# The thumb wraps behind the flask. The palm tapers diagonally from
	# the heel to a different metacarpal height for each curled finger.
	_loft("Hand.R", [[512,246,252,365,4],[519,232,263,369,13],[531,220,269,373,21],
		[545,210,268,373,25],[557,202,264,374,26],[572,199,259,374,24],
		[585,205,253,373,21],[596,217,244,372,15],[602,224,238,371,6]], RUBBER, 0, .87, 32)
	_tube("Hand.R", [[210,567,353,14],[220,543,346,19],[229,527,334,16],[239,518,319,14],
		[250,514,305,12],[264,514,294,11],[271,518,291,7],[274,520,290,2]], RUBBER, 0, .87, 20)
	# Knuckle, first bend, distal bend and pad. The finger fan compresses
	# towards the little finger, which braces under the lower knuckle.
	for arc: Array in [
		[[225,542,379,13],[241,530,383,15],[256,521,380,13],[270,517,386,12],
		 [279,517,391,12],[289,519,392,9],[303,524,391,9],[314,530,386,8],[318,533,384,4]],
		[[216,560,380,13],[234,551,388,16],[253,545,384,14],[269,541,387,12],
		 [282,542,393,12],[297,546,391,10],[312,550,390,10],[325,556,382,9],[330,559,378,4]],
		[[214,573,377,12],[230,573,386,14],[248,569,385,13],[267,566,385,12],
		 [278,565,391,11],[293,567,391,9],[307,570,390,9],[319,576,385,8],[323,578,382,3]],
		[[215,581,376,10],[230,588,382,12],[244,590,381,11],[258,588,380,10],
		 [268,586,383,10],[281,587,387,8],[292,590,389,8],[302,595,388,7],[305,597,387,3]]]:
		var finger := []
		for j in arc.size()-1:
			var p: Array = arc[j]
			var q: Array = arc[j+1]
			finger.append(p)
			finger.append([(p[0]+q[0])*.5, (p[1]+q[1])*.5, (p[2]+q[2])*.5,
				(p[3]+q[3])*.5 * (.86 if j in [3, 5] else .99)])
		finger.append(arc.back())
		_tube("Hand.R", finger, RUBBER, 15, .92, 24, "", false)

func _fence() -> void:
	_body_bones([755,347,55], [764,234,97], [759,282],
		[594,383,21, 552,577,214, 689,518,341], [866,379,3, 903,572,146, 842,373,240])
	_bone("Case", "Seat", 754, 598, 320)
	_bone("Knuckles", "Hand.R", 758, 513, 395)
	for i in 4:
		var x := 729 + i * 14
		_bone("Finger%d" % i, "Knuckles", x, 513, 396)
		_bone("Tip%d" % i, "Finger%d" % i, x + 22, 547 - i * 2, 410)
	_loft("Chest", [[272,683,837,6,56],[307,634,841,2,97],[326,601,859,0,111],
		[348,587,894,8,132],[374,558,921,21,128],[424,551,926,21,145],[479,536,926,21,133],
		[548,526,938,13,131],[613,499,950,7,143],[754,546,920,1,108],[811,553,884,0,98]], coat, 0, .79)
	_loft("Head", [[141,768,773,73,9],[144,751,785,67,31],[152,732,811,65,58],[166,719,823,64,73],
		[193,702,835,69,93],[219,680,841,77,107],[254,660,856,80,105],[286,647,866,79,107],
		[313,632,870,70,105],[345,636,862,47,112],[375,657,825,33,112],[393,682,775,31,71],[395,750,751,44,1]], coat, 0, .83, 48)
	_loft("Head", [[196,765,792,108,33],[204,741,813,110,56],[220,727,821,118,66],
		[236,717,831,122,65],[246,716,827,126,64],[253,718,824,128,64],[263,717,821,129,63],
		[278,717,815,132,64],[290,721,807,135,61],[312,738,787,137,49],[326,750,768,136,40],[346,747,764,135,16]], STEEL, FACE, .72, 44)
	_tube("Arm.R", [[619,350,14,27],[587,391,47,64],[565,437,79,56],[560,485,114,55],[538,524,145,56],
		[524,578,185,64],[542,593,210,51],[561,591,230,35]], coat, 0, 1.1, 24, "Elbow.R")
	_tube("Arm.L", [[839,348,-5,15],[875,378,11,61],[892,414,25,55],[901,480,68,51],[922,526,93,43],[925,574,127,58],[915,596,147,38]], coat, 0, 1.1, 24, "Elbow.L")
	_tube("Elbow.L", [[909,593,126,20],[888,561,133,60],[879,499,170,51],[880,459,197,45],
		[861,408,229,39],[846,377,246,32],[843,362,260,24]], RUBBER, 0, .94, 22)
	if not voyager_seats:
		_tube("Hand.L", [[855,374,242,7],[835,352,262,21],[806,344,269,27],[784,336,282,21],[767,338,289,11]], skin)
		for i in 3:
			_tube("Hand.L", [[794+i*5,329+i*5,285,3],[778+i*4,325+i*10,291,8],[760+i*6,333+i*9,297,7],
				[749+i*10,346+i*8,298,6],[742+i*13,352+i*12,295,3]], skin, 0, 1., 12)
	_tube("Elbow.R", [[503,585,201,15],[538,574,218,52],[568,557,236,61],[603,536,259,52],[641,529,283,46],
		[675,515,315,42],[698,513,343,32],[715,514,353,15]], RUBBER, 0, 1.05, 24)
	# Squared waterproof lockbox. Separate latch and finger bones leave the
	# case on the table when the courier drums a rhythm into its lid.
	_loft("Case", [[548,658,834,322,54],[552,647,858,322,66],[564,637,870,322,73],
		[581,637,871,322,75],[586,637,870,322,75],[594,640,872,322,73],[616,643,866,322,70],
		[623,651,857,322,64],[625,685,822,322,54]], RUBBER, METAL, .3, 36)
	if voyager_seats:
		_xylar_grip()
		return
	_tube("Hand.R", [[678,520,333,11],[701,511,356,29],[728,514,376,29],[754,525,383,21],[766,536,388,12]], skin)
	for i in 4:
		var x := 729 + i * 14
		_tube("Finger%d" % i, [[x-9,513-i*3,389,5],[x,513,396,12],[x+14,530-i*3,400,11],
			[x+24,550-i*2,410,11],[x+25,573-i*4,414,9],[x+22,581-i*5,411,5],
			[x+20,583-i*5,408,2]], skin, METAL, 1., 16, "Tip%d" % i)

func _xylar_grip() -> void:
	# Opposing digit behind the transponder; two claw tips close over its edge.
	_tube("Hand.L", [[858,385,232,15],[842,373,242,30],[811,352,252,31],[790,349,263,20],[775,354,270,9]], INK)
	_tube("Hand.L", [[816,366,244,15],[787,390,243,12],[746,392,263,9],[731,383,272,4]], INK)
	for i in 3:
		var x := 736 + 17*i
		_tube("Hand.L", [[817,341+i*5,250,11],[798,324+8*i,263,12],[x+12,316+11*i,281,8],
			[x,327+10*i,297,7],[x+3,341+8*i,303,5]], INK)
		_tube("Hand.L", [[x,332+10*i,300,6],[x+3,342+8*i,305,5],[x+8,350+7*i,301,.6]], INK, METAL)
	_tube("Hand.R", [[675,524,321,17],[690,519,343,26],[711,517,362,29],
		[726,520,369,27],[745,523,372,22],[763,529,373,10]], INK)
	for i in 4:
		var x := 695 + i*21
		var end: int = [570,585,579,564][i]
		var joint := "Finger%d" % i
		var spread := (i-1)*4
		_tube(joint, [[696+i*14,515,355,9],[x,517+i*2,370,14],[x+4,521+i*3,382,13],
			[x+10+spread,531+i*2,390,9],[x+12+spread,540+i*2,398,11],[x+11+spread,end-15,403,7]],
			INK, 0, .91, 16, "Tip%d" % i)
		_tube("Tip%d" % i, [[x+11+spread,end-18,403,8],[x+8+spread,end-9,404,6],
			[x+3+spread,end-3,401,4],[x-2+spread,end,395,.6]], INK, METAL)

func _miner() -> void:
	_body_bones([1226,350,96], [1263,273,146], [1270,338],
		[1106,376,43, 1057,552,209, 1196,467,329], [1351,400,-15, 1450,545,99, 1390,538,294])
	_bone("Loupe", "Head", 1281, 217, 231)
	_bone("Probe", "Hand.R", 1267, 411, 383)
	_bone("Geode", "Hand.L", 1333, 466, 354)
	_loft("Chest", [[257,1164,1189,59,51],[271,1125,1200,55,86],[295,1092,1250,54,102],[310,1074,1300,49,122],
		[333,1050,1343,45,147],[357,1032,1376,48,155],[404,1029,1413,53,148],[465,1035,1426,55,149],
		[544,1022,1427,45,157],[613,1031,1429,26,139],[750,1061,1397,1,106],[811,1089,1390,5,88]], coat, 0, .83)
	_loft("Neck", [[244,1196,1263,106,64],[298,1158,1287,120,93],[354,1173,1298,117,79],[402,1210,1283,122,76]], skin)
	_loft("Head", [[166,1263,1272,103,12],[176,1222,1300,94,51],[196,1183,1319,79,76],
		[224,1164,1328,68,95],[249,1156,1322,61,111],[269,1157,1317,68,105],
		[293,1166,1317,78,102],[309,1182,1311,84,81],[334,1213,1295,102,55],
		[346,1239,1261,116,9]], hair, 0, .98, 40)
	_loft("Head", [[160,1271,1272,128,3],[166,1243,1305,117,46],[177,1225,1313,99,71],
		[192,1203,1331,89,87],[204,1183,1349,94,97],[229,1172,1352,111,99],[243,1166,1357,128,101],
		[258,1154,1353,134,107],[267,1149,1351,141,108],[274,1145,1349,146,113],[283,1145,1345,149,111],
		[292,1149,1346,155,109],[299,1154,1347,162,103],[307,1162,1344,167,100],[315,1167,1343,174,97],
		[324,1168,1337,179,97],[331,1172,1329,184,95],[339,1179,1321,193,91],[350,1187,1328,200,88],
		[362,1198,1325,209,84],[380,1215,1316,226,75],[395,1239,1307,233,53],[403,1276,1300,245,34],[405,1288,1289,245,4]], hair, FACE, .78, 72)
	for k in 7:
		_tube("Head", [[1230+k*6,183-k*2,112,5],[1199+k*7,203-k*3,137,8],
			[1178+k*6,223-k*2,146,8],[1165+k*6,248,150,8],[1150+k*7,265,143,6],[1154+k*5,293,145,2]], hair, 0, .81, 8)
	# Loose locks break the hair silhouette above and behind the goggles.
	for k in 10:
		var x := 1191 + k * 14
		var y := roundi(162. + pow(absf((x - 1267.) / 76.), 1.45) * 34.)
		_tube("Head", [[x+9,y+29,151,2],[x+8,y+10,147,8],[x-3,y+3,142,6],
			[x-7,y-5-(k%3)*2,136,2.5],[x-1,y-13,132,.7]], hair, 0, .8, 10)
	for k in 5:
		var y := 250 + k * 15
		_tube("Head", [[1324,y-26,173,3],[1341,y-10,139,12],[1352,y+6,125,8],
			[1356,y+12,122,3],[1364,y+15,120,.6]], hair, 0, .8, 10)
	# Temple and beard curls overlap the contour as he turns toward a guest.
	for i in 6:
		var x := 1346 - i * 4
		var y := 247 + i * 14
		_tube("Head", [[x-4,y,166,3],[x+3,y+6,163,9],[x+6,y+14,145,8],
			[x+2,y+23,149,7],[x-7,y+29,156,4],[x-9,y+32,160,1]], hair, 0, .72, 12)
	# Leather flight goggles have independent metal rims and convex lenses.
	_tube("Loupe", [[1171,240,149,5],[1214,218,198,18],[1261,197,225,24],[1300,209,230,21],
		[1336,232,208,17],[1354,252,190,9]], RUBBER, 0, .73, 18)
	for g: Array in [[1261,207,33,26,234],[1346,233,20,29,218]]:
		var sections := []
		for k in 15:
			var a := k * PI / 14.
			sections.append([g[1] - g[3] * cos(a), g[0] - g[2] * sin(a), g[0] + g[2] * sin(a), g[4], sin(a)*19.])
		_loft("Loupe", sections, BRASS, GLASS, 1., 24)
	_tube("Arm.R", [[1101,350,46,24],[1065,382,66,65],[1050,415,93,69],[1041,474,137,68],
		[1037,494,168,61],[1042,549,206,69],[1062,562,247,65],[1084,561,254,46]], coat, 0, 1., 28, "Elbow.R")
	_tube("Arm.L", [[1343,373,6,23],[1381,396,24,42],[1408,446,58,47],[1434,487,87,48],
		[1451,525,121,60],[1457,552,155,57],[1444,569,180,47],[1421,584,190,30]], coat, 0, 1., 26, "Elbow.L")
	_tube("Elbow.R", [[1022,566,226,28],[1053,556,247,61],[1086,524,269,60],[1117,514,287,52],
		[1146,506,303,44],[1182,479,323,40],[1208,453,343,42],[1222,435,361,31]], skin, 0, 1., 24)
	_tube("Elbow.L", [[1483,548,144,31],[1464,550,177,66],[1438,551,205,57],[1407,550,264,44],[1386,538,298,42],[1366,531,306,29]], coat, 0, 1., 24)
	if voyager_seats:
		_roll_call_gloves()
		return
	_tube("Hand.R", [[1188,460,345,15],[1216,449,363,41],[1234,421,375,38],[1253,410,385,26],[1265,415,387,12]], skin)
	_tube("Probe", [[1226,375,387,1],[1230,378,387,4],[1234,380,386,3],[1319,453,382,2.6],[1324,458,381,.8]], STEEL, METAL, 1., 12)
	for i in 4:
		var x := 1297 - i * 7
		var y := 404 + i * 14
		_tube("Hand.R", [[x-67,y+4,379,4],[x-49,y-3,394,12],[x-28,y-5,401,10],
			[x-8,y+4,402,11],[x,y+13,396,7],[x-3,y+20,391,3]], skin, 0, 1., 12)
	_tube("Hand.L", [[1406,545,299,15],[1383,533,321,37],[1353,516,341,44],
		[1332,512,349,34],[1308,517,355,13]], skin)
	_loft("Geode", [[408,1360,1367,348,7],[414,1348,1374,352,17],[428,1336,1381,353,23],
		[445,1325,1378,354,33],[461,1302,1383,358,37],[479,1289,1380,350,41],[492,1298,1376,347,39],
		[507,1301,1365,341,29],[518,1328,1345,332,11]], "294969", GEM, .68, 9)
	for i in 4:
		var x := 1300 + i * 14
		var y := 502 - i * 5
		_tube("Hand.L", [[x,y,388,4],[x+5,y+7,396,10],[x+24,y+22,401,11],[x+38,y+31,394,10],
			[x+45,y+30,369,6]], skin, 0, .94, 12)

func _roll_call_gloves() -> void:
	_tube("Hand.L", [[1390,538,294,18],[1382,530,326,35],[1350,524,338,34],
		[1326,519,343,29],[1292,514,349,19]], RUBBER, 0, .91, 20)
	_tube("Hand.L", [[1389,534,308,22],[1393,504,325,17],[1392,477,347,13],
		[1384,461,363,11],[1380,455,371,6]], RUBBER)
	for i in 4:
		var x := 1294 + 21*i
		var h := 496 + absi(1-i)*5
		_tube("Hand.L", [[x+9,531,345,10],[x,524,359,13],[x-4,515,379,12],
			[x-5,505,387,10],[x-5,h,384,9],[x-3,h-5,379,4]], RUBBER, 0, .91, 16)
		_tube("Hand.L", [[x-3,519,379,11],[x-5,510,389,9],[x-5,505,390,6]], STEEL, METAL, .45)
	_tube("Hand.R", [[1196,467,329,23],[1209,460,341,30],[1225,449,347,32],
		[1238,446,350,23],[1246,451,352,12]], RUBBER, 0, .87, 20)
	_tube("Hand.R", [[1213,446,339,13],[1233,434,348,13],[1248,433,354,10],
		[1261,434,357,9],[1274,437,359,8],[1282,439,359,7],[1287,440,359,3]], RUBBER, 0, .93, 20)
	_tube("Hand.R", [[1231,426,347,6],[1240,424,352,9],[1251,426,356,5]], STEEL, METAL, .56)
	for i in 3:
		var h := 452 + i*15
		var x := 1247-i*7
		_tube("Hand.R", [[1200,h+4,343,8],[x-22,h-5,360,10],[x-5,h-3,372,10],
			[x,h+2,371,9],[x+4,h+9,360,8],[x-7,h+13,353,6]], RUBBER)
		_tube("Hand.R", [[x-20,h+1,370,5],[x-13,h-1,376,8],[x-4,h,379,5]], STEEL, METAL, .49)
	_tube("Hand.R", [[1193,458,338,29],[1200,452,347,34],[1206,449,355,34]], STEEL, METAL)

func _medic() -> void:
	_body_bones([1764,338,33], [1766,230,75], [1801,268],
		[1648,410,25, 1627,569,162, 1772,575,325], [1879,426,9, 1978,564,129, 1969,569,254])
	_bone("Slate", "Hand.R", 1911, 545, 278)
	_bone("Thumb", "Hand.R", 1838, 547, 352)
	_loft("Chest", [[309,1736,1781,8,62],[327,1707,1814,3,94],[344,1704,1817,6,98],
		[360,1668,1832,5,108],[381,1608,1871,1,114],[410,1597,1912,8,126],[477,1587,1948,25,134],
		[543,1585,1974,18,132],[616,1585,1948,11,122],[718,1633,1931,3,104],[809,1648,1913,4,88]], coat, 0, .81)
	_loft("Neck", [[240,1733,1784,55,48],[295,1718,1812,58,68],[323,1728,1808,60,69],
		[339,1726,1800,60,68],[347,1723,1808,56,65],[386,1734,1824,44,70],[442,1771,1856,72,92]], RUBBER)
	# A flared bob surrounds the jaw; a separately shaped fringe shades the eyes.
	_loft("Head", [[150,1755,1774,14,18],[157,1734,1799,4,63],[173,1709,1820,3,76],
		[195,1698,1844,9,93],[221,1684,1855,6,97],[248,1670,1863,4,99],[275,1664,1868,-4,97],
		[295,1669,1870,-12,92],[306,1678,1868,-16,82],[329,1821,1865,-14,57],[338,1834,1857,-7,25]], hair, 0, .86)
	_loft("Head", [[152,1758,1777,33,17],[161,1735,1800,26,48],[174,1726,1814,35,73],[189,1720,1831,53,92],
		[201,1718,1839,64,91],[212,1713,1844,70,96],[218,1710,1845,74,96],[224,1708,1847,77,96],
		[231,1707,1848,78,95],[236,1706,1849,79,96],[242,1706,1851,81,97],[251,1706,1850,83,97],
		[261,1711,1848,85,97],[269,1716,1846,90,92],[275,1720,1843,96,86],[286,1728,1839,102,84],
		[296,1745,1835,113,75],[306,1774,1826,129,56],[312,1792,1820,143,38],[314,1806,1807,151,3]], skin, FACE, .76, 68)
	for i in 7:
		var x := 1743 + i * 13
		_tube("Head", [[1755+i*5,156+i*2,110,3],[x,174+i*2,135,11],[x-5,188+i*2,151,9],[x-12,194+i*2,157,2]], hair, 0, .8, 10)
	for i in 6:
		var x := 1669 + i * 11
		_tube("Head", [[1740+i*6,161,93,5],[1712+i*6,190,111,13],[x+22,232,106,13],
			[x+4,259,98,12],[x+9,285,88,12],[x+15,299,78,3]], hair, 0, 1., 10)
	_tube("Arm.R", [[1655,384,15,24],[1629,416,53,53],[1611,468,94,51],[1614,512,118,57],
		[1611,544,151,55],[1618,565,171,58],[1641,576,188,38]], coat, 0, 1., 24, "Elbow.R")
	_tube("Arm.L", [[1855,392,1,14],[1885,433,29,43],[1913,467,76,43],[1937,488,95,35],
		[1961,529,110,37],[1979,569,135,41],[1990,589,152,16]], coat, 0, 1., 22, "Elbow.L")
	_tube("Elbow.R", [[1575,560,160,21],[1610,573,179,47],[1650,566,206,51],
		[1713,577,243,45],[1743,586,280,40],[1765,583,317,35],[1784,580,333,19]], coat, 0, 1., 24)
	_tube("Elbow.L", [[1976,568,129,22],[1982,576,166,41],[1979,571,201,47],[1956,564,248,41],[1930,552,273,21]], RUBBER)
	_loft("Slate", [[429,1968,1993,238,9],[433,1920,1997,241,12],[442,1877,2002,245,15],[455,1862,2000,250,19],
		[512,1841,1978,269,19],[596,1809,1944,292,19],[609,1811,1939,295,19],[615,1812,1889,294,15]], STEEL, METAL, .27, 36)
	if voyager_seats:
		_slate_grip()
		return
	_tube("Hand.R", [[1762,581,313,19],[1790,565,331,33],[1813,558,338,38],[1836,549,349,24],[1854,554,348,11]], skin)
	_tube("Hand.L", [[1976,565,243,18],[1962,566,276,32],[1949,567,304,27]], skin)
	for i in 4:
		var x := 1868 - i * 4
		var y := 531 + i * 16
		_tube("Thumb" if i == 0 else "Hand.R", [[1808,y+14,342,5],[1827,y+5,354,11],[x-9,y,356,10],[x+8,y,353,8],[x+13,y+3,347,4]], skin, 0, 1., 12)
		var x2 := 1920 - i * 4
		var y2 := 540 + i * 16
		_tube("Hand.L", [[1971,y2+6,302,5],[1958,y2+1,324,11],[1940,y2-2,334,9],
			[x2+4,y2,335,8],[x2,y2+4,333,2]], skin, 0, 1., 12)

func _slate_grip() -> void:
	_tube("Hand.R", [[1767,578,320,26],[1787,567,315,31],[1804,557,312,33],
		[1820,551,306,22],[1832,554,304,12]], RUBBER, METAL, .77, 22)
	_tube("Hand.L", [[1968,570,254,22],[1968,564,274,31],[1958,556,286,29],[1945,547,297,13]], RUBBER, METAL, .81, 20)
	_tube("Hand.R", [[1796,553,313,14],[1806,541,305,16],[1814,531,294,14],
		[1826,527,294,11],[1832,527,299,8]], RUBBER, METAL, .84, 20)
	_tube("Hand.L", [[1962,557,279,17],[1965,542,283,16],[1967,537,291,13],
		[1961,534,298,9]], RUBBER, METAL, .86, 20)
	for side in [-1,1]:
		var bone := "Hand.L" if side > 0 else "Hand.R"
		for i in 4:
			var y: float = [527.,544.,561.,577.][i] + (6. if side > 0 else 0.)
			var x := (1973. if side > 0 else 1835.) - (y - 527.)*.394
			var z := 274.+(y-527.)*.275
			var reach: float = [33.,46.,39.,23.][i]
			var h: float = [3.,-4.,-6.,-4.][i]
			var finger := [[x+side*19., y+7., z+4., 7.], [x+side*10., y, z+13., 9.],
				[x+side*3., y-2., z+23., 9.], [x-side*9., y, z+30., 8.],
				[x-side*(reach*.76), y+h, z+28., 7.], [x-side*reach,y+h+3.,z+25.,5.],
				[x-side*(reach+3.),y+h+4.,z+23.,2.]]
			_tube("Thumb" if side < 0 and i==0 else bone, finger, skin, 20, .88, 18, "", false)
	_tube("Hand.R", [[1769,577,325,32],[1775,575,322,33],[1784,571,319,33]], RUBBER, METAL, .91, 20)
	_tube("Hand.L", [[1972,571,246,29],[1972,571,256,32],[1970,571,266,30]], RUBBER, METAL, .93, 20)
