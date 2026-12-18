extends Node3D
## A self-contained survey flight. The private 3D world keeps the hangar
## camera, lights and physics out of the landing zone and vice versa.

signal checkpoint(state: Dictionary)
signal returned(state: Dictionary)
signal exit_requested(state: Dictionary)
signal cargo_requested()
signal camera_changed(chase_camera: bool)

const Sites := preload("res://scripts/planet_sites.gd")
const Basin := preload("res://scripts/planet_basin.gd")
const Outpost := preload("res://scripts/planet_outpost.gd")
const Instruments := preload("res://scripts/planet_instruments.gd")
const Keys := preload("res://scripts/pilot_bindings.gd")
const Operation := preload("res://scripts/planet_operation.gd")
const USE_RADIUS := 77.0
const LAND_SPEED := 48.0
const HOVER := Sites.MIN_ALTITUDE
const ACTIONS := ["pause", "surface_use", "next_waypoint", "throttle_up", "throttle_down",
	"autopilot", "cargo_hold", "camera_view", "primary", "secondary"]

var planet: Dictionary
var target_site := -1
var fitted := false
var basin := Basin.new()
var pads: Array[Outpost] = []
var camera := Camera3D.new()
var chase_camera := false
var cockpit := Control.new()
var panel := Instruments.new()
var sound := SynthAudio.new()
var scene := SubViewport.new()
var hull: Node3D
var gear: Node3D
var exhaust: Node3D
var shadow: MeshInstance3D
var operation: Operation

var mode := "flight"
var selected := 0
var position_xz := Vector2.ZERO
var yaw := 0.0
var speed := 0.0
var throttle := 0.0
var altitude := 76.0
var autopilot := false
var foot := Outpost.HATCH
var foot_yaw := 0.0
var look := 0.0
var prepared := 0
var surveyed := 0
var completed_site := -1
var elapsed := 0.0
var modal := ""
var dialog_focus := ""
var message := ""
var transition := 0.0
var _transition_start: Transform3D
var _ship_y := 0.0
var _bank := 0.0
var _pitch := 0.0
var _chase := 14.0
var _stride := 0.0
var _hold_time := 0.0
var _message_time := 0.0
var _save_time := 0.0
var _last_save: Dictionary
var _ready_to_fly := false
var _fire := false

static func site_name(world: Dictionary, index: int) -> String:
	return Sites.site_name(world, index)

static func task_name(index: int) -> String:
	return Sites.task_name(index)

static func valid_state(data: Dictionary) -> bool:
	return Sites.valid_state(data)

func setup(world: Dictionary, state: Dictionary, target: int, ship: String, owns_autopilot: bool,
		primary_level := 0, chase := false, skin := {}, orders := {}, prior_surveys := 0) -> void:
	planet = world.duplicate()
	target_site = target if target >= 0 and target < Sites.SITES.size() else -1
	fitted = owns_autopilot
	chase_camera = chase
	scene.own_world_3d = true
	scene.gui_disable_input = true
	VectorArt.configure_viewport(scene, VectorArt.graphics_quality)
	add_child(scene)
	scene.add_child(basin)
	basin.build(planet)
	camera.fov = 68.0
	camera.near = 0.12
	camera.far = 3600
	scene.add_child(camera)
	camera.make_current()
	var box := _fit_hull(ship, primary_level)
	for i in basin.pads.size():
		var pad := Outpost.new()
		var at := basin.pads[i]
		pad.heading = Vector2.UP.angle_to(at)
		pad.rotation.y = -pad.heading
		pad.position = Vector3(at.x, basin.decks[i], at.y)
		pad.build(planet, i, maxf(box.size.x, box.size.z) * 0.5 + 0.47)
		basin.add_child(pad)
		pads.append(pad)
	add_child(sound)
	var layer := CanvasLayer.new()
	layer.layer = 3
	add_child(layer)
	var screen := TextureRect.new()
	screen.texture = scene.get_texture()
	screen.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	screen.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(screen)
	screen.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	layer.add_child(cockpit)
	_fit_cockpit(ship, primary_level, skin)
	panel.game = self
	layer.add_child(panel)
	get_viewport().size_changed.connect(_resize)
	_resize()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var military: bool = orders.get("kind") in ["recon", "strike"] and target_site in [0, 1, 2]
	if not Sites.valid_state(state) or (not state.is_empty() and military != (not state.operation.is_empty())):
		state = {}
	_restore(state, 0 if military else prior_surveys)
	_ready_to_fly = true
	_pose()
	if military:
		selected = target_site
		operation = Operation.new()
		scene.add_child(operation)
		operation.build(self, orders, state.get("operation", {}), primary_level)
		if operation.launch or operation.complete():
			autopilot = false
	_last_save = state.duplicate()

