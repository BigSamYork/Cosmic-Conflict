extends Node3D
## A self-contained room under its own SubViewport. The kitchen and booth
## geometry uses the same world positions as the walking rules and floor plan.

const Job := preload("res://scripts/cantina_shift_rules.gd")
const Patron := preload("res://scripts/cantina_patron.gd")
const Attendant := preload("res://scripts/cantina_attendant.gd")
const Walker := preload("res://scripts/cantina_walker.gd")
const Service := preload("res://scripts/cantina_service.gd")
const Spill := preload("res://scripts/cantina_spill.gd")
const Glove := preload("res://scripts/dish_hand.gd")
const Model := preload("res://scripts/dish_model.gd")
const FontKit := preload("res://scripts/flight_console_theme.gd")
const WOOD := 0.59
const DECK := 0.66
const LEATHER := 0.74
const IRON := Color("#354452")
const BLUE := Color("#235163")
const BLACK := Color("#161f27")
const BRASS := Color("#c68b53")
const WALNUT := Color("#aa6541")
const CREAM := Color("#ebdaba")
const HONEY := Color("#ffb658")
const MINT := Color("#71dce8")
const GLOW := IndustrialArt.LIGHT
const STEEL := IndustrialArt.STEEL
const GALLEY_COOK := "res://scripts/sunday_actor.gd"
# The maquette's own stand lifts the bust by 0.14 local metres. Sink it
# behind the walnut sill, including at the lowest runner eye line.
const PASS_CENTER := Vector3(-4.78, .845, -7.52)

var camera := Camera3D.new()
var house: Patron.House
var patrons: Array[Patron] = []
var attendants: Array[Attendant] = []
var reduce := false
var _walkers: Array[Walker] = []
var _guest := -1
var _dropped := 0
var _incident := 0.0
var _speaker := -1
var _articulation := PackedByteArray()
var _voice_frame := 0.0
var _spill := Spill.new()
var _empty_tray: MeshInstance3D
var _surface := ShaderMaterial.new()
var _sign_font := FontKit.typeface(0.78)
var _trays: Dictionary = {}
var _carry := Node3D.new()
var _delivered: Array[MeshInstance3D] = []
var _dishes: Dictionary = {}
var _rack: Array[MeshInstance3D] = []
var _held := 0
var _raise := 0.0
var _slide := 0.0
var _served := 0
var _returned := 0
var _hatch_wait := 0.0
var _bob := 0.0
var _time := 0.0
var _ships: Array[Node3D] = []
var _jets: Array[Node3D] = []
var _flight_cut := Patron.FlightKit.enabled()
var _rill: Node3D

func setup(job: Job, sector := "", seating_draw := 0, station_key := 0) -> void:
	house = Patron.House.new(sector, seating_draw, station_key)
	camera.name = "DinerView"
	camera.near = 0.036
	camera.far = 280.0
	camera.fov = 70.0
	add_child(camera)
	camera.make_current()
	_surface.shader = preload("res://shaders/cantina_surface.gdshader")
	_surface.set_shader_parameter("timber", preload("res://assets/textures/supply_crate_wood_albedo.png"))
	_surface.set_shader_parameter("panel", preload("res://assets/textures/supply_crate_steel_albedo.png"))
	_surface.set_shader_parameter("grime", preload("res://assets/textures/hull_grime.png"))
	_surface.set_shader_parameter("deck", preload("res://assets/textures/completion_deck_pbr.png"))
	_lighting()
	_architecture()
	if _flight_cut and house.story.is_empty() and ResourceLoader.exists(GALLEY_COOK):
		_nursery_pass()
	_counter()
	_service()
	for i in Job.TABLES.size():
		_booth(i)
	var floor_key := station_key if station_key != 0 else job._seed_value
	var roster := Walker.Voyager.floor_cast(sector, seating_draw, job.guests.size(), house.review, floor_key, house.bar_ids)
	for i in job.guests.size():
		var walker := Walker.new()
		add_child(walker)
		walker.setup(i, _surface, roster[i])
		_walkers.append(walker)
	if job.contact_remaining(job.contact_index) > 0.0:
		contact(job.contact_index, job.contact_load)
	react(job.booth(), "greet")
	refresh(job, 0.0)

func guest_name(index: int) -> String:
	var visitor := _walkers[index].visitor
	return Walker.Voyager.CAST[visitor.id - 1][0] if visitor else ""

