extends RefCounted
## Port identity is a function of the orbital address, not visit order.
## The traffic throat, crane rails and working slip datums are shared.

const Atlas := preload("res://scripts/star_atlas.gd")
const Console := preload("res://scripts/flight_console_theme.gd")
const Art := preload("res://scripts/industrial_art.gd")
const LETTERS := "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-./'"
const PLATING := preload("res://assets/textures/port_shipyard.png")
const ASTRA_RADIUS := 1040.0
const ASTRA_HUB := Vector3(0, 6, 219)
const ARMOUR := preload("res://assets/textures/port_citadel.png")
const CELLS := preload("res://assets/textures/port_collector.png")
const RescueYard := preload("res://scripts/rescue_yard.gd")
const Interior := preload("res://scripts/port_interior.gd")
enum Shell { RING, CRUISER, CITADEL, SPIRES, SUNPETAL, NIGHTBLOOM, CALDERA, RIME, SKYLINE, TIDEGLASS, MERIDIAN }
enum Hall { STANDARD, COMPACT, ARSENAL }
enum Ceiling { COFFERED, BARREL, FOLDED, COVED }
const FLEETS := {
	"ignis": ["strike", "delta", "engine_scout", "escort"],
	"cryo": ["cryo", "escort"],
	"vespera": ["vespera", "escort"],
	"thalassa": ["tide", "tide_heavy"],
	"kharon": ["scarab", "scarab_heavy"],
}
const LOCAL_FLEETS := ["ignis", "cryo", "kharon", "thalassa", "ignis", "vespera", "thalassa", "kharon"]
const MISSION_YARDS := {
	"ignis": [Shell.CALDERA, "#ff6334", "#ffb04b", "#8d4233", 2, 2, 0.86],
	"cryo": [Shell.RIME, "#7ffaff", "#c8daff", "#6faacd", 1, 1, 0.21],
	"vespera": [Shell.SKYLINE, "#f174ff", "#58edff", "#65538c", 2, 1, 0.12],
	"xylo": [Shell.NIGHTBLOOM, "#6ffad3", "#d0df45", "#407050", 1, 2, 0.64],
	"thalassa": [Shell.TIDEGLASS, "#3affdf", "#74bdff", "#267798", 1, 2, 0.36],
	"kharon": [Shell.MERIDIAN, "#ffb553", "#fff2b1", "#b58854", 2, 1, 0.72]
}
const PALETTES := [
	["#72dcff", "#ffae5c", "#526778"], ["#acefdb", "#59c5fc", "#287474"],
	["#ffd28b", "#ff815d", "#ad6037"], ["#b4caff", "#dea6ff", "#565784"],
	["#fff6de", "#9fd6ff", "#abb8c2"], ["#cbef74", "#71edc9", "#536345"]
]
var address: int
var title: String
var shell: Shell
var hall: Hall
var crane: int
var pad: int
var wear: float
var port_light: Color
var starboard_light: Color
var enamel: Color
var mast_count: int
var cladding: ShaderMaterial
var district: RescueYard
var interior: Interior
var fleet: Array = []
var ceiling: Ceiling
var roman_piers := false
var roman_girders := false
var skylight := false
var well_z := 100.0
var well_top := 49.0

func _init(system: int, orbit: int) -> void:
	address = system * 10 + orbit
	var planet := Atlas.planet(system, orbit)
	title = planet.port.to_upper()
	if not planet.story.is_empty():
		var profile: Array = MISSION_YARDS[planet.story]
		shell = profile[0]
		port_light = Color(profile[1])
		starboard_light = Color(profile[2])
		enamel = Color(profile[3])
		pad = profile[4]
		crane = profile[5]
		wear = profile[6]
		hall = Hall.STANDARD
		if shell != Shell.NIGHTBLOOM:
			district = RescueYard.new(planet.story)
			interior = Interior.new()
			fleet = FLEETS[planet.story]
			ceiling = {Shell.CALDERA: Ceiling.BARREL, Shell.RIME: Ceiling.FOLDED,
				Shell.SKYLINE: Ceiling.COFFERED, Shell.TIDEGLASS: Ceiling.COVED,
				Shell.MERIDIAN: Ceiling.COFFERED}[shell]
		return
	var home := address == Atlas.HOME * 10
	var shape := Atlas.roll(address, 501, 10)
	shell = [Shell.RING, Shell.RING, Shell.RING, Shell.RING, Shell.SPIRES, Shell.SUNPETAL,
		Shell.CRUISER, Shell.CRUISER, Shell.CITADEL, Shell.CITADEL][shape]
	if home:
		shell = Shell.RING
	elif address == (Atlas.HOME - 1) * 10:
		shell = Shell.CRUISER
	elif address == (Atlas.HOME - Atlas.PLANE) * 10:
		shell = Shell.CITADEL
	elif address == (Atlas.HOME - Atlas.WIDTH) * 10:
		shell = Shell.SPIRES
	elif address == (Atlas.HOME + Atlas.WIDTH) * 10:
		shell = Shell.SUNPETAL
	hall = Hall.STANDARD
	if not home:
		interior = Interior.new()
		fleet = FLEETS[LOCAL_FLEETS[planet.kind]]
		roman_piers = Atlas.roll(address, 508, 3) == 0
		roman_girders = Atlas.roll(address, 509, 3) == 0
		ceiling = Atlas.roll(address, 518, Ceiling.size()) as Ceiling
		skylight = Atlas.roll(address, 519, 2) == 1
		# Clear the cruiser bridge and open a light well through the citadel armour.
		if shell == Shell.CRUISER:
			well_z = 25.0
		elif shell == Shell.CITADEL:
			well_top = 264.0
		match shell:
			Shell.CRUISER, Shell.SPIRES: hall = Hall.ARSENAL
			Shell.CITADEL: hall = Hall.COMPACT
			Shell.RING: hall = Atlas.roll(address, 502, 3) as Hall
	crane = 0 if home else 1 + Atlas.roll(address, 503, 2)
	pad = 0 if home else 1 + Atlas.roll(address, 504, 2)
	wear = 0.0 if home else Atlas.roll(address, 505, 101) * 0.01
	mast_count = 0 if home else 3 + Atlas.roll(address, 506, 8)
	var palette: Array = PALETTES[0 if home else 1 + Atlas.roll(address, 507, PALETTES.size() - 1)]
	port_light = Color(palette[0])
	starboard_light = Color(palette[1])
	enamel = Color(palette[2])

