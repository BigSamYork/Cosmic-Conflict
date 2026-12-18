extends Node3D
## Local X/Z is also the coordinate frame of the explorer's suit. The
## landing apron, both interactables and their collision outlines share it.

const Sites := preload("res://scripts/planet_sites.gd")
const FACILITIES := ["ignis_exchange", "cryo_greenhouse", "kharon_caravanserai",
	"thalassa_wave_station", "xylo_canopy_clinic", "vespera_lantern_hotel"]
const FLORA := ["ignis_aloe", "cryo_rime_spruce", "kharon_yucca",
	"thalassa_lotus", "xylo_mangrove", "vespera_ginkgo"]
const ACCENT := ["#ffba62", "#75def1", "#89e3ab"]
const DECK := 0.18
const HATCH := Vector2(0, -7)
const START := Vector2(0, -16)
const REACH := 2.75

var endpoint: Vector2
var index: int
var heading: float
var blockers := PackedVector3Array()
var _dish: Node3D
var _lamps: Array[StandardMaterial3D] = []

func build(planet: Dictionary, site: int, ship_radius: float) -> void:
	index = site
	var biome := Sites.biome(planet)
	var rng := RandomNumberGenerator.new()
	rng.seed = int(planet.seed) ^ (0x53c90 + index)
	var side := 1.0 if rng.randi() % 2 else -1.0
	endpoint = Vector2(side * rng.randf_range(6.0, 10.0), -rng.randf_range(24.0, 30.0))
	var tint := Color(ACCENT[index])
	var kit := IndustrialArt.new()
	_pad(kit, tint)
	_path(kit, START, endpoint, tint)
	_terminal(kit, START, Color("#ffb857"), false)
	_terminal(kit, endpoint, tint, true)
	var structure := kit.instance()
	structure.name = "LandingApron"
	structure.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	add_child(structure)
	# A ring of shelter, transport and cargo leaves a clear path from the
	# ramp to the breaker and on to the work site, including for the Titan.
	_block(Vector2.ZERO, ship_radius)
	_prop(FACILITIES[biome], Vector2(-side * 24, -24), 19.0, 8.0, side * 0.64)
	_prop("field_rover", Vector2(side * 16.0, -3.0), 3.6, 2.95, 0.72)
	_prop("hangar_cargo_box_a", Vector2(-side * 14.0, -6.0), 2.3, 2.9, 0.19)
	_prop("hangar_cargo_box_b", Vector2(-side * 15.0, -12.0), 2.2, 2.8, -0.38)
	match index:
		0:
			# The arch spans the aisle. Its overhead beam is high enough to
			# walk under, so only the two feet block the suit.
			_prop("cargo_gantry", endpoint + Vector2.UP * 4, 7.8, 0, 0.0)
			for direction in [-1, 1]:
				_block(endpoint + Vector2(direction * 7.1, -4), 1.64)
		1:
			var tower := _prop("radar_pedestal", endpoint + Vector2.UP * 4.4, 6, 2.2, 0)
			_dish = FleetArt.model("survey_dish", "ground")
			_dish.position = Vector3(tower.position.x, 9.8, tower.position.z)
			add_child(_dish)
		2: _vent()
	# Landmark silhouettes identify pads before their short-range lamps
	# appear. Scale the reused assets by actual bounds, including the root.
	for i in 6:
		var p := Vector2.UP.rotated(rng.randf_range(-2.85, 2.85)) * rng.randf_range(46, 59)
		_prop(FLORA[biome], p, rng.randf_range(3.2, 9.5), 0, rng.randf_range(0, TAU))

func _prop(id: String, p: Vector2, height: float, radius: float, angle: float) -> Node3D:
	var model := FleetArt.model(id, "ground")
	var box := FleetArt.mesh_for(id, "ground").get_aabb()
	var ratio := minf(height / box.size.y, 18.0 / maxf(box.size.x, box.size.z))
	model.scale = Vector3.ONE * ratio
	model.rotation.y = angle
	model.position = Vector3(p.x, -box.position.y * ratio - 0.04, p.y)
	var mesh := model.get_child(0) as MeshInstance3D
	mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	if height < 12.0:
		mesh.visibility_range_end = 320.0
		mesh.visibility_range_end_margin = 24.0
	add_child(model)
	StageArt.shadow(self, Vector3(p.x, 0, p.y), Vector2(box.size.x, box.size.z) * ratio * 0.76).rotation.y = angle
	if radius > 0:
		_block(p, maxf(radius, 0.53 * ratio * maxf(box.size.x, box.size.z)))
	return model

func _pad(kit: IndustrialArt, tint: Color) -> void:
	var ink := IndustrialArt.SEAL
	kit.rod(Vector3.DOWN * 0.12, Vector3.UP * DECK, 11.6, Color("#545d60"), IndustrialArt.FRAME, 48)
	for i in 36:
		var basis_y := Basis(Vector3.UP, i * TAU / 36.0)
		var spoke := basis_y.z
		var top := Vector3.UP * DECK
		kit.box(top + spoke * 10.89, Vector3(1.83, 0.052, 0.89), ink, 0.0, basis_y)
		kit.box(top + spoke * 10.16, Vector3(1.57, 0.024, 0.23), IndustrialArt.WHITE, 0.0, basis_y)
		if i % 3 == 0:
			kit.box(top + spoke * 11.26, Vector3(0.79, 0.15, 0.27), tint, 0.0, basis_y, IndustrialArt.LIGHT)
			kit.box(top + spoke * 8.13, Vector3(0.055, 0.012, 3.75), ink, 0.0, basis_y)
	for side in [-1, 1]:
		kit.box(Vector3(2.8 * side, DECK, 0), Vector3(0.62, 0.027, 8.9), IndustrialArt.WHITE)
		for i in 6:
			kit.box(Vector3(1.64 * side, 0.01, -10.89 - i * 1.22), Vector3(0.17, 0.06, 0.75), tint)
	kit.box(Vector3(0, DECK, 0), Vector3(5.2, 0.03, 0.59), IndustrialArt.WHITE)
	var serial := Label3D.new()
	serial.text = "0%d" % (index + 1)
	serial.font_size = 128
	serial.pixel_size = 0.018
	serial.modulate = tint
	serial.outline_size = 0
	serial.position = Vector3(0, DECK + 0.04, 7.21)
	serial.rotation.x = -PI / 2.0
	serial.visibility_range_end = 180
	add_child(serial)

