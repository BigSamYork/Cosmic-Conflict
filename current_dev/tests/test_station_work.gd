extends SceneTree
## Exercise hiring, clock-out, save and recovery. Repeat with -- --sunday-pay
## for the grounded owner's repair instead of the standard crew sale.
const Work := preload("res://scripts/station_work.gd")
const Route := preload("res://tests/work_route.gd")
const Fixture := preload("res://tests/pilot_fixture.gd")
var path := ProjectSettings.globalize_path("res://.godot/station-work-%d.json" % OS.get_process_id())
var sunday_pay := "--sunday-pay" in OS.get_cmdline_user_args()
var game: Node3D
var failures := 0
var captures := ""

func _initialize() -> void:
	root.unfocusable = true
	root.mouse_passthrough = true
	AudioServer.set_bus_mute(0, true)
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-dir="):
			captures = arg.trim_prefix("--capture-dir=")
	run.call_deferred()

func check(ok: bool, why: String) -> bool:
	if not ok:
		failures += 1
		push_error(why)
	return ok

func pilot() -> CampaignState:
	return game.campaign

func read_slot() -> CampaignState:
	var slot := CampaignStore.new(path)
	check(slot.load_game() == OK, "Read checkpoint " + slot.message)
	return slot.state

func ui() -> Control:
	return game.hud.port_console

func click(label: String) -> bool:
	for b in game.hud.find_children("*", "Button", true, false):
		if b.visible and b.is_visible_in_tree() and b.text == label and not b.disabled:
			b.pressed.emit()
			return true
	return check(false, "Missing enabled button " + label)

func settle(name := "") -> void:
	for i in 5:
		await process_frame
	if game.mode == game.Mode.MARKET:
		for b in game.hud.find_children("*", "Button", true, false):
			if b.is_visible_in_tree():
				check(Rect2(-1,-1,1922,1082).encloses(b.get_global_rect()), "Visible button " + b.text)
	if captures != "" and name != "" and DisplayServer.get_name() != "headless":
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(captures.path_join(name + ".png"))

func run() -> void:
	validation()
	grounded_validation()
	grades()
	game = load("res://main.tscn").instantiate()
	game._parse_automation()
	check(game.normal_save_path == ("user://sunday-pay.json" if sunday_pay else "user://campaign.json"), "Separate automatic and named save namespaces")
	game.normal_save_path = path
	game.settings_path = ""
	game.settings.mute = true
	root.add_child(game)
	game.set_physics_process(false)
	game.set_process(false)
	game.hud.mission_requested.emit()
	await settle("unknown")
	check(ui().sound.suppressed and not ui().sound.speaking and ui().sound.last_line == "unknown_0", "Opening respects mute")
	if await apprenticeship():
		await clearance()
	await preload("res://tests/native_render.gd").close_game(game)
	for slot in [path, CampaignStore.new(path).named_slot("Newcomer").path]:
		if FileAccess.file_exists(slot):
			DirAccess.remove_absolute(slot)
	print("STATION_WORK_FAILURES=", failures)
	quit(mini(1, failures))

func grades() -> void:
	var work := Work.new()
	work.start()
	for result in [[0,0,0], [1,0,0], [2,3,0], [2,1,1], [3,1,3], [3,0,6], [3,0,6]]:
		work.settle("dishes", {"completed":result[0], "strikes":result[1]}, result[0]*2)
		check(work.reputation == result[2], "Grade work by completed units and mistakes")
	check(work.unlocked("tables") and not work.unlocked("hallway"), "Earlier duties cannot skip the next reference")

