extends SceneTree
const Atlas := preload("res://scripts/star_atlas.gd")
const Voyage := preload("res://scripts/star_voyage.gd")
const Board := preload("res://scripts/bulletin_board.gd")
const HOME := Atlas.HOME
var errors := 0

func check(ok: bool, what: String) -> void:
	if not ok:
		errors += 1
		push_error(what)

func _initialize() -> void:
	for kind: String in Board.JOBS:
		run_posting(kind)
	expiry()
	service()
	resignation()
	customs()
	custody()
	custody_deadline()
	custody_warrant()
	interceptions()
	markets()
	print("BULLETIN_BOARD_FAILURES=", errors)
	quit(int(errors != 0))

func fit() -> CampaignState:
	var pilot := preload("res://tests/pilot_fixture.gd").docked()
	pilot.credits = 300000
	for item in ["bastion", "cabin", "cabin", "camera", "analyzer", "scoops"]:
		check(pilot.purchase(item).is_empty(), "Fit " + item)
	return pilot

func restore(state: CampaignState) -> CampaignState:
	var loaded := CampaignState.new()
	var error := loaded.restore(JSON.parse_string(JSON.stringify(state.to_dict())))
	check(error == "", "Persistent BBS: " + error)
	return loaded

func travel(pilot: CampaignState, destination: int) -> void:
	var v := pilot.voyage
	for i in 25:
		if destination == v.system_id:
			return
		var via := Atlas.next_hop(v.system_id, destination, v.jump_range(), v.board.has_permit)
		if via < 0:
			break
		v.fuel = v.TANK
		var error := v.jump(pilot, via)
		check(error.is_empty(), error)
		if error:
			return
		if v.run == "skirmish":
			v.finish_run(pilot)
	check(false, "Reach " + Atlas.name_for(destination))

func run_posting(kind: String) -> void:
	var pilot := fit()
	var v := pilot.voyage
	var board := v.board
	if kind in Board.NAVAL:
		check(board.enlist(v, 0) == "", "Enlist in Astra")
		if kind == "strike":
			check(board.sign(pilot, kind) != "", "Nuclear strike authorization denied to cadets")
			board.service[0] = 4
	var error := board.sign(pilot, kind)
	check(error == "", "Take %s: %s" % [kind, error])
	if error:
		return
	var original := board.active.duplicate()
	var fee := int(original.pay)
	if kind in ["recon", "strike"]:
		var prior := pilot.to_dict()
		prior.voyage.board.erase("pay")
		var old := CampaignState.new()
		check(old.restore(prior).is_empty() and restore(old).voyage.board.active.pay * 5 == fee, "Preserve the original signed fee before the fivefold raise")
	var wallet := pilot.credits
	var goal := int(original.target)
	check(v.accept(pilot, "mining") != "", "No double booking")
	if kind == "assassin":
		check(board.target() == HOME and not board.tracked, "Target jump initially concealed")
		var known := v.known(goal)
		check(v.mission_system() == HOME and v.mission_hop() == HOME and v.mission_orbit() == -1, "Investigate at the issuing port")
		check(board.inspect_departures(v) == "" and board.observed, "Read departure time")
		check(board.inspect_departures(v) == "" and board.elapsed == board.started + original.launch, "Watch target depart")
		check(restore(pilot).voyage.mission_system() == HOME and v.mission_hop() == HOME and v.known(goal) == known, "The launch alone cannot reveal the destination")
		check(board.inspect_departures(v) == "" and board.tracked and v.known(goal), "Resolve trail")
	pilot = restore(pilot)
	v = pilot.voyage
	board = v.board
	check(board.active == original, "Restored terms for " + kind)
	check(v.mission_system() == goal and v.mission_hop() == v.route_to(goal) and v.mission_hop() >= 0, "Plot the active leg of " + kind)
	check(v.mission_orbit() == -1 and v.mission_site() == -1, "No local site before reaching the mission system")
	travel(pilot, goal)
	if kind in Board.ENCOUNTERS:
		check(v.mission_hop() == goal and v.mission_orbit() == -1 and v.mission_site() == -1, "In-system intercept has no planet marker")
		var encounter: String = Board.ENCOUNTERS[kind]
		check(v.intercept(pilot, encounter) == "" and v.callsign == original.contact, "Named contact " + kind)
		check(restore(pilot).voyage.callsign == v.callsign, "Persist target")
		v.finish_run(pilot)
		if kind == "assassin":
			check(v.wanted_here(goal), "Murder charge for a hit")
	if kind in ["recon", "strike"]:
		check(v.mission_hop() == goal and v.mission_orbit() == original.planet and v.mission_site() == original.site, "Destination chart identifies the assigned installation")
		v.visit(pilot, original.planet)
		check(v.surface_target() == original.site, "Base order")
		v.begin_run(pilot, "surface")
		v.finish_run(pilot, original.site)
		check(board.returning and board.target() == HOME and pilot.credits == wallet, "Intelligence must be returned")
		var returning := restore(pilot).voyage
		check(returning.mission_system() == HOME and returning.mission_hop() == returning.route_to(HOME) and returning.mission_orbit() == -1 and returning.mission_site() == -1,
			"The saved return leg replaces the installation with the issuing system")
		travel(pilot, HOME)
	board.settle(pilot)
	check(pilot.credits == wallet + fee and board.active.is_empty() and board.completed == 1 and v.hold_used() == 0, "Single payment for " + kind + " / " + v.message)
	check(v.mission_system() == -1 and v.mission_hop() == -1, "Completed posting clears the route for " + kind)
	restored_empty(pilot)

