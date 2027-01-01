extends VBoxContainer
## Docked navigation, local trade, the cantina and the bulletin board. This
## view never mutates a pilot. Main commits a validated copy on every order.
signal command(action: String, argument: Variant, amount: int)
signal navigate(page: String)
signal navigated(tabs: HBoxContainer)
const Atlas := preload("res://scripts/star_atlas.gd")
const Voyage := preload("res://scripts/star_voyage.gd")
const Board := preload("res://scripts/bulletin_board.gd")
const Jobs := preload("res://scripts/cantina_jobs.gd")
const Chart := preload("res://scripts/star_chart.gd")
const Index := preload("res://scripts/system_index.gd")
const Console := preload("res://scripts/flight_console_theme.gd")
const Bar := preload("res://scripts/cantina_stage.gd")
const Audio := preload("res://scripts/cantina_audio.gd")
const Work := preload("res://scripts/station_work.gd")
const Preview := preload("res://scripts/market_preview.gd")
const SundayBooth := preload("res://scripts/sunday_booth.gd")
const INK := Color("#ebf5fa")
const SOFT := Color("#abc1cd")
const CYAN := Color("#8fe4f4")
const GOLD := Color("#ffc47e")
const GREEN := Color("#a7e0c3")
const ROSE := Color("#f3987d")
const LINE := Color("#304a5e")
const TRAVEL := {"chart":"Star chart", "system":"Local planets"}
const SHIP := {"services":"Service & fuel", "fleet":"Ships & fleet", "equipment":"Equipment", "weapons":"Weapons & ammo"}
const JOBS := {"cantina":"Cantina", "bbs":"Bulletin board", "navy":"Naval office", "work":"Station shifts", "sunday":"Sunday Pay"}
const PAGES := ["chart", "system", "exchange", "services", "equipment", "work", "cantina", "bbs", "navy", "sunday"]
const Sunday := Voyage.Sunday
const Line := Sunday.Line
const EQUIPMENT := {
	"drive": ["Hyperdrive", "Cross wider lanes. The drive license stays with you after ejection."],
	"autopilot": ["Autopilot", "Maintains cruise and assists steering when engaged."],
	"scanner": ["Police scanner", "Verifies local fugitives and collects legal bounties."],
	"scoops": ["Cargo scoops", "Recover intact freight and escape pods from intercepted ships."],
	"analyzer": ["Cloud analyzer", "Traces encrypted hyperspace wakes after a target departs."],
	"camera": ["Survey camera", "Capture classified imagery over military installations."],
	"cabin": ["Passenger cabin", "One berth per cabin. Spare cabins remain in your hangar."],
	"shield": ["Deflector", "Recharging shields. The second tier adds 25 shield."],
	"armor": ["Hull plating", "Adds 25 hull per tier."],
	"cooling": ["Cooling vents", "Reduces weapon heat by 18% per tier."],
	"tractor": ["Tractor beam", "Pull wreckage and mineral cores within 32 m into the hold."],
	"headlight": ["Forward headlight", "Lights dark sectors and space ahead."],
}
var pilot: CampaignState
var v: Voyage
var page := ""
var views := {}
var first_ship_tip := false
var _context := []
var good_selected := "grain"
var quantity := 1 # Zero selects the maximum for each side of the order.
var cancel_decision := Callable()
var selection := -1
var detail := "route"
var compare := -1
var contact := 0
var bar: Bar
var sound := Audio.new()
var _reply_text := ""
var conversation: Label
var patrons: HBoxContainer
var job_panel: VBoxContainer
var reduced_effects := false
var sunday_pay := true
var job_kind := "bulk"
var panel: VBoxContainer
var dock: VBoxContainer
var map: Chart
var status: Label
var face := Console.typeface(.48)
var error_text := ""
var posting := 0
var _introduce_post := false
var _viewing_rook := false
var _ship_frames: Dictionary[String, Rect2] = {}
var jukebox: Button
var booth: SundayBooth
var _booth_return: Array[Control] = []
var _dialogue_paused := false
var _review_slip := ""

func in_cantina() -> bool:
	return page in ["work", "cantina"] and Atlas.has_pub(v.system_id)

func now_playing(song: String) -> void:
	if is_instance_valid(jukebox):
		jukebox.visible = not song.is_empty()
		if jukebox.visible:
			var label := song + "    ·    Skip ›"
			if label != jukebox.text:
				jukebox.text = label
				jukebox.tooltip_text = "Playing %s. Click to change the music." % song

func _counter_controls(row: Control) -> void:
	jukebox = _button(row, "", _order("next_tune"), 365, 45)
	jukebox.name = "Jukebox"
	jukebox.hide()
	if sunday_pay and (page == "cantina" or v.system_id == Atlas.HOME):
		_button(row, "Sunday crew", _open_booth, 170, 50, "CommandKey").name = "SundayCrew"

func _open_booth() -> void:
	if is_instance_valid(booth) or not in_cantina() or not is_visible_in_tree():
		return
	# Keep the exact job, contact, counter rigs and any unconfirmed decision underneath.
	for child in get_children():
		if child is Control and child.visible:
			_booth_return.append(child)
			child.hide()
	sound.caption_only("")
	if bar.current >= 0:
		bar.actors[bar.current].listen()
		bar.speaking = 0.
	bar.process_mode = PROCESS_MODE_DISABLED
	booth = SundayBooth.new()
	add_child(booth)
	booth.closed.connect(_close_booth)
	booth.setup(pilot, sound, reduced_effects, bar.house.room)

func _close_booth(restore := true) -> void:
	if not is_instance_valid(booth):
		return
	sound.caption_only("")
	remove_child(booth)
	booth.queue_free()
	booth = null
	for child in _booth_return:
		child.show()
	_booth_return.clear()
	_pause_dialogue(_dialogue_paused)
	if restore:
		Console.restore_focus(self, "SundayCrew")

func setup(state: CampaignState, section := "chart") -> void:
	name = "PortConsole"
	add_child(sound)
	visibility_changed.connect(_update_audio)
	pilot = state
	v = state.voyage
	add_theme_constant_override("separation", 12)
	size_flags_vertical = Control.SIZE_EXPAND_FILL
	open(section)

func _clear(parent: Control) -> void:
	for child in parent.get_children():
		if child == sound:
			continue
		parent.remove_child(child)
		child.queue_free()

func _row(base: Control, gap := 10) -> HBoxContainer:
	var r := HBoxContainer.new()
	r.add_theme_constant_override("separation", gap)
	base.add_child(r)
	return r

func _stack(base: Control, gap := 8) -> VBoxContainer:
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", gap)
	col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	base.add_child(col)
	return col

func _well(base: Control, width := 0., gap := 10, padding := 16) -> VBoxContainer:
	var pane := PanelContainer.new()
	pane.add_theme_stylebox_override("panel", Console.well(Color("#08121e"), LINE, padding, padding))
	if width > 0:
		pane.custom_minimum_size.x = width
	else:
		pane.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	base.add_child(pane)
	return _stack(pane, gap)

func _label(base: Control, caption: String, px := 18, color := INK, width := 0.) -> Label:
	var l := Label.new()
	l.text = caption
	l.add_theme_color_override("font_color", color)
	l.add_theme_font_size_override("font_size", px)
	if px >= 23:
		l.add_theme_font_override("font", face)
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.custom_minimum_size.x = width
	base.add_child(l)
	return l

func _body(base: Control, content: String, ink := SOFT, px := 19) -> Label:
	var l := _label(base, content, px, ink)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	l.add_theme_constant_override("line_spacing", 3)
	return l

func _button(base: Control, caption: String, pressed: Callable, width := 0., height := 46., style := "") -> Button:
	var b := Button.new()
	b.text = caption
	b.custom_minimum_size = Vector2(width, height)
	b.add_theme_font_size_override("font_size", 17)
	if style == "SelectedKey":
		Console.select_key(b)
	elif not style.is_empty():
		b.theme_type_variation = style
	if width <= 0:
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.pressed.connect(func() -> void:
		if b.is_visible_in_tree() and not b.disabled:
			pressed.call())
	base.add_child(b)
	return b

func _order(action: String, arg: Variant = "", count := 0) -> Callable:
	return func() -> void: command.emit(action, arg, count)

func _rule(base: Control) -> void:
	var line := ColorRect.new()
	line.color = LINE
	line.custom_minimum_size.y = 1
	base.add_child(line)

func _grow(base: Control) -> void:
	var spacer := Control.new()
	spacer.size_flags_vertical = Control.SIZE_EXPAND_FILL
	base.add_child(spacer)

func _pair(base: Control, title: String, value: String, accent := INK) -> void:
	var row := _row(base)
	_label(row, title, 18, SOFT).size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_label(row, value, 18, accent)

func remember() -> void:
	if page.is_empty():
		return
	var view := {"context": _context, "selection": selection, "detail": detail,
		"compare": compare, "good": good_selected, "quantity": quantity, "kind": job_kind,
		"contact": contact, "posting": posting, "inspect": _viewing_rook}
	var search := find_child("FindSystem", true, false) as LineEdit
	if search != null:
		view.search = search.text
	if page == "system" and is_instance_valid(map):
		view.camera = [map.center, map.yaw, map.tilt, map.extent]
	views[page] = view

func _view_context() -> Array:
	return [v.system_id, v.orbit, v.mission_system(), v.mission_orbit(), v.waypoint]

func _share_destination(id: int) -> void:
	# Browsing is not a plot order. A new port or route restores normal guidance.
	views.destination = {"context": _context, "id": id}
	views.get("exchange" if page == "chart" else "chart", {}).erase("search")

func open(section: String, shift_kind := "") -> void:
	remember()
	if page == "work" and section == "cantina":
		_reply_text = ""
	page = section if v.work.registered else "work"
	_context = _view_context()
	var view: Dictionary = views.get(page, {})
	var same_route: bool = view.get("context") == _context
	var shared: Dictionary = views.get("destination", {})
	var target: int = shared.id if shared.get("context") == _context else -1
	detail = "route"
	error_text = ""
	if page == "work":
		sound.stop()
		posting = view.get("posting", 0 if v.work.registered else v.work.grade())
		if not shift_kind.is_empty():
			posting = maxi(0, Work.JOBS.find(shift_kind))
		_viewing_rook = not v.work.registered and posting == Work.JOBS.size() and view.get("inspect", false)
		_reply_text = ""
		_introduce_post = not v.work.registered and v.shift_count == 0 and view.is_empty()
	elif page in TRAVEL and same_route:
		selection = view.selection
		detail = view.detail
	elif page == "chart":
		selection = v.recommend()
		if selection < 0:
			selection = v.route_goal()
		elif selection == Atlas.HOME and v.jumps == 0 and v.mission_system() < 0:
			selection = Atlas.HOME - 1
	elif page == "system":
		selection = v.mission_orbit() if v.mission_orbit() >= 0 else v.orbit
	elif page == "exchange":
		compare = view.get("compare", -1) if same_route else -1
		if target >= 0 and target != v.system_id:
			compare = target
		good_selected = view.get("good", "grain") if same_route else (v.cargo.keys()[0] if not v.cargo.is_empty() else Voyage.producer(v.system_id))
		quantity = view.get("quantity", 1) if same_route else 1
	elif page == "cantina":
		contact = Jobs.KINDS.find(v.contract.kind) if not v.contract.is_empty() else view.get("contact", 0)
	elif page == "bbs" or page == "navy":
		job_kind = view.get("kind", "dispatch" if page == "navy" else "relay" if v.board.chapter < Board.Relay.STORY.size() else "bulk")
	var changed_target := page == "chart" and target >= 0 and target != selection
	if changed_target:
		selection = target
	elif page == "chart" and target < 0 and selection != v.system_id:
		_share_destination(selection)
	_render()
	if changed_target and map.center.distance_to(Atlas.position_of(selection)) > map.extent * .45:
		map.select(selection, true)
	if page == "system" and same_route and view.has("camera"):
		map.center = view.camera[0]
		map.yaw = view.camera[1]
		map.tilt = view.camera[2]
		map.extent = view.camera[3]
		map._refresh()
	if same_route and not view.get("search", "").is_empty():
		var search := find_child("FindSystem", true, false) as LineEdit
		if search != null:
			search.text = view.search
			search.text_changed.emit(search.text)
	if page == "cantina" and bar.opened and bar.current != contact:
		_greeting()

