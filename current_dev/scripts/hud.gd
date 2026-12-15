class_name FlightHUD
extends Control

signal launch_requested
signal resume_requested
signal title_requested
signal opening_requested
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
signal hangar_view_toggled(active: bool)
signal hangar_camera_selected(preset: int)

const WHITE := Color("#e5f2f2")
const MUTED := Color("#82969f")
const AMBER := Color("#ffa65c")
const CYAN := Color("#70e2e7")

var flight: FlightState
var mode: String = "title"
var cursor: Vector2 = Vector2(960, 540)
var show_target_ranges := false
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
var autopilot: bool = false
var transit_seconds: int = 0
var menu: PanelContainer
var message: String = ""
var message_until: float = 0.0
var story_caption := ""
var story_speaker := ""
var radio_speaker := ""
var radio_caption := ""
var story_seconds := 0.0
var fps: float = 60.0
var settings: Dictionary = {}
var font: Font
var credits_text: String = ""
var campaign: CampaignState
var station_tab: String = "market"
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

func _menu_stack(width: float = 620.0, y: float = 180.0, x: float = 110.0, pad: int = 24, gap: int = 12) -> VBoxContainer:
	queue_redraw()
	menu.visible = true
	for child in menu.get_children():
		menu.remove_child(child)
		child.queue_free()
	menu.position = Vector2(x, y)
	menu.size = Vector2(width, 0)
	var margin := MarginContainer.new()
	for side in ["left", "right", "top", "bottom"]:
		margin.add_theme_constant_override("margin_" + side, pad)
	menu.add_child(margin)
	var stack := VBoxContainer.new()
	stack.add_theme_constant_override("separation", gap)
	margin.add_child(stack)
	return stack

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	resized.connect(func() -> void:
		if mode == "market" and station_tab == "hangar" and menu != null:
			menu.position.x = maxf(44.0, size.x - menu.size.x - 24.0)
		queue_redraw())
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	font = ThemeDB.fallback_font
	theme = _make_theme()
	menu = PanelContainer.new()
	menu.position = Vector2(110, 245)
	menu.size = Vector2(620, 0)
	menu.z_index = 20
	add_child(menu)
	_build_instrument_panels()

func _process(_delta: float) -> void:
	if mode == "flight": story_seconds = maxf(0, story_seconds - _delta)
	var active: bool = mode in ["flight", "pause", "debug", "notice"]
	instrument_panels.visible = active
	if active and flight != null:
		instrument_panels.transform = CockpitInstruments.artwork_transform(size)
		var now: int = Time.get_ticks_usec()
		var multiplier: int = campaign.combo_multiplier() if campaign != null and not flight.training else 1
		var station: String = campaign.selected_secondary if campaign != null and not flight.training else ""
		var flares: int = campaign.flares if campaign != null and not flight.training else -1
		var immediate: bool = not instruments_active or flight != instrument_canvas.flight or phase_title != instrument_canvas.phase_title or flight.ammo != displayed_ammo or int(flight.hull) != displayed_hull or int(flight.shields) != displayed_shields or incoming.size() != displayed_incoming or flight.power_mode != displayed_power or (flight.overheat_remaining > 0) != displayed_overheat or (flight.evade_remaining > 0) != displayed_evasion or multiplier != displayed_combo or station != displayed_secondary or flares != displayed_flares
		# Digital instruments refresh at 30 Hz; controls, reticle and world stay full-rate.
		if immediate or objective != instrument_canvas.objective or release_fire_hint != instrument_canvas.release_fire_hint or (autopilot and transit_seconds != instrument_canvas.transit_seconds) or now >= next_instrument_update:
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
			instrument_canvas.autopilot = autopilot
			instrument_canvas.transit_seconds = transit_seconds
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

func show_message(text: String) -> void:
	message = text
	message_until = Time.get_ticks_msec() / 1000.0 + 3.0

func scan_flight_deck(pilot: Camera3D, targets: Array[RangeTarget], missiles: Array[EnemyMissile], pickups: Array[MineralPickup], supplies: Array, tracked: EnemyFighter) -> void:
	sensors.scan(pilot, flight, targets, missiles, pickups, supplies, tracked, cursor)
	radar_contacts = sensors.returns
	show_lead = flight.radar_static_remaining <= 0 and is_instance_valid(sensors.lead_target)
	if show_lead:
		show_lead = not sensors.lead_target.destroyed and not pilot.is_position_behind(sensors.lead_world)
		if show_lead:
			lead_marker = pilot.unproject_position(sensors.lead_world)

func show_menu(next_mode: String, current_settings: Dictionary) -> void:
	mode = next_mode
	settings = current_settings
	menu.visible = mode != "flight"
	if not menu.visible:
		return
	var stack: VBoxContainer = _menu_stack(670, 140 if mode == "pause" else 180)
	if mode == "credits":
		_add_label(stack, "CREDITS & LICENSES", 30, AMBER)
		var legal := TextEdit.new()
		legal.custom_minimum_size = Vector2(550, 310)
		legal.editable = false
		legal.text = credits_text
		legal.wrap_mode = TextEdit.LINE_WRAPPING_BOUNDARY
		stack.add_child(legal)
		_add_button(stack, "BACK", func() -> void: title_requested.emit())
		return
	if mode == "title":
		_add_label(stack, "CAPTAIN TOMAS VALE  /  FLIGHT COMPUTER LARK", 18, CYAN)
		_add_label(stack, "TWO KNOCKS HOME", 34, WHITE)
		_add_label(stack, "Six convoys lift at dawn. Astra lists them all as home.\nBreak the blockades. Bring back the people.", 21, MUTED)
		_add_button(stack, "NEW OPERATION / CHOOSE SECTOR", func() -> void: mission_requested.emit())
		if can_resume:
			_add_button(stack, "CONTINUE SAVED OPERATION / MARKET", func() -> void: continue_requested.emit())
		_add_button(stack, "LAUNCH TRAINING FLIGHT", func() -> void: launch_requested.emit())
		var extras := HBoxContainer.new()
		stack.add_child(extras)
		_add_button(extras, "HALL OF FAME", func() -> void: hall_requested.emit())
		_add_button(extras, "REPLAY OPENING", func() -> void: opening_requested.emit())
	elif mode == "pause":
		_add_label(stack, "TACTICAL STATUS / SIMULATION HELD", 18, CYAN)
		_add_label(stack, "TAKE A BREATH, PILOT.", 32, WHITE)
		if flight.training:
			_add_label(stack, "Training shield  %03d%%     Hull  %03d%%     Impacts  %02d\nNon-lethal proving range / no campaign changes" % [int(flight.shields), int(flight.hull), flight.impacts], 21, MUTED)
		else:
			_add_label(stack, "Shield  %03d / %03d       Hull  %03d / %03d\nPrimary: %s / %s\nSecondary ammo  %d\nHeat %02d%% / Vent %.1fs / Cooling Lv %d\nReactor: %s / Evasion recharge %.1fs\nStreak %d kills / %dX / Combat score %d\nCheckpoint: %s\nExiting restarts this phase at its saved boundary." % [int(flight.shields), int(flight.max_shields), int(flight.hull), int(flight.max_hull), flight.primary_name(), flight.primary_damage_label(), flight.ammo, int(flight.heat), flight.overheat_remaining, flight.heat_sink_level, flight.power_mode.to_upper(), flight.evade_cooldown, campaign.combo_kills, campaign.combo_multiplier(), campaign.combat_score, phase_title], 20, MUTED)
			_add_secondary_selector(stack, campaign)
			if campaign.countermeasures:
				_add_label(stack, "C / FLARES %d OF %d / RECHARGE %.1fs" % [campaign.flares, CampaignState.FLARE_CAPACITY, flight.countermeasure_cooldown], 16, CYAN)
		var actions := HBoxContainer.new()
		stack.add_child(actions)
		_add_button(actions, "RESUME FLIGHT", func() -> void: resume_requested.emit()).grab_focus()
		_add_button(actions, "LOAD GAME" if flight.training else "SAVE / LOAD GAME", func() -> void: named_games_requested.emit())
		if flight.training:
			_add_button(stack, "RESTART TRAINING", func() -> void: launch_requested.emit())
	else:
		_add_label(stack, "PROVING RANGE / FLIGHT COMPLETE", 18, CYAN)
		_add_label(stack, "TELEMETRY RECEIVED.", 32, WHITE)
		_add_label(stack, "Targets disabled  %02d      Accuracy  %02d%%\nGround turrets  %02d       Missiles intercepted  %02d\nShots fired  %03d              Impacts  %02d\nTraining shield  %03d%%     Hull  %03d%%" % [flight.destroyed, int(flight.accuracy()), flight.turrets_destroyed, flight.interceptions, flight.shots, flight.impacts, int(flight.shields), int(flight.hull)], 23, WHITE)
		_add_label(stack, "Prototype only. No campaign progress or credits saved.", 18, MUTED)
		_add_button(stack, "FLY AGAIN", func() -> void: launch_requested.emit())
	_add_settings(stack)
	if OS.has_feature("android"):
		_add_label(stack, "Drag the left stick or touch the canopy to aim and steer.\nHold FIRE while aiming. ORD launches your secondary weapon.", 16, MUTED)
	else:
		_add_label(stack, "Mouse aim + steer / WASD thrusters / Hold F to hold line\nShift dash / B roll / LMB fire / V burst governor / Space secondary\nC flares / X shield surge / R scope range / I repeat boss recon\n0–3 reactor / G or [ ] graphics / RMB or Esc pause / F11 fullscreen", 16, MUTED)
	if mode == "title":
		_add_button(stack, "CREDITS & LICENSES", func() -> void: show_menu("credits", settings))
	else:
		_add_button(stack, "RETURN TO BRIEFING", func() -> void: title_requested.emit())
	_add_button(stack, "EXIT", func() -> void: quit_requested.emit())
	for child in stack.get_children():
		if mode != "pause" and child is Button:
			child.grab_focus()
			break

func show_notice(title: String, body: String, actions: Array[Dictionary]) -> void:
	mode = "notice"
	var stack: VBoxContainer = _menu_stack(760)
	_add_label(stack, title, 28, AMBER)
	var label: Label = _add_label(stack, body, 21, WHITE)
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.custom_minimum_size.x = 690
	for action in actions:
		_add_button(stack, action["label"], action["action"])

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

func _station_nav_button(parent: Node, label_text: String, active: bool, accent: Color, action: Callable) -> Button:
	var btn := Button.new()
	btn.text = label_text
	btn.custom_minimum_size = Vector2(0, 38)
	for state_name in ["normal", "hover", "pressed", "focus"]:
		var st := StyleBoxFlat.new()
		if active:
			st.bg_color = Color(accent.r * 0.24, accent.g * 0.26, accent.b * 0.30, 0.98)
			st.border_color = accent
			st.set_border_width_all(2)
		else:
			st.bg_color = Color("#152530") if state_name == "normal" else Color("#233b48")
			st.border_color = AMBER if state_name == "focus" else Color("#4a7782")
			st.set_border_width_all(1)
		st.corner_radius_top_right = 6
		st.content_margin_left = 13
		st.content_margin_right = 13
		btn.add_theme_stylebox_override(state_name, st)
	btn.add_theme_font_size_override("font_size", 15)
	btn.add_theme_color_override("font_color", accent.lightened(0.28) if active else WHITE)
	btn.add_theme_color_override("font_hover_color", CYAN)
	btn.pressed.connect(func() -> void: SynthAudio.play_ui(get_tree(), "ui_click"))
	btn.pressed.connect(action)
	parent.add_child(btn)
	return btn