func _path(kit: IndustrialArt, a: Vector2, b: Vector2, tint: Color) -> void:
	var normal := a.direction_to(b).orthogonal()
	for side: float in [-1.0, 1.0]:
		var offset := normal * side * 1.6
		for i in 10:
			var t := i / 10.0
			var p := a.lerp(b, t) + offset
			var q := a.lerp(b, t + 0.055) + offset
			kit.rail(Vector3(p.x, 0.018, p.y), Vector3(q.x, 0.018, q.y), Vector2(0.11, 0.04), tint, IndustrialArt.LIGHT)

func _terminal(kit: IndustrialArt, p: Vector2, tint: Color, final: bool) -> void:
	var foot := Vector3(p.x, 0, p.y)
	_block(p, 1.22)
	StageArt.shadow(self, foot, Vector2(1.65, 1.12))
	kit.box(foot + Vector3.UP * 0.09, Vector3(1.74, 0.18, 1.29), IndustrialArt.SEAL, 0.04)
	kit.box(foot + Vector3.UP * 0.74, Vector3(1.44, 1.20, 1.04), Color("#505d67"), 0.065)
	kit.box(foot + Vector3.UP * 1.32, Vector3(1.56, 0.18, 1.13), tint, 0.05)
	kit.box(foot + Vector3(0, 0.8, 0.519), Vector3(1.08, 0.66, 0.11), IndustrialArt.SEAL, 0.03)
	for i in 5:
		kit.box(foot + Vector3(0, 0.61 + i * 0.09, 0.579), Vector3(0.9, 0.04, 0.04), IndustrialArt.ALLOY)
	for side: float in [-1, 1]:
		kit.rod(foot + Vector3(0.72 * side, 0.16, 0.54), foot + Vector3(0.72 * side, 1.58, 0.54),
			0.07, IndustrialArt.SAFETY)
	kit.rod(foot + Vector3(0.51, 1.4, -0.35), foot + Vector3(0.51, 2.48, -0.35), 0.055, IndustrialArt.IRON)
	var lights := IndustrialArt.new()
	lights.rod(foot + Vector3(0.51, 2.15, -0.35), foot + Vector3(0.51, 2.52, -0.35), 0.117, Color.WHITE)
	lights.box(foot + Vector3(0, 1.44, 0.17), Vector3(0.87, 0.088, 0.47), Color.WHITE, 0.02, Basis(Vector3.RIGHT, 0.18))
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.albedo_color = tint
	_lamps.append(material)
	add_child(lights.instance(material))
	var tag := Label3D.new()
	tag.text = ["VAULT", "UPLINK", "ASSAY"][index] if final else ["POWER", "FUSES", "KITS"][index]
	tag.font_size = 72
	tag.pixel_size = 0.0031
	tag.position = foot + Vector3(0, 1.3, 0.572)
	tag.outline_size = 7
	tag.visibility_range_end = 42
	add_child(tag)

func _vent() -> void:
	var kit := IndustrialArt.new()
	for i in 14:
		var radial := Vector3.FORWARD.rotated(Vector3.UP, i * 2.4)
		var p := Vector3(endpoint.x, -0.12, endpoint.y - 3.6) + radial * (1.3 + (i % 3) * 0.43)
		var tip := p + Vector3.UP * (1.2 + 0.89 * (i % 5)) + radial * 0.73
		kit.rod(p, tip, 0.65, Color("#4f9788"), IndustrialArt.GLASS, 6, 0.21)
		kit.rod(tip, tip + Vector3.UP * 0.31, 0.21, Color("#70e5ac"), IndustrialArt.LIGHT, 6, 0.013)
	_block(endpoint + Vector2.UP * 3.6, 3.05)
	add_child(kit.instance())

func _block(p: Vector2, radius: float) -> void:
	blockers.append(Vector3(p.x, p.y, radius))

func walk_step(p: Vector2) -> Vector2:
	# Slide around the circular footprints rather than walking through
	# the ship or getting stuck on a control cabinet's corner.
	for obstacle in blockers:
		var center := Vector2(obstacle.x, obstacle.y)
		if p.distance_squared_to(center) < obstacle.z * obstacle.z:
			var outward := center.direction_to(p) if center != p else Vector2.DOWN
			p = center + outward * obstacle.z
	return p.limit_length(Sites.WALK_LIMIT)

func local_point(p: Vector2, y: float) -> Vector3:
	return transform * Vector3(p.x, y, p.y)

func advance(time: float, prepared: bool, surveyed: bool) -> void:
	if _dish and surveyed:
		_dish.rotation.y = time * 0.48
	for i in 2:
		var done := surveyed if i == 1 else prepared
		var light := Color(ACCENT[index]) if i == 1 else Color("#ffb857")
		if done:
			light = Color("#40d692")
		elif i == 1 and not prepared:
			light = Color("#384f64")
		elif VectorArt.graphics_quality > 0:
			light *= 1.36 + 0.32 * sin(time * 3.8)
		_lamps[i].albedo_color = light
