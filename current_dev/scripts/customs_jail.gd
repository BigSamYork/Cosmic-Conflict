extends Control
## The arrest has already been saved. This shot owns no cargo, contract or
## settlement state. The only way out is the last frame of the open gate.
signal booked()
signal released()

const Voyage := preload("res://scripts/star_voyage.gd")
const Face := preload("res://scripts/flight_console_theme.gd")
const Touch := preload("res://scripts/android_flight_controls.gd")
const Officer := preload("res://scripts/cantina_walker.gd")
const Glove := preload("res://scripts/dish_hand.gd")
const BELL := 0.45
const UNLOCK := 5.6
const DURATION := 7.4
const INK := Color("#101b25")
const IRON := Color("#435363")
const STEEL := Color("#93acba")
const TRIM := Color("#d9dde0")
const ORANGE := Color("#d47630")
const ICE := Color("#98dcff")
const RED := Color("#ff4021")
const GREEN := Color("#43f9c8")
const METAL := IndustrialArt.STEEL
const BULB := IndustrialArt.SIGNAL
const DECK := 0.66

static var _sky: Sky
var caption := ""
var elapsed := 0.0
var _port: String
var _receipt: String
var _reduced: bool
var _done := false
var _world := SubViewport.new()
var _cell := Node3D.new()
var _camera := Camera3D.new()
var _guard := Officer.new()
var _gate := Node3D.new()
var _shackle := Node3D.new()
var _latch_text: Label3D
var _ship: Node3D
var _gloves: Array[Glove] = []
var _lamp := StandardMaterial3D.new()
var _alert: OmniLight3D
var _paint := ShaderMaterial.new()
var _bold := Face.typeface(0.82)
var _font := Face.typeface(0.27)
var _canvas: Transform2D
var _audio: Array[AudioStreamPlayer] = []
var _levels := [-28.0, -15.0, -16.0]
var _duck := 0.0

func setup(port: String, receipt: String, reduced_effects: bool) -> void:
	name = "CustomsJail"
	_port = port.to_upper()
	_receipt = receipt
	_reduced = reduced_effects
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_STOP
	focus_mode = FOCUS_ALL
	grab_focus()
	_world.own_world_3d = true
	_world.gui_disable_input = true
	_world.msaa_3d = Viewport.MSAA_DISABLED if _reduced else Viewport.MSAA_2X
	add_child(_world)
	_world.add_child(_cell)
	_cell.add_child(_camera)
	_camera.make_current()
	_camera.near = 0.045
	_camera.far = 200
	resized.connect(_fit)
	get_viewport().size_changed.connect(_fit)
	_fit()
	_light()
	_structure()
	_door()
	_concourse()
	_cell.add_child(_guard)
	_guard.setup(5, _paint)
	var fabric := preload("res://scripts/dish_model.gd").finish()
	for side in [-1, 1]:
		var glove := Glove.new()
		_camera.add_child(glove)
		glove.build(side < 0, fabric)
		_gloves.append(glove)
	_pose()
	_start_sound()

func _gui_input(_event: InputEvent) -> void:
	accept_event()

func _fit() -> void:
	var safe := Touch.safe_bounds(get_viewport(), size)
	var frame := Vector2(1440, 810)
	var k := minf(safe.size.x / frame.x, safe.size.y / frame.y)
	_canvas = Transform2D(Vector2.RIGHT * k, Vector2.DOWN * k, safe.get_center() - frame * k * 0.5)
	var pixels := Vector2(get_viewport().get_texture().get_size())
	if pixels.x > 0 and pixels.y > 0:
		var maximum := 1152.0 if _reduced or OS.has_feature("mobile") else 1920.0
		_world.size = Vector2i(pixels * minf(1, maximum / pixels.x))
		_camera.fov = rad_to_deg(2 * atan(0.644 * maxf(1, (16.0 / 9.0) * pixels.y / pixels.x)))
	queue_redraw()

func _process(delta: float) -> void:
	advance(delta)