func refresh(state: CampaignState, error := "") -> void:
	if page == "sunday" and error.is_empty():
		_review_slip = ""
	var had_contract := not v.contract.is_empty()
	var promoted := state.voyage.work.grade() > v.work.grade()
	pilot = state
	v = pilot.voyage
	error_text = error
	if not v.work.registered:
		page = "work"
		if promoted:
			posting = v.work.grade()
			_introduce_post = true
	_context = _view_context()
	_render()
	if page == "cantina" and bar.opened:
		if not error.is_empty():
			_reply("reject", "refused")
		elif not v.contract.is_empty() and not had_contract:
			_reply("accept", "agreed")
		elif v.contract.is_empty() and had_contract:
			_reply("reject", "declined")

func _update_audio() -> void:
	if in_cantina() and is_visible_in_tree():
		sound.start(-20.0)
	else:
		sound.stop()

func _notification(what: int) -> void:
	if what in [NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_APPLICATION_PAUSED]:
		_pause_dialogue(true)
	elif what in [NOTIFICATION_APPLICATION_FOCUS_IN, NOTIFICATION_APPLICATION_RESUMED]:
		_pause_dialogue(false)

func _pause_dialogue(active: bool) -> void:
	_dialogue_paused = active
	if is_instance_valid(booth):
		booth.pause(active)
		return
	sound.pause(active)
	if is_instance_valid(bar):
		bar.process_mode = PROCESS_MODE_DISABLED if active else PROCESS_MODE_INHERIT

func _render() -> void:
	_close_booth(false)
	var focus := get_viewport().gui_get_focus_owner()
	var restore := Console.focus_key(focus) if focus and is_ancestor_of(focus) else ""
	cancel_decision = Callable()
	_update_audio()
	# Preserve the active skeletons when an order updates the ledger.
	if page in ["work", "cantina"] and is_instance_valid(bar) and bar.house.story == v.here().story \
			and bar.house.draw == v.cantina_draw and bar.house.station_key == v.station_cast_key() \
			and bar.opened == Atlas.has_pub(v.system_id) and not (page == "work" and _viewing_rook):
		bar.get_parent().remove_child(bar)
	else:
		bar = null
	_clear(self)
	map = null
	navigated.emit(_row(self) if v.work.registered else null)
	if page == "work":
		_work_board()
		Console.restore_focus(self, restore)
		return
	var content := _row(self, 14)
	content.size_flags_vertical = Control.SIZE_EXPAND_FILL
	match page:
		"chart", "system": _chart_view(content)
		"exchange": _exchange(content)
		"services": _services(content)
		"equipment": _equipment(content)
		"cantina": _cantina(content)
		"bbs", "navy": _bulletins(content)
		"sunday": _sunday_sheet(content)
	_rule(self)
	var bottom := _row(self, 18)
	bottom.custom_minimum_size.y = 57
	if first_ship_tip and page == "chart" and v.mission_system() < 0 and error_text.is_empty():
		var offer := sunday_pay and v.sunday == null
		status = _body(bottom, "Rill has a paying offer at Astra. Take her coin before you buy Grain." if offer else "Your Rook is ready. Meet clients in Jobs or buy grain in Trade and sell it at Caph.", GOLD, 19)
		if offer:
			_button(bottom, "Rill's offer", navigate.emit.bind("sunday"), 154)
		_button(bottom, "Compare prices", navigate.emit.bind("exchange"), 190)
		_button(bottom, "Show first route", func() -> void:
			detail = "route"
			_choose_on_map(Atlas.HOME - 1, true), 190)
		_button(bottom, "Dismiss", _order("dismiss_tip"), 120)
	else:
		_label(bottom, "COMMS" if error_text.is_empty() else "REFUSED", 16, CYAN if error_text.is_empty() else ROSE)
		status = _body(bottom, _message(), INK if error_text.is_empty() else ROSE, 18)
	Console.restore_focus(self, restore)

func _message() -> String:
	if not error_text.is_empty():
		return error_text
	if page == "sunday" and views.get("receipt_page") != page:
		return "Rill is hiring at Astra Station." if v.sunday == null else v.sunday.instruction(v)
	if views.get("receipt_page", page) == page and not v.message.is_empty():
		return v.message
	match page:
		"exchange": return "Select a commodity to buy or sell. Compare a destination before plotting your course."
		"cantina": return "Choose a patron to hear their offer. The bulletin board also lists local contracts."
		"bbs", "navy": return "You can hold one contract at a time. Deadlines pause while you browse."
	return ""

func _sunday_sheet(base: Control) -> void:
	var route := v.sunday
	if route != null and route.jo != null:
		_line_sheet(base, route)
		return
	if route != null and route.sol != null:
		_sol_sheet(base, route)
		return
	if route != null and route.nell != null:
		_nell_sheet(base, route)
		return
	var board := _well(base, 0, 14, 22)
	var info := _well(base, 662, 16, 22)
	var done := route.photos.size() if route else 0
	_label(board, "SUNDAY PAY    /    I    The orchard watch", 28, GOLD)
	_label(info, "Rill    /    Former Navy cook", 26, CYAN)
	var line := "Book all six kitchens. Every Sunday. For a year." if done == 6 else "Six kitchens. Six crews. I'd like to see them eat one meal while it's hot."
	_body(info, "“%s”" % line, INK, 22)
	_button(info, "Play message", func() -> void:
		var take := Audio.SundayTakes.recording(63 if done == 6 else 60, "Rill", line)
		if take == null:
			status.text = "Rill's recording is missing or invalid. Check the Sunday Pay voice pack."
			return
		sound._play(take, 0., 0.)).name = "RillMessage"
	_rule(info)
	if not route or not route.lesson_done:
		_label(board, "First run    /    Astra to Caph", 25, CYAN)
		_body(board, "You got the medicine lighter through. All six grafts are at Rill's orchard on Kharon. Now she needs the kitchen boats on call. Her first credit pays for space on a future flight, not for the Grain.", INK, 21)
		_rule(board)
		_pair(board, "Astra Station    /    Grain, 1 t", "%d CR to buy" % v.quote(Atlas.HOME, "grain", 1))
		_pair(board, "Caph    /    First port", "%d CR to sell" % v.quote(Sunday.CAPH, "grain", -1))
		_pair(board, "Direct jump    /    Astra to Caph", "%d fuel" % Atlas.fuel_for(Atlas.HOME, Sunday.CAPH))
		_body(board, "Prices are live. Buy the Grain after taking Rill's coin. Use Trade to buy and sell, and Travel to make the jump. This practice run is not one of the six photographs.")
		if route == null:
			var home := v.system_id == Atlas.HOME and v.orbit == 0
			_body(info, "Take Rill's 1 CR retainer to start." if home else "Return to Astra Station to take Rill's retainer.", GOLD)
			var accept := _button(info, "Take Rill's coin    /    +1 CR", _order("sunday", "retainer"), 0, 58, "CommandKey")
			accept.name = "RillRetainer"
			accept.disabled = not home
		else:
			_label(info, "Retainer paid    /    1 CR", 20, GREEN)
			_body(info, route.instruction(v), GOLD, 21)
	else:
		_label(board, "Kitchen photographs    /    %d of 6" % done, 21, CYAN)
		for sector: String in Sunday.LOADS:
			var row := _row(board, 16)
			var title := _stack(row, 4)
			_label(title, "%s    /    %s" % [SectorCatalog.name_for(sector), Bar.House.CAST[sector][0]], 22)
			var goods := PackedStringArray()
			for item: String in Sunday.LOADS[sector]:
				goods.append(Voyage.GOODS[item][0])
			_label(title, "1 t    /    " + " or ".join(goods), 18, ROSE if sector == "kharon" else SOFT)
			if sector in route.photos:
				var photo := TextureRect.new()
				photo.custom_minimum_size = Vector2(132, 54)
				photo.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
				photo.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
				photo.texture = load("res://assets/frontier/%s/room.webp" % sector)
				row.add_child(photo)
				_label(row, "Signed    /    %02d" % (route.photos.find(sector) + 1), 19, GREEN, 180)
			else:
				var chosen := sector == route.pin
				_button(row, "Release" if chosen else "Reserve 1 t", _order("sunday", "" if chosen else sector),
					180, 54, "SelectedKey" if chosen else "").name = "Kitchen_" + sector
			_rule(board)
		_body(board, "Kharon bans Firearms. Seizure is possible and selling there creates a warrant. Spore silk is legal. Changing or releasing a kitchen keeps your cargo but resets its flight and purchase evidence.", GOLD, 17)
		if not route.pin.is_empty():
			_label(info, SectorCatalog.name_for(route.pin), 24)
			_body(info, Sunday.BRIEFS[route.pin])
			_pair(info, "Reserved    /    1 t empty", "%d t usable" % v.free_hold(pilot.ship), GREEN)
			var id := route.target()
			if id != v.system_id and v.route_to(id) < 0:
				_body(info, "No route with this drive and current permits. Upgrade the drive or choose a nearer kitchen.", ROSE)
			if v.system_id == id and v.orbit == 0:
				_sunday_action(info)
		_body(info, route.instruction(v), GOLD, 20)
		if not route.watch_good.is_empty():
			_pair(info, "Orchard watch", Voyage.GOODS[route.watch_good][0], GREEN)
		if done == Sunday.LOADS.size():
			_rule(info)
			_body(info, "Nell Ardo wants to know why the kitchen crews lose time on the way home. Ilex-7 still has the original tickets.")
			_button(info, "Start Round II    /    Two Clocks", _order("sunday", "nell"), 0, 58, "CommandKey").name = "StartNell"
		if not v.contract.is_empty() or not v.board.active.is_empty():
			_body(info, "The mission diamond follows your signed contract until it closes.")
	_sunday_links(info)

func _sunday_links(info: Control) -> void:
	_grow(info)
	var links := _row(info)
	_button(links, "Trade", navigate.emit.bind("exchange"))
	_button(links, "Star chart", navigate.emit.bind("chart"))
	_button(links, "Local planets", navigate.emit.bind("system"))

func _show_slip(sector: String) -> void:
	_review_slip = sector
	_render()