func _resize() -> void:
	var size := Vector2i(get_viewport().get_texture().get_size())
	if size.x > 0 and size.y > 0:
		scene.size = size

func _fit_cockpit(ship: String, primary: int, skin: Dictionary) -> void:
	cockpit.mouse_filter = Control.MOUSE_FILTER_IGNORE
	cockpit.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	if skin.is_empty():
		skin = {"deck": load("res://assets/cockpits/foredecks/%s.png" % ship),
			"frame": load("res://assets/cockpits/%s.png" % ship)}
	for texture: Texture2D in [skin.deck, GunAppearance.texture_for(skin.frame, primary)]:
		var frame := TextureRect.new()
		frame.texture = texture
		frame.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		frame.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
		cockpit.add_child(frame)
		frame.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		if texture != skin.deck and skin.has("trim"):
			var paint := ShaderMaterial.new()
			paint.shader = preload("res://shaders/cockpit_livery.gdshader")
			paint.set_shader_parameter("enamel", skin.enamel)
			paint.set_shader_parameter("stripe", skin.stripe)
			paint.set_shader_parameter("trim_tex", skin.trim)
			frame.material = paint

func _fit_hull(ship: String, primary: int) -> AABB:
	hull = FrontierArt.player_ship(ship, primary)
	scene.add_child(hull)
	FleetArt.set_pristine(hull)
	var box := FleetArt.mesh_for(ship).get_aabb()
	var struts := FleetArt.mesh_for("landing_gear", "ground").get_aabb()
	gear = StageArt.landing_gear(hull, ship, minf(1.0, 0.75 * box.size.x / struts.size.x))
	shadow = StageArt.shadow(basin, Vector3.ZERO, Vector2(box.size.x, box.size.z) * 0.83, 0.71)
	for part: MeshInstance3D in hull.find_children("*", "MeshInstance3D", true, false):
		part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	exhaust = StationHangar.engine_streams(ship, 5.4)
	hull.add_child(exhaust)
	_chase = maxf(15.0, maxf(box.size.x, box.size.z) * 2.14)
	return box

func snapshot() -> Dictionary:
	# A transition is committed once, at the start of the manoeuvre. A
	# saved descent resumes safely on its skids, never part-way through rock.
	var data := {"mode": mode, "selected": selected, "auto": autopilot,
		"x": position_xz.x, "z": position_xz.y, "yaw": yaw, "altitude": altitude,
		"speed": speed, "throttle": throttle, "walk_x": foot.x, "walk_z": foot.y,
		"walk_yaw": foot_yaw, "look": look, "prepared": prepared, "surveyed": surveyed,
		"completed_site": completed_site, "operation": operation.snapshot() if operation else {}}
	if mode == "flight":
		data.flight_pose = [_ship_y, _pitch, _bank]
	return data

