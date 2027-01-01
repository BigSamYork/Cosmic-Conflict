class_name FlightHUD
extends Control

signal launch_requested
signal resume_requested
signal title_requested
signal opening_requested
signal prologue_requested
signal quit_requested
signal setting_changed(key: String, value: Variant)
signal mission_requested
signal continue_requested
signal purchase_requested(item: String)
signal secondary_selected(weapon: String)
signal depart_requested
signal sector_selected(sector: String)
signal sector_cancelled
signal debug_action(action: String)
signal hall_requested
signal named_games_requested
signal cargo_requested
signal port_requested(action: String, arg: Variant, count: int)
signal hangar_view_toggled(active: bool)
signal hangar_camera_selected(preset: int)
signal station_tab_requested(tab: String)
signal station_audio_created(audio: Node)

const WHITE := Color("#e5f2f2")
const Console := preload("res://scripts/flight_console_theme.gd")
const PilotBindings := preload("res://scripts/pilot_bindings.gd")
const PilotKeyEditor := preload("res://scripts/pilot_key_editor.gd")
const MarketPreview := preload("res://scripts/market_preview.gd")
const MUTED := Console.SECONDARY
const AMBER := Color("#ffa65c")
const CYAN := Color("#70e2e7")

const FlightLabels := preload("res://scripts/flight_label_layout.gd")
const TouchControls := preload("res://scripts/android_flight_controls.gd")
const GLASS_INK := Color("#02111be8")
const FLIGHT_AMBER := Color("#ffcb84")
const FLIGHT_PALE := Color("#eafaff")
const FLIGHT_RED := Color("#ff8878")
const INCOMING_SIZE := Vector2(48, 48)

var flight_labels := FlightLabels.new()
var touch_controls: TouchControls
var impact_reflection := ColorRect.new()

var flight: FlightState
var mode: String = "title"
var cursor: Vector2 = Vector2(960, 540)
var show_target_ranges := false
var show_target_text := true
var friendly_aim := false
var contacts: Array[Dictionary] = []
var hoop_labels: Array[Vector2] = []
var guide_center := Vector2.ZERO
var guide_radius := 0.0
var guide_progress := 0.0
var guide_locked := false
var radar_contacts: Array[Dictionary] = []
var sensors := FlightDeckSensors.new()
var lead_marker := Vector2.ZERO
var show_lead := false
var hostile_bearing := Vector2.ZERO
var salvage_bearing := false
var incoming: Array[Vector2] = []
var salvage_contacts: Array[Vector2] = []
var blast_warning: bool = false
var tractor_active: bool = false
var web_warning: bool = false
var radar_jam: float = 0.0
var thermal_warning: bool = false
var vent_warning: bool = false
var frost_warning: bool = false
var gate_warning: bool = false
var lightning_warning := false
var acid_warning: bool = false
var in_transit: bool = false
const EncounterTransit := preload("res://scripts/encounter_transit.gd")
var passage: EncounterTransit
var transit_skip: Rect2
var transit_pause: Rect2
var chase_active := false
var transit_seconds: int = 0
var menu: PanelContainer
var station_nav: PanelContainer
var station_status_label: Label
var market_hull_label: Label
var market_repair_label: Label
var market_preview_node: MarketPreview
var last_preview_damage_bucket: int = -1
var preview_frames: Dictionary[String, Rect2] = {}
var message: String = ""
var message_until: float = 0.0
var graphics_level: Label
var graphics_timer := Timer.new()
var story_caption := ""
var story_speaker := ""
var radio_speaker := ""
var radio_caption := ""
var story_seconds := 0.0
var fps: float = 60.0
var settings: Dictionary = {}
var font: Font
var heading_font: Font
var title_font: Font
var credits_text: String = ""
var campaign: CampaignState
var station_tab: String = "market"
var ship_page := "fleet"
var port_views := {}
var station_history: Array[String] = []
var station_focus := {}
var back_action := Callable()
var title_preview := ""
var sunday_pay := true
var has_named_games := false
var selected_slot := ""
var save_draft := ""
var hall_assisted := false
var hall_scroll := 0
var title_cameras := false
var space_checkpoint := false
var first_ship_tip := false
var hangar_cam_index: int = 0
var can_resume: bool = false
var phase_title: String = "01 // CANYON APPROACH"
var objective: String = "DISABLE TURRETS / SHOOT OR EVADE MISSILES"
var fork_notice := ""
var release_fire_hint := false
var boss_fraction: float = -1.0
var boss_warning := ""
var instrument_viewport: SubViewport
var instrument_canvas: CockpitInstruments
var instrument_panels: Node2D
var cockpit_livery: ShaderMaterial
var displayed_static := false
var rail_lit := false
var next_instrument_update: int = 0
var instruments_active: bool = false
var displayed_ammo: int = -1
var displayed_hull: int = -1
var displayed_shields: int = -1
var displayed_incoming: int = -1
var displayed_power: String = ""
var displayed_overheat: bool = false
var displayed_evasion: bool = false
var displayed_combo: int = 1
var displayed_secondary: String = ""
var displayed_flares: int = -1

func _menu_stack(width: float = 620.0, y: float = 180.0, x: float = 110.0, pad: int = 24, gap: int = 12, keep_station_nav: bool = false) -> VBoxContainer:
	back_action = Callable()
	queue_redraw()
	if not keep_station_nav and station_nav != null:
		station_nav.hide()
		station_status_label = null
	market_hull_label = null
	market_repair_label = null
	market_preview_node = null
	menu.visible = true
	for child in menu.get_children():
		menu.remove_child(child)
		child.queue_free()
	menu.position = Vector2(x, y)
	menu.custom_minimum_size = Vector2(width, 0)
	menu.size = menu.custom_minimum_size
	# Consecutive screens can have exactly the same intrinsic size. A
	# deferred fit also runs when no minimum_size_changed signal fires.
	_fit_menu.call_deferred()
	var margin := MarginContainer.new()
	for side in ["left", "right", "top", "bottom"]:
		margin.add_theme_constant_override("margin_" + side, pad)
	menu.add_child(margin)
	var stack := VBoxContainer.new()
	stack.add_theme_constant_override("separation", gap)
	margin.add_child(stack)
	return stack

func _fit_station_nav() -> void:
	if station_nav != null and station_nav.visible:
		station_nav.reset_size()
		var hud_w := size.x if size.x > 0.0 else 1920.0
		station_nav.position = Vector2(maxf(24.0, hud_w - station_nav.size.x - 24.0), 12.0)

func _fit_menu() -> void:
	if menu.visible:
		menu.reset_size()
		if mode == "title" or (mode == "market" and station_tab == "hangar"):
			var hud_w := size.x if size.x > 0.0 else 1920.0
			menu.position.x = maxf(24.0, hud_w - menu.size.x - 24.0)
		queue_redraw()
	_fit_station_nav()

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	resized.connect(func() -> void:
		if mode == "market" and station_tab == "hangar" and menu != null:
			var hud_w := size.x if size.x > 0.0 else 1920.0
			menu.position.x = maxf(24.0, hud_w - menu.size.x - 24.0)
		_fit_station_nav()
		queue_redraw())
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	font = ThemeDB.fallback_font
	heading_font = Console.typeface(0.44)
	title_font = Console.typeface(0.72)
	theme = Console.build()
	menu = PanelContainer.new()
	menu.position = Vector2(110, 245)
	menu.size = Vector2(620, 0)
	menu.z_index = 20
	menu.minimum_size_changed.connect(_fit_menu, CONNECT_DEFERRED)
	add_child(menu)
	station_nav = PanelContainer.new()
	station_nav.name = "StationUpperRightNav"
	station_nav.z_index = 25
	station_nav.hide()
	station_nav.minimum_size_changed.connect(_fit_station_nav, CONNECT_DEFERRED)
	add_child(station_nav)
	move_child(station_nav, menu.get_index())
	get_viewport().gui_focus_changed.connect(_remember_content_focus)
	graphics_level = _add_label(self, "", 21, Console.ICE)
	graphics_level.name = "GraphicsLevel"
	graphics_level.mouse_filter = Control.MOUSE_FILTER_IGNORE
	graphics_level.z_index = 30
	graphics_level.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	graphics_level.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	graphics_level.add_theme_stylebox_override("normal", Console.well(Console.BACK, Console.LINE, 14, 6))
	graphics_level.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	graphics_level.offset_left = 30
	graphics_level.offset_right = 324
	graphics_level.offset_top = -69
	graphics_level.offset_bottom = -21
	graphics_level.hide()
	graphics_timer.one_shot = true
	graphics_timer.timeout.connect(graphics_level.hide)
	add_child(graphics_timer)
	impact_reflection.name = "CanopyImpact"
	impact_reflection.mouse_filter = Control.MOUSE_FILTER_IGNORE
	impact_reflection.show_behind_parent = true
	var reflection := ShaderMaterial.new()
	reflection.shader = preload("res://shaders/canopy_impact.gdshader")
	impact_reflection.material = reflection
	impact_reflection.hide()
	add_child(impact_reflection)
	impact_reflection.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_build_instrument_panels()

func _process(_delta: float) -> void:
	impact_reflection.visible = mode == "flight" and flight != null and flight.damage_flash > 0.0
	if impact_reflection.visible:
		var impact := clampf(flight.damage_flash / 0.35, 0.0, 1.0)
		var strength := impact * (0.19 if settings.get("reduced_effects", false) else 0.38 + impact * 0.62)
		impact_reflection.color = Color(Color("#ff713c") if flight.last_hit_hull else Color("#6dd8ff"), strength)
	if mode == "flight": story_seconds = maxf(0, story_seconds - _delta)
	var active: bool = mode in ["flight", "pause", "debug", "notice"]
	if rail_lit and mode != "flight":
		_draw_canopy_rail(Color.BLACK, 0.0)
	instrument_panels.visible = active and not chase_active
	if active and flight != null:
		instrument_panels.transform = CockpitInstruments.artwork_transform(size)
		var now: int = Time.get_ticks_usec()
		var multiplier: int = campaign.combo_multiplier() if campaign != null and not flight.training else 1
		var station: String = campaign.selected_secondary if campaign != null and not flight.training else ""
		var flares: int = campaign.flares if campaign != null and not flight.training else -1
		var immediate: bool = not instruments_active or flight != instrument_canvas.flight or phase_title != instrument_canvas.phase_title or flight.ammo != displayed_ammo or int(flight.hull) != displayed_hull or int(flight.shields) != displayed_shields or incoming.size() != displayed_incoming or flight.power_mode != displayed_power or (flight.overheat_remaining > 0) != displayed_overheat or (flight.evade_remaining > 0) != displayed_evasion or multiplier != displayed_combo or station != displayed_secondary or flares != displayed_flares
		# Restore selected returns on the very first frame clear of interference.
		immediate = immediate or displayed_static != (flight.radar_static_remaining > 0.0) or boss_warning != instrument_canvas.boss_warning or in_transit != instrument_canvas.in_transit
		# Digital instruments refresh at 30 Hz. Controls and the world stay full-rate.
		if immediate or objective != instrument_canvas.objective or release_fire_hint != instrument_canvas.release_fire_hint or (in_transit and transit_seconds != instrument_canvas.transit_seconds) or now >= next_instrument_update:
			next_instrument_update = now + 33333
			displayed_ammo = flight.ammo
			displayed_hull = int(flight.hull)
			displayed_shields = int(flight.shields)
			displayed_incoming = incoming.size()
			displayed_power = flight.power_mode
			displayed_overheat = flight.overheat_remaining > 0
			displayed_evasion = flight.evade_remaining > 0
			displayed_combo = multiplier
			displayed_secondary = station
			displayed_flares = flares
			displayed_static = flight.radar_static_remaining > 0.0
			instrument_canvas.flight = flight
			instrument_canvas.campaign = campaign
			instrument_canvas.phase_title = phase_title
			instrument_canvas.objective = objective
			instrument_canvas.release_fire_hint = release_fire_hint
			instrument_canvas.incoming_count = incoming.size()
			instrument_canvas.blast_warning = blast_warning
			instrument_canvas.tractor_active = tractor_active
			instrument_canvas.web_warning = web_warning
			instrument_canvas.radar_jam = radar_jam
			instrument_canvas.thermal_warning = thermal_warning
			instrument_canvas.vent_warning = vent_warning
			instrument_canvas.frost_warning = frost_warning
			instrument_canvas.gate_warning = gate_warning
			instrument_canvas.acid_warning = acid_warning
			instrument_canvas.in_transit = in_transit
			instrument_canvas.transit_seconds = transit_seconds
			instrument_canvas.reduced_effects = settings.get("reduced_effects", false)
			instrument_canvas.boss_fraction = boss_fraction
			instrument_canvas.boss_warning = boss_warning
			instrument_canvas.show_target_ranges = show_target_ranges
			instrument_canvas.radar_contacts = radar_contacts
			instrument_canvas.scope_range = sensors.range_m
			instrument_canvas.intercept_seconds = sensors.intercept_seconds
			instrument_canvas.collision_seconds = sensors.collision_seconds
			instrument_canvas.escape_side = sensors.escape_side
			instrument_canvas.fps = fps
			instrument_canvas.queue_redraw()
			instrument_viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
	else:
		instrument_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	instruments_active = active
	if mode == "flight":
		queue_redraw()

func _build_instrument_panels() -> void:
	instrument_viewport = SubViewport.new()
	instrument_viewport.name = "CockpitInstrumentAtlas"
	instrument_viewport.size = Vector2i(CockpitInstruments.ATLAS_SIZE)
	instrument_viewport.transparent_bg = true
	instrument_viewport.disable_3d = true
	instrument_viewport.gui_disable_input = true
	add_child(instrument_viewport)
	instrument_canvas = CockpitInstruments.new()
	instrument_canvas.size = CockpitInstruments.ATLAS_SIZE
	instrument_canvas.mouse_filter = Control.MOUSE_FILTER_IGNORE
	instrument_viewport.add_child(instrument_canvas)
	instrument_panels = Node2D.new()
	instrument_panels.name = "ProjectedCockpitDisplays"
	add_child(instrument_panels)
	for kind: String in CockpitInstruments.PANELS:
		var layout: Dictionary = CockpitInstruments.PANELS[kind]
		var quad := PackedVector2Array(layout["corners"])
		var inverse: Basis = CockpitInstruments.inverse_projection(quad)
		var rect: Rect2 = layout["rect"]
		var material := ShaderMaterial.new()
		material.shader = preload("res://shaders/cockpit_display.gdshader")
		material.set_shader_parameter("window_light", layout.light)
		material.set_shader_parameter("inverse_row_0", Vector3(inverse.x.x, inverse.y.x, inverse.z.x))
		material.set_shader_parameter("inverse_row_1", Vector3(inverse.x.y, inverse.y.y, inverse.z.y))
		material.set_shader_parameter("inverse_row_2", Vector3(inverse.x.z, inverse.y.z, inverse.z.z))
		material.set_shader_parameter("atlas_rect", Vector4(rect.position.x / CockpitInstruments.ATLAS_SIZE.x, rect.position.y / CockpitInstruments.ATLAS_SIZE.y, rect.size.x / CockpitInstruments.ATLAS_SIZE.x, rect.size.y / CockpitInstruments.ATLAS_SIZE.y))
		var panel := Polygon2D.new()
		panel.name = kind
		panel.polygon = quad
		panel.texture = instrument_viewport.get_texture()
		panel.material = material
		panel.antialiased = true
		instrument_panels.add_child(panel)

func show_graphics_level(level: String) -> void:
	graphics_level.text = "GRAPHICS   /   " + level
	graphics_level.show()
	graphics_timer.start(2.5)

func show_message(text: String) -> void:
	message = text
	message_until = Time.get_ticks_msec() / 1000.0 + 3.0

func scan_flight_deck(pilot: Camera3D, targets: Array[RangeTarget], missiles: Array[EnemyMissile], pickups: Array[MineralPickup], supplies: Array, tracked: EnemyFighter, view: Camera3D = null) -> void:
	if view == null:
		view = pilot
	sensors.scan(pilot, flight, targets, missiles, pickups, supplies, tracked, cursor, view)
	hostile_bearing = Vector2.ZERO
	if is_instance_valid(tracked) and not tracked.destroyed and flight.radar_static_remaining <= 0:
		track_bearing(view, tracked.global_position)
	radar_contacts = sensors.returns
	show_lead = flight.radar_static_remaining <= 0 and is_instance_valid(sensors.lead_target)
	if show_lead:
		show_lead = not sensors.lead_target.destroyed and not view.is_position_behind(sensors.lead_world)
		if show_lead:
			lead_marker = view.unproject_position(sensors.lead_world)

func track_bearing(view: Camera3D, point: Vector3, salvage := false) -> void:
	hostile_bearing = Vector2.ZERO
	salvage_bearing = salvage
	if view.is_position_behind(point) or not get_viewport_rect().grow(-28).has_point(view.unproject_position(point)):
		# Unprojecting a ship behind the camera mirrors its bearing.
		# Use the local angular error so the chevrons show the correct turn.
		var delta := view.to_local(point)
		var yaw := atan2(delta.x, -delta.z)
		var pitch := atan2(-delta.y, Vector2(delta.x, delta.z).length())
		hostile_bearing = Vector2(yaw, pitch).normalized()

