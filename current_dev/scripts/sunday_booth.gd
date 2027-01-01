extends PanelContainer
## An optional conversation, not a second contract board. Never writes pilot state.
signal closed

const Console := preload("res://scripts/flight_console_theme.gd")
const Audio := preload("res://scripts/cantina_audio.gd")
const Takes := preload("res://scripts/sunday_takes.gd")
const Jobs := preload("res://scripts/cantina_jobs.gd")
const Cinema := preload("res://scripts/sunday_cinema.gd")
const Counter := preload("res://scripts/cantina_stage.gd")
const ACTOR_PATH := "res://scripts/sunday_actor.gd"
const CREW := {
	"rill": ["Rill", "Cook", [3, 85, 86, 87, 88]],
	"nell": ["Nell", "Timekeeper", [15, 64]],
	"sol": ["Sol", "Freight steward", [20, 67]],
	"jo": ["Jo", "Pilot", [24, 71]],
	"ilex": ["Ilex-7", "Retired conductor", [16, 73]]
}
# The expected English lines are independent of the external pack's text.
const TOPICS := {
	3: ["Is there time for supper?", "Eat fast. Even the potatoes are on call."],
	85: ["What did you do before this?", "I cooked for the Navy. Now I tend Kharon's orchard."],
	86: ["Windfall  /  What do you need me to carry?", "Kit, smuggle Firearms to Kharon."],
	87: ["Windfall  /  Why the rush?", "Defend my graft nursery before the raiders return."],
	88: ["Are the kitchen flights part of that run?", "Separate run. Six kitchens send supper. We pay the crews flying back."],
	15: ["What are those rings doing on the chart?", "There. That's the first time we've been in the same square."],
	64: ["What did you spot in the timetable?", "Six kitchen boats. Every one comes back empty."],
	20: ["Who taught you the freight trade?", "My mother owned everything in that cockpit except the ship."],
	67: ["How does trading on my own account work?", "You choose the cargo. You pay for the fuel. Whatever's left belongs to you."],
	24: ["What do you see in the photograph?", "I've been coming to dinner in my replacement."],
	71: ["Story spoilers  /  Who makes the return trip possible?", "Rill paid for the boats. Nell found the hours. Sol found the wages. I need a wingmate."],
	16: ["What can a ticket punch tell us?", "A ticket tells you who rode, Nell. My punch tells you when the train ran."],
	73: ["Did anyone need that last train?", "Last train used to run empty, too. Until somebody missed it."]
}
const FILMS := {
	"A1": "The long tow", "A2": "The photographs", "B1": "Two clocks", "B2": "The clean copy",
	"C1": "The last tank", "C2": "The sixth sale", "D1": "The return trip", "D2": "Still hot"
}

var pilot: CampaignState
var sound: Audio
var reduced := false
var stage := SubViewport.new()
var actor: Node3D
var portrait := TextureRect.new()
var crew := HBoxContainer.new()
var topics := VBoxContainer.new()
var films := GridContainer.new()
var heading: Label
var caption: Label
var availability: Label
var watch: Button
var mission: Button
var selected := "rill"
var watching := false
var _paused := false
var _elapsed := 0.
var _talking := false

func setup(state: CampaignState, audio: Audio, low: bool, room: Texture2D) -> void:
	name = "SundayBooth"
	pilot = state
	sound = audio
	reduced = low
	size_flags_vertical = SIZE_EXPAND_FILL
	add_theme_stylebox_override("panel", Console.well(Console.BACK, Console.LINE, 24, 20))
	var body := VBoxContainer.new()
	body.add_theme_constant_override("separation", 15)
	add_child(body)
	var top := HBoxContainer.new()
	body.add_child(top)
	_label(top, "SUNDAY CREW    /    " + pilot.voyage.here().port, 26, Console.ICE)
	_button(top, "Back to counter", closed.emit, 235).name = "LeaveBooth"
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 30)
	row.size_flags_vertical = SIZE_EXPAND_FILL
	body.add_child(row)
	portrait.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	portrait.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	portrait.custom_minimum_size.x = 710
	row.add_child(portrait)
	_stage(room)
	var side := VBoxContainer.new()
	side.size_flags_horizontal = SIZE_EXPAND_FILL
	side.add_theme_constant_override("separation", 14)
	row.add_child(side)
	side.add_child(crew)
	for key: String in CREW:
		var choice := _button(crew, CREW[key][0], _select.bind(key))
		choice.name = key
	heading = _label(side, "", 28, Console.GOLD)
	availability = _label(side, "", 18, Console.GOLD)
	availability.hide()
	side.add_child(topics)
	topics.add_theme_constant_override("separation", 8)
	films.columns = 2
	side.add_child(films)
	for code: String in FILMS:
		_button(films, code + "   /   " + FILMS[code], _play_film.bind(code)).name = code
	films.hide()
	caption = _label(side, "", 23, Console.PAPER)
	caption.name = "BoothCaption"
	caption.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	caption.size_flags_vertical = SIZE_EXPAND_FILL
	caption.add_theme_constant_override("line_spacing", 5)
	var bottom := HBoxContainer.new()
	side.add_child(bottom)
	mission = _button(bottom, "Current assignment", _assignment)
	watch = _button(bottom, "Watch films", _toggle_films)
	watch.tooltip_text = "Story spoilers • choose a film to play, including the ending."
	_select(selected)
	pause(sound.paused)

