extends RefCounted
## Station-space pressure hall. Only the load contacts are common to Astra:
## the shell, platforms, crane bearings and roof are built without its steelwork.
const Art := preload("res://scripts/industrial_art.gd")
const SIDES := [-1.0, 1.0]
const HALF_WELL := Vector2(20, 25)
const STONE := 0.57
const INSET := 0.68
const SURFACES := {
	"ignis": preload("res://assets/ground/ignis_basalt.png"),
	"cryo": preload("res://assets/ground/cryo_snow.png"),
	"vespera": preload("res://assets/ground/vespera_surface.png"),
	"thalassa": preload("res://assets/ground/sea_detail.png"),
	"kharon": preload("res://assets/ground/kharon_surface.png")
}
var lining := ShaderMaterial.new()
var world := ""
var enamel: Color
var rim: Color
var lights: Array[Color]
var plates: Texture2D
var profile: int
var hall_lights := Vector3(32.57, 0, 0)
var feet := PackedVector3Array()
var shadows := PackedVector3Array()

func build(bay: StationHangar, terminal: Node3D) -> void:
	var port := bay.architecture
	profile = port.shell
	enamel = port.enamel
	lights = [port.port_light, port.starboard_light]
	rim = Art.ALLOY.lerp(enamel, 0.34)
	plates = port.cladding.get_shader_parameter("port_plate_map")
	if port.district != null:
		world = port.district.world
		rim = {"ignis": Color("#d18a52"), "cryo": Color("#d8f8ff"), "vespera": Color("#b09cc9"),
			"thalassa": Color("#84c4c1"), "kharon": Color("#e5b66b")}[world]
	elif profile == port.Shell.SUNPETAL:
		rim = Color("#d79852")
	lining.shader = preload("res://shaders/port_interior.gdshader")
	lining.set_shader_parameter("cladding", plates)
	lining.set_shader_parameter("terrain", SURFACES.get(world, plates))
	lining.set_shader_parameter("inlay", preload("res://assets/textures/port_inlay.png"))
	lining.set_shader_parameter("biome", SectorCatalog.AVAILABLE.find(world))
	lining.set_shader_parameter("wear", port.wear)
	lining.set_shader_parameter("port", lights[0])
	lining.set_shader_parameter("starboard", lights[1])
	if port.skylight:
		lining.set_shader_parameter("well_z", port.well_z)
		hall_lights.y = port.well_top
		hall_lights.z = port.well_z
	var shell := Art.new()
	var legs := Art.new()
	shell.box(Vector3(0, -29, 50), Vector3(176, 7, 404), Art.SEAL, 1.0)
	shell.box(Vector3(0, 8, -149), Vector3(174, 3, 72), enamel, 0.45)
	shell.box(Vector3(0, 39, 152), Vector3(176, 14, 4), enamel, 1.0)
	for side: float in SIDES:
		_gallery(shell, bay, side)
		for slip in bay.REPAIR_SLIPS:
			_platform(shell, legs, bay, slip.pos * Vector3(side, 1, 1), false)
		for rack: Vector3 in bay.AFT_RACKS:
			_platform(shell, legs, bay, rack * Vector3(side, 1, 1), true)
		for z: float in bay.Fittings.SUPPORT_Z:
			var crown := Vector3(side * 48, 21.9, z)
			var bearing := Vector3(side * 40.5, 21.9, z)
			pier(legs, crown, bay.APRON, 1.14, port.roman_girders)
			_lintel(legs, crown, bearing, port.roman_girders)
			legs.rail(crown + Vector3.DOWN * 6, bearing, Vector2(0.75, 0.86), rim, Art.STEEL, 0.1)
	_roof(shell, bay)
	var hall := shell.instance(lining)
	hall.name = "PressureHall"
	terminal.add_child(hall)
	terminal.move_child(hall, 0)
	var piers := legs.instance(lining)
	piers.name = "PlatformPiers"
	piers.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	terminal.add_child(piers)
	StageArt.contacts(terminal, feet, Vector2(5.3, 5.3), 0.94)
	StageArt.contacts(terminal, shadows, Vector2(26, 33), 0.79)

func coat_deck(mat: ShaderMaterial) -> void:
	mat.set_shader_parameter("yard", 6)
	mat.set_shader_parameter("chitin_map", plates)
	mat.set_shader_parameter("port_enamel", enamel)