func show_menu(next_mode: String, current_settings: Dictionary) -> void:
	mode = next_mode
	settings = current_settings
	if station_nav != null:
		station_nav.hide()
		station_status_label = null
	menu.visible = mode != "flight"
	if not menu.visible:
		# Don't keep a live chart or cast rendering underneath a flight.
		if is_instance_valid(port_console) and port_console.is_inside_tree():
			port_console.get_parent().remove_child(port_console)
			port_console.queue_free()
			port_console = null
		return
	if mode == "title":
		show_station_hangar(null)
		return
	var stack := _menu_stack(814, 148, 84, 24, 11)
	if mode in ["title_settings", "pause_settings"]:
		_add_label(stack, "Station & flight settings", 32, WHITE)
		_add_settings(stack)
		_control_reference(stack)
		back_action = show_menu.bind("pause", settings) if mode == "pause_settings" else show_station_hangar.bind(null, hangar_cam_index)
		_add_button(stack, "BACK", back_action).grab_focus()
		return
	if mode == "extras":
		_add_label(stack, "Extras", 32, WHITE)
		_add_button(stack, "HALL OF FAME", func() -> void: hall_requested.emit()).grab_focus()
		_add_button(stack, "REPLAY OPENING: THE LONG TOW", func() -> void: opening_requested.emit())
		_add_button(stack, "PROLOGUE: TWO KNOCKS HOME", func() -> void: prologue_requested.emit())
		_add_button(stack, "CREDITS", show_menu.bind("credits", settings))
		back_action = show_station_hangar.bind(null, hangar_cam_index)
		_add_button(stack, "BACK", back_action)
		return
	if mode == "credits":
		_add_label(stack, "ASTRA RESCUE COMMAND", 16, CYAN)
		_add_label(stack, "Credits & licenses", 34, WHITE)
		var legal := TextEdit.new()
		legal.custom_minimum_size = Vector2(0, 560)
		legal.editable = false
		legal.text = credits_text
		legal.wrap_mode = TextEdit.LINE_WRAPPING_BOUNDARY
		legal.add_theme_font_size_override("font_size", 19)
		legal.add_theme_constant_override("line_spacing", 3)
		stack.add_child(legal)
		back_action = show_menu.bind("extras", settings)
		_add_button(stack, "BACK", back_action).grab_focus()
		return
	if mode == "pause":
		_pause_readout(stack)
		_add_button(stack, "SETTINGS & CONTROLS", show_menu.bind("pause_settings", settings))
		_add_button(stack, "RETURN TO MAIN MENU", func() -> void: title_requested.emit())
		return
	else:
		_training_debrief(stack)
	_add_settings(stack)
	_control_reference(stack)
	var footer := _row(stack)
	_add_button(footer, "RETURN TO MAIN MENU", func() -> void: title_requested.emit())
	var exit := _add_button(footer, "EXIT", func() -> void: quit_requested.emit())
	exit.size_flags_horizontal = Control.SIZE_SHRINK_END
	exit.custom_minimum_size.x = 128

func _row(parent: Control, gap := 10) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", gap)
	parent.add_child(row)
	return row

func _inset(parent: Control, gap := 6, pad := 12) -> VBoxContainer:
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", Console.well(Console.INSET, Console.LINE, 16, pad))
	parent.add_child(panel)
	var stack := VBoxContainer.new()
	stack.add_theme_constant_override("separation", gap)
	panel.add_child(stack)
	return stack

func _primary(button: Button) -> void:
	button.theme_type_variation = &"CommandKey"
	button.custom_minimum_size.y = 50
	button.grab_focus()

func _title_tabs(nav: HBoxContainer) -> void:
	var heading := _add_label(nav, "ASTRA STATION", 14, CYAN)
	heading.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	heading.custom_minimum_size.x = 118
	var resume: Button
	if can_resume:
		resume = _station_key(nav, "CONTINUE", false, func() -> void: continue_requested.emit())
	var start := _station_key(nav, "NEW OPERATION", false, func() -> void: mission_requested.emit())
	(resume if can_resume else start).grab_focus()
	if has_named_games:
		_station_key(nav, "LOAD GAME", false, func() -> void: named_games_requested.emit())
	_station_key(nav, "TRAINING", false, func() -> void: launch_requested.emit())
	_station_key(nav, "SETTINGS", false, func() -> void: show_menu("title_settings", settings))
	_station_key(nav, "EXTRAS", false, show_menu.bind("extras", settings))
	_station_key(nav, "EXIT", false, func() -> void: quit_requested.emit())

func _paired_metrics(parent: Control, rows: Array) -> void:
	var columns := _row(parent, 22)
	for column in 2:
		if column == 1:
			var rule := VSeparator.new()
			rule.add_theme_stylebox_override("separator", Console.well(Console.LINE, Console.LINE, 1))
			columns.add_child(rule)
		var metrics := GridContainer.new()
		metrics.columns = 2
		metrics.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		metrics.add_theme_constant_override("h_separation", 10)
		metrics.add_theme_constant_override("v_separation", 5)
		columns.add_child(metrics)
		for pair: Array in rows:
			_add_label(metrics, str(pair[column * 2]), 18, MUTED)
			var number := _add_label(metrics, str(pair[column * 2 + 1]), 18, WHITE)
			number.add_theme_font_override("font", heading_font)
			number.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
			number.size_flags_horizontal = Control.SIZE_EXPAND_FILL

func _pause_readout(stack: VBoxContainer) -> void:
	var head := _row(stack)
	_add_label(head, "Flight paused", 32, WHITE).size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_add_label(head, "TRAINING" if flight.training else "CAMPAIGN", 16, CYAN).vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	var status := _inset(stack)
	if flight.training:
		_paired_metrics(status, [
			["Shield", "%d%%" % flight.shields, "Hull", "%d%%" % flight.hull],
			["Impacts", str(flight.impacts), "Targets disabled", str(flight.destroyed)]])
		_add_label(status, "Non-lethal proving range. Campaign progress is unchanged.", 17, MUTED)
	else:
		_paired_metrics(status, [
			["Shield", "%d / %d" % [flight.shields, flight.max_shields] if flight.max_shields > 0 else "Not fitted", "Hull", "%d / %d" % [flight.hull, flight.max_hull]],
			["Heat", "%d%%    /    Vent %.1f s" % [flight.heat, flight.overheat_remaining], "Cooling", "Level %d" % flight.heat_sink_level],
			["Reactor", flight.power_mode.capitalize(), "Evasion", "%.1f s" % flight.evade_cooldown],
			["Streak", "%d kills    /    %d×" % [campaign.combo_kills, campaign.combo_multiplier()], "Combat score", str(campaign.combat_score)]])
		_add_label(status, "Primary    %s    /    %s" % [flight.primary_name(), flight.primary_damage_label()], 17, WHITE)
		_add_secondary_selector(status, campaign)
		if campaign.countermeasures:
			var flare := "FLARE" if OS.has_feature("android") else PilotBindings.caption("countermeasures")
			_add_label(status, "%s    /    Flares %d of %d     ·     Recharge %.1f s" % [flare, campaign.flares, CampaignState.FLARE_CAPACITY, flight.countermeasure_cooldown], 16, CYAN)
		var checkpoint := _add_label(status, "Checkpoint    /    " + phase_title, 17, AMBER)
		checkpoint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		var resume_at := "Exiting restarts this phase at its saved boundary."
		if space_checkpoint:
			resume_at = "Continue resumes this encounter at the last successful checkpoint."
		if passage != null:
			resume_at = "Already saved. Continue returns you to port." if passage.kind == EncounterTransit.RETURN else "Continue starts the encounter with your controls active."
		_add_label(status, resume_at, 16, MUTED)
	var actions := _row(stack)
	_primary(_add_button(actions, "RESUME FLIGHT", func() -> void: resume_requested.emit()))
	_add_button(actions, "LOAD GAME" if flight.training else "SAVE / LOAD GAME", func() -> void: named_games_requested.emit())
	if flight.training:
		_add_button(actions, "RESTART TRAINING", func() -> void: launch_requested.emit())
	elif campaign.voyage.enabled and passage == null:
		_add_button(actions, "CARGO / JETTISON", func() -> void: cargo_requested.emit())

func _training_debrief(stack: VBoxContainer) -> void:
	_add_label(stack, "PROVING RANGE    /    FLIGHT COMPLETE", 16, CYAN)
	_add_label(stack, "Training debrief", 34, WHITE)
	var data := _inset(stack, 9)
	_paired_metrics(data, [
		["Targets disabled", flight.destroyed, "Accuracy", "%d%%" % flight.accuracy()],
		["Ground turrets", flight.turrets_destroyed, "Missiles intercepted", flight.interceptions],
		["Shots fired", flight.shots, "Impacts", flight.impacts],
		["Training shield", "%d%%" % flight.shields, "Hull", "%d%%" % flight.hull]])
	_add_label(data, "Training flights leave campaign progress and credits unchanged.", 17, MUTED)
	_primary(_add_button(stack, "FLY AGAIN", func() -> void: launch_requested.emit()))

func _control_reference(stack: VBoxContainer) -> void:
	var commands := _row(stack, 14)
	var note: String
	if OS.has_feature("android"):
		note = "Drag to steer. Hold LINE to stay on course. Hold FIRE to shoot. ORD launches ordnance.\nSLOW / FAST set throttle. AUTO requires a fitted autopilot. VIEW switches cameras.\nSYS opens reactor power, surge, auto burst, radar range and boss recon."
	else:
		note = "Mouse aim & steer   /   %s thrust   /   Hold %s to hold line\n%s slower   /   %s faster   /   %s autopilot   /   %s view\nLMB fire   /   %s roll   /   %s dash   /   RMB or %s pause" % [
			PilotBindings.movement_caption(), PilotBindings.caption("precision_hold"),
			PilotBindings.caption("throttle_down"), PilotBindings.caption("throttle_up"), PilotBindings.caption("autopilot"),
			PilotBindings.caption("camera_view"), PilotBindings.caption("barrel_roll"), PilotBindings.caption("evade"), PilotBindings.caption("pause")]
	var legend := _add_label(commands, note, 17, MUTED)
	legend.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	legend.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	legend.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	var remap := _add_button(commands, "KEYBOARD CONTROLS", _show_pilot_keys)
	remap.name = "RemapKeyboard"
	remap.size_flags_horizontal = Control.SIZE_SHRINK_END
	remap.size_flags_vertical = Control.SIZE_SHRINK_CENTER

func _show_pilot_keys() -> void:
	var origin := mode
	mode = "pilot_keys"
	var editor := PilotKeyEditor.new(settings.get("pilot_keys", {}))
	editor.finished.connect(func(keys: Dictionary) -> void:
		if not keys.is_empty():
			setting_changed.emit("pilot_keys", keys)
		if origin == "market":
			show_station_settings(campaign, settings)
		else:
			show_menu(origin, settings))
	_menu_stack(1500, 94, 210, 30).add_child(editor)

func show_notice(title: String, body: String, actions: Array[Dictionary]) -> void:
	mode = "notice"
	var decision := actions.size() > 1
	var passive := actions.is_empty()
	var stack := _menu_stack(650 if passive else 830, 157, 84, 20, 12)
	var heading := _add_label(stack, title, 21 if passive else 27, AMBER if decision else CYAN)
	heading.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var reader := stack if passive else _inset(stack, 4, 14)
	var label := _add_label(reader, body, 19 if body.length() > 420 else 20, WHITE)
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.add_theme_constant_override("line_spacing", 3)
	for action in actions:
		var button := _add_button(stack, action["label"], action["action"])
		button.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		if action.get("cancel", false) or action.label == "CANCEL" or action.label.begins_with("BACK"):
			back_action = action.action
			button.grab_focus()
		if not decision:
			_primary(button)

func _card_panel(bg: Color, border: Color, left_accent: int = 3, pad_h: int = 10, pad_v: int = 7) -> PanelContainer:
	var card := PanelContainer.new()
	var style := StyleBoxFlat.new()
	style.bg_color = bg
	style.border_color = border
	style.set_border_width_all(1)
	style.border_width_left = left_accent
	style.corner_radius_top_right = 8
	style.corner_radius_bottom_right = 4
	style.content_margin_left = pad_h
	style.content_margin_right = pad_h
	style.content_margin_top = pad_v
	style.content_margin_bottom = pad_v
	card.add_theme_stylebox_override("panel", style)
	return card

func _station_status_text(state: CampaignState) -> String:
	if state == null:
		return "0 CR"
	if not state.voyage.work.registered:
		return "%d CR · %d REP" % [state.credits, state.voyage.work.reputation]
	if state.ship.is_empty() or state.hull_capacity() <= 0.0:
		return "%d CR · POD" % state.credits
	if state.voyage.enabled:
		return "%s    /    %d CR" % [CampaignState.SHIPS[state.ship].name, state.credits]
	var pct := roundi(clampf(100.0 * state.hull / state.hull_capacity(), 0.0, 100.0))
	return "%d CR · %d%%" % [state.credits, pct]

func _station_key(row: HBoxContainer, caption: String, active: bool, action: Callable) -> Button:
	var key := _add_button(row, caption, action)
	key.add_theme_font_size_override("font_size", 16)
	key.alignment = HORIZONTAL_ALIGNMENT_CENTER
	key.custom_minimum_size.y = 50 if OS.has_feature("mobile") else 46
	if active:
		Console.select_key(key)
	return key

func _trigger_station_tab(tab: String, state: CampaignState) -> void:
	if station_tab_requested.get_connections().size() > 0:
		station_tab_requested.emit(tab)
		return
	# The standalone console is also used by the layout and camera tests.
	match tab:
		"market", "fleet", "weapons":
			ship_page = "weapons" if tab == "weapons" else "fleet"
			hangar_view_toggled.emit(false)
			show_market(state)
		"stats":
			hangar_view_toggled.emit(false)
			show_station_stats(state)
		"hangar":
			show_station_hangar(state, hangar_cam_index)
			hangar_view_toggled.emit(true)
		"sector":
			hangar_view_toggled.emit(false)
			depart_requested.emit()
		"saves":
			hangar_view_toggled.emit(false)
			named_games_requested.emit()
		"settings":
			hangar_view_toggled.emit(false)
			show_station_settings(state, settings)
		"hall":
			hangar_view_toggled.emit(false)
			hall_requested.emit()
		"title":
			hangar_view_toggled.emit(false)
			title_requested.emit()
		_:
			if tab in PortConsole.PAGES:
				show_sector_map(state, tab)

func reset_station() -> void:
	station_history.clear()
	station_focus.clear()
	port_views = {}
	ship_page = "fleet"
	hall_assisted = false
	hall_scroll = 0
	first_ship_tip = false

func station_page() -> String:
	if station_tab == "sector" and is_instance_valid(port_console) and port_console.is_inside_tree():
		return port_console.page
	return ship_page if station_tab == "market" else station_tab

func remember_station() -> void:
	if station_tab == "sector" and is_instance_valid(port_console) and port_console.is_inside_tree():
		port_console.remember()
	if station_tab == "hall":
		var scroll := menu.find_child("HallOfFameRecords", true, false) as ScrollContainer
		if scroll:
			hall_scroll = scroll.scroll_vertical

# Clicking Menu transfers focus to the header before its pressed signal.
func _remember_content_focus(focus: Control) -> void:
	if mode in ["sector", "market", "hall_of_fame"] and menu.is_ancestor_of(focus):
		station_focus[station_page()] = Console.focus_key(focus)

func restore_station_focus() -> void:
	Console.restore_focus(menu, station_focus.get(station_page(), ""))

func _nav_key(nav: HBoxContainer, label: String, tab: String, active: bool) -> Button:
	var key := _station_key(nav, label, active, func() -> void: _trigger_station_tab(tab, campaign))
	key.name = "Station_" + tab
	if active:
		key.grab_focus()
	return key

func _local_tabs(tabs: HBoxContainer, state: CampaignState) -> void:
	var page := station_page()
	var v := state.voyage
	_add_label(tabs, v.here().port.to_upper(), 21, WHITE).size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if page == "exchange":
		_add_label(tabs, "%s    /    %s    /    Tech %d" % [PortConsole.Atlas.economy(v.system_id),
			PortConsole.Atlas.climate(v.system_id), PortConsole.Atlas.tech(v.system_id)], 18, MUTED)
	else:
		var group := PortConsole.TRAVEL if page in PortConsole.TRAVEL else PortConsole.SHIP if page in PortConsole.SHIP else PortConsole.JOBS
		for id: String in group:
			if id == "sunday" and not sunday_pay:
				continue
			var key := _station_key(tabs, group[id], page == id, _trigger_station_tab.bind(id, state))
			key.name = "Port_" + id
			key.size_flags_horizontal = Control.SIZE_FILL
			key.custom_minimum_size.x = 175 if group == PortConsole.JOBS and sunday_pay else 205
	_add_label(tabs, "    %.1f LY    /    %s" % [v.jump_range(), PortConsole.Board.clock(v.board.elapsed)], 18, MUTED)
	for child: Control in tabs.get_children():
		if child is Label:
			child.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		elif child is Button:
			child.custom_minimum_size.y = 50

func _station_tabs(nav: HBoxContainer, state: CampaignState) -> void:
	var page := station_page()
	var utility := page in ["stats", "settings", "hall", "saves"]
	if not state.voyage.work.registered:
		_nav_key(nav, "STATION WORK", "work", not utility)
	elif not state.voyage.enabled:
		_nav_key(nav, "ASTRA MARKET", "market", page == "fleet")
		_nav_key(nav, "SECTOR MAP", "sector", station_tab == "sector")
		_nav_key(nav, "HANGAR", "hangar", page == "hangar")
	else:
		var ready := not state.ship.is_empty()
		_nav_key(nav, "TRAVEL", "chart", page in PortConsole.TRAVEL).disabled = not ready
		_nav_key(nav, "TRADE", "exchange", page == "exchange").disabled = not ready
		_nav_key(nav, "SHIP", "services" if ready else "fleet", page in PortConsole.SHIP)
		_nav_key(nav, "JOBS", "jobs", page in PortConsole.JOBS).disabled = not ready
		_nav_key(nav, "HANGAR", "hangar", page == "hangar").disabled = not ready
		var v := state.voyage
		var distress := state.has_distress_signal()
		if ready:
			for child: Control in nav.get_children():
				if child is Button:
					child.size_flags_horizontal = Control.SIZE_FILL
					child.custom_minimum_size.x = 109 if distress else 145
		if distress:
			var beacon := _nav_key(nav, "DISTRESS SIGNAL", "distress", false)
			beacon.theme_type_variation = &"CommandKey"
			beacon.add_theme_color_override("font_color", Color("#ffca78"))
			beacon.tooltip_text = "Fly escort on Vanguard Command's evacuation corridor (Capt. Tomas Vale & Lark)."
		if ready:
			_nav_key(nav, "Hull %d/%d" % [state.hull, state.hull_capacity()], "hull", false)
			_nav_key(nav, "Fuel %d/%d" % [v.fuel, v.tank_capacity(state.ship)], "fuel", false)
			_add_label(nav, "  Hold %d/%d t  " % [v.hold_used(), v.capacity(state.ship)], 17, CYAN).vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		if ready and v.mission_system() >= 0:
			var job := _nav_key(nav, "Active job: " + CampaignState.Atlas.name_for(v.mission_system()), "active_job", false)
			job.add_theme_color_override("font_color", Color("#a7e0c3"))
	if not station_history.is_empty() and page not in ["hall", "saves"]:
		_nav_key(nav, "BACK", "back", false)
	_nav_key(nav, "MENU", "menu", utility)

