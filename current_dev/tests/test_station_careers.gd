extends SceneTree
const Fixture := preload("res://tests/pilot_fixture.gd")
const Atlas := CampaignState.Atlas
const Relay := preload("res://scripts/relay_quests.gd")
var failures := 0

func check(ok: bool, label: String) -> void:
	if not ok:
		push_error(label)
		failures += 1

func reload_pilot(p: CampaignState) -> CampaignState:
	var loaded := CampaignState.new()
	var error := loaded.restore(JSON.parse_string(JSON.stringify(p.to_dict())))
	check(error.is_empty(), "Reload after a quest leg " + error)
	return loaded if error.is_empty() else p

func _initialize() -> void:
	exchange()
	chain()
	print("STATION_CAREERS_FAILURES=", failures)
	quit(failures)

func exchange() -> void:
	var p := Fixture.docked()
	p.reward(2000)
	var v := p.voyage
	var low := 100
	var high := 100
	for id in Atlas.COUNT:
		var price := v.quote(id, "scrap", -1)
		low = mini(low, price)
		high = maxi(high, price)
		check(price > 0 and v.quote(id, "scrap", 1) > price, "Positive spread at %s" % id)
	check(low < 50 and high > 180, "Cheap extraction and high demand yards")
	var cash := p.credits
	var cost := v.quote(Atlas.HOME, "scrap", 3)
	check(v.trade(p, "scrap", 1) == "" and v.trade(p, "scrap", 2) == "" and p.credits == cash - cost, "Scrap trades use the same depth when split")
	check(v.quote(Atlas.HOME, "scrap", -3) < cost, "Same-port round trip loses the spread")
	check(v.visit(p, 1) == "" and v.trade(p, "scrap", -1) == "", "Different orbital yard accepts salvage")
	v = reload_pilot(p).voyage
	check(v.cargo.scrap == 2 and v.cargo_prices.scrap.size() == 2 and v.pressure.size() == 2, "Orbital prices and cargo receipts survive reload")
	print("SCRAP_BIDS=", low, "..", high)

func chain() -> void:
	# These systems lack a suitable objective within a single jump.
	for example: Array in [[14, 3], [3098, 4], [722, 7], [766, 8], [3098, 11]]:
		var posting := Relay.posting(example[0], example[1], 0)
		check(not posting.is_empty(), "Find a job even in a region with few belts or landing sites")
		var origin: int = example[0]
		for stop: Dictionary in posting.get("route", []):
			check(Atlas.next_hop(origin, stop.target, Atlas.RANGES[0], Fixture.docked().voyage.board.has_permit) >= 0, "Each stop is within reach of a basic drive")
			origin = stop.target
	var p := Fixture.docked()
	var prev := 0
	for chapter in Relay.STORY.size():
		var v := p.voyage
		var board := v.board
		var issue := board.sign(p, "relay")
		check(issue.is_empty(), "Chapter %d at %d unavailable. %s" % [chapter, v.system_id, issue])
		if not issue.is_empty(): return
		var fee: int = board.active.pay
		var cash := p.credits
		check(fee > prev and board.chapter == chapter, "Fees rise with the story")
		prev = fee
		var steps: int = board.active.route.size()
		print("CHAPTER ", chapter + 1, " ", board.active.route, " ", fee)
		for leg in steps:
			p = reload_pilot(p)
			v = p.voyage
			board = v.board
			if board.active.is_empty():
				check(false, "Lost active contract")
				return
			var task: String = board.active.task
			var target := board.target()
			var planet: int = board.active.planet
			var site: int = board.active.site
			check(board.active.leg == leg and v.mission_system() == target, "Correct mission marker")
			check(board.sign(p, "bulk") != "" and v.accept(p, "delivery") != "", "One job at a time")
			v.fuel = v.tank_capacity(p.ship)
			if not v.jump_error(p, target).is_empty():
				check(false, "Cannot jump to next leg %d from %d" % [target, v.system_id])
				return
			v.jump(p, target)
			if v.run == "skirmish":
				v.finish_run(p)
			if task in Relay.COMBAT:
				check(board.requested_encounter(target) == task and v.intercept(p, task) == "", "Correct hostile contact")
				v.finish_run(p)
			elif task == "field":
				v.visit(p, planet)
				check(v.surface_target() == site and v.begin_run(p, "surface") == "", "Civilian field objective")
				v.finish_run(p, site)
			elif task in ["scrap", "meds", "ore"]:
				check(v.add_cargo(p.ship, task, 1) == 1, "Source the first tonne")
				board.settle(p)
				check(v.cargo.get(task) == 1 and p.credits == cash, "No partial handover")
				v.add_cargo(p.ship, task, 1)
				board.settle(p)
				check(not v.cargo.has(task), "Supplies consumed once")
			if leg + 1 < steps:
				check(p.credits == cash and board.chapter == chapter, "Only the last stop pays")
		board.settle(p)
		check(board.chapter == chapter + 1 and board.active.is_empty() and p.credits == cash + fee, "One settlement per chapter")
		if failures: return
	p = reload_pilot(p)
	check(p.voyage.board.sign(p, "relay") != "", "Completed quests cannot be farmed")
	var fresh := Fixture.docked()
	var board := fresh.voyage.board
	board.sign(fresh, "relay")
	var bad := fresh.to_dict()
	bad.voyage.board.pay += 1
	check(not CampaignState.new().restore(bad).is_empty(), "Forged fee refused")
	board.elapsed += 900
	board.settle(fresh)
	check(board.failed == 1 and board.chapter == 0 and board.sign(fresh, "relay") == "", "Missed deadlines can be retried without skipping chapters")