func validation() -> void:
	var p := CampaignState.new()
	p.start_voyage()
	var v := p.voyage
	check(p.credits == 0 and p.ship == "" and v.fuel == 0 and v.work.title() == "Unknown", "Arrive on foot")
	check(v.can_work(p,"dishes") and not v.can_work(p,"tables"), "Only kitchen work")
	check(not v.accept(p, "delivery").is_empty() and not v.board.sign(p, "parcel").is_empty(), "No contracts before the first ship")
	for name in ["emergency", "rook", "hawk", "repair", "drive"]:
		check(not p.purchase(name).is_empty(), "No shortcuts through " + name)
	var changed := p.to_dict()
	changed.voyage = {}
	check(not CampaignState.new().restore(changed).is_empty(), "Worker record cannot turn into a recovery pod")
	for bad in [null, {}, {"registered":true,"reputation":24}, {"registered":false,"reputation":-1},
			{"registered":false,"reputation":1.5},{"registered":false,"reputation":25},{"registered":false,"reputation":24}]:
		changed = p.to_dict()
		changed.voyage.shift_count = 8
		changed.voyage.work = bad
		check(not CampaignState.new().restore(changed).is_empty(), "Reject invalid work record")
	changed = p.to_dict()
	changed.voyage.run = "tables"
	changed.voyage.shift = Work.RULES.tables.new(v.shift_seed()).snapshot()
	check(not CampaignState.new().restore(changed).is_empty(), "Locked active job cannot resume")
	for mode in ["docked", "dishes", "tables", "ejected"]:
		var old := Fixture.docked()
		if mode == "ejected":
			old.eject()
		elif mode in Work.JOBS:
			old.voyage.run = mode
			old.voyage.shift = Work.RULES[mode].new(old.voyage.shift_seed()).snapshot()
		var data := old.to_dict()
		data.schema = 14
		data.voyage.erase("work")
		var restored := CampaignState.new()
		var error := restored.restore(JSON.parse_string(JSON.stringify(data)))
		check(error.is_empty() and restored.voyage.work.registered and restored.ship == old.ship and restored.credits == old.credits, "Preserve v14 " + mode + error)
		if mode == "ejected":
			check(restored.purchase("emergency").is_empty(), "Recover an older pilot's ship")
		check(restored.voyage.run == old.voyage.run, "Preserve old shift " + mode)

func grounded_validation() -> void:
	var p := CampaignState.new()
	p.start_voyage(true)
	var v := p.voyage
	check(v.work.grounded and not v.work.registered and p.ship == "rook" and p.hull == 88 and p.credits == 0 and v.fuel == 0, "Own a grounded Rook at zero credits")
	check(not v.jump_error(p, CampaignState.Atlas.HOME - 1).is_empty() and not v.trade(p, "grain", 1).is_empty() and not v.board.enlist(v, 0).is_empty(), "Grounding blocks flight, trade and enlistment")
	p.eject()
	check(p.ship == "rook" and p.stats.ejections == 0, "Cannot convert a grounded hull into a skiff")
	var data := p.to_dict()
	for field in [{"ship":"hawk"}, {"hull":89}, {"legacy_deflector":true}, {"primary_level":1}]:
		var changed := data.duplicate(true)
		changed.merge(field, true)
		check(not CampaignState.new().restore(changed).is_empty(), "Reject changed grounded hull: " + str(field))
	for field in [{"fuel":1}, {"cargo":{"grain":1}}, {"camera":true}, {"run":"surface"}]:
		var changed := data.duplicate(true)
		changed.voyage.merge(field, true)
		check(not CampaignState.new().restore(changed).is_empty(), "Reject grounded voyage: " + str(field))
	for field in [{"grounded":false}, {"grounded":"yes"}, {"registered":true, "reputation":24}]:
		var changed := data.duplicate(true)
		changed.voyage.work.merge(field, true)
		check(not CampaignState.new().restore(changed).is_empty(), "Reject inconsistent grounding: " + str(field))
	p.credits = 60
	v.work.reputation = 23
	check(not p.purchase("repair").is_empty(), "Money alone cannot clear the mount")
	v.work.reputation = 24
	for item in ["patch", "rook", "emergency", "shield"]:
		check(not p.purchase(item).is_empty(), "No shortcut through " + item)
	p.credits = 59
	check(not p.purchase("repair").is_empty() and p.credits == 59 and p.hull == 88 and v.work.grounded, "59 CR cannot pay the repair")
	p.credits = 60
	check(p.purchase("repair").is_empty() and p.credits == 0 and v.ready(p), "Exact 60 CR clears the repair")