func _gallery(art: IndustrialArt, bay: StationHangar, side: float) -> void:
	var port := bay.architecture
	var light := lights[0 if side < 0 else 1]
	art.box(Vector3(side * 89, 8, 2), Vector3(14, 76, 304), Art.SEAL, 1.1)
	art.box(Vector3(side * 86, -7, 201), Vector3(12, 42, 98), enamel, 1.2)
	for j in 24:
		var z := 241.75 - j * 16.5
		var open := j < 6
		var foot := Vector3(side * 80, bay.APRON, z)
		art.box(Vector3(side * 49.3, bay.APRON - 0.22, z), Vector3(71.2, 0.44, 16.46), enamel.lerp(Art.IRON, 0.54), 0.08)
		for x: float in [18.8, 57]:
			var trench := Vector3(side * x, bay.APRON, z)
			art.box(trench, Vector3(1.84, 0.04, 16.45), Art.SEAL, 0, Basis.IDENTITY, Art.STEEL)
			for k in 14:
				art.box(trench + Vector3(0, 0.04, (k - 6.5) * 1.16), Vector3(1.6, 0.07, 0.58), rim, 0, Basis.IDENTITY, Art.STEEL)
		for x: float in [14.6, 53.5, 76]:
			art.box(Vector3(side * x, bay.APRON, z), Vector3(0.21, 0.045, 15.8), light if x < 15 else rim, 0, Basis.IDENTITY, Art.SIGNAL if x < 15 else Art.STEEL)
		for offset: float in [-4, 4]:
			art.box(Vector3(side * 12.5, -24.83, z + offset), Vector3(0.57, 0.16, 3.2), light, 0, Basis.IDENTITY, Art.LIGHT)
		var top := 14.6 if open else 33.5
		var post := Vector3(foot.x, top, z + 7.6)
		pier(art, post, foot.y, 1.36, port.roman_girders)
		var arm := Vector3(side * 68, top, post.z)
		_lintel(art, post, arm, port.roman_girders)
		art.rail(post - Vector3.UP * 11, arm, Vector2(1.2, 1.35), rim, Art.STEEL, 0.19)
		art.box(arm - Vector3.UP * 0.69, Vector3(3.3, 0.22, 1.5), light, 0, Basis.IDENTITY, Art.LIGHT)
		for row in (2 if open else 3):
			var panel := Vector3(side * (79.8 if open else 81.6), -15 + row * 19, z)
			art.box(panel, Vector3(1.7, 18.6, 14.8), enamel, 0.48)
			var face := panel - Vector3.RIGHT * side
			art.box(face, Vector3(0.48, 9.5, 12.6), Art.SEAL, 0.18)
			for k in 4:
				var pane := face + Vector3(-side * 0.27, 0, (k - 1.5) * 3)
				art.box(pane, Vector3(0.21, 8.4, 2.65), light, 0, Basis.IDENTITY, Art.GLASS)
			art.box(face + Vector3(-side * 0.4, -5, 0), Vector3(1.7, 0.54, 13.4), rim, 0.12)
		if not open:
			for x: float in [26, 52, 74]:
				var at := Vector3(side * x, 32.85, z)
				art.box(at, Vector3(1.66, 0.53, 9.4), Art.SEAL, 0.11)
				art.box(at + Vector3.DOWN * 0.28, Vector3(0.86, 0.18, 8.53), light.lerp(Color.WHITE, 0.6), 0, Basis.IDENTITY, Art.LIGHT)
				art.rod(at, at + Vector3.UP * 9, 0.16, rim, Art.STEEL, 6)
		if world.is_empty() and not open:
			var fascia := Vector3(side * 78.4, 22, z)
			match profile:
				port.Shell.SUNPETAL:
					for i in 5:
						art.box(fascia + Vector3(0, 0, (i - 2) * 2.65), Vector3(0.66, 16, 2.53), Color("#2a4880"), 0.12, Basis(Vector3.UP, side * 0.32), Art.STEEL)
					art.hoop(fascia - Vector3.RIGHT * side, Vector3.RIGHT, 5.6, 0.38, rim)
				port.Shell.CRUISER:
					for i in 4:
						art.box(fascia + Vector3(-side * i * 0.61, i * 2.81 - 5, 0), Vector3(3, 2.62, 13.9), rim if i % 2 else enamel, 0.31)
				port.Shell.SPIRES:
					for k in 3:
						var toe := fascia + Vector3(0, -37, (k - 1) * 2.6)
						art.rod(toe, toe + Vector3.UP * 44, 1.32 - k * 0.26, rim if k != 1 else light, Art.STEEL if k != 1 else Art.LIGHT)
				port.Shell.RING:
					art.hoop(fascia, Vector3.RIGHT, 6.7, 0.83, rim)
					art.hoop(fascia, Vector3.RIGHT, 5.9, 0.13, light, Art.LIGHT)
	for i in 6:
		var at := Vector3(side * (12 + 12 * i), 4, -147)
		art.box(at, Vector3(11.66, 43, 2.5), enamel, 0.65)
		for y: float in [-16, -13, 13, 16]:
			art.box(at + Vector3(0, y, 1.3), Vector3(10, 0.52, 0.6), light if absf(y) > 14 else rim, 0, Basis.IDENTITY, Art.LIGHT if absf(y) > 14 else Art.STEEL)
	for z: float in [132, 44, -56]:
		var hanger := Vector3(side * 35, 25.05, z + (8 if side < 0 else 0))
		art.box(hanger, Vector3(18, 1, 3), rim, 0.15)
		for dx: float in [-7.8, 7.8]:
			var start := hanger + Vector3.RIGHT * dx
			art.rail(start, start + Vector3.UP * 17, Vector2(1.2, 1.35), enamel, Art.PAINT, 0.14)