func _nell_sheet(base: Control, route: Sunday) -> void:
	var watch := route.nell
	var board := _well(base, 0, 12, 22)
	var info := _well(base, 680, 12, 22)
	_label(board, "SUNDAY PAY    /    II    Two clocks", 28, GOLD)
	_label(board, "Ilex-7    /    %d of 6 time slips" % watch.slips.size(), 22, CYAN)
	for sector: String in Sunday.Watch.LOADS:
		var row := _row(board, 12)
		var title := _stack(row, 3)
		_label(title, "%s    /    %s" % [SectorCatalog.name_for(sector), Sunday.Watch.CALLS[sector][1]], 22)
		var slip := watch.slip(sector)
		var cargo: String = Voyage.GOODS[Sunday.Watch.LOADS[sector]][0]
		if not slip.is_empty():
			_label(title, "%s    /    %.1f s flown    /    %.1f s on payroll" % [cargo, (slip.arrival - slip.out) * .001, (slip.arrival - slip.combat_end) * .001], 18, GREEN)
			_button(row, "Review slip", _show_slip.bind(sector), 192, 54).name = "Slip_" + sector
		else:
			_label(title, "1 t    /    " + cargo, 18, SOFT)
			var active := route.pin == sector
			_button(row, "Release" if active else "Time this run", _order("sunday", "" if active else sector),
				192, 54, "SelectedKey" if active else "").name = "Time_" + sector
		_rule(board)
	_body(board, "Buy the listed tonne after selecting a run. Keep it aboard through docking. Switching runs keeps your cargo but resets the assignment. The sale is separate from Ilex's punch.", SOFT, 18)
	_label(info, "Nell Ardo    /    Night Line", 26, CYAN)
	var review := watch.slip(_review_slip)
	if review.is_empty() and route.pin.is_empty() and not watch.slips.is_empty():
		review = watch.slips.back()
	if not review.is_empty():
		_nell_receipt(info, review)
		if not _review_slip.is_empty():
			_button(info, "Back to current run", _show_slip.bind(""))
	else:
		_body(info, "Gant starts paying when the fighting stops. Ilex starts his clock when you take control. Bring back both readings. This isn't a race.", INK, 20)
		_rule(info)
		_pair(info, "Left or centre    /    Safe", "50 s at cruise", GREEN)
		_pair(info, "Right    /    Hazard shortcut", "40 s at cruise", GOLD)
		_body(info, "Fork to rejoin only. These are references, not deadlines. Miss a mark and the approach slows for a second pass.")
		if not route.pin.is_empty():
			_label(info, SectorCatalog.name_for(route.pin), 24)
			_body(info, Sunday.Watch.BRIEFS[route.pin], INK, 19)
			if v.system_id == route.target() and v.orbit == 0:
				_sunday_action(info)
			elif v.route_to(route.target()) < 0:
				_body(info, "No route with the current drive and permits.", ROSE)
		_body(info, route.instruction(v), GOLD)
	if watch.slips.size() == 6:
		_button(info, "Start Round III    /    The Last Tank", _order("sunday", "sol"), 0, 54, "CommandKey").name = "StartSol"
	if not v.contract.is_empty() or not v.board.active.is_empty():
		_body(info, "The mission diamond follows your signed contract until it closes.")
	var dispatch := _row(info)
	_button(dispatch, "Ilex-7's message", _play_ilex).name = "IlexMessage"
	_button(dispatch, "Voices: English" if watch.english else "Voices: local + subtitles", _order("sunday", "language")).name = "WatchLanguage"
	_sunday_links(info)

func _play_ilex() -> void:
	var line := "I punched the time she came in. And the time she left. What's in between, Nell?"
	status.text = "Ilex-7: " + line
	var take := Audio.SundayTakes.recording(65, "Ilex-7", line)
	if take == null:
		status.text += "   /   Recording unavailable."
		return
	sound._play(take, 0., 0.)

func _nell_receipt(info: Control, slip: Dictionary) -> void:
	_label(info, SectorCatalog.name_for(slip.sector) + "    /    Punched", 22, GREEN)
	_pair(info, "Ilex-7    /    All active flight", "%.1f s" % ((slip.arrival - slip.out) * .001), INK)
	_pair(info, "Gant    /    After combat", "%.1f s" % ((slip.arrival - slip.combat_end) * .001), SOFT)
	_pair(info, "Time missing from payroll", "%.1f s" % ((slip.combat_end - slip.out) * .001), GOLD)
	_rule(info)
	var lane := "Shortcut" if slip.shortcut else "Safe"
	var other := "Safe" if slip.shortcut else "Shortcut"
	_pair(info, lane + "    /    Measured fork to rejoin", "%.1f s" % ((slip.rejoin - slip.fork) * .001), GREEN)
	_pair(info, other + "    /    Cruise reference only", "%.1f s" % Sunday.Watch.reference_seconds(not slip.shortcut))
	_label(info, "Second approach included" if slip.passes == 3 else "First approach", 17, SOFT)
	var sale := "%d CR received" % slip.sale if slip.sale > 0 else "Offloaded elsewhere"
	if slip.slot >= 0:
		sale = "Aboard    /    Sell %d t here" % (slip.slot + 1) if v.here().story == slip.sector else "Aboard"
	_pair(info, Voyage.GOODS[Sunday.Watch.LOADS[slip.sector]][0] + "    /    Sale", sale)
	if slip.sector == "vespera":
		_body(info, "Crosswire's archive: 06:14 local. The film shows the public dial, not your elapsed flight time.")

func _sol_sheet(base: Control, route: Sunday) -> void:
	var ledger := route.sol
	var board := _well(base, 0, 12, 22)
	var info := _well(base, 695, 12, 22)
	_label(board, "SUNDAY PAY    /    III    The last tank", 28, GOLD)
	_label(board, "Kit Mercer    /    %d of 6 signed receipts" % ledger.receipts.size(), 22, CYAN)
	for sector: String in Sunday.Freight.LOADS:
		var row := _row(board, 12)
		var title := _stack(row, 4)
		_label(title, "%s    /    %s" % [SectorCatalog.name_for(sector), Bar.House.CAST[sector][2]], 22)
		var signed := ledger.receipt(sector)
		if signed.is_empty():
			var goods := PackedStringArray()
			for item: String in Sunday.Freight.LOADS[sector]:
				goods.append(Voyage.GOODS[item][0])
			_label(title, " or ".join(goods), 18, SOFT)
			var active := route.pin == sector
			_button(row, "Release" if active else "Take account", _order("sunday", "" if active else sector),
				186, 54, "SelectedKey" if active else "").name = "Freight_" + sector
		else:
			var net := Sunday.Freight.net(signed)
			_label(title, "%d t %s    /    %+d CR cash" % [signed.sold, Voyage.GOODS[signed.good][0], net], 18, GREEN if net >= 0 else ROSE)
			_button(row, "Review receipt", _show_slip.bind(sector), 186, 54).name = "Receipt_" + sector
		_rule(board)
	if ledger.receipts.size() == Sunday.Freight.LOADS.size():
		var balance := 0
		for record in ledger.receipts:
			balance += Sunday.Freight.net(record)
		_pair(board, "Six routes    /    Total cash result", "%+d CR" % balance, GREEN if balance >= 0 else ROSE)
		_body(board, "Gant listed Kit's ship on all six departures. Not one invoice paid for the time Ilex recorded.", SOFT, 18)
	else:
		_body(board, "Buy one order after choosing an account. Fly with the entire lot, then sell it at the first port. A loss counts. Switching accounts, losing cargo or selling the lot elsewhere cancels the proof, not the cost.", SOFT, 18)
	_label(info, "Sol Brega    /    Freight steward", 26, CYAN)
	_pair(info, "Windfall    /    Orchard watch", Voyage.GOODS[route.watch_good][0], SOFT)
	var review := ledger.receipt(_review_slip)
	if review.is_empty() and route.pin.is_empty() and not ledger.receipts.is_empty():
		review = ledger.receipts.back()
	if not review.is_empty():
		_sol_receipt(info, review)
		if not _review_slip.is_empty():
			_button(info, "Back to current account", _show_slip.bind(""))
	elif route.pin.is_empty():
		_body(info, "Sol: You choose the cargo. You pay for the fuel. Whatever's left belongs to you.", INK, 21)
		_body(info, "Worked example at 33 Ceti, not a live quote: one tonne earned 33 CR against 23 CR stock and 18 CR fuel. That's an 8 CR loss. Three tonnes on that tank earned 99 CR against 70 CR stock and 18 CR fuel: 11 CR profit.")
	else:
		_label(info, SectorCatalog.name_for(route.pin), 22)
		_body(info, Sunday.Freight.BRIEFS[route.pin], INK)
		if ledger.lot.is_empty():
			_sol_quotes(info, route)
		else:
			_sol_receipt(info, ledger.lot)
		if v.system_id == route.target() and v.orbit == 0:
			_sunday_action(info)
	if ledger.receipts.size() == 6:
		_button(info, "Start Round IV    /    The Return Trip", _order("sunday", "jo"), 0, 54, "CommandKey").name = "StartJo"
	elif _review_slip.is_empty():
		var cue := ledger.dispatch(v, route)
		_button(info, "Play dispatch    /    " + cue[1], _play_freight.bind(cue)).name = "FreightMessage"
	_body(info, route.instruction(v), GOLD, 18)
	_sunday_links(info)

func _play_freight(cue: Array) -> void:
	status.text = "%s: %s" % [cue[1], cue[2]]
	var take := Audio.SundayTakes.recording(cue[0], cue[1], cue[2])
	if take == null:
		status.text += "   /   Recording unavailable."
		return
	sound._play(take, 0., 0.)

func _sol_quotes(info: Control, route: Sunday) -> void:
	var destination := route.target()
	var item: String = Sunday.Freight.LOADS[route.pin].back()
	_rule(info)
	for amount in [1, 3]:
		var sale := v.quote(destination, item, -amount)
		_pair(info, "%d t %s    /    destination bid" % [amount, Voyage.GOODS[item][0]], "%d CR" % sale)
		if v.system_id != destination:
			_pair(info, "Local stock    /    before fuel", "%d CR" % v.quote(v.system_id, item, amount))
	if route.pin == "ignis":
		_button(info, "Plot Alcor    /    Relic supplier", _order("plot", Sunday.Freight.ALCOR))
	if route.pin == "cryo":
		_body(info, "Known suppliers: 1 t plus direct fuel at departure price. Excludes positioning.")
		var sources: Array[int] = []
		for id: int in v.visited:
			if id != destination and Atlas.distance(id, destination) <= v.jump_range() and v.board.has_permit(id):
				sources.append(id)
		sources.sort_custom(func(a: int, b: int) -> bool: return _freight_cost(a, destination, item) < _freight_cost(b, destination, item))
		for id in sources.slice(0, 2):
			_pair(info, Atlas.name_for(id), "%d CR incl. fuel" % _freight_cost(id, destination, item))
		if sources.size() < 2:
			_body(info, "Visit another supplier within jump range of Cryo to compare more offers.")

func _freight_cost(id: int, destination: int, good: String) -> int:
	return v.quote(id, good, 1) + Atlas.fuel_for(id, destination) * Voyage.fuel_price(id)

func _sol_receipt(info: Control, lot: Dictionary) -> void:
	var slip := v.sunday.nell.slip(lot.sector)
	_pair(info, SectorCatalog.name_for(lot.sector) + "    /    Unpaid time", "%.1f s" % ((slip.combat_end - slip.out) * .001), GOLD)
	_pair(info, "%s    /    %d t %s" % [Atlas.name_for(lot.source), lot.prices.size(), Voyage.GOODS[lot.good][0]],
		"%d CR paid" % Sunday.Freight.paid(lot))
	_pair(info, "Destination bid at purchase", "%d CR" % lot.estimate)
	_pair(info, "Sold    /    %d of %d t" % [lot.sold, lot.prices.size()], "%d CR received" % lot.proceeds)
	_pair(info, "Burned    /    %d fuel" % lot.fuel, "%d CR replacement estimate" % lot.replacement)
	_pair(info, "Fuel purchases    /    Paid repairs", "%d CR    /    %d CR" % [lot.pump, lot.repairs])
	var cash := Sunday.Freight.net(lot)
	_pair(info, "Kit Mercer    /    Cash since purchase", "%+d CR" % cash, GREEN if cash >= 0 else ROSE)
	_body(info, "Cash includes this lot's sales, purchase, fuel orders and repairs paid while carrying it. The fuel replacement estimate is not deducted again.", SOFT, 17)

func _dispatch(parent: Control, number: int, label: String) -> void:
	var line: Array = Line.RADIO[number]
	_button(parent, label, _play_freight.bind([number, line[0], line[1]]))