func _skin(surface: MeshInstance3D) -> void:
	surface.set_instance_shader_parameter(&"terminal", true)
	if address != Atlas.HOME * 10:
		surface.set_instance_shader_parameter(&"yard_finish", Vector4(enamel.r, enamel.g, enamel.b, 0.01 + wear))
		surface.set_instance_shader_parameter(&"nav_tint", port_light)

func build(bay: StationHangar, terminal: Node3D) -> void:
	for section: MeshInstance3D in terminal.get_children():
		_skin(section)
	cladding = FleetArt.hull_material.duplicate()
	cladding.set_shader_parameter("port_plate_map", ARMOUR if shell == Shell.CITADEL else CELLS if shell == Shell.SUNPETAL else PLATING)
	if interior != null:
		interior.build(bay, terminal)
	_registry(bay)
	if address == Atlas.HOME * 10:
		bay.add_child(astra_harbour())
	var exterior := Art.new()
	if district != null:
		district.build(bay, exterior)
	match shell:
		Shell.CITADEL: _citadel(exterior, bay)
		Shell.CRUISER: _cruiser(exterior, bay)
		Shell.SPIRES: _spires(exterior, bay)
		Shell.SUNPETAL: _sunpetal(exterior, bay)
		Shell.RING: _array(exterior)
	if shell not in [Shell.RING, Shell.NIGHTBLOOM]:
		_approach_lights(exterior)
	if not exterior.vertices.is_empty():
		var hull := exterior.instance(cladding)
		hull.name = "PortSuperstructure"
		_skin(hull)
		if shell != Shell.RING:
			hull.set_instance_shader_parameter(&"port_exterior", true)
			hull.set_instance_shader_parameter(&"nav_tint", Color.TRANSPARENT)
		bay.add_child(hull)
	var fittings := Art.new()
	_sign(bay, fittings, Vector3(0, 28.6, -145), 134.0, 16.4, false)
	_sign(bay, fittings, Vector3(0, 36.7, 149.1), 110.0, 8.6, true)
	for side: float in [-1, 1]:
		var light := port_light if side < 0 else starboard_light
		if hall == Hall.COMPACT:
			_bulkheads(fittings, side, light)
		elif hall == Hall.ARSENAL:
			_stacks(fittings, side, light)
	var deck := fittings.instance(interior.lining if interior != null else null)
	deck.name = "YardFittings"
	bay.add_child(deck)

static func astra_model() -> Node3D:
	var terminal := EncounterArt.station()
	terminal.name = "AstraStation"
	FleetArt.set_pristine(terminal)
	terminal.add_child(astra_harbour())
	return terminal

static func astra_harbour() -> MeshInstance3D:
	# Build out from the existing 192 m annulus. The runway, lifts and berth
	# stay at ship scale, with an unobstructed approach along the Z axis.
	var art := Art.new()
	var hub := ASTRA_HUB
	var ice := Color("#84e5ff")
	var gold := Color("#ffb563")
	var blue := Color("#365574")
	for ring: float in [545.0, ASTRA_RADIUS]:
		var spine := hub + Vector3.FORWARD * (118 if ring == 545.0 else 250)
		art.hoop(spine, Vector3.BACK, ring, 35, Art.ALLOY, Art.STEEL, 96, 10)
		for side: float in [-1, 1]:
			var lip := spine + Vector3.BACK * side * 37
			art.hoop(lip, Vector3.BACK, ring, 10, blue, Art.PAINT, 96)
			art.hoop(lip + Vector3.BACK * side * 10, Vector3.BACK, ring, 2.4, ice, Art.LIGHT, 96, 4)
		for i in 48:
			var frame := Basis(Vector3.BACK, TAU * i / 48)
			var at := spine + frame.x * ring
			var district := i % 4 == 0
			var depth := 136.0 if district else 76.0
			art.box(at, Vector3(106 if district else 65, ring * .112, depth), blue if district else Art.IRON, 6, frame)
			for row in 3:
				var sill := at + frame.x * (row - 1) * 15 + Vector3.BACK * (depth * .5 + 1)
				for pane in 3:
					art.box(sill + frame.y * (pane - 1) * ring * .03, Vector3(4, ring * .022, 2),
						gold if (i + row + pane) % 4 == 0 else ice, 0, frame, Art.LIGHT)
			if not district:
				continue
			var root := hub + frame.x * 188 if ring == 545.0 else hub + Vector3.FORWARD * 118 + frame.x * 545
			art.rail(root, at, Vector2(26, 26), Art.ALLOY, Art.FRAME)
			for side: float in [-1, 1]:
				var offset := frame.y * 31 * side
				art.rod(root, at + offset, 6, blue, Art.STEEL, 6)
				art.rod(root.lerp(at, .13) + Vector3.BACK * 16, at + offset + Vector3.BACK * 16, 1.8, gold, Art.LIGHT, 5)
				for j in 5:
					var joint := root.lerp(at, .18 + j * .16)
					art.rail(joint, joint + offset * (.25 + j * .15) + Vector3.BACK * 16, Vector2(4, 4), Art.IRON)
			if ring == 545.0:
				var dock := at + Vector3.BACK * 97
				art.rod(at, dock, 35, Art.ALLOY, Art.STEEL, 12)
				art.hoop(dock, Vector3.BACK, 33, 4, gold, Art.LIGHT, 16, 4)
				for side: float in [-1, 1]:
					var arm := dock + frame.y * side * 85
					art.rail(dock, arm, Vector2(14, 15), blue)
					art.box(arm, Vector3(50, 32, 65), Art.IRON, 5, frame)
					art.box(arm + Vector3.BACK * 33, Vector3(38, 19, 3), ice, 0, frame, Art.LIGHT)
			if ring == ASTRA_RADIUS:
				art.rod(at, at + frame.x * 96, 28, Art.ALLOY, Art.STEEL, 12, 17)
				art.rod(at + frame.x * 96, at + frame.x * 104, 18, gold, Art.LIGHT)
	var plating := FleetArt.hull_material.duplicate()
	plating.set_shader_parameter("port_plate_map", PLATING)
	var shell := art.instance(plating)
	shell.name = "AstraHarbour"
	shell.set_instance_shader_parameter(&"terminal", true)
	shell.set_instance_shader_parameter(&"port_exterior", true)
	return shell

