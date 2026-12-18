class_name MineralPickup
extends Node3D

const Discharge := preload("res://scripts/discharge_art.gd")
const Art := preload("res://scripts/industrial_art.gd")
const LIFETIME: float = 12.0
const CARGO_LIFETIME := 26.0
const COLLECT_RADIUS: float = 2.6
const TRACTOR_RANGE: float = 32.0
const TRACTOR_SPEED: float = 92.0
const SHIELD_CHARGE := 15

var active: bool = true
var age: float = 0.0
var being_pulled: bool = false
var model: Node3D
var tether: MeshInstance3D
var biological: bool = false
var good := "ore"
var deposit_id := -1
var lifetime := LIFETIME
var full_notified := false

func needs_scoops() -> bool:
	return good not in ["ore", "scrap"]

func _ready() -> void:
	# The close shell carries the translucent grooves and fine vascular
	# relief of the active eggs. Far hulls are reserved for the backdrop.
	if biological:
		model = XyloArt.egg_ship(2, false)
	elif needs_scoops():
		model = _container(good)
	else:
		model = _wreckage() if good == "scrap" else create_model()
	add_child(model)
	tether = Discharge.channel(Color("#5af2c4"), 0.46, Discharge.Shape.TETHER, Discharge.Spectrum.ION)
	tether.add_child(Discharge.glow(Color("#69efd1"), 3.05, 0.032))
	add_child(tether)
	tether.hide()

static func _container(cargo: String) -> Node3D:
	var key := "jettisoned_" + cargo
	var cached := VectorArt.cached_model(key)
	if cached != null:
		return cached
	var art := Art.new()
	var light := Color("#8cf8dc")
	if cargo == "capsule":
		# Round pressure vessel, recessed pilot window and rescue lights.
		art.oval(Vector3.ZERO, Vector3(0.92, 1.45, 0.92), Art.WHITE)
		art.oval(Vector3(0, 0.35, 0.55), Vector3(0.58, 0.74, 0.52), Art.SEAL, Art.FRAME)
		art.oval(Vector3(0, 0.36, 0.63), Vector3(0.49, 0.61, 0.48), Color("#28628c"), Art.GLASS)
		for side: float in [-1.0, 1.0]:
			art.rod(Vector3(0, 0.96 * side, 0), Vector3(0, 1.19 * side, 0), 0.76, Color("#e65a22"), Art.PAINT, 14, 0.61)
			art.rod(Vector3(0, 1.28 * side, 0), Vector3(0, 1.44 * side, 0), 0.46, Art.IRON)
			art.rod(Vector3(0, 1.44 * side, 0), Vector3(0, 1.50 * side, 0), 0.34, Color("#ffa947"), Art.SIGNAL)
			art.box(Vector3(side * 0.92, 0, 0), Vector3(0.08, 0.72, 0.18), light, 0.02, Basis.IDENTITY, Art.LIGHT)
	else:
		var paint: Color = {"grain": Art.SAFETY, "alloy": Color("#456f96"), "meds": Color("#2a967a")}.get(cargo, Art.ALLOY)
		art.box(Vector3.ZERO, Vector3(1.52, 1.52, 2.0), paint, 0.16)
		for side: float in [-1.0, 1.0]:
			var end := Vector3(0, 0, side * 1.0)
			art.box(end, Vector3(1.72, 1.72, 0.18), Art.IRON, 0.06, Basis.IDENTITY, Art.STEEL)
			art.box(end * 1.11, Vector3(1.41, 1.41, 0.08), Art.ALLOY, 0.03)
			art.box(end * 1.16, Vector3(0.92, 0.18, 0.02), light, 0, Basis.IDENTITY, Art.LIGHT)
			if cargo == "meds":
				art.box(end * 1.16, Vector3(0.18, 0.92, 0.02), light, 0, Basis.IDENTITY, Art.LIGHT)
			for y: float in [-0.71, 0.71]:
				var edge := Vector3(0.71 * side, y, 0)
				art.rod(edge + Vector3.FORWARD, edge + Vector3.BACK, 0.104, Art.IRON)
		for i in 3:
			art.box(Vector3(0, 0, (i - 1) * 0.55), Vector3(1.59, 1.59, 0.08), paint.lightened(0.2), 0.03)
	return VectorArt.remember_model(key, art.build())