func _build_station_header(stack: VBoxContainer, state: CampaignState, active_tab: String, error: String = "") -> void:
	var top := HBoxContainer.new()
	top.add_theme_constant_override("separation", 12)
	stack.add_child(top)

	var title_box := VBoxContainer.new()
	title_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title_box.add_theme_constant_override("separation", 2)
	top.add_child(title_box)

	var title_row := HBoxContainer.new()
	title_row.add_theme_constant_override("separation", 12)
	title_box.add_child(title_row)
	var screen_title := "ASTRA MARKET  //  OUTFITTING & FLEET" if active_tab == "market" else "PILOT STATS  //  MISSION & CAREER DOSSIER"
	_add_label(title_row, screen_title, 23, CYAN)
	var arrival_status: String = SectorCatalog.name_for(state.sector).to_upper() + " COMPLETE" if state.last_result == "completed" else ("PILOT RECOVERED" if state.last_result == "ejected" else "DOCKED AT ASTRA")
	var rescue_credits: int = int(state.debrief.get("rescue", 0))
	if rescue_credits > 0:
		arrival_status += "   ·   FIRST RESCUE / +%d CR" % rescue_credits
	if state.assisted:
		arrival_status += "   ·   DEVELOPER-ASSISTED"
	_add_label(title_row, arrival_status, 15, AMBER)

	if not error.is_empty():
		var err_lbl := _add_label(title_box, error, 15, VectorArt.HOSTILE)
		err_lbl.clip_text = true
	elif state.last_result == "completed":
		var dispatch := _add_label(title_box, "LARK  /  " + SectorCatalog.home_report(state.sector, state.home_manifest, state.vespera_boarding, state.xylo_reeds), 13, Color("#9ce6ef"))
		dispatch.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	else:
		_add_label(title_box, "Full hull & shield repairs are free at Astra. Upgrades transfer across hull swaps; parked ships stay safe on ejection.", 13, MUTED)

	var wallet := _card_panel(Color("#0c1c26"), AMBER, 3, 12, 4)
	top.add_child(wallet)
	var wallet_col := VBoxContainer.new()
	wallet_col.add_theme_constant_override("separation", 0)
	wallet.add_child(wallet_col)
	_add_label(wallet_col, "%d CR" % state.credits, 21, AMBER)
	_add_label(wallet_col, "TOUR %d · %d/%d WORLDS" % [state.tour, state.cleared_sectors.size(), state.required_sectors.size()], 11, CYAN)

	var nav := HBoxContainer.new()
	nav.add_theme_constant_override("separation", 6)
	nav.alignment = BoxContainer.ALIGNMENT_END
	top.add_child(nav)
	_station_nav_button(nav, "ASTRA MARKET", active_tab == "market", CYAN, func() -> void:
		hangar_view_toggled.emit(false)
		show_market(state))
	_station_nav_button(nav, "STATS", active_tab == "stats", AMBER, func() -> void:
		hangar_view_toggled.emit(false)
		show_station_stats(state))
	_station_nav_button(nav, "HANGAR", active_tab == "hangar", Color("#6fe8be"), func() -> void:
		show_station_hangar(state, hangar_cam_index)
		hangar_view_toggled.emit(true))
	_station_nav_button(nav, "SECTOR MAP / DEPART", false, CYAN, func() -> void:
		hangar_view_toggled.emit(false)
		depart_requested.emit())
	_station_nav_button(nav, "SAVE / LOAD", false, CYAN, func() -> void:
		hangar_view_toggled.emit(false)
		named_games_requested.emit())
	_station_nav_button(nav, "TITLE", false, CYAN, func() -> void:
		hangar_view_toggled.emit(false)
		title_requested.emit())

	var rule := ColorRect.new()
	rule.custom_minimum_size = Vector2(0, 1)
	rule.color = Color("#2e4d58")
	stack.add_child(rule)

func _build_ship_preview_card(parent: Node, state: CampaignState) -> void:
	var preview_card := _card_panel(Color("#08131b"), CYAN if not state.ship.is_empty() else AMBER, 3, 8, 6)
	parent.add_child(preview_card)
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 4)
	preview_card.add_child(col)
	var head := HBoxContainer.new()
	col.add_child(head)
	var ship_title: String = "NO HULL / EJECTION POD" if state.ship.is_empty() else str(CampaignState.SHIPS[state.ship]["name"]).to_upper()
	var title_lbl := _add_label(head, ship_title, 15, WHITE if not state.ship.is_empty() else AMBER)
	title_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_add_label(head, FlightState.PRIMARY_NAMES[state.primary_level].to_upper(), 12, CYAN)

	if state.ship.is_empty():
		var pod_box := CenterContainer.new()
		pod_box.custom_minimum_size = Vector2(364, 134)
		col.add_child(pod_box)
		var pod_note := _add_label(pod_box, "NO ACTIVE STARSHIP\nPurchase a hull on the right or claim a free Rescue Skiff.", 14, AMBER)
		pod_note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		return

	var holder := SubViewportContainer.new()
	holder.custom_minimum_size = Vector2(364, 154)
	holder.stretch = true
	col.add_child(holder)
	var viewport := SubViewport.new()
	viewport.own_world_3d = true
	viewport.transparent_bg = true
	viewport.size = Vector2i(364, 154)
	viewport.msaa_3d = Viewport.MSAA_4X
	viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
	holder.add_child(viewport)
	var key_light := DirectionalLight3D.new()
	key_light.light_color = Color("#e8f6ff")
	key_light.light_energy = 1.45
	key_light.rotation_degrees = Vector3(-42.0, 36.0, 0.0)
	viewport.add_child(key_light)
	var rim_light := DirectionalLight3D.new()
	rim_light.light_color = Color("#ffae66")
	rim_light.light_energy = 0.72
	rim_light.rotation_degrees = Vector3(22.0, -142.0, 0.0)
	viewport.add_child(rim_light)
	var ship := FrontierArt.player_ship(state.ship, state.primary_level)
	viewport.add_child(ship)
	ship.get_child(0).set_instance_shader_parameter("parked", true)
	FleetArt.set_pristine(ship, true)
	var bounds := FleetArt.mesh_for(state.ship).get_aabb()
	var view := Camera3D.new()
	view.projection = Camera3D.PROJECTION_ORTHOGONAL
	view.size = maxf(bounds.size.x, bounds.size.z) * 0.90
	viewport.add_child(view)
	view.position = bounds.get_center() + Vector3(6.4, 7.6, -10.0)
	view.look_at(bounds.get_center())

func show_market(state: CampaignState, error: String = "") -> void:
	campaign = state
	station_tab = "market"
	mode = "market"
	var stack: VBoxContainer = _menu_stack(1832.0, 128.0, 44.0, 12, 7)
	_build_station_header(stack, state, "market", error)

	var body := HBoxContainer.new()
	body.add_theme_constant_override("separation", 12)
	stack.add_child(body)

	# LEFT COLUMN: Current Ship 3D Preview + Complete On-Board Inventory
	var left_col := VBoxContainer.new()
	left_col.custom_minimum_size = Vector2(384, 0)
	left_col.add_theme_constant_override("separation", 6)
	body.add_child(left_col)

	if state.ship.is_empty() and state.credits < state.price("rook"):
		var skiff_btn := _add_button(left_col, "CLAIM FREE RESCUE SKIFF / NO DEBT", func() -> void: purchase_requested.emit("emergency"))
		skiff_btn.custom_minimum_size.y = 34
		skiff_btn.add_theme_font_size_override("font_size", 15)

	_build_ship_preview_card(left_col, state)

	var vitals := _card_panel(Color("#091620"), Color("#365966"), 3, 10, 6)
	left_col.add_child(vitals)
	var vitals_col := VBoxContainer.new()
	vitals_col.add_theme_constant_override("separation", 3)
	vitals.add_child(vitals_col)
	_add_label(vitals_col, "CURRENT SHIP VITALS & BAYS", 12, CYAN)
	if state.ship.is_empty():
		_add_label(vitals_col, "Hull 0 / 0   ·   Shield 0 / 0   ·   Ordnance 0 / 0", 13, MUTED)
	else:
		var ship_spec: Dictionary = CampaignState.SHIPS[state.ship]
		var max_h := int(state.hull_capacity())
		var max_s := int(state.shield_capacity())
		var steer_pct := int(round(float(ship_spec["response"]) * 100.0))
		_add_label(vitals_col, "Hull %d / %d    ·    Shield %d / %d    ·    Handling %d%%" % [int(state.hull), max_h, int(state.shields), max_s, steer_pct], 13, WHITE)
		_add_label(vitals_col, "Ordnance Bay %d / %d    ·    Flare Pod %d / %d" % [state.ammo, int(ship_spec["ammo"]), state.flares, CampaignState.FLARE_CAPACITY if state.countermeasures else 0], 13, AMBER)

	var sec_card := _card_panel(Color("#091620"), Color("#365966"), 3, 10, 6)
	left_col.add_child(sec_card)
	var sec_col := VBoxContainer.new()
	sec_col.add_theme_constant_override("separation", 4)
	sec_card.add_child(sec_col)
	_add_secondary_selector(sec_col, state, true)

	var inv_card := _card_panel(Color("#091620"), Color("#48c79e"), 3, 10, 7)
	inv_card.size_flags_vertical = Control.SIZE_EXPAND_FILL
	left_col.add_child(inv_card)
	var inv_col := VBoxContainer.new()
	inv_col.add_theme_constant_override("separation", 4)
	inv_card.add_child(inv_col)
	_add_label(inv_col, "CURRENTLY ON BOARD & IN HANGAR", 13, Color("#6fe8be"))

	var inv_grid := GridContainer.new()
	inv_grid.columns = 2
	inv_grid.add_theme_constant_override("h_separation", 10)
	inv_grid.add_theme_constant_override("v_separation", 3)
	inv_col.add_child(inv_grid)
	var primary_label: String = ["Pulse Guns (Lv 0)", "Quad Plasma (Lv 1)", "Tachyon Beam (Lv 2)"][state.primary_level]
	var launchers := PackedStringArray()
	if state.secondary: launchers.append("Concussion")
	if state.swarm_launcher: launchers.append("Swarm")
	if state.emp_launcher: launchers.append("EMP")
	var utilities := PackedStringArray()
	if state.tractor: utilities.append("Tractor")
	if state.headlight: utilities.append("Headlight")
	if state.countermeasures: utilities.append("Flares")
	var hangar_names := PackedStringArray()
	for parked_id: String in state.parked_ships:
		if CampaignState.SHIPS.has(parked_id):
			hangar_names.append(str(CampaignState.SHIPS[parked_id]["name"]).split(" / ")[0])
	var slot_rows: Array = [
		["Primary", "None" if state.ship.is_empty() else primary_label],
		["Deflector", "Lv %d / 2 (+%d)" % [state.shield_level, state.shield_level * 25]],
		["Hull Armor", "Lv %d / 2 (+%d)" % [state.hull_armor_level, state.hull_armor_level * 25]],
		["Cooling", "Lv %d / 2 (-%d%%)" % [state.heat_sink_level, state.heat_sink_level * 18]],
		["Launchers", "None fitted" if launchers.is_empty() else ", ".join(launchers)],
		["Systems", "Standard" if utilities.is_empty() else ", ".join(utilities)],
		["Parked Fleet", "Empty" if hangar_names.is_empty() else ", ".join(hangar_names)]
	]
	for slot_entry in slot_rows:
		_add_label(inv_grid, str(slot_entry[0]) + ":", 12, MUTED)
		var val_lbl := _add_label(inv_grid, str(slot_entry[1]), 12, WHITE)
		val_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		val_lbl.clip_text = true

	var quick_note := _add_label(inv_col, "Score %d  ·  Streak %d  ·  Cores %d  ·  Sortie %.0f%% acc" % [
		state.combat_score,
		state.best_streak,
		int(state.stats["minerals"]),
		minf(100.0, 100.0 * float(state.debrief["hits"]) / float(state.debrief["shots"])) if int(state.debrief["shots"]) > 0 else 0.0
	], 12, CYAN)
	quick_note.clip_text = true

	# RIGHT AREA: All 16 Store Items on a Single Non-Scrolling 4x4 Grid
	var right_col := VBoxContainer.new()
	right_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right_col.add_theme_constant_override("separation", 6)
	body.add_child(right_col)

	var catalog_items: Array[String] = [
		"rook", "hawk", "titan", "bastion",
		"primary", "secondary", "swarm", "emp",
		"shield", "armor", "cooling", "countermeasures",
		"tractor", "headlight", "ammo", "flare_reload"
	]
	var categories: Dictionary = {
		"rook": "STARSHIP", "hawk": "STARSHIP", "titan": "BATTLESHIP", "bastion": "BATTLESHIP",
		"primary": "PRIMARY", "secondary": "ORDNANCE", "swarm": "ORDNANCE", "emp": "ORDNANCE",
		"shield": "DEFENSE", "armor": "DEFENSE", "cooling": "REACTOR", "countermeasures": "DEFENSE",
		"tractor": "UTILITY", "headlight": "UTILITY", "ammo": "RELOAD", "flare_reload": "RELOAD"
	}
	var descriptions: Dictionary = {
		"rook": ["Rook Scout", "100 hull / 100 shield. Balanced response. 6-round bay. Replaces active hull."],
		"hawk": ["Vector Hawk", "80 hull / 80 shield. 35% faster steering, smaller profile, 8-round bay."],
		"titan": ["Aegis Titan", "240 hull / 160 shield / 12-round bay. Heavy battleship; transfers upgrades."],
		"bastion": ["Nova Bastion", "200 hull / 220 shield / 16-round bay. Fleet battleship; transfers upgrades."],
		"primary": ["Primary Maxed", "Tachyon Beam Cannon installed (Lv 2/2). Transfers across hulls."],
		"shield": ["Deflector Lv %d/2" % state.shield_level, "+25 max shield per tier (2 tiers). Recharges between stages."],
		"secondary": ["Concussion Launcher", "8 damage / 1 ordnance. Direct-fire warhead; includes 3 ordnance."],
		"swarm": ["Swarm Rockets", "3 homing rockets / 2 ordnance. Locks up to 3 targets; +3 ordnance."],
		"emp": ["EMP Nova", "Clears visible missiles & stuns foes 2s (220m / 3 ord). +3 ordnance."],
		"ammo": ["Ordnance Reload", "Adds up to 6 shared ordnance units (Bay %d/%d)." % [state.ammo, int(CampaignState.SHIPS[state.ship]["ammo"]) if not state.ship.is_empty() else 0]],
		"cooling": ["Cooling Vents Lv %d/2" % state.heat_sink_level, "-18% weapon heat per volley per tier. Transfers across hulls."],
		"headlight": ["Forward Headlight", "Projects a wide high-intensity beam ahead in dark sectors & space."],
		"tractor": ["Tractor Beam", "Pulls salvage & cores within 32m (+%d shield each)." % MineralPickup.SHIELD_CHARGE],
		"armor": ["Hull Plating Lv %d/2" % state.hull_armor_level, "+25 max hull per tier (2 tiers). Transfers across hulls."],
		"countermeasures": ["Chaff / Flare Pod", "[C] diverts up to 4 missiles (8s cooldown). Includes 3 flares."],
		"flare_reload": ["Flare Reload (%d/%d)" % [state.flares, CampaignState.FLARE_CAPACITY], "Refills dedicated countermeasure pod to 3 flare charges."]
	}
	if state.primary_level == 0:
		descriptions["primary"] = ["Quad Plasma (Lv 1)", "4 converging plasma bolts x1 dmg, 4 volleys/s. Uses heat, not ammo."]
	elif state.primary_level == 1:
		descriptions["primary"] = ["Tachyon Beam (Lv 2)", "3 dmg/tick, 8 ticks/s; pierces small fighters. Top primary tier."]

	var grid := GridContainer.new()
	grid.name = "MarketCatalogGrid"
	grid.columns = 4
	grid.add_theme_constant_override("h_separation", 8)
	grid.add_theme_constant_override("v_separation", 8)
	right_col.add_child(grid)

	for item: String in catalog_items:
		var parked := state.parked_ships.has(item)
		var fitted: bool = item == state.ship or (item == "secondary" and state.secondary) or (item == "tractor" and state.tractor) or (item == "headlight" and state.headlight) or (item == "swarm" and state.swarm_launcher) or (item == "emp" and state.emp_launcher) or (item == "countermeasures" and state.countermeasures)
		var maximum: bool = (item == "primary" and state.primary_level >= 2) or (item == "shield" and state.shield_level >= 2) or (item == "cooling" and state.heat_sink_level >= 2) or (item == "armor" and state.hull_armor_level >= 2)
		var bay_full: bool = (item == "ammo" and (state.ship.is_empty() or state.ammo >= int(CampaignState.SHIPS[state.ship]["ammo"]))) or (item == "flare_reload" and (not state.countermeasures or state.flares >= CampaignState.FLARE_CAPACITY))
		var cost: int = state.price(item)
		var can_afford: bool = parked or state.credits >= cost

		var card_bg := Color("#0a1922")
		var card_border := Color("#3d6573")
		if fitted or maximum:
			card_bg = Color("#0b2123")
			card_border = Color("#48c79e")
		elif parked:
			card_bg = Color("#0c1f30")
			card_border = CYAN
		elif not can_afford or bay_full:
			card_bg = Color("#091118")
			card_border = Color("#263640")

		var card := _card_panel(card_bg, card_border, 3, 8, 6)
		card.custom_minimum_size = Vector2(346, 174)
		grid.add_child(card)

		var card_col := VBoxContainer.new()
		card_col.add_theme_constant_override("separation", 4)
		card.add_child(card_col)

		var top_row := HBoxContainer.new()
		top_row.add_theme_constant_override("separation", 8)
		top_row.size_flags_vertical = Control.SIZE_EXPAND_FILL
		card_col.add_child(top_row)

		var icon_col := VBoxContainer.new()
		icon_col.add_theme_constant_override("separation", 2)
		top_row.add_child(icon_col)
		var icon := MarketIcon.new()
		icon.kind = item
		icon.custom_minimum_size = Vector2(58, 70)
		icon_col.add_child(icon)
		var purchases: int = int(state.purchase_counts.get(item, 0))
		var badge_text := "ON BOARD" if fitted else ("MAXED" if maximum else ("PARKED" if parked else ("x%d BOUGHT" % purchases if purchases > 0 else "")))
		if not badge_text.is_empty():
			var badge := _add_label(icon_col, badge_text, 10, Color("#6fe8be") if (fitted or maximum) else (CYAN if parked else AMBER))
			badge.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER

		var details := VBoxContainer.new()
		details.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		details.add_theme_constant_override("separation", 2)
		top_row.add_child(details)
		_add_label(details, str(categories[item]), 10, CYAN if can_afford else MUTED)
		var name_lbl := _add_label(details, str(descriptions[item][0]), 15, WHITE)
		name_lbl.clip_text = true
		var desc_lbl := _add_label(details, str(descriptions[item][1]), 12, MUTED)
		desc_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		desc_lbl.size_flags_vertical = Control.SIZE_EXPAND_FILL

		var item_id: String = "switch:" + item if parked else item
		var btn_label := "IN HANGAR / SWITCH FREE" if parked else "BUY / %d CR" % cost
		var button: Button = _add_button(card_col, btn_label, func() -> void: purchase_requested.emit(item_id))
		button.custom_minimum_size = Vector2(0, 30)
		button.alignment = HORIZONTAL_ALIGNMENT_CENTER
		button.add_theme_font_size_override("font_size", 13)
		if fitted or maximum:
			button.text = "ON BOARD" if fitted else "ON BOARD / MAX LEVEL"
			button.disabled = true
		elif bay_full:
			button.text = "NO SHIP FITTED" if (item == "ammo" and state.ship.is_empty()) else ("NEED FLARE POD" if (item == "flare_reload" and not state.countermeasures) else "BAY FULL")
			button.disabled = true

