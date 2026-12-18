extends Node3D
## View from the crane cab. Everything from the ship to the sheaves is
## rendered in the same isolated 3D world as the suspended load.

const Job := preload("res://scripts/deckhand_rules.gd")
const Kit := preload("res://scripts/deckhand_fittings.gd")
const Cab := preload("res://scripts/deckhand_cab.gd")
const ThemeKit := preload("res://scripts/flight_console_theme.gd")
const CAB := Vector3(0, 10.8, 13.8)
const AIM := Vector3(0, 2.68, 0)
const TRAVEL_HEIGHT := 5.04
const BRIDGE_HEIGHT := 10.27
const ROPE_ENDS := [Vector2(-0.78, -0.54), Vector2(-0.78, 0.54), Vector2(0.78, -0.54), Vector2(0.78, 0.54)]

var camera := Camera3D.new()
var reduce := false
var _fine := false
var _metal := ShaderMaterial.new()
var _bridge: MeshInstance3D
var _trolley: MeshInstance3D
var _hoist: MeshInstance3D
var _cables: Array[MeshInstance3D] = []
var _jaws: Array[MeshInstance3D] = []
var _freight: Array[MeshInstance3D] = []
var _work_light := SpotLight3D.new()
var _cab := Cab.new()

func setup(job: Job, reduced: bool, high_quality: bool) -> void:
	reduce = reduced
	_fine = high_quality
	_metal.shader = preload("res://shaders/workshop_metal.gdshader")
	_metal.set_shader_parameter("wear_map", FleetArt.HULL_GRIME)
	add_child(camera)
	camera.near = 0.055
	camera.far = 110.0
	camera.fov = 61.0
	camera.make_current()
	_lighting()
	_station(job)
	_machine()
	camera.add_child(_cab)
	_cab.build(_metal)
	refresh(job)

func _lighting() -> void:
	var sky := Sky.new()
	var atmosphere := ShaderMaterial.new()
	atmosphere.shader = preload("res://shaders/cantina_orbit.gdshader")
	atmosphere.set_shader_parameter("weather", FleetArt.HULL_GRIME)
	var compatibility := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	atmosphere.set_shader_parameter("compatibility", compatibility)
	sky.sky_material = atmosphere
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.sky_rotation = Vector3(0.19, PI - 0.14, 0)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#93bad5")
	env.ambient_light_energy = 0.16
	env.ambient_light_sky_contribution = 0.0
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.68 if compatibility else 0.72
	env.glow_enabled = _fine
	env.glow_intensity = 0.55
	env.glow_bloom = 0.032
	camera.environment = env
	var key := DirectionalLight3D.new()
	key.rotation_degrees = Vector3(-52, -36, 0)
	key.light_color = Color("#e7f2ff")
	key.light_energy = 0.24 if compatibility else 0.64
	key.shadow_enabled = _fine
	key.directional_shadow_max_distance = 40.0
	key.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	add_child(key)
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-19, 142, 0)
	rim.light_color = Color("#ffb278")
	rim.light_energy = 0.24 if compatibility else 0.63
	add_child(rim)
	for side: float in [-1, 1]:
		var fill := OmniLight3D.new()
		fill.position = Vector3(7.42 * side, 5.34, -4.7)
		fill.light_color = Color("#6dd7ff") if side < 0 else Color("#ff9b48")
		fill.omni_range = 12.0
		fill.light_energy = 0.76 if compatibility else 2.26
		add_child(fill)
	_work_light.rotation.x = -PI * 0.5
	_work_light.spot_range = 8.0
	_work_light.spot_angle = 23.0
	_work_light.spot_angle_attenuation = 0.44
	_work_light.spot_attenuation = 0.58
	add_child(_work_light)

func _part(kit: IndustrialArt, title: String, casts := false) -> MeshInstance3D:
	var model := kit.instance(_metal)
	model.name = title
	if _fine and casts:
		model.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	add_child(model)
	return model

func _stencil(parent: Node3D, where: Vector3, text: String, height: float) -> void:
	var plate := Label3D.new()
	plate.text = text
	plate.font = ThemeKit.typeface(1.25)
	plate.font_size = 96
	plate.pixel_size = height / 72.0
	plate.modulate = Color("#fffdea")
	plate.outline_size = 3
	plate.position = where
	parent.add_child(plate)