func show_station_menu(state: CampaignState) -> void:
	mode = "station_menu"
	station_tab = "menu"
	var stack := _menu_stack(580, 170, 670, 26, 12)
	_add_label(stack, "Station menu", 32, WHITE)
	_add_label(stack, "Your automatic checkpoint keeps docked purchases and progress.", 17, MUTED).autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_primary(_add_button(stack, "SAVE / LOAD", _trigger_station_tab.bind("saves", state)))
	_add_button(stack, "SETTINGS & CONTROLS", _trigger_station_tab.bind("settings", state))
	if state.voyage.work.registered:
		_add_button(stack, "PILOT RECORDS", _trigger_station_tab.bind("stats", state))
	_add_button(stack, "RETURN TO MAIN MENU", _trigger_station_tab.bind("title", state))
	_add_button(stack, "BACK", _trigger_station_tab.bind("back", state))

func _show_persistent_station_nav(state: CampaignState) -> void:
	if state == null or station_nav == null:
		return
	for child in station_nav.get_children():
		station_nav.remove_child(child)
		child.queue_free()
	station_nav.visible = true
	station_nav.custom_minimum_size.x = 1852 if state.voyage.enabled and state.voyage.work.registered else 0
	var margin := MarginContainer.new()
	margin.add_theme_constant_override("margin_left", 10)
	margin.add_theme_constant_override("margin_right", 10)
	margin.add_theme_constant_override("margin_top", 8)
	margin.add_theme_constant_override("margin_bottom", 8)
	station_nav.add_child(margin)
	var nav := _row(margin, 8)
	var badge := _card_panel(Console.INSET, AMBER if (not state.ship.is_empty() and state.hull < state.hull_capacity() - 0.1) else Console.LINE, 2, 10, 4)
	nav.add_child(badge)
	station_status_label = _add_label(badge, _station_status_text(state), 18 if state.voyage.enabled else 14, AMBER)
	station_status_label.add_theme_font_override("font", heading_font)
	station_status_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	station_status_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_station_tabs(nav, state)
	_fit_station_nav.call_deferred()

func refresh_live_hull(state: CampaignState, repairing: bool) -> void:
	if state == null:
		return
	if is_instance_valid(station_status_label):
		station_status_label.text = _station_status_text(state)
		station_status_label.add_theme_color_override("font_color", CYAN if repairing else AMBER)
	if is_instance_valid(market_hull_label) and not state.ship.is_empty():
		market_hull_label.text = "%d / %d" % [roundi(state.hull), roundi(state.hull_capacity())]
	if is_instance_valid(market_repair_label) and not state.ship.is_empty():
		var pct := roundi(clampf(100.0 * state.hull / maxf(1.0, state.hull_capacity()), 0.0, 100.0))
		market_repair_label.text = ("HANGAR ROBOTS REPAIRING HULL — %d%%" % pct) if repairing else "HULL INTEGRITY 100%"
		market_repair_label.add_theme_color_override("font_color", CYAN if repairing else Color("#9bd5bd"))
	if is_instance_valid(market_preview_node) and not state.ship.is_empty() and state.hull_capacity() > 0.0:
		var dmg := clampf(1.0 - state.hull / state.hull_capacity(), 0.0, 1.0)
		var bucket := roundi(dmg * 20.0)
		if bucket != last_preview_damage_bucket:
			last_preview_damage_bucket = bucket
			for c in market_preview_node.get_children():
				market_preview_node.remove_child(c)
				c.queue_free()
			market_preview_node.exhibit(state.ship, state.primary_level, preview_frames, dmg)

func _build_station_header(stack: VBoxContainer, state: CampaignState, error: String = "") -> void:
	if state.voyage.enabled and station_tab == "market":
		if not state.ship.is_empty():
			_local_tabs(_row(stack), state)
		else:
			_add_label(stack, "Ships & fleet", 26, WHITE)
	else:
		_station_summary(stack, state)
	var arrival := _row(stack, 16)
	var status := "DOCKED AT ASTRA"
	if state.voyage.enabled:
		status = "TOUR %d" % state.tour
	if state.last_result == "completed":
		status = SectorCatalog.name_for(state.sector).to_upper() + " COMPLETE"
	elif state.last_result == "relief":
		status = "SUNDAY PAY    /    " + SectorCatalog.name_for(state.sector).to_upper()
	elif state.last_result == "escort_lost":
		status = "CONVOY LOST"
	elif state.last_result == "ejected":
		status = "PILOT RECOVERED"
	var credit := int(state.debrief.get("rescue", 0))
	if credit > 0:
		var award := "RESCUE" if state.voyage.enabled else "FIRST RESCUE"
		status += "    ·    %s / +%d CR" % [award, credit]
	if state.assisted:
		status += "    ·    DEVELOPER-ASSISTED"
	_add_label(arrival, status, 15, AMBER)
	var note := "Hangar repair robots restore damaged hulls automatically upon landing. Upgrades transfer across ships."
	if state.voyage.enabled:
		note = "Switch parked ships for free. Equipment transfers; each hull keeps its damage."
		if station_tab == "stats":
			note = "Compare this tour with your career or review completed tours in the Hall of Fame."
		elif ship_page == "weapons":
			note = "Launchers share ordnance. Use the selector on the left to change the active weapon."
	if not error.is_empty():
		note = error
	elif state.ship.is_empty():
		note = "Choose or claim a hull to unlock travel, trade, jobs and hangar cameras." if state.voyage.enabled else "Select a replacement hull before departure."
	elif state.last_result == "escort_lost":
		note = "Evacuation failed. Return to %s to retry the rescue." % SectorCatalog.name_for(state.sector)
	elif state.last_result == "relief":
		note = state.voyage.sunday.instruction(state.voyage)
	elif state.last_result == "completed":
		note = ("VANGUARD RELAY · LARK    /    " if state.voyage.enabled else "LARK    /    ") + SectorCatalog.home_report(state.sector, state.home_manifest, state.vespera_boarding, state.xylo_reeds)
	var report := _add_label(arrival, note, 15, MUTED if error.is_empty() else Color("#ffac8f"))
	report.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	report.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var rule := ColorRect.new()
	rule.custom_minimum_size.y = 1
	rule.color = Console.LINE
	stack.add_child(rule)

func _station_summary(stack: VBoxContainer, state: CampaignState) -> void:
	var top := _row(stack, 18)
	_add_label(top, "Astra Market" if station_tab == "market" else "Pilot statistics", 26, WHITE).vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	var location := _add_label(top, "%s    /    TOUR %d    /    %d OF %d WORLDS" % [
		state.voyage.here().port.to_upper() if state.voyage.enabled else SectorCatalog.name_for(state.sector).to_upper(), state.tour,
		state.cleared_sectors.size(), state.required_sectors.size()], 16, CYAN)
	location.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	location.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if state.voyage.enabled:
		return
	if not state.ship.is_empty() and state.hull_capacity() > 0.0:
		var repairing := state.hull < state.hull_capacity() - 0.1
		var pct := roundi(clampf(100.0 * state.hull / state.hull_capacity(), 0.0, 100.0))
		market_repair_label = _add_label(top, ("HANGAR ROBOTS REPAIRING HULL — %d%%" % pct) if repairing else "HULL INTEGRITY 100%", 15, CYAN if repairing else Color("#9bd5bd"))
		market_repair_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	var wallet := _card_panel(Console.INSET, Console.LINE, 1, 14, 4)
	wallet.custom_minimum_size.x = 160
	top.add_child(wallet)
	var balance := _add_label(wallet, "%d CR" % state.credits, 21, AMBER)
	balance.add_theme_font_override("font", heading_font)
	balance.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	balance.vertical_alignment = VERTICAL_ALIGNMENT_CENTER

func _market_loadout(parent: HBoxContainer, state: CampaignState) -> void:
	var column := VBoxContainer.new()
	column.custom_minimum_size.x = 436
	column.add_theme_constant_override("separation", 8)
	parent.add_child(column)
	var catalog := _inset(column, 6, 9)
	if state.ship.is_empty():
		_add_label(catalog, "EJECTION POD    /    NO ACTIVE HULL", 17, AMBER)
		var note := _add_label(catalog, "Select a replacement hull from the catalogue or switch to a parked ship.", 17, WHITE)
		note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		if state.credits < state.price("rook"):
			var rescue := _add_button(catalog, "CLAIM FREE RESCUE SKIFF / NO DEBT", func() -> void: purchase_requested.emit("emergency"))
			rescue.theme_type_variation = &"CommandKey"
			rescue.add_theme_font_size_override("font_size", 16)
	else:
		var spec: Dictionary = CampaignState.SHIPS[state.ship]
		var head := _row(catalog)
		var title := _add_label(head, str(spec.name), 23, WHITE)
		title.add_theme_font_override("font", heading_font)
		title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_add_label(head, "HANDLING    %d%%" % roundi(float(spec.response) * 100.0), 15, CYAN).vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		var preview := MarketPreview.new()
		catalog.add_child(preview)
		var dmg_frac := clampf(1.0 - state.hull / maxf(1.0, state.hull_capacity()), 0.0, 1.0)
		last_preview_damage_bucket = roundi(dmg_frac * 20.0)
		preview.exhibit(state.ship, state.primary_level, preview_frames, dmg_frac)
		market_preview_node = preview
		var gauges := _command_grid(catalog, 4)
		gauges.add_theme_constant_override("v_separation", 3)
		for metric: Array in [["Hull", roundi(state.hull), roundi(state.hull_capacity())], ["Shield", roundi(state.shields), roundi(state.shield_capacity())],
				["Ordnance", state.ammo, spec.ammo], ["Flares", state.flares, CampaignState.FLARE_CAPACITY if state.countermeasures else 0]]:
			_add_label(gauges, metric[0], 16, MUTED)
			var level := _add_label(gauges, "%d / %d" % [metric[1], metric[2]], 16, WHITE)
			level.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
			level.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			if metric[0] == "Hull":
				market_hull_label = level
	var secondary := _inset(column, 5, 9)
	_add_secondary_selector(secondary, state, true)
	var stock := _inset(column, 6, 10)
	stock.get_parent().size_flags_vertical = Control.SIZE_EXPAND_FILL
	_add_label(stock, "EQUIPMENT AND HANGAR", 16, CYAN)
	var table := _command_grid(stock, 2)
	table.name = "ShipInventory"
	table.add_theme_constant_override("h_separation", 16)
	table.add_theme_constant_override("v_separation", 4)
	var launchers := PackedStringArray()
	for id: String in CampaignState.SECONDARIES:
		if state.owns_secondary(id):
			launchers.append(CampaignState.SECONDARIES[id].name)
	var utilities := PackedStringArray()
	if state.tractor:
		utilities.append("Tractor")
	if state.headlight:
		utilities.append("Headlight")
	if state.countermeasures:
		utilities.append("Flares")
	var parked := PackedStringArray()
	for id: String in state.parked_ships:
		if CampaignState.SHIPS.has(id):
			parked.append(CampaignState.SHIPS[id].name)
	var entries := [
		["Primary", "None" if state.ship.is_empty() else "%s    /    Lv %d" % [FlightState.PRIMARY_NAMES[state.primary_level], state.primary_level]],
		["Deflector", "Lv %d of 2    /    +%d shield" % [state.shield_level, state.shield_level * 25]],
		["Hull plating", "Lv %d of 2    /    +%d hull" % [state.hull_armor_level, state.hull_armor_level * 25]],
		["Cooling", "Lv %d of 2    /    %d%% less heat" % [state.heat_sink_level, state.heat_sink_level * 18]],
		["Launchers", "None fitted" if launchers.is_empty() else ", ".join(launchers)],
		["Systems", "Standard" if utilities.is_empty() else ", ".join(utilities)],
		["Parked fleet", "Empty" if parked.is_empty() else ", ".join(parked)]
	]
	if state.voyage.enabled:
		entries[1][1] = "%d shield" % state.shield_capacity() if state.shield_capacity() else "Not fitted"
	for entry: Array in entries:
		_add_label(table, entry[0], 16, MUTED)
		var value := _add_label(table, entry[1], 16, WHITE)
		value.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		value.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var sortie_accuracy := minf(100.0, 100.0 * float(state.debrief.hits) / float(state.debrief.shots)) if int(state.debrief.shots) > 0 else 0.0
	var footer := _add_label(stock, "Score %d    /    Best streak %d\nMineral cores %d    /    Sortie accuracy %.0f%%" % [
		state.combat_score, state.best_streak, int(state.stats.minerals), sortie_accuracy], 15, Console.ICE)
	footer.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	footer.size_flags_vertical = Control.SIZE_EXPAND_FILL
	footer.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM

func show_market(state: CampaignState, error: String = "") -> void:
	if not state.voyage.work.registered:
		show_sector_map(state, "work")
		return
	campaign = state
	station_tab = "market"
	if state.ship.is_empty() or not state.voyage.enabled:
		ship_page = "fleet"
	mode = "market"
	_show_persistent_station_nav(state)
	var stack := _menu_stack(1852 if state.voyage.enabled else 1832, 84, 34 if state.voyage.enabled else 44, 16, 10, true)
	_build_station_header(stack, state, error)
	var body := _row(stack, 14)
	_market_loadout(body, state)
	_market_catalogue(body, state)

func _market_catalogue(parent: HBoxContainer, state: CampaignState) -> void:
	var categories: Dictionary = {
		"rook": "STARSHIP", "hawk": "STARSHIP", "titan": "BATTLESHIP", "bastion": "BATTLESHIP",
		"primary": "PRIMARY", "secondary": "ORDNANCE", "swarm": "ORDNANCE", "emp": "ORDNANCE",
		"shield": "DEFENSE", "armor": "DEFENSE", "cooling": "REACTOR", "countermeasures": "DEFENSE",
		"tractor": "UTILITY", "headlight": "UTILITY", "ammo": "RELOAD", "flare_reload": "RELOAD"
	}
	var descriptions: Dictionary = {
		"rook": ["Rook Scout", "100 hull / 100 shield. Balanced response. 6-round bay. Replaces active hull."],
		"hawk": ["Vector Hawk", "80 hull / 80 shield. 35% faster steering, smaller profile, 8-round bay."],
		"titan": ["Aegis Titan", "240 hull / 160 shield / 12-round bay. Heavy hull. Keeps upgrades."],
		"bastion": ["Nova Bastion", "200 hull / 220 shield / 16-round bay. Fleet hull. Keeps upgrades."],
		"primary": ["Primary Maxed", "Tachyon Beam Cannon installed (Lv 2/2). Transfers across hulls."],
		"shield": ["Deflector Lv %d/2" % state.shield_level, "+25 max shield per tier (2 tiers). Recharges between stages."],
		"secondary": ["Concussion Launcher", "8 damage / 1 ordnance. Direct fire. Includes 3 ordnance."],
		"swarm": ["Swarm Rockets", "3 homing rockets / 2 ordnance. Up to 3 targets. Includes 3 ordnance."],
		"emp": ["EMP Nova", "Clears visible missiles & stuns foes 2s (220m / 3 ord). +3 ordnance."],
		"ammo": ["Ordnance Reload", "Adds up to 6 shared ordnance units (Bay %d/%d)." % [state.ammo, int(CampaignState.SHIPS[state.ship]["ammo"]) if not state.ship.is_empty() else 0]],
		"cooling": ["Cooling Vents Lv %d/2" % state.heat_sink_level, "-18% weapon heat per volley per tier. Transfers across hulls."],
		"headlight": ["Forward Headlight", "Projects a wide high-intensity beam ahead in dark sectors & space."],
		"tractor": ["Tractor Beam", "Pulls salvage & cores within 32m (+%d shield each)." % MineralPickup.SHIELD_CHARGE],
		"armor": ["Hull Plating Lv %d/2" % state.hull_armor_level, "+25 max hull per tier (2 tiers). Transfers across hulls."],
		"countermeasures": ["Chaff / Flare Pod", "[%s] diverts up to 4 missiles (8s cooldown). Includes 3 flares." % ("FLARE" if OS.has_feature("android") else PilotBindings.caption("countermeasures"))],
		"flare_reload": ["Flare Reload (%d/%d)" % [state.flares, CampaignState.FLARE_CAPACITY], "Refills dedicated countermeasure pod to 3 flare charges."]
	}
	if state.primary_level == 0:
		descriptions["primary"] = ["Quad Plasma (Lv 1)", "4 converging plasma bolts x1 dmg, 4 volleys/s. Uses heat."]
	elif state.primary_level == 1:
		descriptions["primary"] = ["Tachyon Beam (Lv 2)", "3 dmg/tick, 8 ticks/s. Pierces small fighters."]
	if state.voyage.enabled:
		for hull_id in ["rook", "hawk", "titan", "bastion"]:
			var hull_info: Dictionary = CampaignState.SHIPS[hull_id]
			descriptions[hull_id][1] = "%d t hold / %d fuel / %d hull / %d ammo / %d deflector." % [state.voyage.capacity(hull_id), state.voyage.INTERNAL_FUEL[hull_id], hull_info.hull, hull_info.ammo, hull_info.shield]
		descriptions.shield[1] = "Adds a recharging shield generator. Second tier adds 25 shield."
		descriptions.tractor[1] = "Pulls wreckage and mineral cores within 32 m into the hold."

	var grid := _command_grid(parent, 2 if state.voyage.enabled and ship_page == "fleet" else 4)
	grid.name = "MarketCatalogGrid"
	grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	grid.add_theme_constant_override("v_separation", 10)
	for item: String in MarketIcon.ITEMS:
		if state.voyage.enabled:
			var weapons := item in ["primary", "secondary", "swarm", "emp", "countermeasures", "ammo", "flare_reload"]
			if not (weapons if ship_page == "weapons" else CampaignState.SHIPS.has(item)):
				continue
		var card := _card_panel(Console.INSET, Console.LINE, 1, 12, 10)
		card.custom_minimum_size = Vector2(324, 185)
		card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		card.size_flags_vertical = Control.SIZE_EXPAND_FILL
		grid.add_child(card)
		var column := VBoxContainer.new()
		column.add_theme_constant_override("separation", 5)
		card.add_child(column)
		var head := _row(column, 14)
		var icon := MarketIcon.new()
		icon.kind = item
		icon.custom_minimum_size = Vector2(64, 64)
		head.add_child(icon)
		var data := VBoxContainer.new()
		data.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		data.alignment = BoxContainer.ALIGNMENT_CENTER
		data.add_theme_constant_override("separation", 3)
		head.add_child(data)
		var category := _row(data, 6)
		var kind := _add_label(category, categories[item], 13, MUTED)
		kind.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var count := int(state.purchase_counts.get(item, 0))
		if count:
			_add_label(category, "%d BOUGHT" % count, 13, Console.ICE)
		var title := _add_label(data, descriptions[item][0], 18, WHITE)
		title.add_theme_font_override("font", heading_font)
		var description := _add_label(column, descriptions[item][1], 15, MUTED)
		description.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		description.size_flags_vertical = Control.SIZE_EXPAND_FILL
		_market_key(column, item, state)