func _nursery_pass() -> void:
	# The pass between the galley pillar and its service unit is outside the
	# walkable floor. This is scenery, never a fifth booth or an order target.
	var script := load(GALLEY_COOK) as GDScript
	if not script or not script.can_instantiate():
		return
	_rill = script.new() as Node3D
	if not _rill:
		return
	_rill.name = "RillGalley"
	_rill.position = PASS_CENTER
	_rill.scale = Vector3.ONE * .76
	_rill.rotation.y = PI + .28
	add_child(_rill)
	_rill.call("setup", "rill", reduce)
	_rill.set_process(false)
	var planter := IndustrialArt.new()
	var base := Vector3(-5.34, 1.057, -6.66)
	planter.rod(base, base + Vector3.UP * .192, .087, Color("#943e29"), planter.PAINT, 18)
	for y in [.012, .174, .192]:
		planter.hoop(base + Vector3.UP * y, Vector3.UP, .088, .005, BRASS)
	planter.rod(base + Vector3(0, .095, .082), base + Vector3(0, .095, .09), .051, BRASS, STEEL, 14)
	var stalk := base + Vector3.UP * .19
	planter.rod(stalk, stalk + Vector3(.023, .231, 0), .006, Color("#68512f"))
	for i in 5:
		var fork := stalk + Vector3(.006, .06, 0) + Vector3(.003, .034, 0) * i
		var axis := Vector3(1. if i % 2 else -1., .6 + .18 * i, sin(i * 2.)).normalized()
		var tint := Color("#67bb84") if i % 2 else Color("#37846c")
		planter.oval(fork + axis * .063, Vector3(.029, .067, .011), tint, planter.PAINT, Basis(Quaternion(Vector3.UP, axis)))
		planter.rod(fork, fork + axis * .123, .002, Color("#bfd178"))
	add_child(planter.instance(_surface))

func _lighting() -> void:
	var sky := Sky.new()
	var atmosphere := ShaderMaterial.new()
	atmosphere.shader = preload("res://shaders/cantina_orbit.gdshader")
	atmosphere.set_shader_parameter("weather", FleetArt.HULL_GRIME)
	if not house.story.is_empty():
		atmosphere.set_shader_parameter("planets", preload("res://assets/catalogue/sectors.png"))
		atmosphere.set_shader_parameter("sector", SectorCatalog.AVAILABLE.find(house.story))
	atmosphere.set_shader_parameter("compatibility", RenderingServer.get_current_rendering_method() == "gl_compatibility")
	sky.sky_material = atmosphere
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#86b4d3")
	env.ambient_light_energy = 0.42
	env.ambient_light_sky_contribution = 0.0
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.94
	env.glow_enabled = VectorArt.graphics_quality > 0
	env.glow_intensity = 0.55
	env.glow_bloom = 0.04
	camera.environment = env
	var fill := DirectionalLight3D.new()
	fill.light_color = Color("#99ceff")
	if not house.story.is_empty():
		fill.light_color = SectorCatalog.ACCENTS[house.story]
		env.ambient_light_color = env.ambient_light_color.lerp(fill.light_color, .6)
	fill.light_energy = 0.38
	fill.rotation_degrees = Vector3(-27, -32, 0)
	add_child(fill)
	for x in [-3.8, 0.0, 3.8]:
		_bulb(Vector3(x, 2.29, -6.93), Color("#ffae59") if x else Color("#b1dbdf"), 1.56, 4.5)
	for z in [-1.65, 4.1]:
		_bulb(Vector3(0.0, 3.04, z), Color("#ffcd90"), 2.59, 5.8)
		for side in [-1, 1]:
			_downlight(Vector3(4.46 * side, 2.19, z))
	_bulb(Vector3(0.0, 2.95, -4.72), Color("#ffbb71"), 2.13, 5.1)
	_bulb(Vector3(1.0, 2.55, 7.58), Color("#68c3ed"), 1.95, 4.6)
	if _flight_cut:
		# Light from the observation glass outlines moving figures against the pass.
		fill.light_color = fill.light_color.lerp(Color("#73dace"), .5)
		fill.light_energy = .51
		_bulb(Vector3(-4.87, 1.98, -6.38), Color("#ffce8e"), .68, 2.34)
		_bulb(Vector3(-4.26, 2.18, -7.87), Color("#70dfd4"), .84, 2.)

func _downlight(at: Vector3) -> void:
	var lamp := SpotLight3D.new()
	lamp.position = at
	lamp.rotation.x = -PI * 0.5
	lamp.spot_angle = 65
	lamp.spot_range = 4.9
	lamp.spot_angle_attenuation = 0.51
	lamp.light_energy = 1.39
	lamp.light_color = Color("#ffbd6e")
	lamp.light_specular = 0.63
	lamp.shadow_enabled = VectorArt.graphics_quality > 0 and not OS.has_feature("mobile")
	lamp.shadow_bias = 0.032
	lamp.shadow_normal_bias = 0.55
	add_child(lamp)

func _bulb(at: Vector3, tint: Color, energy: float, reach: float) -> void:
	var lamp := OmniLight3D.new()
	lamp.position = at
	lamp.omni_range = reach
	lamp.omni_attenuation = 1.49
	lamp.light_energy = energy
	lamp.light_color = tint
	lamp.light_specular = 0.67
	add_child(lamp)

func _letters(at: Vector3, yaw: float, text: String, tint: Color, height: float) -> void:
	var signboard := Label3D.new()
	signboard.text = text
	signboard.position = at
	signboard.rotation.y = yaw
	signboard.font = _sign_font
	signboard.font_size = 80
	signboard.pixel_size = height / 80.0
	signboard.outline_size = 4
	signboard.outline_modulate = BLACK
	signboard.modulate = tint
	signboard.double_sided = false
	signboard.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(signboard)

