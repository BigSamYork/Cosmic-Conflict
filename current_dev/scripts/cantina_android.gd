extends Node3D
## Ilex-7, Vespera's retired night-line conductor. Units match the costume builder.
const Art := preload("res://scripts/industrial_art.gd")
const SundayActor := preload("res://scripts/sunday_actor.gd")
const IVORY := Color("#d3c6a8")
const BLACK := Color("#151b21")
const BLUE := Color("#23516a")
const IRON := Color("#667784")
const BRONZE := Color("#b87842")
const LAMP := Color("#67edfc")
const GOLD := Color("#ffb85c")
const FRONT := Vector3.FORWARD
var head := Node3D.new()
var jaw := Node3D.new()
var optics := Node3D.new()
var hand := Node3D.new()
var thumb := Node3D.new()
var token := Node3D.new()
var metal := ShaderMaterial.new()
var time := 0.
var elapsed := 0.
var duration := 0.
var track := PackedByteArray()
var inspecting := false
var lift := 0.
var voice := 0.
var reduced := false
var look := 0.
var _film_head: Node3D

func setup(room: Texture2D, low: bool, sector: String) -> void:
	name = "Ilex7"
	reduced = low
	metal.shader = preload("res://shaders/cantina_android.gdshader")
	metal.set_shader_parameter("room", room)
	metal.set_shader_parameter("steel", preload("res://assets/textures/supply_crate_steel_albedo.png"))
	metal.set_shader_parameter("wear", preload("res://assets/frontier/millinery.webp"))
	metal.set_shader_parameter("livery", SectorCatalog.ACCENTS[sector])
	metal.set_shader_parameter("home", sector == "vespera")
	_body()
	if preload("res://scripts/cantina_flight_kit.gd").enabled():
		_conductor()
	else:
		_head()
	_hand()
	_outfit(sector)

func _conductor() -> void:
	# Keep the counter's working hands and punch. The film head pivots at the neck.
	var model := load("res://assets/sunday/ilex.scn") as PackedScene
	var bust := model.instantiate()
	_film_head = bust.get_node("Head")
	bust.remove_child(_film_head)
	bust.free()
	add_child(head)
	head.position = Vector3(0, 393, -13)
	head.add_child(_film_head)
	_film_head.scale = Vector3.ONE * 240.
	_film_head.position.y = -49.
	jaw.free()
	optics.free()

