extends RefCounted
## The cities share approach dimensions, not a hull. Each has one batch of
## local surfaces and a small number of independently driven assemblies.
const Art := preload("res://scripts/industrial_art.gd")
const IRON := Art.IRON
const DARK := Art.SEAL
const STEEL := Art.ALLOY
const LIGHT := Art.LIGHT
const GOLD := Color("#ca9043")
const COPPER := Color("#a35b3c")
const NAVY := Color("#1e3e57")
const PLUM := Color("#493057")
const ICE := Color("#a2e5fb")
const EMBER := Color("#ff7434")
const SAND := Color("#cda573")
const WATER := Color("#177bac")
const NEON := Color("#ff56c7")
const CYAN := Color("#59e5fd")
const SIDES := [-1.0, 1.0]
var world: String
const STRATA := preload("res://assets/textures/port_strata.png")
var surface := ShaderMaterial.new()
var moving: Array[Node3D] = []

func _init(sector: String) -> void:
	world = sector
	surface.shader = preload("res://shaders/rescue_yard.gdshader")
	surface.set_shader_parameter("strata", STRATA)
	surface.set_shader_parameter("cells", preload("res://assets/textures/port_chitin.png"))
	surface.set_shader_parameter("biome", SectorCatalog.AVAILABLE.find(world))

func coat_deck(mat: ShaderMaterial) -> void:
	mat.set_shader_parameter("yard", SectorCatalog.AVAILABLE.find(world))
	mat.set_shader_parameter("chitin_map", STRATA)

func build(bay: StationHangar, hull: IndustrialArt) -> void:
	var skin := Art.new()
	match world:
		"ignis": _caldera(bay, hull, skin)
		"cryo": _rime(bay, hull, skin)
		"vespera": _skyline(bay, hull, skin)
		"thalassa": _tideglass(bay, hull, skin)
		"kharon": _meridian(bay, hull, skin)
	_gallery(bay, hull, skin)
	var district := skin.instance(surface)
	district.name = "Habitat"
	bay.add_child(district)

func _landmark(bay: Node3D, model: String, foot: Vector3, scale: float) -> void:
	var asset := FleetArt.model(model, "ground")
	asset.position = foot
	asset.scale = Vector3.ONE * scale
	bay.add_child(asset)

func _rotor(bay: StationHangar, kit: IndustrialArt, at: Vector3) -> void:
	var drive := kit.instance()
	drive.position = at
	bay.add_child(drive)
	moving.append(drive)

func advance(age: float, reduced: bool) -> void:
	var clock := 0.0 if reduced else age
	surface.set_shader_parameter(&"clock", clock)
	for i in moving.size():
		var drive := moving[i]
		var sign_i := -1.0 if i % 2 else 1.0
		match world:
			"ignis": drive.rotation.z = sign_i * clock * 0.24
			"cryo": drive.rotation.y = clock * 0.32 * sign_i
			"vespera": drive.position.x = sign_i * 240 * sin(clock * 0.28 + i * 0.7)
			"thalassa": drive.rotation.z = sign_i * clock * 0.53
			"kharon":
				drive.rotation.y = clock * 0.33
				drive.position.y = 252 + 5 * sin(clock * 0.79)

