extends SceneTree
## Check Rill's ledger alongside the stock customs and market rules.
const Atlas := preload("res://scripts/star_atlas.gd")
const Fixture := preload("res://tests/pilot_fixture.gd")
const SUPPLIER := 2343
var failures := 0

func check(ok: bool, why: String) -> void:
	if not ok:
		push_error(why)
		failures += 1

func first_run() -> CampaignState:
	var p := Fixture.docked()
	p.credits = 18
	var v := p.voyage
	check(v.sunday_order(p, "retainer").is_empty() and p.credits == 19, "The retainer is one credit")
	check(not v.sunday_order(p, "retainer").is_empty() and not v.sunday_order(p, "ignis").is_empty(),
		"No double retainer or pre-lesson reservation")
	check(v.trade(p, "grain", 1).is_empty() and v.jump(p, Atlas.HOME - 1).is_empty(), "Buy Astra Grain and fly to Caph")
	p = p.copy()
	v = p.voyage
	check(v.trade(p, "grain", -1).is_empty() and p.credits == 34 and v.fuel == 16, "The first leg pays the actual exchange bid")
	check(v.sunday.lesson_done and v.sunday.photos.is_empty() and not v.sunday_order(p, "retainer").is_empty(),
		"The lesson opens the six routes, never a seventh photograph")
	return p.copy()

func reservations() -> void:
	var p := first_run()
	var v := p.voyage
	p.reward(600)
	v.waypoint = Atlas.HOME
	check(v.sunday_order(p, "ignis").is_empty() and v.free_hold("rook") == 3 and v.waypoint == Atlas.HOME, "Reserve a real tonne without overwriting a waypoint")
	check(not v.trade(p, "grain", 4).is_empty() and v.hold_used() == 0, "Cannot spend the empty tonne")
	check(v.add_cargo("rook", "grain", 1) == 1 and v.sunday.slot < 0, "Recovered goods do not count as purchases")
	check(v.trade(p, "grain", 2).is_empty() and v.sunday.slot == 1, "First paid tonne sits behind salvage")
	check(v.add_cargo("rook", "ore", 1) == 0, "Mining cannot fill the reserve")
	check(v.remove_cargo("grain", 1) and v.sunday.slot == 0, "FIFO removes the older tonne only")
	check(not p.depart("ignis", true).is_empty() and not p.flying_relief(), "No remote sortie")
	check(v.sunday_order(p, "").is_empty() and v.free_hold("rook") == 2 and v.sunday.slot == -1,
		"Releasing the bay keeps cargo and discards the previous proof")
	check(v.sunday_order(p, "cryo").is_empty() and v.trade(p, "machinery", 1).is_empty(), "Pin another client")
	p.eject()
	check(p.copy().voyage.sunday.pin.is_empty() and v.sunday.lesson_done, "Ship loss drops the active lot, not the lesson")
	check(p.purchase("emergency").is_empty() and v.sunday_order(p, "ignis").is_empty() and v.free_hold(p.ship) == 1,
		"One reserved tonne on the recovery hull")

func kitchen_watch() -> void:
	var p := first_run()
	var v := p.voyage
	p.reward(700)
	v.system_id = SUPPLIER
	v.visited.append(SUPPLIER)
	v.visit(p, 0)
	var id: int = Atlas.RESCUES.find_key("kharon")
	check(v.sunday_order(p, "kharon").is_empty() and v.trade(p, "firearms", 1).is_empty() and v.jump(p, id).is_empty(),
		"Buy the orchard load at a lawful supplier")
	var seized := p.copy()
	check(seized.voyage.customs(seized, "caught").is_empty() and seized.copy().voyage.sunday.slot == -1,
		"Confiscation invalidates only the cargo proof")
	check(v.customs(p, "evaded").is_empty(), "Reach Sun Dial")
	var early := p.copy()
	check(early.voyage.trade(early, "firearms", -1).is_empty() and early.voyage.sunday.photos.is_empty(),
		"No photograph without the local flight")
	var cash := p.credits
	check(p.depart("kharon", true).is_empty() and not p.first_rescue(), "Relief is not a rescue")
	p = p.copy()
	p.phase = "docking"
	p.dock(true)
	p = p.copy()
	v = p.voyage
	check(p.credits == cash and p.cleared_sectors.is_empty() and v.sunday.photos.is_empty(), "Flight does not settle the job")
	var missing := p.to_dict()
	missing.voyage.sunday.slot = 1
	check(not CampaignState.new().restore(missing).is_empty(), "Reject a non-existent tonne")
	var wrong := p.copy()
	wrong.voyage.orbit = 1
	check(wrong.voyage.trade(wrong, "firearms", -1).is_empty() and wrong.voyage.sunday.photos.is_empty(), "Wrong orbit sale is only a trade")
	check(v.trade(p, "firearms", -1).is_empty() and v.wanted_here(id) and v.sunday.watch_good == "firearms",
		"An illegal delivery still creates a local warrant")
	p = p.copy()
	check(p.voyage.sunday.photos == ["kharon"] and not p.voyage.sunday_order(p, "kharon").is_empty(),
		"Only one signed photograph for Kharon")
	var forged := p.to_dict()
	forged.voyage.sunday.photos.append("kharon")
	check(not CampaignState.new().restore(forged).is_empty(), "Reject duplicate evidence")

