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
	pilot = preload("res://tests/pilot_fixture.gd").docked()
	hud.show_sector_map(pilot)
	ui = hud.port_console
	await settle("chart")
	check(ui.map.points.has(Atlas.HOME) and ui.map.points.has(Atlas.HOME - 1), "Camera projects the first trade route")
	if ui.map.points.has(Atlas.HOME):
		check(ui.map._hit(ui.map.points[Atlas.HOME]) == Atlas.HOME, "Astra is selectable by its 3D projection")
	await _gestures()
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
			ui._category(1)
			await settle("restricted")
			ui._category(2)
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
	hud.show_market(pilot)
	await settle("outfitter")
	await _explored_galaxy()
	hud.queue_free()
	await process_frame
	await process_frame
	print("PORT_CONSOLE_FAILURES=", faults)
	quit(1 if faults else 0)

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
	ui._category(2)
	await settle("salvage-crew")
	ui.open("services")
	await settle("outfitted")