func _label(parent: Control, text: String, px: int, ink: Color) -> Label:
	var label := Label.new()
	label.text = text
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.size_flags_horizontal = SIZE_EXPAND_FILL
	label.add_theme_font_size_override("font_size", px)
	label.add_theme_color_override("font_color", ink)
	parent.add_child(label)
	return label

func _button(parent: Control, text: String, action: Callable, width := 0) -> Button:
	var key := Button.new()
	key.text = text
	key.custom_minimum_size = Vector2(width, 56)
	key.size_flags_horizontal = SIZE_EXPAND_FILL if width == 0 else SIZE_FILL
	key.add_theme_font_size_override("font_size", 20)
	key.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	key.pressed.connect(func() -> void:
		if key.is_visible_in_tree() and not key.disabled and not watching and not _paused:
			action.call())
	parent.add_child(key)
	return key

func _stage(room: Texture2D) -> void:
	stage.own_world_3d = true
	stage.gui_disable_input = true
	stage.size = Vector2i(400, 420) if reduced else Vector2i(800, 840)
	stage.msaa_3d = Viewport.MSAA_DISABLED if reduced else Viewport.MSAA_2X
	stage.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	portrait.add_child(stage)
	portrait.texture = stage.get_texture()
	var camera := Camera3D.new()
	stage.add_child(camera)
	camera.fov = 32
	camera.look_at_from_position(Vector3(0, .90, -3.05), Vector3(0, .90, 0))
	camera.make_current()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Console.INSET
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#d3dae7")
	env.ambient_light_energy = .48
	camera.environment = env
	var key_light := _light(Vector3(-1.3, 2.2, -1.7), Color("#ffdaa4"), 1.65)
	if not reduced:
		key_light.shadow_enabled = true
		key_light.shadow_blur = 1.5
		key_light.directional_shadow_max_distance = 6.0
	_light(Vector3(1.2, 1.7, 1.2), Color("#7dd8ff"), 1.35)
	_panel(room, Vector2(6.4, 2.65), Vector3(0, .85, 1.05), 0.)
	_panel(room, Vector2(4.1, .38), Vector3(0, .195, -.66), Counter.TABLE / Counter.DIMENSIONS.y)

func _panel(room: Texture2D, size_3d: Vector2, at: Vector3, top: float) -> void:
	var wall := MeshInstance3D.new()
	var panel := QuadMesh.new()
	panel.size = size_3d
	wall.mesh = panel
	wall.position = at
	wall.rotation.y = PI
	var finish := ShaderMaterial.new()
	finish.shader = preload("res://shaders/cantina_backdrop.gdshader")
	finish.set_shader_parameter("paint", room)
	finish.set_shader_parameter("top", top)
	finish.set_shader_parameter("flight_cut", true)
	finish.set_shader_parameter("still", reduced)
	finish.set_shader_parameter("sector", SectorCatalog.AVAILABLE.find(pilot.voyage.here().story))
	wall.material_override = finish
	stage.add_child(wall)

func _light(at: Vector3, tint: Color, strength: float) -> DirectionalLight3D:
	var light := DirectionalLight3D.new()
	stage.add_child(light)
	light.light_color = tint
	light.light_energy = strength
	light.look_at_from_position(at, Vector3(0, 1, 0))
	return light

func _select(key: String) -> void:
	_stop()
	if is_instance_valid(actor):
		actor.free()
	selected = key
	for child in crew.get_children():
		child.theme_type_variation = &"SelectedKey" if child.name == key else &""
	var choice := crew.get_node(key) as Button
	choice.grab_focus()
	var info: Array = CREW[key]
	heading.text = "%s   /   %s" % [info[0], info[1]]
	for child in topics.get_children():
		topics.remove_child(child)
		child.queue_free()
	for number: int in info[2]:
		_button(topics, TOPICS[number][0], _ask.bind(number)).name = "Ask%d" % number
	caption.text = "Choose a question to hear a reply. These conversations do not sign or complete jobs."
	availability.hide()
	if not ResourceLoader.exists(ACTOR_PATH):
		availability.text = "Portrait unavailable: sunday_actor.gd is missing."
		availability.show()
		return
	actor = load(ACTOR_PATH).new()
	stage.add_child(actor)
	actor.call("setup", key, reduced)
	actor.call("speak", 0.)