func _outfit(sector: String) -> void:
	var cap := Art.new()
	var kit := Art.new()
	var light: Color = SectorCatalog.ACCENTS[sector]
	for side: int in [-1, 1]:
		var axis := Vector3.RIGHT * side
		var ear := axis * 92.
		var chest := Vector3(side * 86, 212, -111)
		match sector:
			"ignis":
				# Slag guard with copper cooling fins and a ceramic respirator.
				cap.rail(Vector3(0, 53, -104), Vector3(89 * side, 56, -62), Vector2(16, 32), BRONZE, Art.STEEL, 4.)
				for j in 5:
					var p := ear + Vector3(0, 22 + j * 10, 0)
					cap.box(p, Vector3(42 - j * 3, 5, 70), BRONZE, 2.)
				var mask := Vector3(47 * side, -51, -83)
				cap.rod(mask, mask + FRONT * 17, 19, IRON, Art.STEEL, 20)
				cap.hoop(mask + FRONT * 18, FRONT, 16, 3, light, Art.LIGHT)
				for j in range(-2, 3):
					cap.box(mask + Vector3(0, j * 5, -19), Vector3(21, 3, 3), BLACK)
			"cryo":
				# Insulated auditory pods and a bank of cold-trap cartridges.
				cap.oval(ear, Vector3(32, 57, 51), IVORY, Art.PAINT, Basis.IDENTITY, 26, 16)
				cap.rod(ear + axis * 27, ear + axis * 34, 31, BLUE, Art.STEEL, 22)
				cap.hoop(ear + axis * 34, axis, 21, 3., light, Art.LIGHT)
				for j in 3:
					var p := chest + axis * (j - 1) * 17
					kit.rod(p - Vector3.UP * 27, p + Vector3.UP * 22, 7., BLUE, Art.GLASS)
					for h in [-26, 19]:
						kit.rod(p + Vector3.UP * h, p + Vector3.UP * (h + 6), 8, IVORY)
					kit.box(p + FRONT * 7, Vector3(3, 29, 2), light, .8, Basis.IDENTITY, Art.LIGHT)
			"vespera":
				# Twin luminous route bars on the conductor's original uniform.
				for j in 3:
					kit.rail(chest + Vector3(-14, j * 6, 0), chest + Vector3(14, j * 6, 0), Vector2(3., 3.), light, Art.LIGHT)
			"xylo":
				# Living antennae follow the skull instead of sliding on the shell.
				for i in 4:
					var root := ear + Vector3(0, 22., -16.)
					var end := root + Vector3(side * (21 + 14 * i), 98 - i * 17, 12 - i * 9)
					var mid := root.lerp(end, .5) + Vector3(0, 14, -13)
					cap.cable(PackedVector3Array([root, mid, end]), 5, Color("#357651"))
					cap.oval(end, Vector3(8, 14, 8), light, Art.LIGHT)
					cap.oval(mid, Vector3(10, 17, 8), Color("#4c9256"), Art.GLASS, Basis(Quaternion(Vector3.UP, root.direction_to(end))))
				kit.cable(PackedVector3Array([chest, chest + axis * 38 + Vector3.UP * 33, axis * 166 + Vector3(0, 238, -64)]), 5., light, Art.LIGHT)
			"thalassa":
				# Deep-water lens cages and ribbed breathing hoses.
				var port := Vector3(side * 34, 4, -106)
				cap.hoop(port, FRONT, 31., 5., BRONZE, Art.STEEL, 36)
				for j in 6:
					var ray := Vector3(cos(j * PI / 3), sin(j * PI / 3), 0)
					cap.rod(port + ray * 31, port + ray * 31 - FRONT * 25, 2., IRON)
				var start := Vector3(side * 48, 285, -80)
				var last := start
				for j in range(1, 20):
					var p := start.bezier_interpolate(start + axis * 80 + FRONT * 64, chest + axis * 42 + FRONT * 34 + Vector3.DOWN * 62, chest, j / 19.)
					kit.rod(last, p, 9., BLACK)
					kit.hoop(p, last.direction_to(p), 9., 2.1, IRON, Art.STEEL, 12, 4)
					last = p
			"kharon":
				# Ribbed sand hood over a sun visor with a suspended sight.
				cap.rail(Vector3(0, 52, -115), ear + Vector3(0, 49, -42), Vector2(13, 44), BRONZE, Art.STEEL, 4.)
				for i in 4:
					cap.hoop(Vector3.UP * (58 + i * 10), Vector3.UP, 85 - i * 3, 8., Color("#98532c"), Art.FRAME, 36)
				for j in 4:
					var p := ear + Vector3(4 * side, 28, -28 + j * 17)
					cap.rail(p, p + Vector3(side * 18., -104 - 6 * j, -10), Vector2(15, 14), Color("#9f6839"), Art.FRAME, 4.)
				cap.rod(Vector3(0, 59, -110), Vector3(0, 59, -121), 8., light, Art.LIGHT, 6)
	if not _film_head and not cap.vertices.is_empty():
		head.add_child(cap.instance(metal))
	if not kit.vertices.is_empty():
		add_child(kit.instance(metal))

func _mount(parent: Node3D, part: Node3D, at: Vector3, art: Art) -> void:
	parent.add_child(part)
	part.position = at
	part.add_child(art.instance(metal))

func _screw(h: Art, p: Vector3, radius := 3.) -> void:
	h.rod(p, p + FRONT * 2., radius + 1., BLACK, Art.STEEL, 10)
	h.rod(p + FRONT * 2., p + FRONT * 3., radius, Art.ALLOY, Art.STEEL, 6)
	h.rod(p + FRONT * 3., p + FRONT * 3.5, radius * .47, BLACK, Art.FRAME, 6)

