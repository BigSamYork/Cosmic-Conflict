class_name CompletionSequence
extends Node

const AMBER := Color("#f5c488")
const BLUE := Color("#8ce6ed")
const GOLD := Color("#ffe5a3")
const LEAD := 0.24

static var pending_ship: String = "titan"
static var pending_primary: int = 2
static var pending_tour: int = 1
static var return_to_debrief: bool = false
static var returning_from_cutscene: bool = false
static var completed_tours_shown: Dictionary = {}

static func launch_for_campaign(ship_id: String, primary_lvl: int, tour_num: int, back_to_debrief: bool = true) -> void:
	pending_ship = ship_id if not ship_id.is_empty() else "titan"
	pending_primary = clampi(primary_lvl, 0, 2)
	pending_tour = maxi(1, tour_num)
	return_to_debrief = back_to_debrief
	returning_from_cutscene = false

const CUES := [
	{
		"id": "convoy_lock",
		"shot": "armada",
		"speaker": "LARK",
		"color": "blue",
		"seconds": 5.4,
		"text": "All six colony convoys have cleared the jump beacons and locked into Astra's safe-harbor ring, Captain. Not a single transport left behind."
	},
	{
		"id": "open_sky",
		"shot": "armada",
		"speaker": "CAPTAIN TOMAS VALE",
		"color": "amber",
		"seconds": 4.8,
		"text": "Open the Fleet broadcast channel, Lark. Let every deck hear the clear-sky tone together."
	},
	{
		"id": "honor_pass",
		"shot": "flyby",
		"speaker": "LARK",
		"color": "blue",
		"seconds": 5.6,
		"text": "Ignis, Cryo, Vespera, Xylo, Thalassa, Kharon—hydroponics, medical domes, and main power are green across the entire orbital ring."
	},
	{
		"id": "reunion_bay",
		"shot": "touchdown",
		"speaker": "LARK",
		"color": "blue",
		"seconds": 5.4,
		"knocks": [0.22, 0.58],
		"text": "She didn't use the transponder this time, Tomas. Your sister is standing right at the foot of your boarding ladder."
	},
	{
		"id": "dawn_home",
		"shot": "promenade",
		"speaker": "CAPTAIN TOMAS VALE",
		"color": "amber",
		"seconds": 6.2,
		"text": "Two knocks, answered in person. Welcome home, everyone—the blockade is broken, and the dawn is ours."
	},
]

var index: int = -1
var clock: float = 0.0
var duration: float = 0.0
var caption_pages := PackedStringArray()
var page_starts := PackedFloat32Array()
var caption_page: int = -1
var knocks := PackedFloat32Array()
var next_knock: int = 0
var music_gain: float = 0.0
var sound_on: bool = true
var reduced: bool = false
var exiting: bool = false

@onready var stage: CompletionStage = $Stage
@onready var hull: AudioStreamPlayer = $Hull
@onready var score: AudioStreamPlayer = $Score

func _ready() -> void:
	var config := ConfigFile.new()
	if DisplayServer.get_name() != "headless" and FileAccess.file_exists("user://settings.cfg"):
		config.load("user://settings.cfg")
	sound_on = DisplayServer.get_name() != "headless" and not bool(config.get_value("flight_lab", "mute", false))
	var music_level := clampi(int(config.get_value("flight_lab", "music_volume", AmbientMusic.DEFAULT_VOLUME)), 0, 100)
	var quality := int(config.get_value("flight_lab", "graphics_quality", -1))
	if "--reduced-effects" in OS.get_cmdline_user_args():
		quality = 0
	elif quality < 0 or quality > 2:
		quality = 0 if bool(config.get_value("flight_lab", "reduced_effects", false)) else 1

	reduced = quality == 0
	stage.reduced = reduced
	stage.player_hull = pending_ship
	stage.player_primary = pending_primary
	VectorArt.set_graphics_quality(quality)

	var env: Environment = stage.get_world_3d().environment
	if env != null:
		env.glow_enabled = not reduced
		if quality >= 2:
			env.glow_intensity = 1.32
			env.glow_bloom = 0.20

	var vp := get_viewport()
	if vp != null:
		vp.msaa_3d = Viewport.MSAA_DISABLED if quality == 0 else (Viewport.MSAA_4X if quality >= 2 else Viewport.MSAA_2X)
		if RenderingServer.get_current_rendering_method() != "gl_compatibility":
			vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA if quality >= 2 else Viewport.SCREEN_SPACE_AA_DISABLED

	hull.stream = SynthAudio.cue_stream("bulkhead_knock")
	hull.volume_db = -9.0
	music_gain = 0.34 * music_level / 100.0
	if sound_on and music_gain > 0.0:
		score.volume_db = -80.0
		score.play()

	$Overlay/Title.text = "DAWN OVER ASTRA  ·  TOUR %d COMPLETE" % pending_tour
	$Overlay/Skip.pressed.connect(_skip)
	if OS.has_feature("android"):
		$Overlay/Skip.text = "Continue"
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_next_cue()

