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
	customs()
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
	var wallet := pilot.credits
	var goal := int(original.target)
	check(v.accept(pilot, "mining") != "", "No double booking")
	if kind == "assassin":
		check(board.target() == HOME and not board.tracked, "Target jump initially concealed")
		check(board.inspect_departures(v) == "" and board.observed, "Read departure time")
		check(board.inspect_departures(v) == "" and board.elapsed == board.started + original.launch, "Watch target depart")
		check(board.inspect_departures(v) == "" and board.tracked and v.known(goal), "Resolve trail")
	pilot = restore(pilot)
	v = pilot.voyage
	board = v.board
	check(board.active == original, "Restored terms for " + kind)
	travel(pilot, goal)
	if kind in Board.ENCOUNTERS:
		var encounter: String = Board.ENCOUNTERS[kind]
		check(v.intercept(pilot, encounter) == "" and v.callsign == original.contact, "Named contact " + kind)
		check(restore(pilot).voyage.callsign == v.callsign, "Persist target")
		v.finish_run(pilot)
		if kind == "assassin":
			check(v.wanted_here(goal), "Murder charge for a hit")
	if kind in ["recon", "strike"]:
		v.visit(pilot, original.planet)
		check(v.surface_target() == original.site, "Base order")
		v.begin_run(pilot, "surface")
		v.finish_run(pilot, original.site)
		check(board.returning and board.target() == HOME and pilot.credits == wallet, "Intelligence must be returned")
		travel(pilot, HOME)
	board.settle(pilot)
	check(pilot.credits == wallet + fee and board.active.is_empty() and board.completed == 1 and v.hold_used() == 0, "Single payment for " + kind + " / " + v.message)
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
	check(not v.board.has_permit(Atlas.SOL) and not v.board.has_permit(Atlas.ACHENAR), "Military permits required")
	v.board.enlist(v, 0)
	v.board.service[0] = 6
	var job := Board.terms(HOME, 0, "patrol")
	v.board.sign(p, "patrol")
	travel(p, job.target)
	v.intercept(p, "patrol")
	v.finish_run(p)
	check(v.board.rank(0) == 4 and v.board.has_permit(Atlas.SOL) and not v.board.has_permit(Atlas.ACHENAR), "Promotion unlocks own capital")
	check(v.board.friction(HOME - Atlas.WIDTH), "Senior officers attract opposition")
	travel(p, HOME - Atlas.WIDTH)
	check(v.board.enlist(v, 1) == "" and v.board.has_permit(Atlas.SOL), "Service record survives a transfer")
	check(restore(p).voyage.board.rank(0) == 4, "Permits survive loading")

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
			check(v.threat == "Patrol", "Failed evasion draws police")
			v.finish_run(p)
		if decision == "surrender":
			check(v.hold_used() == 0, "Confiscation")
		else:
			check(v.trade(p, "narcotics", -2) == "" and v.wanted_here(v.system_id), "Fence a shipment")
		restored_empty(p)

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