func _body() -> void:
	var h := Art.new()
	h.oval(Vector3(0, 117, 6), Vector3(135, 188, 94), BLACK, Art.FRAME, Basis.IDENTITY, 28, 18)
	h.box(Vector3(0, 195, -76), Vector3(127, 118, 55), BLUE, 18.)
	for i in 8:
		h.box(Vector3(0, 162 + 10 * i, -105), Vector3(74 - i * 2, 6, 6), BLACK, 2.)
		h.box(Vector3(0, 163 + 10 * i, -109), Vector3(69 - i * 2, 1.7, 3), IRON)
	for i in 4:
		var level := 55. + 20. * i
		h.rod(Vector3(0, level, 5), Vector3(0, level + 12, 5), 110 + 4 * i, IRON, Art.STEEL, 28)
		h.hoop(Vector3(0, level, 5), Vector3.UP, 111. + 4. * i, 3., BLACK)
	h.rod(Vector3.UP * 241, Vector3.UP * 351, 38, BLACK, Art.FRAME, 32)
	for i in 10:
		h.hoop(Vector3.UP * (257 + i * 9), Vector3.UP, 38., 3., BRONZE if i in [1, 8] else IRON)
	for side: int in [-1, 1]:
		var axis := Vector3.RIGHT * side
		var shoulder := Vector3(side * 147, 221, 4)
		var elbow := Vector3(side * 178, 42, -65)
		h.rod(shoulder * .8, shoulder, 42., BLACK)
		h.oval(shoulder, Vector3(58, 57, 60), IRON, Art.STEEL, Basis.IDENTITY, 24, 14)
		h.oval(shoulder + Vector3.UP * 17, Vector3(61, 48, 64), BLUE, Art.PAINT, Basis.IDENTITY, 24, 13)
		h.hoop(shoulder, axis, 58., 4., BRONZE)
		h.rod(shoulder + FRONT * 55, shoulder + FRONT * 62, 26., BLACK, Art.STEEL, 24)
		h.hoop(shoulder + FRONT * 63, FRONT, 19., 3.5, BRONZE)
		h.rod(shoulder + FRONT * 62, shoulder + FRONT * 66, 13., IRON, Art.STEEL, 12)
		_screw(h, shoulder + FRONT * 66, 6.)
		h.rod(shoulder, elbow, 38, BLACK, Art.FRAME, 24, 32.)
		h.rail(shoulder + FRONT * 27, elbow + FRONT * 27, Vector2(62, 35), IVORY, Art.PAINT, 9.)
		for x in [20, 32]:
			h.rod(shoulder + axis * x + FRONT * 20, elbow + axis * x + FRONT * 19, 5, BRONZE)
		h.oval(elbow, Vector3(43, 43, 45), BLACK, Art.STEEL)
		h.rod(elbow + axis * 34, elbow + axis * 46, 30, IRON, Art.STEEL, 20)
		h.oval(Vector3(side * 80, 183, -50), Vector3(65, 96, 61), IVORY, Art.PAINT, Basis(Vector3.BACK, side * -.29), 30, 16)
		h.rail(Vector3(side * 48, 156, -111), Vector3(side * 102, 141, -106), Vector2(6, 6), BRONZE, Art.STEEL)
		for y in [133, 142, 151]:
			h.rail(Vector3(side * 151, y, -70), Vector3(side * 194, y, -78), Vector2(4, 5), BLACK)
		h.rail(Vector3(side * 21, 269, -58), Vector3(side * 132, 238, -69), Vector2(23, 17), BRONZE, Art.STEEL, 4.)
		for k in 3:
			h.cable(PackedVector3Array([Vector3(side * (31 + k * 7), 341, -13),
				Vector3(side * (46 + k * 10), 294, -33), Vector3(side * (84 + 8 * k), 271, -56),
				Vector3(side * (100 + 6 * k), 246, -74)]), 3.7, BRONZE if k == 1 else BLACK)
		for y in [143, 218]:
			_screw(h, Vector3(side * 82, y, -104), 4.)
		for i in 4:
			h.box(Vector3(side * (84 + i * 7), 189, -112), Vector3(4., 22 - i * 3, 3.), BLACK, 1.)
	# The other hand rests on the brass lip beside the punch.
	h.rod(Vector3(-177, 44, -66), Vector3(-76, 31, -253), 38, BLUE, Art.PAINT, 22, 29.)
	h.rod(Vector3(-76, 31, -253), Vector3(-59, 26, -297), 29., IRON)
	h.box(Vector3(-57, 24, -309), Vector3(91, 39, 54), IVORY, 9.)
	for i in 4:
		var at := Vector3(-90 + i * 21, 25, -330)
		h.oval(at, Vector3.ONE * 11, BLACK)
		h.rod(at, at + Vector3(3, -12, -30), 9, IRON)
		h.box(at + Vector3(4, -13, -35), Vector3(16, 18, 19), BRONZE, 4.)
	add_child(h.instance(metal))

