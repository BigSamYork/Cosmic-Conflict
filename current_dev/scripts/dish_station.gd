extends Control
## Work one shift at the cantina sink. The station commits pay and the
## simulated time once, when this overlay reports that the player left.

signal finished(credits: int)
signal pause_requested
signal checkpoint(state: Dictionary)

const Wash := preload("res://scripts/dish_wash.gd")
const Room := preload("res://scripts/dish_room.gd")
const Sound := preload("res://scripts/dish_audio.gd")
const Keys := preload("res://scripts/pilot_bindings.gd")
const Touch := preload("res://scripts/android_flight_controls.gd")
const House := preload("res://scripts/cantina_house.gd")
const ThemeKit := preload("res://scripts/flight_console_theme.gd")
var house: House
var conductor_portrait: Texture2D
var visitor_portraits: Dictionary[int, Texture2D] = {}
const PORTRAITS := [Rect2(94,111,260,211),Rect2(603,110,256,211),Rect2(1102,161,260,211),Rect2(1620,133,258,211)]
const GOLD := Color("#ffcb7c")
const ICE := Color("#82e5df")
const PALE := Color("#eaf3f5")
const DIM := Color("#a6bcc4")
const HOT := Color("#ff896d")
const BED := Color("#0d1a23f5")
const DARK := Color("#07111a")
const LINE := Color("#40525a")
const FRAME := Vector2(1920,1080)
const EXIT := Rect2(39,956,254,79)

var job: Wash
var room := Room.new()
var sound := Sound.new()
var scene := SubViewport.new()
var _canvas := Transform2D.IDENTITY
var _bold := ThemeKit.typeface(0.75)
var _font := ThemeDB.fallback_font
var _finger := -1
var _down := false
var _key := false
var _touch := OS.has_feature("mobile")
var _keyboard := false
var _cursor := Vector2.INF
var _sent := false
var _leave_after := 2.4
var _feedback := ""
var _feedback_role := 0
var _requested := false
var _warned := false
var _impatient := false
var _notice := 0.0
var _age := 0.0
var _saved_at := 0.0
var _waiting := false
var _suspended := false

func setup(_kind: String, seed_value: int, state := {}, sector := "", seating_draw := 0, station_key := 0) -> void:
	house = House.new(sector, seating_draw, station_key)
	visitor_portraits.clear()
	for role in house.names.size():
		var id := house.traveller(role)
		var portrait_path := "res://assets/voyagers/v%02d_contact.webp" % id
		if id and ResourceLoader.exists(portrait_path):
			visitor_portraits[role] = load(portrait_path)
	if house.android_slot >= 0:
		conductor_portrait = load("res://assets/frontier/%s/ilex.webp" % sector)
	job = Wash.new(seed_value,state)
	_waiting = not state.is_empty() and job.stage != Wash.DONE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	scene.own_world_3d = true
	scene.gui_disable_input = true
	# Draw the sink on the first frame, before the canvas samples it.
	scene.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	VectorArt.configure_viewport(scene,VectorArt.graphics_quality)
	if VectorArt.graphics_quality > 0:
		scene.scaling_3d_scale = 1.0
	add_child(scene)
	_resize()
	resized.connect(_resize)
	get_viewport().size_changed.connect(_resize)
	scene.add_child(room)
	room.build(job)
	add_child(sound)
	sound.open_sink(job, _waiting)
	_requested = _waiting and job.stage != Wash.PICK
	_warned = _waiting and job.wear > 0.58
	_impatient = _waiting and job.stage == Wash.SCRUB and job.stage_time > 14.0
	_saved_at = job.elapsed
	if state.is_empty():
		_checkpoint()
	queue_redraw()

func _resize() -> void:
	var safe := Touch.safe_bounds(get_viewport(),size)
	var factor := minf(safe.size.x / FRAME.x, safe.size.y / FRAME.y)
	_canvas = Transform2D(Vector2.RIGHT * factor,Vector2.DOWN * factor,safe.get_center()-FRAME*factor*0.5)
	var pixels := Vector2(get_viewport().get_texture().get_size())
	var limit := 1280.0 if VectorArt.graphics_quality == 0 else 1920.0
	if pixels.x > 0 and pixels.y > 0:
		scene.size = Vector2i(pixels * minf(1.0,limit/pixels.x))
	queue_redraw()