func _platform(art: IndustrialArt, legs: IndustrialArt, bay: StationHangar, at: Vector3, rack: bool) -> void:
	shadows.append(Vector3(at.x, bay.APRON + 0.018, at.z))
	var width := 17.72 if rack else 29.0
	var length := 28.5 if rack else 36.0
	var depth := 1.1 if rack else 1.45
	var rows := [-12.24, 12.24]
	if rack:
		rows = [-0.78, -10.77] if is_equal_approx(at.y, 2.78) else [-10.2, 10.2]
	art.box(at - Vector3.UP * depth * 0.5, Vector3(width, depth, length), enamel, 0.18)
	for j in 5:
		var brace := at + Vector3(0, -depth, (j - 2) * length * 0.19)
		art.box(brace, Vector3(width - 1, 0.68, 0.9), Art.SEAL, 0.11, Basis.IDENTITY, Art.STEEL)
		art.box(brace - Vector3.UP * 0.35, Vector3(width - 1.4, 0.11, 0.65), rim, 0, Basis.IDENTITY, Art.STEEL)
	var light := lights[0 if at.x < 0 else 1]
	for edge: float in SIDES:
		var center := at + Vector3(edge * (7.06 if rack else 11.02), -depth, 0)
		_lintel(legs, center - Vector3.BACK * (length * 0.48), center + Vector3.BACK * (length * 0.48), bay.architecture.roman_girders)
		for dz: float in rows:
			var crown := center + Vector3.BACK * dz
			pier(legs, crown, bay.APRON, 0.79 if rack else 1.18, bay.architecture.roman_piers)
		for j in 6:
			var lip := at + Vector3(edge * (width * 0.5 - 0.1), -depth * 0.51, (j - 2.5) * length / 6)
			art.box(lip, Vector3(0.44, 0.67, length / 6 - 0.28), rim, 0.09)
			art.box(lip + Vector3.RIGHT * edge * 0.23, Vector3(0.09, 0.19, length * 0.13), light, 0, Basis.IDENTITY, Art.LIGHT)

func _lintel(art: IndustrialArt, a: Vector3, b: Vector3, roman: bool) -> void:
	var edge := (b - a).normalized().cross(Vector3.UP)
	var length := a.distance_to(b)
	art.rail(a, b, Vector2(1.58, 1.19), Art.WHITE if roman else enamel, STONE if roman else Art.PAINT, 0.12)
	for side: float in SIDES:
		var lip := Vector3.UP * 0.49 * side
		art.rail(a + lip, b + lip, Vector2(2.08, 0.21), rim, Art.STEEL, 0.04)
		var face := edge * side * 0.8
		if roman:
			var count := ceili(length / 1.1)
			for k in count:
				var tooth := a.lerp(b, (k + 0.5) / count) + face
				art.rail(tooth - Vector3.UP * 0.24, tooth + Vector3.UP * 0.24, Vector2(0.34, 0.34), Art.WHITE, STONE)
		else:
			art.rail(a + face, b + face, Vector2(0.12, 0.16), lights[0 if side < 0 else 1], Art.LIGHT)

