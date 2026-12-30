extends SceneTree
## Full tour from the repository root. Require VOYAGE_TOUR_FAILURES=0.
## godot --headless --path current_dev --fixed-fps 60 --quit-after 120000 --script res://tests/test_voyage_tour.gd
## Uses private checkpoints and normal damage, heat, weapons and docking.
## Station wages pay for the first ship. Trade pays for the rest. Hauls call the same
## transaction methods directly to skip animations. Gunnery is automated.
## Add -- --sunday-pay to fly Rill's six relief sorties instead of the rescue tour.
## Add --with-time-slips and use --quit-after 240000 to continue through Nell's six runs.
## Add --with-freight and use --quit-after 360000 for all three rounds.
## Add --with-line and use --quit-after 480000 for full clinic settlement.

const Atlas := preload("res://scripts/star_atlas.gd")
const Voyage := preload("res://scripts/star_voyage.gd")
const Staff := preload("res://tests/work_route.gd")
const HOME := Atlas.HOME
const SIEGE := HOME - 2
const CANCRI := 1550
const LYRAE := 1582
const CETI := 3500
const FORNACIS := 2413
const RESCUE_LEGS := ["ground", "ground_boss", "orbit", "orbit_boss", "asteroids"]

var game: Node3D
var errors := 0
var skirmishes := 0
var sunday := "--sunday-pay" in OS.get_cmdline_user_args()
var full_line := "--with-line" in OS.get_cmdline_user_args()
var checkpoint_path := "user://voyage-tour-%d-%d.json" % [OS.get_process_id(), Time.get_ticks_usec()]

func _initialize() -> void:
	if DisplayServer.get_name() != "headless":
		push_error("Use --headless to skip the cinematic scene change.")
		quit(1)
		return
	call_deferred("run")

func run() -> void:
	Engine.time_scale = 2.0
	seed(1347)
	game = load("res://main.tscn").instantiate()
	game.normal_save_path = checkpoint_path
	game.settings_path = ""
	game.settings.merge({"reduced_effects": true, "graphics_quality": 0, "mute": true, "shake": false}, true)
	root.add_child(game)
	await process_frame
	var private_session: bool = game.normal_save_path == checkpoint_path and not game.automated_session
	if check(private_session, "Use a private player save") and press("NEW OPERATION"):
		await process_frame
		game.salvage_rng.seed = 2055
		game.surface_events.random.seed = 2163
		await tour()
	game.queue_free()
	await process_frame
	for path in [checkpoint_path, checkpoint_path + ".hall-of-fame.json"]:
		if FileAccess.file_exists(path):
			check(DirAccess.remove_absolute(path) == OK, "Remove private test save")
	Engine.time_scale = 1.0
	print("VOYAGE_TOUR_FAILURES=", errors)
	quit(mini(1, errors))

func check(ok: bool, message: String) -> bool:
	if not ok:
		errors += 1
		push_error("FAIL: " + message)
	return ok

func pilot() -> CampaignState:
	return game.campaign

func order(action: String, item: Variant, n := 0) -> void:
	game.hud.port_console.command.emit(action, item, n)

func press(label: String) -> bool:
	for button in game.hud.find_children("*", "Button", true, false):
		if button.is_visible_in_tree() and button.text == label and not button.disabled:
			button.pressed.emit()
			return true
	return check(false, "Unavailable button: " + label)

func verify_checkpoint() -> void:
	var saved := CampaignStore.new(checkpoint_path)
	if check(saved.load_game() == OK, "Read checkpoint: " + saved.message):
		# Compare at the same floating-point precision as the on-disk JSON.
		check(JSON.stringify(saved.state.to_dict()) == JSON.stringify(pilot().to_dict()),
			"Checkpoint disagrees with ship at %s" % Atlas.name_for(pilot().voyage.system_id))