func _station(job: Job) -> void:
	var floor_plate := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(35, 31)
	floor_plate.mesh = plane
	floor_plate.position.z = -5.6
	var deck := ShaderMaterial.new()
	deck.shader = preload("res://shaders/workshop_deck.gdshader")
	deck.set_shader_parameter("apron", preload("res://assets/textures/intro_apron_pbr.png"))
	deck.set_shader_parameter("wear_map", FleetArt.HULL_GRIME)
	deck.set_shader_parameter("center", floor_plate.position)
	deck.set_shader_parameter("half_size", plane.size * 0.5)
	floor_plate.material_override = deck
	add_child(floor_plate)
	var scene := IndustrialArt.new()
	Kit.structure(scene)
	for i in Job.LOADS:
		var berth := job.berths[i]
		var source := job.sources[i]
		Kit.platform(scene, source, i, false)
		Kit.platform(scene, berth, i, true)
		for at: Vector2 in [source, berth]:
			StageArt.shadow(self, Vector3(at.x, 0, at.y), Vector2(2.82, 2.26), 0.81)
		var container := _part(Kit.freight(i), "Cargo_" + Job.LABELS[i], true)
		_stencil(container, Vector3(0, Kit.HEIGHT * 0.5, 1.008), Job.LABELS[i], 0.58)
		_stencil(self, Vector3(berth.x, Kit.DOCK - 0.22, berth.y + 1.57), Job.LABELS[i], 0.29)
		_freight.append(container)
	_part(scene, "LoadingGallery")
	var ship := FleetArt.model("titan")
	var gear := StageArt.landing_gear(ship, "titan")
	FleetArt.set_pristine(ship)
	ship.get_child(0).set_instance_shader_parameter(&"parked", true)
	for part: MeshInstance3D in ship.find_children("*", "MeshInstance3D", true, false):
		if _fine:
			part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	ship.scale = Vector3.ONE * 1.27
	ship.position = Vector3(-0.64, float(gear.get_meta("height")) * 1.27 + Kit.DOCK, -14.65)
	ship.rotation.y = -0.41
	add_child(ship)
	StageArt.shadow(self, Vector3(-0.64, Kit.DOCK, -14.65), Vector2(7.61, 5.36), 0.85)

func _machine() -> void:
	_bridge = _part(Kit.gantry(), "Bridge")
	_trolley = _part(Kit.winch(), "Trolley", true)
	_hoist = _part(Kit.hoist(), "Spreader", true)
	for side: float in [-1, 1]:
		_jaws.append(_part(Kit.jaw(side), "Grab", true))
	var rope := IndustrialArt.new()
	rope.rod(Vector3.ZERO, Vector3.UP, 0.032, Kit.BLACK, Kit.METAL)
	for end in ROPE_ENDS:
		_cables.append(_part(rope, "WinchCable"))

func refresh(job: Job) -> void:
	var pos := job.position
	camera.position = CAB if reduce else CAB + Vector3(pos.x * 0.14, 0, pos.y * 0.11)
	camera.look_at(AIM + (camera.position - CAB))
	_cab.update_controls(job, reduce)
	var hook := job.hook()
	var t := job.progress()
	var down := smoothstep(0.06, 0.43, t) * (1.0 - smoothstep(0.56, 0.94, t))
	var jaws := smoothstep(0.41, 0.57, t)
	var closed := 1.0 - jaws if job.carrying else jaws
	var stop := Kit.DOCK if job.carrying else Kit.RACK
	var height := lerpf(TRAVEL_HEIGHT, stop + Kit.HEIGHT, down)
	_bridge.position = Vector3(0, BRIDGE_HEIGHT, pos.y)
	_trolley.position = Vector3(pos.x, BRIDGE_HEIGHT, pos.y)
	_hoist.position = Vector3(hook.x, height, hook.y)
	for i in 2:
		_jaws[i].position = _hoist.position + Vector3.RIGHT * (i * 2 - 1) * lerpf(1.53, 1.29, closed)
	for i in ROPE_ENDS.size():
		var end: Vector2 = ROPE_ENDS[i]
		var base := _hoist.position + Vector3(end.x, 0.52, end.y)
		var top := _trolley.position + Vector3(end.x, -0.16, end.y)
		_cables[i].transform = Transform3D(Basis(Vector3.RIGHT, top - base, Vector3.BACK), base)
	for i in Job.LOADS:
		var mounted := job.order.find(i) < job.completed
		if i == job.cargo() and job.carrying and t >= 0.5:
			mounted = true
		if i == job.cargo() and job.attached() and not mounted:
			_freight[i].position = _hoist.position - Vector3.UP * Kit.HEIGHT
		else:
			var pad := job.berths[i] if mounted else job.sources[i]
			if mounted:
				# Roll the crate toward the ship once the jaws have cleared.
				# Its position is derived from the same saved winch stroke.
				var travel := smoothstep(0.74, 1.0, t) if i == job.cargo() and job.carrying else 1.0
				pad.y -= travel * 1.87
			_freight[i].position = Vector3(pad.x, Kit.DOCK if mounted else Kit.RACK, pad.y)
	_work_light.position = _hoist.position + Vector3.UP * 0.14
	_work_light.light_color = Color("#6affbf") if job.ready() else Color("#9ee8ff")
	_work_light.light_energy = lerpf(1.76, 0.28, down)