func _architecture() -> void:
	var h := IndustrialArt.new()
	# Deck planks, recessed tracks and brass service strips.
	for i in 26:
		var x := (i - 12.5) * 0.56
		var board := Color("#6b4937").lightened(0.015 * (i % 4))
		if absf(x) < 2.35:
			board = Color("#50606c").darkened(0.035 * (i % 5))
		h.box(Vector3(x, -0.051, 0), Vector3(0.555, 0.10, 17.7), board, 0.007, Basis.IDENTITY, DECK if absf(x) < 2.35 else WOOD)
	h.box(Vector3(0, -0.16, 0), Vector3(14.6, 0.12, 17.7), BLACK)
	h.box(Vector3(0, 4.26, 0), Vector3(14.64, 0.22, 17.7), IRON, 0, Basis.IDENTITY, DECK)
	for side in [-1, 1]:
		h.box(Vector3(2.27 * side, 0.0, 0), Vector3(0.085, 0.012, 17.5), BRASS, 0.004, Basis.IDENTITY, STEEL)
		h.box(Vector3(7.25 * side, 0.512, 0), Vector3(0.28, 1.024, 17.5), BLUE, 0.035, Basis.IDENTITY, DECK)
		h.box(Vector3(7.17 * side, 1.04, 0), Vector3(0.35, 0.10, 17.5), BRASS, 0.026, Basis.IDENTITY, STEEL)
		h.box(Vector3(7.19 * side, 3.79, 0), Vector3(0.38, 0.81, 17.5), IRON, 0.04)
		h.box(Vector3(7.016 * side, 0.95, 0), Vector3(0.042, 0.036, 17.5), MINT, 0, Basis.IDENTITY, GLOW)
		for x in [0.79, 3.1, 5.96]:
			h.rod(Vector3(x * side, 3.92, -8.53), Vector3(x * side, 3.92, 8.15), 0.132, BRASS if x > 4 else BLACK)
			h.rod(Vector3((x + 0.21) * side, 3.88, -8.53), Vector3((x + 0.21) * side, 3.88, 8.15), 0.046, BRASS)
		for rail in 10:
			var z := -5.47 + rail * 1.37
			h.box(Vector3(2.13 * side, 0.002, z), Vector3(0.045, 0.009, 0.24), HONEY, 0, Basis.IDENTITY, GLOW)
		for column in 6:
			var z := -6.0 + column * 2.85
			h.box(Vector3(7.07 * side, 2.08, z), Vector3(0.34, 4.14, 0.22), BLACK, 0.034)
			h.rail(Vector3(6.95 * side, 2.89, z), Vector3(6.2 * side, 3.73, z), Vector2(0.19, 0.16), IRON)
			h.box(Vector3(6.89 * side, 2.40, z), Vector3(0.056, 1.50, 0.107), BRASS, 0.012, Basis.IDENTITY, STEEL)
			if side > 0:
				h.box(Vector3(0, 3.70, z), Vector3(14.23, 0.18, 0.24), BLACK, 0.024)
	# Observation windows looking over the traffic lane.
	h.box(Vector3(0, 0.49, 8.16), Vector3(14.5, 0.98, 0.31), BLUE)
	h.box(Vector3(0, 3.92, 8.16), Vector3(14.5, 0.73, 0.31), IRON)
	for x in [-7.1, -4.1, -1.87, 2.39, 4.45, 7.1]:
		h.box(Vector3(x, 2.11, 8.03), Vector3(0.14, 4.18, 0.31), BLACK, 0.026)
		h.box(Vector3(x, 2.73, 7.87), Vector3(0.046, 1.2, 0.026), MINT, 0, Basis.IDENTITY, GLOW)
	for y in [1.01, 3.51]:
		h.rod(Vector3(-7.2, y, 7.99), Vector3(7.2, y, 7.99), 0.083, BRASS)
	_docks(h)
	for z in [-4.52, 0.78, 5.5]:
		_pendant(h, Vector3(-1.7, 3.11, z), 1.12)
		_pendant(h, Vector3(1.7, 3.11, z), 1.12)
	add_child(h.instance(_surface))
	for id in ["hawk", "rook", "delta", "escort"]:
		var ship := FleetArt.model(id)
		ship.scale = Vector3.ONE * 0.76
		var jets := StationHangar.engine_streams(id, 3.9, id in ["rook", "escort"], true)
		ship.add_child(jets)
		add_child(ship)
		_ships.append(ship)
		_jets.append(jets)