func tour() -> void:
	if not await earn_ship():
		return
	var start := pilot()
	if not check(start != null and start.voyage.enabled and start.voyage.system_id == HOME, "New pilot at Astra"):
		return
	check(start.ship == "rook" and start.credits == 18 and start.voyage.fuel == 20, "Paid for a Rook through station wages")
	check(not start.autopilot and start.shield_capacity() == 0 and start.voyage.drive == 0, "Bare starter equipment")
	verify_checkpoint()
	if sunday:
		if not press("Rill's offer") or not press("Take Rill's coin    /    +1 CR"): return
		start = pilot()
		if not check(start.credits == 19 and start.voyage.sunday != null, "Accept Rill's retainer"): return
		verify_checkpoint()
	game.hud.port_console.open("exchange")
	var tonnes := Voyage.capacity("rook")
	while tonnes > 0 and start.voyage.quote(HOME, "grain", tonnes) > start.credits:
		tonnes -= 1
	if not check(tonnes > 0, "Crew sale leaves enough for the first load of grain"):
		return
	order("trade", "grain", tonnes)
	check(pilot().voyage.hold_used() == tonnes, "Load the small hold")
	await jump(HOME - 1)
	if errors: return
	game.hud.port_console.open("exchange")
	order("trade", "grain", -tonnes)
	check(pilot().credits > start.credits and pilot().voyage.hold_used() == 0, "Sell one tonne at Caph")
	if sunday and not check(pilot().voyage.sunday.lesson_done and pilot().credits == 34, "Real Caph sale opens the six kitchens"):
		return
	if not build_capital():
		return
	print("TOUR_TRADE net=", pilot().credits - start.credits, " CR including fuel")
	equip()
	if sunday:
		if not errors:
			await kitchens()
		if not errors and ("--with-time-slips" in OS.get_cmdline_user_args() or "--with-freight" in OS.get_cmdline_user_args() or full_line):
			game._on_station_tab_requested("sunday")
			if not press("Start Round II    /    Two Clocks"): return
			verify_checkpoint()
			await kitchens(2)
		if not errors and ("--with-freight" in OS.get_cmdline_user_args() or full_line):
			game._on_station_tab_requested("sunday")
			if not press("Start Round III    /    The Last Tank"): return
			verify_checkpoint()
			await kitchens(3)
		if not errors and full_line:
			await return_trip()
		return
	var trade_income := pilot().earned
	verify_checkpoint()
	if errors: return
	await jump(SIEGE)
	if errors: return
	check(pilot().voyage.encounters.get(str(SIEGE)) == "Siege" and pilot().hull < pilot().hull_capacity(),
		"Survive the siege with real damage")
	repair()
	for goal: int in Atlas.RESCUES:
		await rescue(goal)
		if errors: return
	check(pilot().earned == trade_income + 8000, "Five regular rescues plus the final 3,000 CR award")
	await debrief()

