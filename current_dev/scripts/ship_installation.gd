extends Node3D
## A fitting is already paid for and saved before this shot starts.
signal finished
const Art := preload("res://scripts/industrial_art.gd")
const Console := preload("res://scripts/flight_console_theme.gd")
const DURATION := 36.0
const PARTS := {
	"shield":"Deflector", "armor":"Hull plating", "cooling":"Cooling vents",
	"tractor":"Tractor beam", "headlight":"Forward headlight", "drive":"Hyperdrive",
	"autopilot":"Autopilot", "scanner":"Police scanner", "scoops":"Cargo scoops",
	"analyzer":"Cloud analyzer", "camera":"Survey camera", "cabin":"Passenger cabin",
	"fuel_pod":"Fuel pod", "primary":"Primary guns", "secondary":"Missile launcher",
	"swarm":"Swarm launcher", "emp":"EMP launcher", "countermeasures":"Countermeasures",
	"ammo":"Missile magazine", "flare_reload":"Flare pack", "patch":"Hull patch", "repair":"Hull repair",
}
const ICE := Color("#78e2fd")
const AMBER := Color("#ffb968")
const FOOTPRINT := [Vector3(-.21, 0, .86), Vector3(.21, 0, 1.16),
	Vector3(-.4, 0, -.3), Vector3(.4, 0, -.3), Vector3(-.4, 0, .3), Vector3(.4, 0, .3)]
var boots: Array[Vector3] = []
const SEAM := [Vector3(.42, .07, .31), Vector3(.42, .07, -.31), Vector3(-.42, .07, -.31),
	Vector3(-.42, .07, .31), Vector3(.42, .07, .31)]
var crew := HumanoidCrew.new()
var part := Node3D.new()
var ready_lamp: MeshInstance3D
var camera := Camera3D.new()
var caption := Label.new()
var progress := ColorRect.new()
var elapsed := 0.0
var reduced := false
var item := ""

func setup(bay: StationHangar, id: String, hull: String) -> void:
	item = id
	reduced = StationHangar.reduced_effects
	name = "ShipInstallation"
	bay.add_child(self)
	_fit_panel(bay.player_berth_ship, FleetArt.mesh_for(hull))
	add_child(crew)
	crew.build_android()
	crew.task_light.hide()
	add_child(part)
	_build_part()
	var key := OmniLight3D.new()
	key.position = Vector3(1.3, 2.9, -.9)
	key.light_color = Color("#ffedda")
	key.light_energy = 2.4
	key.omni_range = 7
	add_child(key)
	camera.near = .04
	camera.far = 480
	camera.fov = 44
	add_child(camera)
	camera.make_current()
	_overlay(CampaignState.SHIPS[hull].name)
	advance(0.0)

# Score the whole footprint, including room for both magnetic boots,
# rather than assuming a particular wing profile or hangar hull scale.
func _fit_panel(ship: Node3D, mesh: Mesh) -> void:
	var skin := mesh.generate_triangle_mesh()
	var box := mesh.get_aabb()
	var best := -INF
	for span: float in [.24, .18, .30, .12, .06, .0]:
		for aft: float in [.05, .14, .23, -.08, .30, -.17]:
			var ray := box.get_center() + Vector3(-box.size.x * span, box.size.y, box.size.z * aft)
			var hit := skin.intersect_segment(ray, ray - Vector3.UP * box.size.y * 2.0)
			if hit.is_empty():
				continue
			var normal: Vector3 = hit.normal
			if absf(normal.y) < .65 and best > -INF:
				continue
			var up := (ship.basis * (normal if normal.y > 0 else -normal)).normalized()
			var frame := Transform3D(Basis.looking_at(Vector3.LEFT.slide(up), up), ship.transform * Vector3(hit.position))
			var local := ship.transform.affine_inverse() * frame
			var score := absf(normal.y) + span * .7
			var contacts: Array[Vector3] = []
			for point: Vector3 in FOOTPRINT:
				var surface := skin.intersect_segment(local * (point + Vector3.UP * 1.5), local * (point - Vector3.UP * 1.5))
				if surface.is_empty():
					score -= 2
					contacts.append(point)
				else:
					var contact: Vector3 = local.affine_inverse() * Vector3(surface.position)
					contacts.append(contact)
					score -= absf(contact.y)
			if score > best:
				best = score
				transform = frame
				boots = contacts.slice(0, 2)