func pier(art: IndustrialArt, crown: Vector3, floor_y: float, r: float, roman: bool) -> void:
	var foot := Vector3(crown.x, floor_y, crown.z)
	feet.append(foot + Vector3.UP * 0.035)
	var rise := Vector3.UP * r
	var light := lights[0 if crown.x < 0 else 1]
	if roman:
		art.box(foot + rise * 0.27, Vector3(3.24, 0.56, 3.24) * r, Art.WHITE, r * 0.08, Basis.IDENTITY, STONE)
		art.box(crown - rise * 0.25, Vector3(3.24, 0.53, 3.24) * r, Art.WHITE, r * 0.08, Basis.IDENTITY, STONE)
		for i in 4:
			var p := rise * (0.49 + i * 0.21)
			var radius := r * (1.49 - i * 0.13)
			art.rod(foot + p, foot + p + rise * 0.24, radius, rim if i == 1 else Art.WHITE, STONE, 24, radius - r * 0.1)
			art.rod(crown - p, crown - p - rise * 0.24, radius, rim if i == 2 else Art.WHITE, STONE, 24, radius - r * 0.11)
		# Recessed flutes and tapered arrises, not a texture painted on a cylinder.
		for i in 64:
			var u := Vector3(cos(i * TAU / 64), 0, sin(i * TAU / 64))
			var v := Vector3(cos((i + 1) * TAU / 64), 0, sin((i + 1) * TAU / 64))
			u *= r * (0.87 if i % 4 == 2 else 1.0)
			v *= r * (0.87 if i % 4 == 1 else 1.0)
			art.panel(foot + rise + u, crown - rise + u * 0.86, crown - rise + v * 0.86, foot + rise + v, Art.WHITE, STONE)
		return
	match world:
		"ignis":
			art.rod(foot, crown, r, Art.SEAL, Art.FRAME, 10, r * 0.76)
			for i in 5:
				var rib := Basis(Vector3.UP, TAU * i / 5).z * r
				art.rod(foot + rib, crown + rib * 0.8, r * 0.18, light, INSET, 6)
			for t: float in [0.06, 0.16, 0.46, 0.83, 0.92]:
				var collar := foot.lerp(crown, t)
				art.rod(collar, collar + rise * 0.59, r * 1.4, rim, Art.STEEL, 12)
		"cryo":
			for i in 6:
				var spoke := Basis(Vector3.UP, TAU * i / 6).z * r
				var knee := foot.lerp(crown, 0.28 + (i % 3) * 0.19) + spoke * 0.5
				art.rod(foot + spoke, knee, r * 0.67, rim, Art.PAINT, 5, r * 0.42)
				art.rod(knee, crown + spoke, r * 0.42, enamel if i % 2 else rim, Art.PAINT, 5, r * 0.8)
				art.rod(knee + spoke * 0.41, crown + spoke * 1.7, r * 0.055, light, Art.LIGHT, 4)
		"vespera":
			for side: float in SIDES:
				var x := Vector3.RIGHT * side * r * 0.64
				art.rail(foot + x, crown + x, Vector2(0.79, 1.64) * r, enamel, Art.PAINT, 0.14)
				art.rail(foot + x * 1.61, crown + x * 1.61, Vector2(0.13, 0.43) * r, lights[0 if side < 0 else 1], Art.LIGHT)
			art.rod(foot, crown, r * 0.21, light, INSET, 6)
		"thalassa":
			art.rod(foot, crown, r * 0.94, enamel, INSET, 16)
			for i in 6:
				var p := foot.lerp(crown, (i + 0.5) / 6)
				art.hoop(p, Vector3.UP, r, r * 0.16, rim, Art.STEEL, 12, 5)
			for side: float in SIDES:
				var rib := Vector3.RIGHT * side * r
				art.rod(foot + rib, crown + rib, r * 0.23, rim)
		"kharon":
			art.rod(foot, crown, r * 1.48, enamel, Art.PAINT, 6, r * 0.76)
			for i in 3:
				var p := crown - rise * (i + 1) * 0.57
				art.box(p, Vector3(3.34 - i * 0.48, 0.54, 3.34 - i * 0.48) * r, rim, 0.09)
			for side: float in SIDES:
				art.rail(foot + Vector3.RIGHT * side * r * 1.3, crown + Vector3.RIGHT * side * r * 0.67, Vector2(0.17, 0.24), light, Art.LIGHT)
		_:
			var sides := 6 + profile * 2
			art.rod(foot, crown, r, enamel, Art.PAINT, sides, r * 0.76)
			for i in 4:
				var offset := Basis(Vector3.UP, PI * 0.5 * i).z * r
				art.rail(foot + offset, crown + offset * 0.8, Vector2(0.34, 0.52) * r, rim, Art.STEEL, 0.07)
			for t: float in [0.13, 0.77, 0.83]:
				var band := foot.lerp(crown, t)
				art.rod(band, band + rise * 0.27, 1.24 * r, light, Art.SIGNAL, sides)
	for side: float in SIDES:
		var at := foot if side > 0 else crown
		art.rod(at, at + rise * side * 0.83, r * 1.78, rim, Art.STEEL, 10, r * 1.32)

