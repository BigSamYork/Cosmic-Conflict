extends Node3D

# Only the gate changes direction. Pod and ship fittings ride their host,
# so contracted cargo and every attached light leave the moment it does.
const Job := SurfacePatrol.Job
const Art := preload("res://scripts/industrial_art.gd")
const Service := preload("res://scripts/service_art.gd")
const MINT := Color("#a4ebc6")
const FROST := Color("#9dd9f2")
const VALVE := Vector3(3.621, 0.255, 0.511)
var lamps: Array[Node3D] = []
var vapour: MultiMeshInstance3D
var job := -1

func configure(role: int, lane: float) -> void:
	job = role
	var art := Art.new()
	match job:
		Job.SLALOM:
			for i in [-1, 0, 1]:
				_rim(art, i * 0.237, Service.GREEN)
		Job.CEASEFIRE, Job.INTERCEPT:
			# Twin clearances are pale green. The bounty entrance has a
			# separate amber glass lens that goes dark at the exit.
			for a: float in [0.0, PI]:
				_rim(art, a - 0.092, MINT if job == Job.CEASEFIRE else Service.AMBER)
				_rim(art, a + 0.092, Service.GREEN)
		Job.RESCUE: _distress(art)
		Job.SURVEY: _sensor(art)
		Job.COURIER: _freight(art)
		Job.ESCORT, Job.REPAIR, Job.RESTART: _ship(art, -lane)
		Job.COOLANT:
			for side: float in [-1.0, 1.0]:
				_valve(art, side)
			_condensation()
	add_child(art.instance())
	advance(0, lane, 0, 0.0, 0.0)

func advance(stage: int, side: float, age: float, progress: float, ahead: float) -> void:
	if job == Job.SLALOM:
		rotation.z = PI if side < 0.0 else 0.0
	if vapour != null:
		vapour.visible = ahead > -4.0 and ahead < 105.0
		vapour.multimesh.visible_instance_count = 8 if PrimaryArt.reduced else 22
		vapour.material_override.set_shader_parameter(&"elapsed", age)
	for i in lamps.size():
		var phase := age * 4.84
		var gain := 0.84
		match job:
			Job.SLALOM:
				gain = 0.42 + 1.24 * pow(0.5 + 0.5 * cos(age * 6.4 - i * 1.38), 3.0)
			Job.RESCUE:
				var t := fmod(age, 2.7)
				var first := exp(-47.0 * (t - 0.45) * (t - 0.45))
				var second := exp(-56.0 * (t - 0.99) * (t - 0.99))
				gain = 0.32 + first * 1.73 + second * 1.48
			Job.SURVEY:
				gain = 0.54 + progress * 0.61 + 0.18 * sin(phase)
			Job.ESCORT, Job.REPAIR:
				gain = 0.89 + minf(0.52, progress) + 0.16 * cos(phase)
			Job.RESTART:
				gain = 0.34 + 0.23 * cos(age * 3.08)
			Job.CEASEFIRE:
				gain = 0.89 + 0.46 * cos(phase + (i % 2) * PI) if stage == 0 else 1.27
			Job.INTERCEPT:
				lamps[i].visible = (i % 2 == stage)
				gain = 1.25 + 0.24 * cos(phase)
		Service.pulse(lamps[i], age, gain)

func _light(art: Art, at: Vector3, axis: Vector3, radius: float, tint: Color) -> void:
	var backing := Color("#693514") if tint == Service.AMBER else Color("#17504b")
	Service.socket(art, at, axis, radius, backing)
	var lens := Service.beacon(at, axis, radius, tint)
	lamps.append(lens)
	add_child(lens)

func _rim(art: Art, angle: float, color: Color) -> void:
	var orientation := Basis(Vector3.BACK, angle)
	var at := orientation.x * 3.565
	art.box(at + Vector3.BACK * 0.223, Vector3(0.331, 0.381, 0.197),
		Service.GRAPHITE, 0.053, orientation, Art.FRAME)
	art.box(at + orientation.x * 0.164 + Vector3.BACK * 0.283,
		Vector3(0.073, 0.437, 0.348), Service.STEEL, 0.032, orientation, Art.STEEL)
	_light(art, at + Vector3.BACK * 0.406, Vector3.BACK, 0.126, color)