func _market_key(parent: VBoxContainer, item: String, state: CampaignState) -> void:
	var parked := state.parked_ships.has(item)
	var cost := state.price(item)
	var request := "switch:" + item if parked else item
	var key := _add_button(parent, "BUY    /    %d CR" % cost, func() -> void: purchase_requested.emit(request))
	key.name = "Purchase_" + item
	key.alignment = HORIZONTAL_ALIGNMENT_CENTER
	key.custom_minimum_size.y = 41
	key.add_theme_font_size_override("font_size", 16)
	var installed := item == state.ship or (item == "secondary" and state.secondary) or (item in ["swarm", "emp"] and state.owns_secondary(item))
	if item in ["tractor", "headlight", "countermeasures"]:
		installed = bool(state.get(item))
	var full_level := (item == "primary" and state.primary_level >= 2) or (item == "shield" and state.shield_level >= 2) or (item == "cooling" and state.heat_sink_level >= 2) or (item == "armor" and state.hull_armor_level >= 2)
	if installed or full_level:
		key.text = "ON BOARD" if installed else "ON BOARD    /    MAX LEVEL"
		key.add_theme_color_override("font_disabled_color", Color("#9bd5bd"))
		key.disabled = true
	elif parked:
		key.text = "IN HANGAR    /    SWITCH FREE"
		key.theme_type_variation = &"SelectedKey"
	elif state.ship.is_empty() and not CampaignState.SHIPS.has(item):
		key.text = "HULL REQUIRED"
		key.disabled = true
	elif item == "flare_reload" and not state.countermeasures:
		key.text = "FLARE POD REQUIRED"
		key.disabled = true
	elif item == "ammo" and not (state.secondary or state.swarm_launcher or state.emp_launcher):
		key.text = "LAUNCHER REQUIRED"
		key.disabled = true
	elif (item == "ammo" and state.ammo >= int(CampaignState.SHIPS[state.ship].ammo)) or (item == "flare_reload" and state.flares >= CampaignState.FLARE_CAPACITY):
		key.text = "BAY FULL"
		key.disabled = true
	elif state.credits < cost:
		key.text = "%d CR    /    SHORT %d" % [cost, cost - state.credits]
		key.disabled = state.voyage.enabled
		key.add_theme_color_override("font_color", Color("#d4bd9a"))
	else:
		key.theme_type_variation = &"CommandKey"

func _add_stat_bar(parent: VBoxContainer, title: String, value: int, limit: int, detail: String) -> void:
	var group := VBoxContainer.new()
	group.add_theme_constant_override("separation", 5)
	parent.add_child(group)
	var header := _row(group)
	_add_label(header, title, 18, WHITE).size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var score := _add_label(header, "%d / %d" % [value, limit], 18, WHITE)
	score.add_theme_font_override("font", heading_font)
	var track := ColorRect.new()
	track.custom_minimum_size.y = 6
	track.color = Color("#21323d")
	group.add_child(track)
	var fill := ColorRect.new()
	fill.anchor_right = clampf(float(value) / limit, 0.0, 1.0)
	fill.anchor_bottom = 1.0
	fill.color = Color("#5ca7b5") if value < limit else Color("#8abda4")
	track.add_child(fill)
	_add_label(group, detail, 15, MUTED)

func _pilot_coaching(tour_metrics: Dictionary, parts: Dictionary, damage_complete: bool) -> String:
	if int(tour_metrics.shots) < 20:
		return "Marksmanship starts after 20 tracked shots this tour. It contributes up to 300 points."
	var gaps: Array = [
		[300 - int(parts.accuracy), "Use the lead reticle and the burst governor to improve accuracy. You have %d points available." % (300 - int(parts.accuracy))],
		[300 - int(parts.combat), "Chain kills for a higher multiplier. Reaching 100,000 combat score would add %d points." % (300 - int(parts.combat))],
		[150 - int(parts.streak), "A streak of 25 kills without a hull hit would add %d points." % (150 - int(parts.streak))]
	]
	if damage_complete:
		gaps.append([250 - int(parts.survival), "Preserve your remaining %d survival points. Collect salvage cores and use shield surge to protect the hull." % int(parts.survival)])
	gaps.sort_custom(func(a: Array, b: Array) -> bool: return int(a[0]) > int(b[0]))
	if int(gaps[0][0]) <= 15:
		return "All four scores are within 15 points of their maximum. Your tour is on course for the top rank."
	return str(gaps[0][1])

func _score_card(parent: HBoxContainer, state: CampaignState, tour: Dictionary) -> void:
	var card := _card_panel(Console.INSET, Console.LINE, 1, 18, 14)
	card.custom_minimum_size = Vector2(558, 759)
	parent.add_child(card)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 13)
	card.add_child(column)
	_add_label(column, "HOW YOU ARE DOING", 16, CYAN)
	var points := CampaignHonors.rating(tour, state.tour_damage_complete)
	var parts := CampaignHonors.score_parts(tour, state.tour_damage_complete)
	var rank := CampaignHonors.rank_for(points)
	var profile := _row(column, 18)
	var medal := CampaignMedal.new()
	medal.rank = rank
	medal.custom_minimum_size = Vector2(124, 130)
	profile.add_child(medal)
	var standing := VBoxContainer.new()
	standing.alignment = BoxContainer.ALIGNMENT_CENTER
	standing.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	profile.add_child(standing)
	_add_label(standing, "PROJECTED TOUR RANK", 15, MUTED)
	_add_label(standing, CampaignHonors.RANKS[rank], 24, WHITE).autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_add_label(standing, CampaignHonors.MEDALS[rank] + " medal", 17, AMBER)
	_add_label(standing, "%d / 1000 points" % points, 18, WHITE)
	if rank + 1 < CampaignHonors.RANKS.size():
		var next := CampaignHonors.THRESHOLDS[rank + 1]
		var hint := "%d points to %s at %d" % [next - points, CampaignHonors.RANKS[rank + 1], next]
		_add_label(column, hint, 17, Console.ICE).autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	else:
		_add_label(column, "Top rank reached at 950 points", 17, Console.ICE)
	var marksmanship := "%s    /    %d hits from %d shots" % [_figure(tour, "accuracy"), tour.hits, tour.shots] if tour.shots >= 20 else "%d of 20 shots required for a rating" % tour.shots
	_add_stat_bar(column, "Marksmanship", parts.accuracy, 300, marksmanship)
	_add_stat_bar(column, "Combat score", parts.combat, 300, "%d of 100,000" % tour.combat_score)
	var damage := "%.1f hull damage    /    %d ejections" % [tour.hull_damage, tour.ejections] if state.tour_damage_complete else "Earlier hull damage was untracked. Survival scoring resumes next tour."
	_add_stat_bar(column, "Survival", parts.survival, 250, damage)
	_add_stat_bar(column, "Best streak", parts.streak, 150, "%d consecutive kills    /    Maximum points at 25" % tour.best_streak)
	_add_label(column, ("PENNY" if state.voyage.enabled else "LARK") + "    /    FLIGHT ASSESSMENT", 15, CYAN)
	var advice := _add_label(column, _pilot_coaching(tour, parts, state.tour_damage_complete), 17, WHITE)
	advice.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	advice.size_flags_vertical = Control.SIZE_EXPAND_FILL
	advice.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_add_label(column, "Spending credits at Astra leaves your rating unchanged.", 15, MUTED)

func _evacuation_log(parent: HBoxContainer, state: CampaignState) -> void:
	var card := _card_panel(Console.INSET, Console.LINE, 1, 14, 14)
	card.custom_minimum_size = Vector2(612, 759)
	parent.add_child(card)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 7)
	card.add_child(column)
	var title := _row(column)
	_add_label(title, "EVACUATION LOG", 16, CYAN).size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_add_label(title, "%d OF %d CLEARED" % [state.cleared_sectors.size(), state.required_sectors.size()], 16, WHITE)
	var outcome := "Sector cleared" if state.last_result == "completed" else "Pilot recovered" if state.last_result == "ejected" else "Awaiting first launch"
	if state.last_result == "relief":
		outcome = "Sunday Pay flight"
	if state.last_result == "escort_lost":
		outcome = "Convoy lost"
	var last_place := "Astra Berth 04" if state.last_result == "new" and int(state.stats.get("sorties", 0)) == 0 else SectorCatalog.name_for(state.sector)
	_add_label(column, "Last sortie    /    %s    /    %s" % [last_place, outcome], 17, AMBER)
	_add_label(column, "%d shots    /    %d hits    /    %s accuracy" % [state.debrief.shots, state.debrief.hits, _figure(state.debrief, "accuracy")], 16, WHITE)
	_add_label(column, "Streak %d    /    %d× multiplier    /    Enemy hull %.0f%%" % [state.combo_kills, state.combo_multiplier(), state.health_multiplier() * 100.0], 16, MUTED)
	for sector: String in SectorCatalog.AVAILABLE:
		var cleared := state.cleared_sectors.has(sector)
		var route := str(state.home_manifest.get(sector, ""))
		var row := _card_panel(Color("#0f202b") if cleared else Color("#0c1822"), Color("#243741"), 1, 10, 7)
		row.size_flags_vertical = Control.SIZE_EXPAND_FILL
		row.custom_minimum_size.y = 89
		column.add_child(row)
		var line := _row(row, 12)
		var icon := SectorIcon.new()
		icon.sector = sector
		icon.custom_minimum_size = Vector2(56, 56)
		line.add_child(icon)
		var data := VBoxContainer.new()
		data.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		data.alignment = BoxContainer.ALIGNMENT_CENTER
		data.add_theme_constant_override("separation", 3)
		line.add_child(data)
		var head := _row(data)
		var nameplate := _add_label(head, SectorCatalog.name_for(sector), 17, WHITE)
		nameplate.add_theme_font_override("font", heading_font)
		nameplate.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_add_label(head, "EVACUATED" if cleared else "BLOCKADED", 14, CYAN if cleared else AMBER)
		var note: String = SectorCatalog.DISTRESS[sector] if route.is_empty() else "Convoy route    /    " + route.replace("_", " ").capitalize()
		_add_label(data, note, 15, MUTED).autowrap_mode = TextServer.AUTOWRAP_WORD_SMART

# The station and archived records must show the same counters in the
# same order. Keep the column headers outside the record's scroll area.
const METRICS := {
	"sorties": "Sorties completed", "enemies": "Ships and turrets", "bosses": "Bosses defeated",
	"best_streak": "Best kill streak", "combat_score": "Combat score", "shots": "Shots fired",
	"hits": "Hits", "accuracy": "Accuracy", "hull_damage": "Hull damage",
	"ejections": "Ship losses", "asteroids": "Asteroids shattered", "chain_rocks": "Chain reactions",
	"minerals": "Salvage and cores", "radars": "Radars disabled", "webs": "Tripwires cleared",
	"pirates": "Pirates defeated", "guardians": "Hive guardians", "eggs": "Egg ships",
	"earned": "Credits earned", "spent": "Credits spent", "mineral_credits": "Salvage credits",
	"combo_bonus_credits": "Streak bonus credits", "accuracy_bonus_credits": "Accuracy bonus credits"
}

func _figure(metrics: Dictionary, key: String) -> String:
	if key == "accuracy":
		return "%.1f%%" % minf(100.0, 100.0 * float(metrics.hits) / float(metrics.shots)) if metrics.shots > 0 else "0.0%"
	if key == "hull_damage":
		return "%.1f" % metrics[key]
	return str(metrics[key])

func _ledger_line(parent: Control, fields: Array, wide: bool, header := false, shaded := false) -> void:
	var line := _card_panel(Color("#101f2a") if shaded else Console.INSET, Color.TRANSPARENT, 0, 10, 1)
	line.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	parent.add_child(line)
	var row := _row(line, 14)
	for i in fields.size():
		var ink := CYAN if header else MUTED if i == 0 else WHITE
		var cell := _add_label(row, fields[i], 18 if wide else 16, ink)
		if i == 0:
			cell.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		else:
			cell.custom_minimum_size.x = 272 if wide else 127
			cell.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT

func _ledger_rows(parent: VBoxContainer, tour: Dictionary, career: Dictionary, wide: bool) -> void:
	var index := 0
	for key: String in METRICS:
		_ledger_line(parent, [METRICS[key], _figure(tour, key), _figure(career, key)], wide, false, index % 2 == 0)
		index += 1

func show_station_stats(state: CampaignState) -> void:
	campaign = state
	station_tab = "stats"
	mode = "market"
	_show_persistent_station_nav(state)
	var stack := _menu_stack(1832, 84, 44, 16, 10, true)
	_build_station_header(stack, state)
	var records := _row(stack)
	_add_button(records, "HALL OF FAME", _trigger_station_tab.bind("hall", state)).grab_focus()
	if sunday_pay and state.voyage.sunday != null and state.voyage.sunday.jo != null:
		_add_button(records, "SUNDAY LINE    /    PHOTOS & STATEMENT", _trigger_station_tab.bind("sunday", state))
	var tour := state.tour_totals()
	var columns := _row(stack, 12)
	_score_card(columns, state, tour)
	_evacuation_log(columns, state)
	var ledger := _card_panel(Console.INSET, Console.LINE, 1, 12, 14)
	ledger.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	columns.add_child(ledger)
	var summary := VBoxContainer.new()
	summary.add_theme_constant_override("separation", 8)
	ledger.add_child(summary)
	_add_label(summary, "MISSION TELEMETRY LEDGER", 16, CYAN)
	var table := VBoxContainer.new()
	table.name = "TourLedger"
	table.add_theme_constant_override("separation", 3)
	summary.add_child(table)
	_ledger_line(table, ["METRIC", "THIS TOUR", "CAREER"], false, true)
	_ledger_rows(table, tour, state.totals(), false)
	if not state.damage_history_complete:
		_add_label(summary, "Career hull damage counts tracked flights only.", 15, MUTED)

func show_station_settings(state: CampaignState, current_settings: Dictionary) -> void:
	campaign = state
	settings = current_settings
	station_tab = "settings"
	mode = "market"
	_show_persistent_station_nav(state)
	var stack := _menu_stack(920, 104, 84, 24, 12, true)
	_add_label(stack, state.voyage.here().port.to_upper() + "    /    SHIP & DISPLAY SYSTEMS", 15, CYAN)
	_add_label(stack, "Station & flight settings", 32, WHITE)
	_add_settings(stack)
	_control_reference(stack)

func show_station_hangar(state: CampaignState, cam_index: int = 0) -> void:
	campaign = state
	hangar_cam_index = cam_index
	mode = "title" if state == null else "market"
	station_tab = "title" if state == null else "hangar"
	if state != null:
		_show_persistent_station_nav(state)
	var hud_w := size.x if size.x > 0.0 else 1920.0
	var width := 960.0
	var stack := _menu_stack(width, 14 if state == null else 84, maxf(856.0, hud_w - width - 24.0), 10, 7, state != null)
	stack.name = "HangarUpperRightNav"
	if state == null:
		_title_tabs(_row(stack, 5))
		var info := _row(stack, 8)
		var sunday_cli := "--sunday-pay" in OS.get_cmdline_user_args()
		var start := "Sunday Pay: repair your grounded Rook at Astra Berth 4." if sunday_cli else "New operation: repair your grounded Rook at Astra Berth 4."
		var preview := _add_label(info, title_preview if can_resume else start, 17, CYAN)
		preview.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		preview.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		preview.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		if can_resume:
			var sub := "Sunday Pay: repair your grounded Rook at Astra." if sunday_cli else "New operation: repair your grounded Rook at Astra."
			_add_label(info, sub, 16, MUTED).vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		var cameras_key := _station_key(info, "HIDE CAMERAS" if title_cameras else "DECK CAMERAS", false, func() -> void:
			title_cameras = not title_cameras
			show_station_hangar(null, hangar_cam_index))
		cameras_key.size_flags_horizontal = Control.SIZE_SHRINK_END
		if not title_cameras:
			return
	var cameras := _row(stack, 6)
	var label := _add_label(cameras, "DECK CAMERA", 14, CYAN)
	label.custom_minimum_size.x = 118
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	var names := ["OVERVIEW", "CRANE LOAD CAM", "FLIGHT TRAFFIC", "SHOWCASE" if state == null else "MY SHIP"]
	for i in names.size():
		var preset := i
		var legend := "[%s] %s" % [PilotBindings.caption("hangar_%d" % (i + 1)), names[i]]
		var key := _station_key(cameras, legend, cam_index == i, func() -> void:
			show_station_hangar(state, preset)
			hangar_camera_selected.emit(preset))
		key.add_theme_font_size_override("font_size", 14)
		if cam_index == i:
			key.grab_focus()
	if state != null and state.voyage.enabled:
		_nav_key(cameras, "Manage ship", "fleet", false).add_theme_font_size_override("font_size", 14)
		_nav_key(cameras, "Crane shift", "crane", false).add_theme_font_size_override("font_size", 14)
	else:
		var hint := _add_label(cameras, "Tap to change view" if OS.has_feature("android") else "· Drag to pan · Wheel to zoom", 13, MUTED)
		hint.vertical_alignment = VERTICAL_ALIGNMENT_CENTER

