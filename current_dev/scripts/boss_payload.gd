extends Node3D

# Shared geometry, separate material responses. Section coordinates are
# longitudinal station (-Z first) and radius, measured in local metres.
const Discharge := preload("res://scripts/discharge_art.gd")
const Surface := Discharge.Spectrum
const SKIN := preload("res://shaders/boss_payload.gdshader")
const SECTIONS := [
	[Vector2(-1, 0), Vector2(-0.89, 0.46), Vector2(-0.51, 0.91), Vector2(-0.1, 1.0),
		Vector2(0.32, 0.90), Vector2(0.74, 0.63), Vector2(1.0, 0)],
	[Vector2(-1, 0), Vector2(-0.52, 0.64), Vector2(-0.36, 0.89), Vector2(0.34, 1.0),
		Vector2(0.77, 0.66), Vector2(1.0, 0)],
	[Vector2(-1, 0), Vector2(-0.94, 0.29), Vector2(-0.51, 0.89), Vector2(-0.43, 0.98),
		Vector2(0.45, 0.93), Vector2(0.53, 0.86), Vector2(0.96, 0.36), Vector2(1.0, 0)],
	[Vector2(-1, 0), Vector2(-0.96, 0.3), Vector2(-0.79, 0.72), Vector2(-0.56, 0.94),
		Vector2(-0.27, 1.0), Vector2(0.06, 0.9), Vector2(0.35, 0.63),
		Vector2(0.64, 0.31), Vector2(0.88, 0.14), Vector2(1.0, 0)],
	[Vector2(-1, 0), Vector2(-0.95, 0.45), Vector2(-0.82, 0.78), Vector2(-0.64, 0.96),
		Vector2(-0.39, 1.0), Vector2(-0.1, 0.96), Vector2(0.16, 0.81),
		Vector2(0.32, 0.75), Vector2(0.56, 0.66), Vector2(0.92, 0.34), Vector2(1.0, 0)],
	[Vector2(-1, 0), Vector2(-0.71, 0.42), Vector2(-0.42, 0.72), Vector2(-0.4, 0.85),
		Vector2(-0.31, 0.97), Vector2(-0.24, 0.97), Vector2(-0.22, 0.78), Vector2(0.49, 0.76),
		Vector2(0.51, 0.91), Vector2(0.59, 0.95), Vector2(0.74, 0.95),
		Vector2(0.84, 0.68), Vector2(0.93, 0.53), Vector2(0.93, 0)]
]
# Radius, half-length and wake length. The flight and damage envelopes
# stay in boss_attack.gd. Thin shapes retain a wider translucent wake.
const DIMENSIONS := {
	"SIEGE SHELLS": Vector3(0.92, 1.22, 3.6),
	"INCENDIARY CLUSTER": Vector3(0.73, 0.95, 2.5),
	"PLASMA BROADSIDE": Vector3(0.80, 1.34, 5.1),
	"ICE SHARDS": Vector3(0.78, 1.38, 2.0),
	"BORE SPIRAL": Vector3(0.68, 1.46, 3.0),
	"FROST TORPEDOES": Vector3(0.74, 1.68, 4.4),
	"SHARD BLOOM": Vector3(0.74, 0.96, 2.1),
	"AMBUSH FAN": Vector3(0.78, 1.24, 2.6),
	"PHANTOM SPIRAL": Vector3(0.66, 1.37, 3.4),
	"ACID SPIT": Vector3(0.78, 1.42, 4.1),
	"SPORE BLOOM": Vector3(0.86, 1.0, 2.1),
	"VENOM SPRAY": Vector3(0.72, 1.15, 3.4),
	"BROOD SPIRAL": Vector3(0.69, 1.26, 3.8),
	"SPINE VOLLEY": Vector3(0.48, 1.65, 3.1),
	"BROOD ERUPTION": Vector3(0.83, 1.19, 3.0),
	"PRESSURE FAN": Vector3(0.94, 1.2, 3.5),
	"DEPTH CHARGES": Vector3(0.84, 1.55, 2.9),
	"ION CYCLONE": Vector3(0.72, 1.38, 4.5),
	"SUNBURST": Vector3(0.69, 1.02, 2.6),
	"MASS DRIVER": Vector3(0.62, 1.72, 3.8),
	"MAGAZINE BROADSIDE": Vector3(0.75, 1.45, 3.2)
}

