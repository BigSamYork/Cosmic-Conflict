extends SceneTree
const Console := preload("res://scripts/port_console.gd")
const Atlas := preload("res://scripts/star_atlas.gd")
var hud: FlightHUD
var pilot: CampaignState
var ui: Console
var faults := 0
var out_dir := ""

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, text: String) -> void:
	if not ok:
		faults += 1
		push_error(text)

func settle(screen: String) -> void:
	for frame in 4:
		await process_frame
	var bounds := hud.menu.get_global_rect()
	check(root.get_visible_rect().encloses(bounds), "%s exceeds screen: %s" % [screen, bounds])
	for control in hud.menu.find_children("*", "Control", true, false):
		if not control.is_visible_in_tree():
			continue
		if control is BaseButton or control is Label:
			check(bounds.grow(2).encloses(control.get_global_rect()), "%s overflows %s" % [screen, control.name])
		if control is Label:
			check(control.get_visible_line_count() >= control.get_line_count(), "%s cuts off %s" % [screen, control.text])
	if not out_dir.is_empty() and DisplayServer.get_name() != "headless":
		await RenderingServer.frame_post_draw
		var frame := root.get_texture().get_image()
		frame.save_png(out_dir.path_join(screen + ".png"))

func _finger(index: int, position: Vector2, down: bool) -> void:
	var event := InputEventScreenTouch.new()
	event.index = index
	event.position = position
	event.pressed = down
	root.push_input(event, true)

func _slide(index: int, position: Vector2, relative: Vector2) -> void:
	var event := InputEventScreenDrag.new()
	event.index = index
	event.position = position
	event.relative = relative
	root.push_input(event, true)

func _gestures() -> void:
	var map := ui.map
	var origin := map.center
	var span := map.extent
	var a := map.get_global_rect().get_center() - Vector2(80, 50)
	var b := a + Vector2(160, 0)
	var travel := Vector2(70, 20)
	var initial := map.yaw
	var prior := ui.selection
	_finger(0, a, true)
	_finger(1, b, true)
	_slide(0, a + travel, travel)
	_slide(1, b + travel, travel)
	check(origin.distance_to(map.center) > .1 and is_equal_approx(map.extent, span), "Two fingers pan without changing scale")
	_slide(1, b + travel * 2., travel)
	_finger(0, a + travel, false)
	_finger(1, b + travel * 2., false)
	check(is_equal_approx(map.yaw, initial) and map.extent < span and ui.selection == prior, "Pinch zooms without rotating or choosing")
	_finger(1, b, true)
	_slide(1, b + travel, travel)
	_finger(1, b + travel, false)
	check(not is_equal_approx(map.yaw, initial), "One finger turns the chart")
	map.reset_camera()
	await process_frame
	var key := 1 if map.local else Atlas.HOME
	var contact: Vector2 = map.global_position + map.points[key]
	_finger(1, contact, true)
	_finger(1, contact, false)
	check(ui.selection == key, "Tapping a planet or star selects it")

func _run() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-dir="):
			out_dir = arg.trim_prefix("--capture-dir=")
			DirAccess.make_dir_recursive_absolute(out_dir)
	root.content_scale_size = Vector2i(1920, 1080)
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
	root.size = Vector2i(1280, 720)
	hud = FlightHUD.new()
	hud.flight = FlightState.new()
	root.add_child(hud)
	if "--trade-only" not in OS.get_cmdline_user_args():
		await _port_pages()
	await _linked_trade()
	hud.queue_free()
	await process_frame
	await process_frame
	print("PORT_CONSOLE_FAILURES=", faults)
	quit(1 if faults else 0)