func show_named_games(names: PackedStringArray, can_save: bool, status: String, save: Callable, load_slot: Callable, back: Callable, docked_state: CampaignState = null) -> void:
	mode = "named_games"
	if docked_state != null:
		campaign = docked_state
		station_tab = "saves"
		_show_persistent_station_nav(docked_state)
	var stack := _menu_stack(896, 112 if docked_state != null else 158, 84, 24, 16, docked_state != null)
	_add_label(stack, "Named games", 34, WHITE)
	if not status.is_empty():
		_add_label(stack, status, 18, AMBER).autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	if can_save:
		var writer := _inset(stack, 10, 16)
		_add_label(writer, "SAVE A CHECKPOINT", 16, CYAN)
		_add_label(writer, "Saves your docked progress." if docked_state != null else "Saves this encounter." if space_checkpoint else "Saves the last phase checkpoint.", 18, MUTED)
		var entry := LineEdit.new()
		entry.placeholder_text = "Save name (1–40 letters, numbers, spaces, - or _)"
		entry.max_length = 40
		entry.text = save_draft
		entry.text_changed.connect(func(text: String) -> void: save_draft = text)
		entry.custom_minimum_size.y = 46
		writer.add_child(entry)
		entry.text_submitted.connect(func(text: String) -> void:
			SynthAudio.play_ui(get_tree(), "ui_click")
			save.call(text))
		_add_button(writer, "SAVE AS", func() -> void: save.call(entry.text))
	var reader := _inset(stack, 10, 16)
	_add_label(reader, "SAVED CHECKPOINTS", 16, CYAN)
	if names.is_empty():
		_add_label(reader, "No named games yet.", 19, MUTED)
	else:
		var slots := _option_button()
		for label in names:
			slots.add_item(label)
		if selected_slot in names:
			slots.select(names.find(selected_slot))
		slots.item_selected.connect(func(index: int) -> void: selected_slot = names[index])
		reader.add_child(slots)
		_add_button(reader, "LOAD SELECTED GAME", func() -> void: load_slot.call(slots.get_item_text(slots.selected)))
	back_action = back
	_add_button(stack, "BACK", back).grab_focus()

const PortConsole := preload("res://scripts/port_console.gd")
var port_console: PortConsole

func show_sector_map(state: CampaignState = null, page := "chart") -> void:
	mode = "sector"
	if state != null:
		campaign = state
		station_tab = "sector"
	var stack := _menu_stack(1852, 84, 34, 16, 0, state != null)
	if state == null or not state.voyage.enabled:
		if state != null:
			_show_persistent_station_nav(state)
		_add_label(stack, "Select a rescue sector", 32, WHITE)
		for id: String in SectorCatalog.AVAILABLE:
			var key := _add_button(stack, SectorCatalog.name_for(id), sector_selected.emit.bind(id))
			key.disabled = state != null and not state.can_visit(id)
		back_action = sector_cancelled.emit
		if state == null or station_history.is_empty():
			_add_button(stack, "BACK", back_action).grab_focus()
		return
	port_console = PortConsole.new()
	port_console.sunday_pay = sunday_pay
	port_console.views = port_views
	port_console.first_ship_tip = first_ship_tip
	port_console.reduced_effects = settings.get("reduced_effects", false)
	port_console.custom_minimum_size = Vector2(0, 924)
	stack.add_child(port_console)
	station_audio_created.emit(port_console.sound)
	port_console.command.connect(func(action: String, arg: Variant, count: int) -> void:
		port_requested.emit(action, arg, count))
	port_console.navigated.connect(func(tabs: HBoxContainer) -> void:
		_show_persistent_station_nav(port_console.pilot)
		if tabs:
			_local_tabs(tabs, port_console.pilot))
	port_console.navigate.connect(_trigger_station_tab.bind(state))
	port_console.setup(state, page)

func _record_header(stack: VBoxContainer, record: Dictionary, worlds: int) -> void:
	var top := _row(stack, 22)
	var medal := CampaignMedal.new()
	medal.name = "CampaignMedal"
	medal.rank = int(record.rank)
	medal.custom_minimum_size = CampaignMedal.SIZE
	top.add_child(medal)
	var pilot := VBoxContainer.new()
	pilot.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	pilot.alignment = BoxContainer.ALIGNMENT_CENTER
	top.add_child(pilot)
	_add_label(pilot, "TOUR %d COMPLETE    /    %d WORLDS SECURED" % [record.tour, worlds], 16, CYAN)
	_add_label(pilot, CampaignHonors.RANKS[record.rank], 32, WHITE)
	_add_label(pilot, "%s medal    /    %d of 1000 points" % [CampaignHonors.MEDALS[record.rank], record.rating], 21, AMBER)
	var division := "DEVELOPER-ASSISTED" if record.assisted else "UNASSISTED"
	var date := _add_label(pilot, "%s    /    %s" % [division, str(record.completed_at).replace("T", " ")], 17, MUTED)
	date.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var loadout := _inset(top, 9, 14)
	loadout.get_parent().custom_minimum_size.x = 660
	loadout.alignment = BoxContainer.ALIGNMENT_CENTER
	_add_label(loadout, "FINAL LOADOUT", 16, CYAN)
	var summary := _add_label(loadout, CampaignHonors.loadout_text(record.loadout), 18, WHITE)
	summary.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	summary.add_theme_constant_override("line_spacing", 5)

func _record_statistics(stack: VBoxContainer, record: Dictionary) -> void:
	var inset := _inset(stack, 6, 12)
	var scroll := ScrollContainer.new()
	scroll.name = "CampaignStatistics"
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_SHOW_ALWAYS
	var header := MarginContainer.new()
	inset.add_child(header)
	_ledger_line(header, ["STATISTICS    /    SCROLL FOR ALL", "THIS TOUR", "LIFETIME"], true, true)
	inset.add_child(scroll)
	header.add_theme_constant_override("margin_right", ceili(scroll.get_v_scroll_bar().get_combined_minimum_size().x))
	var table := VBoxContainer.new()
	table.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	table.add_theme_constant_override("separation", 3)
	scroll.add_child(table)
	_ledger_rows(table, record.totals, record.lifetime, true)
	# Show whole rows at both ends, including when the font scale changes.
	var first: Control = table.get_child(0)
	scroll.custom_minimum_size.y = first.get_combined_minimum_size().y * 8 + table.get_theme_constant("separation") * 7
	var points := CampaignHonors.score_parts(record.totals, record.damage_complete)
	var breakdown := _row(stack, 25)
	for field: Array in [["Accuracy", "accuracy", 300], ["Combat", "combat", 300], ["Survival", "survival", 250], ["Streak", "streak", 150]]:
		var pair := _row(breakdown)
		pair.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_add_label(pair, field[0], 18, MUTED).size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var score := _add_label(pair, "%d / %d" % [points[field[1]], field[2]], 18, WHITE)
		score.add_theme_font_override("font", heading_font)
	var note := "Spending credits leaves your rank unchanged."
	if not record.damage_complete:
		note += "    Earlier hull damage was untracked. Survival points are unavailable for this tour."
	elif not record.lifetime_damage_complete:
		note += "    Lifetime hull damage counts tracked flights only."
	_add_label(stack, note, 16, MUTED).autowrap_mode = TextServer.AUTOWRAP_WORD_SMART

func show_campaign_result(record: Dictionary, actions: Array[Dictionary], final_sector: String = "") -> void:
	mode = "campaign_result"
	var stack := _menu_stack(1500, 148, 210, 26, 14)
	var worlds := CampaignHonors.record_sectors(record).size()
	_record_header(stack, record, worlds)
	if not final_sector.is_empty() and campaign != null and campaign.debrief.rescue in [CampaignState.FINAL_RESCUE_PAY, 20000]:
		_add_label(stack, "ALL SIX WORLDS SECURED    /    FINAL RESCUE   +%d CR" % campaign.debrief.rescue, 20, AMBER)
	if worlds == SectorCatalog.AVAILABLE.size() and record.tour == 1:
		var arrival := ""
		if campaign != null and not final_sector.is_empty():
			arrival = SectorCatalog.home_report(final_sector, campaign.home_manifest, campaign.vespera_boarding, campaign.xylo_reeds)
		var lines := "Your sister knocked twice on the hangar wall. The second manifest answered. Tomas, if they can ask for help, do we go back?"
		if not arrival.is_empty():
			lines = arrival + "\n" + lines
		var relay := "VANGUARD RELAY · LARK    /    " if campaign != null and campaign.voyage.enabled else "LARK    /    "
		var epilogue := _add_label(stack, relay + lines, 18, Console.ICE)
		epilogue.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		epilogue.add_theme_constant_override("line_spacing", 4)
	_record_statistics(stack, record)
	if actions.is_empty():
		return
	_primary(_add_button(stack, actions[0].label, actions[0].action))
	if actions.size() == 1 and actions[0].label.begins_with("BACK"):
		back_action = actions[0].action
	if actions.size() > 1:
		var buttons := _command_grid(stack, 2)
		for action: Dictionary in actions.slice(1):
			var key := _add_button(buttons, action.label, action.action)
			key.size_flags_horizontal = Control.SIZE_EXPAND_FILL

func _record_fields(parent: HBoxContainer, values: Array, header: bool) -> void:
	for i in values.size():
		var field := _add_label(parent, values[i], 15 if header else 17, CYAN if header else WHITE)
		field.mouse_filter = Control.MOUSE_FILTER_IGNORE
		field.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		field.custom_minimum_size.x = [156, 132, 212, 243, 115][i]
		field.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT

func _hall_row(rows: VBoxContainer, entry: Dictionary, go_back: Callable) -> void:
	var heading := "%04d / %s" % [entry.rating, CampaignHonors.RANKS[entry.rank]]
	var row_name := "Record%d" % rows.get_child_count()
	var key := _add_button(rows, heading, func() -> void:
		hall_scroll = rows.get_parent().scroll_vertical
		var restore := func() -> void:
			go_back.call()
			Console.restore_focus(menu, row_name)
		show_campaign_result(entry, [{"label": "BACK TO RECORDS", "action": restore}]))
	key.name = row_name
	key.custom_minimum_size.y = 56
	var detail := HBoxContainer.new()
	detail.add_theme_constant_override("separation", 10)
	detail.mouse_filter = Control.MOUSE_FILTER_IGNORE
	key.add_child(detail)
	detail.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	detail.offset_left = 486
	var values := [str(entry.tour), str(CampaignHonors.record_sectors(entry).size()),
		str(CampaignState.SHIPS[entry.loadout.ship].name), str(entry.completed_at).replace("T", " "), str(entry.operation_id).left(8)]
	_record_fields(detail, values, false)
	key.tooltip_text = "%s    /    %s" % [heading, "    /    ".join(values)]

func show_hall_of_fame(records: Array[Dictionary], assisted: bool, back: Callable, toggle: Callable, docked_state: CampaignState = null) -> void:
	mode = "hall_of_fame"
	if hall_assisted != assisted:
		hall_scroll = 0
	hall_assisted = assisted
	if docked_state != null:
		campaign = docked_state
		station_tab = "hall"
		_show_persistent_station_nav(docked_state)
	var stack := _menu_stack(1500, 94 if docked_state != null else 148, 210, 26, 15, docked_state != null)
	var top := _row(stack, 25)
	_add_label(top, "Hall of Fame", 36, WHITE)
	var category := _add_label(top, "DEVELOPER-ASSISTED" if assisted else "UNASSISTED", 17, AMBER if assisted else CYAN)
	category.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	category.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var category_key := _add_button(top, "SHOW " + ("UNASSISTED" if assisted else "DEVELOPER-ASSISTED") + " RECORDS", toggle)
	category_key.size_flags_horizontal = Control.SIZE_SHRINK_END
	if records.is_empty():
		var empty := _inset(stack, 8, 26)
		_add_label(empty, "No completed tours in this category yet.", 23, WHITE)
		var explanation := "Operations that used developer assistance appear here." if assisted else "Complete a tour without developer assistance to appear here."
		_add_label(empty, explanation + " Completed tours are recorded when you retire or begin another tour.", 18, MUTED)
	else:
		_add_label(stack, "Highest rating first. Select a tour to review its medal, equipment and flight record.", 18, MUTED)
		var table := _inset(stack, 7, 12)
		var header := _row(table)
		var title := _add_label(header, "   RATING    /    RANK", 15, CYAN)
		title.custom_minimum_size.x = 476
		_record_fields(header, ["TOUR", "WORLDS", "SHIP", "COMPLETED", "OPERATION"], true)
		var scroll := ScrollContainer.new()
		scroll.name = "HallOfFameRecords"
		scroll.custom_minimum_size.y = minf(9, records.size()) * 62 - 6
		scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
		scroll.follow_focus = true
		table.add_child(scroll)
		scroll.set_deferred("scroll_vertical", hall_scroll)
		var rows := VBoxContainer.new()
		rows.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		rows.add_theme_constant_override("separation", 6)
		scroll.add_child(rows)
		var go_back := show_hall_of_fame.bind(records, assisted, back, toggle, docked_state)
		for record: Dictionary in records:
			_hall_row(rows, record, go_back)
	back_action = back
	_add_button(stack, "BACK", back).grab_focus()

func _add_secondary_selector(stack: VBoxContainer, state: CampaignState, compact: bool = false) -> void:
	var selector := _option_button()
	selector.name = "SecondarySelector"
	var available := not state.ship.is_empty() and (state.secondary or state.swarm_launcher or state.emp_launcher)
	var capacity := 0 if state.ship.is_empty() else int(CampaignState.SHIPS[state.ship].ammo)
	var heading := _row(stack)
	var label := _add_label(heading, "SECONDARY    /    " + ("ORD" if OS.has_feature("android") else PilotBindings.caption("secondary")), 15, CYAN if available else MUTED)
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	var remaining := _add_label(heading, "BAY    %d / %d" % [state.ammo, capacity], 15, AMBER if available and state.ammo == 0 else WHITE)
	remaining.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	selector.custom_minimum_size = Vector2(300, 40)
	selector.add_theme_font_size_override("font_size", 16)
	if compact:
		stack.add_child(selector)
	else:
		heading.add_child(selector)
	if not available:
		selector.add_item("HULL REQUIRED" if state.ship.is_empty() else "NO SECONDARY FITTED")
		selector.disabled = true
		return
	selector.add_theme_stylebox_override("normal", Console.keycap(Color("#183444"), Console.ICE, true))
	var weapons := CampaignState.SECONDARIES.keys()
	for i in weapons.size():
		var weapon: String = weapons[i]
		var spec: Dictionary = CampaignState.SECONDARIES[weapon]
		selector.add_item("%s / %d ORDNANCE" % [str(spec.name).to_upper(), spec.ammo])
		selector.set_item_disabled(i, not state.owns_secondary(weapon))
	selector.select(weapons.find(state.selected_secondary))
	selector.item_selected.connect(func(index: int) -> void: secondary_selected.emit(weapons[index]))

func _command_grid(parent: Control, columns: int) -> GridContainer:
	var grid := GridContainer.new()
	grid.columns = columns
	grid.add_theme_constant_override("h_separation", 10)
	grid.add_theme_constant_override("v_separation", 6)
	parent.add_child(grid)
	return grid

func _debug_button(parent: Control, label: String, action: String, selected := false) -> Button:
	var key := _add_button(parent, label, func() -> void: debug_action.emit(action))
	key.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	key.custom_minimum_size.y = 41
	if selected:
		key.theme_type_variation = &"CommandKey"
	return key

