extends CanvasLayer
## External desktop preview. No clip owns campaign state or settlement.
signal closed

const INTRO := "A1_in.ogv"
const CLEARANCE := "A1_out.ogv"
const SECONDS := {INTRO: 22, CLEARANCE: 11}
const FILM_SECONDS := {"A1": 45, "A2": 21, "B1": 22, "B2": 23, "C1": 23, "C2": 24, "D1": 24, "D2": 35}
const HULLS := ["rook", "hawk", "titan", "bastion", "emergency"]
const FLIGHT_MARKER := "FlightCut_v2.txt"
const FLIGHT_VERSION := "WIND_FALL_34_11"
var player := VideoStreamPlayer.new()
var skip := Button.new()
var deadline := 0
var warning := ""

static func enabled() -> bool:
	return "--sunday-pay" in OS.get_cmdline_user_args() and DisplayServer.get_name() != "headless" \
		and not OS.has_feature("mobile") and not OS.has_feature("web")

static func seconds_for(directory: String, clip: String) -> int:
	# A packed folder may be renamed. Only the selected pack's marker changes the watchdog.
	if clip == INTRO and not directory.is_empty():
		var marker := FileAccess.open(directory.path_join(FLIGHT_MARKER), FileAccess.READ)
		if marker != null and marker.get_length() <= 64:
			var version := marker.get_as_text().trim_prefix("\ufeff").trim_suffix("\n").trim_suffix("\r")
			if version == FLIGHT_VERSION:
				return 34
	return SECONDS[clip]

static func theater_clip(code: String, hull: String) -> String:
	if code not in FILM_SECONDS:
		return ""
	if code in ["A1", "A2", "B1"]:
		return "Theater/%s.ogv" % code
	if hull not in HULLS:
		return ""
	return "Theater/%s/%s.ogv" % [hull, code]

static func _directory() -> String:
	return OS.get_environment("SUNDAY_PAY_CINEMA").strip_edges().replace("\\", "/")

func play_film(host: Node, code: String, hull: String, muted: bool) -> void:
	var directory := _directory()
	var clip := theater_clip(code, hull)
	if seconds_for(directory, INTRO) != 34:
		clip = ""
	await _show(host, directory, clip, FILM_SECONDS.get(code, 0), muted)

func play(host: Node, clip: String, muted: bool) -> void:
	var directory := _directory()
	await _show(host, directory, clip, seconds_for(directory, clip), muted)

func _show(host: Node, directory: String, clip: String, seconds: int, muted: bool) -> void:
	var previous := host.process_mode
	var mouse := Input.mouse_mode
	process_mode = Node.PROCESS_MODE_ALWAYS
	layer = 20
	host.add_child(self)
	host.process_mode = Node.PROCESS_MODE_DISABLED
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var background := ColorRect.new()
	background.color = Color.BLACK
	add_child(background)
	background.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var frame := AspectRatioContainer.new()
	frame.ratio = 16.0 / 9.0
	background.add_child(frame)
	frame.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	player.expand = true
	player.volume = 0.0 if muted else 1.0
	frame.add_child(player)
	skip.text = "Skip / Back  ·  Esc"
	skip.add_theme_font_size_override("font_size", 24)
	background.add_child(skip)
	skip.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	skip.offset_left = -290
	skip.offset_right = -30
	skip.offset_top = 24
	skip.offset_bottom = 86
	skip.pressed.connect(_finish)
	skip.grab_focus()
	var path := directory.path_join(clip)
	if clip.is_empty():
		_warn("Film unavailable. Check the Flight Cut version and selected ship.")
	elif directory.is_empty() or not FileAccess.file_exists(path):
		_warn("Missing %s. Check SUNDAY_PAY_CINEMA." % clip)
	else:
		var stream := VideoStreamTheora.new()
		stream.file = path
		player.stream = stream
		player.finished.connect(_finish, CONNECT_DEFERRED)
		deadline = Time.get_ticks_msec() + (seconds + 5) * 1000
		player.play()
		if not player.is_playing():
			_warn("Cannot play %s." % clip)
	await closed
	host.process_mode = previous
	Input.mouse_mode = mouse
	queue_free()

func _warn(reason: String) -> void:
	warning = reason
	push_warning("Sunday Pay: " + reason)
	if player.is_playing():
		player.stop()
	player.hide()
	var notice := Label.new()
	notice.mouse_filter = Control.MOUSE_FILTER_IGNORE
	notice.text = reason + "\nContinuing without the film…"
	notice.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	notice.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	notice.add_theme_font_size_override("font_size", 30)
	add_child(notice)
	notice.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	deadline = Time.get_ticks_msec() + 2200

func _process(_delta: float) -> void:
	if Time.get_ticks_msec() >= deadline:
		if warning.is_empty():
			_warn("Film playback timed out.")
		else:
			_finish()

func _input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel") or event.is_action_pressed("ui_accept") or \
			(event is InputEventKey and event.pressed and not event.echo and event.keycode in [KEY_ESCAPE, KEY_BACK, KEY_BACKSPACE, KEY_SPACE, KEY_ENTER, KEY_KP_ENTER]):
		get_viewport().set_input_as_handled()
		_finish()

func _finish() -> void:
	if is_queued_for_deletion():
		return
	if player.is_playing():
		player.stop()
	hide()
	closed.emit()