static var shapes := {}
static var coatings := {}
var body := MeshInstance3D.new()
var tail: MeshInstance3D
var radiance: MeshInstance3D
var seed_offset := 0.0
var emission := 1.0

func build(move: String, hue: Color, style: int, index: int) -> void:
	var size: Vector3 = DIMENSIONS.get(move, Vector3(0.8, 1.18, 3.1))
	seed_offset = index * 1.81 + style * 0.72
	var variant := index % 3 if style in [Surface.HEAT, Surface.FROST, Surface.ACID] else 0
	var key := Vector2i(style, variant)
	if not shapes.has(key):
		shapes[key] = _profile_mesh(style, variant)
	if not coatings.has(style):
		var coating := ShaderMaterial.new()
		coating.shader = SKIN
		coating.set_shader_parameter(&"spectrum", style)
		coating.set_shader_parameter(&"hue", Discharge.linear(hue))
		coatings[style] = coating
	body.mesh = shapes[key]
	body.material_override = coatings[style]
	body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	body.scale = Vector3(size.x, size.x, size.y)
	add_child(body)
	emission = [1.0, 0.52, 0.42, 0.30, 0.83, 0.62][style]
	radiance = Discharge.glow(hue, size.x * 2.4, 0.0)
	radiance.position.z = -size.y * 0.56
	add_child(radiance)
	tail = Discharge.channel(hue, size.x * 1.25, Discharge.Shape.TRAIL, style)
	tail.position.z = size.y * 0.48
	tail.rotation.y = PI
	tail.scale.z = size.z
	add_child(tail)

func animate(seconds: float) -> void:
	var phase := seconds + seed_offset
	var power := emission * (0.86 + 0.14 * cos(phase * 8.31))
	body.set_instance_shader_parameter(&"phase", phase)
	Discharge.drive(radiance, phase, power)
	Discharge.drive(tail, phase, power * smoothstep(0.0, 0.048, seconds))

static func _profile_mesh(style: int, variation: int) -> ArrayMesh:
	var profile: Array = SECTIONS[style]
	var sides: int = [16, 7, 6, 20, 24, 20][style]
	var points := PackedVector3Array()
	var triangles := PackedInt32Array()
	var normals := PackedVector3Array()
	for row in profile.size():
		var section: Vector2 = profile[row]
		var tangent: Vector2 = profile[mini(profile.size() - 1, row + 1)] - profile[maxi(0, row - 1)]
		for k in sides:
			var theta := k * TAU / sides
			var z := section.x
			var r := section.y
			var irregular := sin(theta * 3.0 + variation * 2.17 + z) * 0.7 + cos(theta * 2.0 - z * 1.6) * 0.3
			match style:
				Surface.HEAT:
					r *= 1.0 + 0.15 * irregular + 0.048 * sin(k * 31.7 + row * 13.2)
				Surface.FROST:
					z += r * irregular * 0.21
					r *= 1.0 + 0.27 * irregular
					theta += 0.17 * z
				Surface.ACID:
					r *= 1.0 + 0.072 * irregular + 0.04 * sin(5.0 * theta + z)
				Surface.ION:
					r *= 1.0 + 0.032 * sin(theta * 5.0 - z * 2.3)
			var axis := Vector2(cos(theta), sin(theta))
			var point := Vector3(axis.x * r, axis.y * r, z)
			if style == Surface.FROST:
				point.x += z * 0.21
				point.y *= 0.78
			points.append(point)
			var normal := Vector3(axis.x * tangent.x, axis.y * tangent.x, -tangent.y).normalized()
			if is_zero_approx(r):
				normal = Vector3.BACK * signf(z)
			normals.append(normal)
			if row > 0:
				var a: int = (row - 1) * sides + k
				var b: int = (row - 1) * sides + (k + 1) % sides
				if row > 1:
					triangles.append_array(PackedInt32Array([a, a + sides, b]))
				if row < profile.size() - 1:
					triangles.append_array(PackedInt32Array([b, a + sides, b + sides]))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = triangles
	var result := ArrayMesh.new()
	result.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return result