func kitchens(chapter := 1) -> void:
	var timing := chapter == 2
	var freight := chapter == 3
	for goal: int in Atlas.RESCUES:
		var sector: String = Atlas.RESCUES[goal]
		var good: String = Voyage.Sunday.Watch.LOADS[sector] if timing else Voyage.Sunday.LOADS[sector].back()
		if freight:
			good = Voyage.Sunday.Freight.LOADS[sector].back()
		var tonnes := 3 if freight and sector in ["vespera", "xylo"] else 1
		var before := pilot().voyage.sunday.photos.size()
		game._on_station_tab_requested("sunday")
		var key := game.hud.port_console.find_child(("Freight_" if freight else "Time_" if timing else "Kitchen_") + sector, true, false) as Button
		if not check(key != null and not key.disabled, "Kitchen choice for " + sector): return
		key.pressed.emit()
		game._on_station_tab_requested("exchange")
		if freight:
			# The tractor has collected salvage across the earlier twelve flights.
			# Sell it at the local bid before measuring this account's cash flow.
			for salvage in ["ore", "scrap"]:
				var held := int(pilot().voyage.cargo.get(salvage, 0))
				if held > 0:
					order("trade", salvage, -held)
					if not check(not pilot().voyage.cargo.has(salvage), "Unload " + salvage): return
					print("SOL_YARD ", sector, " sold=", held, " t ", salvage)
		var start := pilot().credits
		order("trade", good, tonnes)
		if not check(pilot().voyage.sunday.stage == Voyage.Sunday.Stage.LOADED,
				"Buy cargo for %s: %s / %d CR / hold %s" % [sector, game.hud.port_console.error_text, start, pilot().voyage.cargo]): return
		for step in 32:
			var v := pilot().voyage
			if v.system_id == goal: break
			var via := v.recommend()
			if not check(via >= 0 and via != v.system_id, "Legal kitchen route to " + sector): return
			await jump(via)
			if errors: return
			repair()
		game._on_station_tab_requested("system")
		var wallet := pilot().credits
		if not press("Launch freight flight" if freight else "Launch timing run" if timing else "Launch relief flight"): return
		await fly(RESCUE_LEGS)
		if errors: return
		var arrival := pilot().voyage
		check(arrival.sunday.photos.size() == before and pilot().credits == wallet and pilot().cleared_sectors.is_empty(),
			"Docking earns neither a signature nor a rescue award")
		if timing:
			var slip := arrival.sunday.nell.slip(sector)
			if not check(not slip.is_empty() and slip.arrival > slip.combat_end and slip.combat_end > slip.rejoin
					and slip.rejoin > slip.fork and slip.fork > slip.out, "Two observed clock readings: " + sector): return
			check(slip.slot >= 0 and slip.sale == 0 and game.hud.station_page() == "sunday", "Timing precedes the sale")
			print("NELL_SLIP ", sector, " actual_ms=", slip.arrival - slip.out, " payroll_ms=", slip.arrival - slip.combat_end, " shortcut=", slip.shortcut)
			verify_checkpoint()
			game._on_station_tab_requested("exchange")
			order("trade", good, -slip.slot - 1)
			check(pilot().voyage.sunday.nell.slip(sector).sale > 0, "Record actual sale separately")
			verify_checkpoint()
			repair()
			continue
		if not check(game.hud.station_page() == "exchange", "Return to the exchange"): return
		if freight:
			if not check(arrival.sunday.sol.receipt(sector).is_empty(), "No receipt before exchange"): return
			order("trade", good, -tonnes)
			verify_checkpoint()
			var receipt := pilot().voyage.sunday.sol.receipt(sector)
			if not check(not receipt.is_empty() and receipt.sold == tonnes, "Receipt for " + sector): return
			var net := Voyage.Sunday.Freight.net(receipt)
			check(net == pilot().credits - start, "Sol's cash result matches Kit's actual transactions")
			print("SOL_RECEIPT ", sector, " tonnes=", tonnes, " fuel=", receipt.fuel, " cash=", net)
			repair()
			continue
		order("trade", good, -1)
		verify_checkpoint()
		if not check(pilot().voyage.sunday.photos.size() == before + 1 and pilot().voyage.sunday.photos.back() == sector,
			"Sign the local kitchen after its exchange sale"): return
		print("KITCHEN_SIGNED ", sector, " ", before + 1, "/6")
		repair()
	check(pilot().tour_result.is_empty() and pilot().voyage.sunday.watch_good == "silk", "No legacy campaign award")
	if timing:
		check(pilot().voyage.sunday.nell.slips.size() == 6 and pilot().voyage.sunday.photos.size() == 6, "Both rounds persist")
	if freight:
		check(pilot().voyage.sunday.sol.receipts.size() == 6 and pilot().voyage.sunday.nell.slips.size() == 6, "Six signed freight accounts")

