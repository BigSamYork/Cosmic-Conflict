extends Node3D
## Render the operator's actual surroundings in a private viewport. All
## interactive geometry follows the job's positions, including after a load.
const Rules := preload("res://scripts/hallway_rules.gd")
const Shell := preload("res://scripts/hallway_concourse.gd")
const Machine := preload("res://scripts/hallway_scrubber.gd")
const Walker := preload("res://scripts/cantina_walker.gd")
const GLOW := IndustrialArt.LIGHT
const STEEL := IndustrialArt.STEEL
const GOLD := Shell.GOLD
const INK := Shell.DARK
const MINT := Color("#67eac8")
var camera := Camera3D.new()
var scrubber := Machine.new()
var _surface := ShaderMaterial.new()
var _map := Image.create(Rules.WIDTH, Rules.HEIGHT * Rules.BAYS, false, Image.FORMAT_RGBA8)
var _texture: ImageTexture
var _carts: Array[Node3D] = []
var _workers: Array[Walker] = []
var _lights: Array[StandardMaterial3D] = []
var _ships: Array[Node3D] = []
var _rotors: Array[Node3D] = []
var _bay := -1
var _wet := 0.0
var _reduce := false

func setup(job: Rules, reduced: bool) -> void:
	_reduce = reduced
	add_child(camera)
	camera.near = 0.052
	camera.far = 240.0
	camera.fov = 78.0
	camera.make_current()
	_lighting()
	_surface.shader = preload("res://shaders/cantina_surface.gdshader")
	_surface.set_shader_parameter("timber", preload("res://assets/textures/supply_crate_wood_albedo.png"))
	_surface.set_shader_parameter("panel", preload("res://assets/textures/supply_crate_steel_albedo.png"))
	_surface.set_shader_parameter("grime", FleetArt.HULL_GRIME)
	_surface.set_shader_parameter("deck", preload("res://assets/textures/completion_deck_pbr.png"))
	Shell.new().build(self, job, _surface)
	_floor(job)
	for lane in Rules.LANES.size():
		_crossing(lane, job)
	for id in ["hawk", "escort"]:
		var ship := FleetArt.model(id)
		ship.scale = Vector3.ONE * 0.96
		var jets := StationHangar.engine_streams(id, 3.9, id == "escort", true)
		ship.add_child(jets)
		_ships.append(ship)
		_rotors.append(jets)
		add_child(ship)
	add_child(scrubber)
	scrubber.build(_surface)
	refresh(job, 0.0)

func _lighting() -> void:
	var orbit := ShaderMaterial.new()
	orbit.shader = preload("res://shaders/cantina_orbit.gdshader")
	orbit.set_shader_parameter("weather", FleetArt.HULL_GRIME)
	orbit.set_shader_parameter("compatibility", RenderingServer.get_current_rendering_method() == "gl_compatibility")
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	env.sky.sky_material = orbit
	env.sky_rotation = Vector3(0.0, 2.437, 0)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#a6bbd2")
	env.ambient_light_energy = 0.41
	env.ambient_light_sky_contribution = 0.0
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.98
	env.glow_enabled = VectorArt.graphics_quality > 0
	env.glow_intensity = 0.6
	env.glow_bloom = 0.06
	camera.environment = env
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-32, 73, 0)
	sun.light_color = Color("#ffe1b7")
	sun.light_energy = 0.97
	add_child(sun)
	for i in 3:
		var z := -float(i) * 8
		_bulb(Vector3(0.88, 3.57, z + 1.51), Color("#bcf1ff"), 2.1, 6.1)
		_bulb(Vector3(-2.84, 2.38, z - 0.6), Color("#73c9fa"), 1.68, 3.87)
		_bulb(Vector3(2.75, 2.15, z - 4.0), Color("#ffb664"), 2.05, 4.45)
	_bulb(Vector3(0, 2.76, -21.5), Color("#b3ddff"), 1.75, 5.0)
	_bulb(Vector3(0, 3.17, 5.5), Color("#ffca86"), 1.61, 4.5)

func _bulb(at: Vector3, tint: Color, energy: float, reach: float) -> void:
	var light := OmniLight3D.new()
	light.position = at
	light.light_color = tint
	light.light_energy = energy
	light.omni_range = reach
	light.omni_attenuation = 1.25
	light.light_specular = 0.52
	add_child(light)

func _floor(job: Rules) -> void:
	for bay in Rules.BAYS:
		var fresh := Rules.fresh(job.seed_value, bay)
		for i in fresh.size():
			var current := fresh[i] if bay > job.completed else job.dirt[i] if bay == job.completed else 0.0
			_map.set_pixel(i % Rules.WIDTH, i / Rules.WIDTH + bay * Rules.HEIGHT, Color(current, fresh[i], 0))
	_texture = ImageTexture.create_from_image(_map)
	_bay = job.completed
	var finish := ShaderMaterial.new()
	finish.shader = preload("res://shaders/hallway_deck.gdshader")
	finish.set_shader_parameter("wear", FleetArt.HULL_GRIME)
	finish.set_shader_parameter("panels", preload("res://assets/textures/completion_deck_pbr.png"))
	finish.set_shader_parameter("footprint", Rules.AREA)
	finish.set_shader_parameter("centers", Vector3(job.bays[0].x, job.bays[1].x, job.bays[2].x))
	finish.set_shader_parameter("chemistry", Vector3(job.kinds[0], job.kinds[1], job.kinds[2]))
	finish.set_shader_parameter("deposits", _texture)
	var shape := PlaneMesh.new()
	shape.size = Vector2(8.67, 30.25)
	var deck := MeshInstance3D.new()
	deck.mesh = shape
	deck.position.z = -7.61
	deck.material_override = finish
	add_child(deck)

