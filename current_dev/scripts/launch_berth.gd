extends RefCounted
## Dimensions are in the coordinate frame of Astra's launch apron.

const Cine := preload("res://scripts/cinema_rig.gd")
const APRON := preload("res://assets/textures/intro_apron_pbr.png")
const VAPOR := preload("res://shaders/service_vapor.gdshader")
const RAIL_TOP := -2.795
const FLOOR_Y := -4.05
const AISLE := Vector3(12.2, FLOOR_Y, 16.9)
const CENTER := Vector3(0, 1.8, 0)
const IRON := IndustrialArt.IRON
const SEAL := IndustrialArt.SEAL
const ALLOY := IndustrialArt.ALLOY
const BRASS := Color("#a67134")
const ENAMEL := Color("#596669")
const STEEL := IndustrialArt.STEEL

static func install(parent: Node3D, ship: Node3D, reduced: bool) -> Array[MultiMeshInstance3D]:
	var mesh: Mesh = ship.get_child(0).mesh
	var shell := mesh.generate_triangle_mesh()
	var vents: Array[MultiMeshInstance3D] = []
	var frame := IndustrialArt.new()
	for z: float in [-10.65, -0.55, 5.85]:
		var beam := Vector3(0, RAIL_TOP + 0.075, z)
		frame.box(beam, Vector3(12.75, 0.17, 0.77), IRON, 0.043)
		frame.box(beam - Vector3.UP * 0.26, Vector3(12.16, 0.44, 0.41), ENAMEL, 0.04)
		frame.box(beam - Vector3.UP * 0.519, Vector3(11.94, 0.11, 0.75), IRON, 0.026)
		for side: float in [-1, 1]:
			var bogie := Vector3(6.4 * side, RAIL_TOP, z)
			frame.box(bogie + Vector3.UP * 0.12, Vector3(0.89, 0.24, 2.4), SEAL, 0.048)
			frame.box(bogie + Vector3.UP * 0.30, Vector3(0.79, 0.21, 2.35), BRASS, 0.052)
			frame.box(bogie + Vector3.UP * 0.453, Vector3(0.58, 0.13, 1.72), IRON, 0.035)
			for bolt in [-0.78, 0.0, 0.78]:
				var pin := bogie + Vector3(0, 0.297, bolt)
				frame.rod(pin - Vector3.RIGHT * 0.43, pin + Vector3.RIGHT * 0.43, 0.099, ALLOY, STEEL, 8)
			var x := (3.56 if z > -2.0 and z < 0 else 1.19) * side
			var foot := Vector3(x, RAIL_TOP + 0.15, z)
			var pad := contact(shell, ship, foot, Vector3.UP)
			var height := pad.y - foot.y
			assert(height > 0.14, "Launch rail must clear the underside")
			frame.rod(foot, foot + Vector3.UP * height * 0.72, 0.31, BRASS)
			frame.rod(foot, pad, 0.22, ALLOY, STEEL, 14)
			frame.box(pad - Vector3.UP * 0.067, Vector3(0.87, 0.17, 0.78), SEAL, 0.042)
			for stride in [-1, 1]:
				frame.rail(foot + Vector3(side * 1.53, -0.065, 0.21 * stride),
						pad + Vector3(0, -0.117, 0.21 * stride), Vector2(0.16, 0.21), ENAMEL, STEEL, 0.026)
	for side: float in [-1, 1]:
		# Supply and return hoses run in from the rail bogie. The short purge
		# branch starts on the exposed face of the coupling, clear of the hull.
		var port := contact(shell, ship, Vector3(side * 9, 0.06, 5.85), Vector3.LEFT * side)
		var outward := Vector3.RIGHT * side
		var coupler := port + outward * 0.61
		frame.rod(port - outward * 0.089, coupler, 0.24, IRON, STEEL, 16)
		for distance: float in [0.04, 0.18, 0.54]:
			frame.rod(port + outward * distance, port + outward * (distance + 0.075), 0.286, ALLOY, STEEL, 16)
		for dz: float in [-0.13, 0.13]:
			var connection := coupler + Vector3.BACK * dz
			var root := Vector3(side * 6.4, RAIL_TOP + 0.38, 5.85 + dz)
			frame.cable(PackedVector3Array([connection, connection + outward * 0.36,
				connection + outward * 0.67 + Vector3.DOWN * 0.17,
				connection + outward * 0.79 + Vector3.DOWN * 0.55,
				root - outward * 0.26 + Vector3.UP * 1.1, root + Vector3.UP * 0.7, root]), 0.103, SEAL, IndustrialArt.FRAME, 10)
			frame.rod(root, root + Vector3.UP * 0.39, 0.136, BRASS)
		var branch := coupler + Vector3(0, -0.185, 0.113)
		var tip := branch + Vector3(0.243 * side, -0.101, 0.048)
		frame.rod(branch, tip, 0.093, ALLOY, STEEL, 12, 0.065)
		frame.hoop(tip, (tip - branch).normalized(), 0.068, 0.014, SEAL)
		vents.append(_vent(parent, tip, side, reduced))
	var cradle := frame.instance(Cine.finish(APRON))
	cradle.name = "RailCradle"
	cradle.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	parent.add_child(cradle)
	StageArt.shadow(parent, Vector3(0, -3.665, ship.position.z), Vector2(7.89, 19.2), 0.73)
	return vents