func _port_pages() -> void:
	pilot = preload("res://tests/pilot_fixture.gd").docked()
	hud.show_sector_map(pilot)
	ui = hud.port_console
	await settle("chart")
	check(ui.map.points.has(Atlas.HOME) and ui.map.points.has(Atlas.HOME - 1), "Camera projects the first trade route")
	if ui.map.points.has(Atlas.HOME):
		check(ui.map._hit(ui.map.points[Atlas.HOME]) == Atlas.HOME, "Astra is selectable by its 3D projection")
	await _gestures()
	check(ui.map._height(Atlas.HOME + Atlas.PLANE) > 0 and ui.map._height(Atlas.HOME - Atlas.PLANE) < 0
		and ui.map._height(Atlas.HOME) == 0, "Elevation is measured above and below the home port after chart gestures")
	var pose := [ui.map.center, ui.map.yaw, ui.map.tilt, ui.map.extent]
	ui.open("system")
	check(ui.map.locations.keys().all(func(id: int) -> bool: return ui.map._height(id) == 0), "Planar local orbits never show false elevation")
	ui.map.zoom(1.5)
	ui.open("exchange")
	ui.open("chart")
	check(pose == [ui.map.center, ui.map.yaw, ui.map.tilt, ui.map.extent], "Planets and exchange preserve the star chart pose")
	ui._show_detail("intel")
	await settle("intel")
	ui._choose_on_map(Atlas.HOME + 2)
	await settle("fog")
	var initial := ui.find_child("ChartIndex", true, false)
	initial._filter(Atlas.name_for(Atlas.HOME + 2))
	check(initial.disabled and initial.item_count == 0, "Search does not reveal unknown stars")
	initial._filter("")
	for page: String in Console.PAGES:
		ui.open(page)
		await settle(page + "-port")
		if page == "exchange":
			ui._select_good("relics")
			await settle("restricted")
			ui._select_good("scrap")
			await settle("salvage")
		if page == "cantina":
			var bar := ui.bar
			var scale_factor := minf(bar.size.x / bar.DIMENSIONS.x, bar.size.y / bar.DIMENSIONS.y)
			for i in 4:
				var offset := (bar._prop_center(i) - bar.DIMENSIONS * .5) * scale_factor
				var hit := bar.get_global_rect().get_center() + offset
				_finger(0, hit, true)
				_finger(0, hit, false)
				await settle("prop-%d" % i)
				check(ui.contact == i and bar.actors[i].action == "inspect", "Tap a prop to ask its owner")
				check(ui.conversation.text.contains(Console.Audio.caption("inspect", i)) and ui.sound.last_line == "inspect_%d" % i,
					"Each item gets a matching caption and a spoken response from its owner")
		if page == "system":
			await _gestures()
			for id in Atlas.planet_count(Atlas.HOME):
				ui._choose_on_map(id)
				check(ui.selection == id, "Local planet selection")
	for id: int in Atlas.RESCUES:
		pilot.voyage.system_id = id
		ui.open("cantina")
		var story: String = Atlas.RESCUES[id]
		await settle(story + "-counter")
		var first := ui.bar._pick(ui.bar.size * Vector2(.15, .5))
		check(ui.bar.opened and ui.bar.house.story == story and ui.patrons.get_child(0).text == ui.bar.house.names[first],
			"Rescue port opens the right room and local cast: " + story)
		ui._talk(first)
		check(ui.sound.last_line == story + "/greet_%d" % first and ui.conversation.text.contains(ui.sound.last_caption)
			and ui.sound.last_caption != Console.Audio.caption("greet", first), "Greeting, face and recording agree: " + story)
		var slot := SectorCatalog.AVAILABLE.find(story) % 4
		pilot.voyage.cantina_draw = slot + 1
		ui.open("cantina")
		var android := ui.bar.actors[slot].android
		var before := android.token.global_position
		ui._talk(slot, true)
		android.advance(.5)
		await settle(story + "-ilex")
		var item := ui.bar._prop_center(slot)
		var scale_factor := minf(ui.bar.size.x / ui.bar.DIMENSIONS.x, ui.bar.size.y / ui.bar.DIMENSIONS.y)
		var at := ui.bar.size * .5 + (item - ui.bar.DIMENSIONS * .5) * scale_factor
		check(ui.patrons.get_child_count() == 4 and ui.bar.actors.size() == 4 and ui.sound.last_line == "vespera/inspect_4"
			and ui.bar._pick(at) == slot and ui.bar._on_prop(at, slot) and android.token.global_position.distance_to(before) > .01,
			"Ilex occupies one of four seats and keeps a moving token at " + story)
		ui._reply("explain", "details")
		check(ui.sound.last_line == "ilex/details_%d" % slot, "Ilex explains the absent contact's job")
		var other := (slot + 1) % 4
		ui._talk(other)
		check(android.duration == 0 and ui.contact == other, "A job contact takes the conversation back from Ilex")
		var crew := ui.bar.house.names.duplicate()
		var stage := ui.bar
		ui.open("work")
		check(ui.bar == stage and ui.patrons.get_child_count() == 4, "Work board retains the same four people")
		ui.open("chart")
		ui.open("cantina")
		check(ui.bar.house.names == crew and ui.bar.actors[slot].android != null, "Returning from the chart keeps this visit's crew")
		pilot.voyage.cantina_draw = 0
	pilot.voyage.system_id = Atlas.HOME
	pilot.voyage.accept(pilot, "surface")
	ui.open("cantina")
	await settle("contract")
	check(ui.bar.actors[3].action == "explain", "The existing client remembers the job")
	ui._talk(2)
	check(ui.bar.current == 2 and ui.bar.actors[2].action == "reject", "A different patron notices the signed contract")
	ui.open("cantina")
	check(ui.contact == 3 and ui.bar.current == 3 and ui.sound.last_line == "reminder_3"
		and ui.conversation.text.contains(Console.Audio.caption("reminder",3)),
		"Reopening a contract selects its owner, caption and voice together")
	var start := ui.bar.actors[3].event_time
	ui._notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	await process_frame
	check(ui.sound.paused and ui.bar.actors[3].event_time == start,"Pausing a conversation holds the speaker's face")
	ui._notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	await process_frame
	check(not ui.sound.paused and ui.bar.actors[3].event_time > start,"Voice and face resume together")
	await _mission_chart()
	await _naval_office()
	hud.show_market(pilot)
	await settle("outfitter")
	await _explored_galaxy()

