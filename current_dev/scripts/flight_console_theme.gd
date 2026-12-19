extends RefCounted
## Shared finishes for the flat console. The glass projections use their
## own font metrics and have a separate optical response.

const PAPER := Color("#e9f2f6")
const SECONDARY := Color("#afc2cd")
const ICE := Color("#9be2f1")
const GOLD := Color("#ffc582")
const LINE := Color("#354b5b")
const BACK := Color("#0a141eff")
const INSET := Color("#060f18")

# Controls are rebuilt after an order. Prefer stable action names over prices.
static func focus_key(control: Control) -> String:
	if control == null:
		return ""
	if not str(control.name).begins_with("@"):
		return str(control.name)
	if control is Button:
		return control.text
	return ""

static func restore_focus(root: Control, key: String) -> void:
	if key.is_empty():
		return
	for element: Control in root.find_children("*", "Control", true, false):
		if element.focus_mode != Control.FOCUS_NONE and element.is_visible_in_tree() and focus_key(element) == key:
			if not (element is BaseButton and element.disabled):
				element.grab_focus()
				return

static func select_key(key: Button) -> void:
	key.theme_type_variation = &"SelectedKey"
	var underline := ColorRect.new()
	underline.color = ICE
	underline.mouse_filter = Control.MOUSE_FILTER_IGNORE
	key.add_child(underline)
	underline.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	underline.offset_left = 10
	underline.offset_right = -10
	underline.offset_top = -5
	underline.offset_bottom = -2

# A small nine-slice keeps the lit upper lip, gasket and underside the
# same width on a short selector and on a full-width command key.
static func keycap(face: Color, trim: Color, down := false) -> StyleBoxTexture:
	const SIDE := 28
	var image := Image.create(SIDE, SIDE, false, Image.FORMAT_RGBA8)
	for y in SIDE:
		var shade := face.lerp(Color("#08111a"), 0.24 * y / (SIDE - 1.0))
		if down:
			shade = face.lerp(Color.BLACK, 0.35 * exp(-float(y) * 0.30))
		for x in SIDE:
			var side := mini(x, SIDE - 1 - x)
			var c := shade
			if side == 0:
				c = trim.darkened(0.31)
			if y == 0:
				c = trim.darkened(0.50) if down else trim
			elif y == 1 and side > 0:
				c = shade.darkened(0.45) if down else shade.lightened(0.085)
			elif y == SIDE - 2:
				c = trim if down else shade.darkened(0.28)
			elif y == SIDE - 1:
				c = Color("#03090e")
			if side + mini(y, SIDE - 1 - y) < 2:
				c.a = 0.0
			image.set_pixel(x, y, c)
	var style := StyleBoxTexture.new()
	style.texture = ImageTexture.create_from_image(image)
	for side in [SIDE_TOP, SIDE_LEFT, SIDE_BOTTOM, SIDE_RIGHT]:
		style.set_texture_margin(side, 4)
		style.set_content_margin(side, 13 if side == SIDE_LEFT or side == SIDE_RIGHT else 3)
	return style

static func well(fill: Color, edge: Color, x := 0, y := 0) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = fill
	style.border_color = edge
	style.set_border_width_all(1)
	style.set_corner_radius_all(3)
	style.content_margin_left = x
	style.content_margin_right = x
	style.content_margin_top = y
	style.content_margin_bottom = y
	return style

static func typeface(weight: float) -> FontVariation:
	var face := FontVariation.new()
	face.base_font = ThemeDB.fallback_font
	face.variation_embolden = weight
	return face

# The switch has a physical slider as well as a change of color. It stays
# identifiable on a monochrome display or in a color-deficient view.
static func rocker(active: bool) -> Texture2D:
	var image := Image.create(36, 20, false, Image.FORMAT_RGBA8)
	image.fill(Color("#030b10"))
	image.fill_rect(Rect2i(1, 1, 34, 18), Color("#3c7681") if active else LINE)
	image.fill_rect(Rect2i(2, 2, 32, 16), Color("#15404a") if active else INSET)
	var x := 19 if active else 3
	image.fill_rect(Rect2i(x, 3, 14, 14), ICE if active else Color("#738696"))
	image.fill_rect(Rect2i(x, 3, 14, 1), PAPER)
	image.fill_rect(Rect2i(x, 15, 14, 2), Color("#405769"))
	return ImageTexture.create_from_image(image)

