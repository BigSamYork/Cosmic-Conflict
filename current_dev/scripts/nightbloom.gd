extends Node3D
## Xylo-Mire's living drydock. A common volume deformation keeps the
## membrane, capillaries and hanging seeds together as the crown breathes.
const Art := preload("res://scripts/industrial_art.gd")
const CHITIN := preload("res://assets/textures/port_chitin.png")
const BARK := Color("#304639")
const JADE := Color("#427a67")
const RIDGE := Color("#84985a")
const MARROW := Color("#582d46")
const ICHOR := Color("#4cffc7")
const POLLEN := Color("#ffc45c")
const SKIN := 0.1
const FILM := 0.4
const VEIN := 0.7
const SEED := 1.0
static var shell: ArrayMesh
static var piers: ArrayMesh
var skin := ShaderMaterial.new()
var lining := ShaderMaterial.new()

func grow(bay: StationHangar, terminal: Node3D) -> void:
	name = "Nightbloom"
	lining.shader = preload("res://shaders/nightbloom_lining.gdshader")
	lining.set_shader_parameter("chitin_map", CHITIN)
	terminal.get_child(0).material_override = lining
	bay.get_node("YardFittings").material_override = lining
	if shell == null:
		var art := Art.new()
		_carapace(art)
		for side: float in [-1, 1]:
			_crown(art, side)
			_roots(art, side)
			_gallery(art, side)
		shell = art.mesh()
	var tissue := MeshInstance3D.new()
	tissue.name = "PortSuperstructure"
	tissue.mesh = shell
	tissue.extra_cull_margin = 36
	tissue.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	skin.shader = preload("res://shaders/nightbloom.gdshader")
	skin.set_shader_parameter("tissue_map", CHITIN)
	tissue.material_override = skin
	add_child(tissue)
	if piers == null:
		piers = _mangroves(bay)
	var grove := MeshInstance3D.new()
	grove.name = "MangrovePiers"
	grove.mesh = piers
	grove.material_override = skin
	grove.set_instance_shader_parameter(&"root_column", true)
	add_child(grove)
	for side: float in [-1, 1]:
		for i in 7:
			var plant := FleetArt.model("xylo_shield_fern" if i % 2 else "xylo_pitchers", "ground")
			plant.position = Vector3(side * 70, -7, 121 - i * 41)
			plant.rotation.y = i * 2.4
			plant.scale = Vector3.ONE * 1.42
			add_child(plant)

func coat_deck(mat: ShaderMaterial) -> void:
	mat.set_shader_parameter("nursery", true)
	mat.set_shader_parameter("chitin_map", CHITIN)

func _coat(part: Node) -> void:
	for metal: MeshInstance3D in part.find_children("*", "MeshInstance3D", true, false):
		if metal.material_override == FleetArt.scenery:
			metal.material_override = skin
			metal.set_instance_shader_parameter(&"grafted", true)

func graft_slip(slip: Node3D) -> void:
	# The underside grows down to the apron. Keep the jacking and cargo
	# contact plane at y=0 so workers and landed ships still touch the pad.
	var cradle := Art.new()
	var bed := Vector3(0, -2.35, 0)
	cradle.oval(bed, Vector3(16, 2.29, 19.5), JADE, SKIN, Basis.IDENTITY, 32, 10)
	cradle.oval(bed + Vector3.DOWN * 1.2, Vector3(14, 2.5, 16), MARROW, SKIN, Basis.IDENTITY, 28, 9)
	for k in 24:
		var angle := k * TAU / 24
		var root := Vector3(14.9 * cos(angle), -1.63, 18.1 * sin(angle))
		var sprout := Basis(Vector3.UP, -angle)
		cradle.oval(root, Vector3(1.54, 1.52, 2.8), RIDGE if k % 3 else JADE, SKIN, sprout)
		cradle.oval(root + sprout.x * 1.14, Vector3(0.58, 0.54, 1.36), ICHOR, SEED, sprout)
	var plinth := cradle.instance(skin)
	plinth.name = "RootCradle"
	slip.add_child(plinth)