func return_trip() -> void:
	game._on_station_tab_requested("sunday")
	if not press("Start Round IV    /    The Return Trip"): return
	verify_checkpoint()
	for goal: int in Atlas.RESCUES:
		var sector: String = Atlas.RESCUES[goal]
		game._on_station_tab_requested("sunday")
		var key := game.hud.port_console.find_child("Crew_" + sector, true, false) as Button
		if not check(key != null, "Crew choice " + sector): return
		key.pressed.emit()
		for step in 32:
			var v := pilot().voyage
			if v.system_id == goal: break
			var via := v.recommend()
			if not check(via >= 0 and via != v.system_id, "Legal crew route to " + sector): return
			await jump(via)
			if errors: return
			repair()
		game._on_station_tab_requested("sunday")
		var cash := pilot().credits
		if not press("Launch crew trial"): return
		await fly(["ground", "ground_boss", "orbit"])
		if errors: return
		verify_checkpoint()
		var line := pilot().voyage.sunday.jo
		if not check(pilot().credits == cash + line.ADVANCE and sector in line.advances, "One advance only"): return
		print("LINE_TRIAL ", sector, " signatures=", line.crews.size(), " phase=", line.phase)
		if line.phase == line.Phase.UNLOADED:
			if not check(line.crews.size() == 5 and press("Answer distress call"), "Only five lights before rescue"): return
			if not press("Take the guns    /    Cover Jo's pickup"): return
			await fly(["orbit"])
			if errors: return
			verify_checkpoint()
			if not check(pilot().voyage.sunday.jo.patient == "Jo", "Jo recovered the patient"): return
			if not press("Open Trade    /    Clinic") or not press("Release Gant to clinic"): return
			verify_checkpoint()
			check(pilot().credits == cash + line.ADVANCE + 1 and pilot().voyage.sunday.jo.crews.size() == 6,
				"Tuesday credit and final signature")
			print("LINE_COMPLETE ", pilot().voyage.sunday.jo.statement)
		else:
			check(sector in line.crews, "Trial assigned to actual crew")
			game._on_station_tab_requested("exchange")
			repair()

func earn_ship() -> bool:
	if not check((pilot().ship == "rook" if sunday else pilot().ship.is_empty()) and not pilot().voyage.work.registered and pilot().credits == 0, "Start unknown"):
		return false
	for kind: String in Voyage.SHIFTS:
		for n in 2:
			if not check(Staff.complete_shift(game, kind), "Work a full " + kind + " shift"):
				return false
			await process_frame
			verify_checkpoint()
		print("TOUR_CREW ", kind, " rep=", pilot().voyage.work.reputation, " CR=", pilot().credits)
	if not press("Inspect Rook Scout"):
		return false
	await process_frame
	if not press("Repair Rook Scout    /    60 CR" if sunday else "Buy Rook Scout    /    60 CR"):
		return false
	await process_frame
	return true

func haul(destination: int, good := "") -> bool:
	var p := pilot()
	var v := p.voyage
	var amount := Voyage.capacity(p.ship)
	if not good.is_empty():
		while amount > 0 and v.quote(v.system_id, good, amount) > p.credits:
			amount -= 1
		if not check(amount > 0 and v.trade(p, good, amount).is_empty(), "Purchase " + good): return false
	if not check(v.jump(p, destination).is_empty() and v.ready(p), "Trade run to " + Atlas.name_for(destination)): return false
	if not good.is_empty() and not check(v.trade(p, good, -amount).is_empty(), "Sell " + good): return false
	if not check(v.refuel(p, Voyage.TANK - v.fuel).is_empty(), "Restore fuel after each haul"): return false
	return check(p.credits == p.earned - p.spent and v.hold_used() == 0, "Balance the trading ledger")

# The first Caph sale doesn't quite cover a tonne of alloy. Travel home
# empty once, then fill both legs as the balance and the tank permit.
func build_capital() -> bool:
	var p := pilot()
	var v := p.voyage
	for leg in 10:
		var home := v.system_id == HOME
		var good := "grain" if home else "alloy"
		if home and v.fuel < 8:
			var units := Voyage.TANK - v.fuel if p.credits > 150 else 8
			if not check(v.refuel(p, units).is_empty(), "Pay for both legs at Astra"): return false
		var amount := v.capacity(p.ship)
		while amount > 0 and v.quote(v.system_id, good, amount) > p.credits:
			amount -= 1
		if amount and not check(v.trade(p, good, amount).is_empty(), "Load local exports"): return false
		if not check(v.jump(p, HOME - 1 if home else HOME).is_empty() and v.ready(p), "Return trade leg"): return false
		if amount and not check(v.trade(p, good, -amount).is_empty(), "Sell local exports"): return false
		if home and p.credits > 200 and v.fuel >= 4:
			return check(game.store.save_game(p) == OK, "Save early trading profits")
	return check(false, "Unable to finance longer routes")