func _line_sheet(base: Control, route: Sunday) -> void:
	var line := route.jo
	var board := _well(base, 0, 10, 20)
	var info := _well(base, 696, 12, 22)
	_label(board, "SUNDAY PAY    /    IV    The return trip", 28, GOLD)
	_label(board, "%d / 6 crews on call    /    Supper out, one tonne back" % line.crews.size(), 21, CYAN)
	for sector: String in Line.LOADS:
		var row := _row(board, 14)
		var photo := TextureRect.new()
		photo.custom_minimum_size = Vector2(135, 60)
		photo.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		photo.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		photo.texture = load("res://assets/frontier/%s/room.webp" % sector)
		row.add_child(photo)
		var title := _stack(row, 4)
		_label(title, "%s    /    %s" % [SectorCatalog.name_for(sector), Line.CALLS[sector][1]], 22)
		_label(title, "Return pickup    /    1 t " + Voyage.GOODS[Line.LOADS[sector]][0], 18, SOFT)
		if sector in line.crews:
			_label(row, "On call    /    %02d" % (line.crews.find(sector) + 1), 19, GREEN, 186)
		elif line.locked():
			_label(row, "Rescue pending", 19, GOLD, 186)
		else:
			var active := route.pin == sector
			_button(row, "Release" if active else "Screen crew", _order("sunday", "" if active else sector),
				186, 54, "SelectedKey" if active else "").name = "Crew_" + sector
		_rule(board)
	_label(info, "Jo Sayer    /    Sunday Line", 26, CYAN)
	_body(info, route.instruction(v), INK, 20)
	if line.phase == Line.Phase.TRIALS:
		_body(board, "No cargo purchase or empty hold required. Report to the selected first port. Fly cover, clear both waves and hold the left rendezvous ring until the launch is safe.", SOFT, 18)
		_pair(info, "Advance per trial    /    paid at launch", "%d CR" % Line.ADVANCE, GOLD)
		if not route.pin.is_empty():
			var slip := route.nell.slip(route.pin)
			_pair(info, "Ilex-7    /    Unpaid time", "%.1f seconds" % ((slip.combat_end - slip.out) * .001))
			_pair(info, "Sol    /    Freight result", "%+d CR" % Sunday.Freight.net(route.sol.receipt(route.pin)))
			_pair(info, "Trial advance", "Already paid" if route.pin in line.advances else "On launch")
			if v.here().story == route.pin:
				_sunday_action(info)
			elif v.route_to(route.target()) < 0:
				_body(info, "No current route. Check your drive and permits.", ROSE)
		_dispatch(info, 71, "Play Jo's briefing")
		_dispatch(info, 9, "Play Mara Quill's escort recorder")
	elif line.locked():
		_pair(board, "Supper delivered    /    Return order unloaded", "JO    /    BAY FREE    /    1 t" if line.patient.is_empty() else "UNLOADED", CYAN)
		if line.phase == Line.Phase.UNLOADED:
			_body(info, "Two hunters are turning behind Gant's cutter. It's the same move they made on the original escort.")
			_button(info, "Answer distress call", _order("sunday", "signal"), 0, 58, "CommandKey").name = "AnswerSignal"
		elif line.phase == Line.Phase.CHOICE:
			_body(info, "Gant is in one escape pod. A gunship has Jo locked. Choose a role; neither option has a countdown.")
			var why := line.eligibility(v, pilot.ship)
			var pod := _button(info, "Take the pod    /    Kit scoops Gant", _order("sunday", "pod"), 0, 56, "CommandKey")
			pod.name = "TakePod"
			pod.disabled = not why.is_empty()
			if not why.is_empty():
				_body(info, why, GOLD)
			_button(info, "Take the guns    /    Cover Jo's pickup", _order("sunday", "guns"), 0, 56, "CommandKey").name = "TakeGuns"
			var lesson := Line.lesson(v.board)
			if lesson >= 0:
				_dispatch(info, 11 if lesson == 0 else 13, "Review Union escort drill" if lesson == 0 else "Review Vanguard photograph")
			else:
				_body(info, "Ilex-7 has marked the return lane. Watch the left rendezvous ring.")
		else:
			_button(info, "Open Trade    /    Clinic", navigate.emit.bind("exchange"), 0, 58, "CommandKey")
		_pair(info, "Crew safe", "CONFIRMED" if line.phase == Line.Phase.CLINIC else "PENDING", GREEN if line.phase == Line.Phase.CLINIC else GOLD)
		_pair(info, "Survivor at clinic", "PENDING", GOLD)
	else:
		_label(info, "RELIEF CAPTAIN    /    KIT MERCER", 21, GOLD)
		_pair(info, "Crew safe    /    Survivor at clinic", "CONFIRMED", GREEN)
		_pair(info, "Gant's pickup", line.statement.carrier)
		_pair(info, "Six advances already paid", "%d CR" % line.statement.fee)
		_pair(info, "Standby, Tuesday", "+1 CR", GREEN)
		_pair(info, "Paid watches completed", str(line.watches))
		if v.here().story in line.crews:
			var kind := line.watches % Line.WATCHES.size()
			var length: String = ["30 s + rejoin", "10 s + rejoin", "Two waves + rejoin"][kind]
			_body(info, "Next: %s    /    %s    /    %d CR on safe return" % [Line.WATCHES[kind], length, Line.WATCH_FEE])
			_button(info, "Start paid watch", _order("sunday", "watch"), 0, 54, "CommandKey").name = "PaidWatch"
		_dispatch(info, 72, "Play captain's confirmation")
	_sunday_links(info)

func _sunday_action(parent: Control) -> void:
	if v.sunday.jo != null:
		if v.sunday.locked():
			_button(parent, "Sunday Line    /    Rescue", navigate.emit.bind("sunday"))
		else:
			_button(parent, "Launch crew trial", _order("relief", v.sunday.pin), 0, 54, "CommandKey").name = "LaunchTrial"
		return
	if v.sunday.stage == Sunday.Stage.LOADED:
		var title := "Launch freight flight" if v.sunday.sol != null else "Launch timing run" if v.sunday.timing() else "Launch relief flight"
		_button(parent, title, _order("relief", v.sunday.pin), 0, 54, "CommandKey").name = "LaunchRelief"
	elif v.sunday.stage == Sunday.Stage.LANDED:
		_button(parent, "Open exchange", navigate.emit.bind("exchange"), 0, 54, "CommandKey")

func _chart_view(base: Control) -> void:
	var box := _stack(base)
	var top := _row(box, 6)
	if page == "system":
		var choice := OptionButton.new()
		choice.name = "ChartIndex"
		choice.custom_minimum_size.y = 42
		choice.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		for i in Atlas.planet_count(v.system_id):
			choice.add_item(Atlas.planet(v.system_id, i).name, i)
		choice.select(selection)
		choice.item_selected.connect(_choose_on_map.bind(true))
		top.add_child(choice)
	else:
		var choice := Index.new()
		choice.name = "ChartIndex"
		choice.setup(top, v, selection, true, pilot.cleared_sectors)
		choice.chosen.connect(_choose_on_map.bind(true))
	_button(top, "−", func() -> void: map.zoom(1.24), 50, 42)
	_button(top, "+", func() -> void: map.zoom(.80), 50, 42)
	_button(top, "Center view", func() -> void: map.reset_camera(), 136, 46)
	_button(top, "Select current system" if page == "chart" else "Select current orbit", _choose_on_map.bind(v.system_id if page == "chart" else v.orbit, true), 217, 46)
	var objective := v.mission_system() if page == "chart" else v.mission_orbit()
	if objective >= 0:
		var focus := _button(top, "Mission", _choose_on_map.bind(objective, true), 110, 42)
		focus.add_theme_color_override("font_color", Chart.MISSION)
	if page == "chart" and (v.waypoint >= 0 or v.recommend() != v.system_id):
		_button(top, "Next hop", _next_hop, 134, 42, "CommandKey")
	map = Chart.new()
	map.size_flags_vertical = Control.SIZE_EXPAND_FILL
	box.add_child(map)
	map.setup(pilot, page == "system", selection)
	map.selected.connect(_choose_on_map)
	panel = _well(base, 555, 10, 18)
	_details()

func _next_hop() -> void:
	var next := v.recommend()
	if next >= 0:
		_choose_on_map(next, true)
	else:
		var target := v.route_goal()
		var refusal := v.permit_error(target)
		if not refusal.is_empty():
			status.text = refusal
		elif Atlas.tier_between(v.system_id, target) > v.drive:
			status.text = "No route on this drive. Check Ship > Equipment for the next range upgrade."
		else:
			status.text = "No plotted route available. Choose a different waypoint."

func _unidentified_signal(id: int) -> String:
	return "Uncharted %04d    /    %.1f ly" % [id, Atlas.distance(v.system_id, id)]

func _choose_on_map(id: int, fit := false) -> void:
	selection = id
	if fit:
		map.reset_camera()
		if id != map.home and not map.local and Atlas.distance(map.home, id) > v.jump_range():
			map.select(id, true)
	map.select(id)
	var index: OptionButton = find_child("ChartIndex", true, false)
	if index is Index:
		_share_destination(id)
		index.show_contact(id, _unidentified_signal(id))
	else:
		index.select(id)
	_details()

func _show_detail(which: String) -> void:
	detail = which
	_details()
	Console.restore_focus(panel, "System_" + which)

func _details() -> void:
	_clear(panel)
	if page == "system":
		_planet()
		return
	var id := selection
	var current := id == v.system_id
	var known := v.known(id)
	var label := Atlas.name_for(id) if known else "Uncharted signal"
	_label(panel, "NAVIGATION     /     %04d" % id, 15, CYAN)
	_label(panel, label, 33, INK)
	var modes := _row(panel)
	for key in ["route", "intel"]:
		var b := _button(modes, "Route" if key == "route" else "Intel", _show_detail.bind(key), 0, 46, "SelectedKey" if key == detail else "")
		b.name = "System_" + key
	_rule(panel)
	if detail == "intel":
		_intel(id)
		return
	var d := Atlas.distance(v.system_id, id)
	_pair(panel, "Direct distance", "%.2f ly" % d)
	if not current:
		_pair(panel, "Fuel required", "%d units" % Atlas.fuel_for(v.system_id, id), GOLD)
	if current:
		_pair(panel, "Location", "Docked", GREEN)
	if v.sunday != null and not v.sunday.pin.is_empty() and id == v.sunday.target():
		var job := "Sunday Line" if v.sunday.jo != null else "Freight" if v.sunday.sol != null else "Timing run" if v.sunday.timing() else "Relief flight"
		_label(panel, "Sunday Pay    /    " + job, 23, GOLD)
		_body(panel, v.sunday.instruction(v), INK)
	elif known and id in Atlas.RESCUES:
		var sector: String = Atlas.RESCUES[id]
		_label(panel, "Rescue   /   %d CR" % pilot.rescue_pay(sector) if pilot.can_visit(sector) else "Cleared this tour", 23, GOLD)
		_body(panel, SectorCatalog.DISTRESS[sector], INK)
	elif not known:
		_body(panel, "No transmission on file. A visit will add the system to your chart.")
	elif v.briefed(id):
		_pair(panel, "Exports", Voyage.GOODS[Voyage.producer(id)][0], GREEN)
		_pair(panel, "Imports", Voyage.GOODS[Voyage.consumer(id)][0], GOLD)
		_pair(panel, "Fuel", "%d CR / unit" % Voyage.fuel_price(id))
	if map.mission >= 0:
		var target := Atlas.name_for(map.mission)
		var instruction := "Report back" if v.board.returning else "Mission"
		if map.mission == v.system_id:
			if v.mission_orbit() >= 0:
				target = Atlas.planet(v.system_id, v.mission_orbit()).name
			elif v.contract.get("kind") == "mining":
				target = "Asteroid belt"
			elif not v.board.active.is_empty():
				target = "Naval office" if v.board.active.fleet >= 0 else "Bulletin board"
		_pair(panel, instruction, target, Chart.MISSION)
	if v.waypoint >= 0 and v.waypoint != map.mission:
		_pair(panel, "Waypoint", Atlas.name_for(v.waypoint), CYAN)
	_grow(panel)
	if not current and d > v.jump_range():
		var required := Atlas.tier_between(v.system_id, id)
		if known and not v.board.has_permit(id):
			_body(panel, v.permit_error(id), GOLD)
		elif required > v.drive:
			_body(panel, "The route crosses a gap. Fit a class %d drive to cross it." % required, GOLD)
		elif known:
			var step := v.route_to(id)
			if step >= 0:
				_body(panel, "Plot to mark the route. Use Next hop to select the next jump.", CYAN)
		if known:
			_button(panel, "Plot route", _order("plot", id), 0, 55, "CommandKey")
		else:
			_body(panel, "Outside current jump range.", GOLD)
	elif not current:
		var refusal := v.jump_error(pilot, id)
		if not refusal.is_empty():
			_body(panel, refusal, GOLD)
		var jump := _button(panel, "Jump to %s   /   %d fuel" % [label, Atlas.fuel_for(v.system_id, id)], _order("jump", id), 0, 55, "CommandKey")
		jump.name = "EngageDrive"
		jump.disabled = not refusal.is_empty()
	else:
		_button(panel, "View local planets", navigate.emit.bind("system"), 0, 55, "CommandKey")
	var options := _row(panel)
	_button(options, "Trade & refuel", navigate.emit.bind("exchange"))
	if v.waypoint >= 0:
		_button(options, "Clear route", _order("plot", -1))