func _next_cue() -> void:
	index += 1
	if index >= CUES.size():
		_finish()
		return
	var cue: Dictionary = CUES[index]
	var cut: bool = stage.shot != String(cue["shot"])
	if cut:
		stage.stage(String(cue["shot"]))
		$Overlay/Location.text = String(CompletionStage.LOCATIONS[cue["shot"]]).to_upper()

	$Overlay/Title.visible = index in [0, CUES.size() - 1]
	if index == CUES.size() - 1:
		$Overlay/Title.text = "TWO KNOCKS HOME"
	$Overlay/Speaker.text = String(cue["speaker"])
	$Overlay/Speaker.modulate = BLUE if cue["color"] == "blue" else AMBER
	$Overlay/Caption.text = ""

	clock = 0.0
	knocks.clear()
	next_knock = 0
	if cue.has("knocks"):
		for k_t in cue["knocks"]:
			knocks.append(float(k_t))
	var lead_s := 0.95 if not knocks.is_empty() else LEAD
	var speech_len := float(cue["seconds"])
	_paginate(String(cue["text"]), speech_len)
	duration = lead_s + speech_len + (1.45 if index == CUES.size() - 1 else 0.25)
	_update_frame(0.0)

func _process(delta: float) -> void:
	if exiting:
		return
	_update_frame(delta)
	if clock >= duration:
		_next_cue()

func _update_frame(delta: float) -> void:
	clock += delta
	stage.advance(delta)
	var cue: Dictionary = CUES[index]
	var lead_s := 0.95 if not knocks.is_empty() else LEAD

	while next_knock < knocks.size() and clock >= knocks[next_knock]:
		next_knock += 1
		if sound_on:
			hull.play()
		$Overlay/Speaker.hide()
		$Overlay/Caption.text = "[Two warm knocks on the boarding ladder]"

	if clock >= lead_s:
		$Overlay/Speaker.show()
		var speech_time := clock - lead_s
		while caption_page + 1 < page_starts.size() and speech_time >= page_starts[caption_page + 1]:
			caption_page += 1
			$Overlay/Caption.text = caption_pages[caption_page]
	elif knocks.is_empty():
		$Overlay/Speaker.hide()

	var first_in_shot: bool = index == 0 or CUES[index - 1]["shot"] != cue["shot"]
	var last_in_shot: bool = index == CUES.size() - 1 or CUES[index + 1]["shot"] != cue["shot"]
	var dark := 1.0 - smoothstep(0.0, LEAD, clock) if first_in_shot else 0.0
	if last_in_shot:
		dark = maxf(dark, smoothstep(duration - (0.55 if index == CUES.size() - 1 else 0.14), duration, clock))
	$Overlay/Fade.color.a = dark

	if score.playing:
		var env_gain := smoothstep(0.0, 0.65, clock) if index == 0 else 1.0
		if index == CUES.size() - 1:
			env_gain *= 1.0 - smoothstep(duration - 1.35, duration, clock)
		score.volume_db = linear_to_db(maxf(0.0001, music_gain * env_gain))

func _paginate(line: String, speech_length: float) -> void:
	caption_pages.clear()
	page_starts.clear()
	caption_page = -1
	var page := ""
	var consumed := 0
	for word in line.split(" ", false):
		if page.length() + word.length() > 83 or (page.length() >= 32 and page.right(1) in [".", "?", "!"]):
			caption_pages.append(page)
			page_starts.append(float(consumed) / float(maxi(1, line.length())) * speech_length)
			consumed += page.length() + 1
			page = ""
		page += ("" if page.is_empty() else " ") + word
	caption_pages.append(page)
	page_starts.append(float(consumed) / float(maxi(1, line.length())) * speech_length)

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
	hull.stop()
	score.stop()
	returning_from_cutscene = true
	get_tree().change_scene_to_file("res://main.tscn")