func _fixture(bay: StationHangar, id: String, at: Vector3, orientation := Basis.IDENTITY) -> MeshInstance3D:
	var part := MeshInstance3D.new()
	part.name = id
	part.mesh = FleetArt.mesh_for(id, "ground")
	part.transform = Transform3D(orientation, at)
	part.material_override = cladding
	part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_skin(part)
	part.set_instance_shader_parameter(&"port_exterior", true)
	part.set_instance_shader_parameter(&"nav_tint", Color.TRANSPARENT)
	bay.add_child(part)
	return part

func _registry(bay: StationHangar) -> void:
	var at := Vector3(0, 43, 157)
	if shell == Shell.CITADEL:
		at = Vector3(0, 66, 232)
	elif shell == Shell.NIGHTBLOOM:
		at = Vector3(0, -33, 254)
	var brow := _fixture(bay, "port_brow", at)
	brow.name = "ArrivalBrow"
	if shell == Shell.NIGHTBLOOM:
		brow.scale = Vector3(0.79, 0.66, 1)
	_paint(brow, title, Vector3(0, 0, 2.46), 136.0, 15.4)

func _paint(parent: Node3D, text: String, at: Vector3, width: float, height: float) -> void:
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var step := width / text.length()
	var size := minf(height * 1.35, step * 1.17)
	for i in text.length():
		var glyph := LETTERS.find(text[i])
		if glyph < 0:
			continue
		var center := at + Vector3.RIGHT * ((i + 0.5) * step - width * 0.5)
		for corner: Vector2 in [Vector2.ZERO, Vector2.RIGHT, Vector2.ONE, Vector2.ZERO, Vector2.ONE, Vector2.DOWN]:
			surface.set_uv((Vector2(glyph % 8, glyph / 8) + corner) / Vector2(8, 5))
			surface.set_normal(Vector3.BACK)
			surface.add_vertex(center + Vector3((corner.x - 0.5) * size, (0.5 - corner.y) * height * 1.33, 0))
	var paint := ShaderMaterial.new()
	paint.shader = preload("res://shaders/port_lettering.gdshader")
	paint.set_shader_parameter("stencil", preload("res://assets/textures/port_stencil.png"))
	var mark := MeshInstance3D.new()
	mark.name = "RegistryPaint"
	mark.mesh = surface.commit()
	mark.material_override = paint
	mark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mark)

func _sign(bay: Node3D, art: IndustrialArt, at: Vector3, width: float, height: float, reverse: bool) -> void:
	var facing := Vector3.FORWARD if reverse else Vector3.BACK
	art.box(at, Vector3(width + 3, height, 1.4), Art.SEAL, 0.34)
	for side: float in [-1, 1]:
		var lip := at + Vector3.UP * side * (height * 0.5 - 0.44)
		art.box(lip, Vector3(width + 4, 0.82, 2.25), enamel, 0.14)
		for i in 8:
			art.box(lip + facing * 1.14 + Vector3.RIGHT * width * (i - 3.5) / 8, Vector3(width * 0.11, 0.14, 0.1), port_light, 0, Basis.IDENTITY, Art.LIGHT)
	var signboard := Label3D.new()
	signboard.name = "ApronName" if reverse else "StationName"
	signboard.text = title
	signboard.font = Console.typeface(0.45)
	signboard.font_size = 128
	signboard.outline_size = 0
	var extent := signboard.font.get_string_size(title, HORIZONTAL_ALIGNMENT_CENTER, -1, signboard.font_size)
	signboard.pixel_size = minf(width / extent.x, (height - 1.0) / extent.y)
	signboard.modulate = port_light.lerp(Color.WHITE, 0.68)
	signboard.alpha_cut = Label3D.ALPHA_CUT_DISCARD
	signboard.double_sided = false
	signboard.rotation.y = PI if reverse else 0.0
	signboard.position = at + facing * 0.86
	bay.add_child(signboard)

func _mast(art: IndustrialArt, base: Vector3, axis: Vector3, length: float) -> void:
	var tip := base + axis * length
	art.rod(base, base.lerp(tip, 0.24), 6.0, enamel, Art.PAINT, 8, 2.6)
	art.rod(base, tip, 1.65, Art.ALLOY, Art.STEEL, 8, 0.38)
	for at: float in [0.36, 0.53, 0.7]:
		art.rod(base.lerp(tip, at), base.lerp(tip, at) + axis * 1.8, 3.2, Art.IRON)
	art.rod(tip, tip + axis * 2, 0.8, starboard_light, Art.LIGHT)

func _array(art: IndustrialArt) -> void:
	for i in mast_count:
		var theta := TAU * (i + 0.35) / mast_count
		var axis := Vector3(cos(theta), sin(theta), 0)
		var base := Vector3(0, 6, 219) + axis * 191.5
		_mast(art, base, axis, 30 + Atlas.roll(address, 510 + i, 63))
		var panel := Basis(Vector3.BACK, theta)
		for side: float in [-1, 1]:
			var center := base + axis * 18 + panel.y * side * 13
			art.box(center, Vector3(12, 26, 1.6), Art.IRON, 0.35, panel)
			for j in 5:
				art.box(center + panel.y * (j - 2) * 5 + Vector3.BACK, Vector3(10.8, 4.6, 0.5), enamel, 0, panel, Art.GLASS)

