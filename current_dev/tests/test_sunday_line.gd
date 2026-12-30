extends "res://tests/test_sunday_watch.gd"
const Line := preload("res://scripts/sunday_line.gd")

func ready_pilot() -> CampaignState:
	var p := round_one()
	check(p.voyage.sunday_order(p, "nell").is_empty(), "Open Night Line")
	for sector: String in Watch.LOADS:
		p = timing(p, sector, false)
		check(p.voyage.trade(p, Watch.LOADS[sector], -1).is_empty(), "Close clock order")
	var v := p.voyage
	check(v.sunday_order(p, "sol").is_empty(), "Open freight")
	for sector: String in v.Sunday.Freight.LOADS:
		var good: String = v.Sunday.Freight.LOADS[sector].back()
		check(v.sunday_order(p, sector).is_empty() and v.trade(p, good, 1).is_empty(), "Open freight order")
		v.system_id = Atlas.RESCUES.find_key(sector)
		check(v.visit(p, 0).is_empty() and p.depart(sector, true).is_empty(), "Fly freight")
		p.phase = "docking"
		p.dock(true)
		check(v.trade(p, good, -1).is_empty(), "Close freight order")
	return p.copy()

func trial(p: CampaignState, sector: String) -> void:
	var v := p.voyage
	var line := v.sunday.jo
	v.system_id = Atlas.RESCUES.find_key(sector)
	check(v.visit(p, 0).is_empty() and v.sunday_order(p, sector).is_empty(), "Dispatch " + sector)
	var cash := p.credits
	check(p.depart(sector, true).is_empty() and p.credits == cash + Line.ADVANCE and not p.first_rescue(), "Pay advance at launch only")
	line.screening = true
	line.covered = true
	p.phase = "docking"
	p.dock(true)
	p.dock(true)
	check(p.credits == cash + Line.ADVANCE and p.cleared_sectors.is_empty(), "Never pay a duplicate or evacuation")

func rescue(p: CampaignState, role: String, fleet: int) -> void:
	var v := p.voyage
	v.scoops = role == "pod"
	if fleet >= 0:
		v.board.navy = fleet
		v.board.service[fleet] = 2
		v.board.completed = 1
		v.board.lessons.append(fleet)
	check(Line.lesson(v.board) == fleet, "Only a completed lesson changes the hint")
	var cash := p.credits
	var ordinary := 1 if role == "pod" else v.capacity(p.ship)
	check(v.add_cargo(p.ship, "capsule", ordinary) == ordinary, "Keep ordinary survivors separate")
	if role == "guns":
		check(not v.sunday_order(p, "pod").is_empty(), "No scoop and no room")
	check(v.sunday_order(p, role).is_empty() and p.line_run() and p.phase == "orbit", "Launch chosen rescue")
	var early := p.copy()
	early.eject()
	early = early.copy()
	check(early.voyage.sunday.jo.phase == Line.Phase.CHOICE and early.voyage.sunday.jo.crews.size() == 5,
		"Ejection returns to the same single unclaimed pod")
	check(early.purchase("rook").is_empty() and not early.voyage.scoops and early.voyage.sunday_order(early, "guns").is_empty(),
		"A replacement needs neither a second advance nor scoops")
	var line := v.sunday.jo
	line.pickup(p)
	if role == "guns":
		check(line.patient == "", "Jo refuses until screened")
	line.screening = true
	line.pickup(p)
	line.pickup(p)
	check(line.patient == ("Kit" if role == "pod" else "Jo"), "No duplicate pickup")
	check(v.hold_used() == ordinary + int(role == "pod") and v.cargo.capsule == ordinary, "Distinct patient capacity")
	line.covered = true
	p.phase = "docking"
	p.dock(true)
	p = p.copy()
	v = p.voyage
	check(v.sunday.jo.crews.size() == 5 and not v.jump(p, Atlas.HOME).is_empty() and not v.visit(p, 0).is_empty(), "No departure before clinic")
	check(v.resolve_pod(p, "release").is_empty() and v.sunday.jo.patient != "", "Ordinary capsule cannot sign the crew")
	check(not v.trade(p, "capsule", -ordinary).is_empty() and not v.jettison("capsule", ordinary).is_empty(), "Patient cannot be sold or discarded")
	var fake := p.to_dict()
	fake.voyage.sunday.jo.patient = ""
	check(not CampaignState.new().restore(fake).is_empty(), "Require a survivor")
	check(v.sunday_order(p, "clinic").is_empty() and p.credits == cash + 1, "Pay one Tuesday credit after clinic")
	var loaded := CampaignState.new()
	var serialized := JSON.stringify(p.to_dict())
	check(loaded.restore(JSON.parse_string(serialized)).is_empty() and JSON.stringify(loaded.to_dict()) == serialized,
		"Clinic checkpoint survives a disk JSON round trip without changing the statement")
	check(not v.sunday_order(p, "clinic").is_empty() and not v.sunday_order(p, "guns").is_empty(), "No second settlement")
	p = p.copy()
	v = p.voyage
	check(v.sunday.jo.crews.size() == 6 and v.sunday.jo.statement.role == role and p.tour_result.is_empty(), "Keep first ending and free play")
	check(v.sunday_order(p, "watch").is_empty() and not v.sunday_order(p, "watch").is_empty(), "No stacking repeat watches")
	v.sunday.jo.covered = true
	v.sunday.jo.screening = true
	p.phase = "docking"
	p.dock(true)
	p.dock(true)
	check(p.copy().credits == cash + 1 + Line.WATCH_FEE and v.sunday.jo.watches == 1, "Quiet watch pays once")

func _initialize() -> void:
	var seed_pilot := ready_pilot()
	var paths := 0
	for last: String in Line.LOADS:
		var p := seed_pilot.copy()
		var v := p.voyage
		check(v.sunday_order(p, "jo").is_empty() and not v.sunday_order(p, "jo").is_empty(), "One handoff to Jo")
		for sector: String in Line.LOADS:
			if sector != last:
				trial(p, sector)
		trial(p, last)
		check(v.sunday.jo.phase == Line.Phase.UNLOADED and v.sunday.jo.crews.size() == 5, "Unload before Gant at " + last)
		check(not v.sunday_order(p, "guns").is_empty() and not v.sunday_order(p, "clinic").is_empty(), "No preemptive pickup")
		check(v.sunday_order(p, "signal").is_empty(), "Explicit distress call")
		for role in ["pod", "guns"]:
			for fleet in [-1, 0, 1]:
				rescue(p.copy(), role, fleet)
				paths += 1
	if "--with-line-takes" in OS.get_cmdline_user_args():
		for number: int in Line.RADIO:
			var cue: Array = Line.RADIO[number]
			check(Takes.recording(number, cue[0], cue[1]) != null, "Radio take %d" % number)
		for cue: Array in Line.CALLS.values():
			check(Takes.recording(cue[0], cue[1], cue[2]) != null, "Surgeon " + str(cue[1]))
	print("SUNDAY_LINE_PATHS=", paths)
	print("SUNDAY_LINE_FAILURES=", failures)
	quit(mini(1, failures))
