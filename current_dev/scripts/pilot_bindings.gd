extends RefCounted
## Physical keys are shared by the cockpit, surface excursions and hangar.
## The two mouse bindings are always available, including after a remap.

const GROUPS := {
	"Piloting": [
		["strafe_up", "Thrust up / walk forward", KEY_W],
		["strafe_left", "Thrust left", KEY_A],
		["strafe_down", "Thrust down / walk back", KEY_S],
		["strafe_right", "Thrust right", KEY_D],
		["throttle_up", "Increase throttle", KEY_E],
		["throttle_down", "Decrease throttle", KEY_Q],
		["autopilot", "Toggle autopilot", KEY_P],
		["precision_hold", "Hold flight line", KEY_F],
		["evade", "Evasive dash", KEY_SHIFT],
		["barrel_roll", "Barrel roll", KEY_B],
		["cargo_hold", "Cargo hold", KEY_J],
		["camera_view", "Cockpit / chase view", KEY_KP_0],
	],
	"Weapons & reactor": [
		["primary", "Primary fire  /  LMB", KEY_CTRL],
		["secondary", "Secondary fire", KEY_SPACE],
		["countermeasures", "Chaff & flares", KEY_C],
		["heat_governor", "Thermal governor", KEY_V],
		["shield_surge", "Shield surge", KEY_X],
		["radar_range", "Radar range", KEY_R],
		["boss_intel", "Repeat boss recon", KEY_I],
		["power_balanced", "Balanced power", KEY_0],
		["power_weapons", "Weapons power", KEY_1],
		["power_shields", "Shield power", KEY_2],
		["power_engines", "Engine power", KEY_3],
	],
	"Surface & systems": [
		["surface_use", "Land / interact", KEY_L],
		["next_waypoint", "Next waypoint", KEY_TAB],
		["pause", "Pause  /  RMB", KEY_ESCAPE],
		["fullscreen", "Fullscreen", KEY_F11],
		["graphics_cycle", "Cycle graphics", KEY_G],
		["graphics_down", "Lower graphics", KEY_BRACKETLEFT],
		["graphics_up", "Raise graphics", KEY_BRACKETRIGHT],
		["debug", "Developer panel", KEY_QUOTELEFT],
		["hangar_1", "Hangar view 1", KEY_1],
		["hangar_2", "Hangar view 2", KEY_2],
		["hangar_3", "Hangar view 3", KEY_3],
		["hangar_4", "Hangar view 4", KEY_4],
	],
}
const MOUSE := {"primary": MOUSE_BUTTON_LEFT, "pause": MOUSE_BUTTON_RIGHT}
const SHARED := ["strafe_up", "strafe_left", "strafe_right", "strafe_down", "pause",
	"fullscreen", "graphics_cycle", "graphics_down", "graphics_up", "debug"]
static var _captions: Dictionary = {}
static var _assigned: Array = []

static func defaults() -> Dictionary:
	var result := {}
	for group: Array in GROUPS.values():
		for row: Array in group:
			result[row[0]] = row[2]
	return result

static func key_name(code: int) -> String:
	if code == KEY_KP_0:
		return "NUM 0"
	var keyboard := code
	if DisplayServer.get_name() != "headless" and not OS.has_feature("mobile"):
		keyboard = DisplayServer.keyboard_get_keycode_from_physical(code)
	var label := OS.get_keycode_string(keyboard if keyboard else code).to_upper()
	match label:
		"ESCAPE": return "ESC"
		"CONTROL": return "CTRL"
		"BRACKETLEFT", "BRACELEFT": return "["
		"BRACKETRIGHT", "BRACERIGHT": return "]"
		"QUOTELEFT": return "`"
	return label

static func caption(action: String) -> String:
	if _captions.is_empty():
		var keys := defaults()
		for id: String in keys:
			_captions[id] = key_name(keys[id])
	return _captions.get(action, "?")

static func movement_caption() -> String:
	var labels := PackedStringArray([caption("strafe_up"), caption("strafe_left"),
		caption("strafe_down"), caption("strafe_right")])
	return "".join(labels) if "".join(labels).length() == 4 else " / ".join(labels)

# In-game dialogs can also use the spare arrows and Enter. Do not let the
# engine's ui_* actions reuse a pilot binding, or keep Space after a remap.
static func spare(code: Key) -> bool:
	return code not in _assigned

static func allow_ui_fallback(event: InputEvent) -> bool:
	if not event is InputEventKey:
		return true
	var code: Key = event.physical_keycode if event.physical_keycode else event.keycode
	return code in [KEY_LEFT, KEY_RIGHT, KEY_UP, KEY_DOWN, KEY_ENTER, KEY_KP_ENTER] and spare(code)

static func menu_cancel(event: InputEvent) -> bool:
	return event.is_action_pressed("pause") or (event.is_action_pressed("ui_cancel") and allow_ui_fallback(event))

static func conflict(keys: Dictionary, action: String, code: int) -> String:
	# The four camera presets can share keys with in-flight commands, but
	# never with hangar pan or the global shortcuts that also run in menus.
	for other: String in keys:
		if other == action or keys[other] != code:
			continue
		if action in SHARED or other in SHARED or action.begins_with("hangar_") == other.begins_with("hangar_"):
			return other
	return ""

static func valid_code(action: String, code: int) -> bool:
	return code > 0 and code < KEY_UNKNOWN and (code != KEY_ESCAPE or action == "pause") \
		and not OS.get_keycode_string(code).is_empty()

static func validated(overrides: Dictionary) -> Dictionary:
	var keys := defaults()
	for action: String in keys:
		if overrides.has(action):
			var code: Variant = overrides[action]
			if typeof(code) != TYPE_INT or not valid_code(action, code):
				return {}
			keys[action] = code
	for action: String in keys:
		if not conflict(keys, action, keys[action]).is_empty():
			return {}
	return keys

static func install(overrides: Dictionary = {}) -> void:
	var keys := validated(overrides)
	if keys.is_empty():
		keys = defaults()
	_assigned = keys.values()
	for action: String in keys:
		if not InputMap.has_action(action):
			InputMap.add_action(action)
		for binding in InputMap.action_get_events(action):
			if binding is InputEventKey:
				InputMap.action_erase_event(action, binding)
		var key := InputEventKey.new()
		key.physical_keycode = keys[action]
		InputMap.action_add_event(action, key)
		_captions[action] = key_name(keys[action])
		if MOUSE.has(action):
			var button := InputEventMouseButton.new()
			button.button_index = MOUSE[action]
			if not InputMap.action_has_event(action, button):
				InputMap.action_add_event(action, button)