func _approach_lights(art: IndustrialArt) -> void:
	# Keep the pilot's runway and the two live traffic lanes unobstructed.
	for side: float in [-1, 1]:
		var lamp := Color("#ff664b") if side < 0 else Color("#60f5ba")
		var nose := Vector3(86 * side, -7, 248)
		art.box(nose, Vector3(13, 43, 6), Art.IRON, 1.2)
		for i in 5:
			art.box(nose + Vector3(0, -13 + i * 7, 3.1), Vector3(8, 1.5, 0.6), lamp, 0, Basis.IDENTITY, Art.LIGHT)
		for i in 6:
			var p := Vector3(side * 87, 15, 238 - i * 15)
			art.box(p, Vector3(7, 3, 9), Art.SEAL, 0.63)
			art.box(p + Vector3.UP * 1.6, Vector3(3, 0.65, 6), lamp, 0, Basis.IDENTITY, Art.SIGNAL)

func _radar(bay: StationHangar, art: IndustrialArt, foot: Vector3, size: float, bar := false) -> void:
	var mount := Node3D.new()
	mount.name = "DeckScanner%d" % (bay.radar_domes.size() + bay.marine_radars.size())
	mount.position = foot + Vector3.UP * 3.0
	mount.scale = Vector3.ONE * size
	bay.add_child(mount)
	art.rod(foot - Vector3.UP * 4, mount.position, 4.2 * size, Art.IRON, Art.FRAME, 10, 3.4 * size)
	if bar:
		var housing := FleetArt.model("tempest_marine_radar_base", "ground")
		housing.position.y = 1.68
		mount.add_child(housing)
		bay.marine_radars.append(bay._scanner(mount, "tempest_marine_radar_bar", housing.position, 1.0))
	else:
		mount.add_child(EncounterArt.radar_mast(11.4, false))
		bay.radar_domes.append(bay._scanner(mount, "survey_dish", Vector3.UP * 11.4, 1.0))

func _battery(bay: StationHangar, art: IndustrialArt, foot: Vector3) -> void:
	# The turntable traverses above the armour; both bores share a trunnion.
	var up := Vector3.UP
	art.rod(foot - up * 5, foot + up * 6, 20, Art.IRON, Art.FRAME, 12, 16)
	art.rod(foot + up * 6, foot + up * 9, 16.8, Art.ALLOY, Art.STEEL, 16)
	art.rod(foot + up * 9, foot + up * 14, 13.7, Art.SEAL, Art.FRAME, 16)
	art.hoop(foot + up * 10, up, 13.8, 0.44, starboard_light, Art.LIGHT, 24, 5)
	var head := _fixture(bay, "port_twin_laser", foot + up * 19)
	head.name = "TwinLaser%d" % bay.gun_heads.size()
	bay.gun_heads.append(head)

func _windows(art: IndustrialArt, front: Vector3, width: float, row: int) -> void:
	art.box(front, Vector3(width, 4.8, 1.7), Art.SEAL)
	var count := floori(width / 4.3)
	for j in count:
		var power := Atlas.roll(address, 1800 + row * 100 + j, 10)
		if power < 3:
			continue
		var at := front + Vector3((j + 0.5) * width / count - width * 0.5, 0, 0.95)
		var light := Color("#ffdab1") if power < 5 else Color("#c0dbe2")
		art.box(at, Vector3(2.52, 1.58, 0.3), light.darkened(0.07 * (power % 4)), 0, Basis.IDENTITY, Art.LIGHT)