func elapsed_seconds() -> float:
	return job.elapsed

func snapshot() -> Dictionary:
	return job.snapshot()

func _checkpoint() -> void:
	if _sent:
		return
	_saved_at = job.elapsed
	checkpoint.emit(snapshot())

func _take_or_stack() -> void:
	var old := job.stage
	job.take_or_stack()
	if old != job.stage:
		_checkpoint()

func _resume() -> void:
	_waiting = false
	sound.pause(false)
	queue_redraw()

func _finish() -> void:
	if _sent:
		return
	_sent = true
	sound.stop()
	finished.emit(job.pay())

func _notice_guest(line: String, duration := 1.7) -> void:
	_feedback_role = job.patron
	_feedback = line
	_notice = duration

func _remark(event: String, role: int) -> void:
	var duration := sound.say(event, role, 0., 0., house.voice_bank(role))
	_notice_guest(sound.last_caption, maxf(1.6,duration + 0.18))
	_feedback_role = role
	if event == "clean":
		_feedback += "   +2 CR"

func _waiting_guest() -> void:
	if _notice > 0 or sound.speaking:
		return
	if not _requested and _age > 0.45 and job.stage in [Wash.PICK,Wash.LIFT,Wash.SCRUB]:
		_requested = true
		_remark("request",job.patron)
	elif job.stage == Wash.SCRUB:
		if job.wear > 0.58 and not _warned:
			_warned = true
			_remark("glaze",job.patron)
		elif job.stage_time > 14.0 and not _impatient:
			_impatient = true
			_remark("slow",job.patron)

func _process(delta: float) -> void:
	if _sent or _suspended or job == null:
		return
	var axis := Input.get_vector("strafe_left","strafe_right","strafe_up","strafe_down")
	if axis.is_zero_approx():
		axis = Input.get_vector("ui_left","ui_right","ui_up","ui_down")
		# Ignore remapped arrows without disabling a gamepad's D-pad.
		var horizontal := KEY_LEFT if axis.x < 0 else KEY_RIGHT
		var vertical := KEY_UP if axis.y < 0 else KEY_DOWN
		if not Keys.spare(horizontal) and Input.is_physical_key_pressed(horizontal):
			axis.x = 0
		if not Keys.spare(vertical) and Input.is_physical_key_pressed(vertical):
			axis.y = 0
	advance(delta,axis)

func advance(delta: float, axis := Vector2.ZERO) -> void:
	if _sent or _waiting or _suspended:
		return
	_age += delta
	if not axis.is_zero_approx():
		_keyboard = true
		_touch = false
	_notice = maxf(0,_notice-delta)
	var old_stage := job.stage
	var old_strikes := job.strikes
	var old_count := job.completed
	var old_patron := job.patron
	if old_stage == Wash.DONE:
		_leave_after -= delta
		if _leave_after <= 0 and _notice <= 0:
			_finish()
			return
	job.advance(delta,axis,_key)
	if job.stage != old_stage:
		_down = false
		_key = false
	if job.strikes > old_strikes:
		sound.effect("scratch",-9.0)
		_remark("scratch",old_patron)
	elif job.completed > old_count:
		_remark("clean",old_patron)
		_requested = false
		_warned = false
		_impatient = false
	elif job.stage == Wash.RINSE and old_stage != Wash.RINSE:
		_remark("rinse",job.patron)
	else:
		_waiting_guest()
	room.advance(delta)
	sound.advance(delta, job)
	if job.stage != old_stage or job.strikes != old_strikes or job.completed != old_count or job.elapsed - _saved_at >= 5.0:
		_checkpoint()
	queue_redraw()