func _docks(h: IndustrialArt) -> void:
	# A broken ring of docking spires. Keep the centre of the observation
	# window clear so pilots can see both traffic lanes against the planet.
	for i in range(-5, 6):
		if i == 0:
			continue
		var across := Vector3.RIGHT.rotated(Vector3.UP, i * 0.38)
		var out := Vector3.BACK.rotated(Vector3.UP, i * 0.38)
		var base := out * (49.0 + 5 * sin(i * 7.8))
		var top := base + Vector3.UP * (7.2 + 4.6 * sin(i * 1.9))
		h.rod(base + Vector3.DOWN * 12.0, top, 1.57, BLUE, DECK, 10, 0.91)
		h.rod(top, top + Vector3.UP * 3.10, 0.089, IRON)
		h.rod(top + Vector3.UP * 3.10, top + Vector3.UP * 3.24, 0.129, Color("#ff5729"), GLOW)
		for j in 4:
			var deck := top - Vector3.UP * (0.57 + 2.71 * j)
			var r := 1.75 if j % 2 == 0 else 2.27
			h.rod(deck, deck + Vector3.UP * 0.56, r, IRON, DECK, 10, r - 0.15)
			h.rod(deck + Vector3.UP * 0.24, deck + Vector3.UP * 0.32, r + 0.036, HONEY if (i + j) % 2 else MINT, GLOW, 10)
			for k in 5:
				var p := deck - out * r + across * ((k - 2) * 0.67)
				h.box(p, Vector3(0.37, 0.082, 0.14), CREAM, 0, Basis.IDENTITY, GLOW)
		var end := base + across * 7.25 + Vector3.UP * 0.93
		h.rail(base, end, Vector2(0.54, 0.51), IRON)
		h.rod(top - Vector3.UP * 0.57, end, 0.087, BLUE)
		h.rod(end, end + Vector3.UP * 0.17, 0.14, HONEY, GLOW)

func _pendant(h: IndustrialArt, at: Vector3, scale_factor: float) -> void:
	var u := Vector3.UP * scale_factor
	h.rod(at + u * 0.22, Vector3(at.x, 4.15, at.z), 0.029, BLACK)
	h.rod(at + u * 0.12, at + u * 0.34, 0.235 * scale_factor, BLACK, STEEL, 24, 0.095 * scale_factor)
	h.hoop(at + u * 0.126, Vector3.UP, 0.23 * scale_factor, 0.018, BRASS)
	h.oval(at, Vector3(0.123, 0.166, 0.123) * scale_factor, Color("#ffc472"), IndustrialArt.SIGNAL)
	h.hoop(at - u * 0.126, Vector3.UP, 0.152 * scale_factor, 0.012, BRASS)
	for i in 8:
		var post := at + Vector3.RIGHT.rotated(Vector3.UP, TAU * i / 8) * 0.154 * scale_factor
		h.rod(post - u * 0.134, post + u * 0.16, 0.008, BLACK, STEEL, 6)