static func _wreckage() -> Node3D:
	var cached := VectorArt.cached_model("salvage_wreckage")
	if cached != null:
		return cached
	# A torn radiator stack and a fuel line still attached to a shear frame.
	var art := Art.new()
	art.box(Vector3.ZERO, Vector3(1.4, 0.82, 1.1), Art.SEAL, 0.12, Basis.IDENTITY, Art.FRAME)
	for i in 7:
		var x := -0.61 + i * 0.19
		var skew := Basis(Vector3.BACK, -0.3 if i == 0 else 0.14 if i == 1 else 0.0)
		art.box(Vector3(x, 0.18, 0), Vector3(0.086, 1.17, 1.23), Art.ALLOY, 0.03, skew, Art.STEEL)
	for side: float in [-1.0, 1.0]:
		var edge := Vector3(0, -0.25, side * 0.67)
		art.rail(edge - Vector3(1.12, 0.19, 0), edge + Vector3(0.86, 0.04, 0), Vector2(0.14, 0.26), Art.SAFETY)
		art.rod(edge - Vector3(0.87, -0.33, 0), edge + Vector3(0.99, 0.37, 0), 0.078, Art.IRON)
		art.box(edge + Vector3(0.18, 0.04, side * 0.09), Vector3(0.77, 0.08, 0.04), Color("#ffc169"), 0.01, Basis.IDENTITY, Art.LIGHT)
	art.rod(Vector3(0.93, 0.44, -0.67), Vector3(0.99, 0.37, 0.67), 0.16, Art.ALLOY)
	return VectorArt.remember_model("salvage_wreckage", art.build())

static func create_model() -> Node3D:
	var cached: Node3D = VectorArt.cached_model("mineral_core")
	if cached != null:
		return cached
	var art := Art.new()
	var rng := RandomNumberGenerator.new()
	rng.seed = 461892
	# The prism roots all enter the same fractured stone matrix.
	_matrix(art)
	_deposit(art, rng, Vector3(0.05, -0.42, -0.02), Vector3(-0.21, 1.42, -0.12), 0.43, Color("#218255"), true)
	for i in 7:
		var radial := Vector3.RIGHT.rotated(Vector3.UP, TAU * i / 7.0)
		var start := radial * 0.35 - Vector3.UP * 0.39
		var top := radial * rng.randf_range(0.72, 1.14) + Vector3.UP * rng.randf_range(0.21, 0.91)
		var tint := Color("#1e7955").lerp(Color("#2a9874"), rng.randf())
		_deposit(art, rng, start, top, rng.randf_range(0.19, 0.36), tint, true)
		var root := radial * rng.randf_range(0.68, 0.89)
		_deposit(art, rng, root * 0.48 - Vector3.UP * 0.43, root - Vector3.UP * 0.59,
			rng.randf_range(0.19, 0.34), Color("#776351"), false)
	var material := ShaderMaterial.new()
	material.shader = preload("res://shaders/mineral_core.gdshader")
	material.set_shader_parameter(&"strata", preload("res://assets/ground/regolith.png"))
	return VectorArt.remember_model("mineral_core", art.build(material))

static func _matrix(art: Art) -> void:
	# Break the underside on the same asymmetric bedding planes as its
	# parent formation. An extruded prism here reads as a manufactured base.
	var rings := 8
	var count := 16
	var previous := PackedVector3Array()
	var origin := Vector3(0.043, -0.423, 0.019)
	for row in range(rings + 1):
		var current := PackedVector3Array()
		var latitude := PI * row / rings
		for i in count:
			var heading := TAU * (float(i) + 0.5 * (row % 2)) / count
			var ray := Vector3(sin(latitude) * cos(heading), cos(latitude), sin(latitude) * sin(heading))
			var point := AsteroidArt.point(ray, 2) * Vector3(0.843, 0.921, 0.869)
			current.append(origin + point.rotated(Vector3.BACK, -0.17))
		if row > 0:
			for i in count:
				var next := (i + 1) % count
				if row > 1:
					_stratum(art, previous[i], previous[next], current[i], origin)
				if row < rings:
					_stratum(art, current[next], current[i], previous[next], origin)
		previous = current

