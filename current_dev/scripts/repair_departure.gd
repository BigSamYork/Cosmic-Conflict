extends Node3D

## One clock drives the starboard flameouts, the pilot's delayed corrections
## and the smoke wake. No particle history is needed when seeking a replay.
const RepairKit := preload("res://scripts/humanoid_repair_kit.gd")
const SPOOL := 270.2
const LIFT := 271.5
const TURN := 277.5
const RUN := 286.0
const GONE := 307.5
const FLAMEOUTS := [
	Vector2(270.2, 273.1), Vector2(274.4, 276.1), Vector2(280.2, 282.4),
	Vector2(286.8, 289.1), Vector2(292.1, 294.2), Vector2(296.2, 298.4),
	Vector2(300.8, 302.6), Vector2(304.4, 305.8),
]
const SEAM_VENTS := 36
const VENT_PUFFS := 6
const ENGINE_PUFFS := 64

var pad: Transform3D
var jets: Array[Node3D] = []
var lights: Array[OmniLight3D] = []
var thrusters: Array[MeshInstance3D] = []
var side_jets: Array[Node3D] = []
var side_lights: Array[OmniLight3D] = []
var smoke := MultiMeshInstance3D.new()
var vents := PackedVector3Array()
var throttle := 0.0
var starboard := 0.0

func build(joined: Transform3D, seam: Dictionary, hatches: Array[Dictionary], hull_id: String) -> void:
	name = "RepairedShipPlumes"
	pad = joined
	var ports := FleetArt.engine_ports(hull_id)
	var radii := FleetArt.engine_radii(hull_id)
	for side: float in [-1, 1]:
		var nozzles: Array[Vector3] = []
		for outlet in ports:
			if signf(outlet.x) == side:
				nozzles.append(outlet)
		var idx := ports.find(nozzles[0])
		var jet := StationHangar.create_mach_plume_cluster(nozzles, Vector3.BACK, 9.2, radii[idx] * 2.04)
		var gas: ShaderMaterial = jet.get_meta("gas")
		gas.set_shader_parameter("resolve_cells", true)
		gas.set_shader_parameter("plume_color", Color("#156cff"))
		gas.set_shader_parameter("diamond_color", Color("#65dfff"))
		for nozzle in jet.get_children():
			nozzle.get_child(1).scale.z = 9.2
		jet.name = "Port" if side < 0 else "Starboard"
		add_child(jet)
		jets.append(jet)
		var light := OmniLight3D.new()
		light.position = ports[idx] + Vector3.BACK * 0.72
		light.light_color = Color("#52beff")
		light.omni_range = 7.8
		add_child(light)
		lights.append(light)
	for i in SEAM_VENTS:
		vents.append(RepairKit.seam_tip(seam, float(i) / (SEAM_VENTS - 1))["tip"])
	for hatch in hatches:
		for i in 4:
			vents.append(RepairKit.seam_tip(hatch, (i + 0.5) / 4.0)["tip"])
	var batch := MultiMesh.new()
	batch.transform_format = MultiMesh.TRANSFORM_3D
	batch.use_colors = true
	batch.mesh = QuadMesh.new()
	batch.instance_count = vents.size() * VENT_PUFFS + ENGINE_PUFFS
	smoke.name = "WeldAndEngineWake"
	smoke.multimesh = batch
	smoke.material_override = VolcanoEruption.ash_material()
	smoke.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(smoke)
	hide()

func fit_thrusters(body: Node3D, wing: MeshInstance3D, escort: bool) -> void:
	# Each collar travels with the actual half during disassembly and restocking.
	# These two stations sit clear of the intake, access covers and upper deck.
	var stations := [-5.28, 4.78] if escort else [-1.2, 1.4]
	for z: float in stations:
		for side: float in [-1, 1]:
			var parent: Node3D = wing if side < 0 else body
			var panel := wing if side < 0 else body.get_child(0) as MeshInstance3D
			var axis := Vector3.RIGHT * side
			var start := Vector3(8.0 * side, -0.26 if escort else 0.0, z)
			var skin := preload("res://scripts/repair_hull.gd").sample(panel.mesh, start, -axis)
			if not skin.is_finite():
				push_error("Missing thruster seat on %s at %s" % [body.name, start])
				continue
			var collar := StageArt.fitting(parent, "escort_rcs", _collar)
			collar.name = "BowThruster" if z < 0 else "SternThruster"
			collar.transform = Transform3D(Basis.looking_at(-axis, Vector3.UP), skin)
			thrusters.append(collar)
			var exit := skin + axis * 0.21
			var jet := StationHangar.create_mach_plume_cluster([exit], axis, 3.75, 0.35)
			var gas: ShaderMaterial = jet.get_meta("gas")
			gas.set_shader_parameter("resolve_cells", true)
			gas.set_shader_parameter("plume_color", Color("#279bff"))
			gas.set_shader_parameter("diamond_color", Color("#83edff"))
			jet.get_child(0).get_child(1).scale.z = 3.75
			jet.hide()
			add_child(jet)
			side_jets.append(jet)
			var light := OmniLight3D.new()
			light.position = exit + axis * 0.32
			light.light_color = Color("#66d5ff")
			light.omni_range = 2.55
			light.hide()
			add_child(light)
			side_lights.append(light)