func _mangroves(bay: StationHangar) -> ArrayMesh:
	var art := Art.new()
	for side: float in [-1, 1]:
		for slip in bay.REPAIR_SLIPS:
			var bed: Vector3 = slip.pos * Vector3(side, 1, 1)
			for x: float in [-11.02, 11.02]:
				for z: float in [-12.24, 12.24]:
					_prop_root(art, bed + Vector3(x, -1.25, z), 1.58)
		for rack: Vector3 in bay.AFT_RACKS:
			# Upper rack legs stay behind the occupied lower berths.
			var rows := [-0.78, -10.77] if is_equal_approx(rack.y, 2.78) else [-10.2, 10.2]
			for x: float in [-7.06, 7.06]:
				for z: float in rows:
					_prop_root(art, Vector3(side * (rack.x + x), rack.y - 0.83, rack.z + z), 0.96)
		for z: float in bay.Fittings.SUPPORT_Z:
			var crown := Vector3(side * 48, 21.9, z)
			_prop_root(art, crown, 1.14)
			var rail := Vector3(side * 40.5, 21.95, z)
			art.rod(crown, rail, 1.04, JADE, SKIN, 12, 0.76)
			art.rod(crown - Vector3.UP * 6, rail, 0.7, RIDGE, SKIN, 10, 0.51)
	return art.mesh()

func _prop_root(art: IndustrialArt, crown: Vector3, radius: float) -> void:
	# Flare into the floor and fork into a load-bearing crown. Every leg
	# follows a different helix while its two contact points stay fixed.
	var phase := crown.x * 0.59 + crown.z * 0.73
	var foot := Vector3(crown.x, StationHangar.APRON - 0.15, crown.z)
	var away := Vector3(signf(foot.x), 0, 0)
	if absf(foot.x) < 17:
		foot += away * 2.3
	var previous := PackedVector3Array()
	for row in 15:
		var t := row / 14.0
		var turn := phase + 1.85 * t
		var p := foot.lerp(crown, t) + Vector3(sin(turn * 2), 0, cos(turn * 2)) * (radius * 0.74 * sin(PI * t))
		var girth := radius * (0.62 + 0.94 * pow(1.0 - t, 4) + 0.71 * pow(t, 5))
		if row % 2 == 1:
			var bulb := maxf(radius * 0.83, girth * 1.11)
			var rise := minf((crown.y - foot.y) / 14.0, bulb * 1.5)
			art.oval(p, Vector3(bulb, rise, bulb), Color("#46ffa7"), SEED, Basis.IDENTITY, 12, 7)
		var points := PackedVector3Array()
		for j in 16:
			var a := turn + j * TAU / 16
			var lobe := 1.0 + 0.19 * cos(4 * a - 4 * turn) + 0.09 * sin(3 * a)
			points.append(p + Vector3(cos(a), 0, sin(a)) * (girth * lobe))
		if row > 0:
			for j in 16:
				var k := (j + 1) % 16
				var shade := BARK.lerp(JADE, 0.31 + 0.28 * cos(j * PI / 2) + t * 0.33)
				art.panel(previous[j], points[j], points[k], previous[k], shade, SKIN)
				if j % 8 == 0:
					art.rod(previous[j], points[j], radius * 0.105, ICHOR, VEIN, 6)
		previous = points
	for i in 4:
		var a := phase + i * PI * 0.5
		var radial := Vector3(cos(a), 0, sin(a))
		var toe := foot + radial * 3.1 * radius
		art.rod(foot + Vector3.UP * 3.2 * radius, toe, radius * 0.72, JADE, SKIN, 9, 0.24)
		var fork := crown + radial * 1.89 * radius
		art.rod(crown - Vector3.UP * 4.6 * radius, fork, radius * 0.56, BARK, SKIN, 9, 0.39)
		art.oval(fork, Vector3(0.72, 0.41, 0.72) * radius, RIDGE, SKIN, Basis.IDENTITY, 8, 5)

func graft_bridge(bridge: Node3D, trolley: Node3D, hook: Node3D) -> void:
	_coat(bridge)
	var vines := Art.new()
	for side: float in [-1, 1]:
		for edge: float in [-1, 1]:
			var root := Vector3(side * 40.5, -0.35, edge * 3.2)
			_tendril(vines, root, Vector3(side * 31, 3.6, edge * 3.5),
				Vector3(side * 16, -3.4, edge * 3.6), Vector3(-side * 7, 0, edge * 3.2), 1.8, JADE)
			for k in 8:
				var bud := Vector3(side * (4 + k * 4.8), -1.35 + sin(k * 0.8), edge * 3)
				vines.oval(bud, Vector3(2.53, 1.22, 1.42), RIDGE, SKIN)
				vines.oval(bud + Vector3.DOWN, Vector3(1.45, 0.37, 0.72), ICHOR, SEED)
	bridge.add_child(vines.instance(skin))
	var joint := Art.new()
	joint.oval(Vector3.UP * 0.8, Vector3(3.8, 1.8, 3.2), MARROW, SKIN)
	for i in 8:
		var angle := TAU * i / 8
		var knot := Vector3(cos(angle) * 3.2, 0.62, sin(angle) * 2.6)
		joint.oval(knot, Vector3(0.71, 1.1, 0.71), JADE, SKIN)
		joint.oval(knot + Vector3.UP, Vector3.ONE * 0.4, XyloArt.ACID, SEED)
	trolley.add_child(joint.instance(skin))
	_gripper(hook)