static func _stratum(art: Art, a: Vector3, b: Vector3, c: Vector3, center: Vector3) -> void:
	var normal := (b - a).cross(c - a).normalized()
	var radial := ((a + b + c) / 3.0 - center).normalized()
	if normal.dot(radial) < 0:
		normal = -normal
	art.triangle(a, b, c, Color("#766d63"), normal.lerp(radial, 0.35).normalized(), 0.14)

static func _deposit(art: Art, rng: RandomNumberGenerator, root: Vector3, tip: Vector3,
		radius: float, tint: Color, crystal: bool) -> void:
	var sides := 6 if crystal else 9
	var axis := root.direction_to(tip)
	var u := axis.cross(Vector3.BACK if absf(axis.z) < 0.88 else Vector3.UP).normalized()
	var v := axis.cross(u)
	var foot := PackedVector3Array()
	var crown := PackedVector3Array()
	var broken := PackedVector3Array()
	var turn := rng.randf() * TAU
	var chip := tip + (u * 0.13 + v * 0.056) * radius
	for i in sides:
		var angle := turn + (i + rng.randf_range(-0.09, 0.09)) * TAU / sides
		var ray := radius * (u * cos(angle) + v * sin(angle))
		var extent := rng.randf_range(0.83, 1.04) if crystal else rng.randf_range(0.74, 1.23)
		foot.append(root + ray * extent - axis * rng.randf_range(0.07, 0.19) * radius)
		var height := rng.randf_range(0.61, 0.84) if crystal else rng.randf_range(0.42, 0.73)
		var p := root.lerp(tip, height) + ray * extent * rng.randf_range(0.88, 1.03)
		crown.append(p)
		broken.append(p.lerp(chip, rng.randf_range(0.55, 0.92)) + ray * rng.randf_range(-0.07, 0.08))
	for i in sides:
		var j := (i + 1) % sides
		var normal := (foot[j] - foot[i]).cross(crown[i] - foot[i]).normalized()
		var bevel := (crown[j] - crown[i]).cross(broken[i] - crown[i]).normalized()
		art.panel(foot[i], foot[j], crown[j], crown[i], tint, 0.54 if crystal else 0.14, normal)
		art.panel(crown[i], crown[j], broken[j], broken[i], tint, 0.77 if crystal else 0.14, bevel)
		art.triangle(broken[i], broken[j], chip, tint, axis, 0.96 if crystal else 0.14)
		art.triangle(foot[i], root, foot[j], tint, -axis, 0.54 if crystal else 0.14)

func advance(delta: float, previous_pilot: Vector3, pilot: Vector3, tractor: bool, available := true) -> bool:
	if not active:
		return false
	age += delta
	# Expire on the boundary even when accumulated ticks fall a few ulps
	# short. A live canister must still be live after a JSON round trip.
	if age >= lifetime - 0.000001:
		being_pulled = false
		tether.hide()
		active = false
		hide()
		return false
	var previous: Vector3 = global_position
	being_pulled = false
	if available and tractor and previous.distance_to(pilot) <= TRACTOR_RANGE:
		var query := PhysicsRayQueryParameters3D.create(previous, pilot, 1)
		if get_world_3d().direct_space_state.intersect_ray(query).is_empty():
			being_pulled = true
			global_position = previous.move_toward(pilot, TRACTOR_SPEED * delta)
	var closest: Vector3 = Geometry3D.get_closest_point_to_segment(Vector3.ZERO, previous - previous_pilot, global_position - pilot)
	if available and closest.length() <= COLLECT_RADIUS:
		being_pulled = false
		tether.hide()
		active = false
		hide()
		return true
	model.rotation = Vector3(age * 0.7, age, 0)
	model.scale = Vector3.ONE * minf(1.0, (lifetime - age) / 1.5)
	tether.visible = being_pulled
	if being_pulled:
		Discharge.align(tether, Vector3.ZERO, to_local(pilot))
		Discharge.drive(tether, age, 0.79)
		Discharge.drive(tether.get_child(0), age, 0.64)
	return false