func _caldera(bay: StationHangar, hull: IndustrialArt, skin: IndustrialArt) -> void:
	# Split foundry. Hot metal runs in sealed channels from the two
	# crucibles to a bank of casting drums below the berth.
	hull.box(Vector3(0, -61, -16), Vector3(466, 65, 330), DARK, 17)
	for side: float in SIDES:
		var x := 187.0 * side
		var core := Vector3(x, 0, -6)
		skin.rod(core + Vector3.DOWN * 167, core + Vector3.UP * 118, 68, COPPER, Art.PAINT, 16, 92)
		for tier in 6:
			var base := core + Vector3.UP * (tier * 42 - 120)
			hull.rod(base, base + Vector3.UP * 13, 85 + tier * 3, IRON, Art.STEEL, 16)
			hull.hoop(base + Vector3.UP * 14, Vector3.UP, 84 + tier * 3, 2.7, GOLD, Art.PAINT, 32)
		for k in 12:
			var radial := Basis(Vector3.UP, k * TAU / 12).z
			var pipe := core + radial * 92
			hull.rod(pipe + Vector3.DOWN * 107, pipe + Vector3.UP * 135, 4, DARK)
			skin.rod(pipe + radial * 4 - Vector3.UP * 84, pipe + radial * 4 + Vector3.UP * 118, 1.6, EMBER, LIGHT)
		_landmark(bay, "ignis_crucible", core + Vector3.UP * 124, 7.3)
		_landmark(bay, "ignis_kiln_battery", Vector3(side * 115, 6, -124), 4.4)
		for k in 3:
			var chimney := Vector3(side * (257 + k * 22), 0, 45 - k * 61)
			var crown := chimney + Vector3.UP * (155 + 43 * k)
			hull.rod(chimney + Vector3.DOWN * 38, crown, 25, IRON, Art.FRAME, 12, 15)
			hull.rail(chimney, core, Vector2(46, 64), DARK)
			bay.architecture._fixture(bay, "port_conduit", crown, Basis.IDENTITY.scaled(Vector3(2.4, 1.8, 2.4)))
			skin.rod(crown + Vector3.UP * 28, crown + Vector3.UP * 30, 13, EMBER, LIGHT)
		var face := Vector3(x, -18, 134)
		hull.rod(face + Vector3.FORWARD * 90, face, 78, DARK, Art.FRAME, 20)
		skin.rod(face, face + Vector3.BACK * 1.5, 53, EMBER, Art.PAINT, 32)
		var gear := Art.new()
		gear.hoop(Vector3.ZERO, Vector3.BACK, 56, 7, IRON, Art.STEEL, 40)
		gear.hoop(Vector3.ZERO, Vector3.BACK, 32, 2.1, COPPER, Art.STEEL, 32)
		gear.rod(Vector3.FORWARD * 3, Vector3.BACK * 9, 18, DARK, Art.FRAME, 16)
		for i in 16:
			var axis := Basis(Vector3.BACK, i * TAU / 16)
			gear.box(axis.x * 57, Vector3(23, 12, 12), COPPER if i % 2 else STEEL, 1.4, axis)
			if i % 2 == 0:
				gear.rail(axis.x * 51, axis.x * 12 + axis.y * 6, Vector2(5.2, 4.6), IRON, Art.STEEL, 0.75)
		_rotor(bay, gear, face + Vector3.BACK * 8)
		bay.architecture._fixture(bay, "port_knuckle", face + Vector3.BACK * 17)
		hull.box(Vector3(side * 119, 28, 110), Vector3(51, 63, 95), IRON, 5)
		bay.architecture._battery(bay, hull, Vector3(side * 120, 60, 123))
		bay.architecture._radar(bay, hull, Vector3(side * 121, 60, 87), 2.3, true)
		bay.architecture._radar(bay, hull, Vector3(side * 260, 122, -40), 3.1)
		for i in 4:
			var slag := Vector3(side * (26 + i * 55), -108, 91)
			hull.rod(slag, slag + Vector3.UP * 22, 24, IRON, Art.PAINT, 10)
			skin.rod(slag, slag + Vector3.DOWN * (42 + 29 * i), 21, COPPER, Art.PAINT, 9, 6)

func _shard(art: IndustrialArt, foot: Vector3, tip: Vector3, radius: float) -> void:
	var frame := Basis.looking_at(foot.direction_to(tip), Vector3.BACK)
	var shoulder := foot.lerp(tip, 0.73)
	art.rod(foot, shoulder, radius, ICE, Art.PAINT, 6, radius * 0.79)
	art.rod(shoulder, tip, radius * 0.79, ICE, Art.PAINT, 6, 0.3)
	art.rod(foot + frame.x * radius, shoulder + frame.x * radius * 0.79, radius * 0.022, CYAN, LIGHT, 5)