func _stop() -> void:
	sound.caption_only("")
	_talking = false
	if is_instance_valid(actor):
		actor.call("speak", 0.)

func _ask(number: int) -> void:
	if number not in CREW[selected][2]:
		return
	_stop()
	var speaker: String = CREW[selected][0]
	var text: String = TOPICS[number][1]
	caption.text = "%s: %s" % [speaker, text]
	var stream := Takes.recording(number, speaker, text)
	if stream == null:
		sound.caption_only(text)
		caption.text += "\nRecording %03d missing or invalid. Check the Sunday Pay voice pack." % number
		return
	sound.last_caption = text
	sound.last_line = "sunday_%03d" % number
	sound.last_mouth = Audio._repair_mouth(stream.data)
	sound._play(stream, 0., 0.)
	_elapsed = 0.
	_talking = true

func _process(delta: float) -> void:
	if not _talking or sound.paused or not is_visible_in_tree():
		return
	_elapsed += delta
	if sound.speaking and sound.speaker and sound.speaker.playing:
		_elapsed = sound.speaker.get_playback_position()
	var index := floori(_elapsed * 25.)
	_talking = index < sound.last_mouth.size()
	if is_instance_valid(actor):
		actor.call("speak", sound.last_mouth[index] / 255. if _talking else 0.)

func pause(active: bool) -> void:
	_paused = active
	sound.pause(active or watching)
	stage.process_mode = PROCESS_MODE_DISABLED if sound.paused else PROCESS_MODE_INHERIT

func _assignment() -> void:
	_stop()
	var v := pilot.voyage
	if not v.work.registered:
		var task := v.work.post(v.work.grade())
		caption.text = "Station work   /   %s\n%d of %d REP. Return to the counter to continue." % [task, v.work.reputation, v.work.SIGNATURE]
	elif not v.contract.is_empty():
		caption.text = "Cantina contract\n" + Jobs.instructions(v.contract)
	elif not v.board.active.is_empty():
		caption.text = "Current posting\n" + v.board.describe(v.board.active)
	elif v.sunday != null and v.sunday.jo != null:
		caption.text = "Jo    /    %d of 6 crews\n%s" % [v.sunday.jo.crews.size(), v.sunday.instruction(v)]
	elif v.sunday != null and v.sunday.sol != null:
		caption.text = "Sol    /    %d of 6 receipts\n%s" % [v.sunday.sol.receipts.size(), v.sunday.instruction(v)]
	elif v.sunday != null and v.sunday.nell != null:
		caption.text = "Nell    /    %d of 6 time slips\n%s" % [v.sunday.nell.slips.size(), v.sunday.instruction(v)]
	elif v.sunday != null:
		caption.text = "Rill    /    %d of 6 photographs\n%s" % [v.sunday.photos.size(), v.sunday.instruction(v)]
	else:
		caption.text = "No signed job. Meet Rill at Astra Station under Jobs > Sunday Pay, or ask a regular at the counter."

func _toggle_films() -> void:
	_stop()
	films.visible = not films.visible
	crew.visible = not films.visible
	topics.visible = not films.visible
	mission.visible = not films.visible
	watch.text = "Back to crew" if films.visible else "Watch films"
	if films.visible:
		heading.text = "Story spoilers   /   Includes the ending"
		var ship: String = CampaignState.SHIPS[pilot.ship].name if pilot.ship in CampaignState.SHIPS else "No active ship"
		caption.text = "The tow recalls Kit's original Rook. Later flights: %s.\nReplay does not advance the campaign. Esc returns here." % ship
		watch.grab_focus()
	else:
		_select(selected)

func back() -> void:
	if watching:
		return
	if films.visible:
		_toggle_films()
	else:
		closed.emit()

static func has_player() -> bool:
	var script: Script = Cinema
	return script.get_script_method_list().any(func(method: Dictionary) -> bool: return method.name == "play_film")

func _play_film(code: String) -> void:
	if watching or code not in FILMS or not films.is_visible_in_tree():
		return
	if not has_player():
		caption.text = "Film player unavailable. This build needs Sunday Pay theater support."
		return
	var cinema = Cinema.new()
	watching = true
	pause(_paused)
	# The player resolves the pack version and hull-specific Theater path.
	var hull := "rook" if code == "A1" else pilot.ship
	await cinema.play_film(self, code, hull, sound.suppressed or sound.voice_level == 0)
	watching = false
	pause(_paused)
	if is_visible_in_tree():
		(films.get_node(code) as Button).grab_focus()