func _add_stat_bar(parent: Node, label_text: String, value: int, max_value: int, detail: String, fill_color: Color) -> void:
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 2)
	parent.add_child(box)
	var row := HBoxContainer.new()
	box.add_child(row)
	var title := _add_label(row, label_text, 13, WHITE)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_add_label(row, "%d / %d PTS   (%s)" % [value, max_value, detail], 12, fill_color)
	var bar_bg := ColorRect.new()
	bar_bg.custom_minimum_size = Vector2(0, 8)
	bar_bg.color = Color("#122430")
	box.add_child(bar_bg)
	var pct := clampf(float(value) / float(maxi(max_value, 1)), 0.0, 1.0)
	var fill := ColorRect.new()
	fill.anchor_right = pct
	fill.anchor_bottom = 1.0
	fill.color = fill_color
	bar_bg.add_child(fill)

func _pilot_coaching(tour_metrics: Dictionary, parts: Dictionary, damage_complete: bool) -> String:
	if int(tour_metrics["shots"]) < 20:
		return "Fire at least 20 tracked shots this tour to unlock Marksmanship scoring (up to +300 pts)."
	var gaps: Array = [
		[300 - int(parts["accuracy"]), "Tighten burst control (V governor & lead reticle) — +%d Accuracy pts available." % (300 - int(parts["accuracy"]))],
		[300 - int(parts["combat"]), "Chain kills for 2X–4X score multipliers — +%d Combat pts available toward 100k." % (300 - int(parts["combat"]))],
		[150 - int(parts["streak"]), "String 25 consecutive kills without hull hits — +%d Streak pts available." % (150 - int(parts["streak"]))]
	]
	if damage_complete:
		gaps.append([250 - int(parts["survival"]), "Keep shields charged with X surge & salvage cores to protect Survival (%d/250)." % int(parts["survival"])])
	gaps.sort_custom(func(a: Array, b: Array) -> bool: return int(a[0]) > int(b[0]))
	if int(gaps[0][0]) <= 15:
		return "Outstanding flying, Captain — all rating pillars are near peak General Grandmaster standards!"
	return str(gaps[0][1])