func show_debug(god_mode: bool, zero_heat: bool = false, infinite_ammo: bool = false, one_hit: bool = false, active_ship: String = "") -> void:
	mode = "debug"
	var stack := _menu_stack(1240, 146, 84, 22, 10)
	var heading := _row(stack)
	_add_label(heading, "Developer testing", 30, WHITE).size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_add_label(heading, "ASSISTED RUN", 16, AMBER).vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_add_label(stack, "Training uses a test save. Cheats mark the operation assisted.  [+] Grant 1,000 CR and 5 REP (local standing for pilots).", 17, MUTED)

	var craft := _inset(stack, 6, 10)
	_add_label(craft, "FLYABLE SHIPS", 16, CYAN)
	var ships_grid := _command_grid(craft, 3)
	ships_grid.name = "DebugShipSelectorGrid"
	for id: String in ["rook", "hawk", "titan", "bastion", "emergency"]:
		var current := id == active_ship
		var label := ("ACTIVE    /    " if current else "EQUIP ") + str(CampaignState.SHIPS[id].name).to_upper()
		_debug_button(ships_grid, label, id, current)
	_debug_button(ships_grid, "UNLOCK ALL SHIPS TO HANGAR", "all_ships")

	_add_label(stack, "SECTOR TEST", 16, CYAN)
	var sectors := _command_grid(stack, 6)
	for id in SectorCatalog.AVAILABLE:
		_debug_button(sectors, SectorCatalog.name_for(id).to_upper(), "sector:" + id)
	_add_label(stack, "PHASE WARP", 16, CYAN)
	var grid := _command_grid(stack, 4)
	for phase: String in CampaignState.PHASES:
		_debug_button(grid, "JUMP    /    " + phase.replace("_", " ").to_upper(), "phase:" + phase)

	var modifiers := _inset(stack, 6, 10)
	_add_label(modifiers, "ASSISTANCE", 16, CYAN)
	var toggles := _command_grid(modifiers, 4)
	for entry: Array in [["god", "God mode", god_mode], ["zero_heat", "Zero heat", zero_heat],
			["infinite_ammo", "Infinite ordnance", infinite_ammo], ["one_hit", "One-hit exposed targets", one_hit]]:
		_debug_button(toggles, entry[1] + ("    /    ON" if entry[2] else "    /    OFF"), entry[0], entry[2])
	var actions := _command_grid(modifiers, 4)
	_debug_button(actions, "Reset wallet to zero", "reset_credits")
	_debug_button(actions, "Refill hull, shields and ammo", "refill")
	_debug_button(actions, "Max equipment", "max")
	_debug_button(actions, "Defeat current boss", "kill_boss")

	var footer := _row(stack, 22)
	_primary(_debug_button(footer, "PLAY STARTING SEQUENCE", "play_opening"))
	_primary(_debug_button(footer, "PLAY ENDING COMPLETION SEQUENCE", "play_completion"))
	_debug_button(footer, "CLOSE DEBUG PANEL", "close")

class CataloguePortrait extends Control:
	const TILE := 256

	func _init() -> void:
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func draw_tile(texture: Texture2D, index: int) -> void:
		if index < 0:
			return
		var columns := floori(float(texture.get_width()) / TILE)
		var cell := Vector2(index % columns, floori(float(index) / columns))
		var square := Vector2.ONE * minf(size.x, size.y)
		draw_texture_rect_region(texture, Rect2((size - square) * 0.5, square),
			Rect2(cell * TILE, Vector2.ONE * TILE))

class SectorIcon extends CataloguePortrait:
	const WORLDS := preload("res://assets/catalogue/sectors.png")
	var sector := "ignis"

	func _draw() -> void:
		draw_tile(WORLDS, SectorCatalog.AVAILABLE.find(sector))

class MarketIcon extends CataloguePortrait:
	const MARKET := preload("res://assets/catalogue/market.png")
	# Row order in the market and the source atlas produced by render_catalogue.gd.
	const ITEMS: Array[String] = [
		"rook", "hawk", "titan", "bastion",
		"primary", "secondary", "swarm", "emp",
		"shield", "armor", "cooling", "countermeasures",
		"tractor", "headlight", "ammo", "flare_reload"
	]
	var kind := "rook"

	func _draw() -> void:
		draw_tile(MARKET, ITEMS.find(kind))

func _add_settings(stack: VBoxContainer) -> void:
	var area := _inset(stack, 5, 10)
	var switches := _row(area, 10)
	var training := mode in ["pause", "pause_settings", "complete"] and flight != null and flight.training
	var text_key := "hide_training_target_text" if training else "hide_mission_target_text"
	for item in [["mute", "Mute"], ["shake", "Shake"], ["chase_camera", "Chase view"], ["target_ranges", "Brackets & ranges"], [text_key, "Hide target text"]]:
		var check := CheckBox.new()
		check.text = item[1]
		check.add_theme_font_size_override("font_size", 17)
		check.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		check.button_pressed = bool(settings.get(item[0], false))
		var key: String = item[0]
		check.toggled.connect(func(value: bool) -> void:
			setting_changed.emit(key, value)
			SynthAudio.play_ui(get_tree(), "ui_adjust"))
		switches.add_child(check)
	var selectors := _row(area, 16)
	_add_label(selectors, "Graphics [%s]" % PilotBindings.caption("graphics_cycle"), 18, MUTED).vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	var gfx_options := _option_button()
	gfx_options.name = "GraphicsQualitySelector"
	for gfx_label in ["Low", "Medium", "High"]:
		gfx_options.add_item(gfx_label)
	var current_q: int = int(settings.get("graphics_quality", 0 if bool(settings.get("reduced_effects", false)) else 1))
	gfx_options.selected = clampi(current_q, 0, 2)
	gfx_options.item_selected.connect(func(index: int) -> void: setting_changed.emit("graphics_quality", index))
	selectors.add_child(gfx_options)
	_add_label(selectors, "Flight response", 18, MUTED).vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	var options := _option_button()
	for option in ["Soft", "Balanced", "Responsive"]:
		options.add_item(option)
	options.selected = int(settings.get("response", 1))
	options.item_selected.connect(func(index: int) -> void: setting_changed.emit("response", index))
	selectors.add_child(options)
	for entry in [["voice_volume", "Crew, patrons and bosses", 70],
			["music_volume", "Ambient music", AmbientMusic.DEFAULT_VOLUME],
			["crowd_volume", "Cantina crowd", preload("res://scripts/cantina_crowd.gd").DEFAULT_VOLUME]]:
		var volume_row := _row(area, 15)
		var label := _add_label(volume_row, entry[1], 17, MUTED)
		label.custom_minimum_size.x = 202
		label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		var volume := HSlider.new()
		volume.name = entry[0]
		volume.min_value = 0
		volume.max_value = 100
		volume.step = 5
		volume.custom_minimum_size = Vector2(180, 30)
		volume.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		volume.value = int(settings.get(entry[0], entry[2]))
		volume_row.add_child(volume)
		var value_label := _add_label(volume_row, "%d%%" % volume.value, 17, Console.ICE)
		value_label.custom_minimum_size.x = 54
		value_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		value_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		var key: String = entry[0]
		volume.value_changed.connect(func(value: float) -> void:
			value_label.text = "%d%%" % value
			setting_changed.emit(key, int(value))
			SynthAudio.play_ui(get_tree(), "ui_adjust"))

func _add_label(parent: Node, text: String, font_size: int, color: Color) -> Label:
	var label := Label.new()
	label.text = text
	if font_size >= 24 or (font_size <= 16 and color in [CYAN, AMBER]):
		label.add_theme_font_override("font", title_font if font_size > 30 else heading_font)
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	parent.add_child(label)
	return label

func _add_button(parent: Node, text: String, action: Callable) -> Button:
	var button := Button.new()
	button.text = text
	button.alignment = HORIZONTAL_ALIGNMENT_LEFT
	button.custom_minimum_size.y = 44
	if parent is HBoxContainer:
		button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	button.pressed.connect(func() -> void:
		if button.is_visible_in_tree() and not button.disabled:
			SynthAudio.play_ui(get_tree(), "ui_click")
			action.call())
	parent.add_child(button)
	return button

func _option_button() -> OptionButton:
	var options := OptionButton.new()
	options.custom_minimum_size.y = 38
	options.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	options.pressed.connect(func() -> void: SynthAudio.play_ui(get_tree(), "ui_click"))
	options.item_selected.connect(func(_index: int) -> void: SynthAudio.play_ui(get_tree(), "ui_adjust"))
	return options

func _text(at: Vector2, text: String, size_px: int = 20, color: Color = WHITE) -> void:
	draw_string(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size_px, color)

func _annunciator(x: float, title: String, level: float, tint: Color, warning: bool, reduced: bool) -> void:
	# The metal rim, elastomer gasket and recessed backing are part of the
	# artwork. Project the eight lens wells inside the existing 111 × 32 seat.
	var lettering := tint.lerp(WHITE, 0.35) if warning else Color("#b7c9ce")
	draw_string(font, Vector2(x - 2, 730), title, HORIZONTAL_ALIGNMENT_CENTER, 110, 10, lettering)
	for i in 8:
		var at := Vector2(x + 11.0 + 12.0 * i, 741.0)
		var light := 1.0 if warning else clampf(level * 8.0 - i, 0.0, 1.0)
		draw_circle(at + Vector2(0, 0.55), 4.27, Color("#41515c"), true, -1, true)
		draw_circle(at, 4.1, Color("#030b10"), true, -1, true)
		draw_circle(at, 2.97, Color("#152129").lerp(tint, light), true, -1, true)
		if light > 0.0:
			if not reduced:
				draw_circle(at, 4.89, Color(tint, 0.12 * light), true, -1, true)
			draw_circle(at - Vector2(0.51, 0.68), 1.62, Color(WHITE, 0.59 * light), true, -1, true)
		else:
			draw_arc(at, 2.28, PI * 1.09, PI * 1.77, 8, Color("#526571"), 0.69, true)

func _draw_console() -> void:
	var reduced: bool = settings.get("reduced_effects", false)
	var electrical := gate_warning or lightning_warning
	var interference := flight.radar_static_remaining > 0 or electrical or thermal_warning
	var hazard := interference or flight.hull < flight.max_hull * 0.30
	var power := Color("#69c4d1")
	match flight.power_mode:
		"weapons": power = AMBER
		"shields": power = Color("#81aaff")
		"engines": power = Color("#84deb1")
	var venting := flight.overheat_remaining > 0.0
	var heat_color := Color("#ff7860") if venting else AMBER if flight.heat > 55 else CYAN
	draw_set_transform_matrix(CockpitInstruments.artwork_transform(size))
	var heading := "DEFLECTOR" if flight.max_shields > 0 else "NO DEFLECTOR"
	_annunciator(447, "CAUTION" if hazard else heading, flight.shield_fraction(),
		AMBER if hazard else power, hazard, reduced)
	_annunciator(798, "VENTING" if venting else "THERMAL LOAD", flight.heat / 100.0,
		heat_color, venting, reduced)
	draw_set_transform_matrix(Transform2D.IDENTITY)

	var spill := power
	var intensity := 0.085
	if not reduced and flight.fire_cooldown > 0.0:
		var pulse := clampf(flight.fire_cooldown / (0.25 if flight.primary_level == 1 else 0.125), 0, 1)
		spill = Color("#fbd398") if flight.primary_level == 0 else Color("#85dcff")
		intensity += 0.40 * pulse * pulse
	if flight.damage_flash > 0:
		spill = AMBER if flight.last_hit_hull else CYAN
		intensity += (0.05 if reduced else 0.45) * clampf(flight.damage_flash / 0.35, 0, 1)
	if interference:
		spill = Color("#baacff") if electrical else Color("#f1a666") if thermal_warning else Color("#92d89e")
		intensity += 0.04 if reduced else 0.105 + 0.045 * sin(flight.elapsed * 7.0)
	_draw_canopy_rail(spill, minf(intensity, 0.62))

func _draw_canopy_rail(spill: Color, intensity: float) -> void:
	# The active cabin has the trim mask, including visible hinge occlusion.
	if cockpit_livery != null:
		cockpit_livery.set_shader_parameter("rail_light", Color(spill, intensity))
		rail_lit = intensity > 0.0

func _draw_glass_fracture(side: float) -> void:
	var origin := Vector2(145, 359) if side < 0 else Vector2(1250, 395)
	var paths := [
		[Vector2.ZERO, Vector2(14, -6), Vector2(21, -3), Vector2(38, -15), Vector2(57, -16)],
		[Vector2(21, -3), Vector2(29, 6), Vector2(45, 12), Vector2(51, 25)],
		[Vector2(38, -15), Vector2(40, -22), Vector2(55, -31)],
		[Vector2.ZERO, Vector2(11, 9), Vector2(17, 24), Vector2(35, 32)]]
	for path: Array in paths:
		var crack := PackedVector2Array()
		for vertex: Vector2 in path:
			crack.append(origin + vertex * Vector2(-side, 1))
		draw_polyline(crack, Color(0.86, 0.94, 0.95, 0.44), 1.1, true)

# The projected symbols use the same optical weight against snow and starlight.
# Draw the keyline under the live centreline without filling the sight aperture.
func _cue_line(a: Vector2, b: Vector2, tint: Color, weight := 1.8) -> void:
	draw_line(a, b, GLASS_INK, weight + 2.7, true)
	draw_line(a, b, tint, weight, true)

func _cue_arc(at: Vector2, radius: float, start: float, end: float, ink: Color, width := 1.8) -> void:
	var steps := clampi(ceili(radius * absf(end - start) / 3.0), 6, 100)
	draw_arc(at, radius, start, end, steps, GLASS_INK, width + 2.7, true)
	draw_arc(at, radius, start, end, steps, ink, width, true)

func _cue_path(points: PackedVector2Array, ink: Color, width := 1.8) -> void:
	draw_polyline(points, GLASS_INK, width + 2.7, true)
	draw_polyline(points, ink, width, true)

func _draw_flight_path(center: Vector2) -> void:
	if in_transit:
		return
	if not hostile_bearing.is_zero_approx() and not flight.training:
		var turn := center + hostile_bearing * 152
		var normal := hostile_bearing.orthogonal()
		for i in 2:
			var tip := turn - hostile_bearing * i * 10
			var base := tip - hostile_bearing * 10
			_cue_path(PackedVector2Array([base - normal * 10, tip, base + normal * 10]), CYAN if salvage_bearing else FLIGHT_RED, 3.1)
		flight_labels.reserve(turn - hostile_bearing * 10, 17)
	var level := Vector2.from_angle(sensors.horizon_bank)
	var horizon := center + Vector2(0, -sensors.below_horizon * 90)
	for side: float in [-1.0, 1.0]:
		var end := horizon + level * side * 87
		_cue_path(PackedVector2Array([end + level.orthogonal() * 7, end,
			horizon + side * level * 56]), Color("#a2e7ee"))
		flight_labels.reserve(horizon + side * level * 72, 19)
	if flight.offset_velocity.length_squared() > 2.5:
		var motion := Vector2(flight.offset_velocity.x, -flight.offset_velocity.y) / maxf(1, flight.speed)
		var pip := center + motion.limit_length(1.0) * flight_labels.area.size.y * 0.12
		_cue_arc(pip, 6.6, 0, TAU, FLIGHT_PALE)
		for axis: Vector2 in [Vector2.LEFT, Vector2.RIGHT, Vector2.UP]:
			_cue_line(pip + axis * 7, pip + axis * (13 if axis.y else 17), FLIGHT_PALE)
		flight_labels.reserve(pip, 19)
	if show_lead and flight.primary_level == 1:
		var intercept := flight_labels.project(lead_marker)
		if flight_labels.glass.has_point(intercept) and not flight_labels.combiner.has_point(intercept):
			for side: float in [-1.0, 1.0]:
				_cue_arc(intercept, 9, side * PI * 0.5 - 1.24, side * PI * 0.5 + 1.24, FLIGHT_AMBER, 2.2)
			draw_circle(intercept, 3.4, GLASS_INK, true, -1, true)
			draw_circle(intercept, 1.75, FLIGHT_AMBER, true, -1, true)
			flight_labels.reserve(intercept, 13)
	if sensors.collision_seconds < FlightDeckSensors.WARNING_WINDOW and sensors.escape_side != 0:
		var escape := Vector2(sensors.escape_side, 0)
		var arrow := center + escape * 109 + Vector2.DOWN * 62
		for i in 2:
			var tip := arrow - escape * 11 * i
			_cue_path(PackedVector2Array([tip - escape * 10 + Vector2.UP * 9, tip,
				tip - escape * 10 + Vector2.DOWN * 9]), FLIGHT_AMBER, 2.8)
		flight_labels.reserve(arrow - escape * 11, 16)

func _draw_reticle(center: Vector2, sight: Vector2) -> void:
	# The fixed steering datum is independent of the banked horizon,
	# the velocity vector and the pilot's aim.
	if center.distance_squared_to(sight) > 1400.0:
		_cue_path(PackedVector2Array([center + Vector2(-8, 0), center + Vector2(-3, 0),
			center + Vector2(0, 4), center + Vector2(3, 0), center + Vector2(8, 0)]), CYAN, 1.6)
	var ink := Color("#ffdf9e") if flight.hit_flash > 0 else Color("#94f4f7")
	if friendly_aim:
		ink = FLIGHT_AMBER
		_cue_line(sight + Vector2(-12, 12), sight + Vector2(12, -12), ink, 3.2)
	# Some high pursuit modules project onto the combiner. Preserve the
	# exact point of aim while clearing its text and the time display.
	var compact := flight_labels.combiner.grow(-9).has_point(sight)
	for i in 4:
		var angle := i * 0.5 * PI
		var direction := Vector2.from_angle(angle)
		if compact:
			_cue_line(sight + direction * 7, sight + direction * 12, ink, 1.8)
		else:
			_cue_arc(sight, 12.8, angle + 0.14, angle + 0.5 * PI - 0.14, ink)
			_cue_line(sight + direction * 16, sight + direction * 23, ink, 2.2)
		if flight.hit_flash > 0:
			var diagonal := Vector2.from_angle(angle + PI * 0.25)
			_cue_line(sight + diagonal * 4.7, sight + diagonal * 9.5, FLIGHT_AMBER, 2.3)
	draw_circle(sight, 3.1, GLASS_INK, true, -1, true)
	draw_circle(sight, 1.55, FLIGHT_PALE, true, -1, true)
	if flight.heat > 2.0:
		var hot := FLIGHT_RED if flight.heat >= 76.0 else FLIGHT_AMBER
		var start := PI * 0.12
		var span := PI * 0.76
		var radius := 17.0 if compact else 29.0
		_cue_arc(sight, radius, start, start + span, Color("#7e909b"), 1.1)
		_cue_arc(sight, radius, start, start + span * clampf(flight.heat * 0.01, 0, 1), hot, 2.8)