static func open_slab(art: IndustrialArt, y: float, height: float, half_width: float, start: float, end: float, z: float, tint: Color) -> void:
	for side: float in SIDES:
		var x := side * (half_width + HALF_WELL.x) * 0.5
		art.box(Vector3(x, y, (start + end) * 0.5), Vector3(half_width - HALF_WELL.x, height, end - start), tint)
		var edge := z + side * HALF_WELL.y
		var limit := start if side < 0 else end
		art.box(Vector3(0, y, (edge + limit) * 0.5), Vector3(2 * HALF_WELL.x, height, absf(edge - limit)), tint)

func _roof(art: IndustrialArt, bay: StationHangar) -> void:
	var port := bay.architecture
	if port.skylight:
		open_slab(art, 45, 6, 88, -150, 150, port.well_z, enamel)
		_skylight(bay, port.well_z, port.well_top)
	else:
		art.box(Vector3(0, 45, 0), Vector3(176, 6, 300), enamel, 0.24)
	# Keep the telescope, carrier and armour footprints clear of the lantern.
	if port.shell in [port.Shell.RING, port.Shell.SPIRES, port.Shell.CRUISER, port.Shell.SUNPETAL]:
		for side: float in SIDES:
			for j in 10:
				var center := Vector3(54 * side, 48.0, 134 - j * 29.7)
				art.box(center, Vector3(56, 1.8, 28.6), Art.IRON, 0.62)
				art.box(center + Vector3.UP * 0.89, Vector3(46, 0.68, 24), Art.SEAL, 0.22)
				for k in 8:
					var fin := center + Vector3((k - 3.5) * 5.4, 1.24, 0)
					art.box(fin, Vector3(4.72, 1.4, 21.7), enamel if k % 4 else rim, 0.25)
			for k in 3:
				var start := Vector3(side * (22 + k * 1.37), 48.2, -147)
				art.rod(start, start + Vector3.BACK * 294, 0.66, rim if k == 0 else Art.SEAL)
	for i in 12:
		var z := -137.5 + i * 25
		var well := port.skylight and absf(z - port.well_z) < HALF_WELL.y
		for side: float in SIDES:
			var light := lights[0 if side < 0 else 1]
			for j in range(2 if well else 0, 8):
				var a := Vector3(side * j * 10, 41.85, z)
				var b := a + Vector3.RIGHT * side * 10
				match port.ceiling:
					port.Ceiling.COFFERED:
						var mid := (a + b) * 0.5
						art.box(mid + Vector3.DOWN * 1.3, Vector3(9.86, 2.81, 24.85), rim, 0.48)
						art.box(mid + Vector3.DOWN * 2.73, Vector3(8.83, 0.12, 23.8), Art.SEAL)
						art.box(mid + Vector3.DOWN * 2.79, Vector3(7.11, 0.25, 22.1), enamel, 0.08)
						for k: float in SIDES:
							art.box(mid + Vector3(k * 4.71, -3.4, 0), Vector3(0.54, 1.58, 24.95), rim, 0.09)
					port.Ceiling.BARREL:
						a.y -= 8.0 * pow(j / 8.0, 2)
						b.y -= 8.0 * pow((j + 1) / 8.0, 2)
					port.Ceiling.FOLDED:
						a.y -= (j % 2) * 6.4
						b.y -= ((j + 1) % 2) * 6.4
					port.Ceiling.COVED:
						a.y -= 7.6 * pow(j / 8.0, 5)
						b.y -= 7.6 * pow((j + 1) / 8.0, 5)
				var span := Vector3.BACK * 12.5
				if port.ceiling != port.Ceiling.COFFERED:
					art.panel(a - span, b - span, b + span, a + span, enamel if j % 2 else rim, Art.PAINT, (b - a).cross(Vector3.BACK).normalized() * side)
				var rib := span - Vector3.UP * (3.61 if port.ceiling == port.Ceiling.COFFERED else 0.34)
				art.rail(a + rib, b + rib, Vector2(1.25, 1.32), rim, Art.STEEL, 0.15)
				art.rail(a + rib + Vector3.DOWN * 0.69, b + rib + Vector3.DOWN * 0.69, Vector2(0.44, 0.12), light, Art.LIGHT)
				if j in [2, 5, 7]:
					var point := a + Vector3.RIGHT * side * 0.27
					art.rail(point - span, point + span, Vector2(0.55, 0.76), Art.SEAL)
					art.rail(point - span + Vector3.DOWN * 0.4, point + span + Vector3.DOWN * 0.4, Vector2(0.26, 0.13), light, Art.LIGHT)