func show_station_stats(state: CampaignState) -> void:
	campaign = state
	station_tab = "stats"
	mode = "market"
	var stack: VBoxContainer = _menu_stack(1832.0, 128.0, 44.0, 12, 8)
	_build_station_header(stack, state, "stats")

	var tour_metrics: Dictionary = state.tour_totals()
	var life_metrics: Dictionary = state.totals()
	var parts: Dictionary = CampaignHonors.score_parts(tour_metrics, state.tour_damage_complete)
	var current_rating: int = CampaignHonors.rating(tour_metrics, state.tour_damage_complete)
	var current_rank: int = CampaignHonors.rank_for(current_rating)
	var next_rank: int = mini(current_rank + 1, CampaignHonors.RANKS.size() - 1)
	var pts_to_next: int = maxi(0, CampaignHonors.THRESHOLDS[next_rank] - current_rating)

	var cols := HBoxContainer.new()
	cols.add_theme_constant_override("separation", 12)
	stack.add_child(cols)

	# COLUMN 1: Pilot Standing, Projected Medal, Rating Pillars & Coaching
	var eval_card := _card_panel(Color("#091722"), AMBER, 3, 14, 12)
	eval_card.custom_minimum_size = Vector2(588, 700)
	cols.add_child(eval_card)
	var eval_col := VBoxContainer.new()
	eval_col.add_theme_constant_override("separation", 10)
	eval_card.add_child(eval_col)
	_add_label(eval_col, "HOW YOU ARE DOING  //  LIVE TOUR STANDING", 17, AMBER)

	var medal_row := HBoxContainer.new()
	medal_row.add_theme_constant_override("separation", 16)
	eval_col.add_child(medal_row)
	var medal := CampaignMedal.new()
	medal.rank = current_rank
	medal.custom_minimum_size = Vector2(124, 130)
	medal_row.add_child(medal)
	var rank_col := VBoxContainer.new()
	rank_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	rank_col.add_theme_constant_override("separation", 3)
	medal_row.add_child(rank_col)
	_add_label(rank_col, "PROJECTED TOUR RANK", 12, CYAN)
	var r_lbl := _add_label(rank_col, CampaignHonors.RANKS[current_rank].to_upper(), 21, WHITE)
	r_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_add_label(rank_col, "%s MEDAL  ·  %d / 1000 PTS" % [CampaignHonors.MEDALS[current_rank].to_upper(), current_rating], 16, AMBER)
	if current_rank < CampaignHonors.RANKS.size() - 1:
		_add_label(rank_col, "%d pts to %s (%d)" % [pts_to_next, CampaignHonors.RANKS[next_rank], CampaignHonors.THRESHOLDS[next_rank]], 13, Color("#7ee9aa"))
	else:
		_add_label(rank_col, "TOP RANK THRESHOLD ACHIEVED (950+)", 13, Color("#7ee9aa"))

	var tour_acc: float = minf(100.0, 100.0 * float(tour_metrics["hits"]) / float(tour_metrics["shots"])) if int(tour_metrics["shots"]) > 0 else 0.0
	var acc_detail := "%.1f%% (%d/%d)" % [tour_acc, int(tour_metrics["hits"]), int(tour_metrics["shots"])] if int(tour_metrics["shots"]) >= 20 else "%d/20 min shots" % int(tour_metrics["shots"])
	_add_stat_bar(eval_col, "MARKSMANSHIP", int(parts["accuracy"]), 300, acc_detail, CYAN)
	_add_stat_bar(eval_col, "COMBAT SCORE", int(parts["combat"]), 300, "%d / 100,000" % int(tour_metrics["combat_score"]), AMBER)
	_add_stat_bar(eval_col, "SURVIVAL & HULL INTEGRITY", int(parts["survival"]), 250, "%.0f hull dmg · %d eject" % [float(tour_metrics["hull_damage"]), int(tour_metrics["ejections"])], Color("#6fe8be"))
	_add_stat_bar(eval_col, "BEST COMBAT STREAK", int(parts["streak"]), 150, "%d / 25 streak" % int(tour_metrics["best_streak"]), Color("#d3b3ef"))

	var coach_card := _card_panel(Color("#0d212d"), CYAN, 3, 10, 8)
	eval_col.add_child(coach_card)
	var coach_col := VBoxContainer.new()
	coach_col.add_theme_constant_override("separation", 3)
	coach_card.add_child(coach_col)
	_add_label(coach_col, "FLIGHT COMPUTER LARK  //  PERFORMANCE ASSESSMENT", 12, CYAN)
	var coach_lbl := _add_label(coach_col, _pilot_coaching(tour_metrics, parts, state.tour_damage_complete), 14, WHITE)
	coach_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_add_label(coach_col, "Note: Spending credits in Astra Market never lowers your pilot rating or medal.", 12, MUTED)

	# COLUMN 2: Last Sortie Debrief & Six-Sector Evacuation Progress
	var sector_card := _card_panel(Color("#091722"), CYAN, 3, 14, 12)
	sector_card.custom_minimum_size = Vector2(588, 700)
	cols.add_child(sector_card)
	var sector_col := VBoxContainer.new()
	sector_col.add_theme_constant_override("separation", 8)
	sector_card.add_child(sector_col)
	_add_label(sector_col, "LAST SORTIE & SIX-SECTOR EVACUATION LOG", 17, CYAN)

	var sortie_box := _card_panel(Color("#0c1e2a"), Color("#436d7c"), 3, 10, 8)
	sector_col.add_child(sortie_box)
	var sortie_col := VBoxContainer.new()
	sortie_col.add_theme_constant_override("separation", 3)
	sortie_box.add_child(sortie_col)
	var s_shots := int(state.debrief.get("shots", 0))
	var s_hits := int(state.debrief.get("hits", 0))
	var s_acc := minf(100.0, 100.0 * float(s_hits) / float(s_shots)) if s_shots > 0 else 0.0
	var s_outcome := "SECTOR CLEARED" if state.last_result == "completed" else ("EJECTED / RECOVERED" if state.last_result == "ejected" else "AWAITING FIRST LAUNCH")
	_add_label(sortie_col, "LAST SORTIE: %s  (%s)" % [SectorCatalog.name_for(state.sector).to_upper(), s_outcome], 14, AMBER)
	_add_label(sortie_col, "Shots Fired: %d   ·   Direct Hits: %d   ·   Sortie Accuracy: %.1f%%" % [s_shots, s_hits, s_acc], 13, WHITE)
	_add_label(sortie_col, "Active Streak: %d (%dX Multiplier)   ·   Tour Enemy Hull Scale: %.0f%%" % [state.combo_kills, state.combo_multiplier(), state.health_multiplier() * 100.0], 13, CYAN)

	_add_label(sector_col, "EVACUATION SECTORS (%d OF %d CLEARED THIS TOUR)" % [state.cleared_sectors.size(), state.required_sectors.size()], 13, WHITE)
	for sec_id: String in SectorCatalog.AVAILABLE:
		var cleared: bool = state.cleared_sectors.has(sec_id)
		var arrival_key: String = str(state.home_manifest.get(sec_id, ""))
		var row_card := _card_panel(Color("#0b2024") if cleared else Color("#0a131b"), Color("#48c79e") if cleared else Color("#2d434e"), 3, 8, 5)
		sector_col.add_child(row_card)
		var s_row := HBoxContainer.new()
		s_row.add_theme_constant_override("separation", 10)
		row_card.add_child(s_row)
		var s_icon := SectorIcon.new()
		s_icon.sector = sec_id
		s_icon.custom_minimum_size = Vector2(36, 40)
		s_row.add_child(s_icon)
		var s_info := VBoxContainer.new()
		s_info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		s_info.add_theme_constant_override("separation", 1)
		s_row.add_child(s_info)
		var status_tag := "✓ EVACUATED" if cleared else "BLOCKADED / PENDING"
		_add_label(s_info, "%s   —   %s" % [SectorCatalog.name_for(sec_id).to_upper(), status_tag], 14, Color("#7ee9aa") if cleared else SectorCatalog.ACCENTS[sec_id])
		var manifest_note: String = "Convoy route: " + arrival_key.replace("_", " ").to_upper() if not arrival_key.is_empty() else str(SectorCatalog.DISTRESS[sec_id])
		var m_lbl := _add_label(s_info, manifest_note, 12, MUTED)
		m_lbl.clip_text = true

	# COLUMN 3: Full Combat, Objective & Economy Ledger (Tour vs Career)
	var ledger_card := _card_panel(Color("#091722"), Color("#4a7782"), 3, 14, 12)
	ledger_card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	ledger_card.custom_minimum_size = Vector2(604, 700)
	cols.add_child(ledger_card)
	var ledger_col := VBoxContainer.new()
	ledger_col.add_theme_constant_override("separation", 6)
	ledger_card.add_child(ledger_col)
	_add_label(ledger_col, "MISSION TELEMETRY LEDGER  //  TOUR vs. CAREER", 17, CYAN)

	var table := GridContainer.new()
	table.columns = 3
	table.add_theme_constant_override("h_separation", 18)
	table.add_theme_constant_override("v_separation", 4)
	ledger_col.add_child(table)

	var h0 := _add_label(table, "METRIC", 13, AMBER)
	h0.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_add_label(table, "THIS TOUR", 13, AMBER)
	_add_label(table, "CAREER", 13, AMBER)

	var life_acc: String = "%.1f%%" % minf(100.0, 100.0 * float(life_metrics["hits"]) / float(life_metrics["shots"])) if int(life_metrics["shots"]) > 0 else "0.0%"
	var tour_acc_str: String = "%.1f%%" % tour_acc if int(tour_metrics["shots"]) > 0 else "0.0%"
	var stat_rows: Array = [
		["Sorties Completed", str(tour_metrics["sorties"]), str(life_metrics["sorties"])],
		["Enemy Ships & Turrets", str(tour_metrics["enemies"]), str(life_metrics["enemies"])],
		["Sector Bosses Defeated", str(tour_metrics["bosses"]), str(life_metrics["bosses"])],
		["Best Kill Streak", str(tour_metrics["best_streak"]), str(life_metrics["best_streak"])],
		["Combat Score", str(tour_metrics["combat_score"]), str(life_metrics["combat_score"])],
		["Shots Fired", str(tour_metrics["shots"]), str(life_metrics["shots"])],
		["Direct Hits", str(tour_metrics["hits"]), str(life_metrics["hits"])],
		["Hit Accuracy", tour_acc_str, life_acc],
		["Hull Damage Sustained", "%.1f" % float(tour_metrics["hull_damage"]), "%.1f" % float(life_metrics["hull_damage"])],
		["Ship Losses / Ejections", str(tour_metrics["ejections"]), str(life_metrics["ejections"])],
		["Asteroids Shattered", str(tour_metrics["asteroids"]), str(life_metrics["asteroids"])],
		["Volatile Chain Shatters", str(tour_metrics["chain_rocks"]), str(life_metrics["chain_rocks"])],
		["Salvage & Mineral Cores", str(tour_metrics["minerals"]), str(life_metrics["minerals"])],
		["Radar Dishes Disabled", str(tour_metrics["radars"]), str(life_metrics["radars"])],
		["Laser Tripwires Cleared", str(tour_metrics["webs"]), str(life_metrics["webs"])],
		["Raider Pirates Defeated", str(tour_metrics["pirates"]), str(life_metrics["pirates"])],
		["Hive Guardians / Eggs", "%d / %d" % [int(tour_metrics["guardians"]), int(tour_metrics["eggs"])], "%d / %d" % [int(life_metrics["guardians"]), int(life_metrics["eggs"])]],
		["Credits Earned", "%d CR" % int(tour_metrics["earned"]), "%d CR" % int(life_metrics["earned"])],
		["Credits Invested", "%d CR" % int(tour_metrics["spent"]), "%d CR" % int(life_metrics["spent"])],
		["Streak / Accuracy Bonus", "+%d / +%d CR" % [int(tour_metrics["combo_bonus_credits"]), int(tour_metrics["accuracy_bonus_credits"])], "+%d / +%d CR" % [int(life_metrics["combo_bonus_credits"]), int(life_metrics["accuracy_bonus_credits"])]]
	]
	for entry in stat_rows:
		var k_lbl := _add_label(table, str(entry[0]), 13, MUTED)
		k_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_add_label(table, str(entry[1]), 13, WHITE)
		_add_label(table, str(entry[2]), 13, Color("#b9d4df"))

func show_station_hangar(state: CampaignState, cam_index: int = 0) -> void:
	campaign = state
	station_tab = "hangar"
	hangar_cam_index = cam_index
	mode = "market"
	var hud_w: float = size.x if size.x > 0.0 else 1920.0
	var bar_w: float = 964.0
	var stack: VBoxContainer = _menu_stack(bar_w, 16.0, maxf(44.0, hud_w - bar_w - 24.0), 8, 5)
	stack.name = "HangarUpperRightNav"

	var nav := HBoxContainer.new()
	nav.add_theme_constant_override("separation", 6)
	nav.alignment = BoxContainer.ALIGNMENT_END
	stack.add_child(nav)

	var wallet := _card_panel(Color("#0c1c26"), AMBER, 3, 10, 3)
	nav.add_child(wallet)
	_add_label(wallet, "%d CR" % state.credits, 15, AMBER)

	_station_nav_button(nav, "ASTRA MARKET", false, CYAN, func() -> void:
		hangar_view_toggled.emit(false)
		show_market(state))
	_station_nav_button(nav, "STATS", false, AMBER, func() -> void:
		hangar_view_toggled.emit(false)
		show_station_stats(state))
	_station_nav_button(nav, "HANGAR", true, Color("#6fe8be"), func() -> void:
		show_station_hangar(state, hangar_cam_index)
		hangar_view_toggled.emit(true))
	_station_nav_button(nav, "SECTOR MAP / DEPART", false, CYAN, func() -> void:
		hangar_view_toggled.emit(false)
		depart_requested.emit())
	_station_nav_button(nav, "SAVE / LOAD", false, CYAN, func() -> void:
		hangar_view_toggled.emit(false)
		named_games_requested.emit())
	_station_nav_button(nav, "TITLE", false, CYAN, func() -> void:
		hangar_view_toggled.emit(false)
		title_requested.emit())

	var cam_row := HBoxContainer.new()
	cam_row.add_theme_constant_override("separation", 6)
	cam_row.alignment = BoxContainer.ALIGNMENT_END
	stack.add_child(cam_row)
	_add_label(cam_row, "HANGAR DECK CAM:", 12, CYAN)
	var cam_names: Array[String] = ["[1] OVERVIEW", "[2] CRANE LOAD CAM", "[3] FLIGHT TRAFFIC", "[4] MY SHIP"]
	for i in range(cam_names.size()):
		var preset_idx: int = i
		var cam_btn := _station_nav_button(cam_row, cam_names[i], cam_index == i, CYAN, func() -> void:
			show_station_hangar(state, preset_idx)
			hangar_camera_selected.emit(preset_idx))
		cam_btn.custom_minimum_size = Vector2(0, 26)
		cam_btn.add_theme_font_size_override("font_size", 12)
	_add_label(cam_row, " · Drag / WASD Pan · Wheel Zoom", 12, MUTED)

func show_named_games(names: PackedStringArray, can_save: bool, status: String, save: Callable, load_slot: Callable, back: Callable) -> void:
	mode = "named_games"
	var stack := _menu_stack(760)
	_add_label(stack, "NAMED GAMES", 28, CYAN)
	if can_save:
		_add_label(stack, "Flight saves restart the phase. Market saves keep your purchases.", 19, WHITE)
		var entry := LineEdit.new()
		entry.placeholder_text = "Save name (1-40 letters, numbers, spaces, - or _)"
		entry.max_length = 40
		stack.add_child(entry)
		entry.text_submitted.connect(func(text: String) -> void:
			SynthAudio.play_ui(get_tree(), "ui_click")
			save.call(text))
		_add_button(stack, "SAVE AS", func() -> void: save.call(entry.text))
	if not status.is_empty():
		_add_label(stack, status, 18, AMBER)
	if names.is_empty():
		_add_label(stack, "No named games yet.", 19, MUTED)
	else:
		var slots := _option_button()
		for label in names:
			slots.add_item(label)
		stack.add_child(slots)
		_add_button(stack, "LOAD SELECTED GAME", func() -> void: load_slot.call(slots.get_item_text(slots.selected)))
	_add_button(stack, "BACK", back)