func _flight_backing(box: Rect2, accent: Color, stripe := true) -> void:
	var a := box.position
	var b := box.end
	var corners := PackedVector2Array([a, Vector2(b.x - 6, a.y), Vector2(b.x, a.y + 6),
		b, Vector2(a.x + 6, b.y), Vector2(a.x, b.y - 6)])
	var top := Color("#10232fed")
	var bottom := Color("#04121af2")
	draw_polygon(corners, PackedColorArray([top, top, top, bottom, bottom, bottom]))
	draw_line(a, corners[1], Color("#8eafb579"), 1.2)
	draw_line(corners[4], b, Color("#00070dc2"), 1.6)
	if stripe:
		draw_line(a + Vector2(1, 2), corners[5] + Vector2(1, 0), accent, 2.0)

func _flight_width(content: String, pixels: int) -> float:
	return ceilf(font.get_string_size(content, HORIZONTAL_ALIGNMENT_LEFT, -1, pixels).x)

func _draw_transmission(channel: String, caption: String, hostile: bool) -> void:
	if caption.is_empty():
		return
	var measured := maxf(_flight_width(caption, 21), _flight_width(channel, 15)) + 2
	var cap := flight_labels.glass.size.x * 0.59
	# Balance two-line calls and keep the signal on its usual side of
	# the sight. A narrower column can clear the cursor in the same band.
	var width := measured if measured <= cap else minf(cap, ceilf(measured * 0.56))
	var location := Rect2()
	var split := flight_labels.area.get_center().y
	var band := Vector2(0, split - 8) if hostile else Vector2(split + 8, flight_labels.area.end.y)
	var span := 0.0
	var cost := INF
	for factor: float in [1.0, 0.77, 0.54]:
		var proposed := minf(measured, maxf(455.0, floorf(width * factor)))
		var lines := font.get_multiline_string_size(caption, HORIZONTAL_ALIGNMENT_CENTER, proposed, 21)
		var extent := Vector2(proposed + 38, ceilf(lines.y) + 36)
		var top := maxf(flight_labels.glass.position.y, flight_labels.combiner.end.y + 14) if hostile else flight_labels.glass.end.y - 52 - extent.y
		var at := Vector2(flight_labels.area.get_center().x - extent.x * 0.5, top)
		var fit := flight_labels.nearest(extent, PackedVector2Array([at]), true, band)
		if not fit.has_area():
			continue
		var candidates: Array[Rect2] = [fit]
		if flight_labels.hidden_tracks(fit) > 0:
			# An upper transmission can otherwise span the entire firing
			# line. Try both margins before covering a visible module.
			for x in [44, flight_labels.area.end.x - 44 - extent.x]:
				var side := Rect2(Vector2(x, top).round(), extent)
				if side.position.y >= band.x and side.end.y <= band.y and flight_labels.free_at(side):
					candidates.append(side)
		for box in candidates:
			var score := absf(box.position.x - at.x) + 4 * absf(box.position.y - top) + (1.0 - factor) * 190
			score += 740.0 * flight_labels.hidden_tracks(box)
			if score < cost:
				span = proposed
				location = box
				cost = score
		if cost < 42 or proposed <= 455.0:
			break
	if not location.has_area():
		return
	var id := &"intercept" if hostile else &"story"
	flight_labels.panels[id] = location
	flight_labels.blocked.append(location)
	var signal_color := Color("#ffab90") if hostile else CYAN
	_flight_backing(location, signal_color)
	var left := location.position + Vector2(19, 5)
	draw_string(font, left + Vector2.DOWN * font.get_ascent(15), channel, HORIZONTAL_ALIGNMENT_CENTER, span, 15, signal_color)
	draw_multiline_string(font, left + Vector2.DOWN * (21 + font.get_ascent(21)), caption, HORIZONTAL_ALIGNMENT_CENTER, span, 21, -1, FLIGHT_PALE)

func track_transfer(camera: Camera3D, point: Vector3, radius: float, progress := -1.0, locked := false) -> void:
	# Project the same wing station and radius used for the transfer. The
	# pilot lines up the center of the ship, independent of gun aim.
	var depth := -camera.to_local(point).z
	guide_radius = 0
	if depth < 4 or depth > 180:
		return
	guide_center = camera.unproject_position(point)
	var edge := camera.unproject_position(point + camera.global_basis.x * radius)
	guide_radius = clampf(guide_center.distance_to(edge), 22, 134)
	guide_progress = progress
	guide_locked = locked

# Cut the transfer track at the sight aperture when the two projected
# circles intersect. The timing and angular span stay on the real target.
func _transfer_arc(at: Vector2, radius: float, start: float, end: float, ink: Color, weight: float) -> void:
	var aim := flight_labels.project(cursor)
	var separation := at.distance_to(aim)
	var keepout := 34.0 if flight.heat > 2.0 else 26.0
	if absf(separation - radius) >= keepout:
		_cue_arc(at, radius, start, end, ink, weight)
	elif separation + radius > keepout:
		var gap := acos(clampf((separation * separation + radius * radius - keepout * keepout) /
			(2.0 * separation * radius), -1.0, 1.0))
		var direction := wrapf(at.angle_to_point(aim), start - gap, start - gap + TAU)
		var left := minf(end, direction - gap)
		var right := maxf(start, direction + gap)
		if left > start:
			_cue_arc(at, radius, start, left, ink, weight)
		var limit := minf(end, direction + TAU - gap)
		if right < limit:
			_cue_arc(at, radius, right, limit, ink, weight)

func _draw_transfer(at: Vector2, radius: float) -> void:
	var light := Color("#9ff1cb")
	var aim := flight_labels.project(cursor)
	# Short radial marks indicate the physical tolerance. A separate
	# crescent outside them measures time held in the transfer envelope.
	# On a centred, distant approach the projected circle can sit entirely
	# inside the reticle. Keep four diagonal marks in its open quadrants.
	var centered := radius < 36.0 and at.distance_squared_to(aim) < 5.0 * 5.0
	if centered:
		for i in 4:
			var axis := Vector2.from_angle(i * PI * 0.5 + PI * 0.25)
			_cue_line(at + axis * (radius - 2.6), at + axis * (radius + 2.6), light, 2.1)
	for i in 12:
		var angle := i * TAU / 12.0
		var axis := Vector2.from_angle(angle)
		if centered or aim.distance_squared_to(at + axis * radius) < 36.0 * 36.0:
			continue
		var major := i % 3 == 0
		var delta := 6.0 if major else 2.6
		_cue_line(at + axis * (radius - delta), at + axis * (radius + delta),
			FLIGHT_PALE if guide_locked and major else light, 2.3 if major else 1.4)
		if major:
			_transfer_arc(at, radius, angle - 0.18, angle + 0.18, light, 1.6)
	if guide_progress < 0:
		return # A reed pallet only requires a single pass.
	var start := -1.18 * PI
	var span := 1.36 * PI
	_transfer_arc(at, radius + 14, start, start + span, Color("#799393"), 1.4)
	if guide_progress > 0.0:
		_transfer_arc(at, radius + 14, start, start + span * clampf(guide_progress, 0.0, 1.0),
			light if guide_locked else FLIGHT_AMBER, 2.9)
	if not show_target_text:
		return
	var label := "HOLD %d%%" % floori(guide_progress * 100) if guide_locked else "ALIGN"
	var extent := Vector2(_flight_width(label, 18) + 24, 32)
	var box := flight_labels.panel(&"guide", extent, FlightLabels.around(at, extent, radius + 25))
	if box.has_area():
		_flight_backing(box, light)
		_text(box.position + Vector2(12, 23), label, 18, light if guide_locked else FLIGHT_PALE)

func _cursor_slots(sight: Vector2, extent: Vector2, above: bool) -> PackedVector2Array:
	var candidates := FlightLabels.around(sight, extent, 46, above)
	if sight.y < flight_labels.combiner.end.y + extent.y:
		var top := flight_labels.combiner.end.y + FlightLabels.GAP + 1
		candidates.append(Vector2(sight.x + 46, top))
		candidates.append(Vector2(sight.x - 46 - extent.x, top))
	if guide_radius > 0 and not in_transit:
		var transfer := flight_labels.project(guide_center)
		var edge := guide_radius / flight_labels.scale + 25
		candidates.append(Vector2(transfer.x + edge, sight.y - extent.y * 0.5))
		candidates.append(Vector2(transfer.x - edge - extent.x, sight.y - extent.y * 0.5))
	return candidates

func _draw_cursor_prompts(sight: Vector2) -> void:
	if release_fire_hint and not in_transit:
		var hint := "RELEASE AND PRESS FIRE"
		var extent := Vector2(_flight_width(hint, 19) + 28, 36)
		var prompt := flight_labels.panel(&"release", extent, _cursor_slots(sight, extent, true))
		if prompt.has_area():
			_flight_backing(prompt, FLIGHT_AMBER)
			_text(prompt.position + Vector2(14, 25), hint, 19, FLIGHT_AMBER)
	if not show_target_text:
		return
	for contact in contacts:
		if not contact.has("focused_module"):
			continue
		var label: String = contact.focused_module
		var tint: Color = FLIGHT_PALE if contact.shielded else contact.color.lightened(0.37)
		var extent := Vector2(_flight_width(label, 17) + 24, 31)
		var box := flight_labels.panel(&"module", extent, _cursor_slots(sight, extent, false))
		if box.has_area():
			_flight_backing(box, tint)
			_text(box.position + Vector2(12, 22), label, 17, tint)
		break

func _draw_impact(center: Vector2) -> void:
	if flight.damage_flash <= 0.0 or flight.last_impact.is_empty():
		return
	var tone := FLIGHT_AMBER if flight.last_hit_hull else CYAN
	var extent := Vector2(_flight_width(flight.last_impact, 18) + 24, 32)
	var box := flight_labels.panel(&"impact", extent, FlightLabels.around(center, extent, 69, false))
	if box.has_area():
		_flight_backing(box, tone)
		_text(box.position + Vector2(12, 23), flight.last_impact, 18, tone)

func _incoming_marker(location: Vector2) -> void:
	var extent := INCOMING_SIZE
	var at := flight_labels.project(location)
	var target := at - extent * 0.5
	var box := flight_labels.nearest(extent, PackedVector2Array([target]), true)
	if not box.has_area():
		return
	flight_labels.blocked.append(box)
	var center := box.get_center()
	var offset := center.distance_squared_to(at) > 4.0
	# At the edge of the glass the broken diamond becomes a bearing
	# pointer. Its tip still indicates the true off-screen projection.
	var angle := center.angle_to_point(at) if offset else -PI * 0.5
	for i in 4:
		if offset and i == 2:
			continue
		var radial := Vector2.from_angle(angle + i * PI * 0.5)
		var tangent := radial.orthogonal()
		var side := center + radial * 10
		var tip := center + radial * (21 if i == 0 else 18)
		_cue_path(PackedVector2Array([side - tangent * 8, tip, side + tangent * 8]),
			FLIGHT_RED, 2.8 if i == 0 else 2.0)

func _target_bracket(at: Vector2, contact: Dictionary, tint: Color) -> void:
	if contact.get("boss_part", false):
		for i in 3:
			var angle := i * TAU / 3.0 - PI / 2.0
			var radial := Vector2.from_angle(angle)
			if contact.shielded:
				_cue_arc(at, 21, angle - 0.45, angle - 0.10, tint)
				_cue_arc(at, 21, angle + 0.10, angle + 0.45, tint)
			else:
				_cue_arc(at, 21, angle - 0.43, angle + 0.43, tint, 2.1)
				_cue_line(at + radial * 21, at + radial * 26, tint)
	else:
		for side: float in [-1.0, 1.0]:
			var corner := at + Vector2.ONE * 21 * side
			_cue_path(PackedVector2Array([corner - side * Vector2(0, 11), corner,
				corner - side * Vector2(11, 0)]), tint, 1.9)

func _contact_label(point: Vector2, label: String, tint: Color, radius: float, urgent := false, above := false) -> void:
	var extent := Vector2(_flight_width(label, 16) + 20, 28)
	var count := flight_labels.leaders.size()
	var box := flight_labels.tag(point, extent, radius, urgent, above)
	if not box.has_area():
		return
	var glyph := Color("#ffb8a8") if above else tint.lightened(0.36)
	if flight_labels.leaders.size() > count:
		_cue_line(flight_labels.leaders[count], flight_labels.leaders[count + 1], glyph, 1.35)
	_flight_backing(box, glyph, urgent)
	_text(box.position + Vector2(10, 20), label, 16, glyph)

func _escort_marker(at: Vector2, health: float, trailer: Rect2) -> void:
	# Protection is safety information, even with all target text hidden.
	var tint := FLIGHT_AMBER if friendly_aim or health < 0.34 else Color("#80ffbf")
	var extent := Vector2(48, 43)
	var offsets := PackedVector2Array([at - Vector2(24, 68), at - Vector2(97, 21),
		at + Vector2(49, -21), at + Vector2(-24, 26)])
	if trailer.has_area():
		# The towed module shares its tug's health. Mark its corners too.
		var bounds := Rect2(flight_labels.project(trailer.position), trailer.size / flight_labels.scale).grow(3)
		for sign_x in [-1, 1]:
			for sign_y in [-1, 1]:
				var tip := bounds.get_center() + bounds.size * Vector2(sign_x, sign_y) * 0.5
				if not flight_labels.free_at(Rect2(tip - Vector2(13, 9), Vector2(26, 18))):
					continue
				_cue_path(PackedVector2Array([tip - Vector2(sign_x * 13, 0), tip, tip - Vector2(0, sign_y * 9)]), tint, 2)
		flight_labels.blocked.append(bounds)
	var box := flight_labels.nearest(extent, offsets)
	if not box.has_area():
		box = Rect2(offsets[0], extent)
	var badge := box.get_center() - Vector2(0, 4)
	var shield := PackedVector2Array()
	for p in [Vector2(-13, -10), Vector2(0, -14), Vector2(13, -10), Vector2(12, 3),
			Vector2(8, 9), Vector2(0, 14), Vector2(-8, 9), Vector2(-12, 3), Vector2(-13, -10)]:
		shield.append(badge + p)
	draw_colored_polygon(shield, GLASS_INK)
	_cue_path(shield, tint, 2.1)
	draw_line(badge + Vector2.LEFT * 6, badge + Vector2.RIGHT * 6, tint, 2.7, true)
	draw_line(badge + Vector2.UP * 6, badge + Vector2.DOWN * 6, tint, 2.7, true)
	for i in 5:
		var p := badge + Vector2(-19 + 8 * i, 21)
		_cue_line(p, p + Vector2(6, 0), tint if i < ceili(health * 5) else Color("#465363"), 3.5)
	flight_labels.blocked.append(box)
	flight_labels.reserve(at, 26)

func _draw_contact_labels() -> void:
	for point in incoming:
		_incoming_marker(point)
	# First protect the centre of each visible track. A range number
	# should never be painted across a second object's silhouette.
	var tracks: Array[Dictionary] = []
	for contact in contacts:
		var point := flight_labels.project(contact.screen)
		if not flight_labels.area.has_point(point):
			continue
		if contact.has("escort_hull"):
			_escort_marker(point, contact.escort_hull, contact.tow)
			continue
		if contact.get("priority_target", false):
			for i in 4:
				var axis := Vector2.from_angle(i * PI * 0.5)
				var flank := point + axis * 23
				_cue_path(PackedVector2Array([flank + axis.orthogonal() * 10, point + axis * 33,
					flank - axis.orthogonal() * 10]), FLIGHT_RED, 2.5)
			flight_labels.reserve(point, 35)
			if show_target_ranges and show_target_text:
				tracks.append({"point": point, "tint": FLIGHT_RED, "distance": contact.distance})
			continue
		if show_target_ranges:
			var bounds := Rect2(point - Vector2.ONE * 27, Vector2.ONE * 54)
			var clear := flight_labels.free_at(bounds)
			if clear or contact.has("focused_module"):
				var tint: Color = Color("#b1c5d2") if contact.get("shielded", false) else contact.color.lightened(0.22)
				if clear:
					_target_bracket(point, contact, tint)
				if show_target_text:
					tracks.append({"point": point, "tint": tint, "distance": contact.distance})
				flight_labels.blocked.append(bounds)
				continue
		flight_labels.reserve(point, 12)
	for point in salvage_contacts:
		var at := flight_labels.project(point)
		if flight_labels.free_at(Rect2(at - Vector2.ONE * 16, Vector2.ONE * 32)):
			_cue_arc(at, 14.5, 0, TAU, CYAN)
		flight_labels.reserve(at, 16)
	for contact in contacts:
		if not contact.has("impact_armor"):
			continue
		var point := flight_labels.project(contact.screen)
		if not flight_labels.glass.has_point(point):
			continue
		var prior := flight_labels.leaders.size()
		var box := flight_labels.tag(point, Vector2(66, 10), 27 if show_target_ranges else 14, false, false)
		if box.has_area():
			var alpha: float = contact.impact_alpha
			if flight_labels.leaders.size() > prior:
				_cue_line(flight_labels.leaders[prior], flight_labels.leaders[prior + 1], Color(FLIGHT_AMBER, alpha), 1.2)
			draw_rect(box, Color(GLASS_INK, alpha))
			var rail := box.grow(-2)
			draw_rect(rail, Color(Color("#485960"), alpha))
			rail.size.x *= contact.impact_armor
			draw_rect(rail, Color(FLIGHT_AMBER, alpha))
			for i in range(1, 5):
				draw_rect(Rect2(rail.position + Vector2(12.4 * i, 0), Vector2(1, 6)), Color(GLASS_INK, alpha))
	if not show_target_text:
		return
	for urgent in [true, false]:
		for contact in contacts:
			if contact.get("urgent", false) != urgent or contact.get("label", "").is_empty():
				continue
			var at := flight_labels.project(contact.get("label_screen", contact.screen))
			_contact_label(at, contact.label, contact.color, 7 if contact.has("label_screen") else 14,
				urgent, contact.has("label_screen"))
	for point in salvage_contacts:
		_contact_label(flight_labels.project(point), "SALVAGE CORE", CYAN, 17)
	for track in tracks:
		var label := "%03d m" % int(track.distance)
		var extent := Vector2(_flight_width(label, 16) + 14, 25)
		var offsets := FlightLabels.around(track.point, extent, 34)
		var box := flight_labels.nearest(extent, PackedVector2Array([offsets[2], offsets[3], offsets[1], offsets[0]]))
		if box.has_area() and box.get_center().distance_squared_to(track.point) < 85.0 * 85.0:
			flight_labels.tags.append(box)
			flight_labels.blocked.append(box)
			draw_rect(box, GLASS_INK)
			_text(box.position + Vector2(7, 19), label, 16, track.tint.lightened(0.22))