func _rime(bay: StationHangar, hull: IndustrialArt, skin: IndustrialArt) -> void:
	hull.box(Vector3(0, -46, -17), Vector3(454, 34, 314), NAVY, 10)
	hull.box(Vector3(0, 59, -56), Vector3(319, 21, 204), STEEL, 6)
	_landmark(bay, "cryo_observatory", Vector3(0, 76, -72), 5.5)
	for side: float in SIDES:
		var seat := Vector3(171 * side, 0, 0)
		hull.rod(seat - Vector3.UP * 62, seat + Vector3.UP * 64, 77, NAVY, Art.PAINT, 10)
		for i in 12:
			var root := Vector3(side * (132 + 9 * (i % 5)), 28, 91 - i * 22)
			var reach := 104 + 79 * absf(cos(i * 2.6 + side))
			var tip := root + Vector3(side * (35 + 56 * (i % 4)), reach + (109 if i == 4 else 0), 38 - i * 8)
			_shard(skin, root, tip, 23 + i % 3 * 13)
		for i in 14:
			var root := Vector3(side * (24 + 14 * i), -46, 114 - (i % 4) * 70)
			_shard(skin, root, root + Vector3(side * (10 + i * 4), -65 - 145 * absf(sin(2.2 * i)), -26), 23)
		var overhang := Vector3(side * 164, 6, 111)
		hull.box(overhang, Vector3(125, 67, 86), STEEL, 13)
		for k in 3:
			var mount := Vector3(side * (119 + k * 39), -44, 139)
			bay.architecture._fixture(bay, "port_conduit", mount)
			var drill := FleetArt.model("ice_auger", "ground")
			drill.position = mount + Vector3.DOWN * 43
			drill.basis = Basis(Vector3.RIGHT, PI / 2).scaled_local(Vector3.ONE * 3.1)
			bay.add_child(drill)
		for i in 4:
			var anchor := Vector3(side * (117 + i * 24), 39, 93)
			var apex := Vector3(side * (179 + i * 20), 125 + i * 22, -61)
			hull.rail(anchor, apex, Vector2(4.4, 4.4), NAVY, Art.STEEL, 0.8)
			hull.rod(apex, Vector3(side * 171, 57, -85), 1.6, STEEL)
		_landmark(bay, "cryo_greenhouse", overhang + Vector3.UP * 35, 4.1)
		for j in 3:
			bay.architecture._windows(hull, overhang + Vector3(0, j * 9 - 15, 43), 94, 33 + j)
		var lens := Art.new()
		for j in 6:
			var axis := Basis(Vector3.UP, j * TAU / 6)
			lens.box(axis.x * 32, Vector3(4, 29, 26), ICE, 1, axis, Art.GLASS)
			lens.box(axis.x * 34, Vector3(1, 27, 2), CYAN, 0, axis, LIGHT)
		_rotor(bay, lens, overhang + Vector3.UP * 50)
		bay.architecture._radar(bay, hull, Vector3(side * 75, 70, -66), 3)
		bay.architecture._radar(bay, hull, Vector3(side * 81, 70, 13), 2.5, true)
		bay.architecture._battery(bay, hull, Vector3(side * 120, 39, 133))