func show_sector_map(state: CampaignState = null) -> void:
	mode = "sector"
	var stack: VBoxContainer = _menu_stack(1100, 145)
	_add_label(stack, "SECTOR NAVIGATION / CHOOSE YOUR DESTINATION", 28, CYAN)
	_add_label(stack, "Lark has the distress traffic. Choose the next convoy to reach.", 20, WHITE)
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 20)
	grid.add_theme_constant_override("v_separation", 18)
	stack.add_child(grid)
	for id: String in SectorCatalog.NAMES:
		var card := PanelContainer.new()
		card.custom_minimum_size = Vector2(510, 170)
		grid.add_child(card)
		var contents := VBoxContainer.new()
		contents.add_theme_constant_override("separation", 12)
		card.add_child(contents)
		var heading := HBoxContainer.new()
		heading.add_theme_constant_override("separation", 12)
		contents.add_child(heading)
		var icon := SectorIcon.new()
		icon.sector = id
		icon.custom_minimum_size = Vector2(82, 92)
		heading.add_child(icon)
		var labels := VBoxContainer.new()
		heading.add_child(labels)
		var cleared: bool = state != null and state.cleared_sectors.has(id)
		_add_label(labels, SectorCatalog.name_for(id).to_upper() + ("  ✓ COMPLETED" if cleared else ""), 23, Color("#7ee9aa") if cleared else SectorCatalog.ACCENTS[id])
		var description: Label = _add_label(labels, SectorCatalog.DESCRIPTIONS[id], 16, MUTED)
		description.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		description.custom_minimum_size.x = 380
		var request := _add_label(labels, "Aegis-4 is home. Patrol the tow lane." if id == "thalassa" and state != null and (state.home_manifest.has("thalassa") or state.cleared_sectors.has("thalassa") or state.tour > 1) else SectorCatalog.DISTRESS[id], 16, WHITE)
		request.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		request.custom_minimum_size.x = 380
		var available: bool = SectorCatalog.AVAILABLE.has(id)
		var permitted: bool = available and (state == null or state.can_visit(id))
		var destination: String = id
		var button: Button = _add_button(contents, "IN DEVELOPMENT" if not available else "REPLAY SECTOR" if cleared and permitted else "CLEARED / FINISH REMAINING SECTOR" if cleared else "SELECT SECTOR", func() -> void: sector_selected.emit(destination))
		button.disabled = not permitted
	if state != null and state.replays_unlocked:
		_add_label(stack, "TOUR %d / REPLAYS UNLOCKED / ENEMY HEALTH %.0f%%\nClear all %d required worlds for this tour's debrief." % [state.tour, state.health_multiplier() * 100, state.required_sectors.size()], 18, MUTED)
	_add_button(stack, "BACK", func() -> void: sector_cancelled.emit())

func show_campaign_result(record: Dictionary, actions: Array[Dictionary], final_sector: String = "") -> void:
	mode = "campaign_result"
	var stack: VBoxContainer = _menu_stack(1450, 145)
	stack.add_theme_constant_override("separation", 10)
	var heading := HBoxContainer.new()
	heading.add_theme_constant_override("separation", 24)
	stack.add_child(heading)
	var medal := CampaignMedal.new()
	medal.name = "CampaignMedal"
	medal.rank = int(record["rank"])
	medal.custom_minimum_size = Vector2(150, 155)
	heading.add_child(medal)
	var title := VBoxContainer.new()
	heading.add_child(title)
	_add_label(title, "%d WORLDS SECURED / TOUR %d COMPLETE" % [CampaignHonors.record_sectors(record).size(), record["tour"]], 23, CYAN)
	_add_label(title, CampaignHonors.RANKS[record["rank"]], 34, WHITE)
	_add_label(title, "%s MEDAL / RATING %d OF 1000" % [CampaignHonors.MEDALS[record["rank"]].to_upper(), record["rating"]], 24, AMBER)
	_add_label(title, "%s / %s" % ["DEVELOPER-ASSISTED / SEPARATE RECORDS" if record["assisted"] else "UNASSISTED", record["completed_at"]], 17, MUTED)
	if CampaignHonors.record_sectors(record).size() == SectorCatalog.AVAILABLE.size() and record["tour"] == 1:
		var last_arrival := SectorCatalog.home_report(final_sector, campaign.home_manifest, campaign.vespera_boarding, campaign.xylo_reeds) if campaign != null else ""
		var epilogue := _add_label(stack, ("LARK   /   " + last_arrival + "\n" if not last_arrival.is_empty() else "") + "Your sister knocked twice on the hangar wall. The second manifest answered. Tomas, if they can ask for help, do we go back?", 19, CYAN)
		epilogue.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_add_label(stack, CampaignHonors.loadout_text(record["loadout"]), 19, WHITE)
	var scroll := ScrollContainer.new()
	scroll.name = "CampaignStatistics"
	scroll.custom_minimum_size = Vector2(0, 216)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	stack.add_child(scroll)
	var grid := GridContainer.new()
	grid.columns = 3
	grid.add_theme_constant_override("h_separation", 95)
	grid.add_theme_constant_override("v_separation", 6)
	scroll.add_child(grid)
	for text in ["STATISTICS / SCROLL FOR ALL", "THIS TOUR", "LIFETIME"]:
		_add_label(grid, text, 20, CYAN)
	var labels: Dictionary = {
		"enemies": "Enemy ships / turrets defeated", "bosses": "Bosses defeated", "asteroids": "Asteroids destroyed",
		"eggs": "Egg ships destroyed", "guardians": "Hive guardians defeated", "pirates": "Pirates defeated",
		"shots": "Shots / accuracy samples", "hits": "Successful hit samples", "ejections": "Ship losses / ejections",
		"sorties": "Successful sorties", "radars": "Radars disabled", "webs": "Tripwires disabled",
		"minerals": "Salvage collected", "chain_rocks": "Chain-reaction shatters", "earned": "Credits earned",
		"spent": "Credits spent", "combat_score": "Combat score", "best_streak": "Best combat streak",
		"combo_bonus_credits": "Streak bonus credits", "mineral_credits": "Salvage credits",
		"accuracy_bonus_credits": "Accuracy bonus credits"
	}
	for key: String in labels:
		_add_label(grid, labels[key], 19, MUTED)
		_add_label(grid, str(record["totals"][key]), 19, WHITE)
		_add_label(grid, str(record["lifetime"][key]), 19, WHITE)
	_add_label(grid, "Accuracy", 19, MUTED)
	for key in ["totals", "lifetime"]:
		var metrics: Dictionary = record[key]
		_add_label(grid, "%.1f%%" % minf(100, 100.0 * metrics["hits"] / metrics["shots"]) if metrics["shots"] > 0 else "No shots fired", 19, WHITE)
	_add_label(grid, "Hull damage sustained", 19, MUTED)
	for key in ["totals", "lifetime"]:
		var complete: bool = record["damage_complete" if key == "totals" else "lifetime_damage_complete"]
		_add_label(grid, "%.1f%s" % [record[key]["hull_damage"], "" if complete else " (since upgrade only)"], 19, WHITE)
	var parts: Dictionary = CampaignHonors.score_parts(record["totals"], record["damage_complete"])
	_add_label(stack, "RATING: ACCURACY %d/300 + COMBAT %d/300 + SURVIVAL %d/250 + STREAK %d/150\nSpending credits never reduces your rank." % [parts["accuracy"], parts["combat"], parts["survival"], parts["streak"]], 18, AMBER)
	if not record["damage_complete"]:
		_add_label(stack, "LEGACY SAVE: earlier hull damage was not tracked. Survival points unavailable this tour.", 17, MUTED)
	var buttons := GridContainer.new()
	buttons.columns = 2
	buttons.add_theme_constant_override("h_separation", 14)
	buttons.add_theme_constant_override("v_separation", 10)
	stack.add_child(buttons)
	for action in actions:
		var button: Button = _add_button(buttons, action["label"], action["action"])
		button.custom_minimum_size.x = 660
		if buttons.get_child_count() == 1:
			button.grab_focus()

func show_hall_of_fame(records: Array[Dictionary], assisted: bool, back: Callable, toggle: Callable) -> void:
	mode = "hall_of_fame"
	var stack: VBoxContainer = _menu_stack(1450, 145)
	_add_label(stack, "HALL OF FAME / " + ("DEVELOPER-ASSISTED" if assisted else "UNASSISTED"), 30, CYAN)
	_add_label(stack, "Completed tours / highest rating first / select a record for its medal, statistics and loadout.", 20, MUTED)
	_add_button(stack, "SHOW " + ("UNASSISTED" if assisted else "DEVELOPER-ASSISTED") + " RECORDS", toggle)
	var scroll := ScrollContainer.new()
	scroll.name = "HallOfFameRecords"
	scroll.custom_minimum_size = Vector2(0, 560)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	stack.add_child(scroll)
	var rows := VBoxContainer.new()
	rows.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	rows.add_theme_constant_override("separation", 12)
	scroll.add_child(rows)
	if records.is_empty():
		_add_label(rows, "No completed tours in this category yet.", 23, WHITE)
	for record in records:
		var entry: Dictionary = record
		var label: String = "%04d / %s / TOUR %d / %d WORLDS\n%s / %s / %s" % [record["rating"], CampaignHonors.RANKS[record["rank"]], record["tour"], CampaignHonors.record_sectors(record).size(), record["completed_at"], CampaignState.SHIPS[record["loadout"]["ship"]]["name"], record["operation_id"].left(8)]
		_add_button(rows, label, func() -> void:
			show_campaign_result(entry, [{"label": "BACK TO RECORDS", "action": func() -> void: show_hall_of_fame(records, assisted, back, toggle)}]))
	_add_button(stack, "BACK", back)

func _add_secondary_selector(stack: VBoxContainer, state: CampaignState, compact: bool = false) -> void:
	var selector := _option_button()
	if compact:
		_add_label(stack, "SPACE  //  ACTIVE SECONDARY WEAPON", 12, CYAN)
		selector.custom_minimum_size = Vector2(360, 32)
		selector.add_theme_font_size_override("font_size", 14)
		stack.add_child(selector)
	else:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 12)
		stack.add_child(row)
		_add_label(row, "SPACE / WEAPON STATION", 16, CYAN)
		selector.custom_minimum_size.x = 280
		row.add_child(selector)
	if not (state.secondary or state.swarm_launcher or state.emp_launcher):
		selector.add_item("NO SECONDARY FITTED")
		selector.disabled = true
		return
	var weapons: Array = CampaignState.SECONDARIES.keys()
	for i in range(weapons.size()):
		var weapon: String = weapons[i]
		selector.add_item("%s / %d ORDNANCE" % [CampaignState.SECONDARIES[weapon]["name"].to_upper(), CampaignState.SECONDARIES[weapon]["ammo"]])
		selector.set_item_disabled(i, not state.owns_secondary(weapon))
	selector.select(weapons.find(state.selected_secondary))
	selector.item_selected.connect(func(index: int) -> void: secondary_selected.emit(weapons[index]))