func advance(delta: float) -> void:
	if _done or delta <= 0:
		return
	var before := elapsed
	elapsed = minf(DURATION, elapsed + delta)
	if before < BELL and elapsed >= BELL:
		booked.emit()
	_pose()
	_cues(before)
	queue_redraw()
	if elapsed >= DURATION:
		_done = true
		set_process(false)
		for player in _audio:
			player.stop()
		released.emit()

func _start_sound() -> void:
	if DisplayServer.get_name() == "headless":
		return
	for i in 3:
		var player := AudioStreamPlayer.new()
		_audio.append(player)
		add_child(player)
	var air := SynthAudio.cue_stream("engine_space").duplicate() as AudioStreamOggVorbis
	air.loop = true
	_play(0, air, _levels[0], 0.71)
	_play(1, preload("res://assets/sfx/shutter_lock.wav"), _levels[1], 0.9)

func _play(channel: int, clip: AudioStream, gain: float, pitch: float) -> void:
	var player := _audio[channel]
	player.stream = clip
	_levels[channel] = gain
	player.volume_db = gain - _duck
	player.pitch_scale = pitch
	player.play()

func _cues(before: float) -> void:
	if _audio.is_empty():
		return
	var gain := 5.0 if get_tree().get_meta("interface_audio_ducked", false) else 0.0
	if gain != _duck:
		_duck = gain
		for i in _audio.size():
			_audio[i].volume_db = _levels[i] - _duck
	for i in 4:
		var at := 3.13 + i * 0.51
		if before < at and elapsed >= at:
			_play(2, SynthAudio.cue_stream("cantina_boot_left" if i % 2 else "cantina_boot_right"), -16 - i, 0.84)
	if before < UNLOCK and elapsed >= UNLOCK:
		_play(1, SynthAudio.cue_stream("patrol_gate"), -15, 1.22)
		_play(2, SynthAudio.cue_stream("docking_latch"), -11, 0.85)
	if before < 6.83 and elapsed >= 6.83:
		_play(1, SynthAudio.cue_stream("bulkhead_knock"), -12, 0.79)

func _pose() -> void:
	var stand := smoothstep(5.18, 6.42, elapsed)
	var step := smoothstep(6.35, DURATION + 0.44, elapsed)
	var breath := 0.0 if _reduced else sin(elapsed * 2.54)
	_camera.position = Vector3(0, 1.31 + 0.008 * breath, 2.39)
	_camera.rotation.x = -0.046
	if not _reduced:
		_camera.position += Vector3(-0.019 * sin(elapsed), stand * 0.29, -0.13 * stand - 1.92 * step)
		_camera.rotation.x += 0.009 * breath - 0.024 * stand
	var open := elapsed >= UNLOCK
	var color := GREEN if open else RED
	_lamp.albedo_color = color
	_lamp.emission = color
	_alert.light_color = color
	_latch_text.text = "OPEN" if open else "SEALED"
	_latch_text.modulate = GREEN if open else Color("#ff9774")
	_shackle.position.y = 0.044 * smoothstep(UNLOCK, UNLOCK + 0.17, elapsed)
	_gate.position.x = -2.48 * smoothstep(UNLOCK + 0.18, 6.83, elapsed)
	var t := clampf((elapsed - 2.94) / 1.97, 0, 1)
	var walk := smoothstep(0, 0.15, t) * (1.0 - smoothstep(0.83, 1, t))
	var at := Vector2(0, -1.34).lerp(Vector2(1.86, -3.25), t)
	var heading := lerpf(PI, -0.77 + TAU, walk)
	_guard.stride(at, heading, 2.67 * t, Vector2(0, 2.12), 0.18 * (1 - walk), false, true)
	_guard.head.rotation.x -= 0.04 * breath
	_guard.articulate(absf(sin(16 * elapsed)) if BELL < elapsed and elapsed < 2.39 else 0, _reduced)
	_ship.position = Vector3(-35 + elapsed * (1.3 if _reduced else 10.6), 4.66, -60)
	for i in 2:
		var side := 2.0 * i - 1
		var hand := _gloves[i]
		hand.visible = stand < 1.0
		var wrist := Vector3(side * (0.248 + 0.084 * stand), -0.141 + 0.004 * breath - 0.304 * stand, -0.406)
		var basis := Basis.from_euler(Vector3(0.09, side * 0.52, -side * 0.39))
		hand.pose(Transform3D(basis, wrist), 0.33, wrist + Vector3(side * 0.142, -0.151, 0.313))


