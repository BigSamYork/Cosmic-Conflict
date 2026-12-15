extends RefCounted

# The split caps, ice plates and the liquid mouths are permanent features of
# the ground. The warning seam and the discharge have separate lifetimes.
const Art := preload("res://scripts/industrial_art.gd")
const Stone := preload("res://scripts/impact_stone.gd")
const Burst := preload("res://scripts/field_burst.gd")
const Deposit := preload("res://scripts/field_deposit.gd")

const TISSUE := preload("res://shaders/vent_tissue.gdshader")
static var gland_material: ShaderMaterial
static var husk_material: ShaderMaterial

static func formation(kind: int, radius: float, phase: float, floor_at: Callable) -> MeshInstance3D:
	var art := Art.new()
	var rng := RandomNumberGenerator.new()
	rng.seed = 371037 + roundi(phase * 3001)
	if kind == Deposit.Kind.FROST:
		_ice(art, radius, floor_at, rng)
	else:
		for i in Burst.PORES.size():
			var seat := Burst.PORES[i]
			seat.y = floor_at.call(seat)
			var scale := rng.randf_range(0.736, 1.238)
			if kind == Deposit.Kind.ACID:
				_funnel(art, seat, scale, rng)
			else:
				_capsule(art, seat, scale, rng)
	if kind == Deposit.Kind.FROST:
		for i in art.finishes.size():
			art.finishes[i].y = 0.21
		return art.instance()
	if gland_material == null:
		gland_material = ShaderMaterial.new()
		gland_material.shader = TISSUE
		gland_material.set_shader_parameter("corrosive", true)
		husk_material = ShaderMaterial.new()
		husk_material.shader = TISSUE
	return art.instance(gland_material if kind == Deposit.Kind.ACID else husk_material)

static func _ice(art: Art, radius: float, floor_at: Callable, rng: RandomNumberGenerator) -> void:
	for i in 17:
		var yaw := i * TAU / 17.0 + rng.randf_range(-0.12, 0.12)
		var inner := i % 4 == 2 or i % 5 == 0
		var length := rng.randf_range(0.56, 1.07) if inner else rng.randf_range(0.327, 0.93)
		var distance := rng.randf_range(0.7, 1.49) if inner else radius - rng.randf_range(0.37, 0.91)
		for j in (3 if inner else 2):
			var at := Vector3(distance - 0.29 * j, 0.0, rng.randf_range(-0.34, 0.34)).rotated(Vector3.UP, yaw)
			var size := length * (1.0 - j * 0.24)
			at.y = floor_at.call(at) + 0.09 * size
			var extent := Vector3(size * 0.49, size * (1.14 if inner else 0.57), size * 1.04)
			var tilt := Basis.from_euler(Vector3(0.23 * cos(i), yaw, rng.randf_range(-0.71, 0.47)))
			var hue := Color("#316785").lerp(Color("#89b9d1"), rng.randf())
			Stone.chip(art, at, extent, tilt, hue, i * 5.1 + j)

# Smooth normals across the rolled lips of the openings, including the inner
# return. Vertex colours follow those curves, without a solid band per row.
static func _surface(art: Art, rows: Array[PackedVector3Array], colors: Array[Color], closed: bool) -> void:
	var count := rows[0].size()
	var base := art.vertices.size()
	for k in rows.size():
		var tint := colors[k].srgb_to_linear()
		var above := rows[mini(k + 1, rows.size() - 1)]
		var below := rows[maxi(k - 1, 0)]
		for i in count:
			var next := (i + 1) % count if closed else mini(i + 1, count - 1)
			var prev := (count + i - 1) % count if closed else maxi(i - 1, 0)
			var across := rows[k][next] - rows[k][prev]
			var up := above[i] - below[i]
			art.vertices.append(rows[k][i])
			art.normals.append(up.cross(across).normalized())
			art.colors.append(tint)
			art.finishes.append(Vector2.ZERO)
			if k > 0 and i != next:
				var a := base + k * count + i
				var b := base + k * count + next
				art.indices.append_array([a - count, b - count, a, b - count, b, a])