func _gripper(head: Node3D) -> void:
	var hand := Art.new()
	for side: float in [-1, 1]:
		var root := Vector3(side * 0.86, 0.23, 0)
		hand.oval(root, Vector3(0.55, 0.39, 0.66), RIDGE, SKIN)
		hand.oval(root + Vector3.BACK * 0.6, Vector3(0.28, 0.2, 0.19), ICHOR, SEED)
	head.add_child(hand.instance(skin))

func graft_hoist(hoist: Node3D) -> void:
	_coat(hoist)
	_gripper(hoist.get_node("PickupHead"))

func _carapace(art: IndustrialArt) -> void:
	# Overlapping scutes wrap the pressure hull; nothing grows through the
	# working deck (y = -25..42) or the open pier.
	for i in 8:
		var z := 201.0 - i * 54
		var fullness := sin((i + 0.65) * PI / 8.5)
		var plate := BARK.lerp(JADE, 0.3 + 0.6 * fullness)
		art.oval(Vector3(0, 86 + fullness * 19, z), Vector3(125 + 43 * fullness, 43 + 19 * fullness, 74), plate, SKIN, Basis.IDENTITY, 34, 15)
		art.oval(Vector3(0, -69 - fullness * 14, z), Vector3(128 + 33 * fullness, 39 + 15 * fullness, 73), MARROW.lerp(BARK, fullness), SKIN, Basis.IDENTITY, 32, 14)
		for side: float in [-1, 1]:
			var at := Vector3(side * (130 + 21 * fullness), 7, z)
			art.oval(at, Vector3(42 + 16 * fullness, 99 + 19 * fullness, 68), plate, SKIN, Basis(Vector3.UP, side * 0.34), 28, 14)
			var cheek := at + Vector3(side * (39 + fullness * 13), 6, 7)
			art.oval(cheek, Vector3(15, 74, 19), RIDGE, SKIN, Basis(Vector3.RIGHT, -0.36), 16, 11)
			for j in 6:
				var bulb := cheek + Vector3(side * (10 + 4 * sin(j * 0.6)), -44 + 17 * j, 15 - j * 5)
				art.oval(bulb, Vector3(4, 6, 4), ICHOR, SEED)
	art.oval(Vector3(0, 5, -254), Vector3(149, 107, 91), BARK, SKIN, Basis.IDENTITY, 32, 16)
	for side: float in [-1, 1]:
		# The mandibles sweep out from the apron, never across the runway.
		_tendril(art, Vector3(side * 137, -11, 173), Vector3(side * 196, -135, 223),
			Vector3(side * 77, -126, 337), Vector3(side * 59, -35, 318), 24, RIDGE)
		_tendril(art, Vector3(side * 92, 91, 190), Vector3(side * 149, 183, 249),
			Vector3(side * 240, 197, 172), Vector3(side * 225, 248, 149), 10, JADE)
		art.oval(Vector3(side * 225, 248, 149), Vector3(7, 14, 8), XyloArt.ACID, SEED)
		for j in 5:
			var eye := Vector3(side * (52 + j * 18), 86 - j * j * 1.7, 259 - j * 2.0)
			var radius := 15.0 - j * 1.7
			art.oval(eye, Vector3(1.27, 1.53, 1.4) * radius, MARROW, SKIN, Basis.IDENTITY, 20, 10)
			art.oval(eye + Vector3.BACK * radius, Vector3(0.84, 1.19, 0.84) * radius, POLLEN, SEED, Basis.IDENTITY, 18, 10)
		for j in 8:
			var rib := Vector3(side * (88 + 1.8 * sin(j)), 3, 247 - j * 13)
			art.oval(rib, Vector3(12, 34, 10), JADE, SKIN)
			art.oval(rib + Vector3(-side * 11, 0, 1), Vector3(2, 17, 3), ICHOR, SEED)

