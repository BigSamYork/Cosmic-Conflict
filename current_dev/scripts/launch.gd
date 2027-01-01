extends Node

const SundayCinema := preload("res://scripts/sunday_cinema.gd")
const AUTOMATION := ["--smoke-test", "--benchmark", "--mission-test", "--campaign-test", "--belt-benchmark", "--mining-test", "--orbit-benchmark", "--boss-benchmark", "--entry-benchmark", "--launch-benchmark", "--branch-benchmark", "--ground-benchmark", "--voice-test", "--music-test"]

func _ready() -> void:
	_launch.call_deferred()

func _has_review_arg(args: PackedStringArray) -> bool:
	for flag in args:
		if flag.begins_with("--review-"):
			return true
	return false

func _launch() -> void:
	var args := OS.get_cmdline_user_args()
	var scene := "res://opening.tscn"
	if "--voice-editor" in args:
		scene = "res://voice_editor.tscn"
	elif DisplayServer.get_name() == "headless" or AUTOMATION.any(func(flag: String) -> bool: return flag in args) \
			or _has_review_arg(args):
		scene = "res://main.tscn"
	elif SundayCinema.enabled() or SundayCinema.default_intro_enabled():
		var config := ConfigFile.new()
		if FileAccess.file_exists("user://settings.cfg"):
			config.load("user://settings.cfg")
		await SundayCinema.new().play(self, SundayCinema.INTRO, bool(config.get_value("flight_lab", "mute", false)))
		scene = "res://main.tscn"
	var error: Error = get_tree().change_scene_to_file(scene)
	if error != OK:
		push_error("Cannot launch %s: %s" % [scene, error_string(error)])
		get_tree().quit(1)