func _initialize() -> void:
	reservations()
	kitchen_watch()
	var destination: int = Atlas.RESCUES.find_key("kharon")
	var pilot := Fixture.docked()
	var v := pilot.voyage
	# Isolate the last local leg. This does not grant a route across the rifts.
	pilot.credits = 500
	v.system_id = SUPPLIER
	v.visited.append(SUPPLIER)
	v.visit(pilot, 0)
	print("WINDFALL ", Atlas.name_for(SUPPLIER), " to ", Atlas.name_for(destination), " / ", Atlas.FACTIONS[Atlas.faction(destination)],
		" / ", Atlas.law(destination), " / fuel=", Atlas.fuel_for(SUPPLIER, destination),
		" / buy=", v.quote(SUPPLIER, "firearms", 1), " / bid=", v.quote(destination, "firearms", -1))
	check(v.banned(destination, "firearms") and not v.banned(destination, "silk"), "Kharon bans Firearms but accepts Spore silk")
	check(v.trade(pilot, "firearms", 1).is_empty() and v.jump(pilot, destination).is_empty() and v.run == "customs", "An actual purchase and jump trigger inspection")
	check(not v.trade(pilot, "firearms", -1).is_empty(), "No sale before clearance")
	var elapsed := v.board.elapsed
	var cash := pilot.credits
	for decision in ["evaded", "bribe", "surrender", "caught", "run"]:
		var p := pilot.copy()
		var arrival := p.voyage
		check(arrival.customs(p, decision).is_empty(), "Inspection: " + decision)
		if decision == "run":
			check(arrival.run == "skirmish" and not arrival.ready(p), "Breaking the cordon forces combat")
			continue
		if decision in ["evaded", "bribe"]:
			check(p.credits == cash - (40 if decision == "bribe" else 0), "The inspector charges only on payment")
			check(arrival.trade(p, "firearms", -1).is_empty() and arrival.wanted_here(destination), "The prohibited sale creates a warrant")
			check(not arrival.trade(p, "firearms", -1).is_empty(), "One tonne cannot be sold twice")
			continue
		if decision == "caught":
			p = p.copy()
			arrival = p.voyage
			check(arrival.run == "jail" and arrival.customs(p, "release").is_empty(), "Release from the restored seizure checkpoint")
		check(arrival.board.elapsed == elapsed + (120 if decision == "caught" else 0), "Charge custody time once only")
		check(p.credits == cash and not arrival.cargo.has("firearms") and not arrival.trade(p, "firearms", 1).is_empty(), "No refund, local replacement or retained goods")
		check(arrival.jump(p, SUPPLIER).is_empty() and arrival.run == "skirmish", "Revisiting the supplier still requires a fight")
		arrival.finish_run(p)
		check(arrival.refuel(p, 1).is_empty() and arrival.trade(p, "silk", 1).is_empty(), "Use the exchange to fund a legal retry")
		check(arrival.jump(p, destination).is_empty() and arrival.trade(p, "silk", -1).is_empty() and not arrival.wanted_here(destination), "The alternate sale needs no customs exemption")
	print("SUNDAY_WINDFALL_FAILURES=", failures)
	quit(mini(1, failures))
