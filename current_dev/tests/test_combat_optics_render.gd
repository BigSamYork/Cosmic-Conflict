extends SceneTree

# Native image regression for the view inside each boss beam. In particular,
# an opaque tube or an unclipped projected line can hide the entire backdrop.
const Attack := preload("res://scripts/boss_attack.gd")
const PILOT := Vector3(0, 0, 85)
var camera := Camera3D.new()
var failures := 0
var frames := 0
var worst_coverage := 0.0
var background: Color

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	if DisplayServer.get_name() == "headless":
		push_error("A native renderer is required for the approach and beam clipping checks.")
		quit(1)
		return
	root.unfocusable = true
	root.mouse_passthrough = true
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT
	root.content_scale_size = Vector2i(640, 360)
	root.size = root.content_scale_size
	root.add_child(camera)
	camera.fov = 65
	camera.make_current()
	var sky := Environment.new()
	sky.background_mode = Environment.BG_COLOR
	sky.background_color = Color("#243146")
	camera.environment = sky
	await process_frame
	await RenderingServer.frame_post_draw
	background = root.get_texture().get_image().get_pixel(0, 0)
	await check_primary_cache()
	for reduced in [false, true]:
		VectorArt.set_graphics_quality(0 if reduced else 1)
		PrimaryArt.set_reduced_effects(reduced)
		check_mounts(reduced)
		for sector: String in Attack.ARSENAL:
			for orbit in [false, true]:
				for stage in range(3):
					var pattern: int = Attack.ARSENAL[sector][int(orbit)][stage][1]
					if pattern in [Attack.Pattern.RAKE, Attack.Pattern.PINCER, Attack.Pattern.LANCE]:
						await exercise(sector, orbit, stage)
		await thermal()
	print("BEAM_VIEWS=%d MAX_COVERAGE=%.3f" % [frames, worst_coverage])
	print("COMBAT_OPTICS_RENDER_FAILURES=", failures)
	quit(failures)

func check_primary_cache() -> void:
	# Under GL Compatibility a burst can outlive its 256 per-instance
	# parameter blocks before queue_free drains at the end of the frame.
	var shots := Node3D.new()
	root.add_child(shots)
	var light := preload("res://scripts/discharge_art.gd")
	for i in 288:
		var trace := PrimaryArt.segment(i % 3)
		shots.add_child(trace)
		trace.position = Vector3(0, 0, 6.0)
		if i % 3 == 0:
			light.drive(trace, 0.5, 0.42)
	await process_frame
	for reduced in [true, false]:
		PrimaryArt.set_reduced_effects(reduced)
		for i in shots.get_child_count():
			var material := shots.get_child(i).material_override as ShaderMaterial
			var gain: float = material.get_shader_parameter(&"exposure")
			var halo: float = material.get_shader_parameter(&"halo")
			var expected := 0.42 if i % 3 == 0 else 1.0
			if absf(gain - expected) > 0.002 or not is_equal_approx(halo, 0.12 if reduced else 1.0):
				failures += 1
				push_error("Primary fire lost independent fading or current effects quality")
				break
	shots.free()

func check_mounts(reduced: bool) -> void:
	var pod := PlayerTorpedo.new()
	pod.homing = true
	root.add_child(pod)
	pod.advance(0.1, false)
	if pod.wake.visible == reduced or not pod.wake.scale.is_equal_approx(pod.get_child(0).scale):
		failures += 1
		push_error("Swarm plume no longer respects the reduced budget or casing scale")
	pod.free()
	for organic in [false, true]:
		var turret := BossTurret.new()
		turret.biological = organic
		root.add_child(turret)
		turret.cooldown = GroundTurret.WARNING_TIME
		turret.advance(0.2, PILOT, Vector3.ZERO)
		var fixed := turret.beacon.visible and turret.beacon.transform.is_equal_approx(Transform3D.IDENTITY)
		turret.advance(0.65, PILOT + Vector3.LEFT * 20.0, Vector3.ZERO)
		fixed = fixed and turret.beacon.visible and turret.beacon.transform.is_equal_approx(Transform3D.IDENTITY)
		turret.advance(0.06, PILOT, Vector3.ZERO)
		if not fixed or turret.beacon.visible or turret.launches != 1:
			failures += 1
			push_error("Charge moved off its ports or outlasted the warning window")
		turret.free()

func exercise(sector: String, orbit: bool, stage: int) -> void:
	var source := BossPart.new()
	source.sector = sector
	source.orbital = orbit
	root.add_child(source)
	source.hide()
	var attack := Attack.new()
	root.add_child(attack)
	attack.configure(sector, orbit, stage, 0, source, source, PILOT)
	attack.advance(attack.windup * 0.87, PILOT, 0.6)
	await frame(attack.attack_name + " preview")
	# Pincers interpolate from +8 to -3. Rakes cross halfway.
	var crossing := 8.0 / 11.0 if attack.pattern == Attack.Pattern.PINCER else 0.5
	attack.advance(attack.windup - attack.age + attack.duration * crossing, PILOT, 0.6)
	await views(attack.attack_name)
	attack.free()
	source.free()

func thermal() -> void:
	var emitter := ThermalEmitter.new()
	root.add_child(emitter)
	emitter.hide()
	var sweep := ThermalSweep.new()
	sweep.emitter = emitter
	sweep.aim = Basis.looking_at(Vector3.BACK)
	root.add_child(sweep)
	sweep.advance(ThermalSweep.WARNING * 0.85, PILOT, PILOT, 0.6)
	await frame("Thermal preview")
	sweep.advance(ThermalSweep.WARNING - sweep.age + ThermalSweep.DURATION * 0.5, PILOT, PILOT, 0.6)
	await views("Thermal sweep")
	sweep.free()
	emitter.free()

func views(label: String) -> void:
	await frame(label + " direct")
	await frame(label + " grazing", Vector3(0.18, 0.15, 0))
	await frame(label + " dodged", Vector3(7, 1.5, 0))

func frame(label: String, offset := Vector3.ZERO) -> void:
	camera.position = PILOT + offset
	await process_frame
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	image.resize(160, 90, Image.INTERPOLATE_BILINEAR)
	var changed := 0
	var visible := false
	for y in range(image.get_height()):
		for x in range(image.get_width()):
			var color := image.get_pixel(x, y)
			var delta := color - background
			if maxf(maxf(absf(delta.r), absf(delta.g)), absf(delta.b)) > 0.03:
				changed += 1
			if maxf(maxf(delta.r, delta.g), delta.b) > 0.07:
				visible = true
	var coverage := float(changed) / (image.get_width() * image.get_height())
	worst_coverage = maxf(worst_coverage, coverage)
	if not visible or coverage > 0.15:
		failures += 1
		push_error("%s visible=%s coverage=%.3f" % [label, visible, coverage])
	frames += 1