func _skylight(bay: StationHangar, z: float, top: float) -> void:
	var frame := Art.new()
	var panes := Art.new()
	var ridge := Vector3(0, top + 8, z)
	var span := Vector3.BACK * HALF_WELL.y
	for side: float in SIDES:
		var curb := Vector3(side * HALF_WELL.x, top, z)
		var base := 33.0
		var center := Vector3(0, (base + top) * 0.5, z)
		frame.box(center + Vector3.RIGHT * side * 20.6, Vector3(1.2, top - base, 52), enamel)
		frame.box(center + span * side + Vector3.BACK * side * 0.6, Vector3(40, top - base, 1.2), enamel)
		for y in range(34, int(top), 12):
			var corner := Vector3(side * 19.75, y, z)
			frame.rail(corner - span, corner + span, Vector2(0.56, 0.4), lights[0], Art.LIGHT)
			frame.box(Vector3(0, y, z + side * 24.75), Vector3(40, 0.4, 0.56), lights[1], 0, Basis.IDENTITY, Art.LIGHT)
		panes.panel(curb - span, curb + span, ridge + span, ridge - span, rim)
		panes.triangle(curb + side * span, ridge + side * span, Vector3(-curb.x, top, z) + side * span, rim, Vector3.BACK * side)
		frame.rail(curb - span, curb + span, Vector2(2.1, 1.45), rim, Art.STEEL, 0.16)
		for j in 6:
			var clamp_at := curb + Vector3(side * 0.76, 0, 10 * j - 25)
			frame.box(clamp_at, Vector3(4.6, 2.6, 2.45), Art.IRON, 0.34)
			frame.box(clamp_at + Vector3.UP * 1.33, Vector3(2.5, 0.28, 0.72), lights[0 if side < 0 else 1], 0, Basis.IDENTITY, Art.SIGNAL)
		frame.rail(curb + span * side, Vector3(-curb.x, top, z) + span * side, Vector2(1.5, 1.3), rim, Art.STEEL, 0.13)
		for i in 11:
			var offset := Vector3.BACK * (i - 5) * 5
			frame.rail(curb + offset, ridge + offset, Vector2(0.62 if i % 5 == 0 else 0.29, 0.8), rim, Art.STEEL, 0.06)
		for j in 4:
			var bar := curb.lerp(ridge, 0.25 * (j + 1))
			if j < 3 or side > 0:
				frame.rail(bar - span, bar + span, Vector2(0.29, 0.45), rim, Art.STEEL)
	var lantern := frame.instance(lining)
	lantern.name = "RoofLantern"
	var glass := StandardMaterial3D.new()
	glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glass.cull_mode = BaseMaterial3D.CULL_DISABLED
	glass.albedo_color = Color(0.22, 0.54, 0.72, 0.24)
	glass.metallic = 0.32
	glass.roughness = 0.09
	glass.emission_enabled = true
	glass.emission = Color("#386287")
	var window := panes.instance(glass)
	window.name = "Glazing"
	lantern.add_child(window)
	var spill := SpotLight3D.new()
	spill.position = Vector3(0, 42, z)
	spill.rotation.x = -PI * 0.5
	spill.light_color = Color("#a5d9ff")
	spill.light_energy = 4.2
	spill.spot_angle = 27
	spill.spot_range = 91
	spill.spot_attenuation = 0.45
	lantern.add_child(spill)
	bay.high_detail_nodes.append(spill)
	bay.add_child(lantern)