func apprenticeship() -> bool:
	var newcomer := read_slot()
	var initial_ship := "rook" if sunday_pay else ""
	check(newcomer.ship == initial_ship and newcomer.voyage.work.grounded == sunday_pay and newcomer.voyage.work.reputation == 0 and ui().page == "work", "First checkpoint")
	for blocked in ["chart", "bbs", "exchange", "cantina", "navy", "services"]:
		ui().open(blocked)
		check(ui().page == "work", "Station duties before " + blocked)
	for kind in ["tables", "hallway", "hangar", "bogus"]:
		game._port_order("shift", kind, 0)
		check(game.mode == game.Mode.MARKET and game.modal == null, "Block early " + kind)
	game._port_order("jump", CampaignState.Atlas.HOME - 1, 0)
	game._port_order("enlist", 0, 0)
	game._port_order("buy", "emergency", 0)
	check(pilot().ship == initial_ship and not pilot().voyage.ready(pilot()), "Bypassing disabled controls still requires registration")
	game._open_named_games()
	game._save_named_game("Newcomer")
	game._close_named_games()
	check(ui().page == "work", "Returning from named saves preserves the hiring desk")
	var wages := 0
	var time := 0.
	for index in Work.JOBS.size():
		var kind: String = Work.JOBS[index]
		for i in Work.LABELS.size():
			var b := ui().find_child("Duty%d" % i, true, false) as Button
			check(b != null and b.disabled == (i > index), "Available station duties")
		if not click("Start shift    /    " + Work.LABELS[index]):
			return false
		var shift = game.modal.get_child(0)
		shift.set_process(false)
		await settle()
		var pause := InputEventAction.new()
		pause.action = "pause"
		pause.pressed = true
		root.push_input(pause)
		await settle("pause-" + kind)
		check(game.modal.has_node("ShiftPause") and root.gui_get_focus_owner().text == "RESUME SHIFT" and pilot().credits == wages, "Safe pause on " + kind)
		var panel: Control = game.modal.get_node("ShiftPause").get_child(0)
		check(panel.get_global_rect().get_center().distance_to(root.get_visible_rect().get_center()) < 1, "Centered pause panel on " + kind)
		root.push_input(pause)
		check(shift.can_process() and not shift._suspended and game.modal.get_child_count() == 1, "Resume " + kind)
		game._shift_paid(999)
		check(game.mode == game.Mode.SHIFT and pilot().credits == wages, "Reject a mismatched pay slip")
		for n in 3:
			if not check(Route.finish_unit(kind, shift.job), "Perfect " + kind):
				return false
		Route.clock_out(game)
		await settle()
		var saved := read_slot()
		wages += Work.RATES[index] * 3
		check(saved.credits == wages and saved.voyage.work.reputation == index * 6 + 3, "First shift settles at " + kind)
		time = saved.voyage.board.elapsed
		if not click("Start shift    /    " + Work.LABELS[index]):
			return false
		shift = game.modal.get_child(0)
		shift.set_process(false)
		await settle()
		if not check(Route.finish_unit(kind, shift.job), "Complete one " + kind):
			return false
		shift._checkpoint()
		var live := read_slot()
		check(live.voyage.run == kind and live.voyage.shift.completed == 1 and live.credits == wages and live.voyage.board.elapsed == time, "Unpaid work on disk")
		game._close_overlay()
		game.hud.show()
		game.show_title()
		await settle()
		game._continue_campaign()
		shift = game.modal.get_child(0)
		shift.set_process(false)
		await settle()
		check(shift.job.completed == 1 and is_equal_approx(shift.job.elapsed, live.voyage.shift.elapsed), "Resume " + kind)
		for n in 2:
			if not check(Route.finish_unit(kind, shift.job), "Finish resumed " + kind):
				return false
		time += shift.job.elapsed
		shift._checkpoint()
		Route.clock_out(game)
		game._shift_paid(999)
		wages += Work.RATES[index] * 3
		await settle(kind + "-receipt")
		saved = read_slot()
		check(saved.voyage.work.grade() == index + 1 and saved.voyage.run.is_empty(), "Promote from " + kind)
		if sunday_pay and kind == "hangar":
			check(ui().sound.last_caption.contains("mount") and ui().sound.last_line in ["", "sunday_079"], "Repair briefing replaces sale dialogue")
		else:
			check(ui().sound.last_line.begins_with(Work.BRIEFINGS[index+1] + "_"), "Introduce next duty after reload")
		check(saved.credits == wages and is_equal_approx(saved.voyage.board.elapsed, time), "Exactly one payment and clock advance")
	return true