func restored_empty(pilot: CampaignState) -> void:
	var loaded := restore(pilot)
	check(loaded.voyage.board.active.is_empty(), "Completed posting not replayed")

func expiry() -> void:
	var p := fit()
	var v := p.voyage
	v.board.sign(p, "bulk")
	check(v.hold_used() >= 6, "Freight physically occupies space")
	v.jettison("freight", 1)
	check(v.board.failed == 1 and v.hold_used() == 0, "Dumping sealed cargo voids posting")
	check(v.mission_system() == -1 and v.mission_hop() == -1, "A void posting clears the mission marker")
	v.board.sign(p, "parcel")
	var cash := p.credits
	v.board.elapsed += 1000
	v.board.settle(p)
	check(p.credits == cash and v.board.failed == 2 and v.hold_used() == 0, "Missed deadline cancels shipment")
	v.board.sign(p, "assassin")
	v.board.inspect_departures(v)
	v.board.elapsed += 301
	v.board.inspect_departures(v)
	check(v.board.failed == 3 and v.board.active.is_empty(), "Expired cloud cannot identify destination")
	check(v.mission_system() == -1 and v.mission_hop() == -1, "Losing the trace clears the investigation marker")
	p = preload("res://tests/pilot_fixture.gd").docked()
	check(p.voyage.board.sign(p, "passenger") != "", "Cabin required for passengers")
	v = p.voyage
	check(v.board.sign(p, "parcel") == "", "Sign a delivery with a short deadline")
	v.board.elapsed = v.board.active.limit - 1
	check(v.jump(p, HOME - 1) == "" and v.board.failed == 1 and v.board.active.is_empty() and "Deadline missed" in v.message, "Deadline failure survives the arrival notice")
	check(v.cargo.is_empty() and v.board.sign(p, "bounty") == "", "Freight removed after expiry")
	travel(p, v.board.target())
	check(v.intercept(p, "fugitive") == "" and v.authorized(), "A valid warrant permits an interception")
	v.board.elapsed = v.board.started + v.board.active.limit
	check(not v.authorized(), "Expired warrant no longer authorizes a hit")
	v.finish_run(p)
	check(v.wanted > 0 and v.board.failed == 2 and v.board.completed == 0, "Expired bounty cannot pay out or prevent a charge")