func _counter() -> void:
	var h := IndustrialArt.new()
	h.box(Vector3(0, 0.49, -6.68), Vector3(14.51, 0.99, 1.17), BLUE, 0.042)
	h.box(Vector3(0, 0.99, -6.69), Vector3(14.53, 0.13, 1.39), WALNUT, 0.026, Basis.IDENTITY, WOOD)
	h.box(Vector3(0, 0.90, -6.04), Vector3(14.53, 0.058, 0.082), BRASS, 0.013, Basis.IDENTITY, STEEL)
	h.box(Vector3(0, 0.814, -6.066), Vector3(14.53, 0.032, 0.054), HONEY, 0, Basis.IDENTITY, GLOW)
	h.rod(Vector3(-7.1, 0.18, -5.96), Vector3(7.1, 0.18, -5.96), 0.031, BRASS)
	h.box(Vector3(0, 2.07, -8.59), Vector3(14.5, 4.25, 0.19), BLACK)
	h.box(Vector3(0, 0.057, -7.62), Vector3(14.5, 0.114, 1.17), IRON)
	for i in 17:
		var x := (i - 8) * 0.846
		h.box(Vector3(x, 0.453, -6.085), Vector3(0.783, 0.604, 0.08), Color("#3d3435"), 0.022, Basis.IDENTITY, WOOD)
		h.box(Vector3(x, 0.465, -6.034), Vector3(0.650, 0.481, 0.03), BLUE, 0.014, Basis.IDENTITY, DECK)
		h.rod(Vector3(x - 0.37, 0.18, -6.063), Vector3(x - 0.37, 0.18, -5.96), 0.019, BRASS)
	# A kitchen pass, collection hatch and backlit bottle shelves share one bar.
	for i in 3:
		var x := (i - 1) * 3.8
		var glow := MINT if i == 1 else HONEY
		var sign_text: String = ["G A L L E Y", "D I S H    R E T U R N", "B A R"][i]
		h.box(Vector3(x, 2.55, -6.82), Vector3(3.14, 0.54, 0.16), BRASS, 0.054, Basis.IDENTITY, STEEL)
		h.box(Vector3(x, 2.55, -6.728), Vector3(3.0, 0.437, 0.046), BLACK)
		h.box(Vector3(x, 2.26, -6.78), Vector3(2.73, 0.025, 0.054), glow, 0, Basis.IDENTITY, GLOW)
		_letters(Vector3(x, 2.563, -6.69), 0.0, sign_text, glow, 0.25 if i == 1 else 0.31)
		h.box(Vector3(x, 1.055, -6.37), Vector3(1.55, 0.013, 0.51), BLACK)
		for side in [-1, 1]:
			h.box(Vector3(x + 0.74 * side, 1.073, -6.37), Vector3(0.033, 0.012, 0.418), glow, 0, Basis.IDENTITY, GLOW)
			h.rod(Vector3(x + side * 1.25, 2.8, -6.83), Vector3(x + side * 1.25, 4.11, -6.83), 0.027, BLACK)
		StageArt.shadow(self, Vector3(x, 0, -6.0), Vector2(3.54, 0.69), 0.8)
		for j in 4:
			var shelf := 0.92 + j * 0.494
			h.box(Vector3(x, shelf, -8.20), Vector3(3.63, 0.067, 0.51), WALNUT, 0.015, Basis.IDENTITY, WOOD)
			h.box(Vector3(x, shelf + 0.10, -8.46), Vector3(3.52, 0.144, 0.038), glow, 0, Basis.IDENTITY, GLOW)
			for k in 13:
				if (k * 7 + j * 23 + i) % 11 == 0:
					continue
				var place := Vector3(x + (k - 6) * 0.252, shelf + 0.03, -8.17)
				if i == 1 or (i == 0 and k % 3 == 0):
					for n in 3 + (k * 11 + j) % 5:
						var plate := place + Vector3.UP * n * 0.026
						h.rod(plate, plate + Vector3.UP * 0.023, 0.078, CREAM, IndustrialArt.PAINT, 12, 0.102)
				else:
					_bottle(h, place, k + j * 13 + i)
	for i in 4:
		var x := -5.7 + i * 3.8
		_pendant(h, Vector3(x, 2.42, -6.05), 0.75)
		h.rod(Vector3(x, 1.04, -7.14), Vector3(x, 4.2, -7.14), 0.112, IRON)
		for j in 3:
			h.hoop(Vector3(x, 1.29 + 0.76 * j, -7.14), Vector3.UP, 0.115, 0.02, BRASS)
	for side in [-1, 1]:
		var tank := Vector3(side * 6.33, 1.06, -6.69)
		h.rod(tank, tank + Vector3.UP * 1.43, 0.39, BRASS, STEEL, 20)
		for j in 5:
			h.hoop(tank + Vector3.UP * (0.1 + j * 0.306), Vector3.UP, 0.39, 0.038, IRON)
		h.rod(tank + Vector3.UP * 1.43, tank + Vector3.UP * 1.73, 0.39, BRASS, STEEL, 20, 0.14)
		h.rod(tank + Vector3.UP * 1.68, tank + Vector3.UP * 3.1, 0.13, IRON)
	for i in 5:
		_bottle(h, Vector3(1.19 + i * 0.213, 1.055, -6.37), i)
		if not _rill or i < 2:
			_bottle(h, Vector3(-5.83 + i * 0.154, 1.055, -6.50), i + 1)
		var pile := Vector3(-1.27 - i * 0.335, 1.055, -6.37)
		for j in 6:
			var plate := pile + Vector3.UP * j * 0.028
			h.rod(plate, plate + Vector3.UP * 0.024, 0.114, CREAM, IndustrialArt.PAINT, 18, 0.151)
	for side in [-1, 1]:
		var origin := Vector3(side * 3.48, 3.42, -7.82)
		h.rod(origin, origin + Vector3.RIGHT * side * 3.50, 0.103, BRASS)
		h.rod(origin + Vector3.UP * 0.11, origin + Vector3.RIGHT * side * 3.50 + Vector3.UP * 0.11, 0.033, MINT, GLOW)
		h.hoop(Vector3(side * 2.90, 3.39, -7.5), Vector3.BACK, 0.232, 0.026, HONEY, GLOW)
	h.box(Vector3(0, 3.20, -6.15), Vector3(4.97, 0.56, 0.19), IRON, 0.043, Basis.IDENTITY, DECK)
	for y in [2.945, 3.455]:
		h.rod(Vector3(-2.40, y, -6.04), Vector3(2.40, y, -6.04), 0.022, BRASS)
	var local := not house.story.is_empty()
	_letters(Vector3(0, 3.209, -6.02), 0.0, house.title.to_upper() if local else "C  A  N  T  I  N  A",
		SectorCatalog.ACCENTS[house.story] if local else HONEY, 0.439)
	add_child(h.instance(_surface))

func _bottle(h: IndustrialArt, base: Vector3, style: int) -> void:
	var dye: Color = [Color("#91703a"), Color("#7d3921"), Color("#278876"), Color("#265779")][style % 4]
	var rise := Vector3.UP * (0.185 + style % 3 * 0.037)
	var shoulder := base + rise
	h.rod(base, shoulder, 0.064, dye, IndustrialArt.GLASS, 10)
	h.rod(shoulder, shoulder + Vector3.UP * 0.052, 0.064, dye, IndustrialArt.GLASS, 10, 0.028)
	h.rod(shoulder + Vector3.UP * 0.049, shoulder + Vector3.UP * 0.124, 0.027, dye, IndustrialArt.GLASS)
	h.rod(shoulder + Vector3.UP * 0.107, shoulder + Vector3.UP * 0.134, 0.034, BRASS, STEEL)
	h.rod(base + rise * 0.23, base + rise * 0.69, 0.066, CREAM if style % 2 == 0 else BLUE, IndustrialArt.FRAME, 10)
	for band in [0.24, 0.66]:
		h.rod(base + rise * band, base + rise * (band + 0.026), 0.067, BRASS, STEEL, 10)
	var crest := base + rise * 0.457 + Vector3.BACK * 0.066
	h.rod(crest, crest + Vector3.BACK * 0.003, 0.028, dye.darkened(0.28), IndustrialArt.FRAME, 6)
	h.rod(crest, crest + Vector3.BACK * 0.004, 0.018, BRASS, STEEL, 6)

