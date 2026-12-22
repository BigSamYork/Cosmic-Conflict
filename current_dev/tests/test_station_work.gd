extends SceneTree
## Exercise actual hiring, clock-out, save, recovery and ship purchase.
const Work := preload("res://scripts/station_work.gd")
const Route := preload("res://tests/work_route.gd")
const Fixture := preload("res://tests/pilot_fixture.gd")
var path := "user://station-work-%d.json" % OS.get_process_id()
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
	grades()
	game = load("res://main.tscn").instantiate()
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
		await sale()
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

func apprenticeship() -> bool:
	var newcomer := read_slot()
	check(newcomer.ship.is_empty() and newcomer.voyage.work.reputation == 0 and ui().page == "work", "First checkpoint")
	for blocked in ["chart", "bbs", "exchange", "cantina", "navy", "services"]:
		ui().open(blocked)
		check(ui().page == "work", "Station duties before " + blocked)
	for kind in ["tables", "hallway", "hangar", "bogus"]:
		game._port_order("shift", kind, 0)
		check(game.mode == game.Mode.MARKET and game.modal == null, "Block early " + kind)
	game._port_order("jump", CampaignState.Atlas.HOME - 1, 0)
	game._port_order("enlist", 0, 0)
	game._port_order("buy", "emergency", 0)
	check(pilot().ship == "" and not pilot().voyage.ready(pilot()), "Bypassing disabled controls still requires registration")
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
		check(ui().sound.last_line.begins_with(Work.BRIEFINGS[index+1] + "_"), "Introduce next duty after reload")
		check(saved.credits == wages and is_equal_approx(saved.voyage.board.elapsed, time), "Exactly one payment and clock advance")
	return true

func sale() -> void:
	check(pilot().ship == "" and pilot().credits == 78, "Clearance does not purchase the ship")
	click("Inspect Rook Scout")
	await settle("inspect-rook")
	click("Buy Rook Scout    /    60 CR")
	await settle("new-pilot")
	var p := read_slot()
	check(ui().page == "chart" and p.ship == "rook" and p.voyage.work.registered, "Open the galaxy on registration")
	check(p.credits == 18 and p.earned == 78 and p.spent == 60 and p.purchase_counts.rook == 1, "Pay the crew price once")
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
	game._load_named_game("Newcomer")
	await settle()
	check(ui().page == "work" and pilot().credits == 0 and not pilot().voyage.work.registered, "A named save owns its own credentials")