func _input(event: InputEvent) -> void:
	if _sent or _suspended or job == null or not is_visible_in_tree():
		return
	if event is InputEventKey or event is InputEventAction or event is InputEventJoypadButton:
		get_viewport().set_input_as_handled()
		if Keys.menu_cancel(event):
			pause_requested.emit()
			return
		for action in ["primary","secondary","ui_accept"]:
			if action == "ui_accept" and not Keys.allow_ui_fallback(event):
				continue
			if event.is_action_pressed(action):
				_keyboard = true
				_touch = false
				if _waiting:
					_resume()
				elif job.stage == Wash.DONE:
					_finish()
				elif job.stage == Wash.SCRUB:
					_key = true
				else:
					_take_or_stack()
				break
			if event.is_action_released(action):
				_key = false
		return
	if event is InputEventScreenTouch:
		_touch = true
		_keyboard = false
		if event.pressed and _finger < 0:
			_finger = event.index
		if _finger == event.index:
			_pointer(event.position,event.pressed)
			if not event.pressed:
				_finger = -1
	elif event is InputEventScreenDrag:
		if _finger == event.index:
			_move(event.position)
	elif event is InputEventMouseButton:
		if event.device != InputEvent.DEVICE_ID_EMULATION and _finger < 0:
			_keyboard = false
			_touch = false
			if event.button_index == MOUSE_BUTTON_LEFT:
				_pointer(event.position,event.pressed)
			elif event.is_action_pressed("pause"):
				pause_requested.emit()
	elif event is InputEventMouseMotion:
		if _finger < 0 and event.device != InputEvent.DEVICE_ID_EMULATION:
			_keyboard = false
			_touch = false
			_move(event.position)
	else:
		return
	get_viewport().set_input_as_handled()

func _notification(what: int) -> void:
	if not job or _sent:
		return
	if what in [NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_WM_CLOSE_REQUEST, NOTIFICATION_DISABLED]:
		_suspended = true
		_key = false
		_down = false
		_finger = -1
		job.release()
		_waiting = job.stage != Wash.DONE
		sound.pause(true)
		_checkpoint()
		queue_redraw()
	elif _suspended and can_process() and what in [NOTIFICATION_APPLICATION_FOCUS_IN, NOTIFICATION_APPLICATION_RESUMED, NOTIFICATION_ENABLED]:
		_suspended = false
		sound.pause(_waiting)

func _plate_point(screen: Vector2) -> Vector2:
	return room.project(screen / size * Vector2(scene.size),room.plates[job.completed].transform)

func _pointer(screen: Vector2, pressed: bool) -> void:
	_cursor = _canvas.affine_inverse() * screen
	if not pressed:
		_down = false
		job.release()
		return
	if EXIT.has_point(_cursor):
		pause_requested.emit()
		return
	if job.stage == Wash.DONE:
		_finish()
		return
	if _waiting:
		_resume()
		return
	if job.stage in [Wash.PICK,Wash.STACK]:
		var clean := job.stage == Wash.STACK
		var rack := Transform3D(Basis.IDENTITY,room.stack_point(clean))
		var at := room.project(screen / size * Vector2(scene.size),rack)
		if at.length() < 0.20 or _tag(clean).has_point(_cursor):
			_take_or_stack()
		elif not sound.speaking:
			_notice_guest("Clean plates on the right." if clean else "Take the top plate on the left.")
	elif job.stage == Wash.SCRUB:
		var at := _plate_point(screen)
		_down = at.length() < 0.18
		if _down:
			job.point(at,true,false)

func _move(screen: Vector2) -> void:
	_cursor = _canvas.affine_inverse() * screen
	if not _waiting and job.stage == Wash.SCRUB:
		var at := _plate_point(screen)
		if at.is_finite():
			job.point(at,_down,true)

func _label(line: String, at: Vector2, px: int, tint := PALE, width := 0.0, centered := false, bold := false) -> void:
	var face := _bold if bold else _font
	var used := face.get_string_size(line,HORIZONTAL_ALIGNMENT_LEFT,-1,px).x
	if width > 0 and used > width:
		px = maxi(12,floori(px * width / used))
	var origin := at + Vector2(-width * 0.5 if centered else 0.0, px * 0.35)
	draw_string(face,origin,line,HORIZONTAL_ALIGNMENT_CENTER if centered else HORIZONTAL_ALIGNMENT_LEFT,width,px,tint)

func _card(r: Rect2, color := BED, edge := LINE) -> void:
	var a := r.position
	var b := r.end
	var path := PackedVector2Array([a,Vector2(b.x-13,a.y),Vector2(b.x,a.y+13),b,Vector2(a.x+13,b.y),Vector2(a.x,b.y-13)])
	draw_colored_polygon(path,color)
	path.append(a)
	draw_polyline(path,edge,1.6,true)