func _restore(data: Dictionary, prior_surveys: int) -> void:
	# An old survey stays on the map, but a new job at that pad needs fresh
	# work. Only a checkpoint from this outing can complete the contract.
	surveyed = prior_surveys & ((1 << pads.size()) - 1)
	if target_site >= 0:
		surveyed &= ~(1 << target_site)
	prepared = surveyed
	selected = maxi(0, target_site)
	if target_site < 0:
		for i in pads.size():
			if not has_stage(surveyed, i):
				selected = i
				break
	yaw = pads[selected].heading
	if not data.is_empty():
		mode = data.mode
		selected = int(data.selected)
		autopilot = fitted and data.auto
		position_xz = Vector2(data.x, data.z)
		yaw = data.yaw
		altitude = maxf(HOVER, data.altitude)
		speed = data.speed
		throttle = data.throttle
		foot = Vector2(data.walk_x, data.walk_z)
		foot_yaw = data.walk_yaw
		look = data.look
		prepared |= int(data.prepared)
		surveyed |= int(data.surveyed)
		if int(data.completed_site) == target_site:
			completed_site = target_site
		elif target_site >= 0 and has_stage(surveyed, target_site):
			# A survey with no matching contract report cannot lock the
			# astronaut out of the two on-foot interactions.
			surveyed &= ~(1 << target_site)
			prepared &= ~(1 << target_site)
		if mode != "flight":
			position_xz = basin.pads[selected]
			yaw = pads[selected].heading
			foot = pads[selected].walk_step(foot)
	var ground := basin.floor_height(position_xz)
	_ship_y = ground + altitude
	if data.has("flight_pose"):
		_ship_y = maxf(ground + HOVER, data.flight_pose[0])
		_pitch = data.flight_pose[1]
		_bank = data.flight_pose[2]

func _checkpoint() -> void:
	if operation and operation.failed:
		return
	var data := snapshot()
	# Time on the surface advances board deadlines even while hovering or
	# standing still, so an unchanged pose can still require a checkpoint.
	var time_passed := _save_time > 0
	_save_time = 0.0
	if time_passed or data != _last_save:
		_last_save = data.duplicate()
		checkpoint.emit(data)

func _notification(what: int) -> void:
	if _ready_to_fly and is_physics_processing() and what in [NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_WM_CLOSE_REQUEST]:
		if modal.is_empty() and not (operation and operation.failed):
			_open("pause")

func _input(event: InputEvent) -> void:
	if not _ready_to_fly or modal in ["cargo", "leaving"]:
		return
	if panel.handle_pointer(event):
		get_viewport().set_input_as_handled()
		return
	if event is InputEventKey or event is InputEventAction or event is InputEventMouseButton:
		if operation and event.is_action_released("primary"):
			_fire = false
		if not modal.is_empty():
			_dialog_input(event)
			get_viewport().set_input_as_handled()
			return
		for id in ACTIONS:
			if InputMap.has_action(id) and event.is_action_pressed(id):
				if operation and id == "primary" and modal.is_empty():
					_fire = true
				command(id)
				get_viewport().set_input_as_handled()
				return

func can_leave() -> bool:
	return mode != "walk" and transition <= 0.0 and (not operation or operation.can_leave())

func _dialog_input(event: InputEvent) -> void:
	if event.is_action_pressed("pause"):
		command("pause")
		return
	var fallback := Keys.allow_ui_fallback(event)
	var up := event.is_action_pressed("strafe_up") or (fallback and event.is_action_pressed("ui_up"))
	var down := event.is_action_pressed("strafe_down") or (fallback and event.is_action_pressed("ui_down"))
	if up or down:
		var choices := ["pause", "confirm"] if modal == "orbit" else ["pause", "orbit", "title"]
		if not can_leave():
			choices.erase("orbit")
		dialog_focus = choices[posmod(choices.find(dialog_focus) + (-1 if up else 1), choices.size())]
		panel.queue_redraw()
	elif event.is_action_pressed("surface_use") or event.is_action_pressed("secondary") or (fallback and event.is_action_pressed("ui_accept")):
		command(dialog_focus)

func _open(id: String) -> void:
	modal = id
	dialog_focus = "confirm" if id == "orbit" else "pause"
	_fire = false
	panel.release_controls()
	sound.pause_sounds(true)
	_checkpoint()
	panel.queue_redraw()

func resume_cockpit() -> void:
	modal = ""
	dialog_focus = ""
	sound.pause_sounds(false)
	panel.queue_redraw()