func _skyline(bay: StationHangar, hull: IndustrialArt, skin: IndustrialArt) -> void:
	# Two elevated lines cross the same canyon as the arrival lane.
	for tier in 3:
		var y := 71 + 43 * tier
		var radius := 313 - 36 * tier
		var base := Vector3(0, y - 16, -71)
		hull.rod(base, base + Vector3.UP * 19, radius - 15, PLUM, Art.FRAME, 32, radius)
		skin.hoop(base + Vector3.UP * 19, Vector3.UP, radius, 2.6, NEON if tier % 2 else CYAN, LIGHT, 64)
	for i in 21:
		var theta := i * 2.39996
		var radius := 48 + (i % 5) * 33
		var site := Vector3(radius * cos(theta), 160, -71 + radius * sin(theta))
		var model: String = ["vespera_lantern_hotel", "vespera_sky_exchange", "vespera_arcade"][i % 3]
		_landmark(bay, model, site, 2.1 + (i % 4) * 0.62)
	_landmark(bay, "landmark_vespera", Vector3(0, 162, -85), 3.55)
	for side: float in SIDES:
		hull.box(Vector3(side * 176, 0, -21), Vector3(154, 147, 250), DARK, 12)
		hull.box(Vector3(side * 295, 0, 144), Vector3(61, 247, 88), PLUM, 9)
		for i in 9:
			var stack := Vector3(side * (114 + i * 18), -63, 81 - (i % 3) * 28)
			var drop := 46 + 94 * absf(cos(i * 1.94))
			hull.box(stack + Vector3.DOWN * (drop / 2), Vector3(17, drop, 38), PLUM, 1.8)
			skin.box(stack + Vector3(0, -drop / 2, 19), Vector3(2, drop - 5, 1), NEON if i % 2 else CYAN, 0, Basis.IDENTITY, LIGHT)
		for j in 7:
			bay.architecture._windows(hull, Vector3(side * 176, 10 * j - 30, 104), 135, j)
		for j in 11:
			skin.box(Vector3(side * 295, -94 + j * 20, 188), Vector3(48, 7, 1.5), NEON if j % 3 else CYAN, 0, Basis.IDENTITY, LIGHT)
		var beam := Vector3(0, 2 + side * 98, 231 if side > 0 else 141)
		hull.box(beam, Vector3(634, 9, 22), IRON, 1)
		for end: float in SIDES:
			hull.box(beam + Vector3(end * 291, 10, -30), Vector3(68, 34, 87), PLUM, 4)
			bay.architecture._windows(hull, beam + Vector3(end * 291, 11, 14), 56, 85)
			for j in 8:
				var support := beam + Vector3(end * (30 + j * 29), 0, -8)
				hull.rail(support, support + Vector3(0, -24 * side, -161), Vector2(4, 4), IRON)
		skin.box(beam + Vector3.BACK * 11.2, Vector3(573, 1.7, 1), CYAN, 0, Basis.IDENTITY, LIGHT)
		var train := Art.new()
		for car in 4:
			var x := (car - 1.5) * 27
			train.box(Vector3(x, 0, 0), Vector3(26, 10, 11), STEEL, 1.7)
			train.box(Vector3(x, 1, 5.4), Vector3(22, 4, 0.4), DARK)
			for window in 5:
				train.box(Vector3(x + (window - 2) * 4.1, 1, 5.8), Vector3(3.4, 3, 0.4), NEON if side > 0 else CYAN, 0, Basis.IDENTITY, LIGHT)
		_rotor(bay, train, beam + Vector3.UP * 10)
		bay.architecture._radar(bay, hull, Vector3(292 * side, 124, 133), 3.5)
		bay.architecture._radar(bay, hull, Vector3(side * 284, 75, -96), 3, true)
		bay.architecture._battery(bay, hull, Vector3(side * 275, 75, 5))

