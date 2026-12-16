extends RefCounted

# The visual segments run from local zero to -Z. Collision and timing are
# owned by the caller. Only the centreline is clipped by the renderer.
enum Shape { BEAM, GUIDE, TRAIL, TRACER, TETHER, GATE, PILOT }
enum Spectrum { HEAT, FROST, PRISM, ACID, ION, SOLAR }
enum Wave { EMP, MINERAL, REACTOR }

const BEAM := preload("res://shaders/energy_channel.gdshader")
const LIGHT := preload("res://shaders/emitter_glow.gdshader")
const SPECTRA := {
	"ignis": Spectrum.HEAT, "cryo": Spectrum.FROST, "vespera": Spectrum.PRISM,
	"xylo": Spectrum.ACID, "thalassa": Spectrum.ION, "kharon": Spectrum.SOLAR
}

static var segment_mesh: Mesh
static var gate_mesh: Mesh
static var source_mesh: QuadMesh
static var wave_mesh: SphereMesh
static var dust_mesh: MultiMesh
static var dust_material := ShaderMaterial.new()
static var materials := {}

# Use vec4 instead of Color for uniforms already in linear light. Godot
# otherwise applies another sRGB conversion to Color on the Mobile renderer.
static func linear(tint: Color) -> Vector4:
	var value := tint.srgb_to_linear()
	return Vector4(value.r, value.g, value.b, value.a)

static func _instance(mesh: Mesh, material: ShaderMaterial, margin: float) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.extra_cull_margin = margin
	return node

static func channel(tint: Color, radius: float, shape := Shape.BEAM, spectrum := Spectrum.HEAT) -> MeshInstance3D:
	if segment_mesh == null:
		var unit := VectorArt.lines(PackedVector3Array([Vector3.ZERO, Vector3.FORWARD]), Color.WHITE)
		segment_mesh = unit.mesh
		unit.free()
	# A single instance uniform reserves 16 slots in the GL global buffer.
	# Give moving lights their own small parameter block and share geometry.
	var material := ShaderMaterial.new()
	material.shader = BEAM
	material.set_shader_parameter(&"hue", linear(tint))
	material.set_shader_parameter(&"radius", radius)
	material.set_shader_parameter(&"shape", shape)
	material.set_shader_parameter(&"spectrum", spectrum)
	var result := _instance(segment_mesh, material, maxf(radius, 1.0))
	if shape == Shape.BEAM:
		# Looking along a column projects both ends to the same pixel. A
		# limited scatter lobe retains a cue without drawing a near-plane cap.
		var lobe := glow(tint, 1.7, 0.12, true)
		lobe.custom_aabb = AABB(Vector3(-1, -1, -1), Vector3(2, 2, 1))
		result.add_child(lobe)
	return result

# All eleven lanes share one transform and one draw per bank. The
# propagation shader reconstructs each emitter from its local Y offset.
static func gate_bank(tint: Color, radius: float, pilot: bool) -> MeshInstance3D:
	if gate_mesh == null:
		var points := PackedVector3Array()
		for i in 11:
			var start := Vector3.UP * (-8.0 + 2.0 * i)
			points.append(start)
			points.append(start + Vector3.FORWARD)
		var rows := VectorArt.lines(points, Color.WHITE)
		gate_mesh = rows.mesh
		rows.free()
	var bank := channel(tint, radius, Shape.PILOT if pilot else Shape.GATE)
	bank.mesh = gate_mesh
	return bank

static func glow(tint: Color, radius: float, flare := 0.0, axial := false, seated := false) -> MeshInstance3D:
	if source_mesh == null:
		source_mesh = QuadMesh.new()
	var material := ShaderMaterial.new()
	material.shader = LIGHT
	material.set_shader_parameter(&"hue", linear(tint))
	material.set_shader_parameter(&"radius", radius)
	material.set_shader_parameter(&"flare", flare)
	material.set_shader_parameter(&"axial", axial)
	material.set_shader_parameter(&"seated", seated)
	return _instance(source_mesh, material, radius)