func _build_part() -> void:
	var art := Art.new()
	art.box(Vector3.ZERO, Vector3(.86, .13, .64), Art.IRON, .035, Basis.IDENTITY, Art.STEEL)
	art.box(Vector3(0, .078, 0), Vector3(.76, .06, .55), Art.SEAL, .02)
	for side: float in [-1, 1]:
		art.rail(Vector3(side * .4, .09, -.22), Vector3(side * .4, .09, .22), Vector2(.03, .03), Art.SAFETY)
		for z: float in [-.26, .26]:
			var bolt := Vector3(.37 * side, .08, z)
			art.rod(bolt, bolt + Vector3.UP * .025, .025, Art.ALLOY, Art.STEEL, 6)
	match item:
		"primary", "secondary", "swarm", "emp", "ammo", "flare_reload", "countermeasures":
			var count := 2 if item == "primary" else 4 if item in ["swarm", "countermeasures", "flare_reload"] else 3
			for i in count:
				var tube := Vector3(0, .19, (i - (count - 1) * .5) * .60 / count)
				var radius := .065 if count == 4 else .088
				var length := .54 if item == "primary" else .29
				art.rod(tube, tube + Vector3.RIGHT * length, radius * .85, Art.ALLOY)
				art.rod(tube - Vector3.RIGHT * .28, tube, radius, Art.IRON)
				art.hoop(tube + Vector3.RIGHT * length, Vector3.RIGHT, radius * .75, .011,
					ICE if item == "emp" else AMBER, Art.LIGHT)
		"drive", "tractor", "shield", "fuel_pod":
			for i in 2:
				var axis := Vector3((i - .5) * .36, .22, 0)
				art.rod(axis - Vector3.BACK * .26, axis + Vector3.BACK * .26, .13, Art.ALLOY, Art.STEEL, 16)
				var rings := 2 if item == "fuel_pod" else 3 if item == "tractor" else 7 if item == "drive" else 5
				for j in rings:
					art.hoop(axis + Vector3.BACK * lerpf(-.18, .18, float(j) / (rings - 1)), Vector3.BACK, .13, .016,
						AMBER if item == "fuel_pod" else ICE, Art.LIGHT)
		"headlight", "analyzer", "scanner", "camera", "autopilot":
			art.rod(Vector3.UP * .09, Vector3.UP * .2, .21, Art.ALLOY, Art.STEEL, 24)
			art.hoop(Vector3.UP * .21, Vector3.UP, .18, .028, ICE, Art.LIGHT)
			art.rod(Vector3.UP * .20, Vector3.UP * .28, .145, Color("#fff1ce") if item == "headlight" else Color("#198daa"), Art.GLASS, 24, .10)
			if item in ["scanner", "analyzer"]:
				for side: float in [-1., 1.]:
					var aerial := Vector3(side * .28, .08, 0)
					art.rod(aerial, aerial + Vector3.UP * .32, .018, Art.ALLOY)
					art.rod(aerial + Vector3.UP * .32, aerial + Vector3.UP * .36, .023, AMBER, Art.LIGHT)
		"cooling", "scoops":
			for i in 8:
				art.box(Vector3((i - 3.5) * .084, .14, 0), Vector3(.035, .14, .44),
					Art.ALLOY, .009, Basis(Vector3.BACK, -.35))
		_:
			for i in 3:
				art.box(Vector3((i - 1) * .24, .13, 0), Vector3(.23, .08, .46), Art.ALLOY, .022)
	part.add_child(art.instance(FleetArt.hull_material))
	var lamp := Art.new()
	lamp.box(Vector3(0, .08, -.29), Vector3(.44, .025, .025), ICE, 0, Basis.IDENTITY, Art.LIGHT)
	ready_lamp = lamp.instance(FleetArt.hull_material)
	part.add_child(ready_lamp)

func _overlay(ship: String) -> void:
	var layer := CanvasLayer.new()
	layer.layer = 6
	add_child(layer)
	var panel := PanelContainer.new()
	panel.theme = Console.build()
	panel.add_theme_stylebox_override("panel", Console.well(Color("#06111ef0"), Color("#33495a"), 26, 16))
	layer.add_child(panel)
	panel.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE, Control.PRESET_MODE_MINSIZE, 34)
	panel.offset_top = -133
	var row := HBoxContainer.new()
	panel.add_child(row)
	var title := Label.new()
	title.text = "%s    /    %s" % [ship.to_upper(), PARTS[item]]
	title.add_theme_font_size_override("font_size", 25)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(title)
	caption.add_theme_font_size_override("font_size", 21)
	caption.modulate = ICE
	caption.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(caption)
	var skip := Button.new()
	skip.text = "SKIP    [Esc]" if not OS.has_feature("android") else "SKIP"
	skip.name = "SkipInstallation"
	skip.custom_minimum_size = Vector2(185, 54)
	skip.pressed.connect(finished.emit)
	row.add_child(skip)
	progress.color = ICE
	layer.add_child(progress)
	progress.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	progress.offset_left = 36
	progress.offset_top = -40
	progress.offset_bottom = -36