func _light() -> void:
	_paint.shader = preload("res://shaders/cantina_surface.gdshader")
	_paint.set_shader_parameter("timber", preload("res://assets/textures/supply_crate_wood_albedo.png"))
	_paint.set_shader_parameter("panel", preload("res://assets/textures/supply_crate_steel_albedo.png"))
	_paint.set_shader_parameter("grime", FleetArt.HULL_GRIME)
	_paint.set_shader_parameter("deck", preload("res://assets/textures/completion_deck_pbr.png"))
	if _sky == null:
		var orbit := ShaderMaterial.new()
		orbit.shader = preload("res://shaders/cantina_orbit.gdshader")
		orbit.set_shader_parameter("weather", FleetArt.HULL_GRIME)
		orbit.set_shader_parameter("compatibility", RenderingServer.get_current_rendering_method() == "gl_compatibility")
		_sky = Sky.new()
		_sky.radiance_size = Sky.RADIANCE_SIZE_64
		_sky.sky_material = orbit
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = _sky
	env.sky_rotation = Vector3(0.0, PI - 0.07, 0)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#94b4d2")
	env.ambient_light_energy = 0.36
	env.ambient_light_sky_contribution = 0.0
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = not _reduced
	env.glow_intensity = 0.76
	env.glow_bloom = 0.04
	_camera.environment = env
	_bulb(Vector3(-1.06, 2.64, 1.08), Color("#ff9354"), 2.13, 3.9)
	_bulb(Vector3(0.49, 2.52, 0.56), Color("#a1dcff"), 2.05, 3.31)
	_bulb(Vector3(0, 3.01, -2.51), Color("#68caff"), 4.61, 5.5)
	_bulb(Vector3(0, 2.8, -6), Color("#96daff"), 2.62, 5.2)
	_bulb(Vector3(-1.84, 1.3, -1.63), Color("#ffb46a"), 1.55, 3.83)
	_alert = _bulb(Vector3(1.19, 1.48, 0.90), RED, 0.82, 1.48)

func _bulb(at: Vector3, tint: Color, power: float, reach: float) -> OmniLight3D:
	var lamp := OmniLight3D.new()
	lamp.position = at
	lamp.light_color = tint
	lamp.light_energy = power
	lamp.omni_range = reach
	lamp.omni_attenuation = 1.25
	lamp.light_specular = 0.53
	_cell.add_child(lamp)
	return lamp

func _sign(at: Vector3, title: String, tint: Color, height: float) -> Label3D:
	var label := Label3D.new()
	label.position = at
	label.font = _bold
	label.font_size = 84
	label.pixel_size = height / 84.0
	label.outline_size = 0
	label.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	label.double_sided = false
	label.text = title
	label.modulate = tint
	_cell.add_child(label)
	return label