func outfit(items: Array, reserve: int) -> void:
	# The first circuit fits the starter drive. Reaching the more profitable
	# medicine and silk circuit requires upgrading it and crossing a rift.
	var early := pilot().voyage.system_id == CANCRI
	for item: String in items:
		var cost := pilot().price(item)
		while pilot().credits < cost + reserve:
			if not check(pilot().voyage.jumps < 1500, "Cannot finance " + item): return
			if early:
				if not haul(LYRAE, "machinery") or not haul(CANCRI, "liquor"): return
			else:
				if not haul(FORNACIS, "silk") or not haul(CETI, "meds"): return
		var left := pilot().credits - cost
		if item in ["autopilot", "drive"]:
			game._on_station_tab_requested("sector")
			game.hud.port_console.open("services")
			order("buy", item)
		else:
			game._on_station_tab_requested("market")
			game.hud.purchase_requested.emit(item)
		game._finish_installation()
		if not check(pilot().credits == left, "Pay for " + item): return
		print("TOUR_PURCHASE ", item, " after ", pilot().voyage.jumps, " jumps, balance ", left)
		verify_checkpoint()

func equip() -> void:
	pilot().assisted = true # Automated gunnery belongs in the assisted rankings.
	if not haul(1551) or not haul(CANCRI, "liquor"): return
	outfit(["shield", "autopilot", "tractor", "hawk", "drive"], 800)
	if errors or not haul(493) or not haul(2509) or not haul(CETI): return
	outfit(["primary", "armor", "cooling", "titan", "drive", "bastion", "shield", "primary", "armor", "cooling", "drive"], 4000)
	if errors or not haul(2509) or not haul(HOME - 1): return
	check(pilot().ship == "bastion" and pilot().voyage.drive == 3 and pilot().autopilot, "Late-game ship installed")
	check(pilot().voyage.jumps > 200, "Advanced drives require sustained trading")
	if not check(game.store.save_game(pilot()) == OK, "Save return to Caph"): return
	game.show_title()
	if not press("CONTINUE"): return
	print("TOUR_TRADING jumps=", pilot().voyage.jumps, " balance=", pilot().credits, " CR")

func repair() -> void:
	var cost := CampaignState.REPAIR_RATE * ceili(pilot().hull_capacity() - pilot().hull)
	if cost == 0: return
	var left := pilot().credits - cost
	order("buy", "repair")
	game._finish_installation()
	check(pilot().credits == left and pilot().hull == pilot().hull_capacity(), "Hull work must be paid for")
	print("TOUR_REPAIR ", cost, " CR")
	verify_checkpoint()

func jump(destination: int) -> void:
	var v := pilot().voyage
	var from := v.system_id
	var cost := Atlas.fuel_for(from, destination)
	if v.fuel < cost:
		var units := v.tank_capacity(pilot().ship) - v.fuel
		var left := pilot().credits - Voyage.fuel_price(from) * units
		order("fuel", units)
		check(pilot().credits == left and pilot().voyage.fuel == v.tank_capacity(pilot().ship), "Pay for fuel")
	var wallet := pilot().credits
	var reserve := pilot().voyage.fuel - cost
	var threat := v.danger(destination)
	game.hud.port_console.open("chart")
	game.hud.port_console._choose_on_map(destination)
	var drive := game.hud.port_console.find_child("EngageDrive", true, false) as Button
	if not check(drive != null and not drive.disabled, "Chart jump to " + Atlas.name_for(destination)): return
	drive.pressed.emit()
	print("TOUR_JUMP ", from, " -> ", destination, " fuel=", reserve, " threat=", threat)
	if not check(game.mode == game.Mode.JUMP and pilot().voyage.threat == threat, "Start jump"): return
	verify_checkpoint()
	await fly([] if threat.is_empty() else ["orbit"])
	if errors: return
	var landed := pilot().voyage
	check(landed.system_id == destination and landed.jumps == v.jumps + 1 and landed.fuel == reserve, "Spend fuel once")
	check(pilot().credits == wallet and landed.run.is_empty(), "Dock without combat income")
	verify_checkpoint()