func _intel(id: int) -> void:
	if v.briefed(id):
		var flag := Atlas.faction(id)
		_pair(panel, "Allegiance", Atlas.FACTIONS[flag], Atlas.FLAGS[flag])
		_pair(panel, "Government", Atlas.law(id))
		_pair(panel, "Legal status", "Wanted" if v.wanted_here(id) else "Clean", ROSE if v.wanted_here(id) else GREEN)
		if flag != Atlas.NEUTRAL:
			_pair(panel, "Standing", "%+d" % v.reputation(id))
		_pair(panel, "Economy", "%s  /  %s" % [Atlas.economy(id), Atlas.climate(id)])
		_pair(panel, "Technology", "Level %d" % Atlas.tech(id))
		_pair(panel, "Produces", Voyage.GOODS[Voyage.producer(id)][0], GREEN)
		_pair(panel, "Consumes", Voyage.GOODS[Voyage.consumer(id)][0], GOLD)
		_pair(panel, "System", "%s   /   %d planets" % ["Binary" if Atlas.binary(id) else "Class " + Atlas.STARS[Atlas.star_type(id)], Atlas.planet_count(id)])
		var services := ["Exchange"]
		if Atlas.has_pub(id): services.append("Pub")
		if Atlas.has_belt(id): services.append("Mining")
		_pair(panel, "Services", "  /  ".join(services))
		var goods := PackedStringArray()
		for good in Voyage.RESTRICTED:
			if Voyage.banned(id, good): goods.append(Voyage.GOODS[good][0])
		if not goods.is_empty():
			_body(panel, "Banned goods    /    " + ", ".join(goods), SOFT, 17)
	if v.encounters.has(str(id)):
		_pair(panel, "Last contact", v.encounters[str(id)], GOLD)
	if not v.briefed(id) and not v.encounters.has(str(id)):
		_label(panel, "No field reports", 18, SOFT)

func _planet() -> void:
	var spec := Atlas.planet(v.system_id, selection)
	var is_here := v.orbit == selection
	var assigned := selection == v.mission_orbit()
	var orbit := "ORBIT   %02d   /   %02d" % [selection+1, Atlas.planet_count(v.system_id)]
	_label(panel, orbit + ("     ·     MISSION" if assigned else ""), 16, Chart.MISSION if assigned else CYAN)
	_label(panel, spec.name, 30, INK)
	_body(panel, spec.port, GOLD, 19)
	_rule(panel)
	_pair(panel, "Region", spec.type)
	_pair(panel, "Radius", "%d km" % spec.radius)
	_pair(panel, "Orbital distance", "%.2f AU" % spec.au)
	var stamped := int(v.visits.get(str(v.system_id), 0))
	_pair(panel, "Station", "Docked" if is_here else "Visited" if stamped & (1 << selection) else "Unvisited")
	var kitchen: bool = v.sunday != null and spec.story != "" and spec.story == v.sunday.pin
	if kitchen:
		var briefs := Line.BRIEFS if v.sunday.jo != null else Sunday.Freight.BRIEFS if v.sunday.sol != null else Sunday.Watch.BRIEFS if v.sunday.timing() else Sunday.BRIEFS
		_body(panel, briefs[spec.story], GOLD)
		_body(panel, v.sunday.instruction(v), INK)
	elif spec.story != "":
		_body(panel, SectorCatalog.DISTRESS[spec.story], GOLD)
		if pilot.can_visit(spec.story):
			_pair(panel, "On successful docking", "%d CR" % pilot.rescue_pay(spec.story), GOLD)
	elif spec.landable:
		_label(panel, "LANDING SITES", 16, CYAN)
		var survey := int(v.surveys.get(str(v.system_id * 10 + selection), 0))
		for site in 3:
			var site_name := Voyage.Sites.site_name(spec, site)
			if assigned and site == v.mission_site():
				_pair(panel, site_name, "Mission site", Chart.MISSION)
			else:
				_pair(panel, site_name, "Surveyed" if survey & (1 << site) else "Open")
	else:
		_body(panel, "Orbital berth only. No accessible landing pads.")
	_grow(panel)
	if not is_here:
		_button(panel, "Transfer to orbit", _order("visit", selection), 0, 54, "CommandKey")
	elif kitchen:
		_sunday_action(panel)
	elif spec.story != "":
		var permitted := pilot.can_visit(spec.story)
		var launch := _button(panel, "Launch rescue" if permitted else "Cleared this tour", _order("rescue", spec.story), 0, 54, "CommandKey")
		launch.disabled = not permitted
	elif spec.landable:
		_button(panel, "Launch to surface", _order("surface"), 0, 54, "CommandKey")
	if Atlas.has_belt(v.system_id):
		_button(panel, "Mine asteroid belt", _order("mining"))

const MARKET_SECTIONS := {
	"GENERAL GOODS": ["grain", "water", "alloy", "meds", "chips", "silk", "machinery", "liquor"],
	"SALVAGE & FREIGHT": ["scrap", "ore", "capsule", "freight"],
	"RESTRICTED GOODS": Voyage.RESTRICTED
}

func _select_good(good: String) -> void:
	good_selected = good
	quantity = 1
	_render()

func _set_quantity(index: int) -> void:
	quantity = index
	_render()

func _compare_to(id: int) -> void:
	compare = id
	_share_destination(id)
	_render()

func _exchange(base: Control) -> void:
	var shop := _well(base, 0, 2, 12)
	var filters := _row(shop, 14)
	_label(filters, "Trade", 26).size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_label(filters, "Compare sell prices at", 18, SOFT)
	var options := Index.new()
	options.name = "CompareBids"
	options.setup(filters, v, compare)
	if compare not in options.labels:
		compare = options.get_item_id(0) if options.item_count else -1
		if v.system_id == Atlas.HOME and Atlas.HOME - 1 in options.labels:
			compare = Atlas.HOME - 1
		else:
			for id: int in options.labels:
				if v.briefed(id):
					compare = id
					break
		options.show_contact(compare)
	options.chosen.connect(_compare_to)
	var reported := compare >= 0 and v.known(compare) and v.briefed(compare)
	var markets: Array[int] = []
	if reported:
		markets.append(compare)
	else:
		for id in v.visited + v.hints:
			if v.briefed(id):
				markets.append(id)
	var cols := _row(shop, 0)
	_label(cols, "    Commodity", 17, SOFT, 246)
	for field in ["Market", "Buy here", "Sell here", "In hold", "Paid / t", "Sell there" if reported else "Avg.", "Gain / t" if reported else "Est. / t"]:
		_cell(cols, field, SOFT, 17)
	for section: String in MARKET_SECTIONS:
		var divider := _row(shop, 12)
		_label(divider, "  " + section, 15, CYAN if section != "RESTRICTED GOODS" else GOLD)
		var line := ColorRect.new()
		line.color = LINE
		line.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		line.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		line.custom_minimum_size.y = 1
		divider.add_child(line)
		for good: String in MARKET_SECTIONS[section]:
			_line_item(shop, good, markets, reported)
	var right := _well(base, 555, 9)
	_order_ticket(right)
	_rule(right)
	_fuel(right)
	_rule(right)
	_cargo_summary(right)
	_grow(right)
	if not reported:
		_body(right, "Unknown market   ·   Average prices from %d known ports. Estimated gain excludes fuel." % markets.size(), GOLD, 17)
	else:
		if Voyage.banned(compare, good_selected):
			_body(right, "%s is banned at %s. Customs can confiscate it and selling there earns a warrant." % [Voyage.GOODS[good_selected][0], Atlas.name_for(compare)], ROSE, 17)
		else:
			_body(right, "Gain per tonne compares the sell price at %s with the local buy price, before fuel. Large orders move prices." % Atlas.name_for(compare), SOFT, 17)
	if compare >= 0 and v.known(compare):
		_button(right, "Plot course to %s" % Atlas.name_for(compare), _order("plot", compare))
	elif compare >= 0:
		_button(right, "View uncharted %04d on chart" % compare, func() -> void:
			_share_destination(compare)
			navigate.emit("chart"))

func _cell(row: Control, value: String, tint: Color, px := 18) -> Label:
	var cell := _label(row, value, px, tint)
	cell.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	cell.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	cell.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return cell

func _buy_limit(good: String) -> int:
	var limit := v.free_hold(pilot.ship)
	while limit > 0:
		var total := v.quote(v.system_id, good, limit)
		if total > 0 and total <= pilot.credits:
			return limit
		limit -= 1
	return 0

func _order_ticket(base: Control) -> void:
	var good := good_selected
	var limit := _buy_limit(good)
	var held := int(v.cargo.get(good, 0)) if v.quote(v.system_id, good, -1) else 0
	var head := _row(base)
	_label(head, Voyage.GOODS[good][0], 24, CYAN).size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_label(head, "%d CR" % pilot.credits, 22, GOLD)
	if Voyage.banned(v.system_id, good):
		_body(base, "Banned here. Selling to the fence puts a warrant on your record.", ROSE, 17)
	elif good == "capsule" and held:
		_body(base, "Releasing a pilot is legal. Ransom or trafficking earns a warrant.", GOLD, 17)
		var crew := _row(base)
		_button(crew, "Release to clinic", _order("pod", "release"))
		if not Voyage.banned(v.system_id, "slaves"):
			_button(crew, "Sell to slavers    /    %d CR" % v.quote(v.system_id, "slaves", -1), _order("pod", "sell"))
	elif good == "scrap":
		_body(base, "Buy scrap or salvage it in flight. A typical yard pays 100 CR per tonne.", SOFT, 17)
	else:
		_body(base, "Select a row, set the tonnes and confirm the total below. Prices are in CR per tonne.", SOFT, 17)
	var max_order := maxi(limit, held)
	# Keep both sides and the fuel controls stationary as the hold fills.
	var ticket := _stack(base, 8)
	ticket.custom_minimum_size.y = 158
	if not max_order:
		var reason := "No units to sell. Not for sale here."
		if good == "ore":
			reason = "Mine iridium in an asteroid belt, then sell it here."
		elif good == "capsule":
			reason = "Recover an escape pod to help its pilot here."
		elif good == "freight":
			reason = "Sealed freight belongs to the client."
		elif v.quote(v.system_id, good, 1):
			reason = "No unreserved space." if v.free_hold(pilot.ship) <= 0 else "Not enough credits to buy one tonne."
		_body(ticket, reason, GOLD)
		return
	quantity = clampi(quantity, 0, max_order)
	var row := _row(ticket)
	_label(row, "Quantity (tonnes)", 18, SOFT)
	var picker := OptionButton.new()
	picker.name = "TradeQuantity"
	picker.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	picker.custom_minimum_size.y = 46
	picker.add_item("Maximum available")
	for n in range(1, max_order + 1):
		picker.add_item(str(n))
	picker.select(quantity)
	picker.item_selected.connect(_set_quantity)
	row.add_child(picker)
	for side: int in [1, -1]:
		var available := limit if side > 0 else held
		var line := _row(ticket)
		line.custom_minimum_size.y = 48
		if not available:
			var hint := "None in hold"
			if side > 0:
				hint = "Not sold here"
				if v.quote(v.system_id, good, 1):
					hint = "No unreserved space" if v.free_hold(pilot.ship) <= 0 else "Not enough credits"
			_label(line, hint, 17, SOFT)
			continue
		var verb := "Buy" if side > 0 else "Ransom" if good == "capsule" else "Sell"
		var amount := quantity if quantity else available
		if amount <= available:
			var total := v.quote(v.system_id, good, amount * side)
			_button(line, "%s %d t / %d CR" % [verb, amount, total], _order("trade", good, amount * side), 0, 48, "CommandKey").name = verb + "Order"
		else:
			_label(line, "%s limit: %d t" % [verb, available], 17, GOLD)