func _head() -> void:
	var h := Art.new()
	var lenses := Art.new()
	var chin := Art.new()
	h.oval(Vector3(0, 14, 3), Vector3(81, 96, 84), BLACK, Art.FRAME, Basis.IDENTITY, 36, 24)
	h.oval(Vector3(0, 53, 4), Vector3(81, 65, 85), IVORY, Art.PAINT, Basis.IDENTITY, 36, 20)
	h.box(Vector3(0, 2, -62), Vector3(139, 64, 43), BLACK, 17.)
	h.rail(Vector3(0, 41, -82), Vector3(0, -29, -104), Vector2(14, 13), IRON, Art.STEEL, 3.)
	for side: int in [-1, 1]:
		var axis := Vector3.RIGHT * side
		var ear := Vector3(side * 77, 2, 0)
		for layer in 5:
			h.rod(ear + axis * (layer * 5), ear + axis * (layer * 5 + 5), 40. - layer * 5,
				BRONZE if layer % 2 else IRON, Art.STEEL, 22)
		h.rail(ear + Vector3.UP * 18, ear + Vector3(side * 12, 78, 21), Vector2(9, 12), BLACK, Art.STEEL)
		h.oval(ear + Vector3(side * 12, 78, 21), Vector3(4, 9, 5), GOLD, Art.LIGHT)
		var socket := Vector3(side * 33, 4, -83)
		h.rod(socket, socket + FRONT * 7, 26, IRON, Art.STEEL, 32)
		h.hoop(socket + FRONT * 9, FRONT, 23, 3.5, BRONZE)
		for i in 12:
			var angle := i * TAU / 12.
			var radial := Vector3(cos(angle), sin(angle), 0)
			h.rod(socket + radial * 20 + FRONT * 11, socket + radial * 23 + FRONT * 11, 1.1, BLACK)
		for i in 4:
			var p := socket + FRONT * (10 + 2 * i)
			lenses.rod(p, p + FRONT * 2, 19 - i * 3, [BLACK, IRON, LAMP, BLACK][i], Art.LIGHT if i == 2 else Art.GLASS, 32)
		lenses.oval(socket + FRONT * 20, Vector3(6, 6, 4), LAMP, Art.LIGHT)
		lenses.oval(socket + Vector3(6, 7, -23), Vector3.ONE * 2.3, Art.WHITE, Art.LIGHT)
		h.rail(Vector3(side * 9, 28, -87), Vector3(side * 70, 37, -63), Vector2(18, 13), IVORY, Art.PAINT, 4.)
		h.rail(Vector3(side * 69, 12, -56), Vector3(side * 46, -56, -65), Vector2(28, 24), IVORY, Art.PAINT, 5.)
		h.rail(Vector3(side * 52, -21, -77), Vector3(side * 24, -39, -82), Vector2(20, 11), IRON, Art.STEEL, 3.)
		h.rod(Vector3(side * 62, -29, -58), Vector3(side * 39, -76, -52), 6., BRONZE)
		for i in 4:
			h.rod(Vector3(side * (34 + i * 6), -29 + 3 * i, -88), Vector3(side * (36 + i * 6), -35 + 3 * i, -88), 1.6, BLACK)
		_screw(h, Vector3(side * 62, -18, -75))
		_screw(h, Vector3(side * 45, 44, -66))
		_screw(chin, Vector3(side * 31, 1, -21))
	h.box(Vector3(0, -46, -69), Vector3(76, 31, 24), BLACK, 6.)
	for i in range(-5, 6):
		h.box(Vector3(i * 5, -45, -84), Vector3(2.6, 9. + 4. * cos(i), 3.), GOLD, .9, Basis.IDENTITY, Art.SIGNAL)
	h.rail(Vector3(0, 49, -81), Vector3(0, 93, -54), Vector2(12, 9), BRONZE, Art.STEEL, 3.)
	h.rod(Vector3(0, 56, -81), Vector3(0, 56, -88), 6., LAMP, Art.LIGHT)
	chin.box(Vector3.ZERO, Vector3(88, 34, 44), IVORY, 10.)
	chin.box(Vector3(0, -16, 1), Vector3(57, 13, 38), IRON, 4.)
	_mount(self, head, Vector3(0, 393, -13), h)
	_mount(head, jaw, Vector3(0, -66, -62), chin)
	_mount(head, optics, Vector3.ZERO, lenses)