func clearance() -> void:
	check(pilot().credits == 78 and not pilot().voyage.work.registered, "Signature alone spends nothing")
	if sunday_pay:
		game._port_order("buy", "rook", 0)
		game._port_order("buy", "patch", 0)
		check(pilot().ship == "rook" and pilot().hull == 88 and pilot().credits == 78, "Keep grounded hull until full repair")
	else:
		check(pilot().ship == "", "No hull before the crew sale")
	click("Inspect Rook Scout")
	await settle("inspect-rook")
	click("Repair Rook Scout    /    60 CR" if sunday_pay else "Buy Rook Scout    /    60 CR")
	if preload("res://scripts/sunday_cinema.gd").enabled():
		var paid := read_slot()
		check(paid.credits == 18 and paid.voyage.work.registered, "The repair is on disk before the film")
		var clip := game.get_child(-1)
		if check(not game.can_process() and clip is CanvasLayer and clip.has_signal("closed"), "Clearance film owns the input"):
			clip.skip.pressed.emit()
			check(game.can_process(), "Skipping the film restores station input")
	await settle("new-pilot")
	var p := read_slot()
	check(ui().page == "chart" and p.ship == "rook" and p.voyage.work.registered, "Open the galaxy on registration")
	var receipt := {"repair":1} if sunday_pay else {"rook":1}
	check(p.credits == 18 and p.earned == 78 and p.spent == 60 and p.purchase_counts == receipt, "Pay the clearance charge once")
	check(not p.voyage.work.grounded and not p.to_dict().voyage.work.has("grounded") and p.parked_ships.is_empty(), "Standard pilot record after clearance")
	check(not p.purchase("repair").is_empty() and p.credits == 18, "No duplicate repair")
	check(p.hull == 100 and not p.autopilot and p.shield_capacity() == 0 and p.voyage.fuel == 20, "Entry hull and fuel")
	check(p.price("rook") == 600 and p.voyage.trade(p,"grain",1).is_empty(), "Normal hull price and working capital")
	p.eject()
	check(p.purchase("emergency").is_empty() and p.voyage.work.registered, "Recovery survives losing the first ship")
	click("JOBS")
	await settle()
	check(ui().page == "cantina", "Newly registered pilots meet mission clients")
	click("Station shifts")
	await settle()
	ui().find_child("Duty3", true, false).pressed.emit()
	if click("Start shift    /    Work the hangar"):
		game.modal.get_child(0).set_process(false)
		await settle()
		game._close_overlay()
		game.hud.show()
		game.show_title()
		await settle()
		game._continue_campaign()
		await settle()
		Route.clock_out(game)
		await settle()
		check(ui().page == "work" and ui().posting == 3 and pilot().credits == 18, "Resumed pilots return to their posting without a free payment")
	if sunday_pay:
		await sunday_navigation()
	game._load_named_game("Newcomer")
	await settle()
	check(ui().page == "work" and pilot().credits == 0 and not pilot().voyage.work.registered and pilot().voyage.work.grounded == sunday_pay, "A named save owns its own credentials")