func _mission_chart() -> void:
	var original := pilot.copy()
	var v := pilot.voyage
	ui.open("chart")
	await settle("mission-here")
	check(ui.map.mission == Atlas.HOME and ui.selection == Atlas.HOME, "A local job takes precedence over the suggested first trade")
	ui.open("system")
	await settle("mission-orbit")
	check(ui.map.mission == v.contract.planet and ui.selection == v.contract.planet, "Planets opens on the assigned world")
	var sites := ui.panel.find_children("*", "Label", true, false).filter(func(l: Label) -> bool: return l.text == "Mission site")
	check(sites.size() == 1, "Mark the exact landing site")
	v.abandon()
	check(v.accept(pilot, "delivery") == "", "Accept the Caph run")
	var destination := Atlas.HOME - 1
	var detour := Atlas.HOME + 1
	v.waypoint = detour
	ui.open("chart")
	await settle("mission-detour")
	check(ui.map.route == detour and ui.map.mission == destination and ui.map.mission_hop == destination,
		"Mission remains highlighted with another route selected")
	check(ui.map.labels.has(destination), "Mission has a selectable nameplate")
	ui.map.center += ui.map.camera.basis.x * 50
	ui.map._refresh()
	await settle("mission-edge")
	check(ui.map.edge_marker == destination and ui.map.labels.has(destination), "A panned-away mission gets a direction arrow")
	if ui.map.labels.has(destination):
		var point: Vector2 = ui.map.global_position + ui.map.labels[destination].get_center()
		_finger(0, point, true)
		_finger(0, point, false)
		await settle("mission-recentered")
		check(ui.selection == destination and ui.map.edge_marker < 0 and v.waypoint == detour,
			"Selecting the arrow restores the view without moving the manual waypoint")
	check(v.jump(pilot, detour).is_empty(), "Take a detour with an active job")
	ui.open("chart")
	await settle("mission-hop")
	check(ui.map.mission == destination and ui.map.mission_hop == Atlas.HOME and ui.selection == Atlas.HOME, "Mark the reachable step toward a distant port")
	v.abandon()
	ui.refresh(pilot)
	await settle("mission-cancelled")
	check(ui.map.mission == -1 and ui.map.mission_hop == -1 and ui.map.edge_marker == -1, "Abandoning a mission clears all guidance")
	pilot = preload("res://tests/pilot_fixture.gd").docked()
	v = pilot.voyage
	v.board.enlist(v, 0)
	v.board.sign(pilot, "defense")
	ui.refresh(pilot)
	ui.open("chart")
	await settle("mission-escort")
	check(ui.map.mission == v.board.target() and ui.map.labels.has(v.board.target()), "The next escort system gets a marker")
	pilot = original
	ui.refresh(pilot)

