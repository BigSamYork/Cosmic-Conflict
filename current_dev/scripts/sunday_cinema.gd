extends CanvasLayer
## External desktop preview. No clip owns campaign state or settlement.
signal closed

const INTRO := "A1_in.ogv"
const CLEARANCE := "A1_out.ogv"
const SECONDS := {INTRO: 22, CLEARANCE: 11}
const FILM_SECONDS := {"A1": 57, "A2": 21, "B1": 22, "B2": 23, "C1": 23, "C2": 24, "D1": 24, "D2": 35}
const HULLS := ["rook", "hawk", "titan", "bastion", "emergency"]
const FLIGHT_MARKER := "FlightCut_v2.txt"
const FLIGHT_VERSION := "WIND_FALL_46_11"
const BUNDLED_DIR := "res://assets/sunday/playback"
var player := VideoStreamPlayer.new()
var skip := Button.new()
var deadline := 0
var warning := ""

static func enabled() -> bool:
	if DisplayServer.get_name() == "headless" or OS.has_feature("mobile") or OS.has_feature("web"):
		return false
	var args := OS.get_cmdline_user_args()
	if "--sunday-pay" not in args:
		var loop := Engine.get_main_loop()
		if loop == null or loop.get_script() != null:
			return false
		for arg: String in args:
			if arg.begins_with("--"):
				return false
	var dir := _directory()
	return not dir.is_empty() and (FileAccess.file_exists(dir.path_join("Theater/A1.ogv"))
		or FileAccess.file_exists(dir.path_join(INTRO)) or ResourceLoader.exists(dir.path_join(INTRO)))

static func default_intro_enabled() -> bool:
	var loop := Engine.get_main_loop()
	if DisplayServer.get_name() == "headless" or OS.has_feature("mobile") or OS.has_feature("web") or loop == null or loop.get_script() != null:
		return false
	for arg: String in OS.get_cmdline_user_args():
		if arg != "--sunday-pay" and arg.begins_with("--"):
			return false
	return true

static func seconds_for(directory: String, clip: String) -> int:
	# A packed folder may be renamed. Only the selected pack's marker changes the watchdog.
	if clip == INTRO and not directory.is_empty():
		var marker := FileAccess.open(directory.path_join(FLIGHT_MARKER), FileAccess.READ)
		if marker != null and marker.get_length() <= 64:
			var version := marker.get_as_text().trim_prefix("\ufeff").trim_suffix("\n").trim_suffix("\r")
			var parts := version.split("_")
			if parts.size() == 4 and parts[0] == "WIND" and parts[1] == "FALL" and parts[3] == "11" and parts[2].is_valid_int():
				var intro_len := int(parts[2])
				if intro_len in [34, 46]:
					return intro_len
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
	var env_dir := OS.get_environment("SUNDAY_PAY_CINEMA").strip_edges().replace("\\", "/")
	if not env_dir.is_empty():
		return env_dir
	for candidate: String in [
		OS.get_executable_path().get_base_dir().path_join("SundayPay/Playback"),
		OS.get_executable_path().get_base_dir().path_join("../SundayPay/Playback"),
		ProjectSettings.globalize_path("res://../SundayPay/Playback"),
	]:
		var clean: String = candidate.simplify_path().replace("\\", "/")
		if FileAccess.file_exists(clean.path_join(INTRO)):
			return clean
	if FileAccess.file_exists(BUNDLED_DIR.path_join(INTRO)) or ResourceLoader.exists(BUNDLED_DIR.path_join(INTRO)):
		return BUNDLED_DIR
	return ""

func play_film(host: Node, code: String, hull: String, muted: bool) -> void:
	var directory := _directory()
	var clip := theater_clip(code, hull)
	var intro_seconds := seconds_for(directory, INTRO)
	if intro_seconds < 34:
		clip = ""
	var length: int = (intro_seconds + SECONDS[CLEARANCE]) if code == "A1" else int(FILM_SECONDS.get(code, 0))
	await _show(host, directory, clip, length, muted)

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
	var exists := not directory.is_empty() and (FileAccess.file_exists(path) or (path.begins_with("res://") and ResourceLoader.exists(path)))
	if clip.is_empty():
		_warn("Film unavailable. Check the Flight Cut version and selected ship.")
	elif not exists:
		_warn("Missing %s. Check SUNDAY_PAY_CINEMA." % clip)
	else:
		var stream: VideoStream = null
		if path.begins_with("res://") and ResourceLoader.exists(path):
			stream = load(path) as VideoStream
		if stream == null:
			var theora := VideoStreamTheora.new()
			theora.file = path
			stream = theora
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