func show_debug(god_mode: bool, zero_heat: bool = false, infinite_ammo: bool = false, one_hit: bool = false, active_ship: String = "") -> void:
	mode = "debug"
	var stack: VBoxContainer = _menu_stack(1180.0, 134.0, 110.0, 18, 8)
	_add_label(stack, "DEVELOPER TESTING / ASSISTED RUN", 26, AMBER)
	_add_label(stack, "Training jumps use a separate test save. Campaign cheats mark the current operation as assisted.  [+] Grant 1,000 CR.", 17, MUTED)

	var sectors := HBoxContainer.new()
	sectors.add_theme_constant_override("separation", 8)
	stack.add_child(sectors)
	for id in SectorCatalog.AVAILABLE:
		var destination: String = id
		_add_button(sectors, "TEST: " + SectorCatalog.name_for(id).to_upper(), func() -> void: debug_action.emit("sector:" + destination))

	_add_label(stack, "SELECT STARSHIP HULL  //  ALL FLYABLE SHIPS", 15, CYAN)
	var ships_grid := GridContainer.new()
	ships_grid.name = "DebugShipSelectorGrid"
	ships_grid.columns = 3
	ships_grid.add_theme_constant_override("h_separation", 10)
	ships_grid.add_theme_constant_override("v_separation", 6)
	stack.add_child(ships_grid)
	var ship_entries := [
		["rook", "EQUIP ROOK SCOUT"],
		["hawk", "EQUIP VECTOR HAWK"],
		["titan", "EQUIP AEGIS TITAN"],
		["bastion", "EQUIP NOVA BASTION"],
		["emergency", "EQUIP RESCUE SKIFF"],
		["all_ships", "UNLOCK ALL SHIPS TO HANGAR"],
	]
	for s_entry in ship_entries:
		var s_id: String = s_entry[0]
		var s_label: String = s_entry[1] + ("  [ACTIVE]" if active_ship == s_id else "")
		var s_btn := _add_button(ships_grid, s_label, func() -> void: debug_action.emit(s_id))
		s_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL

	_add_label(stack, "COMBAT TOGGLES & CINEMATIC SEQUENCES", 15, CYAN)
	var actions := GridContainer.new()
	actions.columns = 3
	actions.add_theme_constant_override("h_separation", 10)
	actions.add_theme_constant_override("v_separation", 6)
	stack.add_child(actions)
	for entry in [
		["reset_credits", "RESET WALLET TO ZERO"],
		["refill", "REFILL HULL / SHIELDS / AMMO"],
		["max", "MAX EQUIPMENT"],
		["god", "GOD MODE: " + ("ON" if god_mode else "OFF")],
		["zero_heat", "ZERO HEAT: " + ("ON" if zero_heat else "OFF")],
		["infinite_ammo", "INFINITE ORDNANCE: " + ("ON" if infinite_ammo else "OFF")],
		["one_hit", "ONE-HIT EXPOSED TARGETS: " + ("ON" if one_hit else "OFF")],
		["kill_boss", "DEFEAT CURRENT BOSS"],
		["play_completion", "PLAY ENDING COMPLETION SEQUENCE"],
	]:
		var action: String = entry[0]
		var btn := _add_button(actions, entry[1], func() -> void: debug_action.emit(action))
		btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL

	_add_label(stack, "PHASE WARP", 15, CYAN)
	var grid := GridContainer.new()
	grid.columns = 3
	grid.add_theme_constant_override("h_separation", 10)
	grid.add_theme_constant_override("v_separation", 6)
	stack.add_child(grid)
	for phase: String in CampaignState.PHASES:
		var destination: String = phase
		var p_btn := _add_button(grid, "JUMP: " + phase.to_upper(), func() -> void: debug_action.emit("phase:" + destination))
		p_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_add_button(stack, "CLOSE DEBUG PANEL", func() -> void: debug_action.emit("close"))

class SectorIcon extends Control:
	var sector: String = "ignis"
	func _draw() -> void:
		if size.x > 0 and size.y > 0:
			var sc := minf(size.x / 82.0, size.y / 92.0)
			draw_set_transform(size * 0.5 - Vector2(41, 46) * sc, 0.0, Vector2.ONE * sc)
		var tint: Color = SectorCatalog.ACCENTS[sector]
		var center := Vector2(41, 46)
		draw_circle(center, 32, tint.darkened(0.78))
		draw_arc(center, 33, 0, TAU, 48, tint, 2, true)
		for offset in [-17.0, 0.0, 17.0]:
			var width: float = sqrt(32 * 32 - offset * offset)
			draw_line(center + Vector2(-width, offset), center + Vector2(width, offset), tint.darkened(0.3), 1, true)
		for curve in [-0.5, 0.5]:
			var points := PackedVector2Array()
			for i in range(25):
				var angle: float = PI * i / 24
				points.append(center + Vector2(sin(angle) * 32 * curve, cos(angle) * 32))
			draw_polyline(points, tint.darkened(0.2), 1, true)
		if sector == "cryo":
			draw_colored_polygon(PackedVector2Array([center + Vector2(-18, -22), center + Vector2(0, -32), center + Vector2(18, -22), center + Vector2(5, -17), center + Vector2(-8, -20)]), tint)

class MarketIcon extends Control:
	var kind: String = "rook"
	func _draw() -> void:
		if size.x > 0 and size.y > 0:
			var sc := minf(size.x / 78.0, size.y / 96.0)
			draw_set_transform(size * 0.5 - Vector2(39, 48) * sc, 0.0, Vector2.ONE * sc)
		var center := Vector2(39, 48)
		var points: PackedVector2Array
		if kind == "titan":
			# X-wing quad-outrigger Starfury silhouette
			for side in [-1.0, 1.0]:
				for tier_y in [-1.0, 1.0]:
					var p0 := center + Vector2(side * 7.0, tier_y * 6.0)
					var p1 := center + Vector2(side * 26.0, tier_y * 22.0)
					draw_line(p0, p1, Color("#ffa65c"), 3.5, true)
					draw_rect(Rect2(p1 + Vector2(-4.5, -9.0), Vector2(9.0, 18.0)), Color("#263c48"))
					draw_rect(Rect2(p1 + Vector2(-4.5, -9.0), Vector2(9.0, 18.0)), Color("#70e2e7"), false, 2.0)
			var pod := PackedVector2Array([
				center + Vector2(0, -28), center + Vector2(8, -16), center + Vector2(9, 18),
				center + Vector2(0, 25), center + Vector2(-9, 18), center + Vector2(-8, -16)
			])
			draw_colored_polygon(pod, Color("#1c323e"))
			pod.append(pod[0])
			draw_polyline(pod, Color("#70e2e7"), 2.0, true)
			return
		elif kind == "bastion":
			var tint := Color("#d3b3ef")
			draw_rect(Rect2(center + Vector2(-14, -34), Vector2(28, 68)), Color("#263c48"))
			draw_rect(Rect2(center + Vector2(-14, -34), Vector2(28, 68)), tint, false, 2)
			for side in [-1, 1]:
				draw_rect(Rect2(center + Vector2(side * 25 - 6, -17), Vector2(12, 47)), tint, false, 2)
				for i in range(3):
					draw_line(center + Vector2(side * 13, -20 + i * 18), center + Vector2(side * 29, -20 + i * 18), Color("#ffa65c"), 3)
			draw_arc(center, 30, 0, TAU, 24, tint, 1.5, true)
			return
		elif kind == "armor":
			for i in range(3):
				draw_rect(Rect2(center + Vector2(-24 + i * 6, -23 + i * 8), Vector2(36, 34)), Color("#263c48"))
				draw_rect(Rect2(center + Vector2(-24 + i * 6, -23 + i * 8), Vector2(36, 34)), Color("#ffa65c"), false, 2)
			return
		elif kind == "shield":
			points = PackedVector2Array([Vector2(-24, -23), Vector2(24, -23), Vector2(20, 7), Vector2(0, 30), Vector2(-20, 7)])
		elif kind == "primary":
			for i in range(3):
				draw_line(center + Vector2(-23, -16 + i * 16), center + Vector2(24, -16 + i * 16), Color("#ffa65c"), 3, true)
			return
		elif kind == "cooling":
			for i in range(5):
				var x: float = center.x - 24 + i * 12
				draw_rect(Rect2(x, center.y - 27, 5, 54), Color("#70e2e7"))
			draw_line(center + Vector2(-30, 0), center + Vector2(30, 0), Color("#ffa65c"), 2)
			return
		elif kind == "headlight":
			var cone := PackedVector2Array([center + Vector2(-24, -8), center + Vector2(28, -28), center + Vector2(28, 28), center + Vector2(-24, 8)])
			draw_colored_polygon(cone, Color("#70e2e7", 0.25))
			draw_line(center + Vector2(-24, -8), center + Vector2(28, -28), Color("#70e2e7"), 2, true)
			draw_line(center + Vector2(-24, 8), center + Vector2(28, 28), Color("#70e2e7"), 2, true)
			draw_circle(center + Vector2(-22, 0), 9, Color("#ffa65c"))
			return
		elif kind == "tractor":
			for radius in [12.0, 21.0, 30.0]:
				draw_arc(center, radius, PI * 0.25, PI * 1.75, 20, Color("#70e2e7"), 2, true)
			draw_circle(center + Vector2(23, 0), 5, Color("#ffa65c"))
			return
		elif kind == "swarm":
			for i in range(3):
				var x: float = center.x - 20 + i * 20
				draw_line(Vector2(x, center.y + 23), Vector2(x, center.y - 20), Color("#ffa65c"), 3)
				draw_polyline(PackedVector2Array([Vector2(x - 6, center.y - 13), Vector2(x, center.y - 24), Vector2(x + 6, center.y - 13)]), Color("#70e2e7"), 2, true)
			return
		elif kind == "emp":
			for radius in [10.0, 20.0, 30.0]:
				draw_arc(center, radius, 0, TAU, 32, Color("#70e2e7"), 2, true)
			return
		elif kind in ["countermeasures", "flare_reload"]:
			for i in range(3):
				var at: Vector2 = center + Vector2((i - 1) * 21, -absf(i - 1) * 12)
				draw_line(at + Vector2(-7, 0), at + Vector2(7, 0), Color("#ffa65c"), 2)
				draw_line(at + Vector2(0, -7), at + Vector2(0, 7), Color("#ffa65c"), 2)
				draw_line(at, center + Vector2((i - 1) * 9, 28), Color("#70e2e7"), 2)
			return
		elif kind == "secondary" or kind == "ammo":
			points = PackedVector2Array([Vector2(0, -30), Vector2(11, -12), Vector2(11, 15), Vector2(20, 27), Vector2(-20, 27), Vector2(-11, 15), Vector2(-11, -12)])
		else:
			points = PackedVector2Array([Vector2(0, -28), Vector2(30, 25), Vector2(8, 15), Vector2(0, 29), Vector2(-8, 15), Vector2(-30, 25)])
			if kind == "hawk":
				for i in range(points.size()):
					points[i].y *= 0.65
		for i in range(points.size()):
			points[i] += center
		draw_colored_polygon(points, Color("#172c37"))
		points.append(points[0])
		draw_polyline(points, Color("#70e2e7"), 2, true)

func _add_settings(stack: VBoxContainer) -> void:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 16)
	stack.add_child(row)
	for item in [["mute", "Mute audio"], ["shake", "Camera motion"], ["target_ranges", "Target brackets & distances"]]:
		var check := CheckBox.new()
		check.text = item[1]
		check.button_pressed = bool(settings.get(item[0], false))
		var key: String = item[0]
		check.toggled.connect(func(value: bool) -> void:
			setting_changed.emit(key, value)
			SynthAudio.play_ui(get_tree(), "ui_adjust"))
		row.add_child(check)
	var selectors_row := HBoxContainer.new()
	selectors_row.add_theme_constant_override("separation", 14)
	stack.add_child(selectors_row)
	_add_label(selectors_row, "Graphics [G]", 18, CYAN)
	var gfx_options := _option_button()
	gfx_options.name = "GraphicsQualitySelector"
	for gfx_label in ["Low", "Medium", "High"]:
		gfx_options.add_item(gfx_label)
	var current_q: int = int(settings.get("graphics_quality", 0 if bool(settings.get("reduced_effects", false)) else 1))
	gfx_options.selected = clampi(current_q, 0, 2)
	gfx_options.item_selected.connect(func(index: int) -> void: setting_changed.emit("graphics_quality", index))
	selectors_row.add_child(gfx_options)
	_add_label(selectors_row, "  Flight response", 18, MUTED)
	var options := _option_button()
	for option in ["Soft", "Balanced", "Responsive"]:
		options.add_item(option)
	options.selected = int(settings.get("response", 1))
	options.item_selected.connect(func(index: int) -> void: setting_changed.emit("response", index))
	selectors_row.add_child(options)
	for entry in [["voice_volume", "Voices / Crew & bosses", 70], ["music_volume", "Ambient music (0 = off)    ", AmbientMusic.DEFAULT_VOLUME]]:
		var volume_row := HBoxContainer.new()
		stack.add_child(volume_row)
		_add_label(volume_row, entry[1], 18, MUTED)
		var volume := HSlider.new()
		volume.min_value = 0
		volume.max_value = 100
		volume.step = 5
		volume.custom_minimum_size = Vector2(180, 28)
		volume.value = int(settings.get(entry[0], entry[2]))
		var key: String = entry[0]
		volume.value_changed.connect(func(value: float) -> void:
			setting_changed.emit(key, int(value))
			SynthAudio.play_ui(get_tree(), "ui_adjust"))
		volume_row.add_child(volume)

func _add_label(parent: Node, text: String, font_size: int, color: Color) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	parent.add_child(label)
	return label

func _add_button(parent: Node, text: String, action: Callable) -> Button:
	var button := Button.new()
	button.text = text
	button.alignment = HORIZONTAL_ALIGNMENT_LEFT
	button.custom_minimum_size.y = 44
	button.pressed.connect(func() -> void: SynthAudio.play_ui(get_tree(), "ui_click"))
	button.pressed.connect(action)
	parent.add_child(button)
	return button

