extends Node

const SCRIPT_PATH := "res://assets/voice/opening.json"
const Captions := preload("res://scripts/cinema_overlay.gd")
const AMBER := Color("#f1bd84")
const BLUE := Color("#8cdee1")
const LEAD := 0.16
const STAGE_SCRIPT := preload("res://scripts/opening_stage.gd")
const HANGAR := "res://main.tscn"
var preparing_hangar := false
var book: Dictionary
var cues: Array
var index := -1
var clock := 0.0
var duration := 0.0
var lead := LEAD
var spoken := false
var caption_pages := PackedStringArray()
var page_starts := PackedFloat32Array()
var caption_page := -1
var feed_views: Array[SubViewport] = []
var feed_tick := 0.0
var music_gain := 0.0
var dialogue_duck := 1.0
var knocks := PackedFloat32Array()
var next_knock := 0
var exiting := false
var sound_on := true
var voice_on := true
var reduced := false
var radio_bus := ""
@onready var stage = $Stage
@onready var dialogue: AudioStreamPlayer = $Dialogue
@onready var hull: AudioStreamPlayer = $Hull
@onready var score: AudioStreamPlayer = $Score

func _ready() -> void:
	book = JSON.parse_string(FileAccess.get_file_as_string(SCRIPT_PATH))
	# Meet the colonies in the chosen order, not in a roll call before launch.
	cues = book.cues.filter(func(line: Dictionary) -> bool: return line.shot not in stage.FEEDS)
	var config := ConfigFile.new()
	if FileAccess.file_exists("user://settings.cfg"):
		config.load("user://settings.cfg")
	sound_on = DisplayServer.get_name() != "headless" and not bool(config.get_value("flight_lab", "mute", false))
	var voice_level := clampi(int(config.get_value("flight_lab", "voice_volume", 70)), 0, 100)
	var music_level := clampi(int(config.get_value("flight_lab", "music_volume", AmbientMusic.DEFAULT_VOLUME)), 0, 100)
	var quality := int(config.get_value("flight_lab", "graphics_quality", -1))
	if "--reduced-effects" in OS.get_cmdline_user_args():
		quality = 0
	elif quality < 0 or quality > 2:
		quality = 0 if bool(config.get_value("flight_lab", "reduced_effects", false)) else 1
	reduced = quality == 0
	stage.reduced = reduced
	var env: Environment = stage.get_world_3d().environment
	if env != null:
		env.glow_enabled = not reduced
		if quality >= 2:
			env.glow_intensity = 0.58
			env.glow_bloom = 0.019
	VectorArt.configure_viewport(get_viewport(), quality)
	VectorArt.set_graphics_quality(quality)
	stage.key_light.shadow_enabled = quality > 0
	voice_on = sound_on and voice_level > 0
	radio_bus = ComputerVoice.create_radio_bus("LarkOpening-%d" % get_instance_id())
	dialogue.volume_db = linear_to_db(maxf(0.001, voice_level / 100.0)) - 3.0
	hull.stream = SynthAudio.cue_stream("bulkhead_knock")
	hull.volume_db = -12
	music_gain = 0.28 * music_level / 100.0
	if sound_on and music_gain > 0:
		score.volume_db = -80
		score.play()
	$Overlay/Title.text = book.title
	$Overlay/Skip.pressed.connect(_skip)
	if OS.has_feature("android"):
		$Overlay/Skip.text = "Skip"
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_next_cue()
	if OS.has_feature("android"):
		preparing_hangar = ResourceLoader.load_threaded_request(HANGAR, "PackedScene") == OK

func _next_cue() -> void:
	index += 1
	if index >= cues.size():
		_finish()
		return
	var cue: Dictionary = cues[index]
	var cut: bool = stage.shot != cue.shot
	if cut:
		stage.stage(cue.shot)
		$Overlay/Location.text = stage.LOCATIONS[cue.shot].to_upper()
		_show_telemetry(cue.shot)
		if cue.shot == "departure":
			stage.mount_holo_table(feed_views)
	var actor: Dictionary = book.cast[cue.speaker]
	$Overlay/Speaker.text = String(actor.name).to_upper()
	$Overlay/Speaker.modulate = BLUE if cue.speaker == "lark" else AMBER
	$Overlay/Title.visible = index == 0
	$Overlay.write("")
	clock = 0.0
	lead = 1.22 if index == 0 else LEAD if cut else 0.06
	lead = float(cue.get("lead", lead))
	spoken = false
	dialogue.bus = radio_bus if cue.speaker == "lark" else "Master"
	dialogue.stream = load("res://assets/opening/%s.wav" % cue.id)
	# Keep deliberate breaths from the recording. Only nudge unusually slow takes.
	var words_per_minute: float = String(cue.text).split(" ", false).size() * 60 / dialogue.stream.get_length()
	dialogue.pitch_scale = clampf(158.0 / words_per_minute, 1.0, 1.065)
	var speech_length := dialogue.stream.get_length() / dialogue.pitch_scale
	_paginate(cue.text, speech_length)
	var speech_end := lead + speech_length
	duration = speech_end + (1.35 if index == cues.size() - 1 else 0.20)
	knocks.clear()
	next_knock = 0
	if index == 0:
		knocks = PackedFloat32Array([0.18, 0.52, 0.86])
	elif index == cues.size() - 1:
		knocks = PackedFloat32Array([speech_end + 0.22, speech_end + 0.63])
	_update_frame(0)

func _process(delta: float) -> void:
	if exiting:
		return
	_update_frame(delta)
	if clock >= duration and not dialogue.playing:
		_next_cue()