func _booth(index: int) -> void:
	var center: Vector2 = Job.TABLES[index]
	var side := signf(center.x)
	var table := Vector3(center.x, 0, center.y)
	var hips := table + Vector3.RIGHT * side * 0.96
	var seat := Color("#874435") if index % 3 == 0 else Color("#31616c")
	var h := IndustrialArt.new()
	h.box(hips + Vector3.UP * 0.19, Vector3(0.818, 0.38, 2.48), BLACK, 0.047)
	for i in [-1, 0, 1]:
		var cushion: Vector3 = hips + Vector3.BACK * 0.759 * i
		h.box(cushion + Vector3.UP * 0.404, Vector3(0.823, 0.169, 0.748), seat, 0.057, Basis.IDENTITY, LEATHER)
		h.box(cushion + Vector3(side * 0.318, 0.971, 0), Vector3(0.198, 1.15, 0.745), seat, 0.062, Basis.IDENTITY, LEATHER)
		for j in [-1, 1]:
			h.box(cushion + Vector3(side * 0.217, 1.06, j * 0.171), Vector3(0.016, 0.831, 0.009), seat.darkened(0.48))
	for end in [-1, 1]:
		var post: Vector3 = hips + Vector3.BACK * end * 1.175
		h.box(post + Vector3.UP * 0.39, Vector3(0.86, 0.78, 0.121), WALNUT, 0.039, Basis.IDENTITY, WOOD)
		h.rod(post + Vector3(0.363, 0.782, 0), post + Vector3(-0.363, 0.782, 0), 0.048, BRASS)
	# Low pedestal, round walnut top, brass rim and foot rail.
	h.rod(table, table + Vector3.UP * 0.09, 0.53, BLACK, STEEL, 32, 0.394)
	h.rod(table + Vector3.UP * 0.09, table + Vector3.UP * 0.72, 0.17, BRASS, STEEL, 18, 0.125)
	h.hoop(table + Vector3.UP * 0.23, Vector3.UP, 0.34, 0.028, BRASS)
	h.rod(table + Vector3.UP * 0.68, table + Vector3.UP * 0.74, 0.61, IRON, STEEL, 36, 0.78)
	h.rod(table + Vector3.UP * 0.74, table + Vector3.UP * 0.83, 0.79, WALNUT, WOOD, 40)
	h.hoop(table + Vector3.UP * 0.779, Vector3.UP, 0.79, 0.024, BRASS, STEEL, 40)
	h.hoop(table + Vector3.UP * 0.827, Vector3.UP, 0.733, 0.008, BRASS, STEEL, 40)
	var setting := table + Vector3(0, 0.83, 0.44)
	_bottle(h, setting + Vector3.RIGHT * 0.15, index)
	h.rod(setting, setting + Vector3.UP * 0.08, 0.062, BRASS)
	h.rod(setting + Vector3.UP * 0.08, setting + Vector3.UP * 0.149, 0.049, HONEY, IndustrialArt.SIGNAL)
	h.box(table + Vector3(0, 0.835, -0.439), Vector3(0.23, 0.01, 0.129), CREAM, 0.004)
	_pendant(h, table + Vector3.UP * 2.38, 0.91)
	var plaque := hips + Vector3(0.071 * side, 1.744, -0.92)
	h.rod(plaque + Vector3.RIGHT * side * 0.15 + Vector3.UP * 0.19, plaque + Vector3.RIGHT * side * 0.15 - Vector3.UP * 0.38, 0.053, IRON)
	h.box(plaque, Vector3(0.13, 0.478, 0.584), BRASS, 0.023, Basis.IDENTITY, STEEL)
	h.box(plaque - Vector3.RIGHT * side * 0.068, Vector3(0.016, 0.426, 0.54), BLACK, 0.008, Basis.IDENTITY, STEEL)
	for x in [-1, 1]:
		for y in [-1, 1]:
			var screw := plaque + Vector3(-side * 0.076, y * 0.176, x * 0.235)
			h.rod(screw, screw - Vector3.RIGHT * side * 0.007, 0.012, BRASS, STEEL, 7)
	_letters(plaque - Vector3.RIGHT * side * 0.084, -side * PI * 0.5, "%02d" % (index + 1), HONEY, 0.286)
	var booth := h.instance(_surface)
	booth.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	add_child(booth)
	StageArt.shadow(self, table, Vector2(1.22, 1.22), 0.89)
	StageArt.shadow(self, hips, Vector2(0.98, 2.34), 0.8)
	StageArt.shadow(self, setting - Vector3.UP * 0.021, Vector2(0.25, 0.19), 0.73)
	StageArt.shadow(self, table + Vector3(0.53 * side, 0.81, 0), Vector2(0.34, 0.43), 0.77)
	var person := Patron.new()
	add_child(person)
	person.position = hips + Vector3(-0.038 * side, -0.035 if index == 2 else -0.012, 0)
	person.rotation.y = side * PI * 0.5
	person.reduce = reduce
	person.setup(index, house)
	patrons.append(person)
	var meal := MeshInstance3D.new()
	meal.position = table + Vector3(0, 0.836, 0)
	meal.rotation.y = -side * PI * 0.5
	meal.material_override = _surface
	add_child(meal)
	_delivered.append(meal)