func advance(delta: float) -> void:
	var previous := elapsed
	elapsed = minf(elapsed + delta, DURATION)
	var t := elapsed
	for cue in CUES:
		if previous < cue and t >= cue:
			SynthAudio.play_ui(get_tree(), CUES[cue])
	var approach := 1.0 - smoothstep(0, 9, t)
	var settle := smoothstep(8, 14, t)
	var lift := smoothstep(31, 36, t)
	var flying := approach + lift
	var reach := smoothstep(11, 15, t) - smoothstep(28, 31, t)
	var takeoff := Vector3(-3.6 * approach + 4.0 * lift, 2.9 * flying, 2.6 * flying)
	var hip := Vector3(0, .9 - .22 * reach + .04 * sin(t * 2.1) * flying, .91) + takeoff
	crew.pelvis.position = hip
	crew.spine_piston.scale.y = .14
	crew.torso.rotation.x = -.24 - .55 * reach
	crew.head.rotation.x = -.34 - .26 * reach
	var torso := crew.pelvis.transform * crew.torso.transform
	part.position = (takeoff + Vector3(0, 1.1, .18)).lerp(Vector3(0, .045, 0), settle)
	ready_lamp.visible = t >= 29
	var seam_t := 4.0 * smoothstep(18, 28, t)
	var edge := mini(3, int(seam_t))
	var tip: Vector3 = SEAM[edge].lerp(SEAM[edge + 1], seam_t - edge) + part.position
	var tool := smoothstep(15, 18, t) - smoothstep(28, 30.5, t)
	for i in 2:
		var side := -1.0 if i == 0 else 1.0
		var foot := boots[i] + Vector3.UP * .016 + takeoff
		foot += Vector3(0, .22 * flying, .34 * flying)
		crew._solve_leg(i, hip + Vector3.RIGHT * .155 * side, foot, Vector3.UP, Vector3.FORWARD, 0)
		var shoulder := torso * Vector3(.275 * side, .32, 0)
		var rest := hip + Vector3(.4 * side, .07, -.27)
		var grip := part.position + Vector3(side * .40, .12, .08)
		var hand := grip.lerp(rest, smoothstep(14, 16, t))
		var aim := Vector3(-.36 * side, -.64, -.7).normalized()
		if i == 1:
			var axis := Vector3(-.35, -.84, -.42).normalized()
			hand = hand.lerp(tip - axis * .33, tool)
			aim = aim.lerp(axis, tool).normalized()
		crew._solve_arm(i, shoulder, hand, aim, Vector3(side, .4, .1), 0)
	crew.wrench_prop.transform = crew.pelvis.transform * Transform3D(Basis(Vector3.RIGHT, PI / 2), Vector3(-.232, .18, -.02))
	var holster := crew.pelvis.transform * Transform3D(Basis(Vector3.RIGHT, PI / 2), Vector3(.232, .19, -.02))
	var palm: Transform3D = crew.arms[1].hand.transform
	crew.welder_prop.transform = holster.interpolate_with(palm.translated_local(Vector3.BACK * .05), smoothstep(14.8, 16, t) - smoothstep(30, 31, t))
	_effects(tip, flying)
	_frame(hip, tip)
	progress.anchor_right = t / DURATION
	progress.offset_right = lerpf(36, -36, t / DURATION)
	if elapsed >= DURATION:
		finished.emit()

const CUES := {0.5:"belt_climb", 7.4:"docking", 13.9:"docking_latch", 29.0:"market_purchase", 31.7:"belt_climb"}

func _effects(tip: Vector3, flying: float) -> void:
	var thrust := smoothstep(.0, .15, flying)
	crew.jetpack_plume.visible = thrust > 0
	crew.jetpack_light.visible = not reduced and thrust > 0
	crew.jetpack_light.light_energy = 2.2 * thrust
	var gas: ShaderMaterial = crew.jetpack_plume.get_meta("mat")
	gas.set_shader_parameter("flow", elapsed)
	gas.set_shader_parameter("thrust", thrust)
	var welding := elapsed >= 18 and elapsed < 28
	crew.weld_sparks.position = tip
	crew.weld_light.position = tip + Vector3.UP * .15
	crew.weld_light.visible = welding
	crew.weld_sparks.visible = welding and not reduced
	if welding:
		crew.Service.advance_weld(crew.weld_sparks, crew.weld_light, elapsed - 18, reduced)
		if reduced:
			crew.weld_light.light_energy = .45

func _frame(hip: Vector3, tip: Vector3) -> void:
	var t := elapsed
	var focus := hip + Vector3(0, .13, -.22)
	var eye: Vector3
	if t < 9:
		caption.text = "Approaching the service mount"
		eye = focus + Vector3(7.2 - .4 * t, 2.6, 3.6 - .29 * t)
	elif t < 18:
		caption.text = "Aligning the mounting pins" if t < 14 else "Locking the clamps"
		focus = hip.lerp(part.position, .32)
		eye = focus + Vector3(3.0, 1.32, -1.64 + .12 * (t - 9))
	elif t < 28:
		caption.text = "Welding the housing"
		focus = tip.lerp(hip, .26)
		eye = focus + Vector3(1.46 - .07 * (t - 18), 1.72, -.94)
	else:
		caption.text = "Running diagnostics" if t < 31 else "Installation complete"
		focus = Vector3(0, .58, .32).lerp(hip, .38)
		eye = focus + Vector3(-3.4 - .62 * (t - 28), 2.1 + .4 * (t - 28), -.58)
	camera.transform = Transform3D(Basis.IDENTITY, eye).looking_at(focus)