func _update_frame(delta: float) -> void:
	clock += delta
	stage.advance(delta)
	if $Overlay/Feeds.visible or stage.table_visible():
		feed_tick += delta
		if feed_tick >= (0.24 if reduced else 0.104):
			for view in feed_views:
				view.get_child(0).advance(feed_tick)
				view.render_target_update_mode = SubViewport.UPDATE_ONCE
			feed_tick = 0
	var cue: Dictionary = cues[index]
	while next_knock < knocks.size() and clock >= knocks[next_knock]:
		next_knock += 1
		if sound_on:
			hull.play()
		$Overlay/Speaker.hide()
		$Overlay.write("[Three metallic pings]" if index == 0 else "[Two metallic pings in reply]")
	if not spoken and clock >= lead:
		spoken = true
		$Overlay/Speaker.show()
		if voice_on:
			dialogue.play()
	elif not spoken:
		$Overlay/Speaker.hide()
	if spoken and (index != cues.size() - 1 or next_knock == 0):
		var speech_time := maxf(0, clock - lead)
		while caption_page + 1 < page_starts.size() and speech_time >= page_starts[caption_page + 1]:
			caption_page += 1
			$Overlay.write(caption_pages[caption_page])
			# The relay identifies the forgery as it gives the jump order.
			if caption_page == 1 and cue.has("source"):
				$Overlay/Speaker.text = String(cue.source).to_upper()
				$Overlay/Speaker.modulate = AMBER
	var first_in_shot: bool = index == 0 or cues[index - 1].shot != cue.shot
	var last_in_shot: bool = index == cues.size() - 1 or cues[index + 1].shot != cue.shot
	var dark := 1.0 - smoothstep(0, LEAD, clock) if first_in_shot else 0.0
	if last_in_shot:
		dark = maxf(dark, smoothstep(duration - (0.37 if index == cues.size() - 1 else 0.1), duration, clock))
	$Overlay/Fade.color.a = dark
	if score.playing:
		dialogue_duck = move_toward(dialogue_duck, 0.58 if dialogue.playing else 1.0, delta * (2.8 if dialogue.playing else 0.65))
		var envelope := smoothstep(0, 0.45, clock) if index == 0 else 1.0
		if index == cues.size() - 1:
			envelope *= 1.0 - smoothstep(duration - 1.35, duration, clock)
		score.volume_db = linear_to_db(maxf(0.0001, music_gain * envelope * dialogue_duck))

func _paginate(line: String, speech_length: float) -> void:
	caption_pages = Captions.portions(line, cues[index].id)
	page_starts = Captions.cue_times(caption_pages, line.length(), speech_length)
	caption_page = -1

func _show_telemetry(shot: String) -> void:
	var is_feed: bool = shot in stage.FEEDS
	var need_views: bool = is_feed or shot == "departure"
	$Overlay/Feeds.visible = is_feed
	if need_views and feed_views.is_empty():
		for i in stage.FEEDS.size():
			var view := SubViewport.new()
			view.size = Vector2i(288, 144) if reduced else Vector2i(448, 224)
			view.own_world_3d = true
			view.render_target_update_mode = SubViewport.UPDATE_ONCE
			add_child(view)
			var feed := STAGE_SCRIPT.new()
			feed.miniature = true
			feed.reduced = reduced
			view.add_child(feed)
			feed.stage(stage.FEEDS[i])
			feed_views.append(view)
			var screen := TextureRect.new()
			screen.texture = view.get_texture()
			screen.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			screen.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
			screen.mouse_filter = Control.MOUSE_FILTER_IGNORE
			screen.anchor_right = 1
			screen.anchor_top = i * 0.25
			screen.anchor_bottom = (i + 1) * 0.25 - 0.008
			$Overlay/Feeds.add_child(screen)
			var caption := Label.new()
			caption.text = SectorCatalog.NAMES[stage.FEEDS[i]].to_upper()
			caption.add_theme_font_size_override("font_size", 15)
			caption.add_theme_constant_override("outline_size", 4)
			caption.position = Vector2(6, 3)
			screen.add_child(caption)
	if is_feed:
		for i in feed_views.size():
			$Overlay/Feeds.get_child(i).modulate = Color.WHITE if stage.FEEDS[i] == shot else Color(0.52, 0.68, 0.7)
	elif shot == "answer":
		for screen in $Overlay/Feeds.get_children():
			screen.free()
		for view in feed_views:
			view.free()
		feed_views.clear()

func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode in [KEY_ESCAPE, KEY_ENTER, KEY_SPACE]:
		get_viewport().set_input_as_handled()
		_skip()

func _skip() -> void:
	if sound_on and not exiting:
		SynthAudio.play_ui(get_tree(), "ui_click")
	_finish()

func _finish() -> void:
	if exiting:
		return
	exiting = true
	dialogue.stop()
	hull.stop()
	score.stop()
	if OS.has_feature("android"):
		$Overlay/Skip.hide()
		$Overlay/Feeds.hide()
		$Overlay/Speaker.hide()
		$Overlay.write("")
		$Overlay.move_child($Overlay/Fade, 0)
		$Overlay/Fade.color.a = 0.6
		$Overlay/Location.text = "ASTRA STATION"
		$Overlay/Title.text = "Preparing hangar…"
		$Overlay/Title.show()
		await RenderingServer.frame_post_draw
	if preparing_hangar:
		while ResourceLoader.load_threaded_get_status(HANGAR) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			await get_tree().process_frame
		var hangar := ResourceLoader.load_threaded_get(HANGAR) as PackedScene
		if hangar != null:
			get_tree().change_scene_to_packed(hangar)
			return
	get_tree().change_scene_to_file(HANGAR)

func _exit_tree() -> void:
	ComputerVoice.release_radio_bus(radio_bus)
