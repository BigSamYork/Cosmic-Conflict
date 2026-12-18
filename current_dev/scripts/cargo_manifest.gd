extends ColorRect
## Modal over a paused flight. The pilot chooses exactly which stack to vent.
signal discard(good: String, amount: int)
signal closed
const Console := preload("res://scripts/flight_console_theme.gd")
const Voyage := preload("res://scripts/star_voyage.gd")
var port := VBoxContainer.new()
var confirm := ""

func setup(pilot: CampaignState) -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	theme = Console.build()
	color = Color("#02070dc9")
	var center := CenterContainer.new()
	add_child(center)
	center.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	var frame := PanelContainer.new()
	center.add_child(frame)
	frame.add_theme_stylebox_override("panel", Console.well(Console.BACK, Console.LINE, 28, 22))
	frame.custom_minimum_size.x = 868
	frame.add_child(port)
	port.add_theme_constant_override("separation", 13)
	refresh(pilot)

func _label(base: Control, value: String, size_px := 20, ink := Console.PAPER) -> void:
	var label := Label.new()
	base.add_child(label)
	label.text = value
	label.size_flags_horizontal = SIZE_EXPAND_FILL
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", size_px)
	label.add_theme_color_override("font_color", ink)

func _button(base: Control, caption: String, handler: Callable, width := 0) -> Button:
	var b := Button.new()
	base.add_child(b)
	b.text = caption
	b.custom_minimum_size = Vector2(width, 53)
	b.pressed.connect(handler)
	return b

func refresh(pilot: CampaignState, error := "") -> void:
	for child in port.get_children():
		port.remove_child(child)
		child.queue_free()
	var v := pilot.voyage
	_label(port, "Cargo hold     /     %d of %d t" % [v.hold_used(), v.capacity(pilot.ship)], 31)
	_label(port, "Dumping a stack is permanent. Sealed freight cancels its contract.", 19, Console.SECONDARY)
	if v.cargo.is_empty():
		_label(port, "All cargo bays clear.", 20, Console.ICE)
	else:
		var view := ScrollContainer.new()
		view.custom_minimum_size.y = mini(7, v.cargo.size()) * 64
		view.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
		view.follow_focus = true
		port.add_child(view)
		var rows := VBoxContainer.new()
		rows.size_flags_horizontal = SIZE_EXPAND_FILL
		view.add_child(rows)
		for good: String in v.cargo:
			var row := HBoxContainer.new()
			rows.add_child(row)
			var amount := int(v.cargo[good])
			_label(row, "%s      ·      %d t" % [Voyage.GOODS[good][0], amount], 22, Console.ICE)
			if good != "freight":
				_button(row, "Jettison 1 t", discard.emit.bind(good, 1), 170)
			if amount > 1 or good == "freight":
				var text := "Void contract" if good == "freight" else "Jettison all"
				if confirm == good:
					_button(row, "Confirm loss", discard.emit.bind(good, amount), 190).theme_type_variation = "CommandKey"
				else:
					_button(row, text, _ask.bind(pilot, good), 190)
	if not error.is_empty():
		_label(port, error, 17, Console.GOLD)
	_button(port, "Close hold", closed.emit).grab_focus()

func _ask(pilot: CampaignState, good: String) -> void:
	confirm = good
	refresh(pilot)

func _input(event: InputEvent) -> void:
	if event.is_action_pressed("cargo_hold") or event.is_action_pressed("pause"):
		get_viewport().set_input_as_handled()
		closed.emit()