func _update_floor(job: Rules, delta: float) -> void:
	if not job.cleaning and _wet <= 0 and _bay == job.completed:
		return
	if job.cleaning:
		_wet = 1.12
	for zone in range(maxi(_bay - 1, 0), mini(job.completed + 1, Rules.BAYS)):
		for i in Rules.WIDTH * Rules.HEIGHT:
			var x := i % Rules.WIDTH
			var y := i / Rules.WIDTH + Rules.HEIGHT * zone
			var cell := _map.get_pixel(x, y)
			var now := job.dirt[i] if zone == job.completed else 0.0
			cell.b = 1.0 if now + 0.003 < cell.r and not _reduce else maxf(0.0, cell.b - delta)
			if _wet <= delta:
				cell.b = 0
			cell.r = now
			_map.set_pixel(x, y, cell)
	_texture.update(_map)
	_bay = job.completed
	_wet = maxf(0.0, _wet - delta)

func _crossing(lane: int, job: Rules) -> void:
	var z: float = Rules.LANES[lane]
	var cart := Node3D.new()
	cart.rotation.y = -PI * 0.5 * job.directions[lane]
	add_child(cart)
	_carts.append(cart)
	StageArt.shadow(cart, Vector3.ZERO, Vector2(0.82, 1.21), 0.9)
	var h := IndustrialArt.new()
	h.box(Vector3.UP * 0.33, Vector3(1.07, 0.431, 1.51), GOLD, 0.091)
	h.box(Vector3.UP * 0.16, Vector3(0.981, 0.185, 1.446), INK, 0.07)
	h.box(Vector3.UP * 0.564, Vector3(1.09, 0.097, 1.559), INK, 0.024)
	h.box(Vector3.UP * 0.918, Vector3(0.93, 0.613, 1.264), Shell.BLUE, 0.054, Basis.IDENTITY, Shell.DECK)
	h.box(Vector3.UP * 1.235, Vector3(0.981, 0.113, 1.311), Shell.IRON, 0.017)
	for s: float in [-1, 1]:
		h.box(Vector3(0, 0.916, s * 0.381), Vector3(0.995, 0.758, 0.079), Shell.BRASS, 0.011, Basis.IDENTITY, STEEL)
		h.box(Vector3(0.539 * s, 0.361, 0), Vector3(0.029, 0.092, 1.21), INK, 0.009)
		for j in 6:
			h.box(Vector3(0.552 * s, 0.361, (j - 2.5) * 0.194), Vector3(0.015, 0.045, 0.119), GOLD, 0, Basis.IDENTITY, GLOW)
		for k in [-1, 1]:
			var wheel := Vector3(s * 0.468, 0.147, k * 0.484)
			h.rod(wheel, wheel + Vector3.RIGHT * s * 0.108, 0.145, INK, h.FRAME, 18)
			h.rod(wheel, wheel + Vector3.RIGHT * s * 0.114, 0.094, Shell.PALE, STEEL, 14)
		h.box(Vector3(0.339 * s, 0.341, -0.748), Vector3(0.231, 0.122, 0.073), Shell.ICE, 0.019, Basis.IDENTITY, GLOW)
		Shell.new().label(cart, Vector3(0.481 * s, 0.93, 0), s * PI * 0.5, "C %02d" % (12 + lane), Shell.WHITE, 0.209)
	h.rod(Vector3(0, 1.29, 0), Vector3(0, 1.342, 0), 0.132, INK)
	h.rod(Vector3(0, 1.342, 0), Vector3(0, 1.478, 0), 0.074, Color("#ffa530"), GLOW)
	cart.add_child(h.instance(_surface))
	var worker := Walker.new()
	add_child(worker)
	worker.setup(0 if lane == 0 else 5, _surface)
	_workers.append(worker)
	var warning := StandardMaterial3D.new()
	warning.emission_enabled = true
	warning.emission_energy_multiplier = 1.4
	_lights.append(warning)
	var strip := IndustrialArt.new()
	for side in [-1, 1]:
		for n in 21:
			strip.box(Vector3((n - 10) * 0.348, 0.009, z + 1.161 * side), Vector3(0.214, 0.012, 0.038), GOLD)
		strip.box(Vector3(3.854 * side, 2.76, z), Vector3(0.151, 0.071, 2.17), GOLD)
		strip.box(Vector3(side * 1.952, 3.079, z), Vector3(0.129, 0.151, 0.33), GOLD)
	add_child(strip.instance(warning))

func refresh(job: Rules, delta: float) -> void:
	var dt := 0.0 if job.awaiting_input else delta
	var sway := 0.0 if _reduce or not job.moving else sin(job.travel * 5.3)
	camera.position = Vector3(job.position.x, 1.46 + sway * 0.009, job.position.y)
	camera.rotation = Vector3(job.pitch, -job.yaw, 0.0034 * sway)
	scrubber.refresh(job, dt, _reduce)
	_update_floor(job, dt)
	for lane in Rules.LANES.size():
		var cart := job.cart(lane)
		_carts[lane].position = Vector3(cart.x, 0.0, cart.y)
		_workers[lane].stride(job.escort(lane), -PI * 0.5 * job.directions[lane],
			job.elapsed * job._speed[lane], job.position)
		var light := MINT if job.safe_to_cross(lane, job.position.x) else Color("#ff532e")
		_lights[lane].emission = light
		_lights[lane].albedo_color = light
	for i in _ships.size():
		var side := 1.0 if i == 0 else -1.0
		_ships[i].position = Vector3(16.0 + 9.0 * i, 2.43 + i * 0.8, fposmod(14 - 5.2 * side * job.elapsed + 29 * i, 67) - 31)
		_ships[i].rotation.y = 0 if i == 0 else PI
		StationHangar.set_exhaust(_rotors[i], 0.73, job.elapsed)