func command(id: String) -> void:
	if modal in ["cargo", "leaving"] or (operation and operation.failed):
		return
	if id == "pause":
		if modal.is_empty():
			_open("pause")
		else:
			resume_cockpit()
		return
	if id == "orbit" and mode != "walk" and transition <= 0:
		if operation and not operation.can_leave():
			_hint("Leave the %d m defense perimeter first." % int(Operation.PERIMETER))
			return
		_open("orbit")
		return
	if not modal.is_empty():
		if id == "confirm" and modal == "orbit" and mode != "walk":
			modal = "leaving"
			returned.emit(snapshot())
		elif id == "title" and modal == "pause":
			modal = "leaving"
			exit_requested.emit(snapshot())
		return
	if transition > 0:
		return
	if operation:
		match id:
			"primary":
				operation.fire()
				return
			"secondary":
				operation.release()
				return
			"surface_use", "next_waypoint":
				_hint("Restricted airspace. No civilian landings.")
				return
			"autopilot":
				if operation.launch or operation.complete():
					_hint("Fly clear of the restricted airspace.")
					return
	match id:
		"secondary": command("orbit")
		"surface_use": _use()
		"camera_view":
			if mode != "walk":
				chase_camera = not chase_camera
				_pose()
				camera_changed.emit(chase_camera)
		"next_waypoint":
			if mode == "flight":
				selected = (selected + 1) % pads.size()
			elif mode == "walk":
				foot_yaw = Vector2.UP.angle_to(walk_goal() - foot)
				look = 0.0
			sound.play_cue("radar_ping")
		"throttle_up", "throttle_down":
			if mode == "landed" and id == "throttle_up":
				_lift()
			elif mode == "flight":
				autopilot = false
				throttle = clampf(throttle + (12 if id == "throttle_up" else -12), 0.0, Sites.MAX_SPEED)
				_hold_time = 0.0
		"autopilot":
			if mode == "flight":
				if fitted:
					autopilot = not autopilot
					sound.play_cue("avionics_switch")
				else:
					_hint("Purchase autopilot at a station first.")
		"cargo_hold":
			if mode != "walk" and cargo_requested.has_connections():
				_open("cargo")
				cargo_requested.emit()

func _hint(text: String) -> void:
	message = text
	_message_time = 3.0

func has_stage(mask: int, index: int) -> bool:
	return (mask & (1 << index)) != 0

func walk_goal() -> Vector2:
	if has_stage(surveyed, selected):
		return Vector2.ZERO
	return pads[selected].endpoint if has_stage(prepared, selected) else Outpost.START

func near_pad() -> int:
	for i in pads.size():
		if position_xz.distance_to(basin.pads[i]) <= USE_RADIUS:
			return i
	return -1

func _use() -> void:
	if mode == "flight":
		var pad := near_pad()
		if pad < 0:
			_hint("Fly within %d m of a landing pad." % int(USE_RADIUS))
		elif speed > LAND_SPEED:
			_hint("Slow to %d m/s or less to land." % int(LAND_SPEED))
		else:
			_land(pad)
		return
	if mode == "landed":
		mode = "walk"
		foot = Outpost.HATCH
		foot_yaw = 0.0
		look = 0.0
		_stride = 0.0
		sound.play_cue("docking_latch")
	elif foot.length() < 8.4:
		mode = "landed"
		sound.play_cue("docking_latch")
	elif foot.distance_to(walk_goal()) <= Outpost.REACH and not has_stage(surveyed, selected):
		var flag := 1 << selected
		if not has_stage(prepared, selected):
			prepared |= flag
			sound.play_cue("avionics_switch")
		else:
			surveyed |= flag
			sound.play_cue("patrol_complete")
			if target_site == selected:
				completed_site = selected
				_hint("Contract objective complete. Board your ship.")
			else:
				_hint("Site survey logged. Return to the landing pad.")
	else:
		_hint("Move closer to the marked equipment or your ship.")
		return
	_checkpoint()

func _land(index: int) -> void:
	selected = index
	_transition_start = hull.transform
	transition = 3.8
	mode = "landed"
	autopilot = false
	position_xz = basin.pads[index]
	yaw = pads[index].heading
	speed = 0.0
	throttle = 0.0
	_bank = 0.0
	_pitch = 0.0
	sound.play_cue("planet_descent")
	_checkpoint()