static func _collar() -> IndustrialArt:
	var kit := IndustrialArt.new()
	var axis := Vector3.BACK
	kit.box(Vector3.ZERO, Vector3(0.82, 0.68, 0.18), IndustrialArt.IRON, 0.065)
	kit.rod(axis * 0.06, axis * 0.15, 0.31, IndustrialArt.SEAL, IndustrialArt.FRAME, 20, 0.26)
	kit.rod(axis * 0.14, axis * 0.20, 0.255, Color("#a97c52"), IndustrialArt.STEEL, 20, 0.23)
	kit.hoop(axis * 0.20, axis, 0.208, 0.026, IndustrialArt.ALLOY, IndustrialArt.STEEL)
	kit.rod(axis * 0.20, axis * 0.21, 0.185, Color("#090f14"), IndustrialArt.FRAME, 20)
	for dx: float in [-0.31, 0.31]:
		for dy: float in [-0.23, 0.23]:
			var bolt := Vector3(dx, dy, 0.088)
			kit.rod(bolt, bolt + axis * 0.026, 0.034, IndustrialArt.ALLOY, IndustrialArt.STEEL, 6)
	return kit

func _turn_jets(t: float, ship: Transform3D, quality: int, reduced: bool) -> void:
	# Signed yaw acceleration, not yaw rate: brake with the opposite pair.
	# The relative axes stay continuous as the ship crosses +/- PI.
	var demand := 0.0
	if t > LIFT and t < GONE:
		const DT := 0.22
		var before := pose(t - DT).basis.z
		var after := pose(t + DT).basis.z
		var acceleration := (after + before - 2.0 * ship.basis.z).dot(ship.basis.x) / (DT * DT)
		demand = signf(acceleration) * smoothstep(0.018, 0.17, absf(acceleration))
	for i in side_jets.size():
		var jet := side_jets[i]
		var port := thrusters[i].position
		var firing := -signf(port.x * port.z) * demand > 0.01
		jet.visible = firing
		side_lights[i].visible = firing and quality == 2 and not reduced
		if firing:
			var power := sqrt(absf(demand))
			jet.get_child(0).get_child(1).visible = quality == 2
			StationHangar.set_exhaust(jet, power, 0.0 if reduced else t)
			side_lights[i].light_energy = 1.85 * power

static func _failure(t: float, response: float) -> float:
	for window: Vector2 in FLAMEOUTS:
		if t < window.x:
			break
		if t < window.y + response:
			return smoothstep(window.x, window.x + response, t) - smoothstep(window.y, window.y + response, t)
	return 0.0

func pose(t: float) -> Transform3D:
	if t <= LIFT:
		return pad
	var lift := smoothstep(LIFT, TURN, t)
	var turn := smoothstep(TURN, RUN, t)
	var burn := maxf(0.0, (t - RUN) / (GONE - RUN))
	var pos := pad.origin.lerp(Vector3(-0.85, 10.2, 0), lift)
	# Clear the side hoist laterally before turning into the outbound lane.
	pos.x = lerpf(pos.x, 22.1, smoothstep(TURN, RUN - 1.3, t))
	pos.y -= turn * 2.75
	pos.z = 16.0 * smoothstep(TURN + 4.3, RUN, t) + 840.0 * pow(burn, 2.55)
	var outside := smoothstep(206.0, 365.0, pos.z)
	var loss := _failure(t, 1.24) * smoothstep(LIFT, LIFT + 2.5, t)
	var correction := loss - _failure(t, 0.38) * smoothstep(LIFT, LIFT + 2.5, t)
	var yaw := PI * turn - outside * 0.16
	var bank := -0.16 * sin(turn * PI) + 0.20 * outside
	var pitch := 0.16 * outside + 0.039 * sin(lift * TAU) - 0.03 * sin(turn * PI)
	pos += Vector3(-23, 34, 0) * outside
	pos += Basis(Vector3.UP, yaw).x * loss * lerpf(0.64, 2.85, turn)
	pos.y -= loss * lerpf(0.83, 0.36, turn)
	bank += 0.15 * correction - 0.065 * loss
	yaw -= 0.095 * loss
	pitch += 0.055 * correction
	return Transform3D(Basis.from_euler(Vector3(pitch, yaw, bank)), pos)