func _citadel(art: IndustrialArt, bay: StationHangar) -> void:
	# A ventilated square envelope around the open approach and launch lanes.
	for side: float in [-1, 1]:
		art.box(Vector3(side * 177, 5, -50), Vector3(146, 114, 480), Art.SEAL, 4)
		if side > 0 and skylight:
			Interior.open_slab(art, 158, 192, 250, -290, 190, well_z, Art.SEAL)
		else:
			art.box(Vector3(0, 5 + side * 153, -50), Vector3(500, 192, 480), Art.SEAL, 6)
		for i in 10:
			for j in 10:
				var seed_value := Atlas.roll(address, 530 + i * 10 + j, 97)
				var tint := Art.SEAL.lerp(enamel, 0.04 + (seed_value % 8) * 0.032)
				var z := -266.0 + i * 48
				var y := 5.0 + (j - 4.5) * 49.5
				art.box(Vector3(side * 249, y, z), Vector3(7 + seed_value % 14, 46, 45), tint, 1.4)
				var over_well := skylight and side > 0 and j in [4, 5] and absf(z - well_z) < 48
				if not over_well:
					art.box(Vector3((j - 4.5) * 49.5, 5 + side * 248, z), Vector3(46, 7 + seed_value % 9, 45), tint, 1.4)
				if seed_value % 3 == 0:
					var socket := Vector3(side * 258, y, z)
					art.box(socket, Vector3(10, 31, 28), Art.SEAL, 2)
					art.hoop(socket + Vector3.RIGHT * side * 5, Vector3.RIGHT, 9, 1.1, enamel, Art.STEEL, 12, 4)
					art.box(socket + Vector3.RIGHT * side * 5, Vector3(0.8, 1.6, 9), port_light, 0, Basis.IDENTITY, Art.LIGHT)
				if not over_well:
					var roof := Vector3((j - 4.5) * 49.5, 5 + side * 254, z)
					art.box(roof, Vector3(35, 6 + seed_value % 9, 30), Art.IRON.lerp(tint, 0.6), 1.7)
					for fin in 4:
						art.box(roof + Vector3(-13 + fin * 8, side * 6, 0), Vector3(5.6, 4, 24), Art.SEAL)
				var x := 24.5 + 49.0 * (i % 5)
				if i >= 5 or (x < 105 and absf(y - 5) < 65):
					continue
				var front := Vector3(side * x, y, 192 + seed_value % 6)
				art.box(front, Vector3(47, 47, 15), tint, 2)
				_cell(art, front + Vector3.BACK * 7.5, seed_value)
			if i % 3 == 0:
				_mast(art, Vector3(side * 248, 94, -243 + i * 46), Vector3.RIGHT * side, 32)
			for run in 3:
				var start := Vector3(side * 260, 5 + (i - 4.5) * 49.5 + run * 2.6, -280)
				art.rod(start, start + Vector3.BACK * 470, 1.05, Art.IRON, Art.STEEL, 6)
		# Supply trunks cross the module seams, then turn down the flank.
		for row in 5:
			var y := -193 + 99 * row
			var start := Vector3(side * (108 if row == 2 else 12), y, 213)
			for tube in 3:
				var bend := Vector3(side * (264 + tube * 3), y, 213)
				var offset := Vector3.UP * (tube - 1) * 3.2
				art.cable(PackedVector3Array([start + offset, bend + offset, bend + offset + Vector3.FORWARD * 494]), 1.28, Art.IRON if tube != 1 else Color("#796b5a"))
			for x in range(int(absf(start.x)) + 12, 246, 42):
				art.box(Vector3(side * x, y, 206), Vector3(6, 13, 20), Art.IRON, 1.0)
				art.box(Vector3(side * x, y, 216.5), Vector3(3, 7, 1.2), Color("#65f5bb"), 0, Basis.IDENTITY, Art.LIGHT)
			_radar(bay, art, Vector3(219 * side, 264, 126 - row * 90), 2.8, true)
		for i in 3:
			_radar(bay, art, Vector3(85 * side, 264, 72 - i * 134), 3.7)
			_battery(bay, art, Vector3(160 * side, 264, 148 - i * 173))
			_mast(art, Vector3(28 * side, 253, 10 - i * 110), Vector3.UP, 55 + 16 * i)
			_fixture(bay, "port_knuckle", Vector3(219 * side, -143 + 148 * i, 211))
			_fixture(bay, "port_exchanger", Vector3(171 * side, 118 - i * 49, 209), Basis(Vector3.RIGHT, PI * 0.5))
		for slot in 4:
			var jamb := Vector3(106 * side, 5, 210 + 6 * slot)
			art.box(jamb, Vector3(14, 111, 5.8), Art.IRON if slot % 2 else Art.SEAL, 1)
			art.box(Vector3(0, 5 + side * 52, jamb.z), Vector3(204, 9, 5.8), Art.IRON, 1)
			art.box(jamb + Vector3(-side * 7.1, 0, 0), Vector3(0.7, 78, 2.2), Color("#70ffd6"), 0, Basis.IDENTITY, Art.LIGHT)
		_windows(art, Vector3(0, 5 + side * 52, 231.3), 183, int(side + 1))
	art.box(Vector3(0, -116, 211), Vector3(141, 31, 10), Art.SEAL, 2.3)
	_paint(bay, "CT-%04d" % (address / 10), Vector3(0, -116, 216.1), 117, 24)

func _cell(art: IndustrialArt, at: Vector3, variant: int) -> void:
	var axis := Basis(Vector3.BACK, (variant % 4) * PI * 0.5)
	art.box(at, Vector3(39, 37, 1.5), Art.SEAL, 0.32)
	match variant % 7:
		0:
			art.rod(at, at + Vector3.BACK * 3, 16, Art.IRON, Art.FRAME, 12)
			art.hoop(at + Vector3.BACK * 3, Vector3.BACK, 11.8, 0.74, Color("#51eeb8"), Art.LIGHT, 16, 4)
			art.rod(at + Vector3.BACK * 3, at + Vector3.BACK * 5, 9, Art.SEAL, Art.STEEL, 8)
		1, 2:
			for k in 8:
				var rib := at + axis * Vector3(0, (k - 3.5) * 4.2, 1.4)
				art.box(rib, Vector3(35, 2.5, 2), Art.IRON, 0, axis, Art.STEEL)
				if k % 3 == 0:
					art.box(rib + axis * Vector3(-10, 0, 1.2), Vector3(9, 1, 0.5), port_light, 0, axis, Art.LIGHT)
		3, 4:
			for k in 4:
				var patch := at + axis * Vector3((k % 2 - 0.5) * 19, (k / 2 - 0.5) * 18, 1)
				art.box(patch, Vector3(17, 16, 4 + k), Art.IRON.lerp(enamel, 0.18 * k), 1, axis)
		_:
			for k in 5:
				var lane := at + axis * Vector3(k * 6 - 13, 0, 2)
				art.rod(lane - axis.y * 17, lane + axis.y * 17, 1.85, Art.IRON, Art.STEEL, 8)
				var cap := lane + axis.y * (variant % 9 - 4 + k)
				art.box(cap, Vector3(5, 13, 5), Art.SEAL, 0.65, axis)
				art.box(cap + Vector3.BACK * 2.6, Vector3(1.3, 8, 0.4), Color("#5ecda9"), 0, axis, Art.LIGHT)
	for k in 2:
		var feed := at + axis * Vector3(19 + k * 2.2, 0, 3)
		art.rod(feed - axis.y * 23, feed + axis.y * 23, 0.93, Art.ALLOY, Art.STEEL, 6)