func rescue(goal: int) -> void:
	var sector: String = Atlas.RESCUES[goal]
	if not check(pilot().voyage.known(goal), "Missing beacon for " + sector): return
	order("plot", goal)
	for step in 32:
		var v := pilot().voyage
		if v.system_id == goal: break
		var via := Atlas.next_hop(v.system_id, goal, v.jump_range(), v.board.has_permit)
		if not check(via >= 0 and via == v.recommend(), "Legal route to " + sector): return
		await jump(via)
		if errors: return
		repair()
	if not check(pilot().voyage.here().story == sector, "Reach " + sector): return
	var wallet := pilot().credits
	var fee := 3000 if pilot().cleared_sectors.size() == 5 else 1000
	if not press("DISTRESS SIGNAL"): return
	if not press("Launch rescue"): return
	await fly(RESCUE_LEGS)
	if errors: return
	var dock := pilot()
	print("TOUR_DOCK ", sector, " result=", dock.last_result, " hull=", dock.hull, " cargo=", dock.voyage.cargo)
	check(dock.credits == wallet + fee and dock.debrief.rescue == fee and dock.voyage.wanted == 0, "Pay the correct fee once for " + sector)
	check(sector in dock.cleared_sectors and sector in dock.home_manifest, "Rescue complete for " + sector)
	verify_checkpoint()
	if dock.tour_result.is_empty():
		if dock.cleared_sectors.size() == 3:
			game.show_title()
			if not press("CONTINUE"): return
			check(pilot().cleared_sectors == dock.cleared_sectors, "Resume the same three rescues")
			verify_checkpoint()
		game._on_station_tab_requested("sector")
		repair()

func fly(legs: Array) -> void:
	var seen: Array[String] = []
	var deadline := Engine.get_physics_frames() + 40_000
	while game.mode in [game.Mode.JUMP, game.Mode.TRANSITION, game.Mode.FLIGHT]:
		if not check(Engine.get_physics_frames() < deadline, "Travel timed out"): return
		if game.mode == game.Mode.FLIGHT:
			seen.append(pilot().phase)
			await fly_leg()
			if errors: return
		else:
			await physics_frame
	check(seen == legs and game.mode in [game.Mode.MARKET, game.Mode.CAMPAIGN_COMPLETE],
		"Unexpected landing after %s in %s (%s) %s" % [seen, pilot().sector, pilot().last_result, game.store.message])

func evade_storm() -> void:
	# A direct lightning strike on Thalassa can destroy a fully plated
	# Bastion. Roll as a nearby warning expires, covering the three strokes.
	if game.flight.evade_cooldown > 0.0:
		return
	for field: StormLightning in game.lightning_fields:
		var until := field.WARNING - fposmod(field.age + field.phase, field.CYCLE)
		if until > 0.26 or until < -0.53 or game.camera.global_position.distance_to(field.to_global(field.landing)) > 64.0:
			continue
		var command := InputEventAction.new()
		command.action = "barrel_roll"
		command.pressed = true
		game._unhandled_input(command)
		return

