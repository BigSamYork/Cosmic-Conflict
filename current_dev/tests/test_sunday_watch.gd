extends SceneTree
## Use -- --sunday-pay --with-watch-takes to validate the optional pack too.
const Fixture := preload("res://tests/pilot_fixture.gd")
const Atlas := preload("res://scripts/star_atlas.gd")
const Watch := preload("res://scripts/sunday_watch.gd")
const Takes := preload("res://scripts/sunday_takes.gd")
var failures := 0

func check(ok: bool, reason: String) -> void:
	if not ok:
		push_error(reason)
		failures += 1

func round_one() -> CampaignState:
	var p := Fixture.docked()
	p.reward(2300)
	var v := p.voyage
	check(v.sunday_order(p, "retainer").is_empty(), "Take Rill's coin")
	check(not v.sunday_order(p, "nell").is_empty(), "No early handoff")
	v.visited.append(Atlas.HOME - 1)
	v.hints.erase(Atlas.HOME - 1)
	v.visits[str(Atlas.HOME - 1)] = 1
	v.sunday.lesson_done = true
	for id: int in Atlas.RESCUES:
		v.hints.erase(id)
		v.visited.append(id)
		v.visits[str(id)] = 1
		v.sunday.photos.append(Atlas.RESCUES[id])
	v.sunday.watch_good = "firearms"
	p.stats.sorties = 6
	p.sortie_id = 7
	p.settled_sortie_id = 7
	return p.copy()

func timing(p: CampaignState, sector: String, shortcut: bool) -> CampaignState:
	var v := p.voyage
	var good: String = Watch.LOADS[sector]
	check(v.sunday_order(p, sector).is_empty(), "Select " + sector)
	check(v.free_hold(p.ship) == v.capacity(p.ship), "Nell does not reserve a tonne")
	check(v.trade(p, good, 1).is_empty(), "Purchase " + good)
	v.system_id = Atlas.RESCUES.find_key(sector)
	check(v.visit(p, 0).is_empty() and p.depart(sector, true).is_empty(), "Launch timing run")
	p.phase = "ground"
	v.board.elapsed += 30.
	v.sunday.nell.fork(shortcut, v.board.elapsed)
	check(is_equal_approx(v.sunday.nell.pace(), 1. if shortcut else .8), "Different actual lane pace")
	v.board.elapsed += 18.
	v.sunday.nell.advance(Watch.FIRST_GATE, Vector2.ZERO, v.board.elapsed)
	v.board.elapsed += 23.
	v.sunday.nell.advance(Watch.SECOND_GATE, Vector2.ZERO, v.board.elapsed)
	v.board.elapsed += 14.
	v.sunday.nell.advance(GroundRoute.REJOIN, Vector2.ZERO, v.board.elapsed)
	p.phase = "orbit"
	var restored := CampaignState.new()
	var error := restored.restore(JSON.parse_string(JSON.stringify(p.to_dict())))
	check(error.is_empty(), "Restore the real split: " + error)
	v = restored.voyage
	v.board.elapsed += 110.
	v.sunday.nell.cleared(v.board.elapsed)
	v.board.elapsed += 61.
	restored.phase = "docking"
	restored.dock(true)
	var next := restored.copy()
	var slip := next.voyage.sunday.nell.slip(sector)
	check(slip.arrival - slip.out == 256000 and slip.arrival - slip.combat_end == 61000, "Both clock readings, including slow approaches")
	check(slip.sale == 0 and slip.slot == 0 and slip.shortcut == shortcut, "Timing signs before the exchange")
	check(not next.voyage.sunday_order(next, sector).is_empty(), "No duplicate ticket")
	return next

func freight(p: CampaignState) -> void:
	var v := p.voyage
	check(v.sunday_order(p, "sol").is_empty() and not v.sunday_order(p, "sol").is_empty(), "One handoff to Sol")
	check(v.sunday_order(p, "vespera").is_empty(), "Choose Volt's grain run")
	check(v.add_cargo(p.ship, "grain", 1) == 1, "Carry an older salvage tonne")
	var cash := p.credits
	check(v.trade(p, "grain", 3).is_empty() and v.sunday.slot == 1, "Three new tonnes behind salvage")
	check(v.refuel(p, 15).is_empty(), "Record a real refuel")
	p.hull -= 14
	check(p.purchase("repair").is_empty(), "Record paid hull work only")
	v.system_id = Atlas.RESCUES.find_key("vespera")
	v.visit(p, 0)
	var early := p.copy()
	early.voyage.trade(early, "grain", -4)
	check(early.voyage.sunday.sol.receipts.is_empty(), "No freight signature for an unflown sale")
	check(p.depart("vespera", true).is_empty() and not p.timing_run(), "Freight does not reopen the watch")
	p = p.copy()
	p.phase = "docking"
	p.dock(true)
	v = p.voyage
	var old := v.quote(v.system_id, "grain", -1)
	var bid := v.quote(v.system_id, "grain", -4) - old
	check(v.trade(p, "grain", -2).is_empty() and v.sunday.sol.lot.sold == 1, "Count only the paid slice")
	var bad := p.to_dict()
	bad.voyage.sunday.sol.lot.prices[1] += 1
	check(not CampaignState.new().restore(bad).is_empty(), "Reject swapped FIFO price")
	var partial := CampaignState.new()
	check(partial.restore(JSON.parse_string(JSON.stringify(p.to_dict()))).is_empty(), "Restore an incomplete receipt")
	p = partial
	v = p.voyage
	check(v.trade(p, "grain", -2).is_empty() and v.sunday.sol.receipts.size() == 1, "Only the last tonne signs")
	var signed := p.copy().voyage.sunday.sol.receipt("vespera")
	check(signed.proceeds == bid and signed.repairs == 70 and signed.pump > 0, "Marginal sales and real paid costs")
	var net := v.Sunday.Freight.net(signed)
	check(net < 0 and net == p.credits - cash - old, "A loss survives reload without compensation")
	check(not v.sunday_order(p, "vespera").is_empty(), "No repeat payment")
	bad = p.to_dict()
	bad.voyage.sunday.sol.receipts.append(signed)
	check(not CampaignState.new().restore(bad).is_empty(), "Reject duplicate receipt")
	check(v.sunday_order(p, "ignis").is_empty(), "Choose Kiln Ro's order")
	v.system_id = v.Sunday.Freight.ALCOR
	v.hints.erase(v.system_id)
	v.visited.append(v.system_id)
	v.visit(p, 0)
	check(v.trade(p, "relics", 1).is_empty() and v.sunday.stage == v.Sunday.Stage.LOADED, "Relics purchased legally at Alcor")
	var next_port := -1
	for id in Atlas.nearby(v.system_id, v.jump_range()):
		if v.banned(id, "relics") and v.board.has_permit(id) and Atlas.fuel_for(v.system_id, id) <= v.fuel:
			next_port = id
			break
	var before := v.fuel
	check(next_port >= 0 and "legal freight" in v.jump(p, next_port) and before == v.fuel, "No illegal relic stop or fuel charge")
	p.eject()
	check(p.copy().voyage.sunday.sol.lot.is_empty() and v.sunday.sol.receipts.size() == 1, "Loss clears stock but not signed history")

