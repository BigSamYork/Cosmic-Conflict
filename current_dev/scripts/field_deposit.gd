extends RefCounted

# Projected warning footprints. All elevations are sampled in the field's
# own coordinates. Brightness can pulse without changing the physical radius.
enum Kind { HEAT, FROST, ACID, SPORES, CALVING, KEYSTONE }
const Burst := preload("res://scripts/field_burst.gd")
const SURFACE := preload("res://shaders/field_deposit.gdshader")

static func _seat(at: Vector3, floor_at: Callable, lift: float) -> Vector3:
	at.y = floor_at.call(at) + lift
	return at

static func _row(surface: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3,
		v0: float, v1: float) -> void:
	for item: Vector3 in [a, c, b, b, c, d]:
		surface.set_uv(Vector2(-1 if item == a or item == c else 1, v0 if item == a or item == b else v1))
		surface.add_vertex(item)

# Distance to each projected silhouette edge, sampled in the same plane as
# the ground fan. Store its ratio in UV.y for a moving penumbra on slopes.
static func _shadow_span(radial: Vector3, silhouette: PackedVector2Array) -> float:
	var axis := Vector2(radial.x, radial.z)
	for i in range(1, silhouette.size()):
		var hit = Geometry2D.segment_intersects_segment(Vector2.ZERO, axis * 2.0,
			silhouette[i - 1], silhouette[i])
		if hit != null:
			return minf(3.0, axis.length() / maxf(0.01, hit.length()))
	return 1.0

static func footprint(radius: float, floor_at: Callable, kind: int, phase: float,
		silhouette := PackedVector2Array()) -> MeshInstance3D:
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var impact := kind == Kind.CALVING or kind == Kind.KEYSTONE
	var sectors := 24 if impact else 17
	var segments := 3 if VectorArt.graphics_quality == 0 else 5
	var two_pi := TAU / sectors
	# Broken lobes follow the footprint. Only a falling object gets a
	# deliberately dashed boundary. Other events open short fault branches.
	for i in sectors:
		var start := (i + 0.073) * two_pi + phase
		var length := 0.64 if impact else 0.86 + 0.091 * sin(i * 5.37 + phase)
		var a: Vector3
		var b: Vector3
		for j in segments + 1:
			var angle := start + two_pi * length * j / segments
			var normal := Vector3(cos(angle), 0, sin(angle))
			var extent := 0.341 if impact else 0.389 + 0.096 * sin(angle * 9.7)
			var inner := _seat(normal * (radius - extent), floor_at, 0.047)
			var outer := _seat(normal * (radius + extent), floor_at, 0.047)
			if j > 0:
				_row(surface, a, b, inner, outer, (j - 1.0) / segments, float(j) / segments)
			a = inner
			b = outer
		if not impact:
			var angle := start + two_pi * 0.35
			var radial := Vector3(cos(angle), 0, sin(angle))
			var tangent := radial.cross(Vector3.UP)
			var end := radial * radius
			var sign_x := 1.0 if i % 3 == 1 else -1.0
			for j in 4:
				var bend := sin((i + 0.8) * (j + 0.6) * 3.8)
				var across := tangent * (0.16 - j * 0.042)
				var inner := _seat(end - across, floor_at, 0.042)
				var outer := _seat(end + across, floor_at, 0.042)
				if j > 0:
					_row(surface, a, b, inner, outer, j * 0.22, (j + 1.0) * 0.22)
				end += radial * sign_x * (0.22 + 0.12 * bend) + tangent * (0.25 * bend + 0.084)
				a = inner
				b = outer
	if kind != Kind.HEAT:
		# Soil discolouration or the shadow of the descending slab. A
		# fan of short radial spans conforms to sloping banks.
		var center := _seat(Vector3.ZERO, floor_at, 0.025)
		var slices := 36 if VectorArt.graphics_quality == 0 else 54
		for i in slices:
			var v0 := Vector3.RIGHT.rotated(Vector3.UP, TAU * i / slices) * radius
			var v1 := Vector3.RIGHT.rotated(Vector3.UP, TAU * (i + 1) / slices) * radius
			var a := center
			var b := center
			var shadow0 := _shadow_span(v0, silhouette) if impact else 0.0
			var shadow1 := _shadow_span(v1, silhouette) if impact else 0.0
			for fraction: float in [0.34, 0.69, 1.04]:
				var c := _seat(v0 * fraction, floor_at, 0.025)
				var d := _seat(v1 * fraction, floor_at, 0.025)
				for p: Vector3 in ([a, c, d] if a == center else [a, c, b, b, c, d]):
					var r := Vector2(p.x, p.z).length() / radius
					surface.set_uv(Vector2(r, 2.0 + r * (shadow0 if p == a or p == c else shadow1)))
					surface.add_vertex(p)
				a = c
				b = d
	var ink := ShaderMaterial.new()
	ink.shader = SURFACE
	ink.set_shader_parameter(&"kind", kind)
	if kind == Kind.ACID or kind == Kind.SPORES:
		ink.set_shader_parameter(&"pores", PackedVector3Array(Burst.PORES))
	ink.render_priority = 2
	var result := MeshInstance3D.new()
	result.mesh = surface.commit()
	result.material_override = ink
	result.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return result

static func illuminate(surface: MeshInstance3D, strength: float) -> void:
	surface.material_override.set_shader_parameter(&"strength", strength)