func _tag(clean: bool) -> Rect2:
	var at := room.camera.unproject_position(room.stack_point(clean)) / Vector2(scene.size) * size
	var point := _canvas.affine_inverse() * at
	return Rect2(point - Vector2(151,42),Vector2(302,84))

func _contact() -> void:
	# A finger can cover the brush and the keyboard has no cursor. Keep
	# the working point on the plate visible when the glove lifts away.
	var point := room.plates[job.completed].transform * Vector3(job.sponge.x,0.011,job.sponge.y)
	var screen := room.camera.unproject_position(point) / Vector2(scene.size) * size
	var at := _canvas.affine_inverse() * screen
	var color := HOT if job.wear > 0.58 else ICE if job.rubbing else PALE
	for i in 4:
		var a := PI * (0.5 * i + 0.115)
		draw_arc(at,24,a,a+0.83,10,DARK,6.0,true)
		draw_arc(at,24,a,a+0.83,10,color,3.0,true)
	draw_circle(at,4.5,DARK)
	draw_circle(at,2.5,color)

func _draw() -> void:
	if job == null or size.x <= 0 or size.y <= 0:
		return
	draw_texture_rect(scene.get_texture(),Rect2(Vector2.ZERO,size),false)
	draw_set_transform_matrix(_canvas)
	_card(Rect2(39,36,346,102))
	_label("CANTINA   /   GALLEY",Vector2(64,67),19,GOLD,292,false,true)
	_label("Wash dishes",Vector2(62,105),33,PALE,302,false,true)
	_card(Rect2(1441,36,440,102))
	var secs := ceili(Wash.LIMIT - job.elapsed)
	_label("%02d:%02d" % [secs/60,secs%60],Vector2(1464,86),47,HOT if secs <= 15 else PALE,146,false,true)
	draw_line(Vector2(1621,53),Vector2(1621,121),LINE,2.0)
	_label("%d / 3" % job.completed,Vector2(1646,75),29,ICE,104,false,true)
	_label("%d CR" % job.pay(),Vector2(1762,75),29,GOLD,92,false,true)
	for i in Wash.ORDERS:
		draw_rect(Rect2(1647 + i * 71,105,61,9),ICE if job.completed > i else LINE)
	if job.stage != Wash.DONE or _notice > 0:
		_guest()
	if job.stage == Wash.SCRUB and (_keyboard or (_touch and _down)):
		_contact()
	if job.stage in [Wash.PICK,Wash.STACK]:
		var clean := job.stage == Wash.STACK
		var r := _tag(clean)
		var color := ICE if clean else GOLD
		_card(r,DARK.lightened(0.11) if r.has_point(_cursor) else BED,color)
		_label("Stack clean plate" if clean else "Take dirty plate",r.get_center(),29,color,272,true,true)
		var point := r.get_center() + Vector2.UP * (65 + 4 * sin(_age * 4.6))
		var arrow := PackedVector2Array([point + Vector2(-18,-9),point + Vector2(0,8),point + Vector2(18,-9)])
		draw_polyline(arrow,DARK,10,true)
		draw_polyline(arrow,color,6,true)
	if job.stage != Wash.DONE:
		if _waiting:
			draw_rect(Rect2(_canvas.affine_inverse()*Vector2.ZERO,size/_canvas.x.x),Color("#02080caf"))
			_card(Rect2(591,406,738,269),BED,ICE)
			_label("Shift paused",Vector2(960,478),46,PALE,660,true,true)
			_label("%d / 3 stacked    •    %d CR    •    %d seconds left" % [job.completed,job.pay(),secs],Vector2(960,552),30,GOLD,674,true)
			var resume := "Tap to resume" if _touch else "Click or press %s to resume" % Keys.caption("secondary")
			_label(resume,Vector2(960,620),27,ICE,663,true,true)
		else:
			_guide()
		_card(EXIT,BED.lightened(0.1) if EXIT.has_point(_cursor) else BED)
		var hint := "Pause shift" if _touch else "%s   Pause shift" % Keys.caption("pause")
		_label(hint,EXIT.get_center(),24,DIM,217,true,true)
	else:
		draw_rect(Rect2(_canvas.affine_inverse()*Vector2.ZERO,size/_canvas.x.x),Color("#02080caf"))
		_card(Rect2(591,406,738,269),BED,ICE)
		var verdict := "Three plates ready" if job.completed == Wash.ORDERS else "Too many scratches" if job.strikes >= 3 else "Time's up"
		_label(verdict,Vector2(960,477),46,PALE,660,true,true)
		var unit := "plate" if job.completed == 1 else "plates"
		_label("%d %s stacked   /   %d CR" % [job.completed, unit, job.pay()],Vector2(960,557),33,GOLD,680,true,true)
		_label("Returning to the cantina",Vector2(960,623),23,DIM,680,true)