static func build() -> Theme:
	var theme := Theme.new()
	theme.default_font_size = 18
	var panel := well(BACK, Color("#435968"))
	panel.border_width_top = 2
	panel.shadow_color = Color("#02060894")
	panel.shadow_size = 11
	panel.shadow_offset = Vector2(0, 5)
	theme.set_stylebox("panel", "PanelContainer", panel)
	var focus := well(Color.TRANSPARENT, GOLD)
	focus.set_border_width_all(2)
	focus.draw_center = false
	var quiet := keycap(Color("#1e3242"), Color("#516b7b"))
	var lit := keycap(Color("#28495b"), Color("#90c6d4"))
	var pressed := keycap(Color("#142c39"), ICE, true)
	var off := keycap(Color("#101c27"), Color("#32424e"), true)
	var weight := typeface(0.32)
	for type in ["Button", "OptionButton"]:
		theme.set_stylebox("normal", type, quiet)
		theme.set_stylebox("hover", type, lit)
		theme.set_stylebox("pressed", type, pressed)
		theme.set_stylebox("hover_pressed", type, pressed)
		theme.set_stylebox("disabled", type, off)
		theme.set_stylebox("focus", type, focus)
		theme.set_font("font", type, weight)
		theme.set_color("font_color", type, PAPER)
		theme.set_color("font_disabled_color", type, Color("#899fab"))
		theme.set_color("font_hover_color", type, Color.WHITE)
		theme.set_color("font_pressed_color", type, ICE)
		theme.set_color("font_focus_color", type, GOLD)
	theme.set_type_variation("CommandKey", "Button")
	theme.set_stylebox("normal", "CommandKey", keycap(Color("#175067"), Color("#74b9c9")))
	theme.set_stylebox("hover", "CommandKey", keycap(Color("#1d6376"), ICE))
	theme.set_color("font_color", "CommandKey", Color("#edfaff"))
	theme.set_font("font", "CommandKey", typeface(0.60))
	theme.set_type_variation("SelectedKey", "Button")
	theme.set_stylebox("normal", "SelectedKey", keycap(Color("#194451"), ICE, true))
	theme.set_stylebox("hover", "SelectedKey", keycap(Color("#255666"), PAPER, true))
	theme.set_color("font_color", "SelectedKey", ICE)
	theme.set_font("font", "SelectedKey", typeface(0.58))
	theme.set_constant("separation", "HBoxContainer", 10)
	theme.set_constant("separation", "VBoxContainer", 6)
	theme.set_constant("h_separation", "CheckBox", 10)
	theme.set_icon("checked", "CheckBox", rocker(true))
	theme.set_icon("unchecked", "CheckBox", rocker(false))
	theme.set_color("font_color", "CheckBox", SECONDARY)
	theme.set_color("font_pressed_color", "CheckBox", ICE)
	theme.set_color("font_hover_pressed_color", "CheckBox", PAPER)
	theme.set_stylebox("focus", "CheckBox", focus)
	var thumb := Image.create(14, 24, false, Image.FORMAT_RGBA8)
	thumb.fill(Color("#051019"))
	thumb.fill_rect(Rect2i(1, 1, 12, 21), Color("#96bbc6"))
	thumb.fill_rect(Rect2i(1, 1, 12, 2), Color.WHITE)
	for x in [5, 8]:
		thumb.fill_rect(Rect2i(x, 7, 1, 10), Color("#405866"))
	theme.set_icon("grabber", "HSlider", ImageTexture.create_from_image(thumb))
	thumb.fill_rect(Rect2i(1, 1, 12, 21), GOLD)
	theme.set_icon("grabber_highlight", "HSlider", ImageTexture.create_from_image(thumb))
	theme.set_stylebox("slider", "HSlider", well(INSET, LINE, 1, 5))
	theme.set_stylebox("grabber_area", "HSlider", well(Color("#377f90"), Color("#509cad"), 1, 5))
	theme.set_stylebox("grabber_area_highlight", "HSlider", well(Color("#4d9cb1"), ICE, 1, 5))
	theme.set_stylebox("focus", "HSlider", focus)
	for type in ["LineEdit", "TextEdit"]:
		var recessed := well(INSET, LINE, 13, 8)
		theme.set_stylebox("normal", type, recessed)
		theme.set_stylebox("read_only", type, recessed)
		theme.set_stylebox("focus", type, focus)
		theme.set_color("font_color", type, PAPER)
		theme.set_color("font_placeholder_color", type, SECONDARY)
		theme.set_color("font_readonly_color", type, Color("#d3e2e8"))
		theme.set_color("caret_color", type, ICE)
	theme.set_stylebox("scroll", "VScrollBar", well(Color("#061018"), LINE, 8, 0))
	theme.set_stylebox("grabber", "VScrollBar", well(Color("#577c8e"), Color("#82a5b5"), 7, 9))
	theme.set_stylebox("grabber_highlight", "VScrollBar", well(ICE, PAPER, 7, 9))
	theme.set_stylebox("grabber_pressed", "VScrollBar", well(GOLD, PAPER, 7, 9))
	theme.set_stylebox("panel", "PopupMenu", well(BACK, LINE, 6, 6))
	theme.set_stylebox("hover", "PopupMenu", well(Color("#204459"), ICE))
	theme.set_color("font_color", "PopupMenu", PAPER)
	theme.set_constant("v_separation", "PopupMenu", 13)
	return theme