func _line_item(shop: Control, good: String, markets: Array[int], reported: bool) -> void:
	var ask := v.quote(v.system_id, good, 1)
	var bid := v.quote(v.system_id, good, -1)
	var total_bids := 0
	for id in markets:
		total_bids += v.quote(id, good, -1)
	var away := roundi(float(total_bids) / markets.size()) if not markets.is_empty() else 0
	var held := int(v.cargo.get(good, 0))
	var supply := "Banned" if Voyage.banned(v.system_id, good) else "Export" if good == Voyage.producer(v.system_id) else "Demand" if good == Voyage.consumer(v.system_id) else "Client" if good == "freight" else "—"
	var selected := good == good_selected
	var key := _button(shop, Voyage.GOODS[good][0], _select_good.bind(good), 0, 34)
	key.name = "Good_" + good
	key.alignment = HORIZONTAL_ALIGNMENT_LEFT
	key.size_flags_vertical = Control.SIZE_EXPAND_FILL
	key.add_theme_color_override("font_color", CYAN if selected else INK)
	for style: String in ["normal", "hover", "pressed"]:
		var fill := Color("#13455a") if selected else Color("#183146") if style != "normal" else Color("#0f202f") if shop.get_child_count() % 2 else Color("#0b1927")
		var box := StyleBoxFlat.new()
		box.bg_color = fill
		box.content_margin_left = 16
		box.border_width_left = 4 if selected else 0
		box.border_color = CYAN
		key.add_theme_stylebox_override(style, box)
	var item := _row(key, 0)
	item.mouse_filter = Control.MOUSE_FILTER_IGNORE
	item.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	item.offset_left = 246
	_cell(item, supply, ROSE if supply == "Banned" else GOLD if supply == "Demand" else GREEN if supply == "Export" else SOFT, 16)
	_cell(item, str(ask) if ask else "—", INK if ask else SOFT)
	_cell(item, str(bid) if bid else "—", INK if bid else SOFT)
	_cell(item, "%d t" % held if held else "—", GOLD if held else SOFT)
	var cost := 0
	var paid := PackedStringArray()
	for price: int in v.cargo_prices.get(good, []):
		if price > 0:
			cost += price
			paid.append(str(price))
	_cell(item, "—" if paid.is_empty() else "%.2f" % (float(cost) / paid.size()), GOLD if cost else SOFT, 17)
	if cost:
		key.tooltip_text = "Paid per tonne, oldest first (CR)  " + ", ".join(paid)
	var risky := reported and Voyage.banned(compare, good)
	_cell(item, str(away) if away else "—", ROSE if risky else SOFT).name = "Bid_" + good
	var margin := away - ask
	_cell(item, "%+d" % margin if ask and away else "—", ROSE if risky else GREEN if ask and margin > 0 else SOFT)

func _fuel(base: Control) -> void:
	var price := Voyage.fuel_price(v.system_id)
	var tank := v.tank_capacity(pilot.ship)
	_label(base, "Hyperspace fuel", 24)
	_pair(base, "%d CR / unit" % price, "%d  /  %d" % [v.fuel, tank], CYAN)
	var bar := ProgressBar.new()
	bar.show_percentage = false
	bar.max_value = tank
	bar.value = v.fuel
	bar.custom_minimum_size.y = 12
	bar.add_theme_stylebox_override("background", Console.well(Color("#162b3e"), LINE))
	bar.add_theme_stylebox_override("fill", Console.well(Color("#68c3d2"), CYAN))
	base.add_child(bar)
	var row := _row(base, 6)
	var fill := mini(tank - v.fuel, pilot.credits / price)
	if fill <= 0:
		_label(row, "Tank full" if v.fuel == tank else "Not enough credits for fuel", 18, GOLD)
	for n: int in [1, 5, fill]:
		if n <= 0 or n > fill or row.has_node("Fuel%d" % n):
			continue
		var title := "Buy %d fuel" % n if n in [1, 5] else "%s +%d" % ["Fill" if v.fuel + n == tank else "Max", n]
		_button(row, "%s / %d CR" % [title, n * price], _order("fuel", n), 0, 50, "CommandKey").name = "Fuel%d" % n
	if v.stored_fuel:
		_body(base, "%d units stored for hull changes." % v.stored_fuel, SOFT, 17)

func _cargo_summary(base: Control) -> void:
	_pair(base, "Cargo hold", "%d / %d t" % [v.hold_used(), v.capacity(pilot.ship)], GOLD)
	var clinic := v.sunday != null and v.sunday.jo != null and v.sunday.jo.phase == Line.Phase.CLINIC
	if clinic:
		_button(base, "Release Gant to clinic", _order("sunday", "clinic"), 0, 52, "CommandKey").name = "ReleaseGant"
	elif v.sunday != null and v.sunday.reserved():
		_label(base, "1 t reserved for Rill    /    %d t usable" % v.free_hold(pilot.ship), 17, INK)
	var rows := PackedStringArray()
	if clinic and v.sunday.jo.patient == "Kit":
		rows.append("1 t   Gant / clinic only")
	for good in v.cargo:
		rows.append("%d t   %s" % [int(v.cargo[good]), Voyage.GOODS[good][0]])
	_body(base, "Empty" if rows.is_empty() else "     ·     ".join(rows), INK, 17)

func _equipment(base: Control) -> void:
	var systems := _well(base, 0, 10)
	var fittings := _well(base, 0, 10)
	_label(systems, "Flight systems", 26)
	_label(fittings, "Protection & utilities", 26)
	var levels := {"shield":pilot.shield_level, "armor":pilot.hull_armor_level, "cooling":pilot.heat_sink_level}
	for item: String in EQUIPMENT:
		var bay := fittings if item in levels or item in ["tractor", "headlight"] else systems
		var line := _row(bay, 13)
		var text := _stack(line, 2)
		var title: String = EQUIPMENT[item][0]
		var note: String = EQUIPMENT[item][1]
		var installed := false
		if item == "drive":
			title += "    /    Class %d" % v.drive
			installed = v.drive == 3
			if not installed:
				title += "   →   %.1f ly" % Atlas.RANGES[v.drive + 1]
				var requires := pilot.drive_requirement()
				if requires: note = requires
		elif item == "cabin":
			title += "    /    %d of %d" % [v.cabins, v.cabin_limit(pilot.ship)]
			if v.stored_cabins:
				title += "    ·    %d stored" % v.stored_cabins
			installed = v.cabins == v.cabin_limit(pilot.ship)
		elif item in levels:
			title += "    /    Tier %d of 2" % levels[item]
			installed = levels[item] == 2
		elif item in ["autopilot", "tractor", "headlight"]:
			installed = pilot.get(item)
		else:
			installed = bool(v.get(item))
		_label(text, title, 20, CYAN if installed else INK)
		_body(text, note, SOFT, 17)
		var caption := "Installed" if installed else "Fit %s / %d CR" % [EQUIPMENT[item][0], pilot.price(item)]
		if item == "cabin" and v.cabin_limit(pilot.ship) == 0:
			caption = "No berths"
		var key := _button(line, caption, _order("buy", item), 310, 65, "CommandKey")
		key.name = "Fit_" + item
		key.disabled = installed or pilot.credits < pilot.price(item) or (item == "drive" and not pilot.drive_requirement().is_empty())
		_rule(bay)
	_grow(fittings)
	_body(fittings, "Installed systems transfer when you switch ships.", CYAN)
	_button(fittings, "Weapons & ammunition", navigate.emit.bind("weapons"))

func focus_service(shortcut: String) -> void:
	Console.restore_focus(self, "Fuel1" if shortcut == "fuel" else "PatchHull")

func _services(base: Control) -> void:
	var bay := _well(base, 0, 12, 24)
	_label(bay, CampaignState.SHIPS[pilot.ship].name, 32)
	_pair(bay, "Hull integrity", "%.1f / %d" % [pilot.hull, pilot.hull_capacity()], GOLD)
	_body(bay, "Hull work costs %d CR per point, rounded up. Upgrades transfer; damage stays with the hull." % CampaignState.REPAIR_RATE)
	var damage := maxf(0., pilot.hull_capacity() - pilot.hull)
	if not damage:
		_label(bay, "Hull fully repaired", 21, GREEN)
	for service in ["patch", "repair"]:
		var cost := pilot.price(service)
		if not cost or (service == "patch" and damage <= 5):
			continue
		var label := "Patch +5 hull" if service == "patch" else "Repair to %d hull" % pilot.hull_capacity()
		var b := _button(bay, "%s   /   %d CR" % [label, cost], _order("buy", service), 0, 58, "CommandKey")
		b.name = "PatchHull" if service == "patch" or damage <= 5 else "RepairHull"
		b.disabled = pilot.credits < cost
	_rule(bay)
	_pair(bay, "Outstanding warrants", str(v.wanted), ROSE if v.wanted else GREEN)
	if v.wanted:
		_button(bay, "Settle fines    /    %d CR" % pilot.price("amnesty"), _order("buy", "amnesty")).disabled = pilot.credits < pilot.price("amnesty")
	var preview := Preview.new()
	preview.size_flags_vertical = Control.SIZE_EXPAND_FILL
	bay.add_child(preview)
	preview.exhibit(pilot.ship, pilot.primary_level, _ship_frames, damage / pilot.hull_capacity())
	_button(bay, "Manage parked ships", navigate.emit.bind("fleet"))
	var right := _well(base, 0, 18, 28)
	_fuel(right)
	_rule(right)
	_pair(right, "External fuel pods", "%d / %d" % [v.fuel_pods, Voyage.MAX_PODS], GOLD)
	var pods := _button(right, "Fit pod  /  +%d capacity  /  %d CR" % [Voyage.POD_SIZE, pilot.price("fuel_pod")], _order("buy", "fuel_pod"))
	pods.disabled = v.fuel_pods >= Voyage.MAX_PODS or pilot.credits < pilot.price("fuel_pod")
	_grow(right)
	_button(right, "Fit a drive, deflector or other equipment", navigate.emit.bind("equipment"))

func _talk(i: int, inspect_prop := false) -> void:
	contact = i
	cancel_decision = Callable()
	for n in patrons.get_child_count():
		patrons.get_child(n).theme_type_variation = "SelectedKey" if bar.house.seating[n] == i else ""
	if page == "work":
		if i == bar.house.android_slot and inspect_prop:
			_reply("inspect", "inspect")
		else:
			_reply("explain" if inspect_prop else "greet", Work.BRIEFINGS[v.work.grade()] if not v.work.registered else "server")
		return
	_clear(job_panel)
	_cantina_job(job_panel, true)
	if inspect_prop and (i == bar.house.android_slot or (v.contract.is_empty() and v.board.active.is_empty() and not Jobs.offer(v.system_id, v.jobs_done, Jobs.KINDS[i]).is_empty())):
		_reply("inspect", "inspect")
	else:
		_greeting()

func _greeting() -> void:
	if v.contract.get("kind") == Jobs.KINDS[contact]:
		_reply("explain", "reminder")
	elif not v.contract.is_empty() or not v.board.active.is_empty():
		_reply("reject", "busy")
	else:
		_reply("greet", "greet")