func sunday_navigation() -> void:
	if not click("HANGAR"):
		return
	await settle("station-hangar")
	var hud: FlightHUD = game.hud
	check(hud.station_nav.visible and not hud.station_nav.get_global_rect().intersects(hud.menu.get_global_rect()), "Camera controls below the station bar")
	if not click("Hull 100/100"):
		return
	await settle("station-services")
	check(hud.station_page() == "services" and not game.hangar_observation, "Hangar hull shortcut opens services")
	if not click("JOBS") or not click("Sunday Pay"):
		return
	await settle("rill-offer")
	if not click("Take Rill's coin    /    +1 CR"):
		return
	await settle()
	check(read_slot().credits == 19 and read_slot().voyage.sunday != null, "One saved retainer before trading")
	if not click("Trade"):
		return
	await settle()
	ui().find_child("Good_grain", true, false).pressed.emit()
	ui().find_child("BuyOrder", true, false).pressed.emit()
	var loaded := read_slot()
	check(loaded.credits == 4 and loaded.voyage.sunday.slot == 0, "Exchange saves the paid grain lot")
	# The long tour covers continuous player travel. Isolate the dock layout here.
	check(loaded.voyage.jump(loaded, CampaignState.Atlas.HOME - 1).is_empty(), "Reach Caph")
	check(loaded.voyage.trade(loaded, "grain", -1).is_empty(), "Complete the lesson")
	game._commit_port(loaded, "trade")
	game._on_station_tab_requested("sunday")
	await settle("rill-kitchens")
	check(ui().find_child("Kitchen_kharon", true, false) != null, "Kharon available before the other kitchens")
	ui().find_child("Kitchen_kharon", true, false).pressed.emit()
	await settle("rill-watch")
	var p := read_slot()
	check(p.voyage.sunday.pin == "kharon" and p.voyage.free_hold(p.ship) == 3, "Pin Kharon from the board")
	# Isolate the final checkout. test_voyage_tour flies the actual courses.
	p.reward(1500)
	var v := p.voyage
	for sector in ["kharon", "cryo", "thalassa", "vespera", "xylo", "ignis"]:
		if sector != "kharon":
			check(v.sunday_order(p, sector).is_empty(), "Select " + sector)
		var good: String = v.Sunday.LOADS[sector].back()
		check(v.trade(p, good, 1).is_empty(), "Purchase " + good)
		v.system_id = CampaignState.Atlas.RESCUES.find_key(sector)
		v.hints.erase(v.system_id)
		v.visited.append(v.system_id)
		check(v.visit(p, 0).is_empty() and p.depart(sector, true).is_empty(), "Set up landing at " + sector)
		p.phase = "docking"
		p.dock(true)
		if sector != "ignis":
			check(v.trade(p, good, -1).is_empty(), "Sign " + sector)
	if not check(game.store.save_game(p) == OK, "Checkpoint the sixth landing before sale: " + game.store.message):
		return
	game._continue_campaign()
	game._on_station_tab_requested("exchange")
	ui().find_child("Good_grain", true, false).pressed.emit()
	ui().find_child("SellOrder", true, false).pressed.emit()
	var signed := read_slot()
	check(signed.voyage.sunday.photos.size() == 6 and signed.voyage.sunday.photos.back() == "ignis",
		"Sixth receipt saved before the film, independent of route order")
	if preload("res://scripts/sunday_cinema.gd").enabled():
		var film := game.get_child(-1)
		if check(not game.can_process() and film.has_signal("closed") and film.player.stream != null \
				and film.player.stream.file.ends_with("Theater/A2.ogv"), "The last sale triggers The Photographs"):
			film.skip.pressed.emit()
			check(game.can_process() and read_slot().credits == signed.credits, "Skip returns without repeating the sale")
	game._on_station_tab_requested("sunday")
	await settle("rill-signed")
	check(ui().find_child("Kitchen_ignis", true, false) == null, "No duplicate kitchen signatures")
	if "--with-time-slips" in OS.get_cmdline_user_args() or "--with-freight" in OS.get_cmdline_user_args():
		await night_line()

func skip_watch_film(path_suffix: String) -> void:
	if not preload("res://scripts/sunday_cinema.gd").enabled():
		return
	var film := game.get_child(-1)
	if check(not game.can_process() and film.has_signal("closed") and film.player.stream != null \
			and film.player.stream.file.ends_with(path_suffix), "Chapter film " + path_suffix):
		var saved := read_slot().to_dict()
		film.skip.pressed.emit()
		check(game.can_process() and saved == read_slot().to_dict(), "Skipping a timing film is read-only")