func _option_button() -> OptionButton:
	var options := OptionButton.new()
	options.pressed.connect(func() -> void: SynthAudio.play_ui(get_tree(), "ui_click"))
	options.item_selected.connect(func(_index: int) -> void: SynthAudio.play_ui(get_tree(), "ui_adjust"))
	return options

func _make_theme() -> Theme:
	var result := Theme.new()
	result.default_font_size = 20
	var panel := StyleBoxFlat.new()
	panel.bg_color = Color(0.022, 0.04, 0.06, 0.97)
	panel.border_color = Color("#40545b")
	panel.set_border_width_all(1)
	panel.border_width_left = 3
	panel.corner_radius_top_right = 16
	result.set_stylebox("panel", "PanelContainer", panel)
	for style_name in ["normal", "hover", "pressed", "focus"]:
		var style := StyleBoxFlat.new()
		style.bg_color = Color("#182b37") if style_name == "normal" else Color("#27424a")
		style.border_color = AMBER if style_name == "focus" else Color("#4a777f")
		style.set_border_width_all(1)
		style.content_margin_left = 16
		style.content_margin_right = 16
		result.set_stylebox(style_name, "Button", style)
	result.set_color("font_color", "Button", WHITE)
	result.set_color("font_hover_color", "Button", CYAN)
	return result

func _text(at: Vector2, text: String, size_px: int = 20, color: Color = WHITE) -> void:
	draw_string(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size_px, color)

func _draw_console() -> void:
	var reduced: bool = settings.get("reduced_effects", false)
	var shield_hit := AMBER if flight.last_hit_hull else CYAN
	var impact := clampf(flight.damage_flash / 0.35, 0, 1)
	var muzzle := clampf(flight.fire_cooldown / (0.25 if flight.primary_level == 1 else 0.125), 0, 1)
	var electrical := gate_warning or lightning_warning
	var interference := flight.radar_static_remaining > 0 or electrical or thermal_warning
	var hazard := interference or flight.hull < flight.max_hull * 0.30
	var power := Color("#69c4d1")
	if flight.power_mode == "weapons":
		power = AMBER
	elif flight.power_mode == "shields":
		power = Color("#81aaff")
	elif flight.power_mode == "engines":
		power = Color("#84deb1")
	draw_set_transform_matrix(CockpitInstruments.artwork_transform(size))
	for side in [-1.0, 1.0]:
		# The louvered annunciators bolt into the sill below each MFD. Outer
		# bevels catch the currently routed bus and immediate weapon light.
		var x: float = 447.0 if side < 0 else 798.0
		var plate := PackedVector2Array([Vector2(x, 717), Vector2(x + 104, 717), Vector2(x + 111, 724), Vector2(x + 107, 749), Vector2(x + 3, 749), Vector2(x - 4, 740)])
		draw_colored_polygon(plate, Color("#101b20"))
		draw_line(plate[0], plate[1], Color("#5a7379"), 1.4, true)
		draw_line(plate[1], plate[2], Color("#577079"), 1.5, true)
		draw_line(plate[3], plate[4], Color("#050a0c"), 2.0, true)
		for bolt in [Vector2(x + 3, 722), Vector2(x + 103, 743)]:
			draw_circle(bolt, 2.2, Color("#80969a"))
			draw_line(bolt - Vector2(1.4, -0.7), bolt + Vector2(1.4, -0.7), Color("#1b262a"), 1.1)
		var warning := hazard if side < 0 else flight.overheat_remaining > 0.0
		var tint := (AMBER if warning else power) if side < 0 else (AMBER if flight.heat > 55 else CYAN)
		_text(Vector2(x + 13, 730), ("CAUTION" if hazard else "DEFLECTOR") if side < 0 else "THERMAL LOAD", 8, Color("#afc3c6"))
		for i in range(8):
			var lamp := Rect2(x + 12 + i * 10, 735, 7, 5)
			var level := flight.shields / flight.max_shields if side < 0 else flight.heat / 100.0
			var lit := level * 8.0 > i or warning
			draw_rect(lamp, Color("#324046"))
			if lit:
				draw_rect(lamp.grow(-1), tint)
				if not reduced:
					draw_rect(lamp.grow(1.5), Color(tint, 0.13))
		var rail := PackedVector2Array([Vector2(688 + side * 553, 655), Vector2(688 + side * 463, 617), Vector2(688 + side * 389, 578)])
		var spill := power
		var intensity := 0.15
		if muzzle > 0.0 and not reduced:
			spill = Color("#fbd398") if flight.primary_level == 0 else Color("#85dcff")
			intensity += 0.37 * muzzle * muzzle
		if impact > 0.0:
			spill = shield_hit
			intensity += (0.10 if reduced else 0.50) * impact
		if interference:
			spill = Color("#baacff") if electrical else Color("#f1a666") if thermal_warning else Color("#92d89e")
			intensity += 0.06 if reduced else 0.13 * (0.5 + 0.5 * sin(floorf(flight.elapsed * 8.0) * 2.7))
		draw_polyline(rail, Color(spill, intensity * 0.25), 12, true)
		draw_polyline(rail, Color(spill, intensity * 0.5), 4, true)
		draw_polyline(rail, Color(spill, intensity), 1.3, true)
		_draw_canopy_rail(side, spill, intensity)
	draw_set_transform_matrix(Transform2D.IDENTITY)

func _draw_canopy_rail(side: float, spill: Color, intensity: float) -> void:
	var ship := campaign.ship if campaign != null and not flight.training else "rook"
	if ship in ["hawk", "emergency"]:
		# Frameless bubble canopies have no interior pillars.
		return
	var cy := 556.0
	var rx := 571.0
	var ry := 623.0
	if ship == "titan":
		cy = 566.0
		rx = 539.0
		ry = 625.0
	elif ship == "bastion":
		cy = 548.0
		rx = 611.0
		ry = 611.0
	# Subtle curved optical glint along the inner bevel of the circular canopy arch.
	var arc := PackedVector2Array()
	for step in range(17):
		var theta := lerpf(0.05, 1.04, float(step) / 16.0)
		arc.append(Vector2(688.0 + side * rx * cos(theta), cy - ry * sin(theta)))
	draw_polyline(arc, Color(spill, intensity * 0.16), 5.0, true)
	draw_polyline(arc, Color(spill, 0.08 + intensity * 0.34), 1.5, true)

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

func _draw_flight_path(center: Vector2) -> void:
	if autopilot:
		return
	# Horizon wings roll with the outside world. The small velocity pip follows
	# lateral motion independently of the gun reticle.
	var level := Vector2.from_angle(sensors.horizon_bank)
	var horizon := center + Vector2(0, -sensors.below_horizon * 90)
	for side in [-1.0, 1.0]:
		draw_line(horizon + side * level * 58, horizon + side * level * 84, Color(CYAN, 0.36), 1.2, true)
		draw_line(horizon + side * level * 84, horizon + side * level * 84 + level.orthogonal() * 5, Color(CYAN, 0.36), 1.2, true)
	if flight.offset_velocity.length_squared() > 2.5:
		var motion := Vector2(flight.offset_velocity.x, -flight.offset_velocity.y) / maxf(1, flight.speed)
		var pip := center + motion.limit_length(1.0) * size.y * 0.12
		draw_arc(pip, 5, 0, TAU, 16, Color(WHITE, 0.75), 1.4, true)
		draw_line(pip - Vector2(12, 0), pip - Vector2(5, 0), Color(WHITE, 0.75), 1.4)
		draw_line(pip + Vector2(5, 0), pip + Vector2(12, 0), Color(WHITE, 0.75), 1.4)
	if show_lead and flight.primary_level == 1 and Rect2(Vector2.ZERO, size).has_point(lead_marker):
		draw_arc(lead_marker, 7, 0, TAU, 20, AMBER, 1.7, true)
		draw_circle(lead_marker, 1.5, AMBER)
	if sensors.collision_seconds < FlightDeckSensors.WARNING_WINDOW and sensors.escape_side != 0:
		var escape := Vector2(sensors.escape_side, 0)
		var arrow := center + escape * 92 + Vector2.DOWN * 62
		draw_polyline(PackedVector2Array([arrow - escape * 10 + Vector2.UP * 7, arrow, arrow - escape * 10 + Vector2.DOWN * 7]), AMBER, 2.3, true)