func _lift() -> void:
	mode = "flight"
	altitude = 52.0
	_ship_y = basin.decks[selected] + altitude
	_transition_start = hull.transform
	transition = 2.2
	sound.play_cue("ascent")
	_checkpoint()

func _physics_process(delta: float) -> void:
	if not _ready_to_fly or not modal.is_empty():
		return
	var stick := Input.get_vector("strafe_left", "strafe_right", "strafe_up", "strafe_down")
	var power := Input.get_axis("throttle_down", "throttle_up")
	advance(delta, (stick + panel.stick).limit_length(), clampf(power + panel.power, -1, 1))

func advance(delta: float, stick: Vector2, power: float) -> void:
	if not modal.is_empty():
		return
	if operation and operation.failed:
		operation.advance(delta, false)
		return
	elapsed += delta
	_save_time += delta
	_message_time -= delta
	if _message_time < 0:
		message = ""
	if transition > 0.0:
		transition = maxf(0.0, transition - delta)
		if transition == 0 and mode == "landed":
			sound.play_cue("docking_latch")
	elif mode == "flight":
		_fly(delta, stick, power)
	elif mode == "walk":
		foot_yaw = wrapf(foot_yaw + stick.x * delta * 2.32, -PI, PI)
		var stride := Vector2.UP.rotated(foot_yaw) * (-stick.y * delta * 5.2)
		var next := pads[selected].walk_step(foot + stride)
		_stride += next.distance_to(foot)
		foot = next
		if foot.length() >= Sites.WALK_LIMIT - 0.01:
			_hint("Suit tether limit. Stay near the landing pad.")
	_pose()
	if operation:
		operation.advance(delta, _fire or panel.firing)
	if _save_time >= (4 if operation else 12):
		_checkpoint()

func steer(drag: Vector2) -> void:
	if not modal.is_empty() or transition > 0.0:
		return
	if mode == "flight":
		yaw = wrapf(yaw + drag.x, -PI, PI)
		altitude = clampf(altitude - drag.y * 73.0, HOVER, Sites.MAX_ALTITUDE)
		autopilot = false
	elif mode == "walk":
		foot_yaw = wrapf(foot_yaw + drag.x, -PI, PI)
		look = clampf(look - drag.y, -Sites.MAX_LOOK, Sites.MAX_LOOK)

func _fly(delta: float, stick: Vector2, power: float) -> void:
	if stick.length() > 0.1 or absf(power) > 0.05:
		autopilot = false
	var turn := stick.x
	if autopilot:
		var offset := basin.pads[selected] - position_xz
		var error := angle_difference(yaw, Vector2.UP.angle_to(offset))
		turn = clampf(error * 4.6, -1, 1)
		throttle = minf(Sites.MAX_SPEED, offset.length() * 0.79) * clampf(cos(error) * 1.8 - 0.8, 0, 1)
		altitude = move_toward(altitude, 49.0, 28.0 * delta)
		if offset.length() <= 10 and speed < 10:
			autopilot = false
			throttle = 0.0
			_hint(operation.objective() if operation else "Approach complete. Landing pad in range.")
	else:
		_hold_time = _hold_time + delta if power != 0 else 0.0
		if _hold_time > 0.25:
			throttle = clampf(throttle + power * 46 * delta, 0.0, Sites.MAX_SPEED)
		altitude = clampf(altitude - stick.y * 38.0 * delta, HOVER, Sites.MAX_ALTITUDE)
	yaw = wrapf(yaw + turn * delta * 1.62, -PI, PI)
	var heading := Vector2.UP.rotated(yaw)
	speed = move_toward(speed, throttle, delta * (28.0 if speed < throttle else 52.0))
	position_xz += heading * speed * delta
	if position_xz.length() > Sites.LIMIT:
		position_xz = position_xz.limit_length(Sites.LIMIT)
		speed = 0.0
		throttle = 0.0
		_hint("Survey boundary. Turn toward a landing pad.")
	# Short look-ahead lets the hover jets crest a ridge before the nose
	# passes over it. The lower bound also clears the outer rim of a base.
	var ground := basin.floor_height(position_xz)
	var next := basin.floor_height(position_xz + heading * speed * 0.36)
	var desired := maxf(ground, next) + altitude
	_ship_y = maxf(ground + HOVER, move_toward(_ship_y, desired, 62.0 * delta))
	_bank = lerpf(_bank, -turn * 0.54 * speed / Sites.MAX_SPEED, 1.0 - exp(-4.0 * delta))
	_pitch = lerpf(_pitch, clampf((desired - _ship_y) / 42.0 - stick.y * 0.18, -0.29, 0.29), 1.0 - exp(-5.0 * delta))

