extends SceneTree
## -- --sunday-pay [--with-naval-takes] checks the opt-in transaction and, optionally, the studio pack.
const Fixture := preload("res://tests/pilot_fixture.gd")
const Atlas := preload("res://scripts/star_atlas.gd")
var path := ProjectSettings.globalize_path("res://.godot/sunday-naval-%d.json" % OS.get_process_id())
var game: Node3D
var failures := 0
var calls := []
var with_takes := "--with-naval-takes" in OS.get_cmdline_user_args()

class LockedStore extends CampaignStore:
	func save_game(_candidate: CampaignState) -> Error:
		message = "Test checkpoint locked"
		return ERR_FILE_CANT_WRITE

func _initialize() -> void:
	run.call_deferred()

func check(ok: bool, why: String) -> void:
	if not ok:
		failures += 1
		push_error(why)

func caption() -> String:
	return game.hud.port_console.status.text

func verify_join(number: int, audible: bool) -> void:
	var store := CampaignStore.new(path)
	check(store.load_game() == OK and store.state.voyage.board.navy == game.campaign.voyage.board.navy, "Commission saved")
	var text: String = ComputerVoice.NAVAL_CAPTIONS[number]
	check(caption() == "Penny: " + text and not store.state.voyage.message.contains(text), "Live caption only for %d" % number)
	if audible:
		check(calls == [["sunday_%03d" % number, text]] and game.computer_voice.player.playing, "Exactly one matching take for %d" % number)
	else:
		check(calls.is_empty() and not game.computer_voice.player.playing, "Caption without voice for %d" % number)
	calls.clear()

func run() -> void:
	root.unfocusable = true
	root.mouse_passthrough = true
	if not with_takes:
		OS.set_environment("SUNDAY_PAY_CINEMA", "__none__")
	game = load("res://main.tscn").instantiate()
	game.settings_path = ""
	game.settings.mute = true
	game.normal_save_path = path
	root.add_child(game)
	game.set_process(false)
	game.set_physics_process(false)
	Fixture.load_into(game)
	game.hud.port_console.open("navy")
	var voice: ComputerVoice = game.computer_voice
	voice.playback_available = true
	voice.set_level(45, false)
	voice.line_started.connect(func(id: String, text: String, event: String) -> void:
		if event == "sunday_enlistment":
			calls.append([id, text]))
	check(game.sunday_pay, "Unified Sunday naval greetings enabled by default")
	if game.sunday_pay:
		test_joins(voice)
	game.sunday_pay = false
	game._port_order("enlist", 0, 0)
	check(game.campaign.voyage.board.navy == 0 and calls.is_empty() and not caption().contains("Penny:"), "Default commission has no Sunday call")
	await preload("res://tests/native_render.gd").close_game(game)
	DirAccess.remove_absolute(path)
	OS.unset_environment("SUNDAY_PAY_CINEMA")
	print("SUNDAY_NAVAL_FAILURES=", failures)
	quit(mini(1, failures))

func test_joins(voice: ComputerVoice) -> void:
	game._port_order("enlist", 1, 0)
	check(calls.is_empty() and not caption().contains("Penny:"), "Wrong port has no greeting")
	var before := FileAccess.get_file_as_string(path)
	game.store = LockedStore.new(path)
	var report := Engine.print_error_messages
	Engine.print_error_messages = false
	game._port_order("enlist", 0, 0)
	Engine.print_error_messages = report
	check(game.mode == game.Mode.SAVE_ERROR and calls.is_empty() and FileAccess.get_file_as_string(path) == before, "No greeting or changes before commit")
	game.store = CampaignStore.new(path)
	for button: Button in game.hud.menu.find_children("*", "Button", true, false):
		if button.text == "RETRY SAVE":
			button.pressed.emit()
			break
	verify_join(10, with_takes)
	game._port_order("enlist", 0, 0)
	check(calls.is_empty(), "Duplicate request stays silent")
	game._port_order("resign", "", 0)
	game.show_title()
	game._continue_campaign()
	check(calls.is_empty() and not caption().contains("Penny:"), "Continue never replays a greeting")
	voice.stop_speech(true)
	game._port_order("enlist", 0, 0)
	verify_join(14, with_takes)
	check(not caption().contains("Cadet") and game.campaign.voyage.board.service[0] == 1, "Even a returning cadet gets the old-rank line")
	game._port_order("resign", "", 0)
	var v = game.campaign.voyage
	v.system_id = Atlas.HOME - Atlas.WIDTH
	v.visited.append(v.system_id)
	v.hints.erase(v.system_id)
	game._port_order("enlist", 1, 0)
	verify_join(12, with_takes)
	for setting in [[70, true], [0, false], [70, false]]:
		game._port_order("resign", "", 0)
		voice.set_level(setting[0], setting[1])
		if voice.enabled():
			OS.set_environment("SUNDAY_PAY_CINEMA", "__none__")
		game._port_order("enlist", 1, 0)
		verify_join(14, false)
	game._port_order("resign", "", 0)
	Fixture.load_into(game)