func fly_leg() -> void:
	var state := pilot()
	var flight := game.flight as FlightState
	var field := game.mission_world as MissionWorld
	var defeated: Array[int] = []
	var expected := 0
	check(not game.god_mode and not game.one_hit_kill and not game.zero_heat and not game.infinite_ammo,
		"Normal damage, weapons, heat and ammo")
	if state.phase == "orbit":
		defeated = field.defeated
		expected = field.remaining_enemies()
		check(expected > 0, "Orbit starts with live enemies")
		if state.voyage.threat == "Siege":
			check(field.wave_limit == 4 and field.health_scale > 1, "Four reinforced siege waves")
		if state.voyage.run == "skirmish":
			skirmishes += 1
			check(expected == state.voyage.waves() * MissionWorld.WAVE_SIZE, "Every encounter wave present")
		if not flight.autopilot_active:
			var command := InputEventAction.new()
			command.action = "autopilot"
			command.pressed = true
			game._unhandled_input(command)
		check(flight.autopilot_active, "Use purchased autopilot")
	if field:
		# Repeat the same random crossing hazards using the normal initial draws.
		field.event_rng.seed = 1024
		field.crossing_clock = field.event_rng.randf_range(8, 15)
		field.next_meteor = field.event_rng.randf() < 0.5
	while game.mode == game.Mode.FLIGHT and flight == game.flight:
		if flight.elapsed > 160 or Engine.get_physics_frames() >= (480_000 if full_line else 230_000):
			if game.line_escort != null:
				print("LINE_STALL ", game.line_escort.prompt, " offset=", flight.offset, " target=", flight.steering_target())
			check(false, "Stalled in %s / %s" % [state.sector, state.phase])
			break
		if state.phase.begins_with("ground"):
			evade_storm()
			var stick := sin(flight.elapsed * 1.4) * 0.20
			if game.surface_events.warning():
				var obstacle: Vector3 = game.camera.to_local(game.surface_events.effect.global_position)
				stick = 0.29 if obstacle.x < 0.0 else -0.29
			Input.action_press("strafe_left", maxf(0.0, -stick))
			Input.action_press("strafe_right", maxf(0.0, stick))
			Input.action_press("strafe_up", 0.38)
		game._automated_aim()
		if game.line_escort != null and game.line_escort.tracking:
			Input.action_release("primary")
			# The orbital stick is progressive: .21 gives 3.04 m, .38 overshoots the ring.
			var scooping: bool = is_instance_valid(game.line_escort.pod)
			Input.action_press("strafe_left", 0. if scooping else .21)
			Input.action_press("strafe_right", .24 if scooping else 0.)
			Input.action_press("strafe_up", .115 if scooping else .06)
		if is_instance_valid(game.rescue_convoy):
			game._track_escort(game._flight_view())
			if game.hud.friendly_aim:
				Input.action_release("primary")
		await physics_frame
	for control in ["primary", "strafe_left", "strafe_right", "strafe_up"]:
		Input.action_release(control)
	if expected > 0:
		check(defeated.size() == expected, "All hostiles eliminated")

func debrief() -> void:
	for tick in 1200:
		if game.hud.mode == "campaign_result": break
		await process_frame
	if not check(game.hud.mode == "campaign_result", "Results after homecoming"): return
	var end := pilot()
	var totals := end.tour_totals()
	print("TOUR_TOTALS jumps=", end.voyage.jumps, " skirmishes=", skirmishes, " frames=", Engine.get_process_frames(), " totals=", totals)
	check(end.tour_result.totals == totals and totals.sorties == 6 and totals.bosses == 12, "Six rescues, twelve bosses")
	check(totals.ejections == 0 and totals.hull_damage > 0 and totals.shots > 0 and totals.minerals > 0,
		"Shots, damage and salvage recorded with no ship lost")
	verify_checkpoint()
	if not press("CONTINUE / BEGIN TOUR 2") or not press("RECORD RESULT AND BEGIN NEXT TOUR"): return
	var hall := game._hall_store() as HallOfFameStore
	check(hall.load_records() == OK and hall.ranked(true).size() == 1 and hall.ranked(false).is_empty(), "Assisted hall only")
	game.show_title()
	if not press("CONTINUE"): return
	var next := pilot()
	check(next.tour == 2 and next.cleared_sectors.is_empty() and next.tour_totals().sorties == 0, "Reload fresh tour")
	check(next.credits == end.credits and next.totals() == end.totals(), "Keep wallet and lifetime stats")
	check(JSON.stringify(next.voyage.to_dict()) == JSON.stringify(end.voyage.to_dict()), "Keep exploration and cargo")
	check(next.ship == end.ship and next.primary_level == 2 and next.shield_level == 2 and next.autopilot, "Keep equipment")
	verify_checkpoint()