func _tendril(art: IndustrialArt, a: Vector3, b: Vector3, c: Vector3, d: Vector3, radius: float, tint: Color) -> void:
	var old := a
	var width := radius
	for i in range(1, 22):
		var t := i / 21.0
		var next := a.bezier_interpolate(b, c, d, t)
		var r := radius * (1.0 - 0.97 * t) * (1.0 + 0.12 * sin(11.0 * PI * t))
		var overlap := old.direction_to(next) * width * 0.13
		art.rod(old - overlap, next + overlap, width, tint.lerp(RIDGE, t * 0.58), SKIN, 10, r)
		if i % 3 == 0:
			art.oval(next, Vector3.ONE * r * 1.09, tint, SKIN)
			art.oval(next + Vector3.BACK * r, Vector3.ONE * (1.1 + r * 0.29), ICHOR, SEED)
		old = next
		width = r

func _blade(t: float, across: float, side: float, lobe: int) -> Vector3:
	var angle := 0.93 - lobe * 0.45
	var reach := (288.0 + 46.0 * sin(lobe * 1.95)) * t
	var fold := sin(t * PI)
	var width := (5 + 52 * pow(maxf(0, fold), 0.73)) * (1 - 0.73 * t * t)
	var u := width * across
	var x := 135 + reach * cos(angle) - sin(angle) * u
	var y := 89 - lobe * 42 + reach * sin(angle) + cos(angle) * u + fold * 41
	var z := 27 - lobe * 34 - 158 * t + fold * (68 - 24 * absf(across)) + u * 0.32
	return Vector3(side * x, y, z)

func _crown(art: IndustrialArt, side: float) -> void:
	# Four folded, back-swept fronds on each side, like the shield ferns
	# below. Sample the same surface for the veins and their raised rims.
	for lobe in 4:
		for i in 22:
			var t := i / 22.0
			var next := (i + 1) / 22.0
			for k in range(-6, 6):
				var u := k / 6.0
				var v := (k + 1) / 6.0
				var a := _blade(t, u, side, lobe)
				var b := _blade(next, u, side, lobe)
				var c := _blade(next, v, side, lobe)
				var d := _blade(t, v, side, lobe)
				var leaf := JADE.lerp(Color("#86c06b"), t * 0.65).lerp(MARROW, absf(u) * 0.72)
				var normal := (b - a).cross(d - a).normalized()
				art.panel(a, b, c, d, leaf, FILM, -normal if normal.z < 0 else normal)
				if k in [-6, 0, 5]:
					var start := d if k == 5 else a
					var end := c if k == 5 else b
					var r := (6.4 if k == 0 else 3.6) * (1.0 - 0.78 * t)
					art.rod(start, end, r, RIDGE, SKIN, 8)
					art.rod(start + Vector3.BACK * r, end + Vector3.BACK * r, 0.9, ICHOR, VEIN, 5)
				if (i + lobe) % 4 == 1:
					art.rod(a, d, 1.0, BARK, SKIN, 5)
			if i % 3 == 1:
				art.oval(_blade(t, 0, side, lobe) + Vector3.BACK * 5, Vector3.ONE * 3.5, XyloArt.ACID, SEED)

func _roots(art: IndustrialArt, side: float) -> void:
	for i in 8:
		var foot := Vector3(side * (61 + 14 * i), -69, 168 - i * 43)
		var tip := Vector3(side * (117 + i * 18 + 38 * sin(i * 2.8)), -242 - 64 * sin(i * 1.81), foot.z - 142)
		_tendril(art, foot, foot + Vector3(side * 121, -102, 31), tip + Vector3(-side * 83, 62, 24), tip, 10 + i % 3 * 3, BARK)
		art.oval(tip, Vector3(5, 11, 5), POLLEN if i % 3 == 0 else ICHOR, SEED)

func _gallery(art: IndustrialArt, side: float) -> void:
	for k in 31:
		var foot := Vector3(side * 13.7, -25.18, -135 + k * 12.3)
		art.oval(foot, Vector3(1.2, 0.71, 6.4), JADE, SKIN)
		art.oval(foot + Vector3.UP * 0.61, Vector3(0.4, 0.22, 2.41), ICHOR, SEED)
	for i in 7:
		var z := 121.0 - i * 41
		var foot := Vector3(side * 73, -22, z)
		_tendril(art, foot, Vector3(side * 66, 20, z + 9), Vector3(side * 72, 38, z - 8), Vector3(side * 10, 38, z), 5.6, JADE)
		art.oval(Vector3(side * 70, -9, z), Vector3(9, 3, 18), BARK, SKIN)
		for k in 5:
			var seed_at := Vector3(side * (68 - k * 6), 29 + k * 1.68, z)
			art.oval(seed_at, Vector3(1.7, 3.1, 1.7), ICHOR if k % 2 == 0 else XyloArt.ACID, SEED)