func _cruiser(art: IndustrialArt, bay: StationHangar) -> void:
	# Swept, stepped armour flanks over recessed rows of lit habitation decks.
	for side: float in [-1, 1]:
		for i in 18:
			var width := 55.0 + i * 18
			var z := 166.0 - 29 * i
			var x := side * (96 + width * 0.5)
			var height := 25.0 + i * 1.65
			art.box(Vector3(x, 4, z), Vector3(width, height * 1.6, 31), Art.SEAL, 1.2)
			for deck: float in [-1, 1]:
				art.box(Vector3(x, 4 + deck * height * 0.67, z), Vector3(width + 12, height, 30), Art.ALLOY if i % 5 else enamel, 3.5)
				var surface := Vector3(x, 4 + deck * height * 1.17, z)
				for j in int(width / 32):
					var plate := surface + Vector3(side * (j * 32 + 16 - width * 0.5), 0, 0)
					var key := Atlas.roll(address, 730 + i * 15 + j, 11)
					art.box(plate, Vector3(30, 2.5 + key * 0.58, 24), Art.ALLOY.lerp(Art.IRON, key * 0.055), 1.1)
					if key < 4:
						art.box(plate + Vector3.UP * deck * 2.1, Vector3(22, 1.8, 16), Art.SEAL)
						for fin in 5:
							art.box(plate + Vector3(4 * (fin - 2), 3.4 * deck, 0), Vector3(2.3, 1.1, 14.2), Art.IRON)
			var edge := Vector3(side * (96 + width), 4, z)
			for j in 5:
				art.box(edge + Vector3(0, 0, j * 5 - 10), Vector3(1.5, 2.1, 3.4), port_light, 0, Basis.IDENTITY, Art.LIGHT)
			var roof := 4.0 + height * 1.17
			if i % 4 == 1:
				_mast(art, Vector3(side * (82 + width), roof, z), Vector3.UP, 30 + i)
			if i in [3, 9, 15]:
				var seat := Vector3(side * (63 + width), roof, z)
				art.box(seat + Vector3.UP * 4, Vector3(47, 17, 45), Art.IRON, 3.5)
				_battery(bay, art, seat + Vector3.UP * 12)
			if i in [2, 5, 8, 11, 14]:
				_radar(bay, art, Vector3(side * (73 + width), roof + 3, z), 2.6, true)
			if i in [6, 13]:
				_radar(bay, art, Vector3(side * (110 + i * 3), roof + 3, z), 3.9)
			if i in [3, 6, 9, 11, 15, 17]:
				_fixture(bay, "port_exchanger", Vector3(side * (90 + width * 0.51), roof + 4, z))
			if i > 5 and i % 2 == 0:
				var pod := Vector3(side * (109 + i * 9), roof + 4, z)
				art.box(pod, Vector3(56, 15, 40), Art.IRON, 2.7)
				art.box(pod + Vector3.UP * 8, Vector3(51, 4, 32), Art.ALLOY, 1.4)
				_windows(art, pod + Vector3.BACK * 20, 46, 20 + i)
		# Raised dorsal galleries, utility conduits and forward ranging spars.
		var cheek := Vector3(119 * side, 4, 183)
		art.box(cheek, Vector3(49, 64, 16), Art.IRON, 3)
		for level in 3:
			_windows(art, cheek + Vector3(0, 6 + 7 * level, 8), 42, 40 + level)
		for j in 3:
			var root := cheek + Vector3(side * (j - 1) * 12, -12, 8)
			_mast(art, root, Vector3.BACK, 31 + j * 11)
			var end := Vector3(314 * side, 74 + j * 2, -310)
			art.rod(Vector3((96 + 7 * j) * side, 39, 169), end + Vector3.RIGHT * side * j * 7, 2.2, Art.IRON if j else enamel)
		art.rail(Vector3(96 * side, 29, 181), Vector3(446 * side, 66, -331), Vector2(9, 9), enamel, Art.PAINT, 1)
		for deck: float in [-1, 1]:
			var nose := Vector3(143 * side, 4, 184)
			var stem := Vector3(459 * side, 4, -334)
			var near_edge := nose + Vector3.UP * deck * 30
			var far_edge := stem + Vector3.UP * deck * 64
			art.panel(near_edge, far_edge, stem + Vector3.UP * deck * 7, nose + Vector3.UP * deck * 7, Art.IRON, Art.STEEL, Vector3(side, 0, 0.61).normalized())
			art.rail(near_edge, far_edge, Vector2(6, 4), Art.ALLOY, Art.STEEL, 0.7)
			for rib in 24:
				var t := rib / 24.0
				var base := nose.lerp(stem, t) + Vector3.UP * deck * 7
				art.rail(base, near_edge.lerp(far_edge, t), Vector2(3, 3), enamel if rib % 5 == 0 else Art.ALLOY)
		art.box(Vector3(67 * side, 62, -92), Vector3(53, 27, 270), Art.IRON, 5)
		_radar(bay, art, Vector3(side * 48, 170, -148), 4.6)
		for j in 4:
			_mast(art, Vector3(side * (9 + 11 * j), 168, -185), Vector3.UP, 38 + (j * 23) % 51)
	art.box(Vector3(0, 3, -249), Vector3(220, 126, 194), Art.IRON, 11)
	art.box(Vector3(0, 52, 96), Vector3(136, 7, 66), Art.IRON, 2)
	var deck_mark := Node3D.new()
	deck_mark.transform = Transform3D(Basis(Vector3.RIGHT, -PI * 0.5), Vector3(0, 55.6, 96))
	bay.add_child(deck_mark)
	_paint(deck_mark, "CV-%04d" % (address / 10), Vector3.ZERO, 122, 32)
	for tier in 5:
		art.box(Vector3(0, 65 + tier * 23, -160), Vector3(183 - tier * 14, 26, 212 - tier * 34), Art.ALLOY, 4)
		art.box(Vector3(0, 67 + tier * 23, -54 - tier * 17), Vector3(164 - tier * 14, 6, 2), Art.SEAL)
		_windows(art, Vector3(0, 68 + tier * 23, -52 - tier * 17), 158 - tier * 14, tier)
		for side: float in [-1, 1]:
			var edge := Vector3(side * (87 - tier * 7), 65 + tier * 23, -57 - tier * 17)
			art.box(edge, Vector3(10, 20, 13), enamel, 1.6)
			art.box(edge + Vector3.BACK * 7, Vector3(3, 13, 1), Color("#ffd9a6"), 0, Basis.IDENTITY, Art.LIGHT)