func _reply(gesture: String, event: String) -> void:
	var id := Audio.recording(event, contact)
	var length: float
	if v.work.grounded and id in Audio.REPAIR_LINES and bar.house.story.is_empty():
		length = sound.say_repair(id, Jobs.VOICE_CREDITS[contact])
	else:
		length = sound.say(event, contact, 0., 0., bar.house.voice_bank(contact))
	_reply_text = sound.last_caption
	conversation.text = "“%s”" % _reply_text
	bar.converse(contact, gesture, length, _reply_text, sound.last_mouth, sound.last_shape)

func _cantina(base: Control) -> void:
	var pub := Atlas.has_pub(v.system_id)
	var story: String = v.here().story
	var clients := _well(base, 0, 9, 14)
	var title := _row(clients)
	_label(title, Bar.House.TITLES[story] if pub else "Service entrance", 27, INK).size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if pub:
		_counter_controls(title)
	_label(title, "CANTINA    /    PORT %04d" % v.system_id if pub else "KITCHEN ONLY", 16, GOLD)
	var entering := not is_instance_valid(bar)
	if entering:
		bar = Bar.new()
	clients.add_child(bar)
	if entering:
		bar.setup(pub, reduced_effects, story, v.cantina_draw, v.station_cast_key())
		bar.chosen.connect(_talk)
	if pub:
		patrons = _row(clients, 8)
		for i: int in bar.house.seating:
			var patron := _button(patrons, bar.house.names[i], _talk.bind(i))
			patron.theme_type_variation = "SelectedKey" if contact == i else ""
		conversation = _body(clients, "“%s”" % _reply_text, INK, 20)
		conversation.custom_minimum_size.y = 75
		if entering or _reply_text.is_empty():
			_greeting()
	else:
		_body(clients, "The public bar is closed. Check the bulletin board for local contracts.", INK)
	job_panel = _well(base, 545, 10)
	_cantina_job(job_panel, pub)

func cancel_detail() -> bool:
	if is_instance_valid(booth):
		booth.back()
		return true
	if cancel_decision.is_valid():
		cancel_decision.call()
		return true
	if page == "chart" and detail == "intel":
		_show_detail("route")
		return true
	if page == "work" and _viewing_rook:
		_choose_work(posting)
		return true
	return false

func _abandon(slot: VBoxContainer, asking := false) -> void:
	if not slot.is_visible_in_tree():
		return
	var returning := slot.get_child_count() > 0
	_clear(slot)
	cancel_decision = Callable()
	if not asking:
		var abandon := _button(slot, "Abandon contract", _abandon.bind(slot, true))
		if returning:
			abandon.grab_focus()
		return
	var posting := not v.board.active.is_empty()
	var job := v.board.active if posting else v.contract
	var source := int(job.source)
	var effects := PackedStringArray(["Forfeit the %d CR reward." % job.pay])
	if posting:
		effects.append("Counts as a failed posting.")
	if Atlas.faction(source) != Atlas.NEUTRAL and v.reputation(source) > -10:
		effects.append("Lose 1 standing with %s." % Atlas.FACTIONS[Atlas.faction(source)])
	if v.cargo.has("freight"):
		effects.append("Return %d t of sealed freight." % v.cargo.freight)
	if v.waypoint == v.mission_system():
		effects.append("Clear the matching waypoint.")
	_body(slot, "Abandon contract? " + " ".join(effects), GOLD, 18)
	var row := _row(slot)
	cancel_decision = _abandon.bind(slot)
	_button(row, "Keep contract", cancel_decision, 0, 50, "CommandKey").grab_focus()
	_button(row, "Confirm abandonment", func() -> void:
		if row.is_visible_in_tree() and job == (v.board.active if posting else v.contract):
			row.hide()
			cancel_decision = Callable()
			command.emit("abandon", "", 0))

func _cantina_job(side: VBoxContainer, pub: bool) -> void:
	if not v.contract.is_empty():
		var owner := Jobs.KINDS.find(v.contract.kind)
		_label(side, Jobs.TITLES[owner], 23, CYAN)
		_pair(side, Jobs.ROLES[owner], Atlas.name_for(v.contract.source))
		_body(side, Jobs.instructions(v.contract), INK)
		_pair(side, "On completion", "%d CR" % v.contract.pay, GOLD)
		if v.mission_orbit() >= 0:
			_button(side, "View landing zone", _order("target_planet", v.mission_orbit()))
		elif v.contract.target == v.system_id and v.contract.kind == "mining":
			_button(side, "View local belt", navigate.emit.bind("system"))
		else:
			_button(side, "Show route", _order("plot", v.contract.target))
		_abandon(_stack(side))
	elif not v.board.active.is_empty():
		_body(side, v.board.describe(v.board.active), INK)
		_button(side, "View active contract", navigate.emit.bind("bbs"))
	elif pub:
		var job := Jobs.offer(v.system_id, v.jobs_done, Jobs.KINDS[contact])
		_label(side, Jobs.ROLES[contact].to_upper(), 16, CYAN)
		_label(side, Jobs.TITLES[contact], 27)
		if not job.is_empty():
			_body(side, Jobs.instructions(job), INK)
			_pair(side, "On completion", "%d CR" % job.pay, GOLD)
			_body(side, "Includes coordinates for another system.", CYAN, 17)
			var questions := _row(side)
			_button(questions, "Ask for details", _reply.bind("explain", "details"))
			_button(questions, "Pass", _reply.bind("reject", "declined"), 127)
			_button(side, "Take the job", _order("accept", job.kind), 0, 49, "CommandKey")
		else:
			_body(side, "No leads in this region.")
	if pub and contact == bar.house.android_slot:
		var token := _row(side)
		_button(token, "Inspect token", _reply.bind("inspect", "inspect"))
		_button(token, "Last train", _reply.bind("explain", "train"))
	_grow(side)
	_rule(side)
	if v.board.active.is_empty() and v.contract.is_empty() and v.board.chapter < Board.Relay.STORY.size():
		_label(side, "THE LONG SIGNAL    /    %d OF %d" % [v.board.chapter + 1, Board.Relay.STORY.size()], 16, CYAN)
		_button(side, "View quest    ·    " + Board.Relay.STORY[v.board.chapter][0], func() -> void:
			views["bbs"] = {"kind": "relay"}
			navigate.emit("bbs")).name = "ViewQuest"
	else:
		_button(side, "Bulletin board", navigate.emit.bind("bbs"))

const BRIEF := [
	"Pick up a dirty plate on the left. Scrub the food, lift between stains, then stack it on the right.",
	"Follow the map to collect orders. Serve the guests and take the empties to the return hatch.",
	"Sweep three bays. Hold the scrubber on the stains, release to cool down and watch the freight lanes.",
	"Steer the crane over each marked crate. Let the hook settle, lift and lower it on the matching berth.",
	"Replace the fused starboard mount and restore all 12 hull points. Flight clearance includes 20 units of fuel in your 42-unit tank."
]
const PAY := ["2 CR per plate", "1 CR to serve, 1 CR to clear", "3 CR per bay", "6 CR per load"]
const PROMOTION := ["Stack at least two plates", "Clear at least two tables", "Clean at least two bays", "Secure at least two loads"]

func _choose_work(i: int, inspect := false) -> void:
	posting = i
	_viewing_rook = inspect
	if inspect:
		sound.stop()
	_render()

func _work_board() -> void:
	var career := v.work
	var price := pilot.price(career.clearance_item())
	var head := _row(self, 16)
	_label(head, "ASTRA STATION" if not career.registered else v.here().port.to_upper(), 19, CYAN)
	_label(head, " / ", 22, LINE)
	_label(head, "Station work", 32).size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_label(head, career.title(), 23)
	if not career.registered:
		var goal_text := "Grounded Rook: %d/%d REP   /   %d/%d CR to repair" if career.grounded else "First ship: %d/%d REP to unlock   /   %d/%d CR to buy"
		_label(head, goal_text % [career.reputation, Work.SIGNATURE, pilot.credits, price], 19, GOLD)
	var row := _row(self, 18)
	row.size_flags_vertical = Control.SIZE_EXPAND_FILL
	var left := _well(row, 0, 14, 20)
	if _viewing_rook:
		_inspect_rook(left, price)
	else:
		_work_counter(left)
	var side := _well(row, 610, 12, 22)
	var goal := career.next_goal()
	var top := _row(side)
	var lead := "Shift board" if career.registered else "Your next job" if goal > career.reputation else "Flight clearance"
	_label(top, lead, 28).size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if goal > career.reputation:
		_label(top, "%d / %d REP" % [career.reputation, goal], 21, GOLD)
		var meter := _row(side, 6)
		for dot in Work.STEP:
			var seg := ColorRect.new()
			seg.color = GOLD if dot < career.reputation % Work.STEP else LINE
			seg.custom_minimum_size.y = 7
			seg.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			meter.add_child(seg)
		var advice := "%s. Earn 1 REP each, minus one per mistake." % PROMOTION[career.grade()]
		_body(side, advice, SOFT, 20)
	elif career.grounded:
		_body(side, "The deck chief signed your job card. Repair your Rook or work another shift to save for cargo.", GREEN, 20)
	elif not career.registered:
		_body(side, "The deck chief signed your papers. Buy the scout or work another shift to save for cargo.", GREEN, 20)
	var jobs := _stack(side, 7)
	for i in Work.JOBS.size() + int(not career.registered):
		var available := i <= career.grade()
		var b := _button(jobs, "", _choose_work.bind(i), 0, 63, "SelectedKey" if posting == i else "")
		b.name = "Duty%d" % i
		b.disabled = not available
		var line := _row(b, 15)
		line.set_anchors_and_offsets_preset(PRESET_FULL_RECT, PRESET_MODE_MINSIZE, 18)
		line.offset_top = 0
		line.offset_bottom = 0
		_label(line, "%02d" % (i + 1), 18, GOLD if i == posting else CYAN if available else SOFT)
		var duty: String = "Hangar crane" if i == 3 else Work.LABELS[i]
		if not career.grounded and i == Work.JOBS.size():
			duty = "Buy a Rook Scout"
		_label(line, duty, 23, INK if available else SOFT).size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var badge := "%d REP" % (Work.STEP * i)
		if available:
			badge = "%d CR" % price if i == Work.JOBS.size() else "Up to %d CR" % (3 * Work.RATES[i])
		_label(line, badge, 19, GOLD if available else SOFT)
		line.mouse_filter = Control.MOUSE_FILTER_IGNORE
		for child in line.get_children():
			child.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_grow(side)
	_rule(side)
	var clearance := posting == Work.JOBS.size()
	var repair := clearance and career.grounded
	var terms := "Full repair" if repair else "One per pilot"
	_pair(side, career.post(posting).to_upper(), terms if clearance else PAY[posting], GOLD)
	var brief: String = "The deck chief sells one surplus scout to each new pilot. Your registration includes a tank with 20 units of fuel." if clearance and not career.grounded else BRIEF[posting]
	_body(side, brief, INK, 21).custom_minimum_size.y = 91
	if not clearance:
		_button(side, "Start shift    /    " + Work.LABELS[posting], _order("shift", Work.JOBS[posting]), 0, 68, "CommandKey")
	elif not _viewing_rook:
		_button(side, "Inspect Rook Scout", _choose_work.bind(posting, true), 0, 68, "CommandKey")
	else:
		var action := "Repair Rook Scout" if repair else "Buy Rook Scout"
		_button(side, "%s    /    %d CR" % [action, price], _order("buy", career.clearance_item()), 0, 68, "CommandKey").disabled = pilot.credits < price
	var bottom := _row(self, 18)
	bottom.custom_minimum_size.y = 56
	_label(bottom, "COMMS" if error_text.is_empty() else "REFUSED", 17, CYAN)
	status = _body(bottom, _message(), INK if error_text.is_empty() else ROSE, 21)
	_label(bottom, Board.clock(v.board.elapsed), 18, SOFT)