func _button(text: String) -> Button:
	for button: Button in hud.find_children("*", "Button", true, false):
		if button.is_visible_in_tree() and button.text == text:
			return button
	return null

func _labels(text: String) -> int:
	var count := 0
	for label: Label in ui.find_children("*", "Label", true, false):
		if label.is_visible_in_tree() and text in label.text:
			count += 1
	return count

func _click(text: String) -> void:
	var button := _button(text)
	check(button != null, "Missing station control " + text)
	if button == null:
		return
	var center := button.get_global_rect().get_center()
	for down: bool in [true, false]:
		var event := InputEventMouseButton.new()
		event.position = center
		event.pressed = down
		event.button_index = MOUSE_BUTTON_LEFT
		root.push_input(event, true)

func _pick_contact(control: String, id: int) -> void:
	var picker := ui.find_child(control, true, false) as OptionButton
	var index := picker.get_item_index(id)
	check(index >= 0, "%s is missing system %04d" % [control, id])
	if index >= 0:
		picker.get_popup().index_pressed.emit(index)

func _linked_trade() -> void:
	pilot = preload("res://tests/pilot_fixture.gd").docked()
	var v := pilot.voyage
	hud.reset_station()
	hud.sunday_pay = "--sunday-pay" in OS.get_cmdline_user_args()
	if hud.sunday_pay:
		check(v.sunday_order(pilot, "retainer").is_empty() and v.trade(pilot, "grain", 1).is_empty(), "Start Rill's Caph run")
	else:
		check(v.accept(pilot, "delivery").is_empty(), "Start Mara's Caph run")
	v.waypoint = Atlas.HOME + 1
	v.reveal(Atlas.SOL)
	v.visited.append(Atlas.ACHENAR)
	v.visits[str(Atlas.ACHENAR)] = 1
	hud.show_sector_map(pilot)
	ui = hud.port_console
	hud.station_tab_requested.connect(ui.open)
	var altair := Atlas.HOME - Atlas.WIDTH
	var signal_id := Atlas.HOME + Atlas.WIDTH
	await settle("trade-start")
	_pick_contact("ChartIndex", altair)
	_click("TRADE")
	await settle("trade-reported")
	check(ui.compare == altair and ui.find_child("CompareBids", true, false).get_selected_id() == altair
		and ui.find_child("Bid_grain", true, false).text == str(v.quote(altair, "grain", -1)),
		"Travel to Trade keeps the selected system and its reported bid")
	for drive in Atlas.RANGES.size():
		v.drive = drive
		ui.refresh(pilot)
		var index := ui.find_child("CompareBids", true, false) as OptionButton
		var expected := 0
		for id in Atlas.COUNT:
			if id != v.system_id and (v.known(id) or Atlas.distance(v.system_id, id) <= v.jump_range()):
				expected += 1
				check(index.get_item_index(id) >= 0, "Drive %d: missing %04d from Trade" % [drive, id])
		check(index.item_count == expected, "Drive %d: no duplicate, local or hidden distant contacts" % drive)
		print("TRADE_RANGE drive=", drive, " destinations=", index.item_count, " expected=", expected)
	v.drive = 0
	ui.refresh(pilot)
	_pick_contact("CompareBids", signal_id)
	await settle("trade-unknown")
	var picker := ui.find_child("CompareBids", true, false) as OptionButton
	check(picker.get_selected_id() == signal_id and "%04d" % signal_id in picker.text
		and _labels("Unknown market") == 1 and _labels("Average prices") == 1 and _labels("Avg.") == 1,
		"An unknown system shows its chart number and explicitly marked average prices")
	var search := ui.find_child("FindSystem", true, false) as LineEdit
	search.text = Atlas.name_for(signal_id)
	search.text_changed.emit(search.text)
	check(picker.item_count == 0 and _button("Plot course to " + search.text) == null, "Neither search nor plotting reveals a hidden system")
	for good: String in Console.MARKET_SECTIONS["GENERAL GOODS"]:
		var sum := 0
		for id in Atlas.BRIEFED + [Atlas.ACHENAR]:
			sum += v.quote(id, good, -1)
		check(ui.find_child("Bid_" + good, true, false).text == str(roundi(float(sum) / (Atlas.BRIEFED.size() + 1))),
			"Average uses only reported one-tonne bids for " + good)
	_click("TRAVEL")
	await settle("trade-to-chart")
	check(ui.selection == signal_id and ui.map.selected_id == signal_id
		and ui.find_child("ChartIndex", true, false).get_selected_id() == signal_id and not v.known(signal_id),
		"Trade to Travel keeps the uncharted contact anonymous")
	_pick_contact("ChartIndex", Atlas.SOL)
	_click("TRADE")
	await settle("trade-hint")
	check(ui.compare == Atlas.SOL and _labels("Average prices") == 1 and _button("Plot course to Sol") != null
		and ui.find_child("FindSystem", true, false).text.is_empty(), "A new hint overrides stale search without granting market intel")
	_pick_contact("CompareBids", Atlas.ACHENAR)
	await settle("trade-distant-bid")
	_click("TRAVEL")
	await settle("trade-distant")
	check(ui.selection == Atlas.ACHENAR and ui.map.points.has(Atlas.ACHENAR)
		and ui.map.mission == Atlas.HOME - 1 and v.waypoint == Atlas.HOME + 1, "A distant selection is visible without changing the route or job")
	_pick_contact("ChartIndex", signal_id)
	await settle("trade-nearby")
	_click("Trade & refuel")
	await settle("trade-return")
	check(ui.compare == signal_id and _labels("Average prices") == 1 and not v.known(signal_id),
		"Trade & refuel follows an uncharted selection, not the previous buyer")
	_click("View uncharted %04d on chart" % signal_id)
	await settle("trade-signal")
	check(ui.page == "chart" and ui.selection == signal_id and v.waypoint == Atlas.HOME + 1,
		"Viewing an unknown buyer returns to Travel without plotting a course")
	hud.station_tab_requested.disconnect(ui.open)