func _service() -> void:
	# Draw the work held in front of the eye at an equivalent angular size,
	# inside the walking clearance, even while looking down at the bar.
	camera.add_child(_carry)
	_carry.scale = Vector3.ONE * 0.62
	_carry.hide()
	add_child(_spill)
	_spill.setup(_surface)
	var empty := Service.new()
	empty._tray()
	_empty_tray = empty.instance(_surface)
	_carry.add_child(_empty_tray)
	_empty_tray.hide()
	var paint := Model.finish()
	for side in [-1, 1]:
		var hand := Glove.new()
		_carry.add_child(hand)
		hand.build(side < 0, paint, true)
		var wrist := Vector3(side * 0.335, -0.027, 0.079)
		var grip := Basis.from_euler(Vector3(0, side * 1.10, -side * 0.20))
		hand.pose(Transform3D(grip, wrist), 1.0, Vector3(side * 0.408, -0.084, 0.398))
	for item: int in [Job.SOUP, Job.ALE, Job.SOUP | Job.ALE, Job.EMPTIES]:
		var plate := Service.new()
		plate.ware(item)
		_dishes[item] = plate.mesh()
		var kit := Service.new()
		kit.ware(item, true)
		var tray := kit.instance(_surface)
		_carry.add_child(tray)
		tray.hide()
		_trays[item] = tray
	for i in 3:
		var at: Vector2 = [Job.GALLEY, Job.BAR, Job.HATCH][i]
		var attendant := Attendant.new()
		attendant.setup(at, _surface)
		add_child(attendant)
		attendants.append(attendant)
		var meal := MeshInstance3D.new()
		meal.position = Vector3(at.x, 1.073, at.y)
		meal.mesh = _dishes[[Job.SOUP, Job.ALE, Job.EMPTIES][i]]
		meal.material_override = _surface
		meal.scale = Vector3.ONE * 1.24
		add_child(meal)
		_rack.append(meal)

func react(index: int, gesture: String) -> void:
	patrons[index].react(gesture)

func speak(index: int, articulation: PackedByteArray) -> void:
	if _speaker >= 0:
		_walkers[_speaker].articulate(0.0, reduce)
	_speaker = -1
	_voice_frame = 0.0
	_articulation = articulation
	if index >= 0 and index < _walkers.size() and not articulation.is_empty():
		_speaker = index
		_voice(0.0)

func _voice(delta: float) -> void:
	# The recorded envelope is sampled every 40 ms. A guest can finish
	# talking while returning to their route, independently of the pose.
	_voice_frame += delta * 25.0
	var i := floori(_voice_frame)
	if i >= _articulation.size():
		speak(-1, PackedByteArray())
		return
	var next := _articulation[i + 1] if i + 1 < _articulation.size() else 0
	var level := lerpf(_articulation[i], next, _voice_frame - i) / 255.0
	_walkers[_speaker].articulate(level, reduce)

func contact(index: int, loadout: int) -> void:
	if index < 0 or index >= _walkers.size():
		return
	speak(-1, PackedByteArray())
	_spill.clear()
	_guest = index
	_dropped = loadout
	_incident = 0.0
	if loadout and _held:
		_trays[_held].hide()
		_held = 0

func _accident(job: Job, delta: float) -> void:
	var duration := Job.SPILL_PAUSE if _dropped else Job.BUMP_PAUSE
	if _guest >= 0:
		var remaining := job.contact_remaining(_guest)
		if remaining > 0 and not job.done():
			_incident = duration - remaining
		elif not job.awaiting_input:
			_incident += delta
		if _incident >= duration:
			_spill.clear()
			_guest = -1
	for i in _walkers.size():
		var progress := _incident / duration if i == _guest else -1.0
		_walkers[i].stride(job.guests[i], job.headings[i], job.distances[i], job.position,
			progress, _dropped != 0, reduce, 0. if job.awaiting_input else delta)
	if _guest >= 0 and _dropped:
		if not _spill.visible:
			var tray := Transform3D(Basis(Vector3.RIGHT, 0.06).scaled(Vector3.ONE * 0.62), Vector3(0, -0.281, -0.595) * 0.62)
			_spill.begin(_walkers[_guest], _dropped, camera, camera.global_transform * tray, reduce)
		_spill.sample(_incident)