func _hand() -> void:
	var h := Art.new()
	var disk := Art.new()
	h.rod(Vector3.ZERO, Vector3(-60, 59, -197), 32., BLUE, Art.PAINT, 24, 27.)
	h.rod(Vector3(-7, 25, 0), Vector3(-72, 85, -196), 6., BRONZE)
	h.rod(Vector3(-60, 59, -197), Vector3(-70, 69, -228), 26, BLACK, Art.STEEL)
	h.box(Vector3(-82, 73, -242), Vector3(62, 60, 43), IRON, 13.)
	h.box(Vector3(-83, 74, -265), Vector3(47, 40, 9), IVORY, 4.)
	for i in 4:
		var knuckle := Vector3(-104 + i * 16, 96, -251)
		var joint := knuckle + Vector3(-7, 28 - i * 2, -17)
		h.oval(knuckle, Vector3.ONE * 8, BLACK)
		h.rod(knuckle, joint, 7., BRONZE)
		h.oval(joint, Vector3.ONE * 7., IRON)
		h.rod(joint, joint + Vector3(-3, 14, -13), 6., IVORY, Art.PAINT, 10, 4.)
	var digit := Art.new()
	digit.rod(Vector3.ZERO, Vector3(-16, 40, -20), 10., BLACK)
	digit.oval(Vector3(-16, 40, -20), Vector3.ONE * 9., IRON)
	digit.rod(Vector3(-16, 40, -20), Vector3(-16, 65, -44), 8., BRONZE)
	disk.rod(Vector3.BACK * 4, FRONT * 4, 39., BRONZE, Art.STEEL, 40)
	disk.hoop(FRONT * 4, FRONT, 34, 2.3, IVORY)
	disk.rod(FRONT * 4, FRONT * 6, 30., BLUE, Art.PAINT, 32)
	for i in [-1, 1]:
		disk.rail(Vector3(17 * i, 16, -8), Vector3(0, -17, -8), Vector2(6, 4), LAMP, Art.LIGHT)
	_mount(self, hand, Vector3(178, 42, -66), h)
	_mount(hand, thumb, Vector3(-111, 71, -240), digit)
	_mount(hand, token, Vector3(-106, 159, -267), disk)

func reply(length: float, mouth: PackedByteArray, inspect: bool) -> void:
	elapsed = 0.
	duration = length
	track = mouth
	inspecting = inspect

func advance(delta: float) -> void:
	time += delta
	elapsed += delta
	var speaking := elapsed < duration
	var index := floori(elapsed * 25.)
	var level := track[index] / 255. if speaking and index < track.size() else 0.
	voice = lerpf(voice, level, 1. - exp(-delta * 22.))
	var detail := .25 if reduced else 1.
	lift = lerpf(lift, detail if inspecting and speaking else 0., 1. - exp(-delta * 4.))
	hand.rotation.x = .39 * lift + .012 * sin(time * 1.6) * detail
	thumb.rotation.z = .12 * lift + .035 * detail * sin(time * 2.1)
	token.rotation.y = .24 * lift * sin(time * 3.)
	if _film_head:
		SundayActor.articulate_ilex(_film_head, voice, .25 * sin(time * 3.) * detail)
	else:
		var blink := fmod(time, 4.8)
		optics.scale.y = .1 + .9 * smoothstep(.008, .086, absf(blink - 2.))
		optics.position.x = 2.9 * sin(time * .86) * detail
		jaw.position.y = -66. - 10. * voice
	var pose := Vector3(-.11 * lift + .024 * voice, .052 * sin(time * .72) + .16 * lift + look * .32, .028 * sin(time * 1.27))
	head.rotation = head.rotation.lerp(pose * detail, 1. - exp(-delta * 11.))
	metal.set_shader_parameter("voice", voice)