func _initialize() -> void:
	var p := round_one()
	var original := p.voyage.sunday.photos.duplicate()
	check(p.voyage.sunday.nell == null and p.voyage.sunday_order(p, "nell").is_empty(), "Start from a version-one save")
	check(not p.voyage.sunday_order(p, "nell").is_empty(), "Never reopen the handoff")
	check(not p.voyage.sunday_order(p, "sol").is_empty(), "Do not skip the six clock readings")
	check(p.voyage.sunday_order(p, "language").is_empty() and p.copy().voyage.sunday.nell.english, "Remember alternate voices")
	var abandoned := p.copy()
	abandoned.voyage.sunday_order(abandoned, "cryo")
	abandoned.voyage.trade(abandoned, "meds", 1)
	abandoned.eject()
	check(abandoned.copy().voyage.sunday.nell.slips.is_empty() and abandoned.voyage.sunday.pin.is_empty(), "Lost ship has no slip")
	for sector in ["vespera", "kharon", "cryo", "xylo", "thalassa", "ignis"]:
		p = timing(p, sector, sector in ["vespera", "xylo", "ignis"])
		var good: String = Watch.LOADS[sector]
		var price := p.voyage.quote(p.voyage.system_id, good, -1)
		if sector == "cryo":
			check(p.voyage.jettison(good, 1).is_empty() and p.voyage.sunday.nell.slip(sector).sale == 0, "Discard is not a sale")
		else:
			check(p.voyage.trade(p, good, -1).is_empty() and p.voyage.sunday.nell.slip(sector).sale == price, "Separate signed market sale")
	check(p.voyage.sunday.photos == original and p.voyage.sunday.watch_good == "firearms" and p.voyage.sunday.nell.slips.size() == 6, "Preserve both ledgers")
	check(not p.voyage.sunday_order(p, "jo").is_empty(), "Cannot start the Line without all six receipts")
	freight(p.copy())
	var bad := p.to_dict()
	bad.voyage.sunday.nell.slips[0].combat_end = 999999999
	check(not CampaignState.new().restore(bad).is_empty(), "Reject invented time")
	bad = p.to_dict()
	bad.voyage.sunday.photos.pop_back()
	check(not CampaignState.new().restore(bad).is_empty(), "Reject missing predecessor")
	bad = p.to_dict()
	bad.voyage.sunday.nell.slips[2].sector = "vespera"
	check(not CampaignState.new().restore(bad).is_empty(), "Reject repeated port")
	var watch := Watch.new()
	watch.launch("xylo", 0.)
	watch.fork(false, 30.)
	watch.advance(Watch.FIRST_GATE, Vector2.RIGHT * 4., 51.)
	check(watch.pace() < Watch.SAFE_PACE, "Missed mark adds a live second approach")
	watch.advance(Watch.SECOND_GATE, Vector2.LEFT * 3., 73.)
	check(watch.pace() == Watch.SAFE_PACE, "Recover without a fail clock")
	if "--with-watch-takes" in OS.get_cmdline_user_args():
		for cue: Array in p.voyage.Sunday.Freight.CALLS.values():
			check(Takes.recording(cue[0], cue[1], cue[2]) != null, "Approved freight call: " + cue[1])
		for cue: Array in Watch.CALLS.values():
			for english in [false, true]:
				check(Takes.recording(cue[0], cue[1], cue[2], english) != null, "Approved call: " + cue[1])
		check(Takes.recording(42, "Whiteout", "Different text", true) == null, "Alternate still requires the correct subtitle")
		check(Takes.recording(65, "Ilex-7", "I punched the time she came in. And the time she left. What's in between, Nell?") != null, "Ilex's ticket")
	print("SUNDAY_WATCH_FAILURES=", failures)
	quit(mini(failures, 1))