func _distress(art: Art) -> void:
	# A guard bows out over the amber pressure dome. The bolts sit on the
	# rear service flange, leaving the radial hatch and grab rails clear.
	var at := Vector3.BACK * 1.547
	art.rod(Vector3.BACK * 1.303, at, 0.395, Service.OCHRE, Art.PAINT, 20, 0.296)
	art.hoop(Vector3.BACK * 1.452, Vector3.BACK, 0.359, 0.033, Art.SEAL, Art.FRAME, 20)
	_light(art, at, Vector3.BACK, 0.303, Service.AMBER)
	for i in 4:
		var normal := Vector3.RIGHT.rotated(Vector3.BACK, (i + 0.5) * PI * 0.5)
		art.rod(Vector3.BACK * 1.352 + normal * 0.383,
			Vector3.BACK * 1.654 + normal * 0.29, 0.033, Service.STEEL, Art.STEEL, 8)
	art.hoop(Vector3.BACK * 1.655, Vector3.BACK, 0.291, 0.03, Art.IRON, Art.STEEL, 20, 5)

func _sensor(art: Art) -> void:
	art.rod(Vector3.BACK * 1.306, Vector3.BACK * 1.607, 0.341, Service.STEEL, Art.STEEL, 24, 0.406)
	for z: float in [1.409, 1.479, 1.607]:
		art.hoop(Vector3.BACK * z, Vector3.BACK, 0.383, 0.044, Art.SEAL, Art.FRAME, 24)
	# Recess the cyan return behind an opaque annular baffle and the
	# curved face of the objective. The black coating absorbs stray light.
	art.rod(Vector3.BACK * 1.593, Vector3.BACK * 1.641, 0.364, Art.SEAL, Art.FRAME, 24)
	art.oval(Vector3.BACK * 1.633, Vector3(0.315, 0.315, 0.091),
		Color("#153645"), Art.GLASS, Basis.IDENTITY, 24, 9)
	art.hoop(Vector3.BACK * 1.648, Vector3.BACK, 0.342, 0.015, Service.COOL, Art.LIGHT, 24)
	for i in 8:
		var direction := Vector3.RIGHT.rotated(Vector3.BACK, TAU * i / 8)
		var fastener := Vector3.BACK * 1.629 + direction * 0.389
		art.rod(fastener, fastener + Vector3.BACK * 0.032, 0.024, Service.STEEL, Art.STEEL, 6)
	_light(art, Vector3.BACK * 1.73, Vector3.BACK, 0.118, FROST)

func _freight(art: Art) -> void:
	# Isolate the payload with rubber shoes under two closed tension straps.
	for z: float in [-0.491, 0.528]:
		var center := Vector3.BACK * z
		art.hoop(center, Vector3.BACK, 0.789, 0.084, Art.SEAL, Art.FRAME, 24, 6)
		art.hoop(center, Vector3.BACK, 0.847, 0.063, Service.OCHRE, Art.PAINT, 24, 6)
	for i in 4:
		var basis := Basis(Vector3.BACK, (i + 0.5) * PI * 0.5)
		var p := basis.x * 0.854
		art.box(p, Vector3(0.222, 0.29, 2.27), Art.SEAL, 0.074, basis, Art.FRAME)
		art.box(p + basis.x * 0.094, Vector3(0.096, 0.156, 2.13), Art.IRON, 0.029, basis, Art.STEEL)
		for end: float in [-1.0, 1.0]:
			var at := p + Vector3.BACK * 1.038 * end
			art.box(at, Vector3(0.263, 0.312, 0.234), Art.IRON, 0.048, basis, Art.STEEL)
			art.box(at + basis.x * 0.127, Vector3(0.068, 0.232, 0.195), Service.OCHRE, 0.029, basis)
			art.rod(at, at - p * 0.51, 0.072, Service.STEEL, Art.STEEL, 8)
			art.box(at + Vector3.BACK * end * 0.112, Vector3(0.083, 0.114, 0.042),
				Service.AMBER, 0.015, basis, Art.LIGHT)
	_light(art, Vector3.BACK * 1.474, Vector3.BACK, 0.176, Service.AMBER)