func introduce_post() -> void:
	_talk([0, 1, 3, 2, 0][v.work.grade()])

func _work_counter(left: VBoxContainer) -> void:
	var pub := Atlas.has_pub(v.system_id)
	var story: String = v.here().story
	var title := _row(left)
	_label(title, Bar.House.TITLES[story] if pub else "Service entrance", 29).size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if pub:
		_counter_controls(title)
	_label(title, "CANTINA" if pub else "KITCHEN", 18, GOLD)
	var entering := not is_instance_valid(bar)
	if entering:
		bar = Bar.new()
	left.add_child(bar)
	if entering:
		bar.setup(pub, reduced_effects, story, v.cantina_draw, v.station_cast_key())
		bar.chosen.connect(_talk)
	if not pub:
		_body(left, "The bar is closed. Report for your shift at the service door.", INK, 21)
		return
	patrons = _row(left, 10)
	for i: int in bar.house.seating:
		var patron := _button(patrons, bar.house.names[i], _talk.bind(i), 0, 55)
		patron.theme_type_variation = "SelectedKey" if contact == i else ""
	conversation = _body(left, "", INK, 23)
	conversation.custom_minimum_size.y = 89
	if _introduce_post:
		_introduce_post = false
		introduce_post()
	elif not entering and not _reply_text.is_empty():
		conversation.text = "“%s”" % _reply_text
	else:
		_reply_text = ""
		conversation.text = "Talk to the regulars about working on the station."

func _inspect_rook(left: VBoxContainer, price: int) -> void:
	var repair := v.work.grounded
	_label(left, "Rook Scout", 32)
	_body(left, "YOUR SHIP   /   BERTH 04 GROUNDED" if repair else "SURPLUS   /   HANGAR 01", GOLD)
	var ship := Preview.new()
	ship.size_flags_vertical = Control.SIZE_EXPAND_FILL
	left.add_child(ship)
	ship.exhibit("rook", 0, _ship_frames, 1.0 - pilot.hull / pilot.hull_capacity() if repair else 0.0)
	_pair(left, "Hold", "4 t")
	_pair(left, "Hull", "%d / %d" % [pilot.hull, pilot.hull_capacity()] if repair else "100 / 100")
	_pair(left, "Fuel on clearance", "20 / 42 units")
	_pair(left, "Flight systems", "Manual throttle    ·    No shields")
	var balance := pilot.credits - price
	var after := "After repair" if repair else "After purchase"
	_pair(left, after if balance >= 0 else "Still needed", "%d CR" % absi(balance), GREEN if balance >= 0 else ROSE)
	_button(left, "Return to the counter", _choose_work.bind(posting), 0, 52)

func _posting(kind: String) -> void:
	job_kind = kind
	_render()

func _service_history(list: VBoxContainer) -> void:
	var board := v.board
	_label(list, "SERVICE HISTORY", 16, SOFT)
	for fleet in 2:
		var marks := board.service[fleet]
		var serving := board.navy == fleet
		_rule(list)
		_pair(list, Atlas.FACTIONS[fleet], "Active" if serving else "Archived" if marks else "None", GREEN if serving else SOFT)
		if marks:
			var rank: String = Board.RANKS[board.rank(fleet)]
			_label(list, "%s    /    %d %s" % [rank, marks, "mark" if marks == 1 else "marks"], 18, INK if serving else SOFT)

func _resign(actions: HBoxContainer, fleet: int) -> void:
	# A page refresh detaches its buttons before they are freed. Never act
	# on a second tap or a confirmation from a previous commission.
	if not actions.is_visible_in_tree() or page != "navy" or fleet != v.board.navy or v.board.active.get("kind") in Board.NAVAL:
		return
	actions.hide()
	command.emit("resign", "", 0)

func _resignation(slot: VBoxContainer, fleet: int, asking := false) -> void:
	if not slot.is_inside_tree() or fleet != v.board.navy:
		return
	cancel_decision = Callable()
	var returning := slot.get_child_count() > 0
	_clear(slot)
	var busy: bool = v.board.active.get("kind") in Board.NAVAL
	if asking and not busy:
		_body(slot, "Resign from %s?" % Atlas.FACTIONS[fleet], GOLD, 21)
		_body(slot, "You become independent. Your rank and marks stay on file. Military authority and permits lapse until you rejoin this navy.", INK, 18)
		var row := _row(slot)
		cancel_decision = _resignation.bind(slot, fleet)
		var cancel := _button(row, "Cancel", cancel_decision, 150, 52)
		var confirm := _button(row, "Confirm resignation", _resign.bind(row, fleet), 0, 52)
		confirm.add_theme_color_override("font_color", ROSE)
		cancel.grab_focus()
		return
	if busy:
		_body(slot, "Finish or abandon your current naval order before resigning.", GOLD, 18)
	else:
		_body(slot, "To change navies, resign here and then enlist at a port of the other navy.", SOFT, 18)
	var resign := _button(slot, "Resign commission", _resignation.bind(slot, fleet, true), 0, 52)
	resign.disabled = busy
	if returning and not busy:
		resign.grab_focus()

func _naval_office(side: VBoxContainer) -> void:
	var board := v.board
	var local := Atlas.faction(v.system_id)
	_pair(side, "Port authority", Atlas.FACTIONS[local], Atlas.FLAGS[local])
	_rule(side)
	_label(side, "CURRENT COMMISSION", 16, SOFT)
	if board.navy >= 0:
		_label(side, Atlas.FACTIONS[board.navy], 26, Atlas.FLAGS[board.navy])
		_pair(side, "Rank", Board.RANKS[board.rank(board.navy)], INK)
		_resignation(_stack(side), board.navy)
	else:
		_label(side, "Independent", 26)
		if board.service[0] or board.service[1]:
			_body(side, "Rejoin a navy to restore your archived rank, authority and permits with that service.", SOFT, 18)
		if local in [0, 1]:
			var busy := not board.active.is_empty() or not v.contract.is_empty()
			if busy:
				_body(side, "Finish or abandon your contract before enlisting.", GOLD, 18)
			var verb := "Reenlist with " if board.service[local] else "Enlist with "
			_button(side, verb + Atlas.FACTIONS[local], _order("enlist", local), 0, 52, "CommandKey").disabled = busy
		else:
			_body(side, "Enlist at an Astra Union or Vanguard Command port.", GOLD, 18)
	_rule(side)
	_label(side, "Service permits", 21, CYAN)
	_body(side, "Each completed order earns one mark. Lieutenants can use strategic ordnance and enter staging areas. Commanders can enter their capital.", SOFT, 18)
	for id in [Atlas.SOL, Atlas.ACHENAR]:
		var permitted := board.has_permit(id)
		_pair(side, Atlas.name_for(id), "Authorized" if permitted else "Restricted", GREEN if permitted else SOFT)
	_body(side, "Senior officers may draw fire in rival territory.", GOLD, 17)

func _bulletins(base: Control) -> void:
	var navy := page == "navy"
	var board := v.board
	var active := not board.active.is_empty()
	var selected: String = board.active.kind if active else job_kind if v.contract.is_empty() else ""
	var list := _well(base, 330, 9)
	_label(list, "Naval office" if navy else "Local notices", 25)
	if not navy and board.chapter < Board.Relay.STORY.size():
		var quest := _button(list, "The Long Signal   %d/%d" % [board.chapter + 1, Board.Relay.STORY.size()],
			_posting.bind("relay"), 0, 51, "SelectedKey" if selected == "relay" else "")
		quest.disabled = selected != "relay" and (active or not v.contract.is_empty())
		_rule(list)
	for kind: String in Board.NAVAL if navy else Board.CIVIL:
		var posting_key := _button(list, Board.JOBS[kind], _posting.bind(kind), 0, 51, "SelectedKey" if kind == selected else "")
		posting_key.disabled = kind != selected and (active or not v.contract.is_empty())
	_grow(list)
	_service_history(list)
	var file := _well(base, 0, 13, 22)
	var job := board.active if active else board.offer(v.system_id, job_kind)
	if not v.contract.is_empty():
		_label(file, "Cantina contract in progress", 26, GOLD)
		_body(file, Jobs.instructions(v.contract))
		_button(file, "Visit cantina", navigate.emit.bind("cantina"))
	elif job.is_empty() and job_kind == "relay" and board.chapter == Board.Relay.STORY.size():
		_label(file, "The Long Signal complete", 26, GOLD)
		_body(file, "All twelve links are live. The tender is broadcasting on the civilian band.")
	elif job.is_empty():
		_label(file, "No local posting", 26)
		_body(file, "Find an Astra Union or Vanguard Command port to apply for naval missions." if navy else "Try a different port.")
	else:
		var employer: String = Atlas.FACTIONS[job.fleet] if job.fleet >= 0 else "Civilian"
		_label(file, "%s    /    %s    /    %s" % [employer, Atlas.name_for(job.source), "SIGNED" if active else "OPEN"], 16, CYAN)
		_label(file, Board.title(job), 31)
		_body(file, board.describe(job), INK, 19 if job.kind == "relay" else 21)
		_rule(file)
		_pair(file, "Fee", "%d CR" % job.pay, GOLD)
		_pair(file, "Time left" if active else "Time limit", Board.clock(board.remaining() if active else job.limit))
		if job.tons:
			_pair(file, "Hold space", "%d t" % job.tons)
		if job.hunted:
			_body(file, "The client reports a tail. Interception bonus included.", GOLD, 18)
		if active:
			if job.kind == "assassin" and not board.tracked and v.system_id == job.source:
				var label := "Check departure log" if not board.observed else "Wait for departure" if board.elapsed < board.started + job.launch else "Analyze jump cloud"
				_button(file, label, _order("observe"), 0, 52, "CommandKey")
			elif board.target() == v.system_id:
				var request := board.requested_encounter(v.system_id)
				if not request.is_empty():
					_button(file, "Launch    /    " + Board.title(job), _order("intercept", request), 0, 52, "CommandKey")
				elif job.get("task") in ["scrap", "meds", "ore"]:
					var units := int(v.cargo.get(job.task, 0))
					_button(file, "Hand over 2 t    /    %d t aboard" % units, _order("deliver"), 0, 52, "CommandKey").disabled = units < 2
					if job.task == "ore":
						_button(file, "Launch mining run", _order("mining"))
					else:
						_button(file, "Visit exchange", navigate.emit.bind("exchange"))
				elif job.site >= 0:
					_button(file, "View landing zone", _order("target_planet", job.planet), 0, 52, "CommandKey")
			else:
				_button(file, "Plot course", _order("plot", board.target()), 0, 52, "CommandKey")
			_grow(file)
			_abandon(_stack(file))
		else:
			var requires := board.requirement(v, job)
			if requires:
				_body(file, requires, GOLD)
			_grow(file)
			var sign_key := _button(file, "Sign contract", _order("sign", job.kind), 0, 54, "CommandKey")
			sign_key.name = "SignContract"
			sign_key.disabled = not requires.is_empty()
	var side := _well(base, 496, 9 if navy else 11)
	if navy:
		_naval_office(side)
	else:
		_label(side, "Local traffic", 24)
		_body(side, "The port relay has a live transponder list. Intercept a trader or investigate a fugitive.")
		_rule(side)
		_pair(side, "Police scanner", "Fitted" if v.scanner else "Missing")
		_pair(side, "Cargo scoops", "Fitted" if v.scoops else "Missing")
		_pair(side, "Jump analyzer", "Fitted" if v.analyzer else "Missing")
		_body(side, "A scanner or signed warrant authorizes a fugitive kill. Killing a trader is murder. An EMP Nova within %d m can disable a freighter and force a cargo drop." % Voyage.FREIGHTER_EMP_RANGE, SOFT, 17)
		_grow(side)
		_button(side, "Hunt fugitive", _order("intercept", "fugitive"))
		_button(side, "Intercept merchant", _order("intercept", "trader"))
	_grow(side)
	_button(side, "View equipment", navigate.emit.bind("equipment"))