func service() -> void:
	var p := fit()
	var v := p.voyage
	var rival := HOME - Atlas.WIDTH
	check(not v.board.has_permit(Atlas.SOL) and not v.board.has_permit(Atlas.ACHENAR), "Military permits required")
	check(v.board.resign(v) != "" and v.board.enlist(v, 1) != "" and v.board.enlist(v, 2) != "" and v.board.navy == -1, "Independent pilots can only enlist with a local navy")
	check(v.board.enlist(v, 0) == "" and v.board.enlist(v, 0) != "" and v.board.service == [1, 0], "One commission and one initial mark")
	v.board.service[0] = 6
	var job := Board.terms(HOME, 0, "patrol")
	v.board.sign(p, "patrol")
	check("abandon" in v.board.resign(v) and v.board.navy == 0 and v.board.active == job, "Finish or abandon active orders before resigning")
	travel(p, job.target)
	v.intercept(p, "patrol")
	v.finish_run(p)
	check(v.board.rank(0) == 4 and v.board.has_permit(Atlas.SOL) and not v.board.has_permit(Atlas.ACHENAR), "Promotion unlocks own capital")
	check(v.board.friction(rival), "Senior officers attract opposition")
	travel(p, rival)
	v.record_crime(1)
	var wanted := v.wanted
	var warrants := v.warrants.duplicate()
	var standing := v.standing.duplicate()
	check("Resign" in v.board.enlist(v, 1) and "Resign" in v.board.sign(p, "patrol") and v.board.navy == 0, "No direct transfer or rival orders at their home port")
	check(v.board.resign(v) == "", "Resign at a rival naval office")
	p = restore(p)
	v = p.voyage
	check(v.board.navy == -1 and v.board.service == [7, 0] and v.board.rank(0) == 4, "Retain earned rank after resigning and reloading")
	check(not v.board.has_permit(Atlas.SOL) and not v.board.friction(rival), "Resigned officers lose permits and rival attention")
	check(v.wanted == wanted and v.warrants == warrants and v.standing == standing, "Resignation preserves reputation and warrants")
	check(v.board.enlist(v, 0) != "" and v.board.enlist(v, 1) == "", "The correct recruiting port is still required")
	check("Lieutenant" in v.board.sign(p, "strike") and not v.board.has_permit(Atlas.SOL), "Archived rank cannot authorize ordnance or transit")
	# Old saves may already have senior ranks on both sides. Their one
	# selected commission must determine every current privilege.
	v.board.service[1] = 11
	p = restore(p)
	v = p.voyage
	check(v.board.has_permit(Atlas.ACHENAR) and not v.board.has_permit(Atlas.SOL) and v.board.friction(Atlas.SOL), "Only the selected navy grants clearance")
	travel(p, HOME)
	check(v.board.enlist(v, 0) != "" and v.board.navy == 1 and v.board.service == [7, 11], "Two service histories do not enable direct switching")
	check(v.board.resign(v) == "" and v.board.enlist(v, 0) == "", "Rejoin the original navy after resigning")
	p = restore(p)
	v = p.voyage
	check(v.board.navy == 0 and v.board.rank(0) == 4 and v.board.has_permit(Atlas.SOL) and not v.board.has_permit(Atlas.ACHENAR), "Reenlisting restores earned rank and permits")
	check(v.board.friction(rival) and not v.board.friction(Atlas.SOL), "A higher rank in a former navy cannot shield the serving officer")
	check(v.board.sign(p, "strike") == "", "Reenlisting restores strategic ordnance access")
	var invalid := p.to_dict()
	invalid.voyage.board.navy = -1
	check(not CampaignState.new().restore(invalid).is_empty(), "Reject orders without a commission")
	invalid.voyage.board.navy = 0
	invalid.voyage.board.service[0] = 1
	check(not CampaignState.new().restore(invalid).is_empty(), "A former rank cannot validate a strike for a cadet")
	v.board.cancel(v, "Orders declined.")
	check(v.board.resign(v) == "" and not v.board.friction(rival) and not v.board.friction(Atlas.SOL), "Abandoning orders allows independent service")

func resignation() -> void:
	var p := CampaignState.new()
	p.start_voyage()
	check(p.voyage.board.enlist(p.voyage, 0) != "", "No naval commission before pilot registration")
	p = fit()
	var v := p.voyage
	check(v.begin_run(p, "mining") == "" and v.board.enlist(v, 0) != "", "No recruitment in flight")
	v.finish_run(p)
	check(v.board.enlist(v, 0) == "" and v.begin_run(p, "mining") == "" and v.board.resign(v) != "", "No resignation in flight")
	v.finish_run(p)
	travel(p, HOME - 1)
	check(v.board.sign(p, "bounty") == "" and v.board.resign(v) == "" and v.board.active.kind == "bounty", "Neutral offices accept resignations during civilian jobs")
	p = restore(p)
	v = p.voyage
	travel(p, HOME)
	check(v.board.enlist(v, 0) != "" and v.board.active.kind == "bounty", "Civilian postings still block enlistment")
	v.board.cancel(v, "Cancelled.")
	check(v.board.enlist(v, 0) == "" and v.accept(p, "delivery") == "" and v.board.resign(v) == "", "A private delivery does not bind an officer to a commission")
	check(v.board.enlist(v, 0) != "" and v.contract.kind == "delivery" and v.cargo.freight == 2, "Resignation preserves the delivery until the pilot finishes it")