func refresh(job: Job, delta: float) -> void:
	_time += delta
	_bob = move_toward(_bob, 1.0 if job.moving and not reduce else 0.0, delta * 4)
	var sway := _bob * sin(job.travel * 4.1)
	var step := _bob * sin(job.travel * 8.2)
	camera.position = Vector3(job.position.x, 1.62 + 0.019 * step, job.position.y)
	camera.rotation = Vector3(job.pitch, -job.yaw, sway * 0.005)
	if _rill:
		if not job.awaiting_input and delta > 0.:
			_rill.call("_process", delta)
		if not job.awaiting_input and not reduce:
			var runner := camera.position - PASS_CENTER
			var bearing := clampf(atan2(runner.x, runner.z), -.24, .46)
			_rill.rotation.y = lerp_angle(_rill.rotation.y, PI + bearing, 1. - exp(-delta * 3.6))
	_accident(job, delta)
	if _speaker >= 0 and not job.awaiting_input:
		_voice(delta)
	if job.served != _served:
		_served = job.served
		_slide = 0.0 if reduce else 1.0
	_slide = move_toward(_slide, 0.0, delta * 2.7)
	for i in patrons.size():
		var at: Vector2 = Job.TABLES[i]
		patrons[i].set_process(not job.awaiting_input)
		patrons[i].engage(1.0 - smoothstep(1.8, 4.5, job.position.distance_to(at)))
		var guest := patrons[i].transform.affine_inverse() * camera.position
		patrons[i].follow_guest(guest - Vector3.UP * 1.27)
		var dish := 0
		if i == job.clear_booth() and job.task != Job.Task.WASH:
			dish = Job.EMPTIES
		elif i == job.booth() and job.task in [Job.Task.CLEAR, Job.Task.WASH]:
			dish = job.dish()
		_delivered[i].visible = dish > 0
		if dish and _delivered[i].mesh != _dishes[dish]:
			_delivered[i].mesh = _dishes[dish]
		_delivered[i].position.x = at.x - (signf(at.x) * 0.44 * _slide * _slide if dish and dish != Job.EMPTIES else 0.0)
	_rack[0].visible = not (job.loadout & Job.SOUP)
	_rack[1].visible = not (job.loadout & Job.ALE)
	if job.completed != _returned:
		_returned = job.completed
		_hatch_wait = 1.5
	_hatch_wait = maxf(0.0, _hatch_wait - delta)
	_rack[2].visible = _hatch_wait > 0.0
	_rack[2].position.z = Job.HATCH.y if reduce else Job.HATCH.y - 0.41 * (1.0 - smoothstep(0.0, 1.5, _hatch_wait))
	for i in attendants.size():
		attendants[i].serve(camera.position, job.target(), _rack[i], delta, reduce)
	_tray_pose(job, delta, step, sway)
	_traffic()

func _tray_pose(job: Job, delta: float, step: float, sway: float) -> void:
	_empty_tray.visible = _guest >= 0 and _dropped != 0 and _incident < 0.39 and not job.loadout
	if _empty_tray.visible:
		var jolt := sin(PI * minf(1.0, _incident / 0.29)) * (0.16 if reduce else 1.0)
		var side := 1.0 if _dropped == Job.ALE else -1.0
		var fall := smoothstep(0.065, 0.39, _incident)
		_carry.visible = true
		_carry.position = Vector3(side * 0.048 * jolt, -0.281 + 0.05 * jolt - 0.49 * fall, -0.595) * 0.62
		_carry.rotation = Vector3(0.06 - jolt * 0.44, -side * jolt * 0.16, side * jolt * 0.39)
		return
	if not _held and not job.loadout:
		_carry.hide()
		return
	var lowering := _held and not job.loadout and _raise < 0.27 and not reduce
	if lowering:
		_raise = move_toward(_raise, 0.27, delta * 1.55)
	elif _held != job.loadout:
		if _held:
			_trays[_held].hide()
		_held = job.loadout
		_raise = 0.0 if reduce else 0.21
		_carry.visible = _held > 0
	if _held:
		if not lowering:
			_raise = move_toward(_raise, 0.0, delta * 0.81)
		_trays[_held].show()
		_carry.position = Vector3(sway * 0.016, -0.281 - _raise + step * 0.006, -0.595) * 0.62
		_carry.rotation = Vector3(0.06, 0.0, sway * 0.019)

func _traffic() -> void:
	for i in _ships.size():
		var side := 1.0 if i % 2 == 0 else -1.0
		var x := fposmod(_time * side * 1.7 + 38.0 + 13 * (i % 2), 90) - 45.0
		if i < 2:
			_ships[i].position = Vector3(x, 2.2 + 3.3 * i, 32 + 12 * i)
			_ships[i].rotation.y = -side * PI * 0.5
		else:
			_ships[i].position = Vector3(30 * side, 5.4, x)
			_ships[i].rotation.y = PI if side > 0 else 0.0
		if _flight_cut and not reduce:
			var pass_angle := x * .095 + i * 1.75
			_ships[i].position.y += sin(pass_angle) * 1.35
			_ships[i].rotation.x = .129 * side * cos(pass_angle)
			_ships[i].rotation.z = -.28 * sin(pass_angle + .45)
		StationHangar.set_exhaust(_jets[i], 0.72, _time)