func night_line() -> void:
	if not click("Start Round II    /    Two Clocks"):
		return
	check(read_slot().voyage.sunday.nell != null, "Nell is on disk before B1")
	skip_watch_film("Theater/B1.ogv")
	await settle("nell-board")
	click("Voices: local + subtitles")
	ui().find_child("Time_cryo", true, false).pressed.emit()
	await settle("nell-cryo")
	var p := read_slot()
	var v := p.voyage
	check(v.sunday.pin == "cryo" and v.sunday.nell.english and v.free_hold(p.ship) == 4, " timing route and voice choice saved")
	p.reward(p.price("hawk"))
	check(p.purchase("hawk").is_empty(), "Change hull before the ending")
	# Exercise the actual checkout and movie player, not the entire flight simulation.
	# See test_voyage_tour for the continuous active-flight clock.
	for sector in ["cryo", "kharon", "ignis", "thalassa", "xylo", "vespera"]:
		if sector != "cryo":
			check(v.sunday_order(p, sector).is_empty(), "Pin timing route " + sector)
		var good: String = v.Sunday.Watch.LOADS[sector]
		check(v.trade(p, good, 1).is_empty(), "Buy the assigned lot " + good)
		v.system_id = CampaignState.Atlas.RESCUES.find_key(sector)
		check(v.visit(p, 0).is_empty() and p.depart(sector, true).is_empty(), "Launch " + sector)
		var watch := v.sunday.nell
		var shortcut := watch.slips.size() % 2 == 0
		v.board.elapsed += 30.
		watch.fork(shortcut, v.board.elapsed)
		v.board.elapsed += 20.
		watch.advance(watch.FIRST_GATE, Vector2.ZERO, v.board.elapsed)
		v.board.elapsed += 17.
		watch.advance(watch.SECOND_GATE, Vector2.ZERO, v.board.elapsed)
		v.board.elapsed += 5. if shortcut else 17.
		watch.advance(GroundRoute.REJOIN, Vector2.ZERO, v.board.elapsed)
		v.board.elapsed += 80. + watch.slips.size() * 5.
		watch.cleared(v.board.elapsed)
		v.board.elapsed += 60.
		p.phase = "docking"
		if sector != "vespera":
			p.dock(true)
			check(v.trade(p, good, -1).is_empty(), "Sell separately at " + sector)
	game.campaign = p
	game.flight.configure_campaign(p)
	game._complete_docking()
	var end := read_slot()
	check(end.voyage.sunday.nell.slips.size() == 6 and end.voyage.cargo.has("grain"), "Sixth punch before sale and B2")
	skip_watch_film("Theater/hawk/B2.ogv")
	await settle("nell-signed")
	check(ui().page == "sunday", "B2 returns to Ilex's receipts")
	ui().find_child("Slip_cryo", true, false).pressed.emit()
	await settle("nell-ticket")
	game._continue_campaign()
	await settle()
	check(game.can_process() and pilot().voyage.sunday.nell.slips.size() == 6, "Continue never repeats B2")
	if "--with-freight" in OS.get_cmdline_user_args():
		await freight_accounts()

func freight_accounts() -> void:
	game._on_station_tab_requested("sunday")
	if not click("Start Round III    /    The Last Tank"):
		return
	check(read_slot().voyage.sunday.sol != null, "Open Sol's ledger before C1")
	skip_watch_film("Theater/hawk/C1.ogv")
	await settle("sol-board")
	ui().find_child("Freight_cryo", true, false).pressed.emit()
	await settle("sol-suppliers")
	ui().find_child("FreightMessage", true, false).pressed.emit()
	check(ui().status.text.begins_with("Pax Berg:"), "The contact for the active freight route speaks")
	var p := read_slot()
	var v := p.voyage
	for sector in ["cryo", "kharon", "ignis", "thalassa", "xylo", "vespera"]:
		if sector != "cryo":
			check(v.sunday_order(p, sector).is_empty(), "Choose " + sector)
		var good: String = v.Sunday.Freight.LOADS[sector].back()
		check(v.trade(p, good, 1).is_empty(), "Buy the freight for " + sector)
		v.system_id = CampaignState.Atlas.RESCUES.find_key(sector)
		check(v.visit(p, 0).is_empty() and p.depart(sector, true).is_empty(), "Launch " + sector)
		p.phase = "docking"
		p.dock(true)
		if sector != "vespera":
			check(v.trade(p, good, -int(v.cargo[good])).is_empty(), "Settle " + sector)
	if not check(game.store.save_game(p) == OK, "Save last freight landing: " + game.store.message):
		return
	game._continue_campaign()
	game._on_station_tab_requested("sunday")
	await settle("sol-landed")
	check(pilot().voyage.sunday.sol.receipts.size() == 5, "Landing never signs or triggers C2")
	if not click("Open exchange"):
		return
	ui().find_child("Good_grain", true, false).pressed.emit()
	ui().find_child("TradeQuantity", true, false).item_selected.emit(0)
	ui().find_child("SellOrder", true, false).pressed.emit()
	check(read_slot().voyage.sunday.sol.receipts.size() == 6, "Sixth sale persisted before C2")
	skip_watch_film("Theater/hawk/C2.ogv")
	game._on_station_tab_requested("sunday")
	await settle("sol-signed")
	game._continue_campaign()
	await settle()
	check(game.can_process() and pilot().voyage.sunday.sol.receipts.size() == 6, "Continue does not replay the sixth sale")