static func shock(kind: Wave) -> MeshInstance3D:
	if wave_mesh == null:
		wave_mesh = SphereMesh.new()
		wave_mesh.radius = 1.0
		wave_mesh.height = 2.0
		wave_mesh.radial_segments = 56
		wave_mesh.rings = 29
	if not materials.has(kind):
		var material := ShaderMaterial.new()
		material.shader = preload("res://shaders/reactor_shock.gdshader")
		material.set_shader_parameter(&"kind", kind)
		materials[kind] = material
	var wave := _instance(wave_mesh, materials[kind], 0.1)
	if kind == Wave.EMP or PrimaryArt.reduced:
		return wave
	if dust_mesh == null:
		dust_material.shader = preload("res://shaders/pressure_dust.gdshader")
		dust_mesh = MultiMesh.new()
		dust_mesh.transform_format = MultiMesh.TRANSFORM_3D
		dust_mesh.use_custom_data = true
		dust_mesh.mesh = QuadMesh.new()
		dust_mesh.instance_count = 64
		dust_mesh.custom_aabb = AABB(-Vector3.ONE * 1.3, Vector3.ONE * 2.6)
		for i in dust_mesh.instance_count:
			var y := 1.0 - 2.0 * (i + 0.5) / dust_mesh.instance_count
			var r := sqrt(1.0 - y * y)
			var angle := i * 2.39996 + 0.23 * sin(i * 4.37)
			var direction := Color(cos(angle) * r, y, sin(angle) * r, fmod(i * 0.3472, 1.0))
			dust_mesh.set_instance_transform(i, Transform3D.IDENTITY)
			dust_mesh.set_instance_custom_data(i, direction)
	var cloud := MultiMeshInstance3D.new()
	cloud.multimesh = dust_mesh
	cloud.material_override = dust_material
	cloud.set_instance_shader_parameter(&"hot", kind == Wave.REACTOR)
	cloud.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	wave.add_child(cloud)
	return wave

static func shock_phase(wave: MeshInstance3D, elapsed: float) -> void:
	wave.set_instance_shader_parameter(&"elapsed", elapsed)
	if wave.get_child_count() > 0:
		var dust := wave.get_child(0) as MultiMeshInstance3D
		dust.visible = elapsed > 0.0 and elapsed < 0.98
		dust.set_instance_shader_parameter(&"elapsed", elapsed)

static func paired_ports(organic: bool) -> Node3D:
	var pair := Node3D.new()
	for side in [-1.0, 1.0]:
		var tint := Color("#bae755") if organic else Color("#ff9832")
		var lens := glow(tint, 1.25 if organic else 1.10, 0.04 if organic else 0.22, false, true)
		lens.position = Vector3(side * 0.95, 0.05 if organic else 0.0, -4.30)
		pair.add_child(lens)
	return pair

static func charge(pair: Node3D, fraction: float) -> void:
	var gain := 0.57 + 2.3 * fraction * fraction
	for port: MeshInstance3D in pair.get_children():
		drive(port, fraction, gain)

static func drive(surface: GeometryInstance3D, age: float, intensity: float) -> void:
	var material := surface.material_override as ShaderMaterial
	if material.shader == PrimaryArt.SHADER:
		PrimaryArt.fade(surface, material.get_shader_parameter(&"level"), intensity)
	else:
		material.set_shader_parameter(&"exposure", Vector2(age, intensity))

static func drive_beam(beam: GeometryInstance3D, age: float, intensity: float) -> void:
	drive(beam, age, intensity)
	drive(beam.get_child(0), age, intensity)

static func align(segment: MeshInstance3D, origin: Vector3, end: Vector3) -> void:
	var path := end - origin
	if path.length_squared() < 0.000001:
		segment.hide()
		return
	var axis := path.normalized()
	var up := Vector3.RIGHT if absf(axis.y) > 0.99 else Vector3.UP
	segment.transform = Transform3D(Basis.looking_at(axis, up).scaled_local(Vector3(1, 1, path.length())), origin)
	segment.show()