func _guest() -> void:
	_card(Rect2(570,36,780,102))
	var role := _feedback_role if _notice > 0 else job.patron
	var frame := Rect2(573,39,115,94)
	if role in visitor_portraits:
		draw_texture_rect(visitor_portraits[role], frame, false)
	elif house.story.is_empty():
		draw_texture_rect_region(house.counter, frame, PORTRAITS[role])
	elif role == house.android_slot:
		draw_texture_rect(conductor_portrait, frame, false)
	else:
		draw_texture_rect_region(house.speech, frame, Rect2(296 * role, 0, 296, 242))
	var guest: String = house.names[role]
	_label(guest.to_upper(),Vector2(709,66),19,GOLD,599,false,true)
	var event := "request"
	if job.stage == Wash.SCRUB and job.stage_time > 14.0:
		event = "slow"
	if job.wear > 0.58:
		event = "glaze"
	if job.stage in [Wash.RINSE,Wash.STACK,Wash.LOWER]:
		event = "rinse"
	var line := _feedback if _notice > 0 else Sound.caption(event,role)
	_label("“%s”" % line,Vector2(708,105),26,HOT if job.wear > 0.58 or job.recovery > 0 else PALE,616)

func _guide() -> void:
	var action := Keys.caption("secondary")
	var line := "Touch the dirty stack to start" if _touch else "Click the dirty stack or press %s" % action
	var detail := "75 seconds    /    2 CR for every clean plate you stack"
	if job.stage == Wash.LIFT:
		line = "Bringing the plate to the sink"
		detail = "Scrub the food in short strokes"
	elif job.stage == Wash.SCRUB:
		line = "Drag over the food. Lift between stains."
		detail = "Three glaze scratches end the shift." if _touch else "%s to move    /    Hold %s to scrub" % [Keys.movement_caption(),action]
		_card(Rect2(1493,900,388,135))
		_label("CLEAN",Vector2(1516,930),17,ICE,112,false,true)
		_label("%d%%" % floori(job.progress()*100),Vector2(1515,967),33,PALE,112,false,true)
		_label("SCRATCHES    %d / 3" % job.strikes,Vector2(1667,930),17,GOLD,194,false,true)
		_label("Lift sponge" if job.wear > 0.58 else "Glaze wear",Vector2(1667,968),23,HOT if job.wear > 0.58 else DIM,189)
		for x in [1516,1668]:
			var fill := job.progress() if x == 1516 else job.wear
			draw_rect(Rect2(x,997,123 if x == 1516 else 186,10),LINE)
			draw_rect(Rect2(x,997,(123 if x == 1516 else 186)*fill,10), ICE if x == 1516 else HOT)
	elif job.stage == Wash.RINSE:
		line = "Rinsing the plate"
		detail = "Stack it on the green rack to earn your pay"
	elif job.stage == Wash.STACK:
		line = "Touch the clean rack" if _touch else "Click the clean rack or press %s" % action
		detail = "Set the plate down to collect 2 CR"
	elif job.stage == Wash.LOWER:
		line = "Stacking the clean plate"
		detail = "Back to the dirty stack" if job.completed < 2 else "Last one"
	_card(Rect2(506,929,908,106))
	_label(line,Vector2(960,964),30,PALE,864,true,true)
	_label(detail,Vector2(960,1007),22,DIM,866,true)