func _structure() -> void:
	var h := IndustrialArt.new()
	h.box(Vector3(0, -0.08, -2.22), Vector3(10.14, 0.16, 11.93), STEEL, 0, Basis.IDENTITY, DECK)
	h.box(Vector3(0, 2.96, 1.6), Vector3(4.69, 0.14, 3.47), IRON, 0, Basis.IDENTITY, DECK)
	# The rails run behind the fixed, load-bearing door jambs.
	for side: float in [-1, 1]:
		var x := 1.86 * side
		h.box(Vector3(2.26 * side, 1.46, 1.72), Vector3(0.14, 2.93, 3.16), IRON)
		h.box(Vector3(x, 1.49, 0.238), Vector3(1.11, 2.98, 0.21), INK)
		h.box(Vector3(x, 1.61, 0.355), Vector3(0.82, 2.43, 0.112), STEEL, 0.052, Basis.IDENTITY, METAL)
		h.box(Vector3(x, 0.384, 0.398), Vector3(0.81, 0.742, 0.18), IRON, 0.043)
		for rib in 7:
			h.box(Vector3(x, 0.17 + 0.071 * rib, 0.491), Vector3(0.59, 0.032, 0.024), INK, 0.009)
		h.box(Vector3(x, 1.578, 0.416), Vector3(0.79, 0.83, 0.036), ORANGE if side < 0 else IRON, 0.017)
		for y in [1.101, 2.05]:
			h.box(Vector3(x, y, 0.419), Vector3(0.77, 0.038, 0.036), ORANGE if side < 0 else IRON)
		for j in 6:
			var at := Vector3(side * (1.58 + 0.121 * (j % 3)), 0.881 + 1.42 * (j / 3), 0.417)
			h.rod(at, at + Vector3.BACK * 0.018, 0.023, INK, METAL, 6)
		h.box(Vector3(1.322 * side, 1.435, 0.155), Vector3(0.23, 2.87, 0.38), IRON, 0.04, Basis.IDENTITY, METAL)
		h.box(Vector3(1.286 * side, 1.383, 0.374), Vector3(0.209, 2.67, 0.092), INK, 0.016)
		for y in [0.43, 2.089]:
			h.box(Vector3(1.285 * side, y, 0.425), Vector3(0.115, 0.572, 0.03), ORANGE)
			for k in 4:
				h.box(Vector3(1.285 * side, y - 0.202 + k * 0.132, 0.444), Vector3(0.142, 0.054, 0.011), INK, 0, Basis(Vector3.BACK, side * 0.52))
		for y in [0.123, 0.748, 1.79, 2.42]:
			h.box(Vector3(side * 1.27, y, 0.396), Vector3(0.268, 0.081, 0.172), STEEL, 0.012, Basis.IDENTITY, METAL)
		for i in 3:
			var z := 0.86 + i * 0.856
			h.box(Vector3(side * 2.117, 1.52, z), Vector3(0.195, 2.488, 0.797), IRON, 0.055, Basis.IDENTITY, DECK)
			h.box(Vector3(side * 2.01, 2.39, z), Vector3(0.188, 0.27, 0.769), STEEL, 0.04)
			h.box(Vector3(side * 1.92, 2.39, z), Vector3(0.04, 0.083, 0.67), ICE, 0.016, Basis.IDENTITY, BULB)
		h.rod(Vector3(side * 1.418, 2.774, 0.39), Vector3(side * 1.418, 2.774, 2.87), 0.062, ORANGE, METAL, 14)
		StageArt.shadow(_cell, Vector3(x, 0, 0.47), Vector2(1.09, 0.629), 0.89)
	h.box(Vector3(0, 2.707, 0.223), Vector3(2.684, 0.451, 0.324), IRON, 0.051)
	h.box(Vector3(0, 2.557, 0.384), Vector3(2.43, 0.121, 0.209), INK, 0.026)
	h.box(Vector3(0, 2.579, 0.49), Vector3(1.95, 0.04, 0.029), ICE, 0.011, Basis.IDENTITY, BULB)
	h.box(Vector3(0, 0.034, 0.031), Vector3(4.59, 0.069, 0.302), IRON, 0.015, Basis.IDENTITY, METAL)
	h.box(Vector3(0, 0.071, 0.071), Vector3(4.59, 0.022, 0.027), STEEL, 0.005, Basis.IDENTITY, METAL)
	for j in 10:
		h.box(Vector3((j - 4.5) * 0.224, 0.006, 0.281), Vector3(0.124, 0.009, 0.08), ORANGE, 0, Basis(Vector3.UP, 0.39))
	_sign(Vector3(-1.807, 1.72, 0.44), "07", TRIM, 0.378)
	_sign(Vector3(-1.812, 1.386, 0.44), "HOLDING", TRIM, 0.093)
	# Bench with a quilted pad and side rail.
	h.box(Vector3(-1.722, 0.409, 1.813), Vector3(0.736, 0.16, 2.32), IRON, 0.043, Basis.IDENTITY, METAL)
	h.box(Vector3(-1.699, 0.558, 1.816), Vector3(0.661, 0.177, 2.217), Color("#357381"), 0.08, Basis.IDENTITY, 0.72)
	for z in [0.918, 2.64]:
		h.box(Vector3(-1.73, 0.188, z), Vector3(0.51, 0.39, 0.109), STEEL, 0.03, Basis.IDENTITY, METAL)
		h.rod(Vector3(-1.983, 0.722, z), Vector3(-1.313, 0.722, z), 0.024, STEEL)
		h.rod(Vector3(-1.313, 0.395, z), Vector3(-1.313, 0.722, z), 0.024, STEEL)
	StageArt.shadow(_cell, Vector3(-1.697, 0, 1.812), Vector2(0.712, 1.782), 0.88)
	_cell.add_child(h.instance(_paint))