func _pose() -> void:
	var pad := pads[selected]
	var deck := pad.position.y + Outpost.DECK
	var skids := float(gear.get_meta("height"))
	var ground_y := deck + skids
	var flying := mode == "flight"
	var center := Vector3(position_xz.x, _ship_y if flying else ground_y, position_xz.y)
	var attitude := Basis.from_euler(Vector3(_pitch, -yaw, _bank))
	var parked := 0.0 if flying else 1.0
	if transition > 0:
		var fraction := 1.0 - transition / (2.2 if flying else 3.8)
		var blend := smoothstep(0.0, 1.0, fraction)
		parked = 1.0 - blend if flying else blend
		attitude = _transition_start.basis.slerp(attitude, blend)
		# Translate at safe altitude before lowering the ship into the pad.
		center = _transition_start.origin.lerp(center, smoothstep(0, 0.56, fraction))
		var touch := _ship_y if flying else ground_y
		var height := _transition_start.origin.y
		center.y = lerpf(height, touch, blend) if flying else lerpf(
			lerpf(height, maxf(height, deck + HOVER), smoothstep(0, 0.25, fraction)),
			touch, smoothstep(0.46, 1.0, fraction))
	hull.transform = Transform3D(attitude, center)
	var clearance := maxf(0.0, center.y - ground_y)
	StageArt.gear_extension(gear, smoothstep(0.24, 0.82, parked), clearance)
	shadow.visible = parked > 0.8 and clearance < 6.0
	shadow.position = pad.position + Vector3.UP * (Outpost.DECK + 0.045)
	shadow.rotation.y = -pad.heading
	exhaust.visible = parked < 0.98
	if exhaust.visible:
		StationHangar.set_exhaust(exhaust, (0.24 + speed * 0.011) * (1.0 - parked), elapsed)
	hull.get_child(0).set_instance_shader_parameter("parked", not exhaust.visible)
	sound.update_engine("engine_surface" if exhaust.visible else "", speed)
	cockpit.visible = mode != "walk" and not chase_camera
	hull.visible = not cockpit.visible
	if cockpit.visible:
		camera.position = center + Vector3.UP * 1.24 - attitude.z
		var roll := 0.0 if VectorArt.graphics_quality == 0 else _bank * 0.55
		var elevation := -0.12 + _pitch * 0.37 if flying else -0.05
		camera.rotation = Vector3(elevation, attitude.get_euler().y, roll)
	elif mode == "walk":
		var bounce := 0.0 if VectorArt.graphics_quality == 0 else 0.039 * sin(_stride * 3.3)
		var step := Outpost.DECK * (1.0 - smoothstep(11.4, 11.9, foot.length()))
		camera.position = pad.local_point(foot, 1.74 + step + bounce)
		camera.rotation = Vector3(look, -pad.heading - foot_yaw, 0)
	else:
		var heading := -attitude.z
		var facing := Basis.looking_at(Vector3(heading.x, 0, heading.z))
		camera.position = center + facing * Vector3(_chase * 0.74 * parked, _chase * lerpf(0.41, 0.52, parked), _chase)
		camera.position.y = maxf(camera.position.y, basin.floor_height(Vector2(camera.position.x, camera.position.z)) + 4.0)
		var focus := center + facing * Vector3(0.0, _chase * (0.114 - 0.074 * parked), -_chase * (0.43 - 0.4 * parked))
		camera.look_at(focus)
	basin.advance(elapsed)
	for i in pads.size():
		pads[i].advance(elapsed, has_stage(prepared, i), has_stage(surveyed, i))
	panel.queue_redraw()