func _spires(art: IndustrialArt, bay: StationHangar) -> void:
	# Offset city towers straddle the berth. The skybridges run above and
	# below the flight deck, leaving open space between the two spines.
	for side: float in [-1, 1]:
		var core := Vector3(156 * side, -32 * side, -32 - side * 26)
		art.box(core, Vector3(92, 507, 106), Art.SEAL, 8)
		for tier in range(-7, 8):
			var at := core + Vector3.UP * tier * 33.0
			var half := 70.0 - absf(tier) * 3.3
			var band := tier % 4 == 0
			art.box(at, Vector3(2 * half, 30, 134), Art.ALLOY if not band else enamel, 4.4)
			art.box(at + Vector3.UP * 10, Vector3(2 * half + 6, 4, 141), Art.IRON, 1.5)
			for j in 2:
				_windows(art, at + Vector3(0, j * 8 - 6, 67), half * 1.7, 2 * tier + j + 18)
			for direction: float in [-1, 1]:
				var end := at + Vector3(half * direction, 0, 0)
				art.box(end, Vector3(4, 13, 110), Art.SEAL, 1.1)
				for k in 8:
					art.box(end + Vector3(direction * 2.1, -2, k * 13 - 45), Vector3(0.4, 2, 8), port_light, 0, Basis.IDENTITY, Art.LIGHT)
		for ridge in 3:
			var rib := core + Vector3(side * (54 + ridge * 7), 0, -18 + ridge * 16)
			art.box(rib, Vector3(12, 491 - ridge * 29, 14), Art.IRON, 2.4)
			art.rod(rib + Vector3.DOWN * 241, rib + Vector3.UP * 247, 3.3, enamel, Art.PAINT)
			_mast(art, core + Vector3(0, 252, (ridge - 1) * 31), Vector3.UP, 54 + (ridge % 2) * 68)
		for direction: float in [-1, 1]:
			_radar(bay, art, core + Vector3(direction * 31, 254, 3), 3.4)
			_radar(bay, art, core + Vector3(direction * 32, 254, -37), 2.6, true)
			art.rail(Vector3(side * 77, direction * 30, -30), core + Vector3(0, direction * 161, 0), Vector2(20, 24), Art.IRON, Art.STEEL, 2)
		var dock := Vector3(side * 115, 5, 37)
		art.box(dock, Vector3(54, 112, 178), Art.IRON, 6)
		_battery(bay, art, dock + Vector3(0, 56, 59))
		_fixture(bay, "port_knuckle", dock + Vector3(0, 26, 91))
		for level in [-4, 4]:
			_fixture(bay, "port_exchanger", core + Vector3(side * 62, 33 * level, 22), Basis(Vector3.BACK, -side * PI * 0.5))
		var bridge := Vector3(0, side * 130, -41)
		art.box(bridge, Vector3(241, 25, 48), Art.IRON, 4)
		art.box(bridge + Vector3.UP * 12, Vector3(220, 7, 50), Art.ALLOY, 1.0)
		_windows(art, bridge + Vector3.BACK * 24, 201, int(51 + side))
		for i in 12:
			var start := bridge + Vector3(-102 + i * 17, -9, 25)
			art.rail(start, start + Vector3(16, 18, 0), Vector2(1.7, 1.7), enamel)
		art.box(bridge + Vector3.BACK * 28, Vector3(104, 21, 5), Art.SEAL, 1.7)
		_paint(bay, "NORTH" if side > 0 else "SOUTH", bridge + Vector3.BACK * 30.6, 86, 15)

func _sunpetal(art: IndustrialArt, bay: StationHangar) -> void:
	var brass := Color("#bd8141")
	for side: float in [-1, 1]:
		art.box(Vector3(side * 118, 0, -35), Vector3(52, 133, 267), Art.IRON, 9)
		art.box(Vector3(0, side * 69, -35), Vector3(201, 33, 219), brass, 6)
		_windows(art, Vector3(0, side * 68, 75), 171, int(10 + side))
		_radar(bay, art, Vector3(side * 72, 86, 45), 3.4)
		_radar(bay, art, Vector3(side * 117, 67, -120), 3.2, true)
		_battery(bay, art, Vector3(side * 118, 68, 67))
		_fixture(bay, "port_exchanger", Vector3(side * 118, -13, 99), Basis(Vector3.RIGHT, PI * 0.5))
	# Paired leaves share an exposed radial coolant spine. Each successive
	# hinge pitches back so specular highlights travel across the fan.
	const SPAN := [18.0, 30.0, 43.0, 51.0, 54.0, 48.0, 36.0, 19.0]
	for i in 6:
		var frame := Basis(Vector3.BACK, i * TAU / 6.0 + PI / 6.0)
		var origin := Vector3(0, 0, -25)
		var root := origin + frame.x * 79
		art.rod(root, root + frame.x * 71, 18, brass, Art.STEEL, 12, 12)
		var hinge := origin + frame.x * 124
		_fixture(bay, "port_knuckle", hinge + Vector3.BACK * 13, frame)
		for j in SPAN.size():
			var tilt := frame * Basis(Vector3.UP, j * 0.085 - 0.13)
			var end := hinge + tilt.x * 29
			var mid := (end + hinge) * 0.5
			var width: float = SPAN[j]
			art.rail(hinge, end, Vector2(8, 8), Art.IRON, Art.FRAME, 1)
			art.rod(hinge - frame.y * width, hinge + frame.y * width, 1.4, brass)
			for side: float in [-1, 1]:
				var center := mid + frame.y * side * (5 + width * 0.5)
				art.box(center, Vector3(28.6, width, 3.6), brass, 0.55, tilt, Art.STEEL)
				var panel := center + tilt.z * 1.9
				art.box(panel, Vector3(26.5, width - 1.6, 0.5), Color("#214286") if j % 2 else Color("#1f3366"), 0, tilt, Art.STEEL)
				for k in 5:
					art.box(panel + tilt.x * (k - 2) * 4.5 + tilt.z * 0.32, Vector3(0.24, width - 2, 0.12), Art.ALLOY, 0, tilt)
				art.box(panel + tilt.z * 0.37, Vector3(27, 0.56, 0.25), brass, 0, tilt)
				art.box(center + frame.y * side * (width * 0.5 + 0.4), Vector3(27, 1.2, 3), Art.IRON, 0, tilt)
			art.box(mid + tilt.z * 4.1, Vector3(24, 1, 0.4), Color("#9be8ff"), 0, tilt, Art.LIGHT)
			hinge = end
		_mast(art, hinge, frame.x, 24)