func _ship(art: Art, side: float) -> void:
	var normal := Vector3(side * 0.743, 0.0, 0.67)
	var direction := Vector3.RIGHT * side
	for z: float in [-0.764, 0.776]:
		var lug := Vector3(side * 1.493, -0.169, z)
		art.box(lug, Vector3(0.548, 0.714, 0.264), Art.IRON, 0.068, Basis.IDENTITY, Art.STEEL)
		art.rod(lug + Vector3.UP * 0.348, lug + Vector3.DOWN * 0.364,
			0.074, Service.STEEL, Art.STEEL, 8)
	var root := Vector3(1.769 * side, -0.107, 0.011)
	if job == Job.ESCORT:
		# Span the two lugs with a tapered navigation fin. A short strut
		# under its outside end carries shear back into the lower sill.
		Service.fairing(art, root + direction * 0.227, Vector3(1.231, 0.404, 2.147), Service.STEEL)
		for z: float in [-0.611, 0.53]:
			art.rod(Vector3(side * 1.311, -0.482, z),
				Vector3(side * 2.458, -0.17, z), 0.084, Service.GRAPHITE, Art.FRAME, 8)
		Service.fairing(art, root + direction * 0.69, Vector3(0.59, 0.614, 1.639), Art.IRON)
		var wing := root + direction * 0.66 + Vector3.UP * 0.28
		art.box(wing, Vector3(0.423, 0.067, 1.148), Service.OCHRE, 0.029)
		for i in 5:
			var rib := wing + Vector3(0, 0.021, -0.36 + 0.108 * i)
			art.box(rib, Vector3(0.378, 0.043, 0.054), Art.SEAL, 0.014, Basis.IDENTITY, Art.FRAME)
		_light(art, root + direction * 0.958 + Vector3.BACK * 0.742, normal, 0.266, Service.GREEN)
	elif job == Job.REPAIR:
		# A recessed tool locker, two coiled hoses and a rimmed overhead
		# work lamp. None of the tooling reaches the formation corridor.
		Service.fairing(art, root, Vector3(0.826, 1.29, 2.254), Color("#976342"))
		var panel := root + direction * 0.418
		for z: float in [-0.41, 0.41]:
			var lid := root + Vector3(0, 0.643, z)
			art.box(lid, Vector3(0.485, 0.037, 0.712), Art.SEAL, 0.018, Basis.IDENTITY, Art.FRAME)
			art.box(lid + Vector3.UP * 0.022, Vector3(0.422, 0.045, 0.621), Service.OXIDE, 0.018)
			for x: float in [-0.155, 0.155]:
				var stud := lid + Vector3(x, 0.035, -0.231)
				art.rod(stud, stud + Vector3.UP * 0.023, 0.034, Service.STEEL, Art.STEEL, 6)
		art.box(panel, Vector3(0.114, 0.923, 1.621), Art.SEAL, 0.042, Basis.IDENTITY, Art.FRAME)
		for z: float in [-0.788, 0.788]:
			art.box(panel + Vector3.BACK * z, Vector3(0.465, 1.154, 0.187), Art.IRON, 0.034)
		for dy: float in [-0.497, 0.497]:
			var p := panel + Vector3.UP * dy
			art.box(p, Vector3(0.411, 0.19, 1.647), Service.OCHRE, 0.04)
			art.box(p + direction * 0.18, Vector3(0.077, 0.079, 1.09), FROST, 0.024, Basis.IDENTITY, Art.LIGHT)
		for z: float in [-0.36, 0.36]:
			var reel := panel + Vector3.BACK * z
			art.rod(reel, reel + direction * 0.219, 0.105, Art.ALLOY, Art.STEEL, 10)
			for r: float in [0.145, 0.229, 0.283]:
				art.hoop(reel + direction * 0.115, direction, r, 0.059, Service.STEEL, Art.STEEL, 14, 6)
		_light(art, panel + Vector3(side * 0.146, 0.278, 1.176), normal, 0.251, FROST)
	else:
		var hull := get_parent().get_child(0) as MeshInstance3D
		hull.set_instance_shader_parameter(&"parked", true)
		Service.fairing(art, root, Vector3(0.667, 1.164, 2.007), Service.GRAPHITE)
		var hatch := root + direction * 0.326
		art.rod(hatch - direction * 0.117, hatch + direction * 0.125, 0.572, Art.SEAL, Art.FRAME, 18)
		art.hoop(hatch + direction * 0.11, direction, 0.497, 0.113, Art.IRON, Art.STEEL, 18)
		art.rod(hatch + direction * 0.108, hatch + direction * 0.153, 0.381, Service.STEEL, Art.STEEL, 12)
		for z: float in [-0.162, 0.162]:
			var p := hatch + Vector3(0.136 * side, 0.0, z)
			art.box(p, Vector3(0.083, 0.455, 0.143), Art.SEAL, 0.029, Basis.IDENTITY, Art.FRAME)
		_light(art, hatch + Vector3(side * 0.125, 0.133, 0.873), normal, 0.209, Service.AMBER)