static func contact(shell: TriangleMesh, model: Node3D, at: Vector3, direction: Vector3) -> Vector3:
	var inverse := model.transform.affine_inverse()
	var hit := shell.intersect_ray(inverse * at, (inverse.basis * direction).normalized())
	assert(not hit.is_empty(), "Missing support contact on " + str(model.get_child(0).name))
	return model.transform * hit.get("position", Vector3.ZERO)

static func _vent(parent: Node3D, at: Vector3, side: float, reduced: bool) -> MultiMeshInstance3D:
	var mist := ShaderMaterial.new()
	mist.shader = VAPOR
	mist.set_shader_parameter("side", side)
	mist.set_shader_parameter("weather_map", Cine.ATLAS)
	var puffs := MultiMesh.new()
	puffs.transform_format = MultiMesh.TRANSFORM_3D
	puffs.mesh = QuadMesh.new()
	puffs.instance_count = 14 if reduced else 34
	for i in puffs.instance_count:
		puffs.set_instance_transform(i, Transform3D.IDENTITY)
	mist.set_shader_parameter("amount", float(puffs.instance_count))
	puffs.custom_aabb = AABB(Vector3(-6, -2, -5), Vector3(12, 10, 9))
	var stream := MultiMeshInstance3D.new()
	stream.position = at
	stream.multimesh = puffs
	stream.material_override = mist
	stream.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(stream)
	return stream
static func console(parent: Node3D, feeds: Array[SubViewport]) -> Node3D:
	if feeds.is_empty():
		return null
	var station := Node3D.new()
	station.name = "BerthConsole"
	station.position = AISLE
	station.rotation.y = 0.29
	parent.add_child(station)
	var stand := IndustrialArt.new()
	for side: float in [-1, 1]:
		var foot := Vector3(0.993 * side, 0, -0.16)
		stand.box(foot + Vector3.UP * 0.057, Vector3(0.52, 0.114, 0.88), SEAL, 0.039)
		stand.box(foot + Vector3.UP * 0.49, Vector3(0.232, 0.84, 0.284), IRON, 0.031)
		stand.box(foot + Vector3.UP * 0.19, Vector3(0.258, 0.07, 0.29), BRASS, 0.008)
		stand.rail(foot + Vector3(0, 0.38, 0.064), foot + Vector3(0, 0.844, 0.47), Vector2(0.114, 0.088), ENAMEL)
		stand.rail(foot + Vector3(0, 0.70, -0.08), foot + Vector3(0, 1.99, -0.32), Vector2(0.114, 0.14), ENAMEL)
		StageArt.shadow(station, foot, Vector2(0.62, 0.793))
	stand.box(Vector3(0, 0.856, 0.095), Vector3(3.69, 0.157, 0.815), IRON, 0.039)
	stand.box(Vector3(0, 0.935, 0.31), Vector3(3.57, 0.045, 0.321), SEAL, 0.014)
	for i in 13:
		stand.box(Vector3(1.15 + (i % 7) * 0.075, 0.969, 0.398 - floorf(i / 7.0) * 0.091),
				Vector3(0.053, 0.026, 0.059), ALLOY if i != 6 else BRASS, 0.006)
	stand.box(Vector3(-0.04, 0.97, 0.341), Vector3(0.689, 0.032, 0.219), ENAMEL, 0.008)
	var fixture := stand.instance(Cine.finish(APRON))
	fixture.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	station.add_child(fixture)
	var display := Node3D.new()
	display.position = CENTER
	display.rotation.x = -0.147
	station.add_child(display)
	var enclosure := IndustrialArt.new()
	enclosure.box(Vector3(0, 0, -0.164), Vector3(3.24, 1.537, 0.337), IRON, 0.064)
	enclosure.box(Vector3(0, 0, -0.051), Vector3(3.617, 1.804, 0.237), SEAL, 0.047)
	for i in feeds.size():
		var seat := Vector3((i % 2 - 0.5) * 1.738, (0.5 - floorf(i / 2.0)) * 0.858, 0.079)
		enclosure.box(seat, Vector3(1.723, 0.85, 0.072), IRON, 0.017)
		enclosure.box(seat + Vector3.BACK * 0.026, Vector3(1.69, 0.826, 0.033), SEAL, 0.009)
		enclosure.box(seat + Vector3(0.83, -0.352, 0.043), Vector3(0.013, 0.042, 0.008),
				Color("#83bb9a"), 0.002, Basis.IDENTITY, IndustrialArt.LIGHT)
		var panel := MeshInstance3D.new()
		panel.name = "ColonyFeed%d" % i
		var screen := QuadMesh.new()
		screen.size = Vector2(1.613, 0.803)
		var image := StandardMaterial3D.new()
		image.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		image.albedo_texture = feeds[i].get_texture()
		image.albedo_color = Color("#f2f6fb")
		screen.material = image
		panel.mesh = screen
		panel.position = seat + Vector3.BACK * 0.048
		panel.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		display.add_child(panel)
	var frame := enclosure.instance(Cine.finish(APRON))
	frame.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	display.add_child(frame)
	var spill := OmniLight3D.new()
	spill.position = Vector3(0, -0.19, 0.72)
	spill.light_color = Color("#8ab4d5")
	spill.light_energy = 0.48
	spill.omni_range = 2.4
	display.add_child(spill)
	return station
