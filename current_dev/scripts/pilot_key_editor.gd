extends VBoxContainer
## Stage edits until the pilot applies them. Pressing a key already in use
## twice swaps the two assignments, without ever leaving an action unbound.

signal finished(keys: Dictionary)

const Bindings := preload("res://scripts/pilot_bindings.gd")
const Console := preload("res://scripts/flight_console_theme.gd")
const HINT := "Select a key, then press its replacement.  Esc cancels capture.  Mouse buttons stay active."

var keys: Dictionary
var _original: Dictionary
var _buttons: Dictionary[String, Button] = {}
var _labels: Dictionary[String, String] = {}
var _status := Label.new()
var _apply: Button
var _waiting := ""
var _swap_code := 0

func _init(saved: Dictionary = {}) -> void:
	keys = Bindings.validated(saved)
	if keys.is_empty():
		keys = Bindings.defaults()
	_original = keys.duplicate()

func _ready() -> void:
	name = "PilotKeyEditor"
	add_theme_constant_override("separation", 16)
	var header := HBoxContainer.new()
	add_child(header)
	_label(header, "Keyboard controls", 34, Console.PAPER)
	var tip := _label(header, "PHYSICAL KEYS    /    ALL PILOTS", 16, Console.ICE)
	tip.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	var panels := HBoxContainer.new()
	panels.add_theme_constant_override("separation", 18)
	add_child(panels)
	for section: String in Bindings.GROUPS:
		var panel := PanelContainer.new()
		panel.add_theme_stylebox_override("panel", Console.well(Console.INSET, Console.LINE, 18, 16))
		panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		panels.add_child(panel)
		var list := VBoxContainer.new()
		list.add_theme_constant_override("separation", 9)
		panel.add_child(list)
		_label(list, section.to_upper(), 17, Console.ICE)
		for item: Array in Bindings.GROUPS[section]:
			var id: String = item[0]
			var row := HBoxContainer.new()
			list.add_child(row)
			_labels[id] = item[1]
			_label(row, _labels[id], 18, Console.PAPER)
			var button := _button(row, "", listen.bind(id))
			button.name = id
			button.custom_minimum_size = Vector2(155, 43)
			button.clip_text = true
			_buttons[id] = button
	_status.add_theme_stylebox_override("normal", Console.well(Console.INSET, Console.LINE, 14, 12))
	add_child(_status)
	var actions := HBoxContainer.new()
	add_child(actions)
	_button(actions, "CANCEL", func() -> void: finished.emit({}))
	_button(actions, "RESTORE DEFAULTS", _defaults)
	var spacer := Control.new()
	spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	actions.add_child(spacer)
	_apply = _button(actions, "APPLY CONTROLS", func() -> void: finished.emit(keys.duplicate()))
	_apply.theme_type_variation = &"CommandKey"
	_refresh()
	_buttons["strafe_up"].grab_focus()

func _label(parent: Control, content: String, pixels: int, ink: Color) -> Label:
	var label := Label.new()
	label.text = content
	label.add_theme_color_override("font_color", ink)
	label.add_theme_font_size_override("font_size", pixels)
	if pixels >= 24:
		label.add_theme_font_override("font", Console.typeface(0.72))
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	parent.add_child(label)
	return label

func _button(parent: Control, text: String, action: Callable) -> Button:
	var button := Button.new()
	button.text = text
	button.custom_minimum_size = Vector2(244, 48)
	button.pressed.connect(func() -> void: SynthAudio.play_ui(get_tree(), "ui_click"))
	button.pressed.connect(action)
	parent.add_child(button)
	return button

func _refresh(hint := HINT) -> void:
	_status.text = hint
	_status.add_theme_color_override("font_color", Console.GOLD if not _waiting.is_empty() else Console.SECONDARY)
	_apply.disabled = keys == _original or not _waiting.is_empty()
	for id: String in _buttons:
		var key := _buttons[id]
		key.text = "PRESS KEY" if id == _waiting else Bindings.key_name(keys[id])
		key.theme_type_variation = &"SelectedKey" if id == _waiting or keys[id] != _original[id] else &""
		key.tooltip_text = "%s  /  %s" % [_labels[id], key.text]

func _defaults() -> void:
	keys = Bindings.defaults()
	listen("")

func listen(action: String) -> void:
	if _waiting == action:
		action = ""
	_waiting = action
	_swap_code = 0
	if action.is_empty():
		_refresh()
	else:
		var suffix := "Click again to cancel." if action == "pause" else "Esc cancels."
		_refresh("Press a key for %s.  %s" % [_labels[action], suffix])

func _input(event: InputEvent) -> void:
	if not is_visible_in_tree() or not event is InputEventKey or not event.pressed:
		return
	var code: int = event.physical_keycode if event.physical_keycode else event.keycode
	if _waiting.is_empty() and code != KEY_ESCAPE:
		return
	get_viewport().set_input_as_handled()
	if event.echo:
		return
	if _waiting.is_empty():
		finished.emit({})
	elif code == KEY_ESCAPE and _waiting != "pause":
		listen("")
	elif Bindings.valid_code(_waiting, code):
		_assign(code)
	else:
		_refresh("This key is unavailable.  Choose another key.")

func _assign(code: int) -> void:
	var conflict := Bindings.conflict(keys, _waiting, code)
	var staged := keys.duplicate()
	staged[_waiting] = code
	if not conflict.is_empty():
		staged[conflict] = keys[_waiting]
		if Bindings.validated(staged).is_empty():
			_refresh("%s is used by %s.  Choose a different key." % [Bindings.key_name(code), _labels[conflict]])
			return
		if _swap_code != code:
			_swap_code = code
			_refresh("Press %s again to swap %s with %s, or choose another key." % [
				Bindings.key_name(code), _labels[conflict], _labels[_waiting]])
			return
	keys = staged
	listen("")