func _valve(art: Art, side: float) -> void:
	var face := Vector3(side * 3.802, -0.072, 0.118)
	var axis := Vector3(-side * 0.81, 0.535, 0.242).normalized()
	var nozzle := Vector3(side * VALVE.x, VALVE.y, VALVE.z)
	art.box(face, Vector3(0.578, 0.985, 0.495), Art.IRON, 0.114, Basis.IDENTITY, Art.STEEL)
	var can := face + Vector3(side * 0.254, 0.015, 0.061)
	art.rod(can - Vector3.UP * 0.446, can + Vector3.UP * 0.476, 0.27, Service.STEEL, Art.STEEL, 14)
	for dy: float in [-0.345, 0.35]:
		art.hoop(can + Vector3.UP * dy, Vector3.UP, 0.265, 0.034, Service.OXIDE, Art.PAINT, 14, 5)
	# The relief line starts on the header and clears the gate case
	# before bending inward. The bright bands mark the inspection sleeve.
	var header := can + Vector3.UP * 0.491
	art.rod(header - Vector3.UP * 0.064, header + Vector3.UP * 0.076, 0.243, Art.IRON, Art.STEEL, 16, 0.176)
	art.rod(header, header + Vector3.UP * 0.153, 0.115, Art.SEAL, Art.FRAME, 10)
	art.hoop(header + Vector3.UP * 0.13, Vector3.UP, 0.108, 0.025, Art.ALLOY, Art.STEEL, 12, 5)
	var gauge := can + Vector3.BACK * 0.264
	art.box(gauge, Vector3(0.195, 0.62, 0.085), Art.SEAL, 0.027, Basis.IDENTITY, Art.FRAME)
	art.box(gauge + Vector3.BACK * 0.046, Vector3(0.103, 0.462, 0.029), Color("#337580"), 0.014, Basis.IDENTITY, Art.GLASS)
	for i in 5:
		var bar := gauge + Vector3(0.046, i * 0.088 - 0.166, 0.062)
		art.box(bar, Vector3(0.056, 0.018, 0.017), Art.ALLOY, 0.006, Basis.IDENTITY, Art.STEEL)
	art.rod(nozzle - axis * 0.422, nozzle, 0.181, Art.ALLOY, Art.STEEL, 14, 0.131)
	art.rod(nozzle - axis * 0.291, nozzle - axis * 0.226, 0.204, Art.SEAL, Art.FRAME, 12)
	art.hoop(nozzle - axis * 0.25, axis, 0.201, 0.029, Art.ALLOY, Art.STEEL, 14, 5)
	art.hoop(nozzle, axis, 0.126, 0.03, Service.GRAPHITE, Art.FRAME, 14, 5)
	art.rod(nozzle - axis * 0.019, nozzle + axis * 0.008, 0.097, Art.SEAL, Art.FRAME, 14)
	_light(art, face + Vector3(0, -0.221, 0.308), Vector3.BACK, 0.173, Service.GREEN)

func _condensation() -> void:
	var drops := MultiMesh.new()
	drops.transform_format = MultiMesh.TRANSFORM_3D
	drops.use_custom_data = true
	drops.mesh = QuadMesh.new()
	drops.instance_count = 22
	drops.custom_aabb = AABB(Vector3(-4.64, -1.61, -0.9), Vector3(9.28, 3.28, 2.53))
	for i in drops.instance_count:
		var side := -1.0 if i % 2 == 0 else 1.0
		var at := Vector3(side * VALVE.x, VALVE.y, VALVE.z)
		drops.set_instance_transform(i, Transform3D(Basis.IDENTITY, at))
		drops.set_instance_custom_data(i, Color(side, fmod(i * 0.618, 1.0), fmod(i * 0.417, 1.0), fmod(i * 0.337, 1.0)))
	var material := ShaderMaterial.new()
	material.shader = preload("res://shaders/vent_mist.gdshader")
	vapour = MultiMeshInstance3D.new()
	vapour.multimesh = drops
	vapour.material_override = material
	vapour.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(vapour)