func _door() -> void:
	_cell.add_child(_gate)
	_gate.name = "SlidingGate"
	var h := IndustrialArt.new()
	for side: float in [-1, 1]:
		h.box(Vector3(side * 1.17, 1.317, 0), Vector3(0.118, 2.48, 0.123), IRON, 0.025, Basis.IDENTITY, METAL)
		for i in 4:
			var x := side * (0.149 + 0.272 * i)
			h.rod(Vector3(x, 0.114, 0), Vector3(x, 2.521, 0), 0.047, STEEL, h.FRAME, 24)
			for y in [0.234, 0.704, 2.317]:
				h.rod(Vector3(x, y - 0.086, 0), Vector3(x, y + 0.086, 0), 0.065, IRON, h.FRAME, 16)
				h.hoop(Vector3(x, y + 0.066, 0), Vector3.UP, 0.065, 0.008, ORANGE if y > 1 else STEEL, METAL, 16, 6)
			var pin := Vector3(x, 0.712, 0.074)
			h.rod(pin, pin + Vector3.BACK * 0.017, 0.032, INK, METAL, 8)
	for y in [0.158, 0.715, 2.449]:
		h.box(Vector3(0, y, 0), Vector3(2.417, 0.111, 0.161), IRON, 0.016, Basis.IDENTITY, METAL)
		h.box(Vector3(0, y - 0.019, 0.081), Vector3(2.201, 0.011, 0.012), INK)
	_gate.add_child(h.instance(_paint))
	# The indicator and shackle are separate from the mechanical gate.
	# Only their emission and height change as the interlock retracts.
	h = IndustrialArt.new()
	var lights := IndustrialArt.new()
	var base := Vector3(1.224, 1.278, 0.482)
	h.box(base, Vector3(0.491, 0.814, 0.208), IRON, 0.057, Basis.IDENTITY, METAL)
	h.box(base + Vector3.BACK * 0.108, Vector3(0.41, 0.709, 0.061), INK, 0.025)
	for side in [-1, 1]:
		var p := base + Vector3(0.161 * side, 0.31, 0.14)
		h.rod(p, p + Vector3.BACK * 0.01, 0.017, STEEL, METAL, 6)
		h.box(base + Vector3(0.227 * side, 0.071, 0.034), Vector3(0.083, 0.312, 0.14), ORANGE, 0.015, Basis.IDENTITY, METAL)
	_latch_text = _sign(base + Vector3(0, -0.126, 0.142), "SEALED", RED, 0.072)
	h.box(base + Vector3(0, 0.067, 0.151), Vector3(0.206, 0.139, 0.053), STEEL, 0.009, Basis.IDENTITY, METAL)
	h.rod(base + Vector3(0, 0.077, 0.177), base + Vector3(0, 0.077, 0.183), 0.025, INK)
	h.box(base + Vector3(0, 0.044, 0.179), Vector3(0.025, 0.043, 0.009), INK)
	for i in 5:
		lights.box(base + Vector3((i - 2) * 0.06, -0.241, 0.14), Vector3(0.044, 0.048, 0.015), RED)
	h.box(Vector3(0, 2.347, 0.207), Vector3(1.41, 0.108, 0.084), INK, 0.021)
	lights.box(Vector3(0, 2.343, 0.252), Vector3(1.301, 0.041, 0.015), RED)
	_lamp.emission_enabled = true
	_lamp.emission_energy_multiplier = 1.8
	_lamp.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_cell.add_child(lights.instance(_lamp))
	_cell.add_child(h.instance(_paint))
	h = IndustrialArt.new()
	var at := base + Vector3(0, 0.154, 0.156)
	h.hoop(at, Vector3.BACK, 0.062, 0.015, TRIM, METAL, 24)
	_shackle.add_child(h.instance(_paint))
	_cell.add_child(_shackle)