func _tideglass(bay: StationHangar, hull: IndustrialArt, skin: IndustrialArt) -> void:
	hull.box(Vector3(0, -47, -18), Vector3(486, 41, 282), STEEL, 13)
	hull.box(Vector3(0, 57, -26), Vector3(241, 19, 232), NAVY, 7)
	_landmark(bay, "thalassa_wave_station", Vector3(0, 71, -24), 5.2)
	for side: float in SIDES:
		var center := Vector3(side * 226, 57, -28)
		# Pressure globes above parallel, wave-piercing pontoons.
		hull.rod(center + Vector3.DOWN * 110, center + Vector3.DOWN * 49, 102, NAVY, Art.FRAME, 28, 124)
		skin.oval(center, Vector3(125, 126, 125), WATER, Art.PAINT, Basis.IDENTITY, 56, 32)
		for band in 5:
			var y := -52 + band * 39
			var radius := sqrt(126.0 * 126.0 - y * y)
			hull.hoop(center + Vector3.UP * y, Vector3.UP, radius, 3.3, STEEL, Art.STEEL, 56)
			skin.hoop(center + Vector3.UP * (y + 3), Vector3.UP, radius, 1.18, CYAN, LIGHT, 56)
		for k in 6:
			hull.hoop(center, Basis(Vector3.UP, PI * k / 6).x, 126, 2.8, STEEL, Art.STEEL, 56)
		for i in 16:
			var axis := Basis(Vector3.UP, i * TAU / 16)
			var ledge := center + axis.z * 106 - Vector3.UP * 67
			hull.box(ledge, Vector3(38, 12, 14), NAVY, 2, axis)
			for j in 5:
				hull.box(ledge + axis.z * 7 + axis.x * (j - 2) * 6, Vector3(4.1, 2.6, 0.45), Color("#ffe4b5"), 0, axis, LIGHT)
		hull.rod(center + Vector3.UP * 115, center + Vector3.UP * 130, 52, STEEL, Art.PAINT, 20)
		_landmark(bay, "thalassa_lighthouse", center + Vector3.UP * 132, 3.1)
		for i in 2:
			var bow := Vector3(side * (162 + i * 112), -106, 174 - i * 45)
			hull.rod(bow + Vector3.FORWARD * 390, bow, 52, STEEL if i == 0 else NAVY, Art.PAINT, 24, 49)
			hull.rod(bow, bow + Vector3.BACK * 11, 49, DARK, Art.FRAME, 28, 45)
			skin.hoop(bow + Vector3.BACK * 12, Vector3.BACK, 41, 2.7, CYAN, LIGHT, 40)
			var rotor := Art.new()
			for j in 9:
				var axis := Basis(Vector3.BACK, TAU * j / 9.0)
				rotor.oval(axis.x * 22, Vector3(18, 6, 2.5), STEEL, Art.STEEL, axis * Basis(Vector3.RIGHT, 0.52), 10, 6)
			_rotor(bay, rotor, bow + Vector3.BACK * 14)
			bay.architecture._fixture(bay, "port_knuckle", bow + Vector3.BACK * 16)
		bay.architecture._radar(bay, hull, center + Vector3(32 * side, 130, 12), 3.3)
		bay.architecture._radar(bay, hull, Vector3(side * 91, 66, 56), 3.5, true)
		bay.architecture._battery(bay, hull, Vector3(side * 95, 66, -2))

func _meridian(bay: StationHangar, hull: IndustrialArt, skin: IndustrialArt) -> void:
	# A split ziggurat, balanced above and below the flight deck.
	for side: float in SIDES:
		for level in 8:
			var at := Vector3(0, 10 + side * (57 + level * 20), -49)
			var w := 537 - 63 * level
			var depth := 369 - 42 * level
			skin.box(at, Vector3(w, 20, depth), SAND, 3.5)
			hull.box(at + Vector3.UP * side * 8, Vector3(w + 4, 3, depth + 3), GOLD, 0.9)
			bay.architecture._windows(hull, at + Vector3.BACK * depth * 0.5, w * 0.81, level + 60)
		hull.box(Vector3(side * 173, 3, -48), Vector3(148, 98, 329), DARK, 7)
		for i in 2:
			var foot := Vector3(side * (298 - 15 * i), -143, 114 - 272 * i)
			var top := foot + Vector3.UP * (359 - 63 * i)
			hull.rail(foot + Vector3.UP * 142, Vector3(195 * side, -6, foot.z), Vector2(52, 42), GOLD, Art.FRAME, 3)
			skin.rod(foot, top, 44, SAND, Art.PAINT, 4, 29)
			hull.rod(top, top + Vector3.UP * 56, 30, GOLD, Art.STEEL, 4, 0.5)
			for k in 7:
				var mark := foot + Vector3.UP * (45 + k * 37)
				hull.rod(mark, mark + Vector3.UP * 5, 46 - k * 1.7, GOLD, Art.STEEL, 4)
				var inlay := mark + Vector3(0, 19, 42 - k * 1.5)
				hull.box(inlay, Vector3(18, 24, 4), DARK, 1.5)
				for edge: float in SIDES:
					skin.box(inlay + Vector3(4.3 * edge, 0, 2.1), Vector3(1.9, 14, 0.8), Color("#ffe07b"), 0, Basis(Vector3.BACK, edge * (0.32 if k % 2 else -0.32)), LIGHT)
				hull.box(inlay + Vector3(0, 0, 2.5), Vector3(4, 4, 0.9), GOLD, 0, Basis(Vector3.BACK, PI / 4))
		_landmark(bay, "ruin_arch", Vector3(side * 164, -35, 99), 2.9)
		bay.architecture._radar(bay, hull, Vector3(side * 80, 196, -57), 2.8)
		bay.architecture._radar(bay, hull, Vector3(side * 185, 116, -30), 3, true)
		bay.architecture._battery(bay, hull, Vector3(side * 228, 95, 52))
	var beacon := Art.new()
	for side: float in SIDES:
		beacon.rod(Vector3.ZERO, Vector3.UP * side * 37, 25, GOLD, Art.STEEL, 4, 0.42)
	beacon.hoop(Vector3.ZERO, Vector3.UP, 29, 1.4, Color("#ffd577"), LIGHT, 32)
	_rotor(bay, beacon, Vector3(0, 252, -49))