func _masthead_backing(left: float, right: float) -> void:
	var plate := PackedVector2Array([Vector2(left, 31), Vector2(right - 10, 31),
		Vector2(right, 41), Vector2(right, 109), Vector2(left + 10, 109), Vector2(left, 99)])
	draw_colored_polygon(plate, Color("#09141ce0"))
	draw_line(plate[0], plate[1], Color("#98adb96b"), 1.0)
	draw_line(plate[3], plate[4], Color("#030b14bb"), 1.0)

func _draw_masthead() -> void:
	# Match the safe area used by PAUSE and reserve the centre for the combiner.
	var area := TouchControls.safe_bounds(get_viewport(), size)
	var factor := minf(1.0, minf(area.size.x / 1920.0, area.size.y / 1080.0))
	if factor <= 0.0:
		return
	var right := area.size.x / factor
	var caption := Color("#b1c1ca")
	draw_set_transform(area.position, 0.0, Vector2.ONE * factor)
	_masthead_backing(36, 406)
	draw_texture_rect(preload("res://icon.svg"), Rect2(44, 40, 58, 58), false)
	_text(Vector2(114, 66), "COSMIC CONFLICT", 30)
	_text(Vector2(114, 93), "ASTRA RESCUE COMMAND    /    %s" % ProjectSettings.get_setting("application/config/version"), 14, caption)
	var at_station_menu := campaign == null and not flight.training
	var id := campaign.sector if campaign != null and not flight.training else "ignis"
	var system := "ASTRA STATION" if at_station_menu else SectorCatalog.name_for(id).to_upper()
	if campaign != null and not flight.training and not campaign.voyage.run.is_empty():
		system = CampaignState.Atlas.name_for(campaign.voyage.system_id).to_upper()
	var accent: Color = CYAN if at_station_menu else SectorCatalog.ACCENTS[id]
	var subline := "STATION ARCHIVE  //  BERTH 04" if at_station_menu else ("RESCUE BAND  /  SIGNAL COPIED" if not radio_caption.is_empty() else "LOCAL SIMULATION  //  NO UPLINK")
	var pixels := 23
	while pixels > 12 and _flight_width(system, pixels) > 253:
		pixels -= 1
	_masthead_backing(right - 326, right - 44)
	_text(Vector2(right - 310, 65), system, pixels, accent)
	_text(Vector2(right - 310, 92), subline, 14, caption)
	draw_set_transform_matrix(Transform2D.IDENTITY)
	draw_line(Vector2(44, 125), Vector2(size.x - 44, 125), Color("#33424c"), 1)

func _draw() -> void:
	if flight == null or font == null:
		return
	if mode in ["title", "pilot_keys", "sector", "market"]:
		return
	if passage == null or mode != "flight":
		_draw_masthead()
	if mode != "flight":
		return
	if not chase_active:
		_draw_console()
	var safe := TouchControls.safe_bounds(get_viewport(), size)
	_draw_projection(safe, touch_controls != null or OS.has_feature("android"))

func _draw_projection(safe: Rect2, touch: bool) -> void:
	if not safe.has_area():
		return
	flight_labels.start(safe, size, touch, chase_active)
	if touch_controls and touch_controls.systems_open:
		var avionics := touch_controls.panel_rect(safe)
		flight_labels.blocked.append(Rect2(flight_labels.project(avionics.position), avionics.size / flight_labels.scale))
	if show_target_text:
		preload("res://scripts/flight_tags.gd").reserve(get_viewport(), flight_labels.blocked, safe.position, flight_labels.scale)
	draw_set_transform(safe.position, 0.0, Vector2.ONE * flight_labels.scale)
	if chase_active:
		_draw_chase_instruments(touch)
	if passage != null:
		_draw_passage(safe, touch)
		draw_set_transform_matrix(Transform2D.IDENTITY)
		return
	var center := flight_labels.project(size * 0.5)
	var sight := flight_labels.project(cursor)
	flight_labels.reserve(sight, 33)
	flight_labels.reserve(center, 13)
	var transfer := flight_labels.project(guide_center)
	var radius := guide_radius / flight_labels.scale
	var visible_guide := radius > 0 and not in_transit and flight_labels.area.grow(radius + 17).has_point(transfer)
	if visible_guide:
		flight_labels.reserve(transfer, radius + 17)
	if show_target_text:
		for hoop in hoop_labels:
			var point := flight_labels.project(hoop)
			flight_labels.blocked.append(Rect2(point - Vector2(62, 20), Vector2(124, 56)))
	_draw_flight_path(center)
	_draw_flight_readouts(touch)
	for contact in contacts:
		if show_target_ranges or contact.get("boss_part", false) or contact.get("urgent", false):
			flight_labels.projections.append(flight_labels.project(contact.screen))
	for threat in incoming:
		flight_labels.projections.append(flight_labels.project(threat))
	if story_seconds > 0:
		_draw_transmission(story_speaker, story_caption, false)
	if not radio_caption.is_empty():
		_draw_transmission("INTERCEPT    /    " + radio_speaker.to_upper(), radio_caption, true)
	if visible_guide:
		_draw_transfer(transfer, radius)
	_draw_cursor_prompts(sight)
	_draw_impact(center)
	_draw_flight_message()
	_draw_contact_labels()
	_draw_reticle(center, sight)
	draw_set_transform_matrix(Transform2D.IDENTITY)

func _draw_passage(safe: Rect2, touch: bool) -> void:
	# Leave the centre of the canopy clear while the wing crosses the bow.
	var area := flight_labels.area
	var scale_factor := flight_labels.scale
	var accent := FLIGHT_AMBER if passage.kind == EncounterTransit.CONTACT and passage.clock >= 0.65 else CYAN
	var remaining := passage.duration - passage.clock
	var label := "SKIP" if touch else "[%s]  SKIP" % PilotBindings.caption("secondary")
	var wide := maxf(_flight_width(label, 19) + 50, 154.0)
	var box := Rect2(area.end.x - 42 - wide, 36, wide, 78 if touch else 49)
	_flight_backing(box, CYAN, false)
	draw_string(font, box.position + Vector2(0, box.size.y * 0.5 + 7), label, HORIZONTAL_ALIGNMENT_CENTER, wide, 19, FLIGHT_PALE)
	transit_skip = Rect2(safe.position + box.position * scale_factor, box.size * scale_factor)
	transit_pause = Rect2()
	if touch:
		box.position.x = 42
		_flight_backing(box, CYAN, false)
		draw_string(font, box.position + Vector2(0, box.size.y * 0.5 + 7), "PAUSE", HORIZONTAL_ALIGNMENT_CENTER, wide, 19, FLIGHT_PALE)
		transit_pause = Rect2(safe.position + box.position * scale_factor, box.size * scale_factor)
	var speaking := not passage.caption.is_empty() and passage.clock < passage.radio_at + 2.55
	if speaking:
		_draw_transmission(passage.speaker, passage.caption, false)
	if passage.kind != EncounterTransit.RETURN and remaining <= 1.0:
		var center := area.get_center()
		for i in 4:
			var angle := i * PI * 0.5
			var radius := 30.0 + (0.0 if passage.reduced else remaining * 33.0)
			draw_arc(center, radius, angle - 0.19, angle + 0.19, 10, Color(accent, 0.86), 2.0, true)

func _draw_chase_instruments(touch: bool) -> void:
	# Reuse the live cockpit atlas, laid flat along the edges of the chase
	# view. Leave room for the hull and the two mobile thumb controls.
	var area := flight_labels.area
	var left := 488.0 if touch else 44.0
	var right := area.end.x - (442.0 if touch else 44.0)
	var factor := 0.64 if touch else 0.92
	var width := 256.0 * factor
	var bottom := area.end.y - 224.0 * factor - 26.0
	var positions := {
		"combiner": Vector2(area.get_center().x - 256, 10),
		"left": Vector2(left, bottom),
		"radar": Vector2(left + width + 18.0, bottom),
		"right": Vector2(right - width, bottom),
	}
	for key: String in positions:
		var source: Rect2 = CockpitInstruments.PANELS[key].rect
		var box := Rect2(positions[key], source.size * (1.0 if key == "combiner" else factor))
		_flight_backing(box.grow(6), CYAN, false)
		draw_texture_rect_region(instrument_viewport.get_texture(), box, source)

func _draw_flight_message() -> void:
	if message.is_empty() or Time.get_ticks_msec() * 0.001 >= message_until:
		return
	var span := minf(_flight_width(message, 19) + 2, flight_labels.glass.size.x * 0.67)
	var lines := font.get_multiline_string_size(message, HORIZONTAL_ALIGNMENT_CENTER, span, 19)
	var extent := Vector2(span + 32, lines.y + 12)
	var left := flight_labels.area.get_center().x - extent.x * 0.5
	var at := Vector2(left, floorf(flight_labels.glass.end.y - extent.y - 2))
	var panel := flight_labels.panel(&"message", extent, PackedVector2Array([at]))
	if panel.has_area():
		_flight_backing(panel, FLIGHT_AMBER)
		draw_multiline_string(font, panel.position + Vector2(16, 6 + font.get_ascent(19)), message,
			HORIZONTAL_ALIGNMENT_CENTER, span, 19, -1, FLIGHT_AMBER)

func _draw_watch_marker(at: Vector2) -> void:
	var watch := campaign.voyage.sunday.nell
	var now := campaign.voyage.board.elapsed
	var t: float = now - watch.live.fork * .001
	var ok := watch.aligned(flight.offset, now)
	var ink := Color("#8fe3c0") if ok else FLIGHT_AMBER
	var pilot := Vector2(clampf(flight.offset.x * 3., -74., 74.), -flight.offset.y * 2.8)
	draw_line(at - Vector2(82, 0), at + Vector2(82, 0), MUTED, 1.)
	match campaign.sector:
		"ignis":
			var gap := 37. if ok else 3.
			for side in [-1, 1]:
				draw_line(at + Vector2(side * gap, 0), at + Vector2(side * 76, 0), ink, 8.)
		"cryo", "thalassa":
			var high := campaign.sector == "cryo"
			var y := -22. if high else 3.
			draw_rect(Rect2(at + Vector2(-80, y), Vector2(160, 19)), Color("#45b7ac55"))
			draw_circle(at + Vector2(-48, y + 9.), 5., CYAN)
		"xylo":
			for side in [-1, 1]:
				draw_circle(at + Vector2(side * 12., -13), 1. if t > 1.8 and t < 2.1 else 5., CYAN)
			if t >= 2.:
				draw_polyline(PackedVector2Array([at + Vector2(-44, -10), at + Vector2(-62, 0), at + Vector2(-44, 10)]), ink, 3.)
		"kharon":
			for side in [-1, 1]:
				draw_circle(at + Vector2(side * 15., -8), 5., AMBER)
				var decoy: float = side * (49. + 23. * sin(2.4 * t))
				draw_circle(at + Vector2(decoy, -8), 4., CYAN)
	draw_circle(at + pilot, 6., FLIGHT_PALE, false, 2.)

func _draw_flight_readouts(touch: bool) -> void:
	var port := Vector2(44, flight_labels.glass.position.y)
	if not fork_notice.is_empty() and not in_transit and not flight.training:
		var heading := fork_notice.get_slice("\n", 0)
		var lanes := fork_notice.get_slice("\n", 1)
		var extent := Vector2(maxf(_flight_width(heading, 21), _flight_width(lanes, 17)) + 32, 70)
		var marker: bool = campaign != null and campaign.timing_run() and campaign.phase == "ground" \
			and campaign.sector != "vespera" and campaign.voyage.sunday.nell.live.fork >= 0 \
			and campaign.voyage.sunday.nell.live.passes < 2
		if marker:
			extent.y += 56.
		var box := flight_labels.panel(&"fork", extent, PackedVector2Array([port]))
		if box.has_area():
			_flight_backing(box, FLIGHT_AMBER)
			_text(box.position + Vector2(16, 29), heading, 21, FLIGHT_AMBER)
			_text(box.position + Vector2(16, 55), lanes, 17, FLIGHT_PALE)
			if marker:
				_draw_watch_marker(Vector2(box.get_center().x, box.end.y - 32.))
			port.y = box.end.y + 8
	if not in_transit:
		var keys := "%s / %s  SPEED     %s  ROLL     %s  RADAR     %s  VIEW     %s  PAUSE" % [
			PilotBindings.caption("throttle_down"), PilotBindings.caption("throttle_up"), PilotBindings.caption("barrel_roll"),
			PilotBindings.caption("radar_range"), PilotBindings.caption("camera_view"), PilotBindings.caption("pause")]
		var active := flight.autopilot_active
		var state := "AUTO" if active else "MANUAL"
		if not touch and flight.autopilot_fitted:
			state += " [%s]" % PilotBindings.caption("autopilot")
		var extent := Vector2(282 if touch else maxf(_flight_width(state, 17) + 212, _flight_width(keys, 15) + 28), 40 if touch else 68)
		var box := flight_labels.panel(&"throttle" if touch else &"keys", extent, PackedVector2Array([port]))
		if box.has_area():
			_flight_backing(box, CYAN, false)
			_text(box.position + Vector2(14, 26), state, 17, CYAN if active else FLIGHT_PALE)
			var speed := "%d m/s" % roundi(flight.speed)
			_text(box.position + Vector2(box.size.x - 14 - _flight_width(speed, 18), 26), speed, 18, FLIGHT_PALE)
			var fill := (flight.throttle_percent - FlightState.THROTTLE_MIN) / float(FlightState.THROTTLE_STEP)
			for i in 11:
				var tick := box.position + Vector2(box.size.x - 178 + i * 8, 14 if i == 5 else 17)
				draw_rect(Rect2(tick, Vector2(5, 14 if i == 5 else 11)),
					(FLIGHT_AMBER if i > 5 else CYAN) if i <= fill else Color("#355662"))
			if not touch:
				_text(box.position + Vector2(14, 55), keys, 15, Color("#c6dce6"))
	var show_score := not flight.training and campaign != null
	var belt := sensors.belt
	var show_hoops := show_score and not in_transit and is_instance_valid(belt) and not belt.mining and campaign.phase == "asteroids"
	var kills := "%02d" % flight.destroyed
	var accuracy := "%d%%" % int(flight.accuracy())
	var credits := "%d CR" % campaign.credits if show_score else ""
	var streak := "STREAK  %dX" % campaign.combo_multiplier() if show_score else ""
	var score := "SCORE  %d" % campaign.combat_score if show_score else ""
	var assisted := "ASSISTED" if show_score and campaign.assisted else ""
	var width := maxf(282, _flight_width("TARGETS DISABLED", 16) + _flight_width(kills, 22) + 55)
	if show_score:
		width = maxf(width, _flight_width(credits, 18) + _flight_width(streak, 17) + 53)
		width = maxf(width, _flight_width(score, 18) + _flight_width(assisted, 15) + 53)
	var extent := Vector2(width, 72 + (59 if show_score else 0) + (39 if show_hoops else 0))
	var at := Vector2(flight_labels.area.end.x - 44 - extent.x, flight_labels.glass.position.y)
	var panel := flight_labels.panel(&"score", extent, PackedVector2Array([at]))
	if not panel.has_area():
		return
	_flight_backing(panel, CYAN, false)
	var left := panel.position + Vector2(16, 0)
	var right := Vector2(panel.end.x - 16, panel.position.y)
	var data := Color("#b7d2dd")
	_text(left + Vector2(0, 28), "TARGETS DISABLED", 16, data)
	_text(right + Vector2(-_flight_width(kills, 22), 30), kills, 22, FLIGHT_PALE)
	_text(left + Vector2(0, 55), "ACCURACY", 16, data)
	_text(right + Vector2(-_flight_width(accuracy, 22), 57), accuracy, 22, FLIGHT_PALE)
	if show_score:
		draw_line(left + Vector2(0, 67), right + Vector2(0, 67), Color("#406070"))
		_text(left + Vector2(0, 91), credits, 18, CYAN)
		_text(right + Vector2(-_flight_width(streak, 17), 91), streak, 17, data)
		_text(left + Vector2(0, 117), score, 18, FLIGHT_PALE)
		if campaign.assisted:
			_text(right + Vector2(-_flight_width(assisted, 15), 117), assisted, 15, FLIGHT_AMBER)
	if show_hoops:
		draw_line(left + Vector2(0, 128), right + Vector2(0, 128), Color("#406070"))
		_text(left + Vector2(0, 155), "BELT HOOPS", 16, data)
		for i in MissionWorld.BELT_HOOPS.size():
			var pos := right + Vector2(-13 - 41 * (MissionWorld.BELT_HOOPS.size() - i - 1), 149)
			if i >= belt.next_hoop:
				draw_arc(pos, 8, 0, TAU, 24, CYAN, 2, true)
			elif belt.hoop_results[i]:
				draw_polyline(PackedVector2Array([pos + Vector2(-8, 0), pos + Vector2(-2, 6),
					pos + Vector2(9, -7)]), Color("#88efbe"), 2.8, true)
			else:
				for sign_x: float in [-1.0, 1.0]:
					var diagonal := Vector2(sign_x, 1) * 6.5
					draw_line(pos - diagonal, pos + diagonal, FLIGHT_RED, 2.6, true)