func _concourse() -> void:
	var h := IndustrialArt.new()
	h.box(Vector3(0, 3.86, -4.116), Vector3(10.12, 0.213, 8.38), IRON, 0, Basis.IDENTITY, DECK)
	for s: float in [-1, 1]:
		h.box(Vector3(4.935 * s, 1.88, -4.185), Vector3(0.222, 3.795, 8.14), IRON, 0, Basis.IDENTITY, DECK)
		for i in 3:
			var z := -2.35 - i * 2.69
			var a := Vector3(2.637 * s, 2.578, z)
			var b := Vector3(1.487 * s, 3.69, z)
			h.box(Vector3(a.x, 1.336, z), Vector3(0.33, 2.69, 0.532), STEEL, 0.05, Basis.IDENTITY, METAL)
			h.box(Vector3(a.x, 0.393, z), Vector3(0.468, 0.79, 0.617), IRON, 0.046)
			h.rail(a, b, Vector2(0.354, 0.532), STEEL, METAL, 0.031)
			h.box(Vector3(a.x - s * 0.156, 1.654, z + 0.218), Vector3(0.097, 1.434, 0.148), ICE, 0.022, Basis.IDENTITY, BULB)
			h.box(a, Vector3(0.551, 0.391, 0.62), ORANGE, 0.052)
			h.rod(a + Vector3.BACK * 0.31, a + Vector3.BACK * 0.345, 0.125, INK, METAL, 8)
			h.box(Vector3(0.868 * s, 3.57, z + 0.45), Vector3(0.38, 0.226, 2.373), INK, 0.037)
			h.box(Vector3(0.868 * s, 3.45, z + 0.45), Vector3(0.262, 0.055, 2.021), ICE, 0.011, Basis.IDENTITY, BULB)
			h.box(Vector3(1.611 * s, 0.008, z + 0.41), Vector3(0.036, 0.01, 2.328), ICE, 0, Basis.IDENTITY, h.LIGHT)
			StageArt.shadow(_cell, Vector3(a.x, 0, z), Vector2(0.75, 0.77), 0.83)
		for i in 5:
			h.rod(Vector3((3.032 + 0.186 * i) * s, 3.442, -8.15), Vector3((3.032 + 0.186 * i) * s, 3.442, -0.35), 0.072, ORANGE if i == 2 else STEEL, METAL)
		for i in 4:
			var z := -1.33 - 1.876 * i
			h.box(Vector3(4.718 * s, 1.711, z), Vector3(0.234, 3.199, 1.714), STEEL, 0.047)
			h.box(Vector3(4.579 * s, 1.286, z), Vector3(0.128, 2.593, 1.371), IRON, 0.041)
			h.box(Vector3(4.49 * s, 1.57, z), Vector3(0.095, 0.419, 1.119), INK, 0.036)
			h.box(Vector3(4.437 * s, 2.748, z), Vector3(0.077, 0.065, 1.206), ICE, 0, Basis.IDENTITY, BULB)
		h.rail(Vector3(2.16 * s, 0.32, -8.0), Vector3(1.684 * s, 3.74, -8.0), Vector2(0.139, 0.14), STEEL, METAL)
	h.box(Vector3(0, 0.24, -8.23), Vector3(10.25, 0.512, 0.21), IRON, 0.063)
	for y in [0.51, 0.93]:
		h.rod(Vector3(-4.9, y, -7.83), Vector3(4.9, y, -7.83), 0.048, STEEL)
	for x in [-3.2, -1.1, 1.1, 3.2]:
		h.rod(Vector3(x, 0, -7.83), Vector3(x, 0.94, -7.83), 0.038, STEEL)
	_cell.add_child(h.instance(_paint))
	_ship = FleetArt.model("escort")
	_ship.rotation = Vector3(0, -PI * 0.5, -0.12)
	_ship.scale = Vector3.ONE * 0.52
	_cell.add_child(_ship)