static func _funnel(art: Art, center: Vector3, scale: float, rng: RandomNumberGenerator) -> void:
	var curve: Array[Vector2] = [
		Vector2(1.03, -0.114), Vector2(0.96, 0.072), Vector2(0.831, 0.249),
		Vector2(0.701, 0.312), Vector2(0.492, 0.477), Vector2(0.471, 0.662),
		Vector2(0.516, 0.809), Vector2(0.41, 0.938), Vector2(0.249, 0.868),
		Vector2(0.214, 0.71), Vector2(0.206, 0.27)
	]
	var rind: Array[Color] = [Color("#382f24"), Color("#4b4420"), Color("#635d29"),
		Color("#757734"), Color("#707a3b"), Color("#869749"), Color("#95a345"),
		Color("#cad374"), Color("#a0b14c"), Color("#5f742e"), Color("#425024")]
	var sides := 14 if VectorArt.graphics_quality == 0 else 21
	var surface: Array[PackedVector3Array] = []
	var phase := rng.randf() * TAU
	var height := rng.randf_range(0.64, 1.28)
	for k in curve.size():
		var row := PackedVector3Array()
		var r := curve[k].x
		var h := curve[k].y
		for i in sides:
			var a := i * TAU / sides
			var bulge := sin(a * 3.0 + phase + 0.237 * k) * 0.179 + cos(a * 5.0 - phase) * 0.129
			var point := Vector3(cos(a), 0.0, sin(a)) * r * (1.0 + bulge)
			point.y = h * height * (1.0 + 0.41 * bulge + 0.26 * point.z)
			row.append(center + point * scale)
		surface.append(row)
	_surface(art, surface, rind, true)
	for i in 10:
		var yaw := rng.randf() * TAU
		var point := Vector3(0.61 + 0.19 * cos(i), 0.129, 0.0).rotated(Vector3.UP, yaw)
		var extent := Vector3(0.49, 0.326, 0.26) * rng.randf_range(0.41, 1.24)
		var hue := Color("#737237").lerp(Color("#989844"), rng.randf())
		var side := Basis.from_euler(Vector3(0.17 * sin(i), yaw, -0.42 + cos(i) * 0.24))
		art.oval(center + point * scale, extent * scale, hue, Art.PAINT, side, 8, 5)
	_roots(art, center, scale, rng, Color("#635d32"))

static func _capsule(art: Art, center: Vector3, scale: float, rng: RandomNumberGenerator) -> void:
	# The rind splits and curls away from the exposed, pollen-coated core.
	var heart := center + Vector3.UP * (0.304 * scale)
	art.oval(heart, Vector3(0.661, 0.512, 0.58) * scale, Color("#643823"))
	var lobes := rng.randi_range(4, 6)
	var offset := rng.randf() * TAU
	var rind: Array[Color] = [Color("#3a221f"), Color("#6a4134"), Color("#7f4537"),
		Color("#99503c"), Color("#8c4c3c"), Color("#aa6544"), Color("#ca895a"),
		Color("#ebbb74"), Color("#955936"), Color("#6d381f"), Color("#562917")]
	for i in lobes:
		var height := rng.randf_range(0.873, 1.51)
		var yaw := offset + i * TAU / lobes
		var bend := rng.randf_range(0.138, 0.32)
		var surface: Array[PackedVector3Array] = []
		var width := 4 if VectorArt.graphics_quality == 0 else 7
		for k in rind.size():
			var row := PackedVector3Array()
			var t := float(k) / 7.0 if k <= 7 else 1.0 - (k - 7) * 0.197
			var inset := 0.13 if k >= 8 else 0.0
			for j in width + 1:
				var x := 2.0 * j / width - 1.0
				var a := yaw + x * PI / lobes * (1.118 - t * t * 0.497)
				var thickness := 0.418 + 0.311 * sin(t * PI) + t * t * bend
				var width_scale := 1.0 + 0.091 * cos(x * 4.6 + t * 0.83)
				var p := Vector3(cos(a), 0, sin(a)) * (thickness * width_scale - inset)
				p.y = -0.151 + height * t * (1.0 - x * x * 0.154 + 0.047 * sin(13.1 * x + yaw))
				row.append(center + scale * p)
			surface.append(row)
		_surface(art, surface, rind, false)
	for j in 12:
		var a := offset + j * 2.399
		var width := sqrt(j / 12.0)
		var anchor := Vector3(cos(a) * width * 0.367, 0.87 - 0.19 * width, sin(a) * width * 0.367)
		var size := rng.randf_range(0.69, 1.28) * scale
		var hue := Color("#bc7334").lerp(Color("#edbb67"), rng.randf())
		var attitude := Basis.from_euler(Vector3(0.3 * sin(a), -a, -0.46 * width))
		art.oval(center + anchor * scale, Vector3(0.116, 0.218, 0.093) * size, hue, Art.PAINT, attitude, 7, 4)
	_roots(art, center, scale, rng, Color("#72472f"))

static func _roots(art: Art, center: Vector3, scale: float, rng: RandomNumberGenerator, tint: Color) -> void:
	for i in 7:
		var a := rng.randf() * TAU
		var length := rng.randf_range(0.792, 1.579)
		var p := Vector3(0.29, 0.16, 0.0)
		var q := Vector3(0.75, 0.043, 0.12 * cos(i))
		var r := Vector3(length, -0.03, 0.34 * sin(i))
		var axis := Basis(Vector3.UP, a).scaled(Vector3.ONE * scale)
		var joint := center + axis * q
		art.rod(center + axis * p, joint, 0.15 * scale, tint, Art.PAINT, 7, 0.093 * scale)
		art.rod(joint, center + axis * r, 0.093 * scale, tint, Art.PAINT, 7, 0.017 * scale)