func _naval_office() -> void:
	var original := pilot
	pilot = preload("res://tests/pilot_fixture.gd").docked()
	var v := pilot.voyage
	var board := v.board
	var orders := []
	var observe := func(action: String, arg: Variant, count: int) -> void: orders.append([action, arg, count])
	ui.command.connect(observe)
	ui.refresh(pilot)
	ui.open("navy")
	await settle("navy-independent")
	_click("Enlist with Astra Union")
	check(orders == [["enlist", 0, 0]] and board.navy == -1, "Only the local navy can recruit, orders leave the pilot unchanged")
	check(board.enlist(v, 0).is_empty() and board.sign(pilot, "defense").is_empty(), "Accept a naval order")
	orders.clear()
	ui.refresh(pilot)
	await settle("navy-assigned")
	check(_button("Station escort").theme_type_variation == "SelectedKey" and _button("Naval dispatch").disabled,
		"The selected order matches the one that blocks resignation")
	_click("Resign commission")
	check(_labels("Finish or abandon") == 1 and _button("Confirm resignation") == null and orders.is_empty(),
		"A naval assignment blocks resignation with instructions")
	board.cancel(v, "Returned orders.")
	board.service[0] = 11
	v.system_id = Atlas.HOME - Atlas.WIDTH
	ui.refresh(pilot)
	await settle("navy-abroad")
	check(_labels("Captain") == 2 and _labels("Authorized") == 1 and _button("Enlist with Vanguard Command") == null,
		"A captain abroad sees only the current commission's permissions")
	_click("Resign commission")
	await settle("navy-confirm-astra")
	check(orders.is_empty() and _labels("Resign from Astra Union?") == 1 and _labels("permits lapse") == 1
		and root.gui_get_focus_owner() == _button("Cancel"), "Resignation requires a second, deliberate choice")
	_click("Cancel")
	await settle("navy-cancelled")
	check(orders.is_empty() and _button("Confirm resignation") == null, "Cancel retains the commission")
	_click("Resign commission")
	var stale := _button("Confirm resignation")
	check(stale != null, "The pilot can reconsider after cancelling")
	ui.open("bbs")
	ui.open("navy")
	if stale:
		stale.pressed.emit()
	await settle("navy-reopened")
	check(orders.is_empty() and _button("Confirm resignation") == null, "Tab changes discard pending confirmations")
	_click("Resign commission")
	await process_frame
	await process_frame
	_click("Confirm resignation")
	check(orders == [["resign", "", 0]] and board.navy == 0, "Only the explicit confirmation issues an order")
	check(board.resign(v).is_empty(), "Astra Union accepts resignation at a rival station")
	ui.refresh(pilot)
	await settle("navy-archive-astra")
	check(_labels("Archived") == 1 and _labels("Independent") == 1 and _labels("Authorized") == 0
		and _button("Resign commission") == null, "An archived captain has no active commission or permits")
	orders.clear()
	_click("Enlist with Vanguard Command")
	check(orders == [["enlist", 1, 0]] and board.enlist(v, 1).is_empty(), "The pilot must explicitly join the new navy")
	board.service[1] = 7
	v.message = "Promoted to Commander."
	v.system_id = Atlas.HOME - 1
	ui.refresh(pilot)
	await settle("navy-neutral")
	check(_labels("Commander    /    7 marks") == 1 and _labels("Archived") == 1 and _labels("Authorized") == 1,
		"Vanguard serves separately from the Astra record")
	orders.clear()
	_click("Resign commission")
	await settle("navy-confirm-vanguard")
	check(_labels("Resign from Vanguard Command?") == 1, "Confirmation names the current navy")
	_click("Confirm resignation")
	check(orders == [["resign", "", 0]] and board.resign(v).is_empty(), "Resignation also works at a neutral station")
	ui.refresh(pilot)
	await settle("navy-archive-vanguard")
	check(_labels("Archived") == 2 and _labels("Authorized") == 0 and _button("Reenlist with Astra Union") == null
		and _button("Reenlist with Vanguard Command") == null, "Both records are archived with no enlistment at neutral ports")
	v.system_id = Atlas.HOME
	ui.refresh(pilot)
	await settle("navy-reenlist")
	orders.clear()
	_click("Reenlist with Astra Union")
	check(orders == [["enlist", 0, 0]] and board.enlist(v, 0).is_empty() and board.sign(pilot, "parcel").is_empty(),
		"Rejoin the local navy and take a civilian posting")
	ui.refresh(pilot)
	await settle("navy-civilian")
	_click("Resign commission")
	await settle("navy-confirm-civilian")
	check(_button("Confirm resignation") != null and _labels("Captain") >= 2, "Civilian work permits resignation at the restored rank")
	_click("Confirm resignation")
	check(board.resign(v).is_empty() and board.active.get("kind") == "parcel", "Resigning keeps a civilian contract")
	ui.refresh(pilot)
	await settle("navy-busy-independent")
	check(_button("Reenlist with Astra Union").disabled and _labels("before enlisting") == 1, "Enlistment waits for civilian work to finish")
	ui.command.disconnect(observe)
	pilot = original
	ui.refresh(pilot)