func seconds_left() -> int:
	var served := clampf((elapsed - BELL) / (UNLOCK - BELL), 0, 1)
	return ceili(Voyage.JAIL_SECONDS * (1.0 - served))

func _draw() -> void:
	if not _world.is_inside_tree():
		return
	draw_texture_rect(_world.get_texture(), Rect2(Vector2.ZERO, size), false)
	draw_set_transform_matrix(_canvas)
	var left := seconds_left()
	var accent := GREEN if not left else Face.GOLD
	var title := "RELEASED" if not left else "CUSTOMS DETENTION"
	var panel := Rect2(134, 660, 1172, 121)
	draw_rect(panel, Color("#07111dee"))
	draw_rect(panel, Color("#51606d"), false, 1)
	draw_rect(Rect2(panel.position, Vector2(5, panel.size.y)), accent)
	_badge(Vector2(202, 719), accent)
	var text := title + "     /     " + _port
	var scale_px := mini(22, floori(22 * 783 / maxf(1, _bold.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 22).x)))
	draw_string(_bold, Vector2(260, 697), text, HORIZONTAL_ALIGNMENT_LEFT, 783, scale_px, accent)
	var px := 21
	while px > 15 and _font.get_multiline_string_size(_receipt, HORIZONTAL_ALIGNMENT_LEFT, 783, px).y > 59:
		px -= 1
	draw_multiline_string(_font, Vector2(260, 732), _receipt, HORIZONTAL_ALIGNMENT_LEFT, 783, px, -1, Face.PAPER)
	draw_line(Vector2(1068, 679), Vector2(1068, 762), Face.LINE, 2)
	draw_string(_bold, Vector2(1088, 693), "TIME LEFT", HORIZONTAL_ALIGNMENT_CENTER, 196, 16, Face.SECONDARY)
	draw_string(_bold, Vector2(1088, 741), "%02d:%02d" % [left / 60, left % 60], HORIZONTAL_ALIGNMENT_CENTER, 196, 43, accent)
	draw_rect(Rect2(1108, 755, 156, 4), Face.LINE)
	draw_rect(Rect2(1108, 755, 156 * (1 - float(left) / Voyage.JAIL_SECONDS), 4), accent)
	if not caption.is_empty() and BELL <= elapsed and elapsed < 3.0:
		var w := _font.get_string_size(caption, HORIZONTAL_ALIGNMENT_LEFT, -1, 26).x + 46
		draw_rect(Rect2(720 - w / 2, 584, w, 49), Color("#06111ce5"))
		draw_string(_font, Vector2(720 - w / 2, 618), caption, HORIZONTAL_ALIGNMENT_CENTER, w, 26, Face.PAPER)
	draw_set_transform_matrix(Transform2D.IDENTITY)
	var veil := 1.0 - smoothstep(0, 0.20, elapsed) + smoothstep(DURATION - 0.24, DURATION, elapsed)
	if veil > 0.0:
		draw_rect(Rect2(Vector2.ZERO, size), Color(Color("#040910"), veil))

func _badge(at: Vector2, ink: Color) -> void:
	var shield := PackedVector2Array()
	for p in [Vector2(-32, -28), Vector2(0, -36), Vector2(32, -28), Vector2(29, 9),
			Vector2(22, 22), Vector2(0, 36), Vector2(-22, 22), Vector2(-29, 9), Vector2(-32, -28)]:
		shield.append(at + p)
	draw_polyline(shield, ink, 2.5, true)
	if elapsed < UNLOCK:
		for i in [-1, 0, 1]:
			draw_rect(Rect2(at + Vector2(i * 12 - 3, -17), Vector2(6, 33 - absi(i) * 7)), ink)
	else:
		draw_polyline(PackedVector2Array([at + Vector2(-17, -4), at + Vector2(-4, 9), at + Vector2(17, -14)]), ink, 5, true)
