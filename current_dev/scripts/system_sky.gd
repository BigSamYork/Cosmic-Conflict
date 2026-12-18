extends RefCounted
## A flight lane has its own orientation in the chart. Distant stars stay
## fixed in chart space while nearby systems shift with the observer.

const Atlas := preload("res://scripts/star_atlas.gd")
const NEIGHBORS := 12
const FIELD := preload("res://shaders/sky.gdshader")

static func profile(id: int) -> Dictionary:
	var center := Atlas.position_of(id)
	# The plane is tied to chart Y. A local approach can cut that plane
	# at any bearing, with the dust lane visible across the forward glass.
	var bearing := TAU * Atlas.roll(id, 910, 4096) / 4096.0
	var slope := (Atlas.roll(id, 911, 2001) - 1000) * 0.00096
	var pitch := (Atlas.roll(id, 912, 2001) - 1000) * 0.00022
	var frame := Basis.from_euler(Vector3(pitch, bearing, slope))
	var dust := Vector2(center.x + center.y * 0.71, center.z - center.y * 0.37) * 0.018
	var gas := 0.5 + 0.5 * sin(center.dot(Vector3(0.21, -0.38, 0.14)) + slope)
	var emission := 0.5 + 0.5 * sin(center.dot(Vector3(0.16, 0.28, -0.24)) + bearing * 0.58)
	var veil := Vector3(0.007, 0.006, 0.019).lerp(Vector3(0.002, 0.016, 0.022), gas)
	var core := Vector3(0.039, 0.014, 0.006).lerp(Vector3(0.012, 0.010, 0.034), emission)
	var primary: Color = Atlas.SPECTRUM[Atlas.star_type(id)]
	var tint := Vector3(primary.r, primary.g, primary.b) / Vector3(1.0, 0.86, 0.60)
	var companion := 0.095 + Atlas.roll(id, 913, 70) * 0.001 if Atlas.binary(id) else 0.0
	var points := PackedVector4Array()
	var colors := PackedVector3Array()
	var neighbors := Atlas.nearby(id, 10.0)
	var offsets := {}
	for star: int in neighbors:
		offsets[star] = Atlas.position_of(star) - center
	neighbors.sort_custom(func(a: int, b: int) -> bool:
		return offsets[a].length_squared() < offsets[b].length_squared())
	for i in mini(NEIGHBORS, neighbors.size()):
		var star: int = neighbors[i]
		var delta: Vector3 = offsets[star]
		var axis := delta.normalized()
		var spectral := Atlas.star_type(star)
		var rgb: Color = Atlas.SPECTRUM[spectral]
		var radius := clampf((0.0063 + 0.00068 * spectral) / delta.length(), 0.0011, 0.0036)
		points.append(Vector4(axis.x, axis.y, axis.z, radius))
		colors.append(Vector3(rgb.r, rgb.g, rgb.b))
	points.resize(NEIGHBORS)
	colors.resize(NEIGHBORS)
	return {"chart_frame": frame, "chart_offset": dust, "chart_veil": veil, "chart_core": core,
		"chart_sun": Vector4(tint.x, tint.y, tint.z, companion),
		"chart_points": points, "chart_colors": colors}

static func apply(material: ShaderMaterial, id: int) -> void:
	if material.shader != FIELD or material.get_meta(&"chart_source", -2) == id:
		return
	material.set_meta(&"chart_source", id)
	material.set_shader_parameter(&"charted", id >= 0)
	if id >= 0:
		var sky := profile(id)
		for key: String in sky:
			material.set_shader_parameter(key, sky[key])