func _draw_transmission(channel: String, caption: String, hostile: bool) -> void:
	var caption_width := font.get_string_size(caption, HORIZONTAL_ALIGNMENT_LEFT, -1, 20).x
	var speaker_width := font.get_string_size(channel, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x
	var span := minf(size.x * 0.58, maxf(caption_width, speaker_width) + 2)
	var left := (size.x - span) * 0.5
	# Leave the upper glass clear during rescue calls, especially when the
	# clinic boat diverts and the parasite lands on the same beat.
	var top := roundf(size.y * (0.27 if hostile else 0.595))
	var lines := font.get_multiline_string_size(caption, HORIZONTAL_ALIGNMENT_CENTER, span, 20)
	var panel := Rect2(left - 18, top, span + 36, lines.y + 34)
	draw_rect(panel, Color("#150f16f2") if hostile else Color("#07131af2"))
	var signal_color := Color("#ff876d") if hostile else CYAN
	for edge in [panel.position.x, panel.end.x]:
		draw_line(Vector2(edge, top), Vector2(edge, panel.end.y), signal_color, 2.0)
	draw_string(font, Vector2(left, top + 19), channel, HORIZONTAL_ALIGNMENT_CENTER, span, 15, signal_color)
	draw_multiline_string(font, Vector2(left, top + 43), caption, HORIZONTAL_ALIGNMENT_CENTER, span, 20, -1, WHITE)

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

func _draw_transfer() -> void:
	var ink := Color("#061724")
	var light := Color("#83ffba")
	var at := guide_center
	var radius := guide_radius
	draw_arc(at, radius, 0, TAU, 72, Color(ink, 0.78), 6, true)
	draw_arc(at, radius, 0, TAU, 72, Color(light, 0.8), 2, true)
	if guide_progress > 0:
		draw_arc(at, radius, -PI / 2, TAU * guide_progress - PI / 2, 72, light if guide_locked else AMBER, 6, true)
	for axis: Vector2 in [Vector2.RIGHT, Vector2.DOWN, Vector2.LEFT, Vector2.UP]:
		var outer := at + axis * (radius + 8)
		var inner := at + axis * (radius - 7)
		draw_line(inner, outer, ink, 6, true)
		draw_line(inner, outer, WHITE if guide_locked else light, 3, true)
	if guide_progress < 0:
		return # The reed pallet only requires a single pass.
	var label := "ALIGN" if not guide_locked else "HOLD %d%%" % floori(guide_progress * 100)
	var width := font.get_string_size(label, HORIZONTAL_ALIGNMENT_LEFT, -1, 17).x
	var left := at.x - width / 2
	var top := at.y - radius - 39
	if Rect2(left - 9, top, width + 18, 25).grow(29).has_point(cursor):
		top -= 52
	draw_rect(Rect2(left - 9, top, width + 18, 25), Color(ink, 0.92))
	_text(Vector2(left, top + 19), label, 17, light if guide_locked else WHITE)

func _contact_label(screen: Vector2, label: String, tint: Color, occupied: Array[Rect2], urgent := false, above := false) -> void:
	if not Rect2(Vector2.ZERO, size).has_point(screen):
		return
	var width := font.get_string_size(label, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x + 16
	var left := clampf(screen.x - width / 2, 8, size.x - width - 8)
	# Keep each label close to its contact. Drop low-priority tags if both
	# sides are already occupied by warnings, the gunsight or a wing light.
	var offsets := [Vector2(0, -50), Vector2(0, 26), Vector2(0, -78), Vector2(0, 54)]
	if above:
		offsets = [Vector2(0, -32), Vector2(0, -60), Vector2(0, -88)]
		tint = Color("#ffaeab")
	if urgent:
		# A brood warning or incoming strike can sit directly behind the guide.
		var margin := width / 2 + maxf(guide_radius + 28, 52)
		var y := -32 if above else -12
		offsets.append_array([Vector2(margin, y), Vector2(-margin, y)])
	for offset: Vector2 in offsets:
		var box := Rect2(Vector2(left, screen.y) + offset, Vector2(width, 24))
		if box.position.y < 100 or box.end.y > size.y - 180 or box.position.x < 8 or box.end.x > size.x - 8:
			continue
		var blocked := false
		for other in occupied:
			if box.intersects(other):
				blocked = true
				break
		if blocked:
			continue
		occupied.append(box.grow(3))
		draw_rect(box, Color("#06131edd"))
		draw_line(screen.clamp(box.position, box.end), screen, Color(tint, 0.55), 1, true)
		_text(box.position + Vector2(8, 18), label, 16, tint.lightened(0.16))
		return

func _draw_contact_labels() -> void:
	var occupied: Array[Rect2] = [
		Rect2(cursor - Vector2(26, 26), Vector2(52, 52)),
		Rect2(size.x / 2 - 270, 70, 540, 205), Rect2(size.x - 330, 125, 290, 172)
	]
	if not fork_notice.is_empty():
		occupied.append(Rect2(44, 125, 470, 76))
	for point in hoop_labels:
		# Leave the credit value and the top of the opening unobscured.
		occupied.append(Rect2(point - Vector2(62, 20), Vector2(124, 56)))
	if guide_radius > 0:
		var half := Vector2.ONE * guide_radius
		occupied.append(Rect2(guide_center - half, half * 2).grow(8).grow_side(SIDE_TOP, 92))
	if story_seconds > 0:
		occupied.append(Rect2(size.x * 0.19, size.y * 0.595, size.x * 0.62, 93))
	elif not radio_caption.is_empty():
		occupied.append(Rect2(size.x * 0.19, size.y * 0.27, size.x * 0.62, 93))
	for urgent in [true, false]:
		for contact in contacts:
			if contact.get("urgent", false) == urgent and not contact.get("label", "").is_empty():
				_contact_label(contact.get("label_screen", contact.screen), contact.label, contact.color, occupied, urgent, contact.has("label_screen"))
	for location in salvage_contacts:
		_contact_label(location, "SALVAGE CORE", CYAN, occupied)

func _draw() -> void:
	if flight == null or font == null:
		return
	var width: float = size.x
	var height: float = size.y
	draw_line(Vector2(44, 48), Vector2(88, 48), AMBER, 3.0, true)
	draw_line(Vector2(44, 48), Vector2(60, 78), AMBER, 3.0, true)
	draw_line(Vector2(88, 48), Vector2(60, 78), CYAN, 2.0, true)
	_text(Vector2(108, 72), "COSMIC CONFLICT", 30)
	_text(Vector2(108, 99), "ASTRA RESCUE COMMAND    /    %s" % ProjectSettings.get_setting("application/config/version"), 14, MUTED)
	var in_hangar_obs: bool = mode == "market" and station_tab == "hangar"
	if not in_hangar_obs:
		_text(Vector2(width - 300, 58), SectorCatalog.name_for(campaign.sector).to_upper() if campaign != null and not flight.training else "IGNIS PRIME", 23, SectorCatalog.ACCENTS[campaign.sector] if campaign != null else AMBER)
		_text(Vector2(width - 300, 85), "RESCUE BAND  /  SIGNAL COPIED" if not radio_caption.is_empty() else "LOCAL SIMULATION  //  NO UPLINK", 14, MUTED)
		draw_line(Vector2(44, 125), Vector2(width - 44, 125), Color("#33424c"), 1)
	if mode != "flight":
		if in_hangar_obs:
			_text(Vector2(44, height - 30), "ASTRA ORBITAL HANGAR  //  LIVE OBSERVATION  ·  MOVING CRANES, REPAIR ROBOTS & DOCKING TRAFFIC", 15, CYAN)
			if Time.get_ticks_msec() / 1000.0 < message_until and not message.is_empty():
				_text(Vector2(44, height - 58), message, 17, AMBER)
			return
		if mode in ["title", "credits"]:
			_text(Vector2(width - 530, height - 168), "ROOK / HANGAR 04", 28, CYAN)
			_text(Vector2(width - 530, height - 130), "EVACUATION WINDOW    /    0600", 16, MUTED)
		if mode != "market":
			_text(Vector2(110, height - 34), "SIX SECTORS / PLAYER BATTLESHIPS / LOCAL HALL OF FAME", 15, MUTED)
		return
	_draw_console()
	if story_seconds > 0:
		_draw_transmission(story_speaker, story_caption, false)
	elif not radio_caption.is_empty():
		_draw_transmission("INTERCEPT    /    " + radio_speaker.to_upper(), radio_caption, true)
	_draw_flight_readouts()
	var focused_module := ""
	var module_tint := WHITE
	var module_health := -1.0
	for contact in contacts:
		var screen: Vector2 = contact["screen"]
		var distance: float = contact["distance"]
		var tint: Color = contact["color"]
		if contact.has("focused_module"):
			focused_module = contact.focused_module
			module_tint = WHITE if contact.shielded else tint
			module_health = contact.get("module_health", -1.0)
		if not show_target_ranges:
			continue
		tint.a = 0.65
		if contact.get("boss_part", false):
			if contact["shielded"]:
				tint = Color(MUTED, 0.65)
			for i in range(3):
				var angle := i * TAU / 3.0 - PI / 2.0
				draw_arc(screen, 20, angle - 0.36, angle + 0.36, 10, tint, 1.5, true)
				var radial := Vector2.from_angle(angle)
				draw_line(screen + radial * 20, screen + radial * 25, tint, 1.5, true)
		else:
			draw_line(screen + Vector2(-22, -14), screen + Vector2(-22, -22), tint, 1.2)
			draw_line(screen + Vector2(-22, -22), screen + Vector2(-14, -22), tint, 1.2)
			draw_line(screen + Vector2(22, 14), screen + Vector2(22, 22), tint, 1.2)
			draw_line(screen + Vector2(22, 22), screen + Vector2(14, 22), tint, 1.2)
		_text(screen + Vector2(30, 5), "%03dm" % int(distance), 14, tint)
	for location in incoming:
		var marker: Vector2 = location.clamp(Vector2(35, 245), Vector2(width - 35, height - 200))
		draw_polyline(PackedVector2Array([marker + Vector2(0, -18), marker + Vector2(18, 0), marker + Vector2(0, 18), marker + Vector2(-18, 0), marker + Vector2(0, -18)]), VectorArt.HOSTILE, 1.5, true)
	for location in salvage_contacts:
		draw_arc(location, 15, 0, TAU, 24, CYAN, 1.5, true)
	_draw_contact_labels()
	if guide_radius > 0 and not autopilot:
		_draw_transfer()
	var center := Vector2(width * 0.5, height * 0.5)
	_draw_flight_path(center)
	draw_circle(center, 3, Color(CYAN, 0.25), false, 1, true)
	draw_line(center, cursor, Color(CYAN, 0.09), 1, true)
	var reticle_color: Color = AMBER if flight.hit_flash > 0.0 else CYAN
	draw_arc(cursor, 12, 0, TAU, 40, reticle_color, 1.5, true)
	if flight.heat > 2.0:
		var hot := VectorArt.HOSTILE if flight.heat >= 76.0 else AMBER
		draw_arc(cursor, 16.0, PI * 0.12, PI * (0.12 + 0.76 * flight.heat / 100.0), 24, hot, 2.0, true)
	for direction in [Vector2.LEFT, Vector2.RIGHT, Vector2.UP, Vector2.DOWN]:
		draw_line(cursor + direction * 17, cursor + direction * 27, reticle_color, 2, true)
	draw_circle(cursor, 1.8, WHITE)
	if release_fire_hint and not autopilot:
		var hint := "RELEASE AND PRESS FIRE"
		var span := font.get_string_size(hint, HORIZONTAL_ALIGNMENT_LEFT, -1, 19).x
		var left := clampf(cursor.x - span * 0.5, 16, width - span - 16)
		var top := cursor.y - 72 if cursor.y > 80 else cursor.y + 38
		draw_rect(Rect2(left - 10, top, span + 20, 34), Color("#06161ef2"))
		_text(Vector2(left, top + 24), hint, 19, AMBER)
	elif not focused_module.is_empty():
		var label_size := font.get_string_size(focused_module, HORIZONTAL_ALIGNMENT_LEFT, -1, 17)
		var at := Vector2(clampf(cursor.x - label_size.x * 0.5, 12, width - label_size.x - 12), clampf(cursor.y + 52, 25, height - 20))
		draw_rect(Rect2(at - Vector2(8, 20), Vector2(label_size.x + 16, 34 if module_health >= 0 else 26)), Color("#06131ee8"))
		_text(at, focused_module, 17, module_tint)
		if module_health >= 0:
			draw_rect(Rect2(at + Vector2(0, 5), Vector2(label_size.x, 4)), Color("#455460"))
			draw_rect(Rect2(at + Vector2(0, 5), Vector2(label_size.x * module_health, 4)), module_tint)
	if flight.hit_flash > 0.0:
		for side in [-1, 1]:
			draw_line(cursor + Vector2(side * 7, -7), cursor + Vector2(side * 3, -3), AMBER, 2)
			draw_line(cursor + Vector2(side * 7, 7), cursor + Vector2(side * 3, 3), AMBER, 2)
	if flight.damage_flash > 0.0:
		draw_rect(Rect2(5, 5, width - 10, height - 10), Color(1, 0.35, 0.16, flight.damage_flash), false, 9)
		var impact_width := font.get_string_size(flight.last_impact, HORIZONTAL_ALIGNMENT_LEFT, -1, 19).x
		var impact_at := Vector2(center.x - impact_width / 2, center.y + 79)
		if guide_radius > 0:
			impact_at.x = center.x - 185 - impact_width
		draw_string_outline(font, impact_at, flight.last_impact, HORIZONTAL_ALIGNMENT_LEFT, -1, 19, 5, Color("#10191f"))
		_text(impact_at, flight.last_impact, 19, AMBER)
	if Time.get_ticks_msec() / 1000.0 < message_until:
		_text(Vector2(center.x - 280, height - 250), message, 20, AMBER)
	if not OS.has_feature("android"):
		_text(Vector2(48, height - 24), "WASD  THRUST    B  ROLL    R  RADAR    RMB / ESC  FLIGHT CONTROLS", 14, MUTED)

func _draw_flight_readouts() -> void:
	# Keep the route choice separate from the job on the center display.
	if not fork_notice.is_empty() and not autopilot and not flight.training:
		var panel_width := font.get_multiline_string_size(fork_notice, HORIZONTAL_ALIGNMENT_LEFT, -1, 20).x + 32
		draw_rect(Rect2(44, 125, panel_width, 76), Color("#06161ede"))
		draw_line(Vector2(44, 125), Vector2(44, 201), AMBER, 2)
		draw_multiline_string(font, Vector2(60, 156), fork_notice, HORIZONTAL_ALIGNMENT_LEFT, -1, 20, -1, AMBER)
	var x := size.x - 310
	var show_score := not flight.training and campaign != null
	var panel_height := 132 if show_score else 76
	var belt := sensors.belt
	var show_hoops := show_score and not autopilot and is_instance_valid(belt) and campaign.phase == "asteroids"
	if show_hoops:
		panel_height += 38
	draw_rect(Rect2(x - 16, 125, 282, panel_height), Color("#06161ede"))
	draw_line(Vector2(size.x - 44, 125), Vector2(size.x - 44, 125 + panel_height), CYAN, 2)
	_text(Vector2(x, 156), "%02d  TARGETS DISABLED" % flight.destroyed, 20, CYAN)
	_text(Vector2(x, 184), "%02d%%  ACCURACY" % int(flight.accuracy()), 19, WHITE)
	if show_score:
		_text(Vector2(x, 212), "%d CR / STREAK %dX" % [campaign.credits, campaign.combo_multiplier()], 18, AMBER)
		_text(Vector2(x, 240), "SCORE %d%s" % [campaign.combat_score, " / ASSISTED" if campaign.assisted else ""], 17, WHITE)
	if show_hoops:
		draw_line(Vector2(x, 253), Vector2(x + 240, 253), Color(MUTED, 0.45))
		_text(Vector2(x, 279), "BELT HOOPS", 16, WHITE)
		for i in MissionWorld.BELT_HOOPS.size():
			var pos := Vector2(x + 148 + 38 * i, 273)
			var passed := i < belt.next_hoop
			var tint := MUTED if passed else CYAN
			if passed and belt.hoop_results[i]:
				draw_circle(pos, 7, Color("#83ffba"))
			elif passed:
				draw_line(pos - Vector2(6, 6), pos + Vector2(6, 6), tint, 2, true)
				draw_line(pos - Vector2(6, -6), pos + Vector2(6, -6), tint, 2, true)
			else:
				draw_arc(pos, 8, 0, TAU, 24, tint, 2, true)