func customs() -> void:
	for decision in ["bribe", "surrender", "run", "evaded"]:
		var p := fit()
		var v := p.voyage
		check(v.trade(p, "narcotics", 1) != "", "Banned goods cannot be purchased locally")
		v.add_cargo(p.ship, "narcotics", 2)
		check(v.jump(p, HOME - Atlas.WIDTH) == "" and v.run == "customs", "Inspection triggered")
		p = restore(p)
		v = p.voyage
		var before := p.credits
		var cost := v.bribe_cost()
		check(not v.ready(p), "Cannot trade before landing clearance")
		check(v.customs(p, decision).is_empty(), "Inspection " + decision)
		if decision == "bribe":
			check(p.credits == before - cost, "Bribe only paid once")
		if decision == "run":
			check(v.threat == "Patrol", "Deliberately breaking the cordon draws police")
			v.finish_run(p)
		if decision == "surrender":
			check(v.hold_used() == 0, "Confiscation")
		else:
			check(v.trade(p, "narcotics", -2) == "" and v.wanted_here(v.system_id), "Fence a shipment")
		restored_empty(p)

func custody() -> void:
	var p := fit()
	var v := p.voyage
	check(v.accept(p, "delivery") == "" and v.contract.target == HOME - 1, "Carry sealed freight to Caph")
	var fee := int(v.contract.pay)
	# Caph permits narcotics, even though another system would seize them.
	v.add_cargo(p.ship, "grain", 1)
	v.add_cargo(p.ship, "narcotics", 2)
	v.add_cargo(p.ship, "gas", 3)
	v.add_cargo(p.ship, "firearms", 1)
	check(v.jump(p, HOME - 1) == "" and v.run == "customs", "Caph inspection")
	check(v.customs(p, "release") != "", "Cannot skip the scan by requesting release")
	var before := v.board.elapsed
	var wallet := p.credits
	var hull := p.hull
	var ship := p.ship
	var fuel := v.fuel
	check(v.customs(p, "caught") == "" and v.run == "jail" and p.phase == "market", "One scan hit leads to custody")
	check(v.cargo == {"grain": 1, "narcotics": 2, "freight": 2} and v.confiscated == {"gas": 3, "firearms": 1}, "Only locally banned goods seized")
	var receipt := v.message
	check("3 t of Nerve gas" in receipt and "1 t of Firearms" in receipt and "120 s" in receipt and "Narcotics" not in receipt, "Itemized seizure receipt")
	check(v.board.elapsed == before + 120 and not v.visits.has(str(HOME - 1)), "Serve two minutes before clearance")
	for decision in ["caught", "surrender", "bribe", "evaded", "run"]:
		p = restore(p)
		v = p.voyage
		check(v.customs(p, decision) != "" and v.message == receipt, "Reload cannot repeat inspection decision " + decision)
	v.finish_run(p)
	check(v.run == "jail" and not v.ready(p) and not v.jump(p, HOME).is_empty() and not v.trade(p, "grain", -1).is_empty(), "No early docking, travel or trade")
	check(p.ship == ship and p.hull == hull and p.credits == wallet and v.fuel == fuel and v.wanted == 0 and v.warrants.is_empty(), "Ship, cash, fuel and record intact")
	for bad in [{}, {"grain": 1}, {"narcotics": 1}, {"gas": 0}, {"gas": 1.5}, {"gas": 25, "firearms": 1}]:
		var edited := p.to_dict()
		edited.voyage.confiscated = bad
		check(not CampaignState.new().restore(edited).is_empty(), "Reject invalid seizure " + str(bad))
	var edited := p.to_dict()
	edited.voyage.erase("confiscated")
	check(not CampaignState.new().restore(edited).is_empty(), "Reject missing receipt")
	edited = p.to_dict()
	edited.voyage.run = ""
	check(not CampaignState.new().restore(edited).is_empty(), "Cannot change a custody checkpoint to docked")
	edited = p.to_dict()
	edited.voyage.cargo.gas = 1
	check(not CampaignState.new().restore(edited).is_empty(), "Reject retained contraband")
	edited = p.to_dict()
	edited.voyage.board.elapsed = Voyage.JAIL_SECONDS - 1
	check(not CampaignState.new().restore(edited).is_empty(), "Reject unserved time")
	edited = p.to_dict()
	edited.phase = "orbit"
	check(not CampaignState.new().restore(edited).is_empty(), "Reject custody outside the port")
	p = p.copy()
	v = p.voyage
	check(v.customs(p, "release") == "" and v.ready(p) and v.visits.has(str(HOME - 1)), "Release safely resumes arrival")
	check(v.customs(p, "release") != "" and v.customs(p, "caught") != "" and v.board.elapsed == before + Voyage.JAIL_SECONDS, "One charge per inspection")
	p = restore(p)
	check(p.credits == wallet + fee and p.voyage.jobs_done == 1 and p.voyage.contract.is_empty(), "Delivery pays exactly once after release")
	check(p.voyage.ready(p) and not p.voyage.to_dict().has("confiscated") and p.voyage.cargo == {"grain": 1, "narcotics": 2}, "Released save keeps only legal cargo")