func _gallery(bay: StationHangar, hull: IndustrialArt, skin: IndustrialArt) -> void:
	# Retain the transfer envelope of every working crane. Scenery and
	# atmospheric chambers occupy the strip behind the service platforms.
	for side: float in SIDES:
		var accent := bay.architecture.port_light if side < 0 else bay.architecture.starboard_light
		for i in 7:
			var z := 118 - 39 * i
			var back := Vector3(73 * side, 1, z)
			var floor_at := Vector3(17 * side, -25.19, z)
			hull.box(floor_at, Vector3(2.1, 0.11, 38.8), DARK)
			for k in 9:
				skin.box(floor_at + Vector3(0, 0.08, (k - 4) * 4.3), Vector3(0.48, 0.09, 3.45), accent, 0, Basis.IDENTITY, LIGHT)
			match world:
				"ignis":
					var vessel := Vector3(66 * side, 3, z)
					hull.rod(vessel + Vector3.DOWN * 28, vessel + Vector3.UP * 31, 9.6, IRON, Art.FRAME, 16)
					skin.rod(vessel + Vector3.DOWN * 26, vessel + Vector3.UP * 28, 10, COPPER, Art.PAINT, 16)
					for h in 5:
						hull.hoop(vessel + Vector3.UP * (h * 11 - 22), Vector3.UP, 10.1, 0.93, DARK)
					for k in 12:
						var frame := Basis(Vector3.UP, TAU * k / 12)
						var rib := vessel + frame.z * 10.1
						hull.box(rib, Vector3(3.8, 55, 0.84), IRON, 0.27, frame)
						hull.box(rib + frame.z * 0.47, Vector3(1.15, 54, 0.37), COPPER, 0.1, frame)
					bay.architecture._fixture(bay, "port_conduit", back + Vector3(0, 1, 15), Basis.IDENTITY.scaled(Vector3(0.56, 1.7, 0.56)))
				"cryo":
					for k in 4:
						var foot := back + Vector3(0, -26, 8 * k - 12)
						_shard(skin, foot, foot + Vector3(-side * (7 + k * 3), 31 + 21 * absf(sin(i + k)), 3), 6.8)
					_shard(skin, back + Vector3.UP * 40, back + Vector3(-14 * side, 11, -11), 6)
					if i % 2 == 0:
						_landmark(bay, "cryo_rime_spruce", back + Vector3(-15 * side, -26, 9), 1.6)
				"vespera":
					var face := Basis(Vector3.UP, -side * PI * 0.5)
					hull.box(back, Vector3(9, 50, 37), PLUM, 1.6)
					var panel := back + face.z * 5
					skin.box(panel, Vector3(34, 23, 1), accent, 0, face)
					for h in [-15, 15, 21]:
						skin.box(panel + Vector3.UP * h, Vector3(39, 1.1, 1), CYAN if h > 0 else NEON, 0, face, LIGHT)
					var board := Node3D.new()
					board.transform = Transform3D(face, panel + face.z * 0.58)
					bay.add_child(board)
					bay.architecture._paint(board, "LINE %02d" % (i + 1), Vector3.ZERO, 30, 6)
					if i % 2 == 0:
						_landmark(bay, "vespera_cycad", back + Vector3(-12 * side, -26, -10), 1.7)
				"thalassa":
					var tank := back + Vector3(-4 * side, 4, 0)
					skin.oval(tank, Vector3(12, 24, 18.7), WATER, Art.PAINT, Basis.IDENTITY, 26, 18)
					for h: float in [-17, 0, 17]:
						var band := sqrt(1.0 - h * h / 576.0)
						var rim := tank + Vector3.UP * h
						for k in 24:
							var t := k * TAU / 24.0
							var next := (k + 1) * TAU / 24.0
							hull.rod(rim + Vector3(cos(t) * 12, 0, sin(t) * 18.7) * band,
								rim + Vector3(cos(next) * 12, 0, sin(next) * 18.7) * band, 0.45, STEEL, Art.STEEL, 5)
					for k in [-1, 1]:
						hull.rod(back + Vector3(0, -26, k * 18), back + Vector3(0, 40, k * 18), 2.1, STEEL)
					_landmark(bay, "thalassa_kelp", back + Vector3(-15 * side, -26, 3), 2.7)
				"kharon":
					var foot := back + Vector3(0, -26, 0)
					skin.rod(foot, foot + Vector3.UP * 66, 11, SAND, Art.PAINT, 6, 8)
					for h in [4, 9, 42, 54, 60]:
						hull.hoop(foot + Vector3.UP * h, Vector3.UP, 11 - h * 0.04, 1.15, GOLD)
					_landmark(bay, "ruin_corbel", foot + Vector3(-8 * side, 2, -9), 1.24)
					skin.box(foot + Vector3(-11 * side, 27, 0), Vector3(1.1, 25, 1.2), accent, 0, Basis.IDENTITY, LIGHT)