func _explored_galaxy() -> void:
	pilot = preload("res://tests/pilot_fixture.gd").docked()
	var v := pilot.voyage
	pilot.credits = 88000000
	check(pilot.purchase("bastion").is_empty(), "Fit the large hold")
	for good in v.GOODS:
		if good != "freight":
			v.add_cargo(pilot.ship, good, 1)
	v.visited.clear()
	v.hints.clear()
	v.drive = 3
	var busiest := Atlas.HOME
	for id in Atlas.COUNT:
		v.visited.append(id)
		v.visits[str(id)] = 1
		if Atlas.planet_count(id) == 9 and Atlas.name_for(id).length() > Atlas.name_for(busiest).length():
			busiest = id
	v.system_id = busiest
	v.orbit = 8
	v.encounters[str(busiest)] = "Interceptors / Hull lost"
	v.waypoint = Atlas.HOME
	var begin := Time.get_ticks_msec()
	hud.show_sector_map(pilot)
	ui = hud.port_console
	print("FULL_CHART_CREATE_MS=", Time.get_ticks_msec() - begin)
	await settle("explorer")
	ui.map.zoom(20.)
	await settle("overview")
	check(ui.map.points.size() > 3000 and ui.map.labels.size() <= 22, "Dense chart has bounded label clutter")
	var index := ui.find_child("ChartIndex", true, false)
	check(index.item_count == Atlas.COUNT, "All visited systems can be selected by name")
	var search: LineEdit = ui.find_child("FindSystem", true, false)
	search.text = "iGnIs PrImE"
	search.text_changed.emit(search.text)
	check(index.item_count == 1, "Rescue worlds searchable by planet")
	search.text_submitted.emit(search.text)
	check(ui.selection == Atlas.HOME + 1 and search.text.is_empty(), "Jump console selects search result")
	search.text = "%04d" % Atlas.HOME
	search.text_changed.emit(search.text)
	check(index.item_count == 1, "Search by navigation number")
	ui._choose_on_map(Atlas.HOME - Atlas.WIDTH, true)
	check(index.item_count == Atlas.COUNT and index.get_selected_id() == Atlas.HOME - Atlas.WIDTH, "Map selection resets search results")
	ui._show_detail("intel")
	await settle("police")
	v.waypoint = Atlas.SOL
	ui._next_hop()
	check("Commander" in ui.status.text and "Astra Union" in ui.status.text, "A full drive still needs a capital permit")
	v.waypoint = Atlas.HOME
	ui.open("system")
	await settle("ninth-orbit")
	ui.open("exchange")
	await settle("packed-hold")
	var buyer: LineEdit = ui.find_child("FindSystem", true, false)
	buyer.text = "Caph"
	buyer.text_changed.emit(buyer.text)
	buyer.text_submitted.emit(buyer.text)
	check(ui.compare == Atlas.HOME - 1, "Search compares bids from a distant system")
	v.system_id = Atlas.HOME + Atlas.WIDTH
	v.orbit = 0
	ui._select_good("capsule")
	await settle("salvage-crew")
	ui.open("services")
	await settle("outfitted")