func _bulkheads(art: IndustrialArt, side: float, light: Color) -> void:
	for i in 8:
		var z := 132 - 32 * i
		var post := Vector3(side * 62, 2, z)
		art.box(post, Vector3(7, 64, 31.4), Art.IRON.lerp(enamel, 0.45), 0.7)
		art.box(post - Vector3.RIGHT * side * 3.6, Vector3(1, 41, 26), Art.SEAL, 0.3)
		for j in 8:
			var rib := post + Vector3(-4.4 * side, -17 + 5 * j, 0)
			if i % 3 == 0:
				art.box(rib, Vector3(1.6, 2.9, 24), Art.IRON, 0.32)
			else:
				art.box(rib, Vector3(1, 4.6, 22), Art.IRON.lerp(enamel, 0.27), 0.16, Basis.IDENTITY, Art.GLASS if j in [3, 6] else Art.PAINT)
				if j in [3, 6]:
					art.box(rib + Vector3(-0.6 * side, 1.6, 0), Vector3(0.25, 0.38, 18), light, 0, Basis.IDENTITY, Art.LIGHT)
		for j in 3:
			var pipe := post + Vector3(-5.4 * side, 0, j * 1.35 - 14)
			art.rod(pipe + Vector3.DOWN * 27, pipe + Vector3.UP * 28, 0.52, enamel if j == 1 else Art.ALLOY)
		art.box(Vector3(54 * side, 33, z), Vector3(16, 4.5, 31.7), Art.IRON, 0.45)
		art.box(Vector3(48 * side, 30.65, z), Vector3(1.2, 0.25, 23), light, 0, Basis.IDENTITY, Art.LIGHT)

func _stacks(art: IndustrialArt, side: float, light: Color) -> void:
	for i in 6:
		for level in 2:
			var base := Vector3(66 * side, -10 + 21 * level, 129 - 30 * i)
			art.box(base, Vector3(28, 2, 27), Art.IRON, 0.43)
			art.box(base + Vector3.UP, Vector3(25, 0.32, 24), enamel)
			art.hoop(base + Vector3.UP * 1.2, Vector3.UP, 9.8, 0.11, light, Art.LIGHT, 32, 4)
			for end: float in [-1, 1]:
				var foot := base + Vector3(12 * side, -1, end * 12)
				art.rail(foot, foot + Vector3(-21 * side, 0, 0), Vector2(1.2, 1.2), Art.ALLOY)
				interior.pier(art, foot, -25.325 if level == 0 else -9.0, 0.88, roman_piers)
				art.box(base + Vector3(-14 * side, 0, end * 8), Vector3(0.3, 0.36, 8), light, 0, Basis.IDENTITY, Art.LIGHT)

func mark_pad(slip: Node3D, side: float) -> void:
	if district != null:
		district.support_pad(slip)
	if pad == 0 or shell == Shell.NIGHTBLOOM:
		return
	var art := Art.new()
	var light := port_light if side < 0 else starboard_light
	if pad == 1:
		art.hoop(Vector3.UP * 0.054, Vector3.UP, 12.35, 0.069, light, Art.LIGHT, 48, 5)
		art.hoop(Vector3.UP * 0.054, Vector3.UP, 12.75, 0.068, enamel, Art.PAINT, 48, 5)
	for edge: float in [-1, 1]:
		art.box(Vector3(edge * 13.2, 0.045, 0), Vector3(0.52, 0.08, 33), enamel)
		for i in 11:
			art.box(Vector3(edge * 12.65, 0.062, (i - 5) * 3), Vector3(0.47, 0.06, 1.62), light, 0, Basis(Vector3.UP, edge * 0.35), Art.LIGHT if i % 3 == 0 else Art.PAINT)
		if pad == 2:
			for z: float in [-15.5, 15.5]:
				art.box(Vector3(edge * 7, 0.05, z), Vector3(10, 0.08, 0.68), light, 0, Basis.IDENTITY, Art.LIGHT)
	slip.add_child(art.instance(interior.lining))

func dress_bridge(bridge: Node3D) -> void:
	if district != null:
		district.fit_crane(bridge)
	if crane == 0 or shell == Shell.NIGHTBLOOM:
		return
	var art := Art.new()
	for face: float in [-1, 1]:
		var z := face * 3.65
		for side: float in [-1, 1]:
			var center := Vector3(side * 28, 0, z)
			if crane == 1:
				art.box(center, Vector3(44, 3.6, 0.58), enamel, 0.18)
				for i in 11:
					art.box(center + Vector3(4 * (i - 5), 0, face * 0.31), Vector3(2.92, 1.93, 0.18), Art.IRON, 0.06)
			else:
				for i in 12:
					var start := center + Vector3((i - 6) * 3.6, -1.8 if i % 2 else 1.8, 0)
					art.rail(start, start + Vector3(3.6, -2 * start.y, 0), Vector2(0.49, 0.52), enamel)
			for dy: float in [-2, 2]:
				art.box(center + Vector3.UP * dy, Vector3(44, 0.36, 0.78), Art.ALLOY, 0.07)
			art.box(center + Vector3(0, -2.23, 0), Vector3(18, 0.13, 0.34), starboard_light, 0, Basis.IDENTITY, Art.LIGHT)
	bridge.add_child(art.instance(interior.lining))