func custody_deadline() -> void:
	var p := fit()
	var v := p.voyage
	check(v.board.sign(p, "parcel") == "", "Take timed freight through an inspection")
	var police := HOME - Atlas.WIDTH
	var travel_time := ceilf(30.0 + 8.0 * Atlas.distance(HOME, police))
	v.board.elapsed += v.board.remaining() - travel_time - Voyage.JAIL_SECONDS
	v.add_cargo(p.ship, "narcotics", 2)
	check(v.jump(p, police) == "" and v.board.remaining() == Voyage.JAIL_SECONDS, "Exactly two minutes left on arrival")
	check(v.customs(p, "caught") == "" and v.board.remaining() == 0, "Custody consumes the remaining station time")
	p = restore(p)
	v = p.voyage
	var cash := p.credits
	check(v.board.failed == 0 and v.board.active.kind == "parcel" and v.cargo == {"freight": 1}, "Sealed posting stays intact until docking")
	check(v.customs(p, "release") == "" and v.ready(p) and v.board.failed == 1 and "Deadline missed" in v.message, "Release settles overdue job without a forced patrol")
	p = restore(p)
	v = p.voyage
	check(v.customs(p, "release") != "" and v.board.failed == 1 and v.cargo.is_empty() and p.credits == cash, "Expiry occurs only once")

func custody_warrant() -> void:
	var p := fit()
	var v := p.voyage
	v.record_crime(1)
	v.add_cargo(p.ship, "narcotics", 1)
	check(v.jump(p, HOME - Atlas.WIDTH) == "" and v.customs(p, "caught") == "", "Inspect a wanted pilot")
	p = restore(p)
	v = p.voyage
	check(v.run == "jail" and v.threat.is_empty() and v.wanted == 1 and v.warrants == {str(HOME): 1}, "Arrest does not add a warrant or launch combat")
	check(v.customs(p, "release") == "" and v.run == "skirmish" and v.threat == "Patrol" and p.phase == "orbit", "An existing warrant still triggers the normal patrol")
	p = restore(p)
	check(p.voyage.customs(p, "release") != "" and p.voyage.run == "skirmish", "Reload cannot bypass the original threat")

func interceptions() -> void:
	var p := fit()
	var v := p.voyage
	v.intercept(p, "trader")
	v.defeated.append(0)
	check(restore(p).voyage.loot.size() == 4, "Loot manifest")
	var edited := p.to_dict()
	edited.voyage.loot = ["capsule", "capsule"]
	check(not CampaignState.new().restore(edited).is_empty(), "Duplicate merchant loot rejected")
	v.finish_run(p)
	check(v.wanted_here(HOME) and p.purchase("amnesty") == "", "Merchant piracy incurs local warrant")
	v.intercept(p, "fugitive")
	v.finish_run(p)
	check(v.wanted > 0, "An unauthorised hit is murder")
	p.purchase("amnesty")
	p.purchase("scanner")
	var before := p.credits
	v.intercept(p, "fugitive")
	v.finish_run(p)
	check(p.credits > before and v.wanted == 0, "Scanner legally collects a bounty")

func markets() -> void:
	var p := fit()
	var v := p.voyage
	var checks := 0
	for id in range(0, Atlas.COUNT, 31):
		v.system_id = id
		for good in Voyage.GOODS:
			var cost := v.quote(id, good, 28)
			if cost == 0:
				continue
			p.credits = 1000000
			v.trade(p, good, 28)
			var sale := v.quote(id, good, -28)
			v.trade(p, good, -28)
			check(sale < cost and p.credits < 1000000 and v.cargo.is_empty(), "No local round trip " + good)
			checks += 1
	check(checks > 1000, "All governments sampled")