func support_pad(slip: Node3D) -> void:
	var art := Art.new()
	var base := Vector3.DOWN * 2.6
	var pigment := SectorCatalog.ACCENTS[world] as Color
	match world:
		"cryo":
			for i in 14:
				var theta := i * TAU / 14
				var foot := base + Vector3(14 * cos(theta), 0, 17 * sin(theta))
				_shard(art, foot, foot + Vector3(0.1, -6 - 7 * absf(sin(i)), 1), 1.9)
		"thalassa":
			for edge: float in SIDES:
				art.rod(Vector3(edge * 12, -3.6, -18), Vector3(edge * 12, -3.6, 18), 2.65, WATER, Art.PAINT, 16)
		"ignis", "vespera", "kharon":
			var frame := Art.new()
			frame.box(base, Vector3(30, 2.2, 36.4), DARK, 0.8)
			for i in 3:
				var course := base + Vector3.DOWN * (1.2 + i * 0.56)
				frame.box(course, Vector3(30 - i * 2, 0.58, 36 - i * 2), SAND if world == "kharon" else IRON, 0.12)
				for side: float in SIDES:
					art.box(course + Vector3(side * (15 - i), 0, 0), Vector3(0.15, 0.17, 35 - i * 2), pigment, 0, Basis.IDENTITY, LIGHT)
			slip.add_child(frame.instance())
	slip.add_child(art.instance(surface))

func fit_crane(bridge: Node3D) -> void:
	var art := Art.new()
	var pigment := SectorCatalog.ACCENTS[world] as Color
	for side: float in SIDES:
		for i in 6:
			var base := Vector3(side * (9 + i * 5.5), -0.61, 4.17)
			match world:
				"cryo": _shard(art, base, base + Vector3(1, -3.5 - absf(sin(i)), 0), 0.92)
				"ignis": art.rod(base + Vector3.UP * 2, base + Vector3.DOWN, 1.6, COPPER, Art.PAINT, 12)
				"vespera": art.box(base, Vector3(2.4, 3, 0.4), NEON if i % 2 else CYAN, 0, Basis(Vector3.BACK, side * 0.4), LIGHT)
				"thalassa": art.oval(base, Vector3(2.6, 1.88, 1.34), WATER, Art.PAINT)
				"kharon": art.box(base, Vector3(2.4, 2.4, 1), GOLD, 0.15, Basis(Vector3.BACK, PI / 4))
			art.box(base + Vector3(0, -1.9, 0.5), Vector3(4.7, 0.28, 0.4), pigment, 0, Basis.IDENTITY, LIGHT)
	bridge.add_child(art.instance(surface))
