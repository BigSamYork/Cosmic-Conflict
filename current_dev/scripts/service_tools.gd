extends RefCounted

const Fittings := preload("res://scripts/hangar_fittings.gd")
const RepairHull := preload("res://scripts/repair_hull.gd")
const WELD := preload("res://shaders/weld_arc.gdshader")
const SCAN := preload("res://shaders/inspection_sweep.gdshader")
const LENS := Vector3(0, -0.411, 0)
const SWIVEL := Vector3(0, 1.02, 0.05)
const SHOULDER := Vector3(0, 0.56, 0)
const PERIOD := 1.14

static var filings: MultiMesh
static var fan: QuadMesh
static var tint: ShaderMaterial

static func task_light(parent: Node3D, seat: Vector3, reach: float) -> SpotLight3D:
	var spot := SpotLight3D.new()
	spot.name = "WeldTaskLight"
	spot.position = seat
	spot.light_color = Color("#e1f3ff")
	spot.light_energy = 2.5
	spot.spot_range = reach
	spot.spot_attenuation = 0.48
	spot.spot_angle = 24.0
	spot.spot_angle_attenuation = 1.45
	spot.hide()
	parent.add_child(spot)
	StageArt.fitting(spot, "task_lens", Fittings.task_lens)
	return spot

static func aim_task(spot: SpotLight3D, target: Vector3) -> void:
	var dir := spot.position.direction_to(target)
	spot.basis = Basis.looking_at(dir, Vector3.RIGHT if absf(dir.y) > 0.98 else Vector3.UP)

static func torch_light(arm: Node3D, length: float) -> SpotLight3D:
	# The torch link's local +Z axis always ends at the robot's IK target.
	var spot := task_light(arm, Vector3(0.13, 0.15, length - 1.14), 2.45)
	aim_task(spot, Vector3.BACK * length)
	return spot

static func weld(side: float) -> MultiMeshInstance3D:
	if filings == null:
		filings = MultiMesh.new()
		filings.transform_format = MultiMesh.TRANSFORM_3D
		filings.mesh = QuadMesh.new()
		filings.instance_count = 37
		for i in filings.instance_count:
			filings.set_instance_transform(i, Transform3D.IDENTITY)
	var sparks := MultiMeshInstance3D.new()
	sparks.name = "Weld"
	sparks.multimesh = filings
	sparks.custom_aabb = AABB(Vector3(-2.7, -3, -1.55), Vector3(5.4, 4, 3.1))
	var metal := ShaderMaterial.new()
	metal.shader = WELD
	metal.set_shader_parameter("side", side)
	sparks.material_override = metal
	sparks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return sparks

static func advance_weld(sparks: MultiMeshInstance3D, lamp: OmniLight3D, time: float, reduced: bool) -> void:
	sparks.visible = not reduced
	if reduced:
		lamp.light_energy = 0.0
		return
	var cycle := fposmod(time, PERIOD)
	var metal := sparks.material_override as ShaderMaterial
	metal.set_shader_parameter("cycle", cycle)
	lamp.light_energy = (1.0 - smoothstep(0.44, 0.53, cycle)) * (1.66 + 0.32 * sin(cycle * 97.0))

static func manipulator(slip: Node3D, side: float, target: Vector3, phase: float) -> Dictionary:
	var tracks := FleetArt.model("hangar_tracked_robot", "ground")
	var ground_y := FleetArt.mesh_for("hangar_tracked_robot", "ground").get_aabb().position.y
	tracks.position = Vector3(4.82 * side, -ground_y, -0.5)
	slip.add_child(tracks)
	var shadow := StageArt.shadow(slip, tracks.position, Vector2(1.8, 1.97))
	StageArt.contacts(tracks, [Vector3(0.994, -tracks.position.y, 0), Vector3(-0.994, -tracks.position.y, 0)],
			Vector2(0.74, 2.18), 0.83)
	var swivel := StageArt.fitting(tracks, "turntable", Fittings.turntable)
	swivel.position = SWIVEL
	var joint := tracks.position + SWIVEL + SHOULDER
	# The two rigid links can reach the seam anywhere on the short track.
	var length := ceilf((target.distance_to(joint) * 0.57 + 0.33) * 10.0) * 0.1
	var upper := StageArt.fitting(slip, "upper%.1f" % length, Fittings.linkage.bind(length, false))
	var lower := StageArt.fitting(slip, "torch%.1f" % length, Fittings.linkage.bind(length, true))
	return {
		"root": tracks, "turret": swivel, "arm": upper, "torch": lower,
		"task": torch_light(lower, length),
		"slip": slip, "base_pos": tracks.position, "shadow": shadow,
		"target": target, "length": length, "phase": phase,
	}