func apply(t: float, ship: Transform3D, quality: int, reduced: bool) -> void:
	if visible or t > SPOOL:
		_turn_jets(t, ship, quality, reduced)
	visible = t > SPOOL and t < GONE
	if not visible:
		throttle = 0.0
		starboard = 0.0
		return
	throttle = 0.62 * smoothstep(SPOOL, LIFT, t) + 0.12 * smoothstep(LIFT, TURN, t)
	throttle += 0.21 * smoothstep(TURN, RUN, t) + 0.25 * smoothstep(RUN, GONE, t)
	starboard = throttle * (1.0 - _failure(t, 0.38))
	for i in jets.size():
		var power := throttle if i == 0 else starboard
		var jet := jets[i]
		jet.visible = power > 0.015
		for nozzle in jet.get_children():
			nozzle.get_child(1).visible = quality >= 2
		StationHangar.set_exhaust(jet, power, 0.0 if reduced else t + i * 0.17)
		lights[i].visible = quality >= 2 and not reduced and jet.visible
		lights[i].light_energy = 2.45 * power
	_wake(t, ship, quality)

func _wake(t: float, ship: Transform3D, quality: int) -> void:
	var batch := smoke.multimesh
	var inverse := ship.affine_inverse()
	var layers: int = [2, 4, VENT_PUFFS][quality]
	var count := 0
	for i in vents.size():
		var hatch := i >= SEAM_VENTS
		var seed := float(i) * 2.39996
		for j in layers:
			var phase := fposmod(t * (0.54 + 0.067 * sin(seed)) + float(j) / layers + i * 0.618, 1.0)
			var age := phase * 1.85
			var born := t - age
			if born < SPOOL:
				continue
			var origin := pose(born) * vents[i]
			# Entrained gas follows the fast-moving hull; limit the relative
			# wind so individual puffs don't break into beads at escape speed.
			var now := ship * vents[i]
			var p := now + ((origin - now) * 0.55).limit_length(9.0 * age)
			var angle := seed + 2.4 * j + 1.8 * age
			p += Vector3(0.35 * cos(angle) + 0.19, 1.6 if hatch else 1.14, 0.32 * sin(angle)) * age
			var size := (0.54 + 1.96 * phase) * (1.32 if hatch else 1.0)
			var shade := Color("#899ba9").lerp(Color("#c3cdd4"), phase)
			shade.a = (0.50 if hatch else 0.29) * (1.0 - smoothstep(0.08, 1.0, phase))
			shade.a *= smoothstep(0.0, 0.055, age) * smoothstep(SPOOL, LIFT, born) * (0.85 + 0.15 * sin(angle))
			batch.set_instance_transform(count, Transform3D(Basis.from_scale(Vector3(size, size * 1.21, size)), inverse * p))
			batch.set_instance_color(count, shade)
			count += 1
	# A relight cuts off new soot, but the last exhaust billows keep drifting
	# along their original headings instead of rotating with the banking hull.
	var samples := ENGINE_PUFFS if quality == 2 else ENGINE_PUFFS / 2
	var nozzle: Vector3 = jets[1].get_child(0).position
	for i in samples:
		var phase := fposmod(t / 2.1 + float(i) / samples, 1.0)
		var age := phase * 2.1
		var born := t - age
		var soot := _failure(born, 0.38)
		if soot <= 0.0:
			continue
		var source := pose(born)
		var now := ship * nozzle
		var p := now + ((source * nozzle - now) * 0.69).limit_length(11.0 * age)
		var angle := i * 2.39996 + age * 1.6
		p += source.basis.z * (age * (8.2 - phase * 3.6))
		p += Vector3(cos(angle) * 0.57, 0.8 * age + 0.46 * sin(angle), 0.0) * age
		var size := (1.27 + phase * 4.7) * (1.0 + 0.15 * sin(angle))
		var shade := Color("#3f444a").lerp(Color("#a4acb2"), sqrt(phase))
		shade.a = soot * smoothstep(0.0, 0.07, age) * (1.0 - smoothstep(0.15, 1.0, phase)) * 0.78
		batch.set_instance_transform(count, Transform3D(Basis.from_scale(Vector3.ONE * size), inverse * p))
		batch.set_instance_color(count, shade)
		count += 1
	batch.visible_instance_count = count