static func advance_arm(robot: Dictionary, time: float) -> void:
	var tracks: Node3D = robot["root"]
	var swivel: Node3D = robot["turret"]
	var upper: Node3D = robot["arm"]
	var lower: Node3D = robot["torch"]
	var target: Vector3 = robot["target"]
	var length: float = robot["length"]
	var start: Vector3 = robot["base_pos"]
	tracks.position.z = start.z + sin(time * 0.55 + float(robot["phase"])) * 0.82
	robot["shadow"].position.z = tracks.position.z
	var shoulder := tracks.position + SWIVEL + SHOULDER
	var ray := target - shoulder
	swivel.rotation.y = atan2(-ray.x, -ray.z)
	var axis := ray.normalized()
	var offset := sqrt(maxf(0, length * length - ray.length_squared() * 0.25))
	var elbow := shoulder.lerp(target, 0.5) + Vector3.UP.slide(axis).normalized() * offset
	var up := Vector3.UP.slide(axis).normalized()
	# The same hinge axis is shared by both links, including at steep reaches.
	var normal := up.cross(axis).normalized()
	for part: Node3D in [upper, lower]:
		var origin := shoulder if part == upper else elbow
		var to := elbow if part == upper else target
		var along := (to - origin).normalized()
		part.transform = Transform3D(Basis(normal, along.cross(normal), along), origin)

static func inspector(slip: Node3D, craft: Node3D, side: float, phase: float) -> Dictionary:
	if fan == null:
		fan = QuadMesh.new()
		fan.size = Vector2(1, 1)
		fan.center_offset = Vector3.UP * 0.5
		tint = ShaderMaterial.new()
		tint.shader = SCAN
	var drone := StageArt.fitting(slip, "inspector", Fittings.drone)
	drone.name = "Inspector"
	var beam := MeshInstance3D.new()
	beam.mesh = fan
	beam.material_override = tint
	beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	slip.add_child(beam)
	var hull := (craft.get_child(0) as MeshInstance3D).mesh
	var roof := StageArt.bounds(hull, craft.basis).end.y + craft.position.y
	return {
		"node": drone, "beam": beam, "craft": craft, "hull": hull,
		"base": Vector3(-side * 0.78, roof + 2.25, -1.2), "phase": phase
	}

static func advance_inspector(entry: Dictionary, time: float, reduced: bool) -> void:
	var drone: Node3D = entry["node"]
	var beam: Node3D = entry["beam"]
	var center: Vector3 = entry["base"]
	var phase: float = entry["phase"]
	var x := cos(time * 0.67 + phase)
	var z := sin(time * 0.62 + phase)
	drone.position = center + Vector3(x * 1.68, sin(time * 1.7 + phase) * 0.22, z * 1.63)
	drone.rotation = Vector3(-z * 0.067, sin(time * 0.6 + phase) * 0.37, x * 0.065)
	beam.visible = not reduced and sin(time * 1.53 + phase) > -0.87
	if not beam.visible:
		return
	var craft: Node3D = entry["craft"]
	var local := Vector3(0.27 * x, 20, -0.56 + z * 1.73)
	var a := RepairHull.sample(entry["hull"], local + Vector3.LEFT * 0.36, Vector3.DOWN)
	var b := RepairHull.sample(entry["hull"], local + Vector3.RIGHT * 0.36, Vector3.DOWN)
	if not a.is_finite() or not b.is_finite():
		beam.hide()
		return
	var source := drone.transform * LENS
	var span := craft.basis * (b - a)
	var target := craft.transform * a.lerp(b, 0.5) + Vector3.UP * 0.035
	var axis := target - source
	beam.transform = Transform3D(Basis(span, axis, span.cross(axis).normalized()), source)
